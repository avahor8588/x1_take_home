import asyncio
import random
from datetime import datetime
from typing import AsyncIterator, Dict, List

from sqlmodel import select

from ..core.config import get_settings
from ..db import async_session_factory
from ..models import Sandbox, SandboxEvent, SandboxLog, SandboxPhase


class SandboxOrchestrator:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.listeners: Dict[str, List[asyncio.Queue]] = {}
        self.tasks: Dict[str, asyncio.Task] = {}
        self.lock = asyncio.Lock()
        self.maintenance_started = False
        self.ttl_task: asyncio.Task | None = None

    async def start(self) -> None:
        if not self.maintenance_started:
            self.maintenance_started = True
            self.ttl_task = asyncio.create_task(self._ttl_watcher())

    async def shutdown(self) -> None:
        self.maintenance_started = False
        if self.ttl_task:
            self.ttl_task.cancel()
            try:
                await self.ttl_task
            except asyncio.CancelledError:
                pass
            self.ttl_task = None

    async def register_listener(self, sandbox_id: str) -> AsyncIterator[str]:
        queue: asyncio.Queue = asyncio.Queue()
        async with self.lock:
            self.listeners.setdefault(sandbox_id, []).append(queue)
        try:
            while True:
                line = await queue.get()
                yield line
        finally:
            async with self.lock:
                self.listeners[sandbox_id].remove(queue)

    async def schedule_provision(self, sandbox_id: str) -> None:
        await self.start()
        async with self.lock:
            if sandbox_id in self.tasks:
                return
            task = asyncio.create_task(self._provision_flow(sandbox_id))
            self.tasks[sandbox_id] = task
            task.add_done_callback(lambda _: self.tasks.pop(sandbox_id, None))

    async def handle_action(self, sandbox_id: str, action: str) -> None:
        action = action.lower()
        if action == "start":
            await self.schedule_provision(sandbox_id)
        elif action == "stop":
            await self._transition_phase(sandbox_id, SandboxPhase.stopped)
        elif action == "restart":
            await self._transition_phase(sandbox_id, SandboxPhase.provisioning)
            await self.schedule_provision(sandbox_id)
        elif action == "destroy":
            await self._transition_phase(sandbox_id, SandboxPhase.destroying)
            await asyncio.sleep(0)
            await self._transition_phase(sandbox_id, SandboxPhase.destroyed)
        else:
            raise ValueError("Unknown action")

    async def _provision_flow(self, sandbox_id: str) -> None:
        await self._transition_phase(sandbox_id, SandboxPhase.provisioning)
        await self._emit_log(sandbox_id, "stdout", "Provisioning sandbox...")
        await asyncio.sleep(1.2)
        endpoints = {
            "http": f"https://{sandbox_id[:6]}.labs.local:{random.randint(2000, 9999)}"
        }
        await self._update_ready(sandbox_id, endpoints=endpoints)
        for i in range(10):
            await asyncio.sleep(0.6)
            await self._emit_log(
                sandbox_id,
                "stdout",
                f"[app] heartbeat {i} at {datetime.utcnow().isoformat()}",
            )

    async def _update_ready(self, sandbox_id: str, endpoints: dict) -> None:
        async with async_session_factory() as session:
            sandbox = await session.get(Sandbox, sandbox_id)
            if not sandbox:
                return
            sandbox.phase = SandboxPhase.ready
            sandbox.message = "Sandbox ready"
            sandbox.endpoints = endpoints
            sandbox.updated_at = datetime.utcnow()
            sandbox.last_transition_at = datetime.utcnow()
            session.add(
                SandboxEvent(
                    sandbox_id=sandbox_id,
                    event_type="phase_change",
                    message="Sandbox ready",
                )
            )
            await session.commit()
        await self._broadcast_log(sandbox_id, "Sandbox is ready.")

    async def _transition_phase(self, sandbox_id: str, phase: SandboxPhase) -> None:
        async with async_session_factory() as session:
            sandbox = await session.get(Sandbox, sandbox_id)
            if not sandbox:
                return
            sandbox.phase = phase
            sandbox.updated_at = datetime.utcnow()
            sandbox.last_transition_at = datetime.utcnow()
            session.add(
                SandboxEvent(
                    sandbox_id=sandbox_id,
                    event_type="phase_change",
                    message=f"Sandbox moved to {phase}",
                )
            )
            await session.commit()
        await self._broadcast_log(sandbox_id, f"Phase → {phase}.")

    async def _emit_log(self, sandbox_id: str, stream: str, line: str) -> None:
        async with async_session_factory() as session:
            session.add(
                SandboxLog(
                    sandbox_id=sandbox_id,
                    stream=stream,
                    line=line,
                )
            )
            await session.commit()
        await self._broadcast_log(sandbox_id, line)

    async def _broadcast_log(self, sandbox_id: str, line: str) -> None:
        async with self.lock:
            for queue in self.listeners.get(sandbox_id, []):
                await queue.put(line)

    async def _ttl_watcher(self) -> None:
        while True:
            await asyncio.sleep(30)
            async with async_session_factory() as session:
                result = await session.execute(select(Sandbox))
                sandboxes = result.scalars().all()
                for sandbox in sandboxes:
                    if sandbox.phase in (
                        SandboxPhase.destroyed,
                        SandboxPhase.destroying,
                    ):
                        continue
                    exp = sandbox.expires_at
                    if exp and exp < datetime.utcnow():
                        sandbox.phase = SandboxPhase.destroying
                        sandbox.message = "TTL expired"
                        session.add(
                            SandboxEvent(
                                sandbox_id=sandbox.id,
                                event_type="ttl",
                                message="Sandbox expired by TTL",
                            )
                        )
                await session.commit()
            # finalize destructions after commit
            async with async_session_factory() as session:
                result = await session.execute(
                    select(Sandbox).where(Sandbox.phase == SandboxPhase.destroying)
                )
                for sandbox in result.scalars().all():
                    sandbox.phase = SandboxPhase.destroyed
                    sandbox.message = "Sandbox cleaned up"
                    session.add(
                        SandboxEvent(
                            sandbox_id=sandbox.id,
                            event_type="destroy",
                            message="Sandbox destroyed after TTL",
                        )
                    )
                await session.commit()

