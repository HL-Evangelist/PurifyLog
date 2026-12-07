import csv
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import db
import demo
import ml_export
import reporting


class MlExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_ml_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        folder = Path(self.tmp.name)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        db.init_db()
        reporting.init_reporting()
        demo.load()   # creates the ORCID test person and attributes the demo records to them
        db.save_settings({"lab_name": "Test lab", "institution": "Brown University", "institution_ror": "05gq02987", "export_license": "CC-BY-4.0"})

    def tearDown(self):
        db.set_actor(None)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def build(self, mode="confidential"):
        data, manifest = ml_export.build(mode)
        z = zipfile.ZipFile(io.BytesIO(data))
        table = lambda name: list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8"))))
        return z, manifest, table

    def test_files_checksums_and_dictionary(self):
        z, manifest, table = self.build()
        names = set(z.namelist())
        self.assertTrue({"records.csv", "constructs.csv", "purification_steps.csv", "buffer_components.csv", "contributors.csv",
                         "sequences_protein.fasta", "sequences_cds.fasta", "data_dictionary.csv", "data_dictionary.json",
                         "manifest.json", "ro-crate-metadata.json", "README.txt"} <= names)
        for f in manifest["files"]:
            self.assertEqual(hashlib.sha256(z.read(f["path"])).hexdigest(), f["sha256"], f["path"])
        dictionary = {(d["table"], d["column"]) for d in json.loads(z.read("data_dictionary.json"))["columns"]}
        for name in ("records", "constructs", "purification_steps", "buffer_components", "contributors"):
            header = z.read(f"{name}.csv").decode().splitlines()[0].split(",")
            self.assertTrue(all((name, h) in dictionary for h in header), name)
        self.assertEqual(manifest["counts"]["records"], len(table("records.csv")))

    def test_records_keep_negative_results_numbers_and_persistent_ids(self):
        z, manifest, table = self.build("none")
        records = table("records.csv")
        state = db.state_payload()
        self.assertEqual(len(records), len(reporting.reporting_payload()["expert_records"]))
        self.assertEqual({r["expression_pid"] for r in records}, {e["uid"] for e in state["expressions"]})
        screen = next(r for r in records if r["expression_outcome"] == "insoluble")
        self.assertEqual((screen["label_expressed"], screen["label_soluble"], screen["purification_pid"]), ("true", "false", ""))
        purified = next(r for r in records if r["purification_pid"])
        self.assertEqual(purified["label_purified"], "true")
        self.assertAlmostEqual(float(purified["final_yield_mg_per_l"]), 21 / 2)    # 3.5 mL x 6 mg/mL / 2 L
        self.assertAlmostEqual(float(purified["step1_yield_mg_per_l"]), 38 / 2)
        self.assertEqual(purified["final_buffer_ph"], "7.5")
        self.assertEqual(purified["created_by_orcid"], "0000-0002-1825-0097")
        self.assertEqual(purified["host_ncbi_taxonomy_id"], "469008")
        steps = table("purification_steps.csv")
        self.assertEqual([s["step_no"] for s in steps if s["record_pid"] == purified["record_pid"]], ["1", "2"])
        self.assertTrue(any(b["role"] == "SALT" and b["identity"] == "NaCl" for b in table("buffer_components.csv")))
        fasta = z.read("sequences_protein.fasta").decode()
        demo1 = next(c for c in state["constructs"] if c["internal_id"] == "DEMO001")
        self.assertIn(f">{demo1['uid']} DEMO001", fasta)

    def test_buffer_components_carry_chemical_ids_from_the_lab_list(self):
        import lab_inventory
        import xlsx_io
        sheets = lab_inventory.export_sheets()
        rows = sheets["Chemicals"]["rows"]
        col = {h.rstrip(" *"): i for i, h in enumerate(rows[0])}
        hepes = next(r for r in rows[1:] if r[col["Chemical"]] == "HEPES")
        hepes[col["ChEBI ID"]] = "chebi:12345"            # a made-up ID: this test checks the mechanism, not the chemistry
        new = [None] * len(rows[0])
        new[col["Chemical"]] = "Sodium chloride (lab stock)"
        new[col["Other names"]] = "NaCl-stock"
        new[col["PubChem CID"]] = "https://pubchem.ncbi.nlm.nih.gov/compound/111"
        rows.append(new)
        raw = xlsx_io.write_xlsx(sheets)
        lab_inventory.apply(raw, lab_inventory.preview(raw)["file_sha256"])
        z, manifest, table = self.build("none")
        comps = table("buffer_components.csv")
        hepes_rows = [b for b in comps if b["identity"] == "HEPES"]
        self.assertTrue(hepes_rows and all(b["chebi_id"] == "CHEBI:12345" for b in hepes_rows))
        self.assertTrue(all(b["chebi_id"] == "" for b in comps if b["identity"] == "NaCl"))
        bad = lab_inventory.export_sheets()
        bad["Chemicals"]["rows"][1][col["ChEBI ID"]] = "not-an-id"
        self.assertFalse(lab_inventory.preview(xlsx_io.write_xlsx(bad))["can_apply"])

    def test_confidential_and_full_anonymisation(self):
        state = db.state_payload()
        secret = next(c for c in state["constructs"] if c["internal_id"] == "DEMO002")
        z, manifest, table = self.build("confidential")
        text = "".join(z.read(n).decode() for n in z.namelist())
        self.assertNotIn("Demo receptor ectodomain", text)
        self.assertNotIn(secret["uid"], text)
        self.assertIn("Demo kinase domain", text)
        z, manifest, table = self.build("all")
        text = "".join(z.read(n).decode() for n in z.namelist() if n.endswith((".csv", ".fasta")))
        self.assertNotIn("DEMO001", text)
        self.assertNotIn("Demo kinase domain", text)
        self.assertEqual(z.read("sequences_protein.fasta"), b"")
        pids = {r["construct_pid"] for r in table("records.csv")}
        self.assertTrue(all(p.startswith("anon-") for p in pids))
        # pseudonyms are stable between exports of the same database
        z2, _, table2 = self.build("all")
        self.assertEqual(pids, {r["construct_pid"] for r in table2("records.csv")})
        with self.assertRaises(ValueError):
            ml_export.build("some")

    def test_no_confidential_marker_leaks_from_any_export(self):
        """Every identifying field of a confidential target filled with a marker; no export may contain it."""
        c = db.create_construct({"internal_id": "ZZCODE1", "target_name": "ZZTarget", "description": "ZZDescription", "domain_boundaries": "ZZBounds",
                                 "plasmid_name": "pZZPlasmid", "vector_backbone": "", "notes": "ZZNotesC", "project": "ZZProject", "client": "ZZClient",
                                 "sequence": "MKWVTFISLLFLFSSAYSRGVFRRDTHKSEIAHRFKDLGEEHFKGLVLIAFSQYLQQCPFDEHVK"})
        reporting.save_metadata({"entity_type": "constructs", "record_id": c["id"], "expected_revision": 0, "fields": {
            "confidential": "yes", "gene_name": "ZZGENE", "uniprot_accession": "P02768", "pdb_ids": "1AO6", "addgene_id": "987654",
            "sequence_accession": "NM_000477.7", "coding_dna_sequence": "ATG" + "GCG" * 20 + "TAA", "annotated_sequence_reference": "ZZFile.gb",
            "ptms": "ZZPtm", "mutations": "ZZMutation", "transcript_sequence": "ACGTTGCA" * 5, "vector_sequence": "TTGACA" * 6}})
        e = db.create_expression({"construct_id": c["id"], "host": "BL21(DE3)", "culture_volume_l": 1, "notes": "ZZNotesE"})
        reporting.save_metadata({"entity_type": "expressions", "record_id": e["id"], "expected_revision": 0, "fields": {
            "expression_system": "bacterial", "outcome": "partial", "failure_reason": "ZZFailure", "complex_name": "ZZComplex",
            "complex_attempt_id": "ZZAttempt", "complex_strategy": "coexpression"}})
        p = db.create_purification({"expression_batch_id": e["id"], "workflow_summary": "ZZWorkflow", "notes": "ZZNotesP"})
        db.create_pool({"purification_id": p["id"], "label": "ZZPool", "volume_ml": 1, "concentration_mg_ml": 1})
        st = db.state_payload()
        uids = [x["uid"] for x in st["constructs"] if x["id"] == c["id"]] + [x["uid"] for x in st["expressions"] if x["id"] == e["id"]] + \
               [x["uid"] for x in st["purifications"] if x["id"] == p["id"]]
        markers = ["ZZ", "P02768", "1AO6", "987654", "NM_000477", "MKWVTFISLLFLF", "GCGGCGGCG", "ACGTTGCA", "TTGACATTGACA"] + uids
        exports = {}
        for mode in ("confidential", "all"):
            z = zipfile.ZipFile(io.BytesIO(ml_export.build(mode)[0]))
            exports.update({f"ML {mode} {n}": z.read(n).decode("utf-8") for n in z.namelist()})
        for flag in (False, True):
            exports[f"EXPERT workbook all={flag}"] = json.dumps(reporting.expert_workbook(anonymise_all=flag), ensure_ascii=False)
        leaks = {(name, m) for name, text in exports.items() for m in markers if m in text}
        self.assertEqual(leaks, set())
        # complex components stay grouped under a pseudonymous attempt ID
        rows = reporting.expert_workbook()["E. coli"]["rows"]
        cx1 = [r[rows[1].index("CX1")] for r in rows[6:] if r[rows[1].index("CX1")]]
        self.assertTrue(cx1 and all(v.startswith("complex-") for v in cx1))

    def test_ro_crate_describes_files_authors_and_institution(self):
        z, manifest, table = self.build()
        crate = json.loads(z.read("ro-crate-metadata.json"))
        self.assertEqual(crate["@context"], "https://w3id.org/ro/crate/1.1/context")
        graph = {g["@id"]: g for g in crate["@graph"]}
        self.assertEqual(graph["ro-crate-metadata.json"]["about"], {"@id": "./"})
        self.assertEqual(graph["ro-crate-metadata.json"]["conformsTo"], {"@id": "https://w3id.org/ro/crate/1.1"})
        root = graph["./"]
        self.assertIn("Dataset", root["@type"])
        self.assertEqual(root["author"], [{"@id": "https://orcid.org/0000-0002-1825-0097"}])
        self.assertEqual(root["publisher"], {"@id": "https://ror.org/05gq02987"})
        self.assertEqual(root["license"], {"@id": "https://spdx.org/licenses/CC-BY-4.0"})
        for part in root["hasPart"]:
            self.assertIn(part["@id"], graph)
            self.assertIn(part["@id"], z.namelist())
            self.assertEqual(graph[part["@id"]]["@type"], "File")
        # every referenced entity exists in the graph
        def refs(node):
            if isinstance(node, dict):
                if set(node) == {"@id"}:
                    yield node["@id"]
                for v in node.values():
                    yield from refs(v)
            elif isinstance(node, list):
                for v in node:
                    yield from refs(v)
        missing = {r for g in crate["@graph"] for r in refs(g) if r not in graph and not r.startswith("https://w3id.org/ro/crate/")}
        self.assertEqual(missing, set())


if __name__ == "__main__":
    unittest.main()
