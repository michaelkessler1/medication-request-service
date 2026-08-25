from uuid import uuid4

from app.seed_data import (
    CLINICIAN_1_ID,
    MEDICATION_1_ID,
    MEDICATION_2_ID,
    PATIENT_1_ID,
    PATIENT_2_ID,
)


def _payload(**overrides):
    body = {
        "clinician_id": str(CLINICIAN_1_ID),
        "medication_id": str(MEDICATION_1_ID),
        "reason_text": "Hypertension management",
        "prescribed_date": "2026-01-10",
        "start_date": "2026-01-12",
        "end_date": "2026-02-12",
        "frequency": "2 times/day",
        "status": "active",
    }
    body.update(overrides)
    return body


def test_create_medication_request(client) -> None:
    response = client.post(f"/patients/{PATIENT_1_ID}/medication-requests", json=_payload())
    assert response.status_code == 201
    data = response.json()
    assert data["medication_code_name"] == "Oxamniquine"
    assert data["clinician_first_name"] == "Sara"
    assert data["clinician_last_name"] == "Patel"
    assert data["patient_id"] == str(PATIENT_1_ID)


def test_create_missing_patient(client) -> None:
    response = client.post(f"/patients/{uuid4()}/medication-requests", json=_payload())
    assert response.status_code == 404


def test_create_missing_clinician(client) -> None:
    response = client.post(
        f"/patients/{PATIENT_1_ID}/medication-requests",
        json=_payload(clinician_id=str(uuid4())),
    )
    assert response.status_code == 404


def test_create_missing_medication(client) -> None:
    response = client.post(
        f"/patients/{PATIENT_1_ID}/medication-requests",
        json=_payload(medication_id=str(uuid4())),
    )
    assert response.status_code == 404


def test_create_overlap_conflict(client) -> None:
    assert client.post(f"/patients/{PATIENT_1_ID}/medication-requests", json=_payload()).status_code == 201
    response = client.post(
        f"/patients/{PATIENT_1_ID}/medication-requests",
        json=_payload(start_date="2026-02-01", end_date="2026-03-01"),
    )
    assert response.status_code == 409


def test_list_filters(client) -> None:
    client.post(f"/patients/{PATIENT_1_ID}/medication-requests", json=_payload())
    client.post(
        f"/patients/{PATIENT_1_ID}/medication-requests",
        json=_payload(
            medication_id=str(MEDICATION_2_ID),
            status="on-hold",
            prescribed_date="2026-03-01",
            start_date="2026-03-02",
            end_date="2026-04-01",
        ),
    )
    client.post(
        f"/patients/{PATIENT_2_ID}/medication-requests",
        json=_payload(prescribed_date="2026-01-15"),
    )

    all_for_patient = client.get(f"/patients/{PATIENT_1_ID}/medication-requests")
    assert all_for_patient.status_code == 200
    assert len(all_for_patient.json()) == 2

    active_only = client.get(
        f"/patients/{PATIENT_1_ID}/medication-requests",
        params={"status": "active"},
    )
    assert len(active_only.json()) == 1
    assert active_only.json()[0]["status"] == "active"

    ranged = client.get(
        f"/patients/{PATIENT_1_ID}/medication-requests",
        params={"prescribed_from": "2026-02-01", "prescribed_to": "2026-03-31"},
    )
    assert len(ranged.json()) == 1
    assert ranged.json()[0]["medication_code_name"] == "Paracetamol"


def test_list_missing_patient(client) -> None:
    response = client.get(f"/patients/{uuid4()}/medication-requests")
    assert response.status_code == 404


def test_patch_allowed_fields(client) -> None:
    created = client.post(f"/patients/{PATIENT_1_ID}/medication-requests", json=_payload()).json()
    response = client.patch(
        f"/medication-requests/{created['id']}",
        json={"frequency": "3 times/day", "status": "on-hold"},
    )
    assert response.status_code == 200
    assert response.json()["frequency"] == "3 times/day"
    assert response.json()["status"] == "on-hold"


def test_patch_rejects_extra_fields(client) -> None:
    created = client.post(f"/patients/{PATIENT_1_ID}/medication-requests", json=_payload()).json()
    response = client.patch(
        f"/medication-requests/{created['id']}",
        json={"reason_text": "should not be allowed"},
    )
    assert response.status_code == 422


def test_patch_bad_transition(client) -> None:
    created = client.post(f"/patients/{PATIENT_1_ID}/medication-requests", json=_payload()).json()
    client.patch(f"/medication-requests/{created['id']}", json={"status": "cancelled"})
    response = client.patch(
        f"/medication-requests/{created['id']}",
        json={"status": "active"},
    )
    assert response.status_code == 409


def test_patch_missing_request(client) -> None:
    response = client.patch(f"/medication-requests/{uuid4()}", json={"frequency": "once daily"})
    assert response.status_code == 404
