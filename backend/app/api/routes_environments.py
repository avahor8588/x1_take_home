from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from ..db import get_session
from ..models import Environment, EnvironmentVersion, User
from ..schemas import EnvironmentCreate, EnvironmentOut, EnvironmentVersionOut
from ..security import encrypt_secrets
from .deps import get_rate_limited_user

router = APIRouter(prefix="/environments", tags=["environments"])


def _version_to_out(version: EnvironmentVersion) -> EnvironmentVersionOut:
    return EnvironmentVersionOut(
        id=version.id,
        version=version.version,
        image=version.image,
        config=version.config,
        resources=version.resources,
        created_at=version.created_at,
    )


@router.post("", response_model=EnvironmentOut, status_code=201)
async def create_environment(
    payload: EnvironmentCreate,
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
):
    env = Environment(
        user_id=user.id,
        name=payload.name,
        description=payload.description,
    )
    latest_version = 1
    version = EnvironmentVersion(
        environment_id=env.id,
        version=latest_version,
        image=payload.image,
        config=payload.config.model_dump(),
        resources=payload.resources.model_dump(),
        secrets_ciphertext=encrypt_secrets(payload.secrets),
    )
    session.add(env)
    session.add(version)
    await session.commit()
    await session.refresh(env)
    return EnvironmentOut(
        id=env.id,
        name=env.name,
        description=env.description,
        created_at=env.created_at,
        versions=[_version_to_out(version)],
    )


@router.post("/{env_id}/versions", response_model=EnvironmentVersionOut, status_code=201)
async def add_version(
    env_id: str,
    payload: EnvironmentCreate,
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
):
    env = await session.get(Environment, env_id)
    if not env or env.user_id != user.id:
        raise HTTPException(status_code=404, detail="Environment not found")
    result = await session.execute(
        select(EnvironmentVersion)
        .where(EnvironmentVersion.environment_id == env_id)
        .order_by(EnvironmentVersion.version.desc())
    )
    latest = result.scalars().first()
    next_version = (latest.version if latest else 0) + 1
    version = EnvironmentVersion(
        environment_id=env_id,
        version=next_version,
        image=payload.image,
        config=payload.config.model_dump(),
        resources=payload.resources.model_dump(),
        secrets_ciphertext=encrypt_secrets(payload.secrets),
    )
    session.add(version)
    await session.commit()
    return _version_to_out(version)


@router.get("", response_model=list[EnvironmentOut])
async def list_environments(
    user: User = Depends(get_rate_limited_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Environment).where(Environment.user_id == user.id))
    envs = result.scalars().all()
    env_out: list[EnvironmentOut] = []
    for env in envs:
        versions_result = await session.execute(
            select(EnvironmentVersion)
            .where(EnvironmentVersion.environment_id == env.id)
            .order_by(EnvironmentVersion.version.desc())
        )
        versions = versions_result.scalars().all()
        env_out.append(
            EnvironmentOut(
                id=env.id,
                name=env.name,
                description=env.description,
                created_at=env.created_at,
                versions=[_version_to_out(v) for v in versions],
            )
        )
    return env_out

