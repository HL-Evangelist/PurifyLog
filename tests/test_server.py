"""Shared server (module "server"): sign-in, roles, attribution, lockout, ORCID sign-in, host checks, HTTPS."""
import http.client
import json
import shutil
import ssl
import subprocess
import tempfile
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import app
import auth
import db
import editions
import reporting
import server_config

CARBERRY = "0000-0002-1825-0097"


class QuietHandler(app.Handler):
    def log_message(self, *args):
        pass


class MockOrcid(BaseHTTPRequestHandler):
    """Stands in for orcid.org's token endpoint."""
    orcid = CARBERRY
    seen = []

    def log_message(self, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        form = urllib.parse.parse_qs(self.rfile.read(length).decode())
        MockOrcid.seen.append(form)
        if form.get("code") != ["good-code"]:
            body = json.dumps({"error": "invalid_grant"}).encode()
            self.send_response(400)
        else:
            body = json.dumps({"access_token": "t", "token_type": "bearer", "orcid": MockOrcid.orcid, "name": "Josiah Carberry"}).encode()
            self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class ServerBase(unittest.TestCase):
    tls = False

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_server_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR, app.CONFIG
        folder = Path(self.tmp.name) / "data"
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        db.init_db()
        reporting.init_reporting()
        auth.init()
        auth._ip_failures.clear()
        self.cfg = server_config.ServerConfig(mode="server", host="127.0.0.1", min_password_length=10, max_failed_logins=3, lockout_minutes=10)
        app.CONFIG = self.cfg
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        self.port = self.server.server_port
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.errors = patch.object(app.traceback, "print_exc")
        self.errors.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.errors.stop()
        db.set_actor(None)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR, app.CONFIG = self.old
        self.tmp.cleanup()

    def call(self, path, method="GET", payload=None, cookie=None, host=None, headers=None, raw=False):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        h = {"Host": host or f"127.0.0.1:{self.port}"}
        if method != "GET":
            h.update({"X-PurifyLog-Client": "1", "Content-Type": "application/json", "Origin": f"http://{h['Host']}"})
        if cookie:
            h["Cookie"] = cookie
        h.update(headers or {})
        conn.request(method, path, body=json.dumps(payload or {}) if method != "GET" else None, headers=h)
        r = conn.getresponse()
        body = r.read()
        conn.close()
        try:
            value = body if raw else json.loads(body or b"null")
        except ValueError:
            value = body
        return r.status, value, r

    def login(self, username, password):
        status, body, r = self.call("/api/login", "POST", {"username": username, "password": password})
        cookie = (r.getheader("Set-Cookie") or "").split(";")[0]
        return status, body, cookie

    def make_admin(self):
        status, admin, _ = self.call("/api/setup", "POST", {"person": {"display_name": "Ana Admin", "orcid": CARBERRY},
                                                           "username": "ana", "password": "correct horse battery"})
        self.assertEqual(status, 201, admin)
        status, _, cookie = self.login("ana", "correct horse battery")
        self.assertEqual(status, 200)
        return admin, cookie

    def person(self, name, scholar):
        return db.create_person({"display_name": name, "google_scholar_id": scholar})


class SignInTests(ServerBase):
    def test_password_hashes(self):
        h = auth.hash_password("a long passphrase")
        self.assertTrue(h.startswith("scrypt$16384$8$1$"))
        self.assertTrue(auth.verify_password("a long passphrase", h))
        self.assertFalse(auth.verify_password("a long passphrasE", h))
        self.assertNotEqual(h, auth.hash_password("a long passphrase"))      # salted

    def test_everything_needs_sign_in_and_setup_happens_once(self):
        status, info, _ = self.call("/api/session")
        self.assertEqual((status, info["mode"], info["needs_setup"], info["setup_allowed"]), (200, "server", True, True))
        self.assertEqual(self.call("/api/bootstrap")[0], 401)
        self.assertEqual(self.call("/")[0], 200)                                      # the page itself loads (it shows the sign-in)
        _, cookie = self.make_admin()
        status, again, _ = self.call("/api/setup", "POST", {"person": {"display_name": "X", "google_scholar_id": "AbCdEfGhIjKl"}, "username": "x", "password": "another long one"})
        self.assertEqual(status, 403, again)
        status, boot, _ = self.call("/api/bootstrap", cookie=cookie)
        self.assertEqual(status, 200)
        self.assertEqual(boot["state"]["edition"]["key"], editions.current()["key"])
        status, info, _ = self.call("/api/session", cookie=cookie)
        self.assertEqual((info["account"]["username"], info["account"]["role"]), ("ana", "admin"))

    def test_changes_are_attributed_to_the_person_signed_in(self):
        _, cookie = self.make_admin()
        other = self.person("Bea Other", "AbCdEfGhIjKl")
        status, c, _ = self.call("/api/constructs", "POST", {"target_name": "Signed-in protein"}, cookie=cookie,
                                 headers={"X-PurifyLog-User": other["uid"]})           # the old header is ignored here
        self.assertEqual(status, 201, c)
        rec = next(x for x in db.state_payload()["constructs"] if x["id"] == c["id"])
        ana = next(p for p in db.state_payload()["people"] if p["display_name"] == "Ana Admin")
        self.assertEqual(rec["created_by"], ana["id"])

    def test_roles(self):
        _, admin = self.make_admin()
        member_p, reader_p = self.person("Mia Member", "AbCdEfGhIjK1"), self.person("Rui Reader", "AbCdEfGhIjK2")
        for p, user, role in ((member_p, "mia", "member"), (reader_p, "rui", "readonly")):
            status, acc, _ = self.call("/api/accounts", "POST", {"person_id": p["id"], "username": user, "password": "temporary pass 1", "role": role}, cookie=admin)
            self.assertEqual(status, 201, acc)
            self.assertTrue(acc["must_change_password"])
        _, _, mia = self.login("mia", "temporary pass 1")
        status, err, _ = self.call("/api/constructs", "POST", {"target_name": "too early"}, cookie=mia)
        self.assertEqual(status, 403)
        self.assertIn("new password", err["error"])
        self.assertEqual(self.call("/api/password", "POST", {"current": "temporary pass 1", "new": "mia's own passphrase"}, cookie=mia)[0], 200)
        self.assertEqual(self.call("/api/constructs", "POST", {"target_name": "by a member"}, cookie=mia)[0], 201)
        self.assertEqual(self.call("/api/settings", "POST", {"lab_name": "x"}, cookie=mia)[0], 403)
        self.assertEqual(self.call("/api/full-backup", cookie=mia)[0], 403)
        self.assertEqual(self.call("/api/accounts", cookie=mia)[0], 403)
        _, _, rui = self.login("rui", "temporary pass 1")
        self.call("/api/password", "POST", {"current": "temporary pass 1", "new": "rui reads only"}, cookie=rui)
        self.assertEqual(self.call("/api/bootstrap", cookie=rui)[0], 200)
        self.assertEqual(self.call("/api/sequence-properties", "POST", {"sequence": "MKV"}, cookie=rui)[0], 200)
        status, err, _ = self.call("/api/constructs", "POST", {"target_name": "nope"}, cookie=rui)
        self.assertEqual(status, 403)
        self.assertIn("look but not change", err["error"])
        self.assertEqual(self.call("/api/full-backup", cookie=admin, raw=True)[0], 200)
        if editions.has("lab"):   # readonly may print labels and download the tube list, not move tubes or log maintenance
            self.assertEqual(self.call("/api/labels", "POST", {"ids": [1], "format": "roll-38x13"}, cookie=rui)[0], 400)   # no such tube: allowed, then refused as data
            self.assertEqual(self.call("/api/tube-list", cookie=rui, raw=True)[0], 200)
            self.assertEqual(self.call("/api/maintenance", "POST", {"kind": "Service"}, cookie=rui)[0], 403)
            self.assertEqual(self.call("/api/sample-moves/batch", "POST", {"moves": []}, cookie=rui)[0], 403)
            self.assertEqual(self.call("/api/maintenance", "POST", {"kind": "Service"}, cookie=mia)[0], 400)    # member: allowed, then refused as data

    def test_daily_safety_copy_also_goes_to_the_second_folder(self):
        db.create_construct({"target_name": "something to copy"})          # empty databases are not copied
        with tempfile.TemporaryDirectory() as second, patch.dict("os.environ", {"PURIFYLOG_AUTO_SNAPSHOTS": "1"}):
            self.cfg.backup_copy_dir = str(Path(second) / "share")
            made = app.take_safety_copy()
            self.assertTrue(made and (Path(second) / "share" / made.name).exists())
            self.assertIsNone(app.take_safety_copy())                       # at most one a day

    def test_lockout_unlock_logout_disable(self):
        _, admin = self.make_admin()
        p = self.person("Lou Locked", "AbCdEfGhIjK3")
        _, acc, _ = self.call("/api/accounts", "POST", {"person_id": p["id"], "username": "lou", "password": "lou's long password"}, cookie=admin)
        for _ in range(3):
            self.assertEqual(self.login("lou", "wrong password!")[0], 401)
        status, err, _ = self.login("lou", "lou's long password")
        self.assertEqual(status, 401)
        self.assertIn("locked", err["error"])
        self.assertEqual(self.call(f"/api/accounts/{acc['id']}", "PUT", {"unlock": True}, cookie=admin)[0], 200)
        status, _, lou = self.login("lou", "lou's long password")
        self.assertEqual(status, 200)
        self.assertEqual(self.call("/api/bootstrap", cookie=lou)[0], 200)
        self.assertEqual(self.call("/api/logout", "POST", {}, cookie=lou)[0], 200)
        self.assertEqual(self.call("/api/bootstrap", cookie=lou)[0], 401)
        _, _, lou = self.login("lou", "lou's long password")
        self.call(f"/api/accounts/{acc['id']}", "PUT", {"active": False}, cookie=admin)
        self.assertEqual(self.call("/api/bootstrap", cookie=lou)[0], 401)                   # signed out everywhere
        self.assertEqual(self.login("lou", "lou's long password")[0], 401)
        events = [e["event"] for e in auth.recent_events()]
        self.assertIn("sign-in refused: locked", events)
        self.assertIn("signed out", events)

    def test_last_admin_cannot_be_removed_and_sessions_expire(self):
        admin, cookie = self.make_admin()
        status, err, _ = self.call(f"/api/accounts/{admin['id']}", "PUT", {"role": "member"}, cookie=cookie)
        self.assertEqual(status, 400)
        self.assertIn("at least one active administrator", err["error"])
        with db.connect() as con:
            con.execute("UPDATE sessions SET expires_at='2000-01-01T00:00:00Z'")
            con.commit()
        self.assertEqual(self.call("/api/bootstrap", cookie=cookie)[0], 401)

    def test_host_and_origin_checks(self):
        _, cookie = self.make_admin()
        self.assertEqual(self.call("/api/session", host="evil.example:80")[0], 403)          # DNS rebinding
        status, _, _ = self.call("/api/constructs", "POST", {"target_name": "x"}, cookie=cookie, headers={"Origin": "http://evil.example"})
        self.assertEqual(status, 400)

    def test_orcid_sign_in(self):
        mock = ThreadingHTTPServer(("127.0.0.1", 0), MockOrcid)
        threading.Thread(target=mock.serve_forever, daemon=True).start()
        try:
            self.cfg.public_url = f"http://127.0.0.1:{self.port}"
            self.cfg.orcid_client_id, self.cfg.orcid_client_secret = "APP-TEST", "secret"
            self.cfg.orcid_base = f"http://127.0.0.1:{mock.server_port}"
            self.make_admin()                                             # Ana Admin has the Carberry ORCID iD
            status, _, r = self.call("/auth/orcid")
            self.assertEqual(status, 302)
            loc = urllib.parse.urlparse(r.getheader("Location"))
            q = urllib.parse.parse_qs(loc.query)
            self.assertEqual((loc.path, q["scope"], q["response_type"]), ("/oauth/authorize", ["/authenticate"], ["code"]))
            self.assertEqual(q["redirect_uri"], [f"{self.cfg.public_url}/auth/orcid/callback"])
            state = q["state"][0]
            oauth_cookie = r.getheader("Set-Cookie").split(";")[0]
            status, _, r = self.call(f"/auth/orcid/callback?code=good-code&state={state}", cookie=oauth_cookie)
            self.assertEqual((status, r.getheader("Location")), (302, "/"))
            session_cookie = next(c for c in r.headers.get_all("Set-Cookie") if c.startswith(auth.COOKIE + "=") and "Max-Age=0" not in c).split(";")[0]
            status, info, _ = self.call("/api/session", cookie=session_cookie)
            self.assertEqual(info["account"]["display_name"], "Ana Admin")
            self.assertEqual(MockOrcid.seen[-1]["client_secret"], ["secret"])
            # the state must have been issued to this browser, and only once
            status, _, r = self.call(f"/auth/orcid/callback?code=good-code&state={state}", cookie=oauth_cookie)
            self.assertIn("signin_error", r.getheader("Location"))
            # an ORCID iD without an account is refused
            MockOrcid.orcid = "0000-0001-5109-3700"
            _, _, r = self.call("/auth/orcid")
            state = urllib.parse.parse_qs(urllib.parse.urlparse(r.getheader("Location")).query)["state"][0]
            _, _, r = self.call(f"/auth/orcid/callback?code=good-code&state={state}", cookie=r.getheader("Set-Cookie").split(";")[0])
            self.assertIn("No%20active%20PurifyLog%20account", r.getheader("Location"))
        finally:
            MockOrcid.orcid = CARBERRY
            mock.shutdown()
            mock.server_close()


class LocalModeHostTests(unittest.TestCase):
    """The single-computer editions refuse other host names for writes too (DNS rebinding)."""

    def test_local_mode_rejects_foreign_hosts_for_every_method(self):
        old = app.CONFIG
        app.CONFIG = None
        try:
            self.assertFalse(app.host_allowed("evil.example:8765"))
            self.assertTrue(app.host_allowed("127.0.0.1:8765"))
            self.assertTrue(app.host_allowed("localhost"))
        finally:
            app.CONFIG = old

    def test_config_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "purifylog.conf"
            p.write_text("[server]\nmode = server\nhost = 0.0.0.0\npublic_url = https://pl.example.org/\nallowed_hosts = pl, pl.lab\n"
                         "[orcid]\nclient_id = APP-1\nclient_secret = s\n", encoding="utf-8")
            cfg = server_config.load(p)
            self.assertEqual((cfg.public_url, cfg.https, cfg.orcid_enabled), ("https://pl.example.org", True, True))
            self.assertTrue(cfg.host_allowed("pl.example.org"))
            self.assertTrue(cfg.host_allowed("pl.lab:8765"))
            self.assertFalse(cfg.host_allowed("evil.example"))
            p.write_text("[server]\nmode = local\nhost = 0.0.0.0\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "only listens on this computer"):
                server_config.load(p)


@unittest.skipUnless(shutil.which("openssl"), "openssl not installed")
class HttpsTests(ServerBase):
    def test_https(self):
        d = Path(self.tmp.name)
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj", "/CN=127.0.0.1",
                        "-keyout", str(d / "key.pem"), "-out", str(d / "cert.pem")], check=True, capture_output=True)
        server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(d / "cert.pem", d / "key.pem")
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            client = ssl.create_default_context(cafile=str(d / "cert.pem"))
            client.check_hostname = False
            conn = http.client.HTTPSConnection("127.0.0.1", server.server_port, context=client, timeout=20)
            conn.request("GET", "/api/session", headers={"Host": "127.0.0.1"})
            r = conn.getresponse()
            self.assertEqual((r.status, json.loads(r.read())["mode"]), (200, "server"))
            conn.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
