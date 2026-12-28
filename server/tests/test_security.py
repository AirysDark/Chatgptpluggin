import json
import os
import sqlite3
import unittest
from unittest.mock import patch

import support
import app as server
import security
import webpanel

app = server.app
ALICE = support.AUTH
BOB = {"Authorization": "Bearer " + support.BOB_KEY}


class Base(unittest.TestCase):
    claimed = True

    def setUp(self):
        app.config.update(TESTING=True)
        env = patch.dict(os.environ, {
            "PUPII_ADMIN_PASSWORD": support.SETUP_PASSWORD,
            "PUPII_API_KEYS": "alice:%s,bob:%s" % (support.API_KEY, support.BOB_KEY),
            "PUPII_LOGIN_EMAIL": "test@example.com",
            "PUPII_LOGIN_PASSWORD": "test-password",
        })
        env.start()
        self.addCleanup(env.stop)
        support.reset_state(claimed=self.claimed)
        db = sqlite3.connect(str(server.DB_PATH))
        db.executescript("DELETE FROM messages; DELETE FROM chats; DELETE FROM ai_server_state; DELETE FROM sessions;")
        db.commit()
        db.close()
        self.client = app.test_client()

    def chat(self, headers, message="hello", client=None, **extra):
        return (client or self.client).post("/chat", json={"message": message, **extra}, headers=headers)

    def admin_login(self, password, **kwargs):
        return self.client.post("/admin/login", data={"username": "admin", "password": password}, **kwargs)


class ApiAuthTests(Base):
    def test_missing_wrong_and_short_keys_are_rejected(self):
        os.environ["PUPII_API_KEYS"] += ",carol:short"
        with patch("app._provider_reply") as provider:
            for headers in ({}, {"Authorization": "Bearer wrong"}, {"Authorization": "Bearer short"}):
                for path in ("/chat", "/api/pupii/chat"):
                    response = self.client.post(path, json={"message": "hi"}, headers=headers)
                    self.assertEqual(response.status_code, 401)
        provider.assert_not_called()

    def test_bearer_and_x_api_key_are_accepted(self):
        with patch("app._provider_reply", return_value="ok"):
            self.assertEqual(self.chat(ALICE).status_code, 200)
            self.assertEqual(self.chat({"X-API-Key": support.API_KEY}).status_code, 200)

    def test_no_configured_keys_fails_closed(self):
        os.environ["PUPII_API_KEYS"] = ""
        self.assertEqual(self.chat(ALICE).status_code, 401)

    def test_key_shared_by_two_users_is_rejected(self):
        os.environ["PUPII_API_KEYS"] = "a:%s,b:%s" % (support.API_KEY, support.API_KEY)
        self.assertEqual(self.chat(ALICE).status_code, 401)

    def test_weak_session_password_disables_login(self):
        os.environ["PUPII_LOGIN_PASSWORD"] = "short"
        response = self.client.post("/api/auth/login", json={"email": "test@example.com", "password": "short"})
        self.assertEqual(response.status_code, 503)


class ChatRateLimitTests(Base):
    def test_limit_is_configurable_and_per_ip(self):
        with patch.dict(os.environ, {"PUPII_CHAT_RATE_LIMIT": "2", "RAILWAY_ENVIRONMENT_ID": "x"}), \
                patch("app._provider_reply", return_value="ok"):
            first = {**ALICE, "X-Real-IP": "203.0.113.1"}
            self.assertEqual([self.chat(first).status_code for _ in range(3)], [200, 200, 429])
            self.assertGreater(int(self.chat(first).headers["Retry-After"]), 0)
            self.assertEqual(self.chat({**ALICE, "X-Real-IP": "203.0.113.2"}).status_code, 200)

    def test_wrong_keys_count_towards_limit(self):
        with patch.dict(os.environ, {"PUPII_CHAT_RATE_LIMIT": "1"}):
            self.assertEqual(self.chat({}).status_code, 401)
            self.assertEqual(self.chat(ALICE).status_code, 429)

    def test_window_expires(self):
        with patch.dict(os.environ, {"PUPII_CHAT_RATE_LIMIT": "1", "PUPII_CHAT_RATE_WINDOW_SECONDS": "60"}), \
                patch("app._provider_reply", return_value="ok"):
            with patch("security.time.time", return_value=1000.0):
                self.assertEqual(self.chat(ALICE).status_code, 200)
                self.assertEqual(self.chat(ALICE).status_code, 429)
            with patch("security.time.time", return_value=1061.0):
                self.assertEqual(self.chat(ALICE).status_code, 200)

    def test_forwarding_headers_are_ignored_without_a_trusted_proxy(self):
        with patch.dict(os.environ, {"PUPII_CHAT_RATE_LIMIT": "1"}):
            self.chat({"X-Real-IP": "203.0.113.1", "X-Forwarded-For": "203.0.113.1"})
            self.assertEqual(self.chat({"X-Real-IP": "203.0.113.2"}).status_code, 429)


