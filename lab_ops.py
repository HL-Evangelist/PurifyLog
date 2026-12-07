"""Lab management (module "lab"): moving many tubes at once, box position checks and the equipment maintenance log.

Part of the Lab Manager edition (and of the Organisation edition when it includes lab management).
The tables live in the shared schema (db.py), so a database moves between editions unchanged.
"""
from __future__ import annotations

import datetime as _dt
from typing import Any

import db

MAX_BATCH_MOVES = 1000

# What was done. Instruments and columns get the same list; "Cleaning" on a column is a clean-in-place (CIP).
MAINTENANCE_KINDS = ["Service", "Calibration", "Performance check", "Repair", "Cleaning", "Safety inspection", "Other"]
# Kinds that count as the instrument's last service (Lab setup shows "Last service" / "Next service").
SERVICE_KINDS = {"Service", "Calibration", "Performance check", "Repair", "Safety inspection"}
RESULTS = ["Passed", "Passed after adjustment", "Failed"]
STATUSES = ["Active", "In repair", "Out of service", "Retired"]
DUE_SOON_DAYS = 30


# ---------------------------------------------------------------- tubes
def move_physical_samples(moves: list[dict[str, Any]], note: str = "Moved") -> dict[str, Any]:
    """Move many tubes in one transaction (scanning a box): all are moved, or none if one fails."""
    if not isinstance(moves, list) or not moves:
        raise ValueError("No tubes to move.")
    if len(moves) > MAX_BATCH_MOVES:
        raise ValueError(f"At most {MAX_BATCH_MOVES} tubes at a time.")
    seen: set[int] = set()
    with db.transaction() as con:
        for m in moves:
            sid = int((m or {}).get("physical_sample_id") or 0)
            loc = (m or {}).get("location") or {}
            if sid in seen:
                raise ValueError("The same tube is listed twice.")
            seen.add(sid)
            if not con.execute("SELECT 1 FROM physical_samples WHERE id=?", (sid,)).fetchone():
                raise ValueError(f"Physical sample {sid} not found.")
            if not any(str(v or "").strip() for v in loc.values()):
                raise ValueError("Every tube needs a destination.")
            db.move_sample(con, sid, loc, note)
        return {"moved": len(moves)}


def position_issues(state: dict) -> list[dict]:
    """Two tubes recorded in the same box position: one of them is somewhere else (shown in Data checks)."""
    places: dict[tuple, list] = {}
    for s in state.get("physical_samples") or []:
        loc = s.get("location") or {}
        if loc.get("box") and loc.get("position"):
            key = tuple(str(loc.get(k) or "").strip().upper() for k in ("site", "storage_unit", "compartment", "shelf_rack", "box", "position"))
            places.setdefault(key, []).append(s)
    out = []
    for tubes in places.values():
        if len(tubes) > 1:
            where = f"{tubes[0]['location']['box']} {tubes[0]['location']['position']}"
            for s in tubes:
                others = ", ".join(t["sample_code"] for t in tubes if t is not s)
                out.append({"level": "problem", "entity": "physical_samples", "record_id": s["id"], "code": s["sample_code"],
                            "message": f"Recorded in {where} together with {others}. Move the one that is elsewhere."})
    return out


# ---------------------------------------------------------------- maintenance log
def _date(value, label: str, required: bool = False) -> str | None:
    text = str(value or "").strip()
    if not text:
        if required:
            raise ValueError(f"{label} is required.")
        return None
    try:
        return _dt.date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        raise ValueError(f"{label}: use a date like 2026-10-12.") from None


