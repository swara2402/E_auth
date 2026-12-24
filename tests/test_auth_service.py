"""Authentication service tests using mocked database objects (no MySQL required)."""

import unittest
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone

from unittest.mock import patch

from e_auth.auth_service import AuthService
from e_auth.security import hash_password


class FakeCursor:
    def __init__(self, row=None):
        self.row = row
        self.statements = []
        self.lastrowid = 42
        self.rowcount = 1

    def execute(self, query, params=None):
        self.statements.append((query, params))

    def fetchone(self):
        return self.row

    def fetchall(self):
        return []

    def close(self):
        pass


class FakeConnection:
    def __init__(self, cursor):
        self.fake_cursor = cursor

    def cursor(self, **kwargs):
        return self.fake_cursor


class AuthServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = AuthService()

    def test_successful_login_returns_safe_user_fields(self):
        row = {
            "id": 7,
            "full_name": "Test User",
            "username": "test_user",
            "email": "test@example.com",
            "password_hash": hash_password("CorrectHorse9!"),
            "failed_login_attempts": 0,
            "locked_until": None,
        }
        cursor = FakeCursor(row)
        connection = FakeConnection(cursor)
        with patch("e_auth.auth_service.db_session", return_value=nullcontext(connection)):
            result = self.service.login("TEST_USER", "CorrectHorse9!")

        self.assertEqual(result["id"], 7)
        self.assertNotIn("password_hash", result)
        self.assertTrue(any("INSERT INTO login_history" in q for q, _ in cursor.statements))

    def test_unknown_user_login_fails_and_is_recorded(self):
        cursor = FakeCursor(None)
        connection = FakeConnection(cursor)
        with patch("e_auth.auth_service.db_session", return_value=nullcontext(connection)):
            result = self.service.login("missing_user", "WrongPassword9!")

        self.assertIsNone(result)
        self.assertTrue(any("INSERT INTO login_history" in q for q, _ in cursor.statements))

    def test_locked_account_login_fails(self):
        row = {
            "id": 9,
            "full_name": "Locked User",
            "username": "locked_user",
            "email": "locked@example.com",
            "password_hash": hash_password("CorrectHorse9!"),
            "failed_login_attempts": 5,
            "locked_until": datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=5),
        }
        cursor = FakeCursor(row)
        connection = FakeConnection(cursor)
        with patch("e_auth.auth_service.db_session", return_value=nullcontext(connection)):
            result = self.service.login("locked_user", "CorrectHorse9!")

        self.assertIsNone(result)
        self.assertFalse(any("UPDATE users SET failed_login_attempts = %s" in q for q, _ in cursor.statements))

    def test_registration_rejects_invalid_input_before_database_access(self):
        with patch("e_auth.auth_service.db_session") as db:
            with self.assertRaises(ValueError):
                self.service.register("", "ab", "not-an-email", "weak")
        db.assert_not_called()


    def test_fifth_failed_login_sets_temporary_lockout(self):
        row = {
            "id": 11,
            "full_name": "Attempt User",
            "username": "attempt_user",
            "email": "attempt@example.com",
            "password_hash": hash_password("CorrectHorse9!"),
            "failed_login_attempts": 4,
            "locked_until": None,
        }
        cursor = FakeCursor(row)
        connection = FakeConnection(cursor)
        with patch("e_auth.auth_service.db_session", return_value=nullcontext(connection)):
            result = self.service.login("attempt_user", "IncorrectPass9!")

        self.assertIsNone(result)
        update = next(
            params for query, params in cursor.statements
            if "UPDATE users SET failed_login_attempts = %s" in query
        )
        self.assertEqual(update[0], 5)
        self.assertIsNotNone(update[1])

    def test_profile_update_uses_parameterized_values(self):
        cursor = FakeCursor(None)
        connection = FakeConnection(cursor)
        with patch("e_auth.auth_service.db_session", return_value=nullcontext(connection)):
            self.service.update_profile(7, "Test Person", "test_person", "person@example.com")

        query, params = cursor.statements[0]
        self.assertIn("UPDATE users SET full_name = %s", query)
        self.assertEqual(params, ("Test Person", "test_person", "person@example.com", 7))

    def test_login_history_limit_is_bounded(self):
        cursor = FakeCursor(None)
        connection = FakeConnection(cursor)
        with patch("e_auth.auth_service.db_session", return_value=nullcontext(connection)):
            self.service.get_login_history(7, limit=100000)

        query, params = cursor.statements[0]
        self.assertIn("LIMIT %s", query)
        self.assertEqual(params, (7, 100))


if __name__ == "__main__":
    unittest.main()
