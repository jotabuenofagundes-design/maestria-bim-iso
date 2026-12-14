#!/usr/bin/env python3
"""Ferramenta de desenho técnico 3D (plugin local, sem chave de API).

Subcomandos:
  info <modelo>                 Dimensões, caixa envolvente, volume, área e contagens.
  vistas <modelo> [--saida DIR] Vistas ortográficas (frontal, superior, lateral) em SVG com cotas.
  visualizador <modelo> [--saida ARQ.html]
                                Página HTML autônoma com o Online 3D Viewer (3dviewer.net)
                                e o modelo embutido, para girar, aproximar e inspecionar.

Formatos lidos diretamente (info/vistas): STL (binário e ASCII), OBJ, PLY (ASCII).
O visualizador aceita também os demais formatos do Online 3D Viewer:
3dm, 3ds, 3mf, amf, bim, brep, dae, fbx, fcstd, gltf/glb, ifc, iges, step/stp, off, wrl.

Unidades: as do arquivo do modelo (o STL/OBJ não declara unidade). Informe a unidade
ao interpretar cotas e volume.
"""

import argparse
import base64
import json
import math
import os
import struct
import sys

VIEWER_CDN = "https://cdn.jsdelivr.net/npm/online-3d-viewer@0.18.0/build/engine/o3dv.min.js"


# ---------------------------------------------------------------- leitura de malha

def ler_stl(caminho):
    with open(caminho, "rb") as f:
        dados = f.read()
    triangulos = []
    if len(dados) >= 84:
        n = struct.unpack("<I", dados[80:84])[0]
        if 84 + 50 * n == len(dados):
            for i in range(n):
                base = 84 + 50 * i
                vals = struct.unpack("<12fH", dados[base:base + 50])
                triangulos.append((vals[3:6], vals[6:9], vals[9:12]))
            return triangulos
    texto = dados.decode("utf-8", errors="ignore")
    verts = []
    for linha in texto.splitlines():
        partes = linha.split()
        if len(partes) == 4 and partes[0] == "vertex":
            verts.append(tuple(float(x) for x in partes[1:4]))
            if len(verts) == 3:
                triangulos.append(tuple(verts))
                verts = []
    if not triangulos:
        raise ValueError("STL sem triângulos legíveis")
    return triangulos


def ler_obj(caminho):
    vertices = []
    triangulos = []
    with open(caminho, "r", encoding="utf-8", errors="ignore") as f:
        for linha in f:
            partes = linha.split()
            if not partes:
                continue
            if partes[0] == "v" and len(partes) >= 4:
                vertices.append(tuple(float(x) for x in partes[1:4]))
            elif partes[0] == "f" and len(partes) >= 4:
                idx = []
                for p in partes[1:]:
                    i = int(p.split("/")[0])
                    idx.append(i - 1 if i > 0 else len(vertices) + i)
                for k in range(1, len(idx) - 1):
                    triangulos.append((vertices[idx[0]], vertices[idx[k]], vertices[idx[k + 1]]))
    if not triangulos:
        raise ValueError("OBJ sem faces legíveis")
    return triangulos


def ler_ply(caminho):
    with open(caminho, "r", encoding="utf-8", errors="ignore") as f:
        linhas = f.read().splitlines()
    if not linhas or linhas[0].strip() != "ply":
        raise ValueError("PLY inválido")
    n_vert = n_face = 0
    i = 0
    while i < len(linhas) and linhas[i].strip() != "end_header":
        partes = linhas[i].split()
        if len(partes) == 3 and partes[0] == "element":
            if partes[1] == "vertex":
                n_vert = int(partes[2])
            elif partes[1] == "face":
                n_face = int(partes[2])
        if "format" in partes and "binary" in partes:
            raise ValueError("PLY binário não suportado neste leitor; exporte em ASCII")
        i += 1
    i += 1
    vertices = []
    for _ in range(n_vert):
        p = linhas[i].split()
        vertices.append(tuple(float(x) for x in p[:3]))
        i += 1
    triangulos = []
    for _ in range(n_face):
        p = linhas[i].split()
        idx = [int(x) for x in p[1:1 + int(p[0])]]
        for k in range(1, len(idx) - 1):
            triangulos.append((vertices[idx[0]], vertices[idx[k]], vertices[idx[k + 1]]))
        i += 1
    if not triangulos:
        raise ValueError("PLY sem faces legíveis")
    return triangulos


