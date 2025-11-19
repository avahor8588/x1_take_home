# Submission Checklist

## ✅ What's Ready

1. **Code Repository**
   - ✅ Backend API (FastAPI) with all required endpoints
   - ✅ Frontend UI (React + Vite)
   - ✅ Tests (`backend/tests/test_api.py`)
   - ✅ README with architecture, setup, and trade-offs
   - ✅ Demo script (`docs/demo-script.md`)

2. **Features Implemented**
   - ✅ Auth & tenancy (signup, API keys, isolation)
   - ✅ Environment definition with versioning
   - ✅ Sandbox lifecycle (create/start/stop/restart/destroy)
   - ✅ Status & logs (phases, events, WebSocket streaming)
   - ✅ Replication endpoint
   - ✅ Secrets management (encrypted at rest)
   - ✅ Observer UI (list, filter, detail view, live logs)
   - ✅ Operational guardrails (quotas, rate limits, health checks)
   - ✅ Observability (`/metrics`, request logging)

## 📹 What You Need to Do

### Record Demo Video (5-10 minutes)

Follow `docs/demo-script.md` and show:

1. **Backend Setup** (30s)
   - Start backend: `uvicorn app.main:app --reload`
   - Show `/healthz` and `/metrics` endpoints

2. **Signup & API Key** (1 min)
   - `curl POST /auth/signup` with email/password
   - Copy the returned API key

3. **Create Environment** (1 min)
   - `curl POST /environments` with image/config/secrets
   - Show the version ID in response

4. **Create & Watch Sandbox** (2 min)
   - `curl POST /sandboxes` with environment_version_id
   - Show phase transitions (provisioning → ready)
   - Check `/sandboxes/{id}/events` and `/logs`

5. **UI Walkthrough** (3-4 min)
   - Open `http://localhost:5173`
   - Paste API key, show sandbox list
   - Select sandbox, show:
     - Status badge, endpoints
     - Events timeline
     - **Live log streaming** (should update every ~600ms)
   - Trigger actions: Restart, Replicate
   - Show filters and stats

6. **Operational Features** (1 min)
   - Show rate limiting (trigger 429)
   - Point to `/metrics` endpoint
   - Mention TTL auto-cleanup

7. **Wrap-up** (30s)
   - Summarize: "Real auth, secrets, lifecycle, logs; simulated runtime"
   - Mention next steps (real runner integration)

### Video Tips
- Use screen recording (QuickTime, OBS, or similar)
- Narrate what you're doing
- Keep it concise but complete
- Show the UI live logs streaming (this is important!)

## 📦 Final Submission

1. **Repository**
   - Ensure all code is committed
   - Verify README is complete
   - Make sure tests pass: `pytest backend/tests/test_api.py`

2. **Demo Video**
   - Record following the script above
   - Upload to YouTube (unlisted) or similar
   - Include link in submission or README

3. **Optional: Quick Test Run**
   ```bash
   # Backend
   cd backend && source .venv/bin/activate
   pytest tests/test_api.py
   
   # Frontend
   cd frontend && npm run build
   ```

## 📝 Submission Format

You can submit:
- GitHub repo link (public or private with access)
- Or zip file with the repo
- Include demo video link in README or submission notes

---

**You're ready!** The code is complete. Just record the demo video and you're done. 🎬

