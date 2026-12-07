"""People (ORCID), attribution, persistent IDs and migration from v0.3.0."""
import json
import sqlite3
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

import app
import db
import demo
import editions
import lab_inventory
import orcid
import reporting
import xlsx_io

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "v0.3.0_demo.sql"
CARBERRY = "0000-0002-1825-0097"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_people_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        self.use("main")

    def use(self, name, fixture=None):
        folder = Path(self.tmp.name) / name
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        if fixture:
            folder.mkdir(parents=True)
            con = sqlite3.connect(db.DB_PATH)
            con.executescript(fixture.read_text(encoding="utf-8"))
            con.close()
        db.init_db()
        reporting.init_reporting()

    def tearDown(self):
        db.set_actor(None)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def raw(self):
        return sqlite3.connect(db.DB_PATH)


class PeopleTests(Base):
    def test_orcid_or_scholar_required_and_unique(self):
        with self.assertRaisesRegex(ValueError, "ORCID iD"):
            db.create_person({"display_name": "No identifier"})
        with self.assertRaisesRegex(ValueError, "check digit"):
            db.create_person({"display_name": "Typo", "orcid": "0000-0002-1825-0098"})
        a = db.create_person({"display_name": "A", "orcid": "https://orcid.org/" + CARBERRY})
        b = db.create_person({"display_name": "B", "google_scholar_id": "https://scholar.google.com/citations?user=AbCdEfGhIjKl"})
        with self.assertRaisesRegex(ValueError, "already belongs to A"):
            db.create_person({"display_name": "C", "orcid": CARBERRY})
        people = {p["display_name"]: p for p in db.state_payload()["people"]}
        self.assertEqual(people["A"]["orcid"], CARBERRY)
        self.assertEqual(people["A"]["orcid_status"], "format_checked")
        self.assertEqual(people["B"]["google_scholar_url"], "https://scholar.google.com/citations?user=AbCdEfGhIjKl")
        db.update_person(b["id"], {"orcid": "0000-0001-5109-3700"})
        self.assertEqual(next(p for p in db.state_payload()["people"] if p["id"] == b["id"])["orcid"], "0000-0001-5109-3700")
        self.assertNotEqual(a["uid"], b["uid"])

    def test_changes_are_attributed_and_audited(self):
        ana = db.create_person({"display_name": "Ana", "orcid": CARBERRY})
        ben = db.create_person({"display_name": "Ben", "orcid": "0000-0001-5109-3700"})
        db.set_actor(ana["uid"])
        c = db.create_construct({"internal_id": "ATT1", "target_name": "Attributed"})
        db.set_actor(ben["uid"])
        reporting.save_metadata({"entity_type": "constructs", "record_id": c["id"], "expected_revision": 0, "fields": {"gene_name": "ATT1"}})
        db.set_actor(None)
        rec = next(x for x in db.state_payload()["constructs"] if x["id"] == c["id"])
        self.assertEqual(rec["created_by"], ana["id"])
        self.assertEqual(rec["last_edited_by"], ben["id"])
        events = reporting.audit_payload(10)
        self.assertEqual(events[0]["actor_name"], "Ben")
        self.assertEqual(events[0]["table_name"], "reporting_metadata:constructs")
        # the actor row is cleared after each transaction
        self.assertIsNone(self.raw().execute("SELECT person_id FROM session_actor").fetchone()[0])

    def test_unknown_or_inactive_user_is_rejected(self):
        db.set_actor("4b4f8e0e-0000-4000-8000-000000000000")
        with self.assertRaisesRegex(ValueError, "not in this database"):
            db.create_construct({"target_name": "x"})
        db.set_actor(None)
        p = db.create_person({"display_name": "Gone", "orcid": CARBERRY, "active": False})
        db.set_actor(p["uid"])
        with self.assertRaisesRegex(ValueError, "no longer active"):
            db.create_construct({"target_name": "x"})

    def test_inventory_people_sheet_round_trip(self):
        db.create_person({"display_name": "Ana", "orcid": CARBERRY})
        sheets = lab_inventory.export_sheets()
        rows = sheets["People"]["rows"]
        header = rows[0]
        self.assertIn("ORCID iD", header)
        self.assertIn("Persistent ID (read only)", header)
        col = {h.rstrip(" *"): i for i, h in enumerate(header)}
        new = [None] * len(header)
        new[col["Name"]] = "Ben"
        new[col["ORCID iD"]] = "https://orcid.org/0000-0001-5109-3700"
        new[col["Institution ROR ID"]] = "https://ror.org/05gq02987"
        bad = [None] * len(header)
        bad[col["Name"]] = "Nobody"
        typo = [None] * len(header)
        typo[col["Name"]] = "Typo"
        typo[col["ORCID iD"]] = "0000-0002-1825-0098"
        edited = rows + [new]
        sheets["People"]["rows"] = edited + [bad, typo]
        preview = lab_inventory.preview(xlsx_io.write_xlsx(sheets))
        self.assertFalse(preview["can_apply"])
        messages = " ".join(e["error"] for e in preview["errors"])
        self.assertIn("ORCID iD (preferred) or a Google Scholar", messages)
        self.assertIn("check digit", messages)
        sheets["People"]["rows"] = edited
        raw = xlsx_io.write_xlsx(sheets)
        preview = lab_inventory.preview(raw)
        self.assertTrue(preview["can_apply"], preview["errors"])
        self.assertEqual([c["action"] for c in preview["changes"]], ["new"])
        lab_inventory.apply(raw, preview["file_sha256"])
        ben = next(p for p in db.state_payload()["people"] if p["display_name"] == "Ben")
        self.assertEqual((ben["orcid"], ben["ror_id"]), ("0000-0001-5109-3700", "05gq02987"))
        self.assertTrue(ben["uid"])

    def test_host_strain_identifiers_from_inventory(self):
        sheets = lab_inventory.export_sheets()
        rows = sheets["Host strains"]["rows"]
        col = {h.rstrip(" *"): i for i, h in enumerate(rows[0])}
        row = next(r for r in rows[1:] if r[col["Strain / cell line"]] == "HEK293")
        row[col["NCBI Taxonomy ID"]] = 9606.0   # Excel stores typed numbers as floats
        row[col["Cellosaurus / RRID"]] = "RRID:CVCL_0045"
        raw = xlsx_io.write_xlsx(sheets)
        lab_inventory.apply(raw, lab_inventory.preview(raw)["file_sha256"])
        hek = next(h for h in db.state_payload()["host_strains"] if h["name"] == "HEK293")
        self.assertEqual((hek["ncbi_taxonomy_id"], hek["cellosaurus_id"]), ("9606", "CVCL_0045"))


    def test_record_history_lists_field_changes_with_people(self):
        ana = db.create_person({"display_name": "Ana", "orcid": CARBERRY})
        db.set_actor(ana["uid"])
        c = db.create_construct({"internal_id": "HIS1", "target_name": "History", "notes": "first"})
        db.update_construct(c["id"], {"notes": "second"})
        db.update_construct(c["id"], {"notes": "second"})            # no real change: not listed
        reporting.save_metadata({"entity_type": "constructs", "record_id": c["id"], "expected_revision": 0, "fields": {"uniprot_accession": "p00918"}})
        db.set_actor(None)
        h = reporting.record_history("constructs", c["id"])
        self.assertEqual([(e["action"], e["part"]) for e in h], [("insert", "EXPERT details"), ("update", "record"), ("insert", "record")])
        self.assertEqual(h[0]["changes"], [{"field": "uniprot_accession", "label": "UniProt accession", "before": None, "after": "P00918"}])
        self.assertEqual(h[1]["changes"], [{"field": "notes", "label": "notes", "before": "first", "after": "second"}])
        self.assertTrue(all(e["actor_name"] == "Ana" for e in h))
        with self.assertRaises(ValueError):
            reporting.record_history("people", 1)

