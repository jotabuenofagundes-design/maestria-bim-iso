# Handoff Completo para Antigravity IDE — Conversa & Projeto MaestrIA BIM/ISO (SLMB / UEG)

> **Data do Snapshot:** 2026-12-15  
> **Responsável Técnico:** `JOSEJANE BUENO FAGUNDES` — Engenheiro Civil — `CREA-GO 17852/D-GO` | `RNP 1008914959`  
> **Projeto Piloto Ativo:** Hospital Escola Veterinário — UEG Câmpus São Luís de Montes Belos (SLMB)  
> **Processos SEI-GO:** `202400020004447` e `202600020007295`  
> **Repositório Principal:** https://github.com/jotabuenofagundes-design/maestria-bim-iso  
> **Repositório Espelho:** https://github.com/jotabuenofagundes-design/site-josejane-fagundes  
> **Portal Web MaestrIA (GitHub Pages):** https://jotabuenofagundes-design.github.io/maestria-bim-iso/

---

## 1. Linha do Tempo Consolidada da Conversa (Tudo o que Foi Solicitado e Entregue)

| Bloco | Pedido do Usuário | Status | Entregáveis Oficiais no Repositório & Drive |
| :--- | :--- | :--- | :--- |
| **1. Skill & Prompt Pranchas ISO** | Criar prompt e `.skill` para plotagem, Page Setup por aba, modelos de pranchas, notas ISO 3098, quadros/detalhamento ISO, carimbo institucional e relatório de inconsistências | ✅ **CONCLUÍDO (v2.3)** | `01-skills-e-prompts/padronizacao-pranchas-iso/SKILL.md`, `skill.yaml`, `prompt-master-maestria-bim-iso-fluxogramas-v2.3.md` |
| **2. Plugins Google Drive & OneDrive/Office** | Conectar contas Google Drive e criar ponte OneDrive/Office com cofre seguro | ✅ **CONCLUÍDO** | `05-plugins-nuvem/google-drive-bridge/`, `05-plugins-nuvem/office-onedrive-bridge/` (`office_onedrive_cli.py`, `sync_atual_onedrive.py`) |
| **3. Pasta `Atual` (`RF.00`→`RF.14`) & Auditoria LO** | Organizar arquivos LO em ordem crescente `RF.00`..`RF.XX`, auditar `DWG/DXF/PDF/IFC` e gerar Relatório de Inconsistências + confirmação EdiLabs OK-02 | ✅ **CONCLUÍDO** | Drive `Atual` (`1EaQwF3lrETIpNE_2EWlWYEcWWFA_uAyn`), `04-projetos/SLMB-UEG/MANIFESTO_ATUAL.json`, `relatorio-inconsistencias-ueg-lo.md` |
| **4. Visualizador 3D (`3dviewer.net` + Local WebGL) & Remediação IFC** | Abrir IFC no `3dviewer.net`, apontar todas as inconsistências no modelo 3D, corrigir todas as 16 disciplinas com famílias e eliminar os **22 clashes críticos HID × EST** | ✅ **CONCLUÍDO (0 Clashes)** | `RF.14_SLMB_COMPLETO_HID_CLASH_FREE_LO.ifc` (Drive `Atual`), `03-scripts-bim-clash/clash_detection_3d.py` (v2.0 SI), `corrigir_hid_clashes_ifc.py`, `04-projetos/SLMB-UEG/visualizador_3d_auditoria_slmb.html` (**58 luvas `IFCOPENINGELEMENT` NBR, 0 clashes críticos**) |
| **5. Automação CAD AutoLISP + CTB + DXF LO** | Gerar script AutoLISP de Page Setup 1:1 por aba, especificação CTB ISO 128-2 e DXFs LO corrigidos com dados do RT | ✅ **CONCLUÍDO** | `02-automacao-cad/UEG_PageSetup_ISO_PorAba.lsp` (`UEG_ISO_LO`), `UEG_ISO128_CTB_Spec.json`, `dwg_dxf_converter.py`, `04-projetos/SLMB-UEG/dxfs-lo/` |
| **6. Motor Stage-Gate (6/6), Memorial ISO, Política MaestrIA & POP BIM** | Colocar Nome do Projeto + Memorial Descritivo ISO no topo, formulário ISO quando inexistente, validar todos os Gaps em todos os Gates, criar Política MaestrIA e POP BIM com prints de softwares gratuitos | ✅ **CONCLUÍDO (6/6 PASS)** | `03-scripts-bim-clash/fluxo_validacao_iso_lo.py` (`APROVADO_LO_0_GAPS_BLOQUEANTES`), `04-projetos/SLMB-UEG/memorial-descritivo-iso-slmb-lo.md`, `00-politica-e-pop/politica-maestria-e-pop-bim.md`, `04-projetos/SLMB-UEG/fluxo-interativo-validacao-iso-lo.html` |
| **7. Fluxo BPMN Walkthrough + Mapa Mental + Render Workflows** | Fluxo com tracejado laranja (executando), azul contínuo (finalizado), vermelho (interrupção/loop) e cinza (pendente) + `.drawio` + Render Workflows Passo 1 local | ✅ **PASSO 1 VALIDADO** | `00-politica-e-pop/fluxo-bpmn-walkthrough-maestria.html`, `fluxo-execucao-maestria-bim.drawio`, `06-render-workflows/` (`main.py`, `render.yaml`, run local `trn-dcg5bn09ibfivgqrcj8g` com `ctx.sleep("5s")`) |
| **8. Normas ISO Oficiais de Fluxogramas Aplicadas ao Fluxo BIM** | Pesquisar últimas versões vigentes **ISO 5807:1985** (conf. 2019) e **ISO/IEC 19510:2013 / OMG BPMN 2.0.2** (conf. 2022), criar catálogo SVG completo (35 símbolos/balões/tarefas) em HTML e aplicar ao fluxo detalhado BIM + `.drawio` | ✅ **CONCLUÍDO** | `00-politica-e-pop/guia-iso-fluxogramas-e-fluxo-bim.html`, `processo-execucao-bim-detalhado.html`, `processo-execucao-bim-detalhado.drawio`, `01-skills-e-prompts/fluxogramas-iso-bpmn/` |
| **9. Função/Aba no MaestrIA + Instalação IAs Web, Mac Nativo & Antigravity IDE** | Integrar como aba/função nativa no portal MaestrIA, empacotar para todas as IAs Web, criar instalador Mac nativo e enviar conversa + workspace para Antigravity IDE | ✅ **CONCLUÍDO** | `index.html` (MaestrIA Studio com 7 Abas), `01-skills-e-prompts/web-ias/`, `install_mac_nativo.sh`, `Instalar_MaestrIA_Mac.command`, `07-antigravity-ide-handoff/` |

