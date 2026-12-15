#!/usr/bin/env python3
"""Ferramenta de desenho técnico 3D (plugin local, sem chave de API).

Subcomandos:
  verificar <modelo> [--unidade UN]
                                Valida formato, integridade da malha e compatibilidade 3D.
  info <modelo> [--unidade UN]  Dimensões, caixa envolvente, volume, área, unidade e integridade.
  vistas <modelo> [--saida DIR] [--unidade UN] [--todas-arestas]
                                Vistas ortográficas (frontal, superior, lateral) em SVG com cotas.
  visualizador <modelo> [--saida ARQ.html]
                                Página HTML autônoma com o Online 3D Viewer (3dviewer.net)
                                e o modelo embutido, para girar, aproximar e inspecionar.

Formatos lidos diretamente (info/vistas): STL (binário e ASCII), OBJ, PLY (ASCII e binário).
O visualizador aceita também os demais formatos do Online 3D Viewer:
3dm, 3ds, 3mf, amf, bim, brep, dae, fbx, fcstd, gltf/glb, ifc, iges/igs, step/stp, off, wrl.

Unidades: STL, OBJ e PLY não declaram unidade. Informe --unidade ao interpretar cotas e volume.
"""

import argparse
import base64
import html
import json
import math
import os
import struct
import sys
from collections import defaultdict

VIEWER_CDN = "https://cdn.jsdelivr.net/npm/online-3d-viewer@0.18.0/build/engine/o3dv.min.js"

FORMATOS_MALHA = {".stl", ".obj", ".ply"}

FORMATOS_VISUALIZADOR = {
    ".3dm",
    ".3ds",
    ".3mf",
    ".amf",
    ".bim",
    ".brep",
    ".dae",
    ".fbx",
    ".fcstd",
    ".glb",
    ".gltf",
    ".ifc",
    ".iges",
    ".igs",
    ".obj",
    ".off",
    ".ply",
    ".step",
    ".stl",
    ".stp",
    ".wrl",
}

PLY_TIPOS = {
    "char": ("b", 1),
    "int8": ("b", 1),
    "uchar": ("B", 1),
    "uint8": ("B", 1),
    "short": ("h", 2),
    "int16": ("h", 2),
    "ushort": ("H", 2),
    "uint16": ("H", 2),
    "int": ("i", 4),
    "int32": ("i", 4),
    "uint": ("I", 4),
    "uint32": ("I", 4),
    "float": ("f", 4),
    "float32": ("f", 4),
    "double": ("d", 8),
    "float64": ("d", 8),
}


def classificar_formato(caminho):
    """Classifica o arquivo quanto ao suporte em medição direta e visualizador."""
    ext = os.path.splitext(caminho)[1].lower()
    if ext == ".dwg":
        return {
            "extensao": ext,
            "suporta_medicao_direta": False,
            "suporta_visualizador": False,
            "situacao": "incompativel_requer_conversao",
            "mensagem": (
                "Arquivos .dwg não são lidos diretamente por esta ferramenta nem pelo "
                "Online 3D Viewer. Exporte para .ifc, .obj, .glb ou .stl para análise 3D, "
                "ou para .dxf para conferência vetorial 2D."
            ),
        }
    suporta_malha = ext in FORMATOS_MALHA
    suporta_vis = ext in FORMATOS_VISUALIZADOR
    if suporta_malha:
        return {
            "extensao": ext,
            "suporta_medicao_direta": True,
            "suporta_visualizador": True,
            "situacao": "compativel",
            "mensagem": f"Formato {ext} compatível com medição direta, vistas SVG e visualizador 3D.",
        }
    if suporta_vis:
        return {
            "extensao": ext,
            "suporta_medicao_direta": False,
            "suporta_visualizador": True,
            "situacao": "somente_visualizador",
            "mensagem": (
                f"Formato {ext} compatível com o subcomando visualizador (3dviewer.net), "
                "mas não com info/vistas diretas (que exigem STL, OBJ ou PLY)."
            ),
        }
    return {
        "extensao": ext or "(sem extensão)",
        "suporta_medicao_direta": False,
        "suporta_visualizador": False,
        "situacao": "nao_suportado",
        "mensagem": (
            f"Formato {ext or '(sem extensão)'} não suportado. "
            "Para medição direta use STL, OBJ ou PLY; para visualizador use os formatos do Online 3D Viewer."
        ),
    }


def _validar_vertice(coords, contexto="vértice"):
    if len(coords) < 3:
        raise ValueError(f"{contexto} com menos de 3 coordenadas")
    v = (float(coords[0]), float(coords[1]), float(coords[2]))
    if not all(math.isfinite(c) for c in v):
        raise ValueError(f"{contexto} possui coordenada não finita (NaN/Inf)")
    return v


