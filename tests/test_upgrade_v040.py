"""Opening a database made by the delivered v0.4.0 must keep everything exactly as it was.

The fixture was written by the v0.4.0 code itself: demo data, a person (Google Scholar),
lab settings, an attributed edit, a deleted record and a moved tube.
"""
import sqlite3
import tempfile
import unittest
from pathlib import Path

import db
import reporting

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "v0.4.0_demo.sql"


def snapshot(path):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    out = {"uids": {}, "rows": {}}
    for table in db.UID_TABLES:
        out["uids"][table] = {r["id"]: r["uid"] for r in con.execute(f'SELECT id, uid FROM "{table}"')}
    for table in ("audit_events", "retired_ids", "people", "app_settings", "sample_location_history", "storage_locations",
                  "constructs", "expression_batches", "purifications", "operations", "pools", "physical_samples", "plates",
                  "reporting_metadata", "host_strains", "outcome_definitions"):
        out["rows"][table] = [dict(r) for r in con.execute(f'SELECT * FROM "{table}" ORDER BY rowid')]
    con.close()
    return out


def same_columns(after_rows, before_rows):
    """Rows after the upgrade, keeping only the columns that existed before (new columns are allowed)."""
    keys = before_rows[0].keys() if before_rows else []
    return [{k: r.get(k) for k in keys} for r in after_rows]


class UpgradeFromV040Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_v040_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        folder = Path(self.tmp.name) / "data"
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        folder.mkdir(parents=True)
        con = sqlite3.connect(db.DB_PATH)
        con.executescript(FIXTURE.read_text(encoding="utf-8"))
        con.close()
        self.before = snapshot(db.DB_PATH)

    def tearDown(self):
        db.set_actor(None)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def open_v041(self):
        db.init_db()
        reporting.init_reporting()

    def test_nothing_recorded_in_v040_changes(self):
        self.open_v041()
        after = snapshot(db.DB_PATH)
        self.assertEqual(after["uids"], self.before["uids"], "persistent IDs must not change")
        for table, rows in self.before["rows"].items():
            self.assertTrue(rows or table in ("outcome_definitions",), f"fixture has no {table} rows")
            self.assertEqual(same_columns(after["rows"][table], rows), rows, f"{table} changed during the upgrade")
        self.open_v041()                                      # a second start changes nothing either
        self.assertEqual(snapshot(db.DB_PATH)["rows"]["audit_events"], self.before["rows"]["audit_events"])

    def test_settings_salt_and_attribution_survive(self):
        settings_before = {r["key"]: r["value"] for r in self.before["rows"]["app_settings"]}
        self.open_v041()
        with db.connect() as con:
            settings = {k: v for k, v in con.execute("SELECT key, value FROM app_settings")}
        for key in ("database_uid", "anonymisation_salt", "lab_name"):
            self.assertEqual(settings[key], settings_before[key], key)   # same salt = same pseudonyms in exports
        state = db.state_payload()
        ana = next(p for p in state["people"] if p["display_name"] == "Ana Testa")
        edited = next(c for c in state["constructs"] if c.get("notes") == "edited in v0.4.0 by Ana")
        self.assertEqual(edited["last_edited_by"], ana["id"])
        moved = next(s for s in state["physical_samples"] if s["location"].get("box") == "Moved box")
        self.assertEqual((moved["location"]["site"], moved["location"]["position"]), ("Lab 2", "C3"))
        self.assertEqual(db.resolve_uid(self.before["rows"]["retired_ids"][0]["uid"])["status"], "deleted")

    def test_new_features_work_on_the_upgraded_database(self):
        self.open_v041()
        self.assertTrue(any(s["kind"] == "before upgrade" for s in db.list_snapshots()))
        state = db.state_payload()
        self.assertEqual(len(state["chemicals"]), 24)
        payload = reporting.reporting_payload()
        self.assertEqual(payload["quality"], [])                      # Data checks run and find nothing wrong
        tube = state["physical_samples"][0]
        db.move_physical_sample(tube["id"], {"box": "New box", "position": "A1"}, "Moved after upgrade")
        self.assertEqual(next(s for s in db.state_payload()["physical_samples"] if s["id"] == tube["id"])["location"]["box"], "New box")


if __name__ == "__main__":
    unittest.main()
