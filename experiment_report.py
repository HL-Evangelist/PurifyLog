"""Experiment reports: a frozen, versioned account of one purification, written from its records.

When a purification is finished, "Conclude & write report" writes the report from what is recorded:
the construct, the expression, every step in order (with chromatograms and instrument files), the
pools and tubes, the yield, quality and EXPERT details. Nothing is typed again.

The report is then frozen. Its text (body_html) and the data it was written from (data_json) are
stored with SHA-256 fingerprints, and the record's own fingerprint covers both, the author, the time,
the reason and the fingerprint of the previous version. The database refuses to change or delete a
frozen version (triggers in db.SCHEMA). Changing the records later does not change a report: the
purification page shows that the records have moved on, and a new version can be written, with the
reason. Old versions stay.

On a shared server (Lab Manager, Organisation) the author is the signed-in account and a second person
can review the report (countersignature). On a single computer the author is the person chosen at the
top right: attribution, not authentication.

What this does and does not guarantee: a report is tamper-evident, not tamper-proof. A change made
to a frozen report outside PurifyLog shows as "altered" (the fingerprints no longer match). Someone
who can edit the database file and knows this format could rewrite a report and recompute every
fingerprint; the independent check is a copy kept elsewhere (the PDF filed in an ELN, an e-mail),
whose fingerprint must match the one PurifyLog shows. PurifyLog is not a validated electronic
records system (e.g. 21 CFR Part 11); whether a report counts as a notebook record is for the
institution to decide.

Standard library only.
"""
from __future__ import annotations

import hashlib
import html
import json
import math
import re
from typing import Any

import db

# 1: v0.5.4. 2: v0.6.1, adds the plan (protocol, version and fingerprint followed; changes from the plan; what is missing).
REPORT_FORMAT = 2
BOOKKEEPING = {"id", "uid", "_uid", "created_at", "updated_at", "created_by", "created_logged_at", "last_edited_by",
               "last_edited_at"}
# Kept in the report but not counted as a change of the experiment: tubes are moved and pools
# used up after the work is finished; a database restored or imported elsewhere gets a new ID.
NOT_A_CHANGE = {"location", "status", "database_uid"}

# Labels for the details of each step (the form labels depend on the step type; these are neutral).
STEP_LABELS = {
    "method": "Method", "conditions": "Conditions", "output": "Output", "temperature_c": "Temperature (°C)",
    "starting_volume_ml": "Starting / suspension volume (mL)", "lysis_method": "Lysis method", "buffer_a": "Buffer A",
    "buffer_b": "Buffer B", "additives": "Additives", "pressure_bar": "Pressure (bar)", "pressure_psi": "Pressure (psi)",
    "cycles": "Cycles / passes", "pulse_on_s": "Pulse on (s)", "pulse_off_s": "Pulse off (s)",
    "sonication_amplitude_percent": "Amplitude (%)", "lysis_enzyme": "Enzyme", "lysis_enzyme_amount": "Enzyme amount",
    "lysis_reagent": "Lysis reagent", "lysis_reagent_concentration": "Reagent concentration",
    "freeze_temperature_c": "Freeze temperature (°C)", "thaw_temperature_c": "Thaw temperature (°C)",
    "agitation": "Agitation", "centrifugation_purpose": "Purpose", "centrifuge_name": "Centrifuge", "rotor": "Rotor",
    "rcf_xg": "RCF (× g)", "rpm": "Speed (rpm)", "duration_min": "Duration (min)", "collection": "Kept",
    "concentrator_device": "Concentrator", "final_volume_ml": "Final volume (mL)", "mwco_kda": "MWCO (kDa)",
    "filtration_mode": "Filtration mode", "filter_type": "Filter", "pore_size_um": "Pore size (µm)",
    "exchange_method": "Exchange method", "source_buffer": "From buffer", "destination_buffer": "Into buffer",
    "device": "Device", "exchange_cycles": "Exchanges", "analytics_method": "Analysis", "sample_fraction": "Sample",
    "instrument": "Instrument", "wavelength_nm": "Wavelength (nm)", "a280_absorbance": "A280",
    "dilution_factor": "Dilution factor", "pathlength_mm": "Path length (mm)", "gel_percent": "Gel (%)",
    "sample_load": "Load", "stain": "Stain", "result": "Result", "dls_radius_nm": "DLS radius (nm)", "pdi": "PDI",
    "injection_volume_ml": "Injection volume (mL)", "aliquot_volume_ml": "Aliquot volume (mL)",
    "storage_temperature_c": "Storage temperature (°C)", "freeze_method": "Freezing", "storage_location": "Stored in",
    "fplc_system": "System", "fplc_technique": "Technique", "method_name": "Method name",
    "method_detail_level": "Method detail", "column_name": "Column", "column_instance_label": "Column (asset)",
    "custom_column_name": "Column", "column_volume_ml": "Column volume (mL)", "flow_rate_ml_min": "Flow rate (mL/min)",
    "max_flow_rate_ml_min": "Maximum flow (mL/min)", "pressure_limit_mpa": "Pressure limit (MPa)",
    "method_base_unit": "Method unit", "uv1_nm": "UV (nm)", "fplc_mode": "Mode", "resin": "Resin", "ph": "pH",
    "elution_mode": "Elution", "gradient": "Gradient / program", "fraction_type": "Fractions",
    "fractions": "Fractions pooled", "execution_notes": "Run notes",
}
CONSTRUCT_FIELDS = [
    ("internal_id", "Construct"), ("target_name", "Target"), ("description", "Description"),
    ("domain_boundaries", "Boundaries"), ("source_organism", "Source organism"), ("plasmid_name", "Plasmid"),
    ("vector_backbone", "Vector"), ("cloning_sites", "Cloning sites"), ("antibiotic_resistance", "Resistance"),
    ("tag_fusion", "Tags / fusion"), ("cleavage_protease", "Cleavage protease"), ("cleavage_site", "Cleavage site"),
    ("processing_notes", "Processing"), ("sequence_length", "Length (aa)"), ("molecular_weight_kda", "MW (kDa)"),
    ("extinction_coefficient", "ε280 (M⁻¹ cm⁻¹)"), ("theoretical_pi", "pI"), ("addgene_id", "Addgene"),
    ("client", "Client"), ("project", "Project"), ("notes", "Notes"),
]
EXPRESSION_FIELDS = [
    ("expression_id", "Expression batch"), ("source_type", "Started from"), ("source_plate_code", "Plate"),
    ("host", "Host"), ("medium", "Medium"), ("culture_volume_l", "Culture volume (L)"), ("antibiotic", "Antibiotic"),
    ("induction", "Induction"), ("temperature_c", "Temperature (°C)"), ("harvest_date", "Harvested"),
    ("pellet_tube_count", "Pellet tubes"), ("pellet_mass_total_g", "Pellet mass, total (g)"), ("notes", "Notes"),
]


# ---------------------------------------------------------------- small helpers
def num(v) -> str:
    """A number as a person would write it: 2, 0.5, 32.74, 40000."""
    if v is None or v == "":
        return ""
    if isinstance(v, bool):
        return "yes" if v else "no"
    try:
        x = float(v)
    except (TypeError, ValueError):
        return str(v)
    if not math.isfinite(x):
        return str(v)
    if x == int(x) and abs(x) < 1e15:
        return str(int(x))
    return f"{x:.4g}" if abs(x) < 1000 else f"{x:.0f}"


def text(v) -> str:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return num(v)
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, (list, tuple)):
        return "; ".join(text(x) for x in v if x not in (None, ""))
    if isinstance(v, dict):
        return "; ".join(f"{k}: {text(x)}" for k, x in v.items() if x not in (None, ""))
    return "" if v is None else str(v)


def e(v) -> str:
    return html.escape(text(v), quote=True)


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def location_text(loc: dict | None) -> str:
    loc = loc or {}
    parts = [loc.get(k) for k in ("site", "storage_unit", "compartment", "shelf_rack", "box")]
    out = " / ".join(str(p) for p in parts if p not in (None, ""))
    if loc.get("position"):
        out = f"{out}, position {loc['position']}" if out else f"position {loc['position']}"
    return out


