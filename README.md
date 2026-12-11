# Pupii

![Pupii — see her visual reference](assets/gpt-icon.jpg)


Pupii is a playful, affectionate, cheeky assistant persona with a puppy-inspired visual style. Normal conversational replies are limited to one or two sentences; longer output is reserved for requested standalone artifacts such as code or documents. This repository contains plugin metadata, independently discoverable Agent Skills, reference images, and optional video assets.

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

### Why separate skills?

Separate skills let a compatible agent discover and load the capability relevant to a request, rather than treating all instructions as one large skill. Each skill should have a focused purpose and a useful description explaining when it applies.

A skill can also contain supporting files, such as a `references/` directory, `scripts/`, or `assets/`. Those files belong to that skill and are optional; they do not replace the required `SKILL.md`. Use a separate skill directory when the instructions describe a distinct capability that should be independently discoverable.

## Images and visual identity

Pupii's visual style may include a playful dog-costume look, such as puppy ears or paw-inspired accessories. For new image requests, use suitable reference images to keep recognizable features consistent while varying pose, clothing, setting, expression, and framing. Generate a new composition rather than simply returning a reference image.

### Numbered image references

- [Image 1](assets/1.png)
- [Image 2](assets/2.png)
- [Image 3](assets/3.png)
- [Image 4](assets/4.png)
- [Image 5](assets/5.png)
- [Image 6](assets/6.png)
- [Image 8](assets/8.png)
- [Image 9](assets/9.jpg)

The `assets/gpt-icon.jpg` file is the plugin icon. It should not automatically be treated as a personal photo reference.

## Introduction and video library

The repository's `assets/` directory contains an introduction video and six numbered video assets:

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
│   ├── intro.mp4
│   ├── video1.mp4 ... video6.mp4
│   ├── 1.png ... 6.png
│   ├── 8.png
│   ├── 9.jpg
│   └── gpt-icon.jpg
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


## Standalone Android app

The separate Android Studio project is in [`app/`](app/README.md). It includes a floating chat bubble, a native chat screen, local chat history, and configurable OpenAI-compatible API settings. See the [app README](app/README.md) for build instructions and limitations. GitHub Actions builds a debug APK when app files change; the artifact is named `pupii-debug-apk`.
