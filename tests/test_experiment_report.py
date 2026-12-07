"""Experiment reports (experiment_report.py): written from the records, frozen, versioned, checked."""
import json
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import app
import db
import demo
import experiment_report as R
import reporting


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_report_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        folder = Path(self.tmp.name) / "data"
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        db.init_db()
        reporting.init_reporting()
        demo.load()
        state = db.state_payload()
        self.person = state["people"][0]
        self.pur = next(p for p in state["purifications"] if p["purification_id"] == "DEMO001-E002-PUR01")
        db.set_actor(self.person["uid"])

    def tearDown(self):
        db.set_actor(None)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def rows(self):
        with db.connect() as con:
            return con.execute("SELECT * FROM experiment_reports ORDER BY version").fetchall()


class WrittenFromTheRecords(Base):
    def test_snapshot_is_complete_and_deterministic(self):
        a, b = R.snapshot(self.pur["id"]), R.snapshot(self.pur["id"])
        self.assertEqual(R.canonical(a), R.canonical(b))
        self.assertEqual([s["type"] for s in a["steps"]], ["Cell lysis", "Centrifugation", "FPLC chromatography", "FPLC chromatography"])
        final = [p for p in a["pools"] if p["expert"].get("sample_role") == "final"]
        self.assertEqual([p["code"] for p in final], ["DEMO001-E002-PUR01-P02"])
        self.assertEqual(len(final[0]["tubes"]), 7)
        self.assertEqual(a["yield"]["mg_per_l"], 10.5)
        self.assertEqual(a["construct"]["internal_id"], "DEMO001")

    def test_summary_reads_like_a_methods_section(self):
        s = R.snapshot(self.pur["id"])
        text = " ".join(R.summary_paragraphs(s, R.expert_labels(reporting.reporting_payload())))
        for phrase in ("Construct DEMO001 (Demo kinase domain)", "in BL21(DE3) in TB medium (2 L, Kanamycin) at 18 °C",
                       "EXPERT template: E. coli, scale-up", "The final pool DEMO001-E002-PUR01-P02",
                       "(21 mg; 10.5 mg per litre of culture)", "positions B1, B2", "Outcome: success"):
            self.assertIn(phrase, text)
        steps = [R.step_sentence(st) for st in s["steps"]]
        self.assertEqual(steps[1], "Clarification by centrifugation at 40000 × g for 45 min at 4 °C in a Beckman Coulter Avanti J-15R.")
        self.assertTrue(steps[2].startswith("Affinity chromatography on HisTrap HP, 5 ml (ÄKTA Pure) at 5 mL/min, buffer A [pH 7.5;"))

    def test_everything_written_by_people_is_escaped(self):
        c = db.create_construct({"target_name": "<script>alert(1)</script>", "notes": "a & b <b>bold</b>"})
        e = db.create_expression({"construct_id": c["id"], "host": "<img src=x onerror=alert(2)>"})
        p = db.create_purification({"expression_batch_id": e["id"], "starting_material": "\"><svg onload=alert(3)>"})
        r = R.freeze(p["id"], confirm=True)
        name, page = R.page(r["id"])
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("<img src=x", page)
        self.assertNotIn("<svg onload", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
        self.assertNotIn("<", name)


class FrozenAndVersioned(Base):
    def test_freeze_needs_confirmation_and_an_author(self):
        with self.assertRaisesRegex(ValueError, "confirmation"):
            R.freeze(self.pur["id"])
        db.set_actor(None)
        with self.assertRaisesRegex(ValueError, "Choose who you are"):
            R.freeze(self.pur["id"], confirm=True)

    def test_versions_chain_and_need_a_reason(self):
        v1 = R.freeze(self.pur["id"], confirm=True)
        self.assertEqual((v1["version"], v1["author_name"], v1["previous_sha256"]), (1, self.person["display_name"], None))
        self.assertFalse(R.status(self.pur["id"])["changed"])
        with self.assertRaisesRegex(ValueError, "Nothing has changed"):
            R.freeze(self.pur["id"], reason="again", confirm=True)
        db.update_purification(self.pur["id"], {**self.pur, "notes": "Gel image in ELN 2026-10-03"})
        self.assertTrue(R.status(self.pur["id"])["changed"])
        with self.assertRaisesRegex(ValueError, "needs a reason"):
            R.freeze(self.pur["id"], confirm=True)
        v2 = R.freeze(self.pur["id"], reason="Added the gel reference", confirm=True)
        self.assertEqual((v2["version"], v2["previous_sha256"]), (2, v1["record_sha256"]))
        status = R.status(self.pur["id"])
        self.assertEqual([r["version"] for r in status["reports"]], [2, 1])
        self.assertTrue(all(r["integrity"]["intact"] for r in status["reports"]))
        self.assertFalse(status["changed"])
        rows = self.rows()
        self.assertIn("Gel image in ELN", rows[1]["body_html"])
        self.assertNotIn("Gel image in ELN", rows[0]["body_html"])          # version 1 is unchanged

    def test_moving_a_tube_is_not_a_change_of_the_experiment(self):
        R.freeze(self.pur["id"], confirm=True)
        tube = next(s for s in db.state_payload()["physical_samples"] if s["sample_code"].startswith("DEMO001-E002-PUR01-P02"))
        db.move_physical_sample(tube["id"], {"site": "Lab 2", "storage_unit": "-80 B", "box": "X", "position": "A1"}, "Moved")
        status = R.status(self.pur["id"])
        self.assertFalse(status["changed"])
        self.assertTrue(status["moved_only"])

    def test_the_database_refuses_to_change_or_delete_a_frozen_report(self):
        r = R.freeze(self.pur["id"], confirm=True)
        with db.connect() as con:
            with self.assertRaisesRegex(sqlite3.DatabaseError, "frozen"):
                con.execute("UPDATE experiment_reports SET body_html='changed' WHERE id=?", (r["id"],))
            with self.assertRaisesRegex(sqlite3.DatabaseError, "cannot be deleted"):
                con.execute("DELETE FROM experiment_reports WHERE id=?", (r["id"],))

    def test_a_change_made_outside_purifylog_shows_as_altered(self):
        v1 = R.freeze(self.pur["id"], confirm=True)
        db.update_purification(self.pur["id"], {**self.pur, "notes": "second"})
        R.freeze(self.pur["id"], reason="notes", confirm=True)
        con = sqlite3.connect(db.DB_PATH)
        con.execute("DROP TRIGGER experiment_reports_frozen")              # someone with the file and a SQLite tool
        con.execute("UPDATE experiment_reports SET body_html=replace(body_html, 'HisTrap', 'HiTrap') WHERE id=?", (v1["id"],))
        con.commit()
        con.close()
        status = R.status(self.pur["id"])
        by_version = {r["version"]: r["integrity"] for r in status["reports"]}
        self.assertFalse(by_version[1]["intact"])
        self.assertIn("report text differs", by_version[1]["problems"][0])
        self.assertTrue(by_version[2]["intact"])
        _, page = R.page(v1["id"])
        self.assertIn("Altered", page)

    def test_deleting_the_purification_keeps_its_reports(self):
        r = R.freeze(self.pur["id"], confirm=True)
        self.assertEqual(db.delete_impact("purifications", self.pur["id"])["reports_kept"], 1)
        db.delete_record("purifications", self.pur["id"])
        row = self.rows()[0]
        self.assertIsNone(row["purification_id"])
        self.assertEqual(row["purification_code"], "DEMO001-E002-PUR01")
        _, page = R.page(r["id"])
        self.assertIn("Intact", page)

    def test_reports_travel_with_the_json_export(self):
        R.freeze(self.pur["id"], confirm=True)
        payload = json.loads(json.dumps(reporting.export_payload()))
        self.assertEqual(len(payload["experiment_reports"]), 1)
        other = tempfile.TemporaryDirectory(prefix="purifylog_report_import_")
        try:
            folder = Path(other.name) / "data"
            db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
            db.init_db()
            reporting.init_reporting()
            db.set_actor(None)                                                # nobody is in the new database yet
            result = app.import_state(payload)
            self.assertEqual(result["experiment_reports"], 1)
            pur = next(p for p in db.state_payload()["purifications"] if p["purification_id"] == "DEMO001-E002-PUR01")
            status = R.status(pur["id"])
            self.assertEqual(len(status["reports"]), 1)
            self.assertTrue(status["reports"][0]["integrity"]["intact"])
            self.assertFalse(status["changed"])
            self.assertEqual(R.import_rows(payload["experiment_reports"]), 0)   # not twice
        finally:
            folder = Path(self.tmp.name) / "data"
            db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
            other.cleanup()


class QuietHandler(app.Handler):
    def log_message(self, *args):
        pass


class OverHttp(Base):
    def setUp(self):
        super().setUp()
        db.set_actor(None)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.errors = patch.object(app.traceback, "print_exc")
        self.errors.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.errors.stop()
        super().tearDown()

    def call(self, path, method="GET", payload=None, user=True):
        headers = {"X-PurifyLog-Client": "1", "Content-Type": "application/json"} if method != "GET" else {}
        if user:
            headers["X-PurifyLog-User"] = self.person["uid"]
        req = urllib.request.Request(self.url + path, data=json.dumps(payload).encode() if payload is not None else None,
                                     headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def test_preview_freeze_list_open(self):
        status, body, _ = self.call("/api/reports/preview", "POST", {"purification_id": self.pur["id"]})
        self.assertEqual(status, 200)
        preview = json.loads(body)
        self.assertIn("Preview: not frozen yet", preview["html"])
        self.assertEqual(preview["author"]["uid"], self.person["uid"])
        self.assertEqual(self.call("/api/reports", "POST", {"purification_id": self.pur["id"]})[0], 400)    # no confirmation
        status, body, _ = self.call("/api/reports", "POST", {"purification_id": self.pur["id"], "confirm": True}, user=False)
        self.assertEqual(status, 400)
        self.assertIn("Choose who you are", json.loads(body)["error"])
        status, body, _ = self.call("/api/reports", "POST", {"purification_id": self.pur["id"], "confirm": True})
        self.assertEqual(status, 201, body)
        rid = json.loads(body)["id"]
        listing = json.loads(self.call(f"/api/reports?purification_id={self.pur['id']}")[1])
        self.assertEqual([r["version"] for r in listing["reports"]], [1])
        self.assertNotIn("body_html", listing["reports"][0])
        status, page, headers = self.call(f"/api/reports/{rid}/page")
        self.assertEqual(status, 200)
        self.assertTrue(headers["Content-Type"].startswith("text/html"))
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        self.assertIn(b"Print / Save as PDF", page)
        self.assertIn(listing["reports"][0]["record_sha256"].encode(), page)
        status, _, headers = self.call(f"/api/reports/{rid}/page?download=1")
        self.assertIn("DEMO001-E002-PUR01_report_v1.html", headers["Content-Disposition"])

    def test_reviews_need_the_shared_server(self):
        r = R.freeze(self.pur["id"], confirm=True) if db.set_actor(self.person["uid"]) is None else None
        db.set_actor(None)
        status, body, _ = self.call(f"/api/reports/{r['id']}/review", "POST", {"confirm": True})
        self.assertEqual(status, 400)
        self.assertIn("shared server", json.loads(body)["error"])


if __name__ == "__main__":
    unittest.main()
