"""Versioned reporting metadata. This is a PurifyLog profile, not an EXPERT schema."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import db
import identifiers
from buffers import canonical_buffer, parse_buffer

try:  # science module: not part of every edition (see editions.py)
    import expert
    import quality
except ImportError:  # pragma: no cover - exercised in the Lab Manager package
    expert = quality = None
try:  # lab module: Lab Manager edition (and Organisation with lab management)
    import lab_ops
except ImportError:  # pragma: no cover - exercised in the Individual package
    lab_ops = None

PROFILE_VERSION = "PurifyLog-reporting-0.4.0"
EXPERT = {
    "doi": "10.1016/j.jbc.2026.113610",
    "url": "https://doi.org/10.1016/j.jbc.2026.113610",
    "title": "EXPERT: Capturing Protein Expression and Purification Metadata",
    "alignment": "main-article-and-supplementary-sheet-S2",
    "note": "Fields, importance levels and buffer notation follow EXPERT Supplementary Sheet S2 for E. coli, insect-cell, mammalian-cell and cell-free expression. Importance is guidance: missing fields never block saving. The suggested completeness score is a PurifyLog heuristic; it does not certify EXPERT conformity.",
    "s2_sha256": expert.S2["source_sha256"] if expert else None,
    "source_version": "Journal Pre-proof, accepted 22 September 2026, DOI 10.1016/j.jbc.2026.113610, with Supplementary Sheet S2",
}
ENTITIES = {
    "constructs": ("constructs", "internal_id"),
    "expressions": ("expression_batches", "expression_id"),
    "purifications": ("purifications", "purification_id"),
    "operations": ("operations", "operation_no"),
    "pools": ("pools", "pool_id"),
}
OUTCOMES = ["not_assessed", "success", "partial", "failure", "no_expression", "low_yield", "insoluble", "precipitated", "aggregated", "degraded"]
NEGATIVE = {"failure", "no_expression", "low_yield", "insoluble", "precipitated", "aggregated", "degraded"}


def field(key, label, kind="text", options=None, unit=None, minimum=None, maximum=None,
          expert=None, systems=None, group="Documentation", help=None, id_type=None, multiple=False):
    """A reporting field.

    expert:  EXPERT S2 identifier(s) the field supplies, e.g. "EB1" or "EI1/EM1".
    systems: expression systems where the field applies (None = all).
    group:   form section; help: short guidance shown under the input (S2 "what to capture").
    id_type: identifier scheme checked and normalised on save (see identifiers.py); multiple = list allowed.
    """
    return {"key": key, "label": label, "kind": kind, "options": options or [], "unit": unit,
            "minimum": minimum, "maximum": maximum, "expert": expert, "systems": systems,
            "group": group, "help": help, "id_type": id_type, "multiple": multiple}


CELLS = ["bacterial", "insect", "mammalian", "yeast", "plant", "other"]
EUK = ["insect", "mammalian"]
YESNO = ["yes", "no"]
SYSTEMS = ["bacterial", "insect", "mammalian", "cell_free", "yeast", "plant", "other"]

COMMON = [
    field("outcome", "Experimental outcome", "select", OUTCOMES, group="Outcome"),
    field("failure_reason", "Failure / partial outcome details", "textarea", group="Outcome"),
    field("outcome_threshold", "Local outcome definition / threshold", "textarea", group="Outcome",
          help="How success or failure was decided. Defaults can be set under EXPERT reporting → Outcome definitions."),
    field("recorded_by", "Recorded by"), field("recorded_on", "Observation date (YYYY-MM-DD)", "date"),
    field("protocol_reference", "Protocol / SOP / version"), field("evidence_reference", "Evidence file / reference"),
    field("provenance", "Data origin", "select", ["manual", "measured", "imported", "literature", "not_assessed"]),
    field("replicate_group", "Replicate group"), field("replicate_number", "Replicate number", "integer", minimum=1),
]
FIELDS = {
    "constructs": [
        field("gene_name", "Gene name (HGNC)", expert="T2", group="Target", help="e.g. CA2"),
        field("ncbi_taxonomy_id", "NCBI taxonomy identifier", expert="T3", group="Target", help="Species is taken from Source organism; add the NCBI taxid if known (e.g. 9606).", id_type="taxonomy"),
        field("uniprot_accession", "UniProt accession", expert="T4", group="Target", help="e.g. P00918 (the accession, not the entry name)", id_type="uniprot"),
        field("localisation", "Predicted protein localisation", "select", ["intracellular", "membrane-bound", "secreted", "periplasmic", "other"], expert="T5", group="Target"),
        field("pdb_ids", "PDB ID(s)", expert="T6", group="Target", help="Separate several IDs with commas.", id_type="pdb", multiple=True),
        field("ptms", "Post-translational modifications", "textarea", expert="T7", group="Target", help="Mapped PTMs, e.g. N-glycosylation at N123."),
        field("confidential", "Confidential target", "select", YESNO, group="Target",
              help="Yes = names, identifiers and sequences are withheld from anonymised EXPERT exports."),
        field("coding_dna_sequence", "Coding DNA incl. tags and stop codon", "dna", expert="C1", group="Construct",
              help="From start ATG to stop codon, exactly as used for expression (including codon optimisation)."),
        field("sequence_scope", "Amino-acid sequence above represents", "select", ["full_expressed", "mature", "unknown"], expert="C2", group="Construct",
              help="EXPERT C2 needs the full expressed sequence including tags (from start Met)."),
        field("transcript_sequence", "Transcript nucleotide sequence", "dna", expert="C3", group="Construct",
              help="From transcription start to the last transcribed nucleotide."),
        field("vector_sequence", "Full expression vector sequence", "dna", expert="C5", group="Construct",
              help="Nucleotide sequence of the entire expression vector."),
        field("annotated_sequence_reference", "Annotated sequence file (GenBank or equivalent)", expert="C6", group="Construct",
              help="File name, path or repository link."),
        field("addgene_id", "Addgene plasmid ID", group="Construct", help="If the plasmid is deposited at Addgene, e.g. 26094.", id_type="addgene"),
        field("sequence_accession", "Sequence database accession(s)", group="Construct",
              help="GenBank / ENA / RefSeq accession of the construct or insert, e.g. MN908947.3.", id_type="sequence", multiple=True),
        field("mutations", "Mutations", "textarea", group="Construct"),
        field("sequence_verified", "Sequence verified", "select", ["yes", "no", "not_assessed"], group="Construct",
              help="EXPERT notes published vector/insert sequences sometimes differ from what was used."),
    ],
    "expressions": [
        field("expression_system", "Expression system", "select", SYSTEMS, group="Expression set-up",
              help="Selects the EXPERT template: bacterial (E. coli), insect cells, mammalian cells or cell-free."),
        field("scale", "Scale", "select", ["small_scale_screen", "scale_up", "other"], group="Expression set-up",
              help="EXPERT asks for negative-outcome definitions separately for small-scale screens and scale-up."),
        field("medium_composition", "Medium composition", "textarea", expert="E2", systems=CELLS, group="Expression set-up"),
        field("vessel_type", "Growth container (type and volume)", expert="E7", systems=CELLS, group="Expression set-up", help="e.g. 2.5 L baffled flask, 1 ml 96-well block"),
        field("agitation_rpm", "Shaking", "number", unit="rpm", minimum=0, expert="E6", systems=CELLS, group="Expression set-up"),
        field("expression_additives", "Additives, co-factors or chaperones", "textarea", expert="E5", systems=CELLS, group="Expression set-up"),
        field("pre_induction_temperature_c", "Temperature before induction", "number", unit="°C", minimum=-273.15, expert="EB1", systems=["bacterial"], group="Induction"),
        field("induction_od600", "OD600 at induction", "number", minimum=0, expert="EB2", systems=["bacterial"], group="Induction"),
        field("inducer", "Inducer", expert="EB3", systems=["bacterial", "yeast", "plant", "other"], group="Induction", help="e.g. IPTG, autoinduction"),
        field("inducer_concentration", "Inducer concentration", "number", minimum=0, expert="EB3", systems=["bacterial", "yeast", "plant", "other"], group="Induction"),
        field("inducer_unit", "Inducer concentration unit", "select", ["mM", "µM", "mg/L", "µg/mL", "% w/v", "% v/v"], expert="EB3", systems=["bacterial", "yeast", "plant", "other"], group="Induction"),
        field("transfection_method", "Transfection method", "textarea", expert="EI1/EM1", systems=EUK, group="Transfection / infection",
              help="Reagent and DNA:reagent ratio, e.g. 1 part DNA : 3 parts PEI."),
        field("virus_generation", "Virus generation", "textarea", expert="EI2/EM2", systems=EUK, group="Transfection / infection",
              help="Passage used (P0, P1, P2…) and volume. For mammalian cells only if BacMam."),
        field("moi", "Multiplicity of infection (MOI)", "number", minimum=0, expert="EI3/EM3", systems=EUK, group="Transfection / infection"),
        field("cell_density_per_ml", "Cell density at transfection / infection", "number", unit="cells/mL", minimum=0, expert="EI4/EM5", systems=EUK, group="Transfection / infection"),
        field("stable_cell_line_method", "Stable cell line generation", "textarea", expert="EM4", systems=["mammalian"], group="Transfection / infection"),
        field("cf_template", "Template type and amount", expert="CFC1", systems=["cell_free"], group="Cell-free lysate",
              help="Linearised plasmid or PCR fragment, amount added."),
        field("cf_lysate_manufacturer", "Lysate source", expert="CFL2", systems=["cell_free"], group="Cell-free lysate", help="In-house or commercial (name)."),
        field("cf_lysate_preparation", "Lysate preparation method", expert="CFL3", systems=["cell_free"], group="Cell-free lysate", help="e.g. French press, sonication."),
        field("cf_lysate_buffer", "Lysate buffer", "textarea", expert="CFL4", systems=["cell_free"], group="Cell-free lysate",
              help="e.g. glutamate- or acetate-based; EXPERT buffer notation preferred."),
        field("cf_reaction_type", "Reaction type", "select", ["batch", "continuous_exchange"], expert="CFE1", systems=["cell_free"], group="Cell-free reaction"),
        field("cell_free_reaction_ml", "Reaction volume", "number", unit="mL", minimum=0, expert="CFE11", systems=["cell_free"], group="Cell-free reaction"),
        field("cf_energy", "Energy substrates", expert="CFE2", systems=["cell_free"], group="Cell-free reaction", help="e.g. PEP, creatine phosphate"),
        field("cf_nucleotides", "Nucleotides", expert="CFE3", systems=["cell_free"], group="Cell-free reaction", help="mM ATP, GTP, CTP, UTP"),
        field("cf_magnesium", "Magnesium (type, concentration)", expert="CFE4", systems=["cell_free"], group="Cell-free reaction"),
        field("cf_potassium", "Potassium (type, concentration)", expert="CFE5", systems=["cell_free"], group="Cell-free reaction"),
        field("cf_amino_acids", "Amino acids", expert="CFE6", systems=["cell_free"], group="Cell-free reaction"),
        field("cf_isotope_labeling", "Isotope labelling", expert="CFE7", systems=["cell_free"], group="Cell-free reaction"),
        field("cf_chaperones", "Chaperones", expert="CFE8", systems=["cell_free"], group="Cell-free reaction"),
        field("cf_disulfide_isomerases", "Disulfide isomerases", expert="CFE9", systems=["cell_free"], group="Cell-free reaction"),
        field("cf_supplements", "Additional supplements", expert="CFE10", systems=["cell_free"], group="Cell-free reaction"),
        field("cf_redox", "Redox system", expert="CFE14", systems=["cell_free"], group="Cell-free reaction", help="e.g. DTT, GSSG/GSH"),
        field("cf_stabilizer", "Stabiliser", expert="CFE15", systems=["cell_free"], group="Cell-free reaction", help="e.g. PEG, protease/RNase inhibitors"),
        field("post_induction_h", "Expression / reaction time", "number", unit="h", minimum=0, expert="E8/CFE13", group="Expression set-up"),
        field("lysis_method", "Lysis method", expert="E10", systems=CELLS, group="Expression result",
              help="Leave blank to use the first Cell lysis operation of the purification."),
        field("lysis_buffer", "Lysis buffer", "buffer", expert="E11", systems=CELLS, group="Expression result"),
        field("expression_assay", "Expression / solubility assay", "textarea", expert="E12", group="Expression result",
              help="How the result below was obtained, e.g. band intensity on SDS-PAGE of the cleared lysate."),
        field("total_expression", "Soluble expression level", "select", ["high", "medium", "low", "none"], expert="E13", group="Expression result"),
        field("soluble_fraction_percent", "Measured soluble fraction", "number", unit="%", minimum=0, maximum=100, group="Expression result"),
        field("complex_strategy", "Complex formation method", "select", ["single_protein", "polycistronic", "coexpression", "separately_purified"], expert="CX3", group="Complex"),
        field("complex_attempt_id", "Complex attempt ID", expert="CX1", group="Complex",
              help="Same ID for all components produced under the same conditions; new ID when conditions change."),
        field("complex_name", "Complex name", expert="CX2", group="Complex", help="e.g. RNA polymerase II"),
        field("complex_component", "Component name", group="Complex"),
        field("expert_completeness_score", "EXPERT completeness score (1–10)", "integer", minimum=1, maximum=10, expert="O2", group="Documentation",
              help="Assigned by the depositor and curator. PurifyLog suggests a value from the fields filled in."),
    ],
    "purifications": [
        field("purified", "Purified?", "select", YESNO, expert="P4", group="Purification result"),
        field("purification_outcome_method", "How 'purified' was decided", expert="P3", group="Purification result",
              help="e.g. manual categorisation of SDS-PAGE band"),
        field("right_size", "Protein at the expected size?", "select", YESNO, expert="P5", group="Purification result"),
        field("yield_method", "Yield determination method (step 1)", expert="P6", group="Yield",
              help="e.g. A280 with calculated extinction coefficient; densitometry"),
        field("step1_yield_mg_per_l", "Step 1 yield (manual)", "number", unit="mg/L", minimum=0, expert="P7", group="Yield",
              help="Leave blank to calculate from the step's output mass and culture volume."),
        field("step2_yield_method", "Yield determination method (step 2)", expert="P9", group="Yield"),
        field("step2_yield_mg_per_l", "Step 2 yield (manual)", "number", unit="mg/L", minimum=0, expert="P10", group="Yield"),
        field("step3_yield_method", "Yield determination method (step 3)", expert="P12", group="Yield"),
        field("step3_yield_mg_per_l", "Step 3 yield (manual)", "number", unit="mg/L", minimum=0, expert="P13", group="Yield"),
        field("tag_removal", "Tag removal step", expert="P14", group="Purification result", help="e.g. TEV protease overnight at 4 °C"),
        field("final_buffer_composition", "Final protein buffer", "buffer", expert="P15", group="Purification result"),
        field("temperature_c", "Process temperature", "number", unit="°C", minimum=-273.15, group="Purification result"),
    ],
    "operations": [
        field("purification_step", "EXPERT purification step", "select", ["1", "2", "3", "not_a_purification_step"], group="EXPERT",
              help="Blank = automatic: chromatography and other separation steps are numbered in order."),
        field("buffer_composition", "Process buffer (EXPERT notation)", "buffer", expert="P2", group="EXPERT"),
        field("ph_temperature_c", "pH measurement temperature", "number", unit="°C", minimum=-273.15, group="EXPERT"),
        field("input_target_mass_mg", "Input target protein mass (measured)", "number", unit="mg", minimum=0, group="Yield"),
        field("output_target_mass_mg", "Output target protein mass (measured)", "number", unit="mg", minimum=0, group="Yield",
              help="Used to calculate the step yield (mg per L of culture)."),
        field("measurement_method", "Mass / concentration measurement method", "textarea", group="Yield"),
    ],
    "pools": [
        field("sample_role", "Pool reporting role", "select", ["intermediate", "final", "qc", "discarded"], group="Role",
              help="Mark the final product pool(s) so yield and quality are reported."),
        field("purity_percent", "Purity", "number", unit="%", minimum=0, maximum=100, expert="Q1", group="Quality"),
        field("purity_method", "Purity method", expert="Q1", group="Quality", help="e.g. SDS-PAGE densitometry"),
        field("purity_assessed_after_step", "Purity assessed after step", expert="Q1", group="Quality"),
        field("aggregation_status", "Aggregation status", "select", ["monodisperse", "broad", "multimeric", "aggregated"], expert="Q2", group="Quality"),
        field("oligomeric_state", "Measured oligomeric state", group="Quality"),
        field("aggregation_percent", "Measured aggregation", "number", unit="%", minimum=0, maximum=100, group="Quality"),
        field("tm_c", "Thermal unfolding Tm", "number", unit="°C", minimum=-50, maximum=150, expert="Q3", group="Quality"),
        field("stability_method", "Stability method", expert="Q3", group="Quality", help="e.g. DSF / TSA / nanoDSF"),
        field("ms_identity_confirmed", "Identity / size confirmed by mass spec?", "select", YESNO, expert="Q4", group="Quality"),
        field("identity_method", "Identity method", group="Quality"),
        field("identity_result", "Identity result", "select", ["confirmed", "failed", "not_assessed"], group="Quality"),
        field("functional_assay", "Functional assay (beyond EXPERT)", group="Function"),
        field("functional_result", "Functional result", "textarea", group="Function"),
        field("concentration_method", "Concentration method", group="Storage", help="e.g. A280, Bradford, BCA; give the extinction coefficient used."),
        field("buffer_composition", "Sample buffer (EXPERT notation)", "buffer", group="Storage"),
        field("storage_temperature_c", "Storage temperature", "number", unit="°C", minimum=-273.15, group="Storage"),
        field("freeze_thaw_cycles", "Freeze / thaw cycles", "integer", minimum=0, group="Storage"),
    ],
}
ALL_FIELDS = {f["key"]: f for f in COMMON + [f for fs in FIELDS.values() for f in fs]}
IMPORT_COLUMNS = ["entity_type", "record_id", "record_code", "expected_revision"] + list(ALL_FIELDS)


STAGES = ["small_scale_screen", "scale_up", "purification", "quality_control"]
# Starting points taken from the examples in the EXPERT article ("Define and
# Standardise Negative Data"). Each lab should replace them with its own thresholds.
DEFAULT_OUTCOME_DEFINITIONS = [
    ("small_scale_screen", "no_expression", "SDS-PAGE of cleared lysate / affinity eluate", "No band at the expected size. Example from EXPERT; replace with your lab's threshold."),
    ("small_scale_screen", "low_yield", "SDS-PAGE of affinity eluate", "Weak band, or target not distinguishable from background contamination. Example from EXPERT; replace with your lab's threshold."),
    ("scale_up", "low_yield", "Final yield", "Below the amount needed for the intended use (state mg/L). Example; replace with your lab's threshold."),
    ("purification", "aggregated", "Size-exclusion chromatography", "Main peak in the void volume. Example from EXPERT; replace with your lab's threshold."),
    ("purification", "degraded", "SDS-PAGE or mass spectrometry", "Lower-mass species or truncated mass. Example from EXPERT; replace with your lab's threshold."),
    ("quality_control", "success", "Purity and monodispersity", "State the minimum purity (%) and SEC/DLS criterion your lab accepts."),
]


def outcome_definitions():
    with db.connect() as con:
        return [dict(r) for r in con.execute("SELECT id,stage,outcome,readout,definition FROM outcome_definitions ORDER BY sort_order,id")]


def save_outcome_definitions(payload):
    items = payload.get("items")
    if not isinstance(items, list) or len(items) > 200:
        raise ValueError("items must be a list of up to 200 definitions")
    clean = []
    for i, d in enumerate(items, 1):
        if not isinstance(d, dict):
            raise ValueError(f"Definition {i} must be an object")
        stage, outcome = str(d.get("stage") or "").strip(), str(d.get("outcome") or "").strip()
        definition = str(d.get("definition") or "").strip()
        if not any([stage, outcome, definition, str(d.get("readout") or "").strip()]):
            continue
        if stage not in STAGES:
            raise ValueError(f"Definition {i}: stage must be one of {', '.join(STAGES)}")
        if outcome not in OUTCOMES:
            raise ValueError(f"Definition {i}: outcome must be one of {', '.join(OUTCOMES)}")
        if not definition:
            raise ValueError(f"Definition {i}: write the definition or threshold")
        clean.append((stage, outcome, str(d.get("readout") or "").strip()[:500], definition[:4000]))
    with db.transaction() as con:
        con.execute("DELETE FROM outcome_definitions")
        now = db.utcnow()
        con.executemany("INSERT INTO outcome_definitions(stage,outcome,readout,definition,sort_order,updated_at) VALUES(?,?,?,?,?,?)",
                        [(*d, i, now) for i, d in enumerate(clean)])
    return {"items": outcome_definitions()}


# Tables whose changes are kept in audit_events (with the person who made them).
AUDITED_TABLES = ["constructs", "expression_batches", "purifications", "operations", "pools", "plates", "physical_samples",
                  "reporting_metadata", "people", "equipment_instances", "column_instances", "maintenance_events",
                  "protocols", "purification_plans"]


class RevisionConflict(ValueError):
    pass


def init_reporting():
    """Add tables and triggers without rewriting historical scientific records."""
    with db.connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS reporting_metadata (
          entity_type TEXT NOT NULL, record_id INTEGER NOT NULL, revision INTEGER NOT NULL,
          fields_json TEXT NOT NULL, updated_at TEXT NOT NULL,
          PRIMARY KEY(entity_type,record_id));
        CREATE TABLE IF NOT EXISTS audit_events (
          id INTEGER PRIMARY KEY, event_at TEXT NOT NULL, table_name TEXT NOT NULL,
          record_id INTEGER NOT NULL, action TEXT NOT NULL,
          old_json TEXT, new_json TEXT, actor_person_id INTEGER);
        CREATE INDEX IF NOT EXISTS audit_by_record ON audit_events(table_name,record_id,id);
        CREATE TABLE IF NOT EXISTS outcome_definitions (
          id INTEGER PRIMARY KEY, stage TEXT NOT NULL, outcome TEXT NOT NULL, readout TEXT,
          definition TEXT NOT NULL, sort_order INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL);
        """)
        if not con.execute("SELECT 1 FROM outcome_definitions LIMIT 1").fetchone():
            now = db.utcnow()
            con.executemany("INSERT INTO outcome_definitions(stage,outcome,readout,definition,sort_order,updated_at) VALUES(?,?,?,?,?,?)",
                            [(*d, i, now) for i, d in enumerate(DEFAULT_OUTCOME_DEFINITIONS)])
        if "actor_person_id" not in {x[1] for x in con.execute("PRAGMA table_info(audit_events)")}:
            con.execute("ALTER TABLE audit_events ADD COLUMN actor_person_id INTEGER")
        for table in AUDITED_TABLES:
            cols = [x[1] for x in con.execute(f'PRAGMA table_info("{table}")')]
            def snapshot(prefix):
                return "json_object(" + ",".join(f"'{c}',{prefix}.\"{c}\"" for c in cols) + ")"
            pk = "record_id" if table == "reporting_metadata" else "id"
            for action in ["INSERT", "UPDATE", "DELETE"]:
                old = snapshot("OLD") if action != "INSERT" else "NULL"
                new = snapshot("NEW") if action != "DELETE" else "NULL"
                prefix = "OLD" if action == "DELETE" else "NEW"
                table_name = f"'{table}:' || {prefix}.entity_type" if table == "reporting_metadata" else f"'{table}'"
                # Assigning a persistent ID to an old row (NULL -> uid) is not an edit.
                when = " WHEN OLD.uid IS NOT NULL" if action == "UPDATE" and "uid" in cols else ""
                name = f"audit_{table}_{action.lower()}"
                sql = (f'CREATE TRIGGER "{name}" AFTER {action} ON "{table}"{when} BEGIN '
                       f"INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) "
                       f"VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),{table_name},{prefix}.\"{pk}\",'{action.lower()}',{old},{new},"
                       f"(SELECT person_id FROM session_actor WHERE id=1)); END")
                current = con.execute("SELECT sql FROM sqlite_master WHERE type='trigger' AND name=?", (name,)).fetchone()
                if current and current[0] == sql:
                    continue
                # Rebuilt when the table gained columns or the trigger predates v0.4 (no actor).
                con.execute(f'DROP TRIGGER IF EXISTS "{name}"')
                con.execute(sql)
        for entity, (table, _) in ENTITIES.items():
            con.execute(f'''CREATE TRIGGER IF NOT EXISTS cleanup_reporting_{entity}
              AFTER DELETE ON "{table}" BEGIN
              DELETE FROM reporting_metadata WHERE entity_type='{entity}' AND record_id=OLD.id; END''')


