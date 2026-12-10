#!/usr/bin/env bash
# Run asc.py in a private virtualenv (PyJWT, cryptography, requests), created on first use.
#   scripts/asc.sh check pl.example.app        (see asc.py --help)
# The venv lives in ${ASC_VENV:-~/.cache/asc-venv}; delete it to start over.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
VENV=${ASC_VENV:-$HOME/.cache/asc-venv}
if [ ! -x "$VENV/bin/python" ] || ! "$VENV/bin/python" -c 'import jwt, cryptography, requests' 2>/dev/null; then
  python3 -m venv "$VENV" >/dev/null
  "$VENV/bin/pip" -q install --disable-pip-version-check pyjwt cryptography requests >/dev/null
fi
exec "$VENV/bin/python" -I "$HERE/asc.py" "$@"
