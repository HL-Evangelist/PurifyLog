"""Sign-in for shared PurifyLog servers (module "server").

- Accounts belong to people (who are identified by ORCID iD or Google Scholar). Roles: admin, member, readonly.
- Passwords are stored as scrypt hashes; sessions as SHA-256 hashes of a random token kept in an HttpOnly cookie.
- Repeated wrong passwords lock the account for a while.
- Sign in with ORCID (OAuth, scope /authenticate) when the server has a public HTTPS address and an ORCID client.
- Every sign-in, failure and sign-out is logged in auth_events.

The person signed in is the author of every change (db.set_actor), replacing the "who is working" choice
of the single-computer editions.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

import db

ROLES = ("admin", "member", "readonly")
ROLE_HELP = {"admin": "Everything, including accounts, lab settings, imports and full backups.",
             "member": "Create, edit and delete records; no accounts, lab settings or full backups.",
             "readonly": "Look and export only; cannot change anything."}
COOKIE = "purifylog_session"
OAUTH_COOKIE = "purifylog_oauth"
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id INTEGER NOT NULL UNIQUE REFERENCES people(id),
    username TEXT UNIQUE,
    password_hash TEXT,
    role TEXT NOT NULL DEFAULT 'member' CHECK (role IN ('admin','member','readonly')),
    active INTEGER NOT NULL DEFAULT 1,
    must_change_password INTEGER NOT NULL DEFAULT 0,
    failed_count INTEGER NOT NULL DEFAULT 0,
    locked_until TEXT,
    last_login_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    method TEXT NOT NULL,
    ip TEXT
);
CREATE INDEX IF NOT EXISTS idx_sessions_account ON sessions(account_id);
CREATE TABLE IF NOT EXISTS auth_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    account_id INTEGER,
    username TEXT,
    event TEXT NOT NULL,
    method TEXT,
    ip TEXT,
    detail TEXT
);
"""

_oauth_states: dict[str, tuple[float, str]] = {}
_ip_failures: dict[str, list[float]] = {}
_lock = threading.Lock()


class AuthError(ValueError):
    """Sign-in problem: shown to the user, answered with 401."""


class Forbidden(PermissionError):
    """Signed in, but the role does not allow this: answered with 403."""


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _iso(t: datetime) -> str:
    return t.isoformat().replace("+00:00", "Z")


def _parse(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def init() -> None:
    with db.connect() as con:
        con.executescript(SCHEMA)
        con.commit()


# ---------------------------------------------------------------- passwords
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32, maxmem=64 * 1024 * 1024)
    return "scrypt${}${}${}${}${}".format(SCRYPT_N, SCRYPT_R, SCRYPT_P, base64.b64encode(salt).decode(), base64.b64encode(digest).decode())


def verify_password(password: str, stored: str | None) -> bool:
    if not stored or not stored.startswith("scrypt$"):
        return False
    _, n, r, p, salt, digest = stored.split("$")
    test = hashlib.scrypt(password.encode("utf-8"), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p),
                          dklen=len(base64.b64decode(digest)), maxmem=64 * 1024 * 1024)
    return hmac.compare_digest(test, base64.b64decode(digest))


def check_new_password(password: str, cfg) -> None:
    if len(password or "") < cfg.min_password_length:
        raise ValueError(f"Passwords need at least {cfg.min_password_length} characters (a short sentence is easiest to remember).")
    if password.lower() in ("password123", "purifylog123", "1234567890", "qwertyuiop"):
        raise ValueError("Choose a less common password.")


# ---------------------------------------------------------------- accounts
def _account_row(con, where: str, args) -> dict | None:
    row = con.execute(f"""SELECT a.*, p.display_name, p.uid AS person_uid, p.orcid, p.active AS person_active
                           FROM accounts a JOIN people p ON p.id=a.person_id WHERE {where}""", args).fetchone()
    return dict(row) if row else None


