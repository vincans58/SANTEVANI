#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
runtime="${AURUM_RUNTIME:-$PWD/.runtime}"
mkdir -p "$runtime"
# Funciona en macOS, Windows (Git Bash o WSL) y Linux. Ya no requiere swiftc.
if ! python3 -c "import segno, stripe, cryptography" 2>/dev/null; then
  echo "Falta una dependencia. Instálala con: python3 -m pip install -r requirements.txt" >&2
  exit 1
fi
exec python3 servidor.py "$runtime" "${1:-8770}"
