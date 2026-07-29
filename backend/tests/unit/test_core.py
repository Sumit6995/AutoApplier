# Unit tests for matching heuristics, parser, and JWT helpers.

import pytest

from services.job_parser import JobParserService
from services.matching_service import MatchingService
from utils.jwt import create_access_token, decode_token, hash_password, verify_password
from utils.security import decrypt_secret, encrypt_secret


def test_password_hash_roundtrip():
    hashed = hash_password("SecurePass123!")
    assert verify_password("SecurePass123!", hashed)
    assert not verify_password("wrong", hashed)


def test_jwt_roundtrip(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-32-characters!!")
    monkeypatch.setenv("ENCRYPTION_KEY", "test-encryption-key-32chars!!!!")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-key-32-chars!!!!")
    from utils.config import get_settings

    get_settings.cache_clear()
    token = create_access_token("user-123", {"email": "a@b.com"})
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert payload["type"] == "access"
    get_settings.cache_clear()


def test_encrypt_decrypt(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-32-characters!!")
    monkeypatch.setenv("ENCRYPTION_KEY", "test-encryption-key-32chars!!!!")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-key-32-chars!!!!")
    from utils.config import get_settings

    get_settings.cache_clear()
    cipher = encrypt_secret("portal-password")
    assert cipher != "portal-password"
    assert decrypt_secret(cipher) == "portal-password"
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_job_parser_heuristic():
    parser = JobParserService()
    # Force heuristic by empty AI
    result = parser._heuristic_parse(
        "Looking for Python FastAPI engineer. Remote. 3-5 years. Skills: docker, postgresql.",
        {"title": "Backend Engineer", "company": "Acme"},
    )
    assert result["company"] == "Acme"
    assert result["work_mode"] == "remote"
    assert "python" in result["required_skills"]
    assert result["experience_min"] == 3.0


def test_heuristic_match_skills():
    svc = MatchingService.__new__(MatchingService)
    result = svc._heuristic_match(
        "Experienced in Python, FastAPI, Docker and PostgreSQL.",
        ["Python", "Kubernetes", "FastAPI"],
    )
    assert result["match_score"] == pytest.approx(66.7, abs=0.1)
    assert "Kubernetes" in result["missing_skills"]
    assert "Python" in result["skill_gap_analysis"]["matched_skills"]
