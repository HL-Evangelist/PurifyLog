"""Protocols and plans: decide what a purification will be before doing it.

A **protocol** is a reusable recipe: steps in order (the same step types as the purification's
operations: lysis, centrifugation, FPLC…), the settings each step starts from (buffers in EXPERT
notation, column, flow, temperature…), the results that must be recorded at each step, the materials to
prepare, and what the final product must have (volume, concentration, buffer, purity). A protocol is a
draft while it is being worked out, established once the lab relies on it, or retired.

**Versions.** A protocol's content (steps, final product, purpose, reference) is fixed as a numbered
version when the protocol becomes established or is first used by a plan; a fixed version never changes
(SQLite triggers refuse) and has a SHA-256 fingerprint. Saving changes to a fixed protocol writes the
next version, with a note saying what changed; a plan names the version (and fingerprint) it followed. A
draft that nobody has used yet is simply edited. A protocol used by a plan cannot be deleted, only retired.

A **plan** is one purification prepared from a protocol (or, when exploring, from steps written for the
occasion). Committing a plan creates the purification and keeps a copy of the steps. Then, step by step:

* "Record this step" opens the usual operation form already filled with the planned settings; the
  operation remembers its step (``plan_step_uid``);
* the plan shows, for every step, which of the required results are recorded and which are missing;
* a setting recorded with a value other than the planned one is listed as a deviation, and a note can
  say why;
* steps can be added to the plan as the work goes on (they are marked as added after the commit).

The overview (before committing) lists the steps, the buffers and materials to prepare, the equipment
needed (with a warning when an instrument or column is out of service or overdue for maintenance) and
what to record. A printable bench sheet has the same, with space to write results by hand.

Standard library only; part of the core (every edition).
"""
from __future__ import annotations

import hashlib
import html
import json
from datetime import date
from typing import Any

import db

STEP_TYPES = ["Cell lysis", "Centrifugation", "Filtration", "FPLC chromatography", "Buffer exchange / dialysis",
              "QC / analytics", "Storage", "Other / free text"]
STATUSES = ("draft", "established", "retired")

# Results each kind of step usually has to record (operation fields, EXPERT fields, files).
SUGGESTED = {
    "Cell lysis": [("field", "lysis_method"), ("field", "starting_volume_ml"), ("field", "buffer_a")],
    "Centrifugation": [("field", "rcf_xg"), ("field", "duration_min"), ("field", "temperature_c")],
    "Filtration": [("field", "pore_size_um")],
    "FPLC chromatography": [("field", "column_name"), ("field", "buffer_a"), ("field", "fractions"), ("file", "run_file"),
                            ("expert", "output_target_mass_mg"), ("expert", "measurement_method")],
    "Buffer exchange / dialysis": [("field", "exchange_method"), ("field", "destination_buffer")],
    "QC / analytics": [("field", "analytics_method"), ("field", "result")],
    "Storage": [("field", "aliquot_volume_ml"), ("field", "storage_temperature_c"), ("field", "freeze_method"),
                ("field", "storage_location")],
    "Other / free text": [("field", "method"), ("field", "output")],
}
FINAL = {
    "final_pool": "A pool marked Final product",
    "final_volume": "Final pool: volume",
    "final_concentration": "Final pool: concentration",
    "final_buffer": "Final pool: buffer",
    "final_purity": "Final pool: purity (EXPERT)",
}
DEFAULT_FINAL = ["final_pool", "final_volume", "final_concentration", "final_buffer"]
EXPERT_LABELS = {"output_target_mass_mg": "Protein after this step (mg, EXPERT)",
                 "measurement_method": "How the amount was measured (EXPERT)",
                 "buffer_composition": "Process buffer (EXPERT notation)"}
SPECIAL_LABELS = {"run_file": "Run file from the instrument (chromatogram)", "buffer_a": "Buffer (A)"}
BUFFER_KEYS = ("buffer_a", "buffer_b", "source_buffer", "destination_buffer")
EQUIPMENT_KEYS = ("fplc_system", "column_name", "centrifuge_name", "rotor", "instrument", "concentrator_device", "device", "filter_type")
# Keys that describe what came out of a step, not how to run it: never copied into a protocol's settings.
RESULT_KEYS = {"output", "result", "fractions", "a280_absorbance", "dls_radius_nm", "pdi", "notes", "execution_notes",
               "plan_step_uid", "fplc_run_segments", "fplc_method", "column_instance_label", "concentration_mg_ml", "volume_ml"}
# Kept on a plan's steps only: what was recorded, why it changed, and which protocol step it came from.
PLAN_ONLY_KEYS = ("custom_results", "deviation_note", "added_after_commit", "source_uid")
VERSIONED = ("purpose", "reference", "steps", "final")
SKIP_KEYS = {"id", "uid", "_uid", "purification_id", "purification_code", "operation_no", "operation_type", "created_at",
             "updated_at", "created_by", "created_logged_at", "last_edited_by", "last_edited_at", "custom_operation_name"}


def has_science() -> bool:
    try:
        import editions
        return editions.has("science")
    except Exception:  # pragma: no cover
        return True


def label(kind: str, key: str) -> str:
    if kind == "expert":
        return EXPERT_LABELS.get(key, key.replace("_", " ").capitalize())
    if key in SPECIAL_LABELS:
        return SPECIAL_LABELS[key]
    import experiment_report
    return experiment_report.STEP_LABELS.get(key, key.replace("_", " ").capitalize())


def suggested(step_type: str) -> list[dict]:
    out = []
    for kind, key in SUGGESTED.get(step_type, SUGGESTED["Other / free text"]):
        if kind == "expert" and not has_science():
            continue
        out.append({"kind": kind, "key": key, "label": label(kind, key)})
    return out


def meta() -> dict:
    """What the interface needs to build protocols and plans."""
    import experiment_report
    return {"step_types": STEP_TYPES, "statuses": list(STATUSES), "suggested": {t: suggested(t) for t in STEP_TYPES},
            "labels": {**experiment_report.STEP_LABELS, **SPECIAL_LABELS},
            "final": [{"key": k, "label": v} for k, v in FINAL.items() if k != "final_purity" or has_science()],
            "default_final": DEFAULT_FINAL + (["final_purity"] if has_science() else [])}