def log_maintenance(data: dict[str, Any], today: _dt.date | None = None) -> dict[str, Any]:
    """Record maintenance of one instrument or physical column, and update what Lab setup shows for it.

    Instruments: a service-type event sets Last service (if it is the most recent) and Next service (if given).
    Columns: a Cleaning sets Last cleaned. "Status after" changes the status (e.g. back to Active after a repair).
    """
    today = today or _dt.date.today()
    eq = int(data.get("equipment_instance_id") or 0) or None
    col = int(data.get("column_instance_id") or 0) or None
    if bool(eq) == bool(col):
        raise ValueError("Choose one instrument or one column.")
    kind = str(data.get("kind") or "").strip()
    if kind not in MAINTENANCE_KINDS:
        raise ValueError(f"What was done must be one of: {', '.join(MAINTENANCE_KINDS)}.")
    done_on = _date(data.get("done_on"), "Date done", required=True)
    if _dt.date.fromisoformat(done_on) > today + _dt.timedelta(days=1):
        raise ValueError("Date done is in the future. Record maintenance once it has been done; use Next due for planned work.")
    next_due = _date(data.get("next_due"), "Next due")
    if next_due and next_due <= done_on:
        raise ValueError("Next due must be after the date done.")
    result = str(data.get("result") or "").strip() or None
    if result and result not in RESULTS:
        raise ValueError(f"Result must be one of: {', '.join(RESULTS)}.")
    status_after = str(data.get("status_after") or "").strip() or None
    if status_after and status_after not in STATUSES:
        raise ValueError(f"Status after must be one of: {', '.join(STATUSES)}.")
    done_by = str(data.get("done_by") or "").strip()[:200] or None
    notes = str(data.get("notes") or "").strip()[:4000] or None
    with db.transaction() as con:
        table = "equipment_instances" if eq else "column_instances"
        target = con.execute(f'SELECT * FROM "{table}" WHERE id=?', (eq or col,)).fetchone()
        if not target:
            raise ValueError("Instrument not found." if eq else "Column not found.")
        cur = con.execute(
            """INSERT INTO maintenance_events(equipment_instance_id,column_instance_id,kind,done_on,done_by,result,status_after,next_due,notes,created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?)""", (eq, col, kind, done_on, done_by, result, status_after, next_due, notes, db.utcnow()))
        changes: dict[str, Any] = {}
        if eq and kind in SERVICE_KINDS:
            if not target["last_service_date"] or done_on >= target["last_service_date"]:
                changes["last_service_date"] = done_on
                if next_due:
                    changes["next_service_due"] = next_due
        if col and kind == "Cleaning" and (not target["last_cleaned_date"] or done_on >= target["last_cleaned_date"]):
            changes["last_cleaned_date"] = done_on
        if status_after and status_after != target["status"]:
            changes["status"] = status_after
        if changes:
            con.execute(f'UPDATE "{table}" SET ' + ",".join(f'"{k}"=?' for k in changes) + " WHERE id=?", (*changes.values(), target["id"]))
        return {"id": int(cur.lastrowid), "updated": sorted(changes)}


def delete_maintenance(event_id: int) -> dict[str, Any]:
    """Remove a log entry typed by mistake. Dates already copied to the instrument are left as they are."""
    with db.transaction() as con:
        if not con.execute("SELECT 1 FROM maintenance_events WHERE id=?", (event_id,)).fetchone():
            raise ValueError("Maintenance entry not found.")
        con.execute("DELETE FROM maintenance_events WHERE id=?", (event_id,))
    return {"deleted": event_id}


def due_list(state: dict, today: _dt.date | None = None) -> list[dict]:
    """Instruments with a next service date, and anything in repair or out of service, most urgent first."""
    today = today or _dt.date.today()
    out = []
    for i in state.get("equipment_instances") or []:
        if i.get("status") == "Retired":
            continue
        days = None
        if i.get("next_service_due"):
            try:
                days = (_dt.date.fromisoformat(i["next_service_due"][:10]) - today).days
            except ValueError:
                days = None
        if days is None and i.get("status") not in ("In repair", "Out of service"):
            continue
        out.append({"id": i["id"], "label": i.get("label"), "status": i.get("status"), "next_service_due": i.get("next_service_due"),
                    "days": days, "state": "overdue" if days is not None and days < 0 else "due soon" if days is not None and days <= DUE_SOON_DAYS
                    else "not usable" if i.get("status") in ("In repair", "Out of service") else "planned"})
    order = {"overdue": 0, "not usable": 1, "due soon": 2, "planned": 3}
    return sorted(out, key=lambda x: (order[x["state"]], x["days"] if x["days"] is not None else 10**6))
