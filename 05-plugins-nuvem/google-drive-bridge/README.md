# Plugin Google Drive & Workspace Bridge

Plugin de integração com suas contas conectadas do **Google Drive** (`gdrive`), **Google Docs** (`gdocs`), **Google Sheets** (`gsheets`) e **Google Slides** (`gslides`).

## Pré-requisito
- Manter os plugins oficiais `gdrive`, `gdocs`, `gsheets` e `gslides` conectados na sua conta Antigravity (nenhuma senha ou chave precisa ser salva no código).

## Exemplos de Comandos

```bash
# Pesquisar arquivos de projeto ou carimbo no Google Drive
gdrive readonly search --name-contains "CARIMBO"

# Listar arquivos na raiz ou modificados recentemente
gdrive readonly ls
gdrive readonly recent

# Baixar arquivo para auditoria local
gdrive readonly download "<FILE_ID>" -o "./projeto.dwg"

# Enviar relatório de inconsistências para o Google Drive
gdrive mutate upload "./relatorio_inconsistencias.md"
```
