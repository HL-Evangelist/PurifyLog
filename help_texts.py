"""Help shown inside PurifyLog: one line for every field, the meaning of every option, a glossary,
getting-started steps and "how to choose" guides.

This is the single source of the in-app documentation. The interface fetches it from GET /api/help.
tests/test_help.py fails when a field or a fixed option in the interface has no explanation here.

Keys
- "name": a field, by the `name` of its input (numbers and template parts removed: stock_type_0 → stock_type;
  location parts such as plate_location_box, stock_box and aliquot_box all become location_box).
- "context/name": the same field where it means something different, e.g. "operation:Filtration/starting_volume_ml".
  Contexts: the form ("construct", "expression", "plate", "pool", "person", "settings", …), "operation:<type>",
  "fplc:<technique>", "expert:<entity>". The most specific key wins.
- "choices": what each option means, keyed by the option's value.
"""
from __future__ import annotations

import re

LOC_PARTS = ("site", "storage_unit", "compartment", "shelf_rack", "box", "position")
LOC_PREFIXES = ("plate_location", "pool_location", "move_location", "instance_location", "column_instance_location",
                "stock", "aliquot", "pellet_loc", "dest")


def normalize(name: str) -> str:
    """Field name → help key (same rule as helpKey() in static/ui.js)."""
    n = re.sub(r"\$\{[^}]*\}", "#", name or "")
    n = re.sub(r"_\d+(?=_|$)", "", n)
    n = re.sub(r"_#(?=_|$)", "", n).replace("#", "")
    for p in LOC_PREFIXES:
        for part in LOC_PARTS:
            if n == f"{p}_{part}":
                return f"location_{part}"
        if n == f"{p}_notes" and p.endswith(("location", "loc")):
            return "location_notes"
    n = n.strip("_")
    return f"location_{n}" if n in LOC_PARTS else n      # `${prefix}_site` in templates


def F(help_text: str, choices: dict | None = None, **extra) -> dict:
    entry = {"help": help_text}
    if choices:
        entry["choices"] = choices
    entry.update(extra)
    return entry


UNITS = {"µg/mL": "Micrograms per millilitre: the usual unit for antibiotics (e.g. kanamycin 50 µg/mL).",
         "mg/mL": "Milligrams per millilitre (1 mg/mL = 1000 µg/mL).",
         "µM": "Micromolar.", "mM": "Millimolar.", "Other": "Another unit: write it in the notes."}
METHOD_UNITS = {"CV": "Column volumes: volumes scale with the column (5 CV on a 5 mL column = 25 mL).",
                "mL": "Millilitres, independent of column size.",
                "min": "Minutes at the method flow rate."}
YES_NO = {"yes": "Yes.", "no": "No."}
STATUS = {"Active": "In use.", "In repair": "Temporarily unavailable; shown on the dashboard.",
          "Out of service": "Not usable until further notice; shown on the dashboard.",
          "Retired": "No longer in the lab. Kept so that older records still name it."}
TECHNIQUES = {
    "Affinity": "Binds the protein through a tag or a specific ligand (His-tag/IMAC, Strep-tag, GST, Protein A…). Usually the first capture step.",
    "Ion exchange": "Separates by charge. Anion exchange (Q) binds proteins that are negative at the buffer pH (pH above the pI); cation exchange (SP/S) binds positive ones.",
    "Size-exclusion (SEC)": "Separates by size; often the last step, also used to check oligomeric state and aggregation.",
    "Desalting": "Fast buffer exchange on a short size-exclusion column; not a purification step.",
    "Hydrophobic interaction (HIC)": "Binds at high salt and elutes as salt decreases; separates by surface hydrophobicity.",
    "Mixed-mode / multimodal": "Resins that combine two interactions, e.g. hydroxyapatite or multimodal anion exchange.",
    "Other": "Any other chromatography: describe it in the method fields.",
}
SOURCES = {"Plate / colony": "Started from a single colony picked from a plate.",
           "Glycerol stock": "Started from a frozen glycerol stock.",
           "Previous starter": "Inoculated from an earlier starter culture.",
           "Previous culture": "Inoculated from another culture, e.g. a passage of insect or mammalian cells.",
           "Other / direct": "Any other start, e.g. direct transfection or a cell-free reaction.",
           "Other": "Any other start: describe it in the notes."}
OUTCOMES = {
    "not_assessed": "Not judged yet. Fine while work is in progress; complete it later.",
    "success": "Worked as intended and meets your lab's success definition (EXPERT reporting → Outcome definitions).",
    "partial": "Some protein was obtained but not all goals were met, e.g. pure but below the target amount, or soluble but partly degraded. Describe what was missing.",
    "failure": "Did not work, for a reason not listed below. Describe it in the details.",
    "no_expression": "The target was not detected at all. A negative result: it still counts and is exported.",
    "low_yield": "Obtained, but below your yield threshold.",
    "insoluble": "Expressed, but in the insoluble fraction (e.g. inclusion bodies).",
    "precipitated": "Came out of solution during processing, e.g. on concentration or buffer exchange.",
    "aggregated": "Soluble but aggregated, e.g. eluting in the void volume on SEC or polydisperse by DLS.",
    "degraded": "Proteolysis or truncation dominates (extra bands, wrong mass).",
}

ROLE_CHOICES = {"admin": "Everything, including accounts, lab settings, imports and full backups. Keep at least two people as administrators.",
                "member": "Create, edit and delete records. The usual role.",
                "readonly": "Look and export only, e.g. for collaborators or students in training."}

