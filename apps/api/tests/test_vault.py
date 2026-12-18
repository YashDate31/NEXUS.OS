"""Tests for Data Vault secure uploads, parsers, search, Q&A, and cross-user isolation."""

from io import BytesIO
from pathlib import Path

from docx import Document as DocxBuilder
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from nexus_api.main import create_app
from nexus_api.modules.audit.service import AuditService
from nexus_api.modules.auth.dependencies import (
    get_audit_service,
    get_auth_repository,
)
from nexus_api.modules.vault.router import get_vault_repository, get_vault_service
from nexus_api.modules.vault.service import VaultService
from nexus_api.modules.vault.storage import LocalStorageBackend
from tests.fakes import InMemoryAuditRepo, InMemoryAuthRepo, InMemoryVaultRepo


def build_vault_test_app(tmp_path: Path) -> FastAPI:
    app = create_app()
    auth_repo = InMemoryAuthRepo()
    audit_svc = AuditService(InMemoryAuditRepo())
    vault_repo = InMemoryVaultRepo()
    storage = LocalStorageBackend(base_path=str(tmp_path))

    app.dependency_overrides[get_auth_repository] = lambda: auth_repo
    app.dependency_overrides[get_audit_service] = lambda: audit_svc
    app.dependency_overrides[get_vault_repository] = lambda: vault_repo
    app.dependency_overrides[get_vault_service] = lambda: VaultService(
        repo=vault_repo, audit=audit_svc, storage=storage
    )
    return app


async def test_vault_upload_parse_search_ask_and_isolation(tmp_path: Path) -> None:
    app = build_vault_test_app(tmp_path)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg_a = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "vaulta@nexus.os",
                "username": "vaulta",
                "password": "StrongPassword123!",
                "display_name": "Vault A",
            },
        )
        reg_b = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "vaultb@nexus.os",
                "username": "vaultb",
                "password": "StrongPassword123!",
                "display_name": "Vault B",
            },
        )
        headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
        headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

        # 1. Reject unsupported extension and invalid PDF magic bytes
        bad_ext = await client.post(
            "/api/v1/vault/documents",
            headers=headers_a,
            files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        )
        assert bad_ext.status_code == 400

        bad_pdf = await client.post(
            "/api/v1/vault/documents",
            headers=headers_a,
            files={"file": ("fake.pdf", b"not-a-pdf", "application/pdf")},
        )
        assert bad_pdf.status_code == 400

        # 2. Upload valid Markdown document
        md_res = await client.post(
            "/api/v1/vault/documents",
            headers=headers_a,
            data={"folder": "architecture"},
            files={
                "file": (
                    "nexus-spec.md",
                    b"# NEXUS Architecture\npgvector HNSW enables fast semantic search.",
                    "text/markdown",
                )
            },
        )
        assert md_res.status_code == 201
        doc_id = md_res.json()["id"]
        assert md_res.json()["status"] == "indexed"

        # 3. Upload valid DOCX built in memory
        docx_buf = BytesIO()
        docx = DocxBuilder()
        docx.add_paragraph("Automation Studio executes topological DAG workflows.")
        docx.save(docx_buf)
        docx_res = await client.post(
            "/api/v1/vault/documents",
            headers=headers_a,
            files={
                "file": (
                    "automation.docx",
                    docx_buf.getvalue(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )
        assert docx_res.status_code == 201
        assert docx_res.json()["status"] == "indexed"

        # 4. Preview, search, and AI Q&A with citations
        detail = await client.get(f"/api/v1/vault/documents/{doc_id}", headers=headers_a)
        assert detail.status_code == 200
        assert "pgvector HNSW" in detail.json()["preview_text"]

        search = await client.get("/api/v1/vault/search?q=topological", headers=headers_a)
        assert search.status_code == 200
        assert any("automation.docx" in c["title"] for c in search.json())

        ask = await client.post(
            f"/api/v1/vault/documents/{doc_id}/ask",
            headers=headers_a,
            json={"question": "What enables semantic search?"},
        )
        assert ask.status_code == 200
        assert len(ask.json()["citations"]) >= 1

        # 5. Cross-user isolation
        assert (
            await client.get(f"/api/v1/vault/documents/{doc_id}", headers=headers_b)
        ).status_code == 404
        assert (
            await client.post(
                f"/api/v1/vault/documents/{doc_id}/ask",
                headers=headers_b,
                json={"question": "leak?"},
            )
        ).status_code == 404