# ---------------------------------------------------------------- cleaning what comes from the browser
def _text(v, limit=2000) -> str:
    return str(v or "").strip()[:limit]


def clean_step(step: dict, keep_uid: bool = True) -> dict:
    stype = step.get("type") if step.get("type") in STEP_TYPES else "Other / free text"
    defaults = {k: v for k, v in (step.get("defaults") or {}).items()
                if k not in SKIP_KEYS and k not in RESULT_KEYS and not k.startswith(("phase_", "run_")) and v not in (None, "")}
    record = []
    for r in step.get("record") or []:
        kind = r.get("kind")
        if kind not in ("field", "expert", "file", "custom"):
            continue
        key = _text(r.get("key"), 80) if kind != "custom" else ""
        lab = _text(r.get("label"), 200) or label(kind, key)
        if kind == "custom" and not lab:
            continue
        record.append({"kind": kind, "key": key, "label": lab})
    out = {"uid": (step.get("uid") if keep_uid and step.get("uid") else db.new_uid()), "type": stype,
           "name": _text(step.get("name"), 200) or (defaults.get("custom_operation_name") or stype),
           "defaults": defaults, "record": record,
           "materials": [m for m in (_text(x, 300) for x in (step.get("materials") or [])) if m],
           "notes": _text(step.get("notes"))}
    for k in PLAN_ONLY_KEYS:
        if step.get(k) not in (None, "", {}):
            out[k] = step[k]
    return out


def _row(r) -> dict:
    d = {k: r[k] for k in r.keys()}
    d["steps"] = json.loads(d.pop("steps_json") or "[]")
    d["final"] = json.loads(d.pop("final_json") or "[]")
    return d


def _author() -> tuple[str | None, str | None]:
    uid = db.current_actor()
    if not uid:
        return None, None
    with db.connect() as con:
        p = con.execute("SELECT display_name FROM people WHERE uid=?", (uid,)).fetchone()
    return uid, (p[0] if p else None)


# ---------------------------------------------------------------- protocols and their fixed versions
def content(d: dict) -> dict:
    """What a version fixes: purpose, reference, steps and final product (not the name or the status)."""
    steps = []
    for st in d.get("steps") or []:
        st = {k: v for k, v in st.items() if k not in PLAN_ONLY_KEYS}
        steps.append(st)
    return {"purpose": d.get("purpose") or "", "reference": d.get("reference") or "", "steps": steps, "final": list(d.get("final") or [])}


def content_sha256(d: dict) -> str:
    raw = json.dumps(content(d), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _is_fixed(con, uid: str, version: int) -> bool:
    return bool(con.execute("SELECT 1 FROM protocol_versions WHERE protocol_uid=? AND version=?", (uid, version)).fetchone())


def _fix(con, p: dict, note: str | None = None) -> str:
    """Write the protocol's current version as fixed (no-op when it already is); returns its fingerprint."""
    row = con.execute("SELECT content_sha256 FROM protocol_versions WHERE protocol_uid=? AND version=?", (p["uid"], p["version"])).fetchone()
    if row:
        return row[0]
    sha = content_sha256(p)
    by_uid, by_name = _author()
    con.execute("""INSERT INTO protocol_versions(protocol_uid,version,name,status,purpose,reference,steps_json,final_json,change_note,
                   fixed_at,fixed_by_uid,fixed_by_name,content_sha256) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (p["uid"], p["version"], p["name"], p["status"], p.get("purpose"), p.get("reference"), json.dumps(p.get("steps") or []),
                 json.dumps(p.get("final") or []), note if note is not None else p.get("change_note"), db.utcnow(), by_uid, by_name, sha))
    con.execute("UPDATE protocols SET change_note=NULL WHERE uid=?", (p["uid"],))
    return sha


def fix_used_versions(con) -> int:
    """Upgrade from v0.6.0 (no versions): fix the current content of protocols already established or used by a plan."""
    if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='protocol_versions'").fetchone():
        return 0
    rows = con.execute("""SELECT * FROM protocols p WHERE NOT EXISTS (SELECT 1 FROM protocol_versions v WHERE v.protocol_uid=p.uid)
                          AND (p.status='established' OR EXISTS (SELECT 1 FROM purification_plans pl WHERE pl.protocol_uid=p.uid))""").fetchall()
    for r in rows:
        _fix(con, _row(r), "Fixed by PurifyLog 0.6.1, the first version that keeps protocol versions. Earlier changes were made in place and were not kept.")
    return len(rows)


def list_protocols() -> list[dict]:
    with db.connect() as con:
        rows = con.execute("SELECT * FROM protocols ORDER BY status='retired', lower(name), version").fetchall()
        used = {r[0]: r[1] for r in con.execute("SELECT protocol_uid, COUNT(*) FROM purification_plans GROUP BY protocol_uid")}
        fixed = {(r[0], r[1]) for r in con.execute("SELECT protocol_uid, version FROM protocol_versions")}
        counts = {r[0]: r[1] for r in con.execute("SELECT protocol_uid, COUNT(*) FROM protocol_versions GROUP BY protocol_uid")}
    out = []
    for r in rows:
        d = _row(r)
        d["used"] = used.get(d["uid"], 0)
        d["fixed"] = (d["uid"], d["version"]) in fixed
        d["fixed_versions"] = counts.get(d["uid"], 0)
        out.append(d)
    return out


def get_protocol(uid: str) -> dict:
    with db.connect() as con:
        r = con.execute("SELECT * FROM protocols WHERE uid=?", (uid,)).fetchone()
        if not r:
            raise ValueError("Protocol not found")
        d = _row(r)
        d["fixed"] = _is_fixed(con, uid, d["version"])
    return d


def save_protocol(data: dict) -> dict:
    """Create or change a protocol. Changing the content of a fixed version writes the next version, which needs a note."""
    name = _text(data.get("name"), 200)
    if not name:
        raise ValueError("Give the protocol a name.")
    status = data.get("status") or "draft"
    if status not in STATUSES:
        raise ValueError("Status must be draft, established or retired.")
    steps = [clean_step(s) for s in data.get("steps") or []]
    for s in steps:
        for k in PLAN_ONLY_KEYS:
            s.pop(k, None)
    final = [k for k in data.get("final") or [] if k in FINAL]
    purpose, reference = _text(data.get("purpose")), _text(data.get("reference"), 500)
    note = _text(data.get("change_note"), 2000)
    now = db.utcnow()
    with db.transaction() as con:
        if data.get("uid"):
            old = con.execute("SELECT * FROM protocols WHERE uid=?", (data["uid"],)).fetchone()
            if not old:
                raise ValueError("Protocol not found")
            old = _row(old)
            uid, version = old["uid"], old["version"]
            changed = content(old) != content({"purpose": purpose, "reference": reference, "steps": steps, "final": final})
            if changed and _is_fixed(con, uid, version):
                version += 1
                if not note:
                    raise ValueError(f"Version {old['version']} of this protocol is fixed. Saving these changes writes version {version}: "
                                     "say what changed and why.")
            elif not note:
                note = old.get("change_note") or ""
            con.execute("""UPDATE protocols SET name=?, status=?, version=?, purpose=?, reference=?, steps_json=?, final_json=?,
                           change_note=?, updated_at=? WHERE uid=?""",
                        (name, status, version, purpose, reference, json.dumps(steps), json.dumps(final), note or None, now, uid))
        else:
            uid = db.new_uid()
            author_uid, author_name = _author()
            con.execute("""INSERT INTO protocols(uid,name,status,version,purpose,reference,steps_json,final_json,change_note,created_at,
                           updated_at,created_by_uid,created_by_name) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (uid, name, status, 1, purpose, reference, json.dumps(steps), json.dumps(final), note or None, now, now,
                         author_uid, author_name))
        if status == "established":
            _fix(con, _row(con.execute("SELECT * FROM protocols WHERE uid=?", (uid,)).fetchone()))
    return get_protocol(uid)


def delete_protocol(uid: str) -> dict:
    with db.transaction() as con:
        used = con.execute("SELECT COUNT(*) FROM purification_plans WHERE protocol_uid=?", (uid,)).fetchone()[0]
        if used:
            raise ValueError(f"This protocol was used by {used} plan{'s' if used != 1 else ''} and is kept with its versions. "
                             "Set its status to Retired so it is no longer offered for new plans.")
        con.execute("DELETE FROM protocol_versions WHERE protocol_uid=?", (uid,))
        if not con.execute("DELETE FROM protocols WHERE uid=?", (uid,)).rowcount:
            raise ValueError("Protocol not found")
    return {"ok": True}


def _fmt(v) -> str:
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v)