FIELDS: dict[str, dict] = {
    # ------------------------------------------------------------------ construct
    "internal_id": F("Your lab's ID for this construct. Leave blank and PurifyLog assigns the next free one. Expression batches, purifications and tubes are named from it (e.g. C0001-E001-PUR01)."),
    "target_name": F("Name of the protein as you would write it in a paper, e.g. 'Carbonic anhydrase 2'. Confidential targets are anonymised in exports."),
    "description": F("What this construct is for, e.g. 'kinase domain for crystallography'."),
    "domain_boundaries": F("First and last residue of the expressed region in full-length numbering, e.g. K12–E276. Tags are not counted here."),
    "source_organism": F("Species the gene comes from, e.g. Homo sapiens. Add the NCBI Taxonomy ID under EXPERT details."),
    "plasmid_name": F("Name of the plasmid as written on the tube or in your plasmid list, e.g. pET28b-CA2."),
    "vector_backbone": F("Parent vector the insert was cloned into, e.g. pET28b, pFastBac1, pcDNA3.4."),
    "cloning_sites": F("Restriction sites or cloning method, e.g. NdeI/XhoI or Gibson assembly."),
    "antibiotic_resistance": F("Selection marker carried by the plasmid, e.g. kanamycin."),
    "tag_fusion": F("Tags or fusion partners and where they are, e.g. N-His6-TEV or C-Twin-Strep."),
    "cleavage_protease": F("Protease used to remove the tag, if any, e.g. TEV or 3C (PreScission)."),
    "cleavage_site": F("Protease recognition site, e.g. ENLYFQ/G for TEV. Leave blank if the tag stays on."),
    "processing_notes": F("What changes the protein after expression: cleavage efficiency, residues left after cleavage, signal-peptide removal."),
    "sequence": F("Amino-acid sequence in one-letter code, pasted in any format: spaces, numbers and line breaks are removed. Used to calculate length, mass, extinction coefficient and pI, and for sequence search. For EXPERT, give the full expressed sequence including tags, from the start methionine."),
    "n_terminal_sequence": F("First residues of the protein as expressed, including tags and linkers, e.g. MGSSHHHHHH. Useful when the full sequence is not entered."),
    "c_terminal_sequence": F("Last residues of the protein as expressed, including any C-terminal tag."),
    "sequence_length": F("Number of amino acids of the expressed protein. 'Use calculated values' fills it from the sequence."),
    "molecular_weight_kda": F("Average mass of the expressed protein in kDa (not Da), tags included. Data checks flag values more than 5% from the mass calculated from a full expressed sequence."),
    "extinction_coefficient": F("Molar extinction coefficient at 280 nm in M⁻¹ cm⁻¹, used to turn A280 into concentration. Calculated values follow the ProtParam convention."),
    "theoretical_pi": F("Isoelectric point calculated from the sequence. At a buffer pH above the pI the protein is negative and binds anion exchange; below it, cation exchange."),
    "stock_type": F("What kind of material this stock is.", {
        "Plasmid DNA": "Purified plasmid, e.g. a miniprep or midiprep.",
        "Glycerol stock": "Frozen bacterial culture in glycerol carrying the plasmid.",
        "DNA aliquot": "A working aliquot of DNA, e.g. diluted for transformation.",
        "Other": "Any other material: describe it in the label."}),
    "stock_label": F("What is written on the tube, e.g. 'pCA2 mini 2026-03-14'."),
    "stock_amount": F("Amount or concentration with units, e.g. '120 ng/µL, 50 µL'."),
    "client": F("Group or organisation the protein is made for, if it is made for someone else."),
    "project": F("Project or programme the construct belongs to; useful for filtering."),
    "notes": F("Anything that has no field of its own."),

    # ------------------------------------------------------------------ physical location (any tube, plate, instrument or column)
    "location_site": F("Building, lab or room, e.g. 'Lab 1.12'. Use the same spelling every time so that searches find everything."),
    "location_storage_unit": F("Freezer, fridge, incubator or cabinet, e.g. '-80 °C Freezer 2'."),
    "location_compartment": F("Side, door or drawer inside the unit, e.g. 'upper drawer'."),
    "location_shelf_rack": F("Shelf or rack, e.g. 'Rack 3'."),
    "location_box": F("Box name as written on the box, e.g. 'Plasmids A'."),
    "location_position": F("Position in the box: row letter and column number, e.g. C4."),
    "location_notes": F("Anything else that helps find it."),
    "move_note": F("Why it moved, e.g. 'moved to the new -80 °C'. The previous place is kept in the tube's history."),

    # ------------------------------------------------------------------ plate / transformation
    "construct_id": F("The construct this record belongs to.", choices_from="records"),
    "plate_type": F("Why the plate was made.", {
        "Transformation / selection plate": "Cells just transformed with the plasmid, on selective agar.",
        "Streak plate": "Re-streak from a glycerol stock or a colony to obtain single colonies.",
        "Expression test plate": "Plate used for a colony screen or a small expression test.",
        "Other": "Any other plate: describe it in the notes."}),
    "plate/host": F("Strain that was transformed or streaked, e.g. BL21(DE3). Pick it from the suggestions to keep names consistent."),
    "plate/medium": F("Agar used, e.g. LB agar."),
    "prepared_date": F("Date of the transformation or streak."),
    "colony_source": F("Where the cells came from, e.g. 'picked colony 4', 'transformation mix', 're-streak from plate'."),
    "plate_antibiotic_name": F("Selection antibiotic in the plate, e.g. kanamycin. Add one row per antibiotic."),
    "plate_antibiotic_conc": F("Final concentration in the plate, e.g. 50 (with the unit next to it)."),
    "plate_antibiotic_unit": F("Unit of the antibiotic concentration.", UNITS),

    # ------------------------------------------------------------------ expression batch
    "expression_system": F("The kind of cells (or cell-free system) used. It decides which EXPERT fields apply.", {
        "bacterial": "E. coli or other bacteria: EXPERT bacterial template (induction OD600, inducer, temperatures).",
        "insect": "Insect cells, e.g. Sf9 or High Five with baculovirus: EXPERT insect template.",
        "mammalian": "Mammalian cells, e.g. HEK293 or CHO: EXPERT mammalian template.",
        "cell_free": "Cell-free expression (cell lysate or PURE system): EXPERT cell-free template. Temperature checks are skipped.",
        "yeast": "Yeast, e.g. Pichia pastoris. EXPERT has no yeast template; the E. coli template's fields are used.",
        "plant": "Plant or plant cells. EXPERT has no plant template; the E. coli template's fields are used.",
        "other": "Any other system. The E. coli template's fields are used."}),
    "scale": F("Whether this was a test or a production culture. Success and failure are defined separately for each (EXPERT reporting → Outcome definitions).", {
        "small_scale_screen": "Test expression to compare constructs, hosts or conditions, usually a few mL. Negative results here are normal and still worth recording.",
        "scale_up": "Production culture to obtain protein for downstream work.",
        "other": "Neither of the above, e.g. a pilot culture."}),
    "source_type": F("What the main culture was started from.", SOURCES),
    "source_plate_id": F("The plate the colony came from, if that plate is recorded. Links this batch to it.", choices_from="records"),
    "expression/host": F("Strain or cell line used for expression, e.g. BL21(DE3), Sf9, Expi293F."),
    "expression/medium": F("Medium of the main culture, separate from the starter medium, e.g. TB, LB, autoinduction medium, Expi293 Expression Medium."),
    "culture_volume_l": F("Volume of the main culture in litres, not mL: 500 mL is 0.5. Yields in mg/L are calculated from it, so a wrong unit shows up in Data checks."),
    "antibiotic_name": F("Antibiotic in the main culture, e.g. kanamycin. Add one row per antibiotic."),
    "antibiotic_conc": F("Final concentration in the culture (unit next to it)."),
    "antibiotic_unit": F("Unit of the antibiotic concentration.", UNITS),
    "induction": F("How expression was started, e.g. '0.5 mM IPTG at OD600 0.8' or 'autoinduction'. EXPERT details has separate fields for inducer, concentration and OD600."),
    "expression/temperature_c": F("Temperature during expression (after induction) in °C, e.g. 18. Data checks flag values outside 4–42 °C."),
    "harvest_date": F("Date the cells (or medium) were harvested."),
    "pellet_tube_count": F("How many tubes or pools the harvest was split into. Each gets its own mass and storage place."),
    "pellet_mass_tube_g": F("Wet cell mass in this tube in grams. Data checks compare the final protein mass with it."),
    "starter_source": F("What this starter was inoculated from.", SOURCES),
    "starter_host": F("Strain in the starter; normally the same as the expression host."),
    "starter_medium": F("Medium of the starter, e.g. LB."),
    "starter_volume_ml": F("Volume of the starter culture in mL."),
    "starter_inoculum_used_ml": F("How much of this starter went into the next stage, in mL."),
    "starter_temperature_c": F("Growth temperature of the starter in °C."),
    "starter_growth_time_h": F("How long the starter grew, in hours (e.g. 16 for overnight)."),
    "starter_notes": F("Anything else about this starter."),

    # ------------------------------------------------------------------ purification run
    "expression_batch_id": F("The expression batch whose cells or medium were purified.", choices_from="records"),
    "source_pool_id": F("Only when this purification starts from a pool of an earlier one (e.g. re-purifying an IMAC eluate). Leave blank when starting from cells.", choices_from="records"),
    "purification_date": F("Date the purification started."),
    "starting_material": F("What went in, e.g. '2 pellet tubes, 12 g wet cells' or '1 L conditioned medium'."),
    "workflow_summary": F("Short summary of the steps, e.g. 'Lysis → IMAC → SEC'. Shown in lists."),

    # ------------------------------------------------------------------ operations (steps of a purification)
    "operation_type": F("The kind of step. The form then shows the settings that matter for that step.", {
        "Cell lysis": "Breaking the cells: sonication, homogeniser, detergent, enzymes…",
        "Centrifugation": "Spinning: clarification, pellet collection or concentration in a spin concentrator.",
        "Filtration": "Passing through a filter, e.g. 0.22 µm before a column.",
        "FPLC chromatography": "Any column run on an FPLC system (affinity, ion exchange, SEC, desalting…).",
        "Buffer exchange / dialysis": "Changing buffer without chromatography: dialysis, spin-concentrator exchange, TFF.",
        "QC / analytics": "A measurement: SDS-PAGE, A280, DLS, analytical SEC, mass spectrometry…",
        "Storage": "Final concentration, aliquoting and freezing of the product.",
        "Other / free text": "Any step not listed: name it and describe the conditions."}),
    "custom_operation_name": F("Name of the step, e.g. 'Ammonium sulfate precipitation'."),
    "method": F("Method or mode used, e.g. '40% saturation, 1 h on ice'."),
    "conditions": F("Settings that matter for reproducing the step: temperatures, times, concentrations."),
    "output": F("What was kept from this step, e.g. 'Supernatant' or 'Peak 2 pool'."),
    "temperature_c": F("Temperature in °C."),
    "starting_volume_ml": F("Volume going into this step, in mL."),
    "lysis_method": F("How the cells were broken.", {
        "Sonication": "Ultrasound probe; record amplitude and pulse times.",
        "High-pressure homogenisation": "Homogeniser such as an EmulsiFlex or microfluidiser; record pressure and passes.",
        "French press": "French pressure cell; record pressure and passes.",
        "Chemical / detergent": "Lysis reagent or detergent, e.g. B-PER or Triton X-100.",
        "Enzymatic": "Enzymes such as lysozyme, often with DNase or benzonase.",
        "Freeze-thaw": "Repeated freezing and thawing; record cycles and temperatures.",
        "Other": "Any other method: describe it in the notes."}),
    "operation:Cell lysis/buffer_a": F("Buffer the cells were resuspended in, ideally in EXPERT notation, e.g. 'pH 8.0; BUFF Tris, 50 mM; SALT NaCl, 300 mM'."),
    "operation:Cell lysis/starting_volume_ml": F("Volume of the cell suspension before lysis, in mL."),
    "operation:Cell lysis/temperature_c": F("Temperature during lysis in °C, e.g. 4 (on ice)."),
    "additives": F("Anything added for lysis, e.g. DNase, lysozyme, MgCl₂, protease inhibitors."),
    "pressure_bar": F("Operating pressure of the homogeniser or French press in bar (fill in bar or psi)."),
    "pressure_psi": F("Operating pressure in psi (fill in bar or psi)."),
    "cycles": F("Number of passes through the homogeniser, or number of freeze-thaw cycles."),
    "pulse_on_s": F("Sonication pulse length in seconds."),
    "pulse_off_s": F("Pause between pulses in seconds."),
    "sonication_amplitude_percent": F("Sonicator amplitude in % of the instrument's maximum."),
    "lysis_enzyme": F("Enzyme used, e.g. lysozyme, benzonase or DNase."),
    "lysis_enzyme_amount": F("Amount or final concentration of the enzyme, with units."),
    "lysis_reagent": F("Lysis reagent or detergent, e.g. B-PER, Triton X-100, CHAPS."),
    "lysis_reagent_concentration": F("Final concentration of the reagent, with units."),
    "freeze_temperature_c": F("Temperature used for freezing in °C, e.g. -80 or liquid nitrogen (-196)."),
    "thaw_temperature_c": F("Temperature used for thawing in °C."),
    "agitation": F("How the sample was mixed during lysis, e.g. 'rolling, 30 min'."),
    "centrifugation_purpose": F("Why the sample was spun.", {
        "Clarification": "Removing cell debris; the supernatant is kept.",
        "Concentration": "Concentrating in a spin concentrator; the retentate is kept.",
        "Pellet collection": "Collecting cells or a precipitate; the pellet is kept.",
        "Spin-down / recovery": "A short spin to recover liquid or remove particles.",
        "Other": "Any other purpose: describe it in the notes."}),
    "centrifuge_name": F("Centrifuge used. Instruments come from Lab setup.", choices_from="records"),
    "rotor": F("Rotor or bucket used. Rotors come from Lab setup.", choices_from="records"),
    "rcf_xg": F("Relative centrifugal force in × g. Preferred over rpm because it does not depend on the rotor."),
    "rpm": F("Speed in revolutions per minute; only needed when the × g value is not known."),
    "duration_min": F("Spin time in minutes."),
    "operation:Centrifugation/temperature_c": F("Centrifuge temperature in °C, e.g. 4."),
    "collection": F("Which part was kept.", {
        "Supernatant": "The liquid above the pellet.", "Pellet": "The solid at the bottom.",
        "Concentrate / retentate": "What stays above the membrane of a concentrator.",
        "Filtrate": "What passes through the membrane.",
        "Both / separate fractions": "Both parts were kept separately.",
        "Other": "Describe it in the notes."}),
    "concentrator_device": F("Concentrator used, e.g. Amicon Ultra-15."),
    "final_volume_ml": F("Volume after concentration, in mL."),
    "mwco_kda": F("Molecular-weight cut-off of the membrane in kDa. Choose one well below the protein's mass (often about a third) to avoid losses."),
    "filtration_mode": F("Why the sample was filtered.", {
        "Clarification": "Removing debris or haze before a column.",
        "Sterile filtration": "0.22 µm (or smaller) filtration to remove bacteria.",
        "Particulate removal": "Removing particles or aggregates, e.g. before SEC or DLS.",
        "Other": "Any other purpose: describe it in the notes."}),
    "filter_type": F("Filter used, e.g. syringe filter, bottle-top filter, membrane."),
    "pore_size_um": F("Pore size in µm, e.g. 0.22 for sterile filtration or 0.45 for clarification."),
    "operation:Filtration/starting_volume_ml": F("Volume filtered, in mL."),
    "exchange_method": F("How the buffer was changed.", {
        "Dialysis": "Dialysis bag or cassette against a large volume of the new buffer.",
        "Spin concentrator exchange": "Repeated dilution and concentration in a spin concentrator.",
        "Tangential-flow filtration": "TFF / cross-flow system, usually for large volumes.",
        "Other": "Any other method. (Desalting columns go under FPLC chromatography → Desalting.)"}),
    "source_buffer": F("Buffer the sample was in before the exchange."),
    "destination_buffer": F("Buffer the sample ends up in, ideally in EXPERT notation."),
    "device": F("Dialysis cassette, tubing or device used, e.g. 'Slide-A-Lyzer 10K, 12 mL'."),
    "exchange_cycles": F("Number of buffer changes (dialysis) or dilution–concentration cycles."),
    "operation:Buffer exchange / dialysis/starting_volume_ml": F("Sample volume before the exchange, in mL."),
    "analytics_method": F("The measurement made. The form shows the fields for that assay.", {
        "SDS-PAGE": "Gel electrophoresis to check purity and size.",
        "A280 / concentration": "UV absorbance at 280 nm to measure concentration.",
        "DLS": "Dynamic light scattering: size and monodispersity.",
        "SEC analytical": "Analytical size-exclusion run: oligomeric state and aggregation.",
        "Mass spectrometry": "Intact mass or peptide mapping: identity and modifications.",
        "Western blot": "Detection of the protein or its tag with an antibody.",
        "Activity assay": "A functional assay.",
        "Other": "Any other assay: describe it in the result."}),
    "sample_fraction": F("Which sample was measured, e.g. 'SEC peak 2' or 'lysate, soluble fraction'."),
    "instrument": F("Instrument used for the measurement."),
    "wavelength_nm": F("Wavelength measured, in nm (280 for protein)."),
    "a280_absorbance": F("Absorbance reading at 280 nm (blank-corrected)."),
    "dilution_factor": F("How much the sample was diluted before measuring (1 = undiluted)."),
    "pathlength_mm": F("Optical path length in mm (10 for a standard cuvette; instruments like NanoDrop correct to 10 mm)."),
    "operation:QC / analytics/extinction_coefficient": F("Extinction coefficient used for the calculation, in M⁻¹ cm⁻¹."),
    "operation:QC / analytics/molecular_weight_kda": F("Molecular weight used for the calculation, in kDa."),
    "operation:QC / analytics/concentration_mg_ml": F("Concentration reported, in mg/mL."),
    "operation:QC / analytics/temperature_c": F("Measurement temperature in °C."),
    "gel_percent": F("Acrylamide percentage or gel type, e.g. 4–20% gradient."),
    "sample_load": F("How much was loaded, e.g. '5 µg' or '10 µL'."),
    "stain": F("Stain or detection, e.g. Coomassie or anti-His antibody."),
    "result": F("What the measurement showed and how you read it."),
    "dls_radius_nm": F("Hydrodynamic radius (or size) from DLS, in nm."),
    "pdi": F("Polydispersity index from DLS: lower is more uniform. Values below about 0.2 are usually read as monodisperse."),
    "injection_volume_ml": F("Volume injected onto the column, in mL."),
    "operation:Storage/buffer_a": F("Buffer the protein is stored in, ideally in EXPERT notation."),
    "operation:Storage/concentration_mg_ml": F("Concentration of the stored protein in mg/mL."),
    "operation:Storage/volume_ml": F("Total volume stored, in mL."),
    "aliquot_volume_ml": F("Volume of each aliquot, in mL."),
    "storage_temperature_c": F("Storage temperature in °C, e.g. -80."),
    "freeze_method": F("How the aliquots were frozen, e.g. snap-frozen in liquid nitrogen."),
    "storage_location": F("Where the stored protein is, e.g. '-80 °C Freezer 2, box Proteins'. Tubes and their positions are recorded on the pool."),

    # ------------------------------------------------------------------ FPLC
    "fplc_system": F("FPLC system used. Systems come from Lab setup.", choices_from="records"),
    "fplc_technique": F("Kind of chromatography. The form shows the settings for that technique.", TECHNIQUES),
    "method_name": F("Name of the method or protocol on the system, e.g. 'HisTrap_5mL_step'."),
    "method_detail_level": F("How much of the method to record.", {
        "basic": "Method-level settings only: column, flow, buffers, elution. Enough for most records and for EXPERT.",
        "detailed": "Also every phase of the run (equilibration, sample application, wash, elution…) with volumes and collection."}),
    "column_name": F("Column model used. Models come from Lab setup → Columns; pick 'Custom' if it is not listed.", choices_from="records"),
    "column_instance_id": F("The physical column (your lab's asset), if columns are registered. Lets you count runs and cleaning per column.", choices_from="records"),
    "custom_column_name": F("Name of a column that is not in the list."),
    "column_volume_ml": F("Column volume (CV) in mL. Method volumes given in CV are multiplied by it."),
    "flow_rate_ml_min": F("Flow rate used by the method, in mL/min. Filled in from the column when known; always editable."),
    "max_flow_rate_ml_min": F("Maximum flow rate the manufacturer allows for this column, in mL/min."),
    "pressure_limit_mpa": F("Pressure limit set for the column, in MPa (1 MPa = 10 bar)."),
    "fplc/buffer_a": F("Buffer A (the starting buffer), ideally in EXPERT notation."),
    "buffer_a": F("Buffer A or the main buffer of this step, ideally in EXPERT notation, e.g. 'pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 150 mM'."),
    "buffer_b": F("Buffer B (the elution buffer), ideally in EXPERT notation."),
    "method_base_unit": F("Unit used for the volumes of this method.", METHOD_UNITS),
    "uv1_nm": F("Wavelength of the main UV monitor, in nm (usually 280)."),
    "fplc_mode": F("Chemistry or mode of the column."),
    "fplc:Affinity/fplc_mode": F("Which affinity chemistry was used.", {
        "IMAC / His-tag": "Immobilised metal (Ni or Co) binding a His-tag; elution with imidazole.",
        "Strep-tag": "Strep-Tactin binding Strep-tag II / Twin-Strep; elution with desthiobiotin or biotin.",
        "GST": "Glutathione resin binding a GST fusion; elution with reduced glutathione.",
        "MBP": "Amylose resin binding an MBP fusion; elution with maltose.",
        "Protein A": "Binds the Fc region of antibodies; elution at low pH.",
        "Protein G": "Binds antibody Fc (broader species range than Protein A); elution at low pH.",
        "Protein L": "Binds antibody kappa light chains (e.g. Fab, scFv).",
        "Heparin": "Binds heparin-binding and many DNA-binding proteins; elution with salt.",
        "Other": "Any other affinity resin: name it in Resin."}),
    "fplc:Ion exchange/fplc_mode": F("Which charge the column carries.", {
        "Anion exchange": "Positive resin (e.g. Q) that binds negatively charged proteins: buffer pH above the protein's pI.",
        "Cation exchange": "Negative resin (e.g. SP, S) that binds positively charged proteins: buffer pH below the pI."}),
    "resin": F("Resin or matrix, if not clear from the column, e.g. Ni Sepharose 6 FF."),
    "ph": F("pH of the method buffers."),
    "elution_mode": F("How the protein was eluted.", {
        "Isocratic": "One buffer throughout (as in SEC).",
        "Step": "Sudden change(s) to a higher %B.",
        "Gradient": "Gradual change in %B, e.g. 0→100% over 20 CV.",
        "Competitive elution": "Elution by a competing molecule, e.g. imidazole, desthiobiotin or glutathione.",
        "Other": "Describe it in the gradient program."}),
    "gradient": F("Elution or run program, e.g. '0→100% B over 20 CV' or '300 mM imidazole step'."),
    "fraction_type": F("Which material was kept from the run.", {
        "Flow-through (FT)": "What did not bind.", "Wash": "What came off during the wash.",
        "Elution": "The eluted material as a whole.", "Peak pool": "Selected fractions of a peak, pooled.",
        "Individual fractions": "Fractions kept separately.", "Multiple fractions": "Several groups of fractions.",
        "Other": "Describe it in the fractions field."}),
    "fractions": F("Fractions or tube range kept, e.g. 'B3–B9'."),
    "execution_notes": F("How the run actually went: pauses, pressure alarms, deviations from the method."),
    "phase_type": F("Which part of the run this phase is.", {
        "Method Settings": "Settings that apply to the whole run.",
        "Equilibration": "Running buffer A through the column before the sample.",
        "Sample Application": "Loading the sample onto the column.",
        "Column Wash": "Washing away unbound material.",
        "Elution": "Releasing the bound protein.",
        "Re-equilibration": "Returning the column to starting buffer.",
        "CIP / Cleaning": "Cleaning in place (e.g. NaOH) after the run.",
        "Column storage": "Putting the column into its storage solution (e.g. 20% ethanol).",
        "Other": "Any other phase: describe it in the notes."}),
    "phase_unit": F("Unit of this phase's volume or length.", METHOD_UNITS),
    "phase_volume": F("Volume (or time) of this phase in the chosen unit."),
    "phase_collect": F("What was collected during this phase.", {
        "No / waste": "Nothing was kept.", "Flow-through (FT)": "The unbound material was kept.",
        "Wash pool": "The wash was kept as one pool.", "Fixed fractions": "Fractions of a fixed volume were collected.",
        "Outlet": "Collected through an outlet valve."}),
    "phase_elution_mode": F("How this elution phase works.", {
        "Isocratic": "Constant %B.", "Step": "Sudden change to a set %B.",
        "Linear gradient": "%B changes evenly from start to target.",
        "Multi-segment gradient": "Several gradient segments; list them below.",
        "Other": "Describe it in the notes."}),
    "phase_endpoint_mode": F("How the end of this phase was decided.", {
        "Fixed volume/time": "After a set volume or time.",
        "Until stable": "When a signal (UV, conductivity, pH) became stable."}),
    "phase_stability_signal": F("Which signal had to become stable.", {
        "UV": "UV absorbance.", "Conductivity": "Conductivity (salt).", "pH": "pH.", "Other": "Describe it in the notes."}),
    "phase_sample_application": F("How the sample was loaded.", {
        "Sample pump": "With the system's sample pump.", "Loop": "Through a fixed sample loop.",
        "Superloop": "Through a Superloop for larger volumes.", "Manual injection": "Injected by hand.",
        "Other": "Describe it in the notes."}),
    "phase_sample_volume": F("Volume of sample loaded, in mL."),
    "phase_flow_override": F("Flow rate for this phase only, in mL/min, when different from the method flow."),
    "phase_use_method_flow": F("Whether this phase uses the method flow rate.", {
        "yes": "Same flow as the method.", "no": "A different flow: enter it in Flow override."}),
    "phase_fraction_volume": F("Volume of each fraction, in mL."),
    "phase_length": F("Length of the gradient or elution, in the chosen unit."),
    "phase_max_volume": F("Upper limit for an 'until stable' phase."),
    "phase_percent_b": F("%B (fraction of buffer B) during this phase."),
    "phase_start_b": F("%B at the start of the gradient."),
    "phase_target_b": F("%B at the end of the gradient."),
    "phase_pressure_limit": F("Pressure limit during sample application, in MPa."),
    "phase_method_note": F("Note on the method settings."),
    "phase_notes_general": F("Notes on this phase."),
    "phase_notes": F("Details of this phase."),
    "phase_contact_time": F("How long the solution stays on the column, in minutes (e.g. during cleaning)."),
    "phase_solution": F("Solution or buffer used in this phase, e.g. 0.5 M NaOH."),
    "phase_gradient_segments": F("One segment per line, e.g. '0→20% B over 5 CV'."),
    "run_role": F("How this run segment relates to the FPLC step.", {
        "Primary execution": "The main run.", "Continuation / restart": "The run continued after a stop.",
        "Recovery / resumed material": "Material recovered and run again.", "Re-run": "The same step run again.",
        "Repeat / replicate": "A replicate of the run.", "Other": "Describe it in the notes."}),
    "run_status": F("How the run ended.", {
        "Unknown": "Not recorded.", "Completed": "Ran to the end.", "Paused / resumed": "Paused and then continued.",
        "Manually stopped": "Stopped by the user.", "Aborted / failed": "Stopped by an error.",
        "Partial": "Only part of the method ran.", "Other": "Describe it in the notes."}),
    "run_start": F("When the run started. Typing it is fine; an imported result file fills it in."),
    "run_pause_count": F("How many times the run was paused."),
    "run_notes": F("What happened in this segment, e.g. the reason for an interruption."),

    # ------------------------------------------------------------------ pools and aliquots
    "label": F("Short name of the pool, e.g. 'IMAC eluate' or 'SEC peak 2'."),
    "parent_pool_id": F("The pool this one was taken from, when it is a branch (e.g. part of the IMAC eluate sent to SEC).", choices_from="records"),
    "buffer": F("Buffer the pool is in, ideally in EXPERT notation."),
    "pool/status": F("Free status, e.g. 'stored', 'used for crystallisation'."),
    "destination": F("What the material is for, e.g. SEC, crystallography, assay."),
    "pool/volume_ml": F("Total volume of the pool in mL. Mass = volume × concentration, which gives the yield."),
    "pool/concentration_mg_ml": F("Protein concentration in mg/mL (not µg/mL). Data checks flag values above 200 mg/mL."),
    "volume_ml": F("Volume in mL."),
    "concentration_mg_ml": F("Protein concentration in mg/mL."),
    "sample_role": F("What this pool is for in the record. Only final pools count towards yield and the EXPERT quality fields.", {
        "intermediate": "A step in the middle of the purification.",
        "final": "The purified product. Mark exactly one per purification so that the yield can be calculated.",
        "qc": "Material taken for quality control only.",
        "discarded": "Thrown away, e.g. a contaminated peak. Kept for the record."}),
    "aliquot_label": F("What is written on the aliquot tube."),
    "aliquot_concentration_mg_ml": F("Concentration of this aliquot in mg/mL, if different from the pool."),

    # ------------------------------------------------------------------ lab setup: lists, instruments, columns
    "category": F("Which list this entry belongs to. The lists feed the suggestions shown while typing in forms.", {
        "Antibiotics": "Antibiotic names.", "Buffers": "Buffers you use often, ideally in EXPERT notation.",
        "Clients": "Groups or organisations you make proteins for.", "Columns": "Columns not in the column catalogue.",
        "Hosts": "Strains and cell lines.", "Instruments": "Instruments not registered as equipment.",
        "Manufacturers": "Manufacturer names.", "Media": "Culture media.",
        "Operation types": "Extra purification step types.", "Projects": "Projects or programmes.",
        "Storage units": "Freezers, fridges and cabinets."}),
    "value": F("The entry as it should appear in suggestions."),
    "manufacturer/name": F("Manufacturer's current name, e.g. Cytiva."),
    "legacy_name": F("Former name, so older records still match, e.g. 'GE Healthcare'."),
    "website": F("Manufacturer's website or another reference."),
    "manufacturer_id": F("Manufacturer of the model.", choices_from="records"),
    "category_id": F("Kind of instrument. It decides where the instrument is offered (e.g. FPLC systems in FPLC steps).", {
        "Centrifuge": "Centrifuges; offered in centrifugation steps.", "DLS instrument": "Dynamic light scattering instruments.",
        "FPLC system": "Chromatography systems; offered in FPLC steps.", "Gel electrophoresis system": "Gel tanks and imagers.",
        "Homogeniser": "High-pressure homogenisers; offered in lysis steps.", "Sonicator": "Sonicators; offered in lysis steps.",
        "Spectrophotometer": "UV/Vis instruments; offered in A280 measurements."}),
    "model_name": F("Model name as the manufacturer writes it, e.g. 'ÄKTA pure 25'."),
    "legacy_brand": F("Brand the model was sold under before, e.g. 'GE Healthcare', so older records still match."),
    "product_code": F("Manufacturer's product or catalogue number."),
    "equipment_model_id": F("Model of this instrument. Add the model first if it is missing.", choices_from="records"),
    "asset_tag": F("Your lab's label on the item, e.g. CEN-01. Used to match rows in the Excel workbook."),
    "equipment-instance/display_name": F("Short name used in the lab, e.g. 'Avanti 1' or 'ÄKTA Pure 2'."),
    "serial_number": F("Manufacturer's serial number."),
    "status": F("Whether it can be used.", STATUS),
    "last_service_date": F("Date of the last service or calibration."),
    "next_service_due": F("When the next service is due. Shown on the dashboard 30 days before."),
    "rotor-model/name": F("Rotor model, e.g. JS-4.750."),
    "rotor_type": F("Kind of rotor, e.g. swinging bucket or fixed angle."),
    "max_rpm": F("Maximum speed of the rotor in rpm."),
    "max_rcf_xg": F("Maximum force of the rotor in × g."),
    "capacity": F("Capacity, e.g. '4 × 750 mL'."),
    "compatible_equipment_model_id": F("Centrifuge model this rotor fits.", choices_from="records"),
    "column-model/name": F("Column model name, e.g. 'HisTrap HP, 5 ml'."),
    "technique_id": F("Kind of chromatography this column is for.", TECHNIQUES),
    "product_family": F("Product family, e.g. HiTrap or HiLoad."),
    "column-model/column_volume_ml": F("Column volume (CV) in mL."),
    "recommended_flow_ml_min": F("Manufacturer's recommended flow in mL/min."),
    "max_flow_ml_min": F("Manufacturer's maximum flow in mL/min."),
    "pressure_reference_mpa": F("Pressure limit given by the manufacturer, in MPa."),
    "pressure_reference_type": F("What the pressure value refers to, e.g. 'column hardware limit' or 'max pressure over the packed bed'."),
    "media_name": F("Resin or medium inside the column, e.g. Ni Sepharose High Performance."),
    "source_note": F("Where the specifications come from, e.g. the data file or instructions."),
    "column_model_id": F("Model of this physical column.", choices_from="records"),
    "first_used_date": F("Date the column was first used."),
    "run_count": F("Runs done before the column was registered here; later runs are counted from the records."),
    "last_cleaned_date": F("Date of the last cleaning in place (CIP)."),

    # ------------------------------------------------------------------ people and lab profile
    "display_name": F("Name as it should appear on records and in exports."),
    "orcid": F("ORCID iD: a free, permanent researcher identifier used by journals, funders and databases such as PDB. Paste the number or the link; the check digit is verified. Get one at orcid.org."),
    "google_scholar_id": F("Google Scholar profile link (…citations?user=…), for someone without an ORCID iD. Scholar IDs are not permanent identifiers, so ORCID is preferred."),
    "email": F("Work email. Not included in exports."),
    "role": F("Role in the lab, e.g. PhD student, postdoc, technician, PI."),
    "affiliation": F("Institution or department, as written in papers."),
    "ror_id": F("ROR ID of the institution, e.g. 05gq02987. Look it up at ror.org; the check digits are verified."),
    "share_in_exports": F("When ticked, this person's name and ORCID iD appear in EXPERT and ML exports of records they created or changed."),
    "active": F("Untick for people who have left: they stay in the history but can no longer be chosen."),
    "lab_name": F("Lab or group name, used in exports and on the ML dataset."),
    "institution": F("Institution name, used in exports."),
    "institution_ror": F("ROR ID of the institution, e.g. 05gq02987."),
    "export_license": F("Licence for exported data: an SPDX identifier such as CC-BY-4.0 or CC0-1.0, or a link. Leave blank to decide later."),

    # ------------------------------------------------------------------ accounts (shared server editions)
    "person_id": F("The person this account belongs to. People are added on the People page, with their ORCID iD or Google Scholar profile."),
    "username": F("Name used to sign in, e.g. 'ana.silva'. Letters, digits and . _ - @. Can stay empty for someone who only signs in with ORCID or the institution account."),
    "password": F("A temporary password to give the person in person; they choose their own at first sign-in. At least 10 characters."),
    "password2": F("The same password again, to catch typing mistakes."),
    "current": F("Your present password, to confirm it is you."),
    "new": F("Your new password: at least 10 characters. A short sentence is easier to remember than a jumble of symbols."),
    "unlock": F("Lets the person try again after too many wrong passwords."),
    "account-new/role": F("What the person may do.", ROLE_CHOICES),
    "account-edit/role": F("What the person may do.", ROLE_CHOICES),
    "account-edit/active": F("Untick when someone leaves: they can no longer sign in, and the records they made keep their name."),

    # ------------------------------------------------------------------ lab management (module "lab"): labels, boxes, maintenance
    "labels/format": F("Size of the labels you print on. Choose what is loaded in the printer; print at 100% (actual size).", {
        "sheet-38x21": "A4 sheets of 65 labels (5 × 13), 38.1 × 21.2 mm, e.g. Avery L7651 or J8651. For any office printer.",
        "roll-38x13": "A label printer with 38 × 13 mm labels: fits 1.5–2 mL tubes and cryovials. One label per page.",
        "roll-50x25": "A label printer with 50 × 25 mm labels: for boxes, bags and 15–50 mL tubes. One label per page."}),
    "labels/skip": F("Labels already used on a partly used sheet, counted left to right and top to bottom. Printing starts after them."),
    "scan-box/layout": F("Grid of the box. Positions are filled row by row (A1, A2, …).", {
        "9x9": "81 places, A1–I9: the usual cryobox for 1.5–2 mL tubes.",
        "10x10": "100 places, A1–J10: boxes for smaller tubes or cryovials.",
        "8x12": "96 places, A1–H12: a 96-well rack or plate layout.",
        "none": "No positions: a bag, a rack or a shelf. Tubes are only recorded as being in this box."}),
    "scan-box/start": F("Where the first scanned tube goes; the next ones follow. Filled in with the first free place in this box; change it to skip places."),
    "scan-box/scan": F("Scan a PurifyLog label with a 2D barcode scanner (it types the tube's ID and presses Enter), or type the tube code and press Enter."),
    "maintenance/target": F("The instrument (Lab setup → Instruments) or physical column (Lab setup → Columns) that was looked after."),
    "maintenance/kind": F("What was done. Service-type entries update the instrument's Last service; Cleaning updates a column's Last cleaned.", {
        "Service": "Preventive maintenance, e.g. the yearly visit by the manufacturer's engineer.",
        "Calibration": "Checked against a reference and adjusted if needed (balances, pipettes, pH meters, temperature probes).",
        "Performance check": "Checked against a specification without adjusting, e.g. a column efficiency test or a centrifuge speed check.",
        "Repair": "Something was broken and fixed. Set Status after this to Active when it is usable again.",
        "Cleaning": "Cleaning or sanitisation; for a column, clean-in-place (CIP).",
        "Safety inspection": "Required safety check, e.g. a biosafety cabinet certification or an autoclave pressure test.",
        "Other": "Anything else: describe it in the notes."}),
    "done_on": F("Day it was done. Planned work goes in Next due, not here."),
    "done_by": F("Who did it: a person in the lab or a company, e.g. 'Cytiva field service' or 'J. Costa'."),
    "maintenance/result": F("Outcome of a calibration, check or inspection. Leave empty when it does not apply.", {
        "Passed": "Within specification as found.",
        "Passed after adjustment": "Out of specification as found, within specification after adjustment.",
        "Failed": "Out of specification; consider setting the status to Out of service."}),
    "status_after": F("Changes the instrument's or column's status. Leave as Unchanged when it stays the same.", STATUS),
    "maintenance/next_due": F("When the next one is due, e.g. one year later for a yearly service. Shown in Maintenance and on the dashboard from 30 days before."),
    "maintenance/notes": F("What was found and done, parts replaced, certificate or report number."),
    # Protocols and plans (protocols.py, static/plan.js)
    "proto_name": F("A name people will recognise, e.g. 'His-tag kinase: IMAC, TEV, SEC'."),
    "proto_status": F("How far the lab relies on this protocol.", {"draft": "Still being worked out; change it freely until a plan uses it.", "established": "The lab's way of doing this prep: the version is fixed, plans made from it are followed and changes are listed.", "retired": "No longer used; kept so old plans still make sense. It cannot start new plans."}),
    "proto_reference": F("Where the full method is written, e.g. an SOP number, a DOI or an ELN page."),
    "proto_purpose": F("What the protocol is for and when to use it, e.g. 'His6-TEV kinase domains from E. coli, 1-4 L'."),
    "proto_final": F("What the final product must have recorded before the plan counts as complete."),
    "step_name": F("Short name shown in the plan and on the bench sheet, e.g. 'IMAC', 'TEV cleavage', 'SEC'."),
    "step_record": F("Results that must be recorded when this step is done. Missing ones show as circles in the plan."),
    "step_custom": F("Results the form has no field for, one per line, e.g. 'Gel image reference' or 'TEV cleavage complete (gel)'."),
    "step_materials": F("What to prepare for this step besides its buffers, one per line, e.g. '2 L LB' or 'TEV protease, 1 mg'."),
    "step_notes": F("Anything the person doing the step should know, e.g. 'Keep on ice; elute in 1 mL fractions'."),
    "plan_expression": F("The expression batch whose cells or medium this purification starts from."),
    "plan_protocol": F("Follow a protocol, or plan an exploratory purification and add steps as you go.", {"exploratory": "No protocol: the steps are written for this purification and can change while you work."}),
    "plan_date": F("The day you expect to do the purification."),
    "plan_starting_material": F("What you start from, e.g. 'Pellet tube 2 (11.9 g)'."),
    "plan_notes": F("Anything about this purification in particular, e.g. why it is being done."),
    "custom_result": F("The value of a result the plan asks for that has no field in the step's form."),
    "deviation_note": F("Why the recorded value differs from the plan, e.g. 'Rotor JA-25.50 not available; 30000 × g for 60 min'."),
    "change_note": F("Required when a fixed version is changed: what is different in the new version, and why, e.g. 'SEC column changed to Superdex 75; TEV cleavage overnight at 4 °C'. Kept with the version."),
    "keep_not_done": F("Puts back, in their place, the protocol's steps that this purification did not do, so the new version only changes what the run changed. Untick it when those steps are no longer part of the protocol."),
    "from_run_as": F("The next version of the protocol this purification followed, or a new protocol. Either way it opens in the editor first.", {"version": "The protocol gets a new version with these steps; plans already made keep the version they followed.", "new": "A separate protocol, as a draft."}),
    # Experiment report (experiment_report.py)
    "report_reason": F("Required from version 2: what changed in the records since the last version, and why, e.g. 'Purity re-measured by SEC-MALS; final concentration corrected'."),
    "report_confirm": F("Confirms the report is a true account of the experiment. Without it nothing is frozen."),
    "review_note": F("Anything the reviewer wants on record, e.g. 'Checked against gel image 2026-10-03'. Optional."),
    "review_confirm": F("Confirms you have read this version. A review cannot be changed or withdrawn afterwards."),

    # ------------------------------------------------------------------ EXPERT details: fields without an S2 definition, and every option
    "mutations": F("Point mutations relative to the reference sequence, e.g. C123S, E45A."),
    "soluble_fraction_percent": F("Measured share of the target in the soluble fraction, in %."),
    "complex_component": F("Name of one component of the complex; add one per component."),
    "expert:purifications/temperature_c": F("Temperature at which the purification was done, in °C (e.g. 4)."),
    "ph_temperature_c": F("Temperature at which the buffer pH was measured, in °C (the pH of Tris and other buffers changes with temperature)."),
    "input_target_mass_mg": F("Measured mass of target protein going into this step, in mg."),
    "output_target_mass_mg": F("Measured mass of target protein after this step, in mg."),
    "measurement_method": F("How the masses were measured, e.g. 'A280 with ε = 23 380 M⁻¹ cm⁻¹'."),
    "oligomeric_state": F("Oligomeric state measured, e.g. 'dimer by SEC-MALS'."),
    "aggregation_percent": F("Share of aggregated protein measured, in %."),
    "identity_method": F("How identity was checked, e.g. intact mass spectrometry or peptide mapping."),
    "identity_result": F("Result of the identity check.", {
        "confirmed": "The protein is what it should be.", "failed": "It is not, or not only, the expected protein.",
        "not_assessed": "Not checked."}),
    "functional_assay": F("Functional assay done, beyond the EXPERT fields."),
    "functional_result": F("Result of the functional assay."),
    "expert:pools/buffer_composition": F("Buffer of the sample in EXPERT notation: 'pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 150 mM'. 'Build buffer…' helps write it."),
    "buffer_composition": F("Buffer of this step in EXPERT notation: 'pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 150 mM'. 'Build buffer…' helps write it."),
    "expert:pools/storage_temperature_c": F("Storage temperature of the sample in °C, e.g. -80."),
    "freeze_thaw_cycles": F("How many times the sample was frozen and thawed."),
    "outcome": F("What happened. Negative results are as valuable as successes: they are exported and used for learning which constructs work.", OUTCOMES),
    "failure_reason": F("What went wrong or what was missing, e.g. 'most protein in the pellet at 37 °C'."),
    "recorded_by": F("Who observed or recorded this result, if not the person shown in the history."),
    "recorded_on": F("Date of the observation (YYYY-MM-DD)."),
    "protocol_reference": F("Protocol, SOP or method used, with its version, e.g. 'SOP-PROT-012 v3'."),
    "evidence_reference": F("Where the evidence is: gel image, chromatogram, ELN page or file name."),
    "provenance": F("Where this information comes from.", {
        "manual": "Typed in from your notes.", "measured": "Read from an instrument or analysis.",
        "imported": "Imported from a file or another system.", "literature": "Taken from a publication.",
        "not_assessed": "Unknown."}),
    "replicate_group": F("Same text on records that are replicates of each other, e.g. 'CA2 TB 18 °C'."),
    "replicate_number": F("Number of this replicate within its group (1, 2, 3…)."),
    "localisation": F("Where the protein is predicted to be in the cell.", {
        "intracellular": "Cytoplasm or another internal compartment.", "membrane-bound": "Integral or anchored membrane protein.",
        "secreted": "Secreted into the medium.", "periplasmic": "In the bacterial periplasm.", "other": "Any other location."}),
    "confidential": F("Whether the target must be hidden in shared exports.", {
        "yes": "Names, identifiers and sequences are withheld from anonymised EXPERT and ML exports.",
        "no": "The target can be named in exports."}),
    "sequence_scope": F("What the amino-acid sequence on the construct represents.", {
        "full_expressed": "Everything translated, including tags, from the start methionine. This is what EXPERT C2 needs.",
        "mature": "The final protein, e.g. after signal-peptide removal or tag cleavage.",
        "unknown": "Not known."}),
    "sequence_verified": F("Whether the construct was sequenced and matched the design.", {
        "yes": "Sequencing confirmed the construct.", "no": "Not sequenced, or the sequence did not match.",
        "not_assessed": "Not known."}),
    "inducer_unit": F("Unit of the inducer concentration.", {
        "mM": "Millimolar, e.g. IPTG 0.5 mM.", "µM": "Micromolar.", "mg/L": "Milligrams per litre.",
        "µg/mL": "Micrograms per millilitre.", "% w/v": "Grams per 100 mL, e.g. arabinose 0.2% w/v.",
        "% v/v": "Millilitres per 100 mL."}),
    "cf_reaction_type": F("How the cell-free reaction was run.", {
        "batch": "All components in one closed reaction.",
        "continuous_exchange": "The reaction exchanges small molecules with a feeding solution through a membrane (CECF)."}),
    "total_expression": F("How much soluble target protein was seen.", {
        "high": "Strong band or signal.", "medium": "Clear band or signal.", "low": "Weak but detectable.",
        "none": "Not detected. With outcome 'success' this is flagged in Data checks."}),
    "complex_strategy": F("How the complex was formed.", {
        "single_protein": "Not a complex.", "polycistronic": "One vector with several genes.",
        "coexpression": "Several vectors in the same cells.", "separately_purified": "Components purified separately, then mixed."}),
    "purified": F("Whether the target was purified.", {
        "yes": "Purified: needs a final pool for the yield.",
        "no": "Not purified. A negative result: keep the record."}),
    "right_size": F("Whether the protein ran at the expected size.", {
        "yes": "At the expected size (e.g. on SDS-PAGE or by mass).", "no": "Not at the expected size."}),
    "purification_step": F("Which EXPERT purification step this operation is (P6–P13 report steps 1 to 3).", {
        "1": "First purification step, usually capture.", "2": "Second purification step.",
        "3": "Third purification step.", "not_a_purification_step": "Not counted as a purification step, e.g. lysis or a buffer exchange."}),
    "aggregation_status": F("Aggregation seen in the final sample.", {
        "monodisperse": "One uniform species.", "broad": "A broad distribution of sizes.",
        "multimeric": "Defined oligomers.", "aggregated": "Large aggregates."}),
    "ms_identity_confirmed": F("Whether mass spectrometry confirmed identity and size.", YES_NO),
}

