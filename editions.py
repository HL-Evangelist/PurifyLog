"""Editions of PurifyLog and the modules each one contains.

One code base, several products. Each edition is the shared core plus the modules its users need:

- Individual (a researcher or small group, on their own computer): core + science.
- Lab Manager (technicians and lab managers, on a shared lab computer): core + lab + server.
- Organisation (universities and institutes, on a central server): core + science + server + groups
  (+ lab, optional).

build_edition.py copies only the files of an edition's modules into its package and writes edition.json.
In the development tree there is no edition.json and every module is on (edition "dev"), so all tests run.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent

EDITIONS = {
    "individual": {"name": "PurifyLog Individual", "short": "Individual", "modules": ["core", "science"],
                   "for": "a researcher or a small group, on their own computer"},
    "lab": {"name": "PurifyLog Lab Manager", "short": "Lab Manager", "modules": ["core", "lab", "server"],
            "for": "technicians and lab managers, on a computer or server shared by the lab"},
    "organisation": {"name": "PurifyLog Organisation", "short": "Organisation", "modules": ["core", "science", "server", "groups"],
                     "optional": ["lab"], "for": "universities and institutes with many research groups, on a central server"},
    "dev": {"name": "PurifyLog (development)", "short": "Development", "modules": ["core", "science", "lab", "server", "groups"],
            "for": "development and testing: every module"},
}

# Files of each module, relative to the package root. Directories end with "/".
MODULE_FILES = {
    "core": ["app.py", "db.py", "reporting.py", "xlsx_io.py", "identifiers.py", "orcid.py", "demo.py", "lab_inventory.py",
             "restore_backup.py", "launch.py", "buffers.py", "unicorn_parser.py", "chromatogram.py", "experiment_report.py", "browser.py", "protocols.py", "sequtils.py", "help_texts.py",
             "editions.py", "requirements.txt", "README.md", "START_HERE.txt", "CHANGELOG.md", "VALIDATION.md",
             "START_PURIFYLOG_WINDOWS.bat", "START_PURIFYLOG_MAC_LINUX.sh", "START_PURIFYLOG_MAC.command", "RUN_TESTS_WINDOWS.bat", "BUILD_WINDOWS_APP.bat",
             "static/index.html", "static/ui.js", "static/ui.css", "static/report.js", "static/plan.js", "static/compat.js", "static/syntax-check.js",
             "docs/ARCHITECTURE.md", "docs/DATA_AND_BACKUPS.md", "docs/DATABASE_VS_ELN.md", "docs/SCHEMA_OVERVIEW.txt",
             "templates/PurifyLog_Lab_Inventory_Template_v0.5.3.xlsx",
             "tests/fixtures/"],
    "science": ["expert.py", "expert_s2.json", "ml_export.py", "quality.py", "static/reporting.js", "static/reporting.css",
                "docs/EXPERT_ALIGNMENT.md", "docs/IDENTIFIERS_AND_ML.md", "docs/MANUAL_INVESTIGADOR.md",
                "templates/EXPERT_Deposition_Layout_v0.4.1.xlsx", "templates/ML_export_data_dictionary_v1.1.csv"],
    "lab": ["qr.py", "labels.py", "inventory_export.py", "lab_ops.py", "static/lab.js", "static/lab.css", "docs/LAB_MANAGEMENT.md"],
    "server": ["auth.py", "server_config.py", "purifylog.conf.example", "docs/SHARED_SERVER.md"],
    "groups": ["groups.py", "oidc.py", "deploy/"],
}
# Per-edition documents copied over the shared ones (README.md and START_HERE.txt differ per edition).
EDITION_DOCS = "editions"


def _edition_file() -> Path:
    return ROOT / "edition.json"


@lru_cache(maxsize=None)
def current() -> dict:
    """The running edition: edition.json in the package, else PURIFYLOG_EDITION, else 'dev'."""
    key, extra = os.environ.get("PURIFYLOG_EDITION", ""), []
    f = _edition_file()
    if f.exists():
        data = json.loads(f.read_text(encoding="utf-8"))
        key, extra = data.get("edition", key), data.get("extra_modules", [])
    key = key if key in EDITIONS else "dev"
    e = dict(EDITIONS[key])
    e["key"] = key
    e["modules"] = list(dict.fromkeys(e["modules"] + [m for m in extra if m in e.get("optional", [])]))
    return e


def has(module: str) -> bool:
    return module in current()["modules"]


def public() -> dict:
    """What the interface needs to know about the edition."""
    e = current()
    return {"key": e["key"], "name": e["name"], "short": e["short"], "modules": e["modules"]}


def reset_cache() -> None:
    current.cache_clear()
