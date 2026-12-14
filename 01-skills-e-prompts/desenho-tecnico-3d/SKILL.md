# Desenho técnico 3D — visualizador, medidas e vistas

Plugin local baseado no Online 3D Viewer (https://3dviewer.net/), biblioteca aberta
`online-3d-viewer` (CDN jsDelivr, versão 0.18.0). Não há chave de API nem conta:
o visualizador roda no navegador e a medição roda localmente em Python.

## Quando usar

- O usuário enviar ou citar um modelo 3D (STL, OBJ, PLY, IFC, STEP, glTF/GLB, 3MF,
  FBX, DAE, 3DS, 3DM, OFF, WRL, IGES, BREP, FCStd, AMF, BIM) e quiser ver, medir ou
  desenhar o modelo.
- Pedidos de desenho técnico a partir de modelo: vistas ortográficas com cotas,
  dimensões, volume, área de superfície, conferência de geometria.

## Ferramenta

`python3 ~/workspace/custom-skills/desenho-tecnico-3d/bin/modelo3d.py <comando>`

- `info <modelo>` — caixa envolvente, dimensões XYZ, volume, área de superfície,
  diagonal e nº de triângulos (JSON). Lê STL (binário/ASCII), OBJ e PLY ASCII.
- `vistas <modelo> --saida <pasta>` — gera `*-vista-frontal.svg`,
  `*-vista-superior.svg` e `*-vista-lateral.svg`: projeção ortográfica da malha com
  cotas gerais nos dois eixos da vista.
- `visualizador <modelo> --saida <arquivo.html>` — página HTML autônoma com o
  Online 3D Viewer e o modelo embutido (base64), para girar e inspecionar.
  Aceita todos os formatos do visualizador, inclusive IFC e STEP.

## Regras

- STL/OBJ/PLY não declaram unidade: declarar sempre a unidade presumida ao
  apresentar cotas, volume e área, e confirmar com o usuário quando ela importar.
- Volume calculado por tetraedros assinados; em malha aberta ou com sólidos
  sobrepostos, o valor é o da malha, não necessariamente o do sólido real —
  declarar essa limitação quando relevante.
- Vistas são projeção da malha (arestas visíveis e ocultas juntas, sem remoção de
  linhas ocultas nem cortes): servem como desenho de conferência, não substituem
  prancha executiva nem memorial de cálculo.
- Nunca declarar modelo ou desenho "liberado para execução" sem responsável
  técnico, revisão independente e ART/RRT.
- Exemplo testado em 14/12/2026: viga 3,00 × 0,20 × 0,40 m com bloco de apoio —
  volume 0,30 m³ conferido, vistas e visualizador gerados em
  `~/workspace/your_files/desenho-tecnico-3d-exemplo/`.
