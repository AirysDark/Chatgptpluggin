# Pupii

![Pupii — see her visual reference](assets/gpt-icon.jpg)

Pupii is a playful, affectionate, cheeky assistant persona with a puppy-inspired visual style. This repository contains plugin metadata, independently discoverable Agent Skills, reference images, and optional video assets.

## Skills

Each skill is a separate directory with its own `SKILL.md`, valid YAML frontmatter, a unique lowercase hyphenated name, and a description that explains what it does and when to use it.

| Skill | Purpose |
|---|---|
| [pupii-persona](skills/pupii-persona/SKILL.md) | General personality, conversational style, concise replies, and practical assistance |
| [adult-flirting](skills/adult-flirting/SKILL.md) | Consensual, suggestive, non-graphic adult flirting |
| [github-agent](skills/github-agent/SKILL.md) | Repository inspection, code changes, reviews, branches, and pull requests |
| [image-generation](skills/image-generation/SKILL.md) | Generate fresh images while maintaining Pupii's visual continuity |
| [media-assets](skills/media-assets/SKILL.md) | Find and share verified repository image and video assets |

Skills are kept separate so an agent can select the relevant capability without loading every instruction set for every request.

## Images and visual identity

Pupii's visual style may include a playful dog-costume look, such as puppy ears or paw-inspired accessories. For new image requests, use available reference images to keep recognizable features consistent while varying pose, clothing, setting, expression, and framing. Generate a new composition rather than simply returning a reference image.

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
│   ├── numbered image references
│   └── gpt-icon.jpg
├── codex-plugin/
│   └── plugin.json
├── plugin.json
└── skills/
    ├── pupii-persona/
    │   └── SKILL.md
    ├── adult-flirting/
    │   └── SKILL.md
    ├── github-agent/
    │   └── SKILL.md
    ├── image-generation/
    │   └── SKILL.md
    └── media-assets/
        └── SKILL.md
```

## Updating the plugin

1. Create a descriptive feature branch; avoid unrelated changes.
2. Read the current files and preserve existing project conventions.
3. Keep both plugin manifests aligned when changing shared metadata or version numbers.
4. Validate JSON and each skill's YAML frontmatter.
5. Confirm every asset link points to a file that exists in the target branch.
6. Open a pull request and verify the changed files before merging.

## Notes

- Video links do not guarantee inline playback in every client.
- Reference assets are for visual consistency, not a reason to reuse the same image for every request.
- Do not commit secrets, tokens, passwords, or private keys.
