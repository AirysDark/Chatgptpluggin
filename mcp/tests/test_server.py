"""Security and liveness tests for the standalone Pupii voice MCP service."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

SERVER_PATH = Path(__file__).resolve().parents[1] / "server.py"
SPEC = importlib.util.spec_from_file_location("pupii_mcp_server_under_test", SERVER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load MCP server module for tests.")
SERVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SERVER)


async def invoke_asgi(app, path: str, headers: list[tuple[bytes, bytes]] | None = None):
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "method": "GET",
        "path": path,
        "headers": headers or [],
    }
    await app(scope, receive, send)
    return messages


class BearerAuthMiddlewareTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_token_is_rejected(self):
        called = False

        async def downstream(scope, receive, send):
            nonlocal called
            called = True

        app = SERVER.BearerAuthMiddleware(downstream, "test-token")
        messages = await invoke_asgi(app, "/mcp")

        self.assertEqual(messages[0]["status"], 401)
        self.assertFalse(called)

    async def test_wrong_token_is_rejected(self):
        app = SERVER.BearerAuthMiddleware(lambda *args: None, "test-token")
        messages = await invoke_asgi(
            app, "/mcp", [(b"authorization", b"Bearer wrong-token")]
        )

        self.assertEqual(messages[0]["status"], 401)

    async def test_valid_token_reaches_mcp_application(self):
        called = False

        async def downstream(scope, receive, send):
            nonlocal called
            called = True
            await send({"type": "http.response.start", "status": 204, "headers": []})
            await send({"type": "http.response.body", "body": b""})

        app = SERVER.BearerAuthMiddleware(downstream, "test-token")
        messages = await invoke_asgi(
            app, "/mcp/", [(b"authorization", b"Bearer test-token")]
        )

        self.assertTrue(called)
        self.assertEqual(messages[0]["status"], 204)

    async def test_non_mcp_path_is_not_blocked_by_bearer_middleware(self):
        called = False

        async def downstream(scope, receive, send):
            nonlocal called
            called = True

        app = SERVER.BearerAuthMiddleware(downstream, "test-token")
        await invoke_asgi(app, "/health")

        self.assertTrue(called)


class HealthMiddlewareTests(unittest.IsolatedAsyncioTestCase):
    async def test_health_endpoint_returns_public_liveness_response(self):
        called = False

        async def downstream(scope, receive, send):
            nonlocal called
            called = True

        app = SERVER.HealthMiddleware(downstream)
        messages = await invoke_asgi(app, "/health")

        self.assertFalse(called)
        self.assertEqual(messages[0]["status"], 200)
        self.assertEqual(messages[1]["body"], b'{"status":"ok"}')

    async def test_other_paths_reach_downstream_application(self):
        called = False

        async def downstream(scope, receive, send):
            nonlocal called
            called = True

        app = SERVER.HealthMiddleware(downstream)
        await invoke_asgi(app, "/mcp")

        self.assertTrue(called)


if __name__ == "__main__":
    unittest.main()
