from __future__ import annotations

import json
import math
import re
import os
import sqlite3
import sys
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

APP_VERSION = "0.6.1"
_transaction_state = threading.local()
_actor_state = threading.local()   # who is making the current request (person uid)
_import_state = threading.local()  # persistent IDs carried by a JSON import


class _BorrowedConnection:
    """Access an outer transaction without closing or committing it."""
    def __init__(self, connection):
        self.connection = connection

    def __getattr__(self, key):
        return getattr(self.connection, key)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def close(self):
        pass

# ---------------------------------------------------------------- people acting on the database
# The user interface sends the chosen person's persistent ID with each request
# (X-PurifyLog-User). Every write transaction records that person in the
# one-row session_actor table; audit triggers copy it into audit_events, and
# the row is cleared before commit. This is attribution, not authentication:
# PurifyLog has no passwords (see docs/DATABASE_VS_ELN.md).

def set_actor(person_uid: str | None) -> None:
    _actor_state.uid = (str(person_uid).strip() or None) if person_uid else None


def current_actor() -> str | None:
    return getattr(_actor_state, "uid", None)


def _stamp_actor(con) -> None:
    uid = current_actor()
    person_id = None
    if uid:
        row = con.execute("SELECT id, active FROM people WHERE uid=?", (uid,)).fetchone()
        if not row:
            raise ValueError("The person selected as current user is not in this database. Choose who you are again (top right).")
        if not row[1]:
            raise ValueError("The current user is marked as no longer active. Choose another person (top right).")
        person_id = int(row[0])
    con.execute("INSERT INTO session_actor(id, person_id) VALUES(1, ?) ON CONFLICT(id) DO UPDATE SET person_id=excluded.person_id", (person_id,))


def _clear_actor(con) -> None:
    con.execute("UPDATE session_actor SET person_id=NULL WHERE id=1")


# ---------------------------------------------------------------- persistent identifiers
UID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
# Tables whose rows get a persistent ID, with the column holding the human-readable code.
UID_TABLES = {
    "constructs": "internal_id", "plates": "plate_id", "expression_batches": "expression_id",
    "purifications": "purification_id", "operations": "'OP' || OLD.operation_no", "pools": "pool_id",
    "physical_samples": "sample_code", "equipment_instances": "asset_tag", "column_instances": "asset_tag",
    "people": "orcid",
}
_SQL_UUID = ("(SELECT lower(substr(h,1,8)||'-'||substr(h,9,4)||'-4'||substr(h,14,3)||'-'||"
             "substr('89ab',1+(abs(random())%4),1)||substr(h,18,3)||'-'||substr(h,21,12)) FROM (SELECT hex(randomblob(16)) AS h))")


def new_uid() -> str:
    return str(uuid.uuid4())


def parse_uid(value) -> str | None:
    """Accept a bare UUID or urn:uuid:…; return the canonical lower-case UUID or None."""
    text = str(value or "").strip().lower()
    if text.startswith("urn:uuid:"):
        text = text[9:]
    return text if UID_RE.fullmatch(text) else None


def _uid_for(data: dict[str, Any] | None) -> str:
    """Use the persistent ID carried by an import (key _uid); otherwise a new one."""
    carried = parse_uid((data or {}).get("_uid"))
    return carried or new_uid()


def _sample_uid(sample_code: str) -> str:
    carried = parse_uid(getattr(_import_state, "sample_uids", {}).get(sample_code))
    return carried or new_uid()


def _install_uid_guards(con) -> None:
    """Unique, immutable persistent IDs; IDs of deleted rows are kept in retired_ids."""
    for table, code in UID_TABLES.items():
        code_sql = code if code.startswith("'") else f'OLD."{code}"'
        con.execute(f'CREATE UNIQUE INDEX IF NOT EXISTS "ux_{table}_uid" ON "{table}"(uid)')
        con.execute(f'''CREATE TRIGGER IF NOT EXISTS "uid_lock_{table}" BEFORE UPDATE OF uid ON "{table}"
            WHEN OLD.uid IS NOT NULL AND NEW.uid IS NOT OLD.uid
            BEGIN SELECT RAISE(ABORT, 'Persistent IDs cannot be changed'); END''')
        con.execute(f'''CREATE TRIGGER IF NOT EXISTS "uid_assign_{table}" AFTER INSERT ON "{table}"
            WHEN NEW.uid IS NULL
            BEGIN UPDATE "{table}" SET uid={_SQL_UUID} WHERE rowid=NEW.rowid; END''')
        con.execute(f'''CREATE TRIGGER IF NOT EXISTS "uid_retire_{table}" AFTER DELETE ON "{table}"
            WHEN OLD.uid IS NOT NULL
            BEGIN INSERT OR IGNORE INTO retired_ids(uid, table_name, record_id, local_code, retired_at)
                  VALUES(OLD.uid, '{table}', OLD.id, {code_sql}, strftime('%Y-%m-%dT%H:%M:%SZ','now')); END''')


def _fill_missing_uids(con) -> int:
    """Give rows created before v0.4 a persistent ID, without writing audit events."""
    filled = 0
    for table in UID_TABLES:
        missing = [r[0] for r in con.execute(f'SELECT id FROM "{table}" WHERE uid IS NULL').fetchall()]
        if not missing:
            continue
        # Audit update triggers are rebuilt by reporting.init_reporting() right after
        # init_db(); dropping them here keeps the one-off migration out of the history.
        con.execute(f'DROP TRIGGER IF EXISTS "audit_{table}_update"')
        con.executemany(f'UPDATE "{table}" SET uid=? WHERE id=?', [(new_uid(), rid) for rid in missing])
        filled += len(missing)
    return filled

class _Connection(sqlite3.Connection):
    """`with connect() as con:` commits or rolls back, then closes the connection."""
    def __exit__(self, exc_type, exc, tb):
        try:
            return super().__exit__(exc_type, exc, tb)
        finally:
            self.close()


SOURCE_DIR = Path(__file__).resolve().parent
APP_HOME = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else SOURCE_DIR
DATA_DIR = Path(os.environ.get("PURIFYLOG_DATA_DIR", APP_HOME / "data")).resolve()
DB_PATH = DATA_DIR / "purifylog.sqlite"
IMPORT_DIR = DATA_DIR / "imports"


def utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def jdumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def jloads(value: str | None, default: Any = None) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except Exception:
        return default


def clean_sequence(value):
    text = str(value or "")
    if sum(line.lstrip().startswith(">") for line in text.splitlines()) > 1:
        raise ValueError("A construct accepts one protein sequence. Import components separately.")
    lines = [line for line in text.splitlines() if not line.lstrip().startswith(">")]
    seq = "".join("".join(lines).upper().split())
    if set(seq) - set("ACDEFGHIKLMNPQRSTVWYBXZJUO"):
        raise ValueError("Protein sequence contains invalid symbols; provide one-letter amino acids or FASTA")
    return seq


def validate_numbers(data, keys):
    for key in keys:
        value = data.get(key)
        if value is None or value == "":
            continue
        if isinstance(value, bool):
            raise ValueError(f"{key} must be numeric")
        try:
            v = float(value)
        except (ValueError, TypeError):
            raise ValueError(f"{key} must be numeric")
        if not math.isfinite(v) or v < 0:
            raise ValueError(f"{key} must be finite and nonnegative")
def ensure_data_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    IMPORT_DIR.mkdir(parents=True, exist_ok=True)


def connect() -> sqlite3.Connection:
    active = getattr(_transaction_state, "connection", None)
    if active is not None:
        return _BorrowedConnection(active)
    ensure_data_dirs()
    con = sqlite3.connect(DB_PATH, timeout=30, factory=_Connection)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    con.execute("PRAGMA synchronous = NORMAL")
    return con


@contextmanager
def transaction():
    active = getattr(_transaction_state, "connection", None)
    if active is not None:
        yield active
        return
    con = connect()
    try:
        # IMMEDIATE takes the write lock now, so concurrent saves wait (up to the 30 s busy
        # timeout) instead of failing with "database is locked" when a read turns into a write.
        con.execute("BEGIN IMMEDIATE")
        _stamp_actor(con)
        yield con
        _clear_actor(con)
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


@contextmanager
def atomic():
    """Compose existing record operations into one import transaction."""
    if getattr(_transaction_state, "connection", None) is not None:
        raise RuntimeError("Nested atomic imports are unsupported")
    con = connect()
    try:
        con.execute("BEGIN IMMEDIATE")
        _stamp_actor(con)
        _transaction_state.connection = con
        yield con
        _clear_actor(con)
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        _transaction_state.connection = None
        con.close()


