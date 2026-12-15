#!/usr/bin/env bash
# Duplo clique no macOS Finder para abrir toda a conversa e o desenvolvimento no Antigravity IDE
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$SCRIPT_DIR/abrir_antigravity_ide.sh"
echo ""
read -n 1 -s -r -p "Workspace aberto no Antigravity IDE! Pressione Cmd+V no chat. Pressione qualquer tecla para fechar..."
echo ""
