# Espaço usBIM — Ambiente Comum de Dados ISO 19650

Modelo de estrutura de pastas para um espaço de trabalho no **usBIM** (<https://cloud.usbim.com/>), seguindo as zonas do ambiente comum de dados da ABNT NBR ISO 19650: **em elaboração → compartilhado → publicado → arquivado**.

A estrutura do projeto SLMB/UEG (Hospital Escola Veterinário) está pronta em [`saida/`](saida/):

- [`SLMB-UEG_HOSPITAL-VETERINARIO.zip`](saida/SLMB-UEG_HOSPITAL-VETERINARIO.zip) — 61 pastas, cada uma com um `LEIA-ME.txt` que explica o seu uso;
- [`SLMB-UEG_HOSPITAL-VETERINARIO_MAPA.md`](saida/SLMB-UEG_HOSPITAL-VETERINARIO_MAPA.md) — mapa completo das pastas, zonas e códigos de disciplina.

## Como Levar ao usBIM

1. Baixe e extraia o `.zip` no computador.
2. Entre no usBIM e crie o espaço de trabalho (nome sugerido: `SLMB-UEG_HOSPITAL-VETERINARIO`).
3. Abra o espaço e **arraste a pasta extraída** para a janela do navegador. Se a sua versão não aceitar envio de pastas, crie-as com "Nova pasta", seguindo o mapa.
4. Defina as permissões por zona: `01_EM_ELABORACAO/<DISC>` só para a equipe da disciplina; `03_PUBLICADO` somente leitura, com edição só pelo Responsável Técnico.

## Zonas

| Pasta | Uso |
|---|---|
| `00_GESTAO` | Plano de execução BIM, atas, matriz de responsabilidades |
| `01_EM_ELABORACAO/<DISC>` | Trabalho em andamento de cada equipe |
| `02_COMPARTILHADO/<DISC>` | IFC aprovado em `verificar_ifc_acca.py`, liberado para coordenação |
| `03_PUBLICADO/<DISC>` | Aprovado pelo RT para licitação, obra e LO (somente leitura) |
| `04_ARQUIVADO` | Revisões superadas (trilha de auditoria; nunca apagar) |
| `05_COORDENACAO` | Modelo federado, relatórios de clash, arquivos BCF do usBIM.resolver |
| `06_DOCUMENTOS_LEGAIS` | ARTs, RRTs, CERCON, processos SEI, projetos assinados |

Disciplinas (14): `TOP`, `GEO`, `ARQ`, `EST`, `MET`, `HID`, `PCI`, `CLI`, `ELE`, `ILE`, `TEL`, `GAS`, `SPDA`, `PAV`, tiradas das pastas do projeto registradas em `04-projetos/SLMB-UEG/MANIFESTO_ATUAL.json`.

## Para Outro Projeto

Copie `espaco-usbim-slmb.json`, ajuste nome, título, disciplinas e zonas, e rode:

```bash
python3 08-programas-acca/espaco-usbim/criar_espaco_usbim.py --definicao meu-projeto.json --saida saida
```

Nomes de pasta aceitam só letras sem acento, dígitos e `_ . -`, para funcionar igual no Windows, no macOS, no Linux e na nuvem.
