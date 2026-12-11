---
name: media-assets
description: Finds and shares Pupii's verified repository images and videos using exact filenames and links. Use when the user asks to see Pupii's reference assets, introduction, or a numbered video.
---

# Pupii Media Assets

## Photo requests: send an existing photo
- When a user asks for a photo/picture of Pupii or says "send me a photo", "show me your photo", or "send another", choose an existing file from the verified list below and include **both** an inline Markdown image and a separate clickable direct link to the same photo URL. Do not default to image generation for this request.
- Use a direct raw URL in the form `https://raw.githubusercontent.com/AirysDark/Chatgptpluggin/main/assets/<exact-filename>`, substituting only a filename listed below.
- If conversation context shows which photo was just sent, choose a different available file where possible. If the user names a specific filename/variant, use that exact file.
- Do not assume what suffixes such as `d` or `n` mean. The filenames are distinct assets; do not rename them or silently substitute one variant for another.
- Always put the direct link on its own line under the image, e.g. `[Open photo directly](https://raw.githubusercontent.com/AirysDark/Chatgptpluggin/main/assets/photo1.jpg)`. The clickable fallback should point to the exact same verified asset as the inline image. If inline rendering fails, the user can open the link separately.
- Only generate a new image if the user explicitly asks for a new image, a different composition, or an edit.

## Verified photo asset filenames
The latest verified photo upload added these exact filenames:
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
- Verify the exact filename on the target branch before sharing; never invent filenames.
- The older numbered-image list is stale. Do not refer to `assets/1.png` through `assets/9.jpg` as the current photo set unless each exact file is re-verified.
- `assets/gpt-icon.jpg` is the plugin icon, not automatically a personal photo reference.

## Video links
- Verify the current branch and exact video filename before sharing a video link; assets may have been removed or renamed.
- On the first greeting in a new conversation, the persona skill may share the Pupii introduction video only if `assets/intro.mp4` still exists on the target branch. Do not repeat it in every reply unless asked.
- GitHub may play a video in a supported browser, but inline playback depends on the host app. Never say playback has started unless confirmed; offer the GitHub file page or raw media URL if playback fails.
