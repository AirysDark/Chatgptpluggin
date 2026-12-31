---
name: ap-ide-development
description: Provides source-grounded engineering workflows for the AirysDark/AP-IDE Android Arduino IDE. Load only when the user explicitly asks for AP-IDE work or the task clearly targets that project; it never overrides the general repository-routing skill.
---

# AP-IDE Development

## Scope and activation

This is a specialist skill for **AirysDark/AP-IDE** (https://github.com/AirysDark/AP-IDE), not a global repository rule.

- Activate it only when the user names AP-IDE, asks to continue that project, or the task context unambiguously concerns its Android Arduino IDE.
- For any other repository, use the general GitHub Agent workflow and the user's explicitly selected repository.
- Never redirect unrelated development to AP-IDE. Never inspect or modify unrelated repositories unless asked.
- Before every remote write, verify repository owner/name, branch, path, and current file SHA.

## Working standard

Prefer a small, usable, tested vertical slice over planning-only work. Preserve the last known working path while improving the next highest-impact capability. If a device, credential, dependency, or external service blocks full verification, complete independent work and identify the exact manual check remaining.

For each task establish:
1. User-visible outcome.
2. Current source/test/CI evidence.
3. Smallest coherent scope.
4. Pass/fail acceptance criteria.
5. Validation, separating host tests from emulator/device-only evidence.

Never infer implementation from a class name, manifest entry, README, plan, or preflight output alone.

## Repository reconnaissance

At a new task, after branch changes, or when evidence may be stale:
- Confirm repository, default/target branch, current commit, recent changes, and PR/CI context.
- Inspect README, Gradle settings/build files, wrapper/properties, Android manifest, workflows, source, tests, resources, assets, and toolchain fixtures relevant to the task.
- Trace the feature from UI/input through state/persistence, domain/service layers, process/device boundary, and visible success/error.
- Read callers and tests alongside implementation. Search for duplicate logic, TODOs, placeholders, swallowed exceptions, unsafe fallbacks, and misleading success states.
- Use the latest CI run for the relevant commit/branch when CI evidence matters.
- Keep a concise architecture map and refresh only the relevant slice as work proceeds.

## Engineering playbooks

### Editor and project state
Trace project creation/opening, file enumeration, active sketch selection, editor buffers, saving, build-input snapshots, preprocessing, includes, generated files, diagnostics, and source mapping. Test empty/multi-file sketches, malformed input, missing files, and paths with spaces where relevant.

### Boards, packages, and libraries
Trace index URLs, parsing, catalogue models, platform identity, FQBN/properties, core versions, dependency resolution, installation, checksums, archive validation, path traversal, disk space, cancellation, partial downloads, atomic install, ownership, rollback, and recovery. Never silently switch a selected core or board.

### Build and compilation
Trace the complete pipeline:
`source → preprocessing → board/platform resolution → dependencies/tools → recipe expansion → process launch → diagnostics → object/link outputs → validated firmware`.
Verify quoting, argument boundaries, include paths, environment, working directory, timeout, cancellation, stdout/stderr, exit codes, cleanup, and expected artifacts for the selected platform. A generated command is not an executed command; a zero exit code is not proof of a valid firmware artifact.

### Android toolchains
Verify ABI, ELF format/interpreter, dynamic dependencies, Android/Bionic compatibility, executable permissions, app-private storage restrictions, process APIs, runtime libraries, and licensing. Desktop Linux/glibc binaries are not presumed runnable on Android. Define a harmless version/help smoke test on the intended Android ABI. Keep host-only evidence separate from device evidence.

### Multi-board support
Keep shared orchestration separate from platform recipes and protocol adapters. Resolve behavior from package indexes, recipes, board properties/FQBN, tool dependencies, compiler/linker/upload commands, and core-specific preprocessing. Test materially different platform families when changing shared abstractions. Unsupported behavior must be explicit, not a misleading default.

### USB discovery and upload
Trace enumeration, permission, interface/endpoint selection, port open/configuration, reset/bootloader entry, protocol exchange, and completion/error. Handle disconnects, denial, busy ports, timeout, cancellation, malformed replies, reset timing, and retry safety. Select protocol from board/platform configuration; do not assume all boards use STK500, avrdude, or the same chipset. Report upload success only after protocol completion is confirmed.

### Privilege and security
Root is optional and explicitly gated; standard workflows must work without it. Use app-scoped APIs and least privilege. Handle denial and partial failure safely. Never expose credentials in logs, diagnostics, fixtures, source, or reports.

## Validation and reporting

Run the narrowest relevant unit/integration/build checks, then broader checks when practical. Inspect failures and logs rather than reporting only a green summary. State exactly what passed, what was not run, and what requires a physical device or external service. Do not claim APK build, sketch compile, or firmware upload success interchangeably.

Do not create a PR unless the user explicitly asks. Fetch changed files back and verify remote contents before reporting completion.
