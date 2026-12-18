"""Local and pluggable file storage backend + semantic text chunker for Data Vault."""

from pathlib import Path
from uuid import uuid4

from nexus_api.core.config import get_settings


class LocalStorageBackend:
    """Stores uploaded documents outside web root using randomized UUID keys."""

    def __init__(self, base_path: str | None = None) -> None:
        root = base_path or get_settings().storage_local_path
        self._base = Path(root).resolve()
        self._base.mkdir(parents=True, exist_ok=True)

    def save(self, *, user_id: str, extension: str, data: bytes) -> str:
        safe_ext = extension if extension.startswith(".") else f".{extension}"
        key = f"{user_id}/{uuid4().hex}{safe_ext.lower()}"
        target = (self._base / key).resolve()
        if not str(target).startswith(str(self._base)):
            raise ValueError("Invalid storage target path.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return key

    def read(self, storage_key: str) -> bytes:
        target = (self._base / storage_key).resolve()
        if not str(target).startswith(str(self._base)):
            raise ValueError("Invalid storage key.")
        return target.read_bytes()

    def delete(self, storage_key: str) -> None:
        target = (self._base / storage_key).resolve()
        if str(target).startswith(str(self._base)) and target.exists():
            target.unlink()


def chunk_text(text: str, *, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    """Split document text into overlapping chunks preserving word boundaries."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        if end < len(cleaned):
            space_idx = cleaned.rfind(" ", start, end)
            if space_idx > start + chunk_size // 2:
                end = space_idx
        part = cleaned[start:end].strip()
        if part:
            chunks.append(part)
        if end >= len(cleaned):
            break
        start = max(end - overlap, start + 1)
    return chunks
