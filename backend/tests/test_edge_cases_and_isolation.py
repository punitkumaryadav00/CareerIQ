"""Security, isolation, missing-key, DB failure, and AI fallback tests."""
from __future__ import annotations

import os
from unittest.mock import patch

import pytest

fastapi_testclient = pytest.importorskip("fastapi.testclient")
TestClient = fastapi_testclient.TestClient

from app.ai.llm_provider import LLMProviderInterface
from app.core.config import get_settings
from app.core.rate_limit import SlidingWindowRateLimiter
from app.database.mongo import DatabaseManager
from app.services.job_ingestion import fetch_adzuna_jobs


def test_missing_api_keys_and_llm_consent_guard():
    provider = LLMProviderInterface()
    # Without consent or keys, external call must safely return None (no data leakage)
    assert provider.generate_text("hello", allow_external=True, user_consented=False) is None
    with patch.dict(os.environ, {"LLM_PROVIDER": "gemini", "GEMINI_API_KEY": "", "OPENAI_API_KEY": ""}):
        get_settings.cache_clear()
        status = provider.status()
        assert status["effective_provider"] == "local"
        assert provider.generate_text("hello", allow_external=True, user_consented=True) is None
    get_settings.cache_clear()

    # Adzuna raises clean error when credentials missing
    with patch.dict(os.environ, {"ADZUNA_APP_ID": "", "ADZUNA_APP_KEY": ""}):
        get_settings.cache_clear()
        with pytest.raises(RuntimeError, match="Adzuna credentials"):
            fetch_adzuna_jobs("python", 5)
    get_settings.cache_clear()


def test_database_connection_failure_without_fallback():
    mgr = DatabaseManager()
    with patch.dict(
        os.environ,
        {
            "ALLOW_LOCAL_MONGO_FALLBACK": "false",
            "MONGODB_URI": "mongodb://127.0.0.1:1",
        },
    ):
        get_settings.cache_clear()
        with pytest.raises(RuntimeError):
            mgr.connect(force_local=False)
    get_settings.cache_clear()


def test_ai_external_llm_failure_falls_back_gracefully():
    provider = LLMProviderInterface()
    with patch.dict(os.environ, {"LLM_PROVIDER": "openai", "OPENAI_API_KEY": "sk-invalid-test-key"}):
        get_settings.cache_clear()
        with patch("app.ai.llm_provider.httpx.post", side_effect=ConnectionError("upstream down")):
            res = provider.generate_text("test prompt", allow_external=True, user_consented=True)
            assert res is None
    get_settings.cache_clear()


def test_sliding_window_rate_limiter():
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    assert limiter.allow("ip-1")[0] is True
    assert limiter.allow("ip-1")[0] is True
    allowed, retry_after = limiter.allow("ip-1")
    assert allowed is False and retry_after >= 1


def test_cross_user_isolation_and_invalid_input(isolated_db):
    from app.main import create_app

    app = create_app()
    with TestClient(app) as client:
        # Invalid registration payload -> 422
        bad = client.post(
            "/api/auth/register",
            json={"full_name": "X", "email": "not-an-email", "password": "weak"},
        )
        assert bad.status_code == 422
        assert bad.json()["success"] is False

        # Register User A and User B
        a_reg = client.post(
            "/api/auth/register",
            json={"full_name": "Alice A", "email": "alice.iso@example.com", "password": "Password123", "user_category": "student"},
        )
        b_reg = client.post(
            "/api/auth/register",
            json={"full_name": "Bob B", "email": "bob.iso@example.com", "password": "Password123", "user_category": "experienced"},
        )
        h_a = {"Authorization": f"Bearer {a_reg.json()['data']['access_token']}"}
        h_b = {"Authorization": f"Bearer {b_reg.json()['data']['access_token']}"}

        # User A creates an application & uploads a TXT resume
        app_a = client.post(
            "/api/applications",
            headers=h_a,
            json={"job_title": "Private Role", "company_name": "Secret Co", "status": "Applied"},
        )
        app_id = app_a.json()["data"]["id"]
        up_a = client.post(
            "/api/resume/upload",
            headers=h_a,
            files={"file": ("alice.txt", b"Alice A\nalice@example.com | (555) 111-2222\nSkills\nPython, React, FastAPI, SQL, Docker\nEducation\nB.S. CS 2025\nProjects\nWeb app serving 100+ users.", "text/plain")},
        )
        assert up_a.status_code == 201
        res_id = up_a.json()["data"]["id"]

        # Invalid file upload -> 422
        bad_up = client.post(
            "/api/resume/upload",
            headers=h_a,
            files={"file": ("fake.pdf", b"not-a-pdf-header", "application/pdf")},
        )
        assert bad_up.status_code == 422

        # User B MUST NOT read/modify/delete User A's resources
        assert client.get(f"/api/resume/{res_id}", headers=h_b).status_code == 404
        assert client.delete(f"/api/resume/{res_id}", headers=h_b).status_code == 404
        assert client.patch(f"/api/applications/{app_id}", headers=h_b, json={"status": "Rejected"}).status_code == 404
        assert client.delete(f"/api/applications/{app_id}", headers=h_b).status_code == 404

        # Login as demo admin and verify candidate ranking endpoint
        admin_login = client.post(
            "/api/auth/login",
            json={"email": "admin@careeriq.dev", "password": os.getenv("DEMO_ADMIN_PASSWORD", "AdminDemo!2026")},
        )
        assert admin_login.status_code == 200
        h_admin = {"Authorization": f"Bearer {admin_login.json()['data']['access_token']}"}
        first_job_id = client.get("/api/jobs").json()["data"]["items"][0]["id"]
        # Non-admin denied candidate ranking
        assert client.post("/api/matching/rank-candidates", headers=h_a, json={"job_id": first_job_id}).status_code == 403
        # Admin allowed candidate ranking
        rc = client.post("/api/matching/rank-candidates", headers=h_admin, json={"job_id": first_job_id})
        assert rc.status_code == 200
        assert len(rc.json()["data"]["candidates"]) >= 2
