
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Note, Tag, User  # Ensure models are registered


TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "sqlite://",
)

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
    if TEST_DATABASE_URL.startswith("sqlite")
    else {},
    poolclass=StaticPool if TEST_DATABASE_URL == "sqlite://" else None,
)

TestingSessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


@pytest.fixture
def db():
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def create_user(client):
    def _create_user(email="test@example.com", password="password123"):
        response = client.post(
            "/auth/register",
            json={
                "email": email,
                "name": "Test User",
                "password": password,
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create_user


@pytest.fixture
def auth_headers(client, create_user):
    def _auth_headers(email="test@example.com", password="password123"):
        create_user(email=email, password=password)

        response = client.post(
            "/auth/login",
            data={
                "username": email,
                "password": password,
            },
        )

        assert response.status_code == 200, response.text

        token = response.json()["access_token"]

        return {"Authorization": f"Bearer {token}"}

    return _auth_headers