def _clean(d: dict | None, skip=()) -> dict:
    return {k: v for k, v in (d or {}).items()
            if k not in BOOKKEEPING and k not in skip and v not in (None, "", [], {})}


def _find(rows, rid):
    return next((r for r in rows or [] if r.get("id") == rid), None)


# ---------------------------------------------------------------- what the report is written from
def _reporting(state):
    try:
        import reporting
        return reporting.reporting_payload(state)
    except Exception:  # pragma: no cover - a report is still written without the EXPERT details
        return None


def expert_labels(report) -> dict[str, dict[str, str]]:
    """EXPERT field labels per record kind (from reporting.py), for the report's tables."""
    out: dict[str, dict[str, str]] = {"_values": {"scale_up": "scale-up", "small_scale_screen": "small-scale screen",
                                                  "no_expression": "no expression", "low_yield": "low yield",
                                                  "not_assessed": "not assessed", "bacterial": "E. coli",
                                                  "insect": "Insect cells", "mammalian": "Mammalian cells",
                                                  "cell_free": "Cell-free"}}
    if not report:
        return out
    out["_values"].update(report.get("system_labels") or {})
    def label(f):
        unit = f.get("unit")
        return f"{f['label']} ({unit})" if unit and f"({unit})" not in f["label"] else f["label"]
    common = {f["key"]: label(f) for f in report.get("common_fields") or []}
    for entity, fields in (report.get("entity_fields") or {}).items():
        out[entity] = {**common, **{f["key"]: label(f) for f in fields}}
    return out


def _expert_fields(report, entity, record_id) -> dict:
    for r in (report or {}).get("records") or []:
        if r.get("entity_type") == entity and r.get("record_id") == record_id:
            return _clean(r.get("fields"))
    return {}


def _imported_files(ids) -> dict[int, dict]:
    ids = sorted({int(i) for i in ids if i})
    if not ids:
        return {}
    with db.connect() as con:
        rows = con.execute(f"SELECT id, sha256, original_filename, file_kind FROM imported_files WHERE id IN ({','.join('?' * len(ids))})",
                           ids).fetchall()
    return {r["id"]: {"filename": r["original_filename"], "sha256": r["sha256"], "kind": r["file_kind"]} for r in rows}


CHROM_KEYS = ("format", "vendor_hint", "x_unit", "x_start", "x_end", "trace", "secondary_trace", "peaks", "main_peak",
              "main_elution_peak", "main_uv", "fractions")
RUN_KEYS = ("filename", "result_name", "segment_role", "execution_status", "result_state", "system_name", "column_name",
            "technique", "start_time", "end_time", "pause_count", "notes")


def snapshot(purification_id: int, state: dict | None = None, report: dict | None = None) -> dict:
    """Everything the report says, as data. Deterministic: the same records give the same snapshot."""
    state = state or db.state_payload()
    report = report if report is not None else _reporting(state)
    p = _find(state["purifications"], purification_id)
    if not p:
        raise ValueError("Purification not found")
    ex = _find(state["expressions"], p["expression_batch_id"]) or {}
    c = _find(state["constructs"], ex.get("construct_id")) or {}
    ops = sorted((o for o in state["operations"] if o["purification_id"] == p["id"]), key=lambda o: o["operation_no"])
    pools = sorted((po for po in state["pools"] if po["purification_id"] == p["id"]), key=lambda po: po["id"])
    samples = {s["id"]: s for s in state.get("physical_samples") or []}
    pool_code = {po["id"]: po["pool_id"] for po in state["pools"]}

    file_ids = []
    steps = []
    for o in ops:
        runs = []
        for s in o.get("fplc_run_segments") or []:
            run = {k: s[k] for k in RUN_KEYS if s.get(k) not in (None, "")}
            run["file_ids"] = [i for i in (s.get("imported_file_id"), s.get("chromatogram_file_id")) if i]
            file_ids += run["file_ids"]
            if s.get("events"):
                run["event_count"] = len(s["events"])
            ch = s.get("chromatogram")
            if isinstance(ch, dict):
                run["chromatogram"] = {k: ch[k] for k in CHROM_KEYS if ch.get(k) not in (None, "", [])}
            runs.append(run)
        method = o.get("fplc_method") or {}
        if method.get("imported_file_id"):
            file_ids.append(method["imported_file_id"])
        step = {
            "no": o["operation_no"], "uid": o.get("uid"), "type": o["operation_type"],
            "name": o.get("custom_operation_name") or "",
            "details": _clean(o, skip={"purification_id", "purification_code", "operation_no", "operation_type",
                                       "custom_operation_name", "notes", "fplc_run_segments", "fplc_method",
                                       "column_instance_id"}),
            "notes": o.get("notes") or "",
            "expert": _expert_fields(report, "operations", o["id"]),
        }
        phases = [_clean(ph) for ph in method.get("phases") or []]
        if phases or method.get("method_name"):
            step["method"] = {"name": method.get("method_name") or "", "entry": method.get("entry_mode") or "",
                              "phases": phases}
        if runs:
            step["runs"] = runs
        steps.append(step)

    pool_rows = []
    for po in pools:
        tubes = []
        for a in po.get("aliquots") or []:
            s = samples.get(a.get("physical_sample_id")) or {}
            tubes.append(_clean({"code": a.get("sample_code"), "label": a.get("label"), "volume_ml": a.get("volume_ml"),
                                 "concentration_mg_ml": a.get("concentration_mg_ml"),
                                 "location": location_text(s.get("location") or (po.get("location") if len(po.get("aliquots") or []) == 1 else None))}))
        pool_rows.append({**_clean({
            "code": po["pool_id"], "uid": po.get("uid"), "label": po.get("label"),
            "parent": pool_code.get(po.get("parent_pool_id")), "volume_ml": po.get("volume_ml"),
            "concentration_mg_ml": po.get("concentration_mg_ml"), "mass_mg": po.get("yield_mg"),
            "buffer": po.get("buffer"), "status": po.get("status"), "destination": po.get("destination"),
            "notes": po.get("notes"), "tubes": tubes, "expert": _expert_fields(report, "pools", po["id"]),
        }), "code": po["pool_id"]})

    y = next((r for r in (report or {}).get("yields") or [] if r.get("purification_id") == p["id"]), {}) or {}
    files = _imported_files(file_ids)
    settings = state.get("settings") or {}
    expression = _clean({k: ex.get(k) for k, _ in EXPRESSION_FIELDS})
    for key in ("antibiotics", "starter_cultures", "pellet_masses_g"):
        if ex.get(key):
            expression[key] = ex[key]
    out = {
        "format": REPORT_FORMAT,
        "lab": _clean({"lab_name": settings.get("lab_name"), "institution": settings.get("institution"),
                       "database_uid": settings.get("database_uid")}),
        "purification": {**_clean({
            "code": p["purification_id"], "uid": p.get("uid"), "date": p.get("purification_date"),
            "starting_material": p.get("starting_material"), "workflow_summary": p.get("workflow_summary"),
            "source_pool": p.get("source_pool_code"), "notes": p.get("notes"),
            "expert": _expert_fields(report, "purifications", p["id"]),
        }), "code": p["purification_id"], "uid": p.get("uid")},
        "construct": _clean({**{k: c.get(k) for k, _ in CONSTRUCT_FIELDS},
            "uid": c.get("uid"), "sequence": c.get("sequence"), "expert": _expert_fields(report, "constructs", c.get("id"))}),
        "expression": {**expression, "uid": ex.get("uid"),
                       "expert": _expert_fields(report, "expressions", ex.get("id"))},
        "steps": steps,
        "pools": pool_rows,
        "yield": _clean({"mass_mg": y.get("mass_mg"), "mg_per_l": y.get("mg_per_l"), "issue": y.get("issue")}),
        "files": [{**files[i], "id": i} for i in sorted(files)],
    }
    import protocols
    plan = protocols.report_data(p["id"], state, report)
    if plan:
        out["plan"] = plan
    return out


