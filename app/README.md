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
- Image-generation screen with prompt, model, style presets, output-size selection, preview, and gallery export on Android 10+. It accepts OpenAI-compatible `/v1/images/generations` responses containing `b64_json` or an image `url`.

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

## Image generation

1. Open Pupii and enter an API key in the main screen.
2. Tap **Create image**. The key and API base URL are passed to the image screen for this session only; they are not saved in preferences.
3. Enter a prompt, optionally select a style preset, set the image model supported by your provider, and choose square/landscape/portrait output.
4. Tap **Generate image**. The app sends a JSON `POST` request to `/v1/images/generations` and displays the returned image.
5. On Android 10 or newer, tap **Save image to gallery** to save it under `Pictures/Pupii`.

The default image model is `gpt-image-1`, but the provider must support that model and the compatible Images API. For another provider, change the API base URL and model to its documented values. API requests may incur separate charges. A generated image is previewed in the app; this first implementation does not save it to the device gallery.

**Content and provider limits:** the app is a client for the configured image service, not an uncensored image model. The provider's model, moderation, account rules, and applicable law determine what it will generate. A configurable endpoint does not bypass those restrictions. Use only adult fictional subjects for adult-themed prompts; never create sexual content involving minors or non-consensual intimate imagery.

## Scope

This remains an early MVP, not a verified release. It includes chat, an optional floating bubble, and configurable API-backed image generation, but does not include voice, sign-in, a secure hosted backend, or gallery export. The API key is kept in memory and passed between activities only for the current app session; use a trusted HTTPS endpoint and do not share your key. The included prompt is a mobile-app copy of the core Pupii persona/game instructions; keep it aligned with the repository's Agent Skills when those change.
