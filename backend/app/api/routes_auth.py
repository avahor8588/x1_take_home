from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from ..core.config import get_settings
from ..db import get_session
from ..models import ApiKey, User
from ..schemas import ApiKeyCreate, ApiKeyOut, SignupRequest
from ..security import generate_api_key, hash_password
from ..services import rate_limiter
from .deps import get_rate_limited_user

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


@router.post("/signup", response_model=ApiKeyOut, status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(User).where(User.email == payload.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        quota_max_sandboxes=settings.max_sandboxes_per_user,
    )
    key_plain, key_hash, prefix = generate_api_key()
    api_key = ApiKey(name="default", key_hash=key_hash, prefix=prefix, user=user)
    session.add(user)
    session.add(api_key)
    await session.commit()
    return ApiKeyOut(
        id=api_key.id,
        name=api_key.name,
        prefix=api_key.prefix,
        created_at=api_key.created_at,
        key=key_plain,
        is_active=api_key.is_active,
    )


@router.get("/keys", response_model=list[ApiKeyOut])
async def list_keys(user: User = Depends(get_rate_limited_user), session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(ApiKey).where(ApiKey.user_id == user.id))
    keys = result.scalars().all()
    return [
        ApiKeyOut(
            id=key.id,
            name=key.name,
            prefix=key.prefix,
            created_at=key.created_at,
            is_active=key.is_active,
        )
        for key in keys
    ]


@router.post("/keys", response_model=ApiKeyOut, status_code=status.HTTP_201_CREATED)
async def create_key(
    payload: ApiKeyCreate,
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
):
    key_plain, key_hash, prefix = generate_api_key()
    api_key = ApiKey(
        name=payload.name,
        key_hash=key_hash,
        prefix=prefix,
        user_id=user.id,
    )
    session.add(api_key)
    await session.commit()
    return ApiKeyOut(
        id=api_key.id,
        name=api_key.name,
        prefix=api_key.prefix,
        created_at=api_key.created_at,
        key=key_plain,
        is_active=api_key.is_active,
    )


@router.post("/keys/{key_id}/revoke", status_code=status.HTTP_200_OK)
async def revoke_key(
    key_id: str,
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
):
    api_key = await session.get(ApiKey, key_id)
    if not api_key or api_key.user_id != user.id:
        raise HTTPException(status_code=404, detail="Key not found")
    api_key.is_active = False
    await session.commit()
    return {"status": "revoked"}

