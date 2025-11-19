from datetime import datetime

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from ..db import get_session
from ..models import ApiKey, User
from ..security import verify_api_key
from ..services import rate_limiter


async def get_current_user(
    session: AsyncSession = Depends(get_session),
    api_key: str = Header(..., alias="X-API-Key"),
) -> User:
    prefix = api_key[:8]
    result = await session.execute(
        select(ApiKey).where(ApiKey.prefix == prefix, ApiKey.is_active == True)
    )
    keys = result.scalars().all()
    for api_key_row in keys:
        if verify_api_key(api_key, api_key_row.key_hash):
            user = await session.get(User, api_key_row.user_id)
            if not user:
                break
            api_key_row.last_used_at = datetime.utcnow()
            await session.commit()
            return user
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key"
    )


async def get_rate_limited_user(user: User = Depends(get_current_user)) -> User:
    await rate_limiter.hit(user.id)
    return user