def public_account(a: dict) -> dict:
    return {"id": a["id"], "person_id": a["person_id"], "person_uid": a["person_uid"], "display_name": a["display_name"],
            "orcid": a["orcid"], "username": a["username"], "role": a["role"], "active": bool(a["active"]),
            "has_password": bool(a["password_hash"]), "must_change_password": bool(a["must_change_password"]),
            "last_login_at": a["last_login_at"], "locked_until": a["locked_until"]}


def account_count() -> int:
    with db.connect() as con:
        return con.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]


def list_accounts() -> list[dict]:
    with db.connect() as con:
        rows = con.execute("""SELECT a.*, p.display_name, p.uid AS person_uid, p.orcid, p.active AS person_active
                              FROM accounts a JOIN people p ON p.id=a.person_id ORDER BY p.display_name""").fetchall()
        return [public_account(dict(r)) for r in rows]


def create_account(data: dict, cfg) -> dict:
    person_id = int(data.get("person_id") or 0)
    role = data.get("role") or "member"
    if role not in ROLES:
        raise ValueError(f"Role must be one of {', '.join(ROLES)}")
    username = (data.get("username") or "").strip().lower() or None
    password = data.get("password") or ""
    if username and not all(c.isalnum() or c in "._-@" for c in username):
        raise ValueError("Usernames may contain letters, digits and . _ - @")
    if password:
        check_new_password(password, cfg)
    if not password and not cfg.orcid_enabled and not cfg.oidc_enabled:
        raise ValueError("Give a password: no ORCID or institutional sign-in is configured on this server.")
    if password and not username:
        raise ValueError("An account with a password needs a username.")
    with db.transaction() as con:
        person = con.execute("SELECT id, active FROM people WHERE id=?", (person_id,)).fetchone()
        if not person or not person["active"]:
            raise ValueError("Choose an active person (add them on the People page first).")
        if con.execute("SELECT 1 FROM accounts WHERE person_id=?", (person_id,)).fetchone():
            raise ValueError("This person already has an account.")
        if username and con.execute("SELECT 1 FROM accounts WHERE username=?", (username,)).fetchone():
            raise ValueError(f"The username {username} is taken.")
        now = _iso(_now())
        cur = con.execute("""INSERT INTO accounts(person_id, username, password_hash, role, must_change_password, created_at, updated_at)
                             VALUES(?,?,?,?,?,?,?)""",
                          (person_id, username, hash_password(password) if password else None, role,
                           1 if password and data.get("temporary", True) else 0, now, now))
        return public_account(_account_row(con, "a.id=?", (cur.lastrowid,)))


def update_account(account_id: int, data: dict, cfg, acting: dict | None = None) -> dict:
    with db.transaction() as con:
        a = _account_row(con, "a.id=?", (account_id,))
        if not a:
            raise ValueError("Account not found")
        role = data.get("role", a["role"])
        active = int(bool(data.get("active", a["active"])))
        if role not in ROLES:
            raise ValueError(f"Role must be one of {', '.join(ROLES)}")
        if a["role"] == "admin" and (role != "admin" or not active):
            others = con.execute("SELECT COUNT(*) FROM accounts WHERE role='admin' AND active=1 AND id<>?", (account_id,)).fetchone()[0]
            if not others:
                raise ValueError("Keep at least one active administrator.")
        sets, args = ["role=?", "active=?", "updated_at=?"], [role, active, _iso(_now())]
        if data.get("password"):
            check_new_password(data["password"], cfg)
            sets += ["password_hash=?", "must_change_password=?", "failed_count=0", "locked_until=NULL"]
            args += [hash_password(data["password"]), 1 if data.get("temporary", True) else 0]
        if data.get("unlock"):
            sets += ["failed_count=0", "locked_until=NULL"]
        if "username" in data:
            u = (data.get("username") or "").strip().lower() or None
            if u and con.execute("SELECT 1 FROM accounts WHERE username=? AND id<>?", (u, account_id)).fetchone():
                raise ValueError(f"The username {u} is taken.")
            sets.append("username=?")
            args.append(u)
        con.execute(f"UPDATE accounts SET {', '.join(sets)} WHERE id=?", (*args, account_id))
        if not active or data.get("password"):
            con.execute("DELETE FROM sessions WHERE account_id=?", (account_id,))   # signs them out everywhere
        _event(con, a["id"], a["username"], "account changed", None, None,
               f"by {acting['username'] or acting['display_name']}" if acting else None)
        return public_account(_account_row(con, "a.id=?", (account_id,)))


