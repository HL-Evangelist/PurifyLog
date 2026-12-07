"""Restore a full PurifyLog backup into a NEW folder while the app is stopped."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import tempfile
import zipfile
from pathlib import Path


def restore(backup, destination, imports=None):
    backup, destination = Path(backup).resolve(), Path(destination).resolve()
    if destination.exists() and any(destination.iterdir()):
        raise ValueError("Restore requires a new or empty directory. Existing data will not be overwritten.")
    if backup.suffix.lower() == ".sqlite":
        return restore_snapshot(backup, destination, imports)
    with zipfile.ZipFile(backup) as z:
        if sum(i.file_size for i in z.infolist()) > 2 * 1024**3:
            raise ValueError("Backup expands beyond 2 GiB")
        manifest = json.loads(z.read("BACKUP_MANIFEST.json"))
        if manifest.get("format") != "PurifyLog full data backup":
            raise ValueError("Unrecognised backup format")
        raw_db = z.read("purifylog.sqlite")
        digest = manifest.get("database_sha256")
        if digest and hashlib.sha256(raw_db).hexdigest() != digest:
            raise ValueError("Database checksum does not match")
        imports = manifest.get("imports", [])
        for name in imports:
            if not isinstance(name, str) or not name.startswith("imports/") or len(Path(name).parts) != 2 or "\\" in name or name.endswith("/") or Path(name).name in (".", ".."):
                raise ValueError("Invalid imported-file path")
            data = z.read(name)
            expected = manifest.get("file_sha256", {}).get(name)
            if expected and hashlib.sha256(data).hexdigest() != expected:
                raise ValueError("Imported file checksum does not match")
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent, prefix="purifylog_restore_") as tmp:
            staged = Path(tmp) / "data"
            staged.mkdir()
            path = staged / "purifylog.sqlite"
            path.write_bytes(raw_db)
            (staged / "imports").mkdir()
            for name in imports:
                (staged / name).write_bytes(z.read(name))
            con = sqlite3.connect(path)
            try:
                _check_and_relink(con, staged, destination)
                con.commit()
            finally:
                con.close()  # must be closed before the folder is moved (Windows)
            if destination.exists():
                destination.rmdir()
            os.replace(staged, destination)
    return destination


def restore_snapshot(snapshot, destination, imports=None):
    """Restore an automatic snapshot (data/snapshots/*.sqlite) into a new folder.

    Raw instrument files are not inside snapshots; they are copied from the imports
    folder of the data folder the snapshot came from (or the one given)."""
    snapshot, destination = Path(snapshot).resolve(), Path(destination).resolve()
    imports = Path(imports).resolve() if imports else snapshot.parent.parent / "imports"
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix="purifylog_restore_") as tmp:
        staged = Path(tmp) / "data"
        (staged / "imports").mkdir(parents=True)
        path = staged / "purifylog.sqlite"
        src, dst = sqlite3.connect(snapshot), sqlite3.connect(path)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        con = sqlite3.connect(path)
        try:
            for (old_path,) in con.execute("SELECT stored_path FROM imported_files").fetchall():
                name = str(old_path).replace("\\", "/").rsplit("/", 1)[-1]
                if (imports / name).is_file():
                    (staged / "imports" / name).write_bytes((imports / name).read_bytes())
            _check_and_relink(con, staged, destination)
            con.commit()
        finally:
            con.close()
        if destination.exists():
            destination.rmdir()
        os.replace(staged, destination)
    return destination


def _check_and_relink(con, staged, destination):
    """Integrity checks, then point raw imported files at their restored location."""
    if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("Restored database fails integrity check")
    if con.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Restored database has invalid foreign keys")
    for rid, old_path, sha in con.execute("SELECT id,stored_path,sha256 FROM imported_files").fetchall():
        basename = str(old_path).replace("\\", "/").rsplit("/", 1)[-1]
        imported = staged / "imports" / basename
        if not imported.is_file():
            raise ValueError(f"Backup is missing raw imported file #{rid}")
        if hashlib.sha256(imported.read_bytes()).hexdigest() != sha:
            raise ValueError(f"Raw imported file #{rid} has the wrong hash")
        con.execute("UPDATE imported_files SET stored_path=? WHERE id=?", (str(destination / "imports" / basename), rid))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", help="Full backup ZIP, or an automatic snapshot (data/snapshots/*.sqlite)")
    parser.add_argument("--destination", required=True, help="New/empty data folder")
    parser.add_argument("--imports", help="Snapshots only: folder with the raw instrument files (default: the imports folder next to the snapshots folder)")
    args = parser.parse_args()
    result = restore(args.backup, args.destination, args.imports)
    print("Restored:", result)
    print("Set PURIFYLOG_DATA_DIR to this folder before starting the application.")


if __name__ == "__main__":
    main()
