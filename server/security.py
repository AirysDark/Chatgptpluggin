"""Shared security helpers: API keys, password strength, rate limits and lockouts.

All secrets are read from environment variables. Counters live in SQLite so they
apply across Gunicorn threads/workers and survive restarts.
"""
from __future__ import annotations

import hmac
import ipaddress
import math
import os
import sqlite3
import time
from pathlib import Path

from flask import request

DATA_DIR = Path(os.environ.get("PUPII_DATA_DIR", str(Path(__file__).resolve().parent / "instance"))).expanduser()
DB_PATH = Path(os.environ.get("PUPII_DB_PATH", str(DATA_DIR / "pupii.sqlite3"))).expanduser()

MIN_PASSWORD_CHARS = 12
MIN_API_KEY_CHARS = 32
_WEAK_PASSWORDS = {
    "adminadminadmin", "administrator", "password1234", "passwordpassword",
    "123456789012", "qwertyuiopas", "changemechangeme",
    "replace-with-a-long-random-password",
}


def on_railway():
    return bool(os.environ.get("RAILWAY_ENVIRONMENT_ID"))


def model_dir(app_dir):
    """Folder holding GGUF files. On Railway it lives on the volume so uploads survive deploys."""
    configured = os.environ.get("PUPII_MODULE_DIR", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    return ((DATA_DIR if on_railway() else app_dir) / "module").resolve()


def env_int(name, default):
    """Positive integer setting; anything invalid keeps the safe default."""
    try:
        value = int(os.environ.get(name, ""))
    except ValueError:
        return default
    return value if value > 0 else default


def is_strong_password(password, username="admin"):
    lowered = password.casefold()
    return (
        len(password) >= MIN_PASSWORD_CHARS
        and len(set(password)) >= 5
        and lowered not in _WEAK_PASSWORDS
        and lowered != username.casefold()
    )


def api_keys():
    """Parse PUPII_API_KEYS ("user:key,user2:key2"), skipping short keys."""
    pairs = []
    for item in os.environ.get("PUPII_API_KEYS", "").replace("\n", ",").split(","):
        name, separator, key = item.strip().partition(":")
        name, key = name.strip().casefold(), key.strip()
        if separator and name and len(key) >= MIN_API_KEY_CHARS:
            pairs.append((name, key))
    return pairs


def presented_api_key():
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() == "bearer" and token.strip():
        return token.strip()
    return request.headers.get("X-API-Key", "").strip()


def user_for_api_key(token):
    """Return the user a key belongs to, or None. A key listed for two users is rejected."""
    supplied = token.encode("utf-8")
    matches = {name for name, key in api_keys() if hmac.compare_digest(supplied, key.encode("utf-8"))}
    return matches.pop() if len(matches) == 1 else None


def client_ip():
    """Caller address used for limits.

    Forwarding headers are only trusted when a proxy is known to set them:
    Railway's edge sets X-Real-IP. Elsewhere set PUPII_CLIENT_IP_HEADER.
    """
    header = os.environ.get("PUPII_CLIENT_IP_HEADER", "X-Real-IP" if on_railway() else "")
    candidate = request.headers.get(header, "").strip() if header else ""
    for value in (candidate, request.remote_addr or ""):
        try:
            address = ipaddress.ip_address(value)
        except ValueError:
            continue
        if address.version == 6:
            if address.ipv4_mapped:
                return str(address.ipv4_mapped)
            # One subscriber usually controls a whole /64.
            return str(ipaddress.ip_network(f"{address}/64", strict=False))
        return str(address)
    return "unknown"


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(str(DB_PATH), timeout=20, isolation_level=None)
    db.execute("CREATE TABLE IF NOT EXISTS rate_hits (bucket TEXT NOT NULL, ip TEXT NOT NULL, at REAL NOT NULL)")
    db.execute("CREATE INDEX IF NOT EXISTS rate_hits_lookup ON rate_hits(bucket, ip, at)")
    db.execute("CREATE TABLE IF NOT EXISTS login_attempts (bucket TEXT NOT NULL, ip TEXT NOT NULL, "
               "count INTEGER NOT NULL, window_start REAL NOT NULL, locked_until REAL NOT NULL, "
               "PRIMARY KEY (bucket, ip))")
    return db


def chat_retry_after():
    """Record a chat request; return 0 if allowed, else seconds to wait."""
    limit = env_int("PUPII_CHAT_RATE_LIMIT", 20)
    window = env_int("PUPII_CHAT_RATE_WINDOW_SECONDS", 60)
    ip, now = client_ip(), time.time()
    db = _connect()
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM rate_hits WHERE bucket='chat' AND at<=?", (now - window,))
        count, oldest = db.execute(
            "SELECT COUNT(*), MIN(at) FROM rate_hits WHERE bucket='chat' AND ip=?", (ip,)
        ).fetchone()
        wait = 0
        if count >= limit:
            wait = max(1, math.ceil(oldest + window - now))
        else:
            db.execute("INSERT INTO rate_hits(bucket, ip, at) VALUES('chat', ?, ?)", (ip, now))
        db.execute("COMMIT")
        return wait
    finally:
        db.close()


def login_retry_after(bucket):
    """Count a login attempt *before* the password check; return seconds locked out, or 0.

    Counting first means parallel guesses cannot slip past the limit.
    """
    maximum = env_int("PUPII_LOGIN_MAX_ATTEMPTS", 5)
    window = env_int("PUPII_LOGIN_WINDOW_SECONDS", 900)
    lockout = env_int("PUPII_LOGIN_LOCKOUT_SECONDS", 900)
    ip, now = client_ip(), time.time()
    db = _connect()
    try:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT count, window_start, locked_until FROM login_attempts WHERE bucket=? AND ip=?",
            (bucket, ip),
        ).fetchone()
        count, start, locked_until = row or (0, now, 0)
        if locked_until > now:
            db.execute("COMMIT")
            return max(1, math.ceil(locked_until - now))
        if locked_until or now - start >= window:
            count, start = 0, now
        count += 1
        locked_until = now + lockout if count >= maximum else 0
        db.execute(
            "INSERT OR REPLACE INTO login_attempts(bucket, ip, count, window_start, locked_until) "
            "VALUES(?,?,?,?,?)", (bucket, ip, count, start, locked_until),
        )
        db.execute("COMMIT")
        return 0
    finally:
        db.close()


def login_succeeded(bucket):
    db = _connect()
    try:
        db.execute("DELETE FROM login_attempts WHERE bucket=? AND ip=?", (bucket, client_ip()))
    finally:
        db.close()
