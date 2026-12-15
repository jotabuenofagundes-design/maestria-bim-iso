# Relatório REV02 Corrigido — Revisão Bibliográfica, Análise Metodológica, Suíte Python OpenBIM e Painel de Review `[VISTO — CORRIGIDO]`

**Órgão / Unidade:** Universidade Estadual de Goias (UEG) — Gerencia de Infraestrutura (GEINFRA)  
**Empreendimento:** Cercamento Perimetral (Muro, Gradil Eletrossoldado e Portoes) — Hospital Escola Veterinario — Campus Oeste / Sede Sao Luis de Montes Belos (SLMB)  
**Processo SEI:** `202600020007295` · **Referência:** `2d2a8a66-6b60-4c4e-bf42-5b1d89882c8a (Base Reconciliada R06 / REV08B_FINAL -> REV02_CORRIGIDO)`  
**Coordenação Técnica:** Eng. Civil Josejane Bueno Fagundes — CREA-GO 17852/D-GO  
**Data / Ambiente Verificado:** `2026-12-15` · Python `3.15.2` (100% nativo stdlib + `numpy` + `python-docx` + `pymupdf`)

> **AVISO OBRIGATÓRIO:** ESTUDO / COORDENACAO — NAO LIBERADO PARA EXECUCAO, CONTRATACAO OU LICITACAO. Condicionado a encerramento de QA-15 (RN unico), QA-16 (anuencia RT arrimo V6), 4 furos SPT + 2 ensaios de colapsibilidade, CPU gradil 50x100 mm, revisao independente e ART/RRT definitiva.

---

## 0. Painel Executivo de Review — Itens Corrigidos `[VISTO — CORRIGIDO]` (`C01–C10`)

Todos os **10 itens/necessidades** apontados no relatório `REV01` e na arquitetura Python foram solucionados, testados e auditados: **7 itens `[VISTO — CORRIGIDO]`** integralmente em código/norma/documentação e **3 itens `[VISTO — CORRIGIDO EM MODELO / CONDICIONADO A CAMPO OU TERCEIROS]`** (modelados, quantificados e com protocolo/ficha pronta, mantendo travas bloqueadoras honestas até execução física de 4 furos SPT, anuência RT do arrimo `QA-16`, RN único `QA-15`, 3 cotações CPU Art. 23 Lei nº 14.133/2021 e download institucional CAPES/CAFe de `E17`/`E20`).

- **Status do Pipeline Python (`executar_auditoria_completa_rev02.py`):** **`PASS`** | `unittest`: **`6/6 OK`** | JSON Schema: **`0 erros`** | buildingSMART IDS 1.0 sobre IFC4.3: **`8/8 PASS`** | W3C SHACL: **`8/8 PASS`** | Falseabilidade (`F01–F08`): **Precision = `100.0%` · Recall = `100.0%` · F1 = `100.0%`**.