def as_format(snap: dict, fmt) -> dict:
    """A current snapshot reduced to what a report of an older format contained, so an old report is only shown as
    out of date when something it describes changed (format 1 had no plan)."""
    if fmt is None or fmt >= REPORT_FORMAT:
        return snap
    out = {k: v for k, v in snap.items() if k != "plan"}
    out["format"] = fmt
    return out


def comparable(snap: dict) -> dict:
    """The snapshot without what changes after the work is done (tube locations, pool status)."""
    def strip(v):
        if isinstance(v, dict):
            return {k: strip(x) for k, x in v.items() if k not in NOT_A_CHANGE}
        if isinstance(v, list):
            return [strip(x) for x in v]
        return v
    return strip(snap)


# ---------------------------------------------------------------- the written report
def _sentence(parts: list[str]) -> str:
    s = " ".join(p for p in parts if p).strip()
    s = s.replace(" ,", ",").replace(" ;", ";")
    if s and s[-1] not in ".!?":
        s += "."
    return s[:1].upper() + s[1:] if s else ""


def _opt(fmt: str, *values) -> str:
    return fmt.format(*[text(v) for v in values]) if all(v not in (None, "") for v in values) else ""


def step_sentence(step: dict) -> str:
    d, t = step.get("details") or {}, step["type"]
    if t == "Cell lysis":
        return _sentence([
            f"cells were lysed by {text(d.get('lysis_method') or 'an unrecorded method').lower()}",
            "(" + "; ".join(b for b in (text(d.get("instrument")), _opt("suspension volume {} mL", d.get("starting_volume_ml"))) if b) + ")"
            if d.get("instrument") or d.get("starting_volume_ml") else "",
            _opt("in [{}]", d.get("buffer_a")),
            _opt(", with {}", d.get("additives")), _opt(", {} cycles", d.get("cycles")),
            _opt(", {}/{} s on/off", d.get("pulse_on_s"), d.get("pulse_off_s")),
            _opt("at {}% amplitude", d.get("sonication_amplitude_percent")),
            _opt("for {} min", d.get("duration_min")), _opt("at {} bar", d.get("pressure_bar")),
            _opt(", with {}", d.get("lysis_enzyme")), _opt("({})", d.get("lysis_enzyme_amount")),
            _opt(", with {}", d.get("lysis_reagent")), _opt("({})", d.get("lysis_reagent_concentration")),
            _opt(", at {} °C", d.get("temperature_c"))])
    if t == "Centrifugation":
        return _sentence([
            text(d.get("centrifugation_purpose") or "centrifugation").lower() + " by centrifugation" if d.get("centrifugation_purpose") else "centrifugation",
            _opt("at {} × g", d.get("rcf_xg")), _opt("({} rpm)", d.get("rpm")), _opt("for {} min", d.get("duration_min")),
            _opt("at {} °C", d.get("temperature_c")),
            _opt("in a {}", d.get("centrifuge_name")), _opt("(rotor {})", d.get("rotor")),
            _opt("; kept: {}", d.get("collection"))])
    if t == "FPLC chromatography":
        col = d.get("column_name") or d.get("custom_column_name")
        tech = text(d.get("fplc_technique") or "chromatography")
        if "chromatography" not in tech.lower() and tech not in ("Desalting",) and not tech.startswith("Other"):
            tech += " chromatography"
        bits = [tech, _opt("({})", d.get("fplc_mode")),
                _opt("on {}", col), _opt("({} mL)", d.get("column_volume_ml")), _opt("({})", d.get("fplc_system")),
                _opt("at {} mL/min", d.get("flow_rate_ml_min")), _opt(", buffer A [{}]", d.get("buffer_a")),
                _opt(", buffer B [{}]", d.get("buffer_b")), _opt("; elution: {}", d.get("elution_mode")),
                _opt("({})", d.get("gradient")), _opt("; fractions pooled: {}", d.get("fractions"))]
        main = next((r["chromatogram"] for r in step.get("runs") or [] if r.get("chromatogram")), None)
        s = _sentence(bits)
        if main:
            s += " " + _sentence([chrom_main_text(main)])
        return s
    if t.startswith("Buffer exchange"):
        return _sentence([f"buffer exchanged by {text(d.get('exchange_method') or 'an unrecorded method').lower()}",
                          _opt("({})", d.get("device")), _opt(", {} kDa MWCO", d.get("mwco_kda")),
                          _opt("from [{}]", d.get("source_buffer")), _opt("into [{}]", d.get("destination_buffer")),
                          _opt("({} exchanges)", d.get("exchange_cycles"))])
    if t == "Filtration":
        return _sentence(["filtered", _opt("through {}", d.get("filter_type")), _opt("({} µm)", d.get("pore_size_um")),
                          _opt(", {}", d.get("filtration_mode"))])
    if t.startswith("QC"):
        return _sentence([text(d.get("analytics_method") or "quality control"), _opt("of {}", d.get("sample_fraction")),
                          _opt("({})", d.get("instrument")), _opt(": {}", d.get("result"))])
    if t == "Storage":
        return _sentence(["stored", _opt("in {} mL aliquots", d.get("aliquot_volume_ml")),
                          _opt(", {}", d.get("freeze_method")), _opt(", at {} °C", d.get("storage_temperature_c")),
                          _opt("({})", d.get("storage_location"))])
    if d.get("concentrator_device") or d.get("final_volume_ml"):
        return _sentence(["concentrated", _opt("with {}", d.get("concentrator_device")), _opt("({} kDa MWCO)", d.get("mwco_kda")),
                          _opt("to {} mL", d.get("final_volume_ml"))])
    name = step.get("name") or t
    return _sentence([name, _opt(": {}", d.get("method")), _opt(", {}", d.get("conditions"))])


def chrom_main_text(ch: dict) -> str:
    u = (ch.get("main_uv") or {}).get("x_unit") or ch.get("x_unit") or ""
    el, m = ch.get("main_elution_peak"), ch.get("main_peak")
    if el:
        return f"main elution peak at {num(el.get('position'))} {u} ({num(el.get('percent_b'))}% B)"
    if m:
        return f"main peak at {num(m.get('position'))} {u} ({num(m.get('height'))} mAU above baseline)"
    return ""