class _MockOrcid(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = None
        if self.path.endswith(f"{CARBERRY}/person"):
            body = {"name": {"given-names": {"value": "Josiah"}, "family-name": {"value": "Carberry"}, "credit-name": None},
                    "researcher-urls": {"researcher-url": [{"url": {"value": "https://scholar.google.com/citations?user=AbCdEfGhIjKl"}}]}}
        elif self.path.endswith(f"{CARBERRY}/employments"):
            body = {"affiliation-group": [
                {"summaries": [{"employment-summary": {"start-date": {"year": {"value": "2001"}}, "end-date": {"year": {"value": "2005"}},
                                                       "organization": {"name": "Old place"}}}]},
                {"summaries": [{"employment-summary": {"department-name": "Psychoceramics", "start-date": {"year": {"value": "2010"}}, "end-date": None,
                                                       "organization": {"name": "Brown University", "disambiguated-organization": {
                                                           "disambiguated-organization-identifier": "https://ror.org/05gq02987", "disambiguation-source": "ROR"}}}}]}]}
        if body is None:
            self.send_response(404)
            self.end_headers()
            return
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)


class OrcidLookupTests(Base):
    def test_lookup_parses_name_current_employer_and_scholar(self):
        server = HTTPServer(("127.0.0.1", 0), _MockOrcid)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with patch.dict("os.environ", {"PURIFYLOG_ORCID_API": f"http://127.0.0.1:{server.server_port}/v3.0"}):
                r = orcid.lookup("https://orcid.org/" + CARBERRY)
                self.assertEqual(r["name"], "Josiah Carberry")
                self.assertEqual(r["affiliation"], "Psychoceramics, Brown University")
                self.assertEqual(r["ror_id"], "05gq02987")
                self.assertEqual(r["google_scholar_id"], "AbCdEfGhIjKl")
                with self.assertRaisesRegex(ValueError, "no public record"):
                    orcid.lookup("0000-0001-5109-3700")
        finally:
            server.shutdown()
            server.server_close()

    def test_offline_lookup_gives_a_clear_message(self):
        with patch.dict("os.environ", {"PURIFYLOG_ORCID_API": "http://127.0.0.1:9/v3.0"}):
            with self.assertRaisesRegex(ValueError, "Could not reach orcid.org"):
                orcid.lookup(CARBERRY)


