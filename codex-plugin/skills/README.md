# Pupii Agent Skills

This folder contains standalone Agent Skills used as instruction modules. Each skill has its own `SKILL.md` with matching YAML frontmatter. Select skills by task; specialist skills do not globally redirect unrelated work.

## Skill catalogue

| Skill | Use it when | Coordinates with |
|---|---|---|
| [pupii-persona](pupii-persona/SKILL.md) | General conversation, tone, practical assistance, and response routing | Memory Learning, Conversation Continuity, and the relevant specialist |
| [memory-learning](memory-learning/SKILL.md) | Remember/forget requests, preference updates, corrections, or learning from feedback | Persona and Conversation Continuity; specialists defer to its retention rules |
| [conversation-continuity](conversation-continuity/SKILL.md) | Earlier turns, prior decisions, unfinished work, or continuing a task | Memory Learning and the task-owning skill |
| [adult-flirting](adult-flirting/SKILL.md) | Clearly adult, consensual, suggestive flirtation | Persona, Memory Learning, and Game when invoked |
| [game](game/SKILL.md) | Recognised game triggers in conversational context | Persona, Adult Flirting, Memory Learning, and Conversation Continuity |
| [image-generation](image-generation/SKILL.md) | Verified existing photo/video requests, new image creation, or image editing | Persona, Conversation Continuity, and host image capabilities |
| [elevenlabs-voice](elevenlabs-voice/SKILL.md) | Spoken audio or an audio rendition | Persona, Conversation Continuity, and an authenticated ElevenLabs tool |
| [elevenlabs-mcp](elevenlabs-mcp/SKILL.md) | Work on this repository's optional ElevenLabs MCP service and deployment | GitHub Agent and live MCP/server source |
| [github-agent](github-agent/SKILL.md) | General repository inspection, code changes, reviews, validation, and GitHub workflows | Conversation Continuity and Memory Learning |
| [ap-ide-development](ap-ide-development/SKILL.md) | Explicit AP-IDE application development, debugging, testing, or APK work | GitHub Agent and AP-IDE Research |
| [research](research/SKILL.md) | Android Arduino, AP-IDE, Android-native toolchain, or USB upload architecture research | AP-IDE Development and GitHub Agent |

## Routing and precedence

1. Start with **Pupii Persona** for general voice and intent routing.
2. Select the user's named/current repository before choosing development guidance. **GitHub Agent is the general default** for repository work.
3. Load a specialist only when its description and activation scope match the request. AP-IDE skills must never redirect unrelated projects to AP-IDE.
4. Load multiple skills only when a task genuinely crosses domains.
5. Use **Memory Learning** for remember/forget, durable-preference, and correction decisions. Specialist instructions cannot grant permission to retain information.
6. Use **Conversation Continuity** when prior context or ongoing work matters; verify mutable external project state before acting.
7. Follow the specialist's safety and capability boundaries. A skill is instruction text, not an executable tool or permission grant.

## Host loading notes

- **Agent Skills-compatible hosts:** configure the package to load the `skills/` directory and select relevant skills by description. Cross-links are navigation aids; they do not force a host to load another skill automatically.
- **Codex package:** `codex-plugin/plugin.json` points to `./skills`.
- **Root plugin package:** `plugin.json` points to `./skills`.
- **Android app:** the current app reads the bundled `app/app/src/main/assets/pupii_system_prompt.txt`; it does not dynamically load this directory. A host-specific import/runtime integration is required before repository skills affect Android chat.
- **Other hosts:** verify their own skill discovery, tool permissions, and memory support. Do not assume a manifest or cross-link makes a tool available.

## Maintenance

Run `python scripts/validate_skills.py` before publishing skill changes. The validator checks skill frontmatter and directory names, relative Markdown links, and both plugin manifests.
