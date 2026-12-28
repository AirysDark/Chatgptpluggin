"""Chat sign-in reads PUPII_LOGIN_EMAIL and PUPII_LOGIN_PASSWORD from the environment."""
import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("PUPII_DATA_DIR", tempfile.mkdtemp(prefix="pupii-signin-test-"))

import support
from app import _log_login_config, app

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

    def test_empty_values_count_as_missing(self):
        for name, value in (("PUPII_LOGIN_EMAIL", ""), ("PUPII_LOGIN_EMAIL", "   "),
                            ("PUPII_LOGIN_PASSWORD", "")):
            with self.subTest(name=name, value=value), patch.dict(os.environ, {name: value}):
                self.assertIn("not configured", self.sign_in().get_json()["error"])

    def test_weak_password_disables_sign_in(self):
        with patch.dict(os.environ, {"PUPII_LOGIN_PASSWORD": "short"}):
            response = self.sign_in(password="short")
        self.assertEqual(response.status_code, 503)
        self.assertIn("disabled", response.get_json()["error"])

    def test_values_are_read_from_the_environment(self):
        with patch.dict(os.environ, {"PUPII_LOGIN_EMAIL": "  second@example.com  ",
                                     "PUPII_LOGIN_PASSWORD": "Another-test-value-73"}):
            self.assertEqual(self.sign_in().status_code, 401)
            response = self.sign_in("second@example.com", "Another-test-value-73")
        self.assertEqual(response.status_code, 200)

    def test_startup_check_reports_state_without_values(self):
        cases = (({}, "INFO", "accepted"),
                 ({"PUPII_LOGIN_PASSWORD": ""}, "WARNING", "not configured"),
                 ({"PUPII_LOGIN_PASSWORD": "weak-value"}, "WARNING", "disabled"))
        for overrides, level, expected in cases:
            with self.subTest(expected), patch.dict(os.environ, overrides):
                with self.assertLogs(app.logger, "INFO") as logs:
                    _log_login_config()
                output = "\n".join(logs.output)
                self.assertIn(level, output)
                self.assertIn(expected, output)
                for secret in (EMAIL, PASSWORD, "weak-value"):
                    self.assertNotIn(secret, output)


if __name__ == "__main__":
    unittest.main()
