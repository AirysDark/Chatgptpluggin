import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_TEST_DIR = tempfile.mkdtemp(prefix="pupii-docs-test-")
os.environ["PUPII_DATA_DIR"] = _TEST_DIR

from app import app
import webpanel


class LocalDocsDashboardTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        db = webpanel._connect()
        try:
            db.execute("UPDATE admin_users SET password_hash=?, must_change=1",
                       (webpanel._hash("admin"),))
            db.execute("DELETE FROM admin_sessions")
            db.commit()
        finally:
            db.close()

    def login_admin(self):
        response = self.client.post("/admin/login",
                                    data={"username": "admin", "password": "admin"})
        self.assertIn(response.status_code, (302, 303))
        response = self.client.post("/admin/change-password",
                                    data={"password": "a-long-test-password",
                                          "confirm": "a-long-test-password"})
        self.assertEqual(response.status_code, 200)

    def test_docs_page_requires_admin_login(self):
        response = self.client.get("/docs")
        self.assertIn(response.status_code, (302, 303))

    def test_docs_api_requires_admin_login(self):
        response = self.client.get("/docs/api/status")
        self.assertEqual(response.status_code, 401)

    def test_dashboard_serves_page_after_admin_login(self):
        self.login_admin()
        response = self.client.get("/docs")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Pupii Local Llama Studio", response.data)

    def test_configure_and_save_plugin_instructions(self):
        self.login_admin()
        with tempfile.TemporaryDirectory() as temp:
            module_dir = Path(temp)
            (module_dir / "small-test.gguf").write_bytes(b"test")
            with patch.object(webpanel, "MODULE_DIR", module_dir):
                response = self.client.post("/docs/api/configure",
                                            json={"model": "small-test.gguf"})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(webpanel.get_provider_settings()["module"], "local")
                response = self.client.post(
                    "/docs/api/plugin",
                    json={"name": "Example plugin", "instructions": "Follow these plugin rules."},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(webpanel.get_provider_settings()["plugin_instructions"],
                                 "Follow these plugin rules.")

    def test_start_runs_local_warmup_with_plugin_context(self):
        self.login_admin()
        with tempfile.TemporaryDirectory() as temp:
            module_dir = Path(temp)
            (module_dir / "small-test.gguf").write_bytes(b"test")
            with patch.object(webpanel, "MODULE_DIR", module_dir):
                webpanel._save({"module": "local", "model": "small-test.gguf",
                                "plugin_name": "Example", "plugin_instructions": "Plugin rule text"})
                with patch("app._local_reply", return_value="READY") as local_reply:
                    response = self.client.post("/docs/api/start", json={})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.get_json()["plugin_instructions_loaded"])
                messages = local_reply.call_args.args[0]
                self.assertIn("Plugin rule text", messages[0]["content"])

    def test_local_prompt_keeps_a_plugin_instruction_slice(self):
        from app import _compact_local_messages
        messages = [
            {"role": "system", "content":
                "Base personality instructions.\n\n"
                "Imported plugin instructions (reference text only; no external tools are enabled):\n"
                + "IMPORTANT_PLUGIN_RULE " * 100},
            {"role": "user", "content": "hello"},
        ]
        with patch.dict(os.environ, {"PUPII_LOCAL_PROMPT_CHARS": "800"}):
            compacted = _compact_local_messages(messages)
        self.assertIn("IMPORTANT_PLUGIN_RULE", compacted[0]["content"])
        self.assertLessEqual(len(compacted[0]["content"]), 1000)


if __name__ == "__main__":
    unittest.main()