def change_own_password(account: dict, current: str, new: str, cfg) -> None:
    with db.transaction() as con:
        a = _account_row(con, "a.id=?", (account["id"],))
        if a["password_hash"] and not verify_password(current or "", a["password_hash"]):
            raise AuthError("The current password is not right.")
        check_new_password(new, cfg)
        con.execute("UPDATE accounts SET password_hash=?, must_change_password=0, updated_at=? WHERE id=?",
                    (hash_password(new), _iso(_now()), a["id"]))
        _event(con, a["id"], a["username"], "password changed", "password", None, None)


def setup_first_admin(data: dict, cfg) -> dict:
    """First start of a shared server: the first person and administrator, only while there are no accounts."""
    if account_count():
        raise Forbidden("This server already has accounts. Ask an administrator.")
    person = data.get("person") or {}
    with db.connect() as con:
        existing = None
        if person.get("id"):
            existing = con.execute("SELECT id FROM people WHERE id=? AND active=1", (int(person["id"]),)).fetchone()
    if existing:
        person_id = existing["id"]
    else:
        person_id = db.create_person({**person, "check_orcid": False})["id"]
    return create_account({"person_id": person_id, "username": data.get("username"), "password": data.get("password"),
                           "role": "admin", "temporary": False}, cfg)


# ---------------------------------------------------------------- sessions
def _event(con, account_id, username, event, method, ip, detail):
    con.execute("INSERT INTO auth_events(at, account_id, username, event, method, ip, detail) VALUES(?,?,?,?,?,?,?)",
                (_iso(_now()), account_id, username, event, method, ip, detail))


def _new_session(con, account: dict, method: str, ip: str | None, cfg) -> str:
    token = secrets.token_urlsafe(32)
    now = _now()
    con.execute("INSERT INTO sessions(token_hash, account_id, created_at, expires_at, last_seen_at, method, ip) VALUES(?,?,?,?,?,?,?)",
                (hashlib.sha256(token.encode()).hexdigest(), account["id"], _iso(now), _iso(now + timedelta(hours=cfg.session_hours)),
                 _iso(now), method, ip))
    con.execute("UPDATE accounts SET last_login_at=?, failed_count=0, locked_until=NULL WHERE id=?", (_iso(now), account["id"]))
    con.execute("DELETE FROM sessions WHERE expires_at < ?", (_iso(now),))
    _event(con, account["id"], account["username"], "signed in", method, ip, None)
    return token


def _too_many_from(ip: str | None, cfg) -> bool:
    if not ip:
        return False
    with _lock:
        recent = [t for t in _ip_failures.get(ip, []) if t > time.time() - cfg.lockout_minutes * 60]
        _ip_failures[ip] = recent
        return len(recent) >= cfg.max_failed_logins * 4


