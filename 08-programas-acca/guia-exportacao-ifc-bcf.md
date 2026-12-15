# Guia de Exportação IFC e Coordenação BCF — Programas ACCA

Procedimento padronizado MaestrIA para levar os modelos do **Edificius** e do **EdiLus-BRASIL** ao repositório, ao usBIM e ao usBIM.resolver.

> Os nomes exatos de menus e opções variam entre versões. Use a função de exportação IFC do programa instalado e confira as opções abaixo no manual da versão (área **My ACCA**).

---

## 1. Antes de Exportar (no programa de autoria)

| # | Verificação | Motivo |
|---|---|---|
| 1 | Unidades do projeto em **metros** (ou milímetros declarados no IFC) | O motor de clash do repositório trabalha em SI (`m`). |
| 2 | Ponto de origem e coordenadas **iguais** em todas as disciplinas | Sem isso os modelos federados ficam deslocados. |
| 3 | Pavimentos com **mesmos nomes e cotas** em ARQ e EST | Permite o cruzamento `IfcBuildingStorey` entre disciplinas. |
| 4 | Elementos com **classe IFC correta** (parede → `IfcWall`, pilar → `IfcColumn`, estaca/sapata → `IfcPile`/`IfcFooting`) | Classificação por família e sistema exigida no Gate 4. |
| 5 | Aberturas e luvas de passagem modeladas como **aberturas** | Viram `IfcOpeningElement`, conferidas na validação das luvas NBR. |
| 6 | Propriedades do projeto preenchidas (nome, endereço, RT, revisão) | Exigido nos Gates 0 e 1 (carimbo e RT). |

## 2. Exportação

- **Esquema:** IFC4 (preferencial) ou IFC2X3 quando o destinatário exigir.
- **Um arquivo por disciplina**, com nome padronizado:
  `<PROJETO>_<DISCIPLINA>_<REVISAO>.ifc` — por exemplo `SLMB_ARQ_R03.ifc`, `SLMB_EST_R03.ifc`, `SLMB_FUND_R03.ifc`.
- Incluir **conjuntos de propriedades** (Psets) e quantidades.
- Não exportar elementos auxiliares (eixos de desenho, cotas, anotações 2D).

## 3. Pré-verificação Local (obrigatória)

```bash
python3 08-programas-acca/verificar_ifc_acca.py SLMB_ARQ_R03.ifc SLMB_EST_R03.ifc --json pre_ifc_r03.json
```

O verificador lê só o cabeçalho e as entidades do arquivo STEP (biblioteca padrão do Python, sem dependências) e confere:

- extensão `.ifc` e cabeçalho `ISO-10303-21`;
- esquema declarado (`IFC2X3`, `IFC4`, `IFC4X3`);
- programa de origem (`FILE_NAME` e `IfcApplication`), para rastreabilidade ACCA;
- unidade de comprimento (`IfcSIUnit` com `LENGTHUNIT` e prefixo);
- presença de `IfcProject`, `IfcSite`, `IfcBuilding` e `IfcBuildingStorey`;
- contagem das principais classes construtivas e de `IfcOpeningElement`;
- hash SHA-256 para o manifesto ISO 19650;
- arquivo completo: encerramento `END-ISO-10303-21;` e nenhum registro, texto ou comentário cortado no fim (exportação interrompida reprova);
- origem declarada: só conta como ACCA quando a ACCA aparece como sistema de origem ou fabricante da aplicação (nome de programa citado não basta);
- compatibilidade com o motor de clash (geometria e `ObjectType`), em alertas e no campo `compativel_motor_clash`.

Código de saída `0` = aprovado; `1` = há reprovações bloqueantes (o arquivo não segue para o clash nem para o usBIM).

## 4. Detecção de Conflitos

O motor de clash do repositório (`03-scripts-bim-clash/clash_detection_3d.py`) recebe **um único IFC** (`--ifc`) e só compara elementos que estão no mesmo arquivo. Rodá-lo em cada disciplina separadamente **não** detecta conflitos entre arquitetura, estrutura e instalações.

1. **Federar** os IFCs aprovados num só arquivo, por exemplo `SLMB_FED_R03.ifc`:
   - com a receita `MergeProjects` do `ifcpatch` (IfcOpenShell), também disponível no Blender + Bonsai; ou
   - pelo programa de coordenação que exporte o modelo federado em IFC.
   Antes, confira que todas as disciplinas usam o **mesmo esquema IFC**, a **mesma unidade** e o **mesmo ponto de origem** (itens 1 e 2 da seção 1).
2. **Pré-verificar o federado** com `verificar_ifc_acca.py`: ele precisa ter exatamente um `IfcProject` e o relatório precisa trazer `"compativel_motor_clash": true` (veja o contrato abaixo).
3. **Rodar o clash** no arquivo federado:
   ```bash
   python3 03-scripts-bim-clash/clash_detection_3d.py --ifc SLMB_FED_R03.ifc --out-json clash_fed_r03.json
   ```
4. **Rodar o validador de gates apontando para esta rodada.** Ele precisa receber o **modelo de autoria federado**, não um derivado de conversão: o Gate 4 exige tipos (`IfcRelDefinesByType`), pelo menos 16 `IfcSystem`, o Pset de governança com a ART do responsável técnico, o estilo de iluminação e `IfcRelVoidsElement` — dados que o `converter_ifc_motor_clash.py` **não** grava (veja a nota na seção 4.1). Sem `--ifc` e `--clash-json`, ele audita o relatório RF.14 já registrado no manifesto, e não o modelo recém-exportado:
   ```bash
   python3 03-scripts-bim-clash/fluxo_validacao_iso_lo.py --ifc SLMB_FED_R03.ifc --clash-json clash_fed_r03.json
   ```

