#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
# Recorrido con pedidos ficticios y su propia base local, sin servicios externos.
unset AURUM_STRIPE_WEBHOOK_SECRET AURUM_STRIPE_CLI AURUM_OWNER_KEY AURUM_WALLET_CONFIG
export AURUM_DEMO_RECORRIDO=1
export AURUM_RUNTIME="${AURUM_RUNTIME_RECORRIDO:-$PWD/.runtime-recorrido}"
exec ./iniciar.sh "${1:-8772}"
