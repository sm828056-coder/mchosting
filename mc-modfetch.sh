#!/usr/bin/env bash
# Wrapper to call mod_fetch.py
set -euo pipefail

PY=python3
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$SCRIPT_DIR/mod_fetch.py"

if [ ! -f "$SCRIPT" ]; then
  echo "mod_fetch.py not found in $SCRIPT_DIR"
  exit 1
fi

# Forward all args
$PY "$SCRIPT" "$@"
