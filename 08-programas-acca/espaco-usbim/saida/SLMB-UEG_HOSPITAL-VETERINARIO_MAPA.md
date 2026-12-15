# Mapa do espaço usBIM — Hospital Escola Veterinário — UEG Câmpus São Luís de Montes Belos (SLMB)

```
SLMB-UEG_HOSPITAL-VETERINARIO/
    00_GESTAO/
        PLANO_EXECUCAO_BIM/
        ATAS/
        MATRIZ_RESPONSABILIDADES/
    01_EM_ELABORACAO/
        TOP/
        GEO/
        ARQ/
        EST/
        MET/
        HID/
        PCI/
        CLI/
        ELE/
        ILE/
        TEL/
        GAS/
        SPDA/
        PAV/
    02_COMPARTILHADO/
        TOP/
        GEO/
        ARQ/
        EST/
        MET/
        HID/
        PCI/
        CLI/
        ELE/
        ILE/
        TEL/
        GAS/
        SPDA/
        PAV/
    03_PUBLICADO/
        TOP/
        GEO/
        ARQ/
        EST/
        MET/
        HID/
        PCI/
        CLI/
        ELE/
        ILE/
        TEL/
        GAS/
        SPDA/
        PAV/
    04_ARQUIVADO/
        REVISOES_SUPERADAS/
    05_COORDENACAO/
        MODELO_FEDERADO/
        RELATORIOS_CLASH/
        BCF/
    06_DOCUMENTOS_LEGAIS/
        ART_RRT/
        CERCON/
        PROCESSOS_SEI/
        PROJETOS_ASSINADOS/
```

| Zona | Uso |
|---|---|
| `00_GESTAO` | Plano de execução BIM (PEB/BEP), matriz de responsabilidades, cronograma, atas e lista de entregáveis. |
| `01_EM_ELABORACAO` | Trabalho em andamento (WIP) de cada equipe. Visível só para a própria equipe; nada daqui vai para obra. |
| `02_COMPARTILHADO` | Arquivos verificados pela equipe e liberados para coordenação entre disciplinas (IFC aprovado em verificar_ifc_acca.py). |
| `03_PUBLICADO` | Arquivos aprovados pelo Responsável Técnico e autorizados para uso (licitação, obra, LO). Somente leitura. |
| `04_ARQUIVADO` | Histórico de revisões superadas. Nunca apagar: é a trilha de auditoria ISO 19650. |
| `05_COORDENACAO` | Modelo federado, relatórios de clash e pendências BCF trocadas com o usBIM.resolver. |
| `06_DOCUMENTOS_LEGAIS` | ARTs, RRTs, CERCON, processos SEI e documentos assinados. |

| Código | Disciplina |
|---|---|
| `TOP` | Levantamento planialtimétrico |
| `GEO` | Sondagem e geotecnia |
| `ARQ` | Arquitetura e implantação |
| `EST` | Estrutura de concreto e fundações |
| `MET` | Estrutura metálica |
| `HID` | Hidrossanitário |
| `PCI` | Prevenção e combate a incêndio |
| `CLI` | Climatização (ar condicionado) |
| `ELE` | Elétrico |
| `ILE` | Iluminação externa |
| `TEL` | Cabeamento estruturado |
| `GAS` | Gases |
| `SPDA` | Proteção contra descargas atmosféricas |
| `PAV` | Pavimentação e calçadas |
