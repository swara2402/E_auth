"""Business logic for registration, login, account management and history."""

from datetime import datetime, timedelta, timezone

from mysql.connector import IntegrityError

from e_auth.db import db_session
from e_auth.security import (
    DUMMY_PASSWORD_HASH,
    create_reset_token,
    hash_password,
    hash_reset_token,
    verify_password,
)
from e_auth.validators import validate_email, validate_password, validate_username

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
RESET_TOKEN_MINUTES = 15


def _now_utc_naive() -> datetime:
    """MySQL DATETIME stores a naive UTC value in this application."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AuthService:
    def register(self, full_name: str, username: str, email: str, password: str) -> int:
        full_name = " ".join(full_name.strip().split())
        username = username.strip().lower()
        email = email.strip().lower()
        if not full_name or len(full_name) > 100:
            raise ValueError("Full name is required and must be at most 100 characters.")
        validate_username(username)
        validate_email(email)
        validate_password(password)
        password_hash = hash_password(password)

        with db_session() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO users (full_name, username, email, password_hash) "
                    "VALUES (%s, %s, %s, %s)",
                    (full_name, username, email, password_hash),
                )
                return cursor.lastrowid
            except IntegrityError as exc:
                if exc.errno == 1062:
                    raise ValueError("That username or email is already registered.") from exc
                raise
            finally:
                cursor.close()

    def login(self, identifier: str, password: str) -> dict | None:
        identifier = identifier.strip().lower()
        with db_session() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT id, full_name, username, email, password_hash, "
                    "failed_login_attempts, locked_until FROM users "
                    "WHERE username = %s OR email = %s LIMIT 1 FOR UPDATE",
                    (identifier, identifier),
                )
                user = cursor.fetchone()
                now = _now_utc_naive()
                if not user:
                    # Similar bcrypt work for unknown accounts reduces timing-based enumeration.
                    verify_password(password, DUMMY_PASSWORD_HASH)
                    self._record_login(cursor, None, identifier, False)
                    return None

                if user["locked_until"] and user["locked_until"] > now:
                    self._record_login(cursor, user["id"], identifier, False)
                    return None

                if user["locked_until"] is not None:
                    user["failed_login_attempts"] = 0
                    cursor.execute(
                        "UPDATE users SET failed_login_attempts = 0, locked_until = NULL WHERE id = %s",
                        (user["id"],),
                    )

                if not verify_password(password, user["password_hash"]):
                    attempts = user["failed_login_attempts"] + 1
                    locked_until = (
                        now + timedelta(minutes=LOCKOUT_MINUTES)
                        if attempts >= MAX_FAILED_ATTEMPTS else None
                    )
                    cursor.execute(
                        "UPDATE users SET failed_login_attempts = %s, locked_until = %s WHERE id = %s",
                        (attempts, locked_until, user["id"]),
                    )
                    self._record_login(cursor, user["id"], identifier, False)
                    return None

                cursor.execute(
                    "UPDATE users SET failed_login_attempts = 0, locked_until = NULL, "
                    "last_login_at = %s WHERE id = %s",
                    (now, user["id"]),
                )
                self._record_login(cursor, user["id"], identifier, True)
                return {
                    "id": user["id"],
                    "full_name": user["full_name"],
                    "username": user["username"],
                    "email": user["email"],
                }
            finally:
                cursor.close()

    @staticmethod
    def _record_login(cursor, user_id: int | None, identifier: str, successful: bool) -> None:
        cursor.execute(
            "INSERT INTO login_history (user_id, login_identifier, successful) VALUES (%s, %s, %s)",
            (user_id, identifier[:254] or "(empty)", successful),
        )

    def update_profile(self, user_id: int, full_name: str, username: str, email: str) -> None:
        full_name = " ".join(full_name.strip().split())
        username = username.strip().lower()
        email = email.strip().lower()
        if not full_name or len(full_name) > 100:
            raise ValueError("Full name is required and must be at most 100 characters.")
        validate_username(username)
        validate_email(email)

        with db_session() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "UPDATE users SET full_name = %s, username = %s, email = %s WHERE id = %s",
                    (full_name, username, email, user_id),
                )
                if cursor.rowcount == 0:
                    raise ValueError("Account was not found.")
            except IntegrityError as exc:
                if exc.errno == 1062:
                    raise ValueError("That username or email is already in use.") from exc
                raise
            finally:
                cursor.close()

    def change_password(self, user_id: int, current_password: str, new_password: str) -> None:
        validate_password(new_password)
        new_hash = hash_password(new_password)
        with db_session() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT password_hash FROM users WHERE id = %s FOR UPDATE", (user_id,)
                )
                user = cursor.fetchone()
                if not user or not verify_password(current_password, user["password_hash"]):
                    raise ValueError("Current password is incorrect.")
                if verify_password(new_password, user["password_hash"]):
                    raise ValueError("New password must be different from the current password.")
                cursor.execute(
                    "UPDATE users SET password_hash = %s, failed_login_attempts = 0, "
                    "locked_until = NULL WHERE id = %s",
                    (new_hash, user_id),
                )
                cursor.execute(
                    "UPDATE password_reset_tokens SET used_at = %s "
                    "WHERE user_id = %s AND used_at IS NULL",
                    (_now_utc_naive(), user_id),
                )
            finally:
                cursor.close()

    def request_password_reset(self, identifier: str) -> str | None:
        identifier = identifier.strip().lower()
        with db_session() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT id FROM users WHERE username = %s OR email = %s LIMIT 1",
                    (identifier, identifier),
                )
                user = cursor.fetchone()
                if not user:
                    return None
                token = create_reset_token()
                now = _now_utc_naive()
                cursor.execute(
                    "UPDATE password_reset_tokens SET used_at = %s "
                    "WHERE user_id = %s AND used_at IS NULL",
                    (now, user["id"]),
                )
                cursor.execute(
                    "INSERT INTO password_reset_tokens (user_id, token_hash, expires_at) "
                    "VALUES (%s, %s, %s)",
                    (
                        user["id"],
                        hash_reset_token(token),
                        now + timedelta(minutes=RESET_TOKEN_MINUTES),
                    ),
                )
                return token
            finally:
                cursor.close()

    def reset_password(self, token: str, new_password: str) -> None:
        validate_password(new_password)
        new_hash = hash_password(new_password)
        token_hash = hash_reset_token(token.strip())
        now = _now_utc_naive()
        with db_session() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT id, user_id FROM password_reset_tokens "
                    "WHERE token_hash = %s AND used_at IS NULL AND expires_at > %s FOR UPDATE",
                    (token_hash, now),
                )
                reset = cursor.fetchone()
                if not reset:
                    raise ValueError("Reset token is invalid, expired or already used.")
                cursor.execute(
                    "UPDATE users SET password_hash = %s, failed_login_attempts = 0, "
                    "locked_until = NULL WHERE id = %s",
                    (new_hash, reset["user_id"]),
                )
                cursor.execute(
                    "UPDATE password_reset_tokens SET used_at = %s "
                    "WHERE user_id = %s AND used_at IS NULL",
                    (now, reset["user_id"]),
                )
            finally:
                cursor.close()

    def get_profile(self, user_id: int) -> dict | None:
        with db_session() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT full_name, username, email, created_at, last_login_at "
                    "FROM users WHERE id = %s",
                    (user_id,),
                )
                return cursor.fetchone()
            finally:
                cursor.close()

    def get_login_history(self, user_id: int, limit: int = 10) -> list[dict]:
        limit = max(1, min(int(limit), 100))
        with db_session() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT successful, attempted_at FROM login_history "
                    "WHERE user_id = %s ORDER BY attempted_at DESC, id DESC LIMIT %s",
                    (user_id, limit),
                )
                return cursor.fetchall()
            finally:
                cursor.close()

    def delete_account(self, user_id: int, current_password: str) -> None:
        with db_session() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT password_hash FROM users WHERE id = %s FOR UPDATE", (user_id,)
                )
                user = cursor.fetchone()
                if not user or not verify_password(current_password, user["password_hash"]):
                    raise ValueError("Password is incorrect. Account was not deleted.")
                cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
            finally:
                cursor.close()
