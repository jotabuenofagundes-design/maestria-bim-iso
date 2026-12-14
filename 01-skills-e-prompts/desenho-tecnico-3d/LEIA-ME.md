# Pacote para o Antigravity — desenho técnico 3D e 123RF

Gerado em 14/12/2026 a pedido de Josejane Bueno Fagundes. Este pacote **não** foi
enviado ao Antigravity; o link foi entregue apenas na conversa, para ele decidir
quando e como repassar.

## 1. Desenho técnico 3D (pasta `desenho-tecnico-3d/`)

Plugin local baseado no Online 3D Viewer (https://3dviewer.net/), biblioteca
aberta `online-3d-viewer` 0.18.0 via CDN jsDelivr. Sem chave de API e sem conta.

- `SKILL.md` — habilidade estruturada (quando usar, comandos e regras).
- `bin/modelo3d.py` — ferramenta em Python, três comandos:
  - `info <modelo>`: dimensões, caixa envolvente, volume, área de superfície,
    diagonal e nº de triângulos (JSON). Lê STL (binário/ASCII), OBJ e PLY ASCII.
  - `vistas <modelo> --saida <pasta>`: vistas ortográficas frontal, superior e
    lateral em SVG, com cotas gerais.
  - `visualizador <modelo> --saida <arquivo.html>`: página HTML autônoma com o
    Online 3D Viewer e o modelo embutido; aceita IFC, STEP, glTF/GLB, 3MF, FBX,
    DAE, 3DS, 3DM, OFF, WRL, IGES, BREP, FCStd, AMF, BIM, STL, OBJ, PLY.
- `exemplo/` — viga de exemplo testada (3,00 × 0,20 × 0,40 m com bloco de apoio;
  volume 0,30 m³ conferido), com STL, três vistas SVG e visualizador HTML.

Regras que acompanham a habilidade: declarar a unidade presumida (STL/OBJ/PLY não
declaram unidade); vistas são projeção da malha para conferência, não prancha
executiva; nunca declarar "liberado para execução" sem responsável técnico,
revisão independente e ART/RRT.

## 2. 123RF — servidor MCP oficial (dados de conexão, sem segredos)

O usuário confirmou conta na 123RF com plano ativo em 14/12/2026. Dados públicos
verificados na página oficial https://www.123rf.com/mcp/ e nos metadados OAuth:

- Servidor MCP: `https://agent.123rf.com/mcp` (streamable HTTP)
- Recurso (resource): `https://agent.123rf.com/mcp`
- Emissor OAuth: `https://www.123rf.com/apicore-index`
- Autorização: `https://www.123rf.com/apicore-index/oauth/authorize`
- Token: `https://www.123rf.com/apicore-index/oauth/token`
- Registro dinâmico de cliente (RFC 7591):
  `https://www.123rf.com/apicore-index/oauth/register`
- Escopo: `mcp`; PKCE S256; método de autenticação no token: `none`
- Metadados: `https://agent.123rf.com/.well-known/oauth-protected-resource/mcp` e
  `https://www.123rf.com/.well-known/oauth-authorization-server/apicore-index`

Estado em 14/12/2026: conector `custom.123rf` preparado na Muse aguardando a
autorização OAuth do usuário pelo fluxo seguro; login de confirmação da conta
pendente no navegador. Nenhuma credencial, token ou senha consta deste pacote —
credenciais ficam somente no cofre seguro.

Uso pretendido: buscar e licenciar imagens para posts, com downloads saindo da
cota do plano e curadoria prévia de publicação (SEO, hashtags, legenda, horário).