def validate_fields(entity, values):
    if entity not in ENTITIES:
        raise ValueError("Unknown reporting entity")
    if not isinstance(values, dict):
        raise ValueError("Reporting fields must be an object")
    schema = {f["key"]: f for f in COMMON + FIELDS[entity]}
    unknown = set(values) - set(schema)
    if unknown:
        raise ValueError("Fields do not apply to this entity: " + ", ".join(sorted(unknown)))
    clean = {}
    for key, value in values.items():
        if value is None or value == "":
            continue
        f = schema[key]
        if f["kind"] in ("number", "integer"):
            if isinstance(value, bool):
                raise ValueError(f"{key} must be numeric")
            try:
                value = float(value)
            except (TypeError, ValueError):
                raise ValueError(f"{key} must be numeric")
            if not math.isfinite(value) or (f["minimum"] is not None and value < f["minimum"]) or (f["maximum"] is not None and value > f["maximum"]):
                raise ValueError(f"{key} is outside its allowed range")
            if f["kind"] == "integer":
                if not value.is_integer():
                    raise ValueError(f"{key} must be an integer")
                value = int(value)
        else:
            if not isinstance(value, str):
                raise ValueError(f"{key} must be text")
            value = value.strip()
            if not value:
                continue
            if len(value) > 32000:
                raise ValueError(f"{key} exceeds 32000 characters")
            if f["kind"] == "select" and value not in f["options"]:
                raise ValueError(f"{key}: choose one of {', '.join(f['options'])}")
            if f.get("id_type"):
                try:
                    value = identifiers.normalize_list(f["id_type"], value) if f.get("multiple") else identifiers.normalize(f["id_type"], value)
                except ValueError as e:
                    raise ValueError(f"{f['label']}: {e}")
            if f["kind"] == "date":
                if len(value) != 10:
                    raise ValueError("Use YYYY-MM-DD for observation dates")
                date.fromisoformat(value)
            elif f["kind"] == "buffer":
                value = canonical_buffer(value)
            elif f["kind"] == "dna":
                value = "".join(value.upper().split())
                if not value or set(value) - set("ACGTRYSWKMBDHVN"):
                    raise ValueError("Coding DNA accepts IUPAC nucleotide symbols and whitespace only")
        clean[key] = value
    if "inducer_concentration" in clean and not clean.get("inducer_unit"):
        raise ValueError("Inducer concentration requires a unit")
    return clean


