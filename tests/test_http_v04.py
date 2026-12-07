"""HTTP endpoints added in v0.4: people, attribution header, settings, IDs, sequences, ML export."""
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
import demo
import editions
import reporting


class QuietHandler(app.Handler):
    def log_message(self, *args):
        pass


class HttpV04Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_http4_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        db.DATA_DIR = Path(self.tmp.name) / "data"
        db.DB_PATH = db.DATA_DIR / "purifylog.sqlite"
        db.IMPORT_DIR = db.DATA_DIR / "imports"
        db.init_db()
        reporting.init_reporting()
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

    def call(self, path, method="GET", payload=None, user=None, raw=False):
        headers = {"X-PurifyLog-Client": "1", "Content-Type": "application/json"} if method != "GET" else {}
        if user:
            headers["X-PurifyLog-User"] = user
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(self.url + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                body = r.read()
                return r.status, (body if raw else json.loads(body))
        except urllib.error.HTTPError as e:
            body = e.read()
            e.close()
            return e.code, (body if raw else json.loads(body))

    def test_people_and_attribution_over_http(self):
        status, person = self.call("/api/people", "POST", {"display_name": "Ana", "orcid": "https://orcid.org/0000-0002-1825-0097", "check_orcid": False})
        self.assertEqual(status, 201)
        self.assertIsNone(person["orcid_check"])
        status, err = self.call("/api/people", "POST", {"display_name": "Bad", "orcid": "0000-0002-1825-0098"})
        self.assertEqual(status, 400)
        self.assertIn("check digit", err["error"])
        status, c = self.call("/api/constructs", "POST", {"target_name": "From HTTP", "_uid": "00000000-0000-4000-8000-000000000001"}, user=person["uid"])
        self.assertEqual(status, 201)
        state = self.call("/api/state")[1]
        rec = next(x for x in state["constructs"] if x["id"] == c["id"])
        self.assertEqual(rec["created_by"], person["id"])
        self.assertNotEqual(rec["uid"], "00000000-0000-4000-8000-000000000001")   # clients cannot choose persistent IDs
        status, err = self.call("/api/constructs", "POST", {"target_name": "x"}, user="00000000-0000-4000-8000-00000000dead")
        self.assertEqual(status, 400)
        self.assertIn("current user", err["error"])
        status, upd = self.call(f"/api/people/{person['id']}", "PUT", {"role": "Postdoc"}, user=person["uid"])
        self.assertEqual((status, upd["display_name"]), (200, "Ana"))
        audit = self.call("/api/audit")[1]
        self.assertEqual(audit[0]["actor_name"], "Ana")

    def test_settings_resolve_sequences_and_ml_export(self):
        demo.load()
        status, s = self.call("/api/settings", "POST", {"lab_name": "Lab", "institution_ror": "https://ror.org/05gq02987"})
        self.assertEqual((status, s["institution_ror"]), (201, "05gq02987"))
        self.assertEqual(self.call("/api/settings")[1]["lab_name"], "Lab")
        self.assertNotIn("anonymisation_salt", self.call("/api/state")[1]["settings"])
        state = self.call("/api/state")[1]
        demo1 = next(c for c in state["constructs"] if c["internal_id"] == "DEMO001")
        self.assertAlmostEqual(demo1["calculated"]["molecular_weight_kda"], demo1["molecular_weight_kda"], places=2)
        r = self.call(f"/api/resolve?id=urn:uuid:{demo1['uid']}")[1]
        self.assertEqual((r["status"], r["record_id"], r["page"]), ("live", demo1["id"], "constructs"))
        self.assertEqual(self.call("/api/resolve?id=nonsense")[0], 400)
        status, props = self.call("/api/sequence-properties", "POST", {"sequence": "MQIFVKTLTGKTITLEVEPSDTIENVKAKIQDKEGIPPDQQRLIFAGKQLEDGRTLSDYNIQKESTLHLVLRLRGG"})
        self.assertEqual(props["theoretical_pi"], 6.56)
        if not editions.has("science"):   # sequence search and the ML export are not part of this edition
            self.assertEqual(self.call("/api/sequence-search", "POST", {"construct_id": demo1["id"]}, raw=True)[0], 404)
            self.assertEqual(self.call("/api/ml-export?anonymise=all", raw=True)[0], 404)
            return
        status, hits = self.call("/api/sequence-search", "POST", {"construct_id": demo1["id"]})
        self.assertEqual(status, 200)   # a search creates nothing
        self.assertEqual([h["code"] for h in hits["hits"]], ["DEMO003"])
        self.assertEqual(hits["hits"][0]["history"]["records"], 1)
        demo3 = next(c for c in state["constructs"] if c["internal_id"] == "DEMO003")
        back = self.call("/api/sequence-search", "POST", {"construct_id": demo3["id"]})[1]["hits"][0]
        self.assertEqual(back["code"], "DEMO001")
        best = back["history"]["best_attempt"]
        self.assertEqual((best["yield_mg_per_l"], best["purified"], best["temperature"]), (10.5, "yes", "18 °C"))
        self.assertIn("IPTG", best["induction"])
        self.assertEqual(back["history"]["attempts"][-1]["outcome"], "insoluble")   # negatives listed last
        status, data = self.call("/api/ml-export?anonymise=all", raw=True)
        self.assertEqual(status, 200)
        z = zipfile.ZipFile(io.BytesIO(data))
        self.assertEqual(json.loads(z.read("manifest.json"))["anonymisation"], "all")
        status, err = self.call("/api/ml-export?anonymise=maybe")
        self.assertEqual(status, 400)
        self.assertIn("anonymise", err["error"])


    def test_simultaneous_saves_by_two_people_all_succeed_and_are_attributed(self):
        ana = self.call("/api/people", "POST", {"display_name": "Ana", "orcid": "0000-0002-1825-0097"})[1]
        ben = self.call("/api/people", "POST", {"display_name": "Ben", "orcid": "0000-0001-5109-3700"})[1]
        failures = []

        def worker(person):
            for i in range(8):
                status, c = self.call("/api/constructs", "POST", {"target_name": f"{person['display_name']}-{i}"}, user=person["uid"])
                if status != 201:
                    failures.append(c)
                    continue
                status, r = self.call("/api/reporting", "POST", {"entity_type": "constructs", "record_id": c["id"], "expected_revision": 0,
                                                                  "fields": {"gene_name": person["display_name"]}}, user=person["uid"])
                if status != 201:
                    failures.append(r)

        threads = [threading.Thread(target=worker, args=(p,)) for p in (ana, ben, ana, ben)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(failures, [])
        state = self.call("/api/state")[1]
        names = {ana["id"]: "Ana", ben["id"]: "Ben"}
        self.assertEqual(len(state["constructs"]), 32)
        for c in state["constructs"]:
            self.assertTrue(c["target_name"].startswith(names[c["created_by"]]), c)
            self.assertTrue(c["target_name"].startswith(names[c["last_edited_by"]]), c)

    def test_full_backup_download_is_remembered(self):
        self.assertNotIn("last_full_backup_at", self.call("/api/state")[1]["settings"])
        status, data = self.call("/api/full-backup", raw=True)
        self.assertEqual(status, 200)
        self.assertTrue(self.call("/api/state")[1]["settings"]["last_full_backup_at"].endswith("Z"))

if __name__ == "__main__":
    unittest.main()
