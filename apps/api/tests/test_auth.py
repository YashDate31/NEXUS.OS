"""Authentication, token rotation, session management, and cross-user isolation tests."""

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from tests.fakes import InMemoryAuditRepo, InMemoryAuthRepo

from nexus_api.main import create_app
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import (
    get_audit_service,
    get_auth_repository,
)


def build_test_app() -> tuple[FastAPI, InMemoryAuthRepo, InMemoryAuditRepo]:
    app = create_app()
    auth_repo = InMemoryAuthRepo()
    audit_repo = InMemoryAuditRepo()
    audit_svc = AuditService(audit_repo)

    app.dependency_overrides[get_auth_repository] = lambda: auth_repo
    app.dependency_overrides[get_audit_service] = lambda: audit_svc
    return app, auth_repo, audit_repo


async def test_register_login_refresh_logout_and_isolation() -> None:
    app, _repo, audit_repo = build_test_app()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Register User A
        r_reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "alice@nexus.os",
                "username": "alice",
                "password": "StrongPassword123!",
                "display_name": "Alice Vance",
            },
        )
        assert r_reg.status_code == 201
        tokens_a = r_reg.json()
        assert tokens_a["user"]["username"] == "alice"

        # 2. Duplicate email / username blocked
        r_dup = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "alice@nexus.os",
                "username": "alice2",
                "password": "StrongPassword123!",
                "display_name": "Dup",
            },
        )
        assert r_dup.status_code == 409

        # 3. Unauthenticated /me rejected
        r_unauth = await client.get("/api/v1/auth/me")
        assert r_unauth.status_code == 401

        # 4. Authenticated /me succeeds
        r_me = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {tokens_a['access_token']}"},
        )
        assert r_me.status_code == 200
        assert r_me.json()["email"] == "alice@nexus.os"

        # 5. Refresh rotates token and invalidates old refresh token
        r_ref = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens_a["refresh_token"]},
        )
        assert r_ref.status_code == 200
        rotated = r_ref.json()
        assert rotated["refresh_token"] != tokens_a["refresh_token"]

        r_reuse = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens_a["refresh_token"]},
        )
        assert r_reuse.status_code == 401

        # 6. Register User B and verify cross-user session revocation isolation
        r_reg_b = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "bob@nexus.os",
                "username": "bob",
                "password": "StrongPassword123!",
                "display_name": "Bob Stone",
            },
        )
        assert r_reg_b.status_code == 201
        tokens_b = r_reg_b.json()

        sessions_a = (
            await client.get(
                "/api/v1/auth/sessions",
                headers={"Authorization": f"Bearer {rotated['access_token']}"},
            )
        ).json()
        assert len(sessions_a) == 1
        session_a_id = sessions_a[0]["id"]

        r_cross = await client.delete(
            f"/api/v1/auth/sessions/{session_a_id}",
            headers={"Authorization": f"Bearer {tokens_b['access_token']}"},
        )
        assert r_cross.status_code == 404

        # 7. Logout revokes active session immediately
        r_logout = await client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {rotated['access_token']}"},
        )
        assert r_logout.status_code == 204

        r_after_logout = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {rotated['access_token']}"},
        )
        assert r_after_logout.status_code == 401
        assert len(audit_repo.logs) >= 3
