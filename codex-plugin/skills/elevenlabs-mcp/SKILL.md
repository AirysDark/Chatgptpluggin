---
name: elevenlabs-mcp
description: Explains and routes work on Pupii's optional ElevenLabs MCP integration in this repository, including source files, Railway deployment, authentication, and runtime verification.
---

# Pupii ElevenLabs MCP Integration

## Scope and canonical source

This skill applies to the optional ElevenLabs MCP service in the current Pupii-Sol-s repository. It is not a default application-development target and does not make AP-IDE the global development target.

Relevant paths in this repository:
- `mcp/server.py`
- `mcp/requirements.txt`
- `mcp/Dockerfile`
- `mcp/.env.example`
- `mcp/README.md`

Before changing or making claims about the integration, inspect these current files and verify the active branch. Do not assume this skill's endpoint, tool list, voice, model, or deployment configuration remains current.

## Security

- Keep `ELEVENLABS_API_KEY`, `MCP_ACCESS_TOKEN`, bearer tokens, and all credentials in private deployment secrets/environment variables, never in Git, skills, logs, screenshots, notes, or chat.
- The ElevenLabs API key and MCP access token are separate credentials; never substitute one for the other.
- Do not request secrets in chat. If a credential is exposed, recommend rotating it and removing it from affected history/source where possible.
- Redact authorization headers, environment values, and provider responses that may contain secrets.

## Integration workflow

1. Inspect current `mcp/` source, README, requirements, Dockerfile, and environment example.
2. Confirm the implemented transport and endpoint path from code, not old notes.
3. Confirm authentication behavior and client compatibility. A client must support the configured bearer-token mechanism or a deliberate, reviewed adapter must be implemented.
4. For deployment changes, inspect Railway service root directory, Dockerfile path, variables, domain, and latest deployment.
5. Verify liveness, authenticated MCP handshake, tool discovery, and a safe end-to-end speech request as separate checks.
6. Report exactly which layer passed and what remains unverified.

## Runtime and deployment cautions

- A GitHub commit does not deploy a service.
- A successful health endpoint proves only that the process is alive; it does not prove authentication, MCP tool discovery, valid ElevenLabs credentials, audio decoding, or playback.
- Returning base64-encoded MP3 data does not itself play audio. The client must decode and play it.
- This integration cannot force ChatGPT's built-in Voice feature to use a custom ElevenLabs voice.
- Never claim connection, deployment, speech generation, or playback succeeded without a confirming result from that layer.

## Boundaries

Do not modify this integration during unrelated repository work. Do not create or expose credentials. Do not create a pull request unless the user explicitly asks.
