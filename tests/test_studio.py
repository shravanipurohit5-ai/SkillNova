"""Offline tests for Project Studio, My Projects, and n8n automation.

Run from the ``backend/`` folder:

    python -m unittest discover -s ../tests -p "test_studio.py" -v

Uses a temporary SQLite DB, a fake AI provider for spec generation, and
a throwaway local HTTP server as the n8n webhook — no Ollama, no network.
"""

import json
import os
import tempfile
import threading
import unittest
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_tmp = tempfile.mkdtemp(prefix="skillnova-studio-test-")
os.environ["SKILLNOVA_DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["SKILLNOVA_AUTH_SECRET_KEY"] = "test-only-secret-value-1234567890"
os.environ.pop("SKILLNOVA_N8N_WEBHOOK_URL", None)
os.environ.pop("SKILLNOVA_N8N_WEBHOOK_SECRET", None)

from fastapi.testclient import TestClient

from app.ai.base import OllamaUnavailableError
from app.core.config import Settings, get_settings
from app.database.session import reset_engine_cache
from app.main import create_app
from app.studio import service as studio_service_module

_client = None


def setUpModule():
    global _client
    get_settings.cache_clear()
    reset_engine_cache()
    _client = TestClient(create_app())


def _signup(client, prefix="studio"):
    email = f"{prefix}-{uuid.uuid4().hex[:10]}@example.com"
    r = client.post(
        "/auth/signup",
        json={
            "name": "Studio Student",
            "email": email,
            "password": "passw0rd1",
            "confirm_password": "passw0rd1",
        },
    )
    assert r.status_code == 201, r.text
    return email, r.json()["access_token"]


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


VALID_SPEC = {
    "title": "Student Attendance System",
    "summary": "Record attendance and export reports.",
    "category": "Python",
    "difficulty": "Beginner",
    "technologies": ["Python", "SQLite"],
    "modules": [{"name": "attendance", "description": "Mark and list attendance"}],
    "entities": ["Student", "AttendanceRecord"],
    "endpoints": [
        {"method": "POST", "path": "/attendance", "description": "Mark attendance"}
    ],
    "folder_structure": ["app/main.py", "app/models.py", "README.md"],
    "dependencies": ["fastapi", "uvicorn"],
    "prerequisites": ["Python basics"],
    "setup_steps": ["python -m venv .venv", "pip install -r requirements.txt"],
    "run_steps": ["uvicorn app.main:app --port 8002"],
    "test_steps": ["python -m unittest discover -s tests"],
    "assumptions": ["Single school, local data only"],
}


class FakeProvider:
    name = "fake"
    calls = 0
    mode = "valid"  # valid | invalid | down

    def generate_json(self, *, system_prompt, user_prompt, model=None):
        FakeProvider.calls += 1
        if FakeProvider.mode == "down":
            raise OllamaUnavailableError("Ollama is down (fake).")
        if FakeProvider.mode == "invalid":
            return {"title": "Missing everything else"}
        return dict(VALID_SPEC)


class StudioSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = _client

    def test_natural_language_search(self):
        r = self.client.get("/studio/search", params={"query": "machine learning models"})
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertEqual(body["dataset_status"], "sample")
        self.assertTrue(body["projects"])
        top_categories = [p["category"] for p in body["projects"][:3]]
        self.assertIn("Machine Learning", top_categories)

    def test_filters_narrow_results(self):
        r = self.client.get(
            "/studio/search", params={"difficulty": "Beginner", "limit": 50}
        )
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["projects"])
        self.assertTrue(
            all(p["difficulty"] == "Beginner" for p in r.json()["projects"])
        )

        r = self.client.get("/studio/search", params={"technology": "Java"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["projects"])
        self.assertTrue(
            all(
                any("java" in t.lower() for t in p["technologies"])
                for p in r.json()["projects"]
            )
        )

    def test_project_detail_and_404(self):
        r = self.client.get("/studio/projects/student-attendance-system")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["title"], "Student Attendance System")
        self.assertEqual(r.json()["overview"], r.json()["description"])

        r = self.client.get("/studio/projects/no-such-project")
        self.assertEqual(r.status_code, 404)


class MyProjectsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = _client

    def test_crud_and_owner_isolation(self):
        _, token_a = _signup(self.client, "owner-a")
        _, token_b = _signup(self.client, "owner-b")

        r = self.client.post(
            "/projects",
            headers=_headers(token_a),
            json={
                "title": "My Attendance App",
                "description": "Track attendance",
                "category": "Python",
                "difficulty": "Beginner",
                "technologies": ["Python", "SQLite"],
                "source": "catalog",
                "catalog_id": "student-attendance-system",
            },
        )
        self.assertEqual(r.status_code, 201, r.text)
        project_id = r.json()["id"]
        self.assertEqual(r.json()["status"], "saved")

        # Owner sees it; the other student does not (404, not their data).
        r = self.client.get(f"/projects/{project_id}", headers=_headers(token_a))
        self.assertEqual(r.status_code, 200)
        r = self.client.get(f"/projects/{project_id}", headers=_headers(token_b))
        self.assertEqual(r.status_code, 404, r.text)
        r = self.client.get("/projects", headers=_headers(token_b))
        self.assertEqual(r.json(), [])

        # Update status/title works for the owner only.
        r = self.client.patch(
            f"/projects/{project_id}",
            headers=_headers(token_a),
            json={"status": "in_progress", "title": "Attendance App v2"},
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["status"], "in_progress")
        r = self.client.patch(
            f"/projects/{project_id}",
            headers=_headers(token_b),
            json={"status": "completed"},
        )
        self.assertEqual(r.status_code, 404)

        # Delete (owner) then confirm gone.
        r = self.client.delete(f"/projects/{project_id}", headers=_headers(token_a))
        self.assertEqual(r.status_code, 204)
        r = self.client.get(f"/projects/{project_id}", headers=_headers(token_a))
        self.assertEqual(r.status_code, 404)

    def test_projects_require_auth(self):
        self.assertEqual(self.client.get("/projects").status_code, 401)
        self.assertEqual(
            self.client.post("/projects", json={"title": "x"}).status_code, 401
        )
        self.assertEqual(
            self.client.post(
                "/studio/generate-specification",
                json={"project_id": "student-attendance-system"},
            ).status_code,
            401,
        )


class SpecGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = _client

    def setUp(self):
        FakeProvider.calls = 0
        FakeProvider.mode = "valid"
        self._original = studio_service_module.get_provider
        studio_service_module.get_provider = lambda settings: FakeProvider()

    def tearDown(self):
        studio_service_module.get_provider = self._original

    def test_generate_spec_validates_and_labels(self):
        _, token = _signup(self.client, "spec")
        r = self.client.post(
            "/studio/generate-specification",
            headers=_headers(token),
            json={"project_id": "student-attendance-system", "language": "en"},
        )
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertEqual(body["verification_status"], "ai-generated-not-verified")
        self.assertEqual(body["spec"]["title"], "Student Attendance System")
        self.assertEqual(body["spec"]["modules"][0]["name"], "attendance")

    def test_invalid_spec_retries_once_then_502(self):
        FakeProvider.mode = "invalid"
        _, token = _signup(self.client, "specbad")
        r = self.client.post(
            "/studio/generate-specification",
            headers=_headers(token),
            json={"project_id": "student-attendance-system"},
        )
        self.assertEqual(r.status_code, 502, r.text)
        self.assertEqual(FakeProvider.calls, 2)

    def test_provider_down_is_503(self):
        FakeProvider.mode = "down"
        _, token = _signup(self.client, "specdown")
        r = self.client.post(
            "/studio/generate-specification",
            headers=_headers(token),
            json={"project_id": "student-attendance-system"},
        )
        self.assertEqual(r.status_code, 503, r.text)

    def test_unknown_project_is_404(self):
        _, token = _signup(self.client, "spec404")
        r = self.client.post(
            "/studio/generate-specification",
            headers=_headers(token),
            json={"project_id": "does-not-exist"},
        )
        self.assertEqual(r.status_code, 404)


class _WebhookHandler(BaseHTTPRequestHandler):
    received = {}

    def do_POST(self):  # noqa: N802 (http.server naming)
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        _WebhookHandler.received = {
            "path": self.path,
            "secret": self.headers.get("X-SkillNova-Secret"),
            "body": json.loads(raw or b"{}"),
        }
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok": true}')

    def log_message(self, *args):
        pass


class N8nAutomationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = _client

    def test_status_unconfigured_is_honest(self):
        _, token = _signup(self.client, "n8n")
        r = self.client.get("/automation/n8n/status", headers=_headers(token))
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertFalse(body["configured"])
        self.assertIsNone(body["connected"])  # never claimed without a test
        self.assertIsNone(body["webhook_host"])

        r = self.client.post("/automation/n8n/test", headers=_headers(token))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["connected"])
        self.assertIsNone(r.json()["status_code"])
        self.assertIn("not configured", r.json()["message"])

    def test_status_requires_auth(self):
        self.assertEqual(self.client.get("/automation/n8n/status").status_code, 401)
        self.assertEqual(self.client.post("/automation/n8n/test").status_code, 401)

    def test_real_connection_against_local_webhook_server(self):
        from app.automation import service as automation_service

        server = ThreadingHTTPServer(("127.0.0.1", 0), _WebhookHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            settings = Settings(
                n8n_webhook_url=f"http://127.0.0.1:{port}/webhook/secret-path-value",
                n8n_webhook_secret="test-shared-secret",
            )
            status = automation_service.get_status(settings)
            self.assertTrue(status["configured"])
            self.assertEqual(status["webhook_host"], "127.0.0.1")
            self.assertNotIn("secret-path-value", json.dumps(status))
            self.assertNotIn("test-shared-secret", json.dumps(status))

            result = automation_service.test_connection(settings)
            self.assertTrue(result["connected"], result)
            self.assertEqual(result["status_code"], 200)
            self.assertEqual(
                _WebhookHandler.received["body"]["event"], "skillnova.test"
            )
            self.assertEqual(
                _WebhookHandler.received["secret"], "test-shared-secret"
            )
        finally:
            server.shutdown()


if __name__ == "__main__":
    unittest.main()
