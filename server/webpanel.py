"""Small admin website for configuring the private Pupii server."""
from __future__ import annotations
import hashlib, hmac, json, os, secrets, sqlite3, time, io, zipfile
from pathlib import Path
from werkzeug.utils import secure_filename
from urllib.parse import urlsplit
from functools import wraps
from flask import request, jsonify, redirect, render_template_string, make_response, session, url_for, send_from_directory
from security import (MIN_PASSWORD_CHARS, is_strong_password, login_retry_after,
                      login_succeeded, model_dir, on_railway)

APP_DIR = Path(__file__).resolve().parent
MODULE_DIR = model_dir(APP_DIR)
LOCAL_MODEL_EXTENSIONS = {'.gguf'}
DATA_DIR = Path(os.environ.get("PUPII_DATA_DIR", str(APP_DIR / "instance"))).expanduser()
DB_PATH = Path(os.environ.get("PUPII_DB_PATH", str(DATA_DIR / "pupii.sqlite3"))).expanduser()
ERROR_LOG_PATH = Path(os.environ.get("PUPII_ERROR_LOG", str(DATA_DIR / "pupii-errors.log"))).expanduser()
COOKIE = "PUPII_admin"
MODULES = {
    "local": {"label":"Local GGUF model (configured model folder)", "base_url":"", "model":"", "hint":"Loads a GGUF model file from the configured model folder (on Railway, normally /data/module). Requires llama-cpp-python and enough RAM/CPU."},
    "ai_server": {"label":"AI-Server (uses its saved model settings)", "base_url":"https://ai-server.ddns.net", "model":"", "hint":"Forwards chat to your existing AI-Server. Its saved provider, local model, personality, memory and conversation settings are used; this PythonAnywhere app does not load GGUF files."},
    "huggingface": {"label":"Hugging Face Inference API", "base_url":"https://router.huggingface.co/v1", "model":"Qwen/Qwen2.5-0.5B-Instruct", "hint":"Uses Hugging Face Inference Providers through the OpenAI-compatible chat completions API. Requires a Hugging Face access token with permission to call Inference Providers."},
    "openai": {"label":"OpenAI API", "base_url":"https://api.openai.com/v1", "model":"gpt-5.4-nano", "hint":"Hosted OpenAI-compatible API; requires an API key."},
    "ollama": {"label":"Ollama (server-local) ", "base_url":"http://127.0.0.1:11434/v1", "model":"llama3.2", "hint":"Works only if Ollama is running on the same host as this server."},
    "lmstudio": {"label":"LM Studio (server-local)", "base_url":"http://127.0.0.1:1234/v1", "model":"local-model", "hint":"Works only if LM Studio is running on the same host as this server."},
    "custom": {"label":"Custom OpenAI-compatible endpoint", "base_url":"", "model":"", "hint":"Use an endpoint reachable from the server."},
}

