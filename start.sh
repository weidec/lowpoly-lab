#!/usr/bin/env sh
# LowPoly Lab launcher - needs Python 3.10+ (standard library only).
set -eu
cd "$(dirname "$0")"

if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "LowPoly Lab needs Python 3.10 or newer. Install it and run start.sh again." >&2
  exit 1
fi

exec "$PY" -m lowpolylab.server "$@"