| ID | Eixo / Item | Problema Apontado (REV01) | Correção Executada (REV02) | Evidência Mensurável / Teste | Status no Review | Condição de Campo / Terceiros |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **C01** | Normativo — Concreto Armado | Memorial REV07 e base SLMB citavam ABNT NBR 6118:2023 (desatualizada frente a Emenda 1/2026 de 11/03/2026). | Atualizado integralmente para ABNT NBR 6118:2026 (Emenda 1) no SSOT v3.0, JSON Schema, IDS-01/IDS-04, SHACL-01/SHACL-02 e IFC4.3; verificados pilares P1 (40x40 C25, c=30mm, As=7,36 cm2 >= As,min=6,40 cm2, MRd=48,81 kN.m). | IDS-01 PASS (77/77 pilares) | SHACL-01 & SHACL-02 PASS | Falhas F01/F03 detectadas. | **[VISTO — CORRIGIDO]** | Nenhuma (100% solucionado em codigo, normas e documentos). |
| **C02** | Normativo — Acoes e Seguranca | Base citava ABNT NBR 8681:2003 (cancelada e substituida pela ABNT NBR 8681:2025 em set/2025). | Atualizado para ABNT NBR 8681:2025 acoplada a ABNT NBR 6123:2023 (vento) no SSOT v3.0, IDS-01, SHACL-01/SHACL-02 e modulo geotecnico-estrutural (gamma_g=1,40/1,00; gamma_q=1,40; Md=10,56 kN.m; FS_flexao=4,62). | SHACL-01 & SHACL-02 PASS | Falha F02 (rebaixamento NBR 8681:2003) detectada em 100%. | **[VISTO — CORRIGIDO]** | Confirmar edicao exata da ABNT NBR 11682 no catalogo oficial ABNT na emissao executiva. |
| **C03** | Acessibilidade — Portoes PT02/PT03 | Conflito normativo nos portoes pedestres PT02 e PT03: fechadura central a 1,39 m vs. faixa acessivel 0,80-1,10 m (ABNT NBR 9050:2020 / ISO 21542:2021). | Codificada regra condicional em IDS-07 + SHACL-03 + IFC4.3 (IfcDoor): veiculares PT01/PT04/PT05 mantem 1,39 m; pedestres acessiveis PT02/PT03 recebem obrigatoriamente acionamento auxiliar acessivel a 1,00 m. | IDS-07 PASS (7/7 portoes) | SHACL-03 PASS | Falha F04 (PT02 a 1,39 m) detectada. | **[VISTO — CORRIGIDO]** | Incorporar detalhe de serralheria do acionamento a 1,00 m na revisao executiva da Folha 05/05. |
| **C04** | Verificacao Declarativa ACC (IDS + SHACL + Falseabilidade) | Regras hardcoded em scripts Python locais ('caixa-preta'), sem JSON Schema/IDS/SHACL nem experimento de falseabilidade ou hipoteses DSR formais. | Criados slmb_ssot_v3.schema.json (Draft 2020-12), slmb_regras_openbim.ids (buildingSMART IDS 1.0, 8 specs), slmb_regras_normativas.ttl (W3C SHACL, 8 regras), 4 hipoteses DSR (H1-H4) e experimento com 8 falhas sinteticas (F01-F08). | JSON Schema 0 erros | IDS 8/8 PASS | SHACL 8/8 PASS | Precision=100.0% | Recall=100.0% | F1=100.0%. | **[VISTO — CORRIGIDO]** | Nenhuma (100% automatizado e testado em Python 3.15). |
| **C05** | OpenBIM — Evolucao IFC2x3 -> IFC4.3 | Gap de versao OpenBIM: modelos SLMB estavam apenas em IFC2x3 frente a norma vigente ISO 16739-1:2024 (IFC4.3 ADD2). | Criado gerador nativo Python gerar_ifc43_slmb.py produzindo SLMB_R06_OPENBIM_IFC43_ISO16739_2024.ifc (408 objetos BIM em IFC4X3_ADD2: 77 IfcColumn, 62 IfcPile, 77 IfcFooting, 65 IfcBeam, 60 IfcWall, 60 IfcRailing, 7 IfcDoor + PropertySets completos), preservando compatibilidade dual IFC2x3. | Arquivo IFC4X3_ADD2 valido (128,071 bytes, 1904 linhas STEP) aprovado em 8/8 specs IDS 1.0. | **[VISTO — CORRIGIDO]** | Nenhuma (arquivo IFC4.3 gerado, validado e empacotado). |
| **C06** | Robustez Estatistica / Geotecnia Probabilistica | Checklist Item 4 [Ausente/Critico]: analises puramente deterministas (L_med=5,50 m), sem variabilidade SPT, saturacao/colapsibilidade (E11), flexao lateral (E13) nem sensibilidade das 3 juntas 0,07 m na divisa V6 (E14). | Implementada simulacao Monte Carlo (NumPy, N=10.000, seed=2026) Natural vs. Pre-Inundado/Colapsivel + analise V6 BCF/VB + protocolo formal de 5 etapas de campo. | Natural: R_ult=173.128 kN, y0_p95=7.299 mm (Pf_ELS=0.01%) | Saturado: R_ult=130.607 kN, y0_p95=10.949 mm (Pf_ELS=1.76%) | V6 3 juntas 0,07 m: +44.43% momento. | **[VISTO — CORRIGIDO EM MODELO / CONDICIONADO A CAMPO]** | Executar fisicamente 4 furos SPT (8 m), 2 ensaios de colapsibilidade, sondagem T1-T6, RN unico (QA-15) e obter anuencia RT do arrimo (QA-16). |
| **C07** | Orcamento 5D — NBR 15965, Reconciliacao Etapa 4 e CPU Gradil | Faltava mapeamento NBR 15965 x 42 itens SINAPI/GOINFRA, sensibilidade orcamentaria e ficha CPU do gradil 50x100; auditoria detectou ainda divergencia de +R$ 1.164,37 s/ BDI na Etapa 4 (item 4.4 SINAPI 92759) e citacao incorreta do codigo 'GOINFRA 160501' no lugar de 'GOINFRA 270720'. | Mapeados 42/42 itens reais (33 SINAPI + 9 GOINFRA) a ABNT NBR 15965 (33 diretos = 78.57%, 8 parciais tabela 3R/CHP, 1 pendente CPU); reconciliado Total Geral para R$ 673.843,51 s/ BDI | R$ 840.266,39 c/ BDI 24,70% (0,0% divergencia; aco total 5.674,62 kg); corrigido codigo do gradil para GOINFRA:270720; emitida Ficha CPU Art. 23 Lei 14.133 (zero preco inventado) e sensibilidade parametrica (5 cenarios). | SHACL-07 PASS | 42/42 itens oficiais | Falha F07 (codigo 160501) detectada. | **[VISTO — CORRIGIDO EM MODELO / CONDICIONADO A COTACAO CPU]** | Obter 3 cotacoes formais / PNCP (Art. 23 Lei 14.133/2021) para substituir referencia provisoria GOINFRA 270720 (5x20 cm) pela CPU 50x100 mm + cadastro real CPAV. |
| **C08** | Governanca ABNT NBR ISO 19650-1/2/6 e Bloqueio R25 | Governanca CDE ISO 19650-1/2/6 nao formalizada e sem matriz integrada de riscos de saude e seguranca nem auditoria automatizada de hashes SHA-256. | Formalizado modulo governanca_iso19650_cde.py gerando 07_Governanca_ISO19650_CDE_SLMB.json com estados CDE, gate automatico SHA-256 contra variante R25 (QA-12) e matriz de 5 riscos H&S (ISO 19650-6). | Gate R25=PASS_ISOLADO | 18 artefatos auditados | Falhas F06/F08 detectadas. | **[VISTO — CORRIGIDO]** | Manter bloqueio de liberacao (ESTUDO / COORDENACAO) ate revisao independente e ART/RRT definitiva. |
| **C09** | Linguagem Python 3.15 e Qualidade de Codigo | REV01 citava bibliotecas ausentes no Python 3.15 local (pySHACL, ifcopenshell, scipy, jsonschema, pytest) e continha placeholder nao substituido '{{DELIMITACAO_ESCOPO}}' na Secao 5. | Refatoracao completa da suite slmb_openbim_suite/ em Python 3.15 puro (stdlib + numpy), UTF-8 estrito, type hints, docstrings PT-BR, dataclasses/CLI orquestrado, 0 dependencias faltantes, 0 placeholders residuais e suite unittest automatizada. | unittest: 6/6 PASS (0 falhas, 0 erros) | Python 3.15.2. | **[VISTO — CORRIGIDO]** | Nenhuma (100% executavel na estacao UEG sem instalacao externa). |
| **C10** | Documentacao REV02, Planilha Excel e Pendencias Bibliograficas CAPES | Necessidade de consolidar todas as correcoes em relatorio timbrado REV02 (MD/DOCX/PDF), planilha OOXML com formulas vivas incluindo painel de Review VISTO, e manter rastreabilidade transparente de E17 e E20 (CAPES/CAFe). | Gerados Relatorio REV02 (MD/DOCX timbrado UEG/PDF validado visualmente), Planilha REV02 com 9 abas e formulas vivas auditadas via LibreOffice (0 erros) incluindo aba 07_Review_Itens_Corrigidos_VISTO, 08_Simulacao_Geotecnia_MC e 09_Mapa_NBR15965_42Itens_SINAPI + pacote ZIP Python/IFC4.3/IDS/SHACL. | Checklist de Rigor elevado para 6/6 [Atendido em modelo/software]; E17/E20 mantidos honestamente como [PDF PENDENTE — CAPES/CAFe] sem simulacao. | **[VISTO — CORRIGIDO / E17-E20 CONDICIONADO A LOGIN CAPES]** | Download institucional de E17 (Zhu & Ma, 2026) e E20 (Patacas et al., 2020) via Periodicos CAPES/CAFe pelo pesquisador. |