def _triangular_leque(verts):
    if len(verts) < 3:
        raise ValueError("face com menos de 3 vértices")
    tris = []
    v0 = verts[0]
    for k in range(1, len(verts) - 1):
        tris.append((v0, verts[k], verts[k + 1]))
    return tris


# ---------------------------------------------------------------- leitura de malha

def ler_stl(caminho):
    with open(caminho, "rb") as f:
        dados = f.read()
    if not dados:
        raise ValueError("arquivo STL vazio")

    parece_ascii = (
        dados[:5].lower() == b"solid"
        and b"facet" in dados[:4096].lower()
        and b"endsolid" in dados.lower()
    )

    if len(dados) >= 84 and not parece_ascii:
        n = struct.unpack("<I", dados[80:84])[0]
        if n > 0 and 84 + 50 * n == len(dados):
            triangulos = []
            for i in range(n):
                base = 84 + 50 * i
                vals = struct.unpack("<12fH", dados[base:base + 50])
                a = _validar_vertice(vals[3:6], "STL binário")
                b = _validar_vertice(vals[6:9], "STL binário")
                c = _validar_vertice(vals[9:12], "STL binário")
                triangulos.append((a, b, c))
            return triangulos

    texto = dados.decode("utf-8", errors="ignore")
    triangulos = []
    verts = []
    em_loop = False
    for linha in texto.splitlines():
        partes = linha.strip().split()
        if not partes:
            continue
        cmd = partes[0].lower()
        if cmd == "facet":
            verts = []
            em_loop = False
        elif cmd == "outer" and len(partes) >= 2 and partes[1].lower() == "loop":
            verts = []
            em_loop = True
        elif cmd == "vertex":
            if len(partes) < 4:
                raise ValueError("linha vertex inválida no STL ASCII")
            verts.append(_validar_vertice(partes[1:4], "STL ASCII"))
            if not em_loop and len(verts) == 3:
                triangulos.append(tuple(verts))
                verts = []
        elif cmd == "endloop":
            if len(verts) >= 3:
                triangulos.extend(_triangular_leque(verts))
            elif verts:
                raise ValueError("loop incompleto no STL ASCII")
            verts = []
            em_loop = False
        elif cmd == "endfacet":
            if len(verts) >= 3:
                triangulos.extend(_triangular_leque(verts))
            verts = []
            em_loop = False

    if not triangulos:
        raise ValueError("STL sem triângulos legíveis")
    return triangulos


def ler_obj(caminho):
    vertices = []
    triangulos = []
    with open(caminho, "r", encoding="utf-8", errors="ignore") as f:
        for num_linha, linha in enumerate(f, start=1):
            sem_comentario = linha.split("#", 1)[0].strip()
            if not sem_comentario:
                continue
            partes = sem_comentario.split()
            if partes[0] == "v":
                if len(partes) < 4:
                    raise ValueError(f"vértice OBJ inválido na linha {num_linha}")
                vertices.append(_validar_vertice(partes[1:4], f"OBJ linha {num_linha}"))
            elif partes[0] == "f":
                if len(partes) < 4:
                    raise ValueError(f"face OBJ com menos de 3 vértices na linha {num_linha}")
                idx = []
                total_v = len(vertices)
                for p in partes[1:]:
                    token = p.split("/")[0]
                    try:
                        i = int(token)
                    except ValueError:
                        raise ValueError(f"índice OBJ inválido na linha {num_linha}: {p}")
                    if i == 0:
                        raise ValueError(f"índice OBJ 0 é inválido na linha {num_linha}")
                    pos = i - 1 if i > 0 else total_v + i
                    if pos < 0 or pos >= total_v:
                        raise ValueError(
                            f"índice OBJ {i} fora do intervalo (total de vértices: {total_v}) na linha {num_linha}"
                        )
                    idx.append(pos)
                triangulos.extend(_triangular_leque([vertices[j] for j in idx]))
    if not triangulos:
        raise ValueError("OBJ sem faces legíveis")
    return triangulos


