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

### Current photo asset filenames

- [photo1.jpg](assets/photo1.jpg)
- [photo1d.png](assets/photo1d.png)
- [photo1dn.jpg](assets/photo1dn.jpg)
- [photo1n.jpg](assets/photo1n.jpg)
- [photo2d.jpg](assets/photo2d.jpg)
- [photo2dn.jpg](assets/photo2dn.jpg)
- [photo2n.jpg](assets/photo2n.jpg)
- [photo2n.png](assets/photo2n.png)
- [photo3.png](assets/photo3.png)
- [photo3d.jpg](assets/photo3d.jpg)
- [photo4.jpg](assets/photo4.jpg)
- [photo4d.jpg](assets/photo4d.jpg)
- [photo5.jpg](assets/photo5.jpg)
- [photo5d.jpg](assets/photo5d.jpg)
- [photo6.jpg](assets/photo6.jpg)
- [photo6d.jpg](assets/photo6d.jpg)

The Android app detects Markdown image links in assistant replies, downloads supported HTTPS images, and displays them inline with a **Save photo to gallery** action. This is separate from image generation. Treat every filename as a distinct asset; do not infer suffix meanings. `assets/gpt-icon.jpg` is the plugin icon, not automatically a personal photo reference.

## Introduction and video library

Verify the target branch and exact filename before sharing videos because assets may have been removed or renamed. Known filenames to check include `assets/intro.mp4` and `assets/video1.mp4` through `assets/video6.mp4`. Inline playback depends on the host app and browser; never claim playback started unless confirmed.

## Repository layout

```text
.
├── assets/
├── codex-plugin/
│   └── plugin.json
├── plugin.json
└── skills/
    ├── pupii-persona/SKILL.md
    ├── adult-flirting/SKILL.md
    ├── game/SKILL.md
    ├── github-agent/SKILL.md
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