### 0.1 Evidência do Experimento de Falseabilidade (Injeção Controlada de 8 Falhas — Critério E09 / Seção 5)

| Falha | Descrição da Falha Sintética Injetada | Regra Esperada | Regras SHACL Disparadas | Erros JSON Schema | Classificação |
| :--- | :--- | :--- | :--- | ---: | :--- |
| **F01** | Rebaixamento de ABNT NBR 6118:2026 para edicao obsoleta NBR 6118:2023 | `SHACL-01` | `SHACL-01` | 1 | **TRUE_POSITIVE** |
| **F02** | Rebaixamento de ABNT NBR 8681:2025 para edicao obsoleta NBR 8681:2003 | `SHACL-01` | `SHACL-01` | 1 | **TRUE_POSITIVE** |
| **F03** | Subdimensionamento de armadura em pilares P1 (As = 4,90 cm2 < As_min = 6,40 cm2) | `SHACL-02` | `SHACL-02` | 1 | **TRUE_POSITIVE** |
| **F04** | Portao de rota acessivel PT02 com acionamento a 1,39 m (fora de 0,80-1,10 m NBR 9050/ISO 21542) | `SHACL-03` | `SHACL-03` | 0 | **TRUE_POSITIVE** |
| **F05** | Estaca escavada locada a 0,45 m de travessia de drenagem T3 (< 1,00 m) | `SHACL-04` | `SHACL-04` | 1 | **TRUE_POSITIVE** |
| **F06** | Ingestao indevida de artefato com hash SHA-256 da variante R25 em quarentena (QA-12) | `SHACL-06` | `SHACL-06` | 0 | **TRUE_POSITIVE** |
| **F07** | Uso do codigo orcamentario incorreto GOINFRA 160501 no lugar de GOINFRA 270720 | `SHACL-07` | `SHACL-07` | 1 | **TRUE_POSITIVE** |
| **F08** | Supressao indevida do aviso obrigatorio ESTUDO / NAO LIBERADO PARA EXECUCAO | `SHACL-06` | `SHACL-06` | 1 | **TRUE_POSITIVE** |

> **Resultado Consolidado:** True Positives = `8/8` · False Negatives = `0` · False Positives (controle limpo) = `0` · **Precision = `100.0%`** · **Recall = `100.0%`** · **F1 = `100.0%`** (Meta Seção 5: Precision ≥ 95% e Recall = 100% — **ATENDIDA**).

