"""Fixed UUIDs for seed data — documented in README for curl examples."""

from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import Clinician, Medication, Patient

PATIENT_1_ID = UUID("11111111-1111-1111-1111-111111111111")
PATIENT_2_ID = UUID("22222222-2222-2222-2222-222222222222")
CLINICIAN_1_ID = UUID("33333333-3333-3333-3333-333333333333")
CLINICIAN_2_ID = UUID("44444444-4444-4444-4444-444444444444")
MEDICATION_1_ID = UUID("55555555-5555-5555-5555-555555555555")
MEDICATION_2_ID = UUID("66666666-6666-6666-6666-666666666666")
MEDICATION_3_ID = UUID("77777777-7777-7777-7777-777777777777")


def seed_reference_data(db: Session) -> None:
    if db.get(Patient, PATIENT_1_ID) is None:
        db.add_all(
            [
                Patient(
                    id=PATIENT_1_ID,
                    first_name="Alice",
                    last_name="Nguyen",
                    date_of_birth=date(1988, 4, 12),
                    sex="female",
                ),
                Patient(
                    id=PATIENT_2_ID,
                    first_name="Brian",
                    last_name="Okoye",
                    date_of_birth=date(1975, 11, 3),
                    sex="male",
                ),
            ]
        )

    if db.get(Clinician, CLINICIAN_1_ID) is None:
        db.add_all(
            [
                Clinician(
                    id=CLINICIAN_1_ID,
                    first_name="Sara",
                    last_name="Patel",
                    registration_id="REG-1001",
                ),
                Clinician(
                    id=CLINICIAN_2_ID,
                    first_name="James",
                    last_name="Chen",
                    registration_id="REG-1002",
                ),
            ]
        )

    if db.get(Medication, MEDICATION_1_ID) is None:
        db.add_all(
            [
                Medication(
                    id=MEDICATION_1_ID,
                    code="747006",
                    code_name="Oxamniquine",
                    code_system="SNOMED",
                    strength_value=250,
                    strength_unit="mg",
                    form="capsule",
                ),
                Medication(
                    id=MEDICATION_2_ID,
                    code="387517004",
                    code_name="Paracetamol",
                    code_system="SNOMED",
                    strength_value=500,
                    strength_unit="mg",
                    form="tablet",
                ),
                Medication(
                    id=MEDICATION_3_ID,
                    code="387207008",
                    code_name="Ibuprofen",
                    code_system="SNOMED",
                    strength_value=100,
                    strength_unit="mg/5ml",
                    form="syrup",
                ),
            ]
        )

    db.commit()
