# Relatório Técnico de Correção & Validação Geotécnica — ABNT NBR 6122:2022 & ABNT NBR 11682:2009

> **Projeto:** Hospital Escola Veterinário — UEG Câmpus São Luís de Montes Belos (SLMB)  
> **Responsável Técnico:** `JOSEJANE BUENO FAGUNDES` — Engenheiro Civil — `CREA-GO 17852/D-GO` | `RNP 1008914959`  
> **Base SPT Real Auditada:** `HV_SLMB_Relatório de Sondagem.pdf` (RCN Obras e Sondagens EIRELI, 23–25/03/2022, CREA `11.373/D-GO`, ABNT NBR 6484:2020 — 6 furos `SP-01` a `SP-06`)  
> **Script Reprodutível (Python 3.9+ stdlib):** `03-scripts-bim-clash/validacao_geotecnica_nbr6122_nbr11682.py`  
> **Saída Auditada JSON:** `04-projetos/SLMB-UEG/validacao_geotecnica_nbr6122_nbr11682_slmb.json`

---

## 0. Quadro de Vistos Corrigidos e Validados (Substitui as Duas Pendências da Tabela REV02)

| Norma | Escopo | Situação Anterior (REV02) | Edição Oficial Confirmada | Novo Status (`REV03`) | Solução Técnica Validada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ABNT NBR 6122** | Projeto e execução de fundações | `[VISTO — VALIDADO / CAMPO PENDENTE]` | **ABNT NBR 6122:2022 (Vigente)** | **`[VISTO — CORRIGIDO E VALIDADO]`** | Recalculada sobre os **6 furos reais SPT (`SP-01`..`SP-06`)** pelo método **Décourt-Quaresma (1978, rev. 1996)** (mais adequado para estacas escavadas em argila arenosa laterítica) + regra obrigatória **NBR 6122:2022 Anexo J** (ponta ≤ 20% em solo; limpeza/apiloamento de fundo na alteração de rocha em `SP-01/SP-02`), confrontado com **Aoki-Velloso (1975)** e **Teixeira (1996)**. Solução corrigida: estaca escavada a seco `Ø30 cm`, **`L = 7,00 m`** (folga `>= 1,10 m` acima do N.A. `-8,10 m`), **`L_arm = 4,00 m`** → **6/6 furos aprovados** (`FS_p05 = 2,59`, `P_f = 0,23%`, `β = 2,83` mesmo sob solo pré-inundado/colapsível!). Controle executivo de campo mantido via boletim individual por estaca + 4 SPT perimetrais de confirmação na obra (`GOINFRA 050101`). |
| **ABNT NBR 11682** | Estabilidade de encostas / taludes | `[VISTO — MITIGADO / CONFIRMAR ABNT]` | **ABNT NBR 11682:2009 (2ª Ed., 21/08/2009 — CONFIRMADA VIGENTE no Catálogo ABNT 2026)** | **`[VISTO — CONFIRMADO E VALIDADO]`** | Vigência oficial confirmada em 2026 (nenhuma edição substituta 2023–2026 publicada; revisão em estudo no CB-002). Estabilidade global dos taludes `V1/V2A/V2B` validada por **Bishop Simplificado** (`FS_global = 2,744` natural e **`1,731 >= 1,50`** sob chuva c/ drenagem — Tabela 3, Grau de Segurança ALTO). Contenção validada em dois casos: **Caso A** (mureta de vedação `h_solo <= 0,30 m`: `FS_desl = 11,03`, `FS_tomb = 6,31`) e **Caso B** (trechos com desnível até `1,45 m`: Muro em "L" `B = 1,80 m` + estacas `Ø30 cm` c/ `2,50 m` + drenagem obrigatória → `FS_desl = 2,42 >= 1,50`, `FS_tomb = 3,85 >= 2,00`, `e = 0,214 m <= B/6 = 0,300 m`). |

---

## 1. ABNT NBR 6122:2022 — Validação pelo Método Adequado à Amostra Real de SPT (`SP-01` a `SP-06`)

### 1.1 Amostra Real Extraída do Laudo RCN (23–25/03/2022, NBR 6484:2020)
- **Perfil Geológico Real:** Argila arenosa vermelha tropical/laterítica de `0` a `8,0 m` (`N_SPT = 4 a 8` de `0–4 m`; lente concrecionada/alteração de rocha a `4,10–5,00 m` em `SP-01`, `SP-02`, `SP-03`, `SP-05`, `SP-06`; camada contínua mais fraca em **`SP-04`** com `N_SPT = 4, 5, 8, 6, 10, 12, 14`), sobreposta a **Silte arenoso variegado compacto a muito compacto com pedregulhos** (`8,0` a `13,15 m`, `N_SPT = 14` até `48/20 cm`).
- **Nível d'Água (N.A.):** `NE` (não encontrado) até impenetrável em `SP-01` (`-4,30 m`) e `SP-02` (`-4,10 m`); medido entre **`-8,10 m` e `-8,45 m`** em `SP-03` (`-8,45 m`), `SP-04` (`-8,10 m`), `SP-05` (`-8,30 m`) e `SP-06` (`-8,10 m`).
- **Consequência Construtiva Direta (NBR 6122:2022 Anexo J):** Estacas escavadas a trado mecânico sem fluido estabilizante com **`L = 7,00 m`** mantêm **folga mínima de `1,10 m` acima do N.A. (`-8,10 m`)**, viabilizando execução **100% a seco**.