def _save(con, entity, record_id, fields, expected_revision):
    if entity not in ENTITIES:
        raise ValueError("Unknown reporting entity")
    table = ENTITIES[entity][0]
    if not con.execute(f'SELECT 1 FROM "{table}" WHERE id=?', (record_id,)).fetchone():
        raise ValueError(f"{entity} record {record_id} does not exist")
    row = con.execute("SELECT revision FROM reporting_metadata WHERE entity_type=? AND record_id=?", (entity, record_id)).fetchone()
    revision = row[0] if row else 0
    if isinstance(expected_revision, bool) or expected_revision is None or float(expected_revision) != revision:
        raise RevisionConflict(f"Record changed. Expected revision {expected_revision}; current revision {revision}. Refresh or export again.")
    con.execute("""INSERT INTO reporting_metadata VALUES(?,?,?,?,?)
      ON CONFLICT(entity_type,record_id) DO UPDATE SET revision=excluded.revision,
      fields_json=excluded.fields_json,updated_at=excluded.updated_at""",
      (entity, record_id, revision + 1, json.dumps(fields, ensure_ascii=False, allow_nan=False), db.utcnow()))
    return {"entity_type": entity, "record_id": record_id, "revision": revision + 1, "fields": fields}


def save_metadata(payload):
    entity = payload.get("entity_type")
    fields = validate_fields(entity, payload.get("fields"))
    with db.transaction() as con:
        return _save(con, entity, int(payload.get("record_id") or 0), fields, payload.get("expected_revision"))


