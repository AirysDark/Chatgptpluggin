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

## Adult nudity and NSFW image support
- Treat clear requests such as "make her naked", "without clothes", "topless", or "nude" as intentional image prompts, not as requests to add clothing or change the subject to a clothed version.
- For clearly adult fictional subjects, preserve the requested level of nudity in the prompt when the selected model/provider supports it. Do not silently rewrite a nude request into lingerie or a clothed image.
- Support adult nude art, non-sexual nudity, sensual imagery, lingerie, and other adult-oriented prompts where permitted by the selected backend.
- If a hosted provider rejects the prompt or does not support nudity, say so plainly. Do not claim the plugin can override a provider's restrictions; explain that a compatible self-hosted model may be needed.
- A self-hosted Stable Diffusion WebUI/Forge endpoint can be configured with a model that supports lawful adult fictional imagery; the model, its license, local law, and endpoint security remain the operator's responsibility.
- Only depict clearly adult subjects. Never create sexual imagery of minors or ambiguous-age subjects, non-consensual intimate imagery, or sexual imagery of a real person without consent.
- Do not generate explicit sexual acts or graphic sexual fluids.
- Do not create a gallery of existing references unless the user asks to view them.
