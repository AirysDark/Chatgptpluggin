# Pupii Local Llama Studio

This folder contains the private-administrator dashboard served by the Flask application at **/docs**.

## What it does

- Shows whether llama-cpp-python is installed in the Flask app's Python environment.
- Lists .gguf files already placed in server/module/.
- Saves a selected model as the active local provider.
- Loads the selected model into the current Flask worker and runs a short warm-up inference.
- Unloads the in-worker model instance.
- Saves plugin instructions that the existing chat route adds to the system prompt.

## Install and run

From the same virtual environment used by the Flask app:

    cd server
    python -m pip install -r requirements-local.txt

Copy a compatible .gguf model into server/module/, sign in to the Pupii administrator panel, and open /docs.

## Runtime architecture

This project currently uses the **llama-cpp-python** binding and keeps the GGUF model in the Flask worker process. The dashboard does not compile arbitrary source code, launch shell commands from a browser, or create a separate llama-server daemon. The Start button performs a model load and a real warm-up inference through the existing local inference path.

Model memory is per worker. A worker restart unloads its model; the first subsequent local chat request loads it again. On memory-constrained hosting, keep worker counts low.

## Plugin capability boundary

The dashboard saves plugin/skill instructions as prompt context. The model can follow those instructions when responding, but an imported manifest or instruction file does **not** grant callable tools and does not execute third-party APIs. Real API actions require a separately implemented and authenticated tool adapter.

## Security

/docs and every /docs/api/* route require the existing administrator session. Mutating API calls also reject cross-origin requests. Use HTTPS and keep the server private; do not expose administrative controls to the public Internet.
