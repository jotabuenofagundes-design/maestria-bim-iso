#!/usr/bin/env bash
# install_all_ais.sh — Wrapper compatível (chama install_mac_nativo.sh)
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec bash "$ROOT_DIR/install_mac_nativo.sh"
