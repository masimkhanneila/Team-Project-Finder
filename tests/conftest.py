"""Isolated integration tests: NEVER use the application/production database."""
import os
from pathlib import Path
import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from fastapi.testclient import TestClient

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-key-should-be-at-least-thirty-two-characters")
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://notused:notused@localhost:5432/teamfinder")

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app import models  # noqa: E402,F401


@pytest.fixture(scope="session")
def test_engine():
    raw_url = os.environ.get("TEST_DATABASE_URL")
    if not raw_url:
        pytest.fail("TEST_DATABASE_URL is required: create a separate PostgreSQL database named teamfinder_test")
    url = make_url(raw_url)
    if url.get_backend_name() != "postgresql" or not (url.database or "").endswith("_test"):
        pytest.fail("Refusing destructive tests: TEST_DATABASE_URL must point to PostgreSQL *_test database")
    if raw_url == os.environ.get("DATABASE_URL"):
        pytest.fail("TEST_DATABASE_URL must differ from DATABASE_URL")
    engine = create_engine(raw_url, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture
def client(test_engine):
    # Drop only the dedicated *_test database tables before and after each test.
    Base.metadata.drop_all(test_engine)
    Base.metadata.create_all(test_engine)
    SessionForTest = sessionmaker(bind=test_engine, expire_on_commit=False)

    def override_db():
        with SessionForTest() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(test_engine)


def signup(client, name, email):
    r = client.post("/api/auth/register", json={"full_name": name, "email": email, "password": "SafeDemoPass123!"})
    assert r.status_code == 201, r.text
    return r.json()


def login(client, email):
    r = client.post("/api/auth/login", json={"email": email, "password": "SafeDemoPass123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture
def accounts(client):
    signup(client, "Alex Morgan", "alex@example.com")
    signup(client, "Jamie Chen", "jamie@example.com")
    signup(client, "Taylor Rivera", "taylor@example.com")
    return (login(client, "alex@example.com"), login(client, "jamie@example.com"), login(client, "taylor@example.com"))


def create_project(client, headers, size=3):
    r = client.post("/api/projects", headers=headers, json={
        "title": "Campus Study Tool", "description": "A planning application for university teams.",
        "skills_required": "Python, HTML, CSS", "category": "Technology", "team_size": size
    })
    assert r.status_code == 201, r.text
    return r.json()