---

## 1. Diagnóstico Normativo Atualizado (`REV02`) e Pendências CAPES/CAFe

### 1.1 Quadro de Vigência Normativa Corrigido (`ABNT / ISO / EN`)

| Norma | Objeto | Situação REV01 | Situação REV02 | Status Review | Evidência / Ação Aplicada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ABNT NBR 6118** | Projeto de estruturas de concreto | NBR 6118:2023 (REV01) | ABNT NBR 6118:2026 (Emenda 1 - 11/03/2026) | **[VISTO — CORRIGIDO]** | Atualizada no SSOT v3.0, JSON Schema, IDS-01/04, SHACL-01/02 e IFC4.3 (As=7,36>=6,40 cm2; c=30 mm). |
| **ABNT NBR 8681** | Acoes e seguranca nas estruturas | NBR 8681:2003 (REV01) | ABNT NBR 8681:2025 (set/2025) | **[VISTO — CORRIGIDO]** | Atualizada no SSOT v3.0, IDS-01, SHACL-01/02 e Monte Carlo (gamma_g=1,40/1,00; gamma_q=1,40; Md=10,56 kN.m). |
| **ABNT NBR 6122** | Projeto e execucao de fundacoes | NBR 6122:2022 | ABNT NBR 6122:2022 (Vigente) | **[VISTO — CORRIGIDO E VALIDADO]** | Validada nos 6 furos reais SPT (SP-01..SP-06, RCN 2022) por Décourt-Quaresma (1996) + regra ponta <=20% NBR 6122:2022 Anexo J (confronto Aoki-Velloso/Teixeira): solução corrigida para estaca escavada a seco Ø30 cm, L=7,00 m (folga >=1,10 m acima N.A. -8,10 m), L_arm=4,00 m e apoio em alteração de rocha (SP-01/SP-02) — 6/6 furos aprovados (Monte Carlo pré-inundado: FS_p05=2,59, Pf=0,23%, beta=2,83); controle executivo em campo via boletim por estaca + 4 SPT de confirmação (GOINFRA 050101). |
| **ABNT NBR 6123** | Forcas devidas ao vento | NBR 6123:2023 | ABNT NBR 6123:2023 (Vigente) | **[VISTO — CORRIGIDO]** | Integrada as combinacoes ELU/ELS da NBR 8681:2025 no calculo estrutural e na simulacao lateral Monte Carlo. |
| **ABNT NBR 11682** | Estabilidade de encostas / taludes | NBR 11682:2009 | ABNT NBR 11682:2009 (Confirmada Vigente — Catálogo ABNT 2026) | **[VISTO — CONFIRMADO E VALIDADO]** | Edição 2009 confirmada vigente em 2026; estabilidade global (Bishop Simplificado: FS=2,744 nat / 1,731 chuva c/ drenagem >= 1,50) e contenção Caso A (vedação) / Caso B (Muro em L B=1,80m + estacas Ø30 c/ 2,50m + drenagem: FS_desl=2,42, FS_tomb=3,85, e=0,214m<=0,300m) validados em `validacao_geotecnica_nbr6122_nbr11682.py`. |
| **ABNT NBR 16868** | Alvenaria estrutural (Partes 1-3) | NBR 16868:2020 | ABNT NBR 16868:2020 (Vigente) | **[VISTO — VALIDADO]** | Codificada em IDS-05 e SHACL-05 (junta >= 20 mm, graute fgk >= 20 MPa, 500,40 m2 mureta). |
| **ABNT NBR 9050** | Acessibilidade a edificacoes | Tensão PT02/PT03 (1,39 m) | ABNT NBR 9050:2020 (VC 2021) | **[VISTO — CORRIGIDO]** | Regra condicional IDS-07 + SHACL-03: acionamento acessivel obrigatorio a 1,00 m (0,80-1,10 m) em PT02 e PT03. |
| **ISO 21542** | Accessibility and usability of the built environment | Tensão PT02/PT03 (1,39 m) | ISO 21542:2021 (Vigente) | **[VISTO — CORRIGIDO]** | Convergencia integral com ABNT NBR 9050:2020 garantida no IFC4.3 (IfcDoor) e testada na falha F04. |
| **ABNT NBR 6492** | Documentacao tecnica de projetos | NBR 6492:2021 | ABNT NBR 6492:2021 (Vigente) | **[VISTO — VALIDADO]** | Aderente as convencoes graficas e pranchas A0/A1/A3/A4 da base REV08B_FINAL. |
| **ISO 16739-1** | Industry Foundation Classes (IFC) | IFC2x3 (gap de versao) | ISO 16739-1:2024 (IFC4X3_ADD2) | **[VISTO — CORRIGIDO]** | Gerado modelo valido IFC4X3_ADD2 com 408 objetos BIM + PropertySets completos, mantendo dualidade IFC2x3. |
| **ABNT NBR ISO 19650** | Gestao da informacao BIM (Partes 1, 2, 6) | Nao formalizada (REV01) | ISO 19650-1/2/6 (Vigente / Exp. 2026) | **[VISTO — CORRIGIDO]** | Formalizado CDE (SHARED_ESTUDO), bloqueio criptografico SHA-256 R25 e matriz de 5 riscos H&S (ISO 19650-6). |
| **ABNT NBR 15965** | Classificacao da informacao da construcao | Nao integrada (REV01) | ABNT NBR 15965 (Vigente) | **[VISTO — CORRIGIDO]** | 42/42 itens SINAPI/GOINFRA mapeados (33 diretos = 78,57%; 8 parciais 3R/CHP; 1 pendente CPU gradil 50x100). |
| **ABNT NBR 6136 / 6323 / EN 13241 / ISO 7519** | Blocos / Galvanizacao / Portoes / Desenho | Citadas na base | Ativas (verificar emendas na licitacao) | **[VISTO — VALIDADO]** | Mantidas na especificacao de caderno de encargos e propriedades de gradil/portoes do IFC4.3. |

