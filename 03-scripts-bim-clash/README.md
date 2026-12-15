# Scripts de Detecção de Conflitos (Clash)

| Script | Função |
|---|---|
| `clash_detection_3d.py` | Motor de clash por caixa envolvente (metros), com pares de disciplinas e luvas (`IfcOpeningElement`). |
| `converter_ifc_motor_clash.py` | Converte e federa IFCs para o formato que o motor lê. |
| `auditoria_ifcclash_bonsai.py` | Auditoria no estilo do Bonsai: validação, verificação de dados e interferências **pela geometria exata** (IfcClash/IfcOpenShell). |
| `exportar_glb_disciplinas.py` | Exporta o IFC para `.glb` colorido por disciplina, para o 3dviewer.net e outros visualizadores. |
| `gerar_bcf_clash.py` | Transforma conflitos do motor em tópicos BCF 2.1 (`.bcfzip`) para o usBIM.resolver e outros programas com BCF. |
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
   4. o padrão **pela classe de origem**, só quando ela é inequívoca: estaca e bloco → `FUN`; pilar, viga e barra → `EST`; guarda-corpo → `CER`; parede, porta e janela → `ARQ`; tubo, válvula e louça → `HID`; luminária → `ILU`; cabo, eletroduto e quadro → `ELE`.

   O que a classe não diz fica em **`GEN`**, e o motor não o compara: duto de ar, elemento de instalação genérico (`IfcDistributionFlowElement`) e laje sem `PredefinedType` — uma laje pode ser piso estrutural ou pavimentação, e presumir errado esconde tubulações que a atravessam. Esses elementos saem listados em `classificacao_ambigua`, com aviso na tela: acrescente uma regra, corrija o `ObjectType` ou use `--disciplina-arquivo`.
3. **Desconta as aberturas** (`IfcOpeningElement`) do hospedeiro, para que uma passagem coordenada não vire conflito — o motor não lê `IfcRelVoidsElement`, então a abertura precisa estar na própria malha. O relatório diz quantas havia na origem; com `--aberturas ignorar`, grava o sólido cheio.
4. **Remove duplicatas entre arquivos** só quando a identidade está comprovada: mesmo `GlobalId` válido, ou mesma classe com a mesma caixa envolvente **e** a mesma malha **e** a mesma disciplina. Caixa igual com malha ou disciplina diferente (um tubo dentro de um pilar) **não** é duplicata: os dois ficam no modelo e o par vai para `duplicatas_suspeitas`. O primeiro arquivo informado é mantido.
5. **Grava um IFC2X3 completo**: projeto em metros, terreno, edificação, pavimentos de origem (com a cota convertida para metros) e relações de contenção. Usa as classes que o motor reconhece. A classe de origem fica registrada na `Description`, e cada elemento **mantém o GlobalId de origem**.

> **A saída é um derivado só para clash.** Ela não carrega tipos, sistemas, Psets, materiais nem estilos, então **reprova no Gate 4** e não serve como entrega: não publique no usBIM nem submeta no lugar do modelo de autoria. Os tópicos BCF valem nos dois arquivos, porque o GlobalId é preservado. Veja a seção 4.1 do [guia de exportação](../08-programas-acca/guia-exportacao-ifc-bcf.md).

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

## Auditoria no estilo do Bonsai (geometria exata)

O `clash_detection_3d.py` compara **caixas envolventes alinhadas aos eixos**, o que é rápido mas gera conflitos falsos em peças inclinadas. O `auditoria_ifcclash_bonsai.py` faz a conferência final com o **mesmo motor do IfcClash do Bonsai** (`ifcopenshell.geom.tree`, backend `opencascade.trianglebvh`, modo `intersection`): a interferência é medida na **geometria exata**, e o resultado traz a penetração em metros e o ponto do contato.

Ele segue a referência de coordenação da skill [`01-skills-e-prompts/bonsai-bim`](../01-skills-e-prompts/bonsai-bim/referencias/coordenacao.md) e entrega, num só relatório:

1. **validação do esquema** com `ifcopenshell.validate`;
2. **verificação de dados**: IfcProject, estrutura espacial, unidade, GlobalIds ausentes ou repetidos, elementos sem pavimento, sem geometria, sem material e sem propriedades, aberturas, tipos e georreferenciamento;
3. **interferências** pela geometria exata, nos pares do motor (`HID` contra `ARQ`, `EST`, `FUN`, `ILU` e `CER`);
4. **pendências BCF 2.1**, com `--bcf`.

```bash
pip install ifcopenshell ifcclash
```

```bash
python3 03-scripts-bim-clash/auditoria_ifcclash_bonsai.py MODELO.ifc --saida auditoria.json --regras 03-scripts-bim-clash/regras_disciplina_slmb.json --disciplina-pavimento Drenagem=HID --bcf pendencias.bcfzip
```

- `--tolerancia`: penetração mínima, em metros (padrão 2 mm). Abaixo disso, o contato é ignorado.
- `--disciplina-pavimento`: usa o pavimento de origem como disciplina, quando o nome e o ObjectType não bastam.
- `--par` e `--so-pares-informados`: muda os pares comparados.
- `--nome-regex` e `--excluir-regex`: escolhem o que vai para o BCF.

Esta auditoria **não precisa do conversor**: ela lê o IFC original, com qualquer geometria.

## Visualização 3D sem programa BIM

```bash
python3 03-scripts-bim-clash/exportar_glb_disciplinas.py MODELO.ifc --saida MODELO.glb --regras 03-scripts-bim-clash/regras_disciplina_slmb.json
```

Gera um `.glb` (glTF 2.0) com **um nó e uma cor por disciplina**, que abre no 3dviewer.net, no Blender, no visualizador 3D do Windows e no Preview do Mac. Como cada disciplina é um nó, dá para ligar e desligar camadas no visualizador. Use `--somente HID --somente EST` para exportar só o que interessa.

## Pendências BCF para o usBIM.resolver

O `gerar_bcf_clash.py` transforma os conflitos escolhidos em tópicos BCF 2.1. Cada tópico traz título, descrição com as medidas da sobreposição, prioridade, situação e rótulos. Traz também um ponto de vista com a câmera voltada para a interferência e os dois elementos selecionados pelo GlobalId.

Como o conversor mantém os GlobalIds, os tópicos abrem tanto no IFC convertido quanto no original:

```bash
python3 03-scripts-bim-clash/gerar_bcf_clash.py --clash clash_fed_r03.json --ifc SLMB_FED_R03.ifc --saida SLMB_R03_PENDENCIAS.bcfzip --par "FUN x HID" --par "EST x HID" --nome-regex canaleta --arquivo-modelo SLMB_ARQ_R03.ifc --rotulo R03
```

- **Filtros**:
  - `--par`: pares de disciplinas;
  - `--nome-regex`: mantém o conflito se algum dos elementos tiver nome que case;
  - `--excluir-regex`: descarta o conflito se algum dos elementos tiver nome que case.
- **Valores padrão dos tópicos**:
  - prioridade `Crítica`;
  - situação `Aberta`;
  - tipo `Conflito`.

  Para mudá-los, use `--prioridade`, `--situacao` e `--tipo`.
- **GUIDs estáveis**: o GUID de cada tópico é tirado do par de elementos. Se o mesmo conflito for importado de novo, o tópico é atualizado, sem criar duplicata.
- **Validação**: os arquivos foram conferidos contra os esquemas oficiais do BCF 2.1 da buildingSMART. Para repetir a conferência nos testes, defina `BCF_XSD_DIR` e instale o `xmlschema`.

## Limites que precisam constar na análise

- **O motor compara caixas envolventes alinhadas aos eixos**, não a geometria exata. Peças inclinadas ou em diagonal, como canaletas e muros fora dos eixos, tendem a gerar conflitos que não existem. Cada conflito crítico deve ser conferido num visualizador.
- **Passagens projetadas** (tubos atravessando muretas ou fundações) só são aceitas como luva quando o modelo de origem traz um `IfcOpeningElement` ligado ao elemento atravessado. O conversor não cria aberturas que não estão no modelo.
- **Sem a disciplina `HID` no modelo, o motor não procura conflitos rígidos.** Nesse caso, "0 conflitos" não significa coordenação aprovada.
- **As regras de disciplina são do SLMB/UEG.** Para outro projeto, copie `regras_disciplina_slmb.json` e ajuste-o.
