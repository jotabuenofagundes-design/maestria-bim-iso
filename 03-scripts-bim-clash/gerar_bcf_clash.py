#!/usr/bin/env python3
"""Gera um arquivo BCF 2.1 (.bcfzip) com os conflitos do motor de clash.

Cada conflito escolhido vira um tópico com título, descrição, prioridade, situação,
rótulos e um ponto de vista com câmera apontada para o centro da interferência e os
dois elementos selecionados pelo GlobalId. O arquivo pode ser importado no
usBIM.resolver, no BIMcollab, no Solibri, no Bonsai e em qualquer outro
programa com BCF 2.1.

Os GlobalIds vêm do IFC analisado pelo motor. O converter_ifc_motor_clash.py
mantém os GlobalIds de origem, então os tópicos também valem no IFC original.

Uso:
    python3 gerar_bcf_clash.py --clash clash.json --ifc MODELO_MOTOR.ifc --saida pendencias.bcfzip \
        [--par "FUN x HID" --par "EST x HID"] [--nome-regex canaleta] [--excluir-regex teste] \
        [--arquivo-modelo MODELO_ORIGINAL.ifc] [--autor maestria-bim] [--rotulo R08_REV04]

Só a biblioteca padrão. Códigos de saída: 0 gerado; 1 nenhum conflito escolhido; 2 erro.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple
from xml.etree import ElementTree as ET

VERSAO = "1.0.0"
DATA_ZIP = (2026, 1, 1, 0, 0, 0)
ESPACO_UUID = uuid.UUID("6f1d3c52-4e0b-5d7a-9c11-5a2b8e0f7d10")
RE_GLOBALID = re.compile(r"^#(\d+)=(IFC[A-Z0-9]+)\('([0-3][0-9A-Za-z_$]{21})'")


class ErroBcf(Exception):
    """Erro de uso ou de dados."""


def decodificar_step(texto: str) -> str:
    """Desfaz a codificação de textos STEP (\\X2\\...\\X0\\, \\X\\HH, '' e \\\\)."""
    def x2(m: "re.Match[str]") -> str:
        hexa = m.group(1)
        unidades = [int(hexa[i:i + 4], 16) for i in range(0, len(hexa), 4)]
        return b"".join(u.to_bytes(2, "big") for u in unidades).decode("utf-16-be", errors="replace")

    texto = re.sub(r"\\X2\\((?:[0-9A-Fa-f]{4})+)\\X0\\", x2, texto)
    texto = re.sub(r"\\X\\([0-9A-Fa-f]{2})", lambda m: bytes([int(m.group(1), 16)]).decode("latin-1"), texto)
    return texto.replace("''", "'").replace("\\\\", "\\")


def ler_globalids(caminho: Path) -> Tuple[Dict[int, str], Optional[str]]:
    """Mapeia id STEP → GlobalId e devolve também o GlobalId do IfcProject."""
    mapa: Dict[int, str] = {}
    projeto = None
    with caminho.open("r", encoding="latin-1") as fh:
        for linha in fh:
            m = RE_GLOBALID.match(linha.strip())
            if m:
                mapa[int(m.group(1))] = m.group(3)
                if m.group(2) == "IFCPROJECT" and projeto is None:
                    projeto = m.group(3)
    return mapa, projeto


def escolher(conflitos: Iterable[dict], pares: Sequence[str], nome_regex: Optional[str],
             excluir_regex: Optional[str]) -> List[dict]:
    """Filtra os conflitos por par de disciplinas e por nome dos elementos."""
    pares_norm = {" x ".join(sorted(p.upper().replace("×", "X").replace(" ", "").split("X"))) for p in pares}
    inc = re.compile(nome_regex, re.IGNORECASE) if nome_regex else None
    exc = re.compile(excluir_regex, re.IGNORECASE) if excluir_regex else None
    saida = []
    for c in conflitos:
        par = " x ".join(sorted(c["pair"].upper().replace(" ", "").split("X")))
        if pares_norm and par not in pares_norm:
            continue
        nomes = [decodificar_step(c["elem_a"]["name"]), decodificar_step(c["elem_b"]["name"])]
        if inc and not any(inc.search(n) for n in nomes):
            continue
        if exc and any(exc.search(n) for n in nomes):
            continue
        saida.append(c)
    return saida


def camera(centro: Sequence[float], sobreposicao: Sequence[float]) -> Dict[str, Tuple[float, float, float]]:
    """Câmera em perspectiva a sudoeste e acima do centro, olhando para ele."""
    d = max(4.0, 3.0 * max(sobreposicao))
    posicao = (centro[0] - d, centro[1] - d, centro[2] + 0.8 * d)
    direcao = _normalizar(tuple(c - p for c, p in zip(centro, posicao)))
    lateral = _normalizar(_vetorial(direcao, (0.0, 0.0, 1.0)))
    cima = _normalizar(_vetorial(lateral, direcao))
    return {"posicao": posicao, "direcao": direcao, "cima": cima}


def _vetorial(a: Sequence[float], b: Sequence[float]) -> Tuple[float, float, float]:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _normalizar(v: Sequence[float]) -> Tuple[float, float, float]:
    n = math.sqrt(sum(x * x for x in v))
    if n == 0:
        raise ErroBcf("vetor nulo no cálculo da câmera")
    return (v[0] / n, v[1] / n, v[2] / n)


def _num(x: float) -> str:
    return f"{x:.4f}".replace(".", ",")


def _sub(pai: ET.Element, tag: str, texto: Optional[str] = None, **attrs: str) -> ET.Element:
    el = ET.SubElement(pai, tag, {k: v for k, v in attrs.items() if v is not None})
    if texto is not None:
        el.text = texto
    return el


def _ponto(pai: ET.Element, tag: str, v: Sequence[float]) -> None:
    el = _sub(pai, tag)
    for eixo, valor in zip("XYZ", v):
        _sub(el, eixo, repr(round(valor, 6)))


def _xml(raiz: ET.Element) -> bytes:
    ET.indent(raiz) if hasattr(ET, "indent") else None  # Python 3.9+
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(raiz, encoding="utf-8")


def montar_topico(c: dict, guids: Dict[int, str], projeto: Optional[str], opcoes: dict, indice: int) -> Dict[str, bytes]:
    a, b = c["elem_a"], c["elem_b"]
    ga, gb = guids.get(a["id"]), guids.get(b["id"])
    if not ga or not gb:
        raise ErroBcf(f"GlobalId não encontrado no IFC para os elementos #{a['id']} e #{b['id']}: "
                      "use o mesmo IFC analisado pelo motor")
    na, nb = decodificar_step(a["name"]), decodificar_step(b["name"])
    chave = "|".join(sorted((ga, gb)))
    guid_topico = str(uuid.uuid5(ESPACO_UUID, "topico|" + chave))
    guid_vista = str(uuid.uuid5(ESPACO_UUID, "vista|" + chave))
    ox, oy, oz = c["overlap_m"]
    cx, cy, cz = c["center_m"]

    raiz = ET.Element("Markup")
    cab = _sub(raiz, "Header")
    arq = _sub(cab, "File", IfcProject=projeto, isExternal="true")
    _sub(arq, "Filename", opcoes["arquivo_modelo"])
    _sub(arq, "Date", opcoes["data"])
    top = _sub(raiz, "Topic", Guid=guid_topico, TopicType=opcoes["tipo"], TopicStatus=opcoes["situacao"])
    disc = sorted({a["discipline"], b["discipline"]})
    _sub(top, "Title", f"Conflito {' × '.join(disc)}: {na} × {nb}")
    _sub(top, "Priority", opcoes["prioridade"])
    _sub(top, "Index", str(indice))
    for rotulo in ["Clash"] + disc + list(opcoes["rotulos"]):
        _sub(top, "Labels", rotulo)
    _sub(top, "CreationDate", opcoes["data"])
    _sub(top, "CreationAuthor", opcoes["autor"])
    _sub(top, "Description", c.get("descricao") or (
        f"Interferência detectada pelo motor de clash do repositório (clash_detection_3d.py), par {c['pair']}.\n"
        f"Elemento A: {na} ({a['discipline']}, {a['class']}, GlobalId {ga}).\n"
        f"Elemento B: {nb} ({b['discipline']}, {b['class']}, GlobalId {gb}).\n"
        f"Sobreposição das caixas envolventes: {_num(ox)} × {_num(oy)} × {_num(oz)} m "
        f"({_num(c['overlap_vol_m3'])} m³), centro em ({_num(cx)}; {_num(cy)}; {_num(cz)}) m.\n"
        "O motor compara caixas envolventes alinhadas aos eixos: confirme no modelo se a interferência "
        "é real antes de definir a solução (desvio da canaleta, rebaixo, luva ou ajuste da fundação)."
    ))
    vp = _sub(raiz, "Viewpoints", Guid=guid_vista)
    _sub(vp, "Viewpoint", "viewpoint.bcfv")

    vis = ET.Element("VisualizationInfo", Guid=guid_vista)
    comp = _sub(vis, "Components")
    sel = _sub(comp, "Selection")
    for g in (ga, gb):
        _sub(sel, "Component", IfcGuid=g)
    _sub(comp, "Visibility", DefaultVisibility="true")
    cam = camera(c["center_m"], c["overlap_m"])
    pc = _sub(vis, "PerspectiveCamera")
    _ponto(pc, "CameraViewPoint", cam["posicao"])
    _ponto(pc, "CameraDirection", cam["direcao"])
    _ponto(pc, "CameraUpVector", cam["cima"])
    _sub(pc, "FieldOfView", "60")
    return {f"{guid_topico}/markup.bcf": _xml(raiz), f"{guid_topico}/viewpoint.bcfv": _xml(vis)}


def gerar(conflitos: Sequence[dict], guids: Dict[int, str], projeto: Optional[str], opcoes: dict) -> Dict[str, bytes]:
    arquivos: Dict[str, bytes] = {}
    versao = ET.Element("Version", VersionId="2.1")
    _sub(versao, "DetailedVersion", "2.1")
    arquivos["bcf.version"] = _xml(versao)
    for i, c in enumerate(conflitos, 1):
        topico = montar_topico(c, guids, projeto, opcoes, i)
        if set(topico) & set(arquivos):
            continue  # mesmo par de elementos repetido no relatório
        arquivos.update(topico)
    return arquivos


def gravar_zip(arquivos: Dict[str, bytes], destino: Path) -> None:
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for nome in sorted(arquivos):
            info = zipfile.ZipInfo(nome, DATA_ZIP)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, arquivos[nome])


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Gera BCF 2.1 (.bcfzip) a partir do relatório do motor de clash.")
    ap.add_argument("--clash", required=True, type=Path, help="JSON do clash_detection_3d.py")
    ap.add_argument("--ifc", required=True, type=Path, help="IFC analisado pelo motor (para os GlobalIds)")
    ap.add_argument("--saida", required=True, type=Path, help="arquivo .bcfzip")
    ap.add_argument("--par", action="append", default=[], help='par de disciplinas, ex.: "FUN x HID" (repetível)')
    ap.add_argument("--nome-regex", help="mantém conflitos em que algum elemento tenha nome que case")
    ap.add_argument("--excluir-regex", help="descarta conflitos em que algum elemento tenha nome que case")
    ap.add_argument("--arquivo-modelo", help="nome do IFC de referência no cabeçalho (padrão: o --ifc)")
    ap.add_argument("--autor", default="maestria-bim", help="CreationAuthor dos tópicos")
    ap.add_argument("--prioridade", default="Crítica")
    ap.add_argument("--situacao", default="Aberta")
    ap.add_argument("--tipo", default="Conflito")
    ap.add_argument("--rotulo", action="append", default=[], help="rótulo extra (repetível)")
    args = ap.parse_args(argv)

    try:
        if args.saida.suffix.lower() != ".bcfzip":
            raise ErroBcf("a saída deve terminar em .bcfzip")
        for p in (args.clash, args.ifc):
            if not p.is_file():
                raise ErroBcf(f"arquivo não encontrado: {p}")
            if args.saida.exists() and args.saida.resolve() == p.resolve():
                raise ErroBcf(f"a saída {args.saida} é a própria entrada")
        try:
            relatorio = json.loads(args.clash.read_text(encoding="utf-8"))
            conflitos_todos = relatorio["clashes"]
        except (ValueError, KeyError, TypeError) as exc:
            raise ErroBcf(f"{args.clash} não é um relatório do motor de clash: {exc}") from exc
        try:
            escolhidos = escolher(conflitos_todos, args.par, args.nome_regex, args.excluir_regex)
        except re.error as exc:
            raise ErroBcf(f"expressão regular inválida: {exc}") from exc
        if not escolhidos:
            print("Nenhum conflito atende aos filtros; nada foi gerado.", file=sys.stderr)
            return 1
        guids, projeto = ler_globalids(args.ifc)
        opcoes = {
            "arquivo_modelo": args.arquivo_modelo or args.ifc.name,
            "data": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "autor": args.autor, "prioridade": args.prioridade, "situacao": args.situacao,
            "tipo": args.tipo, "rotulos": args.rotulo,
        }
        arquivos = gerar(escolhidos, guids, projeto, opcoes)
        gravar_zip(arquivos, args.saida)
    except ErroBcf as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"ERRO de leitura/gravação: {exc}", file=sys.stderr)
        return 2
    n = sum(1 for k in arquivos if k.endswith("markup.bcf"))
    print(f"{n} tópico(s) BCF 2.1 → {args.saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
