"""API integration checks using an isolated localhost server, without a browser."""
import base64
import hashlib
import io
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import app
import db
import editions
import reporting
import xlsx_io
from restore_backup import restore


class QuietHandler(app.Handler):
    def log_message(self, *args):
        pass


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_http_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        db.DATA_DIR = Path(self.tmp.name) / "data"
        db.DB_PATH = db.DATA_DIR / "purifylog.sqlite"
        db.IMPORT_DIR = db.DATA_DIR / "imports"
        db.init_db()
        reporting.init_reporting()
        self.construct = db.create_construct({"internal_id":"HTTP001","target_name":"API test"})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.errors = patch.object(app.traceback, "print_exc")
        self.errors.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.errors.stop()
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def request(self, path, method="GET", payload=None, headers=None):
        hdr = {"X-PurifyLog-Client":"1", "Content-Type":"application/json"} if method != "GET" else {}
        if headers is not None:
            hdr = headers
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(self.url + path, data=data, headers=hdr, method=method)
        try:
            response = urllib.request.urlopen(req, timeout=10)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            return response.status, response.read(), response.headers

    def test_v03_endpoints(self):
        for asset in ("/ui.js", "/ui.css"):
            status, raw, _ = self.request(asset)
            self.assertEqual(status, 200, asset)
        if editions.has("science"):
            self.assertEqual(self.request("/reporting.js")[0], 200)
            status, raw, headers = self.request("/api/expert-export")
            self.assertEqual(status, 200)
            self.assertIn("PurifyLog_EXPERT_deposition.xlsx", headers["Content-Disposition"])
            self.assertIn("E. coli", xlsx_io.read_sheets(raw))
            status, raw, headers = self.request("/api/expert-export?anonymise=1")
            self.assertNotIn(b"API test", raw)
            status, body, _ = self.request("/api/outcome-definitions")
            self.assertTrue(json.loads(body)["items"])
        status, raw, _ = self.request("/api/lab-inventory")
        self.assertEqual(status, 200)
        b64 = base64.b64encode(raw).decode()
        status, body, _ = self.request("/api/lab-inventory/preview", "POST", {"base64": b64})
        plan = json.loads(body)
        self.assertEqual(status, 201)
        self.assertEqual(plan["changes"], [])
        status, body, _ = self.request("/api/lab-inventory/apply", "POST", {"base64": b64, "preview_sha256": "x"})
        self.assertEqual(status, 400)
        e = db.create_expression({"construct_id": self.construct["id"], "host": "BL21(DE3)"})
        status, body, _ = self.request(f"/api/expressions/{e['id']}", "PUT", {"temperature_c": 16})
        self.assertEqual(status, 200)
        self.assertEqual(next(x for x in db.state_payload()["expressions"] if x["id"] == e["id"])["temperature_c"], 16)
        status, body, _ = self.request("/api/expressions/99999", "PUT", {"temperature_c": 16})
        self.assertEqual(status, 400)
        status, body, _ = self.request(f"/api/expressions/{e['id']}", "PUT", {"temperature_c": 16}, headers={"Content-Type": "application/json"})
        self.assertEqual(status, 400)  # writes need the PurifyLog client header

    def test_exports_and_static_assets_are_served(self):
        status, raw, _ = self.request("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["version"], db.APP_VERSION)
        if not editions.has("science"):   # not part of this edition: the routes do not exist, and the page does not load them
            for path in ("/api/excel-export", "/reporting.js", "/reporting.css", "/api/reporting-csv", "/api/expert-export", "/api/ml-export"):
                self.assertEqual(self.request(path)[0], 404, path)
            page = self.request("/")[1].decode()
            self.assertNotIn("reporting.js", page)
            self.assertEqual("lab.js" in page, editions.has("lab"))
            return
        status, raw, headers = self.request("/api/excel-export")
        self.assertEqual(status, 200)
        self.assertIn("spreadsheetml", headers["Content-Type"])
        rows = xlsx_io.read_reporting_sheet(raw)
        self.assertEqual(rows[1][0], "constructs")
        self.assertEqual(rows[1][2], "HTTP001")
        self.assertEqual(self.request("/reporting.js")[0], 200)
        self.assertEqual(self.request("/reporting.css")[0], 200)
        status, raw, _ = self.request("/api/reporting-csv")
        self.assertEqual(status, 200)
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))

    def test_writes_and_deletes_require_application_headers(self):
        path = f'/api/constructs/{self.construct["id"]}'
        self.assertEqual(self.request(path, "DELETE", headers={})[0], 400)
        self.assertEqual(len(db.state_payload()["constructs"]), 1)
        bad_origin = {"X-PurifyLog-Client":"1", "Content-Type":"application/json", "Origin":"https://other.example"}
        self.assertEqual(self.request(path, "DELETE", headers=bad_origin)[0], 400)
        self.assertEqual(self.request(path, "DELETE")[0], 200)
        self.assertEqual(len(db.state_payload()["constructs"]), 0)

    def test_every_method_refuses_other_host_names(self):
        """DNS rebinding: a page on another site that resolves to 127.0.0.1 must not read or write (fixed in v0.5.1)."""
        c = db.create_construct({"internal_id": "HOST001", "target_name": "Host check"})
        path = f'/api/constructs/{c["id"]}'
        rebinding = {"Host": "attacker.example:8765", "X-PurifyLog-Client": "1", "Content-Type": "application/json"}
        self.assertEqual(self.request("/api/state", headers={"Host": "attacker.example"})[0], 403)
        self.assertEqual(self.request("/api/constructs", "POST", {"internal_id": "X1", "target_name": "x"}, headers=rebinding)[0], 403)
        self.assertEqual(self.request(path, "PUT", {"internal_id": "HOST001", "target_name": "changed"}, headers=rebinding)[0], 403)
        self.assertEqual(self.request(path, "DELETE", headers=rebinding)[0], 403)
        names = {x["internal_id"]: x["target_name"] for x in db.state_payload()["constructs"]}
        self.assertEqual(names.get("HOST001"), "Host check")
        self.assertNotIn("X1", names)
        ok = {"Host": f"localhost:{self.server.server_port}", "X-PurifyLog-Client": "1", "Content-Type": "application/json"}
        self.assertEqual(self.request(path, "DELETE", headers=ok)[0], 200)

    @unittest.skipUnless(editions.has("science"), "needs the science module (EXPERT)")
    def test_excel_preview_exact_file_and_revision_are_checked(self):
        rows = [["entity_type","record_id","expected_revision","recorded_by"],
                ["constructs",self.construct["id"],0,"Operator A"]]
        raw = xlsx_io.write_xlsx({"Reporting":rows})
        body = {"base64":base64.b64encode(raw).decode()}
        status, result, _ = self.request("/api/excel-import/preview", "POST", body)
        self.assertEqual(status, 201)
        preview = json.loads(result)
        self.assertTrue(preview["can_apply"])
        self.assertEqual(self.request("/api/excel-import/apply", "POST", body)[0], 400)
        self.assertFalse(reporting.metadata_map())
        body["preview_sha256"] = preview["file_sha256"]
        status, result, _ = self.request("/api/excel-import/apply", "POST", body)
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(result)["updated"], 1)
        self.assertEqual(self.request("/api/excel-import/apply", "POST", body)[0], 400)
        self.assertEqual(reporting.metadata_map()[f'constructs:{self.construct["id"]}']["revision"], 1)

    def test_downloaded_backup_restores_consistent_database_and_audit(self):
        reporting.save_metadata({"entity_type":"constructs","record_id":self.construct["id"],"expected_revision":0,"fields":{"recorded_by":"A"}})
        status, raw, _ = self.request("/api/full-backup")
        self.assertEqual(status, 200)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            manifest = json.loads(archive.read("BACKUP_MANIFEST.json"))
            self.assertEqual(manifest["database_sha256"], hashlib.sha256(archive.read("purifylog.sqlite")).hexdigest())
        backup = Path(self.tmp.name) / "backup.zip"
        backup.write_bytes(raw)
        restored = restore(backup, Path(self.tmp.name) / "restored")
        import sqlite3
        with sqlite3.connect(restored / "purifylog.sqlite") as con:
            self.assertEqual(con.execute("SELECT count(*) FROM reporting_metadata").fetchone()[0], 1)
            self.assertGreater(con.execute("SELECT count(*) FROM audit_events").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
