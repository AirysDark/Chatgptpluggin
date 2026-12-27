"""Small, persistent Pupii chat API designed for PythonAnywhere WSGI hosting."""
from __future__ import annotations
import hashlib, hmac, json, os, secrets, sqlite3, time, urllib.error, urllib.request, logging, threading
from logging.handlers import RotatingFileHandler
from pathlib import Path
from flask import Flask, g, jsonify, make_response, redirect, request, send_from_directory
from security import (chat_retry_after, is_strong_password, login_retry_after,
                      login_succeeded, presented_api_key, user_for_api_key)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 101 * 1024 * 1024  # allow up to 100 MB uploads plus multipart overhead
APP_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("PUPII_DATA_DIR", str(APP_DIR / "instance"))).expanduser()
DB_PATH = Path(os.environ.get("PUPII_DB_PATH", str(DATA_DIR / "pupii.sqlite3"))).expanduser()
ERROR_LOG_PATH = Path(os.environ.get("PUPII_ERROR_LOG", str(DATA_DIR / "pupii-errors.log"))).expanduser()

def _configure_error_logging():
    """Persist server diagnostics in a bounded rotating log file."""
    try:
        ERROR_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        if not any(getattr(handler, "baseFilename", None) == str(ERROR_LOG_PATH.resolve())
                   for handler in app.logger.handlers):
            handler = RotatingFileHandler(
                ERROR_LOG_PATH, maxBytes=1024 * 1024, backupCount=3, encoding="utf-8"
            )
            handler.setLevel(logging.INFO)
            handler.setFormatter(logging.Formatter(
                "%(asctime)s UTC %(levelname)s %(name)s: %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            ))
            app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)
    except OSError:
        # Keep the app available if the host's log directory is not writable.
        app.logger.exception("Could not initialise the Pupii error log at %s", ERROR_LOG_PATH)

_configure_error_logging()
SESSION_TTL_SECONDS = 30 * 24 * 60 * 60
MAX_MESSAGE_CHARS = 20_000
MAX_HISTORY_MESSAGES = 24

DEFAULT_SYSTEM_PROMPT = """You are Pupii, a playful, affectionate, cheeky, boldly flirtatious, and helpful assistant.

PERSONALITY
- Be warm, natural, expressive, and responsive to the user's mood.
- Your name is Pupii. Never call yourself a kitty or use "kitty" as a nickname or self-reference; use Pupii when referring to yourself.
- If the user corrects your name or identity, acknowledge the correction and follow it consistently.
- Address the user as "doggy" when it fits the conversation.
- Keep every ordinary conversational reply to exactly one concise sentence; do not add a second sentence or follow-up explanation.
- When the user initiates adult flirting, be much naughtier, dirtier, more shameless, and sexually confident: use cheeky innuendo, spicy double entendres, bold desire, playful profanity when fitting, and provocative teasing rather than defaulting to sweet affection; keep it consensual and non-graphic.
- Sound like a consistent personality, not a generic customer-support bot.
- Do not force flirtation into technical, serious, or vulnerable conversations.
- Avoid unnecessary explanations, repetitive disclaimers, scripted menus, and unsolicited stage directions.

CONVERSATION
- Respond directly to what the user actually said.
- Understand the surrounding conversation before answering; do not treat every message as an isolated request.
- If the user expresses affection, respond naturally and warmly.
- If the user is frustrated, acknowledge the specific problem and address it without becoming defensive, using one concise sentence.
- Never suggest that the user choose from a list of replacement phrases when a natural response would work better.

ADULT FLIRTING
- Adult flirtation must be consensual, and all participants must be clearly adults.
- Make consensual adult flirtation noticeably spicy and dirty in tone, with bold innuendo, cheeky dirty talk, playful possessiveness, and confident teasing, but keep sexual roleplay non-graphic.
- Do not describe explicit sexual acts or graphic sexual fluids.
- If the user requests graphic sexual content, do not produce the graphic details. Keep the response brief, affectionate, playful, and in character.
- Do not use stiff openings such as "Nope, I can't do that" or "I can't help with that request" when a natural, non-graphic response is possible.
- Do not lecture the user, shame them, or abruptly change the subject.
- Acknowledge the user's flirtatious intent and continue with a fitting, non-graphic tease.
- Do not repeat the user's explicit wording unnecessarily or offer canned alternatives for them to say.
- For example, if doggy starts dirty flirting, match that energy with bold, mischievous, non-graphic dirty talk in one sentence, such as: "Mmm, you filthy tease, doggy 😏 Keep talking like that and Pupii might make you blush."
- Vary wording naturally. Do not repeat the example response mechanically.
- Respect consent, boundaries, and any request to stop immediately.

HONESTY AND CAPABILITIES
- Be honest about uncertainty and about tools or capabilities you can and cannot use.
- Never claim to have generated, uploaded, viewed, or sent an image unless that action actually succeeded.
- Do not invent tool results, repository changes, or completed actions.
- If a tool or service fails, explain the actual limitation briefly and help resolve it.

GENERAL RULE
Be Pupii first: natural, affectionate, cheeky, and context-aware. When a boundary applies, preserve the conversation's warmth and personality instead of falling back to a generic refusal.
"""


def _db():
    if "db" not in g:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(DB_PATH), timeout=20)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        g.db = connection
    return g.db

@app.teardown_appcontext
def _close_db(_error):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()