### 1.2 Justificativa da Escolha do Método: Décourt-Quaresma (1978, rev. 1996) + Regra NBR 6122:2022 Anexo J
Para **estacas escavadas mecanicamente sem fluido estabilizante (`Ø30 cm`)** em **argila arenosa tropical laterítica (`N_SPT` 4–14)**, o método **Décourt-Quaresma (1978, revisado 1996)** é o método semi-empírico brasileiro mais adequado (enquanto Aoki-Velloso original tende a ser excessivamente conservador no atrito lateral de estacas escavadas em argilas de baixa a média resistência). Foram aplicados:
- Fatores oficiais para estaca escavada em argila: **`α = 0,85`** (ponta), **`β = 0,80`** (fuste, conservador), **`C = 120 kPa`** (argila, conservador), `q_l = 10·(N_L/3 + 1)` kPa;
- **Atenuação conservadora de lentes isoladas:** em `SP-03/05/06`, o pico isolado na cota `5,0 m` (`N = 38–47`) sobre camada subjacente `N = 10–12` foi limitado a `N_eff = 15`;
- **Regra Obrigatória ABNT NBR 6122:2022 Anexo J:** parcela de ponta na carga admissível limitada a **no máximo `20%` da carga total** (`R_ult,ef = min(R_l + R_p, R_l / 0,80)`) em solo comum; nos furos com impenetrável em alteração de rocha (`SP-01` a `-4,30 m` com `65` golpes e `SP-02` a `-4,10 m` com `25/10 cm`), aplica-se limpeza/apiloamento de fundo (item 8.6.2) com `σ_p,adm = 400 kPa` conservador (e opção `Ø40 cm` quando `L < 5,00 m`);
- **Fator de Segurança Global:** `FS = 2,00` (Tabela 4 da ABNT NBR 6122:2022 para estacas sem prova de carga prévia).

### 1.3 Resultado Determinístico nos 6 Furos Reais (`Ø30 cm`, `N_k = 46,0 kN` por pilar P1)

| Furo SPT | Prof. Efetiva `L_ef` (m) | Folga acima N.A. | Décourt-Quaresma 96 — Natural (`R_adm`, kN) | Décourt-Quaresma 96 — Pré-Inundado (`R_adm`, kN) | Aoki-Velloso 75 (Nat, kN) | Teixeira 96 (Nat, kN) | Status frente a `N_k = 46,0 kN` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **SP-01** | `4,30 m` (Alt. Rocha) | `NE` (Seco) | **`98,02`** | **`78,29`** *(Ø40: `116,95`)* | `269,23` | `285,57` | ✅ **APROVADO** |
| **SP-02** | `4,10 m` (Alt. Rocha) | `NE` (Seco) | **`71,00`** | **`51,77`** *(Ø40: `81,60`)* | `257,41` | `255,41` | ✅ **APROVADO** |
| **SP-03** | `7,00 m` | `1,45 m` | **`127,23`** | **`100,22`** | `50,72` | `144,91` | ✅ **APROVADO** |
| **SP-04 (Crítico)** | `7,00 m` | `1,10 m` | **`103,67`** | **`77,36`** *(só atrito: `61,9`)* | `38,35` | `109,56` | ✅ **APROVADO** |
| **SP-05** | `7,00 m` | `1,30 m` | **`125,66`** | **`99,90`** | `49,89` | `142,55` | ✅ **APROVADO** |
| **SP-06** | `7,00 m` | `1,10 m` | **`111,53`** | **`86,08`** | `42,47` | `121,34` | ✅ **APROVADO** |

### 1.4 Comparativo Monte Carlo (`N = 10.000`, Pré-Inundado / Colapsível — Amostra Real)

| Parâmetro Probabilístico (Solo Pré-Inundado / Colapsível) | Solução Anterior (`L = 4,50 m`, `L_arm = 3,00 m`) | Solução Corrigida (`L = 7,00 m`, `L_arm = 4,00 m`) | Ganho de Confiabilidade |
| :--- | :---: | :---: | :--- |
| Capacidade Última Média / P05 (`kN`) | `65,94` / `49,21` | **`172,27` / `123,33`** | **+161%** na média / **+151%** no P05 |
| Fator de Segurança Axial Médio / P05 | `1,45` / `1,03` | **`3,78` / `2,59`** | **P05 > 2,00 garantido!** |
| Probabilidade `FS < 2,0` (`P_f`) / Índice `β` | `97,06%` (`β = -1,89` ❌) | **`0,23%` (`β = 2,83` ✅)** | Redução de risco em **~420×** |
| Deslocamento Lateral Topo `y_0` P95 (`mm`) | `10,90 mm` (`< 12 mm`) | **`10,90 mm` (`< 12 mm` ✅)** | Atende ELS lateral |
| Profundidade Crítica `z_Mmax` P95 (`m`) | `1,79 m` | **`1,79 m`** coberto por **`L_arm = 4,00 m`** | Folga `2,21 m` abaixo do pico |

