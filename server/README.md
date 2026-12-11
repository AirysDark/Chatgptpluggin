# Pupii Server (PythonAnywhere)

A standalone Flask backend and browser-based admin panel for the native Pupii Android app in ../app/. It lives in this repository and does not modify or depend on the separate AirysDark/AI-Server project.

Open the server root URL (`/`) for the admin website. The browser admin panel remains password-protected; on a fresh database, sign in with `admin` / `admin` and immediately set a new password of at least 12 characters. This is separate from app chat, which no longer requires an app user email or password.

The panel lets you select an OpenAI-compatible provider preset (OpenAI, Ollama, LM Studio, or custom), set the model/base URL/API key, edit system instructions, and upload a plugin manifest JSON or paste plugin instructions. Imported plugin manifests are stored as metadata/instructions only; this does **not** execute the plugin's API or give the model tools. Ollama/LM Studio presets work only if that service is reachable from the server host; `127.0.0.1` on PythonAnywhere refers to PythonAnywhere, not your phone or home computer.

It implements the legacy-style session endpoints the Android client currently calls:

- GET /api/health
- POST /api/auth/login, GET /api/auth/me, POST /api/auth/logout
- POST /api/ai/select
- GET /api/chats, POST /api/chats/open
- POST /chat

The backend automatically creates and reuses a conversation named `pupii`, persists chat messages in SQLite, and forwards each request to the configured OpenAI-compatible inference API. **The model runs on the configured inference server, not inside the Android app or this Flask web process.** This project does not download or load GGUF files and does not require `llama-cpp-python`. The provider API key remains on the server. The app chat endpoint is unauthenticated, so anyone who can reach its URL can submit chat requests; use access controls and rate limiting if it should not be public.

## Important capability boundary

This is a text-chat server. It does not implement image generation or plugin tool execution. The app's separate image-provider settings remain separate. Imported plugin instructions are currently passed by the Android client as part of the user message; they do not grant the server additional tools or permissions.

## 1. Prepare PythonAnywhere

1. Create/sign in to a PythonAnywhere account and open a Bash console.
2. Clone this repository (or upload the server directory) into your home directory.
3. Create a virtual environment and install Flask:

~~~bash
cd ~/Chatgptpluggin/server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
~~~

Use the actual clone directory if you chose a different folder name. Select a Python version supported by your PythonAnywhere account when creating the web app.

## 2. Create the web app

1. Open Web in PythonAnywhere.
2. Choose Add a new web app, select Manual configuration, and select the same Python version used for the virtual environment. Do not choose the Flask quickstart; this project supplies its own application.
3. Set Virtualenv to the full path, for example: /home/YOUR_USERNAME/Chatgptpluggin/server/.venv.
4. Open the WSGI configuration file shown on the Web tab. Replace its application section with the following, editing the username and repository path:

~~~python
import os
import sys

PROJECT_DIR = "/home/YOUR_USERNAME/Chatgptpluggin/server"
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

# Keep these secrets in the private PythonAnywhere WSGI file.
# Do not paste real secrets into this public repository.
os.environ["PUPII_LOGIN_EMAIL"] = "your-login-email@example.com"
os.environ["PUPII_LOGIN_PASSWORD"] = "replace-with-a-long-random-password"
os.environ["OPENAI_API_KEY"] = "your-provider-api-key"
os.environ["OPENAI_BASE_URL"] = "https://api.openai.com/v1"
os.environ["OPENAI_MODEL"] = "gpt-4o-mini"
os.environ["OPENAI_TIMEOUT_SECONDS"] = "240"
os.environ["PUPII_DATA_DIR"] = "/home/YOUR_USERNAME/.pupii"

from app import app as application
~~~

Replace YOUR_USERNAME and the provider configuration examples as appropriate. Keep the WSGI file private. The Android app chat flow does not use the admin panel password or require an app email/password. The browser admin panel remains independently password-protected.

The SQLite database is placed outside the code directory so it survives code updates. Ensure the directory is writable by your PythonAnywhere user.

## 3. Reload and test

1. Click Reload on PythonAnywhere's Web tab.
2. Open https://YOUR_USERNAME.pythonanywhere.com/api/health in a browser. Expected JSON:

~~~json
{"ok":true,"service":"pupii-server"}
~~~

3. Open the website root URL and sign in to the admin panel. On a fresh database, the default admin credentials may be `admin` / `admin`; immediately change the password if so. In **AI module**, set the inference provider's base URL/model and API key. Save settings, then test chat. Do not put provider keys in a URL or share them in screenshots/logs.

PythonAnywhere free accounts may restrict outbound Internet access and/or the providers they can reach. If the provider call fails, check your account's current outbound-access rules and the Web tab's error log. The server returns a short provider error instead of exposing raw provider response bodies.

## 4. Configure the Android app

In Pupii > Settings:

- Chat backend: AI Server (recommended)
- AI Server URL: https://YOUR_USERNAME.pythonanywhere.com (no extra path required)
Save settings, return to chat, and send a message. The Android client checks `/api/health` and posts the message to `/chat`; it does not log in or load a local model. Use HTTPS, not plain HTTP, for a hosted deployment.

## Configuration reference

| Variable | Purpose | Default |
|---|---|---|
| PUPII_LOGIN_EMAIL | Email accepted by the app login endpoint | Required |
| PUPII_LOGIN_PASSWORD | Password accepted by the app login endpoint | Required |
| OPENAI_API_KEY | Provider secret stored server-side | Required |
| OPENAI_BASE_URL | OpenAI-compatible API base URL | https://api.openai.com/v1 |
| OPENAI_MODEL | Chat model identifier | gpt-4o-mini |
| OPENAI_TIMEOUT_SECONDS | Provider request timeout, capped at 270 seconds | 240 |
| PUPII_DATA_DIR | Persistent writable directory for SQLite | server/instance |
| PUPII_SYSTEM_PROMPT | Optional server-side persona prompt | Built-in Pupii prompt |

## Data and security

- Session tokens are random, stored in SQLite as SHA-256 hashes, and expire after 30 days.
- AI_session and AI_chat cookies are HttpOnly and SameSite=Lax; cookies are marked Secure when the request is HTTPS (including the common forwarded-protocol header).
- Provider keys and login credentials must only be configured on the host, never committed here. Website-stored provider keys are persisted in the private SQLite database; restrict access to the data directory and use HTTPS.
- Chat transcripts are stored in the SQLite database under PUPII_DATA_DIR. Protect that directory and back it up privately if you need backups.
- This initial version is designed for one private app login, not a public multi-user service. Do not share the URL as an open public chatbot without adding per-user accounts, abuse controls, request limits, and operational monitoring.
- Use only a provider/model whose terms and content policies fit your intended use.

## Troubleshooting

- Provider connection errors: verify the configured inference server URL, model name, API key, and outbound connectivity. Model loading/inference is the responsibility of the configured inference server, not this Flask app.
- HTTP 502 provider error: verify OPENAI_API_KEY, model name, base URL, provider balance/limits, and PythonAnywhere outbound access. Check the PythonAnywhere error log for details.
- Android says no Pupii chat exists: this backend creates one automatically when logging in or listing chats.
- Slow replies: the Android client read timeout is 300 seconds. PythonAnywhere and the provider may impose their own request-duration limits, so the client timeout alone cannot override host limits.

## Local test

From the server directory, install requirements and run:

~~~bash
python -m unittest discover -s tests -v
~~~

The test suite mocks the model provider; it does not make paid API calls.
