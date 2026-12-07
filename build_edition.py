"""Build one PurifyLog edition as its own package (developer tool, not shipped in the packages).

    python build_edition.py individual --out dist
    python build_edition.py lab --out dist
    python build_edition.py organisation --out dist [--with lab]

Copies only the files of the edition's modules (editions.py), puts the edition's own README and START_HERE
on top (editions/<edition>/), writes edition.json and SHA256SUMS.txt, runs the edition's tests inside the
package, and writes <Name>_v<version>.zip. Tests that import a module the edition does not have are left out.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import editions

ROOT = Path(__file__).resolve().parent
PROJECT_MODULES = {p.stem for p in ROOT.glob("*.py")}


def module_files(modules):
    files = []
    for m in modules:
        files += editions.MODULE_FILES[m]
    return files


def _optional(node: ast.Try) -> bool:
    """try: import x / except ImportError: the test copes without the module."""
    for h in node.handlers:
        kinds = h.type.elts if isinstance(h.type, ast.Tuple) else [h.type]
        if any(isinstance(k, ast.Name) and k.id in ("ImportError", "ModuleNotFoundError") for k in kinds):
            return True
    return False


def test_imports(path: Path) -> set[str]:
    """Project modules a test needs; imports guarded by `except ImportError` are optional."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    optional = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Try) and _optional(node):
            optional |= {id(n) for stmt in node.body for n in ast.walk(stmt)}
    names = set()
    for node in ast.walk(tree):
        if id(node) in optional:
            continue
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names & PROJECT_MODULES


def build(key: str, out: Path, extra: list[str], run_tests: bool = True) -> Path:
    spec = editions.EDITIONS[key]
    modules = list(dict.fromkeys(spec["modules"] + [m for m in extra if m in spec.get("optional", [])]))
    sys.path.insert(0, str(ROOT))
    import db  # version only
    version = db.APP_VERSION
    name = spec["name"].replace(" ", "_")
    dest = out / f"{name}_v{version}"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    missing = []
    for rel in module_files(modules):
        src = ROOT / rel
        if rel.endswith("/"):
            if src.is_dir():
                shutil.copytree(src, dest / rel, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                missing.append(rel)
        elif src.exists():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / rel)
        else:
            missing.append(rel)
    if missing:
        raise SystemExit(f"{key}: files listed in editions.py are missing: {', '.join(missing)}")
    overlay = ROOT / editions.EDITION_DOCS / key
    if overlay.is_dir():
        for f in overlay.rglob("*"):
            if f.is_file():
                target = dest / f.relative_to(overlay)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, target)
    shipped = {p.stem for p in dest.glob("*.py")}
    (dest / "tests").mkdir(exist_ok=True)
    kept, left_out = [], []
    for t in sorted((ROOT / "tests").glob("test_*.py")):
        needs = test_imports(t)
        if needs <= shipped:
            shutil.copy2(t, dest / "tests" / t.name)
            kept.append(t.name)
        else:
            left_out.append(f"{t.name} (needs {', '.join(sorted(needs - shipped))})")
    (dest / "edition.json").write_text(json.dumps({"edition": key, "extra_modules": [m for m in modules if m not in spec["modules"]],
                                                   "version": version, "modules": modules}, indent=2) + "\n", encoding="utf-8")
    if run_tests:
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=dest, capture_output=True, text=True, timeout=900)
        tail = (r.stderr or r.stdout).strip().splitlines()[-3:]
        print(f"{key}: tests in the package: {' | '.join(tail)}")
        if r.returncode != 0:
            print(r.stderr[-4000:])
            raise SystemExit(f"{key}: tests failed inside the package")
        for p in dest.rglob("__pycache__"):
            shutil.rmtree(p, ignore_errors=True)
    lines = []
    for f in sorted(p for p in dest.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt"):
        lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(dest).as_posix()}")
    (dest / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    zpath = out / f"{dest.name}.zip"
    if zpath.exists():
        zpath.unlink()
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(dest.rglob("*")):
            if f.is_file():
                z.write(f, f"{dest.name}/{f.relative_to(dest).as_posix()}")
    print(f"{key}: {len(kept)} test files kept; left out: {', '.join(left_out) or 'none'}")
    print(f"{key}: {zpath} ({zpath.stat().st_size // 1024} KB)")
    return zpath


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edition", choices=[k for k in editions.EDITIONS if k != "dev"])
    ap.add_argument("--out", default="dist")
    ap.add_argument("--with", dest="extra", action="append", default=[], help="optional module to include (organisation: lab)")
    ap.add_argument("--no-tests", action="store_true")
    a = ap.parse_args()
    build(a.edition, Path(a.out).resolve(), a.extra, not a.no_tests)


if __name__ == "__main__":
    main()
