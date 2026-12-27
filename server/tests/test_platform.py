"""Homepage, navigation, chat history and admin routing."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("PUPII_DATA_DIR", tempfile.mkdtemp(prefix="pupii-platform-test-"))

import support
import app as pupii
import security


class PlatformTests(unittest.TestCase):
    def setUp(self):
        pupii.app.config.update(TESTING=True)
        self.client = pupii.app.test_client()
        support.reset_state(claimed=True)

    def chat(self, message, conversation_id, headers=support.AUTH):
        return self.client.post("/api/pupii/chat", headers=headers,
                                json={"message": message, "conversation_id": conversation_id})

    def new_chat(self):
        return self.client.post("/api/chats/new", json={}, headers=support.AUTH).get_json()["conversation_id"]

    def messages(self, conversation_id, headers=support.AUTH):
        return self.client.get("/api/chats/messages?conversation_id=" + conversation_id, headers=headers)

    def test_homepage_is_public_and_links_to_chat_and_admin(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/chat-ui"', response.data)
        self.assertIn(b'href="/admin"', response.data)
        self.assertNotIn(b'name="password"', response.data)

    def test_admin_route_shows_sign_in_only_when_signed_out(self):
        response = self.client.get("/admin")
        self.assertIn(b"Welcome back", response.data)
        self.assertNotIn(b"system_prompt", response.data)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        response = self.client.post("/admin/login",
                                    data={"username": "admin", "password": support.NEW_PASSWORD})
        self.assertEqual(response.headers["Location"], "/admin")
        self.assertIn(b"system_prompt", self.client.get("/admin").data)

    def test_admin_posts_are_refused_when_signed_out(self):
        for path in ("/admin/settings", "/admin/plugin", "/admin/change-password"):
            response = self.client.post(path, data={"module": "custom"})
            self.assertEqual(response.headers["Location"], "/admin", path)

    def test_conversations_keep_separate_history(self):
        with patch.object(pupii, "_provider_reply", return_value="woof"):
            first = self.new_chat()
            self.assertEqual(self.new_chat(), first, "an empty chat is reused")
            self.assertEqual(self.chat("Tell me about walks", first).status_code, 200)
            second = self.new_chat()
            self.assertNotEqual(first, second)
            # The explicit id wins over a previously opened chat's cookie.
            self.client.set_cookie("AI_chat", first)
            self.assertEqual(self.chat("Snacks?", second).get_json()["conversation_id"], second)
        self.assertEqual([m["content"] for m in self.messages(first).get_json()["messages"]],
                         ["Tell me about walks", "woof"])
        titles = {c["conversation_id"]: c["title"]
                  for c in self.client.get("/api/chats", headers=support.AUTH).get_json()["chats"]}
        self.assertEqual(titles[first], "Tell me about walks")
        self.assertEqual(titles[second], "Snacks?")

    def test_history_is_private(self):
        conversation = self.new_chat()
        bob = {"Authorization": "Bearer " + support.BOB_KEY}
        self.assertEqual(self.messages(conversation, bob).status_code, 404)
        self.assertEqual(self.messages(conversation, {}).status_code, 401)
        self.assertEqual(self.client.post("/api/chats/new", json={}).status_code, 401)

    def test_non_object_and_non_string_input_is_rejected_cleanly(self):
        self.assertEqual(self.client.post("/api/chats/open", json=[1], headers=support.AUTH).status_code, 404)
        self.assertEqual(self.chat(["not", "text"], "").status_code, 400)

    def test_models_live_on_the_volume_on_railway(self):
        with patch.dict(os.environ, {"RAILWAY_ENVIRONMENT_ID": "x"}):
            os.environ.pop("PUPII_MODULE_DIR", None)
            self.assertEqual(security.model_dir(Path("/app/server")), (security.DATA_DIR / "module").resolve())


if __name__ == "__main__":
    unittest.main()
