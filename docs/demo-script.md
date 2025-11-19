# Demo Script

1. **Bootstrap**
   - `uvicorn app.main:app --reload`
   - `npm run dev --prefix frontend`
   - Show `/healthz` returning `{status:"ok"}` and `/metrics` with basic counters.

2. **Sign-up & API key**
   - `curl -X POST http://localhost:8000/auth/signup -d '{"email":"demo@lab.io","password":"supersecret"}' -H 'Content-Type: application/json'`.
   - Copy the returned `key`.

3. **Define environment**
   - `curl -X POST /environments` with body:
     ```json
     {
       "name": "ubuntu-lab",
       "image": "ubuntu:22.04",
       "config": {"ports":[8080], "env":{"MODE":"demo"}, "mounts":[]},
       "resources": {"cpu_millis": 500, "memory_mb": 512},
       "secrets": {"API_TOKEN": "demo-token"}
     }
     ```
   - Note the returned `environment_version_id`.

4. **Create sandbox**
   - `curl -X POST /sandboxes` with `{ "environment_version_id": "...", "name": "demo-sbx" }`.
   - Show response `phase: provisioning`.
   - Poll `/sandboxes` to watch phase switch to `ready`; inspect `/sandboxes/{id}/events`.

5. **Observer UI**
   - Open `http://localhost:5173`, paste API key.
   - Highlight stats row, filter dropdown, list of sandboxes.
   - Select `demo-sbx`, show endpoints, events timeline, live logs ticking every ~600ms.

6. **Lifecycle controls**
   - Use UI buttons to `Restart`, show logs reflect restart.
   - Click `Replicate` to create `demo-sbx-copy` and show it appears/streams logs.
   - Show auto-refresh and WebSocket streaming.

7. **Operational guardrails**
   - Trigger rate limit quickly (loop `curl /sandboxes`), show `429`.
   - Point to `/metrics` for Prom counters, mention TTL (set `ttl_minutes` small and watch destroying/destroyed events).

8. **Wrap-up**
   - Summarize what’s real (auth, secrets, lifecycle, logs) vs simulated (runtime).
   - Mention next steps (real runner integration, per-sandbox metrics).

