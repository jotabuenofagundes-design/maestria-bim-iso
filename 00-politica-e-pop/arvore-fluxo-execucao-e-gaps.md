# Árvore de Fluxo de Execução do Agente v2.2 (Horizontal & Vertical) — Com Gate de Memorial Descritivo, Gestão de Projetos e Validação Obrigatória de Gaps em Todas as Etapas

**Projeto:** Hospital Escola Veterinário — UEG Câmpus São Luís de Montes Belos (SLMB)
**Processos SEI:** `202400020004447` (Hospital Veterinário — 15 disciplinas) & `202600020007295` (Muro/Gradil/Drenagem/Implantação)
**Responsável Técnico (RT):** `JOSEJANE BUENO FAGUNDES` — `ENGENHEIRO CIVIL` — `CREA-GO 17852/D-GO` (`RNP 1008914959`)
**Base Normativa:** `ISO 21502:2020 (Gestão de Projetos / PMBOK)`, `ISO 5457`, `ISO 7200`, `ISO 3098-1:2015`, `ISO 128-1/2/3`, `ISO 129-1`, `ISO 5455`, `ISO 19650`, `ISO 16739-1:2024 (IFC 4.3)`, `ABNT NBR 16752:2020`, `NBR 16861:2020`, `NBR 17006:2021`, `NBR 17068:2022`, `NBR 6492:2021`, `NBR 16636`.

---

## 1. Topo Obrigatório do Fluxo — Identificação do Projeto, Memorial Descritivo (ISO) & Gestão de Projetos

> **Regra de Início (Gate 0 — ISO 21502 / PMBOK / NBR 16636):** Nenhum projeto pode ser iniciado, padronizado ou auditado sem (a) **Nome do Projeto** e (b) **Memorial Descritivo** estruturado conforme padrão normativo ISO. Se o usuário declarar que **não existe Memorial Descritivo**, o agente **aciona obrigatoriamente o Formulário Normativo ISO de Iniciação de Projeto** abaixo antes de liberar a Fase 1.

### Formulário Normativo ISO de Iniciação de Projeto & Memorial Descritivo (quando inexistente)

| Bloco (ISO 21502 / NBR 16636) | Campos Obrigatórios para Iniciar o Projeto | Exemplo Normativo ISO (Preenchido — SLMB/UEG) |
|---|---|---|
| **1. Identificação & TAP** | Nome do Projeto, Instituição/Cliente, Localização, Processo/Contrato, Etapa e Status (`EP/AP/PB/PE/LO`) | Hospital Escola Veterinário SLMB — UEG/GEINFRA — São Luís de Montes Belos/GO — SEI `202400020004447` / `202600020007295` — Status `LO` |
| **2. Responsabilidade Técnica** | RT, Título Profissional, CREA/CAU, RNP, ART/RRT | `JOSEJANE BUENO FAGUNDES` — Engenheiro Civil — `CREA-GO 17852/D-GO` (`RNP 1008914959`) + 12 ARTs/RRTs + CERCON |
| **3. Escopo & EAP (WBS)** | Tipologia, área construída/terreno, disciplinas contratadas (ARQ + todos os complementares) | 15 disciplinas: `TOPO`, `SOND`, `ARQ/IMPL`, `EST-Concreto`, `EST-Metálica`, `HID/DRE`, `PPCI`, `HVAC`, `ELE`, `ILU`, `CAB`, `GAS`, `SPDA`, `PAV`, `MURO/GRADIL` |
| **4. Premissas, Restrições & Normas** | Normas ISO/ABNT vigentes, softwares CAD/BIM, unidades, especificações de materiais e desempenho | `NBR 16752:2020`, `NBR 16861:2020`, `NBR 6492:2021`, `ISO 19650`, `ISO 16739-1`, verificação estrutural **EdiLabs** (`OK-02`) |
| **5. Stakeholders & Aprovadores** | Contratante, Fiscalização, Projetistas por disciplina, Órgãos aprovadores (Prefeitura, CBMGO, Concessionárias) | UEG/GEINFRA, Câmpus SLMB, CBMGO (CERCON), Concessionárias locais |
| **6. Cronograma, Riscos & Critérios de Aceitação (`LO`)** | Marcos de revisão (`RF.00 → RF.XX`), matriz de riscos/gaps e critério de liberação (`0 Gaps Bloqueantes` em todas as disciplinas) | Revisões em pasta `Atual` (`RF.00 → RF.13`) + `0 Gaps Críticos` em cada gate por disciplina |

