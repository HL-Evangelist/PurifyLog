"""Freezer inventory as a spreadsheet: one row per tube, sorted by place, plus a summary of boxes."""
from __future__ import annotations

import re

import db

LOC_KEYS = ("site", "storage_unit", "compartment", "shelf_rack", "box")
HEADER = ["Tube", "Type", "Label", "Protein", "Construct", "Expression batch", "Pool", "Amount", "Unit",
          "Concentration (mg/mL)", "Site / lab", "Storage unit", "Compartment", "Shelf / rack", "Box", "Position",
          "In this place since (UTC)", "Moves", "Created", "Persistent ID"]
WIDTHS = [30, 22, 26, 28, 12, 16, 24, 9, 7, 12, 14, 18, 14, 14, 18, 9, 18, 7, 12, 38]


def _position_key(pos: str):
    m = re.fullmatch(r"\s*([A-Za-z]+)\s*0*(\d+)\s*", pos or "")
    return (0, m.group(1).upper(), int(m.group(2))) if m else (1, (pos or "").upper(), 0)


def sheets() -> dict:
    state = db.state_payload()
    constructs = {c["id"]: c for c in state["constructs"]}
    pools = {p["id"]: p for p in state["pools"]}
    tubes = []
    for s in state["physical_samples"]:
        loc = s.get("location") or {}
        history = s.get("location_history") or []
        current = next((h for h in history if not h.get("moved_out_at")), None)
        pool = pools.get(s.get("pool_id")) or {}
        tubes.append((tuple((loc.get(k) or "").lower() for k in LOC_KEYS) + (_position_key(loc.get("position") or ""), s["sample_code"]), [
            s["sample_code"], s.get("sample_type") or "", s.get("label") if s.get("label") != s["sample_code"] else "",
            (constructs.get(s.get("construct_id")) or {}).get("target_name") or "", s.get("construct_internal_id") or "",
            s.get("expression_id") or "", s.get("pool_code") or "",
            s.get("amount_value"), s.get("amount_unit") or "",
            pool.get("concentration_mg_ml") if s.get("pool_id") else None,
            *[loc.get(k) or "" for k in LOC_KEYS], loc.get("position") or "",
            ((current or {}).get("moved_in_at") or "")[:16].replace("T", " "), max(0, len(history) - 1),
            (s.get("created_at") or "")[:10], s.get("uid") or ""]))
    tubes.sort(key=lambda t: (not any(t[0][:5]),) + t[0])        # tubes without a place last
    boxes: dict[tuple, dict] = {}
    for s in state["physical_samples"]:
        loc = s.get("location") or {}
        if not loc.get("box"):
            continue
        key = tuple(loc.get(k) or "" for k in LOC_KEYS)
        b = boxes.setdefault(key, {"tubes": 0, "positions": {}})
        b["tubes"] += 1
        if loc.get("position"):
            b["positions"].setdefault(str(loc["position"]).strip().upper(), []).append(s["sample_code"])
    box_rows = [["Site / lab", "Storage unit", "Compartment", "Shelf / rack", "Box", "Tubes", "Positions used", "Positions with two or more tubes"]]
    for key in sorted(boxes, key=lambda k: tuple(x.lower() for x in k)):
        b = boxes[key]
        clashes = ", ".join(f"{p}: {' + '.join(codes)}" for p, codes in sorted(b["positions"].items(), key=lambda kv: _position_key(kv[0])) if len(codes) > 1)
        box_rows.append([*key, b["tubes"], len(b["positions"]), clashes])
    return {
        "Tubes": {"rows": [HEADER] + [row for _, row in tubes], "widths": WIDTHS, "freeze_cols": 1},
        "Boxes": {"rows": box_rows, "widths": [14, 18, 14, 14, 22, 8, 14, 60]},
    }
