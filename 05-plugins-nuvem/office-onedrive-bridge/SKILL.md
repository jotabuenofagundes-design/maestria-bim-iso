---
name: office-onedrive-bridge
description: >
  Plugin e habilidade de acesso aos programas do Pacote Office (Word .docx, Excel .xlsx,
  PowerPoint .pptx) e ao Microsoft OneDrive via Microsoft Graph API com credencial segura
  no cofre ($MS_GRAPH_TOKEN), além de preparo de arquivos 3D/CAD para visualização no
  https://3dviewer.net/index.html.
version: "1.0.0"
compatibility: "Universal (CLI Python + Microsoft Graph REST API)"
---

# Plugin: Acesso ao Pacote Office & Microsoft OneDrive

## 1. Segurança e Autenticação (Cofre)
- **Nunca** peça nem armazene e-mail/senha em texto plano no chat ou no código.
- Utilize exclusivamente o token OAuth Bearer do Microsoft Graph salvo no cofre seguro na variável de ambiente `MS_GRAPH_TOKEN` (restrito ao host `graph.microsoft.com`).
- Para contas Microsoft pessoais (ex.: `Josejane – Pessoal`), gere um token OAuth com escopos `Files.Read` / `Files.ReadWrite` (via Microsoft Graph Explorer ou App Registration no Entra ID) e salve-o no cofre seguro.

## 2. Capacidades do Plugin
1. **OneDrive (Microsoft Graph API):**
   - Listar pastas e arquivos: `python3 office_onedrive_cli.py onedrive-list --path "/"`
   - Buscar projeto por nome (ex.: `CARIMBO UEG` ou projeto): `python3 office_onedrive_cli.py onedrive-search --query "CARIMBO UEG"`
   - Baixar arquivo do OneDrive: `python3 office_onedrive_cli.py onedrive-download --item-id "<ID>" --out "./arquivo.dwg"`
2. **Pacote Office (Leitura e Extração):**
   - **Word (`.docx`):** extrai parágrafos e tabelas (`read-office --file memorial.docx`).
   - **Excel (`.xlsx`):** extrai abas, quadros de áreas, esquadrias e planilhas orçamentárias (`read-office --file quadro.xlsx`).
   - **PowerPoint (`.pptx`):** extrai textos e títulos de slides (`read-office --file apresentacao.pptx`).
3. **Visualização no 3DViewer (`https://3dviewer.net/index.html`):**
   - Valida a extensão do arquivo: o `3dviewer.net` suporta formatos 3D (`.ifc`, `.obj`, `.stl`, `.glb`, `.gltf`, `.3dm`, `.fbx`, `.dae`, `.step`, `.iges`).
   - Para arquivos **`.dwg`** (formato proprietário 2D/3D da Autodesk), o plugin alerta que é necessário exportar/converter para **`.dxf`** (para leitura vetorial 2D) ou **`.ifc`/`.obj`/`.glb`** (para visualização 3D no `3dviewer.net`).
