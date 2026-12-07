"""Lab inventory workbook: manage equipment and reference lists from Excel.

Export writes every inventory table to one .xlsx file. People add rows or edit
cells in Excel and import the file back. Import is two-step: a preview lists
new records, changed fields and row errors; nothing is written until the same
file is applied, and then everything is written in one transaction.

Rules
- Rows are matched on their key columns (marked * in the header). A key that
  does not exist yet creates a new record.
- A blank cell leaves the stored value unchanged. Records are never deleted
  from Excel; set Status to "Retired" instead.
- Missing manufacturers and equipment categories are created automatically.
"""
from __future__ import annotations

import hashlib
import math
import re
from datetime import date, timedelta
from typing import Any

import db
import help_texts
import identifiers
import xlsx_io

STATUSES = ["Active", "In repair", "Out of service", "Retired"]
LIST_CATEGORIES = ["Storage units", "Buffers", "Clients", "Projects"]
LOC_KEYS = ["site", "storage_unit", "compartment", "shelf_rack", "box", "position"]
PERSON_STATUSES = ["Active", "Left"]
ID_KINDS = {"orcid": "orcid", "scholar": "scholar", "ror": "ror", "taxonomy": "taxonomy", "cellosaurus": "cellosaurus", "chebi": "chebi", "pubchem": "pubchem"}


def col(key, header, kind="text", required=False, help=None, options=None):
    return {"key": key, "header": header + (" *" if required else ""), "kind": kind, "required": required, "help": help, "options": options}