LEITORES = {".stl": ler_stl, ".obj": ler_obj, ".ply": ler_ply}


def ler_malha(caminho):
    ext = os.path.splitext(caminho)[1].lower()
    if ext not in LEITORES:
        raise ValueError(
            f"formato {ext} não é lido diretamente para info/vistas "
            "(suportados: STL, OBJ, PLY ASCII). Use o subcomando visualizador."
        )
    return LEITORES[ext](caminho)


# ---------------------------------------------------------------- geometria

def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norma(a):
    return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)


def estatisticas(triangulos):
    mins = [float("inf")] * 3
    maxs = [float("-inf")] * 3
    volume6 = 0.0
    area = 0.0
    for a, b, c in triangulos:
        for v in (a, b, c):
            for k in range(3):
                mins[k] = min(mins[k], v[k])
                maxs[k] = max(maxs[k], v[k])
        volume6 += (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        )
        area += 0.5 * norma(cruz(sub(b, a), sub(c, a)))
    dims = [maxs[k] - mins[k] for k in range(3)]
    return {
        "triangulos": len(triangulos),
        "caixa_envolvente": {"min": mins, "max": maxs},
        "dimensoes_xyz": dims,
        "volume": abs(volume6) / 6.0,
        "area_superficie": area,
        "diagonal": norma(tuple(dims)),
    }


# ---------------------------------------------------------------- vistas SVG

VISTAS = [
    ("frontal", 0, 2, "X", "Z"),
    ("superior", 0, 1, "X", "Y"),
    ("lateral", 1, 2, "Y", "Z"),
]


def fmt(v):
    return f"{v:.3f}".rstrip("0").rstrip(".") if abs(v) < 1000 else f"{v:.1f}"


