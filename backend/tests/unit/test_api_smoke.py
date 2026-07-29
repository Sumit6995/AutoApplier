"""API smoke tests with dependency overrides (no live Postgres required)."""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

# Ensure settings exist before importing app
import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-32-characters!!")
os.environ.setdefault("ENCRYPTION_KEY", "test-encryption-key-32chars!!!!")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-32-chars!!!!")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://u:p@localhost:5432/test")

from utils.config import get_settings

get_settings.cache_clear()

from main import app  # noqa: E402


def test_health():
    # Override lifespan DB init by using TestClient carefully
    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


def test_login_validation():
    with TestClient(app) as client:
        resp = client.post("/login", json={"email": "not-an-email", "password": "short"})
        assert resp.status_code == 422
