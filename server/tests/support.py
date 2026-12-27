"""Shared test setup. Import before app so the environment is in place."""
import os
import tempfile

SETUP_PASSWORD = "setup-Only-password-91"
NEW_PASSWORD = "a-new-long-test-password"
API_KEY = "test-key-alice-0123456789abcdef0123456789"
BOB_KEY = "test-key-bob-0123456789abcdef012345678901"
AUTH = {"Authorization": "Bearer " + API_KEY}

os.environ.setdefault("PUPII_DATA_DIR", tempfile.mkdtemp(prefix="pupii-test-"))
os.environ["PUPII_ADMIN_PASSWORD"] = SETUP_PASSWORD
os.environ["PUPII_API_KEYS"] = "alice:%s,bob:%s" % (API_KEY, BOB_KEY)
os.environ.pop("RAILWAY_ENVIRONMENT_ID", None)


def reset_state(claimed=False):
    """Unclaimed admin (or claimed with NEW_PASSWORD), no sessions, no counters."""
    import security
    import webpanel
    db = webpanel._connect()
    try:
        db.execute("DELETE FROM admin_users")
        db.execute("INSERT INTO admin_users(username,password_hash,must_change) VALUES('admin',?,?)",
                   (webpanel._hash(NEW_PASSWORD) if claimed else "!", 0 if claimed else 1))
        db.execute("DELETE FROM admin_sessions")
        db.execute("DELETE FROM web_settings")
        db.commit()
    finally:
        db.close()
    db = security._connect()
    try:
        db.execute("DELETE FROM rate_hits")
        db.execute("DELETE FROM login_attempts")
    finally:
        db.close()
