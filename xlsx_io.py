"""Small dependency-free XLSX interchange codec used by the installed application.

This module implements runtime exports; the delivered template is authored
with the spreadsheet artifact tool. It never evaluates workbook formulas.
"""
from __future__ import annotations

import io
import math
import posixpath
import re
import zipfile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"


def column(n):
    s = ""
    while n:
        n, rem = divmod(n - 1, 26)
        s = chr(65 + rem) + s
    return s


def xmltext(value):
    # XML 1.0 disallows control codes even if the JSON/CSV record accepts them.
    s = str(value)
    return escape("".join(c for c in s if c in "\t\n\r" or 32 <= ord(c) <= 0xD7FF or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF))


def write_xlsx(sheets):
    result = io.BytesIO()
    names = list(sheets)
    with zipfile.ZipFile(result, "w", zipfile.ZIP_DEFLATED) as z:
        overrides = ''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1, len(names)+1))
        z.writestr("[Content_Types].xml", f'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>{overrides}</Types>')
        z.writestr("_rels/.rels", f'<Relationships xmlns="{PKG}"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        entries = ''.join(f'<sheet name={quoteattr(n)} sheetId="{i}" r:id="rId{i}"/>' for i,n in enumerate(names,1))
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{NS}" xmlns:r="{REL}"><sheets>{entries}</sheets></workbook>')
        entries = ''.join(f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1,len(names)+1))
        z.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{PKG}">{entries}<Relationship Id="rStyles" Type="{REL}/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml", f'<styleSheet xmlns="{NS}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF176B63"/></patternFill></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="3"><xf fontId="0" fillId="0" borderId="0" xfId="0"/><xf fontId="1" fillId="2" borderId="0" xfId="0" applyAlignment="1"><alignment wrapText="1" vertical="center"/></xf><xf fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top"/></xf></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
        for i, (name, spec) in enumerate(sheets.items(), 1):
            # A sheet is either a list of rows (first row = header) or a dict with
            # rows, header_rows, widths (list of column widths) and freeze_cols.
            if isinstance(spec, dict):
                rows = spec.get("rows") or []
                header_rows = int(spec.get("header_rows", 1))
                widths = spec.get("widths") or []
                freeze_cols = int(spec.get("freeze_cols", 0))
            else:
                rows, header_rows, widths, freeze_cols = spec, 1, [], 0
            validations = spec.get("validations", []) if isinstance(spec, dict) else []
            data = []
            for rn, row in enumerate(rows, 1):
                cells = []
                for cn, value in enumerate(row, 1):
                    if value is None:
                        continue
                    ref, sty = f"{column(cn)}{rn}", ' s="1"' if rn <= header_rows else ' s="2"'
                    if isinstance(value, bool):
                        cells.append(f'<c r="{ref}" t="b"{sty}><v>{int(value)}</v></c>')
                    elif isinstance(value, (int,float)) and math.isfinite(value):
                        cells.append(f'<c r="{ref}"{sty}><v>{value}</v></c>')
                    else:
                        # inlineStr stores =, +, @ literally, never as a formula.
                        cells.append(f'<c r="{ref}" t="inlineStr"{sty}><is><t xml:space="preserve">{xmltext(value)}</t></is></c>')
                data.append(f'<row r="{rn}"'+(' ht="44" customHeight="1"' if rn == 1 and header_rows == 1 else '')+'>'+''.join(cells)+'</row>')
            nc = max((len(r) for r in rows), default=1)
            if widths:
                cols = "".join(f'<col min="{n}" max="{n}" width="{w}" customWidth="1"/>' for n, w in enumerate(widths[:max(nc, 1)], 1))
                if nc > len(widths):
                    cols += f'<col min="{len(widths)+1}" max="{nc}" width="24" customWidth="1"/>'
            else:
                cols = f'<col min="1" max="{nc}" width="24" customWidth="1"/>'
            pane = ""
            if header_rows or freeze_cols:
                attrs = (f' xSplit="{freeze_cols}"' if freeze_cols else "") + (f' ySplit="{header_rows}"' if header_rows else "")
                active = "bottomRight" if header_rows and freeze_cols else "bottomLeft" if header_rows else "topRight"
                pane = f'<pane{attrs} topLeftCell="{column(freeze_cols+1)}{header_rows+1}" activePane="{active}" state="frozen"/>'
            autofilter = f'<autoFilter ref="A{header_rows}:{column(nc)}{max(header_rows,len(rows))}"/>' if header_rows and len(rows) > header_rows else ""
            dv = ""
            if validations:
                # In-cell dropdown lists: [(sqref, formula)], formula like '"A,B,C"' or a range.
                dv = f'<dataValidations count="{len(validations)}">' + "".join(
                    f'<dataValidation type="list" allowBlank="1" showErrorMessage="1" sqref="{ref}"><formula1>{xmltext(formula)}</formula1></dataValidation>'
                    for ref, formula in validations) + "</dataValidations>"
            z.writestr(f"xl/worksheets/sheet{i}.xml", f'<worksheet xmlns="{NS}"><sheetViews><sheetView workbookViewId="0">{pane}</sheetView></sheetViews><cols>{cols}</cols><sheetData>{"".join(data)}</sheetData>{autofilter}{dv}</worksheet>')
    return result.getvalue()


