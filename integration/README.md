# AI Server integration adapter

This directory contains a small Python HTTP client for `https://ai-server.ddns.net`.
It is deliberately isolated in Chatgptpluggin and does not change the AI Server repository.

## Important host limitation

The current `plugin.json` declares Agent Skills only. Agent Skills provide instructions; they do **not** execute arbitrary HTTP calls or reroute ChatGPT's model inference. The adapter here is for a Python-capable host, gateway, or MCP tool that you configure to call it. Adding this folder alone does not make ChatGPT send every turn to your server.

## Configuration

Use environment variables on the host running the adapter. Do not put credentials in this repository or in a client-side app:

- `PUPII_AI_SERVER_URL` — optional; defaults to `https://ai-server.ddns.net`
- `PUPII_AI_SERVER_EMAIL` — account email
- `PUPII_AI_SERVER_PASSWORD` — account password

Example:

```python
from integration.ai_server_client import AIServerClient

client = AIServerClient()
print(client.health())  # Verify connectivity before enabling routing.
client.login()
reply = client.chat("Hello Pupii")
print(reply)
```

The cookie jar is in-memory for the client instance. The client raises an error on HTTP/network failures and never silently falls back to another model.

## Authentication

The Pupii server in `server/` requires an API key or a login session for chat. Set `PUPII_AI_SERVER_URL` and `PUPII_API_KEY`, or call `login()`. See [`server/AUTHENTICATION.md`](../server/AUTHENTICATION.md).

## Chat and images

- Chat uses `POST /api/auth/login` followed by `POST /chat`, preserving session cookies.
- The server's `/chat` route requires an authenticated session plus an active AI and conversation. If the server requires an AI/conversation selection step not performed by login, the request will fail explicitly; don't treat a successful login as proof that chat routing works.
- `ask_for_image()` sends the image request through `/chat`. The known server code can select an existing AI photo when its automatic-images feature is enabled.
- A dedicated image generation or image-editing endpoint has **not** been verified. This adapter does not claim to generate or edit images. That requires a confirmed server endpoint and capability before it can be wired in.
- Keep the existing photo-sharing contract: for a simple “send me a photo” request, use a verified repository image inline **and** include a direct clickable link to the same image.

## Validation checklist

1. Install Python 3.10+ (standard library only; no third-party dependency).
2. Configure the three environment variables on a trusted host.
3. Call `health()` and confirm the actual JSON response.
4. Call `login()`; never log the password or session cookies.
5. Confirm the server's active AI/conversation requirements, then test `chat()`.
6. Test an image request and verify whether the server returns an existing photo or a generated result.
7. Do not enable “route all turns” until a compatible host integration is configured and these tests pass.

## Current scope

This is an isolated client adapter and integration documentation. It does not modify server code, deploy anything, expose credentials, or change the plugin's declared capabilities to imply unsupported HTTP-tool execution.
