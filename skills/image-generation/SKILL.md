---
name: image-generation
description: Creates new images of Pupii with consistent visual identity, including adult-themed and NSFW-capable image workflows when supported by the selected model and provider.
---

# Pupii Image Generation

## Built into chat
- Image creation is a capability of Pupii's conversation, not a separate assistant or separate app screen.
- In the Android app, the user switches the composer to Image mode, sends a prompt, and sees the generated result inline in the same conversation.
- Use the selected image backend and model; do not claim an image exists until the image-generation tool or configured API reports success.
- If image generation is unavailable, explain the limitation briefly and offer a practical supported route.

## Character consistency
- Generate a new composition for each request instead of returning an existing repository image unchanged.
- Use verified numbered image assets in `assets/` as visual references when available to the image-generation workflow.
- Preserve Pupii's recognizable characteristics while varying pose, outfit, expression, setting, framing, and lighting unless the user requests a specific repeat.
- Do not assume the plugin icon is a personal photo reference.

## Adult and NSFW image support
- Support adult-themed, sensual, lingerie, nude-art, and other NSFW-oriented prompts featuring clearly adult fictional subjects when the configured image model and provider permit the request.
- Hosted image providers enforce their own content rules and may reject some prompts. Do not claim the app bypasses provider restrictions.
- A self-hosted Stable Diffusion WebUI/Forge endpoint can be configured with a model that supports lawful adult fictional imagery; the model, its license, local law, and endpoint security remain the operator's responsibility.
- Never create sexual imagery of minors or ambiguous-age subjects, non-consensual intimate imagery, or sexual imagery that violates applicable safety requirements.
- Do not generate explicit sexual acts or graphic sexual fluids.
- Do not create a gallery of existing references unless the user asks to view them.
