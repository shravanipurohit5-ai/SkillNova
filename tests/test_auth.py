"""Offline tests for authentication (FastAPI + JWT + hashed passwords).

Run from the ``backend/`` folder (so ``app`` is importable):

    python -m unittest discover -s ../tests -p "test_auth.py" -v

Uses a temporary SQLite database and a test-only JWT secret — no server
or network needed. Set env BEFORE importing the app.
"""

import os
import re
import tempfile
import unittest
import uuid
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="skillnova-auth-test-")
os.environ["SKILLNOVA_DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["SKILLNOVA_AUTH_SECRET_KEY"] = "test-only-secret-value-1234567890"
# Console mail backend: reset emails are appended to this file (dev only),
# which lets the reset-flow test read the real emailed link.
os.environ["SKILLNOVA_EMAIL_BACKEND"] = "console"
os.environ["SKILLNOVA_EMAIL_CONSOLE_FILE"] = f"{_tmp}/emails.log"

from fastapi.testclient import TestClient

from app.auth.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    needs_rehash,
    verify_password,
)
from app.core.config import get_settings
from app.database.session import reset_engine_cache
from app.main import create_app

_client = None


def setUpModule():
    global _client
    get_settings.cache_clear()
    reset_engine_cache()
    _client = TestClient(create_app())


def _unique_email(prefix="student"):
    return f"{prefix}-{uuid.uuid4().hex[:10]}@example.com"


def _signup(client, email=None, password="passw0rd1"):
    email = email or _unique_email()
    return client.post(
        "/auth/signup",
        json={
            "name": "Test Student",
            "email": email,
            "password": password,
            "confirm_password": password,
        },
    )


class PasswordAndJwtTests(unittest.TestCase):
    def test_hash_is_salted_and_verifies(self):
        hashed = hash_password("correct horse 9")
        self.assertNotIn("correct horse 9", hashed)
        self.assertTrue(hashed.startswith("$2b$12$"), hashed)
        self.assertTrue(verify_password("correct horse 9", hashed))
        self.assertFalse(verify_password("wrong horse 9", hashed))
        # Fresh salt per hash: same password, different stored hashes.
        self.assertNotEqual(hashed, hash_password("correct horse 9"))
        self.assertFalse(needs_rehash(hashed))

    def test_legacy_pbkdf2_hash_still_verifies(self):
        # A hash produced by the previous PBKDF2 scheme must still verify
        # (and be flagged for transparent bcrypt upgrade on login).
        import base64
        import hashlib
        import secrets as _secrets

        salt = _secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", b"legacy-pass-9", salt, 600_000)
        legacy = "$".join(
            [
                "pbkdf2_sha256",
                "600000",
                base64.b64encode(salt).decode("ascii"),
                base64.b64encode(digest).decode("ascii"),
            ]
        )
        self.assertTrue(verify_password("legacy-pass-9", legacy))
        self.assertFalse(verify_password("nope-9", legacy))
        self.assertTrue(needs_rehash(legacy))

    def test_jwt_roundtrip_and_tamper_detection(self):
        settings = get_settings()
        token = create_access_token(42, "a@example.com", settings)
        payload = decode_access_token(token, settings)
        self.assertEqual(payload["sub"], "42")
        with self.assertRaises(Exception):
            decode_access_token(token + "x", settings)


class AuthApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = _client

    def test_signup_login_and_me_flow(self):
        email = _unique_email()
        r = _signup(self.client, email)
        self.assertEqual(r.status_code, 201, r.text)
        body = r.json()
        self.assertEqual(body["token_type"], "bearer")
        self.assertTrue(body["access_token"])
        user = body["user"]
        self.assertEqual(user["email"], email)
        self.assertIsNone(user["account_type"])  # profile not set yet
        self.assertNotIn("password", r.text.lower().split("access_token")[1])

        r = self.client.post(
            "/auth/login", json={"email": email, "password": "passw0rd1"}
        )
        self.assertEqual(r.status_code, 200, r.text)
        token = r.json()["access_token"]

        r = self.client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["email"], email)

    def test_duplicate_signup_is_409(self):
        email = _unique_email()
        self.assertEqual(_signup(self.client, email).status_code, 201)
        r = _signup(self.client, email)
        self.assertEqual(r.status_code, 409, r.text)
        self.assertIn("already exists", r.json()["error"]["message"])

    def test_weak_and_mismatched_passwords_rejected_without_echo(self):
        email = _unique_email()
        # Mismatched passwords:
        r = self.client.post(
            "/auth/signup",
            json={
                "name": "Test",
                "email": email,
                "password": "Str0ngPass9",
                "confirm_password": "Str0ngPass8",
            },
        )
        self.assertEqual(r.status_code, 422, r.text)
        self.assertNotIn("Str0ngPass9", r.text)
        self.assertNotIn("Str0ngPass8", r.text)

        r = self.client.post(
            "/auth/signup",
            json={
                "name": "Test",
                "email": email,
                "password": "onlyletters",
                "confirm_password": "onlyletters",
            },
        )
        self.assertEqual(r.status_code, 422, r.text)
        self.assertNotIn("onlyletters", r.text)

    def test_login_failures_are_generic_401(self):
        email = _unique_email()
        self.assertEqual(_signup(self.client, email).status_code, 201)
        wrong_pw = self.client.post(
            "/auth/login", json={"email": email, "password": "badpass99"}
        )
        unknown = self.client.post(
            "/auth/login",
            json={"email": _unique_email("ghost"), "password": "badpass99"},
        )
        self.assertEqual(wrong_pw.status_code, 401)
        self.assertEqual(unknown.status_code, 401)
        self.assertEqual(
            wrong_pw.json()["error"]["message"],
            unknown.json()["error"]["message"],
        )

    def test_protected_routes_require_valid_token(self):
        self.assertEqual(self.client.get("/auth/me").status_code, 401)
        self.assertEqual(
            self.client.get(
                "/auth/me", headers={"Authorization": "Bearer junk.token.here"}
            ).status_code,
            401,
        )
        self.assertEqual(
            self.client.patch(
                "/auth/me/profile", json={"level": "beginner"}
            ).status_code,
            401,
        )

    def test_profile_update_persists_and_validates(self):
        r = _signup(self.client)
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        r = self.client.patch(
            "/auth/me/profile",
            headers=headers,
            json={
                "account_type": "engineering",
                "level": "intermediate",
                "interests": ["python", "ai", "python"],
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        updated = r.json()
        self.assertEqual(updated["account_type"], "engineering")
        self.assertEqual(updated["level"], "intermediate")
        self.assertEqual(updated["interests"], ["python", "ai"])  # de-duped

        r = self.client.get("/auth/me", headers=headers)
        self.assertEqual(r.json()["interests"], ["python", "ai"])

        r = self.client.patch(
            "/auth/me/profile", headers=headers, json={"interests": ["cooking"]}
        )
        self.assertEqual(r.status_code, 422, r.text)

    def _latest_reset_token(self):
        log = Path(os.environ["SKILLNOVA_EMAIL_CONSOLE_FILE"]).read_text(
            encoding="utf-8"
        )
        tokens = re.findall(r"reset_token=([A-Za-z0-9_\-]+)", log)
        self.assertTrue(tokens, "no reset link was written by the console backend")
        return tokens[-1]

    def test_logout_revokes_token_server_side(self):
        email = _unique_email("logout")
        r = _signup(self.client, email)
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        self.assertEqual(self.client.get("/auth/me", headers=headers).status_code, 200)

        r = self.client.post("/auth/logout", headers=headers)
        self.assertEqual(r.status_code, 200, r.text)
        # Same token is now rejected everywhere (server-side revocation).
        self.assertEqual(self.client.get("/auth/me", headers=headers).status_code, 401)
        self.assertEqual(
            self.client.post("/auth/logout", headers=headers).status_code, 401
        )

        # Logging in again issues a fresh, working token.
        r = self.client.post(
            "/auth/login", json={"email": email, "password": "passw0rd1"}
        )
        self.assertEqual(r.status_code, 200, r.text)
        fresh = r.json()["access_token"]
        self.assertEqual(
            self.client.get(
                "/auth/me", headers={"Authorization": f"Bearer {fresh}"}
            ).status_code,
            200,
        )

    def test_password_reset_flow_via_console_email(self):
        email = _unique_email("reset")
        self.assertEqual(
            _signup(self.client, email, password="oldpass9x").status_code, 201
        )
        r = self.client.post(
            "/auth/login", json={"email": email, "password": "oldpass9x"}
        )
        old_token = r.json()["access_token"]

        r = self.client.post("/auth/forgot-password", json={"email": email})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(r.json()["email_configured"])
        raw_token = self._latest_reset_token()

        # Bad token rejected:
        r = self.client.post(
            "/auth/reset-password",
            json={
                "token": "not-a-real-token",
                "new_password": "newpass9y",
                "confirm_password": "newpass9y",
            },
        )
        self.assertEqual(r.status_code, 400, r.text)

        r = self.client.post(
            "/auth/reset-password",
            json={
                "token": raw_token,
                "new_password": "newpass9y",
                "confirm_password": "newpass9y",
            },
        )
        self.assertEqual(r.status_code, 200, r.text)

        # Single-use: replaying the same link fails.
        r = self.client.post(
            "/auth/reset-password",
            json={
                "token": raw_token,
                "new_password": "another9z",
                "confirm_password": "another9z",
            },
        )
        self.assertEqual(r.status_code, 400, r.text)

        # Old password dead, new password works, old JWT invalidated.
        self.assertEqual(
            self.client.post(
                "/auth/login", json={"email": email, "password": "oldpass9x"}
            ).status_code,
            401,
        )
        self.assertEqual(
            self.client.post(
                "/auth/login", json={"email": email, "password": "newpass9y"}
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(
                "/auth/me", headers={"Authorization": f"Bearer {old_token}"}
            ).status_code,
            401,
        )

    def test_forgot_unknown_email_is_generic_and_sends_nothing(self):
        log_path = Path(os.environ["SKILLNOVA_EMAIL_CONSOLE_FILE"])
        before = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
        ghost = _unique_email("ghost")
        r = self.client.post("/auth/forgot-password", json={"email": ghost})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(r.json()["email_configured"])
        after = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
        self.assertEqual(after, before)
        self.assertNotIn(ghost, after[len(before):])

    def test_legacy_pbkdf2_user_is_upgraded_to_bcrypt_on_login(self):
        import base64
        import hashlib
        import secrets as _secrets

        from app.database.session import get_session_factory
        from app.models.user import User

        email = _unique_email("legacy")
        salt = _secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", b"legacypw9", salt, 600_000)
        legacy = "$".join(
            [
                "pbkdf2_sha256",
                "600000",
                base64.b64encode(salt).decode("ascii"),
                base64.b64encode(digest).decode("ascii"),
            ]
        )
        db = get_session_factory()()
        try:
            db.add(User(name="Legacy User", email=email, password_hash=legacy))
            db.commit()
        finally:
            db.close()

        r = self.client.post(
            "/auth/login", json={"email": email, "password": "legacypw9"}
        )
        self.assertEqual(r.status_code, 200, r.text)

        db = get_session_factory()()
        try:
            stored = db.query(User).filter(User.email == email).one().password_hash
        finally:
            db.close()
        self.assertTrue(stored.startswith("$2b$"), stored)

    def test_existing_endpoints_still_work(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        r = self.client.post(
            "/recommendations/projects",
            json={"interests": "ml", "skills": ["python"]},
        )
        self.assertEqual(r.status_code, 200, r.text)


if __name__ == "__main__":
    unittest.main()
