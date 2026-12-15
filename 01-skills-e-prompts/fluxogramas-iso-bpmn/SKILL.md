---
name: fluxogramas-iso-bpmn
description: Habilidade normativa MaestrIA para criação, auditoria e renderização interativa de fluxogramas técnicos e de processos BIM conforme ISO 5807:1985 (confirmada 2019) e ISO/IEC 19510:2013 / OMG BPMN 2.0.2 (confirmada 2022), com catálogo completo de 35 símbolos/balões/tarefas, regras anti-deadlock, exportação draw.io (.drawio) e HTML interativo walkthrough + mapa mental.
version: "2.3.0"
---

# Skill: Fluxogramas Normativos ISO 5807:1985 + ISO/IEC 19510:2013 (BPMN 2.0.2) — MaestrIA

## 1. Base Normativa Oficial Vigente
1. **ISO 5807:1985** (Edição 1, confirmada em jan/2019 — Stage 90.93 | `https://www.iso.org/standard/11955.html`):
   - Fluxogramas clássicos de dados, programas, sistemas e recursos.
   - Símbolos obrigatórios: Terminal (cápsula), Processo (retângulo), Decisão (losango), Dados E/S (paralelogramo), Processo Predefinido/Sub-rotina (barras verticais duplas), Preparação/Setup (hexágono), Entrada Manual (trapézio topo inclinado), Operação Manual (trapézio invertido), Documento (base ondulada), Múltiplos Documentos (pilha ondulada), Banco de Dados/CDE (cilindro), Atraso/Espera ("D"), Conectores intra/extrapágina (círculo/pentágono), Anotação (colchete aberto `[`) e Modo Paralelo (barras duplas).
2. **ISO/IEC 19510:2013 / OMG BPMN 2.0.2** (confirmada pela ISO em 2022 | ISO: `https://www.iso.org/standard/62652.html` | Especificação pública gratuita OMG: `https://www.omg.org/spec/BPMN/2.0.2/`):
   - **Eventos (Círculos):** Início (borda fina), Intermediário Temporizador/Timer `⏱` (borda dupla + relógio), Limite de Erro `⚡` (borda dupla + raio), Mensagem `✉` (envelope), Fim (borda espessa 3×).
   - **Atividades / Tarefas (Retângulos arredondados com ícone no canto superior esquerdo):** Usuário `👤`, Serviço `⚙`, Script `📜`, Regra de Negócio `▦`, Manual `✋`, Subprocesso Colapsado `[+]`, Multi-Instância Paralela `|||` e Loop `↻`.
   - **Gateways (Losangos tipados):** Exclusivo XOR `✕`, Paralelo AND `+` (Fork e Join obrigatórios), Inclusivo OR `○`, Baseado em Eventos.
   - **Conectores, Swimlanes, Dados e Artefatos:** Fluxo de Sequência (seta contínua preenchida), Fluxo Padrão (`/`), Fluxo de Mensagem (tracejada + círculo aberto + seta vazada), Associação (pontilhada), Piscinas e Raias (Pool/Lanes), Objeto de Dados (folha dobrada), Data Store (cilindro) e Anotação de Texto (`[`).

## 2. Regras Obrigatórias de Execução (7PMG + ISO 5807 + ISO/IEC 19510)
1. **Direção única de leitura:** Cima → Baixo ou Esquerda → Direita. Loops de retorno devem usar setas explícitas rotuladas.
2. **Verbo + Objeto:** Toda tarefa inicia com verbo no infinitivo + objeto (ex.: *"Validar Carimbo UEG"*). Decisões devem ser perguntas objetivas com todas as saídas rotuladas (`Sim` / `Não`).
3. **Simetria Paralela Anti-Deadlock:** Todo Gateway Paralelo AND de abertura (`+` Fork) **deve** fechar com um Gateway Paralelo AND de sincronização (`+` Join) antes do próximo Stage-Gate.
4. **Separação Dados/Fluxo:** Objetos de Dados, Documentos, Data Store (CDE) e Anotações ligam-se via **Associação pontilhada**, nunca interrompendo o fluxo de sequência.
5. **Semântica Visual de Execução MaestrIA (Obrigatória em HTMLs Interativos):**
   - **Em Execução:** Laranja tracejado animado (`#f97316`, `stroke-dasharray`)
   - **Finalizado / Validado:** Azul contínuo (`#2563eb`)
   - **Interrompido / Gap / Loop de Retrabalho:** Vermelho (`#dc2626`)
   - **Não Executado / Pendente:** Cinza (`#64748b`)
6. **UX Interativa:** Fornecer modo **Walkthrough + Mapa Mental** (zoom automático no nó ativo, pan/zoom livre, botões Executar / Próximo Passo / Simular Gap / Corrigir & Retomar / Reiniciar) + arquivo editável `.drawio` (diagrams.net).

## 3. Regra Permanente de Backup MaestrIA
Toda criação ou atualização desta habilidade ou de fluxogramas derivados deve ser sincronizada no GitHub (`jotabuenofagundes-design/maestria-bim-iso` e `site-josejane-fagundes`) e no Google Drive (`MaestrIA - Backup prompt e habilidades`).
