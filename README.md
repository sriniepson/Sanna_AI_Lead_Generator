# Sanna AI Lead Generator

Internal AI lead generation & sales automation MVP for Sanna Innovations. Plan: [docs/implementation_plan.md](docs/implementation_plan.md).

## Run locally
```bash
# Backend (http://localhost:8000)
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8000

# Frontend (http://localhost:5173)
cd frontend && npm install && npm run dev
```
Copy `.env.example` to `.env` for configuration. Never commit secrets.

## Status
- [x] Day 1: schema, OpenStreetMap discovery agent, dedup, dashboard shell + discovery drawer
- [x] Research, scoring, outreach agents, export, run reports, spend guard, handover docs ([docs/handover.md](docs/handover.md))

## Always-on (macOS)
The backend serves the built dashboard on one port. After `cd frontend && npm run build`, install the service:
```bash
cp deploy/com.sanna.leads.plist ~/Library/LaunchAgents/ && launchctl load ~/Library/LaunchAgents/com.sanna.leads.plist
```
Dashboard: http://127.0.0.1:8000 · restarts automatically on crash and at login · logs in `logs/server.log`.
Stop: `launchctl unload ~/Library/LaunchAgents/com.sanna.leads.plist`.
