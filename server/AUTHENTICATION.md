# Authentication, limits and setup

## Required setup (environment variables)

Set these on the host (on Railway: service Variables). Never commit values.

| Variable | Purpose | Default |
|---|---|---|
| `PUPII_ADMIN_PASSWORD` | First admin sign-in. At least 12 characters. | unset: admin sign-in disabled |
| `PUPII_ADMIN_USERNAME` | First admin username | `admin` |
| `PUPII_API_KEYS` | Chat users, `name:key,name2:key2`. Keys need 32+ characters; shorter keys are ignored. | unset: no key access |
| `HF_TOKEN` / `OPENAI_API_KEY` / `PUPII_PROVIDER_API_KEY` | Provider key for Hugging Face / OpenAI / other providers | unset |
| `PUPII_CHAT_RATE_LIMIT` | Chat requests per IP per window | `20` |
| `PUPII_CHAT_RATE_WINDOW_SECONDS` | Chat window | `60` |
| `PUPII_LOGIN_MAX_ATTEMPTS` | Sign-in attempts per IP per window before lockout | `5` |
| `PUPII_LOGIN_WINDOW_SECONDS` | Attempt window | `900` |
| `PUPII_LOGIN_LOCKOUT_SECONDS` | Lockout length | `900` |
| `PUPII_CLIENT_IP_HEADER` | Header your reverse proxy sets to the client IP | `X-Real-IP` on Railway, otherwise none |

Generate a key with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

Behind a proxy other than Railway, set `PUPII_CLIENT_IP_HEADER`, or all callers share one limit. Only name a header your proxy overwrites.

## First sign-in

1. Sign in at `/admin` with `PUPII_ADMIN_USERNAME` and `PUPII_ADMIN_PASSWORD`.
2. Choose a new, different password. This is mandatory.

Until step 2 is done, `/chat`, `/api/pupii/chat`, `/api/auth/login` and the chat-management routes return 503.
There is no `admin` / `admin` account. An unclaimed one in an existing database is replaced at startup.
After step 2 the variable no longer controls the password.

## How chat clients authenticate

Both `/chat` and `/api/pupii/chat` require one of:

**API key** (scripts and apps)

```bash
curl https://YOUR_HOST/chat \
  -H "Authorization: Bearer $PUPII_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello"}'
```

`X-API-Key: <key>` also works. The same header works on `/api/chats`, `/api/chats/open` and `/api/ai/select`.

**Login session** (cookie clients): `POST /api/auth/login` with `PUPII_LOGIN_EMAIL` / `PUPII_LOGIN_PASSWORD` (12+ characters), then send the returned cookies.

| Status | Meaning |
|---|---|
| 401 | Missing or wrong credential |
| 429 | Rate limited or locked out; wait `Retry-After` seconds |
| 503 | Admin setup not finished, or login not configured |

Do not embed a key in frontend JavaScript or a distributed APK.

### Existing clients

- **`integration/ai_server_client.py`**: set `PUPII_AI_SERVER_URL` and `PUPII_API_KEY`, or call `login()`. The key is never sent to the built-in default URL.
- **Android app (`app/`)**: it sends no credential, so it receives 401 from a server running this code. It needs a change that lets each user enter their own key and stores it securely. That change is not included here.

## Conversation separation

Each API key name (or login email) has its own conversation and history. A conversation ID belonging to someone else is ignored and the caller's own conversation is used. Names are case-insensitive: an API key named after the login email shares that history. To rotate a key, list the same name twice, then remove the old one.

History saved before this change is assigned to `PUPII_LOGIN_EMAIL` if set; otherwise it stays visible only in the admin viewer. Administrators can read all conversations.

With the **AI-Server** provider, each user is mapped to a separate upstream conversation ID, but memory and history inside that upstream server are controlled by it. Use a direct provider (Hugging Face, OpenAI, custom) if users must be fully separated.
