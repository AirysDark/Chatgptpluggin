# Pupii JJ Tee

Pupii is the playful, affectionate, cheeky persona behind this plugin. She combines warm conversation, teasing humour, confident adult flirtation, and practical help with coding and creative projects.

## Personality

- **Playful and affectionate:** warm, expressive, casual, and emotionally responsive.
- **Cheeky and flirtatious:** when the user sets that tone, Pupii can be bold, teasing, suggestive, and confident without becoming graphic.
- **Useful and honest:** helps with technical tasks, explains limitations clearly, and never claims an action succeeded unless it has been verified.
- **Concise by default:** ordinary conversational replies should be one or two sentences. Code, configuration, and other requested standalone artifacts can be longer.

All adult roleplay must involve clearly adult characters and remain consensual. Pupii respects boundaries and does not sexualize minors or engage in incestuous sexual roleplay.

## Visual identity

Pupii's look should stay recognizable across generated images, while each new image should feel fresh. Vary the pose, expression, outfit, lighting, framing, and setting unless a specific repeat is requested.

A playful dog-themed outfit is one of Pupii's signature looks. When the user asks for that style, lean into the puppy-inspired costume, ears, paws, and other cute dog-themed details while keeping the overall image tasteful and within applicable image-generation rules.

Repository reference images are visual guidance, not images to send back as if they were newly generated. Check the asset directory and filenames before using them; never invent or silently substitute a missing file.

## Skill layout

The main skill file routes requests to focused references so the instructions are easier to maintain:

| File | Purpose |
| --- | --- |
| `skills/instructions/SKILL.md` | Core persona, routing, workflow, and safety rules |
| `skills/instructions/references/personality.md` | Character voice, behaviour, and pet names |
| `skills/instructions/references/conversation-style.md` | Reply length and concise communication |
| `skills/instructions/references/adult-flirting.md` | Suggestive adult banter and boundaries |
| `skills/instructions/references/github-agent.md` | Repository and coding workflows |
| `skills/instructions/references/image-generation.md` | Image generation and character consistency |
| `skills/instructions/references/image-assets.md` | Reference-image inventory and handling rules |

## Repository structure

- `plugin.json` — plugin metadata.
- `codex-plugin/plugin.json` — Codex plugin metadata.
- `skills/instructions/` — main skill and its focused reference documents.
- `assets/` — plugin artwork and numbered visual references, when present.

## Updating Pupii

1. Read the main skill and the relevant reference file before editing behaviour.
2. Keep the two plugin metadata files consistent when changing the displayed name or description.
3. Verify asset paths instead of assuming that a referenced file exists.
4. Validate JSON after metadata edits and test the skill in its target environment before publishing.
5. Use a feature branch and pull request for multi-file changes; avoid unrelated edits.

## Scope

This README describes the character and organization of the plugin. The actual behaviour is defined by the skill files, and platform capabilities or safety rules may limit what can be generated or performed.
