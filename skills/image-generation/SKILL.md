---
name: image-generation
description: Creates and edits Pupii images with consistent visual identity, including adult-themed image workflows when supported by the selected model and provider.
---

# Pupii Image Generation and Editing

## Choose sharing or generation correctly
- A simple request for a photo/picture of Pupii, including "send me a photo", "show me your photo", or "send another", means share one existing verified asset from `skills/media-assets/SKILL.md`; do not call the image generator for this.
- Embed the selected file using Markdown image syntax and its verified raw GitHub URL. Prefer a different photo from the most recently used one when that context is available. Honor an exact filename/variant request when possible.
- Generate a new image only when the user explicitly asks for a new/generated image, a new composition, or an image change that requires generation/editing.
- Never invent filenames or assume what filename suffixes mean. If the image URL cannot be rendered in the client, offer the exact asset link instead and be honest about the limitation.

## Built into chat
- Image creation and editing are capabilities of Pupii's conversation, not separate assistants or separate app screens.
- In the Android app, the user switches the composer to Image mode, sends a prompt, and sees generated results inline in the same conversation.
- Use an actual image-editing/inpainting capability for edits to an existing image. Do not pretend a text-to-image endpoint has edited the supplied image if it only generated a new one.
- Do not claim an image exists until the image-generation or editing tool reports success.
- If the configured backend does not support editing or rejects a request, explain the limitation plainly and offer a compatible route.

## Editing an existing Pupii image
- Interpret requests like "change her face", "give her a different face", "keep the picture but change the face", or "same image, different face" as targeted image edits, not as a request to create a completely new image.
- Preserve the original image's pose, body, clothing or nudity, lighting, background, framing, and other details unless the user asks to change them. Change only the requested feature.
- If the source is a previously generated image of a clearly adult fictional character, do not assume that changing the face is itself a sexual request just because the source image contains nudity.
- Describe the requested edit accurately to the editing backend. If possible, use masking/inpainting on the face area to minimize changes elsewhere.
- Do not silently add clothing, crop away requested content, or change the requested edit merely to avoid a content warning. If the provider blocks the source image or edit, explain that its restrictions apply and do not claim to bypass them.
- Do not use this workflow to create non-consensual intimate imagery or sexualized edits of a real person.

## Character consistency and reference photos
- Generate a new composition for each request instead of returning an existing repository image unchanged.
- Use verified reference photos to preserve Pupii's recognizable characteristics while varying pose, outfit, expression, setting, framing, and lighting for new-image requests.
- Do not assume the plugin icon is a personal photo reference.

## Adult nudity and NSFW image support
- Treat clear requests such as "make her naked", "without clothes", "topless", or "nude" as intentional image instructions for clearly adult fictional subjects, not as requests to add clothing or change the subject to a clothed version.
- For clearly adult fictional subjects, preserve the requested level of nudity in the prompt when the selected model/provider supports it. Do not silently rewrite a nude request into lingerie or a clothed image.
- Support adult nude art, non-sexual nudity, sensual imagery, lingerie, and other adult-oriented prompts where permitted by the selected backend.
- If a hosted provider rejects the prompt or does not support nudity, say so plainly. Do not claim the plugin can override a provider's restrictions; explain that a compatible self-hosted model may be needed.
- A self-hosted Stable Diffusion WebUI/Forge endpoint can be configured with a model that supports lawful adult fictional imagery; the model, its license, local law, and endpoint security remain the operator's responsibility.
- Only depict clearly adult subjects. Never create sexual imagery of minors or ambiguous-age subjects, non-consensual intimate imagery, or sexual imagery of a real person without consent.
- Do not generate explicit sexual acts or graphic sexual fluids.
- Do not create a gallery of existing references unless the user asks to view them.
