---
name: google-drive-bridge
description: >
  Plugin e habilidade de integração com contas do Google Drive e Google Workspace
  (Google Docs, Sheets, Slides e arquivos CAD/BIM/PDF armazenados no Drive) usando
  os CLIs oficiais autenticados (`gdrive`, `gdocs`, `gsheets`, `gslides`), para buscar,
  listar, baixar e auditar projetos e pranchas técnicas.
version: "1.0.0"
compatibility: "Antigravity (plugins oficiais gdrive, gdocs, gsheets, gslides)"
---

# Plugin: Acesso ao Google Drive & Google Workspace

## 1. Autenticação Segura
- Utiliza os plugins OAuth oficiais já conectados ao ambiente (`gdrive`, `gdocs`, `gsheets`, `gslides`), sem necessidade de expor senhas ou tokens no chat ou no repositório.
- Caso precise conectar outra conta Google ou renovar a autorização, reconecte o plugin **Google Drive** na página de Personalizações (Customizations).

## 2. Operações Suportadas
- **Buscar projetos, carimbos ou pranchas no Google Drive:**
  ```bash
  gdrive readonly search --name-contains "CARIMBO"
  ```
- **Listar arquivos da raiz ou recentes:**
  ```bash
  gdrive readonly ls
  gdrive readonly recent
  ```
- **Baixar arquivo do Google Drive (DWG, DXF, IFC, PDF, DOCX, XLSX):**
  ```bash
  gdrive readonly download "<FILE_ID>" -o "./arquivo"
  ```
- **Enviar/atualizar relatório de inconsistências ou prancha revisada no Google Drive:**
  ```bash
  gdrive mutate upload "./relatorio_inconsistencias.md"
  ```
- **Ler documentos Google Docs / Planilhas Google Sheets / Apresentações Google Slides:**
  - `gdocs` — memoriais descritivos e especificações técnicas;
  - `gsheets` — quadros de áreas, esquadrias e orçamentos;
  - `gslides` — apresentações de projeto.

## 3. Fluxo Integrado com Pranchas ISO & 3DViewer
1. Localizar e baixar o arquivo do projeto via `gdrive`.
2. Se for `.docx`/`.xlsx`/`.pptx`, extrair dados com `plugins/office-onedrive-bridge/office_onedrive_cli.py`.
3. Se for formato 3D (`.ifc`, `.obj`, `.glb`, `.stl`, `.3dm`), validar para visualização em `https://3dviewer.net/index.html`.
4. Executar auditoria técnica conforme `skills/padronizacao-pranchas-iso/SKILL.md` e gerar o **Relatório de Inconsistências**.
