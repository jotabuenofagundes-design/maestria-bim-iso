# Política de Projetos MaestrIA & Procedimento Operacional Padrão (POP) de Projeto BIM

**Código do Documento:** `MAESTRIA-POL-POP-BIM-001` | **Revisão:** `v2.2` | **Data:** `14/12/2026`
**Responsável Técnico (RT):** `JOSEJANE BUENO FAGUNDES` — Engenheiro Civil — `CREA-GO 17852/D-GO` (`RNP 1008914959`)
**Conformidade Normativa:** `ISO 21502:2020`, `ISO 19650-1/2:2018`, `ISO 16739-1:2024 (IFC 4.3)`, `ISO 5457`, `ISO 7200`, `ISO 3098-1:2015`, `ISO 128-1/2/3`, `ISO 129-1:2018`, `ISO 5455`, `ABNT NBR 16752:2020`, `NBR 16861:2020`, `NBR 17006:2021`, `NBR 17068:2022`, `NBR 6492:2021`, `NBR 16636`.

---

## PARTE I — POLÍTICA DE PROJETOS MaestrIA

### 1. Propósito e Abrangência
Esta Política estabelece as diretrizes obrigatórias de governança, gestão, modelagem BIM, documentação gráfica, auditoria técnica e liberação para obra (**`LO`**) para todos os projetos de arquitetura, engenharia e infraestrutura conduzidos sob a metodologia **MaestrIA** (obras públicas como **UEG / GEINFRA** e empreendimentos privados).

### 2. Princípios Inegociáveis da Política MaestrIA
1. **Iniciação por Memorial Descritivo (Gate 0 — ISO 21502 / PMBOK):** Nenhum desenho, modelo 3D ou orçamento pode ser iniciado sem **Nome Oficial do Projeto** e **Memorial Descritivo** estruturado. Na ausência do documento, o preenchimento do **Formulário Normativo ISO (TAP + EAP/WBS + Normas + RT + Riscos)** é obrigatório.
2. **Stage-Gate Bloqueante de Gaps em Todas as Etapas e Disciplinas:** Nenhuma fase (`Gates 0 a 5`) avança com **Gap bloqueante aberto** em qualquer uma das disciplinas do projeto completo (`ARQ`, `TOPO`, `SOND`, `EST`, `HID/DRE`, `PPCI`, `HVAC`, `ELE`, `ILU`, `CAB`, `GAS`, `SPDA`, `PAV`, `CER`).
3. **Modelo Completo Federado & Semântica IFC (ISO 16739-1 / ISO 19650):** É proibida a emissão `LO` de modelos com elementos genéricos (`IfcBuildingElementProxy`) sem famílias (`Ifc*Type`), sem sistemas disciplinares (`IFCSYSTEM`), sem diferenciação de materiais ou com **Clashes Críticos > 0**.
4. **Rigor Gráfico ISO/ABNT Vigente:** Ficam expressamente proibidas normas revogadas (`NBR 10068`, `NBR 10582`, `NBR 13142`, `NBR 8402/8403`, `NBR 10126`, `NBR 6492:1994`). Toda prancha deve cumprir `NBR 16752:2020` (margens 20/10 mm, quadro 0,70 mm, carimbo 180 mm, dobra A4), `NBR 16861:2020` (alturas ISO 3098 `1,8–20 mm` e penas `0,13–1,00 mm`) e **`Page Setup` individualizado `1:1` em cada aba** (proibido `Fit to paper`).
5. **Rastreabilidade e Ambiente Comum de Dados — CDE (ISO 19650):**
   - Estados formais: `WIP` (Trabalho em Progresso) → `SHARED` (Coordenação/Compatibilização) → `PUBLISHED` (Pasta `Atual`, sequência crescente `RF.00 → RF.XX` com `MANIFESTO_ATUAL.json` SHA-256) → **`LO` (Liberado para Obra)** na pasta `01 - LIBERADO PARA OBRA`.
   - Sigla **`LO`** reservada exclusivamente para *Liberado para Obra* (usar `PLANTA_LOC` ou `IMPL` para Localização).
6. **Segurança e Credenciais:** Senhas e tokens de nuvem (Google Drive, OneDrive/Microsoft Graph, GitHub) nunca são gravados em código ou chat — utilizam exclusivamente OAuth oficial ou cofre de segredos (`MS_GRAPH_TOKEN`).