# The expression form uses the same values as EXPERT details; the pool editor uses the same roles.
GLOSSARY = {
    "Aliquot": "A portion of a pool in its own tube, with its own position in a box.",
    "Branch pool": "A pool taken from another pool (e.g. part of the IMAC eluate sent to SEC). Its parent is kept.",
    "Construct": "One designed protein: the target, its boundaries, tags and plasmid. Everything else hangs from it.",
    "CV (column volume)": "The volume of the packed column. Methods written in CV scale with the column.",
    "Data checks": "A page that lists values that contradict each other or are very likely typing or unit mistakes.",
    "EXPERT": "A community standard (Supplementary Sheet S2 of the EXPERT paper) for reporting protein expression and purification, including negative results.",
    "EXPERT importance": "Each EXPERT field is Critical (needed to reproduce the work), Highly enabling or Optional. Readiness meters count the critical ones.",
    "EXPERT notation (buffers)": "One line per buffer: 'pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 150 mM; GLY, 5% (w/v)'. Roles: BUFF, SALT, GLY, DET, RED, OTHER.",
    "Expression batch": "One culture (or cell-free reaction) of a construct, with its conditions and outcome.",
    "Final pool": "The pool marked as the purified product. The yield (mg and mg/L) is calculated from it.",
    "Full backup": "A ZIP with the whole database and imported files, to keep somewhere else (Backup & data).",
    "IMAC": "Immobilised-metal affinity chromatography: Ni or Co resin binding a His-tag.",
    "Inclusion bodies": "Insoluble aggregates of overexpressed protein inside bacteria.",
    "ML dataset": "Export of the records as tidy tables, sequences and a data dictionary for machine learning, with persistent IDs.",
    "MWCO": "Molecular-weight cut-off of a membrane: molecules much larger than it are retained.",
    "Negative result": "An experiment that did not give protein. PurifyLog keeps and exports them: they show what does not work.",
    "Operation": "One step of a purification run (lysis, centrifugation, a column…), in the order performed.",
    "ORCID iD": "A free, permanent identifier for researchers (orcid.org).",
    "Outcome definition": "Your lab's own rule for success or failure, per expression system and scale (EXPERT reporting).",
    "Persistent ID": "A permanent ID (UUID) given to every record. It never changes and is never reused, so exports can be merged.",
    "Pool": "Material collected from a purification step, with volume, concentration and buffer.",
    "Purification run": "The purification of one expression batch (or of an earlier pool): its operations and pools.",
    "RCF (× g)": "Relative centrifugal force. Unlike rpm, it means the same on every rotor.",
    "ROR ID": "Research Organization Registry identifier for an institution (ror.org).",
    "Safety copy": "A copy of the database PurifyLog makes on its own: daily, and before every update.",
    "Scale-up": "A production culture, as opposed to a small-scale screen.",
    "SEC": "Size-exclusion chromatography: separates molecules by size.",
    "Small-scale screen": "A test expression to compare constructs or conditions.",
    "Soluble expression": "Target protein found in the soluble fraction after lysis and centrifugation.",
    "Protocol": "A reusable recipe: steps, the settings each starts from, the results to record and what the final product must have. Draft, established or retired.",
    "Plan": "One purification prepared from a protocol, or written for the occasion (exploratory), before it is done. It shows what is still to record and what changed.",
    "Bench sheet": "The plan printed on paper, with space to write results by hand at the bench.",
    "Deviation": "A setting recorded with a value other than the planned one. The plan lists it, and a note can say why.",
    "Protocol version": "A numbered, fixed copy of a protocol's steps, settings, results to record and final product. Fixed when the protocol becomes established or is first used by a plan; changes after that write the next version.",
    "Experiment report": "A frozen account of one purification, written by PurifyLog from its records when the work is concluded. New versions add to it; old versions stay.",
    "Fingerprint (SHA-256)": "A 64-character code calculated from a report's text, data, author and date. Any change gives a different code, so two copies with the same fingerprint are the same report.",
    "Report review": "On a shared server, a second person confirms they have read a frozen report. The review is kept with the report and cannot be changed.",
    "Yield (mg/L)": "Mass of final protein divided by the culture volume of the expression batch.",
    # Added in v0.5.3 (from the researcher-manual work): chromatography, identifiers and exports.
    "%B": "Share of buffer B in the mix the system delivers. With B = 500 mM imidazole, 10% B = 50 mM.",
    "A280": "Absorbance at 280 nm, mostly from tryptophan and tyrosine. Concentration (mg/mL) = A280 × dilution / (ε / MW), with ε in M⁻¹ cm⁻¹, MW in g/mol and a 1 cm path.",
    "Addgene": "Non-profit plasmid repository; each plasmid has a number, e.g. Addgene #26094.",
    "AIA": "AIA/ANDI (ASTM E1947): a chromatogram file format (.cdf, netCDF) that many chromatography programs can export, whatever the brand.",
    "Anonymisation": "Exports can hide confidential targets: names, sequences and database IDs are blanked and codes replaced by pseudonyms.",
    "Asset tag": "Your lab's unique label on a physical instrument or column, e.g. CEN-01. Two instruments of the same model have different asset tags.",
    "Cellosaurus": "Reference database of cell lines; each has an ID such as CVCL_0045 (HEK293).",
    "Change history": "Every change to a record, with who made it and when, shown in the record's history panel.",
    "ChEBI": "Chemical Entities of Biological Interest: database of small molecules; IDs are written CHEBI:<number>.",
    "CIP": "Cleaning in place: washing a column inside the system, e.g. with 0.5 M NaOH, to remove bound protein and lipids.",
    "Confidential target": "A target whose identity must not leave the lab. Exports blank its name, gene, sequence and database IDs and replace the construct ID with a pseudonym.",
    "DLS": "Dynamic light scattering: measures the size of particles in solution from how fast they move.",
    "Extinction coefficient (ε)": "How strongly a protein absorbs at 280 nm, ε in M⁻¹ cm⁻¹, calculated from its Trp, Tyr and Cys content.",
    "Flow-through": "Material that passes through a column without binding.",
    "Google Scholar profile": "A researcher's public page on Google Scholar; identifies people who have no ORCID iD.",
    "Gradient": "Gradual change from buffer A to buffer B over a set volume, e.g. 0→100% B over 20 CV.",
    "HIC": "Hydrophobic interaction chromatography: proteins bind at high salt (e.g. 1 M ammonium sulfate) and elute as the salt decreases.",
    "IEX": "Ion exchange chromatography: proteins bind by charge at low salt and elute with increasing salt.",
    "Isocratic": "Constant buffer composition during the run, as in size exclusion.",
    "MPa": "Megapascal, unit of pressure: 1 MPa = 10 bar ≈ 145 psi.",
    "NCBI Taxonomy": "Database of organisms; each species has a number, e.g. 9606 for Homo sapiens.",
    "PDB": "Protein Data Bank: structures have four-character IDs, e.g. 1CA2.",
    "PDI": "Polydispersity index from DLS: 0 for perfectly uniform particles; below about 0.2 is usually considered monodisperse.",
    "Physical sample": "A tube that exists somewhere: a plasmid stock, a pellet or an aliquot, with its location and its moves.",
    "pI": "Isoelectric point: the pH at which a protein has no net charge. Below it the protein is positive, above it negative.",
    "Pseudonym": "A stable code that replaces a confidential name in exports, the same in every export from this database.",
    "PubChem": "NCBI database of chemicals; each compound has a CID number.",
    "Run segment": "One run of the chromatography system within an FPLC step; a step can have several, e.g. a restart or a re-run.",
    "S2 template": "Supplementary Sheet S2 of the EXPERT paper: the fields for each expression system (E. coli, insect, mammalian, cell-free) and their importance.",
    "Step elution": "Buffer B jumps to a fixed share at once, e.g. straight to 300 mM imidazole.",
    "UniProt": "Protein sequence database; entries have accessions such as P00918 (human carbonic anhydrase 2).",
    "UNICORN": "Cytiva's software for ÄKTA systems. Its result ZIP holds the method, the run log and the column used.",
    "Void volume": "The volume at which molecules too large to enter the pores elute from a size-exclusion column; protein there is usually aggregated.",
}

