#!/usr/bin/env bash
# Duplo clique no macOS Finder para instalar o MaestrIA em todas as IAs nativas + abrir pasta de IAs Web
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$SCRIPT_DIR/install_mac_nativo.sh"
if [ "$(uname)" = "Darwin" ]; then
  open "$HOME/Documents/MaestrIA-Skills-Prompts/web-ias" || true
  open "https://jotabuenofagundes-design.github.io/maestria-bim-iso/#instalar-ias" || true
fi
echo ""
read -n 1 -s -r -p "Pressione qualquer tecla para fechar..."
echo ""