def _parse_ply_header(f):
    linha0 = f.readline()
    if not linha0 or linha0.decode("ascii", errors="ignore").strip() != "ply":
        raise ValueError("PLY inválido: cabeçalho não inicia com 'ply'")

    formato = None
    elementos = []
    elemento_atual = None

    while True:
        raw = f.readline()
        if not raw:
            raise ValueError("PLY inválido: 'end_header' não encontrado")
        linha = raw.decode("ascii", errors="ignore").strip()
        if linha == "end_header":
            break
        if not linha:
            continue
        partes = linha.split()
        cmd = partes[0]
        if cmd == "comment" or cmd == "obj_info":
            continue
        if cmd == "format" and len(partes) >= 2:
            formato = partes[1].lower()
        elif cmd == "element" and len(partes) == 3:
            elemento_atual = {
                "nome": partes[1],
                "qtd": int(partes[2]),
                "props": [],
            }
            elementos.append(elemento_atual)
        elif cmd == "property" and elemento_atual is not None:
            if len(partes) >= 5 and partes[1] == "list":
                elemento_atual["props"].append(
                    ("list", partes[2].lower(), partes[3].lower(), partes[4])
                )
            elif len(partes) >= 3:
                elemento_atual["props"].append(("scalar", partes[1].lower(), partes[2]))

    if formato not in {"ascii", "binary_little_endian", "binary_big_endian"}:
        raise ValueError(f"formato PLY não suportado: {formato}")
    return formato, elementos


def _ler_ply_ascii(f, elementos):
    vertices = []
    triangulos = []

    def prox_tokens():
        while True:
            raw = f.readline()
            if not raw:
                raise ValueError("PLY ASCII truncado inesperadamente")
            linha = raw.decode("utf-8", errors="ignore").strip()
            if linha:
                return linha.split()

    for elem in elementos:
        nome = elem["nome"]
        qtd = elem["qtd"]
        props = elem["props"]

        if nome == "vertex":
            nomes_escalares = [p[2] if p[0] == "scalar" else p[3] for p in props]
            try:
                ix = nomes_escalares.index("x")
                iy = nomes_escalares.index("y")
                iz = nomes_escalares.index("z")
            except ValueError:
                raise ValueError("PLY sem propriedades x, y, z no elemento vertex")
            for _ in range(qtd):
                t = prox_tokens()
                if max(ix, iy, iz) >= len(t):
                    raise ValueError("linha de vértice PLY ASCII incompleta")
                vertices.append(_validar_vertice((t[ix], t[iy], t[iz]), "PLY ASCII"))
        elif nome == "face":
            pos_lista = None
            for idx_p, p in enumerate(props):
                if p[0] == "list" and p[3] in {"vertex_indices", "vertex_index"}:
                    pos_lista = idx_p
                    break
            if pos_lista is None:
                for idx_p, p in enumerate(props):
                    if p[0] == "list":
                        pos_lista = idx_p
                        break
            if pos_lista is None:
                raise ValueError("elemento face do PLY sem propriedade list")
            for _ in range(qtd):
                t = prox_tokens()
                cursor = 0
                lista_idx = None
                for idx_p, p in enumerate(props):
                    if p[0] == "scalar":
                        cursor += 1
                    else:
                        if cursor >= len(t):
                            raise ValueError("linha de face PLY ASCII incompleta")
                        n_itens = int(t[cursor])
                        cursor += 1
                        if cursor + n_itens > len(t):
                            raise ValueError("lista de vértices truncada no PLY ASCII")
                        if idx_p == pos_lista:
                            lista_idx = [int(x) for x in t[cursor:cursor + n_itens]]
                        cursor += n_itens
                if lista_idx:
                    for v_i in lista_idx:
                        if v_i < 0 or v_i >= len(vertices):
                            raise ValueError(f"índice de vértice PLY fora do intervalo: {v_i}")
                    triangulos.extend(_triangular_leque([vertices[j] for j in lista_idx]))
        else:
            for _ in range(qtd):
                prox_tokens()

    return triangulos


def _ler_bin_valor(dados, offset, endian, tipo):
    if tipo not in PLY_TIPOS:
        raise ValueError(f"tipo PLY binário não suportado: {tipo}")
    codigo, tam = PLY_TIPOS[tipo]
    if offset + tam > len(dados):
        raise ValueError("PLY binário truncado inesperadamente")
    val = struct.unpack_from(endian + codigo, dados, offset)[0]
    return val, offset + tam