def metadata_map():
    with db.connect() as con:
        return {f'{r["entity_type"]}:{r["record_id"]}': {"revision": r["revision"], "fields": json.loads(r["fields_json"]), "updated_at": r["updated_at"]}
                for r in con.execute("SELECT * FROM reporting_metadata")}


def record_code(entity, record):
    if entity == "operations":
        return f'{record["purification_id"]}/OP{record["operation_no"]}'
    return str(record[ENTITIES[entity][1]])


def present(value):
    return value is not None and value != "" and value != []


def checked_number(value, minimum=0):
    if isinstance(value, bool) or value in (None, ""):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and v >= minimum else None


def purification_yield(purification, state, metadata):
    selected = [p for p in state["pools"] if p["purification_id"] == purification["id"] and
                metadata.get(f'pools:{p["id"]}', {}).get("fields", {}).get("sample_role") == "final"]
    if not selected:
        return {"mass_mg": None, "mg_per_l": None, "issue": "Mark the final output pool(s) to calculate yield."}
    allp = {p["id"]: p for p in state["pools"]}
    ids = {p["id"] for p in selected}
    for pool in selected:
        visited = {pool["id"]}
        parent = pool.get("parent_pool_id")
        while parent:
            if parent in visited:
                return {"mass_mg": None, "mg_per_l": None, "issue": "Pool lineage contains a cycle."}
            if parent in ids:
                return {"mass_mg": None, "mg_per_l": None, "issue": "A final pool and its descendant are both selected. Choose one level to avoid counting twice."}
            visited.add(parent)
            parent = allp.get(parent, {}).get("parent_pool_id")
    masses = []
    for p in selected:
        v, c = checked_number(p.get("volume_ml")), checked_number(p.get("concentration_mg_ml"))
        if v is None or c is None:
            return {"mass_mg": None, "mg_per_l": None, "issue": "A final pool lacks valid volume or concentration."}
        masses.append(v * c)
    mass = sum(masses)
    expression = next((e for e in state["expressions"] if e["id"] == purification["expression_batch_id"]), {})
    volume = checked_number(expression.get("culture_volume_l"))
    return {"mass_mg": mass, "mg_per_l": mass / volume if volume and volume > 0 else None,
            "issue": None if volume and volume > 0 else "No positive culture volume recorded; mg/L is unavailable."}


