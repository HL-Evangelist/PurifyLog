import tempfile
import unittest
from pathlib import Path

import db
import demo
import quality  # noqa: F401  science module: these checks belong to the editions that have it
import reporting


class QualityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_quality_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        folder = Path(self.tmp.name)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        db.init_db()
        reporting.init_reporting()
        demo.load()
        self.st = db.state_payload()

    def tearDown(self):
        db.set_actor(None)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def issues(self):
        return [(i["level"], i["code"], i["message"]) for i in reporting.reporting_payload()["quality"]]

    def meta(self, entity, rid, fields):
        m = reporting.metadata_map().get(f"{entity}:{rid}", {"revision": 0, "fields": {}})
        reporting.save_metadata({"entity_type": entity, "record_id": rid, "expected_revision": m["revision"], "fields": {**m["fields"], **fields}})

    def test_clean_demo_has_no_issues(self):
        self.assertEqual(self.issues(), [])

    def test_unit_mistakes_are_caught(self):
        e = next(x for x in self.st["expressions"] if x["expression_id"] == "DEMO001-E002")
        db.update_expression(e["id"], {"culture_volume_l": 2000, "temperature_c": 180})
        pool = next(x for x in self.st["pools"] if x["pool_id"].endswith("P02"))
        db.update_pool(pool["id"], {"concentration_mg_ml": 6000})
        text = " | ".join(m for _, _, m in self.issues())
        for expected in ("180 °C is outside", "2000 L: was it entered in mL", "more than 20% of the wet pellet", "6000 mg/mL is above 200"):
            self.assertIn(expected, text)

    def test_contradictions_are_problems(self):
        e = next(x for x in self.st["expressions"] if x["expression_id"] == "DEMO001-E002")
        p = next(x for x in self.st["purifications"] if x["expression_batch_id"] == e["id"])
        self.meta("expressions", e["id"], {"outcome": "no_expression"})
        db.update_purification(p["id"], {"purification_date": "2026-09-01"})   # harvest was 2026-09-21
        c = next(x for x in self.st["constructs"] if x["internal_id"] == "DEMO001")
        self.meta("constructs", c["id"], {"coding_dna_sequence": "ATGAAATAA"})
        db.create_construct({"internal_id": "DUP1", "target_name": "copy", "sequence": c["sequence"]})
        issues = self.issues()
        problems = [m for level, _, m in issues if level == "problem"]
        self.assertTrue(any("is marked purified" in m for m in problems))
        self.assertTrue(any("before the harvest date" in m for m in problems))
        self.assertTrue(any(m.startswith("C1 translation differs") for m in problems))
        self.assertTrue(any(code == "DUP1" and "duplicate construct" in m for _, code, m in issues))


if __name__ == "__main__":
    unittest.main()
