# Autoria IFC no Bonsai

## Preparação

Abra uma sessão limpa do Blender. Em File > New IFC Project, selecione um projeto métrico ou o assistente de projeto. No assistente, confira esquema IFC, unidades de comprimento, área e volume, e modelo inicial. As opções dependem da versão instalada.

Organize a estrutura espacial com IfcProject, IfcSite, IfcBuilding, IfcBuildingStorey e, quando pertinente, IfcSpace. Associe os elementos ao nível correto. Para modelos de infraestrutura, confirme o esquema e as estruturas espaciais apropriadas ao escopo.

## Classificação e tipos

Escolha a classe IFC pela função do elemento. Uma parede pode ser IfcWall e um pilar pode ser IfcColumn. Verifique o PredefinedType permitido pelo esquema. Tipos compartilham definições entre ocorrências. Confira se a associação de tipo e as propriedades de cada ocorrência correspondem ao projeto.

Uma malha do Blender só passa a representar um elemento BIM quando recebe a classificação e os vínculos pertinentes. Use ferramentas de criação e bibliotecas do Bonsai quando disponíveis. Após salvar, confira classe, GlobalId e localização espacial no IFC.

## Geometria e materiais

Separe classe, tipo e representação geométrica. Um elemento pode ter representações para contextos diferentes, como modelo e planta. Antes de editar, identifique o contexto ativo e o método de representação. Alguns tipos paramétricos exigem ferramentas próprias para edição.

Para paredes e lajes, confira camadas, espessuras, sentido e unidades. Para perfis estruturais, confira a seção e o material. Para componentes compostos, avalie conjuntos de constituintes. A aparência no viewport não comprova a atribuição de material IFC.

Crie aberturas com relações apropriadas. Verifique a relação entre o elemento hospedeiro, a abertura e o preenchimento por porta ou janela. Confira dimensões e posição após reabrir o IFC.

## Georreferenciamento

Solicite ao levantamento a referência oficial, o código EPSG quando aplicável, o datum e os pontos de controle. No IFC4 ou posterior, examine IfcProjectedCRS e IfcMapConversion quando pertinentes. Coordenadas locais grandes, isoladamente, não comprovam georreferenciamento.

Mantenha a geometria próxima da origem local quando adequado. Confirme transformação, unidades, norte e cotas com pontos conhecidos. Para IFC2X3, registre a convenção adotada e verifique a interoperabilidade. Não invente uma transformação.

## Fontes

- [Novo projeto](https://docs.bonsaibim.org/studio/guides/authoring/starting_new_project.html)
- [Criar um modelo](https://docs.bonsaibim.org/studio/quickstart/create_model.html)
- [Geometria e representações](https://docs.bonsaibim.org/studio/guides/authoring/understanding_ifc/geometry_and_representations.html)
- [Materiais](https://docs.bonsaibim.org/studio/guides/authoring/advanced_modeling/material_assignment.html)
- [Georreferenciamento](https://docs.bonsaibim.org/studio/guides/authoring/advanced_modeling/georeferencing.html)
