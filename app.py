from __future__ import annotations

import argparse
import base64
import json
import io
import hashlib
import zipfile
import mimetypes
import os
import re
import shutil
import sys
import threading
import time
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import urllib.parse
from urllib.parse import parse_qs, urlparse

import db
import demo
import lab_inventory
import editions
import orcid
import reporting
import sequtils
import help_texts

if editions.has("science"):
    import ml_export
if editions.has("server"):
    import auth
    import server_config
if editions.has("lab"):
    import inventory_export
    import lab_ops
    import labels
import browser
import chromatogram
import experiment_report
import protocols
import xlsx_io
from buffers import parse_buffer, format_buffer
from unicorn_parser import PARSER_VERSION, method_for_frontend, parse_unicorn_bytes

BASE_DIR = Path(__file__).resolve().parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
STATIC_DIR = RESOURCE_DIR / "static"


def _inside(path: Path, folder: Path) -> bool:
    """Path.is_relative_to, which Python 3.8 does not have."""
    try:
        path.relative_to(folder)
        return True
    except ValueError:
        return False


def json_bytes(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, indent=None, separators=(",", ":")).encode("utf-8")


def safe_filename(name: str) -> str:
    name = Path(name or "upload.zip").name
    return re.sub(r"[^A-Za-z0-9._() -]+", "_", name)[:180] or "upload.zip"


def parse_instrument_file(filename: str, raw: bytes) -> tuple[dict, str]:
    """ÄKTA UNICORN ZIPs go to the UNICORN reader; every other export
    (CSV/TXT/ASC curves, AIA .cdf, .xlsx/.ods) to the vendor-neutral reader."""
    if raw[:2] == b"PK" and not chromatogram.is_spreadsheet(raw, filename):
        return parse_unicorn_bytes(raw, filename), PARSER_VERSION
    return chromatogram.parse_chromatogram_bytes(raw, filename), f"chromatogram {chromatogram.PARSER_VERSION}"


