"""Protocols and plans (protocols.py): plan a purification, follow it, see what is missing and what changed."""
import json
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import app
import db
import demo
import experiment_report as R
import protocols as P
import reporting

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "v0.6.0_plan.sql"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_plan_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        folder = Path(self.tmp.name) / "data"
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        db.init_db()
        reporting.init_reporting()
        demo.load()
        state = db.state_payload()
        self.person = state["people"][0]
        db.set_actor(self.person["uid"])
        self.expr = next(e for e in state["expressions"] if e["expression_id"] == "DEMO001-E002")
        self.done = next(p for p in state["purifications"] if p["purification_id"] == "DEMO001-E002-PUR01")
        self.protocol = next(p for p in P.list_protocols() if p["name"].startswith("Demo:"))

    def tearDown(self):
        db.set_actor(None)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()


class Protocols(Base):
    def test_demo_protocol_was_written_from_a_finished_purification(self):
        p = self.protocol
        self.assertEqual(p["status"], "established")
        self.assertEqual([s["name"] for s in p["steps"]], ["Cell lysis", "Centrifugation", "Affinity", "Size-exclusion (SEC)"])
        imac = p["steps"][2]
        self.assertEqual(imac["defaults"]["column_name"], "HisTrap HP, 5 ml")
        for k in P.RESULT_KEYS:
            self.assertNotIn(k, imac["defaults"], "results are not settings")
        self.assertIn("SDS-PAGE of IMAC fractions (gel image reference)", [r["label"] for r in imac["record"]])

    def test_save_edit_and_delete(self):
        p = P.save_protocol({"name": "Quick SEC", "steps": [{"type": "FPLC chromatography", "name": "SEC",
                                                             "defaults": {"fplc_technique": "Size-exclusion (SEC)", "output": "x", "phase_1": "y"},
                                                             "record": [{"kind": "field", "key": "fractions"}, {"kind": "custom", "label": "Peak shape"},
                                                                        {"kind": "nonsense", "key": "x"}]}]})
        self.assertEqual((p["status"], p["version"]), ("draft", 1))
        self.assertEqual(p["steps"][0]["defaults"], {"fplc_technique": "Size-exclusion (SEC)"})          # results and form parts left out
        self.assertEqual([r["kind"] for r in p["steps"][0]["record"]], ["field", "custom"])
        p2 = P.save_protocol({**p, "status": "established", "name": "Quick SEC (S200)"})
        self.assertEqual((p2["uid"], p2["status"], p2["name"]), (p["uid"], "established", "Quick SEC (S200)"))
        with self.assertRaises(ValueError):
            P.save_protocol({"name": " "})
        with self.assertRaises(ValueError):
            P.save_protocol({"name": "x", "status": "approved"})
        P.delete_protocol(p["uid"])                                                  # established but never used: can go
        self.assertNotIn(p["uid"], [x["uid"] for x in P.list_protocols()])


