# Pupii Server (PythonAnywhere)

A standalone Flask backend and browser-based admin panel for the native Pupii Android app in ../app/. It lives in this repository and does not modify or depend on the separate AirysDark/AI-Server project.

Open the server root URL (`/`) for the browser admin panel. The admin panel is password-protected; on a fresh database, its initial credentials are `admin` / `admin`, and it requires you to set a new password immediately. **This is only the server configuration panel login. The Android chat flow does not require an account, password, or login cookie.**

The panel lets you select **AI-Server**, **Hugging Face Inference API**, or another remote provider preset (OpenAI, Ollama, LM Studio, or custom), edit system instructions, and upload a plugin manifest JSON or paste plugin instructions. Local scans `server/module/` and lists model files in the selector; `.gguf` files can run through the optional `llama-cpp-python` runtime without a provider API key. Imported plugin manifests are stored as metadata/instructions only; this does **not** execute the plugin's API or give the model tools. Ollama/LM Studio presets work only if that service is reachable from the server host; `127.0.0.1` on PythonAnywhere refers to PythonAnywhere, not your phone or home computer.

## API routes

- `GET /` — browser admin panel (login required for settings)
- `GET /api/health` — public health check
- `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/logout` — legacy session API
- `POST /api/ai/select`, `GET /api/chats`, `POST /api/chats/open` — legacy chat-management API
- `POST /chat` — chat API used by the current Android client
- `POST /api/pupii/chat` — alias for the Android chat API

Both chat routes accept JSON containing `message` and an optional `conversation_id`. They do not require app login. Opening a POST-only route in a browser sends GET and should return HTTP 405 if the route is present; HTTP 404 indicates that the deployed application does not expose that path.

The backend automatically creates and reuses a conversation named `pupii` and persists chat messages in SQLite. With **AI-Server** selected, requests are forwarded to the existing AI-Server and its saved model settings determine inference. With **Hugging Face Inference API** selected, requests use `https://router.huggingface.co/v1/chat/completions`; enter a Hugging Face access token with Inference Providers permission in the API key field (or set `HF_TOKEN` in the environment) and select an available model such as `Qwen/Qwen2.5-0.5B-Instruct`. Availability depends on Hugging Face's current Inference Providers catalog and your account. Other remote providers use their configured OpenAI-compatible API. Model files are not committed to GitHub; place them in the server's `module/` directory on the deployed host. Local inference needs enough RAM/CPU and the optional runtime installed. If generation fails, the API returns a bounded exception summary while the complete traceback is written to the private PythonAnywhere error log. The provider API key remains on the server. The chat endpoint is unauthenticated, so anyone who can reach its URL can submit chat requests; use access controls and rate limiting if it should not be public.

## Important capability boundary

This is a text-chat server. It does not implement image generation or plugin tool execution. The app's separate image-provider settings remain separate. Imported plugin instructions are passed as context; they do not grant the server additional tools or permissions.

## 1. Prepare PythonAnywhere

1. Create/sign in to a PythonAnywhere account and open a Bash console.
2. Clone this repository (or upload the server directory) into your home directory.
3. Create a virtual environment and install Flask:

```bash
cd ~/Chatgptpluggin/server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Only if you intend to run a local GGUF model:
pip install -r requirements-local.txt
```

Use the actual clone directory if you chose a different folder name. Select a Python version supported by your PythonAnywhere account when creating the web app.

## 2. Configure the web app

1. Open **Web** in PythonAnywhere.
2. Choose **Manual configuration** and select the same Python version used for the virtual environment.
3. Set Virtualenv to the full path, for example `/home/YOUR_USERNAME/Chatgptpluggin/server/.venv`.
4. In the WSGI configuration file, make sure the project directory points to this repository's `server` directory:

```python
import os
import sys

PROJECT_DIR = "/home/YOUR_USERNAME/Chatgptpluggin/server"
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

# Remote provider variables are optional when Local is selected.
# os.environ["OPENAI_API_KEY"] = "your-provider-api-key"
# os.environ["OPENAI_BASE_URL"] = "https://api.openai.com/v1"
# os.environ["OPENAI_MODEL"] = "gpt-4o-mini"
os.environ["OPENAI_TIMEOUT_SECONDS"] = "240"
os.environ["PUPII_DATA_DIR"] = "/home/YOUR_USERNAME/.pupii"

from app import app as application
```