def svg_vista(triangulos, nome, eh, ev, rot_h, rot_v, largura=900, altura=640):
    margem = 90
    pts = [(v[eh], v[ev]) for t in triangulos for v in t]
    min_h = min(p[0] for p in pts)
    max_h = max(p[0] for p in pts)
    min_v = min(p[1] for p in pts)
    max_v = max(p[1] for p in pts)
    span_h = max(max_h - min_h, 1e-9)
    span_v = max(max_v - min_v, 1e-9)
    escala = min((largura - 2 * margem) / span_h, (altura - 2 * margem) / span_v)

    def px(h):
        return margem + (h - min_h) * escala

    def py(v):
        return altura - margem - (v - min_v) * escala

    arestas = set()
    for t in triangulos:
        p = [(round(v[eh], 6), round(v[ev], 6)) for v in t]
        for i in range(3):
            a, b = p[i], p[(i + 1) % 3]
            if a != b:
                arestas.add(tuple(sorted((a, b))))

    linhas = []
    for a, b in sorted(arestas):
        linhas.append(
            f'<line x1="{px(a[0]):.1f}" y1="{py(a[1]):.1f}" '
            f'x2="{px(b[0]):.1f}" y2="{py(b[1]):.1f}"/>'
        )

    x0, x1 = px(min_h), px(max_h)
    y0, y1 = py(max_v), py(min_v)
    cota_h_y = altura - margem + 38
    cota_v_x = margem - 38
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}">
<rect width="100%" height="100%" fill="white"/>
<text x="{largura/2}" y="34" text-anchor="middle" font-family="sans-serif" font-size="20" font-weight="bold" fill="#1B365D">Vista {nome} ({rot_h} × {rot_v})</text>
<g stroke="#333333" stroke-width="0.7" opacity="0.75">
{chr(10).join(linhas)}
</g>
<g stroke="#0F4C8C" stroke-width="1.2" fill="#0F4C8C" font-family="sans-serif" font-size="15">
<line x1="{x0:.1f}" y1="{cota_h_y}" x2="{x1:.1f}" y2="{cota_h_y}"/>
<line x1="{x0:.1f}" y1="{cota_h_y-6}" x2="{x0:.1f}" y2="{cota_h_y+6}"/>
<line x1="{x1:.1f}" y1="{cota_h_y-6}" x2="{x1:.1f}" y2="{cota_h_y+6}"/>
<text x="{(x0+x1)/2:.1f}" y="{cota_h_y+22}" text-anchor="middle" stroke="none">{rot_h} = {fmt(span_h)}</text>
<line x1="{cota_v_x}" y1="{y0:.1f}" x2="{cota_v_x}" y2="{y1:.1f}"/>
<line x1="{cota_v_x-6}" y1="{y0:.1f}" x2="{cota_v_x+6}" y2="{y0:.1f}"/>
<line x1="{cota_v_x-6}" y1="{y1:.1f}" x2="{cota_v_x+6}" y2="{y1:.1f}"/>
<text x="{cota_v_x-12}" y="{(y0+y1)/2:.1f}" text-anchor="middle" stroke="none" transform="rotate(-90 {cota_v_x-12} {(y0+y1)/2:.1f})">{rot_v} = {fmt(span_v)}</text>
</g>
<text x="{largura/2}" y="{altura-12}" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#666666">Projeção ortográfica da malha — cotas na unidade do arquivo do modelo</text>
</svg>
"""
    return svg


# ---------------------------------------------------------------- visualizador

def pagina_visualizador(caminho_modelo):
    nome = os.path.basename(caminho_modelo)
    with open(caminho_modelo, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Visualizador 3D — {nome}</title>
<style>
  body {{ margin:0; font-family:sans-serif; background:#F2F2F2; }}
  header {{ background:#0F4C8C; color:white; padding:10px 16px; font-size:16px; }}
  #viewer {{ width:100%; height:calc(100vh - 46px); }}
</style>
<script src="{VIEWER_CDN}"></script>
</head>
<body>
<header>Modelo: {nome} — arraste para girar, role para aproximar (Online 3D Viewer)</header>
<div id="viewer"></div>
<script>
  const b64 = "{b64}";
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  const arquivo = new File([bytes], "{nome}");
  const viewer = new OV.EmbeddedViewer(document.getElementById("viewer"), {{
    backgroundColor: new OV.RGBAColor(242, 242, 242, 255),
    defaultColor: new OV.RGBColor(15, 76, 140),
    edgeSettings: new OV.EdgeSettings(true, new OV.RGBColor(40, 40, 40), 30)
  }});
  viewer.LoadModelFromFileList([arquivo]);
</script>
</body>
</html>
"""


# ---------------------------------------------------------------- CLI

def main():
    parser = argparse.ArgumentParser(description="Desenho técnico 3D — info, vistas e visualizador")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("info")
    p.add_argument("modelo")

    p = sub.add_parser("vistas")
    p.add_argument("modelo")
    p.add_argument("--saida", default=".")

    p = sub.add_parser("visualizador")
    p.add_argument("modelo")
    p.add_argument("--saida", default=None)

    args = parser.parse_args()

    if args.comando == "info":
        tri = ler_malha(args.modelo)
        resultado = {"arquivo": os.path.basename(args.modelo)}
        resultado.update(estatisticas(tri))
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    elif args.comando == "vistas":
        tri = ler_malha(args.modelo)
        os.makedirs(args.saida, exist_ok=True)
        base = os.path.splitext(os.path.basename(args.modelo))[0]
        gerados = []
        for nome, eh, ev, rh, rv in VISTAS:
            destino = os.path.join(args.saida, f"{base}-vista-{nome}.svg")
            with open(destino, "w", encoding="utf-8") as f:
                f.write(svg_vista(tri, nome, eh, ev, rh, rv))
            gerados.append(destino)
        print(json.dumps({"vistas": gerados}, ensure_ascii=False, indent=2))
    elif args.comando == "visualizador":
        destino = args.saida or (
            os.path.splitext(os.path.basename(args.modelo))[0] + "-visualizador.html"
        )
        with open(destino, "w", encoding="utf-8") as f:
            f.write(pagina_visualizador(args.modelo))
        print(json.dumps({"visualizador": destino}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileNotFoundError) as e:
        print(f"erro: {e}", file=sys.stderr)
        sys.exit(1)
