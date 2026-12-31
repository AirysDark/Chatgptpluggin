import os
import tempfile
import unittest
from unittest.mock import patch

_TEST_DIR = tempfile.mkdtemp(prefix="pupii-server-test-")
os.environ["PUPII_DATA_DIR"] = _TEST_DIR
os.environ["PUPII_LOGIN_EMAIL"] = "test@example.com"
os.environ["PUPII_LOGIN_PASSWORD"] = "test-password"
os.environ["OPENAI_API_KEY"] = "test-key"

import support
from app import app
import webpanel


class PupiiServerTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        support.reset_state()

    def login(self):
        support.reset_state(claimed=True)
        response = self.client.post("/api/auth/login", json={
            "email": "test@example.com", "password": "test-password"
        })
        self.assertEqual(response.status_code, 200)

    def test_browser_chat_page_is_available_without_exposing_credentials(self):
        response = self.client.get("/chat-ui")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Sign in to Pupii", response.data)
        self.assertIn(b"/api/pupii/chat", response.data)
        self.assertIn(b"credentials:\"same-origin\"", response.data)
        self.assertNotIn(b"PUPII_API_KEYS", response.data)

    def test_browser_chat_page_recognises_existing_session(self):
        self.login()
        response = self.client.get("/chat-ui")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"/api/auth/me", response.data)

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
        support.reset_state(claimed=True)
        response = self.client.post("/api/auth/login", json={"email": "wrong", "password": "wrong"})
        self.assertEqual(response.status_code, 401)

    def test_chat_requires_authentication(self):
        support.reset_state(claimed=True)
        with patch("app._provider_reply") as provider:
            response = self.client.post("/api/pupii/chat", json={"message": "hello"})
        self.assertEqual(response.status_code, 401)
        provider.assert_not_called()

    def test_local_module_dispatches_to_local_model_and_ai_server_forwards(self):
        from app import _provider_reply
        with patch("webpanel.get_provider_settings", return_value={"module": "local"}), \
             patch("app._local_reply", return_value="Reply from local model") as local_reply:
            answer = _provider_reply([{"role": "user", "content": "hello"}])
            self.assertEqual(answer, "Reply from local model")
            local_reply.assert_called_once()
        with patch("webpanel.get_provider_settings", return_value={"module": "ai_server"}), \
             patch("app._ai_server_reply", return_value="Reply from AI-Server") as forwarded:
            answer = _provider_reply([{"role": "user", "content": "hello"}])
            self.assertEqual(answer, "Reply from AI-Server")
            forwarded.assert_called_once()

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

    def test_context_fitter_tokenizes_unchanged_content_only_once(self):
        from app import _fit_local_messages

        class CountingLlama:
            def __init__(self):
                self.calls = []

            def n_ctx(self):
                return 4096

            def tokenize(self, value, add_bos=False):
                content = value.decode("utf-8")
                self.calls.append(content)
                return list(value)

        llama = CountingLlama()
        messages = [
            {"role": "system", "content": "Stable system instructions"},
            {"role": "user", "content": "A short user message"},
        ]
        fitted = _fit_local_messages(messages, llama, 64)
        self.assertEqual(fitted, messages)
        self.assertEqual(llama.calls, ["Stable system instructions", "A short user message"])

    def test_truncation_reuses_tokens_from_context_budget_check(self):
        from app import _fit_local_messages, _LOCAL_SYSTEM_TOKEN_CACHE

        class CountingLlama:
            def __init__(self):
                self.calls = []

            def n_ctx(self):
                return 400

            def tokenize(self, value, add_bos=False):
                content = value.decode("utf-8")
                self.calls.append(content)
                return list(value)

            def detokenize(self, tokens):
                return bytes(tokens)

        llama = CountingLlama()
        _LOCAL_SYSTEM_TOKEN_CACHE.update(instance=None, content=None, tokens=None)
        long_system = "S" * 300
        messages = [
            {"role": "system", "content": long_system},
            {"role": "user", "content": "short question"},
        ]
        fitted = _fit_local_messages(messages, llama, 64)

        self.assertEqual(fitted[0]["role"], "system")
        self.assertLess(len(fitted[0]["content"]), len(long_system))
        self.assertEqual(llama.calls.count(long_system), 1)

    def test_system_prompt_tokenization_is_reused_across_turns(self):
        from app import _fit_local_messages, _LOCAL_SYSTEM_TOKEN_CACHE

        class CountingLlama:
            def __init__(self):
                self.calls = []

            def n_ctx(self):
                return 4096

            def tokenize(self, value, add_bos=False):
                content = value.decode("utf-8")
                self.calls.append(content)
                return list(value)

        llama = CountingLlama()
        _LOCAL_SYSTEM_TOKEN_CACHE.update(instance=None, content=None, tokens=None)
        system = "Stable Pupii system prompt"
        _fit_local_messages([
            {"role": "system", "content": system},
            {"role": "user", "content": "first question"},
        ], llama, 64)
        _fit_local_messages([
            {"role": "system", "content": system},
            {"role": "user", "content": "second question"},
        ], llama, 64)

        self.assertEqual(llama.calls.count(system), 1)
        self.assertEqual(llama.calls.count("first question"), 1)
        self.assertEqual(llama.calls.count("second question"), 1)

    def test_local_prompt_preserves_recent_conversation_for_varied_replies(self):
        from app import _compact_local_messages

        messages = [
            {"role": "system", "content": "S" * 3000},
            {"role": "user", "content": "old question"},
            {"role": "assistant", "content": "old answer"},
            {"role": "user", "content": "latest specific question"},
        ]
        with patch.dict(os.environ, {
            "PUPII_LOCAL_PROMPT_CHARS": "1800",
            "PUPII_LOCAL_HISTORY_MESSAGES": "6",
            "PUPII_LOCAL_HISTORY_CHARS": "3000",
        }):
            compact = _compact_local_messages(messages)
        self.assertEqual(compact[0]["role"], "system")
        self.assertTrue(compact[0]["content"].startswith("S" * 100))
        self.assertIn("RESPONSE VARIETY", compact[0]["content"])
        self.assertEqual([m["role"] for m in compact[1:]], ["user", "assistant", "user"])
        self.assertEqual(compact[-1]["content"], "latest specific question")
        self.assertIn("old answer", compact[2]["content"])

    def test_local_reply_uses_ai_server_inference_defaults(self):
        import sys
        import types
        from pathlib import Path
        from app import _local_reply

        class FakeLlama:
            def __init__(self, **kwargs):
                self.options = kwargs
                self.calls = []

            def n_ctx(self):
                return 2048

            def tokenize(self, value, add_bos=False):
                return list(value)

            def detokenize(self, tokens):
                return bytes(tokens)

            def create_chat_completion(self, **kwargs):
                self.calls.append(kwargs)
                if kwargs.get("stream"):
                    return iter([
                        {"choices": [{"delta": {"role": "assistant", "content": ""}}]},
                        {"choices": [{"delta": {"content": "Local "}}]},
                        {"choices": [{"delta": {"content": "test reply"}}]},
                    ])
                return {"choices": [{"message": {"content": "Local test reply"}}]}

        fake_instances = []
        def fake_constructor(**kwargs):
            instance = FakeLlama(**kwargs)
            fake_instances.append(instance)
            return instance

        fake_module = types.SimpleNamespace(Llama=fake_constructor)
        with tempfile.TemporaryDirectory() as temp_dir:
            module_dir = Path(temp_dir) / "module"
            module_dir.mkdir()
            (module_dir / "test.gguf").write_bytes(b"fake")
            with (
                patch("app.APP_DIR", Path(temp_dir)),
                patch("webpanel.get_provider_settings", return_value={
                    "model": "test.gguf", "system_prompt": "", "plugin_instructions": ""
                }),
                patch.dict(sys.modules, {"llama_cpp": fake_module}),
                patch.dict(os.environ, {
                    "PUPII_LOCAL_THREADS": "4",
                    "PUPII_LOCAL_THREADS_BATCH": "4",
                    "PUPII_LOCAL_BATCH": "256",
                    "PUPII_LOCAL_MAX_TOKENS": "32",
                }, clear=False),
            ):
                # Reset the process-local cache so this test verifies first-load and warm reuse.
                from app import _LOCAL_MODEL_CACHE
                _LOCAL_MODEL_CACHE.update(path=None, mtime=None, size=None, instance=None)
                messages = [
                    {"role": "system", "content": "You are Pupii."},
                    {"role": "user", "content": "hello"},
                ]
                reply = _local_reply(messages)
                warm_reply = _local_reply(messages)

        self.assertEqual(reply, "Local test reply")
        self.assertEqual(warm_reply, "Local test reply")
        self.assertEqual(len(fake_instances), 1, "Warm request should reuse the loaded model")
        self.assertEqual(len(fake_instances[0].calls), 2)
        options = fake_instances[0].options
        self.assertEqual(options["n_threads"], 4)
        self.assertEqual(options["n_threads_batch"], 4)
        self.assertEqual(options["n_batch"], 256)
        call = fake_instances[0].calls[0]
        self.assertEqual(call["max_tokens"], 32)
        self.assertEqual(call["temperature"], 0.75)
        self.assertEqual(call["top_p"], 0.9)
        self.assertEqual(call["repeat_penalty"], 1.18)
        self.assertTrue(call["stream"])

    def test_chat_returns_local_generation_diagnostic(self):
        support.reset_state(claimed=True)
        with patch("app._provider_reply", side_effect=RuntimeError(
            "Local model generation failed: ValueError: test diagnostic"
        )):
            response = self.client.post("/api/pupii/chat", json={"message": "hello"}, headers=support.AUTH)
        self.assertEqual(response.status_code, 502)
        self.assertIn("ValueError: test diagnostic", response.get_json()["error"])

    def test_legacy_chat_alias_still_works(self):
        support.reset_state(claimed=True)
        with patch("app._provider_reply", return_value="Hello from Pupii!") as provider:
            response = self.client.post("/chat", json={"message": "hello"}, headers=support.AUTH)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["reply"], "Hello from Pupii!")
        provider.assert_called_once()

    def test_local_provider_dispatches_to_local_model_without_remote_api_key(self):
        with patch("webpanel.get_provider_settings", return_value={
            "module": "local", "model": "test.gguf", "api_key": "", "base_url": ""
        }), patch("app._local_reply", return_value="Local model reply") as local_reply:
            answer = __import__("app")._provider_reply([{"role": "user", "content": "hello"}])
        self.assertEqual(answer, "Local model reply")
        local_reply.assert_called_once()

    def test_local_model_scanner_lists_gguf_files_only(self):
        with tempfile.TemporaryDirectory() as module_dir:
            from pathlib import Path
            Path(module_dir, "SmolLM2-1.7B-Instruct-Q3_K_M.gguf").touch()
            Path(module_dir, "weights.safetensors").touch()
            Path(module_dir, "notes.txt").touch()
            with patch("webpanel.MODULE_DIR", Path(module_dir)):
                self.assertEqual(webpanel.list_local_models(), [
                    "SmolLM2-1.7B-Instruct-Q3_K_M.gguf"
                ])

    def test_chat_route_is_post_only(self):
        self.assertEqual(self.client.get("/api/pupii/chat").status_code, 405)

    def test_chat_returns_provider_reply(self):
        support.reset_state(claimed=True)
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
        login = self.client.post("/admin/login", data={"username": "admin", "password": support.SETUP_PASSWORD})
        self.assertEqual(login.status_code, 302)
        changed = self.client.post("/admin/change-password", data={
            "password": "a-new-long-test-password", "confirm": "a-new-long-test-password"
        })
        self.assertEqual(changed.status_code, 200)
        with patch("app._provider_reply", return_value="Pupii test reply"):
            response = self.client.post("/api/pupii/chat", json={"message": "Show this in history"}, headers=support.AUTH)
        self.assertEqual(response.status_code, 200)
        viewer = self.client.get("/admin/chat")
        self.assertEqual(viewer.status_code, 200)
        self.assertIn(b"Pupii Chat History", viewer.data)
        self.assertIn(b"Show this in history", viewer.data)
        self.assertIn(b"Pupii test reply", viewer.data)

    def test_admin_chat_viewer_requires_login(self):
        response = self.client.get("/admin/chat")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/admin")

    def test_admin_error_log_viewer_shows_recent_log(self):
        from pathlib import Path
        with tempfile.TemporaryDirectory() as log_dir:
            log_path = Path(log_dir, "pupii-errors.log")
            log_path.write_text(
                "2026-12-11 10:00:00 UTC ERROR app: Example traceback line\\n",
                encoding="utf-8",
            )
            login = self.client.post("/admin/login", data={"username": "admin", "password": support.SETUP_PASSWORD})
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
        self.assertEqual(response.headers["Location"], "/admin")

    def test_admin_first_login_forces_password_change(self):
        response = self.client.post("/admin/login", data={"username": "admin", "password": support.SETUP_PASSWORD})
        self.assertEqual(response.status_code, 302)
        page = self.client.get("/admin")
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