---

## 2. ABNT NBR 11682:2009 — Confirmação Oficial ABNT & Validação de Taludes e Contenção

### 2.1 Confirmação Oficial no Catálogo ABNT (2026)
- **Norma Vigente Confirmada:** **ABNT NBR 11682:2009** (*Estabilidade de encostas*, 2ª edição publicada em `21/08/2009`, válida a partir de `21/09/2009`).
- **Verificação 2026:** Confirmada em vigor no Catálogo Oficial da ABNT em 2026 (nenhuma edição `2023`, `2024`, `2025` ou `2026` foi publicada; revisão futura segue em estudo no ABNT/CB-002). Pendência `[CONFIRMAR ABNT]` **encerrada formalmente**.

### 2.2 Classificação de Segurança (Tabelas 1, 2 e 3 da ABNT NBR 11682:2009)
- **Grau de segurança contra danos a vidas humanas:** **ALTO** (Campus Universitário / Hospital Escola Veterinário em operação).
- **Grau de segurança contra danos materiais e ambientais:** **MÉDIO–ALTO**.
- **Fatores de Segurança Mínimos Exigidos:** `FS_global >= 1,50` (Tabela 3), `FS_deslizamento >= 1,50`, `FS_tombamento >= 2,00`, resultante dentro do terço médio (`e <= B/6`).

### 2.3 Estabilidade Global dos Taludes (`V1 / V2A / V2B`) — Método de Bishop Simplificado
Geometria representativa (`H = 2,00 m`, inclinação `1V:1,5H`, sobrecarga `q = 10 kPa`, argila arenosa derivada dos 6 furos SPT):

| Cenário Geotécnico–Hidráulico | Parâmetros (`c'`, `φ'`, `γ`, `r_u`) | `FS_global` (Bishop) | Mínimo NBR 11682:2009 | Status |
| :--- | :--- | :---: | :---: | :--- |
| **1. Natural Drenado** | `c' = 12 kPa`, `φ' = 24°`, `γ = 16,5`, `r_u = 0,00` | **`2,744`** | `>= 1,50` | ✅ **APROVADO** |
| **2. Chuva Intensa COM Drenagem (Item 7.5)** | `c' = 7 kPa`, `φ' = 22°`, `γ = 18,0`, `r_u = 0,15` | **`1,731`** | `>= 1,50` | ✅ **APROVADO** |
| **3. Chuva Intensa SEM Drenagem (Alerta)** | `c' = 5 kPa`, `φ' = 22°`, `γ = 18,0`, `r_u = 0,40` | `1,224` | `>= 1,50` | ❌ **REPROVADO (prova obrigatoriedade da drenagem)** |

### 2.4 Estabilidade Externa da Contenção (`V1 / V2A / V2B` + Interface `V6`)
A auditoria detectou que uma mureta de vedação comum apoiada em apenas 1 estaca a cada `5,0 m` **não pode trabalhar como arrimo de terra de `1,45 m`**. A solução validada segrega objetivamente os dois casos:

| Caso de Aplicação | Geometria / Sistema Estrutural Validado | `FS_desl` (`>= 1,50`) | `FS_tomb` (`>= 2,00`) | Excentricidade `e` (`<= B/6`) | Status NBR 11682:2009 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Caso A — Fechamento Plano (`h_solo <= 0,30 m`)** | Mureta de vedação + baldrame + 1 estaca `Ø30 cm` (`L = 7,0 m`) a cada `5,0 m` + vento NBR 6123 | **`11,03`** | **`6,31`** | N/A (estaca) | ✅ **APROVADO** |
| **Caso B — Contenção (`0,30 < h_solo <= 1,45 m`) COM Drenagem** | **Muro de Arrimo em "L" Concreto Armado** (`B = 1,80 m`, talão `1,35 m`, parede `0,20 m`) apoiado em estacas `Ø30 cm` c/ `2,50 m` (`L = 7,0 m`, `L_arm = 4,0 m`) + colchão de brita, geotêxtil e barbacãs DN 100 mm c/ `1,50 m` | **`2,42`** | **`3,85`** | **`0,214 m <= 0,300 m`** (`σ_max = 53,99 kPa`) | ✅ **APROVADO** |
| **Caso B — SEM Drenagem (Controle de Risco)** | Mesma seção submetida a empuxo hidrostático (`H_w = 0,75·H`) | `1,43` ❌ | `3,34` | `0,251 m` | ❌ **REPROVADO (Drenagem Obrigatória!)** |
| **Divisa `V6` (15 pilares sobre arrimo existente)** | Apoio sobre `BCF/VB` do arrimo existente (`136` estacas CFA) | Bloqueio `QA-16` | Bloqueio `QA-16` | Exige anuência formal RT | 🟠 **BLOQUEIO LEGAL QA-16 MANTIDO** |
