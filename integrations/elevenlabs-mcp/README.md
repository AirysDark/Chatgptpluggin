# Pupii ElevenLabs MCP service

A standalone remote MCP service for generating speech with the configured ElevenLabs voice. It does not modify the Android app or the existing Pupii server.

## Where to put your ElevenLabs API key

**Do not paste the real API key into any file in this GitHub repository.** The repository is public/shareable source code; a committed key can be copied and abused.

Put the key into the **private environment variables / secrets** section of the hosting provider where this service is deployed (for example, Railway's service Variables tab). Add these variables there:

| Variable | Value |
|---|---|
| `ELEVENLABS_API_KEY` | Your newly generated/rotated ElevenLabs API key |
| `MCP_ACCESS_TOKEN` | A separate long random password/token that you create |
| `ELEVENLABS_VOICE_ID` | `siAKe4zCXHlXZLImxDof` |
| `ELEVENLABS_MODEL_ID` | `eleven_multilingual_v2` |
| `MAX_TEXT_CHARS` | `5000` |
| `PORT` | `8000` (usually supplied automatically by the host; keep the app's port setting compatible with the host) |

In your hosting dashboard, create the service from this repository and set its **root directory** to `integrations/elevenlabs-mcp`. Use the included `Dockerfile` to build it. After adding or changing variables, redeploy/restart the service so the process reads the new secrets.

The `.env.example` file is only a template. For local testing, copy it to `.env`, replace the placeholders on your own computer, and never commit `.env`. The repository's `.gitignore` excludes it.

### Security checklist

1. Revoke any API key that has been pasted into a chat, issue, commit, or other shared place.
2. Create a replacement ElevenLabs key with only the Text to Speech permission needed by this service.
3. Add the replacement key only in your hosting provider's private secret/variable settings.
4. Create a different random value for `MCP_ACCESS_TOKEN`; do not reuse your ElevenLabs key.
5. Never send either secret back in ChatGPT or put it in `plugin.json`, source code, screenshots, or GitHub commits.

## Tool

- `speak(text)`: generates MP3 speech and returns a base64-encoded audio payload (`audio/mpeg`).

## Run locally

From this directory, create a Python virtual environment, install `requirements.txt`, copy `.env.example` to `.env`, fill the values locally, and run `python server.py`.

The MCP endpoint is `http://localhost:8000/mcp`. Every MCP request must include `Authorization: Bearer <MCP_ACCESS_TOKEN>`. Deploy behind HTTPS; do not expose plain HTTP publicly.

## Deploy

Build with the included Dockerfile on a host that supports HTTPS web services. Set the environment variables above as encrypted/private secrets in the host dashboard. Configure the service's root directory as `integrations/elevenlabs-mcp` and expose the host's HTTPS URL ending in `/mcp` to a compatible MCP client. The host must route requests to the container's port.

## Client limitation

The tool returns an MP3 payload encoded as base64. Whether a client can play that audio inline depends on the MCP client; the service guarantees the generated audio data, not inline playback. ChatGPT custom remote MCP connections are not available on every plan/client.

## Security

Rotate any key previously pasted into chat before deployment. Never commit `.env` or real credentials.
