"""Lab management module (Lab Manager edition): QR codes, tube labels, scanning into boxes, tube list,
box position checks and the equipment maintenance log."""
import datetime as dt
import json
import re
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import uuid
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import app
import db
import demo
import help_texts
import inventory_export
import lab_ops
import labels
import qr
import reporting
import xlsx_io

try:  # OpenCV is not needed by PurifyLog; when present it decodes the codes we draw.
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover
    cv2 = None

STATIC = Path(__file__).resolve().parents[1] / "static"


def _raster(matrix, scale=6, quiet=4):
    n = len(matrix)
    img = np.full(((n + 2 * quiet) * scale,) * 2, 255, np.uint8)
    for y, row in enumerate(matrix):
        for x, dark in enumerate(row):
            if dark:
                img[(y + quiet) * scale:(y + quiet + 1) * scale, (x + quiet) * scale:(x + quiet + 1) * scale] = 0
    return img


def _decode(matrix):
    img = _raster(matrix)
    value = cv2.QRCodeDetector().detectAndDecode(img)[0]
    if not value and hasattr(cv2, "QRCodeDetectorAruco"):
        value = cv2.QRCodeDetectorAruco().detectAndDecode(img)[0]
    return value


def _format_bits(m):
    """Read the first copy of the 15 format bits and undo the 0x5412 mask."""
    bits = 0
    coords = [(8, i) for i in range(6)] + [(8, 7), (8, 8), (7, 8)] + [(14 - i, 8) for i in range(9, 15)]
    for i, (x, y) in enumerate(coords):
        bits |= int(m[y][x]) << i
    return bits ^ 0x5412, len(m)


class QrTests(unittest.TestCase):
    def test_persistent_id_fits_version_3(self):
        self.assertEqual(len(qr.encode(str(uuid.uuid4()))), 29)

    def test_structure_finder_patterns_and_format_information(self):
        for text in ["A", str(uuid.uuid4()), "x" * 120]:
            m = qr.encode(text)
            s = len(m)
            for cx, cy in ((3, 3), (s - 4, 3), (3, s - 4)):
                ring = [m[cy + d][cx + e] for d in range(-3, 4) for e in range(-3, 4)]
                self.assertTrue(all(m[cy + d][cx + e] for d in (-1, 0, 1) for e in (-1, 0, 1)))
                self.assertEqual(sum(ring), 49 - 16)   # 7x7 dark frame + 3x3 core, light ring of 16
            fmt, _ = _format_bits(m)
            data, check = fmt >> 10, fmt & 0x3FF
            self.assertEqual(data >> 3, 0, "error-correction level M")
            rem = data
            for _ in range(10):
                rem = (rem << 1) ^ ((rem >> 9) * 0x537)
            self.assertEqual(check, rem & 0x3FF)
            self.assertTrue(m[s - 8][8], "dark module")

    def test_reed_solomon_known_answer(self):
        # ISO/IEC 18004 Annex I example ("01234567", version 1-M): data codewords and their 10 EC codewords.
        data = [0x10, 0x20, 0x0C, 0x56, 0x61, 0x80, 0xEC, 0x11, 0xEC, 0x11, 0xEC, 0x11, 0xEC, 0x11, 0xEC, 0x11]
        self.assertEqual(qr._rs_remainder(data, qr._rs_divisor(10)), [0xA5, 0x24, 0xD4, 0xC1, 0xED, 0x36, 0xC7, 0x87, 0x2C, 0x55])

    def test_too_long(self):
        with self.assertRaises(ValueError):
            qr.encode("x" * 400)

    @unittest.skipIf(cv2 is None, "OpenCV not installed")
    def test_codes_decode_for_every_version_and_mask(self):
        texts = [str(uuid.uuid4()) for _ in range(20)] + ["µg/mL"]
        for ver in range(1, qr.MAX_VERSION + 1):
            texts.append("V" * (qr.data_capacity(ver) - 3))
        for t in texts:
            self.assertEqual(_decode(qr.encode(t)), t)
        for mask in range(8):
            t = str(uuid.uuid4())
            self.assertEqual(_decode(qr.encode(t, mask)), t, f"mask {mask}")

    def test_svg(self):
        out = qr.svg("hello")
        self.assertTrue(out.startswith("<svg") and 'viewBox="0 0 29 29"' in out)   # version 1 + 4-module quiet zone


class LabBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_lab_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        db.DATA_DIR = Path(self.tmp.name) / "data"
        db.DB_PATH = db.DATA_DIR / "purifylog.sqlite"
        db.IMPORT_DIR = db.DATA_DIR / "imports"
        db.init_db()
        reporting.init_reporting()
        demo.load()
        self.samples = db.state_payload()["physical_samples"]

    def tearDown(self):
        db.set_actor(None)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def where(self, sid):
        return next(s for s in db.state_payload()["physical_samples"] if s["id"] == sid)


class LabelPageTests(LabBase):
    def test_sheet_with_skipped_positions(self):
        ids = [s["id"] for s in self.samples][:5]
        out = labels.page(ids, "sheet-38x21", skip=62)
        self.assertEqual((out["count"], out["pages"]), (5, 2))    # 3 left on the first sheet, 2 on the next
        self.assertEqual(out["html"].count('class="label empty"'), 62 + (65 - 2))
        for s in self.samples[:5]:
            self.assertIn(s["sample_code"].split("-")[-1], out["html"])
        self.assertIn("@page{size:A4;margin:0}", out["html"])

    def test_roll_one_label_per_page_with_facts(self):
        aliquots = [s for s in self.samples if s["sample_type"] == "Purification pool aliquot"]
        out = labels.page([s["id"] for s in aliquots], "roll-38x13")
        self.assertEqual(out["pages"], len(aliquots))
        self.assertIn("@page{size:38.0mm 13.0mm;margin:0}", out["html"])
        self.assertIn("mg/mL", out["html"])                       # pool concentration printed on aliquots
        self.assertEqual(out["html"].count("<svg"), len(aliquots))

    def test_label_text_is_escaped_and_codes_wrap(self):
        con_id = self.samples[0]["construct_id"]
        with db.connect() as con:
            con.execute("UPDATE constructs SET target_name=? WHERE id=?", ("<b>Kinase & co</b>", con_id))
            con.commit()
        out = labels.page([self.samples[0]["id"]], "roll-38x13")
        self.assertIn("&lt;b&gt;Kinase &amp; co&lt;/b&gt;", out["html"])
        self.assertEqual(labels._split_code("DEMO001-E002-PUR01-P02-A05"), ["DEMO001-E002-", "PUR01-P02-A05"])

    def test_errors(self):
        with self.assertRaisesRegex(ValueError, "Unknown label format"):
            labels.page([1], "nope")
        with self.assertRaisesRegex(ValueError, "No tubes"):
            labels.page([999999], "roll-38x13")
        with self.assertRaisesRegex(ValueError, "At most"):
            labels.page(list(range(labels.MAX_LABELS + 1)), "roll-38x13")

    def test_formats_match_the_interface_and_are_explained(self):
        ui = (STATIC / "lab.js").read_text(encoding="utf-8")
        listed = re.search(r"const LABEL_FORMATS=\[(.*?)\];", ui).group(1)
        self.assertEqual(set(re.findall(r"\['([a-z0-9-]+)'", listed)), set(labels.FORMATS))
        self.assertEqual(set(help_texts.FIELDS["labels/format"]["choices"]), set(labels.FORMATS))


