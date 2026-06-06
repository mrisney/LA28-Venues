#!/usr/bin/env bash
# Local dev launcher: starts the transit routing service + a static file server.
# (Production uses Apache + systemd instead — see deploy/.)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

JAVA_HOME="${JAVA_HOME:-/opt/homebrew/opt/openjdk@21}"
export JAVA_HOME

if [[ ! -x .venv/bin/uvicorn ]]; then
  echo "Missing .venv — run:  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"; exit 1
fi

echo "Starting transit service on :8001 (R5 network load ~30s)…"
.venv/bin/uvicorn service.transit_router:app --host 127.0.0.1 --port 8001 &
TRANSIT_PID=$!
trap 'kill $TRANSIT_PID 2>/dev/null || true' EXIT

echo
echo "  Frontend : http://localhost:8000/web/index.html"
echo "  Transit  : http://localhost:8001/docs"
echo "  (Ctrl-C to stop both)"
echo
.venv/bin/python -m http.server 8000