GETTING_STARTED = [
    {"title": "Create the team's accounts", "module": "server", "text": "Add each person in People (with their ORCID iD), then give them an account with a temporary password.", "go": "people", "button": "People and accounts"},
    {"title": "Import equipment and storage", "module": "lab", "text": "Download the lab inventory workbook from Lab setup, fill in instruments, columns, freezers and service dates in Excel, LibreOffice or Google Sheets, and import it.", "go": "labsetup", "button": "Lab setup"},
    {"title": "Scan tubes into boxes", "module": "lab", "text": "Print QR labels for the tubes, then scan them into a box: each one gets the next free position.", "ui": "scan-box", "button": "Scan into box"},
    {"title": "Log maintenance", "module": "lab", "text": "Record each service, calibration, repair or cleaning with the next due date. Overdue equipment shows on the dashboard.", "go": "maintenance", "button": "Maintenance"},
    {"title": "Say who you are", "unless": "server", "text": "Top right: choose yourself, or add yourself with your ORCID iD. Every record you create or change carries your name.", "ui": "user-menu", "button": "Choose or add yourself"},
    {"title": "Look at the demo, or start", "text": "Load the demo data to see a complete example (including a negative result), or create your first construct.", "action": "new-construct", "button": "New construct"},
    {"title": "Record an expression batch", "text": "Expression system, scale, host, culture volume and outcome. A failed expression is still worth recording.", "action": "new-expression", "button": "New expression batch"},
    {"title": "Record the purification", "text": "Add the steps in the order performed, collect pools, and mark the final pool so the yield is calculated.", "action": "new-purification", "button": "New purification"},
    {"title": "Complete EXPERT details and check", "module": "science", "text": "Fill the critical EXPERT fields shown on each record, then open Data checks for contradictions or unit mistakes.", "go": "quality", "button": "Open Data checks"},
    {"title": "Keep a backup elsewhere", "text": "PurifyLog makes safety copies on this computer. Download a full backup regularly and keep it on another drive.", "go": "backup", "button": "Backup & data"},
]