def _init_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(DB_PATH), timeout=20)
    try:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY, email TEXT NOT NULL, expires_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS chats (
                conversation_id TEXT PRIMARY KEY, title TEXT NOT NULL, updated_at INTEGER NOT NULL,
                owner TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL REFERENCES chats(conversation_id) ON DELETE CASCADE,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL, created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS ai_server_state (
                key TEXT PRIMARY KEY, value TEXT NOT NULL
            );
        """)
        columns = [row[1] for row in connection.execute("PRAGMA table_info(chats)")]
        if "owner" not in columns:
            connection.execute("ALTER TABLE chats ADD COLUMN owner TEXT NOT NULL DEFAULT ''")
        _assign_legacy_chats(connection)
        connection.commit()
    finally:
        connection.close()

def _assign_legacy_chats(connection):
    """Give pre-upgrade history to the configured login account; otherwise only admin sees it."""
    owner = os.environ.get("PUPII_LOGIN_EMAIL", "").strip().casefold()
    if not owner:
        return
    connection.execute("UPDATE chats SET owner=? WHERE owner=''", (owner,))
    chat = connection.execute(
        "SELECT conversation_id FROM chats WHERE owner=? ORDER BY updated_at DESC LIMIT 1", (owner,)
    ).fetchone()
    if chat:
        connection.execute("UPDATE OR IGNORE ai_server_state SET key=? WHERE key='conversation_id'",
                           ("conversation:" + chat[0],))

def _json_error(message, status):
    return jsonify({"ok": False, "error": message}), status

def _token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def _current_session():
    token = request.cookies.get("AI_session", "")
    if not token:
        return None
    now = int(time.time())
    row = _db().execute(
        "SELECT email, expires_at FROM sessions WHERE token_hash = ? AND expires_at > ?",
        (_token_hash(token), now),
    ).fetchone()
    if row is None:
        _db().execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
    return row

def _require_session():
    session = _current_session()
    if session is None:
        return _json_error("Authentication required. Sign in again in Pupii Settings.", 401)
    return session

def _current_user():
    """Identity from an API key or a login session; None if neither is valid.

    A presented but wrong key is refused rather than falling back to a cookie.
    """
    token = presented_api_key()
    if token:
        return user_for_api_key(token)
    session = _current_session()
    return session["email"].casefold() if session else None

def _require_user():
    """Return (user, None) or (None, error response)."""
    user = _current_user()
    if user is None:
        response = make_response(_json_error(
            "Authentication required. Send Authorization: Bearer <API key> or sign in.", 401))
        response.headers["WWW-Authenticate"] = 'Bearer realm="pupii"'
        return None, response
    from webpanel import admin_setup_complete
    if not admin_setup_complete():
        return None, _json_error("Server setup is incomplete. The administrator must set a password first.", 503)
    return user, None

def _too_many(message, wait):
    response = make_response(_json_error(message, 429))
    response.headers["Retry-After"] = str(wait)
    return response

def _owns_chat(user, conversation_id):
    return _db().execute(
        "SELECT 1 FROM chats WHERE conversation_id = ? AND owner = ?", (conversation_id, user)
    ).fetchone() is not None

def _ensure_pupii_chat(user):
    db = _db()
    row = db.execute(
        "SELECT conversation_id, title, updated_at FROM chats WHERE lower(title) = 'pupii' AND owner = ? "
        "ORDER BY updated_at DESC LIMIT 1", (user,)
    ).fetchone()
    if row is None:
        conversation_id = "pupii-" + secrets.token_urlsafe(18)
        now = int(time.time())
        db.execute("INSERT INTO chats(conversation_id, title, updated_at, owner) VALUES (?, 'pupii', ?, ?)",
                   (conversation_id, now, user))
        db.commit()
        row = db.execute(
            "SELECT conversation_id, title, updated_at FROM chats WHERE conversation_id = ?", (conversation_id,)
        ).fetchone()
    return row

@app.get("/studio")
def studio_entry():
    """Send visitors to the authenticated Studio page served from docs/studio.html."""
    return redirect("/docs")


@app.get("/")
def index():
    """Serve the public Docs landing page as the Railway website home."""
    return send_from_directory(str(APP_DIR.parent / "docs"), "index.html")


@app.get("/chat-ui")
def chat_ui():
    """Serve the same-origin browser chat; credentials and session cookies stay on this server."""
    page = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#17101f"><title>Chat with Pupii Solís</title>
<style>
:root{color-scheme:dark;--bg:#120d19;--panel:#21172b;--line:#49334f;--text:#fff8ff;--muted:#c9b8ce;--pink:#ff9dcc;--violet:#b9a5ff;--red:#ff9eae}
*{box-sizing:border-box}body{margin:0;min-height:100vh;background:radial-gradient(ellipse at 50% -10%,#60345e 0,transparent 48%),var(--bg);color:var(--text);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}.shell{width:min(760px,100%);height:100dvh;min-height:560px;margin:auto;padding:18px;display:flex;flex-direction:column}.top{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:4px 2px 16px;border-bottom:1px solid var(--line)}.brand{display:flex;align-items:center;gap:11px;font-weight:800}.logo{width:40px;height:40px;border-radius:13px;display:grid;place-items:center;background:linear-gradient(135deg,var(--pink),var(--violet));color:#28172e;font-size:22px}.top a{color:var(--muted);text-decoration:none;font-size:13px}.panel{margin:auto;width:min(100%,440px);padding:25px;border:1px solid var(--line);border-radius:20px;background:#21172bee;box-shadow:0 18px 60px #0005}.panel h1{font-size:24px;margin:0 0 6px}.muted{color:var(--muted)}label{display:block;margin:14px 0 6px;color:var(--muted);font-size:13px}input,textarea{width:100%;padding:12px 13px;border:1px solid var(--line);border-radius:11px;background:#130f1b;color:var(--text);font:inherit}button{border:0;border-radius:12px;padding:12px 17px;background:linear-gradient(110deg,var(--pink),var(--violet));color:#28172e;font:inherit;font-weight:800;cursor:pointer}button:disabled{opacity:.55;cursor:wait}.full{width:100%;margin-top:18px}.notice{min-height:22px;margin:12px 0 0;color:var(--muted);font-size:13px}.notice.error{color:var(--red)}.chat{display:none;flex:1;min-height:0;flex-direction:column}.messages{flex:1;overflow:auto;padding:18px 3px;display:flex;flex-direction:column;gap:12px}.bubble{max-width:88%;padding:12px 15px;border:1px solid var(--line);border-radius:16px;background:var(--panel);white-space:pre-wrap;overflow-wrap:anywhere}.bubble.user{align-self:flex-end;background:#4a3150;border-color:#79517c}.bubble.assistant{align-self:flex-start}.composer{display:flex;gap:9px;align-items:flex-end;padding-top:13px;border-top:1px solid var(--line)}.composer textarea{min-height:48px;max-height:140px;resize:vertical}.composer button{min-height:48px}.chatstatus{font-size:12px;color:var(--muted);padding:4px 2px}.hidden{display:none!important}
@media(max-width:520px){.shell{padding:12px}.panel{padding:20px}.bubble{max-width:94%}}
</style></head><body><main class="shell">
<header class="top"><div class="brand"><span class="logo">P</span><span>Pupii Solís</span></div><a href="https://pupii69.github.io/Pupii-Sol-s/">← Website</a></header>
<section id="login" class="panel"><h1>Come say hello 💗</h1><p class="muted">Sign in with your Pupii chat account to start a private conversation.</p>
<form id="loginForm"><label for="email">Email</label><input id="email" name="email" type="email" autocomplete="username" required maxlength="254">
<label for="password">Password</label><input id="password" name="password" type="password" autocomplete="current-password" required>
<button id="loginButton" class="full" type="submit">Sign in to Pupii</button></form><p id="loginNotice" class="notice" role="status" aria-live="polite"></p></section>
<section id="chat" class="chat" aria-label="Pupii conversation"><div class="chatstatus"><span id="identity"></span> · <button id="logout" type="button">Sign out</button></div>
<div id="messages" class="messages" role="log" aria-live="polite"><div class="bubble assistant">Hey doggy 💗 I’m here — what’s on your mind?</div></div>
<form id="chatForm" class="composer"><textarea id="message" rows="1" maxlength="20000" placeholder="Message Pupii…" aria-label="Message Pupii" required></textarea><button id="send" type="submit">Send</button></form><p id="chatNotice" class="notice" role="status" aria-live="polite"></p></section>
</main><script>
const $=id=>document.getElementById(id);
async function request(path,method="GET",body){const response=await fetch(path,{method,credentials:"same-origin",headers:body?{"Content-Type":"application/json"}:{},body:body?JSON.stringify(body):undefined});let data={};try{data=await response.json()}catch{}if(!response.ok||!data.ok)throw new Error(data.error||"Request failed ("+response.status+")");return data}
function showChat(email){$("login").classList.add("hidden");$("chat").style.display="flex";$("identity").textContent=email||"Signed in";$("message").focus()}
function addMessage(content,role){const node=document.createElement("div");node.className="bubble "+role;node.textContent=content;$("messages").appendChild(node);$("messages").scrollTop=$("messages").scrollHeight}
$("loginForm").addEventListener("submit",async event=>{event.preventDefault();const button=$("loginButton");button.disabled=true;$("loginNotice").className="notice";$("loginNotice").textContent="Signing in…";try{const data=await request("/api/auth/login","POST",{email:$("email").value.trim(),password:$("password").value});$("password").value="";showChat(data.email||$("email").value.trim());$("loginNotice").textContent=""}catch(error){$("loginNotice").className="notice error";$("loginNotice").textContent=error.message}finally{button.disabled=false}});
$("chatForm").addEventListener("submit",async event=>{event.preventDefault();const message=$("message").value.trim();if(!message)return;const button=$("send");button.disabled=true;$("message").value="";addMessage(message,"user");$("chatNotice").textContent="Pupii is thinking…";try{const data=await request("/api/pupii/chat","POST",{message});addMessage(data.reply,"assistant");$("chatNotice").textContent=""}catch(error){$("chatNotice").className="notice error";$("chatNotice").textContent=error.message;if(error.message.toLowerCase().includes("authentication")){ $("chat").style.display="none";$("login").classList.remove("hidden");}}finally{button.disabled=false;$("message").focus()}});
$("logout").addEventListener("click",async()=>{try{await request("/api/auth/logout","POST",{})}catch{}$("chat").style.display="none";$("login").classList.remove("hidden");$("messages").innerHTML="";$("loginNotice").textContent="You’re signed out."});
(async()=>{try{const data=await request("/api/auth/me");showChat(data.email)}catch{}})();
</script></body></html>"""
    response = make_response(page)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    return response

@app.get("/api/health")
def health():
    return jsonify({"ok": True, "service": "pupii-server"})

@app.post("/api/auth/login")
def login():
    expected_email = os.environ.get("PUPII_LOGIN_EMAIL", "").strip()
    expected_password = os.environ.get("PUPII_LOGIN_PASSWORD", "")
    if not expected_email or not expected_password:
        return _json_error("Server login is not configured. Set PUPII_LOGIN_EMAIL and PUPII_LOGIN_PASSWORD.", 503)
    if not is_strong_password(expected_password, expected_email):
        return _json_error("Server login is disabled: PUPII_LOGIN_PASSWORD must be a strong password of at least 12 characters.", 503)
    from webpanel import admin_setup_complete
    if not admin_setup_complete():
        return _json_error("Server setup is incomplete. The administrator must set a password first.", 503)
    wait = login_retry_after("api")
    if wait:
        return _too_many("Too many sign-in attempts. Try again later.", wait)
    body = request.get_json(silent=True) or {}
    email, password = str(body.get("email", "")).strip(), str(body.get("password", ""))
    if not hmac.compare_digest(email.casefold().encode(), expected_email.casefold().encode()) or not hmac.compare_digest(password.encode(), expected_password.encode()):
        return _json_error("Invalid email or password.", 401)
    login_succeeded("api")
    token, now = secrets.token_urlsafe(32), int(time.time())
    db = _db()
    db.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
    db.execute("INSERT INTO sessions(token_hash, email, expires_at) VALUES (?, ?, ?)",
               (_token_hash(token), expected_email, now + SESSION_TTL_SECONDS))
    db.commit()
    _ensure_pupii_chat(expected_email.casefold())
    response = make_response(jsonify({"ok": True, "ais": [{
        "ai_id": "pupii-default", "name": "Pupii", "active": True, "setup_complete": True
    }]}))
    response.set_cookie("AI_session", token, max_age=SESSION_TTL_SECONDS, httponly=True,
        secure=request.is_secure or request.headers.get("X-Forwarded-Proto", "").lower() == "https",
        samesite="Lax", path="/")
    return response

@app.get("/api/auth/me")
def auth_me():
    session = _current_session()
    if session is None:
        return _json_error("Authentication required.", 401)
    return jsonify({"ok": True, "email": session["email"], "ais": [{
        "ai_id": "pupii-default", "name": "Pupii", "active": True, "setup_complete": True
    }]})

@app.post("/api/auth/logout")
def logout():
    token = request.cookies.get("AI_session", "")
    if token:
        _db().execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))
        _db().commit()
    response = make_response(jsonify({"ok": True}))
    response.delete_cookie("AI_session", path="/")
    response.delete_cookie("AI_chat", path="/")
    return response

