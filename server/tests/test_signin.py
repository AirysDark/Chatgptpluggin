"""Chat sign-in reads PUPII_LOGIN_EMAIL and PUPII_LOGIN_PASSWORD from the environment."""
import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("PUPII_DATA_DIR", tempfile.mkdtemp(prefix="pupii-signin-test-"))

import support
from app import app

EMAIL = "owner@example.com"
PASSWORD = "Only-for-tests-4821"


class ChatSignInTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        support.reset_state(claimed=True)
        env = patch.dict(os.environ, {"PUPII_LOGIN_EMAIL": EMAIL, "PUPII_LOGIN_PASSWORD": PASSWORD})
        env.start()
        self.addCleanup(env.stop)

    def sign_in(self, email=EMAIL, password=PASSWORD):
        return self.client.post("/api/auth/login", json={"email": email, "password": password})

    def test_sign_in_session_and_sign_out(self):
        response = self.sign_in(email=EMAIL.upper())
        self.assertEqual(response.status_code, 200)
        cookie = response.headers["Set-Cookie"]
        self.assertIn("AI_session=", cookie)
        self.assertIn("HttpOnly", cookie)
        self.assertNotIn(PASSWORD.encode(), response.data)
        self.assertEqual(self.client.get("/api/auth/me").get_json()["email"], EMAIL)
        self.assertEqual(self.client.post("/api/auth/logout").status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_wrong_email_or_password_is_refused(self):
        self.assertEqual(self.sign_in(password="not-the-password").status_code, 401)
        self.assertEqual(self.sign_in(email="other@example.com").status_code, 401)

    def test_each_variable_is_required(self):
        for name in ("PUPII_LOGIN_EMAIL", "PUPII_LOGIN_PASSWORD"):
            with self.subTest(missing=name), patch.dict(os.environ):
                del os.environ[name]
                response = self.sign_in()
                self.assertEqual(response.status_code, 503)
                self.assertIn("not configured", response.get_json()["error"])
                self.assertNotIn(PASSWORD.encode(), response.data)


if __name__ == "__main__":
    unittest.main()
