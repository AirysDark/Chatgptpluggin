"""Minimal, session-aware client for the Pupii AI Server.

This module is an integration adapter for a host that can execute Python.
It does not make Agent Skills execute HTTP requests by themselves.
Credentials are supplied at runtime; no secrets are stored in this repository.
"""
from __future__ import annotations

import http.cookiejar
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any
from urllib.parse import urlsplit


class AIServerError(RuntimeError):
    """Raised when the AI Server request fails or returns an unexpected response."""


class AIServerClient:
    def __init__(self, base_url: str | None = None, timeout: float = 30.0, api_key: str | None = None):
        configured_url = base_url or os.getenv("PUPII_AI_SERVER_URL")
        self.base_url = (configured_url or "https://ai-server.ddns.net").rstrip("/")
        parsed_url = urlsplit(self.base_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            raise ValueError("AI Server URL must be an absolute HTTP(S) URL.")
        if parsed_url.username or parsed_url.password or parsed_url.query or parsed_url.fragment:
            raise ValueError("AI Server URL must not contain credentials, a query, or a fragment.")
        # Never send a key to the built-in default host; the URL must be chosen explicitly.
        self.api_key = (api_key or os.getenv("PUPII_API_KEY")) if configured_url else None
        if self.api_key and parsed_url.scheme != "https":
            raise ValueError("An API key can only be used with an HTTPS AI Server URL.")
        if timeout <= 0:
            raise ValueError("timeout must be greater than zero.")
        self.timeout = timeout
        self._cookies = http.cookiejar.CookieJar()
        self._opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self._cookies))
        self._active_conversation_id: str | None = None

    def _request(self, path: str, payload: dict[str, Any] | None = None) -> Any:
        if not path.startswith("/") or path.startswith("//"):
            raise ValueError("API paths must be absolute paths on the configured server.")
        url = self.base_url + path
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8", errors="replace")
                if not body:
                    return {}
                try:
                    return json.loads(body)
                except json.JSONDecodeError:
                    return {"raw_text": body}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise AIServerError(f"AI Server returned HTTP {exc.code} for {path}: {detail[:1000]}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise AIServerError(f"Could not reach AI Server at {url}: {exc}") from exc

    def health(self) -> Any:
        """Check service health; this call has not been assumed successful until tested."""
        return self._request("/api/health")

    def login(self, email: str | None = None, password: str | None = None) -> Any:
        """Log in and retain session cookies in memory for subsequent calls."""
        email = email or os.getenv("PUPII_AI_SERVER_EMAIL")
        password = password or os.getenv("PUPII_AI_SERVER_PASSWORD")
        if not email or not password:
            raise ValueError("Set PUPII_AI_SERVER_EMAIL and PUPII_AI_SERVER_PASSWORD at runtime.")
        return self._request("/api/auth/login", {"email": email, "password": password})

    def chat(self, message: str, conversation_id: str | None = None) -> Any:
        """Send a chat turn using the authenticated server session.

        The server also requires its active-AI and active-conversation cookies;
        this client preserves cookies returned by login/server responses. If the
        server needs an additional setup/select step, the error is surfaced rather
        than silently falling back to another model.
        """
        if not isinstance(message, str) or not message.strip():
            raise ValueError("message must be a non-empty string.")
        cid = conversation_id or self._active_conversation_id
        payload: dict[str, Any] = {"message": message}
        if cid:
            payload["conversation_id"] = cid
        result = self._request("/chat", payload)
        if isinstance(result, dict):
            returned_id = result.get("conversation_id")
            if returned_id:
                self._active_conversation_id = str(returned_id)
        return result

    def ask_for_image(self, prompt: str, conversation_id: str | None = None) -> Any:
        """Submit an image request through chat.

        The known server supports existing-photo behavior in chat when enabled.
        A dedicated image-generation/editing endpoint has not been verified, so
        this method does not pretend to provide one.
        """
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt must be a non-empty string.")
        return self.chat(prompt, conversation_id=conversation_id)