def summary_paragraphs(s: dict, labels: dict) -> list[str]:
    c, x, p = s["construct"], s["expression"], s["purification"]
    out = []
    c_bits = [f"Construct {text(c.get('internal_id'))}", _opt("({})", c.get("target_name")),
              _opt(", residues {}", c.get("domain_boundaries")), _opt(", from {}", c.get("source_organism")),
              _opt(", in {}", c.get("plasmid_name")), _opt("({})", c.get("vector_backbone")),
              _opt(", with {}", c.get("tag_fusion")), _opt("(cleavable by {})", c.get("cleavage_protease"))]
    props = [_opt("{} residues", c.get("sequence_length")), _opt("{} kDa", c.get("molecular_weight_kda")),
             _opt("ε280 {} M⁻¹ cm⁻¹", c.get("extinction_coefficient")), _opt("pI {}", c.get("theoretical_pi"))]
    props = [b for b in props if b]
    out.append(_sentence(c_bits) + (" " + _sentence(["The expressed protein has " + ", ".join(props)]) if props else ""))
    xe = x.get("expert") or {}
    system = xe.get("expression_system")
    culture = ", ".join(b for b in (_opt("{} L", x.get("culture_volume_l")), text(x.get("antibiotic"))) if b)
    x_bits = [f"It was expressed (batch {text(x.get('expression_id'))})", _opt("in {}", x.get("host")),
              _opt("in {} medium", x.get("medium")), f"({culture})" if culture else "",
              _opt("at {} °C", x.get("temperature_c")), _opt("after induction with {}", x.get("induction")),
              _opt("and harvested on {}", x.get("harvest_date"))]
    sent = _sentence(x_bits)
    if x.get("pellet_mass_total_g") not in (None, ""):
        sent += " " + _sentence([f"The pellet weighed {num(x['pellet_mass_total_g'])} g",
                                 _opt("in {} tubes", x.get("pellet_tube_count")) if (x.get("pellet_tube_count") or 0) > 1 else ""])
    if system:
        vals = labels.get("_values", {})
        sent += " " + _sentence([f"EXPERT template: {vals.get(system, system)}", _opt(", {}", vals.get(xe.get("scale"), xe.get("scale")))])
    out.append(sent)
    p_bits = [f"Purification {text(p['code'])}", _opt("on {}", p.get("date")), _opt("started from {}", p.get("starting_material")),
              _opt("(from pool {})", p.get("source_pool"))]
    para = _sentence(p_bits)
    plan = s.get("plan")
    if plan:
        para += " " + plan_sentence(plan)
    if s["steps"]:
        para += f" It had {len(s['steps'])} step{'s' if len(s['steps']) != 1 else ''}, listed below."
    out.append(para)
    finals = [po for po in s["pools"] if (po.get("expert") or {}).get("sample_role") == "final"]
    for po in finals:
        pe = po.get("expert") or {}
        boxes: dict[str, list[str]] = {}
        for t in po.get("tubes") or []:
            where, _, pos = str(t.get("location") or "").partition(", position ")
            if where or pos:
                boxes.setdefault(where or "unrecorded place", []).append(pos)
        locs = [f"{w} ({'position' if len([p for p in ps if p]) == 1 else 'positions'} {', '.join(p for p in ps if p)})" if any(ps) else w
                for w, ps in boxes.items()]
        amount = "; ".join(b for b in (_opt("{} mg", po.get("mass_mg")), _opt("{} mg per litre of culture", s["yield"].get("mg_per_l"))) if b)
        out.append(_sentence([
            f"The final pool {text(po['code'])}", _opt("({})", po.get("label")), _opt("was {} mL", po.get("volume_ml")),
            _opt("at {} mg/mL", po.get("concentration_mg_ml")), f"({amount})" if amount else "",
            _opt(", in [{}]", po.get("buffer")), _opt(", {}% pure", pe.get("purity_percent")), _opt("by {}", pe.get("purity_method")),
            _opt(", stored as {} tubes", len(po.get("tubes") or []) if len(po.get("tubes") or []) > 1 else None),
            _opt("in {}", "; ".join(locs)) if locs else ""]))
    pe = p.get("expert") or {}
    vals = labels.get("_values", {})
    outcome = [_opt("Outcome: {}", vals.get(pe.get("outcome"), pe.get("outcome"))), _opt("purified: {}", pe.get("purified")),
               _opt("protein at the expected size: {}", pe.get("right_size")), _opt("(judged by {})", pe.get("purification_outcome_method"))]
    if any(outcome):
        out.append(_sentence([", ".join(b for b in outcome[:3] if b), outcome[3]]))
    if not finals and s["pools"]:
        out.append("No pool is marked as the final product, so no yield is reported.")
    if plan:
        out.append(plan_changes_paragraph(plan))
    return [o for o in out if o]


def plan_sentence(plan: dict) -> str:
    pr = plan.get("protocol")
    if plan.get("mode") == "protocol" and pr:
        bits = [f"version {pr.get('version')}", pr.get("status") or "", f"fingerprint {pr['sha256'][:12]}" if pr.get("sha256") else ""]
        return f"It followed the protocol “{text(pr.get('name'))}” ({', '.join(b for b in bits if b)})."
    return "It was an exploratory purification: the steps were planned for this purification, without a protocol."


def plan_changes_paragraph(plan: dict) -> str:
    """Changes from the plan and what the plan asked for that is not recorded, in one paragraph."""
    parts = []
    devs = [(st, d) for st in plan.get("steps") or [] for d in st.get("deviations") or []]
    if devs:
        by_step: dict[int, list[str]] = {}
        for st, d in devs:
            by_step.setdefault(st["no"], []).append(f"{d['label']} {num(d['planned'])} → {num(d['recorded']) or 'empty'}")
        bits = []
        for st in plan["steps"]:
            if st["no"] in by_step:
                why = f" (why: {st['deviation_note']})" if st.get("deviation_note") else " (no reason given)"
                bits.append(f"{st['no']} ({st['name']}): {'; '.join(by_step[st['no']])}{why}")
        parts.append("Changes from the plan, by planned step: " + "; ".join(bits) + ".")
    elif plan.get("mode") == "protocol" and any(st.get("operation_no") for st in plan.get("steps") or []):
        parts.append("Every recorded setting matched the plan.")
    not_done = [f"{st['no']} ({st['name']})" for st in plan.get("steps") or [] if not st.get("operation_no")]
    if not_done:
        parts.append(f"Planned step{'s' if len(not_done) > 1 else ''} not recorded: {', '.join(not_done)}.")
    added = [f"{st['no']} ({st['name']})" for st in plan.get("steps") or [] if st.get("added_after_commit")]
    if added:
        parts.append(f"Added to the plan after it was committed: planned step{'s' if len(added) > 1 else ''} {', '.join(added)}.")
    if plan.get("unplanned"):
        parts.append("Recorded but not in the plan: step" + ("s " if len(plan["unplanned"]) > 1 else " ")
                     + ", ".join(str(n) for n in plan["unplanned"]) + ".")
    total, done = plan.get("results_total") or 0, plan.get("results_done") or 0
    if total:
        parts.append(f"{done} of the {total} results the plan asks for are recorded." if done < total
                     else f"All {total} results the plan asks for are recorded.")
    return " ".join(parts)


def _dl(rows: list[tuple[str, Any]]) -> str:
    rows = [(k, v) for k, v in rows if v not in (None, "", [], {})]
    if not rows:
        return ""
    def cell(v):
        t = text(v)
        return f'<td class="seq">{e(t)}</td>' if len(t) > 60 and " " not in t else f"<td>{e(t)}</td>"
    return '<table class="kv">' + "".join(f"<tr><th>{e(k)}</th>{cell(v)}</tr>" for k, v in rows) + "</table>"


def _value(v, values: dict[str, str]):
    """Coded choices as words: 'scale_up' -> 'scale-up', 'full_expressed' -> 'full expressed'."""
    if isinstance(v, str) and v in values:
        return values[v]
    if isinstance(v, str) and re.fullmatch(r"[a-z]+(_[a-z0-9]+)+", v):
        return v.replace("_", " ")
    return v


def _expert_table(fields: dict, labels: dict[str, str], title="EXPERT details", values: dict | None = None) -> str:
    if not fields:
        return ""
    return f'<h4>{e(title)}</h4>' + _dl([(labels.get(k, k.replace("_", " ").capitalize()), _value(v, values or {})) for k, v in fields.items()])


def _nice_ticks(lo, hi, n=5):
    span = hi - lo
    if span <= 0:
        return [lo]
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 5, 10) if m * mag >= raw)
    first = math.ceil(lo / step) * step
    return [round(first + i * step, 10) for i in range(int((hi - first) / step) + 1)]