class BatchMoveTests(LabBase):
    """Scanning tubes into a box moves them together, or not at all."""

    def test_batch_move_and_history(self):
        a, b = self.samples[0]["id"], self.samples[1]["id"]
        box = {"site": "Lab 1", "storage_unit": "-80°C freezer", "box": "Box 7"}
        out = lab_ops.move_physical_samples([{"physical_sample_id": a, "location": {**box, "position": "A1"}},
                                             {"physical_sample_id": b, "location": {**box, "position": "A2"}}], "Scanned into Box 7")
        self.assertEqual(out, {"moved": 2})
        moved = self.where(a)
        self.assertEqual((moved["location"]["box"], moved["location"]["position"]), ("Box 7", "A1"))
        self.assertIn("Scanned into Box 7", [h["notes"] for h in moved["location_history"]])
        self.assertEqual(sum(1 for h in moved["location_history"] if not h["moved_out_at"]), 1)   # one current place

    def test_all_or_nothing(self):
        a = self.samples[0]["id"]
        before = self.where(a)["location"]
        for moves, msg in [([{"physical_sample_id": a, "location": {"box": "X", "position": "A1"}}, {"physical_sample_id": 999999, "location": {"box": "X"}}], "not found"),
                           ([{"physical_sample_id": a, "location": {"box": "X"}}, {"physical_sample_id": a, "location": {"box": "X"}}], "twice"),
                           ([{"physical_sample_id": a, "location": {}}], "destination"),
                           ([], "No tubes")]:
            with self.assertRaisesRegex(ValueError, msg):
                lab_ops.move_physical_samples(moves)
        self.assertEqual(self.where(a)["location"], before)

    def test_two_tubes_in_one_position_is_a_data_problem(self):
        self.assertEqual([i for i in reporting.reporting_payload()["quality"] if i["entity"] == "physical_samples"], [])
        a, b = [s for s in self.samples if s["sample_code"].endswith(("P02-A01", "P02-A02"))]
        db.move_physical_sample(b["id"], {**a["location"]})
        found = [i for i in reporting.reporting_payload()["quality"] if "together with" in i["message"]]
        self.assertEqual(len(found), 2)
        self.assertTrue(all(i["level"] == "problem" and i["entity"] == "physical_samples" for i in found))
        self.assertIn(b["sample_code"], next(i["message"] for i in found if i["code"] == a["sample_code"]))


class TubeListTests(LabBase):
    def test_tube_list_sorted_by_place_with_box_summary(self):
        a, b = self.samples[0]["id"], self.samples[1]["id"]
        box = {"site": "Lab 1", "storage_unit": "-80 A", "box": "Box 9"}
        lab_ops.move_physical_samples([{"physical_sample_id": a, "location": {**box, "position": "B10"}},
                                       {"physical_sample_id": b, "location": {**box, "position": "B2"}}])
        sheets = xlsx_io.read_sheets(xlsx_io.write_xlsx(inventory_export.sheets()))
        tubes = sheets["Tubes"]
        header = tubes[0]
        self.assertEqual(len(tubes) - 1, len(self.samples))
        rows = [dict(zip(header, r)) for r in tubes[1:] if dict(zip(header, r)).get("Box") == "Box 9"]
        self.assertEqual([r["Position"] for r in rows], ["B2", "B10"])          # B2 before B10, not text order
        self.assertTrue(all(len(str(r["Persistent ID"])) == 36 for r in rows))
        summary = {r[4]: r for r in sheets["Boxes"][1:]}
        self.assertEqual(summary["Box 9"][5], 2)