class PersistentIdTests(Base):
    def test_every_record_gets_an_immutable_unique_id(self):
        demo.load()
        con = self.raw()
        for table in db.UID_TABLES:
            n, missing, distinct = con.execute(f'SELECT COUNT(*), SUM(uid IS NULL), COUNT(DISTINCT uid) FROM "{table}"').fetchone()
            self.assertFalse(missing, table)
            self.assertEqual(n, distinct, table)
            if n:
                self.assertTrue(db.UID_RE.fullmatch(con.execute(f'SELECT uid FROM "{table}" LIMIT 1').fetchone()[0]))
        rid = con.execute("SELECT id FROM constructs LIMIT 1").fetchone()[0]
        with self.assertRaisesRegex(sqlite3.DatabaseError, "cannot be changed"):
            con.execute("UPDATE constructs SET uid='00000000-0000-4000-8000-000000000000' WHERE id=?", (rid,))
        con.rollback()
        con.close()
        # an insert by another tool without a uid still gets one
        con = self.raw()
        con.execute("INSERT INTO constructs(internal_id,target_name,created_at,updated_at) VALUES('EXT1','external','x','x')")
        con.commit()
        self.assertTrue(db.UID_RE.fullmatch(con.execute("SELECT uid FROM constructs WHERE internal_id='EXT1'").fetchone()[0]))
        con.close()

    def test_deleted_ids_are_retired_and_resolvable(self):
        demo.load()
        st = db.state_payload()
        c = next(x for x in st["constructs"] if x["internal_id"] == "DEMO003")
        e = next(x for x in st["expressions"] if x["construct_id"] == c["id"])
        self.assertEqual(db.resolve_uid("urn:uuid:" + c["uid"])["record_id"], c["id"])
        db.delete_record("constructs", c["id"])     # cascades to its expression batch
        r = db.resolve_uid(c["uid"])
        self.assertEqual((r["status"], r["code"]), ("deleted", "DEMO003"))
        self.assertEqual(db.resolve_uid(e["uid"])["status"], "deleted")
        self.assertFalse(db.resolve_uid("00000000-0000-4000-8000-000000000000")["found"])
        with self.assertRaises(ValueError):
            db.resolve_uid("DEMO003")

    def test_json_round_trip_keeps_ids_people_and_settings(self):
        demo.load()
        db.save_settings({"lab_name": "Lab A", "institution_ror": "05gq02987", "export_license": "CC-BY-4.0"})
        before = db.state_payload()
        payload = json.loads(json.dumps(reporting.export_payload()))
        self.use("second")
        with db.atomic():
            app.import_state(payload)
        after = db.state_payload()
        for key in ("constructs", "plates", "expressions", "purifications", "operations", "pools", "equipment_instances", "column_instances"):
            self.assertEqual({x["uid"] for x in before[key]}, {x["uid"] for x in after[key]}, key)
        self.assertEqual({(s["sample_code"], s["uid"]) for s in before["physical_samples"]},
                         {(s["sample_code"], s["uid"]) for s in after["physical_samples"]})
        self.assertEqual([p["uid"] for p in before["people"]], [p["uid"] for p in after["people"]])
        self.assertEqual(after["settings"]["lab_name"], "Lab A")
        self.assertNotEqual(before["settings"]["database_uid"], after["settings"]["database_uid"])


