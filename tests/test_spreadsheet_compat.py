"""Workbooks edited in LibreOffice (and so OpenOffice-style .ods files) import like Excel files.

The fixtures were produced by LibreOffice 24.2: PurifyLog's own workbooks opened in LibreOffice,
edited there (a new chemical, a protocol reference, a date typed as a date) and saved as .xlsx and .ods.
"""
import io
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path

import db
import demo
import lab_inventory
import reporting
import xlsx_io

LO = Path(__file__).resolve().parent / "fixtures" / "libreoffice"


def ods(content_rows, extra=None, mimetype="application/vnd.oasis.opendocument.spreadsheet"):
    """A minimal hand-written .ods: content_rows is the inner XML of one table named Sheet1."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("mimetype", mimetype)
        z.writestr("content.xml", f'''<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">
<office:body><office:spreadsheet><table:table table:name="Sheet1">{content_rows}</table:table></office:spreadsheet></office:body>
</office:document-content>''')
        for name, data in (extra or {}).items():
            z.writestr(name, data)
    return buf.getvalue()


class OdsReaderTests(unittest.TestCase):
    def test_values_repeats_and_text(self):
        raw = ods('''
          <table:table-header-rows><table:table-row>
            <table:table-cell office:value-type="string"><text:p>Name</text:p></table:table-cell>
            <table:table-cell office:value-type="string"><text:p>Volume</text:p></table:table-cell>
            <table:table-cell office:value-type="string"><text:p>Date</text:p></table:table-cell>
          </table:table-row></table:table-header-rows>
          <table:table-row table:number-rows-repeated="2">
            <table:table-cell office:value-type="string"><text:p>a<text:s text:c="2"/>b</text:p><text:p>line 2</text:p></table:table-cell>
            <table:table-cell office:value-type="float" office:value="2.5"><text:p>2,5</text:p></table:table-cell>
            <table:table-cell office:value-type="date" office:date-value="2026-10-01T00:00:00"><text:p>01/10/26</text:p></table:table-cell>
            <table:table-cell table:number-columns-repeated="1020"/>
          </table:table-row>
          <table:table-row table:number-rows-repeated="3"><table:table-cell table:number-columns-repeated="1024"/></table:table-row>
          <table:table-row>
            <table:table-cell table:number-columns-repeated="2"/>
            <table:table-cell office:value-type="float" office:value="7"><text:p>7</text:p></table:table-cell>
            <table:table-cell office:value-type="boolean" office:boolean-value="true"><text:p>TRUE</text:p></table:table-cell>
          </table:table-row>
          <table:table-row table:number-rows-repeated="1048570"><table:table-cell table:number-columns-repeated="1024"/></table:table-row>''')
        rows = xlsx_io.read_sheets(raw)["Sheet1"]
        self.assertEqual(rows[0], ["Name", "Volume", "Date"])
        self.assertEqual(rows[1], ["a  b\nline 2", 2.5, "2026-10-01"])   # stored value, not the displayed "2,5"
        self.assertEqual(rows[2], rows[1])
        self.assertEqual(rows[3:6], [[], [], []])
        self.assertEqual(rows[6], [None, None, 7, True])
        self.assertEqual(len(rows), 7)                                    # a million empty rows cost nothing

    def test_formulas_macros_and_other_files_are_refused(self):
        formula = ods('<table:table-row><table:table-cell table:formula="of:=1+1" office:value-type="float" office:value="2"/></table:table-row>')
        with self.assertRaisesRegex(ValueError, "Formulas are not accepted"):
            xlsx_io.read_sheets(formula)
        self.assertEqual(xlsx_io.read_sheets(formula, allow_formulas=True)["Sheet1"], [[2]])   # cached value, never evaluated
        with self.assertRaisesRegex(ValueError, "macro-free"):
            xlsx_io.read_sheets(ods("", {"Basic/Standard/Module1.xml": "<x/>"}))
        with self.assertRaisesRegex(ValueError, "requires a sheet named Reporting"):
            xlsx_io.read_reporting_sheet(ods(""))
        with self.assertRaisesRegex(ValueError, ".xlsx or .ods"):
            other = io.BytesIO()
            with zipfile.ZipFile(other, "w") as z:
                z.writestr("readme.txt", "a zip that is not a workbook")
            xlsx_io.read_sheets(other.getvalue())
        with self.assertRaisesRegex(ValueError, ".xlsx or .ods"):
            xlsx_io.read_sheets(b"not a zip")


class LibreOfficeRoundTripTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="purifylog_compat_")
        self.old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        folder = Path(self.tmp.name)
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = folder, folder / "purifylog.sqlite", folder / "imports"
        db.init_db()
        reporting.init_reporting()
        demo.load(today=date(2026, 10, 12))  # the day the LibreOffice files were saved

    def tearDown(self):
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = self.old
        self.tmp.cleanup()

    def test_xlsx_and_ods_saved_by_libreoffice_read_the_same(self):
        # (date_lo differs on purpose: .xlsx stores a date as a day number, .ods as a date; both import as 2026-10-01 below)
        for name in ("lab_inventory_lo",):
            a = xlsx_io.read_sheets((LO / f"{name}.xlsx").read_bytes(), allow_formulas=True)
            b = xlsx_io.read_sheets((LO / f"{name}.ods").read_bytes(), allow_formulas=True)
            self.assertEqual(list(a), list(b))
            for sheet in a:
                width = max([len(r) for r in a[sheet] + b[sheet]] or [0])
                pad = lambda rows: [r + [None] * (width - len(r)) for r in rows]
                self.assertEqual(pad(a[sheet]), pad(b[sheet]), f"{name} / {sheet}")

    def test_lab_workbook_edited_in_libreoffice_imports(self):
        for ext in ("xlsx", "ods"):
            p = lab_inventory.preview((LO / f"lab_inventory_lo.{ext}").read_bytes())
            self.assertEqual(p["errors"], [], ext)
            self.assertEqual([(c["sheet"], c["action"], c["key"]) for c in p["changes"]], [("Chemicals", "new", "Test chemical (LibreOffice)")], ext)
            self.assertEqual(p["changes"][0]["record"]["notes"], "=added in LibreOffice")   # stays text, never a formula

    def test_metadata_with_a_date_typed_in_libreoffice_imports(self):
        for ext in ("xlsx", "ods"):
            p = reporting.prepare_import(xlsx_io.read_reporting_sheet((LO / f"date_lo.{ext}").read_bytes()))
            self.assertEqual(p["errors"], [], ext)
            fields = p["changes"][0]["fields"]
            self.assertEqual((fields["recorded_on"], fields["protocol_reference"]), ("2026-10-01", "0042 / SEPT2"), ext)


if __name__ == "__main__":
    unittest.main()
