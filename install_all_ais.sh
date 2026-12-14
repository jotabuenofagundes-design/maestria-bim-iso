#!/usr/bin/env bash
# ==============================================================================
# install_all_ais.sh — Instalador Universal MaestrIA para Todas as IAs
# Instala as habilidades e prompts padronizacao-pranchas-iso (v2.2) e
# desenho-tecnico-3d nos diretórios de:
#   - Meta Muse           (~/.config/muse/skills/)
#   - Agents / Codex CLI  (~/.agents/skills/)
#   - Antigravity / Gemini (~/.gemini/skills/)
#   - Claude Code         (~/.claude/skills/)
#   - Cursor / Copilot    (~/.cursor/skills/)
# ==============================================================================
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGETS=(
  "$HOME/.config/muse/skills"
  "$HOME/.agents/skills"
  "$HOME/.gemini/skills"
  "$HOME/.claude/skills"
  "$HOME/.cursor/skills"
)

SKILLS=(
  "padronizacao-pranchas-iso"
  "desenho-tecnico-3d"
)

echo "=== INSTALANDO HABILIDADES MaestrIA BIM/ISO v2.2 EM TODAS AS IAs ==="
for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
  for sk in "${SKILLS[@]}"; do
    if [ -d "$ROOT_DIR/01-skills-e-prompts/$sk" ]; then
      rm -rf "$target/$sk"
      cp -r "$ROOT_DIR/01-skills-e-prompts/$sk" "$target/$sk"
      echo "  [OK] $sk -> $target/$sk"
    fi
  done
  cp "$ROOT_DIR/01-skills-e-prompts/pranchas-iso-master-prompt.md" "$target/pranchas-iso-master-prompt.md"
done
echo "=== CONCLUIDO: Instalado em Meta Muse, Agents/Codex, Antigravity/Gemini, Claude Code e Cursor ==="
