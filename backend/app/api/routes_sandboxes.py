from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, Query, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from ..core.config import get_settings
from ..db import get_session
from ..models import Environment, EnvironmentVersion, Sandbox, SandboxEvent, SandboxLog, SandboxPhase, User
from ..schemas import SandboxActionRequest, SandboxCreate, SandboxEventOut, SandboxOut
from ..services import orchestrator, idempotency_store
from .deps import get_rate_limited_user

router = APIRouter(prefix="/sandboxes", tags=["sandboxes"])
settings = get_settings()


def _sandbox_to_out(sandbox: Sandbox) -> SandboxOut:
    return SandboxOut(
        id=sandbox.id,
        name=sandbox.name,
        phase=sandbox.phase,
        message=sandbox.message,
        endpoints=sandbox.endpoints,
        created_at=sandbox.created_at,
        updated_at=sandbox.updated_at,
        environment_version_id=sandbox.environment_version_id,
    )


@router.post("", response_model=SandboxOut, status_code=201)
async def create_sandbox(
    payload: SandboxCreate,
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
    idempotency_key: Optional[str] = Header(default=None, alias="X-Idempotency-Key"),
):
    if idempotency_key:
        existing_result = await session.execute(
            select(Sandbox).where(
                Sandbox.user_id == user.id,
                Sandbox.idempotency_key == idempotency_key,
            )
        )
        existing = existing_result.scalars().first()
        if existing:
            return _sandbox_to_out(existing)
    active_query = select(Sandbox).where(
        Sandbox.user_id == user.id,
        Sandbox.phase != SandboxPhase.destroyed,
        Sandbox.phase != SandboxPhase.destroying,
    )
    active_count = await session.execute(active_query)
    if len(active_count.scalars().all()) >= user.quota_max_sandboxes:
        raise HTTPException(status_code=400, detail="Sandbox quota exceeded")

    version = await session.get(EnvironmentVersion, payload.environment_version_id)
    if not version:
        raise HTTPException(status_code=404, detail="Environment version missing")
    env = await session.get(Environment, version.environment_id)
    if not env or env.user_id != user.id:
        raise HTTPException(status_code=403, detail="Forbidden")
    ttl = payload.ttl_minutes or settings.default_ttl_minutes
    sandbox = Sandbox(
        user_id=user.id,
        environment_version_id=version.id,
        name=payload.name,
        ttl_minutes=ttl,
        idempotency_key=idempotency_key,
    )
    session.add(sandbox)
    session.add(
        SandboxEvent(
            sandbox_id=sandbox.id,
            event_type="create",
            message="Sandbox created",
        )
    )
    await session.commit()
    await orchestrator.schedule_provision(sandbox.id)
    return _sandbox_to_out(sandbox)


@router.get("", response_model=list[SandboxOut])
async def list_sandboxes(
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
    phase: Optional[SandboxPhase] = Query(default=None),
):
    query = select(Sandbox).where(Sandbox.user_id == user.id)
    if phase:
        query = query.where(Sandbox.phase == phase)
    result = await session.execute(query.order_by(Sandbox.created_at.desc()))
    sandboxes = result.scalars().all()
    return [_sandbox_to_out(sb) for sb in sandboxes]


@router.get("/{sandbox_id}", response_model=SandboxOut)
async def get_sandbox(
    sandbox_id: str,
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
):
    sandbox = await session.get(Sandbox, sandbox_id)
    if not sandbox or sandbox.user_id != user.id:
        raise HTTPException(status_code=404, detail="Sandbox not found")
    return _sandbox_to_out(sandbox)


@router.post("/{sandbox_id}/actions")
async def sandbox_action(
    sandbox_id: str,
    payload: SandboxActionRequest,
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
):
    sandbox = await session.get(Sandbox, sandbox_id)
    if not sandbox or sandbox.user_id != user.id:
        raise HTTPException(status_code=404, detail="Sandbox not found")
    duplicate = False
    if payload.action and payload.action.lower() != "status":
        key = f"{sandbox_id}:{payload.action}"
        duplicate = await idempotency_store.check_and_store(
            scope=sandbox_id, key=key
        )
    if not duplicate:
        await orchestrator.handle_action(sandbox_id, payload.action)
    return {"status": payload.action, "duplicate": duplicate}


@router.get("/{sandbox_id}/events", response_model=list[SandboxEventOut])
async def sandbox_events(
    sandbox_id: str,
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
):
    sandbox = await session.get(Sandbox, sandbox_id)
    if not sandbox or sandbox.user_id != user.id:
        raise HTTPException(status_code=404, detail="Sandbox not found")
    result = await session.execute(
        select(SandboxEvent)
        .where(SandboxEvent.sandbox_id == sandbox_id)
        .order_by(SandboxEvent.created_at.desc())
    )
    events = result.scalars().all()
    return [
        SandboxEventOut(
            id=e.id, event_type=e.event_type, message=e.message, created_at=e.created_at
        )
        for e in events
    ]


@router.get("/{sandbox_id}/logs")
async def sandbox_logs(
    sandbox_id: str,
    limit: int = 100,
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
):
    sandbox = await session.get(Sandbox, sandbox_id)
    if not sandbox or sandbox.user_id != user.id:
        raise HTTPException(status_code=404, detail="Sandbox not found")
    result = await session.execute(
        select(SandboxLog)
        .where(SandboxLog.sandbox_id == sandbox_id)
        .order_by(SandboxLog.created_at.desc())
        .limit(limit)
    )
    logs = result.scalars().all()
    return [
        {"line": log.line, "stream": log.stream, "created_at": log.created_at}
        for log in reversed(logs)
    ]


@router.post("/{sandbox_id}/replicate", response_model=SandboxOut, status_code=201)
async def replicate_sandbox(
    sandbox_id: str,
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
):
    sandbox = await session.get(Sandbox, sandbox_id)
    if not sandbox or sandbox.user_id != user.id:
        raise HTTPException(status_code=404, detail="Sandbox not found")
    clone = Sandbox(
        user_id=user.id,
        environment_version_id=sandbox.environment_version_id,
        name=f"{sandbox.name}-copy",
        ttl_minutes=sandbox.ttl_minutes,
    )
    session.add(clone)
    await session.commit()
    await orchestrator.schedule_provision(clone.id)
    return _sandbox_to_out(clone)


@router.websocket("/{sandbox_id}/logs/stream")
async def sandbox_logs_stream(
    websocket: WebSocket,
    sandbox_id: str,
    session: AsyncSession = Depends(get_session),
):
    await websocket.accept()
    api_key = websocket.headers.get("x-api-key") or websocket.query_params.get("token")
    if not api_key:
        await websocket.close(code=4401)
        return
    # reuse HTTP dependency manually
    from .deps import get_current_user

    try:
        user = await get_current_user(session=session, api_key=api_key)
    except Exception:
        await websocket.close(code=4401)
        return
    sandbox = await session.get(Sandbox, sandbox_id)
    if not sandbox or sandbox.user_id != user.id:
        await websocket.close(code=4404)
        return
    logs_result = await session.execute(
        select(SandboxLog)
        .where(SandboxLog.sandbox_id == sandbox_id)
        .order_by(SandboxLog.created_at.desc())
        .limit(20)
    )
    history = list(reversed(logs_result.scalars().all()))
    for log in history:
        await websocket.send_text(log.line)
    try:
        async for line in orchestrator.register_listener(sandbox_id):
            await websocket.send_text(line)
    except WebSocketDisconnect:
        return