def compare(old: dict | None, new: dict) -> list[str]:
    """What changed between two versions of a protocol, in sentences (steps matched by their ID, else by name)."""
    if not old:
        return ["First version."]
    out = []
    for k, lab in (("purpose", "What it is for"), ("reference", "Reference")):
        if (old.get(k) or "") != (new.get(k) or ""):
            out.append(f"{lab} changed.")
    os_, ns = old.get("steps") or [], new.get("steps") or []
    match: dict[int, int] = {}
    taken: set[int] = set()
    by_uid = {st.get("uid"): i for i, st in enumerate(os_)}
    for j, st in enumerate(ns):
        i = by_uid.get(st.get("uid"))
        if i is not None and i not in taken:
            match[j] = i
            taken.add(i)
    for j, st in enumerate(ns):                                  # steps written again (new IDs): same type and name
        if j not in match:
            i = next((i for i, o in enumerate(os_) if i not in taken and o["type"] == st["type"] and o["name"] == st["name"]), None)
            if i is not None:
                match[j] = i
                taken.add(i)
    for j, st in enumerate(ns):                                  # or the same type in the same place
        if j not in match and j < len(os_) and j not in taken and os_[j]["type"] == st["type"]:
            match[j] = j
            taken.add(j)
    for i, o in enumerate(os_):
        if i not in taken:
            out.append(f"Step removed: {o['name']}.")
    order = [match[j] for j in sorted(match)]
    if order != sorted(order):
        out.append("Steps put in a different order.")
    for j, st in enumerate(ns):
        if j not in match:
            out.append(f"Step added: {j + 1}. {st['name']}" + (f" ({st['type']})" if st["type"] != st["name"] else "") + ".")
            continue
        o = os_[match[j]]
        bits = []
        if o["name"] != st["name"]:
            bits.append(f"renamed from “{o['name']}”")
        if o["type"] != st["type"]:
            bits.append(f"type {o['type']} → {st['type']}")
        od, nd = o.get("defaults") or {}, st.get("defaults") or {}
        for k in list(od) + [k for k in nd if k not in od]:
            a, b = od.get(k), nd.get(k)
            if a in (None, "") and b not in (None, ""):
                bits.append(f"{label('field', k)} set to {_fmt(b)}")
            elif b in (None, "") and a not in (None, ""):
                bits.append(f"{label('field', k)} removed (was {_fmt(a)})")
            elif a not in (None, "") and not _same(a, b):
                bits.append(f"{label('field', k)} {_fmt(a)} → {_fmt(b)}")
        orl = [r["label"] for r in o.get("record") or []]
        nrl = [r["label"] for r in st.get("record") or []]
        bits += [f"also record {x}" for x in nrl if x not in orl] + [f"no longer record {x}" for x in orl if x not in nrl]
        om, nm = o.get("materials") or [], st.get("materials") or []
        bits += [f"prepare {x}" for x in nm if x not in om] + [f"no longer prepare {x}" for x in om if x not in nm]
        if (o.get("notes") or "") != (st.get("notes") or ""):
            bits.append("notes changed")
        if bits:
            out.append(f"Step {j + 1} · {st['name']}: " + "; ".join(bits) + ".")
    of, nf = old.get("final") or [], new.get("final") or []
    out += [f"Final product must also have: {FINAL.get(k, k)}." for k in nf if k not in of]
    out += [f"Final product no longer needs: {FINAL.get(k, k)}." for k in of if k not in nf]
    return out or ["No change in the steps, settings or results to record."]


def _version_row(r) -> dict:
    d = _row(r)
    d.pop("id", None)
    return d


