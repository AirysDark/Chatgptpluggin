"""Offline tests for the AI Server host integration adapter.

All HTTP traffic is directed to a temporary local test server; no live account
or external AI Server is contacted.
"""
from __future__ import annotations

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError

from integration.ai_server_client import AIServerClient, AIServerError


class _Handler(BaseHTTPRequestHandler):
    requests: list[dict] = []

    def log_message(self, *_args):
        pass

    def _send(self, status: int, payload: dict, headers: list[tuple[str, str]] | None = None):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        for key, value in headers or []:
            self.send_header(key, value)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        type(self).requests.append({
            "method": "GET",
            "path": self.path,
            "authorization": self.headers.get("Authorization"),
            "cookie": self.headers.get("Cookie"),
        })
        if self.path == "/api/health":
            self._send(200, {"status": "ok"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length) or b"{}")
        type(self).requests.append({
            "method": "POST",
            "path": self.path,
            "payload": payload,
            "authorization": self.headers.get("Authorization"),
            "cookie": self.headers.get("Cookie"),
        })
        if self.path == "/api/auth/login":
            self._send(200, {"success": True}, [("Set-Cookie", "session=test-session; Path=/; HttpOnly")])
        elif self.path == "/chat":
            self._send(200, {
                "reply": "Hello from test server",
                "conversation_id": payload.get("conversation_id", "conversation-123"),
            })
        else:
            self._send(404, {"error": "not found"})


class AIServerClientTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _Handler.requests = []
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def setUp(self):
        _Handler.requests.clear()

    def test_health_uses_configured_local_server(self):
        client = AIServerClient(base_url=self.base_url)
        self.assertEqual(client.health(), {"status": "ok"})
        self.assertEqual(_Handler.requests[-1]["path"], "/api/health")

    def test_api_key_is_rejected_for_insecure_http_server(self):
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            AIServerClient(base_url=self.base_url, api_key="test-api-key")
        self.assertEqual(_Handler.requests, [])

    def test_login_cookie_is_reused_for_chat_and_conversation_id_is_retained(self):
        client = AIServerClient(base_url=self.base_url)
        result = client.login("user@example.test", "test-password")
        self.assertTrue(result["success"])
        self.assertEqual(client.chat("hello")["conversation_id"], "conversation-123")
        self.assertEqual(client.chat("follow-up")["conversation_id"], "conversation-123")

        login_request, first_chat_request, chat_request = _Handler.requests
        self.assertEqual(login_request["payload"], {
            "email": "user@example.test",
            "password": "test-password",
        })
        self.assertIn("session=test-session", first_chat_request["cookie"])
        self.assertIn("session=test-session", chat_request["cookie"])
        self.assertEqual(chat_request["payload"]["conversation_id"], "conversation-123")

    def test_invalid_base_url_is_rejected(self):
        for value in ("not-a-url", "ftp://example.test", "https://user:pass@example.test"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    AIServerClient(base_url=value)

    def test_invalid_api_path_is_rejected_before_request(self):
        client = AIServerClient(base_url=self.base_url)
        with self.assertRaises(ValueError):
            client._request("//attacker.example/path")
        self.assertEqual(_Handler.requests, [])

    def test_empty_chat_message_is_rejected(self):
        client = AIServerClient(base_url=self.base_url)
        with self.assertRaises(ValueError):
            client.chat("  ")
        self.assertEqual(_Handler.requests, [])

    def test_http_errors_are_reported_as_adapter_errors(self):
        client = AIServerClient(base_url=self.base_url)
        with self.assertRaises(AIServerError):
            client._request("/missing")


if __name__ == "__main__":
    unittest.main()