def _ler_ply_binario(f, elementos, endian):
    dados = f.read()
    offset = 0
    vertices = []
    triangulos = []

    for elem in elementos:
        nome = elem["nome"]
        qtd = elem["qtd"]
        props = elem["props"]

        if nome == "vertex":
            if any(p[0] == "list" for p in props):
                raise ValueError("propriedade list inesperada em vertex PLY")
            nomes = [p[2] for p in props]
            try:
                ix = nomes.index("x")
                iy = nomes.index("y")
                iz = nomes.index("z")
            except ValueError:
                raise ValueError("PLY sem propriedades x, y, z no elemento vertex")
            fmt_str = endian + "".join(PLY_TIPOS[p[1]][0] for p in props)
            tam_reg = struct.calcsize(fmt_str)
            if offset + qtd * tam_reg > len(dados):
                raise ValueError("dados de vértices truncados no PLY binário")
            for _ in range(qtd):
                vals = struct.unpack_from(fmt_str, dados, offset)
                offset += tam_reg
                vertices.append(
                    _validar_vertice((vals[ix], vals[iy], vals[iz]), "PLY binário")
                )
        elif nome == "face":
            pos_lista = None
            for idx_p, p in enumerate(props):
                if p[0] == "list" and p[3] in {"vertex_indices", "vertex_index"}:
                    pos_lista = idx_p
                    break
            if pos_lista is None:
                for idx_p, p in enumerate(props):
                    if p[0] == "list":
                        pos_lista = idx_p
                        break
            if pos_lista is None:
                raise ValueError("elemento face do PLY sem propriedade list")
            for _ in range(qtd):
                lista_idx = None
                for idx_p, p in enumerate(props):
                    if p[0] == "scalar":
                        _, offset = _ler_bin_valor(dados, offset, endian, p[1])
                    else:
                        n_itens, offset = _ler_bin_valor(dados, offset, endian, p[1])
                        cod_item, tam_item = PLY_TIPOS[p[2]]
                        if offset + n_itens * tam_item > len(dados):
                            raise ValueError("dados de face truncados no PLY binário")
                        if idx_p == pos_lista:
                            lista_idx = list(
                                struct.unpack_from(
                                    f"{endian}{n_itens}{cod_item}", dados, offset
                                )
                            )
                        offset += n_itens * tam_item
                if lista_idx:
                    for v_i in lista_idx:
                        if v_i < 0 or v_i >= len(vertices):
                            raise ValueError(f"índice de vértice PLY fora do intervalo: {v_i}")
                    triangulos.extend(_triangular_leque([vertices[j] for j in lista_idx]))
        else:
            for _ in range(qtd):
                for p in props:
                    if p[0] == "scalar":
                        _, offset = _ler_bin_valor(dados, offset, endian, p[1])
                    else:
                        n_itens, offset = _ler_bin_valor(dados, offset, endian, p[1])
                        _, tam_item = PLY_TIPOS[p[2]]
                        if offset + n_itens * tam_item > len(dados):
                            raise ValueError("elemento auxiliar truncado no PLY binário")
                        offset += n_itens * tam_item

    return triangulos


def ler_ply(caminho):
    with open(caminho, "rb") as f:
        formato, elementos = _parse_ply_header(f)
        if formato == "ascii":
            triangulos = _ler_ply_ascii(f, elementos)
        elif formato == "binary_little_endian":
            triangulos = _ler_ply_binario(f, elementos, "<")
        else:
            triangulos = _ler_ply_binario(f, elementos, ">")

    if not triangulos:
        raise ValueError("PLY sem faces legíveis")
    return triangulos


LEITORES = {".stl": ler_stl, ".obj": ler_obj, ".ply": ler_ply}


def ler_malha(caminho):
    if not os.path.isfile(caminho):
        raise FileNotFoundError(f"arquivo não encontrado: {caminho}")
    info_fmt = classificar_formato(caminho)
    if not info_fmt["suporta_medicao_direta"]:
        raise ValueError(info_fmt["mensagem"])
    return LEITORES[info_fmt["extensao"]](caminho)


# ---------------------------------------------------------------- geometria e integridade

def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cruz(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def norma(a):
    return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)