def login(username: str, password: str, ip: str | None, cfg) -> tuple[str, dict]:
    username = (username or "").strip().lower()
    if _too_many_from(ip, cfg):
        raise AuthError("Too many failed sign-ins from this computer. Wait a few minutes.")
    error = None
    with db.transaction() as con:          # failures are written too, so the error is raised after the commit
        a = _account_row(con, "a.username=?", (username,)) if username else None
        now = _now()
        if a and a["locked_until"] and _parse(a["locked_until"]) > now:
            _event(con, a["id"], username, "sign-in refused: locked", "password", ip, None)
            error = f"Too many wrong passwords. This account is locked until {a['locked_until'][11:16]} UTC, or until an administrator unlocks it."
        elif not a or not a["active"] or not a["person_active"] or not verify_password(password or "", a["password_hash"]):
            with _lock:
                _ip_failures.setdefault(ip or "", []).append(time.time())
            if a:
                failed = a["failed_count"] + 1
                locked = _iso(now + timedelta(minutes=cfg.lockout_minutes)) if failed >= cfg.max_failed_logins else None
                con.execute("UPDATE accounts SET failed_count=?, locked_until=? WHERE id=?", (failed, locked, a["id"]))
            _event(con, a["id"] if a else None, username, "sign-in failed", "password", ip, None)
            error = "Wrong username or password."
        else:
            token = _new_session(con, a, "password", ip, cfg)
    if error:
        raise AuthError(error)
    return token, public_account(a)


def login_by_identity(kind: str, value: str, ip: str | None, cfg, method: str) -> tuple[str, dict]:
    """ORCID or institutional sign-in: find the account of the active person with this ORCID iD or email."""
    column = {"orcid": "p.orcid", "email": "lower(p.email)"}[kind]
    value = value.strip().lower() if kind == "email" else value.strip()
    error = None
    with db.transaction() as con:
        a = _account_row(con, f"{column}=?", (value,))
        if not a or not a["active"] or not a["person_active"]:
            _event(con, a["id"] if a else None, None, "sign-in refused: no account", method, ip, f"{kind} {value}")
            error = f"No active PurifyLog account for this {'ORCID iD' if kind == 'orcid' else 'email address'} ({value}). Ask an administrator to create one."
        else:
            token = _new_session(con, a, method, ip, cfg)
    if error:
        raise AuthError(error)
    return token, public_account(a)


def session(token: str | None, cfg) -> dict | None:
    if not token:
        return None
    h = hashlib.sha256(token.encode()).hexdigest()
    with db.connect() as con:
        row = con.execute("SELECT * FROM sessions WHERE token_hash=?", (h,)).fetchone()
        if not row:
            return None
        now = _now()
        if _parse(row["expires_at"]) < now:
            con.execute("DELETE FROM sessions WHERE token_hash=?", (h,))
            con.commit()
            return None
        a = _account_row(con, "a.id=?", (row["account_id"],))
        if not a or not a["active"] or not a["person_active"]:
            return None
        if (now - _parse(row["last_seen_at"])).total_seconds() > 300:   # sliding expiry, written at most every 5 minutes
            con.execute("UPDATE sessions SET last_seen_at=?, expires_at=? WHERE token_hash=?",
                        (_iso(now), _iso(now + timedelta(hours=cfg.session_hours)), h))
            con.commit()
        return public_account(a)


def logout(token: str | None, ip: str | None = None) -> None:
    if not token:
        return
    h = hashlib.sha256(token.encode()).hexdigest()
    with db.transaction() as con:
        row = con.execute("SELECT account_id FROM sessions WHERE token_hash=?", (h,)).fetchone()
        con.execute("DELETE FROM sessions WHERE token_hash=?", (h,))
        if row:
            _event(con, row["account_id"], None, "signed out", None, ip, None)


def recent_events(limit: int = 200) -> list[dict]:
    with db.connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM auth_events ORDER BY id DESC LIMIT ?", (limit,))]


def cookie(token: str, cfg, max_age: int | None = None, name: str = COOKIE) -> str:
    parts = [f"{name}={token}", "Path=/", "HttpOnly", "SameSite=Lax"]
    if cfg.https:
        parts.append("Secure")
    parts.append(f"Max-Age={int(cfg.session_hours * 3600) if max_age is None else max_age}")
    return "; ".join(parts)


def read_cookie(header: str | None, name: str = COOKIE) -> str | None:
    for part in (header or "").split(";"):
        k, _, v = part.strip().partition("=")
        if k == name and v:
            return v
    return None