def _parse_xml(raw):
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("XML entity definitions are not supported")
    return ET.fromstring(raw)


def read_reporting_sheet(raw):
    return read_sheets(raw, ["Reporting"], required=["Reporting"])["Reporting"]


class Sheets(dict):
    """Sheet name -> rows; .date1904 tells whether the workbook uses the Mac 1904 calendar."""
    date1904 = False


def read_sheets(raw, names=None, required=(), allow_formulas=False, max_rows=10000, max_cols=200):
    """Read the named sheets (all sheets when names is None) into lists of rows.

    Formulas are rejected unless allow_formulas=True, in which case the value
    Excel cached when the workbook was last saved is used (never evaluated here).
    """
    if len(raw) > 25 * 1024 * 1024:
        raise ValueError("Workbook exceeds 25 MiB")
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile:
        raise ValueError("This file is not an .xlsx or .ods workbook")
    with archive as z:
        infos = z.infolist()
        if len(infos) > 2000 or sum(i.file_size for i in infos) > 80 * 1024 * 1024:
            raise ValueError("Workbook expands beyond allowed size")
        if any("vbaproject" in i.filename.lower() for i in infos):
            raise ValueError("Use a macro-free .xlsx workbook")
        if _is_ods(z):
            return _read_ods(z, names, required, allow_formulas, max_rows, max_cols)
        if "xl/workbook.xml" not in z.namelist():
            raise ValueError("This file is not an .xlsx or .ods workbook")
        rels = {r.attrib["Id"]: r.attrib for r in _parse_xml(z.read("xl/_rels/workbook.xml.rels"))}
        workbook = _parse_xml(z.read("xl/workbook.xml"))
        sheet_elems = workbook.findall(f"{{{NS}}}sheets/{{{NS}}}sheet")
        available = {s.attrib.get("name"): s for s in sheet_elems}
        for name in required:
            if name not in available:
                raise ValueError(f"Workbook requires a sheet named {name}")
        strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            strings = ["".join(t.text or "" for t in si.iter(f"{{{NS}}}t") if not _in_phonetic(si, t)) for si in _parse_xml(z.read("xl/sharedStrings.xml"))]
        settings = workbook.find(f"{{{NS}}}workbookPr")
        date1904 = settings is not None and settings.attrib.get("date1904") in ("1", "true")
        out = Sheets()
        out.date1904 = date1904
        for name, sheet in available.items():
            if names is not None and name not in names:
                continue
            rel = rels[sheet.attrib[f"{{{REL}}}id"]]
            if rel.get("TargetMode") == "External":
                raise ValueError("External workbook relationships are unsupported")
            target = rel["Target"]
            path = posixpath.normpath(target.lstrip("/") if target.startswith("/") else "xl/" + target)
            if not path.startswith("xl/") or ".." in path.split("/"):
                raise ValueError("Invalid worksheet path")
            out[name] = _read_rows(z.read(path), strings, name, allow_formulas, max_rows, max_cols)
        if names is not None and "Reporting" in out and date1904:
            rows = out["Reporting"]
            # Mac-created workbooks can use the 1904 calendar. Normalise its serials
            # to the 1900 calendar consumed by prepare_import, only for date metadata.
            for ci, key in enumerate(rows[0] if rows else []):
                if key == "recorded_on":
                    for row in rows[1:]:
                        if len(row) > ci and isinstance(row[ci], (int, float)) and not isinstance(row[ci], bool):
                            row[ci] += 1462
        return out


def _in_phonetic(si, t):
    # Ignore East-Asian phonetic runs (<rPh>) when flattening shared strings.
    for rph in si.findall(f"{{{NS}}}rPh"):
        if t in list(rph.iter(f"{{{NS}}}t")):
            return True
    return False


def _read_rows(xml, strings, sheet_name, allow_formulas, max_rows, max_cols):
    rows = []
    for row in _parse_xml(xml).findall(f"{{{NS}}}sheetData/{{{NS}}}row"):
        rn = int(row.attrib.get("r", len(rows)+1))
        if rn > max_rows + 1:
            raise ValueError(f"{sheet_name} sheet exceeds {max_rows} data rows")
        while len(rows) < rn:
            rows.append([])
        values = rows[rn-1]
        for c in row.findall(f"{{{NS}}}c"):
            if c.find(f"{{{NS}}}f") is not None and not allow_formulas:
                raise ValueError(f'Formulas are not accepted in {sheet_name} ({c.attrib.get("r")}). Paste values before importing.')
            match = re.match(r"([A-Z]+)\d+$", c.attrib.get("r", ""))
            if not match:
                raise ValueError("Invalid cell reference")
            ci = 0
            for char in match[1]:
                ci = ci*26 + ord(char)-64
            if ci < 1 or ci > max_cols:
                raise ValueError(f"{sheet_name} sheet exceeds {max_cols} columns")
            while len(values) < ci:
                values.append(None)
            typ = c.attrib.get("t")
            text = c.findtext(f"{{{NS}}}v")
            if typ == "inlineStr":
                value = "".join(t.text or "" for t in c.iter(f"{{{NS}}}t"))
            elif typ == "s":
                value = strings[int(text)]
            elif typ == "b":
                value = text == "1"
            elif typ == "e":
                raise ValueError(f'Excel cell error in {sheet_name} at {c.attrib.get("r")}')
            elif text is None:
                value = None
            elif typ == "str":
                value = text
            elif typ == "d":
                from datetime import datetime
                value = datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
            else:
                value = float(text)
                if value.is_integer():
                    value = int(value)
            values[ci-1] = value
    return rows