class Versions(Base):
    def test_a_draft_nobody_used_is_simply_edited(self):
        p = P.save_protocol({"name": "Try", "steps": [{"type": "Centrifugation", "defaults": {"rcf_xg": 20000}}]})
        p = P.save_protocol({**p, "steps": [{**p["steps"][0], "defaults": {"rcf_xg": 25000}}]})
        self.assertEqual((p["version"], p["fixed"]), (1, False))
        self.assertEqual(P.versions(p["uid"])["versions"], [])

    def test_established_and_used_versions_are_fixed_and_changes_write_the_next_one(self):
        uid = self.protocol["uid"]
        self.assertTrue(self.protocol["fixed"])                                   # established in the demo
        c = P.commit({"protocol_uid": uid, "expression_batch_id": self.expr["id"]})
        self.assertEqual(c["plan"]["protocol_sha256"], P.versions(uid)["versions"][0]["content_sha256"])
        p = P.get_protocol(uid)
        p["steps"][1]["defaults"]["rcf_xg"] = 30000
        p["steps"][2]["record"].append({"kind": "custom", "label": "Imidazole in the pool (mM)"})
        with self.assertRaisesRegex(ValueError, "writes version 2"):
            P.save_protocol(p)                                                     # a new version needs a note
        p2 = P.save_protocol({**p, "change_note": "Other rotor; check imidazole before SEC"})
        self.assertEqual((p2["version"], p2["fixed"]), (2, True))
        p3 = P.save_protocol({**p2, "name": "Renamed", "status": "draft"})           # name and status are not a new version
        self.assertEqual(p3["version"], 2)
        h = P.versions(uid)
        self.assertEqual([v["version"] for v in h["versions"]], [2, 1])
        self.assertEqual(h["versions"][0]["change_note"], "Other rotor; check imidazole before SEC")
        self.assertEqual(h["versions"][0]["changes"], ["Step 2 · Centrifugation: RCF (× g) 40000 → 30000.",
                                                       "Step 3 · Affinity: also record Imidazole in the pool (mM)."])
        self.assertEqual((h["versions"][1]["used"], h["versions"][0]["used"]), (1, 0))
        self.assertTrue(all(v["intact"] for v in h["versions"]))
        plan = P.status(c["purification_id"])                                      # the plan still names version 1
        self.assertEqual((plan["protocol_version"], plan["protocol_now"]["version"]), (1, 2))
        with db.connect() as con:                                                 # the database refuses to change or drop a used version
            with self.assertRaises(sqlite3.DatabaseError):
                con.execute("UPDATE protocol_versions SET steps_json='[]' WHERE protocol_uid=? AND version=1", (uid,))
            with self.assertRaises(sqlite3.DatabaseError):
                con.execute("DELETE FROM protocol_versions WHERE protocol_uid=? AND version=1", (uid,))
        with self.assertRaisesRegex(ValueError, "Retired"):
            P.delete_protocol(uid)
        name, page = P.protocol_page(uid, 1)
        self.assertTrue(name.endswith("_v1.html"))
        self.assertIn(h["versions"][1]["content_sha256"][:16], page)

    def test_a_draft_is_fixed_when_a_plan_first_uses_it(self):
        p = P.save_protocol({"name": "Draft SEC", "steps": [{"type": "FPLC chromatography", "name": "SEC", "defaults": {"flow_rate_ml_min": 1}}]})
        P.commit({"protocol_uid": p["uid"], "expression_batch_id": self.expr["id"]})
        p = P.get_protocol(p["uid"])
        self.assertEqual((p["status"], p["version"], p["fixed"]), ("draft", 1, True))
        p = P.save_protocol({**p, "steps": [{**p["steps"][0], "defaults": {"flow_rate_ml_min": 0.8}}], "change_note": "Slower"})
        self.assertEqual((p["version"], p["fixed"]), (2, False))                   # a draft's new version waits to be used
        self.assertEqual(P.versions(p["uid"])["working"]["changes"], ["Step 1 · SEC: Flow rate (mL/min) 1 → 0.8."])

    def test_comparison_names_added_removed_and_moved_steps(self):
        a = {"steps": [{"uid": "1", "type": "Cell lysis", "name": "Lysis"}, {"uid": "2", "type": "Filtration", "name": "Filter"},
                       {"uid": "3", "type": "FPLC chromatography", "name": "IMAC"}], "final": ["final_pool"]}
        b = {"steps": [{"uid": "3", "type": "FPLC chromatography", "name": "IMAC"}, {"uid": "1", "type": "Cell lysis", "name": "Lysis"},
                       {"uid": "9", "type": "Storage", "name": "Freeze"}], "final": ["final_pool", "final_volume"], "purpose": "x"}
        self.assertEqual(P.compare(a, b), ["What it is for changed.", "Step removed: Filter.", "Steps put in a different order.",
                                           "Step added: 3. Freeze (Storage).", "Final product must also have: Final pool: volume."])


