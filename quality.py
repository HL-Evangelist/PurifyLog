"""Data-quality checks: values that contradict each other or are very likely typing/unit errors.

Each issue: {"level": "problem" | "check", "entity", "record_id", "code", "message"}.
"problem" = two recorded facts contradict each other or a value cannot be right;
"check"   = unusual enough to look at (often a unit mix-up), but may be correct.
Thresholds are deliberately loose so that real data is rarely flagged.
"""
from __future__ import annotations

import math

NEGATIVE_EXPRESSION = {"no_expression", "insoluble"}


def _num(v):
    if isinstance(v, bool) or v in (None, ""):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def checks(state: dict, records: list, yields: list, meta: dict) -> list[dict]:
    issues: list[dict] = []
    f = lambda entity, rid: meta.get(f"{entity}:{rid}", {}).get("fields", {})

    def add(level, entity, rid, code, message):
        issues.append({"level": level, "entity": entity, "record_id": rid, "code": code, "message": message})

    # Identifiers that fail their format check (typed before validation existed)
    for r in records:
        for bad in r.get("invalid_identifiers") or []:
            add("problem", r["entity_type"], r["record_id"], r["record_code"], f"{bad['label']} “{', '.join(bad['values'])}”: {bad['message']}")

    by_sequence: dict[str, list] = {}
    for c in state["constructs"]:
        cf = f("constructs", c["id"])
        calc = c.get("calculated") or {}
        mw = _num(c.get("molecular_weight_kda"))
        if mw is not None and calc.get("molecular_weight_kda") and cf.get("sequence_scope") == "full_expressed":
            if abs(mw - calc["molecular_weight_kda"]) / calc["molecular_weight_kda"] > 0.05:
                add("check", "constructs", c["id"], c["internal_id"],
                    f"Recorded MW {mw:g} kDa differs by more than 5% from the full expressed sequence ({calc['molecular_weight_kda']:.2f} kDa).")
        if c.get("sequence"):
            by_sequence.setdefault(c["sequence"], []).append(c)
    for seq, same in by_sequence.items():
        if len(same) > 1:
            for c in same:
                others = ", ".join(x["internal_id"] for x in same if x is not c)
                add("check", "constructs", c["id"], c["internal_id"], f"Same protein sequence as {others}: duplicate construct?")

    pellets = {e["id"]: sum(m for m in (e.get("pellet_masses_g") or []) if _num(m) is not None) for e in state["expressions"]}
    purs_by_expr: dict[int, list] = {}
    for p in state["purifications"]:
        purs_by_expr.setdefault(p["expression_batch_id"], []).append(p)
    for e in state["expressions"]:
        ef = f("expressions", e["id"])
        code = e["expression_id"]
        system = ef.get("expression_system")
        t = _num(e.get("temperature_c"))
        if t is not None and system != "cell_free" and not (4 <= t <= 42):
            add("check", "expressions", e["id"], code, f"Expression temperature {t:g} °C is outside 4–42 °C: typing error?")
        v = _num(e.get("culture_volume_l"))
        if v is not None and v >= 50:
            add("check", "expressions", e["id"], code, f"Culture volume {v:g} L: was it entered in mL instead of L?")
        if v == 0:
            add("problem", "expressions", e["id"], code, "Culture volume is 0 L, so yields per litre cannot be calculated.")
        if ef.get("outcome") in NEGATIVE_EXPRESSION:
            for p in purs_by_expr.get(e["id"], []):
                if f("purifications", p["id"]).get("purified") == "yes":
                    add("problem", "expressions", e["id"], code,
                        f"Outcome is “{ef['outcome'].replace('_', ' ')}”, but {p['purification_id']} is marked purified. Correct one of them, or use “partial”.")
        if ef.get("total_expression") == "none" and ef.get("outcome") == "success":
            add("problem", "expressions", e["id"], code, "Outcome is success, but soluble expression level is “none”.")
        harvest = e.get("harvest_date") or ""
        for p in purs_by_expr.get(e["id"], []):
            if harvest and p.get("purification_date") and str(p["purification_date"])[:10] < str(harvest)[:10]:
                add("problem", "purifications", p["id"], p["purification_id"], f"Purification date {p['purification_date']} is before the harvest date {harvest}.")

    pools = state["pools"]
    yield_by_pur = {y["purification_id"]: y for y in yields}
    for p in state["purifications"]:
        pf = f("purifications", p["id"])
        finals = [x for x in pools if x["purification_id"] == p["id"] and f("pools", x["id"]).get("sample_role") == "final"]
        if pf.get("purified") == "yes" and not finals:
            add("check", "purifications", p["id"], p["purification_id"], "Marked purified, but no pool is marked as the final product, so the yield is not calculated.")
        if pf.get("purified") == "no" and finals and any(_num(x.get("concentration_mg_ml")) for x in finals):
            add("problem", "purifications", p["id"], p["purification_id"], "Marked not purified, but a final product pool with a concentration is recorded.")
        y = yield_by_pur.get(p["id"]) or {}
        mass = y.get("mass_mg")
        pellet = pellets.get(p["expression_batch_id"])
        if mass is not None and pellet and mass > 0.2 * pellet * 1000:
            add("problem", "purifications", p["id"], p["purification_id"],
                f"Final protein ({mass:g} mg) is more than 20% of the wet pellet mass ({pellet:g} g): check pool volume and concentration units.")
        if y.get("mg_per_l") is not None and y["mg_per_l"] > 1000:
            add("check", "purifications", p["id"], p["purification_id"], f"Yield {y['mg_per_l']:.0f} mg/L is unusually high: check units of volume, concentration and culture volume.")
    for x in pools:
        c = _num(x.get("concentration_mg_ml"))
        if c is not None and c > 200:
            add("check", "pools", x["id"], x["pool_id"], f"Concentration {c:g} mg/mL is above 200 mg/mL: was it entered in µg/mL?")
    return issues


def expert_notes(expert_records: list) -> list[dict]:
    """C1 (coding DNA) vs C2 (protein) mismatches found while building EXPERT records."""
    out = []
    for r in expert_records:
        for note in r.get("notes") or []:
            if note.startswith("C1"):
                out.append({"level": "problem", "entity": "constructs", "record_id": r["construct_id"], "code": r["construct_code"], "message": note})
    seen, unique = set(), []
    for i in out:
        key = (i["record_id"], i["message"])
        if key not in seen:
            seen.add(key)
            unique.append(i)
    return unique