DECISIONS = [
    {"title": "Expression system and scale", "fields": ["expression_system", "scale"],
     "text": "The system decides which EXPERT fields are asked for; the scale decides which outcome definition applies. Choose them first on every expression batch."},
    {"title": "Outcome", "module": "science", "fields": ["outcome"],
     "text": "Choose the most specific reason. 'Partial' is for some protein obtained but not all goals met; 'failure' only when no other option fits."},
    {"title": "Pool role", "fields": ["sample_role"],
     "text": "Mark exactly one final pool per successful purification: yield and the EXPERT quality fields come from it."},
    {"title": "Sequence scope", "module": "science", "fields": ["sequence_scope"],
     "text": "EXPERT needs the full expressed sequence (tags included, from the start methionine). If you only have the mature protein, say so."},
    {"title": "Chromatography technique", "fields": ["fplc_technique", "fplc:Ion exchange/fplc_mode", "fplc:Affinity/fplc_mode"],
     "text": "Pick the technique first; the form then asks only for what matters for it."},
    {"title": "Label size", "module": "lab", "fields": ["labels/format"],
     "text": "Sheets work with any printer; a label printer is quicker and its labels survive the freezer better. Use freezer-grade labels for −80 °C and liquid nitrogen."},
    {"title": "Maintenance: what was done", "module": "lab", "fields": ["maintenance/kind", "status_after"],
     "text": "Choose the closest kind: it decides which date on the instrument is updated. After a repair, set the status back to Active."},
    {"title": "Account roles", "module": "server", "fields": ["account-new/role"],
     "text": "Give most people 'member'. Keep two administrators so one can always unlock or reset the other."},
    {"title": "Confidential targets", "module": "science", "fields": ["confidential"],
     "text": "For targets you cannot name outside the lab. Anonymised exports then hide names, identifiers and sequences."},
]

