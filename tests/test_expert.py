import json
import tempfile
import unittest
from pathlib import Path

import db
import expert
import reporting as r
import xlsx_io


class ExpertTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_expert_test_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        folder = Path(self.tmp.name)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        db.init_db()
        r.init_reporting()
        self.c = db.create_construct({"internal_id": "SECRET-KINASE-01", "target_name": "Kinase Zeta 2", "tag_fusion": "His-KZ2",
                                      "domain_boundaries": "S2-K260", "sequence": "MHHHHHHSHHWGYGK", "source_organism": "Homo sapiens",
                                      "vector_backbone": "pET28b", "notes": "Project Falcon"})
        self.e = db.create_expression({"construct_id": self.c["id"], "host": "BL21(DE3)", "medium": "TB", "culture_volume_l": 2,
                                       "temperature_c": 18, "induction": "IPTG"})
        self.p = db.create_purification({"expression_batch_id": self.e["id"], "starting_material": "Cell pellet"})

    def tearDown(self):
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def save(self, entity, rid, fields):
        current = r.metadata_map().get(f"{entity}:{rid}", {"revision": 0, "fields": {}})
        return r.save_metadata({"entity_type": entity, "record_id": rid, "expected_revision": current["revision"],
                                "fields": {**current["fields"], **fields}})

    def records(self):
        return r.reporting_payload()["expert_records"]

    def test_bundled_s2_matches_supplement_structure(self):
        counts = {k: len(v["fields"]) for k, v in expert.S2["systems"].items()}
        self.assertEqual(counts, {"bacterial": 53, "insect": 54, "mammalian": 55, "cell_free": 55})
        ids = [f["id"] for f in expert.S2["systems"]["bacterial"]["fields"]]
        self.assertEqual(ids[:3], ["T1", "T2", "T3"])
        self.assertIn("EB3", ids)
        self.assertNotIn("EB1", [f["id"] for f in expert.S2["systems"]["insect"]["fields"]])
        imp = {f["id"]: f["importance"] for f in expert.S2["systems"]["mammalian"]["fields"]}
        self.assertEqual(imp["Q4"], "optional")
        self.assertEqual({f["id"]: f["importance"] for f in expert.S2["systems"]["bacterial"]["fields"]}["Q4"], "highly_enabling")
        # every S2 id has an entry point in PurifyLog
        for spec in expert.S2["systems"].values():
            for f in spec["fields"]:
                self.assertIn(f["id"], expert.WHERE, f["id"])

    def test_every_reporting_field_key_targets_an_existing_field(self):
        keys = {f["key"] for fs in r.FIELDS.values() for f in fs}
        for ident, (entity, key, hint) in expert.WHERE.items():
            if key:
                self.assertIn(key, keys, ident)

    def test_critical_fields_complete_after_filling_bacterial_record(self):
        rec = self.records()[0]
        missing = {m["id"] for m in rec["missing"] if m["importance"] == "critical"}
        self.assertTrue({"C1", "C2", "C5", "E6", "EB1", "P1", "P4", "P7"} <= missing)
        self.assertEqual(rec["values"]["T1"], "Kinase Zeta 2; His-KZ2 (S2-K260)")
        self.assertEqual(rec["values"]["E3"], "2 L")
        self.save("constructs", self.c["id"], {"coding_dna_sequence": "ATGCATTAA", "sequence_scope": "full_expressed", "vector_sequence": "ATGC"})
        self.save("expressions", self.e["id"], {"expression_system": "bacterial", "agitation_rpm": 200, "pre_induction_temperature_c": 37})
        db.create_operation({"purification_id": self.p["id"], "operation_type": "Cell lysis", "lysis_method": "Sonication"})
        op = db.create_operation({"purification_id": self.p["id"], "operation_type": "FPLC chromatography", "fplc_technique": "Affinity", "column_name": "HisTrap HP, 5 ml"})
        self.save("operations", op["id"], {"output_target_mass_mg": 30})
        self.save("purifications", self.p["id"], {"purified": "yes"})
        rec = self.records()[0]
        self.assertEqual([m for m in rec["missing"] if m["importance"] == "critical"], [])
        self.assertEqual(rec["values"]["P1"], "Affinity; HisTrap HP, 5 ml")
        self.assertEqual(rec["values"]["P7"], "15 mg/L")
        self.assertEqual(rec["values"]["E10"], "Sonication")
        self.assertIn("P8", rec["not_applicable"])
        self.assertGreater(rec["suggested_score"], 1)

    def test_coding_dna_is_checked_against_protein(self):
        self.assertIsNone(expert.sequence_check("ATGGCTTAA", "MA"))
        self.assertIn("stop codon", expert.sequence_check("ATGGCT", "MA"))
        self.assertIn("residue 2", expert.sequence_check("ATGGGTTAA", "MA"))
        self.assertIn("multiple of 3", expert.sequence_check("ATGGC", "MA"))
        self.save("constructs", self.c["id"], {"coding_dna_sequence": "ATGCATTAA", "sequence_scope": "full_expressed"})
        notes = self.records()[0]["notes"]
        self.assertTrue(any("differs" in n for n in notes))

    def test_manual_yield_and_explicit_step_assignment(self):
        a = db.create_operation({"purification_id": self.p["id"], "operation_type": "FPLC chromatography", "fplc_technique": "Affinity"})
        b = db.create_operation({"purification_id": self.p["id"], "operation_type": "Other / free text", "custom_operation_name": "Ammonium sulfate cut"})
        c = db.create_operation({"purification_id": self.p["id"], "operation_type": "FPLC chromatography", "fplc_technique": "Size-exclusion (SEC)"})
        self.save("operations", b["id"], {"purification_step": "not_a_purification_step"})
        self.save("purifications", self.p["id"], {"step2_yield_mg_per_l": 4.5})
        v = self.records()[0]["values"]
        self.assertEqual(v["P1"], "Affinity")
        self.assertEqual(v["P8"], "Size-exclusion (SEC)")
        self.assertEqual(v["P10"], "4.5 mg/L")
        self.assertIsNone(v["P11"])
        self.save("operations", c["id"], {"purification_step": "1"})
        v = self.records()[0]["values"]
        self.assertEqual(v["P1"], "Size-exclusion (SEC)")
        self.assertEqual(v["P8"], "Affinity")

    def test_insect_template_and_failed_expression_without_purification(self):
        e = db.create_expression({"construct_id": self.c["id"], "host": "Sf9", "medium": "Sf-900 II", "culture_volume_l": 0.5, "temperature_c": 27})
        self.save("expressions", e["id"], {"expression_system": "insect", "moi": 2, "outcome": "no_expression", "total_expression": "none",
                                           "failure_reason": "No band"})
        rec = next(x for x in self.records() if x["expression_id"] == e["id"])
        self.assertEqual(rec["template"], "insect")
        self.assertIsNone(rec["purification_id"])
        self.assertEqual(rec["values"]["EI3"], "2")
        self.assertNotIn("EB1", rec["values"].keys() & {m["id"] for m in rec["missing"]})
        self.assertTrue(all(k in rec["not_applicable"] for k in ("P1", "P7", "Q1")))
        wb = r.expert_workbook()
        self.assertIn("Insect cells", wb)
        rows = wb["Insect cells"]["rows"]
        self.assertEqual(rows[1][0], "ID")
        self.assertEqual(len(rows), 7)
        self.assertIn("No band", rows[6][rows[1].index("O1")])

    def test_cell_free_yield_uses_reaction_volume(self):
        e = db.create_expression({"construct_id": self.c["id"], "host": "E. coli S30 extract", "temperature_c": 30})
        self.save("expressions", e["id"], {"expression_system": "cell_free", "cell_free_reaction_ml": 0.5, "cf_reaction_type": "batch"})
        p = db.create_purification({"expression_batch_id": e["id"]})
        op = db.create_operation({"purification_id": p["id"], "operation_type": "FPLC chromatography", "fplc_technique": "Affinity"})
        self.save("operations", op["id"], {"output_target_mass_mg": 0.2})
        rec = next(x for x in self.records() if x["expression_id"] == e["id"])
        self.assertEqual(rec["template"], "cell_free")
        self.assertEqual(rec["values"]["CFE11"], "0.5 mL")
        self.assertEqual(rec["values"]["CFL1"], "E. coli S30 extract")
        self.assertEqual(rec["values"]["P7"], "0.4 mg/mL lysate reaction")
        self.assertNotIn("E1", rec["values"].keys() & {f["id"] for f in expert.template_fields("cell_free")})

    def test_confidential_targets_are_anonymised_in_deposition(self):
        self.save("constructs", self.c["id"], {"confidential": "yes", "gene_name": "CA2", "coding_dna_sequence": "ATG"})
        wb = r.expert_workbook()
        rows = wb["E. coli"]["rows"]
        data = rows[6]
        ids = rows[1]
        self.assertTrue(data[ids.index("T1")].startswith("Confidential target "))
        for k in ("T2", "C1", "C2", "O1"):
            self.assertIsNone(data[ids.index(k)], k)
        flat = json.dumps(wb, ensure_ascii=False)
        self.assertNotIn("SECRET-KINASE", flat)
        self.assertNotIn("Kinase Zeta", flat)
        self.assertNotIn("Project Falcon", flat)
        # same pseudonym every time
        self.assertEqual(data[0], r.expert_workbook()["E. coli"]["rows"][6][0])

    def test_anonymise_all_and_workbook_roundtrip(self):
        raw = xlsx_io.write_xlsx(r.expert_workbook(anonymise_all=True))
        sheets = xlsx_io.read_sheets(raw)
        self.assertEqual(sheets["E. coli"][1][1:4], ["T1", "T2", "T3"])
        self.assertEqual(sheets["E. coli"][3][0], "Importance")
        self.assertNotIn("Kinase Zeta", json.dumps(sheets))
        self.assertIn("Readiness", sheets)

    def test_o2_exports_only_user_score(self):
        rec = self.records()[0]
        self.assertIsNotNone(rec["suggested_score"])
        self.assertIsNone(rec["values"]["O2"])
        self.save("expressions", self.e["id"], {"expert_completeness_score": 7})
        self.assertEqual(self.records()[0]["values"]["O2"], 7)
        with self.assertRaises(ValueError):
            self.save("expressions", self.e["id"], {"expert_completeness_score": 11})

    def test_outcome_definitions_are_seeded_and_validated(self):
        defs = r.outcome_definitions()
        self.assertTrue(any(d["stage"] == "small_scale_screen" for d in defs))
        saved = r.save_outcome_definitions({"items": [{"stage": "scale_up", "outcome": "low_yield", "readout": "A280", "definition": "< 1 mg/L"}]})
        self.assertEqual(len(saved["items"]), 1)
        with self.assertRaises(ValueError):
            r.save_outcome_definitions({"items": [{"stage": "moon", "outcome": "low_yield", "definition": "x"}]})
        with self.assertRaises(ValueError):
            r.save_outcome_definitions({"items": [{"stage": "scale_up", "outcome": "low_yield", "definition": ""}]})
        self.assertEqual(len(r.outcome_definitions()), 1)
        sheets = r.expert_workbook()
        self.assertEqual(sheets["Outcome definitions"]["rows"][1][3], "< 1 mg/L")

    def test_mapping_sheet_lists_every_s2_identifier(self):
        rows = r.expert_mapping_rows()
        ids = {row[0] for row in rows[1:]}
        all_ids = {f["id"] for spec in expert.S2["systems"].values() for f in spec["fields"]}
        self.assertEqual(ids, all_ids)
        self.assertTrue(all(row[-1] for row in rows[1:]))


if __name__ == "__main__":
    unittest.main()