Replace the username and provider configuration examples as appropriate. Keep this WSGI file private. **Do not use the `PUPII_APP_USER_ID` or `PUPII_APP_AI_ID` settings from the separate `AirysDark/AI-Server` project for this standalone server**; this app uses its own SQLite storage and provider settings.

The SQLite database is placed outside the code directory so it survives code updates. Ensure the directory is writable by your PythonAnywhere user. If the WSGI file was changed, click **Reload** on the Web tab after updating the code.

## 3. Test the deployment

1. Open `https://YOUR_HOST/api/health`. Expected JSON:

```json
{"ok":true,"service":"pupii-server"}
```

2. Open `https://YOUR_HOST/api/pupii/chat` in a browser. Because this is a POST-only endpoint, HTTP 405 is expected and confirms the route is registered. HTTP 404 means the deployed app does not have the route or the request is reaching another app.
3. Open the root URL to access the admin panel. On a fresh database, sign in with `admin` / `admin`, then immediately set a unique password of at least 12 characters.
4. In **AI module**, choose **Local** to scan `server/module/` and select a model file. Local inference currently requires a `.gguf` file and `llama-cpp-python` installed from `requirements-local.txt`. Or choose a remote provider and configure its base URL, model and API key.
5. In Pupii > Settings, select **AI Server** and set its URL to the same host, without an extra path. Send a chat message; no app login should be requested.

PythonAnywhere accounts may restrict outbound Internet access and/or the providers they can reach. If the provider call fails, check the Web tab's error log and the account's current outbound-access rules. The server returns a short provider error rather than exposing raw provider response bodies.

## Configuration reference

| Variable | Purpose | Default |
|---|---|---|
| `OPENAI_API_KEY` | Remote provider secret stored server-side | Required only for remote providers |
| `OPENAI_BASE_URL` | OpenAI-compatible API base URL | `https://api.openai.com/v1` |
| `OPENAI_MODEL` | Chat model identifier | `gpt-4o-mini` |
| `OPENAI_TIMEOUT_SECONDS` | Provider request timeout, capped at 270 seconds | `240` |
| `PUPII_AI_SERVER_URL` | Existing AI-Server base URL | `https://ai-server.ddns.net` |
| `PUPII_AI_SERVER_TIMEOUT_SECONDS` | Timeout for requests forwarded to AI-Server, capped at 270 seconds | `240` |
| `PUPII_DATA_DIR` | Persistent writable directory for SQLite | `server/instance` |
| `PUPII_LOCAL_BATCH` | Prompt evaluation batch size | `256` |
| `PUPII_LOCAL_TEMPERATURE` | Local generation temperature | `0.75` |
| `PUPII_LOCAL_PROMPT_CHARS` | Maximum system-prompt characters before context fitting | `1800` |
| `PUPII_LOCAL_CHAT_FORMAT` | Optional llama-cpp chat format override when a model's GGUF metadata lacks a compatible template | unset |

## Data and security

- Session tokens for the legacy session API are random, stored in SQLite as SHA-256 hashes, and expire after 30 days.
- Admin session cookies are HttpOnly and SameSite=Strict; session cookies are marked Secure when the request is HTTPS (including the common forwarded-protocol header).
- Provider keys and admin credentials must only be configured on the host, never committed here. Website-stored provider keys are persisted in the private SQLite database; restrict access to the data directory and use HTTPS.
- Chat transcripts and admin settings are stored in SQLite under `PUPII_DATA_DIR`. Protect that directory and back it up privately if you need backups.
- This initial version is designed for a private deployment, not a public multi-user service. Do not share the URL as an open public chatbot without adding per-user accounts, abuse controls, request limits, and operational monitoring.

## Troubleshooting

- **HTTP 404 on `/api/pupii/chat`:** check that PythonAnywhere is importing `app.py` from this repository's `server` directory, update the deployed files from the current branch, and reload the web app. A browser GET to this POST-only route should return 405, not 404.
- **App asks for an account/password:** the root URL is the protected browser admin panel. The Android chat API does not need that login. In the app, choose **AI Server** and make sure its URL points to this Flask server rather than a different backend.
- **HTTP 502 provider error:** if Local is selected, verify the selected `.gguf` exists in `server/module/`, install `requirements-local.txt`, and ensure the host has enough RAM/CPU. If using a remote provider, verify the API key, model, base URL and outbound connectivity.
- **Slow replies:** the Android client read timeout is 300 seconds. PythonAnywhere and the provider may impose their own request-duration limits.