FORMS = [
    {"title": "Construct", "context": "construct", "fields": ["internal_id", "target_name", "description", "domain_boundaries", "source_organism", "plasmid_name", "vector_backbone", "cloning_sites", "antibiotic_resistance", "tag_fusion", "cleavage_protease", "cleavage_site", "processing_notes", "sequence", "n_terminal_sequence", "c_terminal_sequence", "sequence_length", "molecular_weight_kda", "extinction_coefficient", "theoretical_pi", "stock_type", "stock_label", "stock_amount", "client", "project", "notes"]},
    {"title": "Physical location", "context": "", "fields": ["location_site", "location_storage_unit", "location_compartment", "location_shelf_rack", "location_box", "location_position", "location_notes", "move_note"]},
    {"title": "Plate / transformation", "context": "plate", "fields": ["construct_id", "plate_type", "plate/host", "plate/medium", "prepared_date", "colony_source", "plate_antibiotic_name", "plate_antibiotic_conc", "plate_antibiotic_unit"]},
    {"title": "Expression batch", "context": "expression", "fields": ["expression_system", "scale", "source_type", "source_plate_id", "expression/host", "expression/medium", "culture_volume_l", "antibiotic_name", "antibiotic_conc", "antibiotic_unit", "induction", "expression/temperature_c", "harvest_date", "pellet_tube_count", "pellet_mass_tube_g", "starter_source", "starter_host", "starter_medium", "starter_volume_ml", "starter_inoculum_used_ml", "starter_temperature_c", "starter_growth_time_h", "starter_notes"]},
    {"title": "Purification run", "context": "purification", "fields": ["expression_batch_id", "source_pool_id", "purification_date", "starting_material", "workflow_summary"]},
    {"title": "Purification steps", "context": "operation", "fields": ["operation_type", "custom_operation_name", "method", "conditions", "output", "temperature_c", "starting_volume_ml", "lysis_method", "operation:Cell lysis/buffer_a", "additives", "pressure_bar", "pressure_psi", "cycles", "pulse_on_s", "pulse_off_s", "sonication_amplitude_percent", "lysis_enzyme", "lysis_enzyme_amount", "lysis_reagent", "lysis_reagent_concentration", "freeze_temperature_c", "thaw_temperature_c", "agitation", "centrifugation_purpose", "centrifuge_name", "rotor", "rcf_xg", "rpm", "duration_min", "collection", "concentrator_device", "final_volume_ml", "mwco_kda", "filtration_mode", "filter_type", "pore_size_um", "exchange_method", "source_buffer", "destination_buffer", "device", "exchange_cycles", "analytics_method", "sample_fraction", "instrument", "wavelength_nm", "a280_absorbance", "dilution_factor", "pathlength_mm", "gel_percent", "sample_load", "stain", "result", "dls_radius_nm", "pdi", "injection_volume_ml", "aliquot_volume_ml", "storage_temperature_c", "freeze_method", "storage_location"]},
    {"title": "FPLC chromatography", "context": "operation:FPLC chromatography", "fields": ["fplc_system", "fplc_technique", "method_name", "method_detail_level", "column_name", "column_instance_id", "custom_column_name", "column_volume_ml", "flow_rate_ml_min", "max_flow_rate_ml_min", "pressure_limit_mpa", "fplc/buffer_a", "buffer_b", "method_base_unit", "uv1_nm", "fplc:Affinity/fplc_mode", "fplc:Ion exchange/fplc_mode", "resin", "ph", "elution_mode", "gradient", "fraction_type", "fractions", "execution_notes", "phase_type", "phase_unit", "phase_volume", "phase_collect", "phase_elution_mode", "phase_endpoint_mode", "phase_stability_signal", "phase_sample_application", "phase_sample_volume", "phase_flow_override", "phase_use_method_flow", "phase_fraction_volume", "phase_length", "phase_max_volume", "phase_percent_b", "phase_start_b", "phase_target_b", "phase_pressure_limit", "phase_contact_time", "phase_solution", "phase_gradient_segments", "run_role", "run_status", "run_start", "run_pause_count", "run_notes"]},
    {"title": "Pools and aliquots", "context": "pool", "fields": ["label", "parent_pool_id", "buffer", "pool/status", "destination", "pool/volume_ml", "pool/concentration_mg_ml", "sample_role", "aliquot_label", "aliquot_concentration_mg_ml"]},
    {"title": "EXPERT details", "module": "science", "context": "expert", "fields": ["outcome", "failure_reason", "recorded_by", "recorded_on", "protocol_reference", "evidence_reference", "provenance", "replicate_group", "replicate_number", "localisation", "confidential", "sequence_scope", "sequence_verified", "mutations", "inducer_unit", "cf_reaction_type", "total_expression", "soluble_fraction_percent", "complex_strategy", "complex_component", "purified", "right_size", "expert:purifications/temperature_c", "purification_step", "ph_temperature_c", "input_target_mass_mg", "output_target_mass_mg", "measurement_method", "buffer_composition", "aggregation_status", "oligomeric_state", "aggregation_percent", "ms_identity_confirmed", "identity_method", "identity_result", "functional_assay", "functional_result", "freeze_thaw_cycles"]},
    {"title": "Lab setup", "context": "labsetup", "fields": ["category", "value", "manufacturer/name", "legacy_name", "website", "manufacturer_id", "category_id", "model_name", "legacy_brand", "product_code", "equipment_model_id", "asset_tag", "equipment-instance/display_name", "serial_number", "status", "last_service_date", "next_service_due", "rotor-model/name", "rotor_type", "max_rpm", "max_rcf_xg", "capacity", "compatible_equipment_model_id", "column-model/name", "technique_id", "product_family", "recommended_flow_ml_min", "max_flow_ml_min", "pressure_reference_mpa", "pressure_reference_type", "media_name", "source_note", "column_model_id", "first_used_date", "run_count", "last_cleaned_date"]},
    {"title": "Protocols and plans", "context": "protocol-step", "fields": ["proto_name", "proto_status", "proto_reference", "proto_purpose", "proto_final", "step_name", "step_record", "step_custom", "step_materials", "step_notes", "plan_expression", "plan_protocol", "plan_date", "plan_starting_material", "plan_notes", "custom_result", "deviation_note", "change_note", "from_run_as", "keep_not_done"]},
    {"title": "Experiment report", "context": "report-freeze", "fields": ["report_reason", "report_confirm", "review_note", "review_confirm"]},
    {"title": "Tube labels and boxes", "module": "lab", "context": "", "fields": ["labels/format", "labels/skip", "scan-box/layout", "scan-box/start", "scan-box/scan"]},
    {"title": "Maintenance log", "module": "lab", "context": "maintenance", "fields": ["maintenance/target", "maintenance/kind", "done_on", "done_by", "maintenance/result", "status_after", "maintenance/next_due", "maintenance/notes"]},
    {"title": "Accounts", "module": "server", "context": "account", "fields": ["person_id", "username", "password", "account-new/role", "account-edit/active", "unlock", "current", "new"]},
    {"title": "People and lab profile", "context": "person", "fields": ["display_name", "orcid", "google_scholar_id", "email", "role", "affiliation", "ror_id", "share_in_exports", "active", "lab_name", "institution", "institution_ror", "export_license"]},
]