SHEETS: dict[str, dict[str, Any]] = {
    "People": {
        "help": "Lab members. Each person is identified by an ORCID iD (preferred) or a Google Scholar profile link.",
        "key": ["orcid", "google_scholar_id"],
        "columns": [
            col("display_name", "Name", required=True),
            col("orcid", "ORCID iD", "orcid", help="e.g. 0000-0002-1825-0097 or https://orcid.org/…; matches the person on re-import"),
            col("google_scholar_id", "Google Scholar profile", "scholar", help="Profile link (…citations?user=…) if the person has no ORCID iD"),
            col("email", "Email"), col("affiliation", "Affiliation"),
            col("ror_id", "Institution ROR ID", "ror", help="e.g. 05gq02987 or https://ror.org/05gq02987"),
            col("role", "Role", help="e.g. Postdoc, Technician, PI"),
            col("status", "Status", options=PERSON_STATUSES), col("share_in_exports", "Named in exports", options=["yes", "no"],
                help="yes = name and ORCID iD may appear in EXPERT / ML exports of records they created"),
            col("notes", "Notes"),
            col("uid", "Persistent ID (read only)", "readonly", help="Assigned by PurifyLog; ignored on import"),
        ],
    },
    "Instruments": {
        "help": "Physical instruments in the lab (each centrifuge, ÄKTA, sonicator…). Asset tag identifies the instrument.",
        "key": ["asset_tag"],
        "columns": [
            col("asset_tag", "Asset tag", required=True, help="Unique label on the instrument, e.g. CEN-01"),
            col("display_name", "Display name", help="Name people use, e.g. Big centrifuge, room 2.14"),
            col("manufacturer", "Manufacturer", required=True),
            col("category", "Category", required=True, help="e.g. Centrifuge, FPLC system, Sonicator"),
            col("model_name", "Model", required=True, help="Created automatically if it is new"),
            col("serial_number", "Serial number"),
            col("status", "Status", options=STATUSES),
            col("last_service_date", "Last service", "date"),
            col("next_service_due", "Next service due", "date"),
            col("site", "Site / lab"), col("storage_unit", "Room / area"), col("position", "Bench / position"),
            col("notes", "Notes"),
            col("uid", "Persistent ID (read only)", "readonly", help="Assigned by PurifyLog; ignored on import"),
        ],
    },
    "Equipment models": {
        "help": "Product models. One model can have several physical instruments.",
        "key": ["manufacturer", "category", "model_name"],
        "columns": [
            col("manufacturer", "Manufacturer", required=True), col("category", "Category", required=True),
            col("model_name", "Model", required=True), col("legacy_brand", "Former brand"), col("product_code", "Product code"),
            col("notes", "Notes"),
        ],
    },
    "Rotors": {
        "help": "Centrifuge rotors. List compatible centrifuge models separated by semicolons.",
        "key": ["manufacturer", "name"],
        "columns": [
            col("manufacturer", "Manufacturer", required=True), col("name", "Rotor", required=True),
            col("rotor_type", "Type", help="Fixed angle, swinging bucket…"), col("max_rpm", "Max rpm", "number"),
            col("max_rcf_xg", "Max RCF (× g)", "number"), col("capacity", "Capacity", help="e.g. 6 × 500 mL"),
            col("compatible_centrifuges", "Compatible centrifuge models", help="e.g. Avanti J-15R; Avanti JXN-26"),
            col("notes", "Notes"),
        ],
    },
    "Column models": {
        "help": "Chromatography column products (catalogue data).",
        "key": ["manufacturer", "name"],
        "columns": [
            col("manufacturer", "Manufacturer", required=True), col("name", "Column", required=True),
            col("technique", "Technique", help="Affinity, Ion exchange, Size-exclusion (SEC)…"),
            col("product_code", "Product code"), col("column_volume_ml", "Column volume (mL)", "number"),
            col("recommended_flow_ml_min", "Recommended flow (mL/min)", "number"), col("max_flow_ml_min", "Max flow (mL/min)", "number"),
            col("pressure_reference_mpa", "Pressure limit (MPa)", "number"), col("pressure_reference_type", "Pressure limit type"),
            col("media_name", "Resin / medium"), col("particle_size_um", "Particle size (µm)", "number"), col("bed_dimensions", "Bed dimensions"),
            col("molecular_weight_range", "Separation range"), col("ph_range", "pH range"), col("legacy_brand", "Former brand"),
            col("notes", "Notes"),
        ],
    },
    "Columns": {
        "help": "Physical columns you own. Asset tag identifies the column.",
        "key": ["asset_tag"],
        "columns": [
            col("asset_tag", "Asset tag", required=True, help="e.g. SEC-200-03"),
            col("manufacturer", "Manufacturer", required=True), col("model_name", "Column model", required=True),
            col("serial_number", "Serial number"), col("first_used_date", "First used", "date"),
            col("run_count", "Runs", "integer"), col("last_cleaned_date", "Last cleaned (CIP)", "date"),
            col("status", "Status", options=STATUSES),
            col("site", "Site / lab"), col("storage_unit", "Storage unit"), col("shelf_rack", "Shelf / rack"),
            col("notes", "Notes"),
            col("uid", "Persistent ID (read only)", "readonly", help="Assigned by PurifyLog; ignored on import"),
        ],
    },
    "Host strains": {
        "help": "Expression hosts and cell lines.",
        "key": ["name"],
        "columns": [col("name", "Strain / cell line", required=True), col("organism", "Organism"), col("genotype", "Genotype / notes on strain"),
                    col("ncbi_taxonomy_id", "NCBI Taxonomy ID", "taxonomy", help="e.g. 469008 for E. coli BL21(DE3), 7108 for Sf9 (Spodoptera frugiperda)"),
                    col("cellosaurus_id", "Cellosaurus / RRID", "cellosaurus", help="Cell lines only, e.g. CVCL_0045 for HEK293"),
                    col("notes", "Notes")],
    },
    "Chemicals": {
        "help": "Buffer components and additives, linked to ChEBI / PubChem. Buffer components are matched to this list by name or other name.",
        "key": ["name"],
        "columns": [col("name", "Chemical", required=True, help="As written in buffers, e.g. HEPES, NaCl, TCEP"),
                    col("synonyms", "Other names", help="Separate with ; e.g. Tris-HCl; Tris base"),
                    col("chebi_id", "ChEBI ID", "chebi", help="e.g. CHEBI:15377 — look it up at ebi.ac.uk/chebi"),
                    col("pubchem_cid", "PubChem CID", "pubchem", help="Compound ID number from pubchem.ncbi.nlm.nih.gov"),
                    col("notes", "Notes")],
    },
    "Media": {"help": "Culture media.", "key": ["name"], "columns": [col("name", "Medium", required=True), col("notes", "Composition / notes")]},
    "Antibiotics": {"help": "Selection antibiotics.", "key": ["name"], "columns": [col("name", "Antibiotic", required=True), col("notes", "Notes")]},
    "Manufacturers": {
        "help": "Suppliers and instrument makers.",
        "key": ["name"],
        "columns": [col("name", "Manufacturer", required=True), col("legacy_name", "Former name"), col("website", "Website"), col("notes", "Notes")],
    },
    "Lists": {
        "help": "Suggestion lists shown while typing: " + ", ".join(LIST_CATEGORIES) + ".",
        "key": ["category", "value"],
        "columns": [col("category", "List", required=True, options=LIST_CATEGORIES), col("value", "Value", required=True), col("notes", "Notes")],
    },
}

# Every column explains itself in the "How to use" tab: help written above
# wins; otherwise the text kept with the rest of the in-software help
# (help_texts.INVENTORY; tests/test_help.py checks none is missing).
for _name, _spec in SHEETS.items():
    for _c in _spec["columns"]:
        _c["help"] = _c["help"] or help_texts.inventory_help(_name, _c["key"])
ORDER = list(SHEETS)


# ---------------------------------------------------------------- export

