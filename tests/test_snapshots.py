"""Automatic safety copies: before upgrades, daily, pruning, restore, last full backup."""
import os
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import db
import demo
import reporting
from restore_backup import restore

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "v0.3.0_demo.sql"


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_snap_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        self.use("main")

    def use(self, name):
        folder = Path(self.tmp.name) / name
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"

    def tearDown(self):
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def count(self, path, table):
        con = sqlite3.connect(path)
        try:
            return con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        finally:
            con.close()

    def test_copy_is_made_before_an_upgrade_and_only_once(self):
        db.DATA_DIR.mkdir(parents=True)
        con = sqlite3.connect(db.DB_PATH)
        con.executescript(FIXTURE.read_text(encoding="utf-8"))
        con.close()
        db.init_db()
        reporting.init_reporting()
        snaps = db.list_snapshots()
        self.assertEqual([s["kind"] for s in snaps], ["before upgrade"])
        self.assertTrue(snaps[0]["name"].startswith("before-upgrade-from-v0.3.0_"))
        copy = db.snapshot_dir() / snaps[0]["name"]
        self.assertEqual(self.count(copy, "constructs"), 2)
        self.assertNotIn("uid", {r[1] for r in sqlite3.connect(copy).execute("PRAGMA table_info(constructs)")})  # the old, untouched database
        db.init_db()
        self.assertEqual(len(db.list_snapshots()), 1)

    def test_no_copy_for_a_new_database(self):
        db.init_db()
        reporting.init_reporting()
        self.assertEqual(db.list_snapshots(), [])
        self.assertIsNone(db.auto_snapshot())  # empty database: nothing to protect

    def test_failed_copy_stops_the_upgrade_before_any_change(self):
        db.DATA_DIR.mkdir(parents=True)
        con = sqlite3.connect(db.DB_PATH)
        con.executescript(FIXTURE.read_text(encoding="utf-8"))
        con.close()
        with patch.object(db, "take_snapshot", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(RuntimeError, "Nothing was changed"):
                db.init_db()
        self.assertNotIn("uid", {r[1] for r in sqlite3.connect(db.DB_PATH).execute("PRAGMA table_info(constructs)")})

    def test_daily_copies_are_spaced_and_pruned(self):
        db.init_db()
        reporting.init_reporting()
        demo.load()
        first = db.auto_snapshot()
        self.assertIsNotNone(first)
        self.assertIsNone(db.auto_snapshot())               # less than a day later
        for i in range(4):
            time.sleep(0.01)
            db.auto_snapshot(min_hours=0, keep=3)
        autos = [s for s in db.list_snapshots() if s["kind"] == "daily"]
        self.assertEqual(len(autos), 3)
        self.assertFalse(first.exists())                      # oldest removed
        with patch.dict(os.environ, {"PURIFYLOG_AUTO_SNAPSHOTS": "0"}):
            self.assertIsNone(db.auto_snapshot(min_hours=0))

    def test_restore_a_snapshot_into_a_new_folder(self):
        db.init_db()
        reporting.init_reporting()
        demo.load()
        snap = db.auto_snapshot()
        before = db.state_payload()
        db.delete_record("constructs", before["constructs"][0]["id"])   # the mistake
        target = Path(self.tmp.name) / "restored"
        restore(snap, target)
        self.use("restored")
        restored = db.state_payload()
        self.assertEqual({c["uid"] for c in restored["constructs"]}, {c["uid"] for c in before["constructs"]})
        with self.assertRaisesRegex(ValueError, "new or empty"):
            restore(snap, target)

    def test_delete_impact_counts_cascade_without_deleting(self):
        db.init_db()
        reporting.init_reporting()
        demo.load()
        st = db.state_payload()
        c = next(x for x in st["constructs"] if x["internal_id"] == "DEMO001")
        impact = {x["table"]: (x["count"], x["label"]) for x in db.delete_impact("constructs", c["id"])["also_deleted"]}
        self.assertEqual(impact["expression_batches"], (2, "expression batches"))
        self.assertEqual(impact["purifications"], (1, "purification run"))
        self.assertEqual(impact["physical_samples"][0], 12)
        self.assertNotIn("constructs", impact)
        self.assertEqual(len(db.state_payload()["constructs"]), 3)    # nothing deleted
        audit = sqlite3.connect(db.DB_PATH)
        self.assertEqual(audit.execute("SELECT COUNT(*) FROM audit_events WHERE action='delete'").fetchone()[0], 0)
        audit.close()
        with self.assertRaises(ValueError):
            db.delete_impact("constructs", 999999)


if __name__ == "__main__":
    unittest.main()
