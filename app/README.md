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

The default chat backend is the Pupii AI Server at `https://ai-server.ddns.net/`; the app selects this backend automatically on a fresh install. The client checks `/api/health`, then sends messages to `/api/pupii/chat` and reuses the returned conversation ID. This dedicated endpoint does not require an app email, password, or login cookie. **The app does not download, install, or run Llama or any GGUF model.** Model inference happens on the configured server; provider/model configuration and any provider API key stay server-side. Existing-photo paths returned by the server can be shown inline with a direct-link fallback. The server's private PythonAnywhere WSGI configuration must set `PUPII_APP_USER_ID` and `PUPII_APP_AI_ID` to the intended existing account and Pupii AI profile IDs; see the [AI Server deployment instructions](https://github.com/AirysDark/AI-Server#native-pupii-android-app-no-login).

The optional **OpenAI-compatible API** backend remains available in Settings for providers that implement `/v1/chat/completions`. Its API key is also held in memory only. This is separate from a ChatGPT subscription.

**Image generation is configured separately.** The AI Server's dedicated image-generation/editing endpoint has not been verified, so the app's Image mode still uses the separately configured hosted Images API or Stable Diffusion WebUI/Forge backend. Asking the AI Server chat to send an existing photo can work through its normal `/chat` response when automatic images and photo assets are configured on the server.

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
