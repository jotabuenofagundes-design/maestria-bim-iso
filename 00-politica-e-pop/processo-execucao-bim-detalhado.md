# Processo Detalhado de Execução BIM — Metodologia MaestrIA (Stage-Gate ISO/ABNT)

**Referência Estrutural:** Fluxo Vertical Stage-Gate (Topo: Projeto + Memorial ISO → Fases 1 a 5 com Gates Bloqueantes de Gaps `0 a 4` → Emissão `LO`)
**Projeto Piloto Validado:** Hospital Escola Veterinário — UEG Câmpus São Luís de Montes Belos (SLMB) | **RF.14 (`0` Clashes Críticos | `6/6` Gates)**
**Responsável Técnico (RT):** `JOSEJANE BUENO FAGUNDES` — Engenheiro Civil — `CREA-GO 17852/D-GO` (`RNP 1008914959`)
**Normas Regentes:** `ISO 21502:2020`, `ISO 19650-1/2:2018`, `ISO 16739-1:2024 (IFC 4.3)`, `ISO 5457`, `ISO 7200`, `ISO 3098-1:2015`, `ISO 128-1/2/3`, `ISO 129-1:2018`, `ABNT NBR 16752:2020`, `NBR 16861:2020`, `NBR 17006:2021`, `NBR 17068:2022`, `NBR 6492:2021`, `NBR 16636`, `NBR 6118`, `NBR 10844`.

---

## 1. Fluxograma Mestre Vertical Detalhado de Execução BIM (Fiel à Estrutura Stage-Gate)

```mermaid
flowchart TD
    TOP(["TOPO: NOME DO PROJETO + MEMORIAL DESCRITIVO (ISO)<br/>BEP/PEB + Termo de Abertura + Requisitos EIR/AIR (ISO 19650)"]) --> Q0{"Existe Memorial Descritivo<br/>aprovado para o projeto?"}

    Q0 -- "Nao" --> F0["Abrir Formulario Normativo ISO 21502 / PMBOK<br/>TAP + Escopo/EAP (16 Disciplinas) + Normas +<br/>RT/CREA + Riscos + Matriz LOD/LOI + Criterios LO"]
    F0 --> G0{"GATE 0: Gaps de Iniciacao /<br/>Memorial / BEP = 0?"}
    Q0 -- "Sim" --> G0
    G0 -- "Nao (Bloquear)" --> F0

    G0 -- "Sim (Aprovado)" --> F1["FASE 1: Setup BIM, Carimbo Institucional e Dados Legais<br/>Origem Compartilhada SIRGAS 2000 + Niveis IfcBuildingStorey +<br/>Carimbo 180mm UEG/GEINFRA + RT CREA-GO 17852/D-GO + ARTs/RRTs"]
    F1 --> G1{"GATE 1: Gaps de Setup BIM /<br/>Carimbo / RT / ART = 0?"}
    G1 -- "Nao (Corrigir Setup)" --> F1

    G1 -- "Sim (Aprovado)" --> F2["FASE 2: Modelagem & Triagem Integral das 16 Disciplinas BIM (CDE: WIP -> SHARED)<br/>LOD 300/350 | Exportacao Nativa + IFC + Memoriais + ARTs/RRTs"]

    F2 --> D1["1. TOPO + SOND<br/>MDT Georreferenciado + SPT<br/>IfcSite + Cotas SIRGAS + ARTs"]
    F2 --> D2["2. ARQ + IMPL + PAV<br/>Pranchas 01-26 + RRT + NBR 9050<br/>IfcWall/IfcSlab/IfcDoor + Calcadas"]
    F2 --> D3["3. EST Concreto + Metalica + Muro<br/>EdiLabs OK-02 + NBR 6118 + ARTs<br/>IfcBeam/IfcColumn/IfcFooting/IfcPile"]
    F2 --> D4["4. HID + DRE + GAS<br/>Predial + Drenagem Externa + Gases<br/>IfcFlowSegment + Caixas + ARTs"]
    F2 --> D5["5. ELE + ILU + SPDA + CAB<br/>45 Postes LED + Unifilares + SPDA<br/>DISC_ILU/ELE/SPDA/CAB + ARTs"]
    F2 --> D6["6. PPCI + HVAC<br/>CERCON CBMGO + Rotas + Climatiz.<br/>DISC_PPCI/HVAC + Memoriais + ARTs"]

    D1 --> G2{"GATE 2: Gaps de Completude e<br/>LOD em TODAS as 16 Disciplinas = 0?"}
    D2 --> G2
    D3 --> G2
    D4 --> G2
    D5 --> G2
    D6 --> G2
    G2 -- "Nao (Retornar Disciplina com Gap)" --> F2

    G2 -- "Sim (Todas Validadas)" --> F3["FASE 3: Extracao 2D, Pranchas e Padronizacao CAD/Plotagem ISO/ABNT"]
    F3 --> C1["ISO 5457 / NBR 16752:2020<br/>Folhas A0-A4, Margens 20/10mm,<br/>AutoLISP Page Setup/Aba 1:1 + CTB"]
    F3 --> C2["ISO 3098 / NBR 16861:2020<br/>Notas 1.8-20mm, Penas 0.13-1.00mm,<br/>Layers ISO 128-2 + EXTMIN/EXTMAX"]
    F3 --> C3["ISO 7200 / NBR 6492:2021<br/>Carimbo 180mm + Quadros Tecnicos +<br/>PLANTA_LOC + Remover Tarja NAO LO"]

    C1 --> G3{"GATE 3: Gaps de Layout / Notas /<br/>Page Setup / Carimbo = 0?"}
    C2 --> G3
    C3 --> G3
    G3 -- "Nao (Auto-Corrigir DXF/LISP)" --> F3

    G3 -- "Sim (Aprovado)" --> F4["FASE 4: Federacao 3D BIM (RF.14), Familias IFC e Clash Detection 3D"]
    F4 --> B1["Estrutura Semantica ISO 16739<br/>11 Familias Ifc*Type + 16 IFCSYSTEM +<br/>Pset_UEG_LO_Governanca + 7 Cores"]
    F4 --> B2["Clash Detection 3D v2.0 (SI: metros)<br/>Deteccao EST/FUN/ILU/ARQ x HID +<br/>58 Aberturas/Luvas IFCOPENINGELEMENT"]
    F4 --> B3["Auditoria Visual 3D & Quantitativos<br/>3dviewer.net + Viewer 3D Local WebGL +<br/>FreeCAD/Bonsai + SINAPI/GOINFRA"]

    B1 --> G4{"GATE 4: Gaps de Familias /<br/>Disciplinas / Clash 3D = 0?"}
    B2 --> G4
    B3 --> G4
    G4 -- "Nao (Executar corrigir_hid_clashes_ifc.py)" --> F4

    G4 -- "Sim (0 Clashes Criticos)" --> F5["FASE 5: Governanca ISO 19650 (CDE: PUBLISHED -> LO) e Publicacao"]
    F5 --> P1["Pasta Atual (Google Drive / OneDrive)<br/>Sequencia RF.00 -> RF.14 +<br/>MANIFESTO_ATUAL.json (SHA-256)"]
    F5 --> P2["GitHub MaestrIA + Todas as IAs<br/>Skill v2.2 + AutoLISP + Scripts Python +<br/>HTML Interativo + Pages + E-mail RT"]
    F5 --> P3(["EMISSAO LO: Pasta 01 - LIBERADO PARA OBRA<br/>6/6 Gates Aprovados | RT CREA-GO 17852/D-GO"])
```

