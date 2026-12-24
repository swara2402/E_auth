"""Input validation helpers."""

import re


EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")


def validate_username(username: str) -> None:
    if not USERNAME_RE.fullmatch(username):
        raise ValueError("Username must be 3–30 characters (letters, numbers, underscore).")


def validate_email(email: str) -> None:
    if len(email) > 254 or not EMAIL_RE.fullmatch(email):
        raise ValueError("Enter a valid email address.")


def validate_password(password: str) -> None:
    if len(password) < 10:
        raise ValueError("Password must contain at least 10 characters.")
    if not any(ch.islower() for ch in password):
        raise ValueError("Password must include a lowercase letter.")
    if not any(ch.isupper() for ch in password):
        raise ValueError("Password must include an uppercase letter.")
    if not any(ch.isdigit() for ch in password):
        raise ValueError("Password must include a number.")
    if not any(not ch.isalnum() for ch in password):
        raise ValueError("Password must include a special character.")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password must be no more than 72 UTF-8 bytes (bcrypt limit).")
