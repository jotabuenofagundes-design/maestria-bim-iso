# MaestrIA — Plataforma de Governança BIM, Padronização ISO/ABNT e Auditoria LO

Repositório organizado contendo a **Política de Projetos MaestrIA**, o **POP de Projeto BIM (com trilha 100% gratuita e prints)**, **Skills/Prompts Universais v2.2**, **Automação CAD/AutoLISP**, **Motor Python de Clash Detection 3D & Validação Stage-Gate (6/6 Gates)** e o pacote validado **SLMB / UEG (`RF.14` — `0` Clashes Críticos — `LO`)**.

## Estrutura Ordenada do Repositório

- **`00-politica-e-pop/`** — Política de Projetos MaestrIA, POP BIM (com prints de FreeCAD BIM, Blender+Bonsai, QCAD/LibreCAD e Online 3D Viewer) e Árvore Horizontal/Vertical v2.2.
- **`01-skills-e-prompts/`** — Habilidade `.skill` (`padronizacao-pranchas-iso/SKILL.md`), skill 3D (`desenho-tecnico-3d`) e `pranchas-iso-master-prompt.md` (compatível com qualquer IA).
- **`02-automacao-cad/`** — AutoLISP `UEG_PageSetup_ISO_PorAba.lsp` (comando `UEG_ISO_LO`), `UEG_ISO128_CTB_Spec.json` e `dwg_dxf_converter.py`.
- **`03-scripts-bim-clash/`** — `clash_detection_3d.py` (v2.0 SI metros + luvas NBR), `corrigir_hid_clashes_ifc.py` (`RF.13 → RF.14`), `fluxo_validacao_iso_lo.py` (`Gates 0 a 5`) `converter_ifc_motor_clash.py` (converte e federa IFCs para o formato que o motor lê), `auditoria_ifcclash_bonsai.py` (auditoria Bonsai/IfcClash pela geometria exata), `gerar_bcf_clash.py` (pendências BCF 2.1) e `exportar_glb_disciplinas.py` (visualização `.glb` por disciplina).
- **`04-projetos/SLMB-UEG/`** — Memorial Descritivo ISO atualizado, Relatório Consolidado, **HTML Interativo de Validação (`fluxo-interativo-validacao-iso-lo.html`)**, **Visualizador 3D Local (`visualizador_3d_auditoria_slmb.html`)**, `MANIFESTO_ATUAL.json`, `relatorio_clash_3d_rf14.json`, `validacao_fluxo_gates_lo.json` e DXFs `LO`.
- **`05-plugins-nuvem/`** — Plugins `google-drive-bridge` e `office-onedrive-bridge` (incluindo `sync_atual_onedrive.py` via `$MS_GRAPH_TOKEN`).

- **`08-programas-acca/`** — Integração dos programas **ACCA Software** (Edificius, Edificius-CAD, EdiLus-BRASIL, ACCAProxy, usBIM, usBIM.resolver e usBIM.codesign) ao fluxo Stage-Gate: catálogo `programas-acca.json`, guia de exportação IFC e coordenação BCF e o verificador `verificar_ifc_acca.py` (pré-verificação de IFC antes do clash e do usBIM).

## Responsável Técnico (RT)
**JOSEJANE BUENO FAGUNDES** — Engenheiro Civil — **CREA-GO 17852/D-GO** (`RNP 1008914959`)
**Resultado da Validação Automatizada (`RF.14`):** `APROVADO_LO_0_GAPS_BLOQUEANTES (6/6 Gates | 0 Clashes Críticos | 58 Aberturas/Luvas NBR)`


## Skill Bonsai BIM

A skill [Bonsai BIM](01-skills-e-prompts/bonsai-bim/README.md) reúne orientações em português para autoria IFC no Blender, coordenação, documentação, gestão e revisões com Git. O arquivo [SKILL.md](01-skills-e-prompts/bonsai-bim/SKILL.md) pode ser carregado em agentes compatíveis. A pasta inclui referências e um índice da documentação oficial.