def invalid_identifiers(entity, fields):
    """Stored identifiers that fail the format check (e.g. typed before v0.4 added validation)."""
    out = []
    for spec in FIELDS.get(entity, []):
        value = fields.get(spec["key"])
        if not spec.get("id_type") or not present(value):
            continue
        items = identifiers.split_list(value) if spec.get("multiple") else [value]
        bad = [str(v) for v in items if not identifiers.check(spec["id_type"], v)[0]]
        if bad:
            out.append({"key": spec["key"], "label": spec["label"], "values": bad,
                        "message": identifiers.check(spec["id_type"], bad[0])[1]})
    return out


def reporting_payload(state=None):
    state = state or db.state_payload()
    meta = metadata_map()
    records = []
    for entity in ENTITIES:
        for r in state[entity]:
            m = meta.get(f'{entity}:{r["id"]}', {"revision": 0, "fields": {}})
            f = m["fields"]
            checks = [("Recorded by", f.get("recorded_by")), ("Observation date", f.get("recorded_on")), ("Protocol reference", f.get("protocol_reference"))]
            if entity != "constructs":
                checks += [("Outcome assessed", f.get("outcome") not in (None, "", "not_assessed"))]
                if f.get("outcome") in NEGATIVE or f.get("outcome") == "partial":
                    checks += [("Failure / partial outcome details", f.get("failure_reason"))]
            if entity == "constructs":
                checks += [("Coding DNA including tags (C1)", f.get("coding_dna_sequence")), ("Full expressed amino-acid sequence including tags (C2)", r.get("sequence") if f.get("sequence_scope") == "full_expressed" else None), ("Source organism", r.get("source_organism")), ("Vector", r.get("vector_backbone")),
                           ("Sequence scope", f.get("sequence_scope") not in (None, "", "unknown"))]
            elif entity == "expressions":
                checks += [("Expression system", f.get("expression_system")), ("Host / extract source (E1)", r.get("host")), ("Medium (E2)", r.get("medium")), ("Medium composition (E2)", f.get("medium_composition")),
                           ("Expression assay", f.get("expression_assay"))]
                if f.get("expression_system") == "bacterial":
                    checks += [("Pre-induction temperature (EB1)", f.get("pre_induction_temperature_c"))]
                if f.get("complex_strategy") in ("polycistronic", "coexpression", "separately_purified"):
                    checks += [("Complex production attempt ID", f.get("complex_attempt_id")), ("Complex component name", f.get("complex_component"))]
                if f.get("expression_system") == "cell_free":
                    checks += [("Positive reaction volume (mL)", (checked_number(f.get("cell_free_reaction_ml")) or 0) > 0)]
                else:
                    checks += [("Positive culture volume (L)", (checked_number(r.get("culture_volume_l")) or 0) > 0), ("Temperature", r.get("temperature_c"))]
            elif entity == "purifications":
                checks += [("Purification date", r.get("purification_date")), ("Starting material", r.get("starting_material")), ("Workflow", r.get("workflow_summary"))]
                if f.get("outcome") in ("success", "partial"):
                    checks += [("Final buffer composition and pH", f.get("final_buffer_composition"))]
            elif entity == "operations":
                checks += [("Operation type", r.get("operation_type"))]
                if r.get("operation_type") in ("Cell lysis", "FPLC chromatography", "FPLC / chromatography", "FPLC", "Chromatography", "Buffer exchange", "Buffer exchange / dialysis"):
                    checks += [("Buffer composition and pH", f.get("buffer_composition"))]
            elif entity == "pools":
                checks += [("Pool role", f.get("sample_role")), ("Volume", checked_number(r.get("volume_ml"))), ("Concentration", checked_number(r.get("concentration_mg_ml")))]
                if f.get("sample_role") == "final" and f.get("outcome") not in NEGATIVE:
                    checks += [("Purity (Q1)", f.get("purity_percent")), ("Purity method", f.get("purity_method")), ("Purity assessed after step", f.get("purity_assessed_after_step")), ("Concentration method", f.get("concentration_method")),
                               ("Buffer composition and pH", f.get("buffer_composition")), ("Storage temperature", f.get("storage_temperature_c"))]
            missing = [label for label, value in checks if value is False or not present(value)]
            records.append({"entity_type": entity, "record_id": r["id"], "record_code": record_code(entity, r), "uid": r.get("uid"),
                "name": r.get("target_name") or r.get("label") or r.get("operation_type") or r.get("host") or r.get("workflow_summary") or "",
                "revision": m["revision"], "fields": f, "missing": missing, "complete": len(checks) - len(missing), "total": len(checks),
                "invalid_identifiers": invalid_identifiers(entity, f)})
    yields = [{"purification_id": p["id"], "record_code": p["purification_id"], **purification_yield(p, state, meta)} for p in state["purifications"]]
    expert_records = expert.build_records(state, meta) if expert else []
    issues = (quality.checks(state, records, yields, meta) + quality.expert_notes(expert_records)) if quality else []
    if lab_ops:
        issues += lab_ops.position_issues(state)
    return {"profile_version": PROFILE_VERSION, "expert": EXPERT, "common_fields": COMMON, "entity_fields": FIELDS,
            "expert_records": expert_records, "expert_summary": expert.summary(expert_records) if expert else {},
            "s2": {k: v["fields"] for k, v in expert.S2["systems"].items()} if expert else {},
            "system_labels": expert.SYSTEM_LABELS if expert else {},
            "outcome_definitions": outcome_definitions(), "stages": STAGES, "outcomes": OUTCOMES,
            "identifier_types": identifiers.describe(), "quality": issues,
            "records": records, "yields": yields, "stats": {"records": len(records), "complete": sum(not r["missing"] for r in records),
            "negative_outcomes": sum(r["fields"].get("outcome") in NEGATIVE for r in records)}}