def store_imported_file(filename: str, raw: bytes) -> dict:
    parsed, parser_version = parse_instrument_file(filename, raw)
    sha = parsed["sha256"]
    stored_name = f"{sha[:16]}__{safe_filename(filename)}"
    stored_path = db.IMPORT_DIR / stored_name
    if not stored_path.exists():
        stored_path.write_bytes(raw)
    with db.transaction() as con:
        row = con.execute("SELECT id FROM imported_files WHERE sha256=?", (sha,)).fetchone()
        metadata = parsed
        if row:
            file_id = int(row[0])
            con.execute(
                "UPDATE imported_files SET original_filename=?,file_kind=?,stored_path=?,parser_version=?,parse_status=?,metadata_json=? WHERE id=?",
                (filename, parsed["kind"], str(stored_path), parser_version, "parsed", db.jdumps(metadata), file_id),
            )
        else:
            cur = con.execute(
                """INSERT INTO imported_files(sha256,original_filename,file_kind,stored_path,imported_at,parser_version,parse_status,metadata_json)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (sha, filename, parsed["kind"], str(stored_path), db.utcnow(), parser_version, "parsed", db.jdumps(metadata)),
            )
            file_id = int(cur.lastrowid)
    result = {"imported_file_id": file_id, "kind": parsed["kind"], "sha256": sha, "filename": filename, "parsed": parsed}
    if parsed["kind"] in ("result", "chromatogram"):
        seg = dict(parsed.get("run_segment") or {})
        seg["imported_file_id"] = file_id
        result["run_segment"] = seg
        if parsed["kind"] == "chromatogram":
            result.pop("parsed", None)  # the summary is already in run_segment
    elif parsed["kind"] == "method":
        mf = method_for_frontend(parsed)
        mf["imported_method"]["imported_file_id"] = file_id
        result.update(mf)
    return result


def import_state(payload: dict) -> dict:
    """Best-effort import for portable/professional JSON into an EMPTY DB.

    Internal row numbers are regenerated so referential integrity remains valid;
    persistent IDs (uid), people and lab settings are carried over. The audit
    history is not imported (a full backup keeps it).
    """
    state = payload.get("state") or payload.get("data") or payload
    if not isinstance(state, dict):
        raise ValueError("Invalid PurifyLog JSON payload")
    with db.connect() as con:
        if con.execute("SELECT COUNT(*) FROM constructs").fetchone()[0]:
            raise ValueError("Professional JSON import currently requires an empty database")
    # Persistent IDs travel with the records (key _uid); physical samples are matched by sample code.
    db._import_state.sample_uids = {s.get("sample_code"): s.get("uid") for s in state.get("physical_samples") or [] if s.get("uid")}
    try:
        return _import_state_records(payload, state)
    finally:
        db._import_state.sample_uids = {}


def _carry(record: dict) -> dict:
    x = dict(record)
    x["_uid"] = record.get("uid")
    return x


def _import_state_records(payload: dict, state: dict) -> dict:
    people_map = {}
    for person in state.get("people") or []:
        with db.connect() as con:
            row = None
            if person.get("orcid"):
                row = con.execute("SELECT id FROM people WHERE orcid=?", (person["orcid"],)).fetchone()
            if not row and person.get("google_scholar_id"):
                row = con.execute("SELECT id FROM people WHERE google_scholar_id=?", (person["google_scholar_id"],)).fetchone()
        people_map[person.get("id")] = int(row[0]) if row else db.create_person(_carry(person))["id"]
    settings = state.get("settings") or {}
    if any(settings.get(k) for k in db.SETTING_KEYS):
        db.save_settings({k: settings.get(k) or "" for k in db.SETTING_KEYS})
    # Import relational lab setup/reference records first. The database is
    # technically "empty" of experiments but contains seeded defaults, so map
    # matching names/models instead of creating duplicates.
    manufacturer_map = {}
    category_map = {}
    technique_map = {}
    equipment_model_map = {}
    column_model_map = {}

    with db.transaction() as con:
        for m in state.get("manufacturers") or []:
            name = str(m.get("name") or "").strip()
            if not name:
                continue
            row = con.execute("SELECT id FROM manufacturers WHERE name=?", (name,)).fetchone()
            if row:
                new_id = int(row[0])
                con.execute("UPDATE manufacturers SET legacy_name=COALESCE(legacy_name,?),website=COALESCE(website,?),notes=COALESCE(notes,?) WHERE id=?",
                            (m.get("legacy_name"),m.get("website"),m.get("notes"),new_id))
            else:
                cur = con.execute("INSERT INTO manufacturers(name,legacy_name,website,notes) VALUES(?,?,?,?)", (name,m.get("legacy_name"),m.get("website"),m.get("notes")))
                new_id = int(cur.lastrowid)
            manufacturer_map[m.get("id")] = new_id

        for c in state.get("equipment_categories") or []:
            name = str(c.get("name") or "").strip()
            if not name:
                continue
            con.execute("INSERT OR IGNORE INTO equipment_categories(name,notes) VALUES(?,?)", (name,c.get("notes")))
            new_id = int(con.execute("SELECT id FROM equipment_categories WHERE name=?",(name,)).fetchone()[0])
            category_map[c.get("id")] = new_id

        for t in state.get("separation_techniques") or []:
            name = str(t.get("name") or "").strip()
            if not name:
                continue
            con.execute("INSERT OR IGNORE INTO separation_techniques(name) VALUES(?)", (name,))
            new_id = int(con.execute("SELECT id FROM separation_techniques WHERE name=?",(name,)).fetchone()[0])
            technique_map[t.get("id")] = new_id

        # Reusable lookup/library items are cheap and duplicate-safe.
        for item in state.get("libraries") or []:
            category = str(item.get("category") or "").strip(); value = str(item.get("value") or "").strip()
            if category and value:
                con.execute("INSERT OR IGNORE INTO lookup_values(category,value,notes,created_at) VALUES(?,?,?,?)",
                            (category,value,item.get("notes"),item.get("created_at") or db.utcnow()))

    # Equipment models use the mapped normalized parents.
    for em in state.get("equipment_models") or []:
        mfr_id = manufacturer_map.get(em.get("manufacturer_id"))
        if not mfr_id:
            mfr = next((x for x in state.get("manufacturers") or [] if x.get("name")==em.get("manufacturer")),None)
            mfr_id = manufacturer_map.get(mfr.get("id")) if mfr else None
        cat_id = category_map.get(em.get("category_id"))
        if not cat_id:
            cat = next((x for x in state.get("equipment_categories") or [] if x.get("name")==em.get("category")),None)
            cat_id = category_map.get(cat.get("id")) if cat else None
        if not mfr_id or not cat_id or not em.get("model_name"):
            continue
        with db.connect() as con:
            existing = con.execute("SELECT id FROM equipment_models WHERE manufacturer_id=? AND category_id=? AND model_name=?",(mfr_id,cat_id,em.get("model_name"))).fetchone()
        if existing:
            equipment_model_map[em.get("id")] = int(existing[0])
        else:
            rec = db.create_equipment_model({"manufacturer_id":mfr_id,"category_id":cat_id,"model_name":em.get("model_name"),"legacy_brand":em.get("legacy_brand"),"product_code":em.get("product_code"),"specifications":em.get("specifications") or {},"notes":em.get("notes")})
            equipment_model_map[em.get("id")] = rec["id"]

    # Physical equipment instances.
    for ei in state.get("equipment_instances") or []:
        mid = equipment_model_map.get(ei.get("equipment_model_id"))
        if mid:
            try:
                db.create_equipment_instance({"equipment_model_id":mid,"asset_tag":ei.get("asset_tag"),"display_name":ei.get("display_name"),"serial_number":ei.get("serial_number"),"status":ei.get("status"),"notes":ei.get("notes"),"location":ei.get("location") or {},"last_service_date":ei.get("last_service_date"),"next_service_due":ei.get("next_service_due"),"_uid":ei.get("uid")})
            except Exception:
                pass

    # Rotor models and compatibility. Compatibility model IDs are remapped.
    rotor_map = {}
    for r in state.get("rotor_models") or []:
        mfr_id = manufacturer_map.get(r.get("manufacturer_id"))
        if not mfr_id and r.get("manufacturer"):
            with db.connect() as con:
                row=con.execute("SELECT id FROM manufacturers WHERE name=?",(r.get("manufacturer"),)).fetchone();mfr_id=int(row[0]) if row else None
        if not mfr_id or not r.get("name"):
            continue
        with db.connect() as con:
            existing=con.execute("SELECT id FROM rotor_models WHERE manufacturer_id=? AND name=?",(mfr_id,r.get("name"))).fetchone()
        if existing:
            rotor_map[r.get("id")]=int(existing[0])
        else:
            rec=db.create_rotor_model({"manufacturer_id":mfr_id,"name":r.get("name"),"rotor_type":r.get("rotor_type"),"max_rpm":r.get("max_rpm"),"max_rcf_xg":r.get("max_rcf_xg"),"capacity":r.get("capacity"),"notes":r.get("notes")})
            rotor_map[r.get("id")]=rec["id"]
    with db.transaction() as con:
        for link in state.get("equipment_rotor_compatibility") or []:
            emid=equipment_model_map.get(link.get("equipment_model_id"));rid=rotor_map.get(link.get("rotor_model_id"))
            if emid and rid:
                con.execute("INSERT OR IGNORE INTO equipment_rotor_compatibility(equipment_model_id,rotor_model_id) VALUES(?,?)",(emid,rid))

    # Column models / physical columns.
    for cm in state.get("column_models") or []:
        mfr_id = manufacturer_map.get(cm.get("manufacturer_id"))
        if not mfr_id:
            mfr = next((x for x in state.get("manufacturers") or [] if x.get("name")==cm.get("manufacturer")),None)
            mfr_id = manufacturer_map.get(mfr.get("id")) if mfr else None
        tid = technique_map.get(cm.get("technique_id"))
        if not tid and cm.get("technique"):
            with db.connect() as con:
                row=con.execute("SELECT id FROM separation_techniques WHERE name=?",(cm.get("technique"),)).fetchone();tid=int(row[0]) if row else None
        if not mfr_id or not cm.get("name"):
            continue
        with db.connect() as con:
            existing=con.execute("SELECT id FROM column_models WHERE manufacturer_id=? AND name=?",(mfr_id,cm.get("name"))).fetchone()
        if existing:
            column_model_map[cm.get("id")] = int(existing[0])
        else:
            rec=db.create_column_model({"manufacturer_id":mfr_id,"technique_id":tid,"name":cm.get("name"),"legacy_brand":cm.get("legacy_brand"),"product_code":cm.get("product_code"),"column_volume_ml":cm.get("volume"),"recommended_flow_ml_min":cm.get("rec_flow"),"max_flow_ml_min":cm.get("max_flow"),"pressure_reference_mpa":cm.get("pressure_limit_mpa"),"pressure_reference_type":cm.get("spec_kind"),"media_name":cm.get("media_name"),"source_note":cm.get("source_note"),"notes":cm.get("notes")})
            column_model_map[cm.get("id")] = rec["id"]
    for ci in state.get("column_instances") or []:
        mid=column_model_map.get(ci.get("column_model_id"))
        if mid:
            try:
                db.create_column_instance({"column_model_id":mid,"asset_tag":ci.get("asset_tag"),"serial_number":ci.get("serial_number"),"first_used_date":ci.get("first_used_date"),"run_count":ci.get("run_count"),"status":ci.get("status"),"notes":ci.get("notes"),"location":ci.get("location") or {},"last_cleaned_date":ci.get("last_cleaned_date"),"_uid":ci.get("uid")})
            except Exception:
                pass

    construct_map = {}
    for chem in state.get("chemicals") or []:
        if chem.get("name"):
            with db.transaction() as con:
                con.execute("INSERT OR IGNORE INTO chemicals(name) VALUES(?)", (chem["name"],))
                con.execute("UPDATE chemicals SET synonyms=COALESCE(?,synonyms),chebi_id=COALESCE(?,chebi_id),pubchem_cid=COALESCE(?,pubchem_cid),notes=COALESCE(?,notes) WHERE name=?",
                            (chem.get("synonyms"), chem.get("chebi_id"), chem.get("pubchem_cid"), chem.get("notes"), chem["name"]))
    for host in state.get("host_strains") or []:
        if host.get("name") and (host.get("ncbi_taxonomy_id") or host.get("cellosaurus_id") or host.get("organism") or host.get("genotype")):
            with db.transaction() as con:
                hid = db.ensure_host_strain(con, host["name"])
                con.execute("UPDATE host_strains SET organism=COALESCE(organism,?),genotype=COALESCE(genotype,?),ncbi_taxonomy_id=COALESCE(ncbi_taxonomy_id,?),cellosaurus_id=COALESCE(cellosaurus_id,?) WHERE id=?",
                            (host.get("organism"), host.get("genotype"), host.get("ncbi_taxonomy_id"), host.get("cellosaurus_id"), hid))
    for c in reversed(state.get("constructs") or []):
        rec = db.create_construct(_carry(c))
        construct_map[c.get("id")] = rec["id"]
    plate_map = {}
    for p in reversed(state.get("plates") or []):
        x = _carry(p); x["construct_id"] = construct_map.get(p.get("construct_id"))
        rec = db.create_plate(x); plate_map[p.get("id")] = rec["id"]
    expr_map = {}
    for e in reversed(state.get("expressions") or []):
        x = _carry(e); x["construct_id"] = construct_map.get(e.get("construct_id")); x["source_plate_id"] = plate_map.get(e.get("source_plate_id"))
        rec = db.create_expression(x); expr_map[e.get("id")] = rec["id"]
    pur_map = {}
    pending_source = []
    for p in reversed(state.get("purifications") or []):
        x = _carry(p); x["expression_batch_id"] = expr_map.get(p.get("expression_batch_id")); x["source_pool_id"] = None
        rec = db.create_purification(x); pur_map[p.get("id")] = rec["id"]
        if p.get("source_pool_id"): pending_source.append((rec["id"], p.get("source_pool_id")))
    op_map = {}
    for o in state.get("operations") or []:
        x = _carry(o); x["purification_id"] = pur_map.get(o.get("purification_id"))
        # A JSON export does not carry the original immutable UNICORN ZIP bytes,
        # so imported-file foreign keys cannot safely be reused in a new DB.
        if isinstance(x.get("fplc_method"), dict):
            x["fplc_method"] = dict(x["fplc_method"]); x["fplc_method"]["imported_file_id"] = None
        if isinstance(x.get("fplc_run_segments"), list):
            x["fplc_run_segments"] = [dict(seg, imported_file_id=None) for seg in x["fplc_run_segments"]]
        rec = db.create_operation(x); op_map[o.get("id")] = rec["id"]
    pool_map = {}
    # parents require iterative import
    remaining = list(reversed(state.get("pools") or []))
    for _ in range(len(remaining) + 2):
        if not remaining: break
        next_remaining=[]
        progress=False
        for p in remaining:
            old_parent=p.get("parent_pool_id")
            if old_parent and old_parent not in pool_map:
                next_remaining.append(p); continue
            x=_carry(p);x["purification_id"]=pur_map.get(p.get("purification_id"));x["parent_pool_id"]=pool_map.get(old_parent)
            tubes=p.get("aliquots") or []
            if len(tubes)==1 and tubes[0].get("sample_code")==p.get("pool_id"):
                # single-tube pool: recreate the tube under the pool's own code, not as aliquot A01
                x["aliquots"]=[]; x["location"]=tubes[0].get("location") or p.get("location") or {}
            rec=db.create_pool(x);pool_map[p.get("id")]=rec["id"];progress=True
        remaining=next_remaining
        if not progress: break
    if remaining:
        raise ValueError("Pool import contains missing parents or a lineage cycle. Nothing was imported.")
    with db.transaction() as con:
        for new_pur, old_pool in pending_source:
            if old_pool in pool_map:
                con.execute("UPDATE purifications SET source_pool_id=? WHERE id=?", (pool_map[old_pool], new_pur))
    maps = {"constructs":construct_map,"expressions":expr_map,"purifications":pur_map,"operations":op_map,"pools":pool_map}
    for key, metadata in (payload.get("reporting_metadata") or {}).items():
        entity, old_id = key.split(":",1)
        mapped = maps.get(entity, {}).get(int(old_id))
        if mapped is None:
            raise ValueError(f"Unresolved reporting record: {key}")
        reporting.save_metadata({"entity_type":entity,"record_id":mapped,"expected_revision":0,"fields":metadata["fields"]})
    if payload.get("outcome_definitions"):
        reporting.save_outcome_definitions({"items": payload["outcome_definitions"]})
    maintenance = db.import_maintenance_events(state.get("maintenance_events") or [])
    reports = experiment_report.import_rows(payload.get("experiment_reports") or [])
    planning = protocols.import_rows(payload.get("planning"))
    return {"ok": True, "maintenance_events": maintenance, "experiment_reports": reports, "protocols": planning["protocols"],
            "protocol_versions": planning["versions"], "plans": planning["plans"], "people": len(people_map), "constructs": len(construct_map), "plates": len(plate_map), "expressions": len(expr_map), "purifications": len(pur_map), "operations": len(op_map), "pools": len(pool_map)}


# ---------------------------------------------------------------- analysis helpers
def construct_history(state: dict, report: dict) -> dict[int, dict]:
    """What happened to each construct: expression systems, outcomes, best yield."""
    yields = {y["purification_id"]: y for y in report["yields"]}
    out: dict[int, dict] = {}
    for r in report["expert_records"]:
        h = out.setdefault(r["construct_id"], {"records": 0, "systems": set(), "outcomes": {}, "levels": {}, "purified": 0, "best_yield_mg_per_l": None, "attempts": []})
        h["records"] += 1
        if r["system"]:
            h["systems"].add(r["system"])
        if r["outcome"]:
            h["outcomes"][r["outcome"]] = h["outcomes"].get(r["outcome"], 0) + 1
        level = r["values"].get("E13")
        if level:
            h["levels"][level] = h["levels"].get(level, 0) + 1
        if r["values"].get("P4") == "yes":
            h["purified"] += 1
        y = yields.get(r["purification_id"], {}).get("mg_per_l") if r["purification_id"] else None
        if y is not None and (h["best_yield_mg_per_l"] is None or y > h["best_yield_mg_per_l"]):
            h["best_yield_mg_per_l"] = round(y, 2)
        h["attempts"].append({"record": r["record_code"], "expression_id": r["expression_id"], "system": r["system"], "scale": r["scale"],
                              "host": r["values"].get("E1"), "temperature": r["values"].get("E4"), "induction": r["values"].get("EB3"),
                              "medium": r["values"].get("E2"), "expression_time": r["values"].get("E8"), "outcome": r["outcome"],
                              "soluble_expression": level, "purified": r["values"].get("P4"), "steps": [x for x in (r["values"].get("P1"), r["values"].get("P8"), r["values"].get("P11")) if x],
                              "yield_mg_per_l": round(y, 2) if y is not None else None})
    for h in out.values():
        h["systems"] = sorted(h["systems"])
        h["attempts"].sort(key=attempt_rank)
        h["best_attempt"] = h["attempts"][0] if h["attempts"] and attempt_rank(h["attempts"][0])[0] < 3 else None
    return out


LEVEL_RANK = {"high": 0, "medium": 1, "low": 2, "none": 3}


def attempt_rank(a: dict) -> tuple:
    """Best first: purified with the highest yield, then success, partial, soluble expression; negatives last."""
    if a.get("purified") == "yes" or a.get("yield_mg_per_l") is not None:
        tier = 0
    elif a.get("outcome") == "success":
        tier = 1
    elif a.get("outcome") == "partial" or a.get("soluble_expression") in ("high", "medium", "low"):
        tier = 2
    else:
        tier = 3
    return (tier, -(a.get("yield_mg_per_l") or 0), LEVEL_RANK.get(a.get("soluble_expression"), 4))


def sequence_search(body: dict) -> dict:
    state = db.state_payload()
    exclude = int(body.get("construct_id") or 0) or None
    query = body.get("sequence")
    if not str(query or "").strip() and exclude:
        query = next((c.get("sequence") for c in state["constructs"] if c["id"] == exclude), None)
        if not query:
            raise ValueError("This construct has no sequence to search with")
    limit = max(1, min(int(body.get("limit") or 10), 50))
    targets = [{"id": c["id"], "code": c["internal_id"], "target": c["target_name"], "uid": c.get("uid"), "sequence": c["sequence"]}
               for c in state["constructs"] if c.get("sequence") and c["id"] != exclude]
    result = sequtils.search(query, targets, limit=limit)
    history = construct_history(state, reporting.reporting_payload(state))
    for hit in result["hits"]:
        hit["history"] = history.get(hit["id"], {"records": 0, "attempts": []})
    return result


# ---------------------------------------------------------------- shared server (module "server"; see auth.py)
CONFIG = None          # server_config.ServerConfig when the edition has the server module
PUBLIC_API = {"/api/session", "/api/help", "/api/health"}


def server_mode() -> bool:
    return CONFIG is not None and CONFIG.mode == "server"


def auth_errors():
    return (auth.AuthError, auth.Forbidden) if editions.has("server") else ()


def host_allowed(host_header) -> bool:
    if CONFIG is not None:
        return CONFIG.host_allowed(host_header or "")
    name = (host_header or "").rsplit(":", 1)[0].strip("[]").lower()
    return name in ("localhost", "127.0.0.1", "::1")


def session_info(handler) -> dict:
    if not server_mode():
        return {"mode": "local", "edition": editions.public()}
    account = auth.session(auth.read_cookie(handler.headers.get("Cookie")), CONFIG)
    return {"mode": "server", "edition": editions.public(), "account": account, "needs_setup": not auth.account_count(),
            "setup_allowed": not auth.account_count() and handler.client_address[0] in ("127.0.0.1", "::1"),
            "orcid": CONFIG.orcid_enabled, "institution": CONFIG.oidc_enabled and editions.has("groups"),
            "institution_label": CONFIG.oidc_label, "min_password_length": CONFIG.min_password_length,
            "roles": auth.ROLE_HELP}


def _redirect(handler, location, cookies=()):
    handler.send_response(302)
    handler.send_header("Location", location)
    for c in cookies:
        handler.send_header("Set-Cookie", c)
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", "0")
    handler.end_headers()


def server_route(handler, method, path):
    ip = handler.client_address[0]
    if method == "GET" and path == "/auth/orcid":
        url, state = auth.orcid_start(CONFIG)
        return _redirect(handler, url, [auth.cookie(state, CONFIG, 600, auth.OAUTH_COOKIE)])
    if method == "GET" and path == "/auth/orcid/callback":
        q = parse_qs(urlparse(handler.path).query)
        try:
            auth.take_state(q.get("state", [""])[0], auth.read_cookie(handler.headers.get("Cookie"), auth.OAUTH_COOKIE), "orcid")
            if q.get("error"):
                raise auth.AuthError(f"ORCID sign-in was cancelled ({q['error'][0]}).")
            orcid_id = auth.orcid_finish(q.get("code", [""])[0], CONFIG)
            token, _ = auth.login_by_identity("orcid", orcid_id, ip, CONFIG, "orcid")
        except auth.AuthError as e:
            return _redirect(handler, "/?signin_error=" + urllib.parse.quote(str(e)), [auth.cookie("", CONFIG, 0, auth.OAUTH_COOKIE)])
        return _redirect(handler, "/", [auth.cookie(token, CONFIG), auth.cookie("", CONFIG, 0, auth.OAUTH_COOKIE)])
    if editions.has("groups") and path.startswith("/auth/institution"):
        return groups_auth_route(handler, method, path)
    if method == "GET" and path in ("/api/accounts",):
        return handler._json({"accounts": auth.list_accounts(), "roles": auth.ROLE_HELP})
    if method == "GET" and path == "/api/auth-events":
        return handler._json({"events": auth.recent_events()})
    body = handler._read_json() if method in ("POST", "PUT") else {}
    if path == "/api/login":
        token, account = auth.login(body.get("username"), body.get("password"), ip, CONFIG)
        handler.send_response(200)
        data = json_bytes({"account": account})
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.send_header("Set-Cookie", auth.cookie(token, CONFIG))
        handler.send_header("Cache-Control", "no-store")
        handler.send_header("Content-Length", str(len(data)))
        handler.end_headers()
        handler.wfile.write(data)
        return None
    if path == "/api/logout":
        auth.logout(auth.read_cookie(handler.headers.get("Cookie")), ip)
        handler.send_response(200)
        handler.send_header("Set-Cookie", auth.cookie("", CONFIG, 0))
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.send_header("Content-Length", "11")
        handler.end_headers()
        handler.wfile.write(b'{"ok":true}')
        return None
    if path == "/api/setup":
        if ip not in ("127.0.0.1", "::1"):
            raise auth.Forbidden("The first administrator can only be created on the server computer itself.")
        return handler._json(auth.setup_first_admin(body, CONFIG), 201)
    if path == "/api/password":
        auth.change_own_password(handler.account, body.get("current"), body.get("new"), CONFIG)
        return handler._json({"ok": True})
    if method == "POST" and path == "/api/accounts":
        return handler._json(auth.create_account(body, CONFIG), 201)
    m = re.fullmatch(r"/api/accounts/(\d+)", path)
    if method == "PUT" and m:
        return handler._json(auth.update_account(int(m.group(1)), body, CONFIG, handler.account))
    return handler._send(404, b"Not found", "text/plain; charset=utf-8")


def groups_auth_route(handler, method, path):  # replaced by the groups module (institutional sign-in)
    return handler._send(404, b"Not found", "text/plain; charset=utf-8")


# Routes that belong to a module (see editions.py). Others are core.
MODULE_ROUTES = {
    "science": ("/api/ml-export", "/api/expert-export", "/api/excel-export", "/api/excel-import/", "/api/outcome-definitions",
                "/api/reporting-csv", "/api/sequence-search", "/reporting.js", "/reporting.css"),
    "lab": ("/api/labels", "/api/sample-moves/batch", "/api/tube-list", "/api/maintenance", "/api/maintenance/", "/lab.js", "/lab.css"),
}


def module_missing(path):
    """The module a route needs when this edition does not have it, else None."""
    for module, prefixes in MODULE_ROUTES.items():
        if not editions.has(module) and any(path == p or (p.endswith("/") and path.startswith(p)) for p in prefixes):
            return module
    return None


def edition_page(html: bytes) -> bytes:
    """index.html without the assets of modules this edition does not have (marked data-module="…")."""
    text = html.decode("utf-8")
    lines = [l for l in text.splitlines(keepends=True)
             if not (m := re.search(r'data-module="([a-z]+)"', l)) or editions.has(m.group(1))]
    return "".join(lines).encode("utf-8")


READ_ONLY_POSTS = {"/api/sequence-search", "/api/sequence-properties", "/api/buffer-parse", "/api/orcid-lookup", "/api/labels",
                   "/api/reports/preview", "/api/plan/preview"}

class Handler(BaseHTTPRequestHandler):
    server_version = f"PurifyLog/{db.APP_VERSION}"

    def log_message(self, fmt, *args):
        sys.stdout.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))

    def _send(self, status: int, body: bytes, content_type: str = "application/json; charset=utf-8", extra_headers: dict | None = None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if extra_headers:
            for k, v in extra_headers.items(): self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, value, status=200):
        self._send(status, json_bytes(value))

    def _error(self, exc: Exception, status=400):
        self._json({"error": str(exc), "type": exc.__class__.__name__}, status)

    def _read_json(self) -> dict:
        if self.headers.get("X-PurifyLog-Client") != "1":
            raise ValueError("Use the PurifyLog application or a client with X-PurifyLog-Client: 1")
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).netloc.lower() != (self.headers.get("Host") or "").lower():
            raise ValueError("Cross-origin writes are not allowed")
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            raise ValueError("Content-Type must be application/json")
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length > 150 * 1024 * 1024:
            raise ValueError("Request too large")
        raw = self.rfile.read(length) if length else b"{}"
        result = json.loads(raw.decode("utf-8")) if raw else {}
        if not isinstance(result, dict):
            raise ValueError("JSON request must be an object")
        return result

    def _actor(self):
        """Who made the change: the signed-in person on a shared server; on a single computer, the person
        chosen in the interface (attribution only, not authentication)."""
        account = getattr(self, "account", None)
        if server_mode():
            db.set_actor(account["person_uid"] if account else None)
        else:
            db.set_actor(self.headers.get("X-PurifyLog-User") or None)

    # ---------------------------------------------------------------- every request passes through here
    def do_GET(self):
        self._dispatch("GET", self._get)

    def do_POST(self):
        self._dispatch("POST", self._post)

    def do_PUT(self):
        self._dispatch("PUT", self._put)

    def do_DELETE(self):
        self._dispatch("DELETE", self._delete)

    def _dispatch(self, method, handler):
        self.account = None
        path = urlparse(self.path).path
        try:
            if not host_allowed(self.headers.get("Host")):
                return self._send(403, b"PurifyLog does not answer to this host name", "text/plain")
            missing = module_missing(path)
            if missing:
                return self._send(404, f"Not part of {editions.current()['name']} (needs the {missing} module)".encode(), "text/plain; charset=utf-8")
            if path == "/api/session" and method == "GET":
                return self._json(session_info(self))
            if server_mode():
                if path.startswith("/auth/") or path in ("/api/login", "/api/logout", "/api/setup"):
                    return server_route(self, method, path)
                self.account = auth.session(auth.read_cookie(self.headers.get("Cookie")), CONFIG)
                if path.startswith("/api/") and path not in PUBLIC_API:
                    if not self.account:
                        return self._json({"error": "Please sign in.", "signin": True}, 401)
                    auth.authorize(self.account, method, path)
                    if path in ("/api/password", "/api/accounts", "/api/auth-events") or path.startswith("/api/accounts/"):
                        return server_route(self, method, path)
        except auth_errors() as e:
            return self._json({"error": str(e), "signin": isinstance(e, auth.AuthError)}, 401 if isinstance(e, auth.AuthError) else 403)
        except Exception as e:
            traceback.print_exc()
            return self._error(e, 400)
        return handler()

    def _get(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        try:
            if path == "/api/bootstrap":
                # State and reporting in one response: the state is built once instead of twice.
                state = db.state_payload()
                state["edition"] = editions.public()
                return self._json({"state": state, "report": reporting.reporting_payload(state)})
            if path == "/api/settings":
                return self._json(db.get_settings())
            if path == "/api/reports":
                return self._json(experiment_report.status(int((query.get("purification_id") or ["0"])[0] or 0)))
            if path == "/api/protocols":
                return self._json({"protocols": protocols.list_protocols(), "meta": protocols.meta()})
            if path == "/api/plan":
                return self._json({"plan": protocols.status(int((query.get("purification_id") or ["0"])[0] or 0))})
            if path == "/api/protocols/from-purification":
                return self._json(protocols.draft_from_purification(int((query.get("purification_id") or ["0"])[0] or 0)))
            m = re.fullmatch(r"/api/protocols/([0-9A-Za-z-]{1,64})/versions", path)
            if m:
                return self._json(protocols.versions(m.group(1)))
            m = re.fullmatch(r"/api/protocols/([0-9A-Za-z-]{1,64})/page", path)
            if m:
                version = (query.get("version") or [""])[0]
                name, page = protocols.protocol_page(m.group(1), int(version) if version.isdigit() else None)
                headers = {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'"}
                if query.get("download") == ["1"]:
                    headers["Content-Disposition"] = f"attachment; filename={name}"
                return self._send(200, page.encode("utf-8"), "text/html; charset=utf-8", headers)
            m = re.fullmatch(r"/api/plan/(\d+)/bench-sheet", path)
            if m:
                name, page = protocols.bench_sheet(int(m.group(1)))
                headers = {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'"}
                if query.get("download") == ["1"]:
                    headers["Content-Disposition"] = f"attachment; filename={name}"
                return self._send(200, page.encode("utf-8"), "text/html; charset=utf-8", headers)
            m = re.fullmatch(r"/api/reports/(\d+)/page", path)
            if m:
                name, page = experiment_report.page(int(m.group(1)))
                headers = {"Content-Disposition": f"attachment; filename={name}"} if query.get("download") == ["1"] else {}
                headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:"
                return self._send(200, page.encode("utf-8"), "text/html; charset=utf-8", headers)
            if path == "/api/history":
                return self._json(reporting.record_history((query.get("entity") or [""])[0], int((query.get("id") or ["0"])[0] or 0)))
            if path == "/api/delete-impact":
                return self._json(db.delete_impact((query.get("entity") or [""])[0], int((query.get("id") or ["0"])[0] or 0)))
            if path == "/api/resolve":
                return self._json(db.resolve_uid((query.get("id") or [""])[0]))
            if path == "/api/ml-export":
                mode = (query.get("anonymise") or ["confidential"])[0]
                data, manifest = ml_export.build(mode)
                stamp = manifest["created_at"][:10]
                return self._send(200, data, "application/zip", {"Content-Disposition": f"attachment; filename=PurifyLog_ML_export_{mode}_{stamp}.zip"})
            if path == "/api/help":
                return self._json(help_texts.payload())
            if path == "/api/reporting":
                return self._json(reporting.reporting_payload())
            if path == "/api/audit":
                return self._json(reporting.audit_payload())
            if path == "/api/excel-export":
                data = xlsx_io.write_xlsx(reporting.excel_sheets())
                return self._send(200, data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", {"Content-Disposition":"attachment; filename=PurifyLog_export.xlsx"})
            if path == "/api/expert-export":
                anonymise_all = query.get("anonymise", ["0"])[0] == "1"
                data = xlsx_io.write_xlsx(reporting.expert_workbook(anonymise_all=anonymise_all))
                name = "PurifyLog_EXPERT_deposition_anonymised.xlsx" if anonymise_all else "PurifyLog_EXPERT_deposition.xlsx"
                return self._send(200, data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", {"Content-Disposition": f"attachment; filename={name}"})
            if path == "/api/tube-list":
                data = xlsx_io.write_xlsx(inventory_export.sheets())
                stamp = time.strftime("%Y-%m-%d")
                return self._send(200, data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", {"Content-Disposition": f"attachment; filename=PurifyLog_tubes_{stamp}.xlsx"})
            if path == "/api/lab-inventory":
                data = xlsx_io.write_xlsx(lab_inventory.export_sheets())
                return self._send(200, data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", {"Content-Disposition": "attachment; filename=PurifyLog_lab_inventory.xlsx"})
            if path == "/api/outcome-definitions":
                return self._json({"items": reporting.outcome_definitions()})
            if path == "/api/reporting-csv":
                return self._send(200, reporting.csv_bytes(reporting.reporting_rows()), "text/csv; charset=utf-8", {"Content-Disposition":"attachment; filename=PurifyLog_reporting.csv"})
            if path == "/api/state":
                return self._json(db.state_payload())
            if path == "/api/export":
                data = json.dumps(reporting.export_payload(), ensure_ascii=False, indent=2).encode("utf-8")
                return self._send(200, data, "application/json; charset=utf-8", {"Content-Disposition": "attachment; filename=purifylog_export.json"})
            if path == "/api/health":
                return self._json({"ok": True, "version": db.APP_VERSION, "database": str(db.DB_PATH)})
            if path == "/api/database-backup":
                body = reporting.consistent_database_bytes()
                return self._send(200, body, "application/vnd.sqlite3", {"Content-Disposition": "attachment; filename=purifylog.sqlite"})
            if path == "/api/full-backup":
                # Complete portable backup: relational DB + immutable raw imports.
                database = reporting.consistent_database_bytes()
                mem = io.BytesIO()
                with zipfile.ZipFile(mem, "w", zipfile.ZIP_DEFLATED) as z:
                    z.writestr("purifylog.sqlite", database)
                    manifest = {"format":"PurifyLog full data backup","version":db.APP_VERSION,"created_at":db.utcnow(),"database":"purifylog.sqlite","database_sha256":hashlib.sha256(database).hexdigest(),"imports":[],"file_sha256":{}}
                    if db.IMPORT_DIR.exists():
                        for f in sorted(db.IMPORT_DIR.iterdir()):
                            if f.is_file():
                                arc = f"imports/{f.name}"
                                z.write(f, arcname=arc)
                                manifest["imports"].append(arc)
                                manifest["file_sha256"][arc] = hashlib.sha256(f.read_bytes()).hexdigest()
                    z.writestr("BACKUP_MANIFEST.json", json.dumps(manifest,ensure_ascii=False,indent=2))
                db.set_setting("last_full_backup_at", manifest["created_at"])
                return self._send(200, mem.getvalue(), "application/zip", {"Content-Disposition": "attachment; filename=PurifyLog_full_backup.zip"})

            rel = "index.html" if path in ("/", "") else path.lstrip("/")
            target = (STATIC_DIR / rel).resolve()
            if not _inside(target, STATIC_DIR.resolve()) or not target.is_file():
                return self._send(404, b"Not found", "text/plain; charset=utf-8")
            ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            data = target.read_bytes()
            if rel == "index.html":
                data = edition_page(data)
            return self._send(200, data, ctype)
        except ValueError as e:
            return self._error(e, 400)
        except Exception as e:
            traceback.print_exc()
            return self._error(e, 500)

    def _post(self):
        path = urlparse(self.path).path
        try:
            body = self._read_json()
            self._actor()
            body.pop("_uid", None)  # persistent IDs are assigned here, or carried only by JSON import
            m = re.fullmatch(r"/api/people/(\d+)/orcid-check", path)
            if m:
                person = next((p for p in db.state_payload()["people"] if p["id"] == int(m.group(1))), None)
                if not person or not person.get("orcid"):
                    raise ValueError("This person has no ORCID iD to check")
                found = orcid.lookup(person["orcid"])
                db.record_orcid_check(person["id"], found.get("name"))
                return self._json(found, 200)
            m = re.fullmatch(r"/api/reports/(\d+)/review", path)
            if m:
                if not server_mode():
                    raise ValueError("Reviews need the lab's shared server: on a single computer anyone can choose any name.")
                return self._json(experiment_report.review(int(m.group(1)), body.get("note"), bool(body.get("confirm"))), 201)
            if path == "/api/reporting": result = reporting.save_metadata(body)
            elif path == "/api/reports/preview": result = experiment_report.preview(int(body.get("purification_id") or 0))
            elif path == "/api/protocols": result = protocols.save_protocol(body)
            elif path == "/api/protocols/delete": result = protocols.delete_protocol(str(body.get("uid") or ""))
            elif path == "/api/plan/preview": result = protocols.preview(body)
            elif path == "/api/plan": result = protocols.commit(body)
            elif path == "/api/plan/step":
                result = protocols.update_step(int(body.get("purification_id") or 0), str(body.get("step_uid") or ""), body)
            elif path == "/api/plan/add-step": result = protocols.add_step(int(body.get("purification_id") or 0), body.get("step") or {})
            elif path == "/api/reports":
                result = experiment_report.freeze(int(body.get("purification_id") or 0), body.get("reason"), bool(body.get("confirm")),
                                                  authenticated=server_mode())
            elif path == "/api/people":
                result = db.create_person(body)
                result["orcid_check"] = _check_new_person(result["id"], body)
            elif path == "/api/orcid-lookup": result = orcid.lookup(body.get("orcid"))
            elif path == "/api/settings": result = db.save_settings(body)
            elif path == "/api/sequence-search": result = sequence_search(body)
            elif path == "/api/sequence-properties": result = sequtils.properties(body.get("sequence"))
            elif path == "/api/outcome-definitions": result = reporting.save_outcome_definitions(body)
            elif path == "/api/buffer-parse":
                result = parse_buffer(body.get("text"))
                result["canonical"] = format_buffer(result)
            elif path in ("/api/excel-import/preview", "/api/excel-import/apply"):
                raw = base64.b64decode(body.get("base64") or "", validate=True)
                rows = xlsx_io.read_reporting_sheet(raw)
                sha = hashlib.sha256(raw).hexdigest()
                if path.endswith("preview"):
                    result = {**reporting.prepare_import(rows), "file_sha256":sha}
                else:
                    if body.get("preview_sha256") != sha:
                        raise ValueError("Preview this exact workbook before applying changes")
                    result = reporting.apply_import(rows)
            elif path in ("/api/lab-inventory/preview", "/api/lab-inventory/apply"):
                raw = base64.b64decode(body.get("base64") or "", validate=True)
                result = lab_inventory.preview(raw) if path.endswith("preview") else lab_inventory.apply(raw, body.get("preview_sha256"))
            elif path == "/api/constructs": result = db.create_construct(body)
            elif path == "/api/plates": result = db.create_plate(body)
            elif path == "/api/expressions": result = db.create_expression(body)
            elif path == "/api/purifications": result = db.create_purification(body)
            elif path == "/api/operations": result = db.create_operation(body)
            elif path == "/api/pools": result = db.create_pool(body)
            elif path == "/api/libraries": result = db.create_lookup(body)
            elif path == "/api/manufacturers": result = db.create_manufacturer(body)
            elif path == "/api/equipment-models": result = db.create_equipment_model(body)
            elif path == "/api/equipment-instances": result = db.create_equipment_instance(body)
            elif path == "/api/rotor-models": result = db.create_rotor_model(body)
            elif path == "/api/column-models": result = db.create_column_model(body)
            elif path == "/api/column-instances": result = db.create_column_instance(body)
            elif path == "/api/sample-moves":
                result = db.move_physical_sample(int(body.get("physical_sample_id") or 0), body.get("location") or {}, str(body.get("note") or "Moved"))
            elif path == "/api/sample-moves/batch":
                result = lab_ops.move_physical_samples(body.get("moves") or [], str(body.get("note") or "Moved"))
            elif path == "/api/labels":
                result = labels.page(body.get("ids") or [], body.get("format") or "sheet-38x21", body.get("skip") or 0)
            elif path == "/api/maintenance": result = lab_ops.log_maintenance(body)
            elif path == "/api/demo": result = demo.load()
            elif path == "/api/import-json":
                with db.atomic():
                    result = import_state(body)
            elif path == "/api/imported-files":
                filename = str(body.get("filename") or "upload.zip")
                encoded = body.get("base64")
                if not isinstance(encoded, str) or not encoded:
                    raise ValueError("Missing base64 file payload")
                raw = base64.b64decode(encoded, validate=True)
                result = store_imported_file(filename, raw)
            else:
                return self._send(404, b"Not found", "text/plain; charset=utf-8")
            # Calculations and previews create nothing, so they answer 200 OK rather than 201 Created.
            return self._json(result, 200 if path in READ_ONLY_POSTS else 201)
        except Exception as e:
            traceback.print_exc()
            return self._error(e, 400)
        finally:
            db.set_actor(None)

    def _put(self):
        path = urlparse(self.path).path
        try:
            body = self._read_json()
            self._actor()
            m = re.fullmatch(r"/api/(constructs|operations|plates|expressions|purifications|pools|people)/(\d+)", path)
            if not m:
                return self._send(404, b"Not found", "text/plain; charset=utf-8")
            update = {"constructs": db.update_construct, "operations": db.update_operation, "plates": db.update_plate,
                      "expressions": db.update_expression, "purifications": db.update_purification, "pools": db.update_pool,
                      "people": db.update_person}[m.group(1)]
            result = update(int(m.group(2)), body)
            if m.group(1) == "people":
                result["orcid_check"] = _check_new_person(result["id"], body)
            return self._json(result)
        except Exception as e:
            traceback.print_exc()
            return self._error(e, 400)
        finally:
            db.set_actor(None)

    def _delete(self):
        path = urlparse(self.path).path
        try:
            self._read_json()
            self._actor()
            mm = re.fullmatch(r"/api/maintenance/(\d+)", path)
            if mm:
                return self._json(lab_ops.delete_maintenance(int(mm.group(1))))
            m = re.fullmatch(r"/api/(constructs|plates|expressions|purifications|operations|pools|libraries)/(\d+)", path)
            if not m:
                return self._send(404, b"Not found", "text/plain; charset=utf-8")
            db.delete_record(m.group(1), int(m.group(2)))
            return self._json({"ok": True})
        except Exception as e:
            traceback.print_exc()
            return self._error(e, 400)
        finally:
            db.set_actor(None)


def _check_new_person(person_id: int, body: dict) -> dict | None:
    """When asked (check_orcid), confirm the ORCID iD against orcid.org; saving never depends on it."""
    if not body.get("check_orcid"):
        return None
    person = next((p for p in db.state_payload()["people"] if p["id"] == person_id), None)
    if not person or not person.get("orcid"):
        return None
    try:
        found = orcid.lookup(person["orcid"])
    except ValueError as e:
        return {"ok": False, "message": str(e)}
    db.record_orcid_check(person_id, found.get("name"))
    return {"ok": True, "name": found.get("name")}


def take_safety_copy():
    """The daily safety copy (at most one a day), also copied to backup_copy_dir when one is set."""
    made = db.auto_snapshot()
    if made and CONFIG is not None and CONFIG.backup_copy_dir:
        target = Path(CONFIG.backup_copy_dir)
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy2(made, target / made.name)
    return made


def safety_copies_while_running(stop: threading.Event, hours: float = 6):
    """A shared server runs for weeks: take the daily safety copy while it runs, not only at start."""
    while not stop.wait(hours * 3600):
        try:
            take_safety_copy()
        except Exception as exc:  # pragma: no cover - logged, never fatal
            print(f"Warning: automatic safety copy failed: {exc}")


def create_admin_interactively():
    import getpass
    db.init_db()
    reporting.init_reporting()
    auth.init()
    print("Create the first PurifyLog administrator.")
    name = input("Full name: ").strip()
    orcid_id = input("ORCID iD (or leave blank and give a Google Scholar profile): ").strip()
    scholar = "" if orcid_id else input("Google Scholar profile link: ").strip()
    email = input("Email (optional): ").strip()
    username = input("Username: ").strip()
    password = getpass.getpass(f"Password (at least {CONFIG.min_password_length} characters): ")
    if password != getpass.getpass("Repeat the password: "):
        raise SystemExit("The passwords differ.")
    account = auth.setup_first_admin({"person": {"display_name": name, "orcid": orcid_id or None, "google_scholar_id": scholar or None,
                                                 "email": email or None}, "username": username, "password": password}, CONFIG)
    print(f"Administrator {account['username']} created.")


def main():
    global CONFIG
    name = editions.current()["name"]
    parser = argparse.ArgumentParser(description=f"{name} server")
    parser.add_argument("--host", default=None, help="address to listen on (single-computer editions: 127.0.0.1 only)")
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--browser", default=None, metavar="NAME",
                        help="browser to open: default, chrome, edge, firefox, safari, or the path of a browser program "
                             "(also PURIFYLOG_BROWSER)")
    if editions.has("server"):
        parser.add_argument("--config", default=None, help="settings file (default: purifylog.conf next to the program)")
        parser.add_argument("--create-admin", action="store_true", help="create the first administrator and stop")
    args = parser.parse_args()

    if editions.has("server"):
        # Shared editions sign people in by default; the development tree runs locally unless configured.
        CONFIG = server_config.load(args.config, default_mode="local" if editions.current()["key"] == "dev" else "server")
        if args.host:
            CONFIG.host = args.host
        if args.port:
            CONFIG.port = args.port
        if CONFIG.mode == "local" and CONFIG.host not in ("127.0.0.1", "localhost", "::1"):
            raise SystemExit("mode = local only listens on this computer (127.0.0.1).")
        host, port = CONFIG.host, CONFIG.port
    else:
        host, port = args.host or "127.0.0.1", args.port or 8765
        if host not in ("127.0.0.1", "localhost"):
            raise SystemExit(f"{name} runs on this computer only (127.0.0.1). The Lab Manager and Organisation editions can be shared.")

    db.init_db()
    reporting.init_reporting()
    if editions.has("server"):
        auth.init()
        if args.create_admin:
            return create_admin_interactively()
    try:
        made = take_safety_copy()
        if made:
            print(f"Safety copy: {made}" + (f" (also in {CONFIG.backup_copy_dir})" if CONFIG is not None and CONFIG.backup_copy_dir else ""))
    except Exception as exc:  # a failed safety copy must not stop the lab from working
        print(f"Warning: automatic safety copy failed: {exc}")
    server = None
    chosen_port = port
    last_error = None
    for candidate in range(port, port + 10):
        try:
            server = ThreadingHTTPServer((host, candidate), Handler)
            chosen_port = candidate
            break
        except OSError as exc:
            last_error = exc
    if server is None:
        raise SystemExit(f"Could not start PurifyLog on ports {port}-{port+9}: {last_error}")
    scheme = "http"
    if CONFIG is not None and CONFIG.tls_cert:
        import ssl
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(CONFIG.tls_cert, CONFIG.tls_key)
        server.socket = context.wrap_socket(server.socket, server_side=True)
        scheme = "https"
    shown = "localhost" if host in ("0.0.0.0", "::") else host
    url = (CONFIG.public_url + "/") if CONFIG is not None and CONFIG.public_url else f"{scheme}://{shown}:{chosen_port}/"
    print(f"\n{name} {db.APP_VERSION}")
    print("-" * (len(name) + len(db.APP_VERSION) + 1))
    print(f"Database: {db.DB_PATH}")
    if server_mode():
        print(f"Shared server: listening on {host}:{chosen_port} ({scheme.upper()}); sign-in required.")
        if CONFIG.source:
            print(f"Settings: {CONFIG.source}")
        if not auth.account_count():
            print("No accounts yet: open the address below on this computer to create the first administrator,")
            print("or run:  python app.py --create-admin")
        if host in ("0.0.0.0", "::") and scheme == "http" and not (CONFIG.public_url or "").startswith("https://"):
            print("Warning: shared over the network without HTTPS. Use a TLS certificate (tls_cert/tls_key) or an HTTPS proxy.")
    print(f"Open:     {url}")
    print("Press Ctrl+C to stop.\n")
    stop = threading.Event()
    threading.Thread(target=safety_copies_while_running, args=(stop,), daemon=True).start()

    if not args.no_browser and host in ("127.0.0.1", "localhost", "0.0.0.0", "::"):
        threading.Timer(0.7, lambda: print(browser.open_url(url, args.browser))).start()
    print("If the page does not open, copy the address above into Chrome, Edge, Firefox or Safari.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping PurifyLog...")
    finally:
        stop.set()
        server.server_close()


if __name__ == "__main__":
    main()