SCHEMA = r'''
CREATE TABLE IF NOT EXISTS schema_version (
    version TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS manufacturers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    legacy_name TEXT,
    website TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS equipment_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS equipment_models (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    manufacturer_id INTEGER NOT NULL REFERENCES manufacturers(id),
    category_id INTEGER NOT NULL REFERENCES equipment_categories(id),
    model_name TEXT NOT NULL,
    legacy_brand TEXT,
    product_code TEXT,
    specifications_json TEXT NOT NULL DEFAULT '{}',
    notes TEXT,
    UNIQUE(manufacturer_id, category_id, model_name)
);

CREATE TABLE IF NOT EXISTS storage_locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_id INTEGER REFERENCES storage_locations(id),
    location_type TEXT NOT NULL,
    name TEXT NOT NULL,
    temperature_c REAL,
    notes TEXT,
    UNIQUE(parent_id, location_type, name)
);

CREATE TABLE IF NOT EXISTS equipment_instances (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipment_model_id INTEGER NOT NULL REFERENCES equipment_models(id),
    asset_tag TEXT,
    display_name TEXT,
    serial_number TEXT,
    storage_location_id INTEGER REFERENCES storage_locations(id),
    status TEXT DEFAULT 'Active',
    notes TEXT,
    UNIQUE(asset_tag)
);

CREATE TABLE IF NOT EXISTS rotor_models (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    manufacturer_id INTEGER NOT NULL REFERENCES manufacturers(id),
    name TEXT NOT NULL,
    rotor_type TEXT,
    max_rpm REAL,
    max_rcf_xg REAL,
    capacity TEXT,
    notes TEXT,
    UNIQUE(manufacturer_id, name)
);

CREATE TABLE IF NOT EXISTS equipment_rotor_compatibility (
    equipment_model_id INTEGER NOT NULL REFERENCES equipment_models(id) ON DELETE CASCADE,
    rotor_model_id INTEGER NOT NULL REFERENCES rotor_models(id) ON DELETE CASCADE,
    PRIMARY KEY(equipment_model_id, rotor_model_id)
);

CREATE TABLE IF NOT EXISTS separation_techniques (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS column_models (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    manufacturer_id INTEGER NOT NULL REFERENCES manufacturers(id),
    technique_id INTEGER REFERENCES separation_techniques(id),
    name TEXT NOT NULL,
    legacy_brand TEXT,
    product_family TEXT,
    product_code TEXT,
    column_volume_ml REAL,
    recommended_flow_ml_min REAL,
    max_flow_ml_min REAL,
    pressure_reference_mpa REAL,
    pressure_reference_type TEXT,
    particle_size_um REAL,
    bed_dimensions TEXT,
    media_name TEXT,
    molecular_weight_range TEXT,
    ph_range TEXT,
    source_note TEXT,
    notes TEXT,
    UNIQUE(manufacturer_id, name)
);

CREATE TABLE IF NOT EXISTS column_instances (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    column_model_id INTEGER NOT NULL REFERENCES column_models(id),
    asset_tag TEXT,
    serial_number TEXT,
    first_used_date TEXT,
    run_count INTEGER NOT NULL DEFAULT 0,
    storage_location_id INTEGER REFERENCES storage_locations(id),
    status TEXT DEFAULT 'Active',
    notes TEXT,
    UNIQUE(asset_tag)
);

-- v0.5.2: maintenance log of instruments and physical columns (service, calibration, repair, cleaning…).
-- Written by the lab module; every edition has the same tables, so a database moves between editions unchanged.
CREATE TABLE IF NOT EXISTS maintenance_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipment_instance_id INTEGER REFERENCES equipment_instances(id) ON DELETE CASCADE,
    column_instance_id INTEGER REFERENCES column_instances(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    done_on TEXT NOT NULL,
    done_by TEXT,
    result TEXT,
    status_after TEXT,
    next_due TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    CHECK ((equipment_instance_id IS NULL) <> (column_instance_id IS NULL))
);
CREATE INDEX IF NOT EXISTS maintenance_by_equipment ON maintenance_events(equipment_instance_id, done_on);
CREATE INDEX IF NOT EXISTS maintenance_by_column ON maintenance_events(column_instance_id, done_on);

-- Protocols and plans (protocols.py): what a purification will be, before it is done.
CREATE TABLE IF NOT EXISTS protocols (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','established','retired')),
    version INTEGER NOT NULL DEFAULT 1,
    purpose TEXT,
    reference TEXT,
    steps_json TEXT NOT NULL DEFAULT '[]',
    final_json TEXT NOT NULL DEFAULT '[]',
    change_note TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    created_by_uid TEXT,
    created_by_name TEXT
);
-- Fixed versions of a protocol (protocols.py). A version is written when the protocol becomes
-- established or is first used by a plan, and never changes afterwards; changing a fixed protocol
-- writes the next version. A version used by a plan cannot be deleted.
CREATE TABLE IF NOT EXISTS protocol_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    protocol_uid TEXT NOT NULL,
    version INTEGER NOT NULL,
    name TEXT NOT NULL,
    status TEXT NOT NULL,
    purpose TEXT,
    reference TEXT,
    steps_json TEXT NOT NULL,
    final_json TEXT NOT NULL,
    change_note TEXT,
    fixed_at TEXT NOT NULL,
    fixed_by_uid TEXT,
    fixed_by_name TEXT,
    content_sha256 TEXT NOT NULL,
    UNIQUE(protocol_uid, version)
);
CREATE TRIGGER IF NOT EXISTS protocol_versions_fixed
BEFORE UPDATE ON protocol_versions
BEGIN SELECT RAISE(ABORT, 'A protocol version is fixed: save the protocol to write the next version'); END;
CREATE TRIGGER IF NOT EXISTS protocol_versions_kept
BEFORE DELETE ON protocol_versions
WHEN EXISTS (SELECT 1 FROM purification_plans WHERE protocol_uid=OLD.protocol_uid AND protocol_version=OLD.version)
BEGIN SELECT RAISE(ABORT, 'This protocol version was used by a plan and is kept'); END;
CREATE TABLE IF NOT EXISTS purification_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT NOT NULL UNIQUE,
    purification_id INTEGER NOT NULL UNIQUE REFERENCES purifications(id) ON DELETE CASCADE,
    mode TEXT NOT NULL CHECK (mode IN ('protocol','exploratory')),
    protocol_uid TEXT,
    protocol_name TEXT,
    protocol_version INTEGER,
    protocol_status TEXT,
    protocol_sha256 TEXT,
    steps_json TEXT NOT NULL DEFAULT '[]',
    final_json TEXT NOT NULL DEFAULT '[]',
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    created_by_uid TEXT,
    created_by_name TEXT
);

-- Experiment reports (experiment_report.py): frozen, versioned accounts of a purification.
-- A frozen version is never changed or deleted; the purification may be deleted later and its
-- reports stay (purification_id becomes NULL, the code and persistent ID remain).
CREATE TABLE IF NOT EXISTS experiment_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT NOT NULL UNIQUE,
    purification_id INTEGER REFERENCES purifications(id) ON DELETE SET NULL,
    purification_uid TEXT NOT NULL,
    purification_code TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    created_at TEXT NOT NULL,
    author_uid TEXT,
    author_name TEXT NOT NULL,
    author_orcid TEXT,
    authenticated INTEGER NOT NULL DEFAULT 0,
    reason TEXT,
    app_version TEXT NOT NULL,
    report_format INTEGER NOT NULL,
    data_json TEXT NOT NULL,
    data_sha256 TEXT NOT NULL,
    body_html TEXT NOT NULL,
    body_sha256 TEXT NOT NULL,
    previous_sha256 TEXT,
    record_sha256 TEXT NOT NULL UNIQUE,
    reviewed_by_uid TEXT,
    reviewed_by_name TEXT,
    reviewed_by_orcid TEXT,
    reviewed_at TEXT,
    review_note TEXT,
    review_sha256 TEXT,
    UNIQUE(purification_uid, version)
);
CREATE INDEX IF NOT EXISTS experiment_reports_by_purification ON experiment_reports(purification_id, version);
CREATE TRIGGER IF NOT EXISTS experiment_reports_frozen
BEFORE UPDATE OF uid, purification_uid, purification_code, version, created_at, author_uid, author_name, author_orcid,
    authenticated, reason, app_version, report_format, data_json, data_sha256, body_html, body_sha256, previous_sha256,
    record_sha256 ON experiment_reports
BEGIN SELECT RAISE(ABORT, 'Experiment reports are frozen: write a new version instead'); END;
CREATE TRIGGER IF NOT EXISTS experiment_reports_reviewed_once
BEFORE UPDATE OF reviewed_by_uid, reviewed_by_name, reviewed_by_orcid, reviewed_at, review_note, review_sha256 ON experiment_reports
WHEN OLD.review_sha256 IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'This report has already been reviewed'); END;
CREATE TRIGGER IF NOT EXISTS experiment_reports_kept
BEFORE DELETE ON experiment_reports
BEGIN SELECT RAISE(ABORT, 'Experiment reports cannot be deleted'); END;

CREATE TABLE IF NOT EXISTS media (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS antibiotics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS host_strains (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    organism TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS lookup_values (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    value TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL,
    UNIQUE(category, value)
);

CREATE TABLE IF NOT EXISTS constructs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    internal_id TEXT NOT NULL UNIQUE,
    target_name TEXT NOT NULL,
    description TEXT,
    domain_boundaries TEXT,
    source_organism TEXT,
    plasmid_name TEXT,
    vector_backbone TEXT,
    cloning_sites TEXT,
    antibiotic_resistance TEXT,
    tag_fusion TEXT,
    n_terminal_sequence TEXT,
    c_terminal_sequence TEXT,
    sequence TEXT,
    sequence_length INTEGER,
    molecular_weight_kda REAL,
    extinction_coefficient REAL,
    theoretical_pi REAL,
    cleavage_protease TEXT,
    cleavage_site TEXT,
    processing_notes TEXT,
    client TEXT,
    project TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS plates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plate_id TEXT NOT NULL UNIQUE,
    construct_id INTEGER NOT NULL REFERENCES constructs(id) ON DELETE CASCADE,
    plate_type TEXT,
    host_strain_id INTEGER REFERENCES host_strains(id),
    host TEXT,
    medium_id INTEGER REFERENCES media(id),
    medium TEXT,
    prepared_date TEXT,
    colony_source TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS plate_antibiotics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plate_id INTEGER NOT NULL REFERENCES plates(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    antibiotic_id INTEGER REFERENCES antibiotics(id),
    antibiotic_name TEXT NOT NULL,
    concentration REAL,
    unit TEXT,
    UNIQUE(plate_id, sequence_no)
);

CREATE TABLE IF NOT EXISTS expression_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expression_id TEXT NOT NULL UNIQUE,
    construct_id INTEGER NOT NULL REFERENCES constructs(id) ON DELETE CASCADE,
    source_type TEXT,
    source_plate_id INTEGER REFERENCES plates(id) ON DELETE SET NULL,
    host_strain_id INTEGER REFERENCES host_strains(id),
    host TEXT,
    medium_id INTEGER REFERENCES media(id),
    medium TEXT,
    culture_volume_l REAL,
    induction TEXT,
    temperature_c REAL,
    harvest_date TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS starter_cultures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expression_batch_id INTEGER NOT NULL REFERENCES expression_batches(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    source_type TEXT,
    source_plate_id INTEGER REFERENCES plates(id) ON DELETE SET NULL,
    host_strain_id INTEGER REFERENCES host_strains(id),
    host TEXT,
    medium_id INTEGER REFERENCES media(id),
    medium TEXT,
    volume_ml REAL,
    inoculum_used_ml REAL,
    temperature_c REAL,
    growth_time_h REAL,
    notes TEXT,
    UNIQUE(expression_batch_id, sequence_no)
);

CREATE TABLE IF NOT EXISTS expression_antibiotics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expression_batch_id INTEGER NOT NULL REFERENCES expression_batches(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    antibiotic_id INTEGER REFERENCES antibiotics(id),
    antibiotic_name TEXT NOT NULL,
    concentration REAL,
    unit TEXT,
    UNIQUE(expression_batch_id, sequence_no)
);

CREATE TABLE IF NOT EXISTS purifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    purification_id TEXT NOT NULL UNIQUE,
    expression_batch_id INTEGER NOT NULL REFERENCES expression_batches(id) ON DELETE CASCADE,
    source_pool_id INTEGER REFERENCES pools(id) ON DELETE SET NULL,
    purification_date TEXT,
    starting_material TEXT,
    workflow_summary TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS operations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    purification_id INTEGER NOT NULL REFERENCES purifications(id) ON DELETE CASCADE,
    operation_no INTEGER NOT NULL,
    operation_type TEXT NOT NULL,
    custom_operation_name TEXT,
    notes TEXT,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(purification_id, operation_no)
);

CREATE TABLE IF NOT EXISTS lysis_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    lysis_method TEXT,
    equipment_model_id INTEGER REFERENCES equipment_models(id),
    equipment_instance_id INTEGER REFERENCES equipment_instances(id),
    buffer_name TEXT,
    starting_volume_ml REAL,
    pressure_bar REAL,
    pressure_psi REAL,
    cycles INTEGER,
    duration_min REAL,
    temperature_c REAL,
    sonication_amplitude_percent REAL,
    pulse_on_s REAL,
    pulse_off_s REAL,
    additives TEXT,
    output TEXT
);

CREATE TABLE IF NOT EXISTS centrifugation_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    purpose TEXT,
    equipment_model_id INTEGER REFERENCES equipment_models(id),
    equipment_instance_id INTEGER REFERENCES equipment_instances(id),
    rotor_model_id INTEGER REFERENCES rotor_models(id),
    rcf_xg REAL,
    rpm REAL,
    temperature_c REAL,
    duration_min REAL,
    starting_volume_ml REAL,
    final_volume_ml REAL,
    concentrator_device TEXT,
    mwco_kda REAL,
    collection TEXT
);

CREATE TABLE IF NOT EXISTS qc_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    analytics_method TEXT,
    equipment_model_id INTEGER REFERENCES equipment_models(id),
    equipment_instance_id INTEGER REFERENCES equipment_instances(id),
    sample_fraction TEXT,
    wavelength_nm REAL,
    a280_absorbance REAL,
    dilution_factor REAL,
    pathlength_mm REAL,
    extinction_coefficient REAL,
    molecular_weight_kda REAL,
    concentration_mg_ml REAL,
    result TEXT
);

CREATE TABLE IF NOT EXISTS filtration_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    filtration_mode TEXT,
    filter_type TEXT,
    pore_size_um REAL,
    starting_volume_ml REAL,
    output TEXT
);

CREATE TABLE IF NOT EXISTS buffer_exchange_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    exchange_method TEXT,
    source_buffer TEXT,
    destination_buffer TEXT,
    device TEXT,
    mwco_kda REAL,
    starting_volume_ml REAL,
    exchange_cycles INTEGER,
    output TEXT
);

CREATE TABLE IF NOT EXISTS fplc_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    equipment_model_id INTEGER REFERENCES equipment_models(id),
    equipment_instance_id INTEGER REFERENCES equipment_instances(id),
    system_name_snapshot TEXT,
    technique_id INTEGER REFERENCES separation_techniques(id),
    column_model_id INTEGER REFERENCES column_models(id),
    column_instance_id INTEGER REFERENCES column_instances(id),
    column_name_snapshot TEXT,
    column_manufacturer_snapshot TEXT,
    column_legacy_brand_snapshot TEXT,
    column_product_code_snapshot TEXT,
    column_volume_ml REAL,
    flow_rate_ml_min REAL,
    max_flow_rate_ml_min REAL,
    pressure_limit_mpa REAL,
    buffer_a TEXT,
    buffer_b TEXT,
    method_base_unit TEXT,
    uv1_nm REAL,
    fraction_type TEXT,
    fractions TEXT,
    output TEXT,
    execution_notes TEXT
);

CREATE TABLE IF NOT EXISTS imported_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sha256 TEXT NOT NULL UNIQUE,
    original_filename TEXT NOT NULL,
    file_kind TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    parser_version TEXT,
    parse_status TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS fplc_methods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operation_id INTEGER NOT NULL REFERENCES operations(id) ON DELETE CASCADE,
    method_name TEXT,
    source_type TEXT NOT NULL DEFAULT 'manual',
    detail_level TEXT NOT NULL DEFAULT 'basic',
    imported_file_id INTEGER REFERENCES imported_files(id),
    notes TEXT,
    UNIQUE(operation_id)
);

CREATE TABLE IF NOT EXISTS fplc_phases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    method_id INTEGER NOT NULL REFERENCES fplc_methods(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    phase_type TEXT NOT NULL,
    name TEXT,
    source_type TEXT,
    inherit_flow INTEGER,
    flow_rate_ml_min REAL,
    volume_value REAL,
    volume_unit TEXT,
    buffer_a TEXT,
    buffer_b TEXT,
    percent_b REAL,
    elution_mode TEXT,
    fraction_mode TEXT,
    fraction_volume_ml REAL,
    notes TEXT,
    parameters_json TEXT NOT NULL DEFAULT '{}',
    UNIQUE(method_id, sequence_no)
);

CREATE TABLE IF NOT EXISTS fplc_gradient_segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_id INTEGER NOT NULL REFERENCES fplc_phases(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    segment_type TEXT,
    start_percent_b REAL,
    target_percent_b REAL,
    length_value REAL,
    length_unit TEXT,
    notes TEXT,
    UNIQUE(phase_id, sequence_no)
);

CREATE TABLE IF NOT EXISTS fplc_run_segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operation_id INTEGER NOT NULL REFERENCES operations(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    imported_file_id INTEGER REFERENCES imported_files(id),
    filename TEXT,
    segment_role TEXT,
    execution_status TEXT,
    result_name TEXT,
    result_state TEXT,
    system_name TEXT,
    instrument_configuration TEXT,
    column_name TEXT,
    technique TEXT,
    started_at TEXT,
    ended_at TEXT,
    pause_count INTEGER,
    notes TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    UNIQUE(operation_id, sequence_no)
);

CREATE TABLE IF NOT EXISTS fplc_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_segment_id INTEGER NOT NULL REFERENCES fplc_run_segments(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    event_time TEXT,
    event_type TEXT,
    description TEXT,
    volume_ml REAL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    UNIQUE(run_segment_id, sequence_no)
);

CREATE TABLE IF NOT EXISTS pools (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pool_id TEXT NOT NULL UNIQUE,
    purification_id INTEGER NOT NULL REFERENCES purifications(id) ON DELETE CASCADE,
    parent_pool_id INTEGER REFERENCES pools(id) ON DELETE SET NULL,
    source_operation_id INTEGER REFERENCES operations(id) ON DELETE SET NULL,
    label TEXT,
    volume_ml REAL,
    concentration_mg_ml REAL,
    buffer TEXT,
    status TEXT,
    destination TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS physical_samples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sample_code TEXT NOT NULL UNIQUE,
    sample_type TEXT NOT NULL,
    construct_id INTEGER REFERENCES constructs(id) ON DELETE CASCADE,
    plate_id INTEGER REFERENCES plates(id) ON DELETE CASCADE,
    expression_batch_id INTEGER REFERENCES expression_batches(id) ON DELETE CASCADE,
    pool_id INTEGER REFERENCES pools(id) ON DELETE CASCADE,
    label TEXT,
    amount_value REAL,
    amount_unit TEXT,
    notes TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sample_location_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    physical_sample_id INTEGER NOT NULL REFERENCES physical_samples(id) ON DELETE CASCADE,
    storage_location_id INTEGER NOT NULL REFERENCES storage_locations(id),
    moved_in_at TEXT NOT NULL,
    moved_out_at TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS expression_pellets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expression_batch_id INTEGER NOT NULL REFERENCES expression_batches(id) ON DELETE CASCADE,
    tube_no INTEGER NOT NULL,
    mass_g REAL,
    physical_sample_id INTEGER NOT NULL REFERENCES physical_samples(id) ON DELETE CASCADE,
    UNIQUE(expression_batch_id, tube_no)
);

CREATE TABLE IF NOT EXISTS pool_aliquots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pool_id INTEGER NOT NULL REFERENCES pools(id) ON DELETE CASCADE,
    aliquot_no INTEGER NOT NULL,
    volume_ml REAL,
    concentration_mg_ml REAL,
    physical_sample_id INTEGER NOT NULL REFERENCES physical_samples(id) ON DELETE CASCADE,
    UNIQUE(pool_id, aliquot_no)
);

CREATE INDEX IF NOT EXISTS idx_expr_construct ON expression_batches(construct_id);
CREATE INDEX IF NOT EXISTS idx_plate_construct ON plates(construct_id);
CREATE INDEX IF NOT EXISTS idx_pur_expr ON purifications(expression_batch_id);
CREATE INDEX IF NOT EXISTS idx_ops_pur ON operations(purification_id, operation_no);
CREATE INDEX IF NOT EXISTS idx_pool_pur ON pools(purification_id);
CREATE INDEX IF NOT EXISTS idx_location_parent ON storage_locations(parent_id);
CREATE INDEX IF NOT EXISTS idx_sample_construct ON physical_samples(construct_id);
CREATE INDEX IF NOT EXISTS idx_sample_expr ON physical_samples(expression_batch_id);
CREATE INDEX IF NOT EXISTS idx_sample_pool ON physical_samples(pool_id);

-- v0.4.0: people identified by ORCID iD (or a Google Scholar profile), lab settings,
-- the person acting in the current write transaction, and retired persistent IDs.
CREATE TABLE IF NOT EXISTS people (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT,
    display_name TEXT NOT NULL,
    orcid TEXT UNIQUE,
    google_scholar_id TEXT UNIQUE,
    email TEXT,
    affiliation TEXT,
    ror_id TEXT,
    role TEXT,
    orcid_status TEXT,
    orcid_public_name TEXT,
    orcid_checked_at TEXT,
    share_in_exports INTEGER NOT NULL DEFAULT 1,
    active INTEGER NOT NULL DEFAULT 1,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK (orcid IS NOT NULL OR google_scholar_id IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS session_actor (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    person_id INTEGER
);

CREATE TABLE IF NOT EXISTS chemicals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    synonyms TEXT,
    chebi_id TEXT,
    pubchem_cid TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS retired_ids (
    uid TEXT PRIMARY KEY,
    table_name TEXT NOT NULL,
    record_id INTEGER,
    local_code TEXT,
    retired_at TEXT NOT NULL
);
'''


# ---------------------------------------------------------------- automatic snapshots
# Consistent SQLite copies kept next to the data (data/snapshots): one before any upgrade
# (kept), and one per day while PurifyLog is used (the last AUTO_SNAPSHOTS_KEEP are kept).
# They protect against mistakes and failed upgrades, not against losing the disk: keep
# downloading full backups to another place.
AUTO_SNAPSHOTS_KEEP = 10
AUTO_SNAPSHOT_HOURS = 20


def snapshot_dir() -> Path:
    return DATA_DIR / "snapshots"


def _version_key(v: str) -> tuple:
    return tuple(int(x) if x.isdigit() else 0 for x in str(v).split("."))


def _stored_versions() -> set[str]:
    if not DB_PATH.exists():
        return set()
    con = sqlite3.connect(DB_PATH)
    try:
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_version'").fetchone():
            return set()
        return {r[0] for r in con.execute("SELECT version FROM schema_version")}
    finally:
        con.close()


def take_snapshot(kind: str) -> Path:
    """Write a consistent copy of the database to data/snapshots/<kind>_<UTC time>.sqlite."""
    folder = snapshot_dir()
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    final = folder / f"{kind}_{stamp}.sqlite"
    partial = folder / f".{final.name}.partial"
    source, target = sqlite3.connect(DB_PATH), sqlite3.connect(partial)
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()
    os.replace(partial, final)  # a half-written copy never looks like a snapshot
    return final


def pre_upgrade_snapshot() -> Path | None:
    """Copy an existing database before this version changes it for the first time."""
    versions = _stored_versions()
    if not versions or APP_VERSION in versions:
        return None
    latest = max(versions, key=_version_key)
    try:
        return take_snapshot(f"before-upgrade-from-v{latest}")
    except (OSError, sqlite3.Error) as e:
        raise RuntimeError(f"PurifyLog {APP_VERSION} makes a safety copy of the database before upgrading it, and the copy failed ({e}). "
                           "Nothing was changed. Free some disk space (or check permissions on the data folder) and start again.") from e


def auto_snapshot(min_hours: float = AUTO_SNAPSHOT_HOURS, keep: int = AUTO_SNAPSHOTS_KEEP) -> Path | None:
    """Daily safety copy (skipped for an empty database or when PURIFYLOG_AUTO_SNAPSHOTS=0)."""
    if os.environ.get("PURIFYLOG_AUTO_SNAPSHOTS", "1") == "0" or not DB_PATH.exists():
        return None
    with connect() as con:
        if not con.execute("SELECT 1 FROM constructs LIMIT 1").fetchone():
            return None
    existing = sorted(snapshot_dir().glob("auto_*.sqlite"), key=lambda p: p.stat().st_mtime)
    if existing and (datetime.now().timestamp() - existing[-1].stat().st_mtime) < min_hours * 3600:
        return None
    made = take_snapshot("auto")
    existing = sorted(snapshot_dir().glob("auto_*.sqlite"), key=lambda p: p.stat().st_mtime)
    for old in existing[:-keep] if keep > 0 else []:
        old.unlink()
    return made


