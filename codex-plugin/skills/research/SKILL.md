---
name: research
description: Researches Android Arduino IDE architecture, native toolchains, USB serial access, and compile/upload pipelines for AP-IDE. Use only for research explicitly related to AirysDark/AP-IDE; verify all claims against current sources.
---

# AP-IDE Architecture Research

## Scope

This is a specialist research reference for AirysDark/AP-IDE, not a default target for unrelated questions or repositories. Activate only when the user asks about AP-IDE architecture, Android Arduino compilation, toolchains, or upload design in that project.

Treat the notes below as investigation leads, not proof of current behavior. Verify Android version/SDK, upstream source and release, board/core versions, licensing, and AP-IDE implementation before relying on a claim. Clearly separate source-derived facts, web research, hypotheses, and recommendations.

## Android runtime realities

### Executable constraints
- Do not assume a compiler unpacked into app-writable data or shared storage can execute on modern Android.
- Candidate approaches include compatible native executables/libraries packaged under the APK native-library area (for example, `jniLibs/arm64-v8a/`) or JNI integration.
- Validate Android version, target SDK, linker behavior, executable permissions, packaging, ABI, and dynamic dependencies. A `.so` suffix does not prove an executable is compatible.

### Bionic versus glibc
- Desktop Linux Arduino toolchains may depend on glibc and a Linux dynamic loader and generally cannot run directly under Android's Bionic runtime.
- Prefer Android/Bionic-compatible builds or carefully evaluated Android-native packages. Verify ABI, interpreter, shared libraries, relocatability, runtime environment, license, and redistribution terms.
- Do not assume `LD_LIBRARY_PATH` fixes an ABI or libc mismatch.

### USB OTG serial
- Ordinary unrooted Android apps should normally use Android USB Host APIs rather than assume access to Linux serial nodes such as `/dev/ttyUSB0`.
- Investigate `UsbDeviceConnection` and a maintained serial-driver layer, including permission requests and device lifecycle.
- DTR/RTS may reset a board into its bootloader, depending on board and adapter circuitry; verify exact hardware behavior.

### Upload architecture
- Native `avrdude` commonly expects POSIX serial access, which may not map directly to an Android USB Host connection.
- A direct Android serial abstraction and protocol implementation may be simpler for supported boards, while native uploader support can remain where execution and transport are proven.
- Protocol, baud, reset, framing, memory layout, and bootloader behavior must be board/platform-specific. Do not generalize one AVR protocol to every board.

## Upstream references to investigate

These are starting points, not endorsements to copy code without checking license, maintenance, compatibility, and pinned version:
- Android USB serial: https://github.com/mik3y/usb-serial-for-android
- Arduino CLI: https://github.com/arduino/arduino-cli
- Arduino platform specifications: https://docs.arduino.cc/arduino-cli/platform-specification/
- Android NDK: https://developer.android.com/ndk
- Android USB Host guide: https://developer.android.com/develop/connectivity/usb/host

For every dependency, record exact version/commit, license, maintenance status, supported ABI/platform, and the reason it fits.

## Compile and upload evidence

Trace the real pipeline and identify executed stages:
`sketch → preprocessing → board/platform resolution → dependencies/tool resolution → recipe expansion → process launch → diagnostics → object/link outputs → validated firmware`.

Distinguish:
- a command plan from a launched process;
- a successful process exit from a valid firmware artifact;
- a connected USB device from an opened serial port;
- an upload plan from a completed protocol exchange.

For compatible STK500v1 bootloaders, investigate sync, reset timing, address semantics, page size, checksums, response framing, timeouts, and retry safety against the exact bootloader implementation. Example byte sequences or AVR commands found in references are not universal protocol specifications; do not copy fixed page sizes or command sequences into generic upload code.

## Research workflow

1. Identify the exact AP-IDE component and current behavior from source and tests.
2. Read upstream docs/source at a pinned version or commit.
3. Verify licensing, maintenance, Android constraints, and dependencies.
4. Separate APK build success from sketch compilation and physical-device upload.
5. Design around platform metadata and recipes, not board-name conditionals.
6. Add tests for parsing, command construction, preprocessing, failures, and protocol framing.
7. Record sources, versions, tested configurations, unresolved assumptions, and evidence.
