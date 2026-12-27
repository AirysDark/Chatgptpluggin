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

The app stores its SQLite database and rotating error log under this directory. Without a mounted volume, data written to the container filesystem may be lost on redeploy/restart.

## 3. Generate a public domain and verify

In the service's **Networking** settings, generate a Railway domain. Once deployment is healthy, open:

- `https://YOUR-RAILWAY-DOMAIN/api/health` — expected JSON: `{"ok":true,"service":"pupii-server"}`
- `https://YOUR-RAILWAY-DOMAIN/` — administrator sign-in page
- `https://YOUR-RAILWAY-DOMAIN/docs` — Local Llama Studio dashboard

The `/docs` dashboard must be opened on the Railway domain, not the GitHub Pages copy. Its API calls use same-origin paths and its administrator session cookie is intentionally same-site. The GitHub Pages copy cannot call these private Flask routes as if they were hosted on Pages.

## 4. Secure the first login

The first administrator login is:

- Username: `admin`
- Temporary password: `admin`

Immediately choose a unique password of at least 12 characters. Do not leave the temporary password in place. The admin panel and `/docs` require this administrator session.

## 5. Configure chat inference

The Flask service is a web/API host; Railway does not automatically provide an AI model. After signing in, configure an inference provider in the admin panel (for example, a hosted OpenAI-compatible endpoint or Hugging Face Inference API), then test `POST /chat`.

Keep provider API keys in the admin panel or Railway service variables, never in Git. The current chat endpoint is not authenticated for end users; anyone who knows the public URL can submit chat requests. Before sharing it widely, add user authentication and rate limiting or put it behind an appropriate access-control layer.

## Local GGUF warning

Do not install `llama-cpp-python` or upload a large GGUF file as part of the initial Railway deployment. The local runtime is optional and model inference needs substantial RAM, CPU, disk, and a compatible native build. Railway's available resources depend on the selected plan. Start with a hosted inference provider; evaluate local GGUF hosting separately after checking the service's actual memory and volume limits.

## Troubleshooting

- **Build cannot find Python dependencies:** confirm the service Root Directory is the repository root and that root `requirements.txt` is present.
- **Health check fails:** inspect Railway deployment logs; confirm Gunicorn starts and `/api/health` returns HTTP 200.
- **Database resets:** verify a Railway Volume is mounted at `/data` and `PUPII_DATA_DIR=/data` is set.
- **Dashboard shows 404:** open `/docs` on the Railway domain, not `pupii69.github.io`.
