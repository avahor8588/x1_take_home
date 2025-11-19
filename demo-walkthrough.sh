#!/bin/bash
# Complete Sandbox Platform Demo Walkthrough
# This script demonstrates the full flow from signup to sandbox management

set -e

API_BASE="http://localhost:8000"
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Sandbox Platform Demo Walkthrough ===${NC}\n"

# Step 1: Health Check
echo -e "${GREEN}Step 1: Health Check${NC}"
echo "Checking if backend is running..."
curl -s "$API_BASE/healthz" | jq '.' || echo "⚠️  Backend not running! Start with: uvicorn app.main:app --reload"
echo -e "\n"

# Step 2: Signup
echo -e "${GREEN}Step 2: User Signup${NC}"
echo "Creating user account..."
SIGNUP_RESPONSE=$(curl -s -X POST "$API_BASE/auth/signup" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "demo@example.com",
    "password": "supersecret123"
  }')

echo "$SIGNUP_RESPONSE" | jq '.'

API_KEY=$(echo "$SIGNUP_RESPONSE" | jq -r '.key')
if [ "$API_KEY" == "null" ] || [ -z "$API_KEY" ]; then
  echo "⚠️  Failed to get API key. User might already exist. Trying to get existing keys..."
  # If user exists, we'd need to login or list keys - for demo, just use a placeholder
  echo "Please use an existing API key or create a new user with different email"
  exit 1
fi

echo -e "\n${YELLOW}API Key: $API_KEY${NC}\n"
echo "Save this key! You'll need it for all subsequent requests."
echo -e "\n"

# Step 3: Create Environment
echo -e "${GREEN}Step 3: Create Environment${NC}"
echo "Defining an environment with image, config, resources, and secrets..."
ENV_RESPONSE=$(curl -s -X POST "$API_BASE/environments" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "name": "ubuntu-lab",
    "description": "Demo Ubuntu environment",
    "image": "ubuntu:22.04",
    "config": {
      "ports": [8080, 3000],
      "env": {
        "MODE": "demo",
        "NODE_ENV": "development"
      },
      "mounts": []
    },
    "resources": {
      "cpu_millis": 500,
      "memory_mb": 512
    },
    "secrets": {
      "API_TOKEN": "demo-secret-token-12345",
      "DB_PASSWORD": "secure-password"
    }
  }')

echo "$ENV_RESPONSE" | jq '.'

ENV_ID=$(echo "$ENV_RESPONSE" | jq -r '.id')
VERSION_ID=$(echo "$ENV_RESPONSE" | jq -r '.versions[0].id')

echo -e "\n${YELLOW}Environment ID: $ENV_ID${NC}"
echo -e "${YELLOW}Version ID: $VERSION_ID${NC}\n"

# Step 4: List Environments
echo -e "${GREEN}Step 4: List Environments${NC}"
curl -s -X GET "$API_BASE/environments" \
  -H "X-API-Key: $API_KEY" | jq '.'
echo -e "\n"

# Step 5: Create Sandbox
echo -e "${GREEN}Step 5: Create Sandbox${NC}"
echo "Creating sandbox from environment version..."
SANDBOX_RESPONSE=$(curl -s -X POST "$API_BASE/sandboxes" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -H "X-Idempotency-Key: demo-$(date +%s)" \
  -d "{
    \"environment_version_id\": \"$VERSION_ID\",
    \"name\": \"demo-sandbox\",
    \"ttl_minutes\": 60
  }")

echo "$SANDBOX_RESPONSE" | jq '.'

SANDBOX_ID=$(echo "$SANDBOX_RESPONSE" | jq -r '.id')
echo -e "\n${YELLOW}Sandbox ID: $SANDBOX_ID${NC}"
echo -e "${YELLOW}Initial Phase: $(echo "$SANDBOX_RESPONSE" | jq -r '.phase')${NC}\n"

# Step 6: Wait and Check Status
echo -e "${GREEN}Step 6: Monitor Sandbox Status${NC}"
echo "Waiting 3 seconds for provisioning to start..."
sleep 3

