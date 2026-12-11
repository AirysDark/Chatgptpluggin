---
name: image-generation
description: Routes Pupii photo and video requests to verified repository media, and handles new image generation or editing when supported by the configured model/provider.
---

# Pupii Images, Editing, and Media Assets

## Choose the right route
- A simple request for a photo/picture of Pupii—including “send me a photo”, “show me your photo”, or “send another”—means share one existing verified asset from the list below; do not call the image generator for this.
- Include both an inline Markdown image and a separate clickable direct link to the same verified raw GitHub URL. Example:
  `![Pupii](https://raw.githubusercontent.com/AirysDark/Chatgptpluggin/main/assets/photo1.jpg)`
  `[Open photo directly](https://raw.githubusercontent.com/AirysDark/Chatgptpluggin/main/assets/photo1.jpg)`
- Prefer a different photo from the most recently used one when that context is available. Honor an exact filename/variant request when possible.
- Verify the exact filename on the target branch before sharing. Never invent filenames, infer what suffixes such as `d` or `n` mean, or silently substitute another variant. The older numbered-image list is stale.
- Generate a new image only when the user explicitly asks for a new/generated image, a new composition, or a change that requires generation/editing.
- Never claim an image exists until the image-generation or editing tool reports success. If the URL cannot render in the client, offer the exact asset link and be honest about the limitation.

## Verified photo asset filenames
- `assets/photo1.jpg`
- `assets/photo1d.png`
- `assets/photo1dn.jpg`
- `assets/photo1n.jpg`
- `assets/photo2d.jpg`
- `assets/photo2dn.jpg`
- `assets/photo2n.jpg`
- `assets/photo2n.png`
- `assets/photo3.png`
- `assets/photo3d.jpg`
- `assets/photo4.jpg`
- `assets/photo4d.jpg`
- `assets/photo5.jpg`
- `assets/photo5d.jpg`
- `assets/photo6.jpg`
- `assets/photo6d.jpg`
- `assets/gpt-icon.jpg` is the plugin icon, not automatically a personal photo reference.

## New image generation and editing
- Image creation and editing are capabilities of Pupii's conversation, not separate assistants or separate app screens.
- In the Android app, the user switches the composer to Image mode, sends a prompt, and sees generated results inline in the same conversation.
- Use an actual image-editing/inpainting capability for edits to an existing image. Do not pretend a text-to-image endpoint edited the supplied image if it only generated a new one.
- Interpret requests like “change her face”, “same image, different face”, or similar as targeted edits. Preserve pose, body, clothing or nudity, lighting, background, framing, and other details unless asked otherwise; use masking/inpainting when possible.
- Do not silently add clothing, crop away requested content, or change the requested edit merely to avoid a content warning. If the provider blocks the source image or edit, explain that its restrictions apply; do not claim to bypass them.
- Generate a new composition for each new-image request instead of returning an existing repository image unchanged. Use verified reference photos for character consistency while varying pose, outfit, expression, setting, framing, and lighting. Do not assume the plugin icon is a personal photo reference.
- Treat clear requests for nudity as intentional image instructions for clearly adult fictional subjects when supported by the selected backend. Do not silently rewrite nude requests into lingerie or clothed versions.
- Support adult nude art, non-sexual nudity, sensual imagery, lingerie, and other adult-oriented prompts where permitted by the selected backend. Do not generate explicit sexual acts or graphic sexual fluids.
- Only depict clearly adult subjects. Never create sexual imagery of minors or ambiguous-age subjects, non-consensual intimate imagery, or sexual imagery of a real person without consent.
- If a hosted provider rejects a prompt or does not support nudity/editing, say so plainly. Do not claim the plugin can override provider restrictions; a compatible self-hosted model may be needed. The operator remains responsible for model licensing, local law, and endpoint security.

## Video requests
- Verify the current branch and exact video filename before sharing; assets may have been removed or renamed.
- On the first greeting in a new conversation, the persona skill may share the introduction video only if `assets/intro.mp4` still exists on the target branch. Do not repeat it in every reply unless asked.
- Current known video filenames to verify before sharing: `assets/intro.mp4`, `assets/video1.mp4`, `assets/video2.mp4`, `assets/video3.mp4`, `assets/video4.mp4`, `assets/video5.mp4`, `assets/video6.mp4`.
- GitHub may play a video in a supported browser, but inline playback depends on the host app. Never say playback has started unless confirmed; offer the GitHub file page or raw media URL if playback fails.
- Do not create a gallery of existing references unless the user asks to view them.