### Contrato do motor de clash

O motor `clash_detection_3d.py` só compara o que atende a estas condições. O que fica de fora é **ignorado em silêncio**, e o resultado pode ser "0 clashes" sem nenhuma comparação feita:

| Condição | Exigência do motor | Como conferir |
|---|---|---|
| Geometria e sintaxe | Só lê `IfcFacetedBrep`, com uma única representação por forma e a sintaxe sem espaços (`#n=IFCX(...);`). Sólidos extrudados, malhas, tipos mapeados, booleanos e formas com Body e Axis juntos não são lidos. Subclasses como `IfcWallStandardCase` e `IfcPipeSegment` também ficam de fora. | O verificador reproduz a extração do motor: campo `elementos_lidos_motor` e alertas `[Motor de clash]` |
| Disciplina | Usa o `ObjectType` literal de cada elemento como código de disciplina: `ARQ`, `EST`, `FUN`, `ILU`, `CER`, `HID` ou `PAV`, em maiúsculas e sem espaços (`hid` ou ` HID ` não valem). Outro valor ou vazio: o elemento não é comparado. | Campo `disciplinas_object_type` (valores exatos que o motor vê) |
| Pares comparados | Conflitos rígidos: `EST`, `FUN`, `ILU`, `CER` e `ARQ` contra `HID`. Contatos esperados: `EST`, `FUN`, `CER` e `ILU` contra `PAV`. | Lista `HARD_CLASH_PAIRS` e `CONTACT_INTERFACE_PAIRS` no motor |
| Unidade | Aplica 0,001 a todo o modelo se houver qualquer `IfcSIUnit` de comprimento em milímetro no arquivo, mesmo que o projeto esteja em metro. | Alerta de escala divergente |
| Locação | **Não aplica `ObjectPlacement`**: lê as coordenadas do BREP como se já fossem globais. Geometria em coordenadas locais com translação ou rotação é comparada na posição errada. | Campo `locacao_nao_identidade` |
| Aberturas | Não lê `IfcRelVoidsElement`: uma luva só deixa de virar conflito se a abertura estiver **descontada da própria malha** do hospedeiro. | Campo `aberturas_na_origem` no relatório do conversor |

### 4.1 Derivado só para clash

O IFC gerado pelo `converter_ifc_motor_clash.py` é um **derivado de conferência geométrica**, não um modelo de entrega:

- ele carrega geometria, classe, disciplina, pavimento e o GlobalId de origem, e nada mais;
- **não** carrega tipos, sistemas, Psets, materiais, estilos nem relações de abertura;
- por isso **reprova no Gate 4** e **nunca** deve ser submetido, validado como entrega, publicado no usBIM nem substituir o arquivo de autoria;
- o que vai para o Gate 4 e para o cliente é sempre o **modelo de autoria federado**. O derivado serve para rodar o motor, gerar os tópicos BCF (que valem nos dois, porque o GlobalId é preservado) e nada além disso. Guarde-o fora da pasta de entregas.

Se o verificador indicar `"compativel_motor_clash": false`, **o resultado do motor não vale como coordenação**. Nesse caso:
- converta com o `03-scripts-bim-clash/converter_ifc_motor_clash.py`, que triangula a geometria em `IfcFacetedBrep`, preenche o `ObjectType` com o código da disciplina, junta vários IFCs num só e remove duplicatas comprovadas entre eles — lembrando que a saída é o derivado descrito em 4.1 (veja [`03-scripts-bim-clash/README.md`](../03-scripts-bim-clash/README.md)); **ou**
- use uma ferramenta de clash que leia qualquer geometria IFC, como o IfcClash do IfcOpenShell (também no Blender + Bonsai), e registre o resultado nos tópicos BCF.

> Relatórios de clash de disciplinas isoladas servem só para conferência interna de cada equipe. Eles **não substituem** a coordenação multidisciplinar, que exige o modelo federado.

## 5. Publicação no usBIM e Pendências no usBIM.resolver

1. Enviar os IFCs aprovados para a pasta do projeto no usBIM.
2. Registrar cada pendência como **tópico BCF** no usBIM.resolver, importando um arquivo `.bcfzip` ou criando o tópico manualmente. Os conflitos do motor viram `.bcfzip` com o `03-scripts-bim-clash/gerar_bcf_clash.py`. Cada tópico deve ter:
   - título objetivo e código da pendência (ex.: `QA-16`);
   - prioridade (Crítica / Alta / Média / Baixa) e situação (Aberta / Em andamento / Resolvida / Fechada);
   - responsável e prazo;
   - elemento do modelo vinculado pelo `GlobalId` do IFC, quando houver.
3. Exportar o `.bcfzip` ao final de cada rodada de coordenação e guardá-lo em `04-projetos/<PROJETO>/bcf/`.

## 6. Retorno ao Repositório

- Atualizar `MANIFESTO_ATUAL.json` com nome, revisão e SHA-256 de cada IFC.
- Versionar os relatórios JSON de verificação e de clash.
- Arquivos acima de 100 MB: manter no usBIM ou no Drive e registrar só o hash.