def list_snapshots() -> list[dict[str, Any]]:
    folder = snapshot_dir()
    if not folder.exists():
        return []
    out = []
    for p in sorted(folder.glob("*.sqlite"), key=lambda p: p.stat().st_mtime, reverse=True):
        kind = "before upgrade" if p.name.startswith("before-upgrade") else "daily" if p.name.startswith("auto_") else "other"
        out.append({"name": p.name, "kind": kind, "bytes": p.stat().st_size,
                    "created_at": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")})
    return out


def set_setting(key: str, value: str) -> None:
    with transaction() as con:
        con.execute("INSERT INTO app_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def init_db() -> None:
    ensure_data_dirs()
    pre_upgrade_snapshot()
    con = connect()
    try:
        con.executescript(SCHEMA)
        con.execute("BEGIN IMMEDIATE")
        con.execute(
            "INSERT OR IGNORE INTO schema_version(version,applied_at) VALUES(?,?)",
            (APP_VERSION, utcnow()),
        )
        _migrate(con)
        import protocols  # here, not at the top: protocols imports db
        protocols.fix_used_versions(con)
        _install_uid_guards(con)
        _fill_missing_uids(con)
        _ensure_settings(con)
        seed_reference_data(con)
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


MIGRATION_COLUMNS = {
    # v0.3.0: maintenance tracking for physical equipment (managed from the lab inventory workbook).
    # v0.4.0: persistent ID (uid) on every record; database identifiers for expression hosts.
    "equipment_instances": {"last_service_date": "TEXT", "next_service_due": "TEXT", "uid": "TEXT"},
    "column_instances": {"last_cleaned_date": "TEXT", "uid": "TEXT"},
    "host_strains": {"genotype": "TEXT", "ncbi_taxonomy_id": "TEXT", "cellosaurus_id": "TEXT"},
    "constructs": {"uid": "TEXT"}, "plates": {"uid": "TEXT"}, "expression_batches": {"uid": "TEXT"},
    "purifications": {"uid": "TEXT"}, "operations": {"uid": "TEXT"}, "pools": {"uid": "TEXT"},
    "physical_samples": {"uid": "TEXT"}, "people": {"uid": "TEXT"},
    # v0.6.1: protocol versions (pending note of the working copy; fingerprint of the version a plan used).
    "protocols": {"change_note": "TEXT"}, "purification_plans": {"protocol_sha256": "TEXT"},
}


def _migrate(con: sqlite3.Connection) -> None:
    """Add columns introduced after the original schema without rewriting data."""
    for table, columns in MIGRATION_COLUMNS.items():
        existing = {r[1] for r in con.execute(f'PRAGMA table_info("{table}")')}
        for name, kind in columns.items():
            if name not in existing:
                con.execute(f'ALTER TABLE "{table}" ADD COLUMN "{name}" {kind}')


SETTING_KEYS = {
    "lab_name": "Lab or group name, shown in exports",
    "institution": "Institution",
    "institution_ror": "Institution ROR ID",
    "export_license": "Licence for data exports (e.g. CC-BY-4.0); leave blank to decide per export",
}


def _ensure_settings(con: sqlite3.Connection) -> None:
    """database_uid identifies this database in exports; anonymisation_salt never leaves it."""
    for key in ("database_uid", "anonymisation_salt"):
        if not con.execute("SELECT 1 FROM app_settings WHERE key=?", (key,)).fetchone():
            con.execute("INSERT INTO app_settings(key,value) VALUES(?,?)", (key, new_uid()))


def get_settings(include_private: bool = False) -> dict[str, Any]:
    with connect() as con:
        values = {r[0]: r[1] for r in con.execute("SELECT key,value FROM app_settings").fetchall()}
    out = {k: values.get(k) or "" for k in SETTING_KEYS}
    out["database_uid"] = values.get("database_uid") or ""
    if include_private:
        out["anonymisation_salt"] = values.get("anonymisation_salt") or ""
    return out


def save_settings(data: dict[str, Any]) -> dict[str, Any]:
    import identifiers
    clean = {}
    for key in SETTING_KEYS:
        if key not in data:
            continue
        value = str(data.get(key) or "").strip()
        if len(value) > 300:
            raise ValueError(f"{SETTING_KEYS[key]} is too long")
        if key == "institution_ror" and value:
            value = identifiers.normalize("ror", value)
        clean[key] = value
    with transaction() as con:
        for key, value in clean.items():
            con.execute("INSERT INTO app_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
    return get_settings()


def _get_id(con: sqlite3.Connection, table: str, field: str, value: str) -> int | None:
    row = con.execute(f"SELECT id FROM {table} WHERE {field}=?", (value,)).fetchone()
    return int(row[0]) if row else None


def _ensure_manufacturer(con: sqlite3.Connection, name: str, legacy_name: str | None = None) -> int:
    con.execute(
        "INSERT OR IGNORE INTO manufacturers(name,legacy_name) VALUES(?,?)",
        (name, legacy_name),
    )
    return _get_id(con, "manufacturers", "name", name)  # type: ignore[return-value]


def _ensure_category(con: sqlite3.Connection, name: str) -> int:
    con.execute("INSERT OR IGNORE INTO equipment_categories(name) VALUES(?)", (name,))
    return _get_id(con, "equipment_categories", "name", name)  # type: ignore[return-value]


def _ensure_technique(con: sqlite3.Connection, name: str) -> int:
    con.execute("INSERT OR IGNORE INTO separation_techniques(name) VALUES(?)", (name,))
    return _get_id(con, "separation_techniques", "name", name)  # type: ignore[return-value]


def seed_reference_data(con: sqlite3.Connection) -> None:
    manufacturers = [
        ("Cytiva", "GE Healthcare Life Sciences"),
        ("Beckman Coulter", None),
        ("Thermo Scientific", None),
        ("Eppendorf", None),
        ("DeNovix", None),
        ("Implen", None),
        ("Avestin", None),
        ("Sonics & Materials", None),
        ("Sartorius", None),
        ("Merck / MilliporeSigma", None),
        ("Bio-Rad", None),
        ("Knauer", None),
    ]
    for name, legacy in manufacturers:
        _ensure_manufacturer(con, name, legacy)

    for cat in ["Centrifuge", "FPLC system", "Spectrophotometer", "Sonicator", "Homogeniser", "DLS instrument", "Gel electrophoresis system"]:
        _ensure_category(con, cat)

    for technique in ["Affinity", "Ion exchange", "Size-exclusion (SEC)", "Desalting", "Hydrophobic interaction (HIC)", "Mixed-mode / multimodal", "Other"]:
        _ensure_technique(con, technique)

    for name in ["LB", "2xYT", "TB", "Auto-induction", "LB agar", "2xYT agar"]:
        con.execute("INSERT OR IGNORE INTO media(name) VALUES(?)", (name,))
    for name in ["Kanamycin", "Ampicillin", "Streptomycin", "Chloramphenicol"]:
        con.execute("INSERT OR IGNORE INTO antibiotics(name) VALUES(?)", (name,))
    for name in ["BL21(DE3)", "Rosetta2(DE3)", "SHuffle T7", "HEK293", "Sf9"]:
        con.execute("INSERT OR IGNORE INTO host_strains(name) VALUES(?)", (name,))

    # v0.4.1: common buffer components. Database IDs are left for the lab to fill in (Excel, Chemicals tab).
    for name, synonyms in [("HEPES", ""), ("Tris", "Tris-HCl; Tris base; Trizma; tris(hydroxymethyl)aminomethane"), ("NaCl", "sodium chloride"),
                           ("KCl", "potassium chloride"), ("Glycerol", "GLY"), ("Imidazole", ""), ("TCEP", "TCEP-HCl; tris(2-carboxyethyl)phosphine"),
                           ("DTT", "dithiothreitol"), ("β-mercaptoethanol", "BME; 2-mercaptoethanol; beta-mercaptoethanol"), ("EDTA", ""),
                           ("MgCl2", "magnesium chloride"), ("MES", ""), ("Sodium phosphate", "NaPi"), ("Potassium phosphate", "KPi"),
                           ("L-Arginine", "arginine; Arg"), ("Sucrose", ""), ("Triton X-100", ""), ("Tween 20", "polysorbate 20"),
                           ("DDM", "n-dodecyl-β-D-maltoside; dodecyl maltoside"), ("CHAPS", ""), ("Urea", ""),
                           ("Guanidine hydrochloride", "GdnHCl; guanidinium chloride"), ("Glutathione", "GSH; reduced glutathione"),
                           ("ZnCl2", "zinc chloride")]:
        con.execute("INSERT OR IGNORE INTO chemicals(name,synonyms) VALUES(?,?)", (name, synonyms or None))

    now = utcnow()
    default_lookup = {
        "Hosts": ["BL21(DE3)", "Rosetta2(DE3)", "SHuffle T7", "HEK293", "Sf9"],
        "Antibiotics": ["Kanamycin", "Ampicillin", "Streptomycin", "Chloramphenicol"],
        "Media": ["LB", "2xYT", "TB", "Auto-induction", "LB agar", "2xYT agar"],
        "Storage units": ["-80°C freezer", "-20°C freezer", "4°C fridge", "Cold room", "Room-temperature cabinet"],
        "Operation types": ["Cell lysis", "Centrifugation", "Filtration", "FPLC chromatography", "Buffer exchange / dialysis", "QC / analytics", "Storage", "Other / free text"],
        "Buffers": [], "Columns": [], "Instruments": [], "Manufacturers": [m[0] for m in manufacturers], "Clients": [], "Projects": [],
    }
    for category, values in default_lookup.items():
        for value in values:
            con.execute(
                "INSERT OR IGNORE INTO lookup_values(category,value,notes,created_at) VALUES(?,?,?,?)",
                (category, value, "", now),
            )

    # Equipment models. Manufacturer and category are normalized.
    equipment = [
        ("Beckman Coulter", "Centrifuge", "Avanti J-15R", None, {}),
        ("Cytiva", "FPLC system", "ÄKTA Pure", "GE Healthcare Life Sciences", {}),
        ("Cytiva", "FPLC system", "ÄKTA Avant", "GE Healthcare Life Sciences", {}),
        ("Cytiva", "FPLC system", "ÄKTA Start", "GE Healthcare Life Sciences", {}),
        ("Cytiva", "FPLC system", "ÄKTA Explorer", "GE Healthcare Life Sciences", {"legacy": True}),
        # Other common FPLC systems, so the list is not ÄKTA-only. Add your own
        # in Lab setup or in the Excel workbook; size variants (e.g. 10 / 100,
        # 25 / 150) go in the instrument's notes or display name.
        ("Cytiva", "FPLC system", "ÄKTA go", None, {}),
        ("Cytiva", "FPLC system", "ÄKTAprime plus", "GE Healthcare Life Sciences", {}),
        ("Cytiva", "FPLC system", "ÄKTA purifier", "GE Healthcare Life Sciences", {"legacy": True}),
        ("Bio-Rad", "FPLC system", "NGC Quest", None, {"software": "ChromLab"}),
        ("Bio-Rad", "FPLC system", "NGC Scout", None, {"software": "ChromLab"}),
        ("Bio-Rad", "FPLC system", "NGC Discover", None, {"software": "ChromLab"}),
        ("Bio-Rad", "FPLC system", "NGC Discover Pro", None, {"software": "ChromLab"}),
        ("Bio-Rad", "FPLC system", "BioLogic DuoFlow", None, {"legacy": True}),
        ("Knauer", "FPLC system", "AZURA Bio lab system", None, {}),
        ("Knauer", "FPLC system", "AZURA Bio purification system", None, {}),
        ("Thermo Scientific", "Spectrophotometer", "NanoDrop One", None, {}),
        ("Thermo Scientific", "Spectrophotometer", "NanoDrop 2000 / 2000c", None, {}),
        ("Eppendorf", "Spectrophotometer", "BioSpectrometer", None, {}),
        ("DeNovix", "Spectrophotometer", "DS-11 / DS-11 FX+", None, {}),
        ("Implen", "Spectrophotometer", "NanoPhotometer N60 / NP80", None, {}),
        ("Avestin", "Homogeniser", "EmulsiFlex-C5", None, {}),
        ("Sonics & Materials", "Sonicator", "Vibra-Cell", None, {}),
    ]
    for mfr, cat, model, legacy, specs in equipment:
        mid = _ensure_manufacturer(con, mfr)
        cid = _ensure_category(con, cat)
        con.execute(
            """INSERT OR IGNORE INTO equipment_models
               (manufacturer_id,category_id,model_name,legacy_brand,specifications_json)
               VALUES(?,?,?,?,?)""",
            (mid, cid, model, legacy, jdumps(specs)),
        )

    # Rotor model and compatibility explicitly normalized.
    beck = _ensure_manufacturer(con, "Beckman Coulter")
    con.execute(
        "INSERT OR IGNORE INTO rotor_models(manufacturer_id,name,rotor_type,capacity,notes) VALUES(?,?,?,?,?)",
        (beck, "JS-4.750", "Swinging bucket", "4 × 750 mL family", "Reference rotor used in the prototype; verify exact installed configuration."),
    )
    avanti = con.execute(
        """SELECT em.id FROM equipment_models em
           JOIN manufacturers m ON m.id=em.manufacturer_id
           JOIN equipment_categories c ON c.id=em.category_id
           WHERE m.name='Beckman Coulter' AND c.name='Centrifuge' AND em.model_name='Avanti J-15R'"""
    ).fetchone()
    rotor = con.execute("SELECT id FROM rotor_models WHERE name='JS-4.750'").fetchone()
    if avanti and rotor:
        con.execute("INSERT OR IGNORE INTO equipment_rotor_compatibility(equipment_model_id,rotor_model_id) VALUES(?,?)", (avanti[0], rotor[0]))

    # Representative column catalogue. Values are stored as reference metadata
    # and can be superseded by an imported UNICORN column snapshot.
    columns = [
        ("Affinity", "HisTrap HP, 1 ml", 1, 1, 4, 0.5, "hardware limit", "17-5247-01", "Ni Sepharose High Performance"),
        ("Affinity", "HisTrap HP, 5 ml", 5, 5, 20, 0.5, "hardware limit", "17-5248-02", "Ni Sepharose High Performance"),
        ("Affinity", "HisTrap IMAC FF, 1 ml", 1, 1, 4, 0.5, "hardware limit", None, None),
        ("Affinity", "HisTrap IMAC FF, 5 ml", 5, 5, 20, 0.5, "hardware limit", None, None),
        ("Affinity", "StrepTrap HP, 1 ml", 1, 1, 4, 0.5, "hardware limit", None, None),
        ("Affinity", "StrepTrap HP, 5 ml", 5, 5, 20, 0.5, "hardware limit", None, None),
        ("Affinity", "MBPTrap HP, 1 ml", 1, 1, 4, 0.5, "hardware limit", None, None),
        ("Affinity", "MBPTrap HP, 5 ml", 5, 5, 20, 0.5, "hardware limit", None, None),
        ("Affinity", "HiTrap Protein A HP, 1 ml", 1, 0.5, 4, 0.5, "hardware limit", None, None),
        ("Affinity", "HiTrap Protein A HP, 5 ml", 5, 2.5, 20, 0.5, "hardware limit", None, None),
        ("Ion exchange", "HiTrap Q HP, 1 ml", 1, 1, 4, 0.5, "hardware limit", None, None),
        ("Ion exchange", "HiTrap Q HP, 5 ml", 5, 5, 20, 0.5, "hardware limit", None, None),
        ("Ion exchange", "HiTrap SP HP, 1 ml", 1, 1, 4, 0.5, "hardware limit", None, None),
        ("Ion exchange", "HiTrap SP HP, 5 ml", 5, 5, 20, 0.5, "hardware limit", None, None),
        ("Ion exchange", "Mono Q 5/50 GL", 1, 1, 3, 4, "maximum pressure over column", None, None),
        ("Ion exchange", "Mono S 5/50 GL", 1, 1, 3, 4, "maximum pressure over column", None, None),
        ("Size-exclusion (SEC)", "Superdex 75 Increase 10/300 GL", 24, 0.8, 1.6, 3.0, "typical pressure drop at max flow", "29148721", None),
        ("Size-exclusion (SEC)", "Superdex 200 Increase 10/300 GL", 24, 0.75, 1.8, 3.0, "typical pressure drop at max flow", "28990944", None),
        ("Size-exclusion (SEC)", "Superose 6 Increase 10/300 GL", 24, 0.5, 1.0, 3.0, "pressure reference", None, None),
        ("Size-exclusion (SEC)", "HiLoad 16/600 Superdex 75 pg", 120, 1.0, 1.7, 0.3, "maximum operating pressure", "28989333", None),
        ("Size-exclusion (SEC)", "HiLoad 16/600 Superdex 200 pg", 120, 1.0, 1.7, 0.3, "maximum operating pressure", "28989335", None),
        ("Desalting", "HiTrap Desalting, 5 ml", 5, 5, 5, 0.5, "reference / verify installed column", None, None),
        ("Desalting", "HiPrep 26/10 Desalting", 53, 10, 15, 0.15, "operating pressure reference", "17508701", None),
        ("Hydrophobic interaction (HIC)", "HiTrap Phenyl HP, 1 ml", 1, 1, 4, 0.5, "hardware limit", None, None),
        ("Hydrophobic interaction (HIC)", "HiTrap Phenyl HP, 5 ml", 5, 5, 20, 0.5, "hardware limit", None, None),
    ]
    cytiva = _ensure_manufacturer(con, "Cytiva", "GE Healthcare Life Sciences")
    for technique, name, vol, rec, maxf, pressure, ptype, code, media_name in columns:
        tid = _ensure_technique(con, technique)
        con.execute(
            """INSERT OR IGNORE INTO column_models
               (manufacturer_id,technique_id,name,legacy_brand,product_code,column_volume_ml,
                recommended_flow_ml_min,max_flow_ml_min,pressure_reference_mpa,pressure_reference_type,
                media_name,source_note)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
            (cytiva, tid, name, "GE Healthcare Life Sciences", code, vol, rec, maxf, pressure, ptype, media_name,
             "Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run."),
        )


def rows(con: sqlite3.Connection, sql: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
    return [dict(r) for r in con.execute(sql, tuple(params)).fetchall()]


def one(con: sqlite3.Connection, sql: str, params: Iterable[Any] = ()) -> dict[str, Any] | None:
    r = con.execute(sql, tuple(params)).fetchone()
    return dict(r) if r else None


def next_construct_code(con: sqlite3.Connection) -> str:
    vals = [r[0] for r in con.execute("SELECT internal_id FROM constructs").fetchall()]
    mx = 0
    for v in vals:
        if isinstance(v, str) and v.startswith("C") and v[1:].isdigit():
            mx = max(mx, int(v[1:]))
    return f"C{mx+1:04d}"


def next_plate_code(con: sqlite3.Connection, construct_id: int) -> str:
    c = con.execute("SELECT internal_id FROM constructs WHERE id=?", (construct_id,)).fetchone()
    if not c:
        raise ValueError("Construct not found")
    prefix = c[0]
    vals = [r[0] for r in con.execute("SELECT plate_id FROM plates WHERE construct_id=?", (construct_id,)).fetchall()]
    mx = 0
    for v in vals:
        marker = "-PL"
        if marker in v:
            tail = v.rsplit(marker, 1)[1]
            if tail.isdigit():
                mx = max(mx, int(tail))
    return f"{prefix}-PL{mx+1:02d}"


def next_expression_code(con: sqlite3.Connection, construct_id: int) -> str:
    c = con.execute("SELECT internal_id FROM constructs WHERE id=?", (construct_id,)).fetchone()
    if not c:
        raise ValueError("Construct not found")
    prefix = c[0]
    vals = [r[0] for r in con.execute("SELECT expression_id FROM expression_batches WHERE construct_id=?", (construct_id,)).fetchall()]
    mx = 0
    for v in vals:
        if "-E" in v:
            tail = v.rsplit("-E", 1)[1]
            if tail.isdigit():
                mx = max(mx, int(tail))
    return f"{prefix}-E{mx+1:03d}"


def next_purification_code(con: sqlite3.Connection, expression_batch_id: int) -> str:
    e = con.execute("SELECT expression_id FROM expression_batches WHERE id=?", (expression_batch_id,)).fetchone()
    if not e:
        raise ValueError("Expression batch not found")
    prefix = e[0]
    vals = [r[0] for r in con.execute("SELECT purification_id FROM purifications WHERE expression_batch_id=?", (expression_batch_id,)).fetchall()]
    mx = 0
    for v in vals:
        if "-PUR" in v:
            tail = v.rsplit("-PUR", 1)[1]
            if tail.isdigit():
                mx = max(mx, int(tail))
    return f"{prefix}-PUR{mx+1:02d}"


def next_pool_code(con: sqlite3.Connection, purification_id: int) -> str:
    p = con.execute("SELECT purification_id FROM purifications WHERE id=?", (purification_id,)).fetchone()
    if not p:
        raise ValueError("Purification not found")
    prefix = p[0]
    vals = [r[0] for r in con.execute("SELECT pool_id FROM pools WHERE purification_id=?", (purification_id,)).fetchall()]
    mx = 0
    for v in vals:
        if "-P" in v:
            tail = v.rsplit("-P", 1)[1]
            if tail.isdigit():
                mx = max(mx, int(tail))
    return f"{prefix}-P{mx+1:02d}"


def ensure_location_path(con: sqlite3.Connection, loc: dict[str, Any] | None) -> int | None:
    if not loc:
        return None
    levels = [
        ("site", "Site / lab"),
        ("storage_unit", "Storage unit"),
        ("compartment", "Compartment"),
        ("shelf_rack", "Shelf / rack"),
        ("box", "Box"),
        ("position", "Position"),
    ]
    parent: int | None = None
    last: int | None = None
    for key, location_type in levels:
        name = str(loc.get(key) or "").strip()
        if not name:
            continue
        if parent is None:
            existing = con.execute(
                "SELECT id FROM storage_locations WHERE parent_id IS NULL AND location_type=? AND name=?",
                (location_type, name),
            ).fetchone()
        else:
            existing = con.execute(
                "SELECT id FROM storage_locations WHERE parent_id=? AND location_type=? AND name=?",
                (parent, location_type, name),
            ).fetchone()
        if existing:
            last = int(existing[0])
        else:
            cur = con.execute(
                "INSERT INTO storage_locations(parent_id,location_type,name,notes) VALUES(?,?,?,?)",
                (parent, location_type, name, loc.get("notes") if key == levels[-1][0] else None),
            )
            last = int(cur.lastrowid)
        parent = last
    return last


def location_path(con: sqlite3.Connection, location_id: int | None) -> dict[str, str]:
    if not location_id:
        return {}
    chain: list[sqlite3.Row] = []
    cur_id = location_id
    seen: set[int] = set()
    while cur_id and cur_id not in seen:
        seen.add(cur_id)
        r = con.execute("SELECT id,parent_id,location_type,name,notes FROM storage_locations WHERE id=?", (cur_id,)).fetchone()
        if not r:
            break
        chain.append(r)
        cur_id = r[1]
    chain.reverse()
    key_for = {
        "Site / lab": "site", "Storage unit": "storage_unit", "Compartment": "compartment",
        "Shelf / rack": "shelf_rack", "Box": "box", "Position": "position"
    }
    out: dict[str, str] = {}
    for r in chain:
        key = key_for.get(r[2])
        if key:
            out[key] = r[3]
    if chain and chain[-1][4]:
        out["notes"] = chain[-1][4]
    return out


def create_physical_sample(
    con: sqlite3.Connection,
    sample_code: str,
    sample_type: str,
    *,
    construct_id: int | None = None,
    plate_id: int | None = None,
    expression_batch_id: int | None = None,
    pool_id: int | None = None,
    label: str | None = None,
    amount_value: float | None = None,
    amount_unit: str | None = None,
    notes: str | None = None,
    location: dict[str, Any] | None = None,
) -> int:
    cur = con.execute(
        """INSERT INTO physical_samples
           (sample_code,sample_type,construct_id,plate_id,expression_batch_id,pool_id,label,amount_value,amount_unit,notes,created_at,uid)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
        (sample_code, sample_type, construct_id, plate_id, expression_batch_id, pool_id, label, amount_value, amount_unit, notes, utcnow(),
         _sample_uid(sample_code)),
    )
    sid = int(cur.lastrowid)
    loc_id = ensure_location_path(con, location)
    if loc_id:
        con.execute(
            "INSERT INTO sample_location_history(physical_sample_id,storage_location_id,moved_in_at,notes) VALUES(?,?,?,?)",
            (sid, loc_id, utcnow(), "Initial location"),
        )
    return sid


def current_sample_location(con: sqlite3.Connection, physical_sample_id: int) -> dict[str, str]:
    r = con.execute(
        """SELECT storage_location_id FROM sample_location_history
           WHERE physical_sample_id=? AND moved_out_at IS NULL ORDER BY id DESC LIMIT 1""",
        (physical_sample_id,),
    ).fetchone()
    return location_path(con, int(r[0])) if r else {}


def move_sample(con: sqlite3.Connection, physical_sample_id: int, loc: dict[str, Any], note: str = "Moved") -> None:
    loc_id = ensure_location_path(con, loc)
    if not loc_id:
        return
    now = utcnow()
    con.execute(
        "UPDATE sample_location_history SET moved_out_at=? WHERE physical_sample_id=? AND moved_out_at IS NULL",
        (now, physical_sample_id),
    )
    con.execute(
        "INSERT INTO sample_location_history(physical_sample_id,storage_location_id,moved_in_at,notes) VALUES(?,?,?,?)",
        (physical_sample_id, loc_id, now, note),
    )


def find_equipment_model_id(con: sqlite3.Connection, label: str | None, category: str | None = None) -> int | None:
    if not label:
        return None
    label = str(label).strip()
    sql = """SELECT em.id,m.name,em.model_name,c.name AS category FROM equipment_models em
             JOIN manufacturers m ON m.id=em.manufacturer_id
             JOIN equipment_categories c ON c.id=em.category_id"""
    params: list[Any] = []
    clauses: list[str] = []
    if category:
        clauses.append("c.name=?")
        params.append(category)
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    for r in con.execute(sql, tuple(params)).fetchall():
        full = f"{r['name']} {r['model_name']}"
        if label.casefold() in {str(r['model_name']).casefold(), full.casefold(), f"{r['name']} — {r['model_name']}".casefold()}:
            return int(r[0])
    # tolerant AKTA spelling
    norm = label.replace("AKTA", "ÄKTA").replace("Cytiva ", "").casefold()
    for r in con.execute(sql, tuple(params)).fetchall():
        if str(r['model_name']).casefold() == norm:
            return int(r[0])
    return None



def find_equipment_instance(con: sqlite3.Connection, label: str | None, category: str | None = None) -> tuple[int | None, int | None]:
    """Resolve a physical equipment instance label to (instance_id, model_id).

    Instance labels may be a display name, asset tag, or a rendered
    "display name — manufacturer model" string. If no instance matches, callers
    can fall back to model-only resolution.
    """
    if not label:
        return None, None
    sql = """SELECT ei.id AS instance_id,ei.equipment_model_id,ei.display_name,ei.asset_tag,
                    m.name AS manufacturer,em.model_name,c.name AS category
             FROM equipment_instances ei
             JOIN equipment_models em ON em.id=ei.equipment_model_id
             JOIN manufacturers m ON m.id=em.manufacturer_id
             JOIN equipment_categories c ON c.id=em.category_id"""
    params: list[Any] = []
    if category:
        sql += " WHERE c.name=?"
        params.append(category)
    needle = str(label).strip().casefold()
    for r in con.execute(sql, tuple(params)).fetchall():
        candidates = {
            str(r["display_name"] or "").strip(),
            str(r["asset_tag"] or "").strip(),
            f"{r['manufacturer']} {r['model_name']}",
            f"{r['display_name'] or r['asset_tag'] or 'Instrument'} — {r['manufacturer']} {r['model_name']}",
        }
        if needle in {x.casefold() for x in candidates if x}:
            return int(r["instance_id"]), int(r["equipment_model_id"])
    return None, None

def find_rotor_id(con: sqlite3.Connection, name: str | None) -> int | None:
    if not name:
        return None
    r = con.execute("SELECT id FROM rotor_models WHERE lower(name)=lower(?)", (name,)).fetchone()
    return int(r[0]) if r else None


def find_technique_id(con: sqlite3.Connection, name: str | None) -> int | None:
    if not name:
        return None
    r = con.execute("SELECT id FROM separation_techniques WHERE lower(name)=lower(?)", (name,)).fetchone()
    return int(r[0]) if r else None


def find_column_model_id(con: sqlite3.Connection, name: str | None) -> int | None:
    if not name:
        return None
    r = con.execute("SELECT id FROM column_models WHERE lower(name)=lower(?)", (name,)).fetchone()
    return int(r[0]) if r else None



def create_manufacturer(data: dict[str, Any]) -> dict[str, Any]:
    name = str(data.get("name") or "").strip()
    if not name:
        raise ValueError("Manufacturer name is required")
    with transaction() as con:
        cur = con.execute(
            "INSERT INTO manufacturers(name,legacy_name,website,notes) VALUES(?,?,?,?)",
            (name, data.get("legacy_name"), data.get("website"), data.get("notes")),
        )
        return {"id": int(cur.lastrowid), "name": name}


def create_equipment_model(data: dict[str, Any]) -> dict[str, Any]:
    manufacturer_id = int(data.get("manufacturer_id") or 0)
    category_id = int(data.get("category_id") or 0)
    model_name = str(data.get("model_name") or "").strip()
    if not manufacturer_id or not category_id or not model_name:
        raise ValueError("Manufacturer, equipment category and model name are required")
    with transaction() as con:
        if not con.execute("SELECT 1 FROM manufacturers WHERE id=?", (manufacturer_id,)).fetchone():
            raise ValueError("Manufacturer not found")
        if not con.execute("SELECT 1 FROM equipment_categories WHERE id=?", (category_id,)).fetchone():
            raise ValueError("Equipment category not found")
        specs = data.get("specifications") or {}
        cur = con.execute(
            """INSERT INTO equipment_models(manufacturer_id,category_id,model_name,legacy_brand,product_code,specifications_json,notes)
               VALUES(?,?,?,?,?,?,?)""",
            (manufacturer_id, category_id, model_name, data.get("legacy_brand"), data.get("product_code"), jdumps(specs), data.get("notes")),
        )
        return {"id": int(cur.lastrowid), "model_name": model_name}


def create_equipment_instance(data: dict[str, Any]) -> dict[str, Any]:
    model_id = int(data.get("equipment_model_id") or 0)
    if not model_id:
        raise ValueError("Equipment model is required")
    with transaction() as con:
        model = con.execute("SELECT 1 FROM equipment_models WHERE id=?", (model_id,)).fetchone()
        if not model:
            raise ValueError("Equipment model not found")
        loc_id = ensure_location_path(con, data.get("location") or {})
        cur = con.execute(
            """INSERT INTO equipment_instances(equipment_model_id,asset_tag,display_name,serial_number,storage_location_id,status,notes,last_service_date,next_service_due,uid)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (model_id, data.get("asset_tag") or None, data.get("display_name"), data.get("serial_number"), loc_id, data.get("status") or "Active", data.get("notes"),
             data.get("last_service_date") or None, data.get("next_service_due") or None, _uid_for(data)),
        )
        return {"id": int(cur.lastrowid)}


def create_rotor_model(data: dict[str, Any]) -> dict[str, Any]:
    manufacturer_id = int(data.get("manufacturer_id") or 0)
    name = str(data.get("name") or "").strip()
    if not manufacturer_id or not name:
        raise ValueError("Manufacturer and rotor name are required")
    with transaction() as con:
        cur = con.execute(
            """INSERT INTO rotor_models(manufacturer_id,name,rotor_type,max_rpm,max_rcf_xg,capacity,notes)
               VALUES(?,?,?,?,?,?,?)""",
            (manufacturer_id, name, data.get("rotor_type"), data.get("max_rpm"), data.get("max_rcf_xg"), data.get("capacity"), data.get("notes")),
        )
        rotor_id = int(cur.lastrowid)
        for equipment_model_id in data.get("compatible_equipment_model_ids") or []:
            con.execute(
                "INSERT OR IGNORE INTO equipment_rotor_compatibility(equipment_model_id,rotor_model_id) VALUES(?,?)",
                (int(equipment_model_id), rotor_id),
            )
        return {"id": rotor_id, "name": name}


def create_column_model(data: dict[str, Any]) -> dict[str, Any]:
    manufacturer_id = int(data.get("manufacturer_id") or 0)
    technique_id = int(data.get("technique_id") or 0) or None
    name = str(data.get("name") or "").strip()
    if not manufacturer_id or not name:
        raise ValueError("Manufacturer and column model name are required")
    with transaction() as con:
        cur = con.execute(
            """INSERT INTO column_models(
               manufacturer_id,technique_id,name,legacy_brand,product_family,product_code,column_volume_ml,
               recommended_flow_ml_min,max_flow_ml_min,pressure_reference_mpa,pressure_reference_type,
               particle_size_um,bed_dimensions,media_name,molecular_weight_range,ph_range,source_note,notes)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (manufacturer_id, technique_id, name, data.get("legacy_brand"), data.get("product_family"), data.get("product_code"),
             data.get("column_volume_ml"), data.get("recommended_flow_ml_min"), data.get("max_flow_ml_min"), data.get("pressure_reference_mpa"),
             data.get("pressure_reference_type"), data.get("particle_size_um"), data.get("bed_dimensions"), data.get("media_name"),
             data.get("molecular_weight_range"), data.get("ph_range"), data.get("source_note"), data.get("notes")),
        )
        return {"id": int(cur.lastrowid), "name": name}


def create_column_instance(data: dict[str, Any]) -> dict[str, Any]:
    model_id = int(data.get("column_model_id") or 0)
    if not model_id:
        raise ValueError("Column model is required")
    with transaction() as con:
        loc_id = ensure_location_path(con, data.get("location") or {})
        cur = con.execute(
            """INSERT INTO column_instances(column_model_id,asset_tag,serial_number,first_used_date,run_count,storage_location_id,status,notes,last_cleaned_date,uid)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (model_id, data.get("asset_tag") or None, data.get("serial_number"), data.get("first_used_date"), int(data.get("run_count") or 0), loc_id, data.get("status") or "Active", data.get("notes"),
             data.get("last_cleaned_date") or None, _uid_for(data)),
        )
        return {"id": int(cur.lastrowid)}


def move_physical_sample(record_id: int, location: dict[str, Any], note: str = "Moved") -> dict[str, Any]:
    with transaction() as con:
        if not con.execute("SELECT 1 FROM physical_samples WHERE id=?", (record_id,)).fetchone():
            raise ValueError("Physical sample not found")
        move_sample(con, record_id, location, note)
        return {"id": record_id, "location": current_sample_location(con, record_id)}

def create_construct(data: dict[str, Any]) -> dict[str, Any]:
    with transaction() as con:
        target = str(data.get("target_name") or "").strip()
        if not target:
            raise ValueError("Target / protein name is required")
        internal = str(data.get("internal_id") or "").strip() or next_construct_code(con)
        sequence = clean_sequence(data.get("sequence"))
        now = utcnow()
        cur = con.execute(
            """INSERT INTO constructs
               (internal_id,target_name,description,domain_boundaries,source_organism,plasmid_name,vector_backbone,
                cloning_sites,antibiotic_resistance,tag_fusion,n_terminal_sequence,c_terminal_sequence,sequence,sequence_length,
                molecular_weight_kda,extinction_coefficient,theoretical_pi,cleavage_protease,cleavage_site,processing_notes,
                client,project,notes,created_at,updated_at,uid)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                internal,target,data.get("description"),data.get("domain_boundaries"),data.get("source_organism"),data.get("plasmid_name"),data.get("vector_backbone"),
                data.get("cloning_sites"),data.get("antibiotic_resistance"),data.get("tag_fusion"),data.get("n_terminal_sequence"),data.get("c_terminal_sequence"),sequence,
                len(sequence) if sequence else data.get("sequence_length"),data.get("molecular_weight_kda"),data.get("extinction_coefficient"),data.get("theoretical_pi"),
                data.get("cleavage_protease"),data.get("cleavage_site"),data.get("processing_notes"),data.get("client"),data.get("project"),data.get("notes"),now,now,
                _uid_for(data),
            ),
        )
        cid = int(cur.lastrowid)
        for i, s in enumerate(data.get("physical_stocks") or [], start=1):
            sample_code = f"{internal}-STK{i:02d}"
            create_physical_sample(
                con, sample_code, str(s.get("stock_type") or "Construct stock"), construct_id=cid,
                label=s.get("label"), notes=s.get("amount"), location=s.get("location") or {},
            )
        return {"id": cid, "internal_id": internal}


def update_construct(record_id: int, data: dict[str, Any]) -> dict[str, Any]:
    with transaction() as con:
        old = con.execute("SELECT * FROM constructs WHERE id=?", (record_id,)).fetchone()
        if not old:
            raise ValueError("Construct not found")
        target = str(data.get("target_name", old["target_name"]) or "").strip()
        if not target:
            raise ValueError("Target / protein name is required")
        sequence = data.get("sequence", old["sequence"] or "")
        sequence = clean_sequence(sequence)
        fields = [
            "internal_id","target_name","description","domain_boundaries","source_organism","plasmid_name","vector_backbone","cloning_sites","antibiotic_resistance","tag_fusion",
            "n_terminal_sequence","c_terminal_sequence","molecular_weight_kda","extinction_coefficient","theoretical_pi","cleavage_protease","cleavage_site","processing_notes","client","project","notes"
        ]
        vals = []
        for f in fields:
            if f == "target_name": vals.append(target)
            else: vals.append(data.get(f, old[f]))
        vals.extend([sequence, len(sequence) if sequence else data.get("sequence_length", old["sequence_length"]), utcnow(), record_id])
        con.execute(
            f"UPDATE constructs SET {','.join(f+'=?' for f in fields)},sequence=?,sequence_length=?,updated_at=? WHERE id=?",
            tuple(vals),
        )
        # Update construct-owned stocks in place so their location history is kept.
        # Extra rows become new stocks; stocks removed from the form are deleted.
        if "physical_stocks" in data:
            internal = data.get("internal_id", old["internal_id"])
            existing = [r[0] for r in con.execute(
                "SELECT id FROM physical_samples WHERE construct_id=? AND plate_id IS NULL AND expression_batch_id IS NULL AND pool_id IS NULL ORDER BY id",
                (record_id,)).fetchall()]
            stocks = data.get("physical_stocks") or []
            for i, s in enumerate(stocks):
                if i < len(existing):
                    con.execute("UPDATE physical_samples SET sample_type=?,label=?,notes=? WHERE id=?",
                                (str(s.get("stock_type") or "Construct stock"), s.get("label"), s.get("amount"), existing[i]))
                    sync_location(con, existing[i], s.get("location") or {}, "Location edited")
                else:
                    code = f"{internal}-STK{i+1:02d}"
                    n = 1
                    while con.execute("SELECT 1 FROM physical_samples WHERE sample_code=?", (code,)).fetchone():
                        n += 1
                        code = f"{internal}-STK{i+1:02d}-{n}"
                    create_physical_sample(con, code, str(s.get("stock_type") or "Construct stock"), construct_id=record_id,
                                           label=s.get("label"), notes=s.get("amount"), location=s.get("location") or {})
            for sid in existing[len(stocks):]:
                con.execute("DELETE FROM physical_samples WHERE id=?", (sid,))
        return {"id": record_id}


def sync_location(con: sqlite3.Connection, sample_id: int, loc: dict[str, Any], note: str = "Moved") -> None:
    """Record a move only when the submitted location differs from the current one."""
    wanted = {k: str(v).strip() for k, v in (loc or {}).items() if k != "notes" and str(v or "").strip()}
    if not wanted:
        return
    current = {k: v for k, v in current_sample_location(con, sample_id).items() if k != "notes"}
    if wanted != current:
        move_sample(con, sample_id, loc, note)


def _replace_antibiotics(con: sqlite3.Connection, table: str, owner_col: str, owner_id: int, items: list[dict[str, Any]]) -> None:
    con.execute(f"DELETE FROM {table} WHERE {owner_col}=?", (owner_id,))
    for i, a in enumerate(items or [], start=1):
        if not str(a.get("name") or "").strip():
            continue
        con.execute(
            f"INSERT INTO {table}({owner_col},sequence_no,antibiotic_id,antibiotic_name,concentration,unit) VALUES(?,?,?,?,?,?)",
            (owner_id, i, ensure_antibiotic(con, a.get("name")), a.get("name"), a.get("concentration"), a.get("unit")),
        )


def update_plate(record_id: int, data: dict[str, Any]) -> dict[str, Any]:
    with transaction() as con:
        old = con.execute("SELECT * FROM plates WHERE id=?", (record_id,)).fetchone()
        if not old:
            raise ValueError("Plate not found")
        host, medium = data.get("host", old["host"]), data.get("medium", old["medium"])
        con.execute(
            """UPDATE plates SET plate_type=?,host_strain_id=?,host=?,medium_id=?,medium=?,prepared_date=?,colony_source=?,notes=?,updated_at=? WHERE id=?""",
            (data.get("plate_type", old["plate_type"]), ensure_host_strain(con, host), host, ensure_medium(con, medium), medium,
             data.get("prepared_date", old["prepared_date"]), data.get("colony_source", old["colony_source"]), data.get("notes", old["notes"]), utcnow(), record_id),
        )
        if "antibiotics" in data:
            _replace_antibiotics(con, "plate_antibiotics", "plate_id", record_id, data.get("antibiotics") or [])
        sample = con.execute("SELECT id FROM physical_samples WHERE plate_id=? ORDER BY id LIMIT 1", (record_id,)).fetchone()
        if sample and data.get("location"):
            sync_location(con, int(sample[0]), data["location"], "Location edited")
        return {"id": record_id}


def update_expression(record_id: int, data: dict[str, Any]) -> dict[str, Any]:
    """Edit an expression batch. Pellet tubes keep their physical-sample records and history."""
    validate_numbers(data, ["culture_volume_l"])
    with transaction() as con:
        old = con.execute("SELECT * FROM expression_batches WHERE id=?", (record_id,)).fetchone()
        if not old:
            raise ValueError("Expression batch not found")
        source_plate = data.get("source_plate_id", old["source_plate_id"])
        if source_plate:
            row = con.execute("SELECT construct_id FROM plates WHERE id=?", (int(source_plate),)).fetchone()
            source_plate = int(source_plate) if row and int(row[0]) == int(old["construct_id"]) else None
        host, medium = data.get("host", old["host"]), data.get("medium", old["medium"])
        con.execute(
            """UPDATE expression_batches SET source_type=?,source_plate_id=?,host_strain_id=?,host=?,medium_id=?,medium=?,culture_volume_l=?,
               induction=?,temperature_c=?,harvest_date=?,notes=?,updated_at=? WHERE id=?""",
            (data.get("source_type", old["source_type"]), source_plate, ensure_host_strain(con, host), host, ensure_medium(con, medium), medium,
             data.get("culture_volume_l", old["culture_volume_l"]), data.get("induction", old["induction"]), data.get("temperature_c", old["temperature_c"]),
             data.get("harvest_date", old["harvest_date"]), data.get("notes", old["notes"]), utcnow(), record_id),
        )
        if "starter_cultures" in data:
            con.execute("DELETE FROM starter_cultures WHERE expression_batch_id=?", (record_id,))
            for i, s in enumerate(data.get("starter_cultures") or [], start=1):
                con.execute(
                    """INSERT INTO starter_cultures
                       (expression_batch_id,sequence_no,source_type,source_plate_id,host_strain_id,host,medium_id,medium,volume_ml,inoculum_used_ml,temperature_c,growth_time_h,notes)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (record_id, i, s.get("source"), source_plate if s.get("source") == "Plate / colony" else None, ensure_host_strain(con, s.get("host")), s.get("host"),
                     ensure_medium(con, s.get("medium")), s.get("medium"), s.get("volume_ml"), s.get("inoculum_used_ml"), s.get("temperature_c"), s.get("growth_time_h"), s.get("notes")),
                )
        if "antibiotics" in data:
            _replace_antibiotics(con, "expression_antibiotics", "expression_batch_id", record_id, data.get("antibiotics") or [])
        if "pellet_tube_count" in data or "pellet_masses_g" in data:
            masses = data.get("pellet_masses_g") or []
            locs = data.get("pellet_locations") or []
            count = int(data.get("pellet_tube_count") or max(len(masses), len(locs), 0))
            existing = con.execute("SELECT * FROM expression_pellets WHERE expression_batch_id=? ORDER BY tube_no", (record_id,)).fetchall()
            code = old["expression_id"]
            for i in range(1, count + 1):
                mass = masses[i-1] if i-1 < len(masses) else None
                loc = locs[i-1] if i-1 < len(locs) else {}
                if i <= len(existing):
                    pel = existing[i-1]
                    con.execute("UPDATE expression_pellets SET mass_g=? WHERE id=?", (mass, pel["id"]))
                    con.execute("UPDATE physical_samples SET amount_value=?,amount_unit='g' WHERE id=?", (mass, pel["physical_sample_id"]))
                    sync_location(con, int(pel["physical_sample_id"]), loc, "Location edited")
                else:
                    sid = create_physical_sample(con, f"{code}-PEL{i:02d}", "Expression pellet", construct_id=int(old["construct_id"]), expression_batch_id=record_id,
                                                 label=f"Pellet tube {i}", amount_value=mass, amount_unit="g", location=loc)
                    con.execute("INSERT INTO expression_pellets(expression_batch_id,tube_no,mass_g,physical_sample_id) VALUES(?,?,?,?)", (record_id, i, mass, sid))
            for pel in existing[count:]:
                con.execute("DELETE FROM physical_samples WHERE id=?", (pel["physical_sample_id"],))
                con.execute("DELETE FROM expression_pellets WHERE id=?", (pel["id"],))
        return {"id": record_id, "expression_id": old["expression_id"]}


def update_purification(record_id: int, data: dict[str, Any]) -> dict[str, Any]:
    with transaction() as con:
        old = con.execute("SELECT * FROM purifications WHERE id=?", (record_id,)).fetchone()
        if not old:
            raise ValueError("Purification not found")
        con.execute(
            "UPDATE purifications SET purification_date=?,starting_material=?,workflow_summary=?,notes=?,updated_at=? WHERE id=?",
            (data.get("purification_date", old["purification_date"]), data.get("starting_material", old["starting_material"]),
             data.get("workflow_summary", old["workflow_summary"]), data.get("notes", old["notes"]), utcnow(), record_id),
        )
        loc = data.get("location") or {}
        if any(str(v or "").strip() for v in loc.values()):
            work = con.execute("SELECT id FROM physical_samples WHERE sample_code=?", (f"{old['purification_id']}-WORK",)).fetchone()
            if work:
                sync_location(con, int(work[0]), loc, "Location edited")
            else:
                expr = con.execute("SELECT construct_id FROM expression_batches WHERE id=?", (old["expression_batch_id"],)).fetchone()
                create_physical_sample(con, f"{old['purification_id']}-WORK", "Purification working material", construct_id=int(expr[0]),
                                       expression_batch_id=int(old["expression_batch_id"]), label=old["purification_id"], location=loc)
        return {"id": record_id, "purification_id": old["purification_id"]}


def update_pool(record_id: int, data: dict[str, Any]) -> dict[str, Any]:
    validate_numbers(data, ["volume_ml", "concentration_mg_ml"])
    with transaction() as con:
        old = con.execute("SELECT * FROM pools WHERE id=?", (record_id,)).fetchone()
        if not old:
            raise ValueError("Pool not found")
        con.execute(
            "UPDATE pools SET label=?,volume_ml=?,concentration_mg_ml=?,buffer=?,status=?,destination=?,notes=?,updated_at=? WHERE id=?",
            (data.get("label", old["label"]), data.get("volume_ml", old["volume_ml"]), data.get("concentration_mg_ml", old["concentration_mg_ml"]),
             data.get("buffer", old["buffer"]), data.get("status", old["status"]), data.get("destination", old["destination"]),
             data.get("notes", old["notes"]), utcnow(), record_id),
        )
        aliquots = con.execute("SELECT * FROM pool_aliquots WHERE pool_id=? ORDER BY aliquot_no", (record_id,)).fetchall()
        if len(aliquots) == 1 and not data.get("aliquots"):
            # Single-tube pool: keep its tube in step with the pool.
            con.execute("UPDATE pool_aliquots SET volume_ml=?,concentration_mg_ml=? WHERE id=?",
                        (data.get("volume_ml", old["volume_ml"]), data.get("concentration_mg_ml", old["concentration_mg_ml"]), aliquots[0]["id"]))
            con.execute("UPDATE physical_samples SET amount_value=?,label=? WHERE id=?",
                        (data.get("volume_ml", old["volume_ml"]), data.get("label", old["label"]) or old["pool_id"], aliquots[0]["physical_sample_id"]))
            if data.get("location"):
                sync_location(con, int(aliquots[0]["physical_sample_id"]), data["location"], "Location edited")
        return {"id": record_id, "pool_id": old["pool_id"]}


def ensure_host_strain(con: sqlite3.Connection, name: str | None) -> int | None:
    value = str(name or "").strip()
    if not value:
        return None
    con.execute("INSERT OR IGNORE INTO host_strains(name) VALUES(?)", (value,))
    row = con.execute("SELECT id FROM host_strains WHERE name=?", (value,)).fetchone()
    return int(row[0]) if row else None


def ensure_medium(con: sqlite3.Connection, name: str | None) -> int | None:
    value = str(name or "").strip()
    if not value:
        return None
    con.execute("INSERT OR IGNORE INTO media(name) VALUES(?)", (value,))
    row = con.execute("SELECT id FROM media WHERE name=?", (value,)).fetchone()
    return int(row[0]) if row else None


def ensure_antibiotic(con: sqlite3.Connection, name: str | None) -> int | None:
    value = str(name or "").strip()
    if not value:
        return None
    con.execute("INSERT OR IGNORE INTO antibiotics(name) VALUES(?)", (value,))
    row = con.execute("SELECT id FROM antibiotics WHERE name=?", (value,)).fetchone()
    return int(row[0]) if row else None


def create_plate(data: dict[str, Any]) -> dict[str, Any]:
    with transaction() as con:
        cid = int(data.get("construct_id") or 0)
        if not con.execute("SELECT 1 FROM constructs WHERE id=?", (cid,)).fetchone():
            raise ValueError("Construct not found")
        pid_code = next_plate_code(con, cid)
        now = utcnow()
        cur = con.execute(
            """INSERT INTO plates(plate_id,construct_id,plate_type,host_strain_id,host,medium_id,medium,prepared_date,colony_source,notes,created_at,updated_at,uid)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (pid_code,cid,data.get("plate_type"),ensure_host_strain(con,data.get("host")),data.get("host"),ensure_medium(con,data.get("medium")),data.get("medium"),data.get("prepared_date"),data.get("colony_source"),data.get("notes"),now,now,_uid_for(data)),
        )
        pid = int(cur.lastrowid)
        for i, a in enumerate(data.get("antibiotics") or [], start=1):
            if not str(a.get("name") or "").strip():
                continue
            con.execute(
                "INSERT INTO plate_antibiotics(plate_id,sequence_no,antibiotic_id,antibiotic_name,concentration,unit) VALUES(?,?,?,?,?,?)",
                (pid,i,ensure_antibiotic(con,a.get("name")),a.get("name"),a.get("concentration"),a.get("unit")),
            )
        create_physical_sample(con, pid_code, "Plate", construct_id=cid, plate_id=pid, label=pid_code, location=data.get("location") or {})
        return {"id": pid, "plate_id": pid_code}


def create_expression(data: dict[str, Any]) -> dict[str, Any]:
    validate_numbers(data, ["culture_volume_l"])
    with transaction() as con:
        cid = int(data.get("construct_id") or 0)
        if not con.execute("SELECT 1 FROM constructs WHERE id=?", (cid,)).fetchone():
            raise ValueError("Construct not found")
        code = next_expression_code(con, cid)
        now = utcnow()
        source_plate = data.get("source_plate_id")
        if source_plate:
            source_plate = int(source_plate)
            if not con.execute("SELECT 1 FROM plates WHERE id=?", (source_plate,)).fetchone():
                source_plate = None
        cur = con.execute(
            """INSERT INTO expression_batches
               (expression_id,construct_id,source_type,source_plate_id,host_strain_id,host,medium_id,medium,culture_volume_l,induction,temperature_c,harvest_date,notes,created_at,updated_at,uid)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (code,cid,data.get("source_type"),source_plate,ensure_host_strain(con,data.get("host")),data.get("host"),ensure_medium(con,data.get("medium")),data.get("medium"),data.get("culture_volume_l"),data.get("induction"),data.get("temperature_c"),data.get("harvest_date"),data.get("notes"),now,now,_uid_for(data)),
        )
        eid = int(cur.lastrowid)
        for i, s in enumerate(data.get("starter_cultures") or [], start=1):
            con.execute(
                """INSERT INTO starter_cultures
                   (expression_batch_id,sequence_no,source_type,source_plate_id,host_strain_id,host,medium_id,medium,volume_ml,inoculum_used_ml,temperature_c,growth_time_h,notes)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (eid,i,s.get("source"),source_plate if s.get("source")=="Plate / colony" else None,ensure_host_strain(con,s.get("host")),s.get("host"),ensure_medium(con,s.get("medium")),s.get("medium"),s.get("volume_ml"),s.get("inoculum_used_ml"),s.get("temperature_c"),s.get("growth_time_h"),s.get("notes")),
            )
        for i, a in enumerate(data.get("antibiotics") or [], start=1):
            if not str(a.get("name") or "").strip():
                continue
            con.execute(
                "INSERT INTO expression_antibiotics(expression_batch_id,sequence_no,antibiotic_id,antibiotic_name,concentration,unit) VALUES(?,?,?,?,?,?)",
                (eid,i,ensure_antibiotic(con,a.get("name")),a.get("name"),a.get("concentration"),a.get("unit")),
            )
        masses = data.get("pellet_masses_g") or []
        locs = data.get("pellet_locations") or []
        tube_count = int(data.get("pellet_tube_count") or max(len(masses), len(locs), 0))
        for i in range(1, tube_count + 1):
            mass = masses[i-1] if i-1 < len(masses) else None
            loc = locs[i-1] if i-1 < len(locs) else {}
            sid = create_physical_sample(
                con, f"{code}-PEL{i:02d}", "Expression pellet", construct_id=cid, expression_batch_id=eid,
                label=f"Pellet tube {i}", amount_value=mass, amount_unit="g", location=loc,
            )
            con.execute("INSERT INTO expression_pellets(expression_batch_id,tube_no,mass_g,physical_sample_id) VALUES(?,?,?,?)", (eid,i,mass,sid))
        return {"id": eid, "expression_id": code}


def create_purification(data: dict[str, Any]) -> dict[str, Any]:
    with transaction() as con:
        eid = int(data.get("expression_batch_id") or 0)
        if not con.execute("SELECT 1 FROM expression_batches WHERE id=?", (eid,)).fetchone():
            raise ValueError("Expression batch not found")
        source_pool = int(data["source_pool_id"]) if data.get("source_pool_id") else None
        if source_pool:
            lineage = con.execute(
                """SELECT pur.expression_batch_id FROM pools po JOIN purifications pur ON pur.id=po.purification_id WHERE po.id=?""",
                (source_pool,),
            ).fetchone()
            if not lineage:
                raise ValueError("Source pool not found")
            if int(lineage[0]) != eid:
                raise ValueError("Source pool must belong to the same expression lineage")
        code = next_purification_code(con, eid)
        now = utcnow()
        cur = con.execute(
            """INSERT INTO purifications(purification_id,expression_batch_id,source_pool_id,purification_date,starting_material,workflow_summary,notes,created_at,updated_at,uid)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (code,eid,source_pool,data.get("purification_date"),data.get("starting_material"),data.get("workflow_summary"),data.get("notes"),now,now,_uid_for(data)),
        )
        pur_id = int(cur.lastrowid)
        # A purification itself is not necessarily a physical sample, but the
        # working-material location can be preserved as a lightweight sample.
        loc = data.get("location") or {}
        if any(str(v or "").strip() for v in loc.values()):
            expr = con.execute("SELECT construct_id FROM expression_batches WHERE id=?", (eid,)).fetchone()
            create_physical_sample(con, f"{code}-WORK", "Purification working material", construct_id=int(expr[0]), expression_batch_id=eid, label=code, location=loc)
        return {"id": pur_id, "purification_id": code}


def _insert_operation_specific(con: sqlite3.Connection, operation_id: int, data: dict[str, Any]) -> None:
    typ = data.get("operation_type")
    if typ == "Cell lysis":
        category = "Sonicator" if data.get("lysis_method")=="Sonication" else "Homogeniser" if data.get("lysis_method")=="High-pressure homogenisation" else None
        inst, eq_from_inst = find_equipment_instance(con, data.get("instrument"), category)
        eq = eq_from_inst or find_equipment_model_id(con, data.get("instrument"), category)
        con.execute(
            """INSERT OR REPLACE INTO lysis_operations
               (operation_id,lysis_method,equipment_model_id,equipment_instance_id,buffer_name,starting_volume_ml,pressure_bar,pressure_psi,cycles,duration_min,temperature_c,sonication_amplitude_percent,pulse_on_s,pulse_off_s,additives,output)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (operation_id,data.get("lysis_method"),eq,inst,data.get("buffer_a"),data.get("starting_volume_ml"),data.get("pressure_bar"),data.get("pressure_psi"),data.get("cycles"),data.get("duration_min"),data.get("temperature_c"),data.get("sonication_amplitude_percent"),data.get("pulse_on_s"),data.get("pulse_off_s"),data.get("additives"),data.get("output")),
        )
    elif typ == "Centrifugation":
        inst, eq_from_inst = find_equipment_instance(con, data.get("centrifuge_name"), "Centrifuge")
        eq = eq_from_inst or find_equipment_model_id(con, data.get("centrifuge_name"), "Centrifuge")
        rotor = find_rotor_id(con, data.get("rotor"))
        con.execute(
            """INSERT OR REPLACE INTO centrifugation_operations
               (operation_id,purpose,equipment_model_id,equipment_instance_id,rotor_model_id,rcf_xg,rpm,temperature_c,duration_min,starting_volume_ml,final_volume_ml,concentrator_device,mwco_kda,collection)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (operation_id,data.get("centrifugation_purpose"),eq,inst,rotor,data.get("rcf_xg"),data.get("rpm"),data.get("temperature_c"),data.get("duration_min"),data.get("starting_volume_ml"),data.get("final_volume_ml"),data.get("concentrator_device"),data.get("mwco_kda"),data.get("collection")),
        )
    elif typ == "QC / analytics":
        category = "Spectrophotometer" if data.get("analytics_method") == "A280 / concentration" else None
        inst, eq_from_inst = find_equipment_instance(con, data.get("instrument"), category)
        eq = eq_from_inst or find_equipment_model_id(con, data.get("instrument"), category)
        con.execute(
            """INSERT OR REPLACE INTO qc_operations
               (operation_id,analytics_method,equipment_model_id,equipment_instance_id,sample_fraction,wavelength_nm,a280_absorbance,dilution_factor,pathlength_mm,extinction_coefficient,molecular_weight_kda,concentration_mg_ml,result)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (operation_id,data.get("analytics_method"),eq,inst,data.get("sample_fraction"),data.get("wavelength_nm"),data.get("a280_absorbance"),data.get("dilution_factor"),data.get("pathlength_mm"),data.get("extinction_coefficient"),data.get("molecular_weight_kda"),data.get("concentration_mg_ml"),data.get("result")),
        )
    elif typ == "Filtration":
        con.execute(
            "INSERT OR REPLACE INTO filtration_operations(operation_id,filtration_mode,filter_type,pore_size_um,starting_volume_ml,output) VALUES(?,?,?,?,?,?)",
            (operation_id,data.get("filtration_mode"),data.get("filter_type"),data.get("pore_size_um"),data.get("starting_volume_ml"),data.get("output")),
        )
    elif typ == "Buffer exchange / dialysis":
        con.execute(
            """INSERT OR REPLACE INTO buffer_exchange_operations(operation_id,exchange_method,source_buffer,destination_buffer,device,mwco_kda,starting_volume_ml,exchange_cycles,output)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            (operation_id,data.get("exchange_method"),data.get("source_buffer"),data.get("destination_buffer"),data.get("device"),data.get("mwco_kda"),data.get("starting_volume_ml"),data.get("exchange_cycles"),data.get("output")),
        )
    elif typ == "FPLC chromatography":
        inst, eq_from_inst = find_equipment_instance(con, data.get("fplc_system"), "FPLC system")
        eq = eq_from_inst or find_equipment_model_id(con, data.get("fplc_system"), "FPLC system")
        tid = find_technique_id(con, data.get("fplc_technique"))
        col_id = find_column_model_id(con, data.get("column_name"))
        col_inst_id = int(data.get("column_instance_id")) if data.get("column_instance_id") else None
        if col_inst_id:
            r = con.execute("SELECT column_model_id FROM column_instances WHERE id=?", (col_inst_id,)).fetchone()
            if not r:
                col_inst_id = None
            elif not col_id:
                col_id = int(r[0])
        con.execute(
            """INSERT OR REPLACE INTO fplc_operations
               (operation_id,equipment_model_id,equipment_instance_id,system_name_snapshot,technique_id,column_model_id,column_instance_id,column_name_snapshot,column_manufacturer_snapshot,column_legacy_brand_snapshot,column_product_code_snapshot,
                column_volume_ml,flow_rate_ml_min,max_flow_rate_ml_min,pressure_limit_mpa,buffer_a,buffer_b,method_base_unit,uv1_nm,fraction_type,fractions,output,execution_notes)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (operation_id,eq,inst,data.get("fplc_system"),tid,col_id,col_inst_id,data.get("column_name"),data.get("column_manufacturer"),data.get("column_legacy_brand"),data.get("column_product_code"),data.get("column_volume_ml"),data.get("flow_rate_ml_min"),data.get("max_flow_rate_ml_min"),data.get("pressure_limit_mpa"),data.get("buffer_a"),data.get("buffer_b"),data.get("method_base_unit"),data.get("uv1_nm"),data.get("fraction_type"),data.get("fractions"),data.get("output"),data.get("execution_notes")),
        )
        method = data.get("fplc_method") or {}
        cur = con.execute(
            """INSERT INTO fplc_methods(operation_id,method_name,source_type,detail_level,imported_file_id,notes)
               VALUES(?,?,?,?,?,?)""",
            (operation_id,method.get("method_name") or data.get("method_name"),method.get("entry_mode") or "manual",method.get("detail_level") or "basic",method.get("imported_file_id"),method.get("notes")),
        )
        mid = int(cur.lastrowid)
        for i, p in enumerate(method.get("phases") or [], start=1):
            known = {"type","name","source","inherit_flow","flow_rate_ml_min","volume","unit","buffer_a","buffer_b","percent_b","elution_mode","fraction_mode","fraction_volume","notes","notes_general","gradient_segments"}
            extras = {k:v for k,v in p.items() if k not in known}
            curp = con.execute(
                """INSERT INTO fplc_phases
                   (method_id,sequence_no,phase_type,name,source_type,inherit_flow,flow_rate_ml_min,volume_value,volume_unit,buffer_a,buffer_b,percent_b,elution_mode,fraction_mode,fraction_volume_ml,notes,parameters_json)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (mid,i,p.get("type") or "Other",p.get("name"),p.get("source") or "manual",1 if p.get("inherit_flow") in (True,"true","yes","Yes",1,"1") else 0 if p.get("inherit_flow") not in (None,"") else None,p.get("flow_rate_ml_min"),p.get("volume"),p.get("unit"),p.get("buffer_a"),p.get("buffer_b"),p.get("percent_b"),p.get("elution_mode"),p.get("fraction_mode"),p.get("fraction_volume"),p.get("notes") or p.get("notes_general"),jdumps(extras)),
            )
            phase_id = int(curp.lastrowid)
            for j, g in enumerate(p.get("gradient_segments") or [], start=1):
                con.execute(
                    """INSERT INTO fplc_gradient_segments(phase_id,sequence_no,segment_type,start_percent_b,target_percent_b,length_value,length_unit,notes)
                       VALUES(?,?,?,?,?,?,?,?)""",
                    (phase_id,j,g.get("segment_type") or g.get("type"),g.get("start_percent_b"),g.get("target_percent_b"),g.get("length_value"),g.get("length_unit"),g.get("notes")),
                )
        for i, s in enumerate(data.get("fplc_run_segments") or [], start=1):
            known = {"imported_file_id","filename","segment_role","execution_status","result_name","result_state","system_name","instrument_configuration","column_name","technique","start_time","end_time","pause_count","notes","events"}
            meta = {k:v for k,v in s.items() if k not in known}
            curseg = con.execute(
                """INSERT INTO fplc_run_segments
                   (operation_id,sequence_no,imported_file_id,filename,segment_role,execution_status,result_name,result_state,system_name,instrument_configuration,column_name,technique,started_at,ended_at,pause_count,notes,metadata_json)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (operation_id,i,s.get("imported_file_id"),s.get("filename"),s.get("segment_role"),s.get("execution_status"),s.get("result_name"),s.get("result_state"),s.get("system_name"),s.get("instrument_configuration"),s.get("column_name"),s.get("technique"),s.get("start_time"),s.get("end_time"),s.get("pause_count"),s.get("notes"),jdumps(meta)),
            )
            seg_id = int(curseg.lastrowid)
            for j, ev in enumerate(s.get("events") or [], start=1):
                con.execute(
                    "INSERT INTO fplc_events(run_segment_id,sequence_no,event_time,event_type,description,volume_ml,metadata_json) VALUES(?,?,?,?,?,?,?)",
                    (seg_id,j,ev.get("event_time"),ev.get("event_type"),ev.get("description"),ev.get("volume_ml"),jdumps({k:v for k,v in ev.items() if k not in {"event_time","event_type","description","volume_ml"}})),
                )


# Keys describing the stored row (or a previous export) rather than the form itself.
_OPERATION_ROW_KEYS = {"uid", "_uid", "id", "created_at", "updated_at", "created_by", "last_edited_by", "last_edited_at", "purification_code"}


def _operation_form(data: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in data.items() if k not in _OPERATION_ROW_KEYS}


def create_operation(data: dict[str, Any]) -> dict[str, Any]:
    with transaction() as con:
        pur_id = int(data.get("purification_id") or 0)
        if not con.execute("SELECT 1 FROM purifications WHERE id=?", (pur_id,)).fetchone():
            raise ValueError("Purification not found")
        no = int(con.execute("SELECT COALESCE(MAX(operation_no),0)+1 FROM operations WHERE purification_id=?", (pur_id,)).fetchone()[0])
        now = utcnow()
        cur = con.execute(
            "INSERT INTO operations(purification_id,operation_no,operation_type,custom_operation_name,notes,details_json,created_at,updated_at,uid) VALUES(?,?,?,?,?,?,?,?,?)",
            (pur_id,no,data.get("operation_type"),data.get("custom_operation_name"),data.get("notes"),jdumps(_operation_form(data)),now,now,_uid_for(data)),
        )
        oid = int(cur.lastrowid)
        _insert_operation_specific(con, oid, data)
        return {"id": oid, "operation_no": no}


def update_operation(record_id: int, data: dict[str, Any]) -> dict[str, Any]:
    with transaction() as con:
        old = con.execute("SELECT * FROM operations WHERE id=?", (record_id,)).fetchone()
        if not old:
            raise ValueError("Operation not found")
        # Clear specialized tables and children, then rebuild from the form.
        for table in ["lysis_operations","centrifugation_operations","qc_operations","filtration_operations","buffer_exchange_operations","fplc_operations"]:
            con.execute(f"DELETE FROM {table} WHERE operation_id=?", (record_id,))
        con.execute("DELETE FROM fplc_methods WHERE operation_id=?", (record_id,))
        con.execute("DELETE FROM fplc_run_segments WHERE operation_id=?", (record_id,))
        con.execute(
            "UPDATE operations SET operation_type=?,custom_operation_name=?,notes=?,details_json=?,updated_at=? WHERE id=?",
            (data.get("operation_type", old["operation_type"]),data.get("custom_operation_name"),data.get("notes"),jdumps(_operation_form(data)),utcnow(),record_id),
        )
        _insert_operation_specific(con, record_id, data)
        return {"id": record_id}


def create_pool(data: dict[str, Any]) -> dict[str, Any]:
    validate_numbers(data, ["volume_ml", "concentration_mg_ml"])
    for aliquot in data.get("aliquots") or []:
        validate_numbers(aliquot, ["volume_ml", "concentration_mg_ml"])
    with transaction() as con:
        pur_id = int(data.get("purification_id") or 0)
        p = con.execute("SELECT * FROM purifications WHERE id=?", (pur_id,)).fetchone()
        if not p:
            raise ValueError("Purification not found")
        code = next_pool_code(con, pur_id)
        parent = int(data["parent_pool_id"]) if data.get("parent_pool_id") else None
        if parent:
            parent_row = con.execute("SELECT purification_id FROM pools WHERE id=?", (parent,)).fetchone()
            if not parent_row or int(parent_row[0]) != pur_id:
                raise ValueError("Parent pool must belong to this purification")
        now = utcnow()
        cur = con.execute(
            """INSERT INTO pools(pool_id,purification_id,parent_pool_id,label,volume_ml,concentration_mg_ml,buffer,status,destination,notes,created_at,updated_at,uid)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (code,pur_id,parent,data.get("label"),data.get("volume_ml"),data.get("concentration_mg_ml"),data.get("buffer"),data.get("status"),data.get("destination"),data.get("notes"),now,now,_uid_for(data)),
        )
        pool_id = int(cur.lastrowid)
        expr = con.execute("SELECT construct_id FROM expression_batches WHERE id=?", (p["expression_batch_id"],)).fetchone()
        aliquots = data.get("aliquots") or []
        if aliquots:
            for i, a in enumerate(aliquots, start=1):
                sid = create_physical_sample(
                    con, f"{code}-A{i:02d}", "Purification pool aliquot", construct_id=int(expr[0]), expression_batch_id=int(p["expression_batch_id"]), pool_id=pool_id,
                    label=a.get("label") or f"{code} aliquot {i}", amount_value=a.get("volume_ml"), amount_unit="mL", location=a.get("location") or {},
                )
                con.execute(
                    "INSERT INTO pool_aliquots(pool_id,aliquot_no,volume_ml,concentration_mg_ml,physical_sample_id) VALUES(?,?,?,?,?)",
                    (pool_id,i,a.get("volume_ml"),a.get("concentration_mg_ml") if a.get("concentration_mg_ml") is not None else data.get("concentration_mg_ml"),sid),
                )
        else:
            sid = create_physical_sample(
                con, code, "Purification pool", construct_id=int(expr[0]), expression_batch_id=int(p["expression_batch_id"]), pool_id=pool_id,
                label=data.get("label") or code, amount_value=data.get("volume_ml"), amount_unit="mL", location=data.get("location") or {},
            )
            con.execute("INSERT INTO pool_aliquots(pool_id,aliquot_no,volume_ml,concentration_mg_ml,physical_sample_id) VALUES(?,?,?,?,?)", (pool_id,1,data.get("volume_ml"),data.get("concentration_mg_ml"),sid))
        return {"id": pool_id, "pool_id": code}


def create_lookup(data: dict[str, Any]) -> dict[str, Any]:
    category = str(data.get("category") or "").strip()
    value = str(data.get("value") or "").strip()
    if not category or not value:
        raise ValueError("Category and value are required")
    with transaction() as con:
        cur = con.execute(
            "INSERT INTO lookup_values(category,value,notes,created_at) VALUES(?,?,?,?)",
            (category,value,data.get("notes"),utcnow()),
        )
        if category == "Hosts": ensure_host_strain(con, value)
        elif category == "Media": ensure_medium(con, value)
        elif category == "Antibiotics": ensure_antibiotic(con, value)
        return {"id": int(cur.lastrowid)}


IMPACT_TABLES = {"constructs": ("construct", "constructs"), "plates": ("plate", "plates"),
                 "expression_batches": ("expression batch", "expression batches"), "purifications": ("purification run", "purification runs"),
                 "operations": ("operation", "operations"), "pools": ("pool", "pools"),
                 "physical_samples": ("tube / physical sample", "tubes / physical samples"),
                 "reporting_metadata": ("set of EXPERT details", "sets of EXPERT details"),
                 "purification_plans": ("plan", "plans")}


def chemical_index(con=None) -> dict[str, dict[str, Any]]:
    """Chemicals by lower-case name and synonym, for matching buffer components."""
    own = con is None
    con = con or connect()
    try:
        out = {}
        for r in con.execute("SELECT * FROM chemicals").fetchall():
            d = dict(r)
            for alias in [d["name"]] + [x.strip() for x in str(d.get("synonyms") or "").split(";") if x.strip()]:
                out.setdefault(alias.casefold(), d)
        return out
    finally:
        if own:
            con.close()


def delete_impact(endpoint: str, record_id: int) -> dict[str, Any]:
    """What a delete would remove, found by doing it inside a transaction and rolling back."""
    table = DELETE_TABLES.get(endpoint)
    if not table:
        raise ValueError("Unknown delete endpoint")
    con = connect()
    try:
        con.execute("BEGIN IMMEDIATE")
        before = {t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in IMPACT_TABLES
                  if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone()}
        linked = "SELECT COUNT(*) FROM experiment_reports WHERE purification_id IS NOT NULL"
        reports_before = con.execute(linked).fetchone()[0]
        found = con.execute(f'DELETE FROM "{table}" WHERE id=?', (record_id,)).rowcount
        after = {t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in before}
        reports_kept = reports_before - con.execute(linked).fetchone()[0]
    finally:
        con.rollback()
        con.close()
    if not found:
        raise ValueError("Record not found")
    removed = {t: before[t] - after[t] for t in before if before[t] != after[t]}
    removed[table] = removed.get(table, 1) - 1  # the record itself is not "also deleted"
    return {"also_deleted": [{"table": t, "count": n, "label": IMPACT_TABLES[t][0 if n == 1 else 1]} for t, n in removed.items() if n > 0],
            "reports_kept": reports_kept}


DELETE_TABLES = {
    "constructs": "constructs", "plates": "plates", "expressions": "expression_batches", "purifications": "purifications",
    "operations": "operations", "pools": "pools", "libraries": "lookup_values",
}


def delete_record(endpoint: str, record_id: int) -> None:
    table_map = {
        "constructs": "constructs",
        "plates": "plates",
        "expressions": "expression_batches",
        "purifications": "purifications",
        "operations": "operations",
        "pools": "pools",
        "libraries": "lookup_values",
    }
    table = table_map.get(endpoint)
    if not table:
        raise ValueError("Unknown delete endpoint")
    with transaction() as con:
        con.execute(f"DELETE FROM {table} WHERE id=?", (record_id,))


def _physical_stocks(con: sqlite3.Connection, construct_id: int) -> list[dict[str, Any]]:
    out = []
    rs = con.execute(
        """SELECT ps.* FROM physical_samples ps
           WHERE ps.construct_id=? AND ps.plate_id IS NULL AND ps.expression_batch_id IS NULL AND ps.pool_id IS NULL
           ORDER BY ps.id""",
        (construct_id,),
    ).fetchall()
    for r in rs:
        out.append({
            "uid": r["uid"], "stock_type": r["sample_type"], "label": r["label"] or "", "amount": r["notes"] or "",
            "location": current_sample_location(con, int(r["id"])),
        })
    return out


def _plate_location(con: sqlite3.Connection, plate_id: int) -> dict[str, Any]:
    r = con.execute("SELECT id FROM physical_samples WHERE plate_id=? ORDER BY id LIMIT 1", (plate_id,)).fetchone()
    return current_sample_location(con, int(r[0])) if r else {}


def _pellets(con: sqlite3.Connection, expression_id: int) -> tuple[list[float | None], list[dict[str, Any]]]:
    masses: list[float | None] = []
    locs: list[dict[str, Any]] = []
    rs = con.execute("SELECT * FROM expression_pellets WHERE expression_batch_id=? ORDER BY tube_no", (expression_id,)).fetchall()
    for r in rs:
        masses.append(r["mass_g"])
        locs.append(current_sample_location(con, int(r["physical_sample_id"])))
    return masses, locs


def _pool_aliquots(con: sqlite3.Connection, pool_id: int) -> list[dict[str, Any]]:
    out=[]
    for r in con.execute(
        """SELECT pa.*,ps.sample_code,ps.label,ps.uid AS sample_uid FROM pool_aliquots pa
           JOIN physical_samples ps ON ps.id=pa.physical_sample_id
           WHERE pa.pool_id=? ORDER BY pa.aliquot_no""",
        (pool_id,),
    ).fetchall():
        out.append({
            "aliquot_no":r["aliquot_no"],"sample_code":r["sample_code"],"uid":r["sample_uid"],"label":r["label"] or "",
            "volume_ml":r["volume_ml"],"concentration_mg_ml":r["concentration_mg_ml"],
            "physical_sample_id":r["physical_sample_id"],"location":current_sample_location(con,int(r["physical_sample_id"])),
        })
    return out

def _pool_location(con: sqlite3.Connection, pool_id: int) -> dict[str, Any]:
    r = con.execute("SELECT id FROM physical_samples WHERE pool_id=? ORDER BY id LIMIT 1", (pool_id,)).fetchone()
    return current_sample_location(con, int(r[0])) if r else {}


def _operation_details(con: sqlite3.Connection, op: sqlite3.Row) -> dict[str, Any]:
    d = jloads(op["details_json"], {}) or {}
    d.update({"id": op["id"], "uid": op["uid"], "purification_id": op["purification_id"], "operation_no": op["operation_no"], "operation_type": op["operation_type"], "created_at": op["created_at"], "updated_at": op["updated_at"]})
    if op["operation_type"] == "FPLC chromatography":
        f = con.execute("SELECT * FROM fplc_operations WHERE operation_id=?", (op["id"],)).fetchone()
        if f:
            for k in f.keys():
                if k not in {"operation_id","equipment_model_id","equipment_instance_id","technique_id","column_model_id","column_instance_id"} and f[k] is not None:
                    key_map = {
                        "system_name_snapshot":"fplc_system","column_name_snapshot":"column_name","column_manufacturer_snapshot":"column_manufacturer",
                        "column_legacy_brand_snapshot":"column_legacy_brand","column_product_code_snapshot":"column_product_code"
                    }
                    d[key_map.get(k,k)] = f[k]
            if f["technique_id"]:
                tr = con.execute("SELECT name FROM separation_techniques WHERE id=?", (f["technique_id"],)).fetchone()
                if tr: d["fplc_technique"] = tr[0]
            if f["column_instance_id"]:
                ci = con.execute("""SELECT ci.asset_tag,ci.serial_number,cm.name AS model_name,m.name AS manufacturer
                                    FROM column_instances ci JOIN column_models cm ON cm.id=ci.column_model_id
                                    JOIN manufacturers m ON m.id=cm.manufacturer_id WHERE ci.id=?""", (f["column_instance_id"],)).fetchone()
                if ci:
                    d["column_instance_id"] = int(f["column_instance_id"])
                    d["column_instance_label"] = ci["asset_tag"] or ci["serial_number"] or f"{ci['manufacturer']} {ci['model_name']}"
        m = con.execute("SELECT * FROM fplc_methods WHERE operation_id=?", (op["id"],)).fetchone()
        if m:
            phases=[]
            for p in con.execute("SELECT * FROM fplc_phases WHERE method_id=? ORDER BY sequence_no", (m["id"],)).fetchall():
                phase = jloads(p["parameters_json"], {}) or {}
                phase.update({
                    "type":p["phase_type"],"name":p["name"],"source":p["source_type"],"inherit_flow":p["inherit_flow"],"flow_rate_ml_min":p["flow_rate_ml_min"],
                    "volume":p["volume_value"],"unit":p["volume_unit"],"buffer_a":p["buffer_a"],"buffer_b":p["buffer_b"],"percent_b":p["percent_b"],"elution_mode":p["elution_mode"],
                    "fraction_mode":p["fraction_mode"],"fraction_volume":p["fraction_volume_ml"],"notes":p["notes"]
                })
                phases.append({k:v for k,v in phase.items() if v is not None})
            d["fplc_method"]={"method_name":m["method_name"],"entry_mode":m["source_type"],"detail_level":m["detail_level"],"imported_file_id":m["imported_file_id"],"phases":phases}
        segs=[]
        for s in con.execute("SELECT * FROM fplc_run_segments WHERE operation_id=? ORDER BY sequence_no", (op["id"],)).fetchall():
            meta=jloads(s["metadata_json"],{}) or {}
            seg={
                "imported_file_id":s["imported_file_id"],"filename":s["filename"],"segment_role":s["segment_role"],"execution_status":s["execution_status"],"result_name":s["result_name"],"result_state":s["result_state"],
                "system_name":s["system_name"],"instrument_configuration":s["instrument_configuration"],"column_name":s["column_name"],"technique":s["technique"],"start_time":s["started_at"],"end_time":s["ended_at"],"pause_count":s["pause_count"],"notes":s["notes"]
            }
            seg.update(meta)
            events=[]
            for ev in con.execute("SELECT * FROM fplc_events WHERE run_segment_id=? ORDER BY sequence_no", (s["id"],)).fetchall():
                e={"event_time":ev["event_time"],"event_type":ev["event_type"],"description":ev["description"],"volume_ml":ev["volume_ml"]}
                e.update(jloads(ev["metadata_json"],{}) or {})
                events.append(e)
            if events: seg["events"]=events
            segs.append({k:v for k,v in seg.items() if v is not None})
        d["fplc_run_segments"]=segs
    return d


# ---------------------------------------------------------------- people
PERSON_FIELDS = ["display_name", "orcid", "google_scholar_id", "email", "affiliation", "ror_id", "role", "share_in_exports", "active", "notes"]


def _people(con) -> list[dict[str, Any]]:
    import identifiers
    out = []
    for r in con.execute("SELECT * FROM people ORDER BY active DESC, display_name COLLATE NOCASE").fetchall():
        d = dict(r)
        d["share_in_exports"], d["active"] = bool(d["share_in_exports"]), bool(d["active"])
        d["orcid_url"] = identifiers.url("orcid", d["orcid"]) if d["orcid"] else None
        d["google_scholar_url"] = identifiers.url("scholar", d["google_scholar_id"]) if d["google_scholar_id"] else None
        d["ror_url"] = identifiers.url("ror", d["ror_id"]) if d["ror_id"] else None
        out.append(d)
    return out


def _settings_rows(con) -> dict[str, str]:
    return {r[0]: r[1] for r in con.execute("SELECT key,value FROM app_settings").fetchall()}


def _truthy(value, default=True) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "y", "on")
    return bool(value)


def _person_values(data: dict[str, Any], old: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate a person. ORCID iD is the preferred identifier; a Google Scholar profile is accepted instead."""
    import identifiers
    old = old or {}
    get = lambda k: data.get(k, old.get(k))
    name = str(get("display_name") or "").strip()
    if not name:
        raise ValueError("Name is required")
    if len(name) > 200:
        raise ValueError("Name is too long")
    values: dict[str, Any] = {"display_name": name}
    for key, kind in (("orcid", "orcid"), ("google_scholar_id", "scholar"), ("ror_id", "ror")):
        raw = get(key)
        values[key] = identifiers.normalize(kind, raw) if str(raw or "").strip() else None
    if not values["orcid"] and not values["google_scholar_id"]:
        raise ValueError("Add an ORCID iD (preferred) or a Google Scholar profile link, so the person can be identified outside this lab")
    email = str(get("email") or "").strip()
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Email address is not valid")
    values["email"] = email or None
    for key in ("affiliation", "role", "notes"):
        text = str(get(key) or "").strip()
        if len(text) > 2000:
            raise ValueError(f"{key} is too long")
        values[key] = text or None
    values["share_in_exports"] = 1 if _truthy(get("share_in_exports")) else 0
    values["active"] = 1 if _truthy(get("active")) else 0
    return values


def _unique_person(con, values: dict[str, Any], person_id: int | None) -> None:
    for key, label in (("orcid", "ORCID iD"), ("google_scholar_id", "Google Scholar profile")):
        if values.get(key):
            row = con.execute(f"SELECT id, display_name FROM people WHERE {key}=? AND id IS NOT ?", (values[key], person_id)).fetchone()
            if row:
                raise ValueError(f"{label} {values[key]} already belongs to {row[1]}")


def create_person(data: dict[str, Any]) -> dict[str, Any]:
    values = _person_values(data)
    now = utcnow()
    with transaction() as con:
        _unique_person(con, values, None)
        values.update({"uid": _uid_for(data), "created_at": now, "updated_at": now,
                       "orcid_status": "format_checked" if values["orcid"] else None})
        cur = con.execute(f"INSERT INTO people({','.join(values)}) VALUES({','.join('?' * len(values))})", tuple(values.values()))
        return {"id": int(cur.lastrowid), "uid": values["uid"], "display_name": values["display_name"]}


def update_person(person_id: int, data: dict[str, Any]) -> dict[str, Any]:
    with transaction() as con:
        old = con.execute("SELECT * FROM people WHERE id=?", (person_id,)).fetchone()
        if not old:
            raise ValueError("Person not found")
        values = _person_values(data, dict(old))
        _unique_person(con, values, person_id)
        if values["orcid"] != old["orcid"]:
            values.update({"orcid_status": "format_checked" if values["orcid"] else None, "orcid_public_name": None, "orcid_checked_at": None})
        values["updated_at"] = utcnow()
        con.execute(f"UPDATE people SET {','.join(k + '=?' for k in values)} WHERE id=?", (*values.values(), person_id))
        return {"id": person_id, "uid": old["uid"], "display_name": values["display_name"]}


def record_orcid_check(person_id: int, public_name: str | None) -> None:
    with transaction() as con:
        con.execute("UPDATE people SET orcid_status='found_on_orcid', orcid_public_name=?, orcid_checked_at=? WHERE id=?",
                    (public_name, utcnow(), person_id))


def person_by_uid(uid: str) -> dict[str, Any] | None:
    with connect() as con:
        return next((p for p in _people(con) if p["uid"] == uid), None)


def _attribution(con) -> dict[tuple[str, int], dict[str, Any]]:
    """Who created each record and who last changed it (record or its EXPERT details), from the audit trail."""
    if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit_events'").fetchone():
        return {}
    cols = {r[1] for r in con.execute("PRAGMA table_info(audit_events)")}
    if "actor_person_id" not in cols:
        return {}
    meta = {"reporting_metadata:constructs": "constructs", "reporting_metadata:expressions": "expression_batches",
            "reporting_metadata:purifications": "purifications", "reporting_metadata:operations": "operations",
            "reporting_metadata:pools": "pools"}
    out: dict[tuple[str, int], dict[str, Any]] = {}
    sql = """WITH g AS (SELECT table_name t, record_id r, MAX(CASE WHEN action='insert' THEN id END) ins, MAX(id) last
                        FROM audit_events GROUP BY table_name, record_id)
             SELECT g.t, g.r, a.actor_person_id, a.event_at, b.actor_person_id, b.event_at, b.id
             FROM g LEFT JOIN audit_events a ON a.id=g.ins LEFT JOIN audit_events b ON b.id=g.last"""
    last_id: dict[tuple[str, int], int] = {}
    for t, r, created_by, created_at, last_by, last_at, eid in con.execute(sql).fetchall():
        table = meta.get(t, t)
        key = (table, r)
        rec = out.setdefault(key, {"created_by": None, "created_logged_at": None, "last_edited_by": None, "last_edited_at": None})
        if t == table and created_at:
            rec["created_by"], rec["created_logged_at"] = created_by, created_at
        if eid and eid > last_id.get(key, 0):
            last_id[key] = eid
            rec["last_edited_by"], rec["last_edited_at"] = last_by, last_at
    return out


def resolve_uid(value: str) -> dict[str, Any]:
    """Find the record behind a persistent ID, including IDs of deleted records."""
    uid = parse_uid(value)
    if not uid:
        raise ValueError("Not a persistent ID (expected a UUID such as 3f2a9c1e-…, optionally urn:uuid:…)")
    pages = {"constructs": "constructs", "expression_batches": "expressions", "purifications": "purifications",
             "operations": "purifications", "pools": "purifications", "plates": "plates", "physical_samples": "inventory",
             "equipment_instances": "labsetup", "column_instances": "labsetup", "people": "people"}
    with connect() as con:
        for table, code in UID_TABLES.items():
            row = con.execute(f'SELECT * FROM "{table}" WHERE uid=?', (uid,)).fetchone()
            if row:
                d = dict(row)
                label = d.get(code) if not code.startswith("'") else f"OP{d.get('operation_no')}"
                return {"found": True, "status": "live", "uid": uid, "table": table, "record_id": d["id"], "code": label,
                        "page": pages[table], "purification_id": d.get("purification_id") if table in ("operations", "pools") else None}
        row = con.execute("SELECT * FROM retired_ids WHERE uid=?", (uid,)).fetchone()
        if row:
            return {"found": True, "status": "deleted", "uid": uid, "table": row["table_name"], "record_id": row["record_id"],
                    "code": row["local_code"], "retired_at": row["retired_at"]}
    return {"found": False, "uid": uid}


class _StateCache:
    """Everything state_payload needs about tubes and locations, read in a few bulk queries.

    Equivalent to calling current_sample_location / location_path / _pellets / _pool_aliquots
    per record, which costs tens of thousands of queries on a large database."""
    def __init__(self, con):
        self.loc = {r[0]: (r[1], r[2], r[3], r[4]) for r in con.execute("SELECT id,parent_id,location_type,name,notes FROM storage_locations")}
        self._paths: dict[int, dict[str, str]] = {}
        self.history: dict[int, list] = {}
        for h in con.execute("SELECT id,physical_sample_id,storage_location_id,moved_in_at,moved_out_at,notes FROM sample_location_history ORDER BY id DESC"):
            self.history.setdefault(h[1], []).append(h)
        self.current = {}
        for sid, hs in self.history.items():
            for h in hs:
                if h[4] is None:
                    self.current[sid] = h[2]
                    break
        self.samples = [dict(r) for r in con.execute("SELECT * FROM physical_samples ORDER BY id")]
        self.sample_by_id = {x["id"]: x for x in self.samples}
        self.sample_by_code = {x["sample_code"]: x for x in self.samples}
        self.first_sample: dict[tuple[str, int], dict] = {}
        self.stock_rows: dict[int, list] = {}
        for x in self.samples:
            for key in ("plate_id", "pool_id"):
                if x[key] is not None:
                    self.first_sample.setdefault((key, x[key]), x)
            if x["construct_id"] is not None and x["plate_id"] is None and x["expression_batch_id"] is None and x["pool_id"] is None:
                self.stock_rows.setdefault(x["construct_id"], []).append(x)
        self.pellets: dict[int, list] = {}
        for r in con.execute("SELECT * FROM expression_pellets ORDER BY tube_no"):
            self.pellets.setdefault(r["expression_batch_id"], []).append(r)
        self.aliquots: dict[int, list] = {}
        for r in con.execute("""SELECT pa.*,ps.sample_code,ps.label,ps.uid AS sample_uid FROM pool_aliquots pa
                                JOIN physical_samples ps ON ps.id=pa.physical_sample_id ORDER BY pa.aliquot_no"""):
            self.aliquots.setdefault(r["pool_id"], []).append(r)
        self.grouped = {}
        for table, owner in (("plate_antibiotics", "plate_id"), ("expression_antibiotics", "expression_batch_id"), ("starter_cultures", "expression_batch_id")):
            g: dict[int, list] = {}
            for r in con.execute(f"SELECT * FROM {table} ORDER BY sequence_no"):
                g.setdefault(r[owner], []).append(r)
            self.grouped[table] = g

    def path(self, location_id) -> dict[str, str]:
        if not location_id:
            return {}
        if location_id in self._paths:
            return dict(self._paths[location_id])
        chain, cur, seen = [], location_id, set()
        while cur and cur not in seen and cur in self.loc:
            seen.add(cur)
            chain.append(self.loc[cur])
            cur = self.loc[cur][0]
        chain.reverse()
        key_for = {"Site / lab": "site", "Storage unit": "storage_unit", "Compartment": "compartment",
                   "Shelf / rack": "shelf_rack", "Box": "box", "Position": "position"}
        out: dict[str, str] = {}
        for _parent, kind, name, _notes in chain:
            if key_for.get(kind):
                out[key_for[kind]] = name
        if chain and chain[-1][3]:
            out["notes"] = chain[-1][3]
        self._paths[location_id] = out
        return dict(out)

    def sample_location(self, sample_id) -> dict[str, str]:
        return self.path(self.current.get(sample_id))

    def first_location(self, key: str, value: int) -> dict[str, str]:
        x = self.first_sample.get((key, value))
        return self.sample_location(x["id"]) if x else {}


def state_payload() -> dict[str, Any]:
    con = connect()
    try:
        constructs=[]
        import sequtils
        cache = _StateCache(con)
        for c in con.execute("SELECT * FROM constructs ORDER BY id DESC").fetchall():
            d=dict(c)
            d["physical_stocks"]=[{"uid": r["uid"], "stock_type": r["sample_type"], "label": r["label"] or "", "amount": r["notes"] or "",
                                   "location": cache.sample_location(r["id"])} for r in cache.stock_rows.get(c["id"], [])]
            try:
                d["calculated"]=sequtils.properties(c["sequence"]) if c["sequence"] else None
            except ValueError:
                d["calculated"]=None
            constructs.append(d)

        plates=[]
        for p in con.execute(
            """SELECT p.*,c.internal_id AS construct_internal_id,c.target_name AS construct_target
               FROM plates p JOIN constructs c ON c.id=p.construct_id ORDER BY p.id DESC"""
        ).fetchall():
            d=dict(p)
            d["antibiotics"]=[{"name":a["antibiotic_name"],"concentration":a["concentration"],"unit":a["unit"]} for a in cache.grouped["plate_antibiotics"].get(p["id"],[])]
            d["location"]=cache.first_location("plate_id",p["id"]); plates.append(d)

        expressions=[]
        for e in con.execute(
            """SELECT e.*,c.internal_id AS construct_internal_id,c.target_name AS construct_target,p.plate_id AS source_plate_code
               FROM expression_batches e JOIN constructs c ON c.id=e.construct_id
               LEFT JOIN plates p ON p.id=e.source_plate_id ORDER BY e.id DESC"""
        ).fetchall():
            d=dict(e)
            d["antibiotics"]=[{"name":a["antibiotic_name"],"concentration":a["concentration"],"unit":a["unit"]} for a in cache.grouped["expression_antibiotics"].get(e["id"],[])]
            d["antibiotic"]=" + ".join(a["name"] for a in d["antibiotics"])
            d["starter_cultures"]=[{"source":s["source_type"],"host":s["host"],"medium":s["medium"],"volume_ml":s["volume_ml"],"inoculum_used_ml":s["inoculum_used_ml"],"temperature_c":s["temperature_c"],"growth_time_h":s["growth_time_h"],"notes":s["notes"]} for s in cache.grouped["starter_cultures"].get(e["id"],[])]
            pel=cache.pellets.get(e["id"],[]); masses=[r["mass_g"] for r in pel]; locs=[cache.sample_location(r["physical_sample_id"]) for r in pel]; d["pellet_masses_g"]=masses; d["pellet_locations"]=locs; d["pellet_tube_count"]=len(masses); d["pellet_mass_total_g"]=sum(x for x in masses if x is not None) if any(x is not None for x in masses) else None; d["pellet_mass_g"]=d["pellet_mass_total_g"]
            expressions.append(d)

        purifications=[]
        for p in con.execute(
            """SELECT p.*,e.expression_id,c.internal_id AS construct_internal_id,c.target_name AS construct_target,sp.pool_id AS source_pool_code
               FROM purifications p JOIN expression_batches e ON e.id=p.expression_batch_id JOIN constructs c ON c.id=e.construct_id
               LEFT JOIN pools sp ON sp.id=p.source_pool_id ORDER BY p.id DESC"""
        ).fetchall():
            d=dict(p)
            work=cache.sample_by_code.get(f"{p['purification_id']}-WORK")
            d["location"]=cache.sample_location(work["id"]) if work else {}
            purifications.append(d)

        operations=[]
        for o in con.execute("SELECT o.*,p.purification_id AS purification_code FROM operations o JOIN purifications p ON p.id=o.purification_id ORDER BY o.purification_id,o.operation_no").fetchall():
            d=_operation_details(con,o); d["purification_code"]=o["purification_code"]; operations.append(d)

        pools=[]
        for p in con.execute(
            """SELECT p.*,pur.purification_id AS purification_code,pp.pool_id AS parent_pool_code
               FROM pools p JOIN purifications pur ON pur.id=p.purification_id LEFT JOIN pools pp ON pp.id=p.parent_pool_id ORDER BY p.id DESC"""
        ).fetchall():
            d=dict(p); d["yield_mg"]=(float(p["volume_ml"])*float(p["concentration_mg_ml"])) if p["volume_ml"] is not None and p["concentration_mg_ml"] is not None else None; d["aliquots"]=[{"aliquot_no":r["aliquot_no"],"sample_code":r["sample_code"],"uid":r["sample_uid"],"label":r["label"] or "","volume_ml":r["volume_ml"],"concentration_mg_ml":r["concentration_mg_ml"],"physical_sample_id":r["physical_sample_id"],"location":cache.sample_location(r["physical_sample_id"])} for r in cache.aliquots.get(p["id"],[])]; d["location"]=d["aliquots"][0]["location"] if d["aliquots"] else cache.first_location("pool_id",p["id"]); pools.append(d)

        libraries=rows(con,"SELECT * FROM lookup_values ORDER BY category,value")
        categories=sorted(set([r["category"] for r in libraries] + ["Buffers","Columns","Instruments","Manufacturers","Hosts","Clients","Projects","Antibiotics","Media","Storage units","Operation types"]))

        equipment_models = rows(con,
            """SELECT em.id,m.name AS manufacturer,c.name AS category,em.model_name,em.legacy_brand,em.product_code,em.specifications_json
               FROM equipment_models em JOIN manufacturers m ON m.id=em.manufacturer_id JOIN equipment_categories c ON c.id=em.category_id ORDER BY c.name,m.name,em.model_name"""
        )
        for e in equipment_models:
            e["label"] = f"{e['manufacturer']} {e['model_name']}"
            e["specifications"] = jloads(e.pop("specifications_json"),{}) or {}
        manufacturers=rows(con,"SELECT id,name,legacy_name,website,notes FROM manufacturers ORDER BY name")
        equipment_categories=rows(con,"SELECT id,name,notes FROM equipment_categories ORDER BY name")
        separation_techniques=rows(con,"SELECT id,name FROM separation_techniques ORDER BY name")
        equipment_instances=rows(con,
            """SELECT ei.id,ei.uid,ei.equipment_model_id,ei.asset_tag,ei.display_name,ei.serial_number,ei.status,ei.notes,ei.last_service_date,ei.next_service_due,
                      em.model_name,m.name AS manufacturer,c.name AS category,ei.storage_location_id
               FROM equipment_instances ei JOIN equipment_models em ON em.id=ei.equipment_model_id
               JOIN manufacturers m ON m.id=em.manufacturer_id JOIN equipment_categories c ON c.id=em.category_id
               ORDER BY c.name,m.name,em.model_name,ei.display_name,ei.asset_tag"""
        )
        for ei in equipment_instances:
            ei["label"] = ei["display_name"] or ei["asset_tag"] or f"{ei['manufacturer']} {ei['model_name']}"
            if ei["display_name"] or ei["asset_tag"]:
                ei["label"] = f"{ei['label']} — {ei['manufacturer']} {ei['model_name']}"
            ei["location"] = cache.path(ei.get("storage_location_id"))
        column_instances=rows(con,
            """SELECT ci.id,ci.uid,ci.column_model_id,ci.asset_tag,ci.serial_number,ci.first_used_date,ci.run_count,ci.status,ci.notes,ci.storage_location_id,ci.last_cleaned_date,
                      cm.name AS model_name,m.name AS manufacturer
               FROM column_instances ci JOIN column_models cm ON cm.id=ci.column_model_id JOIN manufacturers m ON m.id=cm.manufacturer_id
               ORDER BY m.name,cm.name,ci.asset_tag"""
        )
        for ci in column_instances:
            ci["label"] = ci["asset_tag"] or ci["serial_number"] or f"{ci['manufacturer']} {ci['model_name']}"
            ci["location"] = cache.path(ci.get("storage_location_id"))

        rotor_models=rows(con,"""SELECT r.id,r.manufacturer_id,m.name AS manufacturer,r.name,r.rotor_type,r.max_rpm,r.max_rcf_xg,r.capacity,r.notes FROM rotor_models r JOIN manufacturers m ON m.id=r.manufacturer_id ORDER BY m.name,r.name""")
        compat=rows(con,"SELECT equipment_model_id,rotor_model_id FROM equipment_rotor_compatibility")
        column_models=rows(con,
            """SELECT cm.id,m.name AS manufacturer,cm.legacy_brand,st.name AS technique,cm.name,cm.product_code,cm.column_volume_ml AS volume,
                      cm.recommended_flow_ml_min AS rec_flow,cm.max_flow_ml_min AS max_flow,cm.pressure_reference_mpa AS pressure_limit_mpa,
                      cm.pressure_reference_type AS spec_kind,cm.media_name,cm.source_note
               FROM column_models cm JOIN manufacturers m ON m.id=cm.manufacturer_id LEFT JOIN separation_techniques st ON st.id=cm.technique_id ORDER BY st.name,m.name,cm.name"""
        )
        physical_samples=[]
        for ps in con.execute(
            """SELECT ps.*,c.internal_id AS construct_internal_id,p.plate_id AS plate_code,e.expression_id,pool.pool_id AS pool_code
               FROM physical_samples ps
               LEFT JOIN constructs c ON c.id=ps.construct_id
               LEFT JOIN plates p ON p.id=ps.plate_id
               LEFT JOIN expression_batches e ON e.id=ps.expression_batch_id
               LEFT JOIN pools pool ON pool.id=ps.pool_id
               ORDER BY ps.id DESC"""
        ).fetchall():
            d=dict(ps)
            d["location"]=cache.sample_location(ps["id"])
            d["location_history"]=[{"moved_in_at":h[3],"moved_out_at":h[4],"notes":h[5],"location":cache.path(h[2])}
                                   for h in cache.history.get(ps["id"],[]) if h[2] in cache.loc]
            physical_samples.append(d)

        attribution = _attribution(con)
        for table, records in (("constructs", constructs), ("plates", plates), ("expression_batches", expressions),
                               ("purifications", purifications), ("operations", operations), ("pools", pools)):
            for rec in records:
                rec.update(attribution.get((table, rec["id"]), {}))
        host_strains = rows(con, "SELECT id,name,organism,genotype,ncbi_taxonomy_id,cellosaurus_id,notes FROM host_strains ORDER BY name")
        maintenance_events = rows(con, """SELECT me.*, ei.uid AS equipment_uid, ci.uid AS column_uid
            FROM maintenance_events me LEFT JOIN equipment_instances ei ON ei.id=me.equipment_instance_id
            LEFT JOIN column_instances ci ON ci.id=me.column_instance_id ORDER BY me.done_on DESC, me.id DESC""")
        for ev in maintenance_events:
            ev.update(attribution.get(("maintenance_events", ev["id"]), {}))
        return {
            "constructs":constructs,"plates":plates,"expressions":expressions,"purifications":purifications,"operations":operations,"pools":pools,"libraries":libraries,
            "people":_people(con),"settings":{k: v for k, v in _settings_rows(con).items() if k != "anonymisation_salt"},"host_strains":host_strains,
            "snapshots":list_snapshots(),"chemicals":rows(con,"SELECT * FROM chemicals ORDER BY name COLLATE NOCASE"),
            "library_categories":categories,
            "manufacturers":manufacturers,"equipment_categories":equipment_categories,"equipment_models":equipment_models,"equipment_instances":equipment_instances,
            "rotor_models":rotor_models,"equipment_rotor_compatibility":compat,"separation_techniques":separation_techniques,"column_models":column_models,"column_instances":column_instances,"maintenance_events":maintenance_events,
            "physical_samples":physical_samples,
            "stats":{"constructs":len(constructs),"plates":len(plates),"expressions":len(expressions),"purifications":len(purifications),"pools":len(pools),"samples":len(physical_samples)},
            "database_path":str(DB_PATH),"app_version":APP_VERSION,
        }
    finally:
        con.close()


def import_maintenance_events(events: list[dict]) -> int:
    """Maintenance log entries from a JSON export, attached to instruments and columns by their persistent ID.

    In core so that every edition keeps them when importing an export made by another edition."""
    n = 0
    with transaction() as con:
        eq = {r[0]: r[1] for r in con.execute("SELECT uid,id FROM equipment_instances WHERE uid IS NOT NULL")}
        col = {r[0]: r[1] for r in con.execute("SELECT uid,id FROM column_instances WHERE uid IS NOT NULL")}
        for ev in events or []:
            e, c = eq.get(ev.get("equipment_uid") or ""), col.get(ev.get("column_uid") or "")
            if bool(e) == bool(c) or not ev.get("kind") or not ev.get("done_on"):
                continue
            con.execute(
                """INSERT INTO maintenance_events(equipment_instance_id,column_instance_id,kind,done_on,done_by,result,status_after,next_due,notes,created_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (e, c, ev["kind"], ev["done_on"], ev.get("done_by"), ev.get("result"), ev.get("status_after"), ev.get("next_due"),
                 ev.get("notes"), ev.get("created_at") or utcnow()))
            n += 1
    return n


def export_payload() -> dict[str, Any]:
    # Human-portable export. The SQLite file remains the authoritative backup.
    return {"format":"PurifyLog Professional export","version":APP_VERSION,"exported_at":utcnow(),"state":state_payload()}


def reset_demo() -> dict[str, Any]:
    # Seed only non-proprietary synthetic demo records.
    with connect() as con:
        existing = con.execute("SELECT COUNT(*) FROM constructs").fetchone()[0]
    if existing:
        raise ValueError("Demo data can only be loaded into an empty database")
    c = create_construct({"internal_id":"DEMO001","target_name":"Demo protein","description":"Synthetic demo record","source_organism":"Example organism","tag_fusion":"His-tag","physical_stocks":[]})
    p = create_plate({"construct_id":c["id"],"host":"BL21(DE3)","medium":"LB agar","plate_type":"Transformation / selection plate","antibiotics":[{"name":"Kanamycin","concentration":50,"unit":"µg/mL"}],"location":{"storage_unit":"4°C fridge","shelf_rack":"Shelf 1"}})
    e = create_expression({"construct_id":c["id"],"source_type":"Plate / colony","source_plate_id":p["id"],"starter_cultures":[{"source":"Plate / colony","host":"BL21(DE3)","medium":"LB","volume_ml":50,"inoculum_used_ml":5,"temperature_c":37,"growth_time_h":16}],"host":"BL21(DE3)","medium":"TB","culture_volume_l":2,"antibiotics":[{"name":"Kanamycin","concentration":50,"unit":"µg/mL"}],"temperature_c":18,"pellet_tube_count":2,"pellet_masses_g":[6.2,6.5],"pellet_locations":[{"storage_unit":"-80°C freezer","box":"Demo","position":"A1"},{"storage_unit":"-80°C freezer","box":"Demo","position":"A2"}]})
    pur = create_purification({"expression_batch_id":e["id"],"starting_material":"Cell pellet","workflow_summary":"Lysis → affinity → SEC"})
    create_operation({"purification_id":pur["id"],"operation_type":"Cell lysis","lysis_method":"High-pressure homogenisation","instrument":"Avestin EmulsiFlex-C5","starting_volume_ml":50,"cycles":2,"output":"Lysate"})
    return {"ok":True}