def _current(con) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    out["People"] = []
    for r in con.execute("SELECT * FROM people ORDER BY active DESC, display_name COLLATE NOCASE").fetchall():
        d = dict(r)
        d["status"] = "Active" if d["active"] else "Left"
        d["share_in_exports"] = "yes" if d["share_in_exports"] else "no"
        out["People"].append(d)
    out["Instruments"] = []
    for r in con.execute("""SELECT ei.*, em.model_name, m.name AS manufacturer, c.name AS category
                            FROM equipment_instances ei JOIN equipment_models em ON em.id=ei.equipment_model_id
                            JOIN manufacturers m ON m.id=em.manufacturer_id JOIN equipment_categories c ON c.id=em.category_id
                            ORDER BY c.name, m.name, em.model_name, ei.asset_tag""").fetchall():
        d = dict(r)
        d.update(db.location_path(con, r["storage_location_id"]))
        out["Instruments"].append(d)
    out["Equipment models"] = [dict(r) for r in con.execute(
        """SELECT em.*, m.name AS manufacturer, c.name AS category FROM equipment_models em
           JOIN manufacturers m ON m.id=em.manufacturer_id JOIN equipment_categories c ON c.id=em.category_id
           ORDER BY c.name, m.name, em.model_name""").fetchall()]
    rotors = []
    for r in con.execute("SELECT r.*, m.name AS manufacturer FROM rotor_models r JOIN manufacturers m ON m.id=r.manufacturer_id ORDER BY m.name, r.name").fetchall():
        d = dict(r)
        d["compatible_centrifuges"] = "; ".join(x[0] for x in con.execute(
            """SELECT em.model_name FROM equipment_rotor_compatibility x JOIN equipment_models em ON em.id=x.equipment_model_id
               WHERE x.rotor_model_id=? ORDER BY em.model_name""", (r["id"],)).fetchall()) or None
        rotors.append(d)
    out["Rotors"] = rotors
    out["Column models"] = [dict(r) for r in con.execute(
        """SELECT cm.*, m.name AS manufacturer, st.name AS technique FROM column_models cm
           JOIN manufacturers m ON m.id=cm.manufacturer_id LEFT JOIN separation_techniques st ON st.id=cm.technique_id
           ORDER BY st.name, m.name, cm.name""").fetchall()]
    cols = []
    for r in con.execute("""SELECT ci.*, cm.name AS model_name, m.name AS manufacturer FROM column_instances ci
                            JOIN column_models cm ON cm.id=ci.column_model_id JOIN manufacturers m ON m.id=cm.manufacturer_id
                            ORDER BY m.name, cm.name, ci.asset_tag""").fetchall():
        d = dict(r)
        d.update(db.location_path(con, r["storage_location_id"]))
        cols.append(d)
    out["Columns"] = cols
    out["Host strains"] = [dict(r) for r in con.execute("SELECT * FROM host_strains ORDER BY name").fetchall()]
    out["Chemicals"] = [dict(r) for r in con.execute("SELECT * FROM chemicals ORDER BY name COLLATE NOCASE").fetchall()]
    out["Media"] = [dict(r) for r in con.execute("SELECT * FROM media ORDER BY name").fetchall()]
    out["Antibiotics"] = [dict(r) for r in con.execute("SELECT * FROM antibiotics ORDER BY name").fetchall()]
    out["Manufacturers"] = [dict(r) for r in con.execute("SELECT * FROM manufacturers ORDER BY name").fetchall()]
    q = ",".join("?" * len(LIST_CATEGORIES))
    out["Lists"] = [dict(r) for r in con.execute(f"SELECT * FROM lookup_values WHERE category IN ({q}) ORDER BY category, value", LIST_CATEGORIES).fetchall()]
    return out


