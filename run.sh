#!/usr/bin/env bash
# Starts backend (8000) and frontend (5173). Ctrl+C stops both.
cd "$(dirname "$0")"
[ -d backend/.venv ] || { python3 -m venv backend/.venv && backend/.venv/bin/pip install -q -r backend/requirements.txt; }
[ -d frontend/node_modules ] || (cd frontend && npm install)
trap 'kill 0' EXIT
(cd backend && .venv/bin/uvicorn app.main:app --port 8000) &
(cd frontend && npm run dev -- --port 5173 --host 127.0.0.1) &
sleep 4; open http://127.0.0.1:5173 2>/dev/null
wait