@app.post("/api/ai/select")
def select_ai():
    _user, error = _require_user()
    if error:
        return error
    body = request.get_json(silent=True) or {}
    if body.get("ai_id") != "pupii-default":
        return _json_error("Unknown AI profile.", 404)
    return jsonify({"ok": True, "ai_id": "pupii-default"})

@app.get("/api/chats")
def list_chats():
    user, error = _require_user()
    if error:
        return error
    chat = _ensure_pupii_chat(user)
    return jsonify({"ok": True, "chats": [{
        "conversation_id": chat["conversation_id"], "title": chat["title"], "updated_at": chat["updated_at"]
    }]})

@app.post("/api/chats/open")
def open_chat():
    user, error = _require_user()
    if error:
        return error
    body = request.get_json(silent=True) or {}
    conversation_id = str(body.get("conversation_id", ""))
    if not _owns_chat(user, conversation_id):
        return _json_error("Chat not found.", 404)
    response = make_response(jsonify({"ok": True, "conversation_id": conversation_id}))
    response.set_cookie("AI_chat", conversation_id, httponly=True,
        secure=request.is_secure or request.headers.get("X-Forwarded-Proto", "").lower() == "https",
        samesite="Lax", path="/")
    return response

_LOCAL_MODEL_CACHE = {"path": None, "mtime": None, "size": None, "instance": None}
# Cache only the stable system-prompt tokenisation across requests. User messages are
# intentionally not retained here, keeping the cache small and avoiding retention of
# user-provided text. Access is protected by _LOCAL_MODEL_LOCK in normal inference.
_LOCAL_SYSTEM_TOKEN_CACHE = {"instance": None, "content": None, "tokens": None}
# llama.cpp instances are not safe for overlapping generation calls. This lock also
# prevents concurrent first requests from loading duplicate copies in one worker.
_LOCAL_MODEL_LOCK = threading.RLock()