def versions(uid: str) -> dict:
    """The protocol's fixed versions (newest first), each with what changed since the one before, and the working copy."""
    p = get_protocol(uid)
    with db.connect() as con:
        rows = [_version_row(r) for r in con.execute("SELECT * FROM protocol_versions WHERE protocol_uid=? ORDER BY version", (uid,))]
        used = {r[0]: r[1] for r in con.execute("SELECT protocol_version, COUNT(*) FROM purification_plans WHERE protocol_uid=? GROUP BY protocol_version", (uid,))}
    prev = None
    for v in rows:
        v["changes"] = compare(prev, v)
        v["used"] = used.get(v["version"], 0)
        v["intact"] = content_sha256(v) == v["content_sha256"]
        prev = v
    working = None
    if not p["fixed"]:
        working = {"version": p["version"], "change_note": p.get("change_note"), "changes": compare(prev, p) if prev else ["First version."]}
    return {"protocol": p, "versions": list(reversed(rows)), "working": working}


def get_version(uid: str, version: int | None = None) -> dict:
    """One fixed version, or the current content when no version is given."""
    if version is None:
        return {**get_protocol(uid), "is_working_copy": True}
    with db.connect() as con:
        r = con.execute("SELECT * FROM protocol_versions WHERE protocol_uid=? AND version=?", (uid, int(version))).fetchone()
    if not r:
        raise ValueError("Protocol version not found")
    return {**_version_row(r), "uid": uid}


def _step_from_operation(o: dict) -> dict:
    defaults = {k: v for k, v in o.items() if k not in SKIP_KEYS and k not in RESULT_KEYS and v not in (None, "", [], {})}
    name = o.get("custom_operation_name") or (o.get("fplc_technique") if o["operation_type"] == "FPLC chromatography" else None) \
        or o["operation_type"]
    return clean_step({"type": o["operation_type"], "name": name, "defaults": defaults, "record": suggested(o["operation_type"]),
                       "notes": ""}, keep_uid=False)


def steps_from_purification(purification_id: int, state: dict | None = None) -> list[dict]:
    """The steps of a purification as it was done, in order: the settings recorded at each step. When the purification
    followed a plan, each step keeps the plan's name, results to record, materials and notes, and the ID of the protocol
    step it came from, so the comparison with the protocol shows what really changed."""
    state = state or db.state_payload()
    if not any(p["id"] == purification_id for p in state["purifications"]):
        raise ValueError("Purification not found")
    ops = sorted((o for o in state["operations"] if o["purification_id"] == purification_id), key=lambda o: o["operation_no"])
    with db.connect() as con:
        row = _plan_row(con, purification_id)
    planned = {st["uid"]: st for st in (_row(row)["steps"] if row else [])}
    steps = []
    for o in ops:
        st = _step_from_operation(o)
        ps = planned.get(o.get("plan_step_uid"))
        if ps:
            st.update({"name": ps["name"], "record": ps.get("record") or [], "materials": ps.get("materials") or [],
                       "notes": ps.get("notes") or ""})
            if ps.get("source_uid"):
                st["uid"] = ps["source_uid"]
        steps.append(st)
    return steps


def draft_from_purification(purification_id: int) -> dict:
    """A protocol written from a purification (nothing is saved): as a new protocol, or as the next version of the protocol
    its plan followed, with what would change."""
    state = db.state_payload()
    p = next((x for x in state["purifications"] if x["id"] == purification_id), None)
    if not p:
        raise ValueError("Purification not found")
    steps = steps_from_purification(purification_id, state)
    with db.connect() as con:
        row = _plan_row(con, purification_id)
    plan = _row(row) if row else None
    final = plan["final"] if plan else meta()["default_final"]
    skipped = []
    if plan:
        done = {o.get("plan_step_uid") for o in state["operations"] if o["purification_id"] == purification_id}
        skipped = [st["name"] for st in plan["steps"] if st["uid"] not in done]
    draft = {"name": f"From {p['purification_id']}" + (f" ({p['construct_target']})" if p.get("construct_target") else ""),
             "status": "draft", "purpose": f"Written from purification {p['purification_id']}.", "reference": "",
             "steps": steps, "final": final}
    source = None
    if plan and plan["mode"] == "protocol" and plan.get("protocol_uid"):
        try:
            cur = get_protocol(plan["protocol_uid"])
        except ValueError:
            cur = None
        if cur:
            variants = {"run": steps}
            if skipped:
                variants["kept"] = _keep_not_done(purification_id, plan, cur, state)
            source = {"uid": cur["uid"], "name": cur["name"], "version": cur["version"], "status": cur["status"], "fixed": cur["fixed"],
                      "next_version": cur["version"] + 1 if cur["fixed"] else cur["version"], "variants": {}}
            for key, vsteps in variants.items():
                changes = compare(cur, {**cur, "steps": vsteps, "final": final})
                source["variants"][key] = {"steps": vsteps, "changes": changes,
                                           "note": f"From purification {p['purification_id']}: " + " ".join(changes)}
    return {"draft": draft, "source": source, "not_done": skipped, "purification_code": p["purification_id"]}


def _keep_not_done(purification_id: int, plan: dict, cur: dict, state: dict) -> list[dict]:
    """The run's steps, with the protocol's own steps put back where the run did not do them (in the plan's order);
    operations that were not in the plan follow the operation recorded before them."""
    ops = sorted((o for o in state["operations"] if o["purification_id"] == purification_id), key=lambda o: o["operation_no"])
    run = steps_from_purification(purification_id, state)
    by_op = {o["id"]: st for o, st in zip(ops, run)}
    proto_steps = {st["uid"]: st for st in cur["steps"]}
    planned_op = {o.get("plan_step_uid"): o for o in ops if o.get("plan_step_uid")}
    out: list[dict] = []
    placed: set[int] = set()
    for ps in plan["steps"]:
        o = planned_op.get(ps["uid"])
        if o:
            out.append(by_op[o["id"]])
            placed.add(o["id"])
        elif ps.get("source_uid") in proto_steps:
            out.append(proto_steps[ps["source_uid"]])
    for i, o in enumerate(ops):                                   # operations outside the plan, after the one before them
        if o["id"] in placed:
            continue
        before = next((by_op[x["id"]] for x in reversed(ops[:i]) if x["id"] in placed), None)
        out.insert(out.index(before) + 1 if before is not None else 0, by_op[o["id"]])
        placed.add(o["id"])
    return out


