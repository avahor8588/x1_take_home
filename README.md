# Sandbox Control Plane (Tiny Slice)

Spin up isolated sandboxes from immutable environment definitions, control lifecycle via API keys, and monitor everything from a lightweight observer UI.

## Highlights

- **Auth & Tenancy:** email signup → first API key, unlimited additional keys with rotate/revoke. All requests require `X-API-Key` and are isolated per user.
- **Environment management:** immutable environment versions (image + config + resource caps). Secret bundles are encrypted at rest with Fernet and never echoed back.
- **Sandbox lifecycle:** create/start/stop/restart/destroy with idempotent tokens, TTL auto-cleanup, replication endpoint, per-user active quota + rate limits.
- **Status & logs:** phase timestamps, endpoints, audit trail, historical logs + live WebSocket streaming. Request/response metrics exposed via `/metrics`.
- **Observer UI:** React dashboard to paste an API key, filter sandboxes, trigger lifecycle actions, and watch live logs/events.
- **Operational guardrails:** request logging, Prometheus counters, health/readiness probes, per-minute rate limiter, default resource caps.

> **What’s real vs simulated?**  
> - API, auth, secrets, persistence, quotas, log/event storage, rate limiting, replication, TTL watcher, and WebSocket streaming are real.  
> - The “sandbox runtime” is simulated by the orchestrator (no actual OCI runtime). It generates deterministic logs/endpoints to illustrate lifecycle transitions. Swapping in a real runner would happen inside `SandboxOrchestrator`.

## Architecture

| Layer | Stack | Notes |
| --- | --- | --- |
| API | FastAPI + SQLModel + SQLite (aiosqlite) | Async, request logging middleware, Prometheus metrics, `/healthz`, `/readyz`. |
| Security | Bcrypt for creds + API keys, Fernet secrets | API keys hashed; secrets encrypted per environment version. |
| Control plane | `SandboxOrchestrator` | Simulates provisioning, handles actions, TTL cleanup, pushes logs to DB + WebSocket listeners. |
| Observability | starlette-exporter, structured logs | Request duration header, `/metrics`, sandbox events/logs tables. |
| UI | Vite + React + TS | Stores API key locally, polls `/sandboxes`, streams logs, shows events/actions. |

## Getting Started

### Prereqs
- Python 3.10+
- Node 20.19+ (Vite warns on earlier versions)

### Backend
```bash
cd backend
cp env.example .env
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Key endpoints:
- `POST /auth/signup` → returns first API key
- `GET/POST /auth/keys` for key rotation
- `POST /environments` → define environment + version
- `POST /sandboxes` → create from `environment_version_id`
- `POST /sandboxes/{id}/actions` → start/stop/restart/destroy (`X-Idempotency-Key` optional)
- `POST /sandboxes/{id}/replicate`
- `GET /sandboxes/{id}/logs` + WebSocket `/logs/stream`
- `/metrics`, `/healthz`, `/readyz`

### Frontend
```bash
cd frontend
cp .env.example .env.local # optional; defaults to http://localhost:8000
npm install
npm run dev
```

Environment variable:
- `VITE_API_BASE_URL` (default `http://localhost:8000`)

### Tests
```bash
source backend/.venv/bin/activate
pytest backend/tests/test_api.py
npm run build --prefix frontend
```

## Demo Script (also in `docs/demo-script.md`)
1. `POST /auth/signup` to create a user + API key.
2. `POST /environments` with image/config/secrets to mint version `v1`.
3. `POST /sandboxes` referencing that version (optionally send `X-Idempotency-Key`).
4. Watch `/sandboxes/{id}` phases progress to `ready`, inspect `/sandboxes/{id}/events` + `/logs`.
5. From the UI, paste the API key, observe list + stats. Show filters, select sandbox, stream logs, trigger lifecycle actions, and hit “Replicate” to clone spec.
6. Demonstrate observability: `curl /metrics`, `GET /healthz`, inspect request logs with latency.

A short screen recording walking through those steps satisfies the video requirement.

## Security & Isolation Notes
- API scoped by tenant; quota + rate limiter block abuse.
- Secrets encrypted using project-level Fernet key; only decrypted inside orchestrator flow (not yet forwarded to runtimes because execution is simulated).
- Sandboxes default to conservative CPU/Memory and TTL (60m) to reduce noisy neighbors.
- No host mounts by default; service rejects mount config unless provided explicitly.
- Logs redacted from secrets (we never log config/secrets payloads).
- Network exposure is explicit via the `config.ports` definition; UI surfaces endpoints for operators.

## Trade-offs & Next Steps
- **Runtime fidelity:** Containers are simulated. Next step is to integrate with containerd/Firecracker via an agent and surface real process metrics (CPU/RAM).
- **Multi-node scheduling:** Today everything is single-node SQLite. Next, introduce a message queue + worker pool and move to Postgres for HA.
- **Secrets usage:** Secrets are encrypted-at-rest but not yet injected into sandboxes (because no real runtime). Hook into the orchestrator once a runner exists.
- **Performance story:** Adds Prometheus counters but no dedicated latency SLO tracking; would add histogram metrics + tracing next.
- **SSH / streaming:** Currently limited to log streaming. Adding SSH/web-RTC console is on the bonus list.

## Repo Guide
- `backend/app/` – FastAPI app, models, services
- `backend/tests/` – async API smoke test covering signup → env → sandbox flow
- `frontend/` – Vite React dashboard
- `docs/demo-script.md` – step-by-step script for the video walkthrough