class MigrationTests(Base):
    def test_v030_database_upgrades_without_rewriting_history(self):
        self.use("v030", FIXTURE)
        con = self.raw()
        self.assertEqual(con.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0], 38)  # history unchanged
        for table in db.UID_TABLES:
            self.assertFalse(con.execute(f'SELECT SUM(uid IS NULL) FROM "{table}"').fetchone()[0], table)
        trig = con.execute("SELECT sql FROM sqlite_master WHERE name='audit_constructs_update'").fetchone()[0]
        self.assertIn("actor_person_id", trig)
        self.assertIn("WHEN OLD.uid IS NOT NULL", trig)
        con.close()
        # restarting changes nothing
        db.init_db()
        reporting.init_reporting()
        self.assertEqual(self.raw().execute("SELECT COUNT(*) FROM audit_events").fetchone()[0], 38)
        # existing records still report the same EXPERT values; new edits are attributed
        records = reporting.reporting_payload()["expert_records"]
        self.assertEqual(len(records), 3 if editions.has("science") else 0)
        p = db.create_person({"display_name": "Ana", "orcid": CARBERRY})
        db.set_actor(p["uid"])
        c = db.state_payload()["constructs"][0]
        db.update_construct(c["id"], {"notes": "edited after upgrade"})
        db.set_actor(None)
        c = next(x for x in db.state_payload()["constructs"] if x["id"] == c["id"])
        self.assertIsNone(c["created_by"])
        self.assertEqual(c["last_edited_by"], p["id"])
        self.assertGreaterEqual(tuple(int(x) for x in db.APP_VERSION.split(".")), (0, 4, 0))


    def test_interrupted_upgrade_leaves_database_intact_and_retry_works(self):
        folder = Path(self.tmp.name) / "interrupted"
        folder.mkdir()
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        con = sqlite3.connect(db.DB_PATH)
        con.executescript(FIXTURE.read_text(encoding="utf-8"))
        before = {t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in ("constructs", "expression_batches", "pools", "audit_events", "reporting_metadata")}
        con.close()
        # 1. failure after IDs were filled, before commit: everything rolls back
        with patch.object(db, "_ensure_settings", side_effect=RuntimeError("power cut")):
            with self.assertRaises(RuntimeError):
                db.init_db()
        con = self.raw()
        self.assertNotIn("uid", {r[1] for r in con.execute("PRAGMA table_info(constructs)")})
        self.assertTrue(con.execute("SELECT 1 FROM sqlite_master WHERE name='audit_constructs_update'").fetchone())
        self.assertEqual({t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in before}, before)
        con.close()
        # 2. database part done, failure while rebuilding the history triggers
        db.init_db()
        original = reporting.init_reporting

        def failing():
            raise RuntimeError("crash while rebuilding triggers")
        with patch.object(reporting, "init_reporting", side_effect=failing):
            with self.assertRaises(RuntimeError):
                reporting.init_reporting()
        # 3. next start completes the upgrade; history and edits work
        db.init_db()
        original()
        con = self.raw()
        self.assertEqual({t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in before}, before)
        self.assertEqual(con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND name LIKE 'audit_%_update'").fetchone()[0],
                         len(reporting.AUDITED_TABLES))
        con.close()
        c = db.state_payload()["constructs"][0]
        db.update_construct(c["id"], {"notes": "after interrupted upgrade"})
        con = self.raw()
        self.assertEqual(con.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0], before["audit_events"] + 1)
        con.close()

if __name__ == "__main__":
    unittest.main()