HTML = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Pupii Server</title><style>
:root{color-scheme:dark;--bg:#101019;--panel:#191925;--line:#303044;--text:#f4f1fa;--muted:#aaa5bd;--pink:#f07bbd;--purple:#a58bfa}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at top right,#342044 0,transparent 45%),var(--bg);color:var(--text);font:15px system-ui,-apple-system,sans-serif}main{max-width:1000px;margin:auto;padding:28px 18px 60px}.brand{display:flex;align-items:center;gap:12px;margin-bottom:26px}.logo{width:48px;height:48px;border-radius:16px;display:grid;place-items:center;background:linear-gradient(135deg,var(--pink),var(--purple));font-size:25px}.muted{color:var(--muted)}h1{font-size:25px;margin:0}h2{font-size:18px;margin:0 0 15px}.card{background:#191925ed;border:1px solid var(--line);border-radius:18px;padding:20px;margin:14px 0;box-shadow:0 12px 32px #0002}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}.field{display:block;margin:12px 0}.field span{display:block;color:var(--muted);font-size:13px;margin-bottom:6px}input,select,textarea{width:100%;padding:12px 13px;border-radius:10px;border:1px solid var(--line);background:#101019;color:var(--text);font:inherit}textarea{min-height:100px;resize:vertical}button,.button{border:0;border-radius:10px;background:linear-gradient(110deg,var(--pink),var(--purple));color:#17111d;padding:11px 15px;font-weight:750;cursor:pointer}button.secondary{background:#29283a;color:var(--text);border:1px solid var(--line)}.row{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}.pill{display:inline-block;padding:5px 9px;border-radius:99px;background:#30263a;color:#f3b6dc;font-size:12px}.notice{padding:12px 14px;border-radius:10px;background:#30263a;margin:12px 0}.error{background:#49252f;color:#ffdce4}.success{background:#203b31;color:#c8ffe3}.small{font-size:12px}.hide{display:none}.top-actions{margin-left:auto}form.inline{display:inline}.module-hint{min-height:38px}a{color:#f5a7d2}code{overflow-wrap:anywhere}@media(max-width:560px){main{padding:18px 12px}.card{padding:16px}}
</style></head><body><main><header class="brand"><div class="logo">♡</div><div><h1>Pupii Server</h1><div class="muted">Private AI control panel · <a href="/">Website</a> · <a href="/chat-ui">Live Chat</a></div></div>{% if logged %}<form class="top-actions" method="post" action="/admin/logout"><button class="secondary">Log out</button></form>{% endif %}</header>
{% if message %}<div class="notice {{ 'error' if error else 'success' }}">{{message}}</div>{% endif %}
{% if not logged %}<section class="card" style="max-width:440px;margin:7vh auto"><h2>Welcome back</h2><p class="muted">Sign in to manage your Pupii server.</p><form method="post" action="/admin/login"><label class="field"><span>Username</span><input name="username" autocomplete="username" required autofocus></label><label class="field"><span>Password</span><input type="password" name="password" autocomplete="current-password" required></label><button type="submit" style="width:100%">Continue</button></form><p class="muted small">{% if setup_missing %}Admin sign-in is disabled. Set the PUPII_ADMIN_PASSWORD variable (at least 12 characters) on the server and restart it.{% else %}First login uses the password in the server's PUPII_ADMIN_PASSWORD variable. You must change it before accessing settings.{% endif %}</p></section>
{% elif must_change %}<section class="card" style="max-width:520px;margin:6vh auto"><span class="pill">FIRST LOGIN SETUP</span><h2 style="margin-top:12px">Change your default password</h2><p class="muted">The setup password is only for first sign-in. Choose a different password (at least 12 characters) to continue. Chat stays disabled until you do.</p><form method="post" action="/admin/change-password"><label class="field"><span>New password</span><input type="password" name="password" minlength="12" autocomplete="new-password" required></label><label class="field"><span>Confirm new password</span><input type="password" name="confirm" minlength="12" autocomplete="new-password" required></label><button>Set password and continue</button></form></section>
{% else %}<div class="row"><div><span class="pill">ADMINISTRATOR</span><p class="muted">Configure the remote AI inference endpoint and plugin instructions.</p></div><div class="muted small">{{username}}</div></div>
<section class="card"><div class="row"><div><h2 style="margin:0 0 6px">Local Llama Studio</h2><p class="muted" style="margin:0">Choose, test and unload local GGUF models.</p></div><a class="button" href="/docs">Open Studio</a></div></section>
<section class="card"><div class="row"><div><h2 style="margin:0 0 6px">Conversation viewer</h2><p class="muted" style="margin:0">Read saved Pupii conversations and their message history.</p></div><a class="button" href="/admin/chat">View chat</a></div></section>
<section class="card"><div class="row"><div><h2 style="margin:0 0 6px">Error log</h2><p class="muted" style="margin:0">Inspect recent server warnings and tracebacks when something fails.</p></div><a class="button" href="/admin/errors">View error log</a></div></section>
<section class="card"><h2>AI module</h2><form method="post" action="/admin/settings"><div class="grid"><label class="field"><span>Selected module</span><select name="module" id="module" onchange="moduleChanged()">{% for key,mod in modules.items() %}<option value="{{key}}" {{'selected' if settings.module==key else ''}}>{{mod.label}}</option>{% endfor %}</select></label><label class="field" id="modelField"><span>Model name</span><input name="model" id="model" value="{{settings.model}}"></label></div><label class="field hide" id="localModelField"><span>Local model file (server/module)</span><select id="local_model" name="local_model"><option value="">-- Select a model file --</option>{% for filename in local_models %}<option value="{{filename}}" {{'selected' if settings.model==filename else ''}}>{{filename}}</option>{% endfor %}</select><span class="muted small">Folder: {{module_dir}} · <a href="/admin">Refresh list</a></span></label><p class="muted small module-hint" id="moduleHint"></p><label class="field" id="baseUrlField"><span>API base URL</span><input name="base_url" id="base_url" value="{{settings.base_url}}" placeholder="https://provider.example/v1"></label>{% if env_secrets %}<p class="muted small">Provider keys are read from server environment variables: HF_TOKEN (Hugging Face), OPENAI_API_KEY (OpenAI) or PUPII_PROVIDER_API_KEY (other providers).</p>{% endif %}<label class="field {{'hide' if env_secrets}}" id="apiKeyField" {{'data-env' if env_secrets}}><span>API key (leave blank to keep current)</span><input type="password" name="api_key" autocomplete="new-password" placeholder="{{'Configured — saved securely on this server' if settings.api_key else 'Paste provider key here'}}"></label><label class="field"><span>System instructions / personality</span><textarea name="system_prompt">{{settings.system_prompt}}</textarea></label><button type="submit">Save AI settings</button></form></section>
<section class="card"><h2>Load ChatGPT plugin</h2><p class="muted">Upload a plugin package (.zip), a standalone manifest (.json), or paste plugin instructions. ZIP imports read supported manifest and instruction files without extracting the archive. Importing does not automatically execute external plugin APIs or grant tools.</p><form method="post" action="/admin/plugin" enctype="multipart/form-data"><label class="field"><span>Plugin package (.zip) or manifest (.json, optional)</span><input type="file" name="plugin_file" accept=".zip,application/zip,.json,application/json"></label><label class="field"><span>Plugin instructions / description</span><textarea name="instructions" placeholder="Paste the plugin's instructions or description here...">{{settings.plugin_instructions}}</textarea></label><label class="field"><span>Plugin name (optional)</span><input name="plugin_name" value="{{settings.plugin_name}}" placeholder="Imported plugin"></label><div class="row"><button type="submit">Save plugin</button>{% if settings.plugin_name %}<span class="pill">Loaded: {{settings.plugin_name}}</span>{% else %}<span class="muted small">No plugin loaded yet</span>{% endif %}</div></form></section>
<section class="card"><h2>Server status</h2><div class="grid"><div><span class="muted small">Chat API</span><p><span class="pill">/chat</span></p></div><div><span class="muted small">Data storage</span><p>SQLite · persistent</p></div><div><span class="muted small">Provider key</span><p>{{'Configured' if settings.api_key else 'Not configured'}}</p></div></div><p class="muted small">Chat requests are forwarded to the configured AI inference API. Run the model on that inference host; this web app does not install or load the model.</p></section>
{% endif %}</main><script>const modules={{ modules|tojson }};function moduleChanged(){const k=document.getElementById('module').value,m=modules[k],aiServer=k==='ai_server',local=k==='local';document.getElementById('moduleHint').textContent=m.hint;document.getElementById('localModelField').classList.toggle('hide',!local);document.getElementById('modelField').classList.toggle('hide',aiServer||local);document.getElementById('baseUrlField').classList.toggle('hide',aiServer||local);document.getElementById('apiKeyField').classList.toggle('hide',aiServer||local||'env' in document.getElementById('apiKeyField').dataset);document.getElementById('model').required=!aiServer&&!local;document.getElementById('base_url').required=!aiServer&&!local;document.getElementById('local_model').required=local;if(aiServer){document.getElementById('base_url').value=m.base_url;document.getElementById('model').value='';}else if(local){document.getElementById('model').value=document.getElementById('local_model').value;}else if(k!=='custom'){document.getElementById('base_url').value=m.base_url;document.getElementById('model').value=m.model;}document.getElementById('local_model').onchange=function(){document.getElementById('model').value=this.value;};}if(document.getElementById('module')){moduleChanged();}</script></body></html>'''

def _connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(str(DB_PATH), timeout=20)
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE IF NOT EXISTS admin_users (username TEXT PRIMARY KEY, password_hash TEXT NOT NULL, must_change INTEGER NOT NULL DEFAULT 1)")
    db.execute("CREATE TABLE IF NOT EXISTS admin_sessions (token_hash TEXT PRIMARY KEY, username TEXT NOT NULL, expires_at INTEGER NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS web_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    row = db.execute("SELECT username FROM admin_users LIMIT 1").fetchone()
    if row is None:
        # No default password: "!" matches nothing until PUPII_ADMIN_PASSWORD is applied.
        db.execute("INSERT INTO admin_users(username,password_hash,must_change) VALUES(?,?,1)", ("admin", "!"))
    db.commit()
    return db

def _hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 260000).hex()
    return salt + ":" + digest

def _check(password, encoded):
    try:
        salt, _ = encoded.split(":", 1)
        return hmac.compare_digest(_hash(password, salt), encoded)
    except (ValueError, TypeError):
        return False

def _bootstrap_credentials():
    """Return (username, password) for first sign-in, password None if unset or weak."""
    username = os.environ.get("PUPII_ADMIN_USERNAME", "").strip() or "admin"
    password = os.environ.get("PUPII_ADMIN_PASSWORD", "")
    return username, password if is_strong_password(password, username) else None

def admin_setup_complete():
    """True once an administrator has chosen their own password."""
    db = _connect()
    try:
        return db.execute("SELECT 1 FROM admin_users WHERE must_change=0").fetchone() is not None
    finally: db.close()

def _sync_bootstrap_admin():
    """Make an unclaimed account match PUPII_ADMIN_PASSWORD (replaces legacy admin/admin).

    Does nothing once an administrator has changed their password.
    """
    username, password = _bootstrap_credentials()
    db = _connect()
    try:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM admin_users WHERE must_change=0").fetchone() is None:
            row = db.execute("SELECT password_hash FROM admin_users WHERE username=?", (username,)).fetchone()
            current = row["password_hash"] if row else None
            matches = current is not None and (_check(password, current) if password else current == "!")
            others = db.execute("SELECT 1 FROM admin_users WHERE username<>?", (username,)).fetchone()
            if not matches or others:
                db.execute("DELETE FROM admin_users")
                db.execute("DELETE FROM admin_sessions")
                db.execute("INSERT INTO admin_users(username,password_hash,must_change) VALUES(?,?,1)",
                           (username, _hash(password) if password else "!"))
        db.commit()
    finally: db.close()

def _provider_api_key(module, saved):
    """On Railway keys come only from environment variables, matched to the provider."""
    if on_railway():
        name = {"huggingface": "HF_TOKEN", "openai": "OPENAI_API_KEY"}.get(module, "PUPII_PROVIDER_API_KEY")
        return os.environ.get(name, "")
    if saved is not None:
        return saved
    return os.environ.get("HF_TOKEN", os.environ.get("OPENAI_API_KEY", ""))

def _settings():
    db = _connect()
    try:
        values = {r["key"]: r["value"] for r in db.execute("SELECT key,value FROM web_settings")}
    finally: db.close()
    module = values.get("module", "local")
    if module not in MODULES:
        module = "invalid"
    default_module = MODULES.get(module, MODULES["local"])
    return {"module":module,"base_url":values.get("base_url",default_module["base_url"]),"model":values.get("model",default_module["model"]),"api_key":_provider_api_key(module,values.get("api_key")),"system_prompt":values.get("system_prompt",os.environ.get("PUPII_SYSTEM_PROMPT","You are Pupii, a playful, affectionate, cheeky, and helpful assistant. Be warm, practical, honest about limitations, and concise by default. Always speak directly to the user in dialogue; never narrate roleplay actions, stage directions, scene-setting, or inner thoughts, even during roleplay.")),"plugin_name":values.get("plugin_name",""),"plugin_instructions":values.get("plugin_instructions","")}

def list_local_models():
    """List candidate model files in the existing server/module directory."""
    try:
        MODULE_DIR.mkdir(parents=True, exist_ok=True)
        return sorted(p.name for p in MODULE_DIR.iterdir() if p.is_file() and p.suffix.lower() in LOCAL_MODEL_EXTENSIONS)
    except OSError:
        return []

def get_provider_settings():
    return _settings()

def _save(values):
    db = _connect()
    try:
        db.executemany("INSERT INTO web_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", values.items())
        db.commit()
    finally: db.close()

def _json_body():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}

def _admin():
    token = request.cookies.get(COOKIE, "")
    if not token: return None
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    db = _connect()
    try:
        row = db.execute("SELECT u.username,u.must_change FROM admin_sessions s JOIN admin_users u ON u.username=s.username WHERE s.token_hash=? AND s.expires_at>?", (token_hash, int(time.time()))).fetchone()
        if row is None: db.execute("DELETE FROM admin_sessions WHERE expires_at<=?", (int(time.time()),)); db.commit()
    finally: db.close()
    return row

def _page(message="", error=False):
    user = _admin()
    logged = user is not None
    settings = _settings()
    return render_template_string(HTML, logged=logged, must_change=bool(user["must_change"]) if user else False, username=user["username"] if user else "", settings=settings, modules=MODULES, local_models=list_local_models(), module_dir=str(MODULE_DIR), message=message, error=error, env_secrets=on_railway(), setup_missing=not admin_setup_complete() and _bootstrap_credentials()[1] is None)

def register_admin_panel(app):
    # GGUF files are large; keep the upload limit configurable for Railway volumes.
    max_gguf_upload = int(os.environ.get("PUPII_MAX_GGUF_UPLOAD_BYTES", str(8 * 1024 * 1024 * 1024)))
    app.config["MAX_CONTENT_LENGTH"] = max(app.config.get("MAX_CONTENT_LENGTH") or 0, max_gguf_upload)
    @app.get("/admin")
    def admin_home():
        return _page()
    @app.post("/admin/login")
    def admin_login():
        username, password = request.form.get("username", "").strip(), request.form.get("password", "")
        wait = login_retry_after("admin")
        if wait:
            response = make_response(_page("Too many sign-in attempts. Try again later.", True), 429)
            response.headers["Retry-After"] = str(wait)
            return response
        _sync_bootstrap_admin()
        db = _connect()
        try: row = db.execute("SELECT username,password_hash,must_change FROM admin_users WHERE username=?", (username,)).fetchone()
        finally: db.close()
        if not row or not _check(password, row["password_hash"]): return _page("Incorrect username or password.", True), 401
        login_succeeded("admin")
        token = secrets.token_urlsafe(32)
        db = _connect()
        try:
            db.execute("INSERT INTO admin_sessions(token_hash,username,expires_at) VALUES(?,?,?)", (hashlib.sha256(token.encode()).hexdigest(), username, int(time.time())+12*60*60))
            db.commit()
        finally: db.close()
        response = make_response(redirect("/admin"))
        response.set_cookie(COOKIE, token, max_age=12*60*60, httponly=True, secure=request.is_secure or request.headers.get("X-Forwarded-Proto", "").lower()=="https", samesite="Strict", path="/")
        return response
    @app.post("/admin/change-password")
    def change_password():
        user = _admin()
        if not user: return redirect("/admin")
        password, confirm = request.form.get("password", ""), request.form.get("confirm", "")
        if password != confirm or not is_strong_password(password, user["username"]):
            return _page("Passwords must match, be at least %d characters and not be a common or repetitive password." % MIN_PASSWORD_CHARS, True), 400
        db = _connect()
        try:
            row = db.execute("SELECT password_hash FROM admin_users WHERE username=?", (user["username"],)).fetchone()
            if _check(password, row["password_hash"]) or password == os.environ.get("PUPII_ADMIN_PASSWORD", ""):
                return _page("Choose a password different from the current and setup passwords.", True), 400
            current_session = hashlib.sha256(request.cookies.get(COOKIE, "").encode()).hexdigest()
            db.execute("DELETE FROM admin_sessions WHERE token_hash<>?", (current_session,))
            db.execute("UPDATE admin_users SET password_hash=?,must_change=0 WHERE username=?", (_hash(password), user["username"]))
            db.commit()
        finally: db.close()
        return _page("Password changed. Your settings are ready.")
    @app.post("/admin/logout")
    def admin_logout():
        token = request.cookies.get(COOKIE, "")
        if token:
            db = _connect()
            try: db.execute("DELETE FROM admin_sessions WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),)); db.commit()
            finally: db.close()
        response = make_response(redirect("/admin")); response.delete_cookie(COOKIE, path="/"); return response
    @app.post("/admin/settings")
    def admin_settings():
        user = _admin()
        if not user: return redirect("/admin")
        if user["must_change"]: return _page("Change your default password first.", True), 403
        module = request.form.get("module", "openai")
        if module not in MODULES: return _page("Unknown AI module.", True), 400
        base_url, model = request.form.get("base_url", "").strip().rstrip("/"), request.form.get("model", "").strip()
        if module == "local":
            model = request.form.get("local_model", "").strip()
            if not model or model not in list_local_models():
                return _page("Choose a GGUF model file from the model folder. Copy the file there and refresh this page if the list is empty.", True), 400
            base_url = ""
        elif module == "ai_server":
            if not base_url.startswith(("http://", "https://")):
                return _page("Enter a valid HTTP(S) AI-Server base URL.", True), 400
            model = ""
        elif not base_url.startswith(("http://", "https://")) or not model:
            return _page("Enter a valid HTTP(S) base URL and model name.", True), 400
        values = {"module":module,"base_url":base_url,"model":model,"system_prompt":request.form.get("system_prompt", "").strip()}
        key = request.form.get("api_key", "").strip()
        if key and not on_railway(): values["api_key"] = key
        _save(values)
        return _page("AI settings saved.")
    @app.post("/admin/plugin")
    def admin_plugin():
        user = _admin()
        if not user: return redirect("/admin")
        if user["must_change"]: return _page("Change your default password first.", True), 403

        instructions = request.form.get("instructions", "").strip()
        name = request.form.get("plugin_name", "").strip()
        upload = request.files.get("plugin_file") or request.files.get("manifest")
        if upload and upload.filename:
            filename = upload.filename.lower()
            raw = upload.read(100 * 1024 * 1024 + 1)
            if len(raw) > 100 * 1024 * 1024:
                return _page("Plugin upload is too large (maximum 100 MB).", True), 413

            manifest = None
            package_instructions = []
            metadata_parts = []

            if filename.endswith(".zip"):
                try:
                    archive = zipfile.ZipFile(io.BytesIO(raw))
                    members = [item for item in archive.infolist() if not item.is_dir()]
                    if len(members) > 200:
                        return _page("Plugin ZIP contains too many files (maximum 200).", True), 400
                    total_uncompressed = sum(item.file_size for item in members)
                    if total_uncompressed > 100 * 1024 * 1024:
                        return _page("Plugin ZIP expands beyond the 100 MB safety limit.", True), 413

                    manifest_names = (
                        "plugin.json", "ai-plugin.json", "manifest.json",
                        ".well-known/ai-plugin.json"
                    )
                    instruction_names = (
                        "instructions.md", "plugin-instructions.md",
                        "plugin_instructions.txt", "skill.md", "system-prompt.md"
                    )
                    for item in members:
                        # Never extract files to disk; only read selected small files.
                        normalized = item.filename.replace("\\", "/").lstrip("./").lower()
                        base = normalized.rsplit("/", 1)[-1]
                        if item.file_size > 512 * 1024:
                            continue
                        if normalized in manifest_names or base in ("plugin.json", "ai-plugin.json", "manifest.json"):
                            try:
                                parsed = json.loads(archive.read(item).decode("utf-8-sig"))
                                if isinstance(parsed, dict) and manifest is None:
                                    manifest = parsed
                                    metadata_parts.append("Manifest file: " + item.filename)
                            except (ValueError, UnicodeDecodeError):
                                continue
                        elif base in instruction_names or base in ("readme.md", "instructions.txt"):
                            try:
                                content = archive.read(item).decode("utf-8-sig").strip()
                            except UnicodeDecodeError:
                                continue
                            if content:
                                package_instructions.append("File: " + item.filename + "\n" + content[:20000])

                    archive.close()
                except (zipfile.BadZipFile, OSError, RuntimeError, ValueError):
                    return _page("Could not read this ZIP. Upload a valid plugin package.", True), 400
                if manifest is None and not package_instructions and not instructions and not name:
                    return _page("No supported plugin manifest or instruction file was found in the ZIP.", True), 400

            elif filename.endswith(".json"):
                try:
                    manifest = json.loads(raw.decode("utf-8-sig"))
                except (ValueError, UnicodeDecodeError):
                    return _page("Could not parse plugin manifest JSON.", True), 400
                if not isinstance(manifest, dict):
                    return _page("Plugin manifest must be a JSON object.", True), 400
            else:
                return _page("Upload a .zip package or .json manifest.", True), 400

            if manifest is not None:
                info = manifest.get("info", {}) if isinstance(manifest.get("info", {}), dict) else {}
                name = name or str(info.get("title") or manifest.get("name") or manifest.get("title") or upload.filename)
                description = str(info.get("description") or manifest.get("description") or "")
                if description:
                    metadata_parts.append("Description: " + description)
                # Keep metadata useful but do not imply it enables or runs tools.
                metadata_parts.append("Manifest metadata (reference only):\n" + json.dumps(manifest, ensure_ascii=False)[:30000])

            if package_instructions:
                metadata_parts.extend(package_instructions)
            if metadata_parts:
                imported_text = "Imported plugin: " + (name or "Imported plugin") + "\n" + "\n\n".join(metadata_parts)
                instructions = (instructions + "\n\n" if instructions else "") + imported_text

        if not instructions and not name:
            return _page("Choose a plugin ZIP/manifest or enter plugin instructions.", True), 400
        _save({"plugin_name": name or "Imported plugin", "plugin_instructions": instructions})
        return _page("Plugin package loaded. Instructions and manifest metadata saved; external tool/API execution is not enabled by importing a ZIP.")
    @app.get("/admin/chat")
    def admin_chat():
        user = _admin()
        if not user:
            return redirect("/admin")
        if user["must_change"]:
            return _page("Change your default password first.", True), 403

        db = _connect()
        try:
            chats = db.execute(
                "SELECT conversation_id, title, owner, updated_at FROM chats ORDER BY updated_at DESC"
            ).fetchall()
            selected_id = request.args.get("conversation_id", "").strip()
            selected = next((chat for chat in chats if chat["conversation_id"] == selected_id), None)
            if selected is None and chats:
                selected = chats[0]
            messages = []
            if selected is not None:
                messages = db.execute(
                    "SELECT role, content, created_at FROM messages WHERE conversation_id=? ORDER BY id ASC",
                    (selected["conversation_id"],),
                ).fetchall()
        finally:
            db.close()

        viewer = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Pupii Chat History</title><style>
        :root{color-scheme:dark;--bg:#101019;--panel:#191925;--line:#303044;--text:#f4f1fa;--muted:#aaa5bd;--pink:#f07bbd;--purple:#a58bfa}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at top right,#342044 0,transparent 45%),var(--bg);color:var(--text);font:15px system-ui,-apple-system,sans-serif}main{max-width:1100px;margin:auto;padding:24px 14px 50px}a{color:#f5a7d2}.layout{display:grid;grid-template-columns:minmax(220px,300px) minmax(0,1fr);gap:16px}.card{background:#191925ed;border:1px solid var(--line);border-radius:16px;padding:16px;min-width:0}.muted{color:var(--muted)}.chat-list{display:grid;gap:8px;margin-top:14px}.chat-link{display:block;padding:11px;border:1px solid var(--line);border-radius:10px;text-decoration:none;overflow-wrap:anywhere}.chat-link.active{border-color:var(--pink);background:#30263a}.messages{display:flex;flex-direction:column;gap:12px;margin-top:18px}.message{white-space:pre-wrap;overflow-wrap:anywhere;padding:13px 15px;border-radius:14px;max-width:95%;background:#242438;border:1px solid var(--line)}.message.user{align-self:flex-end;background:#38253d;border-color:#69405e}.message.assistant{align-self:flex-start}.role{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:6px}.time{font-size:11px;color:var(--muted);margin-top:8px}.top{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:18px}button{border:0;border-radius:9px;padding:10px 13px;background:linear-gradient(110deg,var(--pink),var(--purple));font-weight:700;cursor:pointer}@media(max-width:680px){.layout{grid-template-columns:1fr}.message{max-width:100%}}</style></head><body><main><div class="top"><div><h1 style="margin:0">Pupii Chat History</h1><p class="muted">Read-only view of saved conversations.</p></div><a href="/admin">← Back to server panel</a></div><div class="layout"><aside class="card"><h2 style="margin-top:0">Conversations</h2>{% if chats %}<nav class="chat-list">{% for chat in chats %}<a class="chat-link {{'active' if selected and chat.conversation_id==selected.conversation_id else ''}}" href="/admin/chat?conversation_id={{chat.conversation_id|urlencode}}"><strong>{{chat.title}}</strong> <span class="muted">{{chat.owner or 'unassigned'}}</span><div class="muted" style="font-size:12px;margin-top:5px">{{chat.updated_at|datetime_display}}</div><div class="muted" style="font-size:11px;margin-top:5px">{{chat.conversation_id}}</div></a>{% endfor %}</nav>{% else %}<p class="muted">No conversations saved yet.</p>{% endif %}</aside><section class="card"><h2 style="margin-top:0">{{selected.title if selected else 'No conversation selected'}}</h2>{% if selected %}<p class="muted" style="font-size:12px">Conversation ID: {{selected.conversation_id}}</p>{% if messages %}<div class="messages">{% for message in messages %}<article class="message {{message.role}}"><div class="role">{{message.role}}</div><div>{{message.content}}</div><div class="time">{{message.created_at|datetime_display}}</div></article>{% endfor %}</div>{% else %}<p class="muted">This conversation has no messages yet.</p>{% endif %}{% else %}<p class="muted">Send a message from the app to create a conversation.</p>{% endif %}</section></div></main></body></html>"""
        def datetime_display(value):
            try:
                return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(int(value)))
            except (TypeError, ValueError, OverflowError):
                return str(value)
        from flask import render_template_string
        app.jinja_env.filters["datetime_display"] = datetime_display
        return render_template_string(viewer, chats=chats, selected=selected, messages=messages)

    @app.get("/admin/errors")
    def admin_errors():
        user = _admin()
        if not user:
            return redirect("/admin")
        if user["must_change"]:
            return _page("Change your default password first.", True), 403

        try:
            with ERROR_LOG_PATH.open("r", encoding="utf-8", errors="replace") as log_file:
                lines = log_file.readlines()[-300:]
            log_text = "".join(lines).strip() or "The error log exists but contains no entries yet."
            log_available = True
        except FileNotFoundError:
            log_text = "No error log has been created yet. Errors and warnings will appear here after the server logs them."
            log_available = False
        except OSError as exc:
            log_text = "Could not read the error log: " + type(exc).__name__ + ": " + str(exc)
            log_available = False

        viewer = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Pupii Error Log</title><style>
        :root{color-scheme:dark;--bg:#101019;--panel:#191925;--line:#303044;--text:#f4f1fa;--muted:#aaa5bd;--pink:#f07bbd;--purple:#a58bfa}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at top right,#342044 0,transparent 45%),var(--bg);color:var(--text);font:15px system-ui,-apple-system,sans-serif}main{max-width:1200px;margin:auto;padding:24px 14px 50px}.top{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}.muted{color:var(--muted)}a{color:#f5a7d2}.card{background:#191925ed;border:1px solid var(--line);border-radius:16px;padding:16px;margin-top:18px}pre{white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word;background:#0b0b12;border:1px solid var(--line);border-radius:10px;padding:14px;max-height:70vh;overflow:auto;font:12px/1.55 ui-monospace,SFMono-Regular,Consolas,monospace}button{border:0;border-radius:9px;padding:10px 13px;background:linear-gradient(110deg,var(--pink),var(--purple));font-weight:700;cursor:pointer}</style></head><body><main><div class="top"><div><h1 style="margin:0">Pupii Error Log</h1><p class="muted">Showing the latest 300 log lines. The file rotates automatically to limit disk use.</p></div><a href="/admin">← Back to server panel</a></div><section class="card"><p class="muted">Log file: {{log_path}} · {% if available %}Log readable{% else %}Log not available yet{% endif %}</p><pre>{{log_text}}</pre><button onclick="location.reload()">Refresh log</button></section></main></body></html>"""
        return render_template_string(
            viewer, log_text=log_text, log_path=str(ERROR_LOG_PATH),
            available=log_available
        )



    # Local GGUF dashboard. All control routes are protected by the existing admin session.
    def _docs_admin():
        user = _admin()
        if user is None:
            return None, (jsonify({"ok": False, "error": "Administrator sign-in required."}), 401)
        if user["must_change"]:
            return None, (jsonify({"ok": False, "error": "Change the default administrator password first."}), 403)
        return user, None

    def _docs_origin_ok():
        origin = request.headers.get("Origin", "")
        return not origin or urlsplit(origin).netloc == request.host

    @app.get("/docs")
    def local_docs_page():
        user = _admin()
        if user is None or user["must_change"]:
            return redirect("/admin")
        return send_from_directory(str(APP_DIR.parent / "docs"), "studio.html")

    @app.get("/docs/api/status")
    def local_docs_status():
        user, error = _docs_admin()
        if error:
            return error
        import importlib.util
        from app import _LOCAL_MODEL_CACHE
        settings = _settings()
        try:
            runtime_available = importlib.util.find_spec("llama_cpp") is not None
        except (ImportError, ValueError):
            runtime_available = False
        instance = _LOCAL_MODEL_CACHE.get("instance")
        selected_model = settings.get("model", "") if settings.get("module") == "local" else ""
        model_error = str(_LOCAL_MODEL_CACHE.get("last_error") or "")
        if settings.get("module") == "local" and selected_model and selected_model not in list_local_models():
            model_error = f"Selected GGUF file is missing from {MODULE_DIR}."
        elif settings.get("module") == "local" and not selected_model:
            model_error = f"No GGUF model is selected. Add a .gguf file to {MODULE_DIR}, then refresh the model list."
        return jsonify({
            "ok": True,
            "runtime_available": runtime_available,
            "hosted_on_railway": on_railway(),
            "module_dir": str(MODULE_DIR),
            "selected_model": selected_model,
            "module": settings["module"],
            "active_provider": "Local GGUF" if settings.get("module") == "local" else settings.get("module", "invalid"),
            "model_error": model_error,
            "available_models": list_local_models(),
            "loaded_model": Path(_LOCAL_MODEL_CACHE.get("path") or "").name if instance else "",
            "model_loaded": instance is not None,
            "plugin_name": settings["plugin_name"],
            "plugin_instructions": settings["plugin_instructions"],
            "plugin_instruction_chars": len(settings["plugin_instructions"]),
        })

    @app.post("/docs/api/upload")
    def local_docs_upload():
        user, error = _docs_admin()
        if error:
            return error
        if not _docs_origin_ok():
            return jsonify({"ok": False, "error": "Cross-origin request rejected."}), 403
        uploaded = request.files.get("model")
        if uploaded is None or not uploaded.filename:
            return jsonify({"ok": False, "error": "Choose a GGUF model file to upload."}), 400
        filename = secure_filename(Path(uploaded.filename).name)
        if not filename or Path(filename).suffix.lower() != ".gguf":
            return jsonify({"ok": False, "error": "Only .gguf model files are accepted."}), 400
        MODULE_DIR.mkdir(parents=True, exist_ok=True)
        destination = MODULE_DIR / filename
        if destination.exists():
            return jsonify({"ok": False, "error": "A file with that name already exists. Rename the upload or remove the old file first."}), 409
        temporary = MODULE_DIR / (".upload-" + secrets.token_hex(12) + ".tmp")
        try:
            uploaded.save(str(temporary))
            size = temporary.stat().st_size
            limit = int(os.environ.get("PUPII_MAX_GGUF_UPLOAD_BYTES", str(8 * 1024 * 1024 * 1024)))
            if size < 4 or size > limit:
                return jsonify({"ok": False, "error": f"Upload must be between 4 bytes and {limit} bytes."}), 413
            with temporary.open("rb") as model_file:
                if model_file.read(4) != b"GGUF":
                    return jsonify({"ok": False, "error": "The uploaded file does not have a valid GGUF file header."}), 400
            # Hard-link creation is atomic and will not overwrite an existing model.
            os.link(str(temporary), str(destination))
            _save({"module": "local", "base_url": "", "model": filename})
            return jsonify({"ok": True, "selected_model": filename, "size_bytes": size})
        except OSError as exc:
            app.logger.exception("Could not save uploaded GGUF model.")
            return jsonify({"ok": False, "error": f"Could not store model in {MODULE_DIR}: {str(exc)[:240]}"}), 500
        finally:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                app.logger.exception("Could not remove temporary GGUF upload.")

    @app.post("/docs/api/configure")
    def local_docs_configure():
        user, error = _docs_admin()
        if error:
            return error
        if not _docs_origin_ok():
            return jsonify({"ok": False, "error": "Cross-origin request rejected."}), 403
        body = _json_body()
        model = str(body.get("model", "")).strip()
        if model not in list_local_models():
            return jsonify({"ok": False, "error": "Choose an existing GGUF file from the configured model folder."}), 400
        _save({"module": "local", "base_url": "", "model": model})
        return jsonify({"ok": True, "selected_model": model})

    @app.post("/docs/api/plugin")
    def local_docs_plugin():
        user, error = _docs_admin()
        if error:
            return error
        if not _docs_origin_ok():
            return jsonify({"ok": False, "error": "Cross-origin request rejected."}), 403
        body = _json_body()
        name = str(body.get("name", "")).strip()[:120]
        instructions = str(body.get("instructions", "")).strip()
        if len(instructions) > 50000:
            return jsonify({"ok": False, "error": "Plugin instructions must be 50,000 characters or fewer."}), 413
        _save({"plugin_name": name, "plugin_instructions": instructions})
        return jsonify({
            "ok": True,
            "plugin_name": name,
            "plugin_instruction_chars": len(instructions),
            "message": "Plugin instructions saved and will be included in future chat prompts."
        })

    @app.post("/docs/api/start")
    def local_docs_start():
        user, error = _docs_admin()
        if error:
            return error
        if not _docs_origin_ok():
            return jsonify({"ok": False, "error": "Cross-origin request rejected."}), 403
        settings = _settings()
        if settings["module"] != "local" or settings["model"] not in list_local_models():
            return jsonify({"ok": False, "error": "Select an existing GGUF model first."}), 400
        try:
            from app import DEFAULT_SYSTEM_PROMPT, _local_reply
            system_prompt = (settings["system_prompt"] or DEFAULT_SYSTEM_PROMPT).strip()
            if settings["plugin_instructions"]:
                system_prompt += (
                    "\n\nImported plugin instructions (reference text only; no external tools are enabled):\n"
                    + settings["plugin_instructions"][:50000]
                )
            warmup = _local_reply([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "Reply with READY only."}
            ])
            return jsonify({
                "ok": True,
                "loaded_model": settings["model"],
                "warmup_reply": warmup[:240],
                "plugin_instructions_loaded": bool(settings["plugin_instructions"]),
                "message": "GGUF model loaded and test inference completed in this server worker."
            })
        except Exception as exc:
            app.logger.exception("Docs dashboard could not start local model.")
            return jsonify({"ok": False, "error": str(exc)[:500]}), 502

    @app.post("/docs/api/stop")
    def local_docs_stop():
        user, error = _docs_admin()
        if error:
            return error
        if not _docs_origin_ok():
            return jsonify({"ok": False, "error": "Cross-origin request rejected."}), 403
        from app import _LOCAL_MODEL_CACHE, _LOCAL_MODEL_LOCK, _LOCAL_SYSTEM_TOKEN_CACHE
        with _LOCAL_MODEL_LOCK:
            instance = _LOCAL_MODEL_CACHE.get("instance")
            if instance is not None:
                close = getattr(instance, "close", None)
                if callable(close):
                    try:
                        close()
                    except Exception:
                        app.logger.exception("Could not close the local llama.cpp instance cleanly.")
            _LOCAL_MODEL_CACHE.update(path=None, mtime=None, size=None, instance=None)
            _LOCAL_SYSTEM_TOKEN_CACHE.update(instance=None, content=None, tokens=None)
        return jsonify({"ok": True, "message": "Local model unloaded from this worker."})


    _sync_bootstrap_admin()
