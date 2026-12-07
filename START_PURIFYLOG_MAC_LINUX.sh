#!/usr/bin/env sh
# Start PurifyLog on macOS or Linux with an existing Python 3.8 or newer. Nothing is installed.
# Options are passed on, e.g.:  sh START_PURIFYLOG_MAC_LINUX.sh --browser firefox
set -eu
cd "$(dirname "$0")"
if [ -n "${PURIFYLOG_PYTHON:-}" ]; then
  "$PURIFYLOG_PYTHON" launch.py --diagnose
  exec "$PURIFYLOG_PYTHON" launch.py "$@"
fi
# Python that comes with the package (the "_macOS" download has one for each kind of Mac).
case "$(uname -m)" in
  arm64|aarch64) purifylog_bundled="./python-arm64/bin/python3.12 ./python-x86_64/bin/python3.12 ./python/bin/python3.12" ;;
  *) purifylog_bundled="./python-x86_64/bin/python3.12 ./python/bin/python3.12" ;;
esac
for purifylog_cmd in $purifylog_bundled python3 python /usr/local/bin/python3 /opt/homebrew/bin/python3 /usr/bin/python3; do
  if command -v "$purifylog_cmd" >/dev/null 2>&1 && "$purifylog_cmd" launch.py --diagnose >/dev/null 2>&1; then
    exec "$purifylog_cmd" launch.py "$@"
  fi
done
echo "Python 3.8 or newer is required. Set PURIFYLOG_PYTHON to an existing interpreter. Nothing is installed."
if [ "$(uname)" = "Darwin" ]; then
  echo ""
  echo "On a Mac: open the Terminal app and type  python3  then press Enter."
  echo "If macOS offers to install the 'command line developer tools', accept: they include Python."
  echo "Then double-click START_PURIFYLOG_MAC.command again."
fi
exit 1
