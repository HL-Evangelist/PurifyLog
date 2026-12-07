import io
import tempfile
import unittest
from pathlib import Path

import db
import lab_inventory as inv
import reporting
import xlsx_io

try:
    import openpyxl
except ImportError:  # pragma: no cover - the application itself never needs openpyxl
    openpyxl = None


class LabInventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_inventory_test_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        folder = Path(self.tmp.name)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        db.init_db()
        reporting.init_reporting()

    def tearDown(self):
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def workbook(self):
        return xlsx_io.write_xlsx(inv.export_sheets())

    def edit(self, raw, sheet, rows):
        """Simulate a person adding rows in Excel (openpyxl writes shared strings and styles like Excel)."""
        wb = openpyxl.load_workbook(io.BytesIO(raw))
        ws = wb[sheet]
        header = [c.value for c in ws[1]]
        for row in rows:
            ws.append([row.get(h.rstrip(" *"), row.get(h)) for h in header])
        out = io.BytesIO()
        wb.save(out)
        return out.getvalue()

    def test_export_contains_seeded_equipment_and_reimports_without_changes(self):
        raw = self.workbook()
        sheets = xlsx_io.read_sheets(raw)
        self.assertIn("How to use", sheets)
        models = sheets["Equipment models"]
        self.assertEqual(models[0][:3], ["Manufacturer *", "Category *", "Model *"])
        self.assertTrue(any(r[2] == "Avanti J-15R" for r in models[1:]))
        plan = inv.preview(raw)
        self.assertEqual(plan["errors"], [])
        self.assertEqual(plan["changes"], [])

    @unittest.skipIf(openpyxl is None, "openpyxl not installed")
    def test_add_centrifuge_rotor_and_column_from_excel(self):
        raw = self.workbook()
        raw = self.edit(raw, "Instruments", [{"Asset tag": "CEN-02", "Display name": "Floor centrifuge", "Manufacturer": "Beckman Coulter",
                                              "Category": "Centrifuge", "Model": "Avanti JXN-26", "Status": "active",
                                              "Next service due": "2027-03-01", "Site / lab": "Lab 2.14", "Room / area": "Bay A"}])
        raw = self.edit(raw, "Rotors", [{"Manufacturer": "Beckman Coulter", "Rotor": "JLA-8.1000", "Type": "Fixed angle", "Max rpm": 8000,
                                         "Compatible centrifuge models": "Avanti JXN-26; Avanti J-15R"}])
        raw = self.edit(raw, "Columns", [{"Asset tag": "SEC-200-03", "Manufacturer": "Cytiva", "Column model": "Superdex 200 Increase 10/300 GL", "Runs": 12}])
        raw = self.edit(raw, "Host strains", [{"Strain / cell line": "Expi293F", "Organism": "Homo sapiens"}])
        plan = inv.preview(raw)
        self.assertEqual(plan["errors"], [])
        self.assertEqual(plan["counts"]["Instruments"], {"new": 1, "update": 0})
        self.assertEqual(plan["counts"]["Rotors"], {"new": 1, "update": 0})
        result = inv.apply(raw, plan["file_sha256"])
        self.assertEqual(result["applied"], 4)
        state = db.state_payload()
        inst = next(i for i in state["equipment_instances"] if i["asset_tag"] == "CEN-02")
        self.assertEqual(inst["status"], "Active")
        self.assertEqual(inst["model_name"], "Avanti JXN-26")
        self.assertEqual(inst["location"]["site"], "Lab 2.14")
        rotor = next(r for r in state["rotor_models"] if r["name"] == "JLA-8.1000")
        compat = {c["equipment_model_id"] for c in state["equipment_rotor_compatibility"] if c["rotor_model_id"] == rotor["id"]}
        self.assertEqual(len(compat), 2)
        self.assertTrue(any(c["asset_tag"] == "SEC-200-03" and c["run_count"] == 12 for c in state["column_instances"]))
        # second round trip: export again, nothing to change
        again = inv.preview(self.workbook())
        self.assertEqual(again["changes"], [])

    @unittest.skipIf(openpyxl is None, "openpyxl not installed")
    def test_edits_update_and_blanks_keep_values(self):
        raw = self.edit(self.workbook(), "Instruments", [{"Asset tag": "SON-01", "Manufacturer": "Sonics & Materials", "Category": "Sonicator",
                                                          "Model": "Vibra-Cell", "Serial number": "VC-123", "Notes": "Probe 6 mm"}])
        inv.apply(raw, inv.preview(raw)["file_sha256"])
        wb = openpyxl.load_workbook(io.BytesIO(self.workbook()))
        ws = wb["Instruments"]
        header = [c.value.rstrip(" *") for c in ws[1]]
        row = next(r for r in ws.iter_rows(min_row=2) if r[0].value == "SON-01")
        row[header.index("Status")].value = "In repair"
        row[header.index("Notes")].value = None  # blank keeps the stored note
        out = io.BytesIO(); wb.save(out)
        plan = inv.preview(out.getvalue())
        self.assertEqual(len(plan["changes"]), 1)
        self.assertEqual(plan["changes"][0]["changes"], {"status": {"before": "Active", "after": "In repair"}})
        inv.apply(out.getvalue(), plan["file_sha256"])
        inst = next(i for i in db.state_payload()["equipment_instances"] if i["asset_tag"] == "SON-01")
        self.assertEqual(inst["status"], "In repair")
        self.assertEqual(inst["notes"], "Probe 6 mm")

    @unittest.skipIf(openpyxl is None, "openpyxl not installed")
    def test_errors_block_the_whole_import(self):
        raw = self.edit(self.workbook(), "Instruments", [{"Asset tag": "X-1", "Manufacturer": "Acme", "Category": "Centrifuge", "Model": "Z", "Status": "Broken"},
                                                         {"Asset tag": "X-2", "Manufacturer": "Acme", "Category": "Centrifuge", "Model": "Z"}])
        raw = self.edit(raw, "Columns", [{"Asset tag": "C-9", "Manufacturer": "Cytiva", "Column model": "Imaginary 9000"}])
        raw = self.edit(raw, "Rotors", [{"Manufacturer": "Acme", "Rotor": "R1", "Max rpm": "fast"}])
        plan = inv.preview(raw)
        self.assertFalse(plan["can_apply"])
        msgs = " | ".join(e["error"] for e in plan["errors"])
        self.assertIn("choose one of", msgs)
        self.assertIn("Imaginary 9000", msgs)
        self.assertIn("not a number", msgs)
        with self.assertRaises(ValueError):
            inv.apply(raw, plan["file_sha256"])
        self.assertFalse(any(i["asset_tag"] == "X-2" for i in db.state_payload()["equipment_instances"]))

    def test_untagged_instrument_is_matched_by_id_placeholder(self):
        model = db.state_payload()["equipment_models"][0]
        db.create_equipment_instance({"equipment_model_id": model["id"], "display_name": "Old unit"})
        raw = self.workbook()
        rows = xlsx_io.read_sheets(raw)["Instruments"]
        self.assertTrue(rows[1][0].startswith("#"))
        self.assertEqual(inv.preview(raw)["changes"], [])

    def test_apply_requires_the_previewed_file(self):
        raw = self.workbook()
        with self.assertRaises(ValueError):
            inv.apply(raw, "0" * 64)

    def test_excel_serial_dates_are_converted(self):
        self.assertEqual(inv._cell(46082, "date", False), "2026-03-01")
        self.assertEqual(inv._cell(44620, "date", True), "2026-03-01")
        with self.assertRaises(ValueError):
            inv._cell("next week", "date", False)


if __name__ == "__main__":
    unittest.main()
