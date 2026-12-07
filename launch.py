"""No-install launcher and interpreter diagnostics for PurifyLog."""
import argparse
import os
import sqlite3
import sys
from pathlib import Path

# Python 3.8 is the newest Python for Windows 7; macOS's own python3 (Command Line Tools) is 3.9.
MIN_PYTHON = (3, 8)


def main():
    parser = argparse.ArgumentParser(description="Launch PurifyLog without installing packages")
    parser.add_argument("--diagnose", action="store_true")
    args, extra = parser.parse_known_args()
    if sys.version_info < MIN_PYTHON:
        raise SystemExit("Python %d.%d or newer is required (this is %s). This launcher installs nothing."
                         % (MIN_PYTHON + (sys.version.split()[0],)))
    root = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
    data = Path(os.environ.get("PURIFYLOG_DATA_DIR", root / "data")).resolve()
    if args.diagnose:
        print("PurifyLog interpreter check")
        print("Python:", sys.executable, sys.version.split()[0])
        print("SQLite:", sqlite3.sqlite_version)
        print("Data:", data)
        with sqlite3.connect(":memory:") as con:
            con.execute("SELECT json_object('ok',1)").fetchone()
        print("Standard library and SQLite JSON support: OK")
        print("No packages are installed and no environment is changed.")
        return
    sys.argv = [str(root / "app.py")] + extra
    from app import main as app_main
    app_main()


if __name__ == "__main__":
    main()