class FromARun(Base):
    def test_exploratory_run_becomes_a_protocol_with_what_the_plan_asked(self):
        c = P.commit({"expression_batch_id": self.expr["id"]})
        pid = c["purification_id"]
        s = P.add_step(pid, {"type": "Centrifugation", "name": "Clear", "record": [{"kind": "custom", "label": "Pellet colour"}]})
        db.create_operation({"purification_id": pid, "operation_type": "Centrifugation", "rcf_xg": 18000, "duration_min": 30,
                             "plan_step_uid": s["steps"][0]["uid"]})
        r = P.draft_from_purification(pid)
        self.assertIsNone(r["source"])
        st = r["draft"]["steps"][0]
        self.assertEqual((st["name"], st["defaults"]["rcf_xg"], [x["label"] for x in st["record"]]), ("Clear", 18000, ["Pellet colour"]))
        self.assertNotIn("plan_step_uid", st["defaults"])
        self.assertEqual(P.list_protocols()[0]["uid"], self.protocol["uid"])      # nothing saved yet
        saved = P.save_protocol(r["draft"])
        self.assertEqual((saved["status"], saved["version"]), ("draft", 1))

    def test_a_run_that_followed_a_protocol_can_become_its_next_version(self):
        c = P.commit({"protocol_uid": self.protocol["uid"], "expression_batch_id": self.expr["id"]})
        pid = c["purification_id"]
        for st in c["plan"]["steps"][:2]:
            db.create_operation({"purification_id": pid, "operation_type": st["type"], **st["defaults"],
                                 **({"rcf_xg": 30000} if st["type"] == "Centrifugation" else {}), "plan_step_uid": st["uid"]})
        r = P.draft_from_purification(pid)
        self.assertEqual(r["not_done"], ["Affinity", "Size-exclusion (SEC)"])
        self.assertEqual(r["source"]["next_version"], 2)
        run, kept = r["source"]["variants"]["run"], r["source"]["variants"]["kept"]
        self.assertEqual(run["changes"], ["Step removed: Affinity.", "Step removed: Size-exclusion (SEC).",
                                          "Step 2 · Centrifugation: RCF (× g) 40000 → 30000."])
        self.assertEqual(kept["changes"], ["Step 2 · Centrifugation: RCF (× g) 40000 → 30000."])   # the steps not done are kept
        self.assertEqual(r["draft"]["steps"][1]["uid"], self.protocol["steps"][1]["uid"])     # matched to the protocol's step
        db.create_operation({"purification_id": pid, "operation_type": "Filtration", "pore_size_um": 0.22})   # outside the plan
        kept = P.draft_from_purification(pid)["source"]["variants"]["kept"]
        self.assertEqual([st["name"] for st in kept["steps"]], ["Cell lysis", "Centrifugation", "Filtration", "Affinity", "Size-exclusion (SEC)"])
        cur = P.get_protocol(self.protocol["uid"])
        new = P.save_protocol({**cur, "steps": kept["steps"], "change_note": kept["note"]})
        self.assertEqual(new["version"], 2)
        self.assertEqual(P.versions(new["uid"])["versions"][0]["changes"],
                         ["Step 2 · Centrifugation: RCF (× g) 40000 → 30000.", "Step added: 3. Filtration."])