def csv_bytes(rows):
    """UTF-8 BOM and formula-neutral text for Excel. No missing-to-zero conversion."""
    buf = io.StringIO(newline="")
    writer = csv.writer(buf)
    for row in rows:
        writer.writerow([("'" + v) if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v for v in row])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def reporting_rows(payload=None):
    payload = payload or reporting_payload()
    return [IMPORT_COLUMNS] + [[r["entity_type"], r["record_id"], r["record_code"], r["revision"]] +
                              [r["fields"].get(k) for k in ALL_FIELDS] for r in payload["records"]]


def prepare_import(rows):
    """Validate every row before writing anything. Blanks replace existing fields."""
    if not rows or not rows[0]:
        raise ValueError("The Reporting sheet is empty")
    headers = [str(h or "").strip() for h in rows[0]]
    if len(set(headers)) != len(headers) or set(headers) - set(IMPORT_COLUMNS):
        raise ValueError("Reporting headers contain duplicates or unknown fields")
    if not {"entity_type", "record_id", "expected_revision"}.issubset(headers):
        raise ValueError("Missing entity_type, record_id or expected_revision header")
    current = {(r["entity_type"], r["record_id"]): r for r in reporting_payload()["records"]}
    seen, changes, errors = set(), [], []
    for no, row in enumerate(rows[1:], 2):
        if not any(v not in (None, "") for v in row):
            continue
        try:
            x = dict(zip(headers, row))
            if isinstance(x.get("recorded_on"), (int, float)) and not isinstance(x["recorded_on"], bool):
                x["recorded_on"] = (date(1899, 12, 30) + timedelta(days=x["recorded_on"])).isoformat()
            entity = x.get("entity_type")
            raw_id = x.get("record_id")
            if isinstance(raw_id, bool) or float(raw_id) != int(float(raw_id)):
                raise ValueError("record_id must be an integer")
            rid = int(float(raw_id))
            key = (entity, rid)
            if key in seen:
                raise ValueError("Duplicate reporting record")
            seen.add(key)
            existing = current.get(key)
            if not existing:
                raise ValueError("Record does not exist in this database")
            if present(x.get("record_code")) and str(x["record_code"]) != existing["record_code"]:
                raise ValueError("record_code does not match this database")
            rv = x.get("expected_revision")
            if isinstance(rv, bool) or float(rv) != int(float(rv)) or int(float(rv)) != existing["revision"]:
                raise RevisionConflict("Revision changed. Export this database again.")
            values = {k: v for k, v in x.items() if k in ALL_FIELDS and present(v)}
            fields = validate_fields(entity, values)
            if fields != existing["fields"]:
                changes.append({"row": no, "entity_type": entity, "record_id": rid, "record_code": existing["record_code"], "expected_revision": existing["revision"],
                                "before": existing["fields"], "fields": fields})
        except (ValueError, TypeError, OverflowError) as e:
            errors.append({"row": no, "error": str(e)})
    return {"changes": changes, "errors": errors, "can_apply": not errors, "profile_version": PROFILE_VERSION}


