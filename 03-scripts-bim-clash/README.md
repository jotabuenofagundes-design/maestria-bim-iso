# Scripts de Detecção de Conflitos (Clash)

| Script | Função |
|---|---|
| `clash_detection_3d.py` | Motor de clash por caixa envolvente (metros), com pares de disciplinas e luvas (`IfcOpeningElement`). |
| `converter_ifc_motor_clash.py` | Converte e federa IFCs para o formato que o motor lê. |
| `corrigir_hid_clashes_ifc.py` | Correção dos conflitos hidráulicos `RF.13 → RF.14`. |
| `fluxo_validacao_iso_lo.py` | Validação das etapas (Gates 0 a 5). |
| `regras_disciplina_slmb.json` | Regras de disciplina do SLMB/UEG usadas pelo conversor. |

## Por que converter

O motor só compara elementos que tenham geometria `IfcFacetedBrep` em coordenadas globais e o código da disciplina (`ARQ`, `EST`, `FUN`, `ILU`, `CER`, `HID`, `PAV`) no `ObjectType`. Os elementos que não atendem a isso são **ignorados em silêncio**. Assim, um modelo com sólidos extrudados ou malhas trianguladas dá "0 clashes" sem nenhuma comparação feita.

O `converter_ifc_motor_clash.py` faz o seguinte:

1. **Triangula** cada elemento em coordenadas globais, em metros, com o IfcOpenShell. Funciona com qualquer geometria: extrusões, malhas, tipos mapeados e booleanos.
2. **Classifica a disciplina** nesta ordem de prioridade:
   1. as regras do JSON, por nome e classe;
   2. o `ObjectType` de origem, se já for um código válido;
   3. a disciplina definida para o arquivo inteiro (`--disciplina-arquivo`);
   4. o padrão pela classe: estaca e bloco → `FUN`; pilar, viga e barra → `EST`; laje → `PAV`; guarda-corpo → `CER`; parede e porta → `ARQ`; tubulação → `HID`.
3. **Remove duplicatas entre arquivos**: mesmo `GlobalId`, ou mesma classe com a mesma caixa envolvente, arredondada a 1 cm. O primeiro arquivo informado é mantido.
4. **Grava um IFC2X3 completo**: projeto em metros, terreno, edificação, pavimentos de origem e relações de contenção. Usa as classes que o motor reconhece. A classe de origem fica registrada na `Description`.

## Uso

```bash
pip install ifcopenshell
```

```bash
python3 03-scripts-bim-clash/converter_ifc_motor_clash.py MODELO.ifc --saida MODELO_MOTOR.ifc --regras 03-scripts-bim-clash/regras_disciplina_slmb.json --relatorio conversao.json --processos 4
```

Para federar vários arquivos, liste-os em ordem de prioridade. Exemplo: estrutura primeiro, para que os pilares e as vigas repetidos no modelo de arquitetura sejam descartados:

```bash
python3 03-scripts-bim-clash/converter_ifc_motor_clash.py SLMB_EST_R03.ifc SLMB_ARQ_R03.ifc SLMB_HID_R03.ifc --saida SLMB_FED_R03.ifc --disciplina-arquivo SLMB_HID_R03.ifc=HID --relatorio conversao_fed_r03.json
```

Depois, confira o resultado e rode o motor:

```bash
python3 08-programas-acca/verificar_ifc_acca.py SLMB_FED_R03.ifc --json pre_fed_r03.json
```

```bash
python3 03-scripts-bim-clash/clash_detection_3d.py --ifc SLMB_FED_R03.ifc --out-json clash_fed_r03.json
```

O verificador precisa indicar `"compativel_motor_clash": true`. No relatório da conversão, confira estes campos:
- `motivo_classificacao`: quantos elementos caíram no "padrão da classe";
- `duplicatas_removidas`;
- `sem_geometria`;
- `descartados`.

## Limites que precisam constar na análise

- **O motor compara caixas envolventes alinhadas aos eixos**, não a geometria exata. Peças inclinadas ou em diagonal, como canaletas e muros fora dos eixos, tendem a gerar conflitos que não existem. Cada conflito crítico deve ser conferido num visualizador.
- **Passagens projetadas** (tubos atravessando muretas ou fundações) só são aceitas como luva quando o modelo de origem traz um `IfcOpeningElement` ligado ao elemento atravessado. O conversor não cria aberturas que não estão no modelo.
- **Sem a disciplina `HID` no modelo, o motor não procura conflitos rígidos.** Nesse caso, "0 conflitos" não significa coordenação aprovada.
- **As regras de disciplina são do SLMB/UEG.** Para outro projeto, copie `regras_disciplina_slmb.json` e ajuste-o.