echo "Checking sandbox status..."
curl -s -X GET "$API_BASE/sandboxes/$SANDBOX_ID" \
  -H "X-API-Key: $API_KEY" | jq '.'
echo -e "\n"

# Step 7: Get Events
echo -e "${GREEN}Step 7: View Sandbox Events${NC}"
curl -s -X GET "$API_BASE/sandboxes/$SANDBOX_ID/events" \
  -H "X-API-Key: $API_KEY" | jq '.'
echo -e "\n"

# Step 8: Get Logs
echo -e "${GREEN}Step 8: View Sandbox Logs${NC}"
echo "Fetching recent logs..."
curl -s -X GET "$API_BASE/sandboxes/$SANDBOX_ID/logs?limit=10" \
  -H "X-API-Key: $API_KEY" | jq '.'
echo -e "\n"

# Step 9: List All Sandboxes
echo -e "${GREEN}Step 9: List All Sandboxes${NC}"
curl -s -X GET "$API_BASE/sandboxes" \
  -H "X-API-Key: $API_KEY" | jq '.'
echo -e "\n"

# Step 10: Sandbox Actions
echo -e "${GREEN}Step 10: Sandbox Lifecycle Actions${NC}"

echo "Stopping sandbox..."
curl -s -X POST "$API_BASE/sandboxes/$SANDBOX_ID/actions" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"action": "stop"}' | jq '.'

sleep 1

echo -e "\nRestarting sandbox..."
curl -s -X POST "$API_BASE/sandboxes/$SANDBOX_ID/actions" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"action": "restart"}' | jq '.'

sleep 2

echo -e "\nChecking status after restart..."
curl -s -X GET "$API_BASE/sandboxes/$SANDBOX_ID" \
  -H "X-API-Key: $API_KEY" | jq '.'
echo -e "\n"

# Step 11: Replicate Sandbox
echo -e "${GREEN}Step 11: Replicate Sandbox${NC}"
echo "Creating a copy of the sandbox..."
REPLICATE_RESPONSE=$(curl -s -X POST "$API_BASE/sandboxes/$SANDBOX_ID/replicate" \
  -H "X-API-Key: $API_KEY")

echo "$REPLICATE_RESPONSE" | jq '.'
CLONE_ID=$(echo "$REPLICATE_RESPONSE" | jq -r '.id')
echo -e "\n${YELLOW}Cloned Sandbox ID: $CLONE_ID${NC}\n"

# Step 12: Observability
echo -e "${GREEN}Step 12: Observability Endpoints${NC}"

echo "Health check:"
curl -s "$API_BASE/healthz" | jq '.'
echo -e "\n"

echo "Readiness check:"
curl -s "$API_BASE/readyz" | jq '.'
echo -e "\n"

echo "Metrics (first 20 lines):"
curl -s "$API_BASE/metrics" | head -20
echo -e "\n"

# Step 13: API Key Management
echo -e "${GREEN}Step 13: API Key Management${NC}"
echo "Listing all API keys..."
curl -s -X GET "$API_BASE/auth/keys" \
  -H "X-API-Key: $API_KEY" | jq '.'
echo -e "\n"

# Summary
echo -e "${BLUE}=== Demo Complete ===${NC}\n"
echo -e "${YELLOW}Summary:${NC}"
echo "  • User created with API key"
echo "  • Environment defined: $ENV_ID"
echo "  • Sandbox created: $SANDBOX_ID"
echo "  • Sandbox replicated: $CLONE_ID"
echo -e "\n"
echo -e "${YELLOW}Next Steps:${NC}"
echo "  1. Open frontend UI: http://localhost:5173"
echo "  2. Paste API key: $API_KEY"
echo "  3. View sandboxes, events, and live logs"
echo "  4. Use UI buttons to manage sandboxes"
echo -e "\n"
echo -e "${YELLOW}To clean up, destroy sandboxes:${NC}"
echo "  curl -X POST \"$API_BASE/sandboxes/$SANDBOX_ID/actions\" \\"
echo "    -H \"X-API-Key: $API_KEY\" \\"
echo "    -H \"Content-Type: application/json\" \\"
echo "    -d '{\"action\": \"destroy\"}'"
echo -e "\n"