# ---------------------------------------------------------------- OpenDocument spreadsheets (.ods)
# LibreOffice, Apache OpenOffice and Google Sheets can all save .ods; Apache OpenOffice cannot save .xlsx.
ODS_OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
ODS_TABLE = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
ODS_TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"


def _is_ods(z):
    names = z.namelist()
    if "content.xml" not in names:
        return False
    mime = z.read("mimetype").decode("ascii", "replace").strip() if "mimetype" in names else ""
    return mime in ("", "application/vnd.oasis.opendocument.spreadsheet", "application/vnd.oasis.opendocument.spreadsheet-template")


def _ods_text(el):
    """Text of a cell: paragraphs joined by new lines; spaces, tabs and line breaks kept."""
    def walk(node):
        out = [node.text or ""]
        for child in node:
            tag = child.tag.split("}")[-1]
            if tag == "s":
                out.append(" " * int(child.attrib.get(f"{{{ODS_TEXT}}}c", "1")))
            elif tag == "tab":
                out.append("\t")
            elif tag == "line-break":
                out.append("\n")
            elif tag not in ("annotation", "note"):
                out.append(walk(child))
            out.append(child.tail or "")
        return "".join(out)
    return "\n".join(walk(p) for p in el.findall(f"{{{ODS_TEXT}}}p"))


def _ods_rows(table):
    """table:table-row elements in order, including those inside header-rows or row groups."""
    for child in table:
        tag = child.tag.split("}")[-1]
        if tag == "table-row":
            yield child
        elif tag in ("table-header-rows", "table-rows", "table-row-group"):
            yield from _ods_rows(child)


def _read_ods(z, names, required, allow_formulas, max_rows, max_cols):
    if any(n.lower().startswith(("basic/", "scripts/")) for n in z.namelist()):
        raise ValueError("Use a macro-free workbook")
    root = _parse_xml(z.read("content.xml"))
    tables = root.findall(f"{{{ODS_OFFICE}}}body/{{{ODS_OFFICE}}}spreadsheet/{{{ODS_TABLE}}}table")
    available = {t.attrib.get(f"{{{ODS_TABLE}}}name"): t for t in tables}
    for name in required:
        if name not in available:
            raise ValueError(f"Workbook requires a sheet named {name}")
    out = Sheets()
    for name, table in available.items():
        if names is not None and name not in names:
            continue
        rows, rn = [], 0
        for row in _ods_rows(table):
            repeat = int(row.attrib.get(f"{{{ODS_TABLE}}}number-rows-repeated", "1"))
            values, ci = [], 0
            for cell in row:
                tag = cell.tag.split("}")[-1]
                if tag not in ("table-cell", "covered-table-cell"):
                    continue
                span = int(cell.attrib.get(f"{{{ODS_TABLE}}}number-columns-repeated", "1"))
                value = _ods_value(cell, name, rn + 1, ci + 1, allow_formulas)
                if value is not None:
                    if ci + span > max_cols:
                        raise ValueError(f"{name} sheet exceeds {max_cols} columns")
                    while len(values) < ci:
                        values.append(None)
                    values.extend([value] * span)
                ci += span
            if values:
                if rn + repeat > max_rows + 1:
                    raise ValueError(f"{name} sheet exceeds {max_rows} data rows")
                while len(rows) < rn:
                    rows.append([])
                rows.extend([list(values) for _ in range(repeat)])
            rn += repeat
        out[name] = rows
    return out


def _ods_value(cell, sheet, r, c, allow_formulas):
    a = cell.attrib
    if a.get(f"{{{ODS_TABLE}}}formula") and not allow_formulas:
        raise ValueError(f"Formulas are not accepted in {sheet} (row {r}, column {c}). Paste values before importing.")
    kind = a.get(f"{{{ODS_OFFICE}}}value-type")
    if kind in ("float", "percentage", "currency"):
        value = float(a.get(f"{{{ODS_OFFICE}}}value"))
        return int(value) if value.is_integer() else value
    if kind == "boolean":
        return a.get(f"{{{ODS_OFFICE}}}boolean-value") == "true"
    if kind == "date":
        return a.get(f"{{{ODS_OFFICE}}}date-value", "")[:10]
    if kind == "time":
        return _ods_text(cell) or a.get(f"{{{ODS_OFFICE}}}time-value")
    text = _ods_text(cell)
    return text if text != "" else None