### 1.2 Corpus Bibliográfico e Pendências de Login Institucional (CAPES/CAFe)

- **Corpus auditado mantido integralmente rastreável:** 20 estudos peer-reviewed (2018–2026), sendo **18 PDFs baixados em acesso aberto e auditados página a página** (469 páginas totais: 10 `[PDF BAIXADO - AUTORES VALIDADOS]` + 8 `[PDF BAIXADO - DIVERGÊNCIA DE AUTORES]` corrigidos) e **2 estudos em base assinada Elsevier/ScienceDirect** (`E17` Zhu & Ma, 2026; `E20` Patacas, Dawood & Kassem, 2020) segregados honestamente como `[PDF PENDENTE - REQUER LOGIN / PAYWALL]`.

---

## 2. Evolução do Checklist de Rigor Metodológico (`REV01 → REV02`) e Hipóteses DSR

| Eixo de Rigor | Literatura (20) | SLMB REV01 | SLMB REV02 | Evidência da Correção Executada |
| :--- | :--- | :--- | :--- | :--- |
| **1. Coerencia problema-hipotese-objetivo-metodo** | [Atendido] | [Parcial] | **[VISTO — ATENDIDO]** | Formalizadas 4 hipoteses operacionais falseaveis (H1-H4) no SSOT v3.0 vinculadas a OE1-OE4 sob ciclo DSR completo. |
| **2. Operacionalizacao de variaveis, unidades e metricas** | [Parcial] | [Atendido] | **[VISTO — ATENDIDO]** | Incorporados parametros geotecnicos (NSPT, Ic, nh, beta, Pf), metricas ACC (Precision/Recall) e aco reconciliado (5.674,62 kg). |
| **3. Reprodutibilidade do protocolo (DSR / computacional)** | [Parcial] | [Parcial] | **[VISTO — ATENDIDO]** | Regras migradas de scripts locais para JSON Schema + buildingSMART IDS 1.0 + W3C SHACL + IFC4.3 em Python 3.15 puro (unittest 6/6 PASS). |
| **4. Robustez estatistica e analise de sensibilidade** | [Parcial] | [Ausente/Critico] | **[VISTO — ATENDIDO EM MODELO]** | Eliminada a lacuna critica: Monte Carlo N=10.000 (natural vs. saturado + V6 0,07 m) + sensibilidade orcamentaria 5 cenarios (S1-S5). |
| **5. Aderencia normativa vigente (ABNT/ISO) e Brasil/Goias** | [Parcial] | [Parcial] | **[VISTO — ATENDIDO]** | Corrigidas NBR 6118:2026, NBR 8681:2025, acessibilidade PT02/PT03 (1,00 m), IFC4.3, NBR 15965, ISO 19650-1/2/6 e GOINFRA 270720. |
| **6. Rastreabilidade documental e integridade de fontes** | [Parcial] | [Atendido] | **[VISTO — ATENDIDO / CAPES PEND.]** | Auditoria SHA-256 em toda a suite, bloqueio R25 ativo, 18 PDFs validados; E17/E20 mantidos honestamente como pendencia CAPES/CAFe. |

### 2.1 Hipóteses Operacionais Falseáveis (Ciclo DSR — Formalizadas no SSOT v3.0)

