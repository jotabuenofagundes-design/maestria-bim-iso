#!/usr/bin/env python3
"""
Pré-verificação de arquivos IFC exportados pelos programas ACCA (Edificius, EdiLus-BRASIL)
antes do clash 3D (Gate 4) e do envio ao usBIM.

Lê o arquivo STEP (ISO 10303-21) em fluxo contínuo, linha a linha: memória O(k), onde k é o
número de classes IFC distintas, e tempo O(n) no tamanho do arquivo. Por isso funciona com
modelos de vários GB. Usa só a biblioteca padrão do Python (3.9+).

Uso:
    python3 verificar_ifc_acca.py ARQ.ifc EST.ifc [--json relatorio.json]

Códigos de saída: 0 = aprovado, 1 = reprovação bloqueante, 2 = erro de uso ou leitura.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

ESQUEMAS_ACEITOS = {"IFC2X3", "IFC4", "IFC4X3", "IFC4X3_ADD2"}

# Classes contadas no relatório (as demais entram só no total).
CLASSES_CONSTRUTIVAS = (
    "IFCWALL", "IFCWALLSTANDARDCASE", "IFCSLAB", "IFCCOLUMN", "IFCBEAM", "IFCFOOTING",
    "IFCPILE", "IFCDOOR", "IFCWINDOW", "IFCSTAIR", "IFCROOF", "IFCRAILING",
    "IFCPIPESEGMENT", "IFCFLOWSEGMENT", "IFCOPENINGELEMENT", "IFCSPACE",
)

RE_ENTIDADE = re.compile(r"#\d+\s*=\s*(IFC[A-Z0-9_]+)\s*\(", re.IGNORECASE)
RE_ESQUEMA = re.compile(r"FILE_SCHEMA\s*\(\s*\(\s*'([^']*)'", re.IGNORECASE)
RE_FILE_NAME = re.compile(r"FILE_NAME\s*\((.*)\)\s*;", re.IGNORECASE | re.DOTALL)
RE_STRING = re.compile(r"'((?:[^']|'')*)'")
RE_UNIDADE_COMPR = re.compile(
    r"IFCSIUNIT\s*\(\s*\*\s*,\s*\.LENGTHUNIT\.\s*,\s*(\$|\.[A-Z]+\.)\s*,\s*\.([A-Z]+)\.\s*\)",
    re.IGNORECASE,
)
RE_APLICACAO = re.compile(r"IFCAPPLICATION\s*\((.*)\)\s*;", re.IGNORECASE)

TAMANHO_BLOCO_HASH = 1 << 20


def _strings_step(trecho: str) -> List[str]:
    """Extrai os literais de texto de um trecho STEP ('' representa um apóstrofo)."""
    return [s.replace("''", "'") for s in RE_STRING.findall(trecho)]


def analisar_ifc(caminho: Path) -> Dict[str, object]:
    """Lê o IFC uma vez e devolve fatos brutos (sem julgamento de aprovação)."""
    contagem: Counter = Counter()
    sha = hashlib.sha256()
    esquema: Optional[str] = None
    cabecalho_iso = False
    file_name: List[str] = []
    aplicacoes: List[List[str]] = []
    unidade: Optional[Dict[str, str]] = None

    em_cabecalho = False
    buffer_cabecalho = ""

    with caminho.open("rb") as fh:
        for num, linha_b in enumerate(fh):
            sha.update(linha_b)
            linha = linha_b.decode("latin-1")
            if num == 0 and linha.strip().upper().startswith("ISO-10303-21"):
                cabecalho_iso = True

            maiusc = linha.upper()
            if "HEADER;" in maiusc:
                em_cabecalho = True
            if em_cabecalho:
                buffer_cabecalho += linha
                if "ENDSEC;" in maiusc:
                    em_cabecalho = False
                    m = RE_ESQUEMA.search(buffer_cabecalho)
                    if m:
                        esquema = m.group(1).strip().upper()
                    m = RE_FILE_NAME.search(buffer_cabecalho)
                    if m:
                        file_name = _strings_step(m.group(1))
                continue

            for m in RE_ENTIDADE.finditer(linha):
                contagem[m.group(1).upper()] += 1

            if unidade is None and "LENGTHUNIT" in maiusc:
                m = RE_UNIDADE_COMPR.search(linha)
                if m:
                    prefixo = m.group(1).strip(".").upper()
                    unidade = {"prefixo": "" if prefixo == "$" else prefixo, "nome": m.group(2).upper()}

            if "IFCAPPLICATION" in maiusc:
                m = RE_APLICACAO.search(linha)
                if m:
                    aplicacoes.append(_strings_step(m.group(1)))

    sistema_origem = file_name[5] if len(file_name) > 5 else ""
    return {
        "cabecalho_iso": cabecalho_iso,
        "esquema": esquema,
        "file_name": file_name,
        "sistema_origem": sistema_origem,
        "aplicacoes": aplicacoes,
        "unidade_comprimento": unidade,
        "contagem": contagem,
        "sha256": sha.hexdigest(),
    }


def avaliar(caminho: Path) -> Dict[str, object]:
    """Aplica as regras MaestrIA e devolve o relatório de um arquivo."""
    bloqueantes: List[str] = []
    alertas: List[str] = []
    relatorio: Dict[str, object] = {"arquivo": str(caminho)}

    if caminho.suffix.lower() != ".ifc":
        bloqueantes.append(
            f"Extensão '{caminho.suffix}' não suportada: exporte em .ifc (STEP). "
            "Arquivos .ifczip ou .ifcxml devem ser convertidos antes."
        )
        relatorio.update(situacao="REPROVADO", bloqueantes=bloqueantes, alertas=alertas)
        return relatorio

    fatos = analisar_ifc(caminho)
    contagem: Counter = fatos["contagem"]  # type: ignore[assignment]

    if not fatos["cabecalho_iso"]:
        bloqueantes.append("Cabeçalho 'ISO-10303-21' ausente: o arquivo não é um IFC STEP válido.")

    esquema = fatos["esquema"]
    if not esquema:
        bloqueantes.append("FILE_SCHEMA ausente no cabeçalho.")
    elif esquema not in ESQUEMAS_ACEITOS:
        bloqueantes.append(f"Esquema '{esquema}' fora dos aceitos: {sorted(ESQUEMAS_ACEITOS)}.")

    n_proj = contagem.get("IFCPROJECT", 0)
    if n_proj != 1:
        bloqueantes.append(f"Esperado exatamente 1 IfcProject; encontrado {n_proj}.")
    if contagem.get("IFCBUILDINGSTOREY", 0) == 0:
        bloqueantes.append("Nenhum IfcBuildingStorey: os pavimentos não foram exportados.")
    for classe in ("IFCSITE", "IFCBUILDING"):
        if contagem.get(classe, 0) == 0:
            alertas.append(f"{classe} ausente: a estrutura espacial está incompleta.")

    unidade = fatos["unidade_comprimento"]
    if unidade is None:
        bloqueantes.append("Unidade de comprimento (IfcSIUnit LENGTHUNIT) não declarada.")
    elif unidade["nome"] != "METRE" or unidade["prefixo"] not in ("", "MILLI", "CENTI"):
        bloqueantes.append(f"Unidade de comprimento inesperada: {unidade}. Use metro ou milímetro.")
    elif unidade["prefixo"] != "":
        nome_pt = {"MILLI": "milímetro", "CENTI": "centímetro"}[unidade["prefixo"]]
        alertas.append(
            f"Unidade em {nome_pt}: o motor de clash converte para SI (m); "
            "confirme a conversão no relatório de clash."
        )

    if contagem.get("IFCOPENINGELEMENT", 0) == 0:
        alertas.append("Nenhum IfcOpeningElement: luvas e aberturas não serão conferidas no Gate 4.")

    origem = " ".join([str(fatos["sistema_origem"])] + [" ".join(a) for a in fatos["aplicacoes"]])  # type: ignore[arg-type]
    eh_acca = bool(re.search(r"ACCA|EDIFICIUS|EDILUS|USBIM", origem, re.IGNORECASE))
    if not eh_acca:
        alertas.append("Programa de origem não identificado como ACCA: confira a rastreabilidade.")

    relatorio.update(
        situacao="REPROVADO" if bloqueantes else "APROVADO",
        esquema=esquema,
        sistema_origem=fatos["sistema_origem"],
        aplicacoes=fatos["aplicacoes"],
        origem_acca=eh_acca,
        unidade_comprimento=unidade,
        total_entidades=sum(contagem.values()),
        estrutura_espacial={
            c: contagem.get(c, 0) for c in ("IFCPROJECT", "IFCSITE", "IFCBUILDING", "IFCBUILDINGSTOREY")
        },
        classes_construtivas={c: contagem[c] for c in CLASSES_CONSTRUTIVAS if contagem.get(c)},
        sha256=fatos["sha256"],
        bloqueantes=bloqueantes,
        alertas=alertas,
    )
    return relatorio


def _imprimir(rel: Dict[str, object]) -> None:
    print(f"\n== {rel['arquivo']}  →  {rel['situacao']}")
    for chave in ("esquema", "sistema_origem", "unidade_comprimento", "total_entidades", "sha256"):
        if chave in rel:
            print(f"   {chave}: {rel[chave]}")
    if rel.get("classes_construtivas"):
        print(f"   classes: {rel['classes_construtivas']}")
    for b in rel["bloqueantes"]:  # type: ignore[union-attr]
        print(f"   [BLOQUEANTE] {b}")
    for a in rel["alertas"]:  # type: ignore[union-attr]
        print(f"   [ALERTA] {a}")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Pré-verificação de IFC exportado por programas ACCA.")
    ap.add_argument("arquivos", nargs="+", type=Path, help="Arquivos .ifc a verificar")
    ap.add_argument("--json", type=Path, help="Grava o relatório consolidado em JSON")
    args = ap.parse_args(argv)

    relatorios = []
    for caminho in args.arquivos:
        if not caminho.is_file():
            print(f"Erro: arquivo não encontrado: {caminho}", file=sys.stderr)
            return 2
        try:
            rel = avaliar(caminho)
        except OSError as exc:
            print(f"Erro ao ler {caminho}: {exc}", file=sys.stderr)
            return 2
        relatorios.append(rel)
        _imprimir(rel)

    aprovado = all(r["situacao"] == "APROVADO" for r in relatorios)
    consolidado = {
        "ferramenta": "08-programas-acca/verificar_ifc_acca.py",
        "situacao_geral": "APROVADO" if aprovado else "REPROVADO",
        "arquivos": relatorios,
    }
    if args.json:
        args.json.write_text(json.dumps(consolidado, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nRelatório JSON: {args.json}")
    print(f"\nSituação geral: {consolidado['situacao_geral']}")
    return 0 if aprovado else 1


if __name__ == "__main__":
    sys.exit(main())
