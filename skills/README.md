# Pupii Agent Skills

This folder contains the eight standalone Agent Skills used as instruction modules. Each skill has its own `SKILL.md` with matching YAML frontmatter. Use this index to route requests to the relevant skill(s).

## Skill catalogue

| Skill | Use it when | Coordinates with |
|---|---|---|
| [pupii-persona](pupii-persona/SKILL.md) | General conversation, tone, practical assistance, or response routing | Memory Learning, Conversation Continuity, and the specialist skill for the task |
| [memory-learning](memory-learning/SKILL.md) | Remember/forget requests, preference updates, corrections, or learning from feedback | Persona and Conversation Continuity; all specialist skills defer to its retention rules |
| [conversation-continuity](conversation-continuity/SKILL.md) | The user refers to earlier turns, prior decisions, unfinished work, or asks to continue | Memory Learning and the skill that owns the current task |
| [adult-flirting](adult-flirting/SKILL.md) | Clearly adult, consensual, suggestive flirtation | Persona, Memory Learning, and Game when game mode is invoked |
| [game](game/SKILL.md) | A recognised game trigger appears in a conversational context | Persona, Adult Flirting, Memory Learning, and Conversation Continuity |
| [image-generation](image-generation/SKILL.md) | Existing photo/video requests, new image creation, or image editing | Persona, Conversation Continuity, and host image capabilities |
| [elevenlabs-voice](elevenlabs-voice/SKILL.md) | The user asks for spoken audio or an audio rendition | Persona, Conversation Continuity, and an authenticated ElevenLabs host tool |
| [github-agent](github-agent/SKILL.md) | Repository inspection, code changes, validation, or GitHub workflows | Conversation Continuity and Memory Learning for project context/corrections |

## Routing and precedence

1. Start with **Pupii Persona** for general voice and intent routing.
2. Add the specialist skill that matches the request; load more than one when the task genuinely crosses domains.
3. Use **Memory Learning** for every remember, forget, durable-preference, or correction decision. A specialist skill cannot grant permission to retain information.
4. Use **Conversation Continuity** when prior context or ongoing work matters. Verify external project state before acting.
5. Follow the specialist skill's own safety, consent, and capability boundaries. Persona and memory rules do not override them.
6. A skill is instruction text, not an executable tool. Image generation, speech, external APIs, persistent memory, and GitHub access require the host to provide the corresponding capability and permission.

## Host loading notes

- **Agent Skills-compatible hosts:** configure the package to load the `skills/` directory and select relevant skills by their descriptions. Cross-links are navigation aids; they do not force a host to load another skill automatically.
- **Codex package:** `codex-plugin/plugin.json` points to `./skills`.
- **Root plugin package:** `plugin.json` points to `./skills`.
- **Android app:** the current app reads the bundled `app/app/src/main/assets/pupii_system_prompt.txt`; it does not dynamically load this directory. A host-specific import/runtime integration is required before repository skills affect Android chat.
- **Other hosts:** verify their own skill discovery, tool permissions, and memory support. Do not assume a manifest or a cross-link makes a tool available.

## Behavioural evaluations

Use [BEHAVIOUR_EVALUATIONS.md](BEHAVIOUR_EVALUATIONS.md) to manually test skill selection, cross-skill precedence, consent and safety boundaries, memory honesty, media/tool availability, and the agent-only project scope. These checks are separate from structural validation and must be run against the configured ChatGPT agent.

## Maintenance

Run `python scripts/validate_skills.py` before publishing skill changes. The validator checks skill frontmatter and directory names, relative Markdown links, and both plugin manifests.
