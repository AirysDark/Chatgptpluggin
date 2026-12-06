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
- Image-generation screen with prompt presets, output-size selection, preview, and gallery export on Android 10+. Supports OpenAI-compatible `/v1/images/generations` APIs and self-hosted Stable Diffusion WebUI/Forge `txt2img` APIs.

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

1. Open Pupii and tap **Create image**.
2. Choose a backend. **OpenAI-compatible Images API** uses a provider API key and model. **Stable Diffusion WebUI / Forge** connects to a self-hosted WebUI/Forge API and does not require the model field or API key in this app.
3. Enter a prompt, optionally choose a style preset, and select square, landscape, or portrait output.
4. Tap **Generate image**. The selected backend receives a `POST` request and the returned image appears in the preview.
5. On Android 10 or newer, tap **Save image to gallery** to save it under `Pictures/Pupii`.

The hosted API default is `gpt-image-1`; your provider must support that model and the compatible Images API. For Stable Diffusion WebUI/Forge, enter the server base URL, for example `http://192.168.1.100:7860`, with the IP replaced by the computer running the WebUI. Enable its API support and ensure the phone can reach it over the local network. The app calls `/sdapi/v1/txt2img` and expects the standard `images` base64 response. Keep a self-hosted WebUI on a trusted private network and do not expose its unauthenticated API directly to the public internet. Hosted API requests may incur separate charges.

**Content and provider limits:** the app is a client for the configured image service, not an uncensored image model. The provider's model, moderation, account rules, and applicable law determine what it will generate. A configurable endpoint does not bypass those restrictions. Use only adult fictional subjects for adult-themed prompts; never create sexual content involving minors or non-consensual intimate imagery.

## Scope

This remains an early MVP, not a verified release. It includes chat, an optional floating bubble, and configurable API-backed image generation, but does not include voice, sign-in, a secure hosted backend, or gallery export. The API key is kept in memory and passed between activities only for the current app session; use a trusted HTTPS endpoint and do not share your key. The included prompt is a mobile-app copy of the core Pupii persona/game instructions; keep it aligned with the repository's Agent Skills when those change.
