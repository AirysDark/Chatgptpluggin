import os
import tempfile
import unittest
from unittest.mock import patch

_TEST_DIR = tempfile.mkdtemp(prefix="pupii-server-test-")
os.environ["PUPII_DATA_DIR"] = _TEST_DIR
os.environ["PUPII_LOGIN_EMAIL"] = "test@example.com"
os.environ["PUPII_LOGIN_PASSWORD"] = "test-password"
os.environ["OPENAI_API_KEY"] = "test-key"

from app import app
import webpanel


class PupiiServerTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        # Each test starts with a clean default admin login; these tests share
        # one temporary SQLite database for the module's lifetime.
        db = webpanel._connect()
        try:
            db.execute(
                "UPDATE admin_users SET password_hash=?, must_change=1",
                (webpanel._hash("admin"),),
            )
            db.execute("DELETE FROM admin_sessions")
            db.commit()
        finally:
            db.close()

    def login(self):
        response = self.client.post("/api/auth/login", json={
            "email": "test@example.com", "password": "test-password"
        })
        self.assertEqual(response.status_code, 200)

    def test_health_is_public(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["ok"])

    def test_login_creates_pupii_chat(self):
        self.login()
        response = self.client.get("/api/chats")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any(c["title"].lower() == "pupii" for c in response.get_json()["chats"]))

    def test_invalid_login_rejected(self):
        response = self.client.post("/api/auth/login", json={"email": "wrong", "password": "wrong"})
        self.assertEqual(response.status_code, 401)

    def test_chat_does_not_require_login(self):
        # The Android app uses the dedicated endpoint without app credentials.
        # Mock inference so this test never calls a real provider.
        with patch("app._provider_reply", return_value="Hello from Pupii!") as provider:
            response = self.client.post("/api/pupii/chat", json={"message": "hello"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["reply"], "Hello from Pupii!")
        self.assertTrue(response.get_json()["conversation_id"])
        provider.assert_called_once()


    def test_local_prompt_is_trimmed_to_context_window(self):
        from app import _fit_local_messages

        class FakeLlama:
            def n_ctx(self):
                return 512

            def tokenize(self, value, add_bos=False):
                return list(value)

            def detokenize(self, tokens):
                return bytes(tokens)

        messages = [
            {"role": "system", "content": "system instructions " * 100},
            {"role": "user", "content": "old question " * 30},
            {"role": "assistant", "content": "old answer " * 30},
            {"role": "user", "content": "latest question"},
        ]
        fitted = _fit_local_messages(messages, FakeLlama(), 128)
        self.assertEqual(fitted[-1]["content"], "latest question")
        self.assertEqual(fitted[0]["role"], "system")
        # Context budget is 512 - 128 output tokens - 96 safety tokens.
        estimated_tokens = sum(len(m["content"]) + 8 for m in fitted)
        self.assertLessEqual(estimated_tokens, 512 - 128 - 96)

    def test_chat_returns_local_generation_diagnostic(self):
        with patch("app._provider_reply", side_effect=RuntimeError(
            "Local model generation failed: ValueError: test diagnostic"
        )):
            response = self.client.post("/api/pupii/chat", json={"message": "hello"})
        self.assertEqual(response.status_code, 502)
        self.assertIn("ValueError: test diagnostic", response.get_json()["error"])

    def test_legacy_chat_alias_still_works(self):
        with patch("app._provider_reply", return_value="Hello from Pupii!") as provider:
            response = self.client.post("/chat", json={"message": "hello"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["reply"], "Hello from Pupii!")
        provider.assert_called_once()

    def test_local_provider_dispatches_without_remote_api_key(self):
        with patch("webpanel.get_provider_settings", return_value={
            "module": "local", "model": "test.gguf", "api_key": "", "base_url": ""
        }), patch("app._local_reply", return_value="Local model reply") as local:
            answer = __import__("app")._provider_reply([{"role": "user", "content": "hello"}])
        self.assertEqual(answer, "Local model reply")
        local.assert_called_once()

    def test_local_model_scanner_lists_supported_files(self):
        with tempfile.TemporaryDirectory() as module_dir:
            from pathlib import Path
            Path(module_dir, "SmolLM2-1.7B-Instruct-Q3_K_M.gguf").touch()
            Path(module_dir, "weights.safetensors").touch()
            Path(module_dir, "notes.txt").touch()
            with patch("webpanel.MODULE_DIR", Path(module_dir)):
                self.assertEqual(webpanel.list_local_models(), [
                    "SmolLM2-1.7B-Instruct-Q3_K_M.gguf", "weights.safetensors"
                ])

    def test_chat_route_is_post_only(self):
        self.assertEqual(self.client.get("/api/pupii/chat").status_code, 405)

    def test_chat_returns_provider_reply(self):
        self.login()
        chat = self.client.get("/api/chats").get_json()["chats"][0]
        self.client.post("/api/chats/open", json={"conversation_id": chat["conversation_id"]})
        with patch("app._provider_reply", return_value="Hello from Pupii!") as provider:
            response = self.client.post("/chat", json={
                "message": "hello", "conversation_id": chat["conversation_id"]
            })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["reply"], "Hello from Pupii!")
        provider.assert_called_once()

    def test_admin_chat_viewer_shows_saved_messages(self):
        login = self.client.post("/admin/login", data={"username": "admin", "password": "admin"})
        self.assertEqual(login.status_code, 302)
        changed = self.client.post("/admin/change-password", data={
            "password": "a-new-long-test-password", "confirm": "a-new-long-test-password"
        })
        self.assertEqual(changed.status_code, 200)
        with patch("app._provider_reply", return_value="Pupii test reply"):
            response = self.client.post("/api/pupii/chat", json={"message": "Show this in history"})
        self.assertEqual(response.status_code, 200)
        viewer = self.client.get("/admin/chat")
        self.assertEqual(viewer.status_code, 200)
        self.assertIn(b"Pupii Chat History", viewer.data)
        self.assertIn(b"Show this in history", viewer.data)
        self.assertIn(b"Pupii test reply", viewer.data)

    def test_admin_chat_viewer_requires_login(self):
        response = self.client.get("/admin/chat")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")

    def test_admin_error_log_viewer_shows_recent_log(self):
        from pathlib import Path
        with tempfile.TemporaryDirectory() as log_dir:
            log_path = Path(log_dir, "pupii-errors.log")
            log_path.write_text(
                "2026-12-11 10:00:00 UTC ERROR app: Example traceback line\\n",
                encoding="utf-8",
            )
            login = self.client.post("/admin/login", data={"username": "admin", "password": "admin"})
            self.assertEqual(login.status_code, 302)
            changed = self.client.post("/admin/change-password", data={
                "password": "a-new-long-test-password", "confirm": "a-new-long-test-password"
            })
            self.assertEqual(changed.status_code, 200)
            with patch("webpanel.ERROR_LOG_PATH", log_path):
                response = self.client.get("/admin/errors")
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"Pupii Error Log", response.data)
            self.assertIn(b"Example traceback line", response.data)

    def test_admin_error_log_viewer_requires_login(self):
        response = self.client.get("/admin/errors")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")

    def test_admin_first_login_forces_password_change(self):
        response = self.client.post("/admin/login", data={"username": "admin", "password": "admin"})
        self.assertEqual(response.status_code, 302)
        page = self.client.get("/")
        self.assertIn(b"Change your default password", page.data)
        denied = self.client.post("/admin/settings", data={
            "module": "openai", "base_url": "https://api.openai.com/v1", "model": "gpt-4o-mini"
        })
        self.assertEqual(denied.status_code, 403)
        changed = self.client.post("/admin/change-password", data={
            "password": "a-new-long-test-password", "confirm": "a-new-long-test-password"
        })
        self.assertEqual(changed.status_code, 200)
        self.assertIn(b"Password changed", changed.data)
        saved = self.client.post("/admin/settings", data={
            "module": "openai", "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini", "system_prompt": "Test prompt"
        })
        self.assertEqual(saved.status_code, 200)
        self.assertIn(b"AI settings saved", saved.data)


if __name__ == "__main__":
    unittest.main()
