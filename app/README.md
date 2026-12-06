# Pupii Android App

A standalone Android Studio project for a floating Pupii chat assistant. This project lives in the repository's root-level `app/` folder and is independent of the plugin manifests and Agent Skills directories.

## Current MVP

- Native Android chat screen.
- Optional draggable floating chat bubble. Android will ask you to grant “Display over other apps” permission.
- Pupii persona and game-confirmation instructions bundled in `app/src/main/assets/pupii_system_prompt.txt`.
- OpenAI-compatible Chat Completions endpoint, model, and API key fields.
- Endpoint and model preferences plus chat history stored locally.
- API key is not persisted by the app; enter it again when you reopen the app.
- GitHub Actions workflow builds a debug APK on pushes affecting this folder or via manual dispatch.

## Build

Requirements: JDK 17 and Android SDK for API 35. From this directory:

```sh
gradle --no-daemon assembleDebug
```

APK output: `app/build/outputs/apk/debug/app-debug.apk`.

The GitHub Actions artifact is named `pupii-debug-apk`. It is a debug build, not a Play Store release.

## API configuration

The default base URL is `https://api.openai.com`; the client appends `/v1/chat/completions`. Enter a model supported by your endpoint and an API key issued by that provider. Compatible providers may use a different base URL. Local HTTP endpoints are permitted for development, but do not send credentials over an untrusted network.

API usage is billed by the API provider and is separate from a ChatGPT subscription. For a production release, use a small authenticated backend/proxy instead of asking users to put long-lived provider keys into a mobile client. This MVP keeps the key only in the in-memory input field and does not save it to preferences.

## Permissions and privacy

- Internet access is used only when sending messages to the configured endpoint.
- Chat history and endpoint/model preferences are stored in app-private preferences on this device. Use **Clear history** to remove saved chat history.
- Floating overlay is optional and only starts after the user grants Android overlay permission.
- The build is unsigned except for Android's standard debug signing; do not distribute it as a production release.

## Scope

This is an initial buildable scaffold, not a verified release. It does not yet include voice, sign-in, image generation, or a secure hosted backend. The included prompt is a mobile-app copy of the core Pupii persona/game instructions; keep it aligned with the repository's Agent Skills when those change.