def prod_escalar(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _quantizar_vertice(v, origem, escala):
    inv = 1.0 / escala if escala > 0.0 else 1.0
    return (
        round((v[0] - origem[0]) * inv, 6),
        round((v[1] - origem[1]) * inv, 6),
        round((v[2] - origem[2]) * inv, 6),
    )


def auditar_topologia(triangulos, origem, escala):
    arestas_nao_dir = defaultdict(int)
    semi_arestas = defaultdict(int)
    triangulos_degenerados = 0
    triangulos_validos = 0

    limiar_area = 1e-12 * max(escala * escala, 1.0)

    for a, b, c in triangulos:
        area_tri = 0.5 * norma(cruz(sub(b, a), sub(c, a)))
        qa = _quantizar_vertice(a, origem, escala)
        qb = _quantizar_vertice(b, origem, escala)
        qc = _quantizar_vertice(c, origem, escala)
        if area_tri <= limiar_area or len({qa, qb, qc}) < 3:
            triangulos_degenerados += 1
            continue
        triangulos_validos += 1
        pts = (qa, qb, qc)
        for i in range(3):
            u = pts[i]
            v = pts[(i + 1) % 3]
            chave = (u, v) if u <= v else (v, u)
            arestas_nao_dir[chave] += 1
            semi_arestas[(u, v)] += 1

    arestas_abertas = sum(1 for qtd in arestas_nao_dir.values() if qtd == 1)
    arestas_nao_variedade = sum(1 for qtd in arestas_nao_dir.values() if qtd > 2)

    orientacao_consistente = True
    for (u, v), qtd in arestas_nao_dir.items():
        if qtd == 2:
            if semi_arestas.get((u, v), 0) != 1 or semi_arestas.get((v, u), 0) != 1:
                orientacao_consistente = False
                break

    malha_fechada = (
        arestas_abertas == 0
        and arestas_nao_variedade == 0
        and triangulos_validos > 0
    )
    volume_confiavel = (
        malha_fechada and orientacao_consistente and triangulos_degenerados == 0
    )

    return {
        "triangulos_validos": triangulos_validos,
        "triangulos_degenerados": triangulos_degenerados,
        "arestas_abertas": arestas_abertas,
        "arestas_nao_variedade": arestas_nao_variedade,
        "malha_fechada": malha_fechada,
        "orientacao_consistente": orientacao_consistente,
        "volume_confiavel": volume_confiavel,
    }


def estatisticas(triangulos, unidade=None):
    mins = [float("inf")] * 3
    maxs = [float("-inf")] * 3
    for a, b, c in triangulos:
        for v in (a, b, c):
            for k in range(3):
                mins[k] = min(mins[k], v[k])
                maxs[k] = max(maxs[k], v[k])

    dims = [maxs[k] - mins[k] for k in range(3)]
    diag = norma(tuple(dims))
    origem = tuple(mins)
    escala = diag if diag > 0.0 else 1.0

    volume6 = 0.0
    area = 0.0
    for a, b, c in triangulos:
        pa = sub(a, origem)
        pb = sub(b, origem)
        pc = sub(c, origem)
        volume6 += prod_escalar(pa, cruz(pb, pc))
        area += 0.5 * norma(cruz(sub(b, a), sub(c, a)))

    integridade = auditar_topologia(triangulos, origem, escala)

    unidade_limpa = unidade.strip() if isinstance(unidade, str) and unidade.strip() else None
    alertas = []
    if not unidade_limpa:
        alertas.append(
            "Unidade não declarada no arquivo (STL/OBJ/PLY). Confirme com o usuário se está em m, cm ou mm."
        )
    if not integridade["malha_fechada"]:
        alertas.append(
            f"Malha não estanque (arestas abertas: {integridade['arestas_abertas']}, "
            f"não-variedade: {integridade['arestas_nao_variedade']}): o volume calculado é apenas indicativo."
        )
    if not integridade["orientacao_consistente"]:
        alertas.append(
            "Orientação de faces inconsistente: pode comprometer o cálculo de volume por tetraedros assinados."
        )
    if integridade["triangulos_degenerados"] > 0:
        alertas.append(
            f"Detectados {integridade['triangulos_degenerados']} triângulo(s) degenerado(s)."
        )

    return {
        "triangulos": len(triangulos),
        "unidade": unidade_limpa or "não declarada (unidade do arquivo)",
        "unidade_declarada": bool(unidade_limpa),
        "caixa_envolvente": {"min": mins, "max": maxs},
        "dimensoes_xyz": dims,
        "volume": abs(volume6) / 6.0,
        "area_superficie": area,
        "diagonal": diag,
        "integridade": integridade,
        "alertas": alertas,
    }


# ---------------------------------------------------------------- vistas SVG

VISTAS = [
    ("frontal", 0, 2, "X", "Z"),
    ("superior", 0, 1, "X", "Y"),
    ("lateral", 1, 2, "Y", "Z"),
]


def fmt(v):
    if abs(v) < 1e-12:
        return "0"
    if abs(v) >= 1000:
        s = f"{v:.1f}"
    else:
        s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in {"", "-0", "-0.0"} else s


def _normal_unitaria(tri):
    n = cruz(sub(tri[1], tri[0]), sub(tri[2], tri[0]))
    comp = norma(n)
    if comp <= 1e-15:
        return None
    return (n[0] / comp, n[1] / comp, n[2] / comp)


def _selecionar_arestas_3d(triangulos, eh, ev, todas_arestas=False):
    eixo_proj = ({0, 1, 2} - {eh, ev}).pop()
    mins = [min(v[k] for t in triangulos for v in t) for k in range(3)]
    maxs = [max(v[k] for t in triangulos for v in t) for k in range(3)]
    diag = norma(tuple(maxs[k] - mins[k] for k in range(3)))
    escala = diag if diag > 0.0 else 1.0
    origem = tuple(mins)

    grupos = defaultdict(list)
    for tri in triangulos:
        normal = _normal_unitaria(tri)
        qpts = [_quantizar_vertice(v, origem, escala) for v in tri]
        for i in range(3):
            p1, p2 = tri[i], tri[(i + 1) % 3]
            q1, q2 = qpts[i], qpts[(i + 1) % 3]
            if q1 == q2:
                continue
            chave = (q1, q2) if q1 <= q2 else (q2, q1)
            grupos[chave].append((p1, p2, normal))

    cos_limiar = math.cos(math.radians(1.0))
    arestas_2d = set()

    for entradas in grupos.values():
        p1, p2, _ = entradas[0]
        manter = False
        if todas_arestas or len(entradas) != 2:
            manter = True
        else:
            n1 = entradas[0][2]
            n2 = entradas[1][2]
            if n1 is None or n2 is None:
                manter = True
            else:
                dot = max(-1.0, min(1.0, prod_escalar(n1, n2)))
                if dot < cos_limiar:
                    manter = True
                else:
                    c1 = n1[eixo_proj]
                    c2 = n2[eixo_proj]
                    if (c1 > 1e-6 and c2 < -1e-6) or (c1 < -1e-6 and c2 > 1e-6):
                        manter = True
                    elif (abs(c1) <= 1e-6) != (abs(c2) <= 1e-6):
                        manter = True
        if manter:
            a2 = (round(p1[eh], 6), round(p1[ev], 6))
            b2 = (round(p2[eh], 6), round(p2[ev], 6))
            if a2 != b2:
                arestas_2d.add(tuple(sorted((a2, b2))))

    return sorted(arestas_2d)


def svg_vista(
    triangulos,
    nome,
    eh,
    ev,
    rot_h,
    rot_v,
    largura=900,
    altura=640,
    unidade=None,
    todas_arestas=False,
):
    margem = 100
    topo_titulo = 64
    base_rodape = 54

    pts = [(v[eh], v[ev]) for t in triangulos for v in t]
    min_h = min(p[0] for p in pts)
    max_h = max(p[0] for p in pts)
    min_v = min(p[1] for p in pts)
    max_v = max(p[1] for p in pts)

    span_h_real = max_h - min_h
    span_v_real = max_v - min_v
    span_h_esc = max(span_h_real, 1e-9)
    span_v_esc = max(span_v_real, 1e-9)

    area_w = largura - 2 * margem
    area_h = altura - topo_titulo - margem - base_rodape
    escala = min(area_w / span_h_esc, area_h / span_v_esc)

    desenho_w = span_h_real * escala
    desenho_h = span_v_real * escala
    offset_x = margem + (area_w - desenho_w) / 2.0
    offset_y = topo_titulo + (area_h - desenho_h) / 2.0

    def px(h):
        return offset_x + (h - min_h) * escala

    def py(v):
        return offset_y + desenho_h - (v - min_v) * escala

    arestas = _selecionar_arestas_3d(triangulos, eh, ev, todas_arestas=todas_arestas)
    linhas = [
        f'<line x1="{px(a[0]):.1f}" y1="{py(a[1]):.1f}" '
        f'x2="{px(b[0]):.1f}" y2="{py(b[1]):.1f}"/>'
        for a, b in arestas
    ]

    x0, x1 = px(min_h), px(max_h)
    y_topo, y_base = py(max_v), py(min_v)

    cota_h_y = y_base + 34
    cota_v_x = x0 - 34

    sufixo_un = f" {unidade.strip()}" if isinstance(unidade, str) and unidade.strip() else ""
    txt_cota_h = html.escape(f"{rot_h} = {fmt(span_h_real)}{sufixo_un}")
    txt_cota_v = html.escape(f"{rot_v} = {fmt(span_v_real)}{sufixo_un}")
    txt_titulo = html.escape(f"Vista {nome} ({rot_h} × {rot_v})")
    txt_rodape = html.escape(
        "Projeção ortográfica de conferência (ISO 128-3 / ABNT NBR 17006) — não substitui prancha executiva"
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}">
<rect width="100%" height="100%" fill="white"/>
<text x="{largura/2:.1f}" y="36" text-anchor="middle" font-family="sans-serif" font-size="20" font-weight="bold" fill="#1B365D">{txt_titulo}</text>
<g stroke="#222222" stroke-width="1.0" stroke-linecap="round">
{chr(10).join(linhas)}
</g>
<g stroke="#0F4C8C" stroke-width="1.1" fill="#0F4C8C" font-family="sans-serif" font-size="14">
<line x1="{x0:.1f}" y1="{y_base + 6:.1f}" x2="{x0:.1f}" y2="{cota_h_y + 8:.1f}" stroke-width="0.7" opacity="0.65"/>
<line x1="{x1:.1f}" y1="{y_base + 6:.1f}" x2="{x1:.1f}" y2="{cota_h_y + 8:.1f}" stroke-width="0.7" opacity="0.65"/>
<line x1="{x0:.1f}" y1="{cota_h_y:.1f}" x2="{x1:.1f}" y2="{cota_h_y:.1f}"/>
<line x1="{x0:.1f}" y1="{cota_h_y - 5:.1f}" x2="{x0:.1f}" y2="{cota_h_y + 5:.1f}"/>
<line x1="{x1:.1f}" y1="{cota_h_y - 5:.1f}" x2="{x1:.1f}" y2="{cota_h_y + 5:.1f}"/>
<text x="{(x0 + x1) / 2:.1f}" y="{cota_h_y + 22:.1f}" text-anchor="middle" stroke="none">{txt_cota_h}</text>
<line x1="{x0 - 6:.1f}" y1="{y_topo:.1f}" x2="{cota_v_x - 8:.1f}" y2="{y_topo:.1f}" stroke-width="0.7" opacity="0.65"/>
<line x1="{x0 - 6:.1f}" y1="{y_base:.1f}" x2="{cota_v_x - 8:.1f}" y2="{y_base:.1f}" stroke-width="0.7" opacity="0.65"/>
<line x1="{cota_v_x:.1f}" y1="{y_topo:.1f}" x2="{cota_v_x:.1f}" y2="{y_base:.1f}"/>
<line x1="{cota_v_x - 5:.1f}" y1="{y_topo:.1f}" x2="{cota_v_x + 5:.1f}" y2="{y_topo:.1f}"/>
<line x1="{cota_v_x - 5:.1f}" y1="{y_base:.1f}" x2="{cota_v_x + 5:.1f}" y2="{y_base:.1f}"/>
<text x="{cota_v_x - 14:.1f}" y="{(y_topo + y_base) / 2:.1f}" text-anchor="middle" stroke="none" transform="rotate(-90 {cota_v_x - 14:.1f} {(y_topo + y_base) / 2:.1f})">{txt_cota_v}</text>
</g>
<text x="{largura/2:.1f}" y="{altura - 14}" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#666666">{txt_rodape}</text>
</svg>
"""
    return svg


# ---------------------------------------------------------------- visualizador

def pagina_visualizador(caminho_modelo):
    if not os.path.isfile(caminho_modelo):
        raise FileNotFoundError(f"arquivo não encontrado: {caminho_modelo}")
    info_fmt = classificar_formato(caminho_modelo)
    if not info_fmt["suporta_visualizador"]:
        raise ValueError(info_fmt["mensagem"])
    tamanho = os.path.getsize(caminho_modelo)
    if tamanho == 0:
        raise ValueError(f"arquivo vazio: {caminho_modelo}")

    nome = os.path.basename(caminho_modelo)
    nome_html = html.escape(nome)
    nome_js = json.dumps(nome)

    with open(caminho_modelo, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Visualizador 3D — {nome_html}</title>
<style>
  body {{ margin:0; font-family:sans-serif; background:#F2F2F2; }}
  header {{ background:#0F4C8C; color:white; padding:10px 16px; font-size:16px; }}
  #viewer {{ width:100%; height:calc(100vh - 46px); display:flex; align-items:center; justify-content:center; }}
  .aviso-offline {{ max-width:560px; padding:20px; background:white; border-left:4px solid #C62828; box-shadow:0 2px 8px rgba(0,0,0,0.08); color:#222; line-height:1.5; }}
</style>
<script src="{VIEWER_CDN}"></script>
</head>
<body>
<header>Modelo: {nome_html} — arraste para girar, role para aproximar (Online 3D Viewer)</header>
<div id="viewer"></div>
<script>
  const container = document.getElementById("viewer");
  if (typeof OV === "undefined") {{
    container.innerHTML = '<div class="aviso-offline"><strong>Biblioteca Online 3D Viewer indisponível.</strong><br>Conecte-se à internet para carregar <code>online-3d-viewer@0.18.0</code> via jsDelivr ou abra o arquivo em <a href="https://3dviewer.net/" target="_blank" rel="noopener">3dviewer.net</a>.</div>';
  }} else {{
    const b64 = "{b64}";
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const arquivo = new File([bytes], {nome_js});
    const viewer = new OV.EmbeddedViewer(container, {{
      backgroundColor: new OV.RGBAColor(242, 242, 242, 255),
      defaultColor: new OV.RGBColor(15, 76, 140),
      edgeSettings: new OV.EdgeSettings(true, new OV.RGBColor(40, 40, 40), 30)
    }});
    viewer.LoadModelFromFileList([arquivo]);
  }}
</script>
</body>
</html>
"""


# ---------------------------------------------------------------- CLI

def main():
    parser = argparse.ArgumentParser(
        description="Desenho técnico 3D — verificação, medidas, vistas SVG e visualizador"
    )
    sub_parsers = parser.add_subparsers(dest="comando", required=True)

    p_ver = sub_parsers.add_parser("verificar", help="Valida formato e integridade do modelo 3D")
    p_ver.add_argument("modelo")
    p_ver.add_argument("--unidade", default=None, help="Unidade presumida (ex.: m, cm, mm)")

    p_info = sub_parsers.add_parser("info", help="Extrai dimensões, volume, área e integridade")
    p_info.add_argument("modelo")
    p_info.add_argument("--unidade", default=None, help="Unidade presumida (ex.: m, cm, mm)")

    p_vis = sub_parsers.add_parser("vistas", help="Gera vistas ortográficas SVG com cotas")
    p_vis.add_argument("modelo")
    p_vis.add_argument("--saida", default=".")
    p_vis.add_argument("--unidade", default=None, help="Unidade presumida para exibir nas cotas")
    p_vis.add_argument(
        "--todas-arestas",
        action="store_true",
        help="Mantém todas as arestas da triangulação, inclusive diagonais coplanares",
    )

    p_view = sub_parsers.add_parser("visualizador", help="Gera página HTML autônoma 3D")
    p_view.add_argument("modelo")
    p_view.add_argument("--saida", default=None)

    args = parser.parse_args()

    if args.comando == "verificar":
        if not os.path.isfile(args.modelo):
            raise FileNotFoundError(f"arquivo não encontrado: {args.modelo}")
        fmt_info = classificar_formato(args.modelo)
        resultado = {
            "arquivo": os.path.basename(args.modelo),
            "tamanho_bytes": os.path.getsize(args.modelo),
            **fmt_info,
        }
        if fmt_info["suporta_medicao_direta"]:
            tri = ler_malha(args.modelo)
            resultado["geometria"] = estatisticas(tri, unidade=args.unidade)
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        if fmt_info["situacao"] in {"incompativel_requer_conversao", "nao_suportado"}:
            sys.exit(1)

    elif args.comando == "info":
        tri = ler_malha(args.modelo)
        resultado = {"arquivo": os.path.basename(args.modelo)}
        resultado.update(estatisticas(tri, unidade=args.unidade))
        print(json.dumps(resultado, ensure_ascii=False, indent=2))

    elif args.comando == "vistas":
        tri = ler_malha(args.modelo)
        os.makedirs(args.saida, exist_ok=True)
        base = os.path.splitext(os.path.basename(args.modelo))[0]
        gerados = []
        for nome, eh, ev, rh, rv in VISTAS:
            destino = os.path.join(args.saida, f"{base}-vista-{nome}.svg")
            with open(destino, "w", encoding="utf-8") as f:
                f.write(
                    svg_vista(
                        tri,
                        nome,
                        eh,
                        ev,
                        rh,
                        rv,
                        unidade=args.unidade,
                        todas_arestas=args.todas_arestas,
                    )
                )
            gerados.append(destino)
        print(
            json.dumps(
                {
                    "vistas": gerados,
                    "unidade": args.unidade or "não declarada (unidade do arquivo)",
                    "filtro_coplanar": not args.todas_arestas,
                },
                ensure_ascii=False,
                indent=2,
            )
        )

    elif args.comando == "visualizador":
        destino = args.saida or (
            os.path.splitext(os.path.basename(args.modelo))[0] + "-visualizador.html"
        )
        pasta_pai = os.path.dirname(os.path.abspath(destino))
        if pasta_pai:
            os.makedirs(pasta_pai, exist_ok=True)
        html_out = pagina_visualizador(args.modelo)
        with open(destino, "w", encoding="utf-8") as f:
            f.write(html_out)
        tamanho = os.path.getsize(args.modelo)
        aviso = (
            "Arquivo acima de 20 MB: a página HTML embutida pode ficar pesada no navegador."
            if tamanho > 20 * 1024 * 1024
            else None
        )
        print(
            json.dumps(
                {
                    "visualizador": destino,
                    "arquivo": os.path.basename(args.modelo),
                    "tamanho_bytes": tamanho,
                    "aviso": aviso,
                },
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileNotFoundError, OSError) as e:
        print(f"erro: {e}", file=sys.stderr)
        sys.exit(1)
