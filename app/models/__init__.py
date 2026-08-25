from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Index, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    sex: Mapped[str] = mapped_column(Enum("male", "female", name="sex_enum"), nullable=False)

    medication_requests: Mapped[list["MedicationRequest"]] = relationship(back_populates="patient")


class Clinician(Base):
    __tablename__ = "clinicians"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    registration_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    medication_requests: Mapped[list["MedicationRequest"]] = relationship(back_populates="clinician")


class Medication(Base):
    __tablename__ = "medications"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    code_name: Mapped[str] = mapped_column(String(200), nullable=False)
    code_system: Mapped[str] = mapped_column(String(100), nullable=False)
    strength_value: Mapped[float] = mapped_column(Numeric(12, 4), nullable=False)
    strength_unit: Mapped[str] = mapped_column(String(50), nullable=False)
    form: Mapped[str] = mapped_column(
        Enum("powder", "tablet", "capsule", "syrup", name="medication_form_enum"),
        nullable=False,
    )

    medication_requests: Mapped[list["MedicationRequest"]] = relationship(back_populates="medication")


class MedicationRequest(Base):
    __tablename__ = "medication_requests"
    __table_args__ = (
        Index("ix_medication_requests_patient_status", "patient_id", "status"),
        Index("ix_medication_requests_patient_prescribed", "patient_id", "prescribed_date"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False
    )
    clinician_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("clinicians.id", ondelete="RESTRICT"), nullable=False
    )
    medication_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("medications.id", ondelete="RESTRICT"), nullable=False
    )
    reason_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    prescribed_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("active", "on-hold", "cancelled", "completed", name="medication_request_status_enum"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    patient: Mapped[Patient] = relationship(back_populates="medication_requests")
    clinician: Mapped[Clinician] = relationship(back_populates="medication_requests")
    medication: Mapped[Medication] = relationship(back_populates="medication_requests")
