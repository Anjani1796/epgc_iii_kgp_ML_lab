from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.auth import hash_password
from app.db.models import Base, User
from app.db.session import get_db
from app.main import app


@pytest.fixture()
def db_session(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    session.add_all(
        [
            User(
                username="admin",
                password_hash=hash_password("AdminDemo!234"),
                role="admin",
                access_groups="public,admin",
            ),
            User(
                username="analyst",
                password_hash=hash_password("AnalystDemo!234"),
                role="analyst",
                access_groups="public",
            ),
            User(
                username="employee",
                password_hash=hash_password("EmployeeDemo!234"),
                role="employee",
                access_groups="public",
            ),
        ]
    )
    session.commit()

    def _override():
        try:
            yield session
        finally:
            pass

    app.dependency_overrides[get_db] = _override
    yield session
    app.dependency_overrides.clear()
    session.close()


@pytest.fixture()
def client(db_session):
    with TestClient(app) as c:
        yield c


def auth_header(client: TestClient, username: str, password: str) -> dict:
    resp = client.post("/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