---

## 2. Árvore Horizontal — Fluxo Macro com Gate de Validação de Gaps em Todas as Etapas (`Left → Right`)

```mermaid
flowchart LR
    T0["TOPO: Nome do Projeto +<br/>Memorial Descritivo (ISO)<br/>Gestao ISO 21502 / PMBOK"]
    G0{"GATE 0:<br/>Memorial OK +<br/>0 Gaps?"}
    FORM["Formulario ISO de<br/>Memorial e TAP"]

    F1["FASE 1: Gate Carimbo &<br/>Escopo Multidisciplinar<br/>Instituicao + RT/CREA/ART"]
    G1{"GATE 1:<br/>0 Gaps<br/>Carimbo/Escopo?"}

    F2["FASE 2: Ingestao de TODAS<br/>as Disciplinas (SLMB)<br/>Drive + OneDrive + GitHub"]
    G2{"GATE 2:<br/>0 Gaps<br/>Completude?"}

    F3["FASE 3: Padronizacao ISO<br/>Layouts + Page Setup/Aba<br/>Notas ISO 3098 + Quadros"]
    G3{"GATE 3:<br/>0 Gaps<br/>ISO/ABNT?"}

    F4["FASE 4: Modelo 3D Completo<br/>Familias + Disciplinas IFC<br/>Clash Detection 3D"]
    G4{"GATE 4:<br/>0 Gaps<br/>BIM/Clash?"}

    F5["FASE 5: Publicacao LO<br/>Pasta Atual (RF.00->RF.XX)<br/>Manifesto + GitHub + LO"]

    T0 --> G0
    G0 -- "Nao" --> FORM --> G0
    G0 -- "Sim" --> F1 --> G1
    G1 -- "Gap Aberto" --> F1
    G1 -- "Validado" --> F2 --> G2
    G2 -- "Gap Aberto" --> F2
    G2 -- "Validado" --> F3 --> G3
    G3 -- "Gap Aberto" --> F3
    G3 -- "Validado" --> F4 --> G4
    G4 -- "Gap Aberto" --> F4
    G4 -- "Validado" --> F5
```

---

## 3. Árvore Vertical — Hierarquia Completa com Validação Bloqueante de Gaps por Disciplina e Etapa (`Top → Down`)