# ---------------------------------------------------------------- permissions
ADMIN_ONLY = {("POST", "/api/settings"), ("POST", "/api/demo"), ("POST", "/api/import-json"), ("POST", "/api/people"),
              ("GET", "/api/database-backup"), ("GET", "/api/full-backup"), ("GET", "/api/accounts"), ("POST", "/api/accounts"),
              ("GET", "/api/auth-events"), ("POST", "/api/lab-inventory/apply")}
ADMIN_PREFIXES = (("PUT", "/api/people/"), ("PUT", "/api/accounts/"), ("POST", "/api/people/"))
ALWAYS = {("POST", "/api/logout"), ("POST", "/api/password"), ("GET", "/api/session")}
READ_ONLY_POSTS = {"/api/sequence-search", "/api/sequence-properties", "/api/buffer-parse", "/api/orcid-lookup", "/api/labels",
                   "/api/excel-import/preview", "/api/lab-inventory/preview", "/api/reports/preview",
                   "/api/plan/preview"}


def authorize(account: dict, method: str, path: str) -> None:
    if (method, path) in ALWAYS:
        return
    role = account["role"]
    admin_only = (method, path) in ADMIN_ONLY or any(method == m and path.startswith(p) for m, p in ADMIN_PREFIXES)
    if admin_only and role != "admin":
        raise Forbidden("Only an administrator can do this.")
    if role == "readonly" and method != "GET" and path not in READ_ONLY_POSTS:
        raise Forbidden("Your account can look but not change anything. Ask an administrator for member access.")
    if account.get("must_change_password") and method != "GET":
        raise Forbidden("Choose a new password first (your account has a temporary one).")


# ---------------------------------------------------------------- ORCID sign-in (OAuth 2, scope /authenticate)
def _remember_state(kind: str) -> str:
    state = secrets.token_urlsafe(24)
    with _lock:
        now = time.time()
        for k in [k for k, (t, _) in _oauth_states.items() if t < now - 600]:
            _oauth_states.pop(k, None)
        _oauth_states[state] = (now, kind)
    return state


def take_state(state: str | None, cookie_value: str | None, kind: str) -> None:
    """The state returned by the provider must be one we issued, recently, to this browser."""
    with _lock:
        entry = _oauth_states.pop(state or "", None)
    if not entry or entry[1] != kind or not cookie_value or not hmac.compare_digest(cookie_value, state or "") or entry[0] < time.time() - 600:
        raise AuthError("This sign-in link has expired or did not start here. Try again.")


def orcid_start(cfg) -> tuple[str, str]:
    if not cfg.orcid_enabled:
        raise AuthError("Sign in with ORCID is not configured on this server.")
    state = _remember_state("orcid")
    q = urllib.parse.urlencode({"client_id": cfg.orcid_client_id, "response_type": "code", "scope": "/authenticate",
                                "redirect_uri": f"{cfg.public_url}/auth/orcid/callback", "state": state})
    return f"{cfg.orcid_base}/oauth/authorize?{q}", state


def _post_form(url: str, fields: dict, timeout: float = 15) -> dict:
    req = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode(), method="POST",
                                 headers={"Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def orcid_finish(code: str, cfg) -> str:
    """Exchange the code for the ORCID iD of the person who signed in (direct TLS call to ORCID)."""
    if not code:
        raise AuthError("ORCID did not return a sign-in code.")
    try:
        data = _post_form(f"{cfg.orcid_base}/oauth/token", {"client_id": cfg.orcid_client_id, "client_secret": cfg.orcid_client_secret,
                                                           "grant_type": "authorization_code", "code": code,
                                                           "redirect_uri": f"{cfg.public_url}/auth/orcid/callback"})
    except Exception as exc:
        raise AuthError(f"ORCID sign-in could not be completed: {exc}") from exc
    orcid = data.get("orcid")
    if not orcid:
        raise AuthError("ORCID did not return an ORCID iD.")
    return orcid
