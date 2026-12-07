"""Runs on Windows and macOS, with older Pythons and older browsers.

* Python: 3.8 or newer (3.8 is the newest Python for Windows 7; macOS's own python3 is 3.9). The test
  suite itself is run on 3.8 to 3.13 before a release (VALIDATION.md); the checks below catch the usual
  newer-Python features early, on any Python.
* Browsers: the interface needs a browser from 2020 or later. static/compat.js (ES5) adds the few newer
  functions it uses and shows a clear message on older browsers; static/syntax-check.js is the probe.
* Launchers: the Windows .bat keeps Windows line endings and passes options on; the Mac .command can be
  double-clicked.
"""
import ast
import os
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import browser  # noqa: E402
import launch  # noqa: E402

PY_FILES = sorted(p for p in ROOT.glob("*.py"))


class PythonVersions(unittest.TestCase):
    def test_minimum_is_3_8_everywhere(self):
        self.assertEqual(launch.MIN_PYTHON, (3, 8))
        for name in ("README.md", "START_HERE.txt", "requirements.txt", "START_PURIFYLOG_MAC_LINUX.sh"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("3.8", text, name)
            self.assertNotIn("3.10+", text, name)
        self.assertIn(b"Python 3.8 or newer", (ROOT / "START_PURIFYLOG_WINDOWS.bat").read_bytes())

    def test_syntax_is_python_3_8(self):
        for p in PY_FILES + sorted((ROOT / "tests").glob("*.py")):
            ast.parse(p.read_text(encoding="utf-8"), filename=str(p), feature_version=(3, 8))

    def test_no_newer_python_functions(self):
        newer = {
            r"\.is_relative_to\(": "Path.is_relative_to (3.9)",
            r"\.remove(prefix|suffix)\(": "str.removeprefix/removesuffix (3.9)",
            r"\bzip\([^)]*strict=": "zip(strict=) (3.10)",
            r"from functools import cache\b|functools\.cache\b": "functools.cache (3.9)",
            r"\bimport tomllib\b|datetime\.UTC\b": "tomllib / datetime.UTC (3.11)",
            r"[}\])]\s*\|\s*\{|\bdict\([^)]*\)\s*\|": "dict union with | (3.9)",
            r"^\s*match\s+\S.*:\s*$": "match statement (3.10)",
        }
        found = []
        for p in PY_FILES:
            for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                code = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', '""', line).split("#", 1)[0]   # strings and comments out
                for pat, what in newer.items():
                    if re.search(pat, code):
                        found.append(f"{p.name}:{i} {what}")
        self.assertEqual(found, [])


class Browsers(unittest.TestCase):
    STATIC = ROOT / "static"

    def test_compat_js_is_old_javascript(self):
        src = (self.STATIC / "compat.js").read_text(encoding="utf-8")
        code = re.sub(r"/\*.*?\*/|//[^\n]*", "", src, flags=re.S)
        code = re.sub(r'"(?:\\.|[^"\\])*"', '""', code)
        for token, what in (("=>", "arrow function"), ("`", "template string"), ("?.", "optional chaining"),
                            ("??", "nullish operator"), ("...", "spread"), ("class ", "class")):
            self.assertNotIn(token, code, what)
        self.assertIsNone(re.search(r"\b(let|const)\s", code), "let/const")

    def test_syntax_probe_uses_the_newest_syntax_of_the_interface(self):
        src = (self.STATIC / "syntax-check.js").read_text(encoding="utf-8")
        for token in ("?.", "??", "=>", "`", "async", "...", "const {"):
            self.assertIn(token, src)
        self.assertIn("PURIFYLOG_MODERN_SYNTAX", src)

    def test_page_loads_the_check_before_anything_else(self):
        html = (self.STATIC / "index.html").read_text(encoding="utf-8")
        scripts = re.findall(r'<script src="/([^"]+)"', html)
        self.assertEqual(scripts[:2], ["compat.js", "syntax-check.js"])
        self.assertLess(html.index('src="/compat.js"'), html.index("<style>"))
        self.assertIn("<noscript>", html)


class Launchers(unittest.TestCase):
    def test_windows_launcher_keeps_windows_line_endings_and_passes_options(self):
        raw = (ROOT / "START_PURIFYLOG_WINDOWS.bat").read_bytes()
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))
        self.assertGreaterEqual(raw.count(b"launch.py %*"), 4)

    @unittest.skipIf(os.name == "nt", "file modes are not kept on Windows")
    def test_mac_launchers_can_be_run(self):
        for name in ("START_PURIFYLOG_MAC.command", "START_PURIFYLOG_MAC_LINUX.sh"):
            self.assertTrue(os.access(ROOT / name, os.X_OK), name)

    def test_browser_choice(self):
        with patch.dict(os.environ, {"PURIFYLOG_BROWSER": ""}), patch.object(browser, "old_mac", return_value=False):
            self.assertEqual(browser.choose(None)[0], None)                         # default browser
        with patch.object(browser, "find", return_value=["/x/firefox"]):
            cmd, msg = browser.choose("firefox")
            self.assertEqual(cmd, ["/x/firefox"])
            self.assertIn("as chosen", msg)
        with patch.object(browser, "find", return_value=None):
            cmd, msg = browser.choose("chrome")
            self.assertIsNone(cmd)
            self.assertIn("not found", msg)
        with patch.dict(os.environ, {"PURIFYLOG_BROWSER": "firefox"}), patch.object(browser, "find", return_value=["ff"]):
            self.assertEqual(browser.choose(None)[0], ["ff"])                       # environment variable
        found = {"firefox": ["open", "-a", "Firefox"]}
        with patch.dict(os.environ, {"PURIFYLOG_BROWSER": ""}), patch.object(browser, "old_mac", return_value=True), \
                patch.object(browser, "find", side_effect=lambda n: found.get(n)):
            cmd, msg = browser.choose(None)
            self.assertEqual(cmd, ["open", "-a", "Firefox"])                         # old Mac: not the old Safari
            self.assertIn("Safari may be too old", msg)


if __name__ == "__main__":
    unittest.main()
