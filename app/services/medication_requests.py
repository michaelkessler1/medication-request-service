from datetime import date
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, joinedload

from app.errors import ConflictError, NotFoundError, ValidationAppError
from app.models import Clinician, Medication, MedicationRequest, Patient
from app.schemas.medication_requests import (
    MedicationRequestCreate,
    MedicationRequestPatch,
    MedicationRequestResponse,
    MedicationRequestStatus,
)


def dates_overlap(
    start_a: date,
    end_a: date | None,
    start_b: date,
    end_b: date | None,
) -> bool:
    """Inclusive date ranges; None end_date means open-ended."""
    a_end = end_a if end_a is not None else date.max
    b_end = end_b if end_b is not None else date.max
    return start_a <= b_end and start_b <= a_end


def _to_response(row: MedicationRequest) -> MedicationRequestResponse:
    return MedicationRequestResponse(
        id=row.id,
        patient_id=row.patient_id,
        clinician_id=row.clinician_id,
        medication_id=row.medication_id,
        reason_text=row.reason_text,
        prescribed_date=row.prescribed_date,
        start_date=row.start_date,
        end_date=row.end_date,
        frequency=row.frequency,
        status=MedicationRequestStatus(row.status),
        medication_code_name=row.medication.code_name,
        clinician_first_name=row.clinician.first_name,
        clinician_last_name=row.clinician.last_name,
    )


def _get_patient_or_404(db: Session, patient_id: UUID) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise NotFoundError(f"Patient {patient_id} not found")
    return patient


def _ensure_references(db: Session, clinician_id: UUID, medication_id: UUID) -> None:
    if db.get(Clinician, clinician_id) is None:
        raise NotFoundError(f"Clinician {clinician_id} not found")
    if db.get(Medication, medication_id) is None:
        raise NotFoundError(f"Medication {medication_id} not found")


def _find_overlapping_active(
    db: Session,
    *,
    patient_id: UUID,
    medication_id: UUID,
    start_date: date,
    end_date: date | None,
    exclude_id: UUID | None = None,
) -> MedicationRequest | None:
    stmt: Select[tuple[MedicationRequest]] = select(MedicationRequest).where(
        MedicationRequest.patient_id == patient_id,
        MedicationRequest.medication_id == medication_id,
        MedicationRequest.status == MedicationRequestStatus.active.value,
    )
    if exclude_id is not None:
        stmt = stmt.where(MedicationRequest.id != exclude_id)

    for existing in db.scalars(stmt):
        if dates_overlap(start_date, end_date, existing.start_date, existing.end_date):
            return existing
    return None


def _assert_no_active_overlap(
    db: Session,
    *,
    patient_id: UUID,
    medication_id: UUID,
    start_date: date,
    end_date: date | None,
    exclude_id: UUID | None = None,
) -> None:
    conflict = _find_overlapping_active(
        db,
        patient_id=patient_id,
        medication_id=medication_id,
        start_date=start_date,
        end_date=end_date,
        exclude_id=exclude_id,
    )
    if conflict is not None:
        raise ConflictError(
            "Patient already has an active medication request for this medication "
            "with overlapping effective dates"
        )


def _load_request(db: Session, request_id: UUID) -> MedicationRequest:
    stmt = (
        select(MedicationRequest)
        .where(MedicationRequest.id == request_id)
        .options(
            joinedload(MedicationRequest.medication),
            joinedload(MedicationRequest.clinician),
        )
    )
    row = db.scalars(stmt).unique().one_or_none()
    if row is None:
        raise NotFoundError(f"Medication request {request_id} not found")
    return row


def create_medication_request(
    db: Session,
    patient_id: UUID,
    payload: MedicationRequestCreate,
) -> MedicationRequestResponse:
    _get_patient_or_404(db, patient_id)
    _ensure_references(db, payload.clinician_id, payload.medication_id)

    if payload.status == MedicationRequestStatus.active:
        _assert_no_active_overlap(
            db,
            patient_id=patient_id,
            medication_id=payload.medication_id,
            start_date=payload.start_date,
            end_date=payload.end_date,
        )

    row = MedicationRequest(
        patient_id=patient_id,
        clinician_id=payload.clinician_id,
        medication_id=payload.medication_id,
        reason_text=payload.reason_text,
        prescribed_date=payload.prescribed_date,
        start_date=payload.start_date,
        end_date=payload.end_date,
        frequency=payload.frequency,
        status=payload.status.value,
    )
    db.add(row)
    db.commit()
    return _to_response(_load_request(db, row.id))


def list_medication_requests(
    db: Session,
    patient_id: UUID,
    *,
    status: MedicationRequestStatus | None = None,
    prescribed_from: date | None = None,
    prescribed_to: date | None = None,
) -> list[MedicationRequestResponse]:
    _get_patient_or_404(db, patient_id)

    stmt = (
        select(MedicationRequest)
        .where(MedicationRequest.patient_id == patient_id)
        .options(
            joinedload(MedicationRequest.medication),
            joinedload(MedicationRequest.clinician),
        )
        .order_by(MedicationRequest.prescribed_date.desc(), MedicationRequest.created_at.desc())
    )
    if status is not None:
        stmt = stmt.where(MedicationRequest.status == status.value)
    if prescribed_from is not None:
        stmt = stmt.where(MedicationRequest.prescribed_date >= prescribed_from)
    if prescribed_to is not None:
        stmt = stmt.where(MedicationRequest.prescribed_date <= prescribed_to)

    rows = db.scalars(stmt).unique().all()
    return [_to_response(row) for row in rows]


def patch_medication_request(
    db: Session,
    request_id: UUID,
    payload: MedicationRequestPatch,
) -> MedicationRequestResponse:
    row = _load_request(db, request_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return _to_response(row)

    new_end = updates["end_date"] if "end_date" in updates else row.end_date
    new_status = (
        updates["status"]
        if "status" in updates
        else MedicationRequestStatus(row.status)
    )

    if new_end is not None and new_end < row.start_date:
        raise ValidationAppError("end_date cannot be earlier than start_date")

    current_status = MedicationRequestStatus(row.status)
    if (
        current_status in (MedicationRequestStatus.completed, MedicationRequestStatus.cancelled)
        and new_status == MedicationRequestStatus.active
    ):
        raise ConflictError(
            f"Cannot transition medication request from {current_status.value} back to active"
        )

    if new_status == MedicationRequestStatus.active:
        _assert_no_active_overlap(
            db,
            patient_id=row.patient_id,
            medication_id=row.medication_id,
            start_date=row.start_date,
            end_date=new_end,
            exclude_id=row.id,
        )

    if "end_date" in updates:
        row.end_date = updates["end_date"]
    if "frequency" in updates:
        row.frequency = updates["frequency"]
    if "status" in updates:
        row.status = new_status.value

    db.commit()
    return _to_response(_load_request(db, row.id))
