import os

from database import get_db
from models import User


def seed_database():
    """Seed minimal data (idempotent).

    This is intentionally conservative and should only be enabled via `SEED_DB=1`.
    """
    db = get_db()
    if db is None:
        return

    admin_email = os.getenv("SEED_ADMIN_EMAIL", "admin@example.com")
    admin_username = os.getenv("SEED_ADMIN_USERNAME", "admin")
    admin_password = os.getenv("SEED_ADMIN_PASSWORD", "admin1234")

    existing = User.find_by_email(admin_email)
    if existing:
        return

    User.create(
        username=admin_username,
        email=admin_email,
        password=admin_password,
        role="admin",
        full_name="Administrator",
    )
