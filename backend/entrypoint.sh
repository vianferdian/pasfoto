#!/usr/bin/env bash
set -euo pipefail

# Unduh & cache model AI sekali saja jika belum ada di volume cache
python scripts/download_models.py

exec uvicorn app.main:app --host "${BACKEND_HOST:-0.0.0.0}" --port "${BACKEND_PORT:-8000}"
