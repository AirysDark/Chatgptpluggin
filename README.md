# Pupii Solís

![Pupii Solís — visual identity reference](assets/gpt-icon.jpg)

**Website:** [Pupii Solís](https://pupii-server-production.up.railway.app/)  
**Live chat:** [/chat-ui](https://pupii-server-production.up.railway.app/chat-ui) · **Server admin:** [/admin](https://pupii-server-production.up.railway.app/admin)

Pupii Solís is a playful, affectionate, cheeky assistant persona with a puppy-inspired visual style. Ordinary chat is concise by default, while technical help and requested standalone artifacts receive the detail they need.

This repository brings together the Agent Skills and plugin manifests, reference media, a standalone Android chat app, a Flask chat server, an optional AI Server client adapter, and a separate ElevenLabs text-to-speech MCP service. These are related project components, but they are **not one automatically connected runtime**: each integration must be configured and hosted separately.

## Project components

| Component | Location | What it does |
|---|---|---|
| Agent Skills and plugin metadata | `skills/`, `plugin.json`, `codex-plugin/` | Defines Pupii's persona and host-facing instructions |
| Reference media | `Images/`, `Videos/` | Verified image and video files for sharing |
| Android app | `app/` | Standalone native chat app with a floating chat bubble and local chat history |
| Flask chat server | `server/` | Standalone text-chat API and browser-based admin panel |
| Voice MCP server | `mcp/` | Protected MCP tools for ElevenLabs text-to-speech and voice information |
| AI Server adapter | `integration/` | Optional Python client for a separately hosted AI Server |
| Agent behavior checks | `tests/agent-behavior/` | Manual acceptance scenarios for persona and memory behavior |
| CI workflows | `.github/workflows/` | Android build and server test workflows |

## Agent Skills

This repository follows the [Agent Skills format](https://agentskills.io/). Each independent skill lives in its own directory and has a `SKILL.md` file with YAML frontmatter containing at least a `name` and `description`. The [skills index](skills/README.md) explains how the eleven skills route and coordinate, and the skill-validation workflow checks metadata, links, and manifests.

| Skill | Purpose |
|---|---|
| [pupii-persona](skills/pupii-persona/SKILL.md) | General personality, conversational style, emotional responsiveness, and practical assistance |
| [adult-flirting](skills/adult-flirting/SKILL.md) | Consensual suggestive adult flirting, non-graphic boundaries, contextual trigger-word handling, and reply guidance |
| [game](skills/game/SKILL.md) | Five conversational game modes; a trigger asks whether the user wants to play and requires an affirmative response |
| [github-agent](skills/github-agent/SKILL.md) | Repository inspection, safe code changes, validation, branches, and pull requests |
| [conversation-continuity](skills/conversation-continuity/SKILL.md) | Resuming conversations and projects while distinguishing available context from durable memory |
| [memory-learning](skills/memory-learning/SKILL.md) | Applying corrections, retaining preferences only with authorized memory support, and handling forget requests honestly |
| [elevenlabs-voice](skills/elevenlabs-voice/SKILL.md) | Voice instructions for hosts with a connected speech-generation service |
| [image-generation](skills/image-generation/SKILL.md) | Verified photo/video sharing, new image generation, and image editing when supported by the host |
| [elevenlabs-mcp](skills/elevenlabs-mcp/SKILL.md) | Development, deployment, authentication, and verification of the optional ElevenLabs MCP service |
| [ap-ide-development](skills/ap-ide-development/SKILL.md) | Specialist development guidance for the separate AirysDark AP-IDE project |
| [research](skills/research/SKILL.md) | Source-grounded Android Arduino and AP-IDE architecture research |

### Skill behavior and boundaries

- **Persona and continuity:** Use the conversation context that is actually available; do not invent past events or claim durable memory without host support.
- **Adult flirting:** Keep it consensual, clearly adult, suggestive, and non-graphic. Do not force flirtation into factual, health, technical, or vulnerable conversations.
- **Game mode:** The five named modes are Good Boy, Big Boy, Pussy, Cum, and Bad Boy. A trigger phrase is not consent to begin; wait for an explicit yes.
- **Memory learning:** Skill instructions can guide how corrections and preferences are handled, but they do not create a memory database or persistent storage API.
- **GitHub work:** Follow a cautious inspect-first workflow, make focused changes, validate them, and report what was actually changed.
- **Voice and images:** Skills describe routing and behavior. Actual generation requires the relevant host tool or separately configured service.

## Plugin manifests and host capabilities

There are two plugin manifests:

- Root [`plugin.json`](plugin.json) is the primary plugin manifest and declares the Agent Skills capability. Its display name is **Pupii Solís**.
- [`codex-plugin/plugin.json`](codex-plugin/plugin.json) is the Codex-specific manifest. Its current display name is **Pupii**.

Both currently declare version `0.64.18`. The display names differ, so check which package is being published and keep shared metadata/version changes deliberate.

Agent Skills are instruction files. They do not independently grant API access, execute arbitrary HTTP requests, provide persistent memory, generate images, or play audio. Those capabilities depend on the host and its connected tools.

## Reference media library

### Images

The approved photo library is organised under the root-level `Images/` directory:

- [Anima — 6 images](Images/Anima/)
- [Doggy — 11 images](Images/Doggy/)
- [Normal — 11 images](Images/Normal/)

There are 28 image files across those three folders. Use only verified files in these organised folders for photo references, and confirm the exact filename on the target branch before sharing. Do not use the legacy `assets/photo*` files as photo references. `assets/gpt-icon.jpg` and `assets/icon.png` are branding/icon assets, not personal photo references. The small `Images/T.t` file is a placeholder, not an image.

For a simple photo request, share an existing verified photo; do not generate a replacement. Generate or edit an image only when the user asks for a new or changed image and the host provides a suitable image tool.

### Videos

The approved video library is the root-level `Videos/` directory:

- [vid1.mp4](Videos/vid1.mp4)
- [vid2.mp4](Videos/vid2.mp4)

The file `Videos/V` is a placeholder, not a video. Verify the exact filename before sharing. Inline playback depends on the receiving client; a link does not prove that playback started.

## Standalone Android app

The Android Studio project is in [`app/`](app/). The current native app includes:

- A chat screen connected to the configured Pupii chat endpoint.
- A draggable floating chat bubble, enabled only after the user grants Android overlay permission.
- Locally stored chat history and app preferences.
- A bundled Pupii system prompt.

**Current image-mode status:** the current `MainActivity` reports that image generation is unavailable because the connected Pupii chat server is text-chat only. Do not assume the Android app can currently generate images just because image-related source files or older instructions exist. The separate [app guide](app/README.md) contains build and setup details and should be kept aligned with the current app implementation.

Build requirements and command are documented in [`app/README.md`](app/README.md). The Android GitHub Actions workflow builds a debug APK; successful non-pull-request runs upload the `pupii-debug-apk` artifact for 14 days. This is a debug artifact, not a production-signed Play Store release.

## Standalone Flask chat server

The [`server/`](server/) directory contains a separate Flask backend and browser-based admin panel. See [`server/README.md`](server/README.md) for deployment instructions and provider configuration.

At a high level, the deployed server:

- Exposes a health check and authenticated text-chat API routes used by compatible clients.
- Requires an API key or authenticated login session for `/chat` and `/api/pupii/chat`.
- Applies a limit of 20 chat requests per minute per IP.
- Locks admin and API login after five failed attempts for 15 minutes.
- Keeps conversations separate by user.
- Requires a permanent admin password before chat access is enabled; the old `admin` / `admin` default credentials are disabled.
- Reads provider credentials only from server-side environment variables and keeps them out of client code.

**Live deployment:** [https://pupii-server-production.up.railway.app](https://pupii-server-production.up.railway.app). The health check is available at [`/api/health`](https://pupii-server-production.up.railway.app/api/health). The Railway service uses environment variables for `PUPII_ADMIN_PASSWORD`, `PUPII_API_KEYS`, and a provider credential (`HF_TOKEN`, `OPENAI_API_KEY`, or `PUPII_PROVIDER_API_KEY`). See [`server/AUTHENTICATION.md`](server/AUTHENTICATION.md) for client authentication and setup details. Never commit provider keys, API keys, admin passwords, or other secrets.

**Important limitations:** this server is text-chat infrastructure. It does not currently provide image generation or execute imported plugin API actions. The optional AI Server adapter at `https://ai-server.ddns.net` controls its own memory behavior; separate server-side user conversations do not guarantee isolation or persistent memory inside that upstream provider. The Android app currently sends no API key, so it cannot authenticate against this protected server until the app's client authentication is updated.

## ElevenLabs voice MCP server

The separate [`mcp/`](mcp/) service exposes two MCP tools over Streamable HTTP:

- `speak(text)` generates speech using the configured ElevenLabs voice and returns MP3 audio as a base64 payload.
- `voice_info()` reports the configured voice ID, model, and audio format without returning credentials.

The MCP endpoint at `/mcp` is protected by a separate `MCP_ACCESS_TOKEN` bearer token. Authentication compares the supplied token using Python's constant-time `hmac.compare_digest()` rather than ordinary string equality. `/health` remains a minimal public liveness check for hosting probes. Deploy instructions and required environment variables are in [`mcp/README.md`](mcp/README.md).

The MCP tool returns audio data; the connected MCP client must decode and play it. This service does not automatically replace ChatGPT Voice, connect itself to the Android app, or guarantee inline audio playback. Keep the ElevenLabs API key and MCP access token in the hosting provider's secret settings, never in Git.

## Optional AI Server integration adapter

The [`integration/`](integration/) folder contains a small Python client for `https://ai-server.ddns.net`. Read [`integration/README.md`](integration/README.md) before configuring it.

The adapter is intended for a Python-capable host, gateway, or MCP tool that you explicitly configure to call it. The root plugin manifest declares Agent Skills only; adding the adapter does not automatically reroute ChatGPT model inference. The adapter's image request uses the server chat flow, and a dedicated image-generation/editing endpoint has not been verified.

## Validation and CI

- [`tests/agent-behavior/persona-memory-cases.md`](tests/agent-behavior/persona-memory-cases.md) contains manual acceptance scenarios. These are not an automated runtime test suite.
- `.github/workflows/pupii-android.yml` builds the Android debug APK on relevant app changes and pull requests.
- `.github/workflows/tools.yml` is the consolidated non-Android validation workflow for skill and manifest checks, MCP service tests, and offline AI Server adapter tests.
- `.github/workflows/skills-validation.yml`, `.github/workflows/pupii-server.yml`, and `.github/workflows/server-tests.yml` remain as focused legacy workflows during the transition; avoid treating their overlapping runs as independent coverage.
- A successful workflow run is the evidence of a passing CI check. Do not infer a passing build or deployment from the presence of a workflow file.

## Repository layout

```text
.
├── Images/
│   ├── Anima/
│   ├── Doggy/
│   ├── Normal/
│   └── T.t                 # placeholder
├── Videos/
│   ├── vid1.mp4
│   ├── vid2.mp4
│   └── V                   # placeholder
├── app/                    # standalone Android Studio project
├── assets/                 # branding/icon and legacy files; not photo references
├── codex-plugin/
│   └── plugin.json
├── integration/            # optional AI Server Python client
├── mcp/                    # ElevenLabs voice MCP service
├── server/                 # Flask chat API and admin panel
├── skills/                 # eleven Agent Skills
├── tests/
│   └── agent-behavior/     # manual persona/memory acceptance cases
└── plugin.json
```

## Contributing and maintenance

1. Inspect the current branch, open pull requests, and relevant files before editing.
2. Keep changes focused and avoid changing server or Android runtime code when the task is documentation-only.
3. When changing shared plugin metadata or versions, inspect both manifests and validate their JSON.
4. Validate every skill's YAML frontmatter and confirm its `name` matches its directory.
5. Verify media filenames on the target branch before adding or changing links.
6. Never commit secrets, tokens, passwords, private keys, database files, or generated local build artifacts.
7. Open a pull request, review its changed-file list, and run the relevant checks. Do not merge until explicitly approved.
