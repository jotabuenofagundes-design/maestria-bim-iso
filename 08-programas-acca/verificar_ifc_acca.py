#!/usr/bin/env python3
"""
Pré-verificação de arquivos IFC exportados pelos programas ACCA (Edificius, EdiLus-BRASIL)
antes do clash 3D (Gate 4) e do envio ao usBIM.

Lê o arquivo STEP (ISO 10303-21) em fluxo contínuo e o divide em registros completos,
terminados em ';' fora de textos ('...') e comentários (/* ... */), de modo que entidades
quebradas em várias linhas são tratadas corretamente. O hash SHA-256 é calculado sobre os
bytes originais.

Complexidade: tempo O(n) no tamanho do arquivo; memória O(r + u), onde r é o maior registro
e u o número de entidades de unidade (normalmente dezenas). Só biblioteca padrão (3.9+).

Uso:
    python3 verificar_ifc_acca.py ARQ.ifc EST.ifc [--json relatorio.json]

Códigos de saída: 0 = aprovado, 1 = reprovação bloqueante, 2 = erro de uso, leitura ou escrita.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

ESQUEMAS_ACEITOS = {"IFC2X3", "IFC4", "IFC4X3", "IFC4X3_ADD2"}
PREFIXOS_ACEITOS = {"": "metro", "MILLI": "milímetro", "CENTI": "centímetro"}

CLASSES_CONSTRUTIVAS = (
    "IFCWALL", "IFCWALLSTANDARDCASE", "IFCSLAB", "IFCCOLUMN", "IFCBEAM", "IFCFOOTING",
    "IFCPILE", "IFCDOOR", "IFCWINDOW", "IFCSTAIR", "IFCROOF", "IFCRAILING",
    "IFCPIPESEGMENT", "IFCFLOWSEGMENT", "IFCOPENINGELEMENT", "IFCSPACE",
)
# Entidades guardadas por id para resolver a unidade de comprimento do projeto.
ENTIDADES_UNIDADE = {"IFCUNITASSIGNMENT", "IFCSIUNIT", "IFCCONVERSIONBASEDUNIT",
                     "IFCCONVERSIONBASEDUNITWITHOFFSET"}

TAMANHO_BLOCO = 1 << 20
RE_DELIMITADOR = re.compile(r"[;'/*]")
RE_ENTIDADE = re.compile(r"^\s*#(\d+)\s*=\s*([A-Za-z0-9_]+)\s*\((.*)\)\s*$", re.DOTALL)
RE_CABECALHO = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)\s*$", re.DOTALL)
RE_TOKEN = re.compile(
    r"\s*(?:(?P<str>'(?:[^']|'')*')|(?P<ref>#\d+)|(?P<enum>\.[A-Za-z0-9_]+\.)"
    r"|(?P<num>[+-]?(?:\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?))"
    r"|(?P<kw>[A-Za-z_][A-Za-z0-9_]*)|(?P<sym>[(),$*]))"
)


# ---------------------------------------------------------------------------
# Leitura de registros
# ---------------------------------------------------------------------------
def registros_step(fh, sha) -> Iterator[str]:
    """Divide o fluxo em registros STEP, ignorando ';' dentro de textos e comentários.

    O escape '' dentro de texto funciona por alternância: fechar e reabrir o texto
    resulta no mesmo estado, então não é preciso olhar o caractere seguinte.
    """
    em_texto = False
    em_comentario = False
    anterior = ""          # último caractere do bloco anterior (para '/*' e '*/' na fronteira)
    partes: List[str] = []
    while True:
        bloco_b = fh.read(TAMANHO_BLOCO)
        if not bloco_b:
            break
        sha.update(bloco_b)
        bloco = bloco_b.decode("latin-1")
        inicio = 0
        for m in RE_DELIMITADOR.finditer(bloco):
            c, pos = m.group(), m.start()
            antes = bloco[pos - 1] if pos > 0 else anterior
            if em_comentario:
                if c == "/" and antes == "*":
                    em_comentario = False
                    inicio = pos + 1
                continue
            if c == "'":
                em_texto = not em_texto
            elif em_texto:
                continue
            elif c == "*" and antes == "/":
                trecho = bloco[inicio:pos - 1] if pos > 0 else ""
                if pos == 0 and partes:          # a '/' ficou no bloco anterior
                    partes[-1] = partes[-1][:-1]
                partes.append(trecho)
                em_comentario = True
            elif c == ";":
                partes.append(bloco[inicio:pos])
                yield "".join(partes)
                partes = []
                inicio = pos + 1
        if not em_comentario:
            partes.append(bloco[inicio:])
        anterior = bloco[-1]
    resto = "".join(partes).strip()
    if resto:
        yield resto


# ---------------------------------------------------------------------------
# Interpretação de parâmetros STEP
# ---------------------------------------------------------------------------
def analisar_parametros(texto: str) -> List[Any]:
    """Converte a lista de parâmetros STEP em listas Python aninhadas.

    Textos viram str (com '' desfeito), referências '#n', enumerações '.X.',
    números float, '$' None, '*' '*', e valores tipados ('IFCLABEL', [args]).
    """
    tokens = [(m.lastgroup, m.group(m.lastgroup)) for m in RE_TOKEN.finditer(texto) if m.lastgroup]
    pos = 0

    def valor() -> Any:
        nonlocal pos
        tipo, t = tokens[pos]
        pos += 1
        if tipo == "str":
            return t[1:-1].replace("''", "'")
        if tipo == "num":
            return float(t)
        if tipo in ("ref", "enum"):
            return t.upper() if tipo == "enum" else t
        if tipo == "kw":
            if pos < len(tokens) and tokens[pos] == ("sym", "("):
                pos += 1
                return (t.upper(), lista())
            return t
        if t == "(":
            return lista()
        if t == "$":
            return None
        if t == "*":
            return "*"
        raise ValueError(f"Símbolo inesperado {t!r}")

    def lista() -> List[Any]:
        nonlocal pos
        itens: List[Any] = []
        while pos < len(tokens):
            if tokens[pos] == ("sym", ")"):
                pos += 1
                return itens
            if tokens[pos] == ("sym", ","):
                pos += 1
                continue
            itens.append(valor())
        return itens

    resultado = []
    while pos < len(tokens):
        if tokens[pos] == ("sym", ","):
            pos += 1
            continue
        resultado.append(valor())
    return resultado


# ---------------------------------------------------------------------------
# Análise do arquivo
# ---------------------------------------------------------------------------
def _resolver_unidade(projetos: List[List[Any]], unidades: Dict[str, Tuple[str, str]]) -> Tuple[Optional[Dict[str, str]], Optional[str]]:
    """Segue IfcProject.UnitsInContext → IfcUnitAssignment → unidade de comprimento.

    Devolve (unidade, problema). unidade = {'tipo','prefixo','nome'}.
    """
    if len(projetos) != 1:
        return None, None  # o problema de quantidade de IfcProject é relatado à parte
    args = projetos[0]
    ref = args[8] if len(args) > 8 else None
    if not isinstance(ref, str) or not ref.startswith("#"):
        return None, "IfcProject sem UnitsInContext (unidades do projeto não declaradas)."
    alvo = unidades.get(ref)
    if alvo is None or alvo[0] != "IFCUNITASSIGNMENT":
        return None, f"UnitsInContext {ref} não aponta para um IfcUnitAssignment."
    lista = analisar_parametros(alvo[1])
    refs = lista[0] if lista and isinstance(lista[0], list) else []
    for r in refs:
        ent = unidades.get(r) if isinstance(r, str) else None
        if ent is None:
            continue
        tipo, bruto = ent
        a = analisar_parametros(bruto)
        if tipo == "IFCSIUNIT" and len(a) >= 4 and a[1] == ".LENGTHUNIT.":
            prefixo = a[2].strip(".") if isinstance(a[2], str) else ""
            return {"tipo": "IFCSIUNIT", "prefixo": prefixo, "nome": str(a[3]).strip(".")}, None
        if tipo.startswith("IFCCONVERSIONBASEDUNIT") and len(a) >= 3 and a[1] == ".LENGTHUNIT.":
            return {"tipo": tipo, "prefixo": "", "nome": str(a[2]).upper()}, None
    return None, "IfcUnitAssignment do projeto não contém unidade de comprimento."


def analisar_ifc(caminho: Path) -> Dict[str, Any]:
    """Lê o IFC uma vez e devolve fatos brutos (sem julgamento de aprovação)."""
    contagem: Counter = Counter()
    sha = hashlib.sha256()
    cabecalho: Dict[str, List[Any]] = {}
    projetos: List[List[Any]] = []
    aplicacoes: List[List[Any]] = []
    unidades: Dict[str, Tuple[str, str]] = {}
    primeiro_registro: Optional[str] = None

    with caminho.open("rb") as fh:
        for reg in registros_step(fh, sha):
            if primeiro_registro is None:
                primeiro_registro = reg.strip().upper()
            m = RE_ENTIDADE.match(reg)
            if m:
                ident, tipo, args = "#" + m.group(1), m.group(2).upper(), m.group(3)
                contagem[tipo] += 1
                if tipo == "IFCPROJECT":
                    projetos.append(analisar_parametros(args))
                elif tipo == "IFCAPPLICATION":
                    aplicacoes.append(analisar_parametros(args))
                elif tipo in ENTIDADES_UNIDADE:
                    unidades[ident] = (tipo, args)
                continue
            m = RE_CABECALHO.match(reg)
            if m and m.group(1).upper() in ("FILE_NAME", "FILE_SCHEMA", "FILE_DESCRIPTION"):
                cabecalho.setdefault(m.group(1).upper(), analisar_parametros(m.group(2)))

    esquema = None
    fs = cabecalho.get("FILE_SCHEMA")
    if fs and isinstance(fs[0], list) and fs[0] and isinstance(fs[0][0], str):
        esquema = fs[0][0].strip().upper()

    fn = cabecalho.get("FILE_NAME", [])
    # FILE_NAME(name, time_stamp, (author), (organization), preprocessor, originating_system, authorization)
    sistema_origem = fn[5] if len(fn) > 5 and isinstance(fn[5], str) else ""

    unidade, problema_unidade = _resolver_unidade(projetos, unidades)
    return {
        "cabecalho_iso": primeiro_registro == "ISO-10303-21",
        "esquema": esquema,
        "sistema_origem": sistema_origem,
        "aplicacoes": [[a for a in ap if isinstance(a, str) and not a.startswith("#")] for ap in aplicacoes],
        "unidade_comprimento": unidade,
        "problema_unidade": problema_unidade,
        "contagem": contagem,
        "sha256": sha.hexdigest(),
    }


# ---------------------------------------------------------------------------
# Regras MaestrIA
# ---------------------------------------------------------------------------
def avaliar(caminho: Path) -> Dict[str, Any]:
    """Aplica as regras MaestrIA e devolve o relatório de um arquivo."""
    bloqueantes: List[str] = []
    alertas: List[str] = []
    relatorio: Dict[str, Any] = {"arquivo": str(caminho)}

    if caminho.suffix.lower() != ".ifc":
        bloqueantes.append(
            f"Extensão '{caminho.suffix}' não suportada: exporte em .ifc (STEP). "
            "Arquivos .ifczip ou .ifcxml devem ser convertidos antes."
        )
        relatorio.update(situacao="REPROVADO", bloqueantes=bloqueantes, alertas=alertas)
        return relatorio

    fatos = analisar_ifc(caminho)
    contagem: Counter = fatos["contagem"]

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
    if fatos["problema_unidade"]:
        bloqueantes.append(fatos["problema_unidade"])
    elif unidade is None and n_proj == 1:
        bloqueantes.append("Unidade de comprimento do projeto não encontrada.")
    elif unidade is not None:
        if unidade["tipo"] != "IFCSIUNIT" or unidade["nome"] != "METRE" or unidade["prefixo"] not in PREFIXOS_ACEITOS:
            bloqueantes.append(
                f"Unidade de comprimento do projeto não suportada pelo motor de clash: {unidade}. "
                "Exporte em metro ou milímetro."
            )
        elif unidade["prefixo"]:
            alertas.append(
                f"Unidade em {PREFIXOS_ACEITOS[unidade['prefixo']]}: o motor de clash converte para SI (m); "
                "confirme a conversão no relatório de clash."
            )

    if contagem.get("IFCOPENINGELEMENT", 0) == 0:
        alertas.append("Nenhum IfcOpeningElement: luvas e aberturas não serão conferidas no Gate 4.")

    origem = " ".join([fatos["sistema_origem"]] + [" ".join(a) for a in fatos["aplicacoes"]])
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


# ---------------------------------------------------------------------------
# Linha de comando
# ---------------------------------------------------------------------------
def _mesmo_arquivo(a: Path, b: Path) -> bool:
    """Compara pelo caminho real e, se ambos existem, pelo inode (cobre links)."""
    try:
        if a.resolve() == b.resolve():
            return True
        return a.exists() and b.exists() and os.path.samefile(a, b)
    except OSError:
        return False


def _imprimir(rel: Dict[str, Any]) -> None:
    print(f"\n== {rel['arquivo']}  →  {rel['situacao']}")
    for chave in ("esquema", "sistema_origem", "unidade_comprimento", "total_entidades", "sha256"):
        if chave in rel:
            print(f"   {chave}: {rel[chave]}")
    if rel.get("classes_construtivas"):
        print(f"   classes: {rel['classes_construtivas']}")
    for b in rel["bloqueantes"]:
        print(f"   [BLOQUEANTE] {b}")
    for a in rel["alertas"]:
        print(f"   [ALERTA] {a}")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Pré-verificação de IFC exportado por programas ACCA.")
    ap.add_argument("arquivos", nargs="+", type=Path, help="Arquivos .ifc a verificar")
    ap.add_argument("--json", type=Path, help="Grava o relatório consolidado em JSON")
    args = ap.parse_args(argv)

    if args.json and any(_mesmo_arquivo(args.json, e) for e in args.arquivos):
        print(f"Erro: o destino --json ({args.json}) é um dos arquivos de entrada.", file=sys.stderr)
        return 2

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
        try:
            args.json.write_text(json.dumps(consolidado, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            print(f"Erro ao gravar o relatório JSON {args.json}: {exc}", file=sys.stderr)
            return 2
        print(f"\nRelatório JSON: {args.json}")
    print(f"\nSituação geral: {consolidado['situacao_geral']}")
    return 0 if aprovado else 1


if __name__ == "__main__":
    sys.exit(main())
