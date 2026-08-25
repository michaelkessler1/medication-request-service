import os

# Must be set before app modules create the engine.
os.environ["DATABASE_URL"] = (
    "postgresql+psycopg2://medreq:medreq@localhost:5432/medication_requests_test"
)

from app.config import get_settings

get_settings.cache_clear()

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.db import Base, get_db
from app.main import app
from app.seed_data import seed_reference_data

# Rebind the app engine to the test database (db module may have been imported
# elsewhere with a different URL in the same process).
import app.db as db_module

db_module.engine = create_engine(get_settings().database_url, pool_pre_ping=True)
db_module.SessionLocal = sessionmaker(
    bind=db_module.engine, autoflush=False, autocommit=False
)

engine = db_module.engine
TestingSessionLocal = db_module.SessionLocal


@pytest.fixture(scope="session", autouse=True)
def prepare_database() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        seed_reference_data(db)
    finally:
        db.close()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def clean_medication_requests() -> None:
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM medication_requests"))
    yield


@pytest.fixture
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