```mermaid
flowchart TD
    TOP(["TOPO: NOME DO PROJETO + MEMORIAL DESCRITIVO (ISO)"]) --> QMEM{"Existe Memorial Descritivo<br/>aprovado para o projeto?"}
    QMEM -- "Nao" --> FMEM["Abrir Formulario Normativo ISO (ISO 21502 / PMBOK)<br/>TAP + Escopo/EAP + Normas + RT/CREA + Riscos + Criterios LO"]
    FMEM --> V0{"GATE 0: Gaps de Iniciacao/Memorial = 0?"}
    QMEM -- "Sim" --> V0
    V0 -- "Nao (Bloquear)" --> FMEM
    V0 -- "Sim (Aprovado)" --> F1["FASE 1: Carimbo Institucional + Dados RT/CREA/ART<br/>Ex.: UEG/GEINFRA | Josejane Bueno Fagundes | CREA-GO 17852/D-GO"]

    F1 --> V1{"GATE 1: Gaps de Carimbo/RT/ART = 0?"}
    V1 -- "Nao (Corrigir)" --> F1
    V1 -- "Sim (Aprovado)" --> F2["FASE 2: Triagem Integral das 15 Disciplinas (Pasta SLMB)"]

    F2 --> D1["TOPO + SOND<br/>Planialtimetrico + SPT + ARTs"]
    F2 --> D2["ARQ + IMPL + PAV<br/>Pranchas 01-26 + RRT + Calcadas"]
    F2 --> D3["EST Concreto + Metalica + Muro<br/>EdiLabs OK-02 + ARTs + Pranchas"]
    F2 --> D4["HID + DRE + GAS<br/>Predial + Drenagem + Gases + ARTs"]
    F2 --> D5["ELE + ILU + SPDA + CAB<br/>Eletrico + Postes + SPDA + Dados + ARTs"]
    F2 --> D6["PPCI + HVAC<br/>CERCON + Incendio + Climatizacao + ARTs"]

    D1 --> V2{"GATE 2: Gaps de Completude em TODAS as Disciplinas = 0?"}
    D2 --> V2
    D3 --> V2
    D4 --> V2
    D5 --> V2
    D6 --> V2
    V2 -- "Nao (Retornar Disciplina com Gap)" --> F2
    V2 -- "Sim (Todas Validadas)" --> F3["FASE 3: Padronizacao CAD/Plotagem ISO/ABNT"]

    F3 --> C1["ISO 5457 / NBR 16752<br/>AutoLISP Page Setup por Aba 1:1 + CTB"]
    F3 --> C2["ISO 3098 / NBR 16861<br/>Alturas 1.8-20mm + EXTMIN/EXTMAX"]
    F3 --> C3["ISO 7200 / NBR 6492<br/>Carimbo 180mm + Quadros + Remover Tarja NAO LO"]

    C1 --> V3{"GATE 3: Gaps de Layout/Notas/Page Setup = 0?"}
    C2 --> V3
    C3 --> V3
    V3 -- "Nao (Auto-Corrigir DXF/LISP)" --> F3
    V3 -- "Sim (Aprovado)" --> F4["FASE 4: Consolidacao 3D BIM (RF.13) + Clash Detection"]

    F4 --> B1["Criar Familias IFC (Ifc*Type) +<br/>Sistemas/Disciplinas (IFCSYSTEM) + Psets"]
    F4 --> B2["Aplicar Cores por Disciplina +<br/>Rodar Clash Detection 3D (Python)"]
    F4 --> B3["Validar no Visualizador 3D Local +<br/>3dviewer.net (Mapa Anotado)"]

    B1 --> V4{"GATE 4: Gaps de Familias/Disciplinas/Clash 3D = 0?"}
    B2 --> V4
    B3 --> V4
    V4 -- "Nao (Corrigir Modelo 3D)" --> F4
    V4 -- "Sim (Modelo 3D Validado)" --> F5["FASE 5: Governanca ISO 19650 e Publicacao"]

    F5 --> P1["Pasta Atual: RF.00 -> RF.13 +<br/>MANIFESTO_ATUAL.json (SHA-256)"]
    F5 --> P2["GitHub: Skill v2.2 + Prompt +<br/>AutoLISP + CTB + Clash + Viewer 3D"]
    F5 --> P3(["EMISSAO LO: Pasta 01 - LIBERADO PARA OBRA"])
```

---

## 4. Matriz Atualizada de Gaps (Ondas 1, 2 e 3 — Status Após Execução)

