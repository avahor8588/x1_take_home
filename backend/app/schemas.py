from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from .models import SandboxPhase


class SignupRequest(BaseModel):
    email: str
    password: str = Field(min_length=8)


class ApiKeyOut(BaseModel):
    id: str
    name: str
    prefix: str
    created_at: datetime
    key: Optional[str] = None  # only present on create
    is_active: bool


class ApiKeyCreate(BaseModel):
    name: str


class EnvironmentConfig(BaseModel):
    ports: list[int] = Field(default_factory=lambda: [8080])
    env: dict[str, str] = Field(default_factory=dict)
    mounts: list[dict] = Field(default_factory=list)


class ResourceLimits(BaseModel):
    cpu_millis: int = 500
    memory_mb: int = 512


class EnvironmentCreate(BaseModel):
    name: str
    description: Optional[str] = None
    image: str
    config: EnvironmentConfig
    resources: ResourceLimits
    secrets: dict[str, str] = Field(default_factory=dict)


class EnvironmentVersionOut(BaseModel):
    id: str
    version: int
    image: str
    config: EnvironmentConfig
    resources: ResourceLimits
    created_at: datetime


class EnvironmentOut(BaseModel):
    id: str
    name: str
    description: Optional[str]
    created_at: datetime
    versions: list[EnvironmentVersionOut]


class SandboxCreate(BaseModel):
    environment_version_id: str
    name: str
    ttl_minutes: Optional[int] = Field(default=None, ge=5, le=24 * 60)
    overrides: Optional[EnvironmentConfig] = None


class SandboxActionRequest(BaseModel):
    action: str


class SandboxOut(BaseModel):
    id: str
    name: str
    phase: SandboxPhase
    message: Optional[str]
    endpoints: dict
    created_at: datetime
    updated_at: datetime
    environment_version_id: str


class SandboxEventOut(BaseModel):
    id: str
    event_type: str
    message: str
    created_at: datetime

