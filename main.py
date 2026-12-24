"""CLI entry point for E_auth."""

from getpass import getpass

import mysql.connector

from e_auth.auth_service import AuthService


service = AuthService()


def pause() -> None:
    input("\nPress Enter to continue...")


def register() -> None:
    print("\n--- CREATE ACCOUNT ---")
    full_name = input("Full name: ").strip()
    username = input("Username: ").strip()
    email = input("Email: ").strip()
    password = getpass("Password: ")
    confirm = getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match.")
        return
    user_id = service.register(full_name, username, email, password)
    print(f"Account created successfully! Your user ID is {user_id}.")


def password_reset() -> None:
    print("\n--- PASSWORD RESET ---")
    identifier = input("Username or email: ").strip()
    token = service.request_password_reset(identifier)
    print("If the account exists, a reset token has been generated.")
    if token:
        print("\nLOCAL DEMO RESET TOKEN (keep it private):")
        print(token)
        print(f"Token expires in 15 minutes.\n")
    supplied = input("Paste reset token (or press Enter to cancel): ").strip()
    if not supplied:
        return
    new_password = getpass("New password: ")
    confirm = getpass("Confirm new password: ")
    if new_password != confirm:
        print("Passwords do not match.")
        return
    service.reset_password(supplied, new_password)
    print("Password reset successfully. You can now log in.")


def account_menu(user: dict) -> None:
    while True:
        print(f"\n=== WELCOME, {user['full_name'].upper()} ===")
        print("1. View profile")
        print("2. Change password")
        print("3. Recent login activity")
        print("4. Logout")
        choice = input("Choose an option: ").strip()
        if choice == "1":
            profile = service.get_profile(user["id"])
            if profile:
                for key, value in profile.items():
                    print(f"{key.replace('_', ' ').title()}: {value or 'Not available'}")
        elif choice == "2":
            current = getpass("Current password: ")
            new = getpass("New password: ")
            confirm = getpass("Confirm new password: ")
            if new != confirm:
                print("Passwords do not match.")
                continue
            service.change_password(user["id"], current, new)
            print("Password changed successfully.")
        elif choice == "3":
            history = service.get_login_history(user["id"])
            print("\nRecent login attempts:")
            if not history:
                print("No login activity found.")
            for item in history:
                status = "SUCCESS" if item["successful"] else "FAILED"
                print(f"{item['attempted_at']}  |  {status}")
        elif choice == "4":
            print("You have been logged out.")
            return
        else:
            print("Invalid option. Choose 1–4.")
        pause()


def main() -> None:
    print("=" * 46)
    print("       E_AUTHENTICATION SYSTEM")
    print("          Python + MySQL")
    print("=" * 46)
    while True:
        print("\n1. Register")
        print("2. Login")
        print("3. Forgot password")
        print("4. Exit")
        choice = input("Choose an option: ").strip()
        try:
            if choice == "1":
                register()
                pause()
            elif choice == "2":
                identifier = input("Username or email: ").strip()
                password = getpass("Password: ")
                user = service.login(identifier, password)
                if user:
                    print("Login successful!")
                    account_menu(user)
                else:
                    print("Login failed. Check your details or wait if the account is temporarily locked.")
                    pause()
            elif choice == "3":
                password_reset()
                pause()
            elif choice == "4":
                print("Thank you for using E_auth. Goodbye!")
                break
            else:
                print("Invalid option. Choose 1–4.")
                pause()
        except ValueError as exc:
            print(f"\nError: {exc}")
            pause()
        except mysql.connector.Error as exc:
            print(f"\nDatabase error: {exc}")
            print("Check that MySQL is running and your .env settings are correct.")
            pause()
        except (RuntimeError, OSError) as exc:
            print(f"\nConfiguration/system error: {exc}")
            pause()


if __name__ == "__main__":
    main()
