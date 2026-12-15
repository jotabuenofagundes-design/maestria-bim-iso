---
name: desenho-tecnico-3d
description: >
  Habilidade técnica MaestrIA para inspeção, medição geométrica, auditoria de integridade
  de malha, geração de vistas ortográficas SVG com cotas e criação de visualizador 3D HTML
  autônomo (Online 3D Viewer 0.18.0) em conformidade com ISO 128-3:2022, ISO 129-1:2018,
  ISO 16739-1:2024 e ABNT NBR 17006:2021 / NBR 17068:2022. Ative quando o usuário enviar
  ou citar um modelo 3D (STL, OBJ, PLY, IFC, STEP, glTF/GLB, 3MF, FBX, DAE, 3DS, 3DM, OFF,
  WRL, IGES, BREP, FCStd, AMF, BIM) ou solicitar vistas ortográficas, dimensões, volume,
  área de superfície ou conferência de geometria 3D.
version: "2.3.0"
compatibility: "Universal (Antigravity, Claude, ChatGPT, Gemini, Cursor, Copilot)"
---

# Desenho Técnico 3D — Visualizador, Medidas e Vistas Ortográficas (MaestrIA v2.3)

Ferramenta local baseada no *Online 3D Viewer* (`https://3dviewer.net/`), biblioteca aberta `online-3d-viewer` (CDN jsDelivr, versão `0.18.0`), integrada ao motor local em Python (`./bin/modelo3d.py`, biblioteca padrão Python 3.9+). Não exige chave de acesso nem conta externa: a inspeção geométrica roda localmente no computador e o visualizador interativo abre no navegador.

---

## 1. Base Normativa Oficial Vigente

> Aplique sempre as normas técnicas vigentes abaixo. Nunca utilize normas brasileiras canceladas, como ABNT NBR 10067 ou ABNT NBR 10126.

| Norma Internacional (ISO) | Equivalente Brasileira (ABNT) | Aplicação nesta Habilidade |
|---|---|---|
| **ISO 128-3:2022** | **ABNT NBR 17006:2021** | Projeções ortográficas (1º diedro), vistas frontal, superior e lateral e representação de arestas visíveis/contornos. |
| **ISO 129-1:2018** | **ABNT NBR 17068:2022** | Cotagem, linhas de extensão (chamada), linhas de cota e leitura unificada de medidas gerais. |
| **ISO 16739-1:2024 (IFC 4.3)** | **ABNT NBR ISO 16739** | Intercâmbio aberto de modelos BIM/IFC para coordenação e inspeção tridimensional no visualizador. |
| **ISO 19650-1/2:2018** | **ABNT NBR ISO 19650** | Governança da informação, rastreabilidade de versões e distinção entre conferência técnica e emissão executiva (`LO`). |

---

## 2. Quando Ativar e Matriz de Formatos

Ative esta habilidade sempre que o usuário enviar ou mencionar um arquivo 3D e pedir visualização interativa, conferência de dimensões, cálculo de volume/área ou geração de vistas ortográficas.

| Extensão do Arquivo | Medição Direta (`verificar` / `info` / `vistas`) | Visualizador HTML (`visualizador`) | Observação Técnica |
|---|---|---|---|
| `.stl` (binário ou ASCII) | Sim | Sim | Não declara unidade no arquivo; confirmar unidade com o usuário. |
| `.obj` | Sim | Sim | Suporta polígonos, índices negativos e comentários `#`; não declara unidade. |
| `.ply` (ASCII ou binário) | Sim | Sim | Suporta *little-endian*, *big-endian* e propriedades extras; não declara unidade. |
| `.ifc`, `.step`, `.stp`, `.iges`, `.igs`, `.glb`, `.gltf`, `.3mf`, `.fbx`, `.dae`, `.3ds`, `.3dm`, `.off`, `.wrl`, `.brep`, `.fcstd`, `.amf`, `.bim` | Não (usar visualizador ou converter para STL/OBJ/PLY) | Sim | Geração direta de HTML autônomo com o modelo embutido para inspeção no navegador. |
| `.dwg` | Não | Não | Formato proprietário incompatível. Orientar exportação prévia para `.ifc`, `.obj`, `.glb` ou `.stl` (3D), ou `.dxf` (2D). |

---

## 3. Ferramenta Local e Caminhos Portáveis

Execute o módulo `./bin/modelo3d.py` relativo à pasta desta habilidade. No ambiente instalado no macOS pelo pacote MaestrIA, o caminho padrão é:

```bash
python3 ~/.agents/skills/desenho-tecnico-3d/bin/modelo3d.py <comando>
```

Caso a execução ocorra diretamente a partir do repositório local `maestria-bim-iso`, utilize:

```bash
python3 01-skills-e-prompts/desenho-tecnico-3d/bin/modelo3d.py <comando>
```

### Subcomandos Disponíveis

1. **`verificar <modelo> [--unidade UN]`**
   Valida existência, compatibilidade de formato (incluindo detecção e orientação para `.dwg`) e, para malhas STL/OBJ/PLY, executa auditoria completa de integridade topológica.
2. **`info <modelo> [--unidade UN]`**
   Retorna em JSON: número de triângulos, unidade declarada/presumida, caixa envolvente (`min` e `max`), dimensões XYZ, volume (tetraedros assinados com deslocamento pela origem), área de superfície, diagonal, bloco `integridade` (`malha_fechada`, `orientacao_consistente`, `arestas_abertas`, `arestas_nao_variedade`, `triangulos_degenerados`, `volume_confiavel`) e lista de `alertas`.
3. **`vistas <modelo> --saida <pasta> [--unidade UN] [--todas-arestas]`**
   Gera `*-vista-frontal.svg`, `*-vista-superior.svg` e `*-vista-lateral.svg` em projeção ortográfica centralizada, com linhas de chamada e cotas gerais nos dois eixos da vista. Por padrão aplica filtro de arestas coplanares (remove diagonais artificiais de triangulação em faces planas); use `--todas-arestas` para exibir toda a malha triangular.
4. **`visualizador <modelo> --saida <arquivo.html>`**
   Gera página HTML autônoma com o modelo embutido em Base64 e o *Online 3D Viewer* (`0.18.0`), com proteção de escape HTML/JS e aviso amigável caso não haja conexão com a rede para carregar o CDN.

---

## 4. Fluxo Operacional e Verificação Obrigatória

1. **Validar formato:** execute `verificar <modelo>` antes de qualquer extração. Se o arquivo for `.dwg`, interrompa e oriente o usuário sobre a conversão necessária.
2. **Confirmar unidade:** em STL, OBJ e PLY, verifique com o usuário a unidade de modelagem (`m`, `cm` ou `mm`) quando o contexto não a deixar inequívoca e passe `--unidade` aos comandos `info` e `vistas`.
3. **Auditar geometria e topologia:** examine `integridade.volume_confiavel`, `malha_fechada`, `orientacao_consistente` e `alertas` no retorno JSON antes de apresentar medidas quantitativas.
4. **Gerar entregáveis gráficos:** produza as três vistas SVG (`vistas`) e o visualizador interativo (`visualizador`).
5. **Conferir saídas geradas:** verifique que os arquivos SVG e HTML foram gravados sem erros e reflita fielmente as limitações declaradas nos alertas.

---

## 5. Regras Técnicas e de Responsabilidade Profissional

- **Unidade obrigatória:** STL, OBJ e PLY não armazenam unidade no cabeçalho; declare sempre a unidade presumida ao apresentar cotas, áreas e volumes, e confirme com o usuário sempre que ela interferir em quantitativos ou dimensionamento.
- **Confiabilidade do volume:** o volume é calculado por tetraedros assinados. Se `malha_fechada` ou `orientacao_consistente` forem falsos, ou houver sólidos sobrepostos, informe explicitamente que o valor refere-se apenas à malha e é estritamente indicativo.
- **Limitação das vistas SVG:** as vistas ortográficas geradas servem exclusivamente como desenho de conferência dimensional e geométrica (sem remoção completa de arestas oclusas por profundidade nem cortes ou seções normativas), não substituindo prancha executiva nem memorial de cálculo.
- **Responsabilidade técnica:** nunca declare modelo ou desenho como liberado para execução sem responsável técnico habilitado, revisão independente, atendimento aos critérios de aprovação e registro de ART ou RRT.

---

## 6. Exemplo Verificado e Regra Permanente de Sincronização

- **Exemplo de referência (`./exemplo/viga-apoio.stl`):** viga de `3,00 × 0,20 × 0,40 m` apoiada sobre bloco de `0,60 × 0,20 × 0,50 m` (dimensões envolventes `3,00 × 0,20 × 0,90 m`, `20` triângulos, malha fechada e estanque, volume conferido `0,30 m³`, área de superfície `4,56 m²`), acompanhada do JSON de inspeção (`viga-apoio-info.json`), das três vistas SVG e do visualizador HTML autônomo.
- **Sincronização MaestrIA:** toda atualização desta habilidade ou da suíte de testes deve ser sincronizada no ecossistema local (`install_mac_nativo.sh`) e, mediante autorização do usuário, nos repositórios GitHub (`jotabuenofagundes-design/maestria-bim-iso` e `site-josejane-fagundes`) e no Google Drive (`MaestrIA - Backup prompt e habilidades`).
