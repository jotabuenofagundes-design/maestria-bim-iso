# Plugin Office & OneDrive Bridge

Plugin portátil em Python (biblioteca padrão, sem dependências externas) para:
- **Microsoft OneDrive (Graph API):** listar, buscar e baixar arquivos usando token OAuth Bearer salvo no cofre (`MS_GRAPH_TOKEN`).
- **Pacote Office:** ler e extrair textos/tabelas de **Word (`.docx`)**, **Excel (`.xlsx`)** e **PowerPoint (`.pptx`)**.
- **3DViewer (`https://3dviewer.net/index.html`):** validar compatibilidade de extensões 3D/CAD.

## Uso Rápido

```bash
# Listar raiz do OneDrive (requer MS_GRAPH_TOKEN no cofre)
python3 office_onedrive_cli.py onedrive-list --path "/"

# Buscar projeto no OneDrive
python3 office_onedrive_cli.py onedrive-search --query "CARIMBO UEG"

# Baixar item do OneDrive
python3 office_onedrive_cli.py onedrive-download --item-id "<ITEM_ID>" --out "./projeto.dwg"

# Ler arquivos do Pacote Office (Word, Excel, PowerPoint)
python3 office_onedrive_cli.py read-office --file memorial.docx
python3 office_onedrive_cli.py read-office --file quadro_areas.xlsx
python3 office_onedrive_cli.py read-office --file apresentacao.pptx

# Verificar compatibilidade com https://3dviewer.net/index.html
python3 office_onedrive_cli.py check-3dviewer --file "CARIMBO UEG (2).dwg"
```