class InTheReport(Base):
    def test_the_report_names_the_protocol_version_and_the_changes(self):
        c = P.commit({"protocol_uid": self.protocol["uid"], "expression_batch_id": self.expr["id"], "starting_material": "Pellet 2"})
        pid = c["purification_id"]
        spin = c["plan"]["steps"][1]
        db.create_operation({"purification_id": pid, "operation_type": spin["type"], **spin["defaults"], "rcf_xg": 30000,
                             "plan_step_uid": spin["uid"]})
        P.update_step(pid, spin["uid"], {"deviation_note": "Other rotor"})
        P.update_step(pid, c["plan"]["steps"][2]["uid"], {"custom_results": {"SDS-PAGE of IMAC fractions (gel image reference)": "Gel 7"}})
        snap = R.snapshot(pid)
        self.assertEqual(snap["format"], 2)
        self.assertEqual((snap["plan"]["protocol"]["version"], snap["plan"]["protocol"]["sha256"]), (1, c["plan"]["protocol_sha256"]))
        body = R.render_body(snap, {"version": 1, "created_at": "2026-10-18T10:00:00Z", "author_name": "A", "app_version": "x"}, {})
        self.assertIn("It followed the protocol “Demo: His6-TEV kinase domain (lysis, IMAC, SEC)” (version 1, established, fingerprint", body)
        self.assertIn("Changes from the plan, by planned step: 2 (Centrifugation): RCF (× g) 40000 → 30000 (why: Other rotor).", body)
        self.assertIn("Planned steps not recorded: 1 (Cell lysis), 3 (Affinity), 4 (Size-exclusion (SEC)).", body)
        self.assertIn("<td>2. Centrifugation</td><td>step 1</td>", body)
        self.assertIn("SDS-PAGE of IMAC fractions (gel image reference): Gel 7", body)
        self.assertNotIn("Plan step uid", body)
        db.set_actor(self.person["uid"])
        R.freeze(pid, confirm=True)
        self.assertFalse(R.status(pid)["changed"])
        P.update_step(pid, spin["uid"], {"deviation_note": "Rotor JA-25.50 was out"})
        self.assertTrue(R.status(pid)["changed"])                                  # the reason is part of the record

    def test_reports_without_a_plan_say_nothing_about_plans(self):
        snap = R.snapshot(self.done["id"])
        self.assertNotIn("plan", snap)