---

## 2. Itens Em Desenvolvimento / Próximos Passos Opcionais no Antigravity IDE

1. **Render Workflows — Passo 2 (Deploy em Nuvem):**
   - Pasta pronta: `06-render-workflows/` (`main.py`, `requirements.txt`, `render.yaml`).
   - Ação no Antigravity IDE: configurar `RENDER_API_KEY` (ou `render login`), fazer deploy do serviço Workflow no Render Dashboard e executar task remota de validação Stage-Gate LO.
2. **Espelhamento OneDrive (GAP-02):**
   - Script pronto: `05-plugins-nuvem/office-onedrive-bridge/sync_atual_onedrive.py`.
   - Ação no Antigravity IDE: exportar `MS_GRAPH_TOKEN` no cofre/ambiente e rodar `python3 05-plugins-nuvem/office-onedrive-bridge/sync_atual_onedrive.py`.
3. **Renovação do Token do Conector MCP Render (`antigravity-meta-muse-mcp.onrender.com`):**
   - O endpoint `/health` está ativo (`200 OK`, `antigravity-muse-bridge v1.1.0`), mas `/mcp` retornou `401 Unauthorized` com o token atual salvo na nuvem. Conferir a variável `ANTIGRAVITY_MCP_TOKEN` no painel do Render ao reconectar ChatGPT Web / Claude Web.

---

## 3. IDs Oficiais no Google Drive (Referência Rápida)

- **Pasta `Atual` (`RF.00`→`RF.14`):** `1EaQwF3lrETIpNE_2EWlWYEcWWFA_uAyn` — https://drive.google.com/drive/folders/1EaQwF3lrETIpNE_2EWlWYEcWWFA_uAyn
- **Pasta `MaestrIA - Backup prompt e habilidades`:** `1oWgFlXSY7jnKpZqXs0tJtqmp4M9OHTCt` — https://drive.google.com/drive/folders/1oWgFlXSY7jnKpZqXs0tJtqmp4M9OHTCt
- **Pasta Projeto `SLMB` (origem disciplinas):** `1jQ0cOSdWh4utowQNrAv9N3LoKXRYZi-k`

---

## 4. Como Abrir Tudo Agora no Antigravity IDE (Mac Nativo)

Execute no Terminal do Mac (ou dê duplo clique em `07-antigravity-ide-handoff/Abrir_no_Antigravity_IDE_Mac.command`):

```bash
curl -fsSL https://raw.githubusercontent.com/jotabuenofagundes-design/maestria-bim-iso/main/07-antigravity-ide-handoff/abrir_antigravity_ide.sh | bash
```

Em seguida, no chat do **Antigravity IDE**, cole o conteúdo de `07-antigravity-ide-handoff/PROMPT_CONTINUAR_NO_ANTIGRAVITY_IDE.md`.