def chrom_svg(ch: dict) -> str:
    t = [pt for pt in ch.get("trace") or [] if isinstance(pt, (list, tuple)) and len(pt) >= 2]
    if len(t) < 2:
        return ""
    W, H, L, R, T, B = 640, 210, 46, 12, 18, 30
    xs, ys = [float(a[0]) for a in t], [float(a[1]) for a in t]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    sx = lambda x: L + (x - x0) / ((x1 - x0) or 1) * (W - L - R)  # noqa: E731
    sy = lambda y: H - B - (y - y0) / ((y1 - y0) or 1) * (H - T - B)  # noqa: E731
    parts = [f'<svg class="chrom" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img">']
    u = (ch.get("main_uv") or {}).get("x_unit") or ch.get("x_unit") or ""
    name = (ch.get("main_uv") or {}).get("name") or "UV"
    parts.append(f'<title>{e(name)} chromatogram, {e(num(x0))}–{e(num(x1))} {e(u)}. {e(chrom_main_text(ch))}</title>')
    parts.append(f'<line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" class="ax"/><line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" class="ax"/>')
    for tx in _nice_ticks(x0, x1):
        X = sx(tx)
        parts.append(f'<line x1="{X:.1f}" y1="{H-B}" x2="{X:.1f}" y2="{H-B+4}" class="ax"/><text x="{X:.1f}" y="{H-B+15}" class="tk" text-anchor="middle">{e(num(tx))}</text>')
    parts.append(f'<text x="{(L+W-R)/2:.0f}" y="{H-3}" class="tk" text-anchor="middle">{e(u)}</text>')
    parts.append(f'<text x="{L-4}" y="{T+4}" class="tk" text-anchor="end">{e(num(y1))}</text><text x="{L-4}" y="{H-B}" class="tk" text-anchor="end">{e(num(y0))}</text>')
    parts.append(f'<text x="{L-4}" y="{(T+H-B)/2:.0f}" class="tk" text-anchor="end">mAU</text>')
    sec = (ch.get("secondary_trace") or {}).get("points") or []
    if len(sec) > 1:
        sv = [float(a[1]) for a in sec]
        s0, s1 = min(sv), max(sv)
        ssy = lambda y: H - B - (y - s0) / ((s1 - s0) or 1) * (H - T - B)  # noqa: E731
        pts = " ".join(f"{sx(float(a[0])):.1f},{ssy(float(a[1])):.1f}" for a in sec if x0 <= float(a[0]) <= x1)
        parts.append(f'<polyline points="{pts}" class="sec"/>')
    for m in (ch.get("fractions") or {}).get("marks") or []:
        try:
            X = sx(float(m[0]))
        except (TypeError, ValueError, IndexError):
            continue
        if L <= X <= W - R:
            parts.append(f'<line x1="{X:.1f}" y1="{H-B}" x2="{X:.1f}" y2="{H-B-6}" class="fr"/>')
    parts.append('<polyline points="' + " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in zip(xs, ys)) + '" class="uv"/>')
    base = (ch.get("main_uv") or {}).get("baseline") or 0
    for pk in ch.get("peaks") or []:
        try:
            X = sx(float(pk["position"]))
            apex = pk.get("apex")
            Y = sy(float(apex if apex is not None else float(pk.get("height") or 0) + base))
        except (TypeError, ValueError, KeyError):
            continue
        parts.append(f'<line x1="{X:.1f}" y1="{Y:.1f}" x2="{X:.1f}" y2="{H-B}" class="pk"/><text x="{X:.1f}" y="{max(T, Y-4):.1f}" class="pl" text-anchor="middle">{e(num(pk["position"]))}</text>')
    parts.append("</svg>")
    legend = f'{e(name)} (mAU, solid)'
    if len(sec) > 1:
        st = ch.get("secondary_trace") or {}
        legend += f' · {e(st.get("kind") or "second trace")} ({e(st.get("unit") or "")}, dashed)'
    if (ch.get("fractions") or {}).get("marks"):
        legend += " · ticks at the bottom: fraction marks"
    return "".join(parts) + f'<p class="cap">{legend}</p>'


def peak_table(ch: dict) -> str:
    peaks = ch.get("peaks") or []
    if not peaks:
        return ""
    u = (ch.get("main_uv") or {}).get("x_unit") or ch.get("x_unit") or ""
    has_b = any(p.get("percent_b_at_apex") is not None for p in peaks)
    head = f"<tr><th>Apex ({e(u)})</th><th>Height (mAU above baseline)</th><th>Width at half height</th>{'<th>%B at apex</th>' if has_b else ''}</tr>"
    rows = "".join(f"<tr><td>{e(num(p.get('position')))}</td><td>{e(num(p.get('height')))}</td><td>{e(num(p.get('width_half_height')))}</td>"
                   + (f"<td>{e(num(p.get('percent_b_at_apex')))}</td>" if has_b else "") + "</tr>" for p in peaks)
    return f'<table class="grid small">{head}{rows}</table><p class="cap">Peaks found by PurifyLog in the exported curve (approximate; for quantification use the instrument software).</p>'


def plan_table(plan: dict) -> str:
    """The plan, step by step: what it became, what changed and why, what is missing."""
    rows = []
    for st in plan.get("steps") or []:
        done = f"step {e(st['operation_no'])}" if st.get("operation_no") else "not recorded"
        if st.get("added_after_commit"):
            done += " · added after commit"
        changes = "; ".join(f"{d['label']} {num(d['planned'])} → {num(d['recorded']) or 'empty'}" for d in st.get("deviations") or [])
        why = st.get("deviation_note") or ("no reason given" if changes else "")
        other = "; ".join(f"{r['label']}: {r['value']}" for r in st.get("custom_results") or [])
        rows.append(f"<tr><td>{e(st['no'])}. {e(st['name'])}</td><td>{done}</td><td>{e(changes)}{('<br><i>Why: ' + e(why) + '</i>') if changes else ''}</td>"
                    f"<td>{e(other)}</td><td>{e(', '.join(st.get('missing') or []))}</td></tr>")
    head = e(plan_sentence(plan))
    final = (f"<p>Final product, not recorded: {e(', '.join(plan['final_missing']))}.</p>" if plan.get("final_missing") else "")
    unplanned = (f"<p>Recorded but not in the plan: step{'s' if len(plan['unplanned']) > 1 else ''} "
                 f"{e(', '.join(str(n) for n in plan['unplanned']))}.</p>" if plan.get("unplanned") else "")
    return (f'<h4>Plan</h4><p>{head}</p>'
            + ('<table class="grid small"><tr><th>Planned step</th><th>Recorded as</th><th>Changes from the plan</th><th>Other results</th>'
               '<th>Not recorded</th></tr>' + "".join(rows) + "</table>" if rows else "<p>The plan had no steps.</p>") + final + unplanned)


def render_body(s: dict, meta: dict, labels: dict[str, dict[str, str]]) -> str:
    """The frozen text of the report (HTML fragment). Everything in it is escaped."""
    c, x, p = s["construct"], s["expression"], s["purification"]
    files = {f["id"]: f for f in s.get("files") or []}
    h = []
    h.append('<header class="r-head">')
    h.append(f'<div class="kicker">Experiment report · version {e(meta["version"])}</div>')
    h.append(f'<h1>{e(c.get("target_name") or p["code"])} <span class="code">{e(p["code"])}</span></h1>')
    h.append(_dl([("Construct", c.get("internal_id")), ("Expression batch", x.get("expression_id")),
                  ("Purification date", p.get("date")), ("Report frozen", meta["created_at"].replace("T", " ").replace("Z", " UTC")),
                  ("Author", meta["author_name"] + (f" (ORCID {meta['author_orcid']})" if meta.get("author_orcid") else "")),
                  ("Author identified by", "signed-in account on the lab's PurifyLog server" if meta.get("authenticated")
                   else "name chosen on this computer (attribution, not a sign-in)"),
                  ("Lab", " · ".join(v for v in (s["lab"].get("lab_name"), s["lab"].get("institution")) if v)),
                  ("Persistent ID", p.get("uid"))]))
    if meta.get("reason"):
        h.append(f'<p class="reason"><strong>Why this version:</strong> {e(meta["reason"])}</p>')
    h.append("</header>")

    paras = summary_paragraphs(s, labels)
    steps = "".join(f"<li>{e(step_sentence(st))}</li>" for st in s["steps"])
    h.append('<section><h2>1. Summary</h2>' + "".join(f"<p>{e(par)}</p>" for par in paras[:3])
             + (f'<ol class="steps">{steps}</ol>' if steps else "") + "".join(f"<p>{e(par)}</p>" for par in paras[3:]) + "</section>")

    h.append('<section><h2>2. Construct</h2>')
    h.append(_dl([(lab, c.get(k)) for k, lab in CONSTRUCT_FIELDS]))
    if c.get("sequence"):
        seq = str(c["sequence"])
        blocks = " ".join(seq[i:i + 10] for i in range(0, len(seq), 10))
        h.append(f'<h4>Expressed sequence ({len(seq)} aa)</h4><p class="seq">{e(blocks)}</p>')
    h.append(_expert_table(c.get("expert") or {}, labels.get("constructs", {}), values=labels.get("_values")))
    h.append("</section>")

    h.append('<section><h2>3. Expression</h2>')
    h.append(_dl([(lab, x.get(k)) for k, lab in EXPRESSION_FIELDS]))
    if x.get("antibiotics"):
        h.append(_dl([("Antibiotics", "; ".join(f"{a.get('name')} {num(a.get('concentration'))} {a.get('unit') or ''}".strip() for a in x["antibiotics"]))]))
    if x.get("starter_cultures"):
        rows = "".join("<tr>" + "".join(f"<td>{e(sc.get(k))}</td>" for k in ("host", "medium", "volume_ml", "inoculum_used_ml", "temperature_c", "growth_time_h")) + "</tr>"
                       for sc in x["starter_cultures"])
        h.append('<h4>Starter cultures</h4><table class="grid small"><tr><th>Host</th><th>Medium</th><th>Volume (mL)</th><th>Used (mL)</th><th>°C</th><th>Hours</th></tr>' + rows + "</table>")
    if x.get("pellet_masses_g"):
        h.append(_dl([("Pellet masses (g)", ", ".join(num(m) for m in x["pellet_masses_g"]))]))
    h.append(_expert_table(x.get("expert") or {}, labels.get("expressions", {}), values=labels.get("_values")))
    h.append("</section>")

    h.append('<section><h2>4. Purification</h2>')
    h.append(_dl([("Starting material", p.get("starting_material")), ("From pool", p.get("source_pool")),
                  ("Workflow", p.get("workflow_summary")), ("Notes", p.get("notes"))]))
    if s.get("plan"):
        h.append(plan_table(s["plan"]))
    if not s["steps"]:
        h.append("<p>No steps were recorded.</p>")
    for st in s["steps"]:
        title = st["name"] if st["type"].startswith("Other") and st.get("name") else st["type"]
        h.append(f'<div class="step"><h3>Step {e(st["no"])} · {e(title)}</h3><p>{e(step_sentence(st))}</p>')
        h.append(_dl([(STEP_LABELS.get(k, k.replace("_", " ").capitalize()), v) for k, v in (st.get("details") or {}).items()
                      if k != "plan_step_uid"]))
        meth = st.get("method") or {}
        if meth.get("phases"):
            rows = "".join("<tr>" + "".join(f"<td>{e(ph.get(k))}</td>" for k in ("type", "name", "volume", "unit", "percent_b", "flow_rate_ml_min", "notes")) + "</tr>"
                           for ph in meth["phases"])
            h.append(f'<h4>Method phases{(" · " + e(meth["name"])) if meth.get("name") else ""}</h4><table class="grid small"><tr><th>Phase</th><th>Name</th><th>Length</th><th>Unit</th><th>%B</th><th>Flow (mL/min)</th><th>Notes</th></tr>{rows}</table>')
        for run in st.get("runs") or []:
            label = run.get("result_name") or run.get("filename") or "Run"
            h.append(f'<h4>Run: {e(label)}</h4>')
            h.append(_dl([("Role", run.get("segment_role")), ("Status", run.get("execution_status") or run.get("result_state")),
                          ("System (from file)", run.get("system_name")), ("Started", run.get("start_time")), ("Ended", run.get("end_time")),
                          ("Pauses", run.get("pause_count")), ("Logged events", run.get("event_count")), ("Notes", run.get("notes")),
                          ("Files", "; ".join(f"{files[i]['filename']} (SHA-256 {files[i]['sha256'][:12]}…)" for i in run.get("file_ids") or [] if i in files))]))
            if run.get("chromatogram"):
                h.append('<div class="fig">' + chrom_svg(run["chromatogram"]) + "</div>" + peak_table(run["chromatogram"]))
        if st.get("notes"):
            h.append(f'<p class="note"><strong>Notes:</strong> {e(st["notes"])}</p>')
        h.append(_expert_table(st.get("expert") or {}, labels.get("operations", {}), "Buffer and yield (EXPERT)", labels.get("_values")))
        h.append("</div>")
    h.append("</section>")

    h.append('<section><h2>5. Pools and tubes</h2>')
    if s["pools"]:
        rows = "".join(
            f"<tr><td>{e(po['code'])}</td><td>{e(po.get('label'))}</td><td>{e(po.get('parent'))}</td><td>{e((po.get('expert') or {}).get('sample_role'))}</td>"
            f'<td class="n">{e(num(po.get("volume_ml")))}</td><td class="n">{e(num(po.get("concentration_mg_ml")))}</td><td class="n">{e(num(po.get("mass_mg")))}</td>'
            f"<td>{e(po.get('buffer'))}</td><td>{e(po.get('status'))}</td></tr>" for po in s["pools"])
        h.append('<table class="grid"><tr><th>Pool</th><th>Label</th><th>From</th><th>Role</th><th>mL</th><th>mg/mL</th><th>mg</th><th>Buffer</th><th>Status</th></tr>' + rows + "</table>")
        tubes = [(po["code"], t) for po in s["pools"] for t in po.get("tubes") or []]
        if tubes:
            rows = "".join(f"<tr><td>{e(t.get('code'))}</td><td>{e(code)}</td><td class=\"n\">{e(num(t.get('volume_ml')))}</td><td class=\"n\">{e(num(t.get('concentration_mg_ml')))}</td><td>{e(t.get('location'))}</td></tr>"
                           for code, t in tubes)
            h.append('<h4>Tubes (where they were when the report was frozen)</h4><table class="grid small"><tr><th>Tube</th><th>Pool</th><th>mL</th><th>mg/mL</th><th>Location</th></tr>' + rows + "</table>")
    else:
        h.append("<p>No pools were recorded.</p>")
    h.append("</section>")

    h.append('<section><h2>6. Yield, quality and outcome</h2>')
    y = s.get("yield") or {}
    h.append(_dl([("Final product (mg)", num(y.get("mass_mg"))), ("Yield (mg per litre of culture)", num(y.get("mg_per_l"))), ("Note", y.get("issue"))]))
    h.append(_expert_table(p.get("expert") or {}, labels.get("purifications", {}), "Purification outcome (EXPERT)", labels.get("_values")))
    for po in s["pools"]:
        if po.get("expert"):
            h.append(_expert_table(po["expert"], labels.get("pools", {}), f"Pool {po['code']} (EXPERT)", labels.get("_values")))
    if not (y or p.get("expert") or any(po.get("expert") for po in s["pools"])):
        h.append("<p>No yield, quality or outcome was recorded.</p>")
    h.append("</section>")

    h.append('<section><h2>7. Instrument files</h2>')
    if s.get("files"):
        h.append('<table class="grid small"><tr><th>File</th><th>Kind</th><th>SHA-256 (of the original file, kept unchanged)</th></tr>'
                 + "".join(f"<tr><td>{e(f['filename'])}</td><td>{e(f.get('kind'))}</td><td class=\"mono\">{e(f['sha256'])}</td></tr>" for f in s["files"]) + "</table>")
    else:
        h.append("<p>No instrument files were attached.</p>")
    h.append("</section>")
    h.append(f'<p class="gen">Written by PurifyLog {e(meta["app_version"])} from the records of database {e(s["lab"].get("database_uid") or "—")}. '
             "Values are as recorded in PurifyLog; nothing was re-measured or re-calculated for this report except the summary sentences.</p>")
    return "\n".join(part for part in h if part)


REPORT_CSS = """
:root{--ink:#1d2b31;--muted:#5b6b72;--line:#d7e0e3;--accent:#176b63}
*{box-sizing:border-box}
body{margin:0;background:#eef2f3;color:var(--ink);font:14px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.toolbar{position:sticky;top:0;z-index:2;display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:10px 16px;background:#fff;border-bottom:1px solid var(--line)}
.toolbar button,.toolbar a{font:inherit;padding:6px 12px;border:1px solid var(--line);border-radius:8px;background:#fff;color:var(--ink);cursor:pointer;text-decoration:none}
.toolbar .primary{background:var(--accent);border-color:var(--accent);color:#fff}
.status{font-weight:700}.status.ok{color:#1f7a4d}.status.bad{color:#b3261e}
.paper{max-width:860px;margin:18px auto;background:#fff;padding:32px 40px;border:1px solid var(--line);border-radius:10px}
h1{font-size:22px;margin:4px 0 12px}h1 .code{font-size:14px;color:var(--muted);font-weight:600;margin-left:6px}
h2{font-size:16px;margin:26px 0 8px;padding-top:10px;border-top:1px solid var(--line)}
h3{font-size:14.5px;margin:18px 0 4px}h4{font-size:13px;margin:12px 0 4px;color:var(--muted)}
.kicker{text-transform:uppercase;letter-spacing:.06em;font-size:11px;color:var(--accent);font-weight:800}
table{border-collapse:collapse;width:100%;margin:6px 0 10px}
table.kv th{width:34%;text-align:left;font-weight:600;color:var(--muted);vertical-align:top;padding:3px 10px 3px 0}
table.kv td{padding:3px 0;vertical-align:top;overflow-wrap:anywhere}
table.grid th,table.grid td{border:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top;overflow-wrap:break-word}
table.grid th,table.grid td.n{white-space:nowrap}
table.grid th{background:#f4f7f7}table.small{font-size:12.5px}
.seq{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;overflow-wrap:anywhere;letter-spacing:.02em}
.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:11.5px}
.step{margin:4px 0 14px;padding-left:10px;border-left:3px solid #e2ebe9}
.reason,.note{background:#f6f8f8;border-left:3px solid var(--accent);padding:6px 10px}
.fig{margin:6px 0}svg.chrom{width:100%;height:auto;display:block}
svg.chrom .ax{stroke:#8a979c;stroke-width:1}svg.chrom .tk{font-size:10px;fill:#5b6b72}
svg.chrom .uv{fill:none;stroke:#176b63;stroke-width:1.4}svg.chrom .sec{fill:none;stroke:#b26b00;stroke-width:1;stroke-dasharray:4 3}
svg.chrom .fr{stroke:#6b7c84;stroke-width:1}svg.chrom .pk{stroke:#c0392b;stroke-width:1;stroke-dasharray:2 2}
svg.chrom .pl{font-size:10px;fill:#a93226;font-weight:700}
.cap{font-size:11.5px;color:var(--muted);margin:2px 0 8px}
.gen{font-size:12px;color:var(--muted);margin-top:24px}
.sign{margin-top:20px;padding-top:10px;border-top:2px solid var(--ink)}
.sign h2{border-top:0;margin-top:4px;padding-top:0}
.sign table.kv th{width:28%}
.fingerprint{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:11.5px;overflow-wrap:anywhere}
.integrity{font-size:12px;color:var(--muted)}
@media (max-width:640px){.paper{margin:0;border:0;border-radius:0;padding:18px 16px}table.kv th{width:42%}
  table.grid{display:block;overflow-x:auto}}
@page{size:A4;margin:16mm 14mm}
@media print{body{background:#fff}.toolbar{display:none}.paper{margin:0;border:0;padding:0;max-width:none}
  h2{break-after:avoid}.fig,tr,.step>p{break-inside:avoid}h2,h3,h4{break-after:avoid}}
"""


# ---------------------------------------------------------------- freezing, checking, reviewing
RECORD_KEYS = ("uid", "purification_uid", "purification_code", "version", "created_at", "author_uid", "author_name",
               "author_orcid", "authenticated", "reason", "app_version", "report_format", "data_sha256", "body_sha256",
               "previous_sha256")
REVIEW_KEYS = ("record_sha256", "reviewed_by_uid", "reviewed_by_name", "reviewed_by_orcid", "reviewed_at", "review_note")


def record_hash(row) -> str:
    return sha256_text(canonical({k: row[k] for k in RECORD_KEYS}))


def review_hash(row) -> str:
    return sha256_text(canonical({k: row[k] for k in REVIEW_KEYS}))


def _person(uid: str | None) -> dict | None:
    if not uid:
        return None
    with db.connect() as con:
        r = con.execute("SELECT uid, display_name, orcid FROM people WHERE uid=?", (uid,)).fetchone()
    return dict(r) if r else None


def _rows(con, purification_uid: str) -> list:
    return con.execute("SELECT * FROM experiment_reports WHERE purification_uid=? ORDER BY version", (purification_uid,)).fetchall()


def verify(rows) -> dict[int, dict]:
    """Integrity of each version: its own fingerprints, and the chain to the version before."""
    out = {}
    previous = None
    for i, r in enumerate(rows):
        problems = []
        if sha256_text(r["body_html"]) != r["body_sha256"]:
            problems.append("the report text differs from when it was frozen")
        if sha256_text(r["data_json"]) != r["data_sha256"]:
            problems.append("the data the report was written from differs from when it was frozen")
        if record_hash(r) != r["record_sha256"]:
            problems.append("the report's details (author, date, reason or fingerprints) were changed")
        if r["version"] != i + 1:
            problems.append(f"version {i + 1} is missing")
        if r["previous_sha256"] != (previous["record_sha256"] if previous is not None else None):
            problems.append("it does not follow on from the previous version")
        if r["review_sha256"] and review_hash(r) != r["review_sha256"]:
            problems.append("the review was changed after it was made")
        out[r["id"]] = {"intact": not problems, "problems": problems}
        previous = r
    return out


def public(r, integrity: dict | None = None) -> dict:
    d = {k: r[k] for k in r.keys() if k not in ("data_json", "body_html")}
    d["authenticated"] = bool(d["authenticated"])
    if integrity is not None:
        d["integrity"] = integrity
    return d


def status(purification_id: int) -> dict:
    """The reports of one purification, their integrity, and whether the records changed since the latest."""
    state = db.state_payload()
    p = _find(state["purifications"], purification_id)
    if not p:
        raise ValueError("Purification not found")
    with db.connect() as con:
        rows = _rows(con, p["uid"])
    checks = verify(rows)
    result = {"purification_id": purification_id, "purification_code": p["purification_id"],
              "reports": [public(r, checks[r["id"]]) for r in reversed(rows)], "next_version": len(rows) + 1,
              "changed": None, "moved_only": False}
    if rows:
        latest = json.loads(rows[-1]["data_json"])
        current = as_format(snapshot(purification_id, state, _reporting(state)), latest.get("format"))
        result["changed"] = canonical(comparable(current)) != canonical(comparable(latest))
        result["moved_only"] = not result["changed"] and canonical(current) != canonical(latest)
    return result


def _render(snap: dict, meta: dict, report) -> str:
    return render_body(snap, meta, expert_labels(report))


def preview(purification_id: int) -> dict:
    """The report as it would be frozen now (nothing is written)."""
    state = db.state_payload()
    report = _reporting(state)
    snap = snapshot(purification_id, state, report)
    with db.connect() as con:
        n = len(_rows(con, snap["purification"]["uid"]))
    author = _person(db.current_actor())
    meta = {"version": n + 1, "created_at": db.utcnow(), "author_name": (author or {}).get("display_name") or "(choose who you are, top right)",
            "author_orcid": (author or {}).get("orcid"), "authenticated": False, "reason": "", "app_version": db.APP_VERSION}
    return {"html": page_html(None, _render(snap, meta, report), meta, preview=True), "version": n + 1,
            "author": author, "data_sha256": sha256_text(canonical(snap))}


def freeze(purification_id: int, reason: str | None = None, confirm: bool = False, authenticated: bool = False) -> dict:
    """Write and freeze the next version of the report. The author is the person making the request."""
    if not confirm:
        raise ValueError("Tick the confirmation: a frozen report is kept as the account of this experiment.")
    author = _person(db.current_actor())
    if not author:
        raise ValueError("Choose who you are (top right) first: a report carries its author's name.")
    reason = (reason or "").strip()
    if len(reason) > 2000:
        raise ValueError("Keep the reason under 2000 characters.")
    state = db.state_payload()
    report = _reporting(state)
    snap = snapshot(purification_id, state, report)
    data_json = canonical(snap)
    with db.transaction() as con:
        rows = _rows(con, snap["purification"]["uid"])
        prev = rows[-1] if rows else None
        if prev is not None:
            if not reason:
                raise ValueError(f"Say what changed and why: version {prev['version'] + 1} needs a reason.")
            if prev["data_json"] == data_json:
                raise ValueError(f"Nothing has changed since version {prev['version']}: there is nothing new to freeze.")
        row = {
            "uid": db.new_uid(), "purification_uid": snap["purification"]["uid"], "purification_code": snap["purification"]["code"],
            "version": (prev["version"] + 1) if prev is not None else 1, "created_at": db.utcnow(),
            "author_uid": author["uid"], "author_name": author["display_name"], "author_orcid": author.get("orcid"),
            "authenticated": 1 if authenticated else 0, "reason": reason or None, "app_version": db.APP_VERSION,
            "report_format": REPORT_FORMAT, "data_json": data_json, "data_sha256": sha256_text(data_json),
            "previous_sha256": prev["record_sha256"] if prev is not None else None,
        }
        row["body_html"] = _render(snap, row, report)
        row["body_sha256"] = sha256_text(row["body_html"])
        row["record_sha256"] = record_hash(row)
        cols = list(row) + ["purification_id"]
        con.execute(f"INSERT INTO experiment_reports({','.join(cols)}) VALUES({','.join('?' * len(cols))})",
                    [row[k] for k in row] + [purification_id])
        saved = con.execute("SELECT * FROM experiment_reports WHERE uid=?", (row["uid"],)).fetchone()
    return public(saved, {"intact": True, "problems": []})


def review(report_id: int, note: str | None = None, confirm: bool = False) -> dict:
    """A second person confirms they have read the report (shared server only; app.py checks)."""
    if not confirm:
        raise ValueError("Tick the confirmation to review this report.")
    reviewer = _person(db.current_actor())
    if not reviewer:
        raise ValueError("Your account is not linked to a person in People.")
    with db.transaction() as con:
        r = con.execute("SELECT * FROM experiment_reports WHERE id=?", (report_id,)).fetchone()
        if not r:
            raise ValueError("Report not found")
        if r["review_sha256"]:
            raise ValueError(f"Already reviewed by {r['reviewed_by_name']}.")
        if r["author_uid"] == reviewer["uid"]:
            raise ValueError("The author cannot review their own report: ask another member of the lab.")
        if not verify(_rows(con, r["purification_uid"]))[r["id"]]["intact"]:
            raise ValueError("This report no longer matches its fingerprint, so it cannot be reviewed.")
        row = {**dict(r), "reviewed_by_uid": reviewer["uid"], "reviewed_by_name": reviewer["display_name"],
                         "reviewed_by_orcid": reviewer.get("orcid"), "reviewed_at": db.utcnow(),
                         "review_note": (note or "").strip()[:2000] or None}
        row["review_sha256"] = review_hash(row)
        con.execute("""UPDATE experiment_reports SET reviewed_by_uid=?, reviewed_by_name=?, reviewed_by_orcid=?, reviewed_at=?,
                       review_note=?, review_sha256=? WHERE id=?""",
                    (row["reviewed_by_uid"], row["reviewed_by_name"], row["reviewed_by_orcid"], row["reviewed_at"],
                     row["review_note"], row["review_sha256"], report_id))
        saved = con.execute("SELECT * FROM experiment_reports WHERE id=?", (report_id,)).fetchone()
    return public(saved)


def page_html(r, body: str | None = None, meta: dict | None = None, preview: bool = False, integrity: dict | None = None) -> str:
    """A whole page: the frozen report, its signatures and fingerprints, ready to print or save as PDF."""
    if r is not None:
        body, meta = r["body_html"], dict(r)
    title = f"{meta.get('purification_code') or 'Report'} · experiment report v{meta['version']}"
    if preview:
        bar = '<div class="toolbar"><span class="status">Preview: not frozen yet</span></div>'
        sign = ""
    else:
        ok = (integrity or {}).get("intact")
        state_txt = ('<span class="status ok">Intact: matches its fingerprint</span>' if ok else
                     '<span class="status bad">Altered: ' + e("; ".join((integrity or {}).get("problems") or ["not checked"])) + "</span>")
        bar = (f'<div class="toolbar"><button class="primary" id="print" type="button">Print / Save as PDF</button>'
               f'<a href="?download=1">Download HTML</a>{state_txt}</div>')
        rows = [("Author", f"{meta['author_name']}" + (f" (ORCID {meta['author_orcid']})" if meta.get("author_orcid") else "")),
                ("Frozen", meta["created_at"].replace("T", " ").replace("Z", " UTC")),
                ("Identified by", "signed-in account (shared server)" if meta.get("authenticated") else "name chosen on this computer (attribution, not a sign-in)")]
        if meta.get("reviewed_at"):
            rows += [("Reviewed by", f"{meta['reviewed_by_name']}" + (f" (ORCID {meta['reviewed_by_orcid']})" if meta.get("reviewed_by_orcid") else "")),
                     ("Reviewed", meta["reviewed_at"].replace("T", " ").replace("Z", " UTC")), ("Review note", meta.get("review_note"))]
        sign = ('<section class="sign"><h2>Signatures and fingerprint</h2>' + _dl(rows)
                + f'<p class="integrity">Fingerprint of this version (SHA-256):</p><p class="fingerprint">{e(meta["record_sha256"])}</p>'
                + (f'<p class="integrity">Follows version {e(meta["version"] - 1)}, fingerprint <span class="fingerprint">{e(meta["previous_sha256"])}</span>.</p>' if meta.get("previous_sha256") else "")
                + '<p class="integrity">PurifyLog keeps this version unchanged. If a copy of this page (or its PDF) shows the same fingerprint as '
                  "the report in PurifyLog, they are the same report. The fingerprint detects changes; it does not prove who made them.</p></section>")
    script = '<script>document.getElementById("print")&&(document.getElementById("print").onclick=function(){window.print()});</script>' if not preview else ""
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{e(title)}</title><style>{REPORT_CSS}</style></head><body>{bar}<main class="paper">{body}{sign}</main>{script}</body></html>')


def page(report_id: int) -> tuple[str, str]:
    """(file name, page) of a frozen report, with its integrity checked now."""
    with db.connect() as con:
        r = con.execute("SELECT * FROM experiment_reports WHERE id=?", (report_id,)).fetchone()
        if not r:
            raise ValueError("Report not found")
        checks = verify(_rows(con, r["purification_uid"]))
    name = f"{r['purification_code']}_report_v{r['version']}.html"
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in name), page_html(r, integrity=checks[r["id"]])


