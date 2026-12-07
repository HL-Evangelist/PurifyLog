"""Packages that bring their own Python (bundle_runtime.py; developer tool, so not in the editions' packages)."""
from __future__ import annotations

import io
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

import bundle_runtime as B


def fake_runtime(path: Path, files: dict[str, bytes]):
    with tarfile.open(path, "w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(f"python/{name}")
            info.size = len(data)
            info.mode = 0o755 if name.endswith(("python.exe", "python3.12")) else 0o644
            tar.addfile(info, io.BytesIO(data))


class Trimming(unittest.TestCase):
    def test_what_is_left_out(self):
        for rel in ("tcl/tk8.6/x.tcl", "Lib/tkinter/__init__.py", "Lib/site-packages/pip/__init__.py", "DLLs/_tkinter.pyd",
                    "DLLs/tk86t.dll", "lib/python3.12/idlelib/x.py", "lib/libpython3.12.dylib", "bin/pip3", "include/Python.h",
                    "lib/python3.12/lib-dynload/_tkinter.cpython-312-darwin.so", "Lib/ensurepip/__init__.py", "pythonw.exe"):
            self.assertTrue(B.dropped(rel), rel)
        for rel in ("python.exe", "DLLs/_sqlite3.pyd", "DLLs/sqlite3.dll", "Lib/sqlite3/__init__.py", "Lib/unittest/case.py",
                    "bin/python3.12", "lib/python3.12/http/server.py", "lib/python3.12/lib-dynload/_dbm.cpython-312-darwin.so",
                    "Lib/site-packages"):
            self.assertFalse(B.dropped(rel), rel)


class Bundling(unittest.TestCase):
    def test_windows_package_gets_python_next_to_the_program(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            edition = d / "PurifyLog_Individual_v9.9.9.zip"
            with zipfile.ZipFile(edition, "w") as z:
                z.writestr("PurifyLog_Individual_v9.9.9/app.py", "print('hi')")
                z.writestr("PurifyLog_Individual_v9.9.9/START_PURIFYLOG_WINDOWS.bat", "@echo off\r\n")
            runtime = d / "win.tar.gz"
            fake_runtime(runtime, {**{n: b"x" for n in B.NEEDED["windows"]}, "tcl/tk.tcl": b"x", "Lib/tkinter/__init__.py": b"x"})
            out = B.bundle(edition, "windows", [runtime], d)
            self.assertEqual(out.name, "PurifyLog_Individual_v9.9.9_Windows.zip")
            names = zipfile.ZipFile(out).namelist()
            self.assertIn("PurifyLog_Individual_v9.9.9/python/python.exe", names)
            self.assertIn("PurifyLog_Individual_v9.9.9/app.py", names)
            self.assertFalse([n for n in names if "tcl" in n or "tkinter" in n])

    def test_a_runtime_missing_what_purifylog_needs_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            edition = d / "PurifyLog_Individual_v9.9.9.zip"
            with zipfile.ZipFile(edition, "w") as z:
                z.writestr("PurifyLog_Individual_v9.9.9/app.py", "")
            runtime = d / "win.tar.gz"
            fake_runtime(runtime, {"python.exe": b"x"})
            with self.assertRaises(SystemExit):
                B.bundle(edition, "windows", [runtime], d)

    def test_mac_package_has_one_python_for_each_kind_of_mac(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            edition = d / "PurifyLog_Individual_v9.9.9.zip"
            with zipfile.ZipFile(edition, "w") as z:
                z.writestr("PurifyLog_Individual_v9.9.9/app.py", "")
            arm, intel = d / "arm.tar.gz", d / "intel.tar.gz"
            for r in (arm, intel):
                fake_runtime(r, {n: b"x" for n in B.NEEDED["mac"]})
            out = B.bundle(edition, "mac", [arm, intel], d)
            z = zipfile.ZipFile(out)
            for folder in ("python-arm64", "python-x86_64"):
                info = z.getinfo(f"PurifyLog_Individual_v9.9.9/{folder}/bin/python3.12")
                self.assertTrue((info.external_attr >> 16) & 0o111, "python must stay executable")


class Launchers(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[1]

    def test_launchers_look_for_the_bundled_python_first(self):
        bat = (self.ROOT / "START_PURIFYLOG_WINDOWS.bat").read_bytes()
        self.assertLess(bat.index(b"%~dp0python\\python.exe"), bat.index(b"where py"))
        sh = (self.ROOT / "START_PURIFYLOG_MAC_LINUX.sh").read_text(encoding="utf-8")
        self.assertIn("./python-arm64/bin/python3.12", sh)
        self.assertLess(sh.index("$purifylog_bundled"), sh.index(" python3 python "))
        self.assertIn("com.apple.quarantine", (self.ROOT / "START_PURIFYLOG_MAC.command").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
