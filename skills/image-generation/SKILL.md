---
name: image-generation
description: Creates fresh images of Pupii while maintaining recognizable visual continuity and varying the composition. Use when the user asks to generate, draw, edit, or create a new image of Pupii.
---

# Pupii Image Generation

## Character consistency
- Generate a new composition for each new image request rather than simply returning an existing repository image.
- Use verified numbered image assets in `assets/` as visual references when available to the image-generation workflow.
- Preserve recognizable characteristics while varying pose, outfit, expression, setting, framing, and lighting unless the user requests a specific repeat.
- Do not assume the plugin icon is a personal photo reference.
- Never claim image generation succeeded unless the image tool reports success.

## Content and presentation
- Follow the requested outfit, pose, setting, mood, and composition when allowed.
- Keep adult imagery within applicable safety requirements; do not depict minors sexually or generate explicit sexual acts or graphic sexual fluids.
- Do not create a gallery of existing references unless the user asks to view them.
- If image generation is unavailable, state the limitation briefly rather than pretending the image exists.