def export_sheets() -> dict[str, Any]:
    with db.connect() as con:
        current = _current(con)
        categories = [r[0] for r in con.execute("SELECT name FROM equipment_categories ORDER BY name")]
        techniques = [r[0] for r in con.execute("SELECT name FROM separation_techniques ORDER BY name")]
        manufacturers = [r[0] for r in con.execute("SELECT name FROM manufacturers ORDER BY name")]
    guide = [["PurifyLog lab inventory workbook", ""],
             ["How to use", "Add rows or edit cells on any tab, save, then in PurifyLog open Lab setup → Import from Excel. You will see a preview before anything changes."],
             ["Matching", "Rows are matched on the columns marked *. A new value in those columns creates a new record."],
             ["People", "Matched on the ORCID iD, or on the Google Scholar profile when the person has no ORCID iD. ORCID iDs are checked for typos (check digit). Name is required."],
             ["Persistent IDs", "Columns marked 'read only' show PurifyLog's persistent IDs. They are ignored on import."],
             ["Blank cells", "A blank cell keeps the value already stored in PurifyLog."],
             ["Removing equipment", "Records are not deleted from Excel. Set Status to Retired (or Out of service)."],
             ["Dates", "Type dates as Excel dates or as YYYY-MM-DD."],
             ["New manufacturers / categories", "Created automatically when an instrument or model uses one that does not exist yet."],
             ["Valid values", "The Valid values tab lists categories, techniques, statuses and lists. Others are allowed where noted."],
             ["", ""],
             ["Tab", "What it holds"]] + [[name, SHEETS[name]["help"]] for name in ORDER]
    guide += [["", ""], ["Column", "Guidance"]]
    for name in ORDER:
        for c in SHEETS[name]["columns"]:
            if c.get("help"):
                guide.append([f"{name} → {c['header'].rstrip(' *')}", c["help"]])
    sheets: dict[str, Any] = {"How to use": {"rows": guide, "header_rows": 1, "widths": [34, 120]}}
    for name in ORDER:
        spec = SHEETS[name]
        header = [c["header"] for c in spec["columns"]]
        rows = [header]
        for rec in current[name]:
            values = [_display(rec.get(c["key"])) for c in spec["columns"]]
            if name in ("Instruments", "Columns") and not rec.get("asset_tag"):
                values[0] = f"#{rec['id']}"  # untagged item: matched by its PurifyLog id on re-import
            rows.append(values)
        validations = []
        for i, c in enumerate(spec["columns"]):
            letter = xlsx_io.column(i + 1)
            if c["key"] == "status":
                validations.append((f"{letter}2:{letter}2000", '"' + ",".join(PERSON_STATUSES if name == "People" else STATUSES) + '"'))
            elif c["key"] == "share_in_exports":
                validations.append((f"{letter}2:{letter}2000", '"yes,no"'))
            elif c["key"] == "category" and name == "Lists":
                validations.append((f"{letter}2:{letter}2000", '"' + ",".join(LIST_CATEGORIES) + '"'))
        widths = [max(12, min(40, len(h) + 6)) for h in header]
        sheets[name] = {"rows": rows, "header_rows": 1, "widths": widths, "validations": validations}
    longest = max(len(categories), len(techniques), len(STATUSES), len(LIST_CATEGORIES), len(manufacturers))
    pad = lambda xs: xs + [None] * (longest - len(xs))
    valid = [["Equipment categories", "Column techniques", "Status", "Lists", "Manufacturers"]]
    valid += [list(r) for r in zip(pad(categories), pad(techniques), pad(STATUSES), pad(LIST_CATEGORIES), pad(manufacturers))]
    sheets["Valid values"] = {"rows": valid, "header_rows": 1, "widths": [26, 30, 16, 16, 28]}
    return sheets


def _display(v):
    if v is None or v == "":
        return None
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v


# ---------------------------------------------------------------- import

def _norm_header(h) -> str:
    return re.sub(r"\s+", " ", str(h or "").replace("*", "")).strip().casefold()


def _cell(value, kind, date1904):
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if kind in ID_KINDS:
        if isinstance(value, float) and value.is_integer():
            value = int(value)  # Excel stores a typed taxonomy ID as a number
        return identifiers.normalize(ID_KINDS[kind], value)
    if kind in ("number", "integer"):
        if isinstance(value, bool):
            raise ValueError("expected a number")
        try:
            v = float(str(value).replace(",", ".")) if isinstance(value, str) else float(value)
        except ValueError:
            raise ValueError(f"'{value}' is not a number")
        if not math.isfinite(v) or v < 0:
            raise ValueError("must be zero or a positive number")
        if kind == "integer":
            if not v.is_integer():
                raise ValueError("must be a whole number")
            return int(v)
        return int(v) if v.is_integer() else v
    if kind == "date":
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            base = date(1904, 1, 1) if date1904 else date(1899, 12, 30)
            return (base + timedelta(days=int(value))).isoformat()
        text = str(value).strip()[:10]
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError:
            raise ValueError(f"'{value}' is not a date (use YYYY-MM-DD)")
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value).strip()
    if len(text) > 2000:
        raise ValueError("text longer than 2000 characters")
    return text


