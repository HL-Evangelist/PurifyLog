import json
import tempfile
import unittest
from pathlib import Path

import app
import db
import demo
import reporting


class JsonRoundTripTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_rt_test_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR

    def tearDown(self):
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def use(self, name):
        folder = Path(self.tmp.name) / name
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        db.init_db()
        reporting.init_reporting()

    def test_demo_survives_json_export_and_import(self):
        self.use("a")
        demo.load()
        reporting.save_outcome_definitions({"items": [{"stage": "scale_up", "outcome": "low_yield", "readout": "A280", "definition": "< 2 mg/L"}]})
        payload = json.loads(json.dumps(reporting.export_payload()))
        before = reporting.reporting_payload()["expert_records"]
        self.use("b")
        with db.atomic():
            app.import_state(payload)
        after = reporting.reporting_payload()["expert_records"]
        self.assertEqual(len(before), len(after))
        self.assertEqual([r["values"] for r in before], [r["values"] for r in after])
        self.assertEqual(reporting.outcome_definitions()[0]["definition"], "< 2 mg/L")
        inst = {i["asset_tag"]: i for i in db.state_payload()["equipment_instances"]}
        self.assertIn("CEN-01", inst)
        self.assertIsNotNone(inst["CEN-01"]["next_service_due"])

    def test_demo_refuses_non_empty_database(self):
        self.use("c")
        demo.load()
        with self.assertRaises(ValueError):
            demo.load()


if __name__ == "__main__":
    unittest.main()