def apply_import(rows):
    plan = prepare_import(rows)
    if plan["errors"]:
        raise ValueError("Import rejected: " + "; ".join(f'row {e["row"]}: {e["error"]}' for e in plan["errors"][:8]))
    # BEGIN IMMEDIATE plus revision rechecks gives all-or-nothing behavior.
    with db.atomic() as con:
        for change in plan["changes"]:
            _save(con, change["entity_type"], change["record_id"], change["fields"], change["expected_revision"])
    return {"updated": len(plan["changes"])}


HISTORY_TABLES = {"constructs": "constructs", "expressions": "expression_batches", "purifications": "purifications",
                  "operations": "operations", "pools": "pools", "plates": "plates"}
_HISTORY_SKIP = {"updated_at", "created_at", "id", "uid", "details_json", "sequence_length"}


def _short(value, limit=140):
    if value is None or value == "":
        return None
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit - 1] + "…"


def record_history(entity, record_id, limit=200):
    """Changes to one record and to its EXPERT details, newest first, with the person who made them."""
    table = HISTORY_TABLES.get(entity)
    if not table:
        raise ValueError("History is available for constructs, expressions, purifications, operations, pools and plates")
    labels = {f["key"]: f["label"] for f in COMMON + FIELDS.get(entity, [])}
    with db.connect() as con:
        rows = con.execute(
            """SELECT a.*, p.display_name AS actor_name, p.orcid AS actor_orcid FROM audit_events a
               LEFT JOIN people p ON p.id=a.actor_person_id
               WHERE a.record_id=? AND a.table_name IN (?, ?) ORDER BY a.id DESC LIMIT ?""",
            (int(record_id), table, f"reporting_metadata:{entity}", min(max(int(limit), 1), 1000))).fetchall()
    out = []
    for r in rows:
        old, new = json.loads(r["old_json"] or "null") or {}, json.loads(r["new_json"] or "null") or {}
        metadata = r["table_name"].startswith("reporting_metadata:")
        if metadata:
            old, new = json.loads(old.get("fields_json") or "{}"), json.loads(new.get("fields_json") or "{}")
        changes = []
        for key in sorted(set(old) | set(new)):
            if key in _HISTORY_SKIP or (not metadata and key.endswith("_id") and key not in ("internal_id", "expression_id", "purification_id", "pool_id", "plate_id")):
                continue
            a, b = old.get(key), new.get(key)
            if a == b or (a in (None, "") and b in (None, "")):
                continue
            changes.append({"field": key, "label": labels.get(key) if metadata else key.replace("_", " "),
                            "before": _short(a), "after": _short(b)})
        if r["action"] == "update" and not changes:
            continue
        out.append({"event_at": r["event_at"], "action": r["action"], "part": "EXPERT details" if metadata else "record",
                    "actor_name": r["actor_name"], "actor_orcid": r["actor_orcid"],
                    "changes": changes if r["action"] == "update" or metadata else []})
    return out


def audit_payload(limit=100):
    with db.connect() as con:
        return [dict(r) for r in con.execute(
            """SELECT a.*, p.display_name AS actor_name, p.orcid AS actor_orcid FROM audit_events a
               LEFT JOIN people p ON p.id=a.actor_person_id ORDER BY a.id DESC LIMIT ?""", (min(max(int(limit), 1), 500),))]


def consistent_database_bytes():
    # sqlite3 backup() captures a committed snapshot even under WAL/concurrent writes.
    import tempfile
    with tempfile.TemporaryDirectory(prefix="purifylog_backup_") as tmp:
        path = Path(tmp) / "purifylog.sqlite"
        target = sqlite3.connect(path)
        try:
            with db.connect() as source:
                source.backup(target)
        finally:
            target.close()  # close before reading and before the folder is removed (Windows locks open files)
        return path.read_bytes()


def export_payload():
    result = db.export_payload()
    result["reporting_profile"] = PROFILE_VERSION
    result["reporting_metadata"] = metadata_map()
    result["outcome_definitions"] = outcome_definitions()
    result["expert_reference"] = EXPERT
    result["audit_events"] = audit_payload(500)
    result["audit_export_note"] = "Latest 500 audit events. A full SQLite backup retains the complete history."
    import experiment_report
    import protocols
    result["experiment_reports"] = experiment_report.export_rows()
    result["planning"] = protocols.export_rows()
    return result


