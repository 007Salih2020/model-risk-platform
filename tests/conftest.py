"""Shared pytest fixtures — SQLite in-memory, no Postgres needed."""
import os

# Override DATABASE_URL before any src imports
os.environ["DATABASE_URL"] = "sqlite:///./test.db"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.db.base import Base
from src.db.session import get_db
from src.main import app

TEST_DB_URL = "sqlite:///./test.db"

engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    """Create all tables before each test, drop after."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db(setup_db):
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(setup_db):
    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def sample_system_payload():
    return {
        "name": "DevOps Release Copilot",
        "system_type": "agentic_workflow",
        "version": "2.1.0",
        "business_owner": "Jane Smith",
        "technical_owner": "John Doe",
        "purpose": "Summarize deployment risk, propose rollout plans, and assist release managers during production changes",
        "business_unit": "Platform Engineering",
        "model_provider": "Azure OpenAI",
        "model_name": "gpt-4.1",
        "deployment_pattern": "human-in-loop",
        "details": {
            "training_data_summary": "Release histories, incident postmortems, runbooks, and deployment metadata",
            "human_oversight_method": "Release manager approves every recommended production action",
            "fallback_procedure": "Manual release checklist and rollback playbook if the assistant is unavailable",
            "monitoring_notes": "Deployment and recommendation quality monitored via observability dashboards",
            "privacy_notes": "No customer PII is required for normal operation",
            "security_notes": "Reads CI/CD metadata via least-privilege service identity",
        },
    }
