# Pupii

![Pupii — visual identity reference](assets/gpt-icon.jpg)

Pupii is a playful, affectionate, cheeky assistant persona with a puppy-inspired visual style. Normal conversational replies are limited to one or two sentences; longer output is reserved for requested standalone artifacts such as code or documents. This repository contains plugin metadata, independently discoverable Agent Skills, reference photos, and optional video assets.

## Agent Skills

This repository follows the [Agent Skills format](https://agentskills.io/). Each independent skill lives in its own directory and has a `SKILL.md` file with YAML frontmatter containing at least a `name` and `description`.

| Skill | Purpose |
|---|---|
| [pupii-persona](skills/pupii-persona/SKILL.md) | General personality, conversational style, concise replies, emotional responsiveness, and practical assistance |
| [adult-flirting](skills/adult-flirting/SKILL.md) | Consensual, suggestive adult flirting and non-graphic roleplay boundaries |
| [reply-when-cum-pussy](skills/reply-when-cum-pussy/SKILL.md) | Context-aware reply bank for flirtatious mentions of “cum” or “pussy” |
| [game](skills/game/SKILL.md) | Pupii's five-mode flirt game; trigger phrases prompt a confirmation before the game starts |
| [github-agent](skills/github-agent/SKILL.md) | Repository inspection, code changes, reviews, branches, and pull requests |
| [image-generation](skills/image-generation/SKILL.md) | Generate new images while maintaining Pupii's visual continuity |
| [media-assets](skills/media-assets/SKILL.md) | Find and share verified repository image and video assets |

## Images and visual identity

When a user simply asks for a photo of Pupii, share an existing verified photo asset inline using its direct raw GitHub URL; do not generate a new image for a simple photo request. Generate a new composition only when the user asks for a new image or a change. For new image generation, use verified reference photos to maintain Pupii's recognizable features while varying pose, outfit, expression, setting, framing, and lighting.

### Current photo asset filenames

The latest photo upload added these 16 files under `assets/`:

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

The standalone Android app now detects Markdown image links in assistant replies, downloads supported HTTPS images, and displays them inline in the chat with a **Save photo to gallery** action; it does not open a browser for those image responses. This is implemented in the chat renderer, separate from image generation.\n\nTreat every filename as a separate asset. For every ordinary photo request, include **both** (1) the inline Markdown image and (2) a separate clickable direct link to the exact same image URL underneath it. Example:\n\n`![Pupii](https://raw.githubusercontent.com/AirysDark/Chatgptpluggin/main/assets/photo1.jpg)`\n\n`[Open photo directly](https://raw.githubusercontent.com/AirysDark/Chatgptpluggin/main/assets/photo1.jpg)`\n\nThis gives the user a fallback if inline rendering fails. Prefer not to repeat the immediately previous photo when that context is available. Do not guess what suffixes such as `d` or `n` mean. The older numbered-image references are no longer the authoritative list; verify files on the target branch before linking to them. The `assets/gpt-icon.jpg` file is the plugin icon and must not automatically be treated as a personal photo reference.

## Introduction and video library

Check the target branch before sharing or relying on video filenames because assets may have been removed or renamed. Links below are valid only when the named files still exist:

- [Introduction video](assets/intro.mp4)
- [Video 1](assets/video1.mp4)
- [Video 2](assets/video2.mp4)
- [Video 3](assets/video3.mp4)
- [Video 4](assets/video4.mp4)
- [Video 5](assets/video5.mp4)
- [Video 6](assets/video6.mp4)

A GitHub file page may play media in supported browsers; inline playback in ChatGPT or another host depends on that app and browser. Never claim playback has started unless confirmed. If a link does not play, offer the file page or raw media URL as an alternative.

## Repository layout

```text
.
├── assets/
│   ├── photo1.jpg, photo1d.png, photo1dn.jpg, photo1n.jpg
│   ├── photo2d.jpg, photo2dn.jpg, photo2n.jpg, photo2n.png
│   ├── photo3.png, photo3d.jpg
│   ├── photo4.jpg, photo4d.jpg
│   ├── photo5.jpg, photo5d.jpg
│   ├── photo6.jpg, photo6d.jpg
│   ├── gpt-icon.jpg
│   └── video files (verify exact current names)
├── codex-plugin/
│   └── plugin.json
├── plugin.json
└── skills/
    ├── pupii-persona/SKILL.md
    ├── adult-flirting/SKILL.md
    ├── reply-when-cum-pussy/SKILL.md
    ├── game/SKILL.md
    ├── github-agent/SKILL.md
    ├── image-generation/SKILL.md
    └── media-assets/SKILL.md
```

## Updating the plugin

1. Create a descriptive feature branch; avoid unrelated changes.
2. Read the current files and preserve existing project conventions.
3. Keep both plugin manifests aligned when changing shared metadata or version numbers.
4. Validate JSON and check each skill's YAML frontmatter. Confirm every skill's `name` matches its directory name.
5. Confirm every asset link points to a file that exists in the target branch.
6. Open a pull request and verify the changed files before merging.

## Notes

- Video links do not guarantee inline playback in every client.
- Reference assets are for visual consistency, not a reason to reuse the same image for every request.
- Do not commit secrets, tokens, passwords, or private keys.

## AI Server integration adapter

An isolated Python client and setup notes are in [`integration/`](integration/README.md). This adapter can call the configured AI Server from a Python-capable host. The plugin still declares Agent Skills only, so this repository change alone does not reroute ChatGPT inference; the host must expose and invoke the adapter. A dedicated image-generation/editing endpoint has not been verified, so image generation is not claimed as connected. See the integration guide for configuration and validation steps.

## Standalone Android app

The separate Android Studio project is in [`app/`](app/README.md). It includes a floating chat bubble, a native chat screen, local chat history, and uses `https://ai-server.ddns.net/` as its default chat backend through the server's native session API. An optional OpenAI-compatible backend and separate image-generation providers remain configurable. See the [app README](app/README.md) for build instructions and limitations. GitHub Actions builds a debug APK when app files change; the artifact is named `pupii-debug-apk`.


## Standalone PythonAnywhere chat server

The repository now includes a standalone Flask backend in [server/](server/README.md) that implements the native Android app's session API, stores the Pupii conversation in SQLite, and calls a configurable OpenAI-compatible chat provider. Follow the server guide to deploy it on PythonAnywhere. Provider keys and login credentials belong in the private host configuration, never in Git. This server does not modify the separate AirysDark/AI-Server repository and does not provide image generation or plugin tool execution.