---

## 2. Detalhamento Operacional Fase a Fase (Microetapas BIM, Softwares, IAs e Critérios de Gate)

### TOPO & GATE 0 — Iniciação, Memorial Descritivo ISO e Plano de Execução BIM (BEP / PEB)
| Microetapa | Execução Técnica Detalhada | Software (Pago / **Gratuito**) | IA MaestrIA | Critério de Saída (Gate 0) |
|---|---|---|---|---|
| **0.1 Definição do Empreendimento** | Registrar Nome Oficial, Instituição, Local, Processos SEI (`202400020004447` / `202600020007295`) e escopo macro. | MS Word / **LibreOffice / Google Docs** | `Claude / ChatGPT` | Nome e escopo documentados. |
| **0.2 Verificação do Memorial ISO** | Checar existência de Memorial Descritivo aprovado; se ausente, preencher Formulário Normativo `ISO 21502 / PMBOK` (TAP, EAP das 16 disciplinas, normas, premissas, riscos e critérios `LO`). | **Formulário HTML MaestrIA** | `Claude / ChatGPT` | Memorial baseline validado (`0 Gaps`). |
| **0.3 Plano de Execução BIM (BEP)** | Definir matriz LOD/LOI (`LOD 300–400`), regras CDE (`WIP → SHARED → PUBLISHED → LO`), nomenclatura `ISO 19650` (`[OBRA]-[DISC]-[ETAPA]-[PRANCHA]-[REV]`) e versionamento `RF.00 → RF.XX`. | **Markdown / GitHub / Drive** | `Antigravity` | BEP aprovado + `fluxo_validacao_iso_lo.py` Gate 0 `PASS`. |

