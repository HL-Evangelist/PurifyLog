"""Make PurifyLog packages that bring their own Python (developer tool, not shipped).

    python bundle_runtime.py dist/PurifyLog_Individual_v0.5.6.zip windows  RUNTIME.tar.gz [--out dist]
    python bundle_runtime.py dist/PurifyLog_Individual_v0.5.6.zip mac      ARM64.tar.gz X86_64.tar.gz [--out dist]

Takes an edition built by build_edition.py and a portable CPython from python-build-standalone
("install_only_stripped" builds: https://github.com/astral-sh/python-build-standalone, checked against
the release's SHA256SUMS before use), removes the parts PurifyLog never uses (Tk, IDLE, pip, headers, test
helpers), and writes

    <edition>_v<version>_Windows.zip   python\\python.exe next to the program; START_PURIFYLOG_WINDOWS.bat uses it
    <edition>_v<version>_macOS.zip     python-arm64/ (Apple silicon) and python-x86_64/ (Intel);
                                       START_PURIFYLOG_MAC.command picks the one for the Mac it runs on

People then need nothing installed: unzip, double-click. The launchers still fall back to an installed
Python, so the same files work without the bundled one.

Nothing in the Python files is changed (the Mac binaries keep their code signatures); only whole files and
folders are left out. Mac symbolic links are not copied: the launchers call python3.12 by its full name.
Standard library only.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import tarfile
import zipfile
from pathlib import Path

# Never needed by PurifyLog (paths inside the runtime's "python/" folder; * matches within one level).
DROP = [
    "include", "libs", "Scripts", "share", "tcl", "lib/pkgconfig", "lib/tcl*", "lib/itcl*", "lib/tk*", "lib/thread*",
    "lib/libtcl*", "lib/libtk*", "lib/libpython*.dylib",
    "bin/2to3*", "bin/idle*", "bin/pip*", "bin/pydoc*", "bin/python*-config", "bin/python", "bin/python3",
    "Lib/idlelib", "Lib/tkinter", "Lib/turtledemo", "Lib/turtle.py", "Lib/ensurepip", "Lib/lib2to3", "Lib/venv",
    "Lib/pydoc_data", "Lib/site-packages/*", "Lib/test", "Lib/idlelib",
    "lib/python3.*/idlelib", "lib/python3.*/tkinter", "lib/python3.*/turtledemo", "lib/python3.*/turtle.py",
    "lib/python3.*/ensurepip", "lib/python3.*/lib2to3", "lib/python3.*/venv", "lib/python3.*/pydoc_data",
    "lib/python3.*/site-packages/*", "lib/python3.*/config-3.*", "lib/python3.*/test",
    "lib/python3.*/lib-dynload/_tkinter*", "lib/python3.*/lib-dynload/_test*", "lib/python3.*/lib-dynload/xxlimited*",
    "DLLs/_tkinter.pyd", "DLLs/tcl*.dll", "DLLs/tk*.dll", "DLLs/_test*.pyd", "DLLs/_ctypes_test.pyd", "DLLs/xxlimited*",
    "pythonw.exe",
]
# Must still be there after trimming (PurifyLog needs them): checked for each platform.
NEEDED = {
    "windows": ["python.exe", "python312.dll", "vcruntime140.dll", "DLLs/_sqlite3.pyd", "DLLs/sqlite3.dll", "DLLs/_ssl.pyd",
                "DLLs/_hashlib.pyd", "DLLs/pyexpat.pyd", "DLLs/_socket.pyd", "DLLs/select.pyd", "DLLs/unicodedata.pyd",
                "Lib/sqlite3/__init__.py", "Lib/http/server.py", "Lib/xml/etree/ElementTree.py", "Lib/zipfile/__init__.py",
                "Lib/unittest/__init__.py", "Lib/webbrowser.py", "Lib/email/utils.py", "Lib/json/__init__.py"],
    "mac": ["bin/python3.12", "lib/python3.12/sqlite3/__init__.py", "lib/python3.12/http/server.py",
            "lib/python3.12/xml/etree/ElementTree.py", "lib/python3.12/zipfile/__init__.py", "lib/python3.12/unittest/__init__.py",
            "lib/python3.12/webbrowser.py", "lib/python3.12/email/utils.py", "lib/python3.12/json/__init__.py"],
    "linux": ["bin/python3.12", "lib/python3.12/sqlite3/__init__.py", "lib/python3.12/http/server.py"],
}


def dropped(rel: str) -> bool:
    parts = rel.split("/")
    for pat in DROP:
        n = pat.count("/") + 1
        if len(parts) >= n and fnmatch.fnmatchcase("/".join(parts[:n]), pat):
            return True
    return False


def runtime_files(tarball: Path):
    """(relative path inside python/, mode, bytes) for every kept regular file of a runtime tarball."""
    with tarfile.open(tarball, "r:gz") as tar:
        for m in tar.getmembers():
            if not m.isfile() or not m.name.startswith("python/"):
                continue  # symbolic links and folders are not copied
            rel = m.name[len("python/"):]
            if rel and not dropped(rel):
                yield rel, m.mode, tar.extractfile(m).read()


def check(kind: str, names: set[str], prefix: str) -> None:
    missing = [n for n in NEEDED[kind] if f"{prefix}{n}" not in names]
    if missing:
        raise SystemExit(f"{prefix}: needed files missing after trimming: {missing}")


def bundle(edition_zip: Path, kind: str, runtimes: list[Path], out: Path) -> Path:
    src = zipfile.ZipFile(edition_zip)
    top = src.namelist()[0].split("/")[0]                     # e.g. PurifyLog_Individual_v0.5.6
    label = {"windows": "Windows", "mac": "macOS", "linux": "Linux"}[kind]
    target = out / f"{top}_{label}.zip"
    folders = {"windows": ["python"], "mac": ["python-arm64", "python-x86_64"], "linux": ["python"]}[kind]
    if len(runtimes) != len(folders):
        raise SystemExit(f"{kind} needs {len(folders)} runtime(s): {', '.join(folders)}")
    names = set()
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for info in src.infolist():
            z.writestr(info, src.read(info))
        for folder, tarball in zip(folders, runtimes):
            for rel, mode, data in runtime_files(tarball):
                name = f"{top}/{folder}/{rel}"
                info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                info.external_attr = ((mode & 0o777) | 0o100000) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, data)
                names.add(name)
    for folder in folders:
        check(kind, names, f"{top}/{folder}/")
    return target


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("edition_zip", type=Path)
    ap.add_argument("kind", choices=["windows", "mac", "linux"])
    ap.add_argument("runtimes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, default=Path("dist"))
    ap.add_argument("--sums", type=Path, help="the release's SHA256SUMS: every runtime must be listed in it")
    a = ap.parse_args()
    if a.sums:
        listed = a.sums.read_text(encoding="utf-8")
        for r in a.runtimes:
            h = hashlib.sha256(r.read_bytes()).hexdigest()
            if h not in listed:
                raise SystemExit(f"{r.name}: checksum {h} is not in {a.sums}")
    a.out.mkdir(parents=True, exist_ok=True)
    z = bundle(a.edition_zip, a.kind, a.runtimes, a.out)
    print(f"{z} ({z.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
