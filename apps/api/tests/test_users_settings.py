"""Tests for user profile, password change, encrypted settings, and activity feed."""

from uuid import UUID

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from nexus_api.main import create_app
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import (
    get_audit_service,
    get_auth_repository,
)
from nexus_api.modules.users.router import get_users_repository
from tests.fakes import InMemoryAuditRepo, InMemoryAuthRepo, InMemoryUsersRepo


def build_users_test_app() -> tuple[FastAPI, InMemoryAuthRepo]:
    app = create_app()
    auth_repo = InMemoryAuthRepo()
    users_repo = InMemoryUsersRepo(auth_repo)
    audit_svc = AuditService(InMemoryAuditRepo())

    app.dependency_overrides[get_auth_repository] = lambda: auth_repo
    app.dependency_overrides[get_users_repository] = lambda: users_repo
    app.dependency_overrides[get_audit_service] = lambda: audit_svc
    return app, auth_repo


async def test_profile_password_and_encrypted_settings() -> None:
    app, auth_repo = build_users_test_app()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "neo@nexus.os",
                "username": "neo",
                "password": "InitialPassword123!",
                "display_name": "Neo Anderson",
            },
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        user_id = UUID(reg.json()["user"]["id"])
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Profile update
        r_prof = await client.patch(
            "/api/v1/users/me/profile",
            headers=headers,
            json={"display_name": "Thomas Anderson", "bio": "Systems Architect", "timezone": "UTC"},
        )
        assert r_prof.status_code == 200
        assert r_prof.json()["display_name"] == "Thomas Anderson"

        # 2. Password change rejects wrong current password
        r_bad_pw = await client.post(
            "/api/v1/users/me/password",
            headers=headers,
            json={"current_password": "wrong", "new_password": "NewPassword456!"},
        )
        assert r_bad_pw.status_code == 400

        r_ok_pw = await client.post(
            "/api/v1/users/me/password",
            headers=headers,
            json={"current_password": "InitialPassword123!", "new_password": "NewPassword456!"},
        )
        assert r_ok_pw.status_code == 204

        r_login_new = await client.post(
            "/api/v1/auth/login",
            json={"identifier": "neo", "password": "NewPassword456!"},
        )
        assert r_login_new.status_code == 200

        # 3. Settings encrypts API key at rest & returns masked preview only
        raw_key = "sk-test-secret-99887766"
        r_set = await client.patch(
            "/api/v1/users/me/settings",
            headers=headers,
            json={
                "default_provider": "openai",
                "default_model": "gpt-4o-mini",
                "api_keys": {"openai": raw_key},
                "theme_prefs": {"accent_intensity": "high"},
            },
        )
        assert r_set.status_code == 200
        body = r_set.json()
        assert body["configured_api_keys"]["openai"] == "sk-t••••••7766"
        assert raw_key not in str(body)
        stored_cipher = auth_repo.settings[user_id].encrypted_api_keys["openai"]
        assert stored_cipher != raw_key

        # 4. Clearing API key removes it
        r_clear = await client.patch(
            "/api/v1/users/me/settings",
            headers=headers,
            json={"api_keys": {"openai": ""}},
        )
        assert r_clear.status_code == 200
        assert "openai" not in r_clear.json()["configured_api_keys"]

        # 5. Activity log records audit events
        r_act = await client.get("/api/v1/users/me/activity", headers=headers)
        assert r_act.status_code == 200
        actions = {item["action"] for item in r_act.json()}
        assert "user.profile.update" in actions
        assert "user.settings.update" in actions
