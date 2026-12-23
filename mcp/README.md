# Pupii ChatGPT MCP server

A standalone remote Model Context Protocol (MCP) server for Pupii's ElevenLabs voice. It exposes the `speak` and `voice_info` tools over Streamable HTTP at `/mcp`.

## Tools

- `speak(text)`: generates MP3 audio using the configured ElevenLabs voice and returns an `audio/mpeg` base64 payload.
- `voice_info()`: returns the configured voice ID and model without exposing secrets.

**Audio limitation:** this service returns MP3 data as base64 in a tool result. A connected MCP client must decode and play it. Connecting an MCP server does not automatically replace ChatGPT's built-in Voice or guarantee inline audio playback.

## Environment variables

Set these in the hosting provider's private Variables/Secrets panel. Never commit real credentials.

| Variable | Purpose |
| --- | --- |
| `ELEVENLABS_API_KEY` | Private ElevenLabs API key with text-to-speech access |
| `MCP_ACCESS_TOKEN` | Separate long random bearer token protecting the MCP endpoint |
| `ELEVENLABS_VOICE_ID` | Defaults to Pupii voice `siAKe4zCXHlXZLImxDof` |
| `ELEVENLABS_MODEL_ID` | Defaults to `eleven_multilingual_v2` |
| `MAX_TEXT_CHARS` | Maximum input length; defaults to 5000 |
| `PORT` | HTTP port supplied by the host; defaults to 8000 |

## Railway deployment

1. Deploy this repository from GitHub.
2. Set the service root directory to `/mcp`.
3. Build using the included Dockerfile.
4. Add the variables above in Railway → service → Variables.
5. Deploy and generate a public HTTPS domain.
6. The MCP URL is `https://YOUR-DOMAIN/mcp`; the health check is `https://YOUR-DOMAIN/health`.

The MCP endpoint requires `Authorization: Bearer <MCP_ACCESS_TOKEN>`. Do not remove this protection or expose the token in source code. A ChatGPT connection must support the configured authentication method; if its connector setup offers only OAuth or no authentication, this bearer-token server will need an OAuth-compatible authentication layer before it can connect.

## Local run

Install requirements, set environment variables, then run:

```bash
pip install -r requirements.txt
python server.py
```

The server listens on port 8000 by default.

## Security

- Rotate any API key previously shared in chat or committed to source control.
- Store API keys and access tokens only in the hosting provider's secret variables.
- Never paste secrets into GitHub, plugin metadata, logs, screenshots, or ChatGPT messages.
