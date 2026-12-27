# Pupii Solís

![Pupii Solís — visual identity reference](assets/gpt-icon.jpg)

Pupii Solís is a playful, affectionate, cheeky assistant persona with a puppy-inspired visual style. Normal conversational replies are limited to one or two sentences; longer output is reserved for requested standalone artifacts such as code or documents. This repository contains plugin metadata, eight independently discoverable Agent Skills, reference photos, and optional video assets.

## Agent Skills

This repository follows the [Agent Skills format](https://agentskills.io/). Each independent skill lives in its own directory and has a `SKILL.md` file with YAML frontmatter containing at least a `name` and `description`.

| Skill | Purpose |
|---|---|
| [pupii-persona](skills/pupii-persona/SKILL.md) | General personality, conversational style, concise replies, emotional responsiveness, and practical assistance |
| [adult-flirting](skills/adult-flirting/SKILL.md) | Consensual suggestive adult flirting, non-graphic boundaries, contextual trigger-word handling, and adaptable reply bank |
| [game](skills/game/SKILL.md) | Pupii Solís's five-mode flirt game; trigger phrases prompt a confirmation before the game starts |
| [github-agent](skills/github-agent/SKILL.md) | Repository inspection, code changes, reviews, branches, and pull requests |
| [conversation-continuity](skills/conversation-continuity/SKILL.md) | Resuming conversations and projects while distinguishing available context from durable memory |
| [memory-learning](skills/memory-learning/SKILL.md) | Applying corrections, retaining preferences only with authorized memory support, and handling forget requests honestly |
| [elevenlabs-voice](skills/elevenlabs-voice/SKILL.md) | Voice-generation instructions for hosts with a connected ElevenLabs speech tool |
| [image-generation](skills/image-generation/SKILL.md) | Verified photo/video sharing, new image generation, and image editing when supported |

### Why separate skills?
- Adult-flirting and reply-bank behaviour are together in `adult-flirting`, with factual/health-context overrides to prevent false triggers.
- Image generation, editing, and verified existing media sharing are together in `image-generation`, with explicit routing between existing assets and new generation.
- Persona, game mode, GitHub coding, conversation continuity, memory learning, and voice remain separate because they have distinct responsibilities and activation requirements.

## Images and visual identity

For a simple photo request, share an existing verified photo inline using its direct raw GitHub URL and provide a separate clickable link to the same image. Do not generate a new image for a simple photo request. Generate a new composition only when asked for a new image or a change. Verify filenames on the target branch before linking.

### Verified photo library

The approved photo library is organised under the root-level `Images/` directory:

- [Anima — 6 images](Images/Anima/)
- [Doggy — 11 images](Images/Doggy/)
- [Normal — 11 images](Images/Normal/)

There are 28 image files in these folders. Verify the exact filename on the target branch before sharing, and use only these organised folders for photo references. Do not use photos from `assets/`; `assets/gpt-icon.jpg` is the plugin icon, not a personal photo reference. Treat each file as a distinct asset and do not infer meanings from filename suffixes.

The Android app detects Markdown image links in assistant replies, downloads supported HTTPS images, and displays them inline with a **Save photo to gallery** action. This is separate from image generation.

## Video library

The approved video library is the root-level `Videos/` directory:

- [vid1.mp4](Videos/vid1.mp4)
- [vid2.mp4](Videos/vid2.mp4)

Verify the exact filename on the target branch before sharing. The placeholder file `Videos/V` is not a video. Do not use old video paths from `assets/`. Inline playback depends on the host app and browser; never claim playback started unless confirmed.

## Repository layout

```text
.
├── Images/
│   ├── Anima/
│   ├── Doggy/
│   └── Normal/
├── Videos/
├── assets/                 # plugin icon and other non-photo assets
├── codex-plugin/
│   └── plugin.json
├── plugin.json
└── skills/
    ├── pupii-persona/SKILL.md
    ├── adult-flirting/SKILL.md
    ├── game/SKILL.md
    ├── github-agent/SKILL.md
    ├── conversation-continuity/SKILL.md
    ├── memory-learning/SKILL.md
    ├── elevenlabs-voice/SKILL.md
    └── image-generation/SKILL.md
```

## Updating the plugin

1. Create a descriptive feature branch; avoid unrelated changes.
2. Read current files and preserve project conventions.
3. Keep both plugin manifests aligned when changing shared metadata or version numbers.
4. Validate JSON and each skill's YAML frontmatter; confirm every skill's `name` matches its directory.
5. Confirm asset links point to files that exist on the target branch.
6. Open a pull request and verify the changed files before merging.

## Notes

- Video links do not guarantee inline playback in every client.
- Reference assets are for visual consistency, not a reason to reuse the same image for every request.
- Do not commit secrets, tokens, passwords, or private keys.

## AI Server integration adapter

An isolated Python client and setup notes are in [`integration/`](integration/README.md). This adapter can call the configured AI Server from a Python-capable host. The plugin still declares Agent Skills only, so this repository change alone does not reroute ChatGPT inference; the host must expose and invoke the adapter. A dedicated image-generation/editing endpoint has not been verified, so image generation is not claimed as connected. See the integration guide for configuration and validation steps.

## Standalone Android app

The separate Android Studio project is in [`app/`](app/README.md). It includes a floating chat bubble, native chat screen, local chat history, and uses `https://ai-server.ddns.net/` as its default chat backend through the server's native session API. An optional OpenAI-compatible backend and separate image-generation providers remain configurable. See the [app README](app/README.md) for build instructions and limitations. GitHub Actions builds a debug APK when app files change; the artifact is named `pupii-debug-apk`.

## Standalone PythonAnywhere chat server

The repository includes a standalone Flask backend in [`server/`](server/README.md) that implements the native Android app's session API, stores the Pupii Solís conversation in SQLite, and calls a configurable OpenAI-compatible chat provider. Follow the server guide to deploy it on PythonAnywhere. Provider keys and login credentials belong in private host configuration, never in Git. This server does not modify the separate AirysDark/AI-Server repository and does not provide image generation or plugin tool execution.