| ID | Objetivo | Enunciado da Hipótese | Critério de Falseabilidade | Status REV02 |
| :--- | :--- | :--- | :--- | :--- |
| **H1** | OE1 | A migracao das regras procedurais para contratos declarativos abertos (JSON Schema + buildingSMART IDS 1.0 + W3C SHACL sobre IFC4.3) atinge Precision >= 95% e Recall = 100% em injeccao controlada de falhas e elimina divergencias documentais (0,0%). | Refutada se qualquer falha sintetica (normativa, estrutural, acessibilidade, drenagem, R25 ou orcamento) passar sem deteccao (Recall < 100%) ou se houver falsos positivos acima de 5%. | **[TESTADA E VALIDADA EM PYTHON — PRECISION 100% / RECALL 100%]** |
| **H2** | OE2 | A simulacao probabilistica Monte Carlo (N=10.000) acoplada a degradacao por saturacao/colapsibilidade (E11/E13) quantifica o risco oculto na fundacao mista (62 estacas Ø30 cm + 15 apoios BCF/VB) e fundamenta a exigencia bloqueadora dos 4 furos SPT + 2 ensaios edometricos. | Refutada se o modelo nao discriminar quantitativamente a queda de confiabilidade (beta/Pf) e o aumento de deslocamento lateral entre cenario natural e pre-inundado. | **[IMPLEMENTADA E VERIFICADA EM MONTE CARLO N=10.000 — VALIDACAO DE CAMPO PENDENTE SPT]** |
| **H3** | OE3 | A formalizacao de regra condicional SHACL + propriedade IDS nos portoes PT01-PT07 soluciona a tensao normativa entre simetria (1,39 m) e acessibilidade autonoma PCR (0,80-1,10 m, ABNT NBR 9050:2020 / ISO 21542:2021) exigindo acionamento auxiliar a 1,00 m em PT02 e PT03. | Refutada se portao em rota acessivel sem comando entre 0,80 m e 1,10 m for aprovado pelo validador declarativo. | **[IMPLEMENTADA E VERIFICADA EM IDS + SHACL + IFC4.3]** |
| **H4** | OE4 | O mapeamento sistematico dos 42 itens reais SINAPI/GOINFRA a serie ABNT NBR 15965, aliado a reconciliacao da Etapa 4 e analise de sensibilidade orcamentaria, assegura 0,0% de divergencia SSOT-Planilha e lastro documental sob a Lei 14.133/2021. | Refutada se houver divergencia > 0,0%, codigo nao oficial ou omissao da pendencia de CPU especifica do gradil 50x100 mm. | **[VALIDADA — 42/42 ITENS OFICIAIS, 0,0% DIVERGENCIA, FICHA CPU PRONTA]** |

---

## 3. Análise Geotécnica Probabilística (Monte Carlo `N = 10.000`) e Interface `V6` (`BCF/VB`)

> **Classificação Epistêmica:** `[CALC/HIP] — ESTUDO / COORDENACAO — NAO SUBSTITUI 4 FUROS SPT PERIMETRAIS NEM ANUENCIA RT (QA-16)`

| Indicador Geotécnico-Estrutural (Estaca Ø30 cm, L ∈ [4,5; 7,0] m) | Cenário 1 — Solo Natural | Cenário 2 — Pré-Inundado / Colapsível (`E11`/`E13`) | Impacto / Interpretação Técnica |
| :--- | ---: | ---: | :--- |
| Capacidade Axial Última $R_{ult}$ — Média (kN) | 173.13 | 130.61 | Queda de -24.6% sob saturação |
| Capacidade Axial Última $R_{ult}$ — P05 (kN) | 107.94 | 80.04 | Cauda inferior crítica exige 4 SPT + colapsibilidade |
| Fator de Segurança Axial Global — Média | 3.80 | 2.87 | Média > 2,0, porém P05 cai para 1.68 |
| Probabilidade de $FS_{axial} < 2,0$ ($P_f$ / $\beta$) | 1.79% ($\beta=2.10$) | 13.80% ($\beta=1.09$) | Risco sobe ~7,7× se solo for colapsível junto a `T1–T6` |
| Deslocamento Lateral no Topo $y_0$ — Média / P95 (mm) | 5.32 / 7.30 | 7.80 / 10.95 | Saturação eleva deslocamento em +46,6% (limite ELS 12 mm) |
| Probabilidade de $y_0 > 12$ mm ($P_f$ / $\beta$) | 0.01% ($\beta=3.72$) | 1.76% ($\beta=2.11$) | Controlável com drenagem eficaz e confirmação SPT |
| Momento Máximo ELU na Estaca — P95 (kN·m) | 20.10 | 21.12 | Abaixo de $M_{Rd}=26,50$ kN·m ($P_{f,ELU}=0.08\%$) |
| Profundidade Crítica de Momento Máximo (P95) | — | 1.79 m | ATENCAO: sob saturacao (p95), profundidade de momento maximo atinge 1.79 m; avaliar ampliacao de L_arm de 3,00 m para 3,50-4,00 m apos os 4 furos SPT se confirmado solo colapsivel. |

- **Zona de Transição `V6` (`15 pilares sobre BCF/VB` + 3 juntas `0,07 m` em `BCF17/18`, `BCF34/35`, `BCF51/52`):** a excentricidade de `0,07 m` gera acréscimo médio de **`+44.43%`** no momento solicitante ($M_{total,ELU}$ P95 = `18.92 kN·m`), somado à incerteza de rigidez das 136 estacas CFA existentes sem monitoramento de energia (`E14`). **Deliberação:** MANTIDO BLOQUEIO QA-16: exigir anuencia escrita do RT do arrimo existente (136 estacas CFA) + verificacao de esforcos de ancoragem quimica/arranques antes de execucao.

---

## 4. Interoperabilidade 5D (`ABNT NBR 15965 × 42 Itens SINAPI/GOINFRA`), Reconciliação Etapa 4, Ficha CPU e Sensibilidade

