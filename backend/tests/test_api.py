import os
import sys
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_sandbox.db"

from app.core.config import get_settings  # noqa E402

get_settings.cache_clear()

from app.db import init_db  # noqa E402
from app.main import app  # noqa E402


@pytest_asyncio.fixture(scope="module", autouse=True)
async def setup_db():
    db_file = Path("test_sandbox.db")
    if db_file.exists():
        db_file.unlink()
    await init_db()
    yield


@pytest.mark.asyncio
async def test_signup_create_environment_and_sandbox(tmp_path):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/auth/signup", json={"email": "user@example.com", "password": "secret123"}
        )
        assert resp.status_code == 201
        api_key = resp.json()["key"]

        env_payload = {
            "name": "demo",
            "description": "test env",
            "image": "ubuntu:22.04",
            "config": {"ports": [8080], "env": {"MODE": "demo"}, "mounts": []},
            "resources": {"cpu_millis": 250, "memory_mb": 256},
            "secrets": {"API_TOKEN": "value"},
        }
        env_resp = await client.post(
            "/environments",
            json=env_payload,
            headers={"X-API-Key": api_key},
        )
        assert env_resp.status_code == 201
        env_data = env_resp.json()
        version_id = env_data["versions"][0]["id"]

        sandbox_payload = {
            "environment_version_id": version_id,
            "name": "runner-1",
            "ttl_minutes": 30,
        }
        sandbox_resp = await client.post(
            "/sandboxes",
            json=sandbox_payload,
            headers={"X-API-Key": api_key},
        )
        assert sandbox_resp.status_code == 201
        sandbox_id = sandbox_resp.json()["id"]

        list_resp = await client.get(
            "/sandboxes", headers={"X-API-Key": api_key}
        )
        assert list_resp.status_code == 200
        assert any(sb["id"] == sandbox_id for sb in list_resp.json())

