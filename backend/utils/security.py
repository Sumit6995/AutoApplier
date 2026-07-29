"""Encryption helpers for secrets at rest (Fernet)."""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from utils.config import get_settings


def _derive_fernet_key(raw: str) -> bytes:
    """Derive a valid 32-byte url-safe base64 Fernet key from settings value."""
    digest = hashlib.sha256(raw.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def get_fernet() -> Fernet:
    settings = get_settings()
    return Fernet(_derive_fernet_key(settings.encryption_key))


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a secret string for database storage."""
    if not plaintext:
        return ""
    return get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt a previously encrypted secret."""
    if not ciphertext:
        return ""
    try:
        return get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Failed to decrypt secret — invalid key or corrupted data") from exc
