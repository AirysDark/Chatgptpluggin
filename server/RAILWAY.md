# Deploy Pupii Flask server to Railway

This deploys the existing Flask chat server and admin dashboard. It does not deploy a local GGUF model or the Android app.

## 1. Create the Railway service

1. Push this repository branch to GitHub and create a Railway project.
2. Choose **Deploy from GitHub repo** and select `pupii69/Pupii-Sol-s`.
3. Keep the service **Root Directory** set to the repository root (do not set it to `/server`). The root `requirements.txt` installs the server dependencies and `railway.json` supplies the start command.
4. Deploy. Railway uses Gunicorn and binds to its injected `PORT` value.

## 2. Add persistent storage

Add a Railway Volume to the service and mount it at:

```text
/data
```

Add this service variable:

```text
PUPII_DATA_DIR=/data
```

The app stores its SQLite database (chats and settings), rotating error log and GGUF models (`/data/module`) under this directory. Without a mounted volume, data written to the container filesystem may be lost on redeploy/restart.

## 3. Verify (after section 4)

After generating a domain in the service's **Networking** settings, open:

- `https://YOUR-RAILWAY-DOMAIN/api/health` — expected JSON: `{"ok":true,"service":"pupii-server"}`
- `https://YOUR-RAILWAY-DOMAIN/` — public homepage
- `https://YOUR-RAILWAY-DOMAIN/chat-ui` — Live Chat
- `https://YOUR-RAILWAY-DOMAIN/admin` — administrator sign-in and dashboard
- `https://YOUR-RAILWAY-DOMAIN/docs` — Local Llama Studio dashboard (after admin sign-in)

The `/docs` dashboard must be opened on the Railway domain, not the GitHub Pages copy. Its API calls use same-origin paths and its administrator session cookie is intentionally same-site. The GitHub Pages copy cannot call these private Flask routes as if they were hosted on Pages.

## 4. Secure access before generating a domain

Set these service variables first:

- `PUPII_ADMIN_PASSWORD`: at least 12 characters. Used once, then you must change it.
- `PUPII_API_KEYS`: for example `alice:<random key>` (32+ characters).
- `PUPII_LOGIN_EMAIL` and `PUPII_LOGIN_PASSWORD` (12+ characters): the account that signs in at `/chat-ui`.
- `HF_TOKEN`, `OPENAI_API_KEY` or `PUPII_PROVIDER_API_KEY`: for your provider. On Railway, provider keys are read only from variables.

Then generate the domain, sign in at `/admin`, and change the password. Chat stays closed until you do.

## Chat sign-in

`/chat-ui` signs in one account, read from the service's own environment:

| Variable | Value |
|---|---|
| `PUPII_LOGIN_EMAIL` | The email you sign in with |
| `PUPII_LOGIN_PASSWORD` | At least 12 characters, with at least 5 different ones; not a common password or the email itself |

Add both in Railway under **pupii-server → Variables**, then deploy the staged change. Saving them only as agent or preview variables does not give them to the service. Never commit the values.

Railway passes service variables to the running app as environment variables, so `railway.json` needs no entry for them.

After deploying:

1. Confirm the new deployment succeeded. If its build fails, the previous deployment keeps running with the previous values.
2. In that deployment's logs, find the line starting `Chat sign-in check:`. It says `accepted`, `not configured` or `disabled`, and never prints either value. A missing or weak value does not stop the server from starting.
3. Sign in at `/chat-ui`.

| `POST /api/auth/login` returns | What to do |
|---|---|
| 503 "Server login is not configured" | A variable is missing on the service, or the change is not deployed |
| 503 "Server login is disabled" | Choose a stronger `PUPII_LOGIN_PASSWORD` |
| 503 "Server setup is incomplete" | Sign in at `/admin` and change the setup password |
| 401 | The email or password does not match the variables |
| 429 | Too many attempts; wait for the time in `Retry-After` |

## 5. Configure chat inference

Choose a provider and model in the admin panel, then test `POST /chat` with an API key. The default provider is **AI-Server** (`https://ai-server.ddns.net`), so choose another one if messages should not go there. See [AUTHENTICATION.md](AUTHENTICATION.md) for client authentication, limits and lockouts.

## Local GGUF warning

Do not install `llama-cpp-python` or upload a large GGUF file as part of the initial Railway deployment. The local runtime is optional and model inference needs substantial RAM, CPU, disk, and a compatible native build. Railway's available resources depend on the selected plan. Start with a hosted inference provider; evaluate local GGUF hosting separately after checking the service's actual memory and volume limits.

## Troubleshooting

- **Build cannot find Python dependencies:** confirm the service Root Directory is the repository root and that root `requirements.txt` is present.
- **Health check fails:** inspect Railway deployment logs; confirm Gunicorn starts and `/api/health` returns HTTP 200.
- **Database resets:** verify a Railway Volume is mounted at `/data` and `PUPII_DATA_DIR=/data` is set.
- **Dashboard shows 404:** open `/docs` on the Railway domain, not `pupii69.github.io`.