class UpgradeFromV060(unittest.TestCase):
    """A database written by the delivered v0.6.0: a protocol edited in place after a plan used it, a plan with a change from
    the plan, and a report frozen in format 1."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_v060_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        folder = Path(self.tmp.name) / "data"
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        folder.mkdir(parents=True)
        con = sqlite3.connect(db.DB_PATH)
        con.executescript(FIXTURE.read_text(encoding="utf-8"))
        con.close()
        db.init_db()
        reporting.init_reporting()

    def tearDown(self):
        db.set_actor(None)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def test_protocols_get_their_first_fixed_version_and_old_reports_stay_current(self):
        proto = P.list_protocols()[0]
        self.assertEqual((proto["version"], proto["fixed"], proto["used"]), (1, True, 1))
        v = P.versions(proto["uid"])["versions"][0]
        self.assertIn("Earlier changes were made in place", v["change_note"])
        pur = next(p for p in db.state_payload()["purifications"] if p["purification_id"] == "DEMO001-E002-PUR02")
        plan = P.status(pur["id"])
        self.assertEqual((plan["protocol_version"], plan["protocol_sha256"]), (1, None))
        self.assertEqual(plan["steps"][1]["deviation_note"], "Other rotor")
        st = R.status(pur["id"])
        self.assertEqual(st["reports"][0]["report_format"], 1)
        self.assertFalse(st["changed"], "a format-1 report did not describe the plan, so the plan does not make it out of date")
        self.assertFalse(st["moved_only"])
        self.assertTrue(st["reports"][0]["integrity"]["intact"])
        db.init_db()                                                                # opening again changes nothing
        self.assertEqual(len(P.versions(proto["uid"])["versions"]), 1)


class Planning(Base):
    def test_overview_lists_what_to_prepare_equipment_and_results(self):
        ov = P.preview({"protocol_uid": self.protocol["uid"]})
        self.assertEqual(ov["mode"], "protocol")
        self.assertEqual(len(ov["steps"]), 4)
        prepare = [x["what"] for x in ov["prepare"]]
        self.assertIn("pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM", prepare)
        self.assertIn("Imidazole 2 M stock, 50 mL", prepare)
        eq = {x["what"]: x["warning"] for x in P.overview(P.get_protocol(self.protocol["uid"])["steps"], [], today=date(2026, 10, 20))["equipment"]}
        self.assertIn("In repair", eq["Sonics & Materials Vibra-Cell"])                                  # demo sonicator is in repair
        self.assertIn("HiLoad 16/600 Superdex 200 pg", eq)
        self.assertGreater(ov["results_to_record"], 15)

    def test_commit_follow_deviate_and_complete(self):
        c = P.commit({"protocol_uid": self.protocol["uid"], "expression_batch_id": self.expr["id"], "purification_date": "2026-10-20",
                      "starting_material": "Pellet tube 2 (11.9 g)"})
        pid = c["purification_id"]
        plan = c["plan"]
        self.assertEqual((plan["mode"], plan["protocol_status"], plan["results_done"]), ("protocol", "established", 0))
        self.assertEqual([s["state"] for s in plan["steps"]], ["to do"] * 4)
        pur = next(p for p in db.state_payload()["purifications"] if p["id"] == pid)
        self.assertEqual(pur["workflow_summary"], "Cell lysis → Centrifugation → Affinity → Size-exclusion (SEC)")
        spin = plan["steps"][1]
        db.create_operation({"purification_id": pid, "operation_type": spin["type"], **spin["defaults"], "rcf_xg": 30000,
                             "plan_step_uid": spin["uid"]})
        db.create_operation({"purification_id": pid, "operation_type": "Filtration", "pore_size_um": 0.45})   # not in the plan
        s = P.status(pid)
        step = s["steps"][1]
        self.assertEqual(step["state"], "recorded")
        self.assertTrue(all(r["recorded"] for r in step["results"]))
        self.assertEqual([(d["key"], d["planned"], d["recorded"]) for d in step["deviations"]], [("rcf_xg", 40000, 30000)])
        self.assertEqual([u["type"] for u in s["unplanned"]], ["Filtration"])
        s = P.update_step(pid, step["uid"], {"deviation_note": "Other rotor; 60 min instead"})
        self.assertEqual(s["steps"][1]["deviation_note"], "Other rotor; 60 min instead")
        imac = s["steps"][2]
        s = P.update_step(pid, imac["uid"], {"custom_results": {"SDS-PAGE of IMAC fractions (gel image reference)": "Gel 2026-10-20 #3",
                                                                "Not in the plan": "ignored"}})
        custom = next(r for r in s["steps"][2]["results"] if r["kind"] == "custom")
        self.assertEqual((custom["recorded"], custom["value"]), (True, "Gel 2026-10-20 #3"))
        self.assertNotIn("Not in the plan", s["steps"][2]["custom_results"])
        s = P.add_step(pid, {"type": "QC / analytics", "name": "Intact mass", "record": [{"kind": "field", "key": "result"}]})
        self.assertTrue(s["steps"][-1]["added_after_commit"])
        self.assertFalse(s["complete"])
        with db.connect() as con:                                                       # every change to the plan is in the history, with the person
            events = con.execute("SELECT action, actor_person_id FROM audit_events WHERE table_name='purification_plans' ORDER BY id").fetchall()
        self.assertEqual([e[0] for e in events], ["insert", "update", "update", "update"])
        self.assertEqual({e[1] for e in events}, {self.person["id"]})

    def test_exploratory_plan_and_retired_protocols(self):
        c = P.commit({"expression_batch_id": self.expr["id"], "steps": []})
        self.assertEqual((c["plan"]["mode"], c["plan"]["steps"]), ("exploratory", []))
        P.save_protocol({**self.protocol, "status": "retired"})
        with self.assertRaisesRegex(ValueError, "retired"):
            P.preview({"protocol_uid": self.protocol["uid"]})

    def test_purifications_without_a_plan_have_none(self):
        self.assertIsNone(P.status(self.done["id"]))

    def test_bench_sheet_escapes_what_people_write(self):
        p = P.save_protocol({"name": "<script>alert(1)</script>", "steps": [{"type": "Other / free text", "name": "<img src=x onerror=alert(2)>",
                                                                             "materials": ["<b>x</b>"], "record": [{"kind": "custom", "label": "<svg onload=alert(3)>"}]}]})
        c = P.commit({"protocol_uid": p["uid"], "expression_batch_id": self.expr["id"]})
        name, page = P.bench_sheet(c["purification_id"])
        self.assertTrue(name.endswith("_bench_sheet.html"))
        for bad in ("<script>alert", "<img src=x", "<svg onload", "<b>x</b>"):
            self.assertNotIn(bad, page)
        self.assertIn("&lt;img src=x onerror=alert(2)&gt;", page)

    def test_plans_and_protocols_travel_with_the_json_export(self):
        c = P.commit({"protocol_uid": self.protocol["uid"], "expression_batch_id": self.expr["id"]})
        payload = json.loads(json.dumps(reporting.export_payload()))
        self.assertEqual(len(payload["planning"]["plans"]), 1)
        other = tempfile.TemporaryDirectory(prefix="purifylog_plan_import_")
        try:
            folder = Path(other.name) / "data"
            db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
            db.init_db()
            reporting.init_reporting()
            db.set_actor(None)
            bad = json.loads(json.dumps(payload))
            bad["planning"]["versions"][0]["steps"][1]["defaults"]["rcf_xg"] = 1
            with self.assertRaisesRegex(ValueError, "does not match its fingerprint"):
                P.import_rows(bad["planning"])
            result = app.import_state(payload)
            self.assertEqual((result["protocols"], result["protocol_versions"], result["plans"]), (1, 1, 1))
            pur = next(p for p in db.state_payload()["purifications"] if p["purification_id"] == c["purification_code"])
            self.assertEqual(len(P.status(pur["id"])["steps"]), 4)
        finally:
            folder = Path(self.tmp.name) / "data"
            db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
            other.cleanup()

    def test_deleting_the_purification_deletes_its_plan(self):
        c = P.commit({"protocol_uid": self.protocol["uid"], "expression_batch_id": self.expr["id"]})
        labels = [x["label"] for x in db.delete_impact("purifications", c["purification_id"])["also_deleted"]]
        self.assertIn("plan", labels)
        db.delete_record("purifications", c["purification_id"])
        with db.connect() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM purification_plans").fetchone()[0], 0)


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

    def call(self, path, method="GET", payload=None):
        headers = {"X-PurifyLog-Client": "1", "Content-Type": "application/json", "X-PurifyLog-User": self.person["uid"]} if method != "GET" else {}
        req = urllib.request.Request(self.url + path, data=json.dumps(payload).encode() if payload is not None else None, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def test_the_whole_flow(self):
        status, body, _ = self.call("/api/protocols")
        listing = json.loads(body)
        self.assertEqual(status, 200)
        self.assertIn("FPLC chromatography", listing["meta"]["suggested"])
        uid = listing["protocols"][0]["uid"]
        status, body, _ = self.call("/api/plan/preview", "POST", {"protocol_uid": uid})
        self.assertEqual(status, 200)
        status, body, _ = self.call("/api/plan", "POST", {"protocol_uid": uid, "expression_batch_id": self.expr["id"]})
        self.assertEqual(status, 201, body)
        pid = json.loads(body)["purification_id"]
        plan = json.loads(self.call(f"/api/plan?purification_id={pid}")[1])["plan"]
        self.assertEqual(len(plan["steps"]), 4)
        status, body, _ = self.call("/api/plan/step", "POST", {"purification_id": pid, "step_uid": plan["steps"][0]["uid"], "deviation_note": "n"})
        self.assertEqual(status, 201)
        status, page, headers = self.call(f"/api/plan/{pid}/bench-sheet")
        self.assertEqual(status, 200)
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        self.assertIn(b"Results to record", page)
        self.assertEqual(json.loads(self.call(f"/api/plan?purification_id={self.done['id']}")[1])["plan"], None)
        status, body, _ = self.call(f"/api/protocols/from-purification?purification_id={self.done['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["draft"]["status"], "draft")
        status, body, _ = self.call(f"/api/protocols/{uid}/versions")
        self.assertEqual([v["version"] for v in json.loads(body)["versions"]], [1])
        status, page, headers = self.call(f"/api/protocols/{uid}/page?version=1")
        self.assertEqual(status, 200)
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        self.assertEqual(self.call(f"/api/protocols/{uid}/page?version=9")[0], 400)


if __name__ == "__main__":
    unittest.main()
