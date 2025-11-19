import base64
import hashlib
import json
import secrets
from typing import Tuple

import bcrypt
from cryptography.fernet import Fernet

from .core.config import get_settings

settings = get_settings()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def generate_api_key() -> Tuple[str, str, str]:
    suffix = secrets.token_urlsafe(32)
    key = f"{settings.api_key_prefix}_{suffix}"
    hashed = bcrypt.hashpw(key.encode(), bcrypt.gensalt()).decode()
    prefix = key[:8]
    return key, hashed, prefix


def verify_api_key(key: str, hashed: str) -> bool:
    return bcrypt.checkpw(key.encode(), hashed.encode())


def _build_fernet() -> Fernet:
    digest = hashlib.sha256(settings.secret_key.encode()).digest()
    key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


fernet = _build_fernet()


def encrypt_secrets(data: dict) -> str:
    payload = json.dumps(data).encode()
    return fernet.encrypt(payload).decode()


def decrypt_secrets(ciphertext: str) -> dict:
    payload = fernet.decrypt(ciphertext.encode())
    return json.loads(payload)

