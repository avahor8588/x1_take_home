import asyncio
from collections import defaultdict
from datetime import datetime, timedelta


class IdempotencyStore:
    def __init__(self) -> None:
        self.entries: dict[str, dict[str, datetime]] = defaultdict(dict)
        self.lock = asyncio.Lock()
        self.ttl = timedelta(minutes=30)

    async def check_and_store(self, scope: str, key: str) -> bool:
        now = datetime.utcnow()
        async with self.lock:
            scope_entries = self.entries[scope]
            expired = [k for k, timestamp in scope_entries.items() if now - timestamp > self.ttl]
            for k in expired:
                scope_entries.pop(k, None)
            if key in scope_entries:
                return True
            scope_entries[key] = now
            return False