---

## PARTE II — PROCEDIMENTO OPERACIONAL PADRÃO (POP) DE PROJETO BIM

| Etapa / Gate | Entrada Obrigatória | Execução Operacional (POP) | Entregável & Critério de Saída (Gate) |
|---|---|---|---|
| **Etapa 0 (Gate 0)** | Demanda do Cliente / Órgão | Definir Nome do Projeto, verificar existência do **Memorial Descritivo** (ou preencher Formulário ISO 21502/PMBOK), EAP das disciplinas e cronograma. | Memorial ISO aprovado + `0 Gaps` de iniciação. |
| **Etapa 1 (Gate 1)** | Memorial + Dados Institucionais | Definir Instituição do Carimbo (ex.: `UEG / GEINFRA`), Processo SEI, RT + CREA/CAU + RNP + ARTs/RRTs e softwares/unidades. | Carimbo ISO 7200 validado + `0 Gaps` legais. |
| **Etapa 2 (Gate 2)** | Base `TOPO` + `SOND` + `ARQ` | Modelagem disciplinar nativa com famílias (`Ifc*Type`), níveis (`IfcBuildingStorey`) e sistemas (`IFCSYSTEM`) em todas as disciplinas contratadas. | Matriz de Completude 100% (`16/16` disciplinas). |
| **Etapa 3 (Gate 3)** | Pranchas CAD/BIM (`Layout`) | Aplicar `UEG_PageSetup_ISO_PorAba.lsp` (`Page Setup` `1:1` por aba `ISO full bleed`), `UEG_ISO128.ctb`, alturas `ISO 3098`, `AUDIT`/`EXTMIN-EXTMAX` e quadros normativos (`NBR 6492:2021`). | DXFs/PDFs 100% conformes + `0` tarjas `NAO LIBERADO`. |
| **Etapa 4 (Gate 4)** | Modelo IFC Federado (`RF.XX`) | Executar `clash_detection_3d.py` (unidades SI em metros, tolerância `20 mm`), modelar aberturas/luvas `IFCOPENINGELEMENT` (`NBR 6118`/`10844`), corrigir conflitos e validar em 3D. | **`0` Clashes Críticos** + `0` Clashes Altos + Mapa 3D. |
| **Etapa 5 (Gate 5)** | Pacote Validado (`fluxo_validacao_iso_lo.py`) | Rodar o validador automatizado (`6/6 Gates`), atualizar `MANIFESTO_ATUAL.json` (SHA-256), publicar na pasta `Atual` (`RF.XX`), GitHub (`maestria-bim-iso`) e promover para `01 - LIBERADO PARA OBRA`. | `APROVADO_LO_0_GAPS_BLOQUEANTES` (6/6 Gates). |

---

## PARTE III — PROGRAMAS UTILIZADOS NO FLUXO BIM (PAGOS vs. 100% GRATUITOS) COM PRINTS

> É **100% possível executar um projeto BIM completo, normativo ISO/ABNT e com Clash Detection 3D gastando R$ 0 em licenças** utilizando a trilha **Open Source / Gratuita** abaixo.

### Matriz Comparativa de Software por Etapa

