"""Synthetic demo records that show every part of the workflow.

All names, sequences and results are invented. Load only into an empty database.
"""
from __future__ import annotations

import random

import db
import reporting
import sequtils

# ORCID's public test record (a fictitious researcher used in ORCID's own documentation).
DEMO_PERSON = {"display_name": "Josiah Carberry (ORCID test record)", "orcid": "0000-0002-1825-0097",
               "affiliation": "Brown University", "ror_id": "05gq02987", "role": "Demo user",
               "notes": "Fictitious researcher that ORCID uses for testing. Replace with your lab members (People page).",
               "share_in_exports": True}


def invented_protein(length: int, seed: int) -> str:
    """A reproducible invented sequence with a natural-like amino-acid composition (not a real protein)."""
    freq = "A" * 83 + "R" * 55 + "N" * 41 + "D" * 55 + "C" * 14 + "Q" * 39 + "E" * 67 + "G" * 71 + "H" * 23 + "I" * 59 + \
           "L" * 97 + "K" * 58 + "M" * 24 + "F" * 39 + "P" * 47 + "S" * 66 + "T" * 53 + "W" * 11 + "Y" * 29 + "V" * 69
    rng = random.Random(seed)
    return "".join(rng.choice(freq) for _ in range(length))


def _meta(entity, rid, fields):
    current = reporting.metadata_map().get(f"{entity}:{rid}", {"revision": 0})
    reporting.save_metadata({"entity_type": entity, "record_id": rid, "expected_revision": current["revision"], "fields": fields})


def load(today=None) -> dict:
    """Load the demo; dates (service due, last cleaning) are counted from today, or from the date given."""
    with db.connect() as con:
        if con.execute("SELECT COUNT(*) FROM constructs").fetchone()[0]:
            raise ValueError("Demo data can only be loaded into an empty database")
        has_people = con.execute("SELECT COUNT(*) FROM people").fetchone()[0]
    previous = db.current_actor()
    if not has_people:
        person = db.create_person(DEMO_PERSON)
        if not previous:
            db.set_actor(person["uid"])  # demo records show who created them
    try:
        return _load(today)
    finally:
        db.set_actor(previous)


