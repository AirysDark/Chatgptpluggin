"""Chat sign-in shares the persisted administrator username and password."""
import unittest

import support
from app import app


class ChatSignInTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        support.reset_state(claimed=True)

    def sign_in(self, username="admin", password=support.NEW_PASSWORD):
        return self.client.post("/api/auth/login", json={"username": username, "password": password})

    def test_admin_credentials_sign_in_and_create_session(self):
        response = self.sign_in()
        self.assertEqual(response.status_code, 200)
        self.assertIn("AI_session=", response.headers["Set-Cookie"])
        self.assertIn("HttpOnly", response.headers["Set-Cookie"])
        self.assertEqual(self.client.get("/api/auth/me").get_json()["email"], "admin")
        self.assertEqual(self.client.post("/api/auth/logout").status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_admin_username_is_case_insensitive(self):
        self.assertEqual(self.sign_in(username="ADMIN").status_code, 200)

    def test_wrong_username_or_password_is_refused(self):
        self.assertEqual(self.sign_in(username="other").status_code, 401)
        self.assertEqual(self.sign_in(password="not-the-admin-password").status_code, 401)

    def test_chat_uses_changed_admin_password_not_bootstrap_password(self):
        self.assertEqual(self.sign_in(password=support.SETUP_PASSWORD).status_code, 401)
        self.assertEqual(self.sign_in(password=support.NEW_PASSWORD).status_code, 200)

    def test_incomplete_admin_setup_disables_chat_sign_in(self):
        support.reset_state(claimed=False)
        response = self.sign_in()
        self.assertEqual(response.status_code, 503)
        self.assertIn("setup is incomplete", response.get_json()["error"].lower())

    def test_session_does_not_disclose_password(self):
        response = self.sign_in()
        self.assertNotIn(support.NEW_PASSWORD.encode(), response.data)


if __name__ == "__main__":
    unittest.main()
