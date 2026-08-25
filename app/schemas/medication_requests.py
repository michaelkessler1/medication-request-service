from datetime import date
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class MedicationRequestStatus(str, Enum):
    active = "active"
    on_hold = "on-hold"
    cancelled = "cancelled"
    completed = "completed"


class MedicationRequestCreate(BaseModel):
    clinician_id: UUID
    medication_id: UUID
    reason_text: str | None = None
    prescribed_date: date
    start_date: date
    end_date: date | None = None
    frequency: str = Field(min_length=1, max_length=100)
    status: MedicationRequestStatus = MedicationRequestStatus.active

    @model_validator(mode="after")
    def end_not_before_start(self) -> "MedicationRequestCreate":
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("end_date cannot be earlier than start_date")
        return self


class MedicationRequestPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    end_date: date | None = None
    frequency: str | None = Field(default=None, min_length=1, max_length=100)
    status: MedicationRequestStatus | None = None


class MedicationRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: UUID
    clinician_id: UUID
    medication_id: UUID
    reason_text: str | None
    prescribed_date: date
    start_date: date
    end_date: date | None
    frequency: str
    status: MedicationRequestStatus
    medication_code_name: str
    clinician_first_name: str
    clinician_last_name: str