### FASE 1 & GATE 1 — Setup BIM, Georreferenciamento, Carimbo e Dados Legais
| Microetapa | Execução Técnica Detalhada | Software (Pago / **Gratuito**) | IA MaestrIA | Critério de Saída (Gate 1) |
|---|---|---|---|---|
| **1.1 Origem Compartilhada & Níveis** | Fixar Ponto Base do Projeto (`SIRGAS 2000`), Norte Verdadeiro/Projeto, unidades SI (`mm` no IFC/Layout, `m` no Model/Clash) e pavimentos `IfcBuildingStorey`. | Revit / **FreeCAD BIM / Blender+Bonsai** | `Antigravity` | Todas as disciplinas sobre a mesma origem `(0,0,0)`. |
| **1.2 Carimbo Institucional ISO 7200** | Configurar bloco de carimbo de **180 mm** (`UEG | GEINFRA`) com campos obrigatórios: RT (`JOSEJANE BUENO FAGUNDES`), Título (`ENGENHEIRO CIVIL`), `CREA-GO 17852/D-GO`, `RNP 1008914959`, SEI, escala, folha `XX/YY` e revisões. | AutoCAD / **QCAD / LibreCAD** | `Antigravity` | Carimbo 100% preenchido, zero campos vazios. |
| **1.3 Vínculo Legal (ART/RRT/CERCON)** | Conferir ARTs/RRTs de todas as disciplinas, CERCON CBMGO e validação estrutural **EdiLabs (`OK-02`)**. | **Google Drive / PDF** | `Antigravity` | 12 ARTs/RRTs + CERCON + `EdiLabs OK-02` vinculados. |

### FASE 2 & GATE 2 — Modelagem Disciplinar BIM e Matriz LOD/LOI das 16 Disciplinas
| Grupo | Disciplinas | Classes IFC Obrigatórias (`ISO 16739`) | Sistema IFC & Cor RGB | LOD Alvo (`LO`) | Software (Pago / **Gratuito**) |
|---|---|---|---|---|---|
| **1. Base** | `TOPO` (01) + `SOND` (04) | `IfcSite`, `IfcGeographicElement`, `IfcBorehole` | `DISC_TOPO`, `DISC_SOND` | LOD 300 | Civil 3D / **QGIS + FreeCAD** |
| **2. Arq/Pav** | `IMPL` (02) + `ARQ` (03) + `PAV` (15) | `IfcWall`, `IfcSlab`, `IfcRoof`, `IfcDoor`, `IfcWindow`, `IfcSpace` | `DISC_ARQ` (Bege), `DISC_PAV` (Cinza/Ocre) | LOD 350 | Revit / **FreeCAD BIM / Bonsai** |
| **3. Estrutura** | `EST-C` (05) + `EST-M` (06) + `FUN` + `CER` (16) | `IfcBeam`, `IfcColumn`, `IfcFooting`, `IfcPile`, `IfcMember`, `IfcRailing` | `DISC_EST` (Azul), `DISC_FUN` (Azul Esc.), `DISC_CER` (Verde) | LOD 350–400 | TQS/Revit / **EdiLabs + FreeCAD** |
| **4. Hidráulica** | `HID/DRE` (07) + `GAS` (13) | `IfcFlowSegment`, `IfcPipeSegment`, `IfcDistributionChamberElement` | `DISC_HID` (Ciano), `DISC_GAS` | LOD 350 | QiBuilder/Revit / **FreeCAD BIM** |
| **5. Elétrica** | `ELE` (10) + `ILU` (11) + `SPDA` (14) + `CAB` (12) | `IfcColumn` (Postes LED), `IfcCableCarrierSegment`, `IfcLightFixture` | `DISC_ILU` (Ouro), `DISC_ELE/SPDA/CAB` | LOD 350 | QiBuilder/Revit / **FreeCAD / Bonsai** |
| **6. Incêndio/AC** | `PPCI` (08) + `HVAC` (09) | `IfcFireSuppressionTerminal`, `IfcDuctSegment`, `IfcAirTerminal` | `DISC_PPCI`, `DISC_HVAC` | LOD 350 | Revit MEP / **FreeCAD / Bonsai** |

- **Critério do Gate 2:** `16/16` disciplinas presentes, modeladas na origem comum, com ARTs/RRTs e memoriais vinculados (`0` disciplinas ausentes). Se qualquer disciplina apresentar Gap, retorna **exclusivamente** ao bloco da disciplina pendente antes de liberar a Fase 3.

