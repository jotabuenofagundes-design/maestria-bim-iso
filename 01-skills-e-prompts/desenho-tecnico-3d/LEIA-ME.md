# Habilidade `desenho-tecnico-3d` (MaestrIA v2.3)

Habilidade local para inspeção dimensional, verificação de integridade topológica de malhas 3D, geração de vistas ortográficas vetoriais (SVG) com cotas e criação de página HTML autônoma com o *Online 3D Viewer* (`online-3d-viewer@0.18.0`, sem chave de acesso nem conta externa).

## Estrutura da Pasta

```text
desenho-tecnico-3d/
├── SKILL.md                  # Instruções principais e cabeçalho YAML de descoberta
├── skill.yaml                # Metadados da habilidade no padrão MaestrIA
├── LEIA-ME.md                # Este guia rápido de uso e manutenção
├── bin/
│   └── modelo3d.py           # Motor local em Python 3.9+ (apenas biblioteca padrão)
├── exemplo/
│   ├── viga-apoio.stl                  # Viga 3,00×0,20×0,40 m + apoio 0,60×0,20×0,50 m
│   ├── viga-apoio-info.json            # Saída verificada de inspeção (0,30 m³)
│   ├── viga-apoio-vista-frontal.svg    # Projeção ortográfica frontal (X × Z)
│   ├── viga-apoio-vista-superior.svg   # Projeção ortográfica superior (X × Y)
│   ├── viga-apoio-vista-lateral.svg    # Projeção ortográfica lateral (Y × Z)
│   └── viga-apoio-visualizador.html    # Visualizador HTML autônomo do exemplo
└── tests/
    └── test_modelo3d.py      # Suíte automatizada de testes unitários
```

## Uso Rápido

```bash
# 1. Validar formato e integridade do modelo
python3 ./bin/modelo3d.py verificar ./exemplo/viga-apoio.stl --unidade m

# 2. Extrair dimensões, volume, área de superfície e alertas em JSON
python3 ./bin/modelo3d.py info ./exemplo/viga-apoio.stl --unidade m

# 3. Gerar vistas ortográficas frontal, superior e lateral em SVG
python3 ./bin/modelo3d.py vistas ./exemplo/viga-apoio.stl --saida ./exemplo --unidade m

# 4. Gerar visualizador 3D HTML autônomo (aceita IFC, STEP, GLB, STL, OBJ, PLY etc.)
python3 ./bin/modelo3d.py visualizador ./exemplo/viga-apoio.stl --saida ./exemplo/viga-apoio-visualizador.html
```

## Execução dos Testes Automatizados

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s ./tests -v
```

## Diretrizes de Segurança e Normas

- Base normativa: ISO 128-3:2022 (ABNT NBR 17006:2021), ISO 129-1:2018 (ABNT NBR 17068:2022), ISO 16739-1:2024 (IFC 4.3) e ISO 19650-1/2:2018.
- Arquivos `.dwg` não são compatíveis diretamente; devem ser exportados previamente para `.ifc`, `.obj`, `.glb` ou `.stl` (3D), ou `.dxf` (2D).
- Os resultados destinam-se à conferência técnica e não substituem prancha executiva, memorial de cálculo nem emissão formal sob responsabilidade de profissional habilitado com ART ou RRT.
