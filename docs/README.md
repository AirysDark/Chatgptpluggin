# Pupii Solís website and Local Llama Studio

This folder contains two separate browser experiences:

- `index.html` is the public GitHub Pages website. Its **Chat with Pupii** link opens the authenticated browser chat at `/chat-ui` on the Railway server.
- `studio.html` is the private Local Llama Studio dashboard served by Flask at `/docs`. It requires the existing administrator session.

## Local Llama Studio

The private dashboard can:

- Show whether llama-cpp-python is installed in the Flask app's Python environment.
- List .gguf files already placed in server/module/.
- Save a selected model as the active local provider.
- Load the selected model into the current Flask worker and run a warm-up inference.
- Unload the in-worker model instance.
- Save plugin instructions that the existing chat route adds to the system prompt.

The dashboard does not compile arbitrary source code, launch shell commands from a browser, or create a separate llama-server daemon. The Start button performs a model load and a real warm-up inference through the existing local inference path.

Model memory is per worker. A worker restart unloads its model; the first subsequent local chat request loads it again. On memory-constrained hosting, keep worker counts low.

## Security

`/docs` and every `/docs/api/*` route require the existing administrator session. Mutating API calls also reject cross-origin requests. Use HTTPS and keep administrative controls private.

## Browser chat

The public website links to the same-origin `/chat-ui` page on the live chat server. Users sign in there with their configured chat credentials. The browser uses the server's HttpOnly session cookie and same-origin API requests; no API key is embedded in the public GitHub Pages site.
