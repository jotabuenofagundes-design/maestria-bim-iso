#!/usr/bin/env bash
# ==============================================================================
# abrir_antigravity_ide.sh — Clona/atualiza tudo no Mac, instala todas as Skills
# nativas e abre o workspace completo + conversa no Antigravity IDE!
# ==============================================================================
set -euo pipefail

BASE_DIR="$HOME/MaestrIA"
mkdir -p "$BASE_DIR"

for repo in maestria-bim-iso site-josejane-fagundes; do
  if [ -d "$BASE_DIR/$repo/.git" ]; then
    echo "[MaestrIA] Atualizando $repo..."
    git -C "$BASE_DIR/$repo" pull --ff-only origin main || true
  else
    echo "[MaestrIA] Clonando $repo..."
    git clone "https://github.com/jotabuenofagundes-design/$repo.git" "$BASE_DIR/$repo"
  fi
done

# Instala todas as Skills & Prompts no Mac nativo + copia handoff
bash "$BASE_DIR/maestria-bim-iso/install_mac_nativo.sh"

WORKSPACE="$BASE_DIR/maestria-bim-iso/07-antigravity-ide-handoff/maestria-bim-iso.code-workspace"
HANDOFF="$BASE_DIR/maestria-bim-iso/07-antigravity-ide-handoff/CONVERSA_COMPLETA_E_ESTADO_ATUAL.md"
PROMPT_FILE="$BASE_DIR/maestria-bim-iso/07-antigravity-ide-handoff/PROMPT_CONTINUAR_NO_ANTIGRAVITY_IDE.md"

# Copia o prompt de retomada direto para o clipboard do Mac (pbcopy)
if command -v pbcopy >/dev/null 2>&1; then
  pbcopy < "$PROMPT_FILE"
  echo "[OK] Prompt de retomada copiado para a área de transferência (Cmd+V no chat do Antigravity IDE)!"
fi

# Abre automaticamente no Antigravity IDE (ou VS Code / Cursor se fallback)
if command -v antigravity >/dev/null 2>&1; then
  antigravity "$WORKSPACE" "$HANDOFF"
elif [ "$(uname)" = "Darwin" ] && [ -d "/Applications/Antigravity.app" ]; then
  open -a "Antigravity" "$WORKSPACE"
  open -a "Antigravity" "$HANDOFF"
elif command -v code >/dev/null 2>&1; then
  code "$WORKSPACE" "$HANDOFF"
else
  echo "[AVISO] Abra manualmente no Antigravity IDE o arquivo: $WORKSPACE"
fi