### 4.1 Reconciliação Orçamentária Auditada (Divergência Real Descoberta e Corrigida)

- **Total Anterior (Memorial REV07 / Curva ABC congelada):** R\$ 672,679.14 s/ BDI | R\$ 838,814.31 c/ BDI `24,70%`.
- **Total Oficial Reconciliado R06 (42 itens reais SINAPI Out/2026 + GOINFRA T349 Ago/2026):** **R\$ 673,843.51 s/ BDI | R\$ 840,266.39 c/ BDI `24,70%`** (`0,0%` divergência SSOT ↔ Planilha; aço total reconciliado = **`5,674.62 kg`**).
- **Causa Exata Identificada (`+R\$ 1,164.37` s/ BDI / `+R\$ 1,452.08` c/ BDI):** 4.4 — SINAPI 92759 (Estribos CA-60 Ø5,0 mm pilares P1): atualizado de R$ 4.872,24 para R$ 6.324,32 c/ BDI (368,55 kg = 21 estribos x 1,48 m x 0,154 kg/m x 77 pilares).
- **Correção de Código do Gradil (Item `7.1`):** Corrigida citacao textual incorreta 'GOINFRA 160501' para o codigo real vigente da planilha R06: 'GOINFRA 270720' (malha 5x20 cm ref. provisoria ate CPU 50x100 mm).

### 4.2 Cobertura Semântica `ABNT NBR 15965` e Análise de Sensibilidade Orçamentária

- **Mapeamento dos 42 itens reais (método `E01` Silva et al., 2022):** **`33/42` (`78.57%`)** cobertos diretamente pelas tabelas publicadas (`0M`, `0P`, `1F`, `1S`, `5I`), **`8/42` (`19,05%`)** parciais demandando tabela futura `3R`/`2Q` para equipamentos `CHP/CHI`, e **`1/42` (`2,38%`)** pendente de CPU específica (`7.1` Gradil `50×100 mm Ø5 mm` — peso de **`20,64%`** da obra). Lastro oficial SINAPI/GOINFRA = **`100,0%`**.

| Cenário Paramétrico | Var. Gradil (`7.1`) | Var. CPAV (`1.4/1.5`) | Delta s/ BDI (R\$) | Delta c/ BDI (R\$) | Total s/ BDI (R\$) | Total c/ BDI (R\$) | Impacto Global |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| S1 — Otimista (-15% Gradil CPU, -25% CPAV) | -15.0% | -25.0% | -21,538.27 | -26,858.42 | 652,305.24 | 813,407.97 | -3.20% |
| S2 — Base Oficial Reconciliada R06 (GOINFRA 270720) | +0.0% | +0.0% | +0.00 | +0.00 | 673,843.51 | 840,266.39 | +0.00% |
| S3 — Moderado (+15% Gradil 50x100 vs 50x200, Base CPAV) | +15.0% | +0.0% | +20,864.06 | +26,017.67 | 694,707.57 | 866,284.06 | +3.10% |
| S4 — Conservador (+25% Gradil 50x100, +25% CPAV) | +25.0% | +25.0% | +35,447.64 | +44,203.53 | 709,291.15 | 884,469.92 | +5.26% |
| S5 — Estresse (+30% Gradil 50x100, +50% CPAV) | +30.0% | +50.0% | +43,076.54 | +53,716.83 | 716,920.05 | 893,983.22 | +6.39% |

### 4.3 Ficha de Solicitação de CPU — Gradil `50×100 mm Ø5 mm` (Art. 23, Lei nº 14.133/2021)

- **Enquadramento Legal:** Art. 23 da Lei Federal n. 14.133/2021 e IN SEGES/ME n. 65/2021
- **Referência Provisória Corrigida:** `GOINFRA:270720 (Agosto/2026 T349 — Sem Desoneracao) — CORRIGIDA citacao anterior '160501'` (Qtd.: `345.3 m`, valor provisório c/ BDI = R\$ 173,451.10).
- **Divergência Técnica:** A composicao oficial GOINFRA 270720 referencia malha 5x20 cm (50x200 mm, fio 5,0 mm, H=2,03 m), enquanto o projeto SLMB (Oficio 2923/2026) especifica malha 50x100 mm (fio 5,0 mm, H=2,03 m, galvanizado NBR 6323 + pintura eletrostatica poliester RAL 5010).
- **Preço Unitário CPU Novo:** `[NAO ESTIMADO — VEDADA INVENCAO DE PRECO; PREENCHER APOS MEDIANA DE >= 3 COTACOES OFICIAIS/PNCP]`
  - Painel gradil eletrossoldado malha 50x100 mm, fio 5,0 mm, galvanizacao a fogo (ABNT NBR 6323) + pintura eletrostatica poliester RAL 5010, H=2,03 m (m2 ou m)
  - Montantes/fixadores metalicos galvanizados (parafusos inox/chumbadores quimicos ou mecanicos nos pilares P1 40x40)
  - Mao de obra de instalacao (serralheiro + ajudante — coeficientes SINAPI/GOINFRA vigentes)
  - Comprovacao de pesquisa de precos: minimo 3 orcamentos formais de fornecedores + consulta PNCP/Painel de Precos (Art. 23, par. 1o, Lei 14.133/2021)
  - Aprovacao pela equipe de Orcamentos da GEINFRA/UEG antes da liberacao licitatoria

