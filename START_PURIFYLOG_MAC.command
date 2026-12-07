#!/bin/sh
# Double-click this file in the Finder to start PurifyLog on a Mac.
# (The first time, macOS may ask for confirmation: right-click > Open.)
cd "$(dirname "$0")" || exit 1
# Files downloaded from the internet are "quarantined" by macOS; once you have opened this file, the
# rest of the PurifyLog folder (including the Python that comes with it) is released too.
if [ "$(uname)" = "Darwin" ] && command -v xattr >/dev/null 2>&1; then
  xattr -dr com.apple.quarantine . 2>/dev/null || true
fi
exec sh ./START_PURIFYLOG_MAC_LINUX.sh "$@"
