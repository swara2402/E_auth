# E_auth — Python & MySQL E-Authentication System

A command-line user authentication application built with Python and MySQL.

## Features

- User registration with username and email uniqueness checks
- Secure password hashing with bcrypt (never store plaintext passwords)
- Login using username or email
- Failed-login tracking and temporary account lockout
- Password change with current-password verification
- Password reset using single-use, expiring tokens
- User profile and recent login activity
- Parameterized SQL queries and database transactions
- Environment-based database configuration

## Requirements

- Python 3.10+
- MySQL Server 8.0+

## Setup

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

   On Windows use `.venv\\Scripts\\activate`.

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Create a MySQL database and tables by running `database/schema.sql` in MySQL Workbench or the MySQL CLI.

4. Copy `.env.example` to `.env` and fill in your local MySQL connection details.

5. Start the application:

   ```bash
   python main.py
   ```

6. Run the unit tests (these do not require a MySQL connection):

   ```bash
   python -m unittest discover -s tests -v
   ```

## Password reset note

This learning/demo version prints a reset token in the local terminal. In a production deployment, deliver the token through a verified email or another trusted out-of-band channel. Never expose reset tokens in application logs.

## Security notes

- Passwords are hashed with bcrypt and are never stored in plaintext.
- Reset tokens are stored as SHA-256 hashes, expire after 15 minutes, and can only be used once.
- SQL values are passed using MySQL Connector/Python placeholders.
- Database credentials belong in `.env`, which is excluded from version control.
- This project is an educational starting point and should receive a security review before production use.

## Project structure

```text
E_auth/
├── database/schema.sql
├── e_auth/
│   ├── __init__.py
│   ├── auth_service.py
│   ├── config.py
│   ├── db.py
│   ├── security.py
│   └── validators.py
├── tests/test_security.py
├── .env.example
├── .gitignore
├── main.py
└── requirements.txt
```
