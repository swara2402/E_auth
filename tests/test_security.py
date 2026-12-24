"""Unit tests for security and input-validation helpers (no MySQL required)."""

import unittest

from e_auth.security import hash_password, verify_password, create_reset_token, hash_reset_token
from e_auth.validators import validate_password, validate_username, validate_email


class SecurityTests(unittest.TestCase):
    def test_password_hash_is_not_plaintext_and_verifies(self):
        password = "CorrectHorse9!"
        hashed = hash_password(password)
        self.assertNotEqual(password, hashed)
        self.assertTrue(verify_password(password, hashed))
        self.assertFalse(verify_password("wrong", hashed))

    def test_reset_tokens_are_random_and_hashed(self):
        first = create_reset_token()
        second = create_reset_token()
        self.assertNotEqual(first, second)
        self.assertNotEqual(first, hash_reset_token(first))

    def test_password_policy(self):
        validate_password("CorrectHorse9!")
        for invalid in ("short", "alllowercase123!", "ALLUPPERCASE123!", "NoDigitsHere!!"):
            with self.subTest(password=invalid):
                with self.assertRaises(ValueError):
                    validate_password(invalid)

    def test_username_and_email_validation(self):
        validate_username("user_123")
        validate_email("user@example.com")
        with self.assertRaises(ValueError):
            validate_username("ab")
        with self.assertRaises(ValueError):
            validate_email("not-an-email")


if __name__ == "__main__":
    unittest.main()
