#!/usr/bin/env bash
# ==============================================================================
# install_mac_nativo.sh — Instalador Oficial MaestrIA para macOS Nativo (e Linux)
# Instala TODAS as Skills (v2.3) + Prompt Master em:
#   1. Antigravity IDE / Gemini CLI  (~/.gemini/skills, ~/.gemini/antigravity/skills, ~/.agents/skills)
#   2. Meta Muse (MaestrIA)          (~/.config/muse/skills + ~/.antigravity-muse-bridge/handoffs)
#   3. Claude Code & Claude Desktop  (~/.claude/skills, ~/.claude/commands, ~/Library/Application Support/Claude/skills)
#   4. OpenAI Codex CLI              (~/.codex/skills)
#   5. Cursor IDE                    (~/.cursor/skills, ~/.cursor/rules/maestria-iso-bim.mdc)
#   6. Windsurf IDE                  (~/.codeium/windsurf/memories)
#   7. GitHub Copilot / VS Code      (~/.copilot/skills, ~/Library/Application Support/Code/User/prompts)
#   8. Ollama (se instalado no Mac)  (modelo maestria-iso-bim)
#   9. Pasta rápida no Finder        (~/Documents/MaestrIA-Skills-Prompts — pacotes prontos para IAs Web)
# ==============================================================================
set -euo pipefail

REPO_URL="https://github.com/jotabuenofagundes-design/maestria-bim-iso.git"
DEFAULT_BASE="$HOME/MaestrIA"
REPO_DIR="$DEFAULT_BASE/maestria-bim-iso"

# Se executado dentro do próprio repositório clonado, usa o diretório atual (compatível com Bash 3.2 do macOS + curl | bash)
SCRIPT_DIR=""
if [ -n "${BASH_SOURCE+x}" ] && [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd || true)"
fi
if [ -n "$SCRIPT_DIR" ] && [ -d "$SCRIPT_DIR/01-skills-e-prompts" ]; then
  REPO_DIR="$SCRIPT_DIR"
else
  mkdir -p "$DEFAULT_BASE"
  if [ -d "$REPO_DIR/.git" ]; then
    echo "[MaestrIA] Atualizando repositório em $REPO_DIR..."
    git -C "$REPO_DIR" pull --ff-only origin main || true
  else
    echo "[MaestrIA] Clonando repositório oficial em $REPO_DIR..."
    git clone "$REPO_URL" "$REPO_DIR"
  fi
fi

SRC_SKILLS="$REPO_DIR/01-skills-e-prompts"
MASTER_PROMPT="$SRC_SKILLS/prompt-master-maestria-bim-iso-fluxogramas-v2.3.md"
SKILLS=("padronizacao-pranchas-iso" "fluxogramas-iso-bpmn" "desenho-tecnico-3d")

TARGETS=(
  "$HOME/.gemini/skills"
  "$HOME/.gemini/antigravity/skills"
  "$HOME/.agents/skills"
  "$HOME/.config/muse/skills"
  "$HOME/.claude/skills"
  "$HOME/.codex/skills"
  "$HOME/.cursor/skills"
  "$HOME/.copilot/skills"
)

if [ "$(uname)" = "Darwin" ]; then
  TARGETS+=(
    "$HOME/Library/Application Support/Claude/skills"
  )
fi

echo "=================================================================="
echo "  INSTALANDO MaestrIA BIM/ISO + FLUXOGRAMAS ISO v2.3 ($(uname))"
echo "=================================================================="

for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
  for sk in "${SKILLS[@]}"; do
    if [ -d "$SRC_SKILLS/$sk" ]; then
      rm -rf "$target/$sk"
      cp -R "$SRC_SKILLS/$sk" "$target/$sk"
    fi
  done
  cp "$MASTER_PROMPT" "$target/prompt-master-maestria-v2.3.md"
  echo "  [OK] Skills + Prompt v2.3 instalados em: $target"
done

# Claude Code slash command (/maestria-iso)
mkdir -p "$HOME/.claude/commands"
cp "$MASTER_PROMPT" "$HOME/.claude/commands/maestria-iso.md"
echo "  [OK] Slash command /maestria-iso instalado em ~/.claude/commands/"

# Cursor global rule (.mdc)
mkdir -p "$HOME/.cursor/rules"
cp "$REPO_DIR/.cursor/rules/maestria-bim-iso.mdc" "$HOME/.cursor/rules/maestria-bim-iso.mdc" 2>/dev/null || cp "$MASTER_PROMPT" "$HOME/.cursor/rules/maestria-bim-iso.mdc"
echo "  [OK] Regra global Cursor instalada em ~/.cursor/rules/maestria-bim-iso.mdc"

# Windsurf global memory
mkdir -p "$HOME/.codeium/windsurf/memories"
cp "$MASTER_PROMPT" "$HOME/.codeium/windsurf/memories/maestria-iso-bim.md"
echo "  [OK] Memória global Windsurf instalada"

# VS Code / GitHub Copilot custom instructions (macOS & Linux)
if [ "$(uname)" = "Darwin" ]; then
  VSCODE_PROMPTS="$HOME/Library/Application Support/Code/User/prompts"
else
  VSCODE_PROMPTS="$HOME/.config/Code/User/prompts"
fi
mkdir -p "$VSCODE_PROMPTS"
cp "$MASTER_PROMPT" "$VSCODE_PROMPTS/maestria-iso-bim.instructions.md"
echo "  [OK] VS Code / Copilot instructions instalado em: $VSCODE_PROMPTS"

# Antigravity <-> Meta Muse Handoff Bridge
mkdir -p "$HOME/.antigravity-muse-bridge/handoffs"
if [ -d "$REPO_DIR/07-antigravity-ide-handoff" ]; then
  cp "$REPO_DIR/07-antigravity-ide-handoff/CONVERSA_COMPLETA_E_ESTADO_ATUAL.md" "$HOME/.antigravity-muse-bridge/handoffs/"
  cp "$REPO_DIR/07-antigravity-ide-handoff/PROMPT_CONTINUAR_NO_ANTIGRAVITY_IDE.md" "$HOME/.antigravity-muse-bridge/handoffs/"
  echo "  [OK] Handoff completo copiado para ~/.antigravity-muse-bridge/handoffs/"
fi

# Pasta rápida macOS Finder / Documentos com pacotes prontos para todas as IAs Web
DOC_DIR="$HOME/Documents/MaestrIA-Skills-Prompts"
mkdir -p "$DOC_DIR"
cp -R "$SRC_SKILLS/." "$DOC_DIR/"
echo "  [OK] Pacotes para IAs Web copiados para: $DOC_DIR"

# Ollama (se disponível localmente no Mac)
if command -v ollama >/dev/null 2>&1 && [ -f "$SRC_SKILLS/Modelfile.maestria-iso-bim" ]; then
  echo "  [Ollama] Detectado! Para criar o perfil local execute:"
  echo "           ollama create maestria-iso-bim -f \"$SRC_SKILLS/Modelfile.maestria-iso-bim\""
fi

echo ""
echo "=================================================================="
echo "  INSTALAÇÃO CONCLUÍDA COM SUCESSO!"
echo "  • Portal Web MaestrIA: https://jotabuenofagundes-design.github.io/maestria-bim-iso/"
echo "  • Pacotes IAs Web:     $DOC_DIR/web-ias/"
echo "  • Workspace Antigravity IDE: $REPO_DIR/07-antigravity-ide-handoff/maestria-bim-iso.code-workspace"
echo "=================================================================="