# ---------------------------------------------------------------- overview (before and after committing)
def _equipment_status(name: str, state: dict, today: date) -> str:
    """A warning when an instrument or column with this name is out of service or overdue for service."""
    low = name.lower()
    notes = []
    for e in state.get("equipment_instances") or []:
        names = [e.get("display_name"), e.get("model_name"), e.get("asset_tag"), e.get("label")]
        if any(n and (n.lower() in low or low in n.lower()) for n in names):
            if (e.get("status") or "Active") != "Active":
                notes.append(f"{e.get('label') or e.get('asset_tag')}: {e.get('status')}")
            due = e.get("next_service_due")
            if due:
                try:
                    days = (date.fromisoformat(due[:10]) - today).days
                except ValueError:
                    days = None
                if days is not None and days < 0:
                    notes.append(f"{e.get('asset_tag') or e.get('label')}: service overdue since {due[:10]}")
                elif days is not None and days <= 14:
                    notes.append(f"{e.get('asset_tag') or e.get('label')}: service due {due[:10]}")
    for c in state.get("column_instances") or []:
        names = [c.get("model_name"), c.get("asset_tag"), c.get("label")]
        if any(n and (n.lower() in low or low in n.lower()) for n in names) and (c.get("status") or "Active") != "Active":
            notes.append(f"{c.get('asset_tag') or c.get('label')}: {c.get('status')}")
    return "; ".join(notes)


def overview(steps: list[dict], final: list[str], state: dict | None = None, today: date | None = None) -> dict:
    state = state or db.state_payload()
    today = today or date.today()
    prepare: dict[str, list[str]] = {}
    equipment: dict[str, list[str]] = {}
    for i, s in enumerate(steps, 1):
        where = f"{i}. {s['name']}"
        for k in BUFFER_KEYS:
            v = (s.get("defaults") or {}).get(k)
            if v:
                prepare.setdefault(str(v), []).append(where)
        for m in s.get("materials") or []:
            prepare.setdefault(m, []).append(where)
        for k in EQUIPMENT_KEYS:
            v = (s.get("defaults") or {}).get(k)
            if v:
                equipment.setdefault(str(v), []).append(where)
    return {
        "steps": [{"no": i, "name": s["name"], "type": s["type"],
                   "settings": [{"key": k, "label": label("field", k), "value": v} for k, v in (s.get("defaults") or {}).items()],
                   "record": s.get("record") or [], "materials": s.get("materials") or [], "notes": s.get("notes") or ""}
                  for i, s in enumerate(steps, 1)],
        "prepare": [{"what": k, "steps": v} for k, v in prepare.items()],
        "equipment": [{"what": k, "steps": v, "warning": _equipment_status(k, state, today)} for k, v in equipment.items()],
        "final": [{"key": k, "label": FINAL[k]} for k in final if k in FINAL],
        "results_to_record": sum(len(s.get("record") or []) for s in steps) + len(final),
    }


def _plan_source(data: dict) -> tuple[str, dict | None, list[dict], list[str]]:
    if data.get("protocol_uid"):
        p = get_protocol(data["protocol_uid"])
        if p["status"] == "retired":
            raise ValueError("This protocol is retired: choose another one or plan an exploratory purification.")
        steps = [{**clean_step(s, keep_uid=False), "source_uid": s["uid"]} for s in p["steps"]]
        return "protocol", p, steps, p["final"]
    steps = [clean_step(s, keep_uid=False) for s in data.get("steps") or []]
    return "exploratory", None, steps, [k for k in (data.get("final") or meta()["default_final"]) if k in FINAL]


def preview(data: dict) -> dict:
    mode, p, steps, final = _plan_source(data)
    ov = overview(steps, final)
    ov.update({"mode": mode, "protocol": {"uid": p["uid"], "name": p["name"], "version": p["version"], "status": p["status"],
                                          "fixed": p["fixed"]} if p else None})
    return ov


