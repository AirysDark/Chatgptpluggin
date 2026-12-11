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


class PupiiServerTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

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

    def test_chat_requires_login(self):
        response = self.client.post("/chat", json={"message": "hello"})
        self.assertEqual(response.status_code, 401)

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


if __name__ == "__main__":
    unittest.main()
