# 08 — Programas ACCA Software no Fluxo MaestrIA

Seção que integra os programas da **ACCA Software** (<https://www.accasoftware.com/ptb/>) ao fluxo de governança BIM, padronização ISO/ABNT e validação Stage-Gate do repositório MaestrIA.

Os programas ACCA são **comerciais, licenciados e de uso local (Windows)** ou **em nuvem (usBIM)**. Este repositório não distribui instaladores, licenças, atalhos nem credenciais: guarda apenas o **procedimento**, o **catálogo** e as **ferramentas de verificação** dos arquivos que os programas exportam.

> A ACCA não é afiliada a este repositório. Nomes de produtos pertencem aos respectivos titulares.

---

## 1. Programas em Uso (Estação UEG)

Levantados a partir dos atalhos `.lnk` da estação de trabalho (instalação padrão em `C:\ACCA\`):

| Programa | Executável (instalação padrão) | Função no fluxo MaestrIA | Saída para o repositório |
|---|---|---|---|
| **Edificius** (BIM 3D arquitetônico) | `C:\ACCA\Edificius\Edificius.exe` | Modelagem arquitetônica BIM; autoria das disciplinas ARQ. | IFC (arquitetura), PDF de pranchas, DWG/DXF |
| **Edificius-CAD** 9.00b | `C:\ACCA\.Common\Edificius-CAD\Edificius-CAD.exe` | Ambiente CAD 2D associado ao Edificius; detalhamento e pranchas. | DWG/DXF (para `02-automacao-cad/`) |
| **EdiLus-BRASIL** (BIM 3D estrutural) | `C:\ACCA\EdiLus-BRASIL\EdiLus-BRASIL.EXE` | Cálculo e modelagem estrutural (concreto armado, fundações) segundo normas brasileiras. | IFC (estrutura/fundações), memorial de cálculo PDF |
| **ACCAProxy** 6.00a | `C:\ACCA\.Common\ACCAProxy\ACCAProxy.exe` | Utilitário comum de conexão dos programas ACCA (proxy de rede para licença e atualizações). | — (configuração local, não versionar) |
| **usBIM** (aplicativo web) | Atalho do Google Chrome em modo aplicativo | Plataforma openBIM em nuvem: armazenamento, visualização e colaboração. | Arquivos baixados para validação local |

Serviços em nuvem da ACCA citados no projeto:

| Serviço | Endereço | Função |
|---|---|---|
| **usBIM** (espaços de trabalho) | `cloud.usbim.com` | Repositório em nuvem dos modelos e documentos (ambiente comum de dados, ISO 19650). |
| **usBIM.resolver** | `resolver.usbim.com` | Gestão de pendências por tópicos no padrão aberto **BCF** (buildingSMART). |
| **usBIM.codesign** | `codesign.usbim.com` | Geração de propostas arquitetônicas com IA a partir de descrição textual. |
| **My ACCA** | `my.accasoftware.com/ptb/` | Área do cliente: licenças, downloads e suporte. |

O catálogo legível por máquina está em [`programas-acca.json`](programas-acca.json).

### Atalhos Online

Atalhos prontos para os serviços em nuvem (usBIM, usBIM.resolver, usBIM.codesign, My ACCA, site da ACCA e Online 3D Viewer), gerados a partir do catálogo:

| Sistema | Pacote | Formato |
|---|---|---|
| Windows | [`atalhos-online-windows.zip`](atalhos-online/atalhos-online-windows.zip) | `.url` (abre no navegador padrão) |
| macOS | [`atalhos-online-mac.zip`](atalhos-online/atalhos-online-mac.zip) | `.webloc` |
| Linux | [`atalhos-online-linux.zip`](atalhos-online/atalhos-online-linux.zip) | `.desktop` |

Extraia o pacote na Área de Trabalho ou numa pasta de favoritos. Para atualizar depois de editar o catálogo:

```bash
python3 08-programas-acca/gerar_atalhos_online.py
```

### Espaço usBIM

Estrutura de pastas ISO 19650 pronta para o espaço do projeto SLMB/UEG: veja [`espaco-usbim/`](espaco-usbim/README.md).

---

## 2. Onde Cada Programa Entra no Stage-Gate

| Gate | Etapa MaestrIA | Programa ACCA | Verificação no repositório |
|---|---|---|---|
| 0 | Nome, memorial, gestão | usBIM.codesign (estudo preliminar, opcional) | Revisão humana obrigatória do resultado gerado por IA |
| 2 | Completude das disciplinas | Edificius (ARQ), EdiLus-BRASIL (EST/FUND) | `MANIFESTO_ATUAL.json` |
| 3 | Pranchas DXF LO | Edificius-CAD | `02-automacao-cad/` (AutoLISP, CTB ISO 128) |
| 4 | Modelo IFC e 0 clashes críticos | Edificius + EdiLus-BRASIL (IFC) | [`verificar_ifc_acca.py`](verificar_ifc_acca.py) → federação dos IFCs → `03-scripts-bim-clash/clash_detection_3d.py`. O que vai para o Gate 4 é o **modelo de autoria federado**; o IFC do `converter_ifc_motor_clash.py` é derivado só para clash e reprova no Gate 4 (seção 4.1 do guia) |
| 5 | Manifesto e coordenação | usBIM + usBIM.resolver (BCF) | Manifesto SHA-256 + tópicos BCF |

---

## 3. Fluxo de Trabalho Resumido

1. **Modelar** no Edificius (arquitetura) e no EdiLus-BRASIL (estrutura e fundações).
2. **Exportar IFC** de cada disciplina, conforme [`guia-exportacao-ifc-bcf.md`](guia-exportacao-ifc-bcf.md).
3. **Pré-verificar** cada IFC antes de qualquer envio:
   ```bash
   python3 08-programas-acca/verificar_ifc_acca.py ARQ_SLMB.ifc EST_SLMB.ifc --json relatorio_pre_ifc.json
   ```
4. **Federar** os IFCs das disciplinas num único arquivo e **detectar conflitos** nele com o motor do repositório (`03-scripts-bim-clash/clash_detection_3d.py`, que recebe um só IFC). Clash por disciplina isolada não substitui a coordenação; veja a seção 4 do guia.
5. **Publicar** no usBIM e **registrar pendências** no usBIM.resolver (BCF).
6. **Validar** o pacote com `03-scripts-bim-clash/fluxo_validacao_iso_lo.py` (Gates 0 a 5).

---

## 4. Regras de Segurança e Versionamento

- **Nunca versionar**: instaladores, chaves de licença, arquivos de configuração do ACCAProxy, atalhos `.lnk` (contêm caminhos do perfil do usuário), credenciais ou endereços internos de espaços de trabalho do usBIM.
- **Versionar**: IFCs liberados (ou seu hash SHA-256 no manifesto, quando grandes), relatórios JSON de verificação, PDFs de memorial e arquivos BCF de pendências.
- Arquivos acima de 100 MB não entram no Git comum: registrar o hash no manifesto e guardar o arquivo no usBIM ou no Google Drive.
- Resultados do usBIM.codesign são **estudos preliminares gerados por IA**: só avançam de gate após revisão e anotação do Responsável Técnico.
