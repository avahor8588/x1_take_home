import asyncio
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Deque

from fastapi import HTTPException, status

from ..core.config import get_settings


class SlidingWindowRateLimiter:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.events: dict[str, Deque[datetime]] = defaultdict(deque)
        self.lock = asyncio.Lock()

    async def hit(self, key: str) -> None:
        now = datetime.utcnow()
        window_start = now - timedelta(minutes=1)
        async with self.lock:
            q = self.events[key]
            while q and q[0] < window_start:
                q.popleft()
            if len(q) >= self.settings.request_rate_limit_per_minute:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded",
                )
            q.append(now)

