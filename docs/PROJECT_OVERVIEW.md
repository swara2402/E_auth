# Project overview

## Objective

E_auth demonstrates user authentication and account management using Python as the application language and MySQL as persistent storage. The interface is a terminal-based CLI.

## Architecture

1. main.py — menus, prompts and user-facing messages.
2. e_auth/auth_service.py — registration, login, profile management, password changes, password reset, account deletion and login history.
3. e_auth/security.py — bcrypt password hashing, verification and reset-token helpers.
4. e_auth/validators.py — validation for names, usernames, email addresses and passwords.
5. e_auth/config.py — environment-based database settings.
6. e_auth/db.py — connection lifecycle and transaction commit/rollback.
7. database/schema.sql — MySQL database and table definitions.

## Main workflows

### Registration
Collect account details → normalize username/email → validate inputs → hash password → insert account → database unique constraints prevent duplicate usernames/emails.

### Login
Collect username/email and password → fetch account row with a transaction lock → check lockout → verify bcrypt hash → update failed attempts or last-login time → record login outcome → open account menu on success.

### Password reset
Find account → generate random token → store only token hash and expiry → show token in local development CLI → validate token and expiry → update password hash → mark reset tokens as used.

### Account deletion
Require the user to type an explicit DELETE confirmation → verify current password → delete account. Foreign-key rules remove reset tokens and preserve login history with a null user reference.

## Database relationships

- One user can have many login-history records.
- One user can have many password-reset token records.
- Deleting a user cascades to reset tokens.
- Deleting a user sets the corresponding login-history user reference to NULL so historical attempts remain.

## Security decisions

- bcrypt is used for password hashing.
- Reset tokens are generated with Python's cryptographically secure secrets module and stored as SHA-256 digests.
- SQL values are passed as parameters rather than interpolated into SQL strings.
- Password input uses getpass.
- Database credentials are read from environment variables.
- A dummy bcrypt verification is performed when an account identifier is not found to reduce response-time differences.
- The account lockout is a basic per-account control suitable for a local learning project; a networked production service also needs broader rate limiting and monitoring.

## Scope not included

Email verification and delivery, MFA, OAuth, admin roles, web interfaces, remote IP/device tracking and production deployment are intentionally outside the current CLI project scope.
