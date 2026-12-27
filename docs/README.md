# Pupii Solís website and Local Llama Studio

This folder contains two separate browser experiences:

- `index.html` is the public GitHub Pages website. Its **Live chat server** and **Open live chat server** links open the existing Railway server admin page at the server root (`/`).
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

## Live chat server

The public website links directly to the existing Railway server admin page. That page is the live chat server's administration/sign-in entry point. The public website does not replace or duplicate the existing server admin interface. Keep administrator credentials on the server and never embed them in the public GitHub Pages site.