def commit(data: dict) -> dict:
    """Create the purification and its plan."""
    mode, p, steps, final = _plan_source(data)
    pur = db.create_purification({"expression_batch_id": data.get("expression_batch_id"), "purification_date": data.get("purification_date"),
                                  "starting_material": data.get("starting_material"), "notes": data.get("notes"),
                                  "workflow_summary": " → ".join(s["name"] for s in steps) or None})
    author_uid, author_name = _author()
    now = db.utcnow()
    with db.transaction() as con:
        sha = _fix(con, p) if p else None                         # the version a plan follows is fixed from now on
        con.execute("""INSERT INTO purification_plans(uid,purification_id,mode,protocol_uid,protocol_name,protocol_version,protocol_status,
                       protocol_sha256,steps_json,final_json,notes,created_at,updated_at,created_by_uid,created_by_name)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (db.new_uid(), pur["id"], mode, p["uid"] if p else None, p["name"] if p else None, p["version"] if p else None,
                     p["status"] if p else None, sha, json.dumps(steps), json.dumps(final), _text(data.get("notes")), now, now,
                     author_uid, author_name))
    return {"purification_id": pur["id"], "purification_code": pur.get("purification_id"), "plan": status(pur["id"])}


# ---------------------------------------------------------------- following a plan
def _plan_row(con, purification_id: int):
    return con.execute("SELECT * FROM purification_plans WHERE purification_id=?", (purification_id,)).fetchone()


def _same(planned, actual) -> bool:
    if actual in (None, ""):
        return False
    try:
        return abs(float(planned) - float(actual)) < 1e-9
    except (TypeError, ValueError):
        return " ".join(str(planned).split()).lower() == " ".join(str(actual).split()).lower()


def _expert(report, entity, record_id) -> dict:
    for r in (report or {}).get("records") or []:
        if r.get("entity_type") == entity and r.get("record_id") == record_id:
            return r.get("fields") or {}
    return {}


def status(purification_id: int, state: dict | None = None, report: dict | None = None) -> dict | None:
    """The plan of a purification and how far it has got; None when the purification has no plan."""
    with db.connect() as con:
        row = _plan_row(con, purification_id)
        current = con.execute("SELECT version, status FROM protocols WHERE uid=?", (row["protocol_uid"],)).fetchone() \
            if row and row["protocol_uid"] else None
    if not row:
        return None
    plan = _row(row)
    plan["protocol_now"] = {"version": current[0], "status": current[1]} if current else None
    state = state or db.state_payload()
    if report is None:
        try:
            import reporting
            report = reporting.reporting_payload(state)
        except Exception:  # pragma: no cover
            report = None
    ops = sorted((o for o in state["operations"] if o["purification_id"] == purification_id), key=lambda o: o["operation_no"])
    linked = {o.get("plan_step_uid"): o for o in ops if o.get("plan_step_uid")}
    total = done = 0
    steps = []
    for i, s in enumerate(plan["steps"], 1):
        op = linked.get(s["uid"])
        results = []
        for r in s.get("record") or []:
            if r["kind"] == "expert" and not has_science():
                continue
            if r["kind"] == "field":
                ok = bool(op) and op.get(r["key"]) not in (None, "", [], {})
            elif r["kind"] == "expert":
                ok = bool(op) and _expert(report, "operations", op["id"]).get(r["key"]) not in (None, "")
            elif r["kind"] == "file":
                ok = bool(op) and any(seg.get("imported_file_id") or seg.get("chromatogram") for seg in op.get("fplc_run_segments") or [])
            else:
                ok = (s.get("custom_results") or {}).get(r["label"]) not in (None, "")
            results.append({**r, "recorded": ok, "value": (s.get("custom_results") or {}).get(r["label"]) if r["kind"] == "custom" else None})
            total += 1
            done += ok
        deviations = []
        if op:
            for k, v in (s.get("defaults") or {}).items():
                if not _same(v, op.get(k)):
                    deviations.append({"key": k, "label": label("field", k), "planned": v, "recorded": op.get(k)})
        steps.append({**s, "no": i, "operation_id": op["id"] if op else None, "operation_no": op["operation_no"] if op else None,
                      "results": results, "deviations": deviations,
                      "state": "recorded" if op else "to do"})
    finals = [po for po in state["pools"] if po["purification_id"] == purification_id
              and _expert(report, "pools", po["id"]).get("sample_role") == "final"]
    final_pool = finals[-1] if finals else None
    fp_fields = _expert(report, "pools", final_pool["id"]) if final_pool else {}
    final = []
    for k in plan["final"]:
        ok = {"final_pool": bool(final_pool),
              "final_volume": bool(final_pool) and final_pool.get("volume_ml") not in (None, ""),
              "final_concentration": bool(final_pool) and final_pool.get("concentration_mg_ml") not in (None, ""),
              "final_buffer": bool(final_pool) and bool(final_pool.get("buffer") or fp_fields.get("buffer_composition")),
              "final_purity": bool(final_pool) and fp_fields.get("purity_percent") not in (None, "")}.get(k, False)
        if k == "final_purity" and not has_science():
            continue
        final.append({"key": k, "label": FINAL[k], "recorded": ok})
        total += 1
        done += ok
    unplanned = [{"id": o["id"], "operation_no": o["operation_no"], "type": o["operation_type"]}
                 for o in ops if not o.get("plan_step_uid") or o.get("plan_step_uid") not in {s["uid"] for s in plan["steps"]}]
    plan.update({"steps": steps, "final_status": final, "results_total": total, "results_done": done, "unplanned": unplanned,
                 "complete": total > 0 and done == total})
    return plan


def update_step(purification_id: int, step_uid: str, data: dict) -> dict:
    with db.transaction() as con:
        row = _plan_row(con, purification_id)
        if not row:
            raise ValueError("This purification has no plan")
        steps = json.loads(row["steps_json"])
        step = next((s for s in steps if s["uid"] == step_uid), None)
        if not step:
            raise ValueError("Step not found in the plan")
        if "custom_results" in data:
            labels = {r["label"] for r in step.get("record") or [] if r["kind"] == "custom"}
            step["custom_results"] = {k: _text(v, 500) for k, v in (data.get("custom_results") or {}).items() if k in labels and _text(v, 500)}
        if "deviation_note" in data:
            step["deviation_note"] = _text(data.get("deviation_note"))
        con.execute("UPDATE purification_plans SET steps_json=?, updated_at=? WHERE id=?", (json.dumps(steps), db.utcnow(), row["id"]))
    return status(purification_id)


def add_step(purification_id: int, step: dict) -> dict:
    new = clean_step(step, keep_uid=False)
    new["added_after_commit"] = True
    with db.transaction() as con:
        row = _plan_row(con, purification_id)
        if not row:
            raise ValueError("This purification has no plan")
        steps = json.loads(row["steps_json"]) + [new]
        con.execute("UPDATE purification_plans SET steps_json=?, updated_at=? WHERE id=?", (json.dumps(steps), db.utcnow(), row["id"]))
    return status(purification_id)


# ---------------------------------------------------------------- printable bench sheet
def _e(v) -> str:
    return html.escape("" if v is None else str(v), quote=True)


SHEET_CSS = """
*{box-sizing:border-box}body{margin:0;font:13px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1d2b31;background:#eef2f3}
.toolbar{position:sticky;top:0;padding:10px 16px;background:#fff;border-bottom:1px solid #d7e0e3}
.toolbar button{font:inherit;padding:6px 12px;border-radius:8px;border:1px solid #176b63;background:#176b63;color:#fff;cursor:pointer}
.paper{max-width:860px;margin:16px auto;background:#fff;padding:26px 32px;border:1px solid #d7e0e3;border-radius:10px}
h1{font-size:20px;margin:0 0 4px}h2{font-size:15px;margin:18px 0 6px;border-top:1px solid #d7e0e3;padding-top:10px}
.muted{color:#5b6b72}table{border-collapse:collapse;width:100%;margin:4px 0 8px}
td,th{border:1px solid #c9d4d7;padding:4px 6px;text-align:left;vertical-align:top}th{background:#f4f7f7;width:38%}
td.blank{height:24px}.box{display:inline-block;width:12px;height:12px;border:1.5px solid #1d2b31;margin-right:6px;vertical-align:-2px}
.warn{color:#9a5b00}.step{break-inside:avoid}
@page{size:A4;margin:14mm}@media print{body{background:#fff}.toolbar{display:none}.paper{margin:0;border:0;padding:0;max-width:none}}
"""


def bench_sheet(purification_id: int) -> tuple[str, str]:
    plan = status(purification_id)
    if not plan:
        raise ValueError("This purification has no plan")
    state = db.state_payload()
    pur = next(p for p in state["purifications"] if p["id"] == purification_id)
    ov = overview(plan["steps"], [f["key"] for f in plan["final_status"]], state)
    source = (f"Protocol: {plan['protocol_name']} (version {plan['protocol_version']}, {plan['protocol_status']}"
              + (f", fingerprint {plan['protocol_sha256'][:12]}" if plan.get("protocol_sha256") else "") + ")"
              if plan["mode"] == "protocol" else "Exploratory: steps written for this purification")
    h = [f"<h1>{_e(pur.get('construct_target'))} · {_e(pur['purification_id'])}</h1>",
         f"<p class='muted'>{_e(source)} · expression {_e(pur.get('expression_id'))} · planned for {_e(pur.get('purification_date') or '—')}"
         f"{' · starting material: ' + _e(pur.get('starting_material')) if pur.get('starting_material') else ''}</p>"]
    if ov["prepare"]:
        h.append("<h2>Prepare</h2><table>" + "".join(
            f"<tr><td><span class='box'></span>{_e(x['what'])}</td><td class='muted'>{_e(', '.join(x['steps']))}</td></tr>" for x in ov["prepare"]) + "</table>")
    if ov["equipment"]:
        h.append("<h2>Equipment</h2><table>" + "".join(
            f"<tr><td><span class='box'></span>{_e(x['what'])}</td><td class='muted'>{_e(', '.join(x['steps']))}"
            f"{'<br><span class=warn>' + _e(x['warning']) + '</span>' if x['warning'] else ''}</td></tr>" for x in ov["equipment"]) + "</table>")
    for s in plan["steps"]:
        rows = "".join(f"<tr><th>{_e(label('field', k))}</th><td>{_e(v)}</td></tr>" for k, v in (s.get("defaults") or {}).items())
        res = "".join(f"<tr><th>{_e(r['label'])}</th><td class='blank'></td></tr>" for r in s.get("results") or [])
        kind = "" if s["type"] == s["name"] else f" <span class='muted'>({_e(s['type'])})</span>"
        h.append(f"<div class='step'><h2>Step {s['no']} · {_e(s['name'])}{kind}</h2>"
                 + (f"<p>{_e(s['notes'])}</p>" if s.get("notes") else "")
                 + (f"<table><tr><th colspan=2>Planned settings</th></tr>{rows}</table>" if rows else "")
                 + (f"<table><tr><th colspan=2>Results to record</th></tr>{res}</table>" if res else "")
                 + "<table><tr><th>Changes from the plan, and why</th><td class='blank'></td></tr>"
                   "<tr><th>Done by · date and time</th><td class='blank'></td></tr></table></div>")
    if plan["final_status"]:
        h.append("<h2>Final product</h2><table>" + "".join(f"<tr><th>{_e(f['label'])}</th><td class='blank'></td></tr>"
                                                           for f in plan["final_status"]) + "</table>")
    h.append(f"<p class='muted'>Bench sheet printed from PurifyLog {db.APP_VERSION}. Copy the results into PurifyLog: "
             "the purification page shows what is still missing.</p>")
    page = (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
            f"<title>{_e(pur['purification_id'])} · bench sheet</title><style>{SHEET_CSS}</style></head><body>"
            "<div class='toolbar'><button id='print' type='button'>Print</button></div>"
            f"<main class='paper'>{''.join(h)}</main>"
            "<script>document.getElementById('print').onclick=function(){window.print()};</script></body></html>")
    return f"{pur['purification_id']}_bench_sheet.html", page


def protocol_page(uid: str, version: int | None = None) -> tuple[str, str]:
    """A protocol (one fixed version, or the current content) as a printable page."""
    v = get_version(uid, version)
    working = v.get("is_working_copy")
    if working:
        state_line = (f"Version {v['version']}, fixed" if v.get("fixed") else f"Version {v['version']}, not fixed yet (still being edited)")
    else:
        state_line = (f"Version {v['version']}, fixed on {str(v['fixed_at'])[:10]}" + (f" by {v['fixed_by_name']}" if v.get("fixed_by_name") else "")
                      + f" · fingerprint {v['content_sha256'][:16]}")
    h = [f"<h1>{_e(v['name'])}</h1>",
         f"<p class='muted'>{_e(state_line)} · status when fixed: {_e(v.get('status'))}</p>" if not working else
         f"<p class='muted'>{_e(state_line)} · {_e(v.get('status'))}</p>"]
    if v.get("purpose"):
        h.append(f"<p>{_e(v['purpose'])}</p>")
    if v.get("reference"):
        h.append(f"<p class='muted'>Reference: {_e(v['reference'])}</p>")
    if v.get("change_note"):
        h.append(f"<p class='muted'>What changed in this version: {_e(v['change_note'])}</p>")
    ov = overview(v["steps"], v["final"], {})
    if ov["prepare"]:
        h.append("<h2>Prepare</h2><table>" + "".join(f"<tr><td>{_e(x['what'])}</td><td class='muted'>{_e(', '.join(x['steps']))}</td></tr>"
                                                    for x in ov["prepare"]) + "</table>")
    for st in ov["steps"]:
        rows = "".join(f"<tr><th>{_e(x['label'])}</th><td>{_e(x['value'])}</td></tr>" for x in st["settings"])
        kind = "" if st["type"] == st["name"] else f" <span class='muted'>({_e(st['type'])})</span>"
        h.append(f"<div class='step'><h2>Step {st['no']} · {_e(st['name'])}{kind}</h2>"
                 + (f"<p>{_e(st['notes'])}</p>" if st.get("notes") else "")
                 + (f"<table><tr><th colspan=2>Settings</th></tr>{rows}</table>" if rows else "")
                 + ("<p><b>Record:</b> " + _e(", ".join(r["label"] for r in st["record"])) + "</p>" if st["record"] else "")
                 + "</div>")
    if ov["final"]:
        h.append("<h2>The final product must have</h2><ul>" + "".join(f"<li>{_e(f['label'])}</li>" for f in ov["final"]) + "</ul>")
    h.append(f"<p class='muted'>Printed from PurifyLog {db.APP_VERSION}.</p>")
    title = f"{v['name']} · v{v['version']}"
    page = (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
            f"<title>{_e(title)}</title><style>{SHEET_CSS}</style></head><body>"
            "<div class='toolbar'><button id='print' type='button'>Print</button></div>"
            f"<main class='paper'>{''.join(h)}</main>"
            "<script>document.getElementById('print').onclick=function(){window.print()};</script></body></html>")
    safe = "".join(ch if ch.isalnum() else "_" for ch in v["name"])[:60]
    return f"{safe}_v{v['version']}.html", page


def report_data(purification_id: int, state: dict, report: dict | None) -> dict | None:
    """What the experiment report says about the plan: the protocol and version followed, and, step by step, what was
    recorded, what differed from the plan (and why) and what is missing. None when the purification had no plan."""
    plan = status(purification_id, state, report)
    if not plan:
        return None
    steps = []
    for st in plan["steps"]:
        row = {"no": st["no"], "name": st["name"]}
        row.update({k: v for k, v in {
            "type": st["type"], "operation_no": st["operation_no"],
            "added_after_commit": bool(st.get("added_after_commit")),
            "missing": [r["label"] for r in st["results"] if not r["recorded"]],
            "custom_results": [{"label": r["label"], "value": r["value"]} for r in st["results"] if r["kind"] == "custom" and r["recorded"]],
            "deviations": [{"label": d["label"], "planned": d["planned"], "recorded": d["recorded"]} for d in st["deviations"]],
            "deviation_note": st.get("deviation_note") or "",
        }.items() if v not in (None, "", [], False)})
        steps.append(row)
    return {k: v for k, v in {
        "mode": plan["mode"],
        "protocol": {k: v for k, v in {"uid": plan.get("protocol_uid"), "name": plan.get("protocol_name"), "version": plan.get("protocol_version"),
                                       "status": plan.get("protocol_status"), "sha256": plan.get("protocol_sha256")}.items() if v not in (None, "")}
                    if plan["mode"] == "protocol" else None,
        "steps": steps,
        "final_missing": [f["label"] for f in plan["final_status"] if not f["recorded"]],
        "unplanned": [u["operation_no"] for u in plan["unplanned"]],
        "results_total": plan["results_total"], "results_done": plan["results_done"],
    }.items() if v is not None}


# ---------------------------------------------------------------- moving between databases (JSON export/import)
def export_rows() -> dict:
    with db.connect() as con:
        protocols = [_row(r) for r in con.execute("SELECT * FROM protocols ORDER BY id")]
        fixed = [_version_row(r) for r in con.execute("SELECT * FROM protocol_versions ORDER BY protocol_uid, version")]
        plans = []
        for r in con.execute("SELECT pp.*, p.uid AS purification_uid FROM purification_plans pp JOIN purifications p ON p.id=pp.purification_id"):
            d = _row(r)
            d.pop("id"), d.pop("purification_id")
            plans.append(d)
    for p in protocols:
        p.pop("id")
    return {"protocols": protocols, "versions": fixed, "plans": plans}


def import_rows(data: dict | None) -> dict:
    data = data or {}
    added = {"protocols": 0, "versions": 0, "plans": 0}
    with db.transaction() as con:
        known = {r[0] for r in con.execute("SELECT uid FROM protocols")}
        for p in data.get("protocols") or []:
            if p.get("uid") in known:
                continue
            con.execute("""INSERT INTO protocols(uid,name,status,version,purpose,reference,steps_json,final_json,change_note,created_at,
                           updated_at,created_by_uid,created_by_name) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (p["uid"], p["name"], p.get("status") or "draft", p.get("version") or 1, p.get("purpose"), p.get("reference"),
                         json.dumps(p.get("steps") or []), json.dumps(p.get("final") or []), p.get("change_note"),
                         p.get("created_at") or db.utcnow(), p.get("updated_at") or db.utcnow(), p.get("created_by_uid"),
                         p.get("created_by_name")))
            added["protocols"] += 1
        for v in data.get("versions") or []:
            if content_sha256(v) != v.get("content_sha256"):
                raise ValueError(f"Version {v.get('version')} of protocol {v.get('name')} does not match its fingerprint: "
                                 "the file was changed after it was exported.")
            cur = con.execute("""INSERT OR IGNORE INTO protocol_versions(protocol_uid,version,name,status,purpose,reference,steps_json,
                                 final_json,change_note,fixed_at,fixed_by_uid,fixed_by_name,content_sha256) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                              (v["protocol_uid"], v["version"], v["name"], v.get("status") or "established", v.get("purpose"), v.get("reference"),
                               json.dumps(v.get("steps") or []), json.dumps(v.get("final") or []), v.get("change_note"), v["fixed_at"],
                               v.get("fixed_by_uid"), v.get("fixed_by_name"), v["content_sha256"]))
            added["versions"] += cur.rowcount
        known_plans = {r[0] for r in con.execute("SELECT uid FROM purification_plans")}
        for pl in data.get("plans") or []:
            pur = con.execute("SELECT id FROM purifications WHERE uid=?", (pl.get("purification_uid"),)).fetchone()
            if not pur or pl.get("uid") in known_plans:
                continue
            con.execute("""INSERT INTO purification_plans(uid,purification_id,mode,protocol_uid,protocol_name,protocol_version,protocol_status,
                           protocol_sha256,steps_json,final_json,notes,created_at,updated_at,created_by_uid,created_by_name)
                           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (pl["uid"], pur[0], pl["mode"], pl.get("protocol_uid"), pl.get("protocol_name"), pl.get("protocol_version"),
                         pl.get("protocol_status"), pl.get("protocol_sha256"), json.dumps(pl.get("steps") or []), json.dumps(pl.get("final") or []), pl.get("notes"),
                         pl.get("created_at") or db.utcnow(), pl.get("updated_at") or db.utcnow(), pl.get("created_by_uid"),
                         pl.get("created_by_name")))
            added["plans"] += 1
        fix_used_versions(con)                                   # from an export made before v0.6.1, which had no versions
    return added