def _parse(sheets) -> tuple[dict[str, list[tuple[int, dict]]], list[dict]]:
    parsed: dict[str, list[tuple[int, dict]]] = {}
    errors: list[dict] = []
    for name in ORDER:
        rows = sheets.get(name)
        if rows is None:
            continue
        spec = SHEETS[name]
        if not rows or not any(v not in (None, "") for v in rows[0]):
            continue
        header = [_norm_header(h) for h in rows[0]]
        lookup = {}
        for c in spec["columns"]:
            lookup[_norm_header(c["header"])] = c
            lookup[c["key"].replace("_", " ")] = c
            lookup[c["key"]] = c
        index = {}
        for i, h in enumerate(header):
            if not h:
                continue
            c = lookup.get(h)
            if c is None:
                errors.append({"sheet": name, "row": 1, "error": f"Unknown column '{rows[0][i]}'"})
                continue
            if c["key"] in index.values():
                errors.append({"sheet": name, "row": 1, "error": f"Column '{rows[0][i]}' appears twice"})
            index[i] = c["key"]
        missing_required = [c["header"] for c in spec["columns"] if c["required"] and c["key"] not in index.values()]
        if missing_required:
            errors.append({"sheet": name, "row": 1, "error": "Missing column(s): " + ", ".join(missing_required)})
            continue
        kinds = {c["key"]: c for c in spec["columns"]}
        seen = {}
        out = []
        for rn, row in enumerate(rows[1:], 2):
            if not any(v not in (None, "") and str(v).strip() for v in row):
                continue
            rec, problems = {}, []
            for i, key in index.items():
                if kinds[key]["kind"] == "readonly":
                    continue
                raw = row[i] if i < len(row) else None
                try:
                    v = _cell(raw, kinds[key]["kind"], getattr(sheets, "date1904", False))
                except ValueError as e:
                    problems.append(f"{kinds[key]['header'].rstrip(' *')}: {e}")
                    continue
                if v is not None and kinds[key].get("options") and v not in kinds[key]["options"]:
                    match = next((o for o in kinds[key]["options"] if o.casefold() == str(v).casefold()), None)
                    if match is None:
                        problems.append(f"{kinds[key]['header'].rstrip(' *')}: choose one of {', '.join(kinds[key]['options'])}")
                        continue
                    v = match
                if v is not None:
                    rec[key] = v
            for c in spec["columns"]:
                if c["required"] and c["key"] not in rec:
                    problems.append(f"{c['header'].rstrip(' *')} is required")
            if name == "People" and not problems and not (rec.get("orcid") or rec.get("google_scholar_id")):
                problems.append("add an ORCID iD (preferred) or a Google Scholar profile link")
            if not problems:
                keys = [("orcid", rec["orcid"])] if name == "People" and rec.get("orcid") else \
                       [("google_scholar_id", rec["google_scholar_id"])] if name == "People" else \
                       [tuple(str(rec[k]).casefold() for k in spec["key"])]
                for key in keys:
                    if key in seen:
                        problems.append(f"duplicate of row {seen[key]}")
                    seen[key] = rn
            if problems:
                errors.append({"sheet": name, "row": rn, "error": "; ".join(problems)})
            else:
                out.append((rn, rec))
        parsed[name] = out
    return parsed, errors


def _diff(existing: dict, rec: dict, keys) -> dict:
    changes = {}
    for k in keys:
        if k not in rec:
            continue
        old = existing.get(k)
        new = rec[k]
        same = (old == new) or (old is not None and str(old).strip() == str(new).strip())
        if isinstance(old, (int, float)) and isinstance(new, (int, float)):
            same = float(old) == float(new)
        if not same:
            changes[k] = {"before": old, "after": new}
    return changes


def _plan(con, parsed) -> tuple[list[dict], list[dict]]:
    """Compare parsed rows to the database. Pure read: nothing is written."""
    current = _current(con)
    changes, errors = [], []

    def find(name, rec):
        spec = SHEETS[name]
        if name == "People":
            by_orcid = next((x for x in current[name] if rec.get("orcid") and x.get("orcid") == rec["orcid"]), None)
            return by_orcid or next((x for x in current[name] if rec.get("google_scholar_id") and x.get("google_scholar_id") == rec["google_scholar_id"]), None)
        tag = str(rec.get("asset_tag") or "")
        if name in ("Instruments", "Columns") and re.fullmatch(r"#\d+", tag):
            return next((x for x in current[name] if x["id"] == int(tag[1:])), None)
        key = tuple(str(rec[k]).casefold() for k in spec["key"])
        for existing in current[name]:
            if tuple(str(existing.get(k) or "").casefold() for k in spec["key"]) == key:
                return existing
        return None

    model_keys = {(str(m["manufacturer"]).casefold(), str(m["model_name"]).casefold()) for m in current["Equipment models"]}
    model_keys |= {(str(r["manufacturer"]).casefold(), str(r["model_name"]).casefold()) for _, r in parsed.get("Equipment models", [])}
    model_keys |= {(str(r["manufacturer"]).casefold(), str(r["model_name"]).casefold()) for _, r in parsed.get("Instruments", [])}
    column_keys = {(str(m["manufacturer"]).casefold(), str(m["name"]).casefold()) for m in current["Column models"]}
    column_keys |= {(str(r["manufacturer"]).casefold(), str(r["name"]).casefold()) for _, r in parsed.get("Column models", [])}
    centrifuges = {str(m["model_name"]).casefold() for m in current["Equipment models"] if str(m["category"]).casefold() == "centrifuge"}
    centrifuges |= {str(r["model_name"]).casefold() for name in ("Equipment models", "Instruments") for _, r in parsed.get(name, [])
                    if str(r.get("category", "")).casefold() == "centrifuge"}

    for name in ORDER:
        spec = SHEETS[name]
        keys = [c["key"] for c in spec["columns"] if c["kind"] != "readonly"]
        for rn, rec in parsed.get(name, []):
            if name == "People":
                existing = find(name, rec)
                merged = dict(existing or {})
                merged.update({k: v for k, v in rec.items()})
                merged["active"] = (merged.get("status") or "Active") == "Active"
                try:
                    db._person_values(merged)
                except ValueError as e:
                    errors.append({"sheet": name, "row": rn, "error": str(e)})
                    continue
                for other in current[name]:
                    if other is existing:
                        continue
                    for k, label in (("orcid", "ORCID iD"), ("google_scholar_id", "Google Scholar profile")):
                        if rec.get(k) and other.get(k) == rec[k]:
                            errors.append({"sheet": name, "row": rn, "error": f"{label} already belongs to {other['display_name']}"})
                label = rec.get("display_name") or rec.get("orcid") or rec.get("google_scholar_id")
                if existing is None:
                    changes.append({"sheet": name, "row": rn, "action": "new", "key": label, "record": rec})
                else:
                    diff = _diff(existing, rec, keys)
                    if diff:
                        changes.append({"sheet": name, "row": rn, "action": "update", "key": label, "changes": diff, "record": rec, "id": existing["id"]})
                continue
            if name == "Columns" and (str(rec["manufacturer"]).casefold(), str(rec["model_name"]).casefold()) not in column_keys:
                errors.append({"sheet": name, "row": rn, "error": f"Column model '{rec['model_name']}' from {rec['manufacturer']} is not on the Column models tab or in PurifyLog"})
                continue
            if name == "Rotors" and rec.get("compatible_centrifuges"):
                unknown = [x.strip() for x in str(rec["compatible_centrifuges"]).split(";") if x.strip() and x.strip().casefold() not in centrifuges]
                if unknown:
                    errors.append({"sheet": name, "row": rn, "error": "Unknown centrifuge model(s): " + ", ".join(unknown)})
                    continue
            existing = find(name, rec)
            label = " · ".join(str(rec[k]) for k in spec["key"])
            if existing is None and re.fullmatch(r"#\d+", str(rec.get("asset_tag") or "")):
                errors.append({"sheet": name, "row": rn, "error": f"No {name[:-1].lower()} with PurifyLog id {rec['asset_tag']}; give it a real asset tag"})
                continue
            if existing is not None and re.fullmatch(r"#\d+", str(rec.get("asset_tag") or "")):
                rec = {k: v for k, v in rec.items() if k != "asset_tag"}
            if existing is None:
                changes.append({"sheet": name, "row": rn, "action": "new", "key": label, "record": rec})
            else:
                diff = _diff(existing, rec, keys)
                if diff:
                    changes.append({"sheet": name, "row": rn, "action": "update", "key": label, "changes": diff, "record": rec, "id": existing["id"]})
    return changes, errors


