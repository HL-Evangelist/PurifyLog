"""EXPERT (Supplementary Sheet S2) records, completeness and deposition export.

One EXPERT record = one expression batch x one purification run (an expression
with no purification still produces one record, so negative expression results
are kept). Field definitions, importance levels and wording come from the
bundled expert_s2.json, generated from the published S2 workbook.

Importance levels are guidance only: nothing here blocks saving. The suggested
completeness score is PurifyLog's own heuristic for field O2; the score that
is exported is the one the user enters.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from buffers import canonical_buffer

# In a PyInstaller build, bundled data files live under sys._MEIPASS.
S2_PATH = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "expert_s2.json"
S2 = json.loads(S2_PATH.read_text(encoding="utf-8"))
SYSTEM_LABELS = {"bacterial": "E. coli", "insect": "Insect cells", "mammalian": "Mammalian cells", "cell_free": "Cell-free"}
# Systems without their own S2 tab are reported with the closest template.
TEMPLATE_FOR = {"bacterial": "bacterial", "insect": "insect", "mammalian": "mammalian", "cell_free": "cell_free",
                "yeast": "bacterial", "plant": "bacterial", "other": "bacterial", None: "bacterial", "": "bacterial"}
WEIGHTS = {"critical": 3, "critical_complex": 3, "highly_enabling": 2, "highly_enabling_complex": 2, "optional": 1}
PREPARATION = {"Cell lysis", "Centrifugation", "Filtration", "QC / analytics", "Storage"}
# Withheld for confidential targets: identifiers, sequences, free text that can name the target
# (PTMs with positions, complex name, notes). CX1 is pseudonymised so components stay grouped.
CONFIDENTIAL_BLANK = {"T2", "T4", "T6", "T7", "CX2", "C1", "C2", "C3", "C5", "C6", "O1"}

# Where each EXPERT field is entered in PurifyLog: (entity, field key or None, hint)
WHERE = {
    "T1": ("constructs", None, "Construct: target name, boundaries and tag"),
    "T2": ("constructs", "gene_name", None), "T3": ("constructs", None, "Construct: source organism"),
    "T4": ("constructs", "uniprot_accession", None), "T5": ("constructs", "localisation", None),
    "T6": ("constructs", "pdb_ids", None), "T7": ("constructs", "ptms", None),
    "CX1": ("expressions", "complex_attempt_id", None), "CX2": ("expressions", "complex_name", None),
    "CX3": ("expressions", "complex_strategy", None),
    "C1": ("constructs", "coding_dna_sequence", None), "C2": ("constructs", None, "Construct: expressed sequence + 'represents full expressed'"),
    "C3": ("constructs", "transcript_sequence", None), "C4": ("constructs", None, "Construct: vector backbone"),
    "C5": ("constructs", "vector_sequence", None), "C6": ("constructs", "annotated_sequence_reference", None),
    "E1": ("expressions", None, "Expression: host"), "E2": ("expressions", "medium_composition", "Expression: medium and composition"),
    "E3": ("expressions", None, "Expression: culture volume"), "E4": ("expressions", None, "Expression: temperature"),
    "E5": ("expressions", "expression_additives", None), "E6": ("expressions", "agitation_rpm", None),
    "E7": ("expressions", "vessel_type", None), "E8": ("expressions", "post_induction_h", None),
    "E9": ("expressions", None, "Expression: pellet tube masses"), "E10": ("expressions", "lysis_method", None),
    "E11": ("expressions", "lysis_buffer", None), "E12": ("expressions", "expression_assay", None),
    "E13": ("expressions", "total_expression", None),
    "EB1": ("expressions", "pre_induction_temperature_c", None), "EB2": ("expressions", "induction_od600", None),
    "EB3": ("expressions", "inducer", "Expression: induction / inducer"),
    "EI1": ("expressions", "transfection_method", None), "EI2": ("expressions", "virus_generation", None),
    "EI3": ("expressions", "moi", None), "EI4": ("expressions", "cell_density_per_ml", None),
    "EM1": ("expressions", "transfection_method", None), "EM2": ("expressions", "virus_generation", None),
    "EM3": ("expressions", "moi", None), "EM4": ("expressions", "stable_cell_line_method", None),
    "EM5": ("expressions", "cell_density_per_ml", None),
    "CFC1": ("expressions", "cf_template", None), "CFL1": ("expressions", None, "Expression: host (lysate source)"),
    "CFL2": ("expressions", "cf_lysate_manufacturer", None), "CFL3": ("expressions", "cf_lysate_preparation", None),
    "CFL4": ("expressions", "cf_lysate_buffer", None), "CFE1": ("expressions", "cf_reaction_type", None),
    "CFE2": ("expressions", "cf_energy", None), "CFE3": ("expressions", "cf_nucleotides", None),
    "CFE4": ("expressions", "cf_magnesium", None), "CFE5": ("expressions", "cf_potassium", None),
    "CFE6": ("expressions", "cf_amino_acids", None), "CFE7": ("expressions", "cf_isotope_labeling", None),
    "CFE8": ("expressions", "cf_chaperones", None), "CFE9": ("expressions", "cf_disulfide_isomerases", None),
    "CFE10": ("expressions", "cf_supplements", None), "CFE11": ("expressions", "cell_free_reaction_ml", None),
    "CFE12": ("expressions", None, "Expression: temperature"), "CFE13": ("expressions", "post_induction_h", None),
    "CFE14": ("expressions", "cf_redox", None), "CFE15": ("expressions", "cf_stabilizer", None),
    "P1": ("operations", None, "Purification: add the first chromatography / separation operation"),
    "P2": ("operations", "buffer_composition", "Purification: buffer of the first purification step"),
    "P3": ("purifications", "purification_outcome_method", None), "P4": ("purifications", "purified", None),
    "P5": ("purifications", "right_size", None), "P6": ("purifications", "yield_method", None),
    "P7": ("purifications", "step1_yield_mg_per_l", "Purification: step 1 yield (or output mass of step 1)"),
    "P8": ("operations", None, "Purification: second purification operation"),
    "P9": ("purifications", "step2_yield_method", None),
    "P10": ("purifications", "step2_yield_mg_per_l", "Purification: step 2 yield (or output mass of step 2)"),
    "P11": ("operations", None, "Purification: third purification operation"),
    "P12": ("purifications", "step3_yield_method", None),
    "P13": ("purifications", "step3_yield_mg_per_l", "Purification: step 3 yield (or output mass of step 3)"),
    "P14": ("purifications", "tag_removal", None), "P15": ("purifications", "final_buffer_composition", None),
    "Q1": ("pools", "purity_percent", "Final pool: purity, method and step"), "Q2": ("pools", "aggregation_status", None),
    "Q3": ("pools", "tm_c", None), "Q4": ("pools", "ms_identity_confirmed", None),
    "O1": ("expressions", None, "Notes on any record"), "O2": ("expressions", "expert_completeness_score", None),
}


def present(v):
    return v is not None and v != "" and v != []


def num(v):
    if isinstance(v, bool) or v in (None, ""):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def fmt_num(v, unit=""):
    v = num(v)
    if v is None:
        return None
    text = f"{v:g}"
    if unit == "%":
        return f"{text}%"
    return f"{text} {unit}".strip() if unit else text


def join(*parts, sep="; "):
    out = [str(p).strip() for p in parts if present(p) and str(p).strip()]
    return sep.join(out) or None


_BASES = "TCAG"
_AA = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
CODON = {a + b + c: _AA[16 * i + 4 * j + k] for i, a in enumerate(_BASES) for j, b in enumerate(_BASES) for k, c in enumerate(_BASES)}


def translate(dna):
    dna = "".join(str(dna).upper().split())
    return "".join(CODON.get(dna[i:i + 3], "X") for i in range(0, len(dna) - 2, 3))


def sequence_check(c1, c2):
    """Compare the coding DNA (C1) with the expressed protein (C2). Returns a note or None."""
    if not present(c1) or not present(c2):
        return None
    dna = "".join(str(c1).upper().split())
    if len(dna) % 3:
        return f"C1 length ({len(dna)} nt) is not a multiple of 3."
    protein = translate(dna)
    if not protein.endswith("*"):
        return "C1 does not end with a stop codon."
    if protein[:-1] != str(c2).upper():
        first = next((i for i, (a, b) in enumerate(zip(protein[:-1], str(c2).upper())) if a != b), min(len(protein) - 1, len(c2)))
        return f"C1 translation differs from the C2 amino-acid sequence from residue {first + 1} (translated length {len(protein) - 1}, C2 length {len(c2)})."
    return None


def canon(text):
    """Write stored buffers in the S2 notation (older records may say "GLY 5%")."""
    if not present(text):
        return None
    try:
        return canonical_buffer(text)
    except ValueError:
        return text


def template_fields(system):
    return S2["systems"][TEMPLATE_FOR.get(system, "bacterial")]["fields"]


def _meta(meta, entity, rid):
    return meta.get(f"{entity}:{rid}", {}).get("fields", {}) if rid is not None else {}


def _op_method(op):
    if not op:
        return None
    t = op.get("operation_type")
    if t == "FPLC chromatography":
        return join(op.get("fplc_technique") or "Chromatography", op.get("column_name"))
    if t == "Buffer exchange / dialysis":
        return join(op.get("exchange_method") or "Buffer exchange", op.get("device"))
    if t == "Other / free text":
        return op.get("custom_operation_name") or op.get("method")
    return join(t, op.get("method"))


def purification_steps(ops, meta):
    """Return [step1, step2, step3] operations (or None) for EXPERT P1-P13."""
    explicit, auto = {}, []
    for op in sorted(ops, key=lambda o: o.get("operation_no") or 0):
        choice = _meta(meta, "operations", op["id"]).get("purification_step")
        if choice in ("1", "2", "3"):
            explicit.setdefault(int(choice), op)
        elif choice == "not_a_purification_step":
            continue
        elif op.get("operation_type") not in PREPARATION:
            auto.append(op)
    steps = []
    for n in (1, 2, 3):
        if n in explicit:
            steps.append(explicit[n])
        else:
            nxt = next((o for o in auto if o not in explicit.values() and o not in steps), None)
            steps.append(nxt)
    return steps


def build_records(state, meta, anonymise=False):
    """Yield EXPERT records with values per EXPERT id and completeness."""
    constructs = {c["id"]: c for c in state["constructs"]}
    # Group once (instead of scanning every operation and pool for every record).
    index = {"operations": {}, "pools": {}, "purifications": {}}
    for o in state["operations"]:
        index["operations"].setdefault(o["purification_id"], []).append(o)
    for x in state["pools"]:
        index["pools"].setdefault(x["purification_id"], []).append(x)
    for p in state["purifications"]:
        index["purifications"].setdefault(p["expression_batch_id"], []).append(p)
    records = []
    for e in sorted(state["expressions"], key=lambda x: x["id"]):
        c = constructs.get(e["construct_id"], {})
        cf, ef = _meta(meta, "constructs", c.get("id")), _meta(meta, "expressions", e["id"])
        system = ef.get("expression_system") or None
        purifications = index["purifications"].get(e["id"]) or [None]
        for p in sorted(purifications, key=lambda x: x["id"] if x else 0):
            records.append(_record(state, meta, c, cf, e, ef, p, system, anonymise, index))
    return records


def _record(state, meta, c, cf, e, ef, p, system, anonymise, index=None):
    pf = _meta(meta, "purifications", p["id"]) if p else {}
    if index is not None:
        ops = list(index["operations"].get(p["id"], [])) if p else []
    else:
        ops = [o for o in state["operations"] if p and o["purification_id"] == p["id"]]
    steps = purification_steps(ops, meta)
    sf = [_meta(meta, "operations", s["id"]) if s else {} for s in steps]
    lysis = next((o for o in sorted(ops, key=lambda o: o.get("operation_no") or 0) if o.get("operation_type") == "Cell lysis"), None)
    pools = (list(index["pools"].get(p["id"], [])) if p else []) if index is not None else [x for x in state["pools"] if p and x["purification_id"] == p["id"]]
    finals = [x for x in pools if _meta(meta, "pools", x["id"]).get("sample_role") == "final"]
    ff = [_meta(meta, "pools", x["id"]) for x in finals]
    volume_l = num(e.get("culture_volume_l"))
    cf_ml = num(ef.get("cell_free_reaction_ml"))

    def step_yield(i):
        manual = num(pf.get(f"step{i + 1}_yield_mg_per_l"))
        if manual is not None:
            return fmt_num(manual, "mg/L")
        mass = num(sf[i].get("output_target_mass_mg")) if steps[i] else None
        if mass is None:
            return None
        if system == "cell_free":
            return fmt_num(mass / cf_ml, "mg/mL lysate reaction") if cf_ml else None
        return fmt_num(mass / volume_l, "mg/L") if volume_l else None

    def buffer_of(i):
        if not steps[i]:
            return None
        if present(sf[i].get("buffer_composition")):
            return sf[i]["buffer_composition"]
        for candidate in (steps[i].get("buffer_a"), steps[i].get("destination_buffer")):
            try:
                return canonical_buffer(candidate) if present(candidate) else None
            except ValueError:
                continue
        return None

    purified = pf.get("purified")
    if not present(purified) and p:
        o = pf.get("outcome")
        purified = "yes" if o in ("success", "partial") else "no" if o in ("failure", "aggregated", "degraded", "precipitated", "low_yield") else None
    ms = [f.get("ms_identity_confirmed") for f in ff if present(f.get("ms_identity_confirmed"))]
    if not ms:
        ms = ["yes" if f.get("identity_result") == "confirmed" else "no" for f in ff
              if "ms" in str(f.get("identity_method") or "").lower().split() or "mass" in str(f.get("identity_method") or "").lower()]
    pellets = [m for m in (e.get("pellet_masses_g") or []) if num(m) is not None]
    induction = e.get("induction") or join(ef.get("inducer"), fmt_num(ef.get("inducer_concentration"), ef.get("inducer_unit") or ""), sep=", ")
    if present(e.get("induction")) and present(ef.get("inducer")) and str(ef.get("inducer")) not in str(e.get("induction")):
        induction = join(e.get("induction"), join(ef.get("inducer"), fmt_num(ef.get("inducer_concentration"), ef.get("inducer_unit") or ""), sep=", "))
    title = c.get("target_name")
    if present(c.get("tag_fusion")) or present(c.get("domain_boundaries")):
        title = join(title, join(c.get("tag_fusion"), f"({c['domain_boundaries']})" if present(c.get("domain_boundaries")) else None, sep=" "))
    taxon = c.get("source_organism")
    if present(cf.get("ncbi_taxonomy_id")):
        taxon = join(taxon, f"NCBI:txid{str(cf['ncbi_taxonomy_id']).replace('txid', '').strip()}", sep=" ")
    v = {
        "T1": title, "T2": cf.get("gene_name"), "T3": taxon, "T4": cf.get("uniprot_accession"), "T5": cf.get("localisation"),
        "T6": cf.get("pdb_ids"), "T7": cf.get("ptms"),
        "CX1": ef.get("complex_attempt_id"), "CX2": ef.get("complex_name"),
        "CX3": ef.get("complex_strategy") if ef.get("complex_strategy") != "single_protein" else None,
        "C1": cf.get("coding_dna_sequence"), "C2": c.get("sequence") if cf.get("sequence_scope") == "full_expressed" else None,
        "C3": cf.get("transcript_sequence"), "C4": c.get("vector_backbone") or c.get("plasmid_name"),
        "C5": cf.get("vector_sequence"), "C6": cf.get("annotated_sequence_reference"),
        "E1": e.get("host"), "E2": join(e.get("medium"), ef.get("medium_composition")),
        "E3": fmt_num(e.get("culture_volume_l"), "L"), "E4": fmt_num(e.get("temperature_c"), "°C"),
        "E5": ef.get("expression_additives"), "E6": fmt_num(ef.get("agitation_rpm"), "rpm"), "E7": ef.get("vessel_type"),
        "E8": fmt_num(ef.get("post_induction_h"), "h"),
        "E9": fmt_num(sum(num(m) for m in pellets), "g") if pellets else None,
        "E10": ef.get("lysis_method") or (join(lysis.get("lysis_method"), fmt_num(lysis.get("starting_volume_ml"), "mL")) if lysis else None),
        "E11": ef.get("lysis_buffer") or (_meta(meta, "operations", lysis["id"]).get("buffer_composition") if lysis else None),
        "E12": ef.get("expression_assay"), "E13": ef.get("total_expression"),
        "EB1": fmt_num(ef.get("pre_induction_temperature_c"), "°C"), "EB2": fmt_num(ef.get("induction_od600")), "EB3": induction,
        "EI1": ef.get("transfection_method"), "EI2": ef.get("virus_generation"), "EI3": fmt_num(ef.get("moi")),
        "EI4": fmt_num(ef.get("cell_density_per_ml"), "cells/mL"),
        "EM1": ef.get("transfection_method"), "EM2": ef.get("virus_generation"), "EM3": fmt_num(ef.get("moi")),
        "EM4": ef.get("stable_cell_line_method"), "EM5": fmt_num(ef.get("cell_density_per_ml"), "cells/mL"),
        "CFC1": ef.get("cf_template"), "CFL1": e.get("host"), "CFL2": ef.get("cf_lysate_manufacturer"),
        "CFL3": ef.get("cf_lysate_preparation"), "CFL4": ef.get("cf_lysate_buffer"), "CFE1": ef.get("cf_reaction_type"),
        "CFE2": ef.get("cf_energy"), "CFE3": ef.get("cf_nucleotides"), "CFE4": ef.get("cf_magnesium"), "CFE5": ef.get("cf_potassium"),
        "CFE6": ef.get("cf_amino_acids"), "CFE7": ef.get("cf_isotope_labeling"), "CFE8": ef.get("cf_chaperones"),
        "CFE9": ef.get("cf_disulfide_isomerases"), "CFE10": ef.get("cf_supplements"),
        "CFE11": fmt_num(ef.get("cell_free_reaction_ml"), "mL"), "CFE12": fmt_num(e.get("temperature_c"), "°C"),
        "CFE13": fmt_num(ef.get("post_induction_h"), "h"), "CFE14": ef.get("cf_redox"), "CFE15": ef.get("cf_stabilizer"),
        "P1": _op_method(steps[0]), "P2": buffer_of(0), "P3": pf.get("purification_outcome_method"), "P4": purified,
        "P5": pf.get("right_size"), "P6": pf.get("yield_method"), "P7": step_yield(0),
        "P8": _op_method(steps[1]), "P9": pf.get("step2_yield_method"), "P10": step_yield(1),
        "P11": _op_method(steps[2]), "P12": pf.get("step3_yield_method"), "P13": step_yield(2),
        "P14": pf.get("tag_removal"),
        "P15": pf.get("final_buffer_composition") or next((f.get("buffer_composition") for f in ff if present(f.get("buffer_composition"))), None),
        "Q1": join(*[join(fmt_num(f.get("purity_percent"), "%"), f.get("purity_method"),
                          f"after {f['purity_assessed_after_step']}" if present(f.get("purity_assessed_after_step")) else None, sep=", ")
                     for f in ff], sep=" | "),
        "Q2": join(*[f.get("aggregation_status") or f.get("oligomeric_state") for f in ff], sep=" | "),
        "Q3": join(*[join(fmt_num(f.get("tm_c"), "°C"), f.get("stability_method"), sep=", ") for f in ff], sep=" | "),
        "Q4": ("yes" if "yes" in ms else "no") if ms else None,
        "O1": join(c.get("notes"), e.get("notes"), ef.get("failure_reason"), p.get("notes") if p else None, pf.get("failure_reason")),
        "O2": ef.get("expert_completeness_score"),
    }
    for k in ("E11", "P2", "P15"):
        v[k] = canon(v[k])
    # Applicability: complexes, extra purification steps, records with no purification.
    complex_record = present(v["CX3"]) or present(v["CX1"])
    na = set()
    if not complex_record:
        na |= {"CX1", "CX2", "CX3"}
    if not p:
        na |= {k for k in v if k[0] in "PQ"}
    else:
        if not steps[1] and not present(pf.get("step2_yield_mg_per_l")):
            na |= {"P8", "P9", "P10"}
        if not steps[2] and not present(pf.get("step3_yield_mg_per_l")):
            na |= {"P11", "P12", "P13"}
        if purified == "no":
            na |= {"Q1", "Q2", "Q3", "Q4"}
    na.add("O2")  # the score itself is not scored

    fields = template_fields(system)
    totals = {}
    missing = []
    gained = possible = 0
    for f in fields:
        level = f["importance"]
        if f["id"] in na:
            continue
        bucket = "critical" if level.startswith("critical") else "highly_enabling" if level.startswith("highly") else "optional"
        t = totals.setdefault(bucket, [0, 0])
        t[1] += 1
        possible += WEIGHTS[level]
        if present(v.get(f["id"])):
            t[0] += 1
            gained += WEIGHTS[level]
        else:
            ent, key, hint = WHERE.get(f["id"], (None, None, None))
            missing.append({"id": f["id"], "label": f["label"], "importance": bucket, "entity": ent, "key": key, "hint": hint})
    suggested = max(1, min(10, round(10 * gained / possible))) if possible else None

    code = e["expression_id"] + (f" / {p['purification_id']}" if p else "")
    rec = {
        "record_code": code, "expression_id": e["id"], "expression_code": e["expression_id"],
        "expression_uid": e.get("uid"), "purification_uid": p.get("uid") if p else None,
        "purification_id": p["id"] if p else None, "purification_code": p["purification_id"] if p else None,
        "construct_id": c.get("id"), "construct_code": c.get("internal_id"), "target": c.get("target_name"),
        "system": system, "template": TEMPLATE_FOR.get(system, "bacterial"), "scale": ef.get("scale"),
        "outcome": pf.get("outcome") if p and present(pf.get("outcome")) else ef.get("outcome"),
        "values": v, "not_applicable": sorted(na), "totals": totals, "missing": missing,
        "suggested_score": suggested, "score": ef.get("expert_completeness_score"),
        "confidential": cf.get("confidential") == "yes", "vector_backbone": c.get("vector_backbone"),
        "step_operation_ids": [st["id"] if st else None for st in steps], "final_pool_ids": [x["id"] for x in finals],
        "pool_ids": [x["id"] for x in pools], "lysis_operation_id": lysis["id"] if lysis else None,
        "notes": ([] if system else ["Expression system not set: scored against the E. coli template."]) +
                 ([n] if (n := sequence_check(v["C1"], v["C2"])) else []),
    }
    if anonymise:
        rec = anonymised(rec)
    return rec


def anonymised(rec, force=False):
    """Withhold target identity for confidential constructs (or all when force=True)."""
    if not (rec["confidential"] or force):
        return rec
    token = hashlib.sha256(f"{rec['construct_code']}".encode("utf-8")).hexdigest()[:10]
    v = dict(rec["values"])
    v["T1"] = f"Confidential target {token}"
    for k in CONFIDENTIAL_BLANK:
        v[k] = None
    if present(v.get("C4")) and v["C4"] != rec.get("vector_backbone"):
        v["C4"] = None  # fell back to the plasmid name, which often contains the gene name
    if present(v.get("CX1")):
        v["CX1"] = "complex-" + hashlib.sha256(f"{token}|{v['CX1']}".encode("utf-8")).hexdigest()[:8]
    out = dict(rec, values=v, target=v["T1"], construct_code=f"C-{token}", expression_uid=None, purification_uid=None)
    attempt = hashlib.sha256(f"{rec['expression_code']}|{rec['purification_code']}".encode("utf-8")).hexdigest()[:6]
    out["record_code"] = f"{token}-{attempt}"
    return out


def summary(records):
    by_level = {"critical": [0, 0], "highly_enabling": [0, 0], "optional": [0, 0]}
    for r in records:
        for k, (a, b) in r["totals"].items():
            by_level[k][0] += a
            by_level[k][1] += b
    return {"records": len(records), "by_level": by_level,
            "critical_complete": sum(1 for r in records if not [m for m in r["missing"] if m["importance"] == "critical"]),
            "systems_unset": sum(1 for r in records if not r["system"])}


def deposition_sheets(records, outcome_definitions, anonymise_all=False, contributors=None):
    """Workbook laid out like S2: one tab per template, six header rows then data."""
    sheets = {}
    readme = [["EXPERT deposition export from PurifyLog"],
              ["Template", S2["source"]],
              ["Template SHA-256", S2["source_sha256"]],
              ["Layout", "Each template tab repeats the S2 header rows (Group, ID, Description, Importance, What to capture, Format). Data rows start below them, one per expression x purification attempt."],
              ["Negative results", "Expressions without purification and failed attempts are included."],
              ["O2 score", "Exported only when entered by the user. PurifyLog's suggested score is listed on the Readiness tab."],
              ["Confidentiality", "All targets anonymised." if anonymise_all else "Targets marked confidential are anonymised: names, identifiers, sequences and notes are withheld."],
              ["Buffers", "EXPERT notation; see the Buffer format tab."],
              ["Persistent IDs", "The Readiness tab lists the persistent ID (UUID) of each expression and purification, so deposited rows can be linked back to the lab database. Withheld for anonymised records."]]
    for c in contributors or []:
        readme.append(["Contributor", " · ".join(x for x in (c.get("display_name"), c.get("orcid_url") or c.get("google_scholar_url"), c.get("affiliation")) if x)])
    sheets["README"] = {"rows": readme, "header_rows": 1, "widths": [22, 120]}
    for system, label in SYSTEM_LABELS.items():
        fields = S2["systems"][system]["fields"]
        rows = [["Group"] + [f["group"] for f in fields], ["ID"] + [f["id"] for f in fields],
                ["Description"] + [f["label"] for f in fields], ["Importance"] + [f["importance_text"] for f in fields],
                ["What to capture"] + [f["what"] for f in fields], ["Format"] + [f["format"] for f in fields]]
        data = [r for r in records if r["template"] == system]
        for n, r in enumerate(data, 1):
            rr = anonymised(r, force=True) if anonymise_all else r
            rows.append([rr["record_code"]] + [rr["values"].get(f["id"]) for f in fields])
        if data or system == "bacterial":
            sheets[label] = {"rows": rows, "header_rows": 6, "widths": [26] + [22] * len(fields), "freeze_cols": 1}
    readiness = [["Record", "Template", "Scale", "Outcome", "Critical", "Highly enabling", "Optional", "Suggested O2", "Entered O2", "Missing critical fields",
                  "Expression persistent ID", "Purification persistent ID"]]
    for r in records:
        rr = anonymised(r, force=True) if anonymise_all else r
        t = r["totals"]
        cell = lambda k: f"{t[k][0]}/{t[k][1]}" if k in t else "–"
        readiness.append([rr["record_code"], SYSTEM_LABELS[r["template"]], r["scale"], r["outcome"], cell("critical"), cell("highly_enabling"),
                          cell("optional"), r["suggested_score"], r["score"],
                          ", ".join(f'{m["id"]} {m["label"].strip()}' for m in r["missing"] if m["importance"] == "critical"),
                          rr.get("expression_uid"), rr.get("purification_uid")])
    sheets["Readiness"] = {"rows": readiness, "header_rows": 1, "widths": [30, 16, 16, 14, 10, 14, 10, 12, 10, 90, 38, 38]}
    defs = [["Stage", "Outcome", "Readout", "Definition / threshold"]] + [[d.get("stage"), d.get("outcome"), d.get("readout"), d.get("definition")] for d in outcome_definitions]
    sheets["Outcome definitions"] = {"rows": defs, "header_rows": 1, "widths": [22, 18, 28, 90]}
    bf = S2["buffer_format"]
    sheets["Buffer format"] = {"rows": [["Role", "Description"]] + [[k, v] for k, v in bf["roles"].items()] + [[]] +
                               [["Example", x] for x in bf["examples"]] + [["Note", bf["note"]]], "header_rows": 1, "widths": [14, 110]}
    return sheets
