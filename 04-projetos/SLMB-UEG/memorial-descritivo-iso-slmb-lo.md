# Memorial Descritivo Consolidado (Padrão Normativo ISO/ABNT) — Status `LO`

| Campo Normativo (ISO 7200 / ISO 21502 / NBR 16752:2020) | Dados Oficiais do Empreendimento |
|---|---|
| **Nome do Projeto** | Hospital Escola Veterinário — UEG Câmpus São Luís de Montes Belos (SLMB) |
| **Instituição / Contratante** | Universidade Estadual de Goiás — `UEG / GEINFRA` |
| **Processos SEI** | `202400020004447` (Edificação & 15 Disciplinas) / `202600020007295` (Muro, Gradil, Drenagem & Implantação) |
| **Responsável Técnico (RT)** | `JOSEJANE BUENO FAGUNDES` — **ENGENHEIRO CIVIL** — `CREA-GO 17852/D-GO` (`RNP 1008914959`) |
| **Etapa & Status de Emissão** | **Projeto Executivo Consolidado — `LO` (Liberado para Obra)** |
| **Modelo 3D BIM Vigente** | `RF.14_SLMB_COMPLETO_HID_CLASH_FREE_LO.ifc` (`1.000` elementos, `11` Famílias IFC, `16` Sistemas Disciplinares, **`0` Clashes Críticos**) |
| **Validação Estrutural** | **EdiLabs** — Esforços e Armação Verificados (`OK-02`) + 3 aberturas/rebaixos estruturais `NBR 6118` |
| **Data de Consolidação** | 14/12/2026 |

---

## 1. Objeto e Escopo Multidisciplinar (EAP / WBS — ISO 21502 & NBR 16636)
Este Memorial Descritivo consolida as especificações técnicas, critérios normativos e diretrizes executivas do **Hospital Escola Veterinário SLMB**, englobando **16 disciplinas integradas** (inventariadas na pasta `05_UEG_SAO_LUIS_DOS_MONTES_BELOS` com 26 pranchas finais assinadas, 12 ARTs/RRTs e CERCON CBMGO):
1. **Topografia / Levantamento Planialtimétrico (`DISC_TOPO`)** + ART;
2. **Sondagem Geotécnica SPT (`DISC_SOND`)** + ART;
3. **Implantação e Arquitetura (`DISC_ARQ`)** — 26 pranchas assinadas, acessibilidade `NBR 9050`, RRT e Memorial;
4. **Estrutura de Concreto e Fundações (`DISC_EST` / `DISC_FUN`)** — pranchas `HVSLMB-PE-EST-001-030-R00`, fundações em estacas escavadas e blocos de coroamento, vigas baldrame e pilares verificados no **EdiLabs (`OK-02`)** + ART;
5. **Estrutura Metálica (`DISC_ESTM`)** — pranchas, memoriais descritivo e de cálculo + ART;
6. **Hidrossanitário e Drenagem Pluvial (`DISC_HID`)** — redes prediais internas + drenagem perimetral `VO05-C3` (`D-01..D-21`, `H-01..H-03`, canaletas com grelha, caixas, dissipadores, travessias `T1..T6`, tubos camisa e 58 passagens/aberturas normativas) + ART;
7. **Prevenção e Combate a Incêndio (`DISC_PPCI`)** — pranchas, memorial, `CERCON` CBMGO + ART;
8. **Climatização (`DISC_HVAC`)** — pranchas, lista de materiais, memorial + ART;
9. **Instalações Elétricas Prediais (`DISC_ELE`)** — pranchas, memorial de cálculo/descritivo, lista + ART;
10. **Iluminação Externa (`DISC_ILU`)** — 45 postes LED (`PO-01..PO-45`) sobre pedestais coordenados + ART Estacionamento;
11. **Cabeamento Estruturado (`DISC_CAB`)**, **Gases Medicinais (`DISC_GAS`)** e **SPDA (`DISC_SPDA`)** — memoriais, listas, pranchas + ARTs;
12. **Pavimentação, Calçadas e Acessos (`DISC_PAV`)** — passeios acessíveis, CBUQ, meios-fios, sinalização viária + ART;
13. **Muro e Gradil Perimetral (`DISC_CER`)** — mureta de bloco/concreto, gradil metálico, portões `PT01..PT07`.

