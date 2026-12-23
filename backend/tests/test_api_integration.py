"""FastAPI HTTP integration tests (runs with pytest when fastapi + httpx are installed)."""
from __future__ import annotations

import pytest

fastapi_testclient = pytest.importorskip("fastapi.testclient")
TestClient = fastapi_testclient.TestClient


def test_auth_protected_and_admin_authorization_routes(isolated_db):
    from app.main import create_app

    app = create_app()
    with TestClient(app) as client:
        # Health check
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["data"]["status"] == "ok"

        # Unauthorized access blocked
        assert client.get("/api/dashboard/overview").status_code == 401
        assert client.get("/api/admin/users").status_code == 401

        # Register normal user
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Sam Tester",
                "email": "sam.tester@example.com",
                "password": "Password123",
                "user_category": "student",
            },
        )
        assert reg.status_code == 201
        user_token = reg.json()["data"]["access_token"]
        headers = {"Authorization": f"Bearer {user_token}"}

        # Normal user denied admin panel
        assert client.get("/api/admin/analytics", headers=headers).status_code == 403

        # User can browse jobs and track application
        jobs_res = client.get("/api/jobs/recommended", headers=headers)
        assert jobs_res.status_code == 200
        assert len(jobs_res.json()["data"]["items"]) > 0

        app_res = client.post(
            "/api/applications",
            headers=headers,
            json={"job_title": "SWE Intern", "company_name": "Demo Co", "status": "Applied"},
        )
        assert app_res.status_code == 201
        app_id = app_res.json()["data"]["id"]

        assert client.patch(f"/api/applications/{app_id}", headers=headers, json={"status": "Interview Scheduled"}).status_code == 200
        assert client.get("/api/dashboard/overview", headers=headers).json()["data"]["metrics"]["applied_jobs"] == 1
        assert client.delete(f"/api/applications/{app_id}", headers=headers).status_code == 200