def preview(raw: bytes) -> dict[str, Any]:
    sheets = xlsx_io.read_sheets(raw, ORDER, allow_formulas=True)
    if not any(name in sheets for name in ORDER):
        raise ValueError("No inventory tabs found. Export the lab inventory workbook from PurifyLog and edit that file.")
    parsed, errors = _parse(sheets)
    with db.connect() as con:
        changes, plan_errors = _plan(con, parsed)
    errors += plan_errors
    counts = {}
    for c in changes:
        counts.setdefault(c["sheet"], {"new": 0, "update": 0})[c["action"]] += 1
    return {"changes": changes, "errors": errors, "counts": counts, "can_apply": not errors,
            "file_sha256": hashlib.sha256(raw).hexdigest(), "sheets_read": [n for n in ORDER if n in sheets]}


def apply(raw: bytes, preview_sha256: str | None) -> dict[str, Any]:
    if hashlib.sha256(raw).hexdigest() != preview_sha256:
        raise ValueError("Preview this exact workbook before applying it")
    sheets = xlsx_io.read_sheets(raw, ORDER, allow_formulas=True)
    parsed, errors = _parse(sheets)
    if errors:
        raise ValueError("Import rejected: " + "; ".join(f"{e['sheet']} row {e['row']}: {e['error']}" for e in errors[:8]))
    with db.atomic() as con:
        changes, errors = _plan(con, parsed)
        if errors:
            raise ValueError("Import rejected: " + "; ".join(f"{e['sheet']} row {e['row']}: {e['error']}" for e in errors[:8]))
        # Apply in dependency order: manufacturers, models, then physical items.
        order = ["People", "Manufacturers", "Equipment models", "Instruments", "Rotors", "Column models", "Columns", "Host strains", "Chemicals", "Media", "Antibiotics", "Lists"]
        for name in order:
            for ch in [c for c in changes if c["sheet"] == name]:
                _write(con, name, ch)
    counts = {}
    for c in changes:
        counts.setdefault(c["sheet"], {"new": 0, "update": 0})[c["action"]] += 1
    return {"applied": len(changes), "counts": counts}


def _manufacturer(con, name):
    con.execute("INSERT OR IGNORE INTO manufacturers(name) VALUES(?)", (name,))
    row = con.execute("SELECT id FROM manufacturers WHERE lower(name)=lower(?)", (name,)).fetchone()
    return int(row[0])


def _category(con, name):
    row = con.execute("SELECT id FROM equipment_categories WHERE lower(name)=lower(?)", (name,)).fetchone()
    if row:
        return int(row[0])
    return int(con.execute("INSERT INTO equipment_categories(name) VALUES(?)", (name,)).lastrowid)