class MaintenanceTests(LabBase):
    TODAY = dt.date(2026, 10, 12)

    def instrument(self):
        st = db.state_payload()
        found = [x for x in st["equipment_instances"] if x["asset_tag"] == "CEN-T1"]
        if not found:
            db.create_equipment_instance({"equipment_model_id": st["equipment_models"][0]["id"], "asset_tag": "CEN-T1", "display_name": "Avanti T",
                                          "last_service_date": "2025-10-01", "next_service_due": "2026-10-01"})
            found = [x for x in db.state_payload()["equipment_instances"] if x["asset_tag"] == "CEN-T1"]
        return found[0]

    def column(self):
        st = db.state_payload()
        found = [x for x in st["column_instances"] if x["asset_tag"] == "HIS-T7"]
        if not found:
            db.create_column_instance({"column_model_id": st["column_models"][0]["id"], "asset_tag": "HIS-T7"})
            found = [x for x in db.state_payload()["column_instances"] if x["asset_tag"] == "HIS-T7"]
        return found[0]

    def test_service_updates_the_instrument_and_is_attributed(self):
        person = db.state_payload()["people"][0]
        db.set_actor(person["uid"])
        i = self.instrument()
        out = lab_ops.log_maintenance({"equipment_instance_id": i["id"], "kind": "Service", "done_on": "2026-10-10",
                                       "done_by": "Beckman field service", "result": "Passed", "next_due": "2027-10-10",
                                       "notes": "Rotor inspected"}, today=self.TODAY)
        self.assertEqual(out["updated"], ["last_service_date", "next_service_due"])
        st = db.state_payload()
        after = next(x for x in st["equipment_instances"] if x["id"] == i["id"])
        self.assertEqual((after["last_service_date"], after["next_service_due"]), ("2026-10-10", "2027-10-10"))
        ev = st["maintenance_events"][0]
        self.assertEqual((ev["kind"], ev["done_by"], ev["equipment_uid"]), ("Service", "Beckman field service", i["uid"]))
        self.assertEqual(ev["created_by"], person["id"])
        # the change to the instrument is in its history, by the same person
        with db.connect() as con:
            actors = {r[0] for r in con.execute("SELECT actor_person_id FROM audit_events WHERE table_name IN ('maintenance_events','equipment_instances') AND record_id IN (?,?)", (ev["id"], i["id"]))}
        self.assertEqual(actors, {person["id"]})

    def test_older_entry_does_not_move_dates_back_and_status_changes(self):
        i = self.instrument()
        lab_ops.log_maintenance({"equipment_instance_id": i["id"], "kind": "Calibration", "done_on": "2026-09-01", "next_due": "2027-09-01"}, today=self.TODAY)
        out = lab_ops.log_maintenance({"equipment_instance_id": i["id"], "kind": "Repair", "done_on": "2026-08-01", "status_after": "Out of service"}, today=self.TODAY)
        self.assertEqual(out["updated"], ["status"])
        after = next(x for x in db.state_payload()["equipment_instances"] if x["id"] == i["id"])
        self.assertEqual((after["last_service_date"], after["next_service_due"], after["status"]), ("2026-09-01", "2027-09-01", "Out of service"))
        lab_ops.log_maintenance({"equipment_instance_id": i["id"], "kind": "Cleaning", "done_on": "2026-10-11"}, today=self.TODAY)
        self.assertEqual(next(x for x in db.state_payload()["equipment_instances"] if x["id"] == i["id"])["last_service_date"], "2026-09-01")

    def test_column_cleaning(self):
        c = self.column()
        out = lab_ops.log_maintenance({"column_instance_id": c["id"], "kind": "Cleaning", "done_on": "2026-10-11", "next_due": "2026-11-11"}, today=self.TODAY)
        self.assertEqual(out["updated"], ["last_cleaned_date"])
        self.assertEqual(next(x for x in db.state_payload()["column_instances"] if x["id"] == c["id"])["last_cleaned_date"], "2026-10-11")

    def test_bad_entries_are_refused(self):
        i, c = self.instrument(), self.column()
        base = {"equipment_instance_id": i["id"], "kind": "Service", "done_on": "2026-10-01"}
        for change, msg in [({"equipment_instance_id": None}, "Choose one"), ({"column_instance_id": c["id"]}, "Choose one"),
                            ({"kind": "Polish"}, "must be one of"), ({"done_on": ""}, "required"), ({"done_on": "12/10/2026"}, "use a date"),
                            ({"done_on": "2026-12-01"}, "in the future"), ({"next_due": "2026-09-01"}, "after the date done"),
                            ({"result": "OK"}, "Result must"), ({"status_after": "Broken"}, "Status after"),
                            ({"equipment_instance_id": 99999}, "not found")]:
            with self.assertRaisesRegex(ValueError, msg):
                lab_ops.log_maintenance({**base, **change}, today=self.TODAY)
        self.assertEqual(db.state_payload()["maintenance_events"], [])

    def test_delete_and_due_list(self):
        i = self.instrument()
        e = lab_ops.log_maintenance({"equipment_instance_id": i["id"], "kind": "Other", "done_on": "2026-10-01"}, today=self.TODAY)
        lab_ops.delete_maintenance(e["id"])
        self.assertEqual(db.state_payload()["maintenance_events"], [])
        with self.assertRaisesRegex(ValueError, "not found"):
            lab_ops.delete_maintenance(e["id"])
        due = lab_ops.due_list(db.state_payload(), today=self.TODAY)
        mine = next(d for d in due if d["id"] == i["id"])
        self.assertEqual((mine["state"], mine["days"]), ("overdue", -11))
        self.assertEqual(due[0]["state"], "overdue")                                # most urgent first

    def test_kinds_results_and_statuses_match_the_interface_and_help(self):
        ui = (STATIC / "lab.js").read_text(encoding="utf-8")
        for field, values in (("kind", lab_ops.MAINTENANCE_KINDS), ("result", lab_ops.RESULTS), ("status_after", lab_ops.STATUSES)):
            listed = re.search(r"rawSelect\('" + field + r"','[^']*',\[([^\]]*)\]", ui).group(1)
            self.assertEqual(re.findall(r"'([^']*)'", listed), values, field)
            entry = help_texts.lookup(field, ["maintenance"])
            self.assertTrue(set(values) <= set(entry.get("choices") or {}), field)

    def test_json_export_and_import_keep_the_log(self):
        i, c = self.instrument(), self.column()
        lab_ops.log_maintenance({"equipment_instance_id": i["id"], "kind": "Calibration", "done_on": "2026-10-01", "result": "Passed after adjustment"}, today=self.TODAY)
        lab_ops.log_maintenance({"column_instance_id": c["id"], "kind": "Cleaning", "done_on": "2026-10-02", "notes": "0.5 M NaOH"}, today=self.TODAY)
        exported = json.loads(json.dumps(reporting.export_payload()))
        fresh = Path(self.tmp.name) / "fresh"
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = fresh, fresh / "purifylog.sqlite", fresh / "imports"
        db.init_db()
        reporting.init_reporting()
        out = app.import_state(exported)
        self.assertEqual(out["maintenance_events"], 2)
        got = {(e["kind"], e["equipment_uid"] or e["column_uid"], e.get("result"), e.get("notes")) for e in db.state_payload()["maintenance_events"]}
        self.assertEqual(got, {("Calibration", i["uid"], "Passed after adjustment", None), ("Cleaning", c["uid"], None, "0.5 M NaOH")})