## Local tests

From the server directory, install requirements and run:

```bash
python -m unittest discover -s tests -v
```

The tests mock the model provider and do not make paid API calls.


## Local GGUF performance tuning

The local runtime caches the loaded GGUF model in each Python worker process. Requests within that process reuse the instance. Local inference is serialized within a worker because overlapping calls on one llama.cpp instance can be unsafe and can increase CPU contention. PythonAnywhere may run more than one worker/process; each process can still load its own model copy, so keep the web app's worker count conservative enough for the account's RAM limit.

Useful optional environment variables (set in the WSGI configuration before importing `app`):

| Variable | Default | Guidance |
|---|---:|---|
| `PUPII_LOCAL_CONTEXT_TOKENS` | `2048` | Larger contexts consume more memory and increase prompt evaluation cost. Keep it only as large as the model and conversation need. |
| `PUPII_LOCAL_THREADS` | `4` | Benchmark `1`, `2`, and `4` on the actual account. More threads are not automatically faster under CPU quotas. |
| `PUPII_LOCAL_THREADS_BATCH` | same as threads | Usually keep equal to or below the inference thread count on a CPU-limited host. |
| `PUPII_LOCAL_BATCH` | `256` | If RAM pressure or load spikes occur, compare `128` with `256`; larger batches are not always faster for short prompts. |
| `PUPII_LOCAL_MAX_TOKENS` | `64` | Higher limits allow longer replies but increase worst-case CPU time. Choose based on the reply length you actually need. |
| `PUPII_LOCAL_PROMPT_CHARS` | `1800` | Limits the local system prompt before token fitting. Avoid reducing it without checking that important instructions remain. |
| `PUPII_LOCAL_TEMPERATURE` | `0.75` | Sampling setting; changing it is a behaviour change, not a general speed optimisation. |

### Benchmarking

After selecting **Local** and a GGUF model in the admin panel, run this from the deployed server directory in a PythonAnywhere Bash console:

```bash
cd ~/Chatgptpluggin/server
source .venv/bin/activate
python benchmark_local.py
```

The benchmark reports cold-request time, warm-request mean/median/min/max, and process peak RSS. The application log separately records model-load duration, time to first generated text, total generation time, output token count and approximate output tokens/second. A cold request includes both model loading and generation, so use the log's model-load entry to distinguish them. Run at least three times after a web-app reload and compare results with identical model/settings.

This script measures sequential requests in one process; it does not represent every PythonAnywhere worker or prove multi-user capacity. To measure CPU percentage and true concurrent load, use the account's own process/CPU monitoring and run a controlled test during a quiet period. Do not launch concurrent benchmark requests against a single CPU-bound model on a quota-limited account.

### Hosting limitations

- A PythonAnywhere web worker can keep its model cached, but process restarts/reloads clear that cache. Separate worker processes normally have separate model instances.
- A single model instance is not shared across processes by this implementation. Multiple workers can multiply RAM use; one worker with serialized local inference is the safer starting point when memory is constrained.
- Local llama.cpp inference is CPU-bound on a CPU-only host. Streaming is currently consumed internally and the Android endpoint returns one completed JSON reply; changing to end-to-end streaming would require coordinated API/client changes and is not part of this optimisation.
- GGUF quantisation is selected when you choose/download the model file. This server does not convert models, and quantising a model requires an appropriate source model and a separate conversion workflow. No model has been replaced.
- Benchmark results depend on the actual GGUF, its quantisation, PythonAnywhere's current CPU/RAM quota, and other account activity. Do not infer speed from thread count alone.

## Railway deployment

For Railway deployment, keep the service root directory at the repository root and follow [`RAILWAY.md`](RAILWAY.md). The repository root `requirements.txt` installs this server's dependencies, and `railway.json` configures Gunicorn and the `/api/health` health check. Mount a persistent Railway Volume at `/data` and set `PUPII_DATA_DIR=/data` so SQLite data survives redeploys.
