"""Vendor-neutral chromatogram import (v0.4.2).

Real exports from three instrument families (ÄKTA/UNICORN, Bio-Rad NGC/ChromLab,
Bio-Rad BioLogic/QuadTec; see fixtures/chromatograms/LICENSE_chromr.txt) plus
synthetic files: generic CSV, decimal comma, UTF-16, .xlsx and AIA .cdf written
by SciPy's independent netCDF writer.
"""
import base64
import io
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import app
import chromatogram as chrom
import db
import reporting

FIX = Path(__file__).parent / "fixtures" / "chromatograms"


def parse(name):
    return chrom.parse_chromatogram_bytes((FIX / name).read_bytes(), name)


def summary(name):
    return parse(name)["chromatogram"]


def positions(s):
    return [p["position"] for p in s["peaks"]]


class RealInstrumentExports(unittest.TestCase):
    def test_unicorn_ascii_export(self):
        s = summary("unicorn_akta.asc")
        self.assertIn("UNICORN", s["vendor_hint"])
        self.assertEqual(s["x_unit"], "mL")
        self.assertEqual(s["metadata"]["Run name"], "20220817 DAZAP1 WA construct 2001")
        self.assertEqual([c["kind"] for c in s["curves"]], ["UV", "Fractions"])
        self.assertEqual(s["fractions"]["count"], 37)
        self.assertEqual((s["fractions"]["first"], s["fractions"]["last"]), ("1", "37"))
        self.assertAlmostEqual(s["main_peak"]["position"], 81.1, delta=0.3)
        self.assertTrue(any(abs(p - 51.7) < 0.5 for p in positions(s)))

    def test_chromlab_ngc_csv_export(self):
        r = parse("chromlab_ngc_imac_thinned.csv")
        s = r["chromatogram"]
        self.assertIn("ChromLab", s["vendor_hint"])
        self.assertEqual(r["run_segment"]["result_name"], "20191126_IMAC")
        kinds = {c["name"]: (c["kind"], c["unit"]) for c in s["curves"]}
        self.assertEqual(kinds["UV1 (260 nm)"], ("UV", "mAU"))
        self.assertEqual(kinds["UV2 (280 nm)"], ("UV", "mAU"))
        self.assertEqual(kinds["Conductivity"], ("Conductivity", "mS/cm"))
        self.assertEqual(kinds["%B"], ("%B", "%"))
        self.assertEqual(kinds["System Pressure"], ("Pressure", "psi"))
        self.assertEqual(s["main_uv"]["wavelength_nm"], 280)
        p = positions(s)
        for expected in (1.4, 31.0, 66.9):
            self.assertTrue(any(abs(x - expected) < 0.5 for x in p), (expected, p))
        # The flow-through is the tallest peak; the gradient elution peak is reported too.
        self.assertLess(s["main_peak"]["position"], 5)
        self.assertAlmostEqual(s["main_elution_peak"]["position"], 66.9, delta=0.5)
        self.assertAlmostEqual(s["main_elution_peak"]["percent_b"], 24.8, delta=1.0)
        self.assertEqual(s["percent_b"]["max"], 100.0)

    def test_biologic_quadtec_export_in_au(self):
        r = parse("biologic_quadtec_s200_thinned.txt")
        s = r["chromatogram"]
        self.assertIn("BioLogic", s["vendor_hint"])
        self.assertEqual(r["run_segment"]["method_name"], "S200_16/600_overnight_pumpA")
        self.assertEqual(s["x_unit"], "mL")
        self.assertTrue(s["main_uv"]["converted_from_AU"])
        self.assertAlmostEqual(s["main_uv"]["max"], 140.1, delta=0.5)  # 0.1401 AU -> mAU
        self.assertAlmostEqual(s["main_peak"]["position"], 52.2, delta=0.5)
        self.assertEqual(s["fractions"]["count"], 31)
        self.assertNotIn("Time", [c["name"] for c in s["curves"]])

    def test_biologic_wavelengths_and_unselected_traces(self):
        s = summary("biologic_quadtec_sec.txt")
        wl = [c.get("wavelength_nm") for c in s["curves"] if c["kind"] == "UV"]
        self.assertEqual(wl[:4], [280, 260, 550, 650])
        self.assertEqual(s["main_uv"]["name"], "QuadTec 1")


