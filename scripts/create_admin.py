"""Create (or promote) an administrator account.

There is intentionally **no public way to register as an admin** through the API
— that would be a security hole. Instead, an operator runs this script once to
bootstrap the first administrator. It can also promote an existing user.

Usage
-----
    # interactive password prompt
    python -m scripts.create_admin --email admin@example.com

    # non-interactive (e.g. CI / docker)
    python -m scripts.create_admin --email admin@example.com --password secret123

The script talks to whatever database ``DATABASE_URL`` points at (the same one
the API uses).
"""

from __future__ import annotations

import argparse
import getpass

import app.models  # noqa: F401 - register tables on Base.metadata
from app.core.database import SessionLocal, create_all_tables
from app.core.security import hash_password
from app.models.user import User
from app.services import auth_service


def create_or_promote_admin(email: str, password: str | None) -> str:
    """Create an admin with these credentials, or promote an existing user.

    Returns a short human-readable message describing what happened.
    """
    create_all_tables()
    db = SessionLocal()
    try:
        user = auth_service.get_user_by_email(db, email)
        if user is not None:
            user.is_admin = True
            if password:
                user.hashed_password = hash_password(password)
            db.commit()
            return f"Promoted existing user '{email}' to administrator."

        if not password:
            raise SystemExit("A password is required to create a new admin user.")

        db.add(
            User(email=email, hashed_password=hash_password(password), is_admin=True)
        )
        db.commit()
        return f"Created administrator '{email}'."
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or promote an admin user.")
    parser.add_argument("--email", required=True, help="Admin account email.")
    parser.add_argument(
        "--password",
        default=None,
        help="Admin password. If omitted you will be prompted (recommended).",
    )
    args = parser.parse_args()

    password = args.password or getpass.getpass("Admin password: ")
    print(create_or_promote_admin(args.email, password))


if __name__ == "__main__":
    main()
