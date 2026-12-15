# Coordenação e validação

## Preparação

Identifique os IFCs, as disciplinas, a revisão e o responsável por cada modelo. Confira esquema, unidades, coordenadas e referência vertical. Para federação, verifique a posição de pontos conhecidos antes de interpretar interferências.

## Verificação de dados

Confira a existência de IfcProject, a estrutura espacial e a classe dos elementos. Verifique GlobalIds ausentes ou duplicados, relações de tipo, materiais e propriedades exigidas pelo contrato. Diferencie propriedades ausentes, vazias e com valor zero.

A validação de esquema verifica regras formais dentro do escopo da ferramenta. Requisitos de informação, geometria e desempenho exigem verificações próprias. Use a documentação do IfcOpenShell para conhecer o alcance das opções de validação.

## Interferências

Defina pares de disciplinas, elementos incluídos, tolerâncias, unidades e exceções antes da análise. Distinga interseção física, proximidade e espaço de manutenção. Não assuma que todo contato representa conflito.

Registre para cada achado o identificador, os GlobalIds envolvidos, a regra, a localização, a revisão e uma imagem ou ponto de vista quando disponível. Atribua responsável e estado. Após correção, repita a verificação nas mesmas condições e registre o resultado.

## BCF e requisitos de informação

Use BCF quando as ferramentas participantes suportarem a versão escolhida. Confira os vínculos aos elementos, os pontos de vista e os comentários ao trocar ocorrências. BCF organiza questões de coordenação e não substitui o modelo IFC.

Quando houver requisitos IDS, confira a versão do documento, a aplicabilidade e os resultados por especificação. Valide requisitos e exceções com o contratante.

## Relatório

Informe os modelos examinados, ferramentas e versões, regras, tolerâncias, resultados e limitações. Se a análise não cobrir toda a geometria ou todas as disciplinas, delimite a cobertura. Ausência de achados na amostra não comprova ausência de conflitos no projeto inteiro.

## Fontes

- [Coordenação no Bonsai](https://docs.bonsaibim.org/studio/guides/coordination/index.html)
- [Visão das propriedades](https://docs.bonsaibim.org/studio/reference/general/properties.html)
- [Validação do IfcOpenShell](https://docs.ifcopenshell.org/autoapi/ifcopenshell/validate/index.html)