| ID | Onda | Gap | Status Atual | Evidência / Resolução Aplicada |
|---|---|---|---|---|
| **GAP-01** | Onda 1 | Localização de todas as disciplinas SLMB | 🟢 **RESOLVIDO (Inventário Drive)** | Todas as **15 disciplinas** (TOPO, SOND, IMPL, ARQ, EST-Concreto, EST-Metálica, HID, PPCI+CERCON, HVAC, ELE, ILU, CAB, GAS, SPDA, PAV + 26 pranchas finais assinadas) localizadas em `05_UEG_SAO_LUIS_DOS_MONTES_BELOS` e mapeadas no `RF.13` e `MANIFESTO_ATUAL.json`. |
| **GAP-02** | Onda 1 | Acesso ao OneDrive (`Josejane – Pessoal`) | 🟡 **AGUARDANDO TOKEN** | Plugin `office_onedrive_cli.py` pronto; basta salvar `MS_GRAPH_TOKEN` no cofre para espelhar `Atual` no OneDrive. |
| **GAP-03** | Onda 2 | Pipeline `DWG ↔ DXF` / conversão | 🟢 **IMPLEMENTADO (Script)** | Helper `cad/dwg_dxf_converter.py` criado no GitHub com suporte a ODA File Converter / LibreDWG / auditoria DXF ISO. |
| **GAP-04** | Onda 1 | Preenchimento legal RT/CREA + ARTs + Tarja LO | 🟢 **RESOLVIDO (Carimbo RT)** | Extraído da carteira oficial CREA-GO: `JOSEJANE BUENO FAGUNDES — ENGENHEIRO CIVIL — CREA-GO 17852/D-GO — RNP 1008914959` + 12 ARTs/RRTs + CERCON + `EdiLabs OK-02`, aplicados nos DXFs `LO`, no `RF.13` e no script AutoLISP. |
| **GAP-05** | Onda 2 | `Page Setup` por aba automatizado | 🟢 **RESOLVIDO (AutoLISP)** | Criado `cad/UEG_PageSetup_ISO_PorAba.lsp` (comando `UEG_ISO_LO`) que ajusta `PAGESETUP` aba por aba (`ISO full bleed A0–A4`, `1:1`), textos ISO 3098 e carimbo RT. |
| **GAP-06** | Onda 2 | Famílias, Disciplinas e PropertySets no IFC | 🟢 **RESOLVIDO (`RF.13`)** | Criado `RF.13_SLMB_COMPLETO_FAMILIAS_DISCIPLINAS_LO.ifc` com **11 Famílias (`Ifc*Type`)**, **15 Sistemas/Disciplinas (`IFCSYSTEM`)**, `Pset_UEG_LO_Disciplina` e 6 materiais coloridos. *(Upgrade de schema para IFC4X3_ADD2 nativo requer `ifcopenshell` em ambiente com pip/internet ou exportação Revit/Blender.)* |
| **GAP-07** | Onda 2 | Clash Detection 3D automático | 🟢 **RESOLVIDO (Python)** | Criado `scripts/clash_detection_3d.py` e executado sobre o `RF.13` (1.000 elementos), gerando `relatorio_clash_3d_rf13.json` com pares de interferência real por disciplina. |
| **GAP-08** | Onda 2 | Tabela de Penas `UEG_ISO128.ctb` e Layers | 🟢 **RESOLVIDO (Spec + LISP)** | Especificação completa `cad/UEG_ISO128_CTB_Spec.json` (relação $1:\sqrt{2}$, 0,13 a 1,00 mm) integrada ao AutoLISP. |
| **GAP-09** | Onda 3 | Visualizador 3D local (sem depender do `3dviewer.net`) | 🟢 **RESOLVIDO (HTML 3D)** | Criado `visualizador_3d_auditoria_slmb.html` interativo com as 1.000 geometrias/caixas reais do `RF.13`, filtros por disciplina/família e destaque de Clashes 3D. |
| **GAP-10** | Onda 3 | Persistência da `.skill` v2.2 | 🟢 **VERSIONADO GITHUB** | `skills/padronizacao-pranchas-iso/SKILL.md` (v2.2) e `prompts/pranchas-iso-master-prompt.md` (v2.2) versionados no GitHub. |
| **GAP-11** | Onda 3 | Manifesto automático `RF.00 → RF.13` | 🟢 **RESOLVIDO (`MANIFESTO`)** | Gerado `MANIFESTO_ATUAL.json` com hashes SHA-256, rastreabilidade ISO 19650, RT/CREA e mapa das 15 disciplinas SLMB. |