LAB_GLOSSARY = {
    "Box map": "The grid of a freezer box showing which tube is in each position (Sample inventory → Boxes). Two tubes in one place are shown in red.",
    "Maintenance log": "Every service, calibration, repair and cleaning of an instrument or column, with who did it and when the next one is due.",
    "QR label": "A tube label whose QR code holds the tube's persistent ID; scanning it opens the tube or adds it to a box.",
    "Tube list": "An Excel file with one row per tube and its place, sorted by box and position, plus a summary of each box.",
}

SHORTCUTS = [["/", "Search any ID, persistent ID or protein"], ["Esc", "Close a form (asks first if you changed something)"],
             ["Ctrl + Enter", "Save the open form"], ["Tab / Shift + Tab", "Move between fields; stays inside an open form"],
             ["Enter or Space", "Open the highlighted row"]]


_LABELS: dict[str, str] | None = None


def labels() -> dict[str, str]:
    """Field labels as the forms show them, read from the interface code (for the Help page's field reference)."""
    global _LABELS
    if _LABELS is None:
        from pathlib import Path
        static = Path(__file__).resolve().parent / "static"
        src = "\n".join((static / n).read_text(encoding="utf-8") for n in ("index.html", "ui.js") if (static / n).exists())
        found: dict[str, str] = {}
        for m in re.finditer(r"\b(?:input|select|textarea|rawSelect)\(\s*[`'\"]([^`'\"]+)[`'\"]\s*,\s*[`'\"]([^`'\"]+)[`'\"]", src):
            found.setdefault(normalize(m.group(1)), m.group(2))
        try:
            import reporting
            for f in [f for fs in reporting.FIELDS.values() for f in fs] + reporting.COMMON:
                found.setdefault(f["key"], f["label"])
        except Exception:  # pragma: no cover - reporting is always present in the app
            pass
        _LABELS = found
    return _LABELS


