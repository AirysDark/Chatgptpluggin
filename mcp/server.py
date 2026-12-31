"""Pupii remote MCP server for ElevenLabs text-to-speech.

Secrets are read only from environment variables. The /mcp endpoint is protected
with a bearer token; /health exposes only a minimal liveness response.
"""
import base64
import hmac
import json
import os
from typing import Any

import httpx
import uvicorn
from fastmcp import FastMCP

VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "siAKe4zCXHlXZLImxDof")
MODEL_ID = os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
MAX_CHARS = int(os.getenv("MAX_TEXT_CHARS", "5000"))
API_URL = "https://api.elevenlabs.io/v1/text-to-speech"

mcp = FastMCP("Pupii Voice")


@mcp.tool()
async def speak(text: str) -> dict[str, Any]:
    """Convert text into MP3 speech using Pupii's configured ElevenLabs voice.

    Returns audio/mpeg as base64. The MCP client must support decoding and
    playing an MP3 payload; not every ChatGPT client renders tool audio inline.
    """
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("The server's ElevenLabs API key is not configured.")

    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Text must not be empty.")
    if len(cleaned) > MAX_CHARS:
        raise ValueError(f"Text exceeds the {MAX_CHARS}-character limit.")

    async with httpx.AsyncClient(timeout=90.0) as client:
        response = await client.post(
            f"{API_URL}/{VOICE_ID}",
            params={"output_format": "mp3_44100_128"},
            headers={"xi-api-key": api_key, "Content-Type": "application/json"},
            json={"text": cleaned, "model_id": MODEL_ID},
        )
        if response.status_code == 401:
            raise RuntimeError("ElevenLabs rejected the server API key.")
        if response.status_code == 429:
            raise RuntimeError("ElevenLabs rate or quota limit reached.")
        response.raise_for_status()

    return {
        "mime_type": "audio/mpeg",
        "encoding": "base64",
        "audio_base64": base64.b64encode(response.content).decode("ascii"),
        "voice_id": VOICE_ID,
        "model_id": MODEL_ID,
    }


@mcp.tool()
def voice_info() -> dict[str, str]:
    """Return the configured voice ID and model (never returns credentials)."""
    return {"voice_id": VOICE_ID, "model_id": MODEL_ID, "audio_format": "audio/mpeg"}


class BearerAuthMiddleware:
    """Require a separate deployment token on MCP HTTP requests."""
    def __init__(self, app, token: str):
        self.app = app
        self.token = token

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "").rstrip("/")
        if scope["type"] == "http" and path == "/mcp":
            headers = dict(scope.get("headers", []))
            supplied = headers.get(b"authorization", b"").decode("latin1")
            if not hmac.compare_digest(supplied, f"Bearer {self.token}"):
                body = json.dumps({"error": "Unauthorized"}).encode()
                await send({
                    "type": "http.response.start",
                    "status": 401,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode()),
                    ],
                })
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)


class HealthMiddleware:
    """Provide a small public liveness endpoint for hosting platform probes."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope.get("path", "").rstrip("/") == "/health":
            body = b'{"status":"ok"}'
            await send({
                "type": "http.response.start",
                "status": 200,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                ],
            })
            await send({"type": "http.response.body", "body": body})
            return
        await self.app(scope, receive, send)


if __name__ == "__main__":
    token = os.getenv("MCP_ACCESS_TOKEN")
    if not token:
        raise RuntimeError("MCP_ACCESS_TOKEN must be set; refusing to expose an unprotected MCP endpoint.")

    app = mcp.http_app(path="/mcp", stateless_http=True)
    app = BearerAuthMiddleware(app, token)
    app = HealthMiddleware(app)
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
