from datetime import date

import pytest

from app.errors import ConflictError, ValidationAppError
from app.schemas.medication_requests import MedicationRequestCreate, MedicationRequestPatch
from app.seed_data import CLINICIAN_1_ID, MEDICATION_1_ID, PATIENT_1_ID
from app.services import medication_requests as service


def _create_payload(**overrides):
    data = {
        "clinician_id": CLINICIAN_1_ID,
        "medication_id": MEDICATION_1_ID,
        "reason_text": "Study protocol",
        "prescribed_date": date(2026, 1, 10),
        "start_date": date(2026, 1, 12),
        "end_date": date(2026, 2, 12),
        "frequency": "2 times/day",
        "status": "active",
    }
    data.update(overrides)
    return MedicationRequestCreate(**data)


def test_end_before_start_rejected_by_schema() -> None:
    with pytest.raises(ValueError):
        _create_payload(end_date=date(2026, 1, 1), start_date=date(2026, 1, 12))


def test_completed_cannot_return_to_active(db_session) -> None:
    created = service.create_medication_request(db_session, PATIENT_1_ID, _create_payload())
    service.patch_medication_request(
        db_session,
        created.id,
        MedicationRequestPatch(status="completed"),
    )
    with pytest.raises(ConflictError):
        service.patch_medication_request(
            db_session,
            created.id,
            MedicationRequestPatch(status="active"),
        )


def test_patch_end_before_start_rejected(db_session) -> None:
    created = service.create_medication_request(db_session, PATIENT_1_ID, _create_payload())
    with pytest.raises(ValidationAppError):
        service.patch_medication_request(
            db_session,
            created.id,
            MedicationRequestPatch(end_date=date(2025, 1, 1)),
        )


def test_active_overlap_conflict(db_session) -> None:
    service.create_medication_request(db_session, PATIENT_1_ID, _create_payload())
    with pytest.raises(ConflictError):
        service.create_medication_request(
            db_session,
            PATIENT_1_ID,
            _create_payload(start_date=date(2026, 2, 1), end_date=date(2026, 3, 1)),
        )


def test_non_overlapping_active_allowed(db_session) -> None:
    service.create_medication_request(db_session, PATIENT_1_ID, _create_payload())
    second = service.create_medication_request(
        db_session,
        PATIENT_1_ID,
        _create_payload(start_date=date(2026, 2, 13), end_date=date(2026, 3, 1)),
    )
    assert second.id is not None