def _load(today=None) -> dict:
    core = invented_protein(269, 2026)
    seq = "MGSSHHHHHHSSGENLYFQGS" + core  # His6 + TEV site + invented domain
    codon = {"A": "GCG", "C": "TGC", "D": "GAT", "E": "GAA", "F": "TTT", "G": "GGC", "H": "CAT", "I": "ATT", "K": "AAA", "L": "CTG",
             "M": "ATG", "N": "AAC", "P": "CCG", "Q": "CAG", "R": "CGT", "S": "AGC", "T": "ACC", "V": "GTG", "W": "TGG", "Y": "TAT"}
    cds = "".join(codon[a] for a in seq) + "TAA"  # invented coding sequence that translates to seq
    props = sequtils.properties(seq)
    eps = props["extinction_coefficient_reduced"]
    with db.transaction() as con:
        bl21 = db.ensure_host_strain(con, "BL21(DE3)")
        con.execute("UPDATE host_strains SET organism=COALESCE(organism,'Escherichia coli'), ncbi_taxonomy_id=COALESCE(ncbi_taxonomy_id,'469008') WHERE id=?", (bl21,))
    c1 = db.create_construct({
        "internal_id": "DEMO001", "target_name": "Demo kinase domain", "description": "Synthetic demo record (invented sequence)",
        "domain_boundaries": "K12-E280", "source_organism": "Homo sapiens", "plasmid_name": "pDEMO-KD", "vector_backbone": "pET28b",
        "antibiotic_resistance": "Kanamycin", "tag_fusion": "His6-TEV", "cleavage_protease": "TEV", "sequence": seq,
        "molecular_weight_kda": props["molecular_weight_kda"], "extinction_coefficient": eps, "theoretical_pi": props["theoretical_pi"], "project": "Demo",
        "physical_stocks": [{"stock_type": "Plasmid DNA", "label": "pDEMO-KD miniprep", "amount": "120 ng/µL",
                             "location": {"site": "Lab 1", "storage_unit": "-20°C freezer", "shelf_rack": "Rack 2", "box": "Plasmids A", "position": "C4"}}],
    })
    _meta("constructs", c1["id"], {"gene_name": "DEMO1", "ncbi_taxonomy_id": "9606", "localisation": "intracellular", "sequence_scope": "full_expressed",
                                   "coding_dna_sequence": cds,
                                   "sequence_verified": "yes", "recorded_by": DEMO_PERSON["display_name"]})
    plate = db.create_plate({"construct_id": c1["id"], "host": "BL21(DE3)", "medium": "LB agar", "plate_type": "Transformation / selection plate",
                             "antibiotics": [{"name": "Kanamycin", "concentration": 50, "unit": "µg/mL"}],
                             "location": {"storage_unit": "4°C fridge", "shelf_rack": "Shelf 1"}})
    # 1. Small-scale screen at 37 °C: insoluble (a negative result kept for analysis)
    screen = db.create_expression({"construct_id": c1["id"], "source_type": "Plate / colony", "source_plate_id": plate["id"], "host": "BL21(DE3)",
                                   "medium": "LB", "culture_volume_l": 0.05, "temperature_c": 37, "induction": "IPTG 1 mM", "harvest_date": "2026-09-14",
                                   "antibiotics": [{"name": "Kanamycin", "concentration": 50, "unit": "µg/mL"}]})
    _meta("expressions", screen["id"], {"expression_system": "bacterial", "scale": "small_scale_screen", "outcome": "insoluble",
                                        "failure_reason": "Strong band in the pellet, none in the cleared lysate.", "total_expression": "none",
                                        "expression_assay": "SDS-PAGE of total vs cleared lysate, Coomassie", "pre_induction_temperature_c": 37,
                                        "induction_od600": 0.6, "inducer": "IPTG", "inducer_concentration": 1, "inducer_unit": "mM",
                                        "agitation_rpm": 220, "vessel_type": "24-well block, 3 mL", "post_induction_h": 4, "recorded_by": DEMO_PERSON["display_name"]})
    # 2. Scale-up at 18 °C: purified by IMAC then SEC
    e = db.create_expression({"construct_id": c1["id"], "source_type": "Plate / colony", "source_plate_id": plate["id"],
                              "starter_cultures": [{"source": "Plate / colony", "host": "BL21(DE3)", "medium": "LB", "volume_ml": 50, "inoculum_used_ml": 20,
                                                    "temperature_c": 37, "growth_time_h": 16}],
                              "host": "BL21(DE3)", "medium": "TB", "culture_volume_l": 2, "temperature_c": 18, "induction": "IPTG 0.5 mM",
                              "harvest_date": "2026-09-21", "antibiotics": [{"name": "Kanamycin", "concentration": 50, "unit": "µg/mL"}],
                              "pellet_tube_count": 2, "pellet_masses_g": [12.4, 11.9],
                              "pellet_locations": [{"site": "Lab 1", "storage_unit": "-80°C freezer", "box": "Pellets 2026", "position": "A1"},
                                                   {"site": "Lab 1", "storage_unit": "-80°C freezer", "box": "Pellets 2026", "position": "A2"}]})
    _meta("expressions", e["id"], {"expression_system": "bacterial", "scale": "scale_up", "outcome": "success", "total_expression": "high",
                                   "expression_assay": "SDS-PAGE of cleared lysate", "medium_composition": "Terrific Broth, 0.4% glycerol",
                                   "pre_induction_temperature_c": 37, "induction_od600": 0.8, "inducer": "IPTG", "inducer_concentration": 0.5,
                                   "inducer_unit": "mM", "agitation_rpm": 180, "vessel_type": "2.5 L baffled flask, 1 L culture", "post_induction_h": 16,
                                   "lysis_buffer": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; GLY, 5% (v/v); RED TCEP, 0.5 mM",
                                   "recorded_by": DEMO_PERSON["display_name"]})
    pur = db.create_purification({"expression_batch_id": e["id"], "purification_date": "2026-09-22", "starting_material": "Pellet tube 1 (12.4 g)",
                                  "workflow_summary": "Lysis → IMAC → TEV → SEC"})
    db.create_operation({"purification_id": pur["id"], "operation_type": "Cell lysis", "lysis_method": "Sonication",
                         "instrument": "Sonics & Materials Vibra-Cell", "starting_volume_ml": 60, "output": "Lysate"})
    db.create_operation({"purification_id": pur["id"], "operation_type": "Centrifugation", "centrifugation_purpose": "Clarification",
                         "centrifuge_name": "Beckman Coulter Avanti J-15R", "rcf_xg": 40000, "duration_min": 45, "temperature_c": 4})
    imac = db.create_operation({"purification_id": pur["id"], "operation_type": "FPLC chromatography", "fplc_technique": "Affinity",
                                "fplc_system": "ÄKTA Pure", "column_name": "HisTrap HP, 5 ml", "flow_rate_ml_min": 5,
                                "buffer_a": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM",
                                "buffer_b": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM"})
    _meta("operations", imac["id"], {"buffer_composition": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM",
                                     "output_target_mass_mg": 38, "measurement_method": f"A280, ε = {eps} M⁻¹ cm⁻¹"})
    sec = db.create_operation({"purification_id": pur["id"], "operation_type": "FPLC chromatography", "fplc_technique": "Size-exclusion (SEC)",
                               "fplc_system": "ÄKTA Pure", "column_name": "HiLoad 16/600 Superdex 200 pg", "flow_rate_ml_min": 1,
                               "buffer_a": "pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM"})
    _meta("operations", sec["id"], {"output_target_mass_mg": 21, "measurement_method": f"A280, ε = {eps} M⁻¹ cm⁻¹"})
    imac_pool = db.create_pool({"purification_id": pur["id"], "label": "IMAC eluate", "volume_ml": 15, "concentration_mg_ml": 2.5, "status": "Used"})
    final = db.create_pool({"purification_id": pur["id"], "parent_pool_id": imac_pool["id"], "label": "SEC peak 2", "volume_ml": 3.5,
                            "concentration_mg_ml": 6.0, "buffer": "pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM", "status": "Stored",
                            "aliquots": [{"volume_ml": 0.5, "location": {"site": "Lab 1", "storage_unit": "-80°C freezer", "box": "Proteins", "position": f"B{i}"}}
                                         for i in range(1, 8)]})
    _meta("pools", imac_pool["id"], {"sample_role": "intermediate"})
    _meta("pools", final["id"], {"sample_role": "final", "purity_percent": 95, "purity_method": "SDS-PAGE densitometry",
                                 "purity_assessed_after_step": "SEC", "aggregation_status": "monodisperse", "tm_c": 52.5, "stability_method": "nanoDSF",
                                 "ms_identity_confirmed": "yes", "identity_method": "Intact mass MS", "identity_result": "confirmed",
                                 "concentration_method": f"A280, ε = {eps} M⁻¹ cm⁻¹", "storage_temperature_c": -80,
                                 "buffer_composition": "pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM"})
    _meta("purifications", pur["id"], {"outcome": "success", "purified": "yes", "purification_outcome_method": "SDS-PAGE, Coomassie",
                                       "right_size": "yes", "yield_method": "A280 of pooled IMAC eluate", "step2_yield_method": "A280 of SEC peak",
                                       "tag_removal": "TEV protease, overnight at 4 °C, reverse IMAC",
                                       "final_buffer_composition": "pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM",
                                       "recorded_by": DEMO_PERSON["display_name"]})
    # Instruments with maintenance dates (normally imported from the lab inventory workbook)
    from datetime import date, timedelta
    today = today or date.today()
    models = {m["model_name"]: m["id"] for m in db.state_payload()["equipment_models"]}
    soon = (today + timedelta(days=12)).isoformat()
    later = (today + timedelta(days=160)).isoformat()
    for tag, name, model, status, due in [("CEN-01", "Floor centrifuge", "Avanti J-15R", "Active", soon),
                                          ("AKTA-01", "ÄKTA Pure 1", "ÄKTA Pure", "Active", later),
                                          ("SON-01", "Sonicator", "Vibra-Cell", "In repair", None)]:
        db.create_equipment_instance({"equipment_model_id": models[model], "asset_tag": tag, "display_name": name, "status": status,
                                      "next_service_due": due, "location": {"site": "Lab 1", "storage_unit": "Bench area"}})
    cols = {c["name"]: c["id"] for c in db.state_payload()["column_models"]}
    db.create_column_instance({"column_model_id": cols["HiLoad 16/600 Superdex 200 pg"], "asset_tag": "SEC-200-01", "run_count": 41,
                               "last_cleaned_date": (today - timedelta(days=20)).isoformat(), "location": {"site": "Lab 1", "storage_unit": "Cold room"}})
    # 3. A secreted protein in mammalian cells
    c2 = db.create_construct({"internal_id": "DEMO002", "target_name": "Demo receptor ectodomain", "description": "Synthetic demo record",
                              "domain_boundaries": "Q25-T410", "source_organism": "Homo sapiens", "vector_backbone": "pcDNA3.4",
                              "tag_fusion": "Twin-Strep", "project": "Demo"})
    _meta("constructs", c2["id"], {"localisation": "secreted", "confidential": "yes", "sequence_scope": "unknown"})
    m = db.create_expression({"construct_id": c2["id"], "source_type": "Other / direct", "host": "Expi293F", "medium": "Expi293 Expression Medium",
                              "culture_volume_l": 0.5, "temperature_c": 37, "harvest_date": "2026-10-02"})
    _meta("expressions", m["id"], {"expression_system": "mammalian", "scale": "scale_up", "transfection_method": "ExpiFectamine, 1 µg DNA per mL",
                                   "cell_density_per_ml": 3000000, "agitation_rpm": 125, "vessel_type": "2 L shake flask", "post_induction_h": 120,
                                   "outcome": "not_assessed"})
    # 4. A shorter construct of the same domain (found by Sequence search from DEMO001)
    short = "MASWSHPQFEKGSG" + core[18:238]
    c3 = db.create_construct({"internal_id": "DEMO003", "target_name": "Demo kinase domain, short boundaries", "description": "Synthetic demo record (invented sequence)",
                              "domain_boundaries": "S30-L250", "source_organism": "Homo sapiens", "vector_backbone": "pET28b", "tag_fusion": "Strep-tag II",
                              "sequence": short, "project": "Demo"})
    _meta("constructs", c3["id"], {"sequence_scope": "full_expressed", "ncbi_taxonomy_id": "9606"})
    s3 = db.create_expression({"construct_id": c3["id"], "host": "BL21(DE3)", "medium": "TB", "culture_volume_l": 0.05, "temperature_c": 18,
                               "induction": "IPTG 0.2 mM", "harvest_date": "2026-09-30"})
    _meta("expressions", s3["id"], {"expression_system": "bacterial", "scale": "small_scale_screen", "outcome": "success", "total_expression": "medium",
                                    "expression_assay": "SDS-PAGE of cleared lysate", "inducer": "IPTG", "inducer_concentration": 0.2, "inducer_unit": "mM",
                                    "pre_induction_temperature_c": 37, "post_induction_h": 16, "vessel_type": "24-well block, 3 mL"})
    # 5. A protocol written from the first purification, to plan the next ones (Protocols page)
    import protocols
    proto = protocols.draft_from_purification(pur["id"])["draft"]
    proto["name"] = "Demo: His6-TEV kinase domain (lysis, IMAC, SEC)"
    for step in proto["steps"]:
        if step["type"] == "FPLC chromatography" and step["defaults"].get("fplc_technique") == "Affinity":
            step["record"].append({"kind": "custom", "key": "", "label": "SDS-PAGE of IMAC fractions (gel image reference)"})
            step["materials"] = ["Imidazole 2 M stock, 50 mL"]
    protocols.save_protocol({**proto, "status": "established", "reference": "Demo SOP-001",
                             "purpose": "His6-TEV kinase domains from E. coli, 1-4 L of culture. Synthetic demo record."})
    return {"ok": True}
