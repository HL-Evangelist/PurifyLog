import hashlib
import io
import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import app
import db
import editions
import reporting as r
import xlsx_io
from buffers import parse_buffer, canonical_buffer
from restore_backup import restore


SCIENCE = editions.has("science")
NEEDS_SCIENCE = "needs the science module (EXPERT)"


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_reporting_test_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        self.use_data(Path(self.tmp.name) / "original")
        self.c = db.create_construct({"internal_id":"REP001","target_name":"Test protein","sequence":"MHHHHHHACDEFG","source_organism":"Test organism","vector_backbone":"Test vector"})
        self.e = db.create_expression({"construct_id":self.c["id"],"host":"BL21(DE3)","medium":"TB","culture_volume_l":2,"temperature_c":18})
        self.p = db.create_purification({"expression_batch_id":self.e["id"],"starting_material":"Cell pellet","workflow_summary":"Affinity; SEC"})

    def use_data(self, folder):
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        db.init_db()
        r.init_reporting()

    def tearDown(self):
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def save(self, entity, rid, fields, rev=0):
        return r.save_metadata({"entity_type":entity,"record_id":rid,"fields":fields,"expected_revision":rev})

    def pool(self, **extra):
        return db.create_pool({"purification_id":self.p["id"],"volume_ml":2,"concentration_mg_ml":3,**extra})

    def test_incomplete_negative_outcome_is_saved_and_visible(self):
        self.save("expressions",self.e["id"],{"outcome":"no_expression"})
        p=r.reporting_payload()
        row=next(x for x in p["records"] if x["entity_type"]=="expressions")
        self.assertIn("Failure / partial outcome details",row["missing"])
        self.assertEqual(p["stats"]["negative_outcomes"],1)

    def test_stale_revision_cannot_overwrite(self):
        self.save("constructs",self.c["id"],{"recorded_by":"Operator A"})
        with self.assertRaises(r.RevisionConflict):
            self.save("constructs",self.c["id"],{"recorded_by":"Operator B"})
        self.assertEqual(r.metadata_map()[f'constructs:{self.c["id"]}']["fields"]["recorded_by"],"Operator A")

    def test_invalid_values_rejected_without_coercing_missing_to_zero(self):
        for field,value in [("purity_percent",101),("purity_percent",float("nan")),("freeze_thaw_cycles",1.5),("storage_temperature_c",-300),("sample_role","unknown")]:
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.save("pools",self.pool()["id"],{field:value})
        with self.assertRaises(ValueError):
            r.validate_fields("expressions",{"inducer_concentration":0.5})

    def test_zero_and_negative_temperature_are_real_measurements(self):
        pool=self.pool()
        self.save("pools",pool["id"],{"freeze_thaw_cycles":0,"purity_percent":0,"storage_temperature_c":-80})
        fields=r.metadata_map()[f'pools:{pool["id"]}']["fields"]
        self.assertEqual(fields["freeze_thaw_cycles"],0)
        self.assertEqual(fields["storage_temperature_c"],-80)
        self.assertTrue(r.present(0))

    def test_expert_buffer_roundtrip_and_component_units(self):
        text="pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 250 mM; GLY 5% (v/v); RED TCEP, 1 mM; OTHER ATP, 10 mM"
        parsed=parse_buffer(text)
        self.assertEqual(parsed["components"][2]["unit"],"% (v/v)")
        self.assertEqual(canonical_buffer(text),text.replace("GLY 5%","GLY, 5%"))
        self.assertEqual(parse_buffer("pH 7.5; GLY Glycerol, 5% (w/v)")["components"][0]["identity"],"Glycerol")
        with self.assertRaises(ValueError):
            parse_buffer("pH 7.5; RED TCEP, 1000 µM")

    @unittest.skipUnless(SCIENCE, NEEDS_SCIENCE)
    def test_official_s2_buffer_examples_roundtrip(self):
        import json
        examples=json.loads((Path(__file__).resolve().parents[1]/"expert_s2.json").read_text(encoding="utf-8"))["buffer_format"]["examples"]
        self.assertEqual(len(examples),3)
        for text in examples:
            self.assertEqual(canonical_buffer(text),text)

    def test_dna_metadata_and_sequence_scope(self):
        result=self.save("constructs",self.c["id"],{"coding_dna_sequence":"atg gct taa","sequence_scope":"full_expressed"})
        self.assertEqual(result["fields"]["coding_dna_sequence"],"ATGGCTTAA")
        with self.assertRaises(ValueError):
            self.save("constructs",self.c["id"],{"coding_dna_sequence":"ATG-"},rev=1)

    @unittest.skipUnless(SCIENCE, NEEDS_SCIENCE)
    def test_mature_sequence_does_not_satisfy_full_expressed_sequence(self):
        self.save("constructs",self.c["id"],{"sequence_scope":"mature"})
        row=next(x for x in r.reporting_payload()["records"] if x["entity_type"]=="constructs")
        self.assertIn("Full expressed amino-acid sequence including tags (C2)",row["missing"])
        sheets=r.excel_sheets()
        self.assertIsNone(sheets["EXPERT_records"][1][sheets["EXPERT_records"][0].index("C2")])

    def test_final_yield_excludes_intermediate_pools(self):
        self.pool(volume_ml=100,concentration_mg_ml=10)
        final=self.pool()
        self.save("pools",final["id"],{"sample_role":"final"})
        y=r.reporting_payload()["yields"][0]
        self.assertEqual(y["mass_mg"],6)
        self.assertEqual(y["mg_per_l"],3)

    def test_parent_descendant_final_yield_overlap_is_flagged(self):
        parent=self.pool()
        child=self.pool(parent_pool_id=parent["id"])
        for x in [parent,child]:self.save("pools",x["id"],{"sample_role":"final"})
        y=r.reporting_payload()["yields"][0]
        self.assertIsNone(y["mass_mg"])
        self.assertIn("counting twice",y["issue"])

    def test_yield_distinguishes_zero_from_missing(self):
        final=self.pool(concentration_mg_ml=0)
        self.save("pools",final["id"],{"sample_role":"final"})
        self.assertEqual(r.reporting_payload()["yields"][0]["mass_mg"],0)
        with db.transaction() as con:con.execute("UPDATE pools SET concentration_mg_ml=NULL WHERE id=?",(final["id"],))
        self.assertIsNone(r.reporting_payload()["yields"][0]["mass_mg"])

    def test_xlsx_roundtrip_supports_literal_text_and_numeric_zero(self):
        rows=[["entity_type","record_id","record_code","expected_revision","recorded_by"],["constructs",self.c["id"],"REP001",0,"=not_a_formula"]]
        raw=xlsx_io.write_xlsx({"Reporting":rows})
        self.assertEqual(xlsx_io.read_reporting_sheet(raw),rows)
        r.apply_import(rows)
        self.assertEqual(r.metadata_map()[f'constructs:{self.c["id"]}']["fields"]["recorded_by"],"=not_a_formula")

    def test_xlsx_formula_is_rejected(self):
        source=xlsx_io.write_xlsx({"Reporting":[["entity_type","record_id","expected_revision"],["constructs",self.c["id"],0]]})
        out=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(source)) as src,zipfile.ZipFile(out,"w") as dst:
            for name in src.namelist():
                data=src.read(name)
                if name=="xl/worksheets/sheet1.xml":data=data.replace(b'<v>0</v>',b'<f>1-1</f><v>0</v>')
                dst.writestr(name,data)
        with self.assertRaises(ValueError):xlsx_io.read_reporting_sheet(out.getvalue())

    def test_excel_preview_and_apply_are_atomic(self):
        rows=[["entity_type","record_id","expected_revision","recorded_by"],["constructs",self.c["id"],0,"A"],["expressions",999999,0,"B"]]
        self.assertFalse(r.prepare_import(rows)["can_apply"])
        with self.assertRaises(ValueError):r.apply_import(rows)
        self.assertFalse(r.metadata_map())

    def test_excel_late_revision_conflict_rolls_back_earlier_rows(self):
        rows=[["entity_type","record_id","expected_revision","recorded_by"],["constructs",self.c["id"],0,"A"],["expressions",self.e["id"],0,"B"]]
        original=r._save
        def save(con,entity,*args):
            if entity=="expressions":raise r.RevisionConflict("Changed concurrently")
            return original(con,entity,*args)
        with patch.object(r,"_save",side_effect=save),self.assertRaises(r.RevisionConflict):r.apply_import(rows)
        self.assertFalse(r.metadata_map())

    def test_excel_dates_and_blank_clearing(self):
        rows=[["entity_type","record_id","expected_revision","recorded_on","recorded_by"],["constructs",self.c["id"],0,46306,"A"]]
        r.apply_import(rows)
        current=r.metadata_map()[f'constructs:{self.c["id"]}']
        self.assertEqual(current["fields"]["recorded_on"],"2026-10-11")
        r.apply_import([rows[0],["constructs",self.c["id"],1,None,"A"]])
        self.assertNotIn("recorded_on",r.metadata_map()[f'constructs:{self.c["id"]}']["fields"])

    def test_mac_excel_1904_calendar_preserves_observation_date(self):
        rows=[["entity_type","record_id","expected_revision","recorded_on"],["constructs",self.c["id"],0,46306-1462]]
        source=xlsx_io.write_xlsx({"Reporting":rows})
        out=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(source)) as src,zipfile.ZipFile(out,"w") as dst:
            for name in src.namelist():
                data=src.read(name)
                if name=="xl/workbook.xml":data=data.replace(b"<sheets>",b'<workbookPr date1904="1"/><sheets>')
                dst.writestr(name,data)
        r.apply_import(xlsx_io.read_reporting_sheet(out.getvalue()))
        self.assertEqual(r.metadata_map()[f'constructs:{self.c["id"]}']["fields"]["recorded_on"],"2026-10-11")

    def test_json_import_preserves_metadata_and_component_attempt(self):
        self.save("expressions",self.e["id"],{"complex_attempt_id":"VCB-A001","complex_component":"VHL","complex_strategy":"coexpression","outcome":"success"})
        payload=r.export_payload()
        self.use_data(Path(self.tmp.name)/"imported")
        with db.atomic():app.import_state(payload)
        result=r.reporting_payload()
        fields=next(x for x in result["records"] if x["entity_type"]=="expressions")["fields"]
        self.assertEqual(fields["complex_attempt_id"],"VCB-A001")

    def test_json_import_failure_rolls_back_records_and_audit(self):
        self.use_data(Path(self.tmp.name)/"empty")
        payload={"constructs":[{"id":1,"internal_id":"DUP","target_name":"A"},{"id":2,"internal_id":"DUP","target_name":"B"}]}
        with self.assertRaises(sqlite3.IntegrityError):
            with db.atomic():app.import_state(payload)
        self.assertEqual(db.state_payload()["stats"]["constructs"],0)
        self.assertEqual(r.audit_payload(),[])

    def test_core_edit_preserves_stock_and_location_history(self):
        c=db.create_construct({"target_name":"Stock","physical_stocks":[{"stock_type":"Plasmid DNA","location":{"storage_unit":"Freezer","box":"A","position":"A1"}}]})
        before=next(p for p in db.state_payload()["physical_samples"] if p["construct_id"]==c["id"])
        db.update_construct(c["id"],{"target_name":"New label"})
        after=next(p for p in db.state_payload()["physical_samples"] if p["construct_id"]==c["id"])
        self.assertEqual(before["id"],after["id"])
        self.assertEqual(before["location_history"],after["location_history"])

    def test_audit_retains_deleted_metadata_history(self):
        self.save("constructs",self.c["id"],{"recorded_by":"A"})
        self.save("constructs",self.c["id"],{"recorded_by":"B"},rev=1)
        events=[x for x in r.audit_payload() if x["table_name"]=="reporting_metadata:constructs"]
        self.assertEqual(len(events),2)
        self.assertIn('"recorded_by": "A"',json.loads(events[0]["old_json"])["fields_json"])

    def test_restore_backup_checks_hashes_and_rebases_paths(self):
        raw=b"Raw instrument data for test"
        sha=hashlib.sha256(raw).hexdigest()
        name="test_raw.zip"
        (db.IMPORT_DIR/name).write_bytes(raw)
        with db.transaction() as con:
            con.execute("INSERT INTO imported_files(sha256,original_filename,file_kind,stored_path,imported_at,parser_version,parse_status,metadata_json) VALUES(?,?,?,?,?,?,?,?)",(sha,name,"result",f'C:\\old\\imports\\{name}',db.utcnow(),"test","raw","{}"))
        database=r.consistent_database_bytes()
        manifest={"format":"PurifyLog full data backup","database_sha256":hashlib.sha256(database).hexdigest(),"imports":["imports/"+name],"file_sha256":{"imports/"+name:sha}}
        backup=Path(self.tmp.name)/"backup.zip"
        with zipfile.ZipFile(backup,"w") as z:
            z.writestr("purifylog.sqlite",database);z.writestr("imports/"+name,raw);z.writestr("BACKUP_MANIFEST.json",json.dumps(manifest))
        destination=Path(self.tmp.name)/"restored"
        restore(backup,destination)
        with sqlite3.connect(destination/"purifylog.sqlite") as con:
            self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0],"ok")
            self.assertEqual(con.execute("SELECT stored_path FROM imported_files").fetchone()[0],str(destination/"imports"/name))
        with self.assertRaises(ValueError):restore(backup,destination)

    def test_sequence_rejects_multiple_entries_and_invalid_symbols(self):
        with self.assertRaises(ValueError):db.create_construct({"target_name":"Invalid","sequence":"ACDE-F"})
        with self.assertRaises(ValueError):db.create_construct({"target_name":"Invalid","sequence":">A\nACDE\n>B\nACDE"})
        self.assertEqual(db.clean_sequence(">A\nMHHH ACDE"),"MHHHACDE")

    @unittest.skipUnless(SCIENCE, NEEDS_SCIENCE)
    def test_mapping_export_retains_failed_expressions_without_purification(self):
        e=db.create_expression({"construct_id":self.c["id"],"host":"BL21(DE3)","medium":"TB"})
        self.save("expressions",e["id"],{"outcome":"no_expression","failure_reason":"No band detected"})
        sheet=r.excel_sheets()["EXPERT_records"]
        row=next(x for x in sheet[1:] if x[1]==e["expression_id"])
        self.assertIsNone(row[2])
        self.assertIn("No band detected",row[sheet[0].index("O1")])

    @unittest.skipUnless(SCIENCE, NEEDS_SCIENCE)
    def test_first_purification_mapping_keeps_technique_column_and_buffer(self):
        db.create_operation({"purification_id":self.p["id"],"operation_type":"Cell lysis"})
        op=db.create_operation({"purification_id":self.p["id"],"operation_type":"FPLC chromatography","fplc_technique":"Affinity","column_name":"Ni-NTA"})
        self.save("operations",op["id"],{"buffer_composition":"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM"})
        sheet=r.excel_sheets()["EXPERT_records"]
        self.assertEqual(sheet[1][sheet[0].index("P1")],"Affinity; Ni-NTA")
        self.assertIn("HEPES",sheet[1][sheet[0].index("P2")])


if __name__=="__main__":unittest.main()
