import enum
from datetime import datetime, timedelta
from typing import Optional
from uuid import uuid4

from sqlmodel import Column, Field, JSON, SQLModel, Relationship


def now_utc() -> datetime:
    return datetime.utcnow()


class SandboxPhase(str, enum.Enum):
    provisioning = "provisioning"
    ready = "ready"
    stopped = "stopped"
    destroying = "destroying"
    destroyed = "destroyed"
    error = "error"


class UserBase(SQLModel):
    email: str = Field(index=True, unique=True)
    quota_max_sandboxes: int = Field(default=5)


class User(UserBase, table=True):
    id: str = Field(default_factory=lambda: uuid4().hex, primary_key=True)
    password_hash: str
    created_at: datetime = Field(default_factory=now_utc)

    api_keys: list["ApiKey"] = Relationship(back_populates="user")


class ApiKey(SQLModel, table=True):
    id: str = Field(default_factory=lambda: uuid4().hex, primary_key=True)
    user_id: str = Field(foreign_key="user.id")
    name: str
    prefix: str
    key_hash: str
    created_at: datetime = Field(default_factory=now_utc)
    is_active: bool = True
    last_used_at: Optional[datetime] = None

    user: Optional[User] = Relationship(back_populates="api_keys")


class Environment(SQLModel, table=True):
    id: str = Field(default_factory=lambda: uuid4().hex, primary_key=True)
    user_id: str = Field(foreign_key="user.id")
    name: str
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=now_utc)


class EnvironmentVersion(SQLModel, table=True):
    id: str = Field(default_factory=lambda: uuid4().hex, primary_key=True)
    environment_id: str = Field(foreign_key="environment.id")
    version: int
    image: str
    config: dict = Field(sa_column=Column(JSON))
    resources: dict = Field(sa_column=Column(JSON))
    secrets_ciphertext: Optional[str] = None
    created_at: datetime = Field(default_factory=now_utc)


class Sandbox(SQLModel, table=True):
    id: str = Field(default_factory=lambda: uuid4().hex, primary_key=True)
    user_id: str = Field(foreign_key="user.id")
    environment_version_id: str = Field(
        foreign_key="environmentversion.id", index=True
    )
    name: str
    phase: SandboxPhase = Field(default=SandboxPhase.provisioning)
    message: Optional[str] = None
    endpoints: dict = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=now_utc)
    updated_at: datetime = Field(default_factory=now_utc)
    ttl_minutes: Optional[int] = None
    last_transition_at: datetime = Field(default_factory=now_utc)
    idempotency_key: Optional[str] = Field(default=None, index=True)

    @property
    def expires_at(self) -> Optional[datetime]:
        if self.ttl_minutes is None:
            return None
        return self.created_at + timedelta(minutes=self.ttl_minutes)


class SandboxEvent(SQLModel, table=True):
    id: str = Field(default_factory=lambda: uuid4().hex, primary_key=True)
    sandbox_id: str = Field(foreign_key="sandbox.id")
    event_type: str
    message: str
    created_at: datetime = Field(default_factory=now_utc, index=True)


class SandboxLog(SQLModel, table=True):
    id: str = Field(default_factory=lambda: uuid4().hex, primary_key=True)
    sandbox_id: str = Field(foreign_key="sandbox.id", index=True)
    stream: str = Field(default="stdout")
    line: str
    created_at: datetime = Field(default_factory=now_utc, index=True)

