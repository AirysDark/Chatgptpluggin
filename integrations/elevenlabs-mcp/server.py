import base64
import os
from typing import Any

import httpx
import uvicorn
from fastmcp import FastMCP

VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "siAKe4zCXHlXZLImxDof")
MODEL_ID = os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
MAX_CHARS = int(os.getenv("MAX_TEXT_CHARS", "5000"))
API_URL = "https://api.elevenlabs.io/v1/text-to-speech"

mcp = FastMCP("Pupii ElevenLabs Voice")

@mcp.tool()
async def speak(text: str) -> dict[str, Any]:
    """Generate MP3 speech using Pupii's configured ElevenLabs voice."""
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not configured on the server.")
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
        if response.is_error:
            if response.status_code == 401:
                raise RuntimeError("ElevenLabs rejected the API key. Check the server secret.")
            if response.status_code == 429:
                raise RuntimeError("ElevenLabs rate or quota limit reached.")
            raise RuntimeError(f"ElevenLabs speech generation failed (HTTP {response.status_code}).")
    return {
        "mime_type": "audio/mpeg",
        "encoding": "base64",
        "audio_base64": base64.b64encode(response.content).decode("ascii"),
        "voice_id": VOICE_ID,
        "model_id": MODEL_ID,
    }

class BearerAuthMiddleware:
    """Protect the remote MCP endpoint with a separate deployment secret."""
    def __init__(self, app, token: str):
        self.app = app
        self.token = token
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope.get("path", "").rstrip("/") == "/mcp":
            headers = dict(scope.get("headers", []))
            supplied = headers.get(b"authorization", b"").decode("latin1")
            if supplied != f"Bearer {self.token}":
                body = b'{"error":"Unauthorized"}'
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json"),
                                        (b"content-length", str(len(body)).encode())]})
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)

if __name__ == "__main__":
    access_token = os.getenv("MCP_ACCESS_TOKEN")
    if not access_token:
        raise RuntimeError("MCP_ACCESS_TOKEN must be set to protect the remote MCP endpoint.")
    app = BearerAuthMiddleware(mcp.http_app(path="/mcp", stateless_http=True), access_token)
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