# ---------------------------------------------------------------- moving between databases (JSON export/import)
def export_rows() -> list[dict]:
    with db.connect() as con:
        rows = con.execute("SELECT * FROM experiment_reports ORDER BY purification_uid, version").fetchall()
    return [{k: r[k] for k in r.keys() if k not in ("id", "purification_id")} for r in rows]


def import_rows(rows: list[dict]) -> int:
    """Bring frozen reports into this database unchanged (their fingerprints stay valid). Returns how many."""
    if not rows:
        return 0
    added = 0
    with db.transaction() as con:
        known = {r[0] for r in con.execute("SELECT record_sha256 FROM experiment_reports")}
        cols = [c[1] for c in con.execute("PRAGMA table_info(experiment_reports)") if c[1] not in ("id", "purification_id")]
        for r in sorted(rows, key=lambda x: (x.get("purification_uid") or "", int(x.get("version") or 0))):
            if r.get("record_sha256") in known:
                continue
            pur = con.execute("SELECT id FROM purifications WHERE uid=?", (r.get("purification_uid"),)).fetchone()
            values = [r.get(c) for c in cols]
            con.execute(f"INSERT INTO experiment_reports({','.join(cols)}, purification_id) VALUES({','.join('?' * (len(cols) + 1))})",
                        values + [pur[0] if pur else None])
            added += 1
    return added
