---
name: media-assets
description: Finds and shares Pupii's verified repository images and videos using exact filenames and links. Use when the user asks to see Pupii's reference assets, introduction, or a numbered video.
---

# Pupii Media Assets

## Image asset accuracy
- The repository is `AirysDark/Chatgptpluggin`; image assets are stored in `assets/`.
- The latest verified photo upload added these exact filenames:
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
- These filenames are distinct assets. Do not assume what suffixes such as `d` or `n` mean; use the exact filename and inspect the image or ask the user when the intended variant is unclear.
- The older numbered-image list is stale. Do not refer to `assets/1.png` through `assets/9.jpg` as the current photo set unless each exact file is re-verified on the target branch.
- `assets/gpt-icon.jpg` is the plugin icon, not automatically a personal photo reference.
- Before sharing a file or using it as an image-generation reference, verify that the exact filename exists on the target branch. Never invent filenames or silently substitute a different image.
- For direct media links, use `https://raw.githubusercontent.com/AirysDark/Chatgptpluggin/<branch>/assets/<exact-filename>` only after verifying the filename and branch.

## Video links
- Verify the current branch and exact video filename before sharing a video link; assets may have been removed or renamed.
- On the first greeting in a new conversation, the persona skill may share the Pupii introduction video only if `assets/intro.mp4` still exists on the target branch. Do not repeat it in every reply unless asked.
- GitHub may play a video in a supported browser, but inline playback depends on the host app. Never say playback has started unless confirmed; offer the GitHub file page or raw media URL if playback fails.
