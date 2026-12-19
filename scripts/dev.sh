#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "[NEXUS.OS] Created .env from .env.example."
fi

echo "[NEXUS.OS] Applying database migrations..."
(cd apps/api && uv run alembic upgrade head)

echo "[NEXUS.OS] Starting API (8000) and Web UI (5173)..."
(cd apps/api && uv run uvicorn nexus_api.main:app --reload --port 8000) &
API_PID=$!
(cd apps/web && npm run dev) &
WEB_PID=$!

trap 'kill $API_PID $WEB_PID 2>/dev/null || true' EXIT
wait
