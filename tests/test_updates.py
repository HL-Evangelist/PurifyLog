import tempfile
import unittest
from pathlib import Path

import db
import reporting


class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_update_test_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        folder = Path(self.tmp.name)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        db.init_db()
        reporting.init_reporting()
        self.c = db.create_construct({"internal_id": "UPD1", "target_name": "Edit me",
                                      "physical_stocks": [{"stock_type": "Plasmid DNA", "label": "tube 1", "location": {"storage_unit": "-20°C freezer", "box": "A"}}]})
        self.e = db.create_expression({"construct_id": self.c["id"], "host": "BL21(DE3)", "medium": "TB", "culture_volume_l": 1,
                                       "antibiotics": [{"name": "Kanamycin", "concentration": 50, "unit": "µg/mL"}],
                                       "pellet_tube_count": 2, "pellet_masses_g": [5, 6],
                                       "pellet_locations": [{"storage_unit": "-80°C freezer", "position": "A1"}, {"storage_unit": "-80°C freezer", "position": "A2"}]})

    def tearDown(self):
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def expression(self):
        return next(x for x in db.state_payload()["expressions"] if x["id"] == self.e["id"])

    def sample(self, code):
        return next(s for s in db.state_payload()["physical_samples"] if s["sample_code"] == code)

    def test_edit_expression_keeps_pellet_history(self):
        db.update_expression(self.e["id"], {"temperature_c": 18, "culture_volume_l": 2, "pellet_tube_count": 3, "pellet_masses_g": [5.5, 6, 7],
                                            "pellet_locations": [{"storage_unit": "-80°C freezer", "position": "B1"}, {"storage_unit": "-80°C freezer", "position": "A2"}, {}],
                                            "antibiotics": [{"name": "Ampicillin", "concentration": 100, "unit": "µg/mL"}]})
        e = self.expression()
        self.assertEqual(e["temperature_c"], 18)
        self.assertEqual(e["pellet_masses_g"], [5.5, 6, 7])
        self.assertEqual(e["antibiotics"][0]["name"], "Ampicillin")
        moved = self.sample(f"{e['expression_id']}-PEL01")
        self.assertEqual(moved["location"]["position"], "B1")
        self.assertEqual(len(moved["location_history"]), 2)
        unchanged = self.sample(f"{e['expression_id']}-PEL02")
        self.assertEqual(len(unchanged["location_history"]), 1)
        db.update_expression(self.e["id"], {"pellet_tube_count": 1, "pellet_masses_g": [5.5], "pellet_locations": [{}]})
        self.assertEqual(self.expression()["pellet_tube_count"], 1)
        self.assertEqual(len(self.sample(f"{e['expression_id']}-PEL01")["location_history"]), 2)

    def test_partial_expression_update_leaves_children_alone(self):
        db.update_expression(self.e["id"], {"notes": "only notes"})
        e = self.expression()
        self.assertEqual(e["notes"], "only notes")
        self.assertEqual(e["pellet_tube_count"], 2)
        self.assertEqual(e["antibiotics"][0]["name"], "Kanamycin")
        self.assertEqual(e["host"], "BL21(DE3)")

    def test_edit_construct_keeps_stock_location_history(self):
        db.update_construct(self.c["id"], {"physical_stocks": [{"stock_type": "Plasmid DNA", "label": "tube 1", "location": {"storage_unit": "-20°C freezer", "box": "B"}},
                                                               {"stock_type": "Glycerol stock", "label": "gly", "location": {"storage_unit": "-80°C freezer"}}]})
        stock = self.sample("UPD1-STK01")
        self.assertEqual(stock["location"]["box"], "B")
        self.assertEqual(len(stock["location_history"]), 2)
        self.assertEqual(self.sample("UPD1-STK02")["sample_type"], "Glycerol stock")

    def test_edit_purification_pool_and_plate(self):
        pur = db.create_purification({"expression_batch_id": self.e["id"], "starting_material": "Pellet"})
        db.update_purification(pur["id"], {"purification_date": "2026-10-01", "workflow_summary": "IMAC → SEC", "location": {"storage_unit": "Cold room"}})
        p = next(x for x in db.state_payload()["purifications"] if x["id"] == pur["id"])
        self.assertEqual(p["workflow_summary"], "IMAC → SEC")
        self.assertEqual(p["location"]["storage_unit"], "Cold room")
        pool = db.create_pool({"purification_id": pur["id"], "label": "IMAC eluate", "volume_ml": 10, "concentration_mg_ml": 1})
        db.update_pool(pool["id"], {"volume_ml": 9.5, "status": "Frozen", "location": {"storage_unit": "-80°C freezer"}})
        po = next(x for x in db.state_payload()["pools"] if x["id"] == pool["id"])
        self.assertEqual(po["volume_ml"], 9.5)
        self.assertAlmostEqual(po["yield_mg"], 9.5)
        self.assertEqual(po["aliquots"][0]["volume_ml"], 9.5)
        self.assertEqual(po["location"]["storage_unit"], "-80°C freezer")
        plate = db.create_plate({"construct_id": self.c["id"], "host": "BL21(DE3)", "antibiotics": [{"name": "Kanamycin"}]})
        db.update_plate(plate["id"], {"medium": "LB agar", "antibiotics": [{"name": "Kanamycin"}, {"name": "Chloramphenicol"}]})
        pl = next(x for x in db.state_payload()["plates"] if x["id"] == plate["id"])
        self.assertEqual(pl["medium"], "LB agar")
        self.assertEqual([a["name"] for a in pl["antibiotics"]], ["Kanamycin", "Chloramphenicol"])

    def test_update_missing_record_raises(self):
        for fn in (db.update_expression, db.update_plate, db.update_purification, db.update_pool):
            with self.assertRaises(ValueError):
                fn(99999, {})


if __name__ == "__main__":
    unittest.main()