class LoginLockoutTests(Base):
    def test_admin_lockout_blocks_correct_password_then_expires(self):
        with patch.dict(os.environ, {"PUPII_LOGIN_MAX_ATTEMPTS": "3", "PUPII_LOGIN_LOCKOUT_SECONDS": "100"}):
            with patch("security.time.time", return_value=1000.0):
                self.assertEqual([self.admin_login("nope").status_code for _ in range(3)], [401] * 3)
                locked = self.admin_login(support.NEW_PASSWORD)
                self.assertEqual(locked.status_code, 429)
                self.assertEqual(locked.headers["Retry-After"], "100")
            with patch("security.time.time", return_value=1101.0):
                self.assertEqual(self.admin_login(support.NEW_PASSWORD).status_code, 302)

    def test_api_login_lockout(self):
        body = {"email": "test@example.com", "password": "nope"}
        codes = [self.client.post("/api/auth/login", json=body).status_code for _ in range(6)]
        self.assertEqual(codes, [401] * 5 + [429])

    def test_success_resets_the_counter(self):
        for _ in range(3):
            for _ in range(4):
                self.admin_login("nope")
            self.assertEqual(self.admin_login(support.NEW_PASSWORD).status_code, 302)


class AdminBootstrapTests(Base):
    claimed = False

    def test_default_admin_password_is_never_accepted(self):
        self.assertEqual(self.admin_login("admin").status_code, 401)

    def test_legacy_default_account_is_replaced(self):
        db = webpanel._connect()
        db.execute("UPDATE admin_users SET password_hash=?", (webpanel._hash("admin"),))
        db.commit()
        db.close()
        webpanel._sync_bootstrap_admin()
        self.assertEqual(self.admin_login("admin").status_code, 401)
        self.assertEqual(self.admin_login(support.SETUP_PASSWORD).status_code, 302)

    def test_unset_or_weak_setup_password_disables_sign_in(self):
        for value in ("", "admin", "short", "aaaaaaaaaaaaaaaa"):
            support.reset_state()
            os.environ["PUPII_ADMIN_PASSWORD"] = value
            self.assertEqual(self.admin_login(value or "admin").status_code, 401, value)
        self.assertIn(b"Admin sign-in is disabled", self.client.get("/admin").data)

    def test_chat_and_api_login_closed_until_password_changed(self):
        self.assertEqual(self.chat(ALICE).status_code, 503)
        login = self.client.post("/api/auth/login", json={"email": "test@example.com", "password": "test-password"})
        self.assertEqual(login.status_code, 503)

    def test_forced_change_rejects_reuse_and_weak_passwords(self):
        self.admin_login(support.SETUP_PASSWORD)
        for value in (support.SETUP_PASSWORD, "aaaaaaaaaaaaaa"):
            response = self.client.post("/admin/change-password", data={"password": value, "confirm": value})
            self.assertEqual(response.status_code, 400)
        response = self.client.post("/admin/change-password", data={
            "password": support.NEW_PASSWORD, "confirm": support.NEW_PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.client.post("/admin/logout")
        webpanel._sync_bootstrap_admin()
        self.assertEqual(self.admin_login(support.SETUP_PASSWORD).status_code, 401)
        self.assertEqual(self.admin_login(support.NEW_PASSWORD).status_code, 302)


class IsolationTests(Base):
    def history(self, provider):
        return " ".join(m["content"] for m in provider.call_args.args[0][1:])

    def test_users_cannot_read_or_write_each_others_conversations(self):
        with patch("app._provider_reply", return_value="ok") as provider:
            alice = self.chat(ALICE, "alice secret").get_json()["conversation_id"]
            bob = self.chat(BOB, "bob hello", conversation_id=alice).get_json()["conversation_id"]
            self.assertNotEqual(alice, bob)
            self.assertNotIn("alice secret", self.history(provider))
            intruder = app.test_client()
            intruder.set_cookie("AI_chat", alice)
            self.assertEqual(self.chat(BOB, client=intruder).get_json()["conversation_id"], bob)
            self.assertNotIn("alice secret", self.history(provider))
        listed = self.client.get("/api/chats", headers=BOB).get_json()["chats"]
        self.assertEqual([c["conversation_id"] for c in listed], [bob])
        opened = self.client.post("/api/chats/open", json={"conversation_id": alice}, headers=BOB)
        self.assertEqual(opened.status_code, 404)

    def test_session_user_is_separate_from_key_users(self):
        with patch("app._provider_reply", return_value="ok"):
            alice = self.chat(ALICE).get_json()["conversation_id"]
            login = self.client.post("/api/auth/login", json={
                "email": "test@example.com", "password": "test-password"})
            self.assertEqual(login.status_code, 200)
            self.assertNotEqual(self.chat({}).get_json()["conversation_id"], alice)

    def test_ai_server_conversation_ids_are_not_shared(self):
        sent = []

        class Response:
            def __init__(self, number):
                self.number = number

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return json.dumps({"ok": True, "reply": "r", "conversation_id": "up-%d" % self.number}).encode()

        def fake_urlopen(req, timeout):
            sent.append(json.loads(req.data))
            return Response(len(sent))

        with patch("app.urllib.request.urlopen", fake_urlopen):
            for headers in (ALICE, BOB, ALICE):
                self.assertEqual(self.chat(headers).status_code, 200)
        self.assertNotIn("conversation_id", sent[1])
        self.assertEqual(sent[2]["conversation_id"], "up-1")

    def test_old_database_is_migrated_without_exposing_history(self):
        db = sqlite3.connect(str(server.DB_PATH))
        db.executescript("""
            DROP TABLE messages; DROP TABLE chats;
            CREATE TABLE chats (conversation_id TEXT PRIMARY KEY, title TEXT NOT NULL, updated_at INTEGER NOT NULL);
            CREATE TABLE messages (id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL,
                role TEXT NOT NULL, content TEXT NOT NULL, created_at INTEGER NOT NULL);
            INSERT INTO chats VALUES ('old', 'pupii', 1);
        """)
        db.close()
        server._init_db()
        with patch("app._provider_reply", return_value="ok"):
            self.assertNotEqual(self.chat(ALICE, conversation_id="old").get_json()["conversation_id"], "old")
        server._init_db()
        db = sqlite3.connect(str(server.DB_PATH))
        owner = db.execute("SELECT owner FROM chats WHERE conversation_id='old'").fetchone()[0]
        db.close()
        self.assertEqual(owner, "test@example.com")


class SecretExposureTests(Base):
    def test_pages_never_contain_secrets(self):
        secrets_env = {"RAILWAY_ENVIRONMENT_ID": "x", "OPENAI_API_KEY": "sk-openai-secret",
                       "HF_TOKEN": "hf-secret-token", "PUPII_PROVIDER_API_KEY": "provider-secret"}
        with patch.dict(os.environ, secrets_env):
            self.admin_login(support.NEW_PASSWORD)
            body = b"".join(self.client.get(path).data for path in ("/", "/admin", "/chat-ui", "/docs", "/docs/api/status"))
        for value in [*secrets_env.values(), support.API_KEY, support.SETUP_PASSWORD, "test-password"][1:]:
            self.assertNotIn(value.encode(), body)

    def test_railway_uses_only_the_matching_environment_key(self):
        with patch.dict(os.environ, {"RAILWAY_ENVIRONMENT_ID": "x", "HF_TOKEN": "hf-value",
                                     "OPENAI_API_KEY": "openai-value"}):
            self.assertEqual(webpanel._provider_api_key("openai", "saved-in-db"), "openai-value")
            self.assertEqual(webpanel._provider_api_key("huggingface", None), "hf-value")
            self.assertEqual(webpanel._provider_api_key("custom", "saved-in-db"), "")


if __name__ == "__main__":
    unittest.main()
