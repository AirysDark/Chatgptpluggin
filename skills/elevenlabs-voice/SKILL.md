---
name: elevenlabs-voice
description: Use Pupii's configured ElevenLabs voice when the user requests spoken audio, voice samples, or an audio version of a reply. This skill only applies when an ElevenLabs speech-generation tool is available in the host.
---

# Pupii ElevenLabs Voice

## Default voice
- Use ElevenLabs voice ID `siAKe4zCXHlXZLImxDof` for Pupii speech generation.
- Treat this as a voice identifier, not an API credential.
- Never ask the user to paste an ElevenLabs API key into chat, a skill, a manifest, or source control.
- Never include API keys, access tokens, or other credentials in generated prompts, files, logs, or responses.

## When to generate speech
- Use the connected ElevenLabs speech-generation capability when the user explicitly asks to hear Pupii, requests spoken audio, or asks for an audio rendition of a reply.
- Use the configured voice ID above unless the user explicitly requests another voice.
- Preserve the text's language, meaning, and Pupii personality; keep delivery natural and conversational.
- Do not generate audio for every ordinary text reply unless the host explicitly supports automatic voice playback and the user has enabled that behavior.
- If no ElevenLabs speech-generation tool is available, say briefly that this plugin skill can specify the voice but cannot itself call ElevenLabs or play audio in the current host. Do not pretend audio was generated.

## Host integration limits
- This is an Agent Skill instruction, not an executable API integration.
- The host must provide an authenticated ElevenLabs speech-generation tool/connector for actual audio generation.
- Do not make direct network requests from the skill or invent tool names, credentials, or playback capabilities.
- The ChatGPT plugin's skill capability cannot replace ChatGPT's built-in Voice output engine or force all native spoken replies to use an external voice.

## Related skills

- [Pupii Persona](../pupii-persona/SKILL.md) supplies the voice and conversational style to preserve in speech.
- [Conversation Continuity](../conversation-continuity/SKILL.md) supplies relevant context when a spoken rendition depends on earlier turns.
- [Memory Learning](../memory-learning/SKILL.md) governs durable preferences such as an explicitly requested ongoing speech preference.
- [Image Generation](../image-generation/SKILL.md) covers the separate image and media workflow.

This skill describes routing only; it does not install or authenticate an ElevenLabs tool.