class SyntheticExports(unittest.TestCase):
    """Synthetic size-exclusion run: peaks at 8.6 (small), 12.9 and 15.4 mL, 0.75 mL/min."""

    def test_generic_csv_with_shared_volume_column(self):
        s = summary("generic_sec_shared_x.csv")
        self.assertEqual(s["vendor_hint"], "Generic text table")
        self.assertEqual(s["x_unit"], "mL")
        self.assertEqual(len(s["peaks"]), 2)
        self.assertAlmostEqual(positions(s)[0], 12.9, delta=0.05)
        self.assertAlmostEqual(positions(s)[1], 15.4, delta=0.05)
        self.assertEqual({c["name"]: c["kind"] for c in s["curves"]}["System flow"], "Flow")
        self.assertIn("conductivity_at_apex", s["peaks"][0])

    def test_semicolon_and_decimal_comma(self):
        s = summary("generic_decimal_comma.csv")
        self.assertEqual(s["x_unit"], "min")
        self.assertEqual(s["metadata"]["Experiment"], "Lysozyme test")
        self.assertAlmostEqual(s["main_peak"]["position"], 12.9 / 0.75, delta=0.1)
        self.assertEqual(s["ph"]["max"], 7.5)

    def test_utf16_tab_separated(self):
        s = summary("generic_utf16.txt")
        self.assertAlmostEqual(s["main_peak"]["position"], 12.9, delta=0.1)

    def test_xlsx_workbook(self):
        s = summary("generic_sheet.xlsx")
        self.assertEqual(s["metadata"]["Sheet"], "Curves")
        self.assertAlmostEqual(s["main_peak"]["position"], 12.9, delta=0.1)
        self.assertIn("%B", [c["kind"] for c in s["curves"]])

    def test_aia_cdf_classic_and_64bit_record_layout(self):
        a = summary("aia_classic_v1.cdf")
        b = summary("aia_64bit_v2_record.cdf")
        for s in (a, b):
            self.assertEqual(s["format"], "aia")
            self.assertEqual(s["x_unit"], "min")  # seconds converted to minutes
            self.assertEqual(s["main_uv"]["wavelength_nm"], 280)
            self.assertAlmostEqual(s["main_peak"]["position"], 12.9 / 0.75, delta=0.1)
            self.assertEqual([p["name"] for p in s["instrument_peaks"]], ["void", "monomer", "fragment"])
            self.assertAlmostEqual(s["instrument_peaks"][1]["position"], 12.9 / 0.75, delta=0.01)
        self.assertEqual(a["peaks"], b["peaks"])
        self.assertEqual(a["metadata"]["Run name"], "SEC lysozyme AIA test")


class RejectionsAndLimits(unittest.TestCase):
    def assertRejected(self, data, name, fragment):
        with self.assertRaises(chrom.ChromatogramError) as cm:
            chrom.parse_chromatogram_bytes(data, name)
        self.assertIn(fragment, str(cm.exception))

    def test_unusable_files_explain_what_to_export(self):
        self.assertRejected(b"", "x.csv", "empty")
        self.assertRejected((FIX / "LICENSE_chromr.txt").read_bytes(), "notes.txt", "No block of numbers")
        self.assertRejected(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 600, "run.xls", "old Excel .xls")
        self.assertRejected(b"\x89HDF\r\n\x1a\n" + b"\x00" * 100, "run.nc", "netCDF-4")
        self.assertRejected(b"a,b\nx,y\n1,2\n3,4\n5,6\n", "t.csv", "No volume or time column")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("readme.txt", "hello")
        self.assertRejected(buf.getvalue(), "other.zip", "ZIP file")
        data = (FIX / "aia_classic_v1.cdf").read_bytes()
        self.assertRejected(data[:300], "cut.cdf", "truncated")

    def test_peak_finder_on_clean_and_flat_signals(self):
        import math
        xs = [i * 0.05 for i in range(800)]
        ys = [math.exp(-0.5 * ((x - 10) / 0.4) ** 2) * 500 + math.exp(-0.5 * ((x - 25) / 0.6) ** 2) * 120 + 0.3 * math.sin(i) for i, x in enumerate(xs)]
        peaks, _ = chrom.find_peaks(xs, ys)
        self.assertEqual([round(p["position"]) for p in peaks], [10, 25])
        self.assertAlmostEqual(peaks[0]["width_half_height"], 2.355 * 0.4, delta=0.15)
        self.assertEqual(chrom.find_peaks(xs, [1.0] * len(xs))[0], [])

    def test_summary_is_small_and_json_ready(self):
        for f in FIX.iterdir():
            if f.name.startswith("LICENSE"):
                continue
            s = summary(f.name)
            self.assertLessEqual(len(s["trace"]), chrom.MAX_TRACE_POINTS, f.name)
            self.assertLess(len(json.dumps(s)), 60_000, f.name)
            self.assertEqual(s["parser_version"], chrom.PARSER_VERSION)


