"""ML-ready export: tidy tables, sequences and a data dictionary in one ZIP.

Layout (see README.txt inside the ZIP and docs/IDENTIFIERS_AND_ML.md):
  records.csv               one row per expression x purification attempt (EXPERT record),
                            negative results included, numeric columns with units in the name
  constructs.csv            one row per construct: identifiers, calculated properties, sequences
  purification_steps.csv    long table: EXPERT purification steps 1-3 per record
  buffer_components.csv     long table: every buffer component (pH, role, identity, concentration)
  contributors.csv          people who created or edited the exported records (ORCID iDs)
  sequences_protein.fasta   expressed protein sequences (FASTA header = construct persistent ID)
  sequences_cds.fasta       coding DNA sequences (EXPERT C1)
  data_dictionary.csv/json  every column: table, type, unit, allowed values, EXPERT S2 ID, meaning
  manifest.json             format version, options, counts, SHA-256 of every file
  ro-crate-metadata.json    RO-Crate 1.1 description (authors by ORCID, institution by ROR)

Rows are keyed by persistent IDs (UUIDs), so exports from the same database
can be merged without duplicates, and joined across files.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile

import db
import expert
import identifiers
import reporting
import sequtils
from buffers import parse_buffer

FORMAT = "PurifyLog ML export"
FORMAT_VERSION = "1.1"
ANONYMISE_MODES = ("confidential", "all", "none")
TOTAL_EXPRESSION = ["none", "low", "medium", "high"]

# table -> [(column, type, unit, EXPERT S2 id, description)]
C = lambda name, kind, unit=None, s2=None, desc="": (name, kind, unit, s2, desc)
COLUMNS: dict[str, list[tuple]] = {
    "records": [
        C("record_pid", "string", desc="Persistent ID of this record: expression PID, plus '/' and purification PID when purified."),
        C("expression_pid", "string", desc="Persistent ID (UUID) of the expression batch; pseudonym when anonymised."),
        C("purification_pid", "string", desc="Persistent ID of the purification run; empty when the expression was not purified."),
        C("construct_pid", "string", desc="Persistent ID of the construct; joins constructs.csv."),
        C("expression_code", "string", desc="Local expression ID used in the lab."),
        C("purification_code", "string", desc="Local purification ID used in the lab."),
        C("confidential", "boolean", desc="Target marked confidential; identity, identifiers and sequences withheld when anonymised."),
        C("expression_system", "category", s2=None, desc="bacterial, insect, mammalian, cell_free, yeast, plant, other."),
        C("expert_template", "category", desc="EXPERT S2 template used: bacterial, insect, mammalian, cell_free."),
        C("scale", "category", desc="small_scale_screen, scale_up, other."),
        C("host", "string", s2="E1", desc="Expression host / cell line / lysate source."),
        C("host_ncbi_taxonomy_id", "string", desc="NCBI Taxonomy ID of the host (from Lab setup)."),
        C("host_cellosaurus_id", "string", desc="Cellosaurus accession (RRID) of the cell line (from Lab setup)."),
        C("medium", "string", s2="E2", desc="Medium name."),
        C("culture_volume_l", "number", "L", "E3", desc="Culture volume."),
        C("cell_free_reaction_ml", "number", "mL", "CFE11", desc="Cell-free reaction volume."),
        C("temperature_c", "number", "°C", "E4", desc="Expression temperature (after induction)."),
        C("pre_induction_temperature_c", "number", "°C", "EB1", desc="Temperature before induction."),
        C("induction_od600", "number", None, "EB2", desc="OD600 at induction."),
        C("inducer", "string", s2="EB3", desc="Inducer (e.g. IPTG)."),
        C("inducer_concentration", "number", "see inducer_unit", "EB3", desc="Inducer concentration."),
        C("inducer_unit", "category", desc="Unit of inducer_concentration."),
        C("expression_time_h", "number", "h", "E8", desc="Expression (post-induction) or reaction time."),
        C("agitation_rpm", "number", "rpm", "E6", desc="Shaking speed."),
        C("vessel_type", "string", s2="E7", desc="Growth container."),
        C("moi", "number", None, "EI3/EM3", desc="Multiplicity of infection."),
        C("cell_density_per_ml", "number", "cells/mL", "EI4/EM5", desc="Cell density at transfection / infection."),
        C("total_expression", "ordinal", s2="E13", desc="Soluble expression level: none < low < medium < high."),
        C("soluble_fraction_percent", "number", "%", desc="Measured soluble fraction."),
        C("expression_outcome", "category", desc="Outcome recorded on the expression batch."),
        C("purified", "boolean", s2="P4", desc="Target purified (yes/no)."),
        C("purification_outcome", "category", desc="Outcome recorded on the purification run."),
        C("n_purification_steps", "integer", desc="Number of EXPERT purification steps identified (0-3)."),
        C("step1_method", "string", s2="P1", desc="Purification step 1 (technique and column)."),
        C("step2_method", "string", s2="P8", desc="Purification step 2."),
        C("step3_method", "string", s2="P11", desc="Purification step 3."),
        C("step1_yield_mg_per_l", "number", "mg/L", "P7", desc="Yield after step 1 per litre of culture (or of cell-free reaction)."),
        C("step2_yield_mg_per_l", "number", "mg/L", "P10", desc="Yield after step 2."),
        C("step3_yield_mg_per_l", "number", "mg/L", "P13", desc="Yield after step 3."),
        C("final_yield_mg", "number", "mg", desc="Mass in the pool(s) marked final (volume x concentration)."),
        C("final_yield_mg_per_l", "number", "mg/L", desc="Final mass per litre of culture (or of cell-free reaction)."),
        C("tag_removal", "string", s2="P14", desc="Tag removal step."),
        C("final_buffer", "string", s2="P15", desc="Final buffer in EXPERT notation."),
        C("final_buffer_ph", "number", None, "P15", desc="pH of the final buffer."),
        C("final_purity_percent", "number", "%", "Q1", desc="Purity of the final pool (first final pool if several)."),
        C("aggregation_status", "category", s2="Q2", desc="monodisperse, broad, multimeric, aggregated."),
        C("tm_c", "number", "°C", "Q3", desc="Thermal unfolding midpoint."),
        C("ms_identity_confirmed", "boolean", s2="Q4", desc="Identity / size confirmed by mass spectrometry."),
        C("label_expressed", "boolean", desc="Derived: target detected (any expression level, or purified). Empty if unknown."),
        C("label_soluble", "boolean", desc="Derived: soluble expression low/medium/high = true; none or 'insoluble' outcome = false."),
        C("label_purified", "boolean", desc="Derived from P4 / purification outcome."),
        C("expert_critical_filled", "integer", desc="Critical EXPERT fields filled for this record."),
        C("expert_critical_total", "integer", desc="Critical EXPERT fields applicable to this record."),
        C("expert_score_suggested", "integer", desc="PurifyLog's suggested completeness score (1-10)."),
        C("expert_score", "integer", s2="O2", desc="Completeness score entered by depositor / curator."),
        C("not_applicable_s2", "string", desc="EXPERT S2 IDs not applicable to this record (semicolon-separated)."),
        C("recorded_on", "date", desc="Observation date of the expression batch."),
        C("created_by_orcid", "string", desc="ORCID iD of the person who created the expression record (if they agreed to be named)."),
    ],
    "constructs": [
        C("construct_pid", "string", desc="Persistent ID (UUID) of the construct; pseudonym when anonymised."),
        C("construct_code", "string", desc="Local construct ID."),
        C("confidential", "boolean", desc="Marked confidential in PurifyLog."),
        C("target_name", "string", s2="T1", desc="Target name (withheld when anonymised)."),
        C("domain_boundaries", "string", s2="T1", desc="Domain / residue boundaries."),
        C("tag_fusion", "string", s2="T1", desc="Tags and fusions."),
        C("source_organism", "string", s2="T3", desc="Species the target comes from."),
        C("ncbi_taxonomy_id", "string", s2="T3", desc="NCBI Taxonomy ID of the source organism."),
        C("gene_name", "string", s2="T2", desc="Gene symbol."),
        C("uniprot_accession", "string", s2="T4", desc="UniProt accession."),
        C("pdb_ids", "string", s2="T6", desc="PDB IDs, comma-separated."),
        C("localisation", "category", s2="T5", desc="Predicted localisation."),
        C("addgene_id", "string", desc="Addgene plasmid ID."),
        C("sequence_accession", "string", desc="GenBank / ENA / RefSeq accession(s)."),
        C("vector_backbone", "string", s2="C4", desc="Expression vector."),
        C("cleavage_protease", "string", desc="Protease used to remove the tag."),
        C("sequence_scope", "category", s2="C2", desc="full_expressed (incl. tags), mature or unknown."),
        C("sequence_verified", "category", desc="yes, no, not_assessed."),
        C("protein_length", "integer", "aa", desc="Length of the expressed protein sequence."),
        C("molecular_weight_da", "number", "Da", desc="Calculated average mass (ProtParam convention)."),
        C("theoretical_pi", "number", None, desc="Calculated isoelectric point (Bjellqvist pK set)."),
        C("extinction_coefficient_cystines", "number", "M-1 cm-1", desc="ε280 assuming all Cys pairs form cystines (Pace et al. 1995)."),
        C("extinction_coefficient_reduced", "number", "M-1 cm-1", desc="ε280 assuming all Cys reduced."),
        C("gravy", "number", None, desc="Grand average of hydropathy (Kyte-Doolittle)."),
        C("aromaticity", "number", None, desc="Fraction of F + W + Y."),
        C("charge_ph7_4", "number", None, desc="Calculated net charge at pH 7.4."),
        C("cysteines", "integer", None, desc="Number of Cys."),
        C("protein_sequence", "string", s2="C2", desc="Expressed amino-acid sequence (withheld when anonymised)."),
        C("coding_dna_sequence", "string", s2="C1", desc="Coding DNA incl. tags and stop codon (withheld when anonymised)."),
        C("created_by_orcid", "string", desc="ORCID iD of the person who created the construct (if they agreed to be named)."),
    ],
    "purification_steps": [
        C("record_pid", "string", desc="Joins records.csv."),
        C("purification_pid", "string", desc="Persistent ID of the purification run."),
        C("step_no", "integer", desc="EXPERT purification step (1-3)."),
        C("operation_pid", "string", desc="Persistent ID of the operation."),
        C("operation_type", "category", desc="Operation type as recorded."),
        C("technique", "string", desc="Separation technique (chromatography)."),
        C("column_model", "string", desc="Column product."),
        C("column_volume_ml", "number", "mL", desc="Column volume."),
        C("flow_rate_ml_min", "number", "mL/min", desc="Flow rate."),
        C("buffer", "string", "", "P2", desc="Process buffer in EXPERT notation."),
        C("buffer_ph", "number", None, "P2", desc="pH of the process buffer."),
        C("output_target_mass_mg", "number", "mg", desc="Measured target protein after the step."),
        C("step_yield_mg_per_l", "number", "mg/L", "P7/P10/P13", desc="Yield after the step per litre of culture."),
    ],
    "buffer_components": [
        C("owner_pid", "string", desc="Persistent ID of the record that holds the buffer."),
        C("owner_type", "category", desc="expression, purification, operation or pool."),
        C("field", "string", desc="Which buffer field (e.g. final_buffer_composition)."),
        C("ph", "number", desc="Buffer pH."),
        C("role", "category", desc="BUFF, SALT, GLY, DET, RED, OTHER (EXPERT notation)."),
        C("identity", "string", desc="Component name."),
        C("concentration", "number", "see unit", desc="Component concentration."),
        C("unit", "category", desc="mM, % (w/v), % (v/v)."),
        C("chebi_id", "string", desc="ChEBI ID of the component, from the lab's Chemicals list (matched by name or other name)."),
        C("pubchem_cid", "string", desc="PubChem compound ID, from the lab's Chemicals list."),
    ],
    "contributors": [
        C("person_pid", "string", desc="Persistent ID of the person in this database."),
        C("name", "string", desc="Name as recorded."),
        C("orcid", "string", desc="ORCID iD."),
        C("orcid_url", "string", desc="https://orcid.org/…"),
        C("google_scholar_url", "string", desc="Google Scholar profile link."),
        C("affiliation", "string", desc="Affiliation as recorded."),
        C("ror_id", "string", desc="ROR ID of the institution."),
        C("role", "string", desc="Role in the lab."),
    ],
}
FILE_DESCRIPTIONS = {
    "records.csv": "One row per expression x purification attempt (EXPERT record), including negative results.",
    "constructs.csv": "One row per construct: identifiers, calculated properties and sequences.",
    "purification_steps.csv": "EXPERT purification steps 1-3 for each record.",
    "buffer_components.csv": "Every buffer component in EXPERT notation, one per row.",
    "contributors.csv": "People who created or edited the exported records and agreed to be named.",
    "sequences_protein.fasta": "Expressed protein sequences; header = construct persistent ID and local code.",
    "sequences_cds.fasta": "Coding DNA sequences (EXPERT C1).",
    "data_dictionary.csv": "Meaning, type and unit of every column.",
    "data_dictionary.json": "The data dictionary as JSON.",
    "manifest.json": "Format version, export options, counts and SHA-256 checksum of every file.",
    "README.txt": "How to read this export.",
}


def _num(v):
    return reporting.checked_number(v, minimum=-1e300)


def _bool(v):
    if v in (True, "yes", "true", "confirmed"):
        return True
    if v in (False, "no", "false", "failed"):
        return False
    return None


def _csv(columns, rows) -> bytes:
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    names = [c[0] for c in columns]
    w.writerow(names)
    for r in rows:
        out = []
        for name in names:
            v = r.get(name)
            if v is None:
                out.append("")
            elif isinstance(v, bool):
                out.append("true" if v else "false")
            elif isinstance(v, float):
                out.append(repr(round(v, 6)))
            else:
                out.append(v)
        w.writerow(out)
    return buf.getvalue().encode("utf-8")


def _fasta(entries) -> bytes:
    out = []
    for header, seq in entries:
        out.append(">" + header)
        out += [seq[i:i + 60] for i in range(0, len(seq), 60)]
    return ("\n".join(out) + ("\n" if out else "")).encode("utf-8")


def _buffer_ph(text):
    try:
        return parse_buffer(text)["ph"] if text else None
    except ValueError:
        return None


def build(anonymise: str = "confidential") -> tuple[bytes, dict]:
    """Return (zip bytes, manifest)."""
    if anonymise not in ANONYMISE_MODES:
        raise ValueError("anonymise must be confidential, all or none")
    state = db.state_payload()
    meta = reporting.metadata_map()
    settings = db.get_settings(include_private=True)
    salt = settings.pop("anonymisation_salt")
    people = {p["id"]: p for p in state["people"]}
    named = lambda pid: people.get(pid) if pid and people.get(pid, {}).get("share_in_exports") else None
    hosts = {str(h["name"]).casefold(): h for h in state.get("host_strains", [])}
    mf = lambda entity, rid: meta.get(f"{entity}:{rid}", {}).get("fields", {}) if rid else {}
    constructs = {c["id"]: c for c in state["constructs"]}

    def hidden(construct_id) -> bool:
        return anonymise == "all" or (anonymise == "confidential" and mf("constructs", construct_id).get("confidential") == "yes")

    def pid(uid, construct_id):
        if not uid:
            return None
        return "anon-" + hashlib.sha256(f"{salt}|{uid}".encode()).hexdigest()[:20] if hidden(construct_id) else uid

    contributors: set[int] = set()
    chemicals = db.chemical_index()

    def orcid_of(person_id):
        p = named(person_id)
        if p:
            contributors.add(p["id"])
            return p["orcid"] or None
        return None

    # ---------------- constructs
    construct_rows, protein_fasta, cds_fasta = [], [], []
    for c in sorted(state["constructs"], key=lambda x: x["id"]):
        f = mf("constructs", c["id"])
        hide = hidden(c["id"])
        props = {}
        if c.get("sequence"):
            try:
                props = sequtils.properties(c["sequence"])
            except ValueError:
                props = {}
        cpid = pid(c["uid"], c["id"])
        row = {"construct_pid": cpid, "construct_code": None if hide else c["internal_id"], "confidential": f.get("confidential") == "yes",
               "target_name": None if hide else c["target_name"], "domain_boundaries": None if hide else c.get("domain_boundaries"),
               "tag_fusion": c.get("tag_fusion"), "source_organism": None if hide else c.get("source_organism"),
               "ncbi_taxonomy_id": None if hide else f.get("ncbi_taxonomy_id"), "gene_name": None if hide else f.get("gene_name"),
               "uniprot_accession": None if hide else f.get("uniprot_accession"), "pdb_ids": None if hide else f.get("pdb_ids"),
               "localisation": f.get("localisation"), "addgene_id": None if hide else f.get("addgene_id"),
               "sequence_accession": None if hide else f.get("sequence_accession"), "vector_backbone": c.get("vector_backbone"),
               "cleavage_protease": c.get("cleavage_protease"), "sequence_scope": f.get("sequence_scope"), "sequence_verified": f.get("sequence_verified"),
               "created_by_orcid": orcid_of(c.get("created_by"))}
        if not hide:
            row.update({"protein_length": props.get("length"), "molecular_weight_da": props.get("molecular_weight_da"),
                        "theoretical_pi": props.get("theoretical_pi"), "extinction_coefficient_cystines": props.get("extinction_coefficient_cystines"),
                        "extinction_coefficient_reduced": props.get("extinction_coefficient_reduced"), "gravy": props.get("gravy"),
                        "aromaticity": props.get("aromaticity"), "charge_ph7_4": props.get("charge_ph7_4"), "cysteines": props.get("cysteines"),
                        "protein_sequence": c.get("sequence") or None, "coding_dna_sequence": f.get("coding_dna_sequence")})
            if c.get("sequence"):
                protein_fasta.append((f"{cpid} {c['internal_id']} {c['target_name']}", c["sequence"]))
            if f.get("coding_dna_sequence"):
                cds_fasta.append((f"{cpid} {c['internal_id']} {c['target_name']} coding DNA", f["coding_dna_sequence"]))
        construct_rows.append(row)

    # ---------------- records, steps, buffers
    records = expert.build_records(state, meta)
    exprs = {e["id"]: e for e in state["expressions"]}
    purs = {p["id"]: p for p in state["purifications"]}
    ops = {o["id"]: o for o in state["operations"]}
    record_rows, step_rows, buffer_rows = [], [], []
    for r in records:
        e = exprs[r["expression_id"]]
        p = purs.get(r["purification_id"])
        cid = r["construct_id"]
        ef, pf = mf("expressions", e["id"]), mf("purifications", p["id"] if p else None)
        system = ef.get("expression_system")
        epid, ppid = pid(e["uid"], cid), pid(p["uid"], cid) if p else None
        rpid = epid + (f"/{ppid}" if ppid else "")
        host = hosts.get(str(e.get("host") or "").casefold(), {})
        volume_l = _num(e.get("culture_volume_l"))
        cf_ml = _num(ef.get("cell_free_reaction_ml"))
        litres = (cf_ml / 1000 if cf_ml else None) if system == "cell_free" else volume_l
        steps = [ops.get(i) if i else None for i in r["step_operation_ids"]]
        yields = []
        for n, op in enumerate(steps, 1):
            manual = _num(pf.get(f"step{n}_yield_mg_per_l"))
            mass = _num(mf("operations", op["id"]).get("output_target_mass_mg")) if op else None
            yields.append(manual if manual is not None else (mass / litres if mass is not None and litres else None))
            if op:
                of = mf("operations", op["id"])
                buffer = r["values"].get("P2") if n == 1 else (of.get("buffer_composition") or None)
                step_rows.append({"record_pid": rpid, "purification_pid": ppid, "step_no": n, "operation_pid": pid(op.get("uid"), cid),
                                  "operation_type": op.get("operation_type"), "technique": op.get("fplc_technique"), "column_model": op.get("column_name"),
                                  "column_volume_ml": _num(op.get("column_volume_ml")), "flow_rate_ml_min": _num(op.get("flow_rate_ml_min")),
                                  "buffer": buffer, "buffer_ph": _buffer_ph(buffer), "output_target_mass_mg": mass, "step_yield_mg_per_l": yields[-1]})
        final = reporting.purification_yield(p, state, meta) if p else {"mass_mg": None}
        final_per_l = final["mass_mg"] / litres if final.get("mass_mg") is not None and litres else None
        finals = [mf("pools", i) for i in r["final_pool_ids"]]
        purity = next((_num(f.get("purity_percent")) for f in finals if _num(f.get("purity_percent")) is not None), None)
        agg = next((f.get("aggregation_status") for f in finals if f.get("aggregation_status")), None)
        tm = next((_num(f.get("tm_c")) for f in finals if _num(f.get("tm_c")) is not None), None)
        expr_outcome, pur_outcome = ef.get("outcome"), pf.get("outcome") if p else None
        total = ef.get("total_expression")
        purified = _bool(r["values"].get("P4")) if p else None
        expressed = True if (total in ("low", "medium", "high") or expr_outcome in ("success", "partial", "insoluble") or purified) else \
            False if (total == "none" or expr_outcome == "no_expression") else None
        soluble = True if total in ("low", "medium", "high") else False if (total == "none" or expr_outcome in ("insoluble", "no_expression")) else None
        crit = r["totals"].get("critical", [None, None])
        creator = orcid_of(e.get("created_by"))
        orcid_of(e.get("last_edited_by"))
        if p:
            orcid_of(p.get("created_by"))
            orcid_of(p.get("last_edited_by"))
        record_rows.append({
            "record_pid": rpid, "expression_pid": epid, "purification_pid": ppid, "construct_pid": pid(constructs.get(cid, {}).get("uid"), cid),
            "expression_code": None if hidden(cid) else e["expression_id"], "purification_code": (None if hidden(cid) else p["purification_id"]) if p else None,
            "confidential": r["confidential"], "expression_system": system, "expert_template": r["template"], "scale": ef.get("scale"),
            "host": e.get("host"), "host_ncbi_taxonomy_id": host.get("ncbi_taxonomy_id"), "host_cellosaurus_id": host.get("cellosaurus_id"),
            "medium": e.get("medium"), "culture_volume_l": volume_l, "cell_free_reaction_ml": cf_ml, "temperature_c": _num(e.get("temperature_c")),
            "pre_induction_temperature_c": _num(ef.get("pre_induction_temperature_c")), "induction_od600": _num(ef.get("induction_od600")),
            "inducer": ef.get("inducer") or e.get("induction"), "inducer_concentration": _num(ef.get("inducer_concentration")), "inducer_unit": ef.get("inducer_unit"),
            "expression_time_h": _num(ef.get("post_induction_h")), "agitation_rpm": _num(ef.get("agitation_rpm")), "vessel_type": ef.get("vessel_type"),
            "moi": _num(ef.get("moi")), "cell_density_per_ml": _num(ef.get("cell_density_per_ml")),
            "total_expression": total, "soluble_fraction_percent": _num(ef.get("soluble_fraction_percent")), "expression_outcome": expr_outcome,
            "purified": purified, "purification_outcome": pur_outcome, "n_purification_steps": sum(1 for s in steps if s),
            "step1_method": r["values"].get("P1"), "step2_method": r["values"].get("P8"), "step3_method": r["values"].get("P11"),
            "step1_yield_mg_per_l": yields[0], "step2_yield_mg_per_l": yields[1], "step3_yield_mg_per_l": yields[2],
            "final_yield_mg": final.get("mass_mg"), "final_yield_mg_per_l": final_per_l, "tag_removal": r["values"].get("P14"),
            "final_buffer": r["values"].get("P15"), "final_buffer_ph": _buffer_ph(r["values"].get("P15")),
            "final_purity_percent": purity, "aggregation_status": agg, "tm_c": tm, "ms_identity_confirmed": _bool(r["values"].get("Q4")),
            "label_expressed": expressed, "label_soluble": soluble, "label_purified": purified if purified is not None else (False if pur_outcome in reporting.NEGATIVE else None),
            "expert_critical_filled": crit[0], "expert_critical_total": crit[1], "expert_score_suggested": r["suggested_score"],
            "expert_score": int(r["score"]) if r["score"] not in (None, "") else None, "not_applicable_s2": ";".join(r["not_applicable"]) or None,
            "recorded_on": ef.get("recorded_on"), "created_by_orcid": creator,
        })
        # Buffers of this record (expression lysis buffer, step buffers, final buffer, final pool buffers)
        owners = [("expression", e.get("uid"), "lysis_buffer", ef.get("lysis_buffer"))]
        if p:
            owners.append(("purification", p.get("uid"), "final_buffer_composition", pf.get("final_buffer_composition")))
            owners += [("operation", op.get("uid"), "buffer_composition", mf("operations", op["id"]).get("buffer_composition")) for op in steps if op]
            owners += [("pool", next((x.get("uid") for x in state["pools"] if x["id"] == i), None), "buffer_composition", mf("pools", i).get("buffer_composition"))
                       for i in r["final_pool_ids"]]
        for owner_type, owner_uid, fieldname, text in owners:
            if not text:
                continue
            try:
                parsed = parse_buffer(text)
            except ValueError:
                continue
            for comp in parsed["components"]:
                chem = chemicals.get(str(comp["identity"] or "").casefold(), {})
                buffer_rows.append({"owner_pid": pid(owner_uid, cid), "owner_type": owner_type, "field": fieldname, "ph": parsed["ph"],
                                    "role": comp["category"], "identity": comp["identity"], "concentration": comp["concentration"], "unit": comp["unit"],
                                    "chebi_id": chem.get("chebi_id"), "pubchem_cid": chem.get("pubchem_cid")})
    # de-duplicate buffer rows (a purification shared by records appears once)
    seen, unique_buffers = set(), []
    for b in buffer_rows:
        key = tuple(b.values())
        if key not in seen:
            seen.add(key)
            unique_buffers.append(b)

    contributor_rows = [{"person_pid": people[i]["uid"], "name": people[i]["display_name"], "orcid": people[i]["orcid"],
                         "orcid_url": people[i]["orcid_url"], "google_scholar_url": people[i]["google_scholar_url"],
                         "affiliation": people[i]["affiliation"], "ror_id": people[i]["ror_id"], "role": people[i]["role"]}
                        for i in sorted(contributors)]

    files: dict[str, bytes] = {
        "records.csv": _csv(COLUMNS["records"], record_rows),
        "constructs.csv": _csv(COLUMNS["constructs"], construct_rows),
        "purification_steps.csv": _csv(COLUMNS["purification_steps"], step_rows),
        "buffer_components.csv": _csv(COLUMNS["buffer_components"], unique_buffers),
        "contributors.csv": _csv(COLUMNS["contributors"], contributor_rows),
        "sequences_protein.fasta": _fasta(protein_fasta),
        "sequences_cds.fasta": _fasta(cds_fasta),
    }
    dictionary = [{"table": table, "column": name, "type": kind, "unit": unit or "", "expert_s2": s2 or "", "description": desc}
                  for table, cols in COLUMNS.items() for name, kind, unit, s2, desc in cols]
    dd_cols = [C("table", "string"), C("column", "string"), C("type", "string"), C("unit", "string"), C("expert_s2", "string"), C("description", "string")]
    files["data_dictionary.csv"] = _csv(dd_cols, dictionary)
    files["data_dictionary.json"] = json.dumps({"format": FORMAT, "format_version": FORMAT_VERSION,
                                                "types": {"string": "text", "number": "decimal number", "integer": "whole number",
                                                          "boolean": "true / false", "category": "one of a fixed set of values",
                                                          "ordinal": "ordered category", "date": "YYYY-MM-DD"},
                                                "missing_values": "empty cell = not recorded or not applicable; never zero",
                                                "columns": dictionary}, ensure_ascii=False, indent=2).encode("utf-8")
    files["README.txt"] = _readme(anonymise).encode("utf-8")
    counts = {"records": len(record_rows), "constructs": len(construct_rows), "purification_steps": len(step_rows),
              "buffer_components": len(unique_buffers), "contributors": len(contributor_rows),
              "negative_records": sum(1 for r in record_rows if r["label_expressed"] is False or r["label_soluble"] is False or r["label_purified"] is False)}
    export_uid = db.new_uid()
    created = db.utcnow()
    manifest = {"format": FORMAT, "format_version": FORMAT_VERSION, "export_id": f"urn:uuid:{export_uid}", "created_at": created,
                "software": {"name": "PurifyLog Professional", "version": db.APP_VERSION},
                "source_database": {"database_uid": settings.get("database_uid"), "lab_name": settings.get("lab_name") or None,
                                    "institution": settings.get("institution") or None, "institution_ror": settings.get("institution_ror") or None},
                "license": settings.get("export_license") or None, "anonymisation": anonymise,
                "anonymisation_note": {"confidential": "Constructs marked confidential: names, identifiers, sequences and calculated properties withheld; persistent IDs replaced by salted pseudonyms.",
                                       "all": "Every construct treated as confidential.", "none": "Nothing withheld. Share only inside the lab."}[anonymise],
                "expert_reference": {"doi": reporting.EXPERT["doi"], "s2_sha256": expert.S2["source_sha256"]},
                "counts": counts,
                "files": [{"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "description": FILE_DESCRIPTIONS.get(name, "")}
                          for name, data in files.items()]}
    files["manifest.json"] = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
    files["ro-crate-metadata.json"] = json.dumps(ro_crate(manifest, contributor_rows, settings), ensure_ascii=False, indent=2).encode("utf-8")
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return mem.getvalue(), manifest


def ro_crate(manifest: dict, contributors: list[dict], settings: dict) -> dict:
    """RO-Crate 1.1 metadata: the export as a Dataset with its files, authors (ORCID) and institution (ROR)."""
    graph = [{"@id": "ro-crate-metadata.json", "@type": "CreativeWork", "conformsTo": {"@id": "https://w3id.org/ro/crate/1.1"}, "about": {"@id": "./"}}]
    lab = settings.get("lab_name") or "PurifyLog database"
    org_id = None
    if settings.get("institution_ror"):
        org_id = identifiers.url("ror", settings["institution_ror"])
    elif settings.get("institution") or settings.get("lab_name"):
        org_id = "#institution"
    authors = []
    entities = []
    for p in contributors:
        pid = p["orcid_url"] or p["google_scholar_url"] or f"#person-{p['person_pid']}"
        person = {"@id": pid, "@type": "Person", "name": p["name"]}
        if p["orcid"]:
            person["identifier"] = p["orcid_url"]
        if p["ror_id"]:
            aff = identifiers.url("ror", p["ror_id"])
            person["affiliation"] = {"@id": aff}
            if aff != org_id and not any(e["@id"] == aff for e in entities):
                entities.append({"@id": aff, "@type": "Organization", "name": p["affiliation"] or p["ror_id"]})
        elif p["affiliation"]:
            person["affiliation"] = p["affiliation"]
        authors.append({"@id": pid})
        entities.append(person)
    files = [f for f in manifest["files"]]
    root = {"@id": "./", "@type": "Dataset", "name": f"{lab}: protein expression and purification records (PurifyLog export)",
            "description": (f"{manifest['counts']['records']} expression/purification records ({manifest['counts']['negative_records']} with a negative result) "
                            f"and {manifest['counts']['constructs']} constructs, structured following the EXPERT reporting guidelines. "
                            f"Anonymisation: {manifest['anonymisation']}."),
            "datePublished": manifest["created_at"], "identifier": manifest["export_id"],
            "keywords": ["protein expression", "protein purification", "EXPERT", "negative results", "machine learning"],
            "citation": {"@id": "https://doi.org/" + reporting.EXPERT["doi"]},
            "hasPart": [{"@id": f["path"]} for f in files] + [{"@id": "manifest.json"}]}
    if authors:
        root["author"] = authors
    if org_id:
        root["publisher"] = {"@id": org_id}
        if org_id.startswith("https://ror.org/"):
            entities.append({"@id": org_id, "@type": "Organization", "name": settings.get("institution") or lab, "identifier": org_id})
        else:
            entities.append({"@id": org_id, "@type": "Organization", "name": settings.get("institution") or lab})
    license_text = manifest.get("license")
    if license_text:
        lic_id = license_text if license_text.startswith("http") else f"https://spdx.org/licenses/{license_text}"
        root["license"] = {"@id": lic_id}
        entities.append({"@id": lic_id, "@type": "CreativeWork", "name": license_text})
    graph.append(root)
    formats = {".csv": "text/csv", ".json": "application/json", ".fasta": "text/x-fasta", ".txt": "text/plain"}
    for f in files + [{"path": "manifest.json", "description": FILE_DESCRIPTIONS["manifest.json"], "bytes": None}]:
        ext = "." + f["path"].rsplit(".", 1)[-1]
        entity = {"@id": f["path"], "@type": "File", "name": f["path"], "description": f.get("description") or "", "encodingFormat": formats.get(ext, "application/octet-stream")}
        if f.get("bytes") is not None:
            entity["contentSize"] = str(f["bytes"])
        graph.append(entity)
    graph.append({"@id": "https://doi.org/" + reporting.EXPERT["doi"], "@type": "ScholarlyArticle", "name": reporting.EXPERT["title"]})
    graph.append({"@id": "#purifylog", "@type": "SoftwareApplication", "name": "PurifyLog Professional", "version": manifest["software"]["version"]})
    graph.append({"@id": "#export", "@type": "CreateAction", "name": "PurifyLog ML export", "endTime": manifest["created_at"],
                  "instrument": {"@id": "#purifylog"}, "result": {"@id": "./"}})
    root["mentions"] = [{"@id": "#export"}]
    graph += entities
    return {"@context": "https://w3id.org/ro/crate/1.1/context", "@graph": graph}


def _readme(anonymise: str) -> str:
    return f"""PurifyLog ML export (format {FORMAT_VERSION})