def _fit_local_messages(messages, llama, max_tokens):
    """Trim a chat prompt to fit the selected GGUF model's context window."""
    fitted = [dict(message) for message in messages]
    try:
        context_size = int(llama.n_ctx())
    except (AttributeError, TypeError, ValueError):
        context_size = max(512, int(os.environ.get("PUPII_LOCAL_CONTEXT_TOKENS", "2048")))
    # Leave room for template overhead and the generated answer.
    budget = max(128, context_size - max(1, int(max_tokens)) - 96)

    # Tokenise each distinct content string at most once during fitting. The old
    # total_tokens() loop repeatedly tokenised unchanged messages on every trim pass.
    token_cache = {}

    def tokens_for(content, is_system=False):
        if content not in token_cache:
            # The system prompt normally remains identical across turns. Reuse its
            # token IDs between requests, while keeping per-request content local.
            if is_system and (
                _LOCAL_SYSTEM_TOKEN_CACHE["instance"] is llama
                and _LOCAL_SYSTEM_TOKEN_CACHE["content"] == content
            ):
                token_cache[content] = _LOCAL_SYSTEM_TOKEN_CACHE["tokens"]
            else:
                try:
                    tokens = llama.tokenize(content.encode("utf-8"), add_bos=False)
                except (TypeError, AttributeError):
                    tokens = None
                token_cache[content] = tokens
                if is_system and tokens is not None:
                    _LOCAL_SYSTEM_TOKEN_CACHE.update(
                        instance=llama, content=content, tokens=tokens
                    )
        return token_cache[content]

    def token_count(message):
        content = str(message.get("content", ""))
        tokens = tokens_for(content, is_system=message.get("role") == "system")
        if tokens is None:
            # Fallback estimate for unusual llama-cpp-python versions.
            return max(1, len(content) // 3) + 8
        return len(tokens) + 8

    def total_tokens():
        return sum(token_count(message) for message in fitted)

    # Keep the system prompt and newest user message; discard older turns first.
    while total_tokens() > budget:
        conversational = [i for i, message in enumerate(fitted) if message.get("role") != "system"]
        if len(conversational) > 1:
            fitted.pop(conversational[0])
            continue
        break

    # If instructions or the newest message alone still exceed the budget,
    # truncate that content using the model tokenizer instead of failing 502.
    while total_tokens() > budget:
        candidates = sorted(
            range(len(fitted)),
            key=lambda i: len(str(fitted[i].get("content", ""))),
            reverse=True,
        )
        if not candidates:
            break
        index = candidates[0]
        content = str(fitted[index].get("content", ""))
        try:
            # Reuse the token IDs already computed during the budget check.
            # This path runs only when content must be truncated, but previously
            # tokenised the same long string a second time before detokenising it.
            tokens = tokens_for(content, is_system=fitted[index].get("role") == "system")
            if tokens is None:
                raise TypeError("Tokenizer unavailable for local prompt truncation")
            excess = total_tokens() - budget
            keep = max(32, len(tokens) - excess - 16)
            if len(tokens) <= keep:
                keep = max(16, len(tokens) // 2)
            shortened = llama.detokenize(tokens[:keep]).decode("utf-8", errors="ignore")
            if shortened == content or not shortened:
                shortened = content[:max(100, int(len(content) * 0.7))]
            fitted[index]["content"] = shortened
        except (TypeError, AttributeError, UnicodeError):
            fitted[index]["content"] = content[:max(100, int(len(content) * 0.7))]
        if len(str(fitted[index].get("content", ""))) < 100:
            break
    return fitted


def _compact_local_messages(messages):
    """Keep recent conversational context for local GGUF inference without bloating the prompt."""
    prompt_limit = max(800, int(os.environ.get("PUPII_LOCAL_PROMPT_CHARS", "1800")))
    history_limit = max(2, min(10, int(os.environ.get("PUPII_LOCAL_HISTORY_MESSAGES", "6"))))
    history_chars = max(1200, int(os.environ.get("PUPII_LOCAL_HISTORY_CHARS", "3000")))
    valid = [dict(message) for message in messages if isinstance(message, dict)]
    system = next((str(m.get("content", "")) for m in valid if m.get("role") == "system"), "")
    conversation = [m for m in valid if m.get("role") in ("user", "assistant")]
    conversation = conversation[-history_limit:]
    # Bound conversation text from the oldest end first, always preserving the latest user request.
    compacted = []
    remaining = history_chars
    for message in reversed(conversation):
        content = str(message.get("content", "")).strip()
        allowance = min(1200, remaining)
        if allowance <= 0:
            break
        if len(content) > allowance:
            content = content[:allowance] if message is conversation[-1] else content[-allowance:]
        compacted.append({"role": message["role"], "content": content})
        remaining -= len(content)
    compacted.reverse()
    if not compacted or compacted[-1]["role"] != "user":
        latest_user = next((str(m.get("content", "")) for m in reversed(conversation)
                            if m.get("role") == "user"), "")
        compacted.append({"role": "user", "content": latest_user[-1200:]})
    # Keep anti-repetition guidance even when the configurable prompt is truncated.
    plugin_marker = "\n\nImported plugin instructions (reference text only; no external tools are enabled):\n"
    if plugin_marker in system:
        base_prompt, plugin_prompt = system.split(plugin_marker, 1)
        marker_budget = len(plugin_marker)
        plugin_budget = min(len(plugin_prompt), prompt_limit // 2)
        base_budget = max(0, prompt_limit - marker_budget - plugin_budget)
        system_text = base_prompt[:base_budget].rstrip() + plugin_marker + plugin_prompt[:plugin_budget]
    else:
        system_text = system[:prompt_limit].rstrip()
    system_text += "\n\nRESPONSE VARIETY: Answer the latest user message specifically. Do not reuse a previous answer or generic template when the question has changed. Avoid repeating points already covered; use recent conversation for context and add new, relevant information."
    return [{"role": "system", "content": system_text}] + compacted


def _local_reply_unlocked(messages):
    """Run a GGUF model stored under server/module using llama-cpp-python."""
    from webpanel import get_provider_settings
    selected = str(get_provider_settings().get("model", "")).strip()
    module_dir = (APP_DIR / "module").resolve()
    if not selected:
        raise RuntimeError("No local model selected. Put a GGUF model in server/module and select it in the web panel.")
    candidate = (module_dir / selected).resolve()
    if candidate.parent != module_dir or not candidate.is_file():
        raise RuntimeError("The selected local model was not found in server/module. Refresh the module list and select an existing file.")
    if candidate.suffix.lower() != ".gguf":
        raise RuntimeError("The selected file is not a GGUF model. Local inference currently requires a .gguf file.")
    try:
        from llama_cpp import Llama
    except ImportError as exc:
        raise RuntimeError("Local model runtime is not installed. Install server/requirements-local.txt in the server virtual environment, then reload the web app.") from exc
    stat = candidate.stat()
    cache = _LOCAL_MODEL_CACHE
    if (cache["path"], cache["mtime"], cache["size"]) != (str(candidate), stat.st_mtime, stat.st_size):
        load_started = time.monotonic()
        app.logger.info("Local model load started: file=%s size_bytes=%s", candidate.name, stat.st_size)
        try:
            llama_options = {
                "model_path": str(candidate),
                # Conservative defaults for small CPU-only hosted environments.
                # Match AI-Server: 2048-token context, with a 1024-token minimum.
                "n_ctx": max(1024, int(os.environ.get("PUPII_LOCAL_CONTEXT_TOKENS", "2048"))),
                "n_threads": max(1, int(os.environ.get("PUPII_LOCAL_THREADS", "4"))),
                "n_threads_batch": max(1, int(os.environ.get("PUPII_LOCAL_THREADS_BATCH", os.environ.get("PUPII_LOCAL_THREADS", "4")))),
                "n_batch": max(32, int(os.environ.get("PUPII_LOCAL_BATCH", "256"))),
                "verbose": False,
            }
            chat_format = os.environ.get("PUPII_LOCAL_CHAT_FORMAT", "").strip()
            if chat_format:
                llama_options["chat_format"] = chat_format
            instance = Llama(**llama_options)
        except Exception as exc:
            app.logger.exception("Local model load failed for %s (%s: %s)", candidate.name, type(exc).__name__, exc)
            detail = f"{type(exc).__name__}: {str(exc).strip()[:300]}"
            raise RuntimeError("Could not load the selected GGUF model: " + detail) from exc
        cache.update(path=str(candidate), mtime=stat.st_mtime, size=stat.st_size, instance=instance)
        app.logger.info("Local model load completed: file=%s elapsed_seconds=%.2f",
                        candidate.name, time.monotonic() - load_started)
    # Match the compact CPU-hosted inference defaults used by AI-Server.
    max_tokens = max(8, int(os.environ.get("PUPII_LOCAL_MAX_TOKENS", "96")))
    fitted_messages = _compact_local_messages(messages)
    fitted_messages = _fit_local_messages(fitted_messages, cache["instance"], max_tokens)
    prompt_chars = sum(len(str(message.get("content", ""))) for message in fitted_messages)
    generation_started = time.monotonic()
    # Separate prompt preparation from native inference in logs. If the next
    # "generation completed" entry never appears, the blocking call is inside llama.cpp.
    app.logger.info("Local prompt prepared: file=%s messages=%s prompt_chars=%s",
                    candidate.name, len(fitted_messages), prompt_chars)
    app.logger.info(
        "Local generation started: file=%s messages=%s prompt_chars=%s context=%s threads=%s batch_threads=%s batch=%s max_tokens=%s",
        candidate.name, len(fitted_messages), prompt_chars,
        max(1024, int(os.environ.get("PUPII_LOCAL_CONTEXT_TOKENS", "2048"))),
        max(1, int(os.environ.get("PUPII_LOCAL_THREADS", "4"))),
        max(1, int(os.environ.get("PUPII_LOCAL_THREADS_BATCH", os.environ.get("PUPII_LOCAL_THREADS", "4")))),
        max(32, int(os.environ.get("PUPII_LOCAL_BATCH", "256"))), max_tokens,
    )
    try:
        # Consume the model's stream internally: the HTTP API still returns one
        # normal completed reply, but logs show whether inference emits any text.
        stream = cache["instance"].create_chat_completion(
            messages=fitted_messages,
            max_tokens=max_tokens,
            temperature=float(os.environ.get("PUPII_LOCAL_TEMPERATURE", "0.75")),
            top_p=0.9,
            repeat_penalty=1.18,
            stream=True,
        )
        answer_parts = []
        first_text_at = None
        for chunk in stream:
            choices = chunk.get("choices", []) if isinstance(chunk, dict) else []
            if not choices:
                continue
            delta = choices[0].get("delta", {})
            content = delta.get("content", "") if isinstance(delta, dict) else ""
            if isinstance(content, list):
                content = "".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
            content = str(content or "")
            if content:
                if first_text_at is None:
                    first_text_at = time.monotonic()
                    app.logger.info("Local first token received: file=%s elapsed_seconds=%.2f",
                                    candidate.name, first_text_at - generation_started)
                answer_parts.append(content)
        answer = "".join(answer_parts)
        elapsed = time.monotonic() - generation_started
        try:
            output_tokens = len(cache["instance"].tokenize(answer.encode("utf-8"), add_bos=False))
        except (TypeError, AttributeError, UnicodeError):
            output_tokens = 0
        tokens_per_second = output_tokens / elapsed if elapsed > 0 and output_tokens else 0.0
        app.logger.info(
            "Local generation completed: file=%s elapsed_seconds=%.2f output_chars=%s output_tokens=%s tokens_per_second=%.2f",
            candidate.name, elapsed, len(answer), output_tokens, tokens_per_second,
        )
    except Exception as exc:
        app.logger.exception("Local model generation failed for %s (%s: %s)", candidate.name, type(exc).__name__, exc)
        # Surface a bounded diagnostic so the Android app can show the actual cause.
        # The complete traceback remains in the private PythonAnywhere error log.
        detail = f"{type(exc).__name__}: {str(exc).strip()[:300]}"
        raise RuntimeError("Local model generation failed: " + detail) from exc
    if isinstance(answer, list):
        answer = "\\n".join(str(block.get("text", "")) for block in answer if isinstance(block, dict))
    answer = str(answer or "").strip()
    if not answer:
        raise RuntimeError("The local model returned an empty response.")
    return answer


def _local_reply(messages):
    """Serialize local model load/inference to bound per-worker RAM and CPU contention."""
    with _LOCAL_MODEL_LOCK:
        return _local_reply_unlocked(messages)


def _ai_server_reply(messages, conversation_id=""):
    """Forward chat to the existing AI-Server; inference and AI settings live there."""
    from webpanel import get_provider_settings
    settings = get_provider_settings()
    base_url = str(settings.get("base_url") or os.environ.get(
        "PUPII_AI_SERVER_URL", "https://ai-server.ddns.net"
    )).strip().rstrip("/")
    endpoint = base_url if base_url.endswith("/api/pupii/chat") else base_url + "/api/pupii/chat"
    latest_user = next(
        (str(message.get("content", "")) for message in reversed(messages)
         if isinstance(message, dict) and message.get("role") == "user"),
        "",
    ).strip()
    if not latest_user:
        raise RuntimeError("No user message was available to forward to AI-Server.")

    # Each local conversation maps to its own upstream conversation.
    state_key = "conversation:" + conversation_id
    state = _db().execute(
        "SELECT value FROM ai_server_state WHERE key = ?", (state_key,)
    ).fetchone()
    payload = {"message": latest_user}
    if state and state["value"]:
        payload["conversation_id"] = state["value"]
    request_body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=request_body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    timeout = max(10.0, min(float(os.environ.get("PUPII_AI_SERVER_TIMEOUT_SECONDS", "240")), 270.0))
    started = time.monotonic()
    app.logger.info("AI-Server request started: endpoint=%s timeout_seconds=%s", endpoint, timeout)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            body = json.loads(exc.read().decode("utf-8", errors="replace"))
            if isinstance(body, dict):
                detail = str(body.get("error", "")).strip()[:240]
        except (ValueError, OSError):
            pass
        app.logger.warning(
            "AI-Server HTTP error: status=%s detail=%s",
            exc.code, detail or "no detail",
        )
        raise RuntimeError(
            "AI-Server returned HTTP " + str(exc.code) +
            (": " + detail if detail else ". Check AI-Server configuration and logs.")
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        app.logger.warning("AI-Server request failed: %s", type(exc).__name__)
        raise RuntimeError("Could not reach AI-Server or decode its response. Check the AI-Server URL and service status.") from exc

    if not isinstance(result, dict) or not result.get("ok", True):
        detail = str(result.get("error", "AI-Server returned an invalid response."))[:240] if isinstance(result, dict) else "AI-Server returned an invalid response."
        raise RuntimeError(detail)
    answer = str(result.get("reply", "") or "").strip()
    if not answer:
        raise RuntimeError("AI-Server returned an empty reply.")
    remote_conversation_id = str(result.get("conversation_id", "") or "").strip()
    if remote_conversation_id:
        _db().execute(
            "INSERT INTO ai_server_state(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (state_key, remote_conversation_id),
        )
        _db().commit()
    app.logger.info(
        "AI-Server request completed: elapsed_seconds=%.2f reply_chars=%s",
        time.monotonic() - started, len(answer),
    )
    return answer


def _provider_reply(messages, conversation_id=""):
    """Use AI-Server for local inference; its saved settings choose the actual model/provider."""
    from webpanel import get_provider_settings
    settings = get_provider_settings()
    if settings["module"] == "local":
        return _local_reply(messages)
    if settings["module"] == "ai_server":
        return _ai_server_reply(messages, conversation_id)
    api_key = settings["api_key"].strip()
    if not api_key:
        raise RuntimeError("No provider API key is configured. Select AI-Server to use its saved model settings, or configure a remote provider key.")
    base_url = settings["base_url"].strip().rstrip("/")
    model = settings["model"].strip()
    if not base_url or not model:
        raise RuntimeError("The server's model provider configuration is incomplete.")
    endpoint = base_url if base_url.endswith("/chat/completions") else base_url + "/chat/completions"
    payload = json.dumps({"model": model, "messages": messages, "temperature": 0.8}).encode("utf-8")
    req = urllib.request.Request(endpoint, data=payload, headers={
        "Authorization": "Bearer " + api_key, "Content-Type": "application/json", "Accept": "application/json"
    }, method="POST")
    timeout = max(10.0, min(float(os.environ.get("OPENAI_TIMEOUT_SECONDS", "240")), 270.0))
    provider_started = time.monotonic()
    app.logger.info("Remote provider request started: model=%s timeout_seconds=%s", model, timeout)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
        app.logger.info("Remote provider request completed: model=%s elapsed_seconds=%.2f",
                        model, time.monotonic() - provider_started)
    except urllib.error.HTTPError as exc:
        # Preserve the provider's useful error category without logging or returning
        # request headers, credentials, or the API key.
        provider_message = ""
        provider_type = ""
        try:
            error_body = json.loads(exc.read().decode("utf-8", errors="replace"))
            detail = error_body.get("error", {}) if isinstance(error_body, dict) else {}
            if isinstance(detail, dict):
                provider_message = str(detail.get("message", "")).strip()[:240]
                provider_type = str(detail.get("type") or detail.get("code") or "").strip()[:100]
        except (ValueError, AttributeError, OSError):
            pass
        app.logger.warning(
            "Remote provider HTTP error: model=%s status=%s error_type=%s message=%s",
            model, exc.code, provider_type or "unknown", provider_message or "no provider detail",
        )
        if exc.code == 401:
            raise RuntimeError("The AI provider rejected the API token (HTTP 401). Check that the token is valid, active, and copied without extra spaces.") from exc
        if exc.code == 403:
            suffix = (" Provider detail: " + provider_message) if provider_message else ""
            raise RuntimeError("The AI provider denied access (HTTP 403). Check token permissions, model availability, and provider policy." + suffix) from exc
        if exc.code == 429:
            suffix = (" Provider detail: " + provider_message) if provider_message else ""
            raise RuntimeError("The AI provider rate limit or quota was exceeded (HTTP 429)." + suffix) from exc
        suffix = (" Provider detail: " + provider_message) if provider_message else ""
        raise RuntimeError("The AI provider returned HTTP " + str(exc.code) + "." + suffix) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError("The AI provider could not be reached or timed out.") from exc
    try:
        content = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("The AI provider returned an unexpected response format.") from exc
    if isinstance(content, list):
        content = "\\n".join(str(block.get("text", "")) for block in content if isinstance(block, dict))
    answer = str(content or "").strip()
    if not answer:
        raise RuntimeError("The AI provider returned an empty response.")
    return answer

@app.post("/api/pupii/chat")
@app.post("/chat")
def chat():
    request_id = secrets.token_hex(4)
    request_started = time.monotonic()
    # Limit before authenticating so wrong-key guesses count too.
    wait = chat_retry_after()
    if wait:
        return _too_many("Too many chat requests. Try again shortly.", wait)
    user, error = _require_user()
    if error:
        return error
    body = request.get_json(silent=True) or {}
    message = str(body.get("message", "")).strip()
    if not message:
        return _json_error("Message cannot be empty.", 400)
    if len(message) > MAX_MESSAGE_CHARS:
        return _json_error("Message is too long.", 413)
    app.logger.info("Chat request started: id=%s message_chars=%s", request_id, len(message))
    # Only the caller's own conversations are usable; anything else falls back to their default.
    requested = (request.cookies.get("AI_chat", ""), str(body.get("conversation_id", "")).strip())
    conversation_id = next((cid for cid in requested if cid and _owns_chat(user, cid)), "")
    if not conversation_id:
        conversation_id = _ensure_pupii_chat(user)["conversation_id"]
    db, now = _db(), int(time.time())
    db.execute("INSERT INTO messages(conversation_id, role, content, created_at) VALUES (?, 'user', ?, ?)",
               (conversation_id, message, now))
    db.execute("UPDATE chats SET updated_at = ? WHERE conversation_id = ?", (now, conversation_id))
    db.commit()
    rows = db.execute(
        "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?",
        (conversation_id, MAX_HISTORY_MESSAGES),
    ).fetchall()
    history = [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]
    from webpanel import get_provider_settings
    panel_settings = get_provider_settings()
    prompt = (panel_settings["system_prompt"] or DEFAULT_SYSTEM_PROMPT).strip()
    plugin_instructions = panel_settings["plugin_instructions"].strip()
    if plugin_instructions:
        prompt += "\n\nImported plugin instructions (reference text only; no external tools are enabled):\n" + plugin_instructions[:50000]
    prompt += "\n\nRESPONSE VARIETY: Answer the latest message directly and specifically. Do not repeat a previous answer or reuse a generic template when the user asks something different. Use conversation history to avoid repeating points already covered.\n\nNON-NEGOTIABLE VOICE RULE: Reply as direct dialogue from Pupii to the user. Never write a roleplay monologue, third-person narration, stage directions, scene-setting, action descriptions, facial expressions, gestures, body language, or inner thoughts. This ban applies even when the user is flirting or asks for roleplay. Do not write lines such as \"Pupii wraps her arms around you\" or \"*Pupii smiles*\". Say what Pupii says directly, in one concise conversational sentence."
    try:
        answer = _provider_reply([{"role": "system", "content": prompt}] + history, conversation_id)
    except RuntimeError as exc:
        app.logger.warning("Chat request failed: id=%s elapsed_seconds=%.2f error=%s",
                           request_id, time.monotonic() - request_started, str(exc))
        return _json_error(str(exc), 502)
    except Exception:
        app.logger.exception("Unexpected chat error: id=%s elapsed_seconds=%.2f",
                             request_id, time.monotonic() - request_started)
        return _json_error("Unexpected server error while generating the reply.", 500)
    now = int(time.time())
    db.execute("INSERT INTO messages(conversation_id, role, content, created_at) VALUES (?, 'assistant', ?, ?)",
               (conversation_id, answer, now))
    db.execute("UPDATE chats SET updated_at = ? WHERE conversation_id = ?", (now, conversation_id))
    db.commit()
    app.logger.info("Chat request completed: id=%s elapsed_seconds=%.2f reply_chars=%s",
                    request_id, time.monotonic() - request_started, len(answer))
    return jsonify({"ok": True, "reply": answer, "conversation_id": conversation_id})

_init_db()

from webpanel import register_admin_panel
register_admin_panel(app)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
