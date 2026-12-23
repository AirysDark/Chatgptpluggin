# Pupii ElevenLabs MCP service

A standalone remote MCP service for generating speech with the configured ElevenLabs voice. It does not modify the Android app or the existing Pupii server.

## Tool

- speak(text): generates MP3 speech and returns a base64-encoded audio payload (audio/mpeg).

## Configuration

Set these as deployment secrets/environment variables:

- ELEVENLABS_API_KEY: a newly rotated ElevenLabs API key with Text to Speech permission.
- MCP_ACCESS_TOKEN: a long random secret used as Bearer authentication for the MCP endpoint.
- ELEVENLABS_VOICE_ID: defaults to Pupii voice siAKe4zCXHlXZLImxDof.
- ELEVENLABS_MODEL_ID: defaults to eleven_multilingual_v2.
- MAX_TEXT_CHARS: defaults to 5000.

Copy .env.example to .env for local testing, fill the secrets locally, and never commit .env.

## Run locally

From this directory, create a Python virtual environment, install requirements.txt, copy .env.example to .env, fill it locally, export the variables, and run python server.py.

The MCP endpoint is http://localhost:8000/mcp. Every MCP request must include Authorization: Bearer with the configured MCP_ACCESS_TOKEN. Deploy behind HTTPS; do not expose plain HTTP publicly.

## Deploy

Build with the included Dockerfile on a host that supports HTTPS web services. Configure ELEVENLABS_API_KEY and MCP_ACCESS_TOKEN as encrypted secrets in the host dashboard, plus the voice/model variables. The host must forward requests to port 8000.

## Client limitation

The tool returns an MP3 payload encoded as base64. Whether a client can play that audio inline depends on the MCP client; the service guarantees the generated audio data, not inline playback. ChatGPT custom remote MCP connections are not available on every plan/client.

## Security

Rotate any key previously pasted into chat before deployment. Use a dedicated ElevenLabs key with only Text to Speech permission and set a usage limit if available. Never commit .env.
