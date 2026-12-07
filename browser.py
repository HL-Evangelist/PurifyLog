"""Open PurifyLog in a web browser, on Windows, macOS and Linux (standard library only).

By default PurifyLog opens in the computer's default browser. Two exceptions make it work on more
computers:

* A browser can be chosen: ``--browser chrome|edge|firefox|safari|default`` on the command line, or
  the PURIFYLOG_BROWSER environment variable (the same names, or the full path of a browser program).
* On a Mac older than macOS 11, whose Safari may be too old for the interface, PurifyLog prefers
  Chrome, Firefox or Edge when one of them is installed, and otherwise uses the default browser.

If the chosen browser is not installed, the default browser is used and the terminal says so. The
interface itself checks the browser when it opens (static/compat.js) and explains what to do if it
is too old, so a wrong choice never ends in an empty page.
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

NAMES = ("default", "chrome", "edge", "firefox", "safari")
MAC_APPS = {"chrome": "Google Chrome", "edge": "Microsoft Edge", "firefox": "Firefox", "safari": "Safari"}
LINUX_COMMANDS = {"chrome": ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"),
                  "edge": ("microsoft-edge", "microsoft-edge-stable"), "firefox": ("firefox",)}


def _windows_paths(name: str) -> list[Path]:
    roots = [os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
    rel = {"chrome": r"Google\Chrome\Application\chrome.exe", "edge": r"Microsoft\Edge\Application\msedge.exe",
           "firefox": r"Mozilla Firefox\firefox.exe"}.get(name)
    return [Path(r) / rel for r in roots if r and rel]


def find(name: str) -> list[str] | None:
    """The command that opens a URL in this browser, or None when it is not installed."""
    if name in ("", "default"):
        return None
    candidate = Path(name)
    if candidate.suffix.lower() in (".exe", ".app") or candidate.is_absolute():
        if candidate.exists():
            return ["open", "-a", str(candidate)] if candidate.suffix == ".app" else [str(candidate)]
        return None
    if sys.platform == "darwin":
        app = MAC_APPS.get(name)
        if app and any((base / f"{app}.app").exists() for base in (Path("/Applications"), Path.home() / "Applications")):
            return ["open", "-a", app]
        return None
    if sys.platform.startswith("win"):
        exe = next((p for p in _windows_paths(name) if p.exists()), None)
        return [str(exe)] if exe else None
    cmd = next((shutil.which(c) for c in LINUX_COMMANDS.get(name, ()) if shutil.which(c)), None)
    return [cmd] if cmd else None


def old_mac() -> bool:
    if sys.platform != "darwin":
        return False
    try:
        return int((platform.mac_ver()[0] or "99").split(".")[0]) < 11
    except ValueError:
        return False


def choose(requested: str | None = None) -> tuple[list[str] | None, str]:
    """(command or None for the default browser, a sentence saying what was chosen and why)."""
    requested = (requested or os.environ.get("PURIFYLOG_BROWSER") or "").strip()
    if requested and requested.lower() != "default":
        cmd = find(requested.lower() if requested.lower() in NAMES else requested)
        if cmd:
            return cmd, f"Browser: {requested} (as chosen)."
        return None, f"Browser: {requested} was not found on this computer; using the default browser."
    if requested.lower() == "default":
        return None, "Browser: the computer's default browser (as chosen)."
    if old_mac():
        for name in ("chrome", "firefox", "edge"):
            cmd = find(name)
            if cmd:
                return cmd, f"Browser: {name} (this Mac's Safari may be too old for PurifyLog)."
        return None, ("Browser: the default browser. If the page says the browser is too old, install Firefox or Chrome "
                      "and open the address below in it.")
    return None, "Browser: the computer's default browser."


def open_url(url: str, requested: str | None = None) -> str:
    cmd, message = choose(requested)
    try:
        if cmd:
            subprocess.Popen(cmd + [url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            webbrowser.open(url)
    except OSError as exc:
        webbrowser.open(url)
        message = f"Browser: could not start {cmd[0]} ({exc}); using the default browser."
    return message
