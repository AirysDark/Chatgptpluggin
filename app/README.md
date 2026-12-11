# Pupii Android App

A standalone native Android chat companion for Pupii, located in the repository's root-level `app/` folder.

## App experience

- One conversation screen for chatting with Pupii and creating images.
- Optional draggable floating chat bubble that returns to the same conversation from other apps.
- Image generation is built into the chat composer; generated images appear inline in the conversation rather than opening a separate generator screen.
- Chat history and non-secret settings are stored locally on the device.
- API keys are held in memory only and are not persisted by the app.
- Pupii's persona and game-confirmation instructions are bundled in `app/src/main/assets/pupii_system_prompt.txt`.

## Build

Requirements: JDK 17 and Android SDK for API 35. From this directory:

```sh
gradle --no-daemon assembleDebug
```

APK output: `app/build/outputs/apk/debug/app-debug.apk`. GitHub Actions uploads a debug APK as `pupii-debug-apk` for 14 days when the build workflow succeeds. This is a debug build, not a Play Store release.

## Chat setup

Open **⚙ Settings** to choose **Online · AI Server** or **Offline · This phone only**. Online mode uses `https://ai-server.ddns.net/` and `/api/pupii/chat`. Offline mode does not call the AI Server or any remote inference API: it loads the selected GGUF model with the bundled llama.cpp-based `llmedge` runtime and generates replies on the phone. The first offline setup requires downloading a model over the internet; once downloaded, text chat works without a connection.

Available downloads are Qwen2.5 0.5B Instruct Q4_K_M (~0.5 GB), Qwen2.5 1.5B Instruct Q4_K_M (~1.1 GB), and Qwen2.5 3B Instruct Q4_K_M (~2.0 GB). Choose the smallest model if storage or memory is tight; the 1.5B option is the recommended starting point. Model files are stored in app-private storage. The app now requires Android 11 or newer because of the bundled native inference runtime.

The fixed server URL in the app must point to the host running this repository's `server/app.py`. The root URL (`/`) opens the separate browser admin panel and may ask for its admin username/password; that is not an Android chat login. If the app asks for credentials, the deployed host may be serving the wrong application or an outdated server build. A GET request to `/api/pupii/chat` should return HTTP 405 because the route accepts POST; HTTP 404 suggests a stale or different deployment.

The optional **OpenAI-compatible API** backend remains available in Settings for providers that implement `/v1/chat/completions`. Its API key is held in memory only. This is separate from a ChatGPT subscription.

**Image generation is configured separately.** This server's chat endpoint does not implement image generation or plugin tool execution, so the app's Image mode still uses the separately configured hosted Images API or Stable Diffusion WebUI/Forge backend.

## Importing plugin packages

Tap **🧩 Plugins** in the app and choose a plugin file from Android's document picker.

- **Recommended:** import a ZIP bundle containing `plugin.json` at the root and Agent Skill files such as `skills/pupii-persona/SKILL.md`. The importer reads the manifest and up to 20 skill files (2 MB maximum).
- A standalone `plugin.json` can be imported for its name and description, but it does not contain the skill instructions.
- Imported plugin instructions are saved locally and included with chat requests. With the AI Server backend, the app passes them as additional message context because the app endpoint accepts user-message context rather than a system-role message. With the OpenAI-compatible backend, they are appended to the system prompt.
- The importer treats plugin content as text instructions and never executes code from the package. Imported skills can guide the model, but they do not automatically grant tools, credentials, or access to ChatGPT's private runtime.
- **Legacy ChatGPT plugins that declare OpenAPI actions are not yet executed by this importer.** Those need a separate, permissioned API-tool runtime and compatible API specifications. Importing a manifest alone cannot make its remote actions work.

## Image generation in chat

1. Open **Settings** in Pupii's chat.
2. Choose either **Hosted OpenAI-compatible Images API** or **Self-hosted Stable Diffusion WebUI / Forge**.
3. For hosted APIs, configure the image endpoint and model; the chat API key is used for image requests and remains in memory only. The default image model is `gpt-image-1`, if supported by your provider.
4. For Stable Diffusion WebUI/Forge, enter the server URL, such as `http://192.168.1.100:7860`, with the IP replaced by the computer running the model. Enable its API and ensure the phone can reach it over a trusted local network. This backend calls `/sdapi/v1/txt2img` and expects the standard base64 `images` response. It does not require a provider API key.
5. Tap **Image** beside the message composer, type a prompt, and tap **Send**. Pupii displays the generated image in the conversation. Use the image's **Save image to gallery** button to save it under `Pictures/Pupii` on Android 10 or newer. Tap **Chat** to return to normal messaging.

## Adult / NSFW image support

Pupii treats requests such as "make her naked", "without clothes", "topless", or "nude" as deliberate image instructions for clearly adult fictional subjects; it should not silently substitute lingerie or clothing. Whether the image actually renders with nudity depends on the selected model and provider. Hosted services may reject these prompts and the app cannot override their restrictions. For lawful adult fictional nude art, a compatible self-hosted model may be needed. Never generate sexual content involving minors or ambiguous-age subjects, or non-consensual intimate imagery. Keep self-hosted WebUI endpoints on a trusted private network; do not expose an unauthenticated API directly to the public internet.

## Privacy and limitations

- Chat history and endpoint/model preferences are stored in app-private preferences. **Clear** removes saved chat history.
- Chat server credentials are not required by the AI Server chat flow. API keys for the optional OpenAI-compatible backend are held in memory only and must be entered again after restarting the app.
- The floating overlay is optional and starts only after the user grants Android's overlay permission.
- Generated images are shown inline for the current session; the saved conversation retains text descriptions, not the image binary.
- The app is an early MVP. The debug APK is not a production-signed release.