class QuietHandler(app.Handler):
    def log_message(self, *args):
        pass


class ChromatogramHttpTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_chrom_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        db.DATA_DIR = Path(self.tmp.name) / "data"
        db.DB_PATH = db.DATA_DIR / "purifylog.sqlite"
        db.IMPORT_DIR = db.DATA_DIR / "imports"
        db.init_db()
        reporting.init_reporting()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.errors = patch.object(app.traceback, "print_exc")
        self.errors.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.errors.stop()
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def post(self, path, payload):
        req = urllib.request.Request(self.url + path, data=json.dumps(payload).encode(), method="POST",
                                     headers={"X-PurifyLog-Client": "1", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def upload(self, name):
        raw = (FIX / name).read_bytes()
        return self.post("/api/imported-files", {"filename": name, "base64": base64.b64encode(raw).decode()})

    def test_upload_keeps_original_and_returns_a_run_segment(self):
        status, r = self.upload("chromlab_ngc_imac_thinned.csv")
        self.assertEqual(status, 201)
        self.assertEqual(r["kind"], "chromatogram")
        seg = r["run_segment"]
        self.assertEqual(seg["imported_file_id"], r["imported_file_id"])
        self.assertEqual(seg["import_status"], "parsed-chromatogram")
        self.assertIn("main_elution_peak", seg["chromatogram"])
        stored = list(db.IMPORT_DIR.iterdir())
        self.assertEqual(len(stored), 1)
        self.assertEqual(stored[0].read_bytes(), (FIX / "chromlab_ngc_imac_thinned.csv").read_bytes())
        with db.connect() as con:
            row = con.execute("SELECT file_kind,parser_version FROM imported_files WHERE id=?", (r["imported_file_id"],)).fetchone()
        self.assertEqual(row[0], "chromatogram")
        self.assertTrue(row[1].startswith("chromatogram "))

    def test_aia_and_xlsx_uploads_route_to_the_curve_reader(self):
        for name in ("aia_classic_v1.cdf", "generic_sheet.xlsx"):
            status, r = self.upload(name)
            self.assertEqual((status, r["kind"]), (201, "chromatogram"), name)

    def test_bad_file_gives_a_helpful_error(self):
        status, r = self.post("/api/imported-files", {"filename": "notes.txt", "base64": base64.b64encode(b"just some notes\n").decode()})
        self.assertEqual(status, 400)
        self.assertIn("Export the curves", json.dumps(r))

    def test_chromatogram_summary_survives_save_and_reload(self):
        _, r = self.upload("unicorn_akta.asc")
        seg = dict(r["run_segment"], segment_role="Primary execution")
        c = db.create_construct({"internal_id": "CHR01", "target_name": "Chromatogram target"})
        e = db.create_expression({"construct_id": c["id"], "host": "BL21(DE3)", "medium": "TB"})
        pur = db.create_purification({"expression_batch_id": e["id"], "starting_material": "Lysate"})
        op = db.create_operation({"purification_id": pur["id"], "operation_type": "FPLC chromatography",
                                  "fplc_system": "Bio-Rad NGC Quest", "fplc_technique": "Size-exclusion (SEC)",
                                  "fplc_run_segments": [seg]})
        rec = next(x for x in db.state_payload()["operations"] if x["id"] == op["id"])
        got = rec["fplc_run_segments"][0]
        self.assertEqual(got["imported_file_id"], r["imported_file_id"])
        self.assertEqual(got["chromatogram"]["main_peak"], seg["chromatogram"]["main_peak"])
        self.assertEqual(got["chromatogram"]["fractions"]["count"], 37)

    def test_fplc_system_list_is_not_akta_only(self):
        models = {(m["manufacturer"], m["model_name"]) for m in db.state_payload()["equipment_models"] if m["category"] == "FPLC system"}
        for expected in (("Cytiva", "ÄKTA Pure"), ("Cytiva", "ÄKTA go"), ("Bio-Rad", "NGC Quest"), ("Bio-Rad", "NGC Discover Pro"),
                         ("Bio-Rad", "BioLogic DuoFlow"), ("Knauer", "AZURA Bio purification system")):
            self.assertIn(expected, models)


if __name__ == "__main__":
    unittest.main()