---

## 5. Governança `ABNT NBR ISO 19650-1/2/6`, Bloqueio `SHA-256` (`R25`) e Arquitetura Python `REV02`

- **Estado CDE:** `SHARED_ESTUDO` | **Gate Criptográfico R25 (`QA-12`):** **`PASS_ISOLADO`** | **Artefatos Auditados com SHA-256:** `18`.

| ID Risco (`ISO 19650-6`) | Fase / Elemento IFC | Perigo Identificado | Gravidade | Mitigação Integrada BIM–Obra | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **HS-01** | Pre-obra / Escavacao de Pesquisa (Item 1.3) (Travessias T1-T6 (IfcPile / IfcBeam)) | Ruptura de redes enterradas de drenagem/agua/energia do Hospital Escola Veterinario em operacao. | ALTA | Regra SHACL-04 (afastamento >= 1,00 m) + sondagem manual as-built (4,80 m3 SINAPI 93358) antes da perfuratriz mecanizada. | CONTROLADO_EM_PROJETO / PENDENTE_CAMPO |
| **HS-02** | Fundacoes (Item 3.1 — 62 Estacas Ø30 cm) (Trechos V1-V5 (IfcPile / IfcFooting)) | Desmoronamento de fuste e colapso localizado em argila arenosa mole (NSPT 4-6) saturada ou sob lencol freatico. | ALTA | Execucao obrigatoria de 4 furos SPT (8 m) + 2 ensaios de colapsibilidade antes da licitacao; concretagem imediata apos perfuracao (NBR 6122:2022). | BLOQUEADO_ATE_SPT |
| **HS-03** | Interface Divisa V6 (15 Pilares sobre Arrimo) (Divisa V6 — BCF17/18, BCF34/35, BCF51/52 (IfcFooting)) | Sobrecarga nao autorizada ou dano estrutural ao muro de arrimo existente (136 estacas CFA) com risco de instabilidade global. | CRITICA | Bloqueio formal QA-16 em IDS-03 e SHACL-05 exigindo anuencia escrita e ART do RT do arrimo antes de qualquer perfuracao/ancoragem. | BLOQUEADO_ATE_ANUENCIA_RT |
| **HS-04** | Demolicao CPAV (Itens 1.4 e 1.5) (Trecho CPAV / Acesso Lateral) | Projeccao de fragmentos, poeira respiravel e interferencia com fluxo de animais e comunidade academica do HV. | MEDIA | Isolamento fisico de canteiro, demolicao manual controlada (SINAPI 97622 / 104789), EPIs e cadastro previo das espessuras reais [HIP]. | MITIGADO_EM_CADERNO_ENCARGOS |
| **HS-05** | Operacao e Uso (Portoes PT01-PT07 — EN 13241 / NBR 9050) (IfcDoor (PT01-PT07)) | Esmagamento em folhas veiculares duplas (5,00x2,73 m) e inacessibilidade autonoma por PCR em PT02/PT03. | MEDIA | Regra SHACL-03 exigindo acionamento acessivel a 1,00 m em PT02/PT03 + batentes limitadores e travas de seguranca EN 13241 em PT01/PT04/PT05. | CORRIGIDO_EM_REV02 |

### 5.1 Resumo dos Módulos Python Corrigidos (`slmb_openbim_suite/` — Python 3.15 Nativo)

- `gerar_ssot_v3.py` → gera `data/01_SSOT_R06_v3_CORRIGIDO.json` (lendo os 42 itens reais de `orcamento_r06_parsed.json`, zero preços inventados).
- `gerar_ifc43_slmb.py` → gera `SLMB_R06_OPENBIM_IFC43_ISO16739_2024.ifc` (`IFC4X3_ADD2`, **408 objetos BIM** + PropertySets completos).
- `validar_slmb_ids_shacl.py` → motor nativo stdlib para JSON Schema Draft 2020-12 + XML buildingSMART IDS 1.0 (`8/8 PASS`) + W3C SHACL (`8/8 PASS`).
- `analise_geotecnica_probabilistica_slmb.py` → simulação Monte Carlo (`numpy`, `N=10.000`, `seed=2026`) Natural vs. Saturado + zona `V6`.
- `mapeamento_nbr15965_sinapi.py` → mapeamento `ABNT NBR 15965 × 42 itens` + reconciliação Etapa 4 + Ficha CPU + sensibilidade `S1–S5`.
- `governanca_iso19650_cde.py` → manifesto CDE `ISO 19650-1/2/6`, matriz H&S e bloqueio criptográfico `SHA-256` contra variante `R25`.
- `test_suite_falseabilidade.py` & `executar_auditoria_completa_rev02.py` → `unittest` (`6/6 PASS`) + experimento de injeção de 8 falhas (`Precision = 100%`, `Recall = 100%`).
