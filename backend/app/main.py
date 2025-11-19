import logging
import time
from typing import Callable

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette_exporter import PrometheusMiddleware, handle_metrics

from .api.routes_auth import router as auth_router
from .api.routes_environments import router as env_router
from .api.routes_sandboxes import router as sandbox_router
from .core.config import get_settings
from .db import init_db
from .services import orchestrator

logger = logging.getLogger("sandboxes")
logging.basicConfig(level=logging.INFO)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await orchestrator.start()
    yield
    await orchestrator.shutdown()


app = FastAPI(title=settings.app_name, lifespan=lifespan)


class RequestLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable):
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "request path=%s method=%s status=%s duration_ms=%.2f",
            request.url.path,
            request.method,
            response.status_code,
            duration_ms,
        )
        response.headers["x-response-time-ms"] = f"{duration_ms:.2f}"
        return response


app.add_middleware(RequestLogMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    PrometheusMiddleware,
    app_name="sandbox",
    group_paths=True,
)

app.add_route("/metrics", handle_metrics)
app.include_router(auth_router)
app.include_router(env_router)
app.include_router(sandbox_router)


@app.get("/healthz")
async def health():
    return {"status": "ok"}


@app.get("/readyz")
async def ready():
    return {"status": "ready"}

