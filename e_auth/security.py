"""Password and reset-token security helpers."""

import hashlib
import secrets

import bcrypt

# Used only to perform comparable bcrypt work when a login identifier is unknown.
DUMMY_PASSWORD_HASH = bcrypt.hashpw(
    b"not-a-real-user-password",
    bcrypt.gensalt(rounds=12),
)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, stored_hash: str | bytes) -> bool:
    try:
        encoded_hash = stored_hash.encode("utf-8") if isinstance(stored_hash, str) else stored_hash
        return bcrypt.checkpw(password.encode("utf-8"), encoded_hash)
    except (ValueError, TypeError):
        return False


def create_reset_token() -> str:
    """Create a cryptographically random token."""
    return secrets.token_urlsafe(32)


def hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
