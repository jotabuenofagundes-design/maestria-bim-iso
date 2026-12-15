---
name: bonsai-bim
description: >
  Use para orientar autoria e revisão de modelos IFC no Bonsai para Blender,
  incluindo configuração de projeto, classificação, geometria, propriedades,
  materiais, georreferenciamento, coordenação, documentação, custos,
  planejamento e controle de revisões com Git. Apoie a auditoria BIM do
  MaestrIA com evidências verificáveis e revisão técnica humana.
version: "1.0.0"
compatibility: "Universal para agentes de IA. Bonsai Studio para Blender."
---

# Bonsai BIM

## Objetivo

Apoie o trabalho com modelos IFC nativos no Bonsai Studio. Responda em português brasileiro e mantenha os nomes das classes e dos comandos originais quando ajudarem a localizar a função na interface.

## Fluxo de trabalho

1. Identifique a tarefa, o arquivo, a revisão, a disciplina, a versão do Blender/Bonsai e o esquema IFC. Se faltar informação indispensável, peça apenas o necessário.
2. Trabalhe em cópia quando houver edição. Registre origem, unidade, sistema de coordenadas, escopo e responsável pela revisão. Preserve o arquivo recebido.
3. Examine a estrutura espacial, as classes, os tipos, as propriedades e os relacionamentos antes de propor alterações.
4. Aplique o fluxo pertinente dos arquivos de referência. Consulte a documentação oficial quando o comando ou o comportamento depender da versão.
5. Confira o resultado no IFC salvo. Registre evidências, limitações e pendências com os identificadores dos elementos.
6. Encaminhe decisões de projeto e aprovação ao responsável técnico. Uma verificação automática isolada não comprova conformidade integral.

## Referências por tarefa

- [Autoria e geometria](referencias/autoria.md) — criação, classificação, materiais, representações e coordenadas.
- [Coordenação e validação](referencias/coordenacao.md) — verificações, interferências, BCF e registro de evidências.
- [Documentação e gestão](referencias/documentacao-gestao.md) — desenhos, quantitativos, custos, cronograma e ativos.
- [Ambiente e revisões](referencias/ambiente-revisoes.md) — instalação, Git, automação e diagnóstico.
- [Índice da documentação oficial](referencias/indice-oficial.md) — acesso às páginas do Studio consultadas.

## Regras de evidência

- Diferencie dados extraídos, cálculos e hipóteses. Informe unidades e origem.
- Use `GlobalId`, classe IFC e revisão para localizar achados. Registre a regra e a evidência de cada verificação.
- Não atribua classificação, propriedade, aprovação normativa ou coordenadas sem base verificável.
- Quando a documentação indicar recurso incompleto, confirme a disponibilidade na versão instalada.
- Não publique modelos, credenciais ou dados pessoais sem autorização e revisão do destino.

## Entrega sugerida

Apresente a identificação do modelo, o escopo examinado, os resultados, as pendências e os limites da análise. Para cada alteração proposta, registre o elemento, a justificativa e a forma de conferir o resultado.
