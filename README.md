# E_auth — E-Authentication System

A complete command-line user authentication project built with **Python and MySQL**. The project separates CLI presentation, authentication business logic, security helpers, database access and SQL schema so each part can be understood and tested independently.

## Features

### Account features
- Register with full name, unique username and unique email.
- Login using username or email.
- View account profile.
- Update full name, username and email.
- Change password after verifying the current password.
- Request and complete a password reset.
- Permanently delete an account after password confirmation.
- Logout from the current CLI session.

### Authentication and security
- Passwords are stored as bcrypt hashes, never plaintext.
- Password input uses Python's getpass so it is not echoed in a normal terminal.
- Password policy checks length, character variety and bcrypt's 72-byte input limit.
- SQL statements use parameterized placeholders.
- Five consecutive incorrect password attempts trigger a 15-minute account lockout.
- Successful login clears failed attempts.
- Unknown-user login performs dummy bcrypt work to reduce timing-based account enumeration.
- Password reset tokens are cryptographically random, stored only as SHA-256 hashes, expire after 15 minutes and are single-use.
- Changing or resetting a password invalidates outstanding reset tokens.
- Login attempts are recorded in the database.
- Database credentials are loaded from .env, which is excluded from Git.

## Technology

- Python 3.10+
- MySQL 8.0+
- MySQL Connector/Python
- bcrypt
- python-dotenv
- Python standard library unittest

## Project layout

    E_auth/
    ├── .github/workflows/tests.yml
    ├── database/schema.sql
    ├── docs/PROJECT_OVERVIEW.md
    ├── e_auth/
    │   ├── __init__.py
    │   ├── auth_service.py
    │   ├── config.py
    │   ├── db.py
    │   ├── security.py
    │   └── validators.py
    ├── tests/
    │   ├── test_auth_service.py
    │   └── test_security.py
    ├── .env.example
    ├── .gitignore
    ├── main.py
    ├── README.md
    └── requirements.txt

## Setup (when you're ready to connect MySQL)

1. Install Python 3.10+ and MySQL Server 8.0+.
2. Clone the repository and enter the project folder.
3. Create and activate a virtual environment:

       python3 -m venv .venv
       source .venv/bin/activate

   On Windows: .venv\Scripts\activate.

4. Install Python packages:

       python -m pip install -r requirements.txt

5. Create the database and tables:

       mysql -u root -p < database/schema.sql

   Alternatively, run database/schema.sql using MySQL Workbench.

6. Create your local environment file:

       cp .env.example .env

   Edit .env with your local MySQL host, port, database name, username and password. Never commit your real .env file.

7. Start the CLI:

       python main.py

## Run tests without connecting to MySQL

The automated tests mock the database layer where needed. They test password hashing, token helpers, validation, login behavior and service-level logic without requiring a running MySQL server.

    python -m unittest discover -s tests -v

GitHub Actions runs the same test command on pushes and pull requests.

## Password reset in this CLI edition

There is no email provider configured in this project. For local demonstration, the reset token is displayed in the terminal so the reset workflow can be tested. This is deliberately a development-only delivery method. A production deployment must send the token through a verified out-of-band channel and must not print it in logs or expose it to other users.

## Database tables

| Table | Purpose |
|---|---|
| users | Account details, password hash and lockout state |
| login_history | Successful and failed login attempts |
| password_reset_tokens | Hashed, expiring, single-use reset tokens |

## Important limitations

This is an educational CLI application, not a production identity provider. It does not currently implement email verification, email delivery, multi-factor authentication, administrator roles, remote IP-based rate limiting or encrypted transport to a remote database. Those require additional infrastructure and a separate security review before real-world deployment.
