"""Authentication: password hashing, JWT, register/login/profile logic."""

from app.auth.service import get_user_by_email, login, register, update_profile

__all__ = ["get_user_by_email", "login", "register", "update_profile"]