## 2. Normas Técnicas Aplicáveis (Últimas Versões Vigentes)
- **Gestão e BIM:** `ISO 21502:2020` (Gestão de Projetos), `ISO 19650-1/2:2018` (CDE e Versionamento `RF.00 → RF.14`), `ISO 16739-1:2024` (IFC).
- **Documentação Gráfica:** `ISO 5457` / `ABNT NBR 16752:2020` (Pranchas A0–A4, margens 20/10 mm, legenda 180 mm, dobra A4), `ISO 7200` (Carimbo), `ISO 3098-1:2015` & `ISO 128-2:2020` / `ABNT NBR 16861:2020` (Alturas de notas `1,8–20 mm` e penas `0,13–1,00 mm`), `ISO 128-3:2022` / `NBR 17006:2021`, `ISO 129-1:2018` / `NBR 17068:2022`, `NBR 6492:2021`, `NBR 16636`.
- **Execução Técnica:** `NBR 6118` (Estruturas de Concreto), `NBR 6122` (Fundações), `NBR 10844` (Águas Pluviais), `NBR 5626` / `NBR 8160` (Hidrossanitário), `NBR 5410` / `NBR 5419` (Elétrica/SPDA), `NBR 9050` (Acessibilidade), `NBR 9077` / NT CBMGO (Incêndio).

## 3. Registro das Correções Normativas de Compatibilização (`RF.13 → RF.14`, 0 Clashes Críticos)
A auditoria automatizada de **Clash Detection 3D v2.0** (`scripts/clash_detection_3d.py`, unidades SI em metros, tolerância `20 mm`) validou **0 interferências críticas** no `RF.14` após a execução das seguintes correções normativas em `#7 Hidrossanitário & Drenagem` e interfaces:
1. **Canaletas com Grelha nos Portões (`PT01` a `PT05`):** deslocadas lateralmente (`ΔY = ±290 a 295 mm`) garantindo **junta de dilatação de `10 mm`** em relação à face dos baldrames (`t3, t5, t57, t59, t60`) e recortadas `35 mm` em cada extremidade X (**folga livre de `5 mm`** dos blocos de fundação `M03..M06` e `M57..M61`), preservando a cota Z rente ao pavimento.
2. **Canaleta `C1` (Escopo HV):** deslocada `ΔX = -2.580 mm` para o corredor técnico externo (`X = -42,18 a -41,78 m`), mantendo `100 mm` livres da fachada oeste dos volumes `HV 2/3/4` e `145 mm` livres da `Canaleta V6`, com **rebaixo estrutural reforçado `400 × 200 mm` (`NBR 6118`)** modelado via `IFCOPENINGELEMENT` no `Baldrame RV V8A`.
3. **Passagem de Água `t35` e Buzinotes de Mureta (`NBR 6118` / `NBR 10844`):** modeladas **`58` aberturas/luvas formais (`IFCOPENINGELEMENT` + `IFCRELVOIDSELEMENT`)**, sendo 2 luvas estruturais `DN200` com reforço de estribos nos baldrames `t35`, 1 rebaixo estrutural em `RV V8A` e 55 passagens de água em muretas/rodapés.
4. **Iluminação Externa (`DISC_ILU`):** 45 postes LED (`PO-01..PO-45`) segregados na disciplina `DISC_ILU` com elevação de `+50 mm` nos pedestais de `PO-04` e `PO-05` (`Z_min = 690 mm`, folga de `10 mm` sobre a `Canaleta V6`).
5. **Documentação CAD (`LO`):** alturas de texto padronizadas na série `ISO 3098`, `EXTMIN`/`EXTMAX` saneados, `PLANTA_LOC` desambiguada, `Page Setup` automatizado aba por aba via `UEG_PageSetup_ISO_PorAba.lsp` (`UEG_ISO128.ctb`) e tarja atualizada para **`LO - LIBERADO PARA OBRA`**.

## 4. Critérios de Aceitação e Controle de Emissão (`Stage-Gate 6/6`)
Todas as 6 barreiras de validação (`Gates 0 a 5` executados via `scripts/fluxo_validacao_iso_lo.py`) foram **APROVADAS (`6/6 — 0 Gaps Bloqueantes`)**, estando o conjunto rastreado por hash SHA-256 em `MANIFESTO_ATUAL.json`.
