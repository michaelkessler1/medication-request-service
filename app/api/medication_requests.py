from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.medication_requests import (
    MedicationRequestCreate,
    MedicationRequestPatch,
    MedicationRequestResponse,
    MedicationRequestStatus,
)
from app.services import medication_requests as service

router = APIRouter(tags=["medication-requests"])


@router.post(
    "/patients/{patient_id}/medication-requests",
    response_model=MedicationRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_medication_request(
    patient_id: UUID,
    payload: MedicationRequestCreate,
    db: Session = Depends(get_db),
) -> MedicationRequestResponse:
    return service.create_medication_request(db, patient_id, payload)


@router.get(
    "/patients/{patient_id}/medication-requests",
    response_model=list[MedicationRequestResponse],
)
def list_medication_requests(
    patient_id: UUID,
    status_filter: MedicationRequestStatus | None = Query(default=None, alias="status"),
    prescribed_from: date | None = None,
    prescribed_to: date | None = None,
    db: Session = Depends(get_db),
) -> list[MedicationRequestResponse]:
    return service.list_medication_requests(
        db,
        patient_id,
        status=status_filter,
        prescribed_from=prescribed_from,
        prescribed_to=prescribed_to,
    )


@router.patch(
    "/medication-requests/{request_id}",
    response_model=MedicationRequestResponse,
)
def patch_medication_request(
    request_id: UUID,
    payload: MedicationRequestPatch,
    db: Session = Depends(get_db),
) -> MedicationRequestResponse:
    return service.patch_medication_request(db, request_id, payload)