### FASE 3 & GATE 3 — Extração de Pranchas 2D, `Page Setup` por Aba e Padronização CAD ISO/ABNT
1. **Pranchas e Margens (`ISO 5457` / `ABNT NBR 16752:2020`):** formatos A0 (`1189 × 841 mm`) a A4 (`210 × 297 mm`), margens universais **20 mm esquerda / 10 mm demais**, quadro contínuo **0,70 mm**, 4 marcas de centro, malha de 50 mm e marcas de dobramento para A4 com carimbo visível.
2. **Automação de `Page Setup` por Aba (`02-automacao-cad/UEG_PageSetup_ISO_PorAba.lsp`):** comando `UEG_ISO_LO` percorre **cada aba de layout**, detecta o formato da folha, configura papel `ISO full bleed` exato em **`1:1`** (proibindo `Fit to paper`), vincula `UEG_ISO128.ctb` (`0,13` a `1,00 mm`, relação $1:\sqrt{2}$) e executa `AUDIT` + `ZOOM Extents` (eliminando `EXTMIN`/`EXTMAX` em `±1e20`).
3. **Escrita, Quadros & Emissão `LO` (`ISO 3098` / `NBR 16861:2020` / `NBR 6492:2021`):** 100% dos textos na série `1,8 | 2,5 | 3,5 | 5,0 | 7,0 | 10,0 | 14,0 | 20,0 mm`, quadros de áreas/esquadrias/acabamentos/cargas obrigatórios, renomeação anti-ambiguidade (`PLANTA_LOC` em vez de `PLANTA_LO`) e remoção formal da tarja `NAO LIBERADO PARA OBRA`.
- **IA MaestrIA:** `Codex CLI` + `Antigravity` (`dwg_dxf_converter.py`).
- **Critério do Gate 3:** `0` textos fora ISO 3098, `0` abas com `Page Setup` incompatível, `0` DXFs com `EXTMIN/EXTMAX` corrompidos e `0` tarjas de estudo.

### FASE 4 & GATE 4 — Federação 3D BIM (`RF.14`), Famílias IFC e Clash Detection 3D
1. **Semântica BIM & Famílias (`ISO 16739-1`):** cada objeto tipado em classe IFC real e vinculado via `IFCRELDEFINESBYTYPE` às **11 Famílias (`IfcWallType`, `IfcBeamType`, `IfcColumnType`, `IfcSlabType`, `IfcRailingType`, `IfcDoorStyle`, `IfcMemberType`, etc.)**, agrupado nos **16 Sistemas (`IFCSYSTEM`)**, enriquecido com `Pset_UEG_LO_Governanca` (RT, CREA-GO, SEI, EdiLabs, `LO`) e 7 materiais coloridos por disciplina.
2. **Clash Detection 3D Automático (`03-scripts-bim-clash/clash_detection_3d.py` v2.0):** detecta unidades SI (`mm → m`), verifica interferências rígidas (`EST/FUN/ILU/ARQ/CER × HID`) com tolerância de `20 mm`, separa contatos normais de assentamento `PAV`, e valida aberturas formais **`IFCOPENINGELEMENT` + `IFCRELVOIDSELEMENT` (`NBR 6118` / `NBR 10844`)**.
3. **Resolução Automática & Revisão Visual 3D:** qualquer conflito aciona `corrigir_hid_clashes_ifc.py` (no SLMB: 6 canaletas ajustadas, 2 pedestais de postes +50 mm, 58 aberturas/luvas formais → **`22 → 0` Clashes Críticos**), validado no **`3dviewer.net`**, **Visualizador 3D Local WebGL** e **FreeCAD/Blender+Bonsai**.
- **IA MaestrIA:** `Antigravity` + Python / Blender+Bonsai.
- **Critério do Gate 4:** `critical_clashes == 0`, `high_clashes == 0`, famílias + 16 sistemas + `Pset` + cores verificados.

### FASE 5 — Governança ISO 19650 (CDE), Publicação Multi-Nuvem e Emissão `LO`
1. **Versionamento Crescente (`Atual`):** publicação em `RF.00 → RF.14` com **`MANIFESTO_ATUAL.json`** (hash SHA-256 de cada entregável, matriz das 16 disciplinas e selo `6/6 Gates`).
2. **Distribuição Multi-IA & Repositórios (`Meta Muse` + `Antigravity`):** `install_all_ais.sh` (Muse, Agents/Codex, Antigravity/Gemini, Claude, Cursor) + GitHub (`maestria-bim-iso` + GitHub Pages) + Google Drive (`Atual` + `MaestrIA - Backup`) + OneDrive (`sync_atual_onedrive.py`) + notificação por e-mail ao RT.
3. **Emissão Final `LO`:** promoção do pacote validado (`APROVADO_LO_0_GAPS_BLOQUEANTES`) para **`01 - LIBERADO PARA OBRA`** após conferência final do RT.