| Etapa do POP BIM | Alternativa Comercial (Paga) | Alternativa **100% GRATUITA** Recomendada | Papel no Fluxo MaestrIA |
|---|---|---|---|
| **1. Modelagem BIM & Famílias IFC** | Autodesk Revit / Graphisoft Archicad | **FreeCAD (BIM Workbench)** & **Blender + Bonsai BIM (ex-BlenderBIM)** | Criação de paredes, vigas, pilares, drenagem, famílias `Ifc*Type`, `IFCSYSTEM`, aberturas `IFCOPENINGELEMENT` e exportação nativa `IFC2X3 / IFC4 / IFC 4.3`. |
| **2. CAD 2D, Pranchas A0–A4 & Plotagem ISO** | Autodesk AutoCAD / Civil 3D | **LibreCAD** / **QCAD Community** / **NanoCAD Free** | Edição de `.dxf`, margens `20/10 mm`, carimbo `180 mm`, alturas `ISO 3098`, layers `ISO 128-2` e plotagem `1:1` em PDF vetorial. |
| **3. Visualização 3D & Coordenação IFC** | Autodesk Navisworks / Solibri Office | **Online 3D Viewer (`3dviewer.net`)** + **BIMvision Free** + **Visualizador 3D Local MaestrIA (HTML)** | Inspeção 3D instantânea no navegador sem instalar nada, medição, árvore de malhas/disciplinas e foco em aberturas/clashes. |
| **4. Clash Detection & Validação Stage-Gate** | Navisworks Manage / Solibri Model Checker | **Python 3 + Scripts MaestrIA** (`clash_detection_3d.py`, `corrigir_hid_clashes_ifc.py`, `fluxo_validacao_iso_lo.py`) | Auditoria 100% automatizada de clashes 3D (metros), DXF ISO 3098, `EXTMIN/EXTMAX` e emissão do selo `6/6 Gates`. |
| **5. Verificação Estrutural** | TQS / AltoQi Eberick / CYPECAD | **EdiLabs** (verificação) + **Ftool** (pórticos 2D gratuito) + **FreeCAD FEM** | Conferência de esforços, armações (`OK-02`) e detalhamento conforme `NBR 6118`. |
| **6. Conversão DWG ↔ DXF** | AutoCAD | **ODA File Converter (Gratuito)** / **LibreDWG** | Conversão em lote de `.dwg` para `.dxf` ASCII editável pelo pipeline Python/LibreCAD. |
| **7. Memorial, Orçamento & CDE/Versionamento** | MS Office / Autodesk Construction Cloud | **LibreOffice** / **Google Docs & Sheets** + **Google Drive** + **GitHub** | Memorial ISO, orçamento SINAPI/GOINFRA, pasta `Atual` (`RF.00 → RF.XX`) e controle de versão Git. |

---

### Prints Visuais dos Programas Gratuitos do Fluxo BIM MaestrIA

#### 1. FreeCAD 1.0 — BIM Workbench *(100% Gratuito / Open Source — Modelagem BIM, Famílias & Metadados ISO 16739)*
![FreeCAD BIM Workbench mostrando modelo 3D por disciplina e metadados IFC ISO 16739](prints/print_freecad_bim_iso.jpg)

#### 2. Blender + Bonsai BIM *(100% Gratuito / Open Source — Coordenação IFC Nativa, Sistemas `IfcSystem` e Clash Analysis)*
![Blender com Bonsai BIM mostrando coordenação IFC multidisciplinar e 0 Clashes Críticos](prints/print_blender_bonsai_bim.jpg)

#### 3. QCAD Community / LibreCAD *(100% Gratuito — Prancha A0 `1189 × 841 mm`, Carimbo `UEG | GEINFRA` e Layers ISO 128-2)*
![QCAD / LibreCAD aberto com prancha A0 ISO 5457 e carimbo UEG GEINFRA](prints/print_librecad_prancha_a0_iso.jpg)

#### 4. Online 3D Viewer (`https://3dviewer.net/index.html`) *(100% Gratuito — Print Real do Modelo SLMB Carregado)*
![Print real do Online 3D Viewer exibindo o modelo IFC do Hospital Veterinário SLMB](prints/print_3dviewer_slmb_real.png)

---

### Fluxo Recomendado 100% Gratuito (Custo Zero de Licença)
1. **Modelar/Federar 3D:** `FreeCAD BIM` ou `Blender + Bonsai BIM` (exportação direta em `.ifc` sem perda de semântica);
2. **Converter `.dwg` de terceiros:** `ODA File Converter` (gratuito) → `.dxf`;
3. **Finalizar Pranchas 2D ISO & PDF:** `QCAD Community` / `LibreCAD` + `cad/dwg_dxf_converter.py`;
4. **Auditar Clashes 3D & Stage-Gates:** `python3 scripts/fluxo_validacao_iso_lo.py` (gratuito, open source);
5. **Visualizar & Apresentar:** `https://3dviewer.net/index.html` + `fluxo-interativo-validacao-iso-lo.html` + `visualizador_3d_auditoria_slmb.html`;
6. **Publicar & Versionar (CDE):** `Google Drive` (`Atual` + `01 - LIBERADO PARA OBRA`) + `GitHub` (`maestria-bim-iso`).