def _technique(con, name):
    if not name:
        return None
    row = con.execute("SELECT id FROM separation_techniques WHERE lower(name)=lower(?)", (name,)).fetchone()
    if row:
        return int(row[0])
    return int(con.execute("INSERT INTO separation_techniques(name) VALUES(?)", (name,)).lastrowid)


def _equipment_model(con, manufacturer, category, model):
    mid = _manufacturer(con, manufacturer)
    row = con.execute("""SELECT em.id FROM equipment_models em WHERE em.manufacturer_id=? AND lower(em.model_name)=lower(?)""",
                      (mid, model)).fetchone()
    if row:
        return int(row[0])
    cid = _category(con, category or "Other")
    return int(con.execute("INSERT INTO equipment_models(manufacturer_id,category_id,model_name,specifications_json) VALUES(?,?,?,'{}')",
                           (mid, cid, model)).lastrowid)


def _location(con, rec, existing_id):
    if not any(rec.get(k) for k in LOC_KEYS):
        return existing_id
    current = db.location_path(con, existing_id) if existing_id else {}
    merged = {k: rec.get(k) or current.get(k) for k in LOC_KEYS}
    return db.ensure_location_path(con, merged)


def _set(con, table, rid, values):
    values = {k: v for k, v in values.items()}
    if not values:
        return
    con.execute(f'UPDATE "{table}" SET ' + ",".join(f'"{k}"=?' for k in values) + " WHERE id=?", (*values.values(), rid))


