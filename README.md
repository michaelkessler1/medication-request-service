# Medication Request Service

First version of a Medication Request API for clinical research staff. Patients, clinicians, and medications are treated as existing reference data; this service creates, lists, and updates medication requests that associate those resources.

## Prerequisites

- Python 3.10+
- Docker (for PostgreSQL 16)

## Setup

```bash
# Start PostgreSQL
docker compose up -d

# Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

# Configure the database URL
cp .env.example .env

# Run migrations and seed reference data
alembic upgrade head
python seed.py

# Start the API
uvicorn app.main:app --reload
```

OpenAPI docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### Seed IDs

| Resource | ID |
|---|---|
| Patient Alice Nguyen | `11111111-1111-1111-1111-111111111111` |
| Patient Brian Okoye | `22222222-2222-2222-2222-222222222222` |
| Clinician Sara Patel | `33333333-3333-3333-3333-333333333333` |
| Clinician James Chen | `44444444-4444-4444-4444-444444444444` |
| Medication Oxamniquine | `55555555-5555-5555-5555-555555555555` |
| Medication Paracetamol | `66666666-6666-6666-6666-666666666666` |
| Medication Ibuprofen | `77777777-7777-7777-7777-777777777777` |

## Running tests

Tests use a separate database (`medication_requests_test`) on the same Postgres instance. Create it once if needed:

```bash
docker compose exec db psql -U medreq -c "CREATE DATABASE medication_requests_test;"
```

If you are using a local Postgres role matching `.env.example`, create the test database the same way with that role.

```bash
pytest
```

## API summary

### Create

`POST /patients/{patientId}/medication-requests`

```bash
curl -s -X POST "http://127.0.0.1:8000/patients/11111111-1111-1111-1111-111111111111/medication-requests" \
  -H "Content-Type: application/json" \
  -d '{
    "clinician_id": "33333333-3333-3333-3333-333333333333",
    "medication_id": "55555555-5555-5555-5555-555555555555",
    "reason_text": "Hypertension management",
    "prescribed_date": "2026-01-10",
    "start_date": "2026-01-12",
    "end_date": "2026-02-12",
    "frequency": "2 times/day",
    "status": "active"
  }'
```

### List (with filters)

`GET /patients/{patientId}/medication-requests?status=active&prescribed_from=2026-01-01&prescribed_to=2026-01-31`

Responses include `medication_code_name`, `clinician_first_name`, and `clinician_last_name`.

### Update

`PATCH /medication-requests/{id}` — only `end_date`, `frequency`, and `status` are accepted. Other fields are rejected with `422`.

## Assumptions

- `reason_text` is optional free text.
- Effective date ranges are inclusive on both ends; a missing `end_date` means the request is open-ended.
- The active-overlap rule applies only to requests with `status=active` for the same patient and medication.
- `completed` or `cancelled` may not transition back to `active`. Other transitions (including `completed` → `cancelled`) are allowed.
- Unknown fields on PATCH are rejected (`extra="forbid"`), not silently ignored.
- Missing patient, clinician, or medication references return `404`.
- Overlap and illegal status transitions return `409`.
- Patients, clinicians, and medications are seeded; no CRUD endpoints are provided for them.
- The application uses synchronous SQLAlchemy for clarity within the exercise scope.

## Future improvements

- Enforce active overlap with a PostgreSQL exclusion constraint / GiST range type as a second line of defense.
- Authentication and authorization for clinical staff.
- Pagination on list endpoints.
- Idempotency keys on create.
- Static typing (mypy) and an application container image.
- Stricter status state machine if product rules require it.

## Use of AI-assisted tools

Used sparingly (Cursor) to debug failing tests, refactor small sections, and sanity-check the approach. Design decisions, business rules, and final code review were done by me.