def expert_mapping_rows():
    """Every S2 identifier, its importance per template and where PurifyLog captures it."""
    labels = {f["key"]: f["label"] for fs in FIELDS.values() for f in fs}
    order, info = [], {}
    for system, spec in expert.S2["systems"].items():
        for f in spec["fields"]:
            if f["id"] not in info:
                order.append(f["id"])
                info[f["id"]] = {"label": f["label"], "group": f["group"], "imp": {}}
            info[f["id"]]["imp"][system] = f["importance_text"]
    rows = [["EXPERT_ID", "Group", "S2 field", "E. coli", "Insect cells", "Mammalian cells", "Cell-free", "PurifyLog entry point"]]
    for i in order:
        ent, key, hint = expert.WHERE.get(i, (None, None, None))
        where = hint or (f"{ent[:-1].capitalize()} → EXPERT details → {labels.get(key, key)}" if ent and key else "")
        rows.append([i, info[i]["group"], info[i]["label"], *[info[i]["imp"].get(s, "–") for s in ("bacterial", "insect", "mammalian", "cell_free")], where])
    return rows


def expert_record_rows(records):
    ids = list(dict.fromkeys(f["id"] for spec in expert.S2["systems"].values() for f in spec["fields"]))
    rows = [["record", "expression_id", "purification_id", "template", "suggested_O2"] + ids]
    for r in records:
        rows.append([r["record_code"], r["expression_code"], r["purification_code"], expert.SYSTEM_LABELS[r["template"]], r["suggested_score"]] +
                    [r["values"].get(i) for i in ids])
    return rows


def contributors(state, expression_ids, purification_ids):
    """People who created or edited the given records and agreed to be named in exports."""
    people = {p["id"]: p for p in state["people"]}
    ids = set()
    for rec in state["expressions"]:
        if rec["id"] in expression_ids:
            ids |= {rec.get("created_by"), rec.get("last_edited_by")}
    for rec in state["purifications"]:
        if rec["id"] in purification_ids:
            ids |= {rec.get("created_by"), rec.get("last_edited_by")}
    return [people[i] for i in sorted(i for i in ids if i in people) if people[i]["share_in_exports"]]


def expert_workbook(anonymise_all=False):
    state = db.state_payload()
    records = expert.build_records(state, metadata_map(), anonymise=True)
    named = contributors(state, {r["expression_id"] for r in records}, {r["purification_id"] for r in records if r["purification_id"]})
    return expert.deposition_sheets(records, outcome_definitions(), anonymise_all=anonymise_all, contributors=named)


def excel_sheets():
    state = db.state_payload()
    report = reporting_payload(state)
    meta = metadata_map()
    guide = [["Topic", "Guidance"],
        ["Reporting", "Editable metadata. Import only reads Reporting; all other sheets are reference exports."],
        ["Workflow", "Create experimental records in the app; export XLSX; edit Reporting; preview changes; apply."],
        ["Identifiers", "Keep entity_type, record_id, record_code and expected_revision from your own database."],
        ["Blanks", "A blank metadata cell clears that field on import. Missing scientific fields never block saving."],
        ["Dates", "Use YYYY-MM-DD text or native Excel dates. Formulas in Reporting are rejected; paste values."],
        ["Buffer notation", "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 150 mM; GLY, 5% (v/v); RED TCEP, 1 mM (EXPERT S2 format)"],
        ["Deposition", "For an EXPERT deposition workbook laid out like Supplementary Sheet S2, use EXPERT reporting → Export EXPERT workbook."],
        ["Complexes", "Use one complex_attempt_id for all components in the same attempt. Assign a new ID for new conditions."],
        ["EXPERT", EXPERT["note"]], ["Source", EXPERT["url"]],
        ["Yield", "Only pools explicitly marked final are included. Parent/descendant overlaps and missing inputs make yield unavailable."],
        ["Backup", "Excel/JSON exports are interchange snapshots. Full backup retains SQLite, audit history and raw files."]]
    sheets = {"Reporting": reporting_rows(report), "Guide": guide, "EXPERT_mapping": expert_mapping_rows()}
    core_columns = {
        "constructs": ["id", "uid", "internal_id", "target_name", "domain_boundaries", "source_organism", "vector_backbone", "tag_fusion", "sequence", "molecular_weight_kda", "extinction_coefficient", "project", "notes"],
        "expressions": ["id", "uid", "expression_id", "construct_id", "host", "medium", "culture_volume_l", "induction", "temperature_c", "harvest_date", "notes"],
        "purifications": ["id", "uid", "purification_id", "expression_batch_id", "purification_date", "starting_material", "workflow_summary", "notes"],
        "operations": ["id", "uid", "purification_id", "operation_no", "operation_type", "custom_operation_name", "fplc_technique", "column_name", "buffer_a", "flow_rate_ml_min", "notes"],
        "pools": ["id", "uid", "pool_id", "purification_id", "parent_pool_id", "label", "volume_ml", "concentration_mg_ml", "buffer", "status", "notes"],
    }
    for entity, cols in core_columns.items():
        sheets[entity.capitalize()] = [cols] + [[r.get(c) for c in cols] for r in state[entity]]
    sheets["Yield"] = ([["purification_code", "final_mass_mg", "mg_per_l", "missing_input_or_conflict"]] +
        [[y["record_code"], y["mass_mg"], y["mg_per_l"], y["issue"]] for y in report["yields"]])
    components = [["entity_type", "record_id", "buffer_field", "pH", "category", "identity", "concentration", "unit"]]
    for r in report["records"]:
        schema = {f["key"]: f for f in FIELDS[r["entity_type"]]}
        for key, value in r["fields"].items():
            if schema.get(key, {}).get("kind") == "buffer":
                parsed = parse_buffer(value)
                components += [[r["entity_type"], r["record_id"], key, parsed["ph"], c["category"], c["identity"], c["concentration"], c["unit"]] for c in parsed["components"]]
    sheets["Buffer_components"] = components
    # One row per expression x purification attempt; failed expressions remain present.
    sheets["EXPERT_records"] = expert_record_rows(report["expert_records"])
    return sheets