==========================================

What is here
------------
records.csv              one row per expression x purification attempt, negative results included.
                         Join to constructs.csv on construct_pid.
constructs.csv           identifiers (UniProt, PDB, NCBI Taxonomy, Addgene...), calculated
                         properties (MW, pI, extinction coefficient, GRAVY) and sequences.
purification_steps.csv   EXPERT purification steps 1-3 of each record (join on record_pid).
buffer_components.csv    each buffer component: pH, role (BUFF/SALT/GLY/DET/RED/OTHER), identity,
                         concentration and unit (join on owner_pid).
contributors.csv         people who created or edited these records, with ORCID iDs.
sequences_*.fasta        protein and coding-DNA sequences; header starts with construct_pid.
data_dictionary.*        type, unit, allowed values and EXPERT S2 field of every column.
manifest.json            options used, counts, and SHA-256 of every file (check integrity).
ro-crate-metadata.json   machine-readable description (RO-Crate 1.1) for repositories.

Conventions
-----------
- UTF-8, comma-separated, first row = column names. Units are in the column names
  (_l, _ml, _c, _h, _mg_per_l, _percent) and in the data dictionary.
- Empty cell = not recorded or not applicable. Never read empty as zero.
- Booleans are true / false. total_expression is ordinal: none < low < medium < high.
- *_pid columns are persistent IDs (UUIDs) from the source database: stable across exports,
  so several exports can be merged and de-duplicated. Anonymised rows use salted pseudonyms.
- Yields are per litre of culture (cell-free: per litre of reaction volume).
- Labels (label_expressed, label_soluble, label_purified) are derived from the recorded outcome
  and expression level; check the outcome definitions of the lab before training on them.

Anonymisation: {anonymise}

Loading
-------
Python:  import pandas as pd
         records = pd.read_csv("records.csv")
         constructs = pd.read_csv("constructs.csv")
         data = records.merge(constructs, on="construct_pid", how="left", suffixes=("", "_construct"))
R:       records <- read.csv("records.csv", na.strings = "")

Reference: EXPERT reporting guidelines, doi:{reporting.EXPERT['doi']}
"""