class QuietHandler(app.Handler):
    def log_message(self, *args):
        pass


class LabHttpTests(LabBase):
    def setUp(self):
        super().setUp()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.errors = patch.object(app.traceback, "print_exc")
        self.errors.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.errors.stop()
        super().tearDown()

    def call(self, path, method="GET", payload=None):
        hdr = {"X-PurifyLog-Client": "1", "Content-Type": "application/json"} if method != "GET" else {}
        req = urllib.request.Request(self.url + path, data=json.dumps(payload).encode() if payload is not None else None, headers=hdr, method=method)
        try:
            r = urllib.request.urlopen(req, timeout=10)
        except urllib.error.HTTPError as exc:
            r = exc
        with r:
            return r.status, r.read(), r.headers

    def test_routes(self):
        ids = [s["id"] for s in self.samples[:2]]
        status, body, _ = self.call("/api/labels", "POST", {"ids": ids, "format": "roll-38x13"})
        self.assertEqual((status, json.loads(body)["count"]), (200, 2))            # a page to print: creates nothing
        status, body, _ = self.call("/api/sample-moves/batch", "POST", {"moves": [{"physical_sample_id": ids[0], "location": {"box": "B1", "position": "A1"}}]})
        self.assertEqual((status, json.loads(body)), (201, {"moved": 1}))
        status, body, headers = self.call("/api/tube-list")
        self.assertEqual(status, 200)
        self.assertIn("PurifyLog_tubes_", headers["Content-Disposition"])
        self.assertIn("Tubes", xlsx_io.read_sheets(body))
        st = db.state_payload()
        model = st["equipment_models"][0]["id"]
        db.create_equipment_instance({"equipment_model_id": model, "asset_tag": "PH-01"})
        inst = db.state_payload()["equipment_instances"][0]["id"]
        today = dt.date.today().isoformat()
        status, body, _ = self.call("/api/maintenance", "POST", {"equipment_instance_id": inst, "kind": "Calibration", "done_on": today})
        self.assertEqual(status, 201)
        eid = json.loads(body)["id"]
        self.assertEqual(self.call("/api/maintenance", "POST", {"equipment_instance_id": inst, "kind": "Nope", "done_on": today})[0], 400)
        self.assertEqual(self.call(f"/api/maintenance/{eid}", "DELETE")[0], 200)
        self.assertEqual(db.state_payload()["maintenance_events"], [])
        for asset in ("/lab.js", "/lab.css"):
            self.assertEqual(self.call(asset)[0], 200)


if __name__ == "__main__":
    unittest.main()
