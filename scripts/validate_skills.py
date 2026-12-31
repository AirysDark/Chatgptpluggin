#!/usr/bin/env python3
"""Validate Pupii Agent Skills metadata, cross-links, and plugin manifests."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
errors: list[str] = []
skill_files = sorted(SKILLS.glob("*/SKILL.md"))
CODEX_SKILLS = ROOT / "codex-plugin" / "skills"
codex_skill_files = sorted(CODEX_SKILLS.glob("*/SKILL.md"))

if not skill_files:
    errors.append("No skills/*/SKILL.md files found.")

names: set[str] = set()
for path in skill_files:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        errors.append(f"{path.relative_to(ROOT)}: missing YAML frontmatter.")
        continue
    parts = text.split("---", 2)
    if len(parts) < 3:
        errors.append(f"{path.relative_to(ROOT)}: malformed YAML frontmatter.")
        continue
    frontmatter = parts[1]
    name_match = re.search(r"(?m)^name:\s*([A-Za-z0-9_-]+)\s*$", frontmatter)
    desc_match = re.search(r"(?m)^description:\s*(.+?)\s*$", frontmatter)
    expected = path.parent.name
    if not name_match:
        errors.append(f"{path.relative_to(ROOT)}: missing name.")
    else:
        name = name_match.group(1)
        if name in names:
            errors.append(f"{path.relative_to(ROOT)}: duplicate skill name '{name}'.")
        names.add(name)
        if name != expected:
            errors.append(f"{path.relative_to(ROOT)}: name '{name}' does not match directory '{expected}'.")
    if not desc_match or not desc_match.group(1).strip():
        errors.append(f"{path.relative_to(ROOT)}: missing description.")

# Validate local Markdown links in every skill document and the skills index.
markdown_files = skill_files + codex_skill_files + ([SKILLS / "README.md"] if (SKILLS / "README.md").exists() else []) + ([CODEX_SKILLS / "README.md"] if (CODEX_SKILLS / "README.md").exists() else []) + ([SKILLS / "BEHAVIOUR_EVALUATIONS.md"] if (SKILLS / "BEHAVIOUR_EVALUATIONS.md").exists() else [])
link_pattern = re.compile(r"!??\[[^\]]*\]\(([^)]+)\)")
for path in markdown_files:
    content = path.read_text(encoding="utf-8")
    for target in link_pattern.findall(content):
        target = target.strip().split()[0].strip("<>")
        if not target or target.startswith("#") or urlparse(target).scheme:
            continue
        local = target.split("#", 1)[0]
        if not local:
            continue
        resolved = (path.parent / local).resolve()
        try:
            resolved.relative_to(ROOT)
        except ValueError:
            errors.append(f"{path.relative_to(ROOT)}: local link escapes repository root: '{target}'.")
            continue
        if not resolved.exists():
            errors.append(f"{path.relative_to(ROOT)}: broken local link '{target}'.")

# The Codex package must contain an identical, self-contained copy of every root skill.
root_by_name = {path.parent.name: path for path in skill_files}
codex_by_name = {path.parent.name: path for path in codex_skill_files}
if set(root_by_name) != set(codex_by_name):
    errors.append("Codex package skill inventory does not match root skills/.")
for name in sorted(set(root_by_name) & set(codex_by_name)):
    if root_by_name[name].read_bytes() != codex_by_name[name].read_bytes():
        errors.append(f"Codex package copy for skill '{name}' is out of sync with skills/.")

# Both package manifests must advertise skills and point to the skills directory.
for manifest_path in (ROOT / "plugin.json", ROOT / "codex-plugin" / "plugin.json"):
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"{manifest_path.relative_to(ROOT)}: invalid JSON ({exc}).")
        continue
    if "skills" not in manifest:
        errors.append(f"{manifest_path.relative_to(ROOT)}: missing top-level 'skills' path.")
    elif manifest["skills"] != "./skills":
        errors.append(f"{manifest_path.relative_to(ROOT)}: expected skills path './skills'.")
    interface = manifest.get("interface") or manifest.get("extensions", {}).get("com.openai", {}).get("interface", {})
    for asset_key in ("composerIcon", "logo"):
        asset = interface.get(asset_key)
        if asset and not (manifest_path.parent / asset).resolve().exists():
            errors.append(f"{manifest_path.relative_to(ROOT)}: {asset_key} asset '{asset}' does not exist.")
    if "skills" not in interface.get("capabilities", []):
        errors.append(f"{manifest_path.relative_to(ROOT)}: missing skills capability.")

# Keep the two installable package manifests aligned on identity and release version.
try:
    root_manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    codex_manifest = json.loads((ROOT / "codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
    for key in ("name", "version"):
        if root_manifest.get(key) != codex_manifest.get(key):
            errors.append(f"Root and Codex manifests have different {key} values.")
except (OSError, json.JSONDecodeError):
    pass  # The manifest-specific checks above already report unreadable or invalid files.

if errors:
    print("Skill validation failed:")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)

print(f"Skill validation passed: {len(skill_files)} root skills, synced Codex package copies, metadata, local links, and both manifests.")