def _write(con, name, ch):
    r = ch["record"]
    new = ch["action"] == "new"
    pick = lambda *keys: {k: r[k] for k in keys if k in r}
    if name == "Manufacturers":
        if new:
            con.execute("INSERT INTO manufacturers(name,legacy_name,website,notes) VALUES(?,?,?,?)", (r["name"], r.get("legacy_name"), r.get("website"), r.get("notes")))
        else:
            _set(con, "manufacturers", ch["id"], pick("legacy_name", "website", "notes"))
    elif name == "Equipment models":
        mid, cid = _manufacturer(con, r["manufacturer"]), _category(con, r["category"])
        if new:
            con.execute("INSERT INTO equipment_models(manufacturer_id,category_id,model_name,legacy_brand,product_code,notes,specifications_json) VALUES(?,?,?,?,?,?,'{}')",
                        (mid, cid, r["model_name"], r.get("legacy_brand"), r.get("product_code"), r.get("notes")))
        else:
            _set(con, "equipment_models", ch["id"], pick("legacy_brand", "product_code", "notes"))
    elif name == "Column models":
        mid = _manufacturer(con, r["manufacturer"])
        values = pick("legacy_brand", "product_code", "column_volume_ml", "recommended_flow_ml_min", "max_flow_ml_min",
                      "pressure_reference_mpa", "pressure_reference_type", "media_name", "particle_size_um", "bed_dimensions",
                      "molecular_weight_range", "ph_range", "notes")
        if "technique" in r:
            values["technique_id"] = _technique(con, r["technique"])
        if new:
            values.update({"manufacturer_id": mid, "name": r["name"]})
            con.execute("INSERT INTO column_models(" + ",".join(values) + ") VALUES(" + ",".join("?" * len(values)) + ")", tuple(values.values()))
        else:
            _set(con, "column_models", ch["id"], values)
    elif name == "Rotors":
        mid = _manufacturer(con, r["manufacturer"])
        values = pick("rotor_type", "max_rpm", "max_rcf_xg", "capacity", "notes")
        if new:
            rid = int(con.execute("INSERT INTO rotor_models(manufacturer_id,name,rotor_type,max_rpm,max_rcf_xg,capacity,notes) VALUES(?,?,?,?,?,?,?)",
                                  (mid, r["name"], r.get("rotor_type"), r.get("max_rpm"), r.get("max_rcf_xg"), r.get("capacity"), r.get("notes"))).lastrowid)
        else:
            rid = ch["id"]
            _set(con, "rotor_models", rid, values)
        if r.get("compatible_centrifuges"):
            con.execute("DELETE FROM equipment_rotor_compatibility WHERE rotor_model_id=?", (rid,))
            for model in [x.strip() for x in str(r["compatible_centrifuges"]).split(";") if x.strip()]:
                for (eid,) in con.execute("""SELECT em.id FROM equipment_models em JOIN equipment_categories c ON c.id=em.category_id
                                             WHERE lower(c.name)='centrifuge' AND lower(em.model_name)=lower(?)""", (model,)).fetchall():
                    con.execute("INSERT OR IGNORE INTO equipment_rotor_compatibility(equipment_model_id,rotor_model_id) VALUES(?,?)", (eid, rid))
    elif name == "Instruments":
        model_id = _equipment_model(con, r["manufacturer"], r["category"], r["model_name"])
        values = pick("display_name", "serial_number", "status", "last_service_date", "next_service_due", "notes")
        if new:
            loc = _location(con, r, None)
            con.execute("""INSERT INTO equipment_instances(equipment_model_id,asset_tag,display_name,serial_number,storage_location_id,status,notes,last_service_date,next_service_due,uid)
                           VALUES(?,?,?,?,?,?,?,?,?,?)""",
                        (model_id, r["asset_tag"], r.get("display_name"), r.get("serial_number"), loc, r.get("status") or "Active", r.get("notes"),
                         r.get("last_service_date"), r.get("next_service_due"), db.new_uid()))
        else:
            old = con.execute("SELECT storage_location_id FROM equipment_instances WHERE id=?", (ch["id"],)).fetchone()
            values["equipment_model_id"] = model_id
            values["storage_location_id"] = _location(con, r, old[0] if old else None)
            _set(con, "equipment_instances", ch["id"], values)
    elif name == "Columns":
        model = con.execute("""SELECT cm.id FROM column_models cm JOIN manufacturers m ON m.id=cm.manufacturer_id
                               WHERE lower(m.name)=lower(?) AND lower(cm.name)=lower(?)""", (r["manufacturer"], r["model_name"])).fetchone()
        values = pick("serial_number", "first_used_date", "run_count", "last_cleaned_date", "status", "notes")
        if new:
            loc = _location(con, r, None)
            con.execute("""INSERT INTO column_instances(column_model_id,asset_tag,serial_number,first_used_date,run_count,storage_location_id,status,notes,last_cleaned_date,uid)
                           VALUES(?,?,?,?,?,?,?,?,?,?)""",
                        (int(model[0]), r["asset_tag"], r.get("serial_number"), r.get("first_used_date"), int(r.get("run_count") or 0), loc,
                         r.get("status") or "Active", r.get("notes"), r.get("last_cleaned_date"), db.new_uid()))
        else:
            old = con.execute("SELECT storage_location_id FROM column_instances WHERE id=?", (ch["id"],)).fetchone()
            values["column_model_id"] = int(model[0])
            values["storage_location_id"] = _location(con, r, old[0] if old else None)
            _set(con, "column_instances", ch["id"], values)
    elif name in ("Host strains", "Media", "Antibiotics"):
        table = {"Host strains": "host_strains", "Media": "media", "Antibiotics": "antibiotics"}[name]
        extra = ["organism", "genotype", "ncbi_taxonomy_id", "cellosaurus_id", "notes"] if table == "host_strains" else ["notes"]
        if new:
            vals = {"name": r["name"], **pick(*extra)}
            con.execute(f"INSERT INTO {table}(" + ",".join(vals) + ") VALUES(" + ",".join("?" * len(vals)) + ")", tuple(vals.values()))
            # Keep the typing suggestions in step with the relational list.
            category = {"host_strains": "Hosts", "media": "Media", "antibiotics": "Antibiotics"}[table]
            con.execute("INSERT OR IGNORE INTO lookup_values(category,value,notes,created_at) VALUES(?,?,?,?)", (category, r["name"], "", db.utcnow()))
        else:
            _set(con, table, ch["id"], pick(*extra))
    elif name == "Chemicals":
        values = {k: r[k] for k in ("synonyms", "chebi_id", "pubchem_cid", "notes") if k in r}
        if new:
            values["name"] = r["name"]
            con.execute(f"INSERT INTO chemicals({','.join(values)}) VALUES({','.join('?' * len(values))})", tuple(values.values()))
        else:
            _set(con, "chemicals", ch["id"], values)
    elif name == "People":
        values = {k: r[k] for k in ("display_name", "orcid", "google_scholar_id", "email", "affiliation", "ror_id", "role", "notes") if k in r}
        if "status" in r:
            values["active"] = 1 if r["status"] == "Active" else 0
        if "share_in_exports" in r:
            values["share_in_exports"] = 1 if r["share_in_exports"] == "yes" else 0
        now = db.utcnow()
        if new:
            values.update({"uid": db.new_uid(), "created_at": now, "updated_at": now, "orcid_status": "format_checked" if values.get("orcid") else None})
            con.execute(f"INSERT INTO people({','.join(values)}) VALUES({','.join('?' * len(values))})", tuple(values.values()))
        else:
            old = con.execute("SELECT orcid FROM people WHERE id=?", (ch["id"],)).fetchone()
            if "orcid" in values and old and values["orcid"] != old[0]:
                values.update({"orcid_status": "format_checked", "orcid_public_name": None, "orcid_checked_at": None})
            values["updated_at"] = now
            _set(con, "people", ch["id"], values)
    elif name == "Lists":
        if new:
            con.execute("INSERT INTO lookup_values(category,value,notes,created_at) VALUES(?,?,?,?)", (r["category"], r["value"], r.get("notes"), db.utcnow()))
        else:
            _set(con, "lookup_values", ch["id"], pick("notes"))