def payload() -> dict:
    """What this edition's interface shows: guides and field groups of modules it does not have are left out."""
    try:
        import editions
        has = editions.has
    except ImportError:  # pragma: no cover
        has = lambda m: True
    keep = lambda item: has(item.get("module", "core")) and not (item.get("unless") and has(item["unless"]))
    glossary = dict(sorted({**GLOSSARY, **(LAB_GLOSSARY if has("lab") else {})}.items(), key=lambda kv: kv[0].lower()))
    return {"version": 1, "fields": FIELDS, "glossary": glossary, "getting_started": [g for g in GETTING_STARTED if keep(g)],
            "decisions": [d for d in DECISIONS if keep(d)], "forms": [f for f in FORMS if keep(f)],
            "shortcuts": SHORTCUTS, "labels": labels()}


def lookup(name: str, contexts=()) -> dict | None:
    key = normalize(name)
    for ctx in contexts:
        if f"{ctx}/{key}" in FIELDS:
            return FIELDS[f"{ctx}/{key}"]
    return FIELDS.get(key)


# Columns of the lab inventory workbook (lab_inventory.SHEETS) without their own help text:
# shown in the workbook's "How to use" tab. Key: "<sheet>.<column key>".
INVENTORY = {
    "People.display_name": "Full name as it should appear on records, e.g. Ana Silva.",
    "People.email": "Work email (optional).",
    "People.affiliation": "Institution or department.",
    "People.status": "Active or Inactive. Inactive people stay on old records.",
    "People.notes": "Anything else.",
    "Instruments.manufacturer": "Company that makes it, e.g. Beckman Coulter. New names are added automatically.",
    "Instruments.serial_number": "Serial number from the instrument's label.",
    "Instruments.status": "Active, In repair, Out of service or Retired.",
    "Instruments.last_service_date": "Date of the last service, YYYY-MM-DD.",
    "Instruments.next_service_due": "Date the next service is due, YYYY-MM-DD; shown on the Dashboard 30 days before.",
    "Instruments.site": "Building, site or room, e.g. Lab 2.14.",
    "Instruments.storage_unit": "Bench or area, e.g. cold room bench 2.",
    "Instruments.position": "Exact place, if useful.",
    "Instruments.notes": "Anything else, e.g. probe size, software version.",
    "Equipment models.manufacturer": "Company that makes the model.",
    "Equipment models.category": "Kind of equipment, e.g. Centrifuge, FPLC system, Sonicator.",
    "Equipment models.model_name": "Model name as the manufacturer writes it.",
    "Equipment models.legacy_brand": "Earlier brand, e.g. GE Healthcare for Cytiva products.",
    "Equipment models.product_code": "Catalogue number.",
    "Equipment models.notes": "Anything else.",
    "Rotors.manufacturer": "Company that makes the rotor.",
    "Rotors.name": "Rotor model as on the rotor, e.g. JA-25.50.",
    "Rotors.max_rpm": "Highest speed allowed, from the rotor manual.",
    "Rotors.max_rcf_xg": "Highest force allowed in × g, from the rotor manual.",
    "Rotors.notes": "Anything else, e.g. adapters.",
    "Column models.manufacturer": "Company that makes the column.",
    "Column models.name": "Column name with size, e.g. HisTrap HP, 5 ml.",
    "Column models.product_code": "Catalogue number.",
    "Column models.column_volume_ml": "Bed volume in mL (one CV).",
    "Column models.recommended_flow_ml_min": "Recommended flow in mL/min.",
    "Column models.max_flow_ml_min": "Maximum flow in mL/min.",
    "Column models.pressure_reference_mpa": "Pressure limit from the instructions, in MPa.",
    "Column models.pressure_reference_type": "What the pressure value means, e.g. hardware limit, max over packed bed.",
    "Column models.media_name": "Resin inside, e.g. Superdex 200 Increase.",
    "Column models.particle_size_um": "Average bead size in µm.",
    "Column models.bed_dimensions": "Bed diameter × height in mm, e.g. 10 × 300.",
    "Column models.molecular_weight_range": "Separation range for SEC columns, e.g. 10–600 kDa.",
    "Column models.ph_range": "pH range for use, e.g. 3–12.",
    "Column models.legacy_brand": "Earlier brand, if any.",
    "Column models.notes": "Anything else.",
    "Columns.manufacturer": "Company that makes the column (must match a column model).",
    "Columns.model_name": "Column model name, as in Column models.",
    "Columns.serial_number": "Serial or lot number on the column.",
    "Columns.first_used_date": "Date first used, YYYY-MM-DD.",
    "Columns.run_count": "Runs done before you started recording them here.",
    "Columns.last_cleaned_date": "Date of the last cleaning in place, YYYY-MM-DD.",
    "Columns.status": "Active, In repair, Out of service or Retired.",
    "Columns.site": "Where the column is kept, e.g. cold room.",
    "Columns.storage_unit": "Fridge or cabinet.",
    "Columns.shelf_rack": "Shelf or rack.",
    "Columns.notes": "Anything else, e.g. storage solution.",
    "Host strains.name": "Strain or cell line name, e.g. BL21(DE3).",
    "Host strains.organism": "Species, e.g. Escherichia coli.",
    "Host strains.genotype": "Genotype as published, e.g. F– ompT hsdSB(rB–, mB–) gal dcm (DE3).",
    "Host strains.notes": "Anything else, e.g. where the stock is.",
    "Chemicals.notes": "Anything else, e.g. supplier or grade.",
    "Media.name": "Medium name as used in the lab, e.g. TB.",
    "Media.notes": "Recipe or supplier.",
    "Antibiotics.name": "Antibiotic name, e.g. kanamycin.",
    "Antibiotics.notes": "Usual working concentration, e.g. 50 µg/mL.",
    "Manufacturers.name": "Company name today, e.g. Cytiva.",
    "Manufacturers.legacy_name": "Former name, so old records still match, e.g. GE Healthcare Life Sciences.",
    "Manufacturers.website": "Website.",
    "Manufacturers.notes": "Anything else.",
    "Lists.category": "Which list the value belongs to, e.g. Buffers, Media, Projects.",
    "Lists.value": "The value as it should appear in the forms.",
    "Lists.notes": "Anything else.",
}


def inventory_help(sheet: str, key: str) -> str:
    return INVENTORY.get(f"{sheet}.{key}", "")
