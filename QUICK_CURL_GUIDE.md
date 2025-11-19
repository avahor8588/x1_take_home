# Quick cURL Walkthrough Guide

## Prerequisites

1. **Start Backend:**
   ```bash
   cd backend
   source .venv/bin/activate
   uvicorn app.main:app --reload
   ```

2. **Install jq (for pretty JSON):**
   ```bash
   brew install jq  # macOS
   # or apt-get install jq  # Linux
   ```

## Complete Walkthrough

### 1. Signup & Get API Key

```bash
curl -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","password":"supersecret123"}' | jq '.'
```

**Save the `key` field from the response!** Example: `sbx_mHPtCmf0NepL_IVR4yPQNRDxMTSAQWEa8YJLKPi9g9U`

### 2. Create Environment

```bash
API_KEY="YOUR_API_KEY_HERE"

curl -X POST http://localhost:8000/environments \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "name": "ubuntu-lab",
    "description": "Demo Ubuntu environment",
    "image": "ubuntu:22.04",
    "config": {
      "ports": [8080, 3000],
      "env": {"MODE": "demo", "NODE_ENV": "development"},
      "mounts": []
    },
    "resources": {"cpu_millis": 500, "memory_mb": 512},
    "secrets": {"API_TOKEN": "demo-secret-token", "DB_PASSWORD": "secure-password"}
  }' | jq '.'
```

**Save the `versions[0].id` from the response!**

### 3. Create Sandbox

```bash
VERSION_ID="VERSION_ID_FROM_STEP_2"

curl -X POST http://localhost:8000/sandboxes \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -H "X-Idempotency-Key: demo-$(date +%s)" \
  -d "{
    \"environment_version_id\": \"$VERSION_ID\",
    \"name\": \"demo-sandbox\",
    \"ttl_minutes\": 60
  }" | jq '.'
```

**Save the `id` from the response!**

### 4. Check Sandbox Status

```bash
SANDBOX_ID="SANDBOX_ID_FROM_STEP_3"

curl -X GET http://localhost:8000/sandboxes/$SANDBOX_ID \
  -H "X-API-Key: $API_KEY" | jq '.'
```

Wait a few seconds and check again - phase should change from `provisioning` → `ready`

### 5. View Events

```bash
curl -X GET http://localhost:8000/sandboxes/$SANDBOX_ID/events \
  -H "X-API-Key: $API_KEY" | jq '.'
```

### 6. View Logs

```bash
curl -X GET "http://localhost:8000/sandboxes/$SANDBOX_ID/logs?limit=20" \
  -H "X-API-Key: $API_KEY" | jq '.'
```

### 7. List All Sandboxes

```bash
curl -X GET http://localhost:8000/sandboxes \
  -H "X-API-Key: $API_KEY" | jq '.'
```

### 8. Sandbox Actions

**Stop:**
```bash
curl -X POST http://localhost:8000/sandboxes/$SANDBOX_ID/actions \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"action": "stop"}' | jq '.'
```

**Restart:**
```bash
curl -X POST http://localhost:8000/sandboxes/$SANDBOX_ID/actions \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"action": "restart"}' | jq '.'
```

**Destroy:**
```bash
curl -X POST http://localhost:8000/sandboxes/$SANDBOX_ID/actions \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"action": "destroy"}' | jq '.'
```

### 9. Replicate Sandbox

```bash
curl -X POST http://localhost:8000/sandboxes/$SANDBOX_ID/replicate \
  -H "X-API-Key: $API_KEY" | jq '.'
```

### 10. Observability

**Health:**
```bash
curl http://localhost:8000/healthz | jq '.'
```

**Readiness:**
```bash
curl http://localhost:8000/readyz | jq '.'
```

**Metrics:**
```bash
curl http://localhost:8000/metrics
```

### 11. API Key Management

**List Keys:**
```bash
curl -X GET http://localhost:8000/auth/keys \
  -H "X-API-Key: $API_KEY" | jq '.'
```

**Create New Key:**
```bash
curl -X POST http://localhost:8000/auth/keys \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"name": "production-key"}' | jq '.'
```

## Automated Script

Or run the complete automated walkthrough:

```bash
./demo-walkthrough.sh
```

This script does all steps above automatically!

## Frontend UI

1. Start frontend: `cd frontend && npm run dev`
2. Open: http://localhost:5173
3. Paste your API key
4. View sandboxes, events, and live logs!

