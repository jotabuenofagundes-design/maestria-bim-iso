#!/usr/bin/env python3
"""Exporta um IFC para glTF binário (.glb), colorido por disciplina.

Para abrir no 3dviewer.net, no Blender, no visualizador do Windows ou em qualquer
programa que leia glTF 2.0, sem precisar do IFC nem de licença.

A disciplina de cada elemento segue a mesma ordem do conversor e da auditoria:
regras por nome, ObjectType de origem, pavimento (`--disciplina-pavimento`) e
padrão pela classe. Cada disciplina vira um nó com um material de cor própria,
o que permite ligar e desligar disciplinas no visualizador.

A geometria é triangulada em coordenadas globais, em metros, pelo IfcOpenShell.
O eixo Z do IFC (para cima) é convertido para o Y do glTF.

Uso:
    python3 exportar_glb_disciplinas.py MODELO.ifc --saida MODELO.glb \
        [--regras regras_disciplina_slmb.json] [--disciplina-pavimento Drenagem=HID] \
        [--somente HID --somente EST]

Códigos: 0 exportado; 1 nada a exportar; 2 erro.
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import multiprocessing
import struct
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

AQUI = Path(__file__).resolve().parent
VERSAO = "1.0.0"

_spec = importlib.util.spec_from_file_location("converter_ifc_motor_clash", AQUI / "converter_ifc_motor_clash.py")
conv = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("converter_ifc_motor_clash", conv)
_spec.loader.exec_module(conv)

# Cores por disciplina (RGBA, 0 a 1), próximas às usadas nas pranchas do projeto.
CORES = {
    "ARQ": (0.85, 0.82, 0.75, 1.0),
    "EST": (0.45, 0.48, 0.55, 1.0),
    "FUN": (0.35, 0.30, 0.26, 1.0),
    "HID": (0.15, 0.55, 0.90, 1.0),
    "ILU": (0.98, 0.78, 0.15, 1.0),
    "CER": (0.30, 0.65, 0.40, 1.0),
    "PAV": (0.60, 0.60, 0.62, 1.0),
    "ELE": (0.90, 0.45, 0.15, 1.0),
    "GEN": (0.70, 0.70, 0.70, 1.0),
}


def alinhar(dados: bytearray, multiplo: int, preenchimento: bytes = b"\x00") -> None:
    while len(dados) % multiplo:
        dados += preenchimento


def montar_glb(grupos: Dict[str, Tuple[List[float], List[int]]]) -> bytes:
    """Monta um glTF 2.0 binário com um nó, uma malha e um material por disciplina.

    Cada grupo traz as posições já em coordenadas do glTF (Y para cima) e os índices.
    """
    if not grupos:
        raise conv.ErroConversao("nenhuma geometria para exportar")
    binario = bytearray()
    buffer_views: List[dict] = []
    accessors: List[dict] = []
    meshes: List[dict] = []
    materials: List[dict] = []
    nodes: List[dict] = []

    for disciplina in sorted(grupos):
        posicoes, indices = grupos[disciplina]
        if not indices:
            continue
        # Posições: float32, alinhadas em 4 bytes.
        alinhar(binario, 4)
        inicio_pos = len(binario)
        binario += struct.pack("<%df" % len(posicoes), *posicoes)
        buffer_views.append({"buffer": 0, "byteOffset": inicio_pos,
                             "byteLength": len(binario) - inicio_pos, "target": 34962})
        xs, ys, zs = posicoes[0::3], posicoes[1::3], posicoes[2::3]
        accessors.append({"bufferView": len(buffer_views) - 1, "componentType": 5126,
                          "count": len(posicoes) // 3, "type": "VEC3",
                          "min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]})
        indice_pos = len(accessors) - 1

        alinhar(binario, 4)
        inicio_idx = len(binario)
        binario += struct.pack("<%dI" % len(indices), *indices)
        buffer_views.append({"buffer": 0, "byteOffset": inicio_idx,
                             "byteLength": len(binario) - inicio_idx, "target": 34963})
        accessors.append({"bufferView": len(buffer_views) - 1, "componentType": 5125,
                          "count": len(indices), "type": "SCALAR"})
        indice_idx = len(accessors) - 1

        cor = CORES.get(disciplina, CORES["GEN"])
        materials.append({"name": disciplina,
                          "pbrMetallicRoughness": {"baseColorFactor": list(cor),
                                                   "metallicFactor": 0.0, "roughnessFactor": 0.85},
                          "doubleSided": True})
        meshes.append({"name": disciplina,
                       "primitives": [{"attributes": {"POSITION": indice_pos}, "indices": indice_idx,
                                       "material": len(materials) - 1, "mode": 4}]})
        nodes.append({"name": disciplina, "mesh": len(meshes) - 1})

    if not nodes:
        raise conv.ErroConversao("nenhuma geometria para exportar")
    gltf = {
        "asset": {"version": "2.0", "generator": f"exportar_glb_disciplinas {VERSAO} (MaestrIA BIM ISO)"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": nodes, "meshes": meshes, "materials": materials,
        "accessors": accessors, "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(binario)}],
    }
    json_bytes = bytearray(json.dumps(gltf, separators=(",", ":")).encode("utf-8"))
    alinhar(json_bytes, 4, b" ")
    alinhar(binario, 4)
    total = 12 + 8 + len(json_bytes) + 8 + len(binario)
    saida = bytearray()
    saida += struct.pack("<III", 0x46546C67, 2, total)
    saida += struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    saida += struct.pack("<II", len(binario), 0x004E4942) + binario
    return bytes(saida)


def extrair(caminho: Path, regras, por_pavimento: Dict[str, str], somente: Sequence[str],
            processos: int) -> Tuple[Dict[str, Tuple[List[float], List[int]]], Dict[str, int]]:
    try:
        import ifcopenshell
        import ifcopenshell.geom
        import ifcopenshell.util.element as ue
    except ImportError as exc:
        raise conv.ErroConversao("o IfcOpenShell é necessário: pip install ifcopenshell") from exc

    modelo = ifcopenshell.open(str(caminho))
    alvos = [e for e in modelo.by_type("IfcElement")
             if not e.is_a("IfcFeatureElement") and not e.is_a("IfcVirtualElement") and e.Representation]
    disciplinas: Dict[int, str] = {}
    for e in alvos:
        cont = ue.get_container(e)
        dado = {"nome": e.Name or "", "object_type": getattr(e, "ObjectType", None),
                "classe_origem": e.is_a(), "classe_motor": conv.classe_motor(e.is_a)}
        disciplinas[e.id()] = conv.classificar(dado, regras, por_pavimento.get(cont.Name if cont else ""))[0]
    if somente:
        alvos = [e for e in alvos if disciplinas[e.id()] in somente]
    if not alvos:
        return {}, {}

    config = ifcopenshell.geom.settings()
    config.set("use-world-coords", True)
    grupos: Dict[str, Tuple[List[float], List[int]]] = collections.defaultdict(lambda: ([], []))
    contagem: Dict[str, int] = collections.Counter()
    iterador = ifcopenshell.geom.iterator(config, modelo, max(1, processos), include=alvos)
    if not iterador.initialize():
        raise conv.ErroConversao("o IfcOpenShell não conseguiu gerar a geometria do modelo")
    while True:
        forma = iterador.get()
        disciplina = disciplinas.get(forma.id, "GEN")
        posicoes, indices = grupos[disciplina]
        base = len(posicoes) // 3
        v = forma.geometry.verts
        # IFC: Z para cima. glTF: Y para cima, mão direita. (x, y, z) → (x, z, -y).
        for i in range(0, len(v), 3):
            posicoes.extend((v[i], v[i + 2], -v[i + 1]))
        # A troca de eixos inverte a orientação das faces: devolvemos a ordem original.
        f = forma.geometry.faces
        for i in range(0, len(f), 3):
            indices.extend((base + f[i], base + f[i + 2], base + f[i + 1]))
        contagem[disciplina] += 1
        if not iterador.next():
            break
    return dict(grupos), dict(contagem)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Exporta um IFC para .glb colorido por disciplina.")
    ap.add_argument("ifc", type=Path)
    ap.add_argument("--saida", required=True, type=Path)
    ap.add_argument("--regras", type=Path)
    ap.add_argument("--disciplina-pavimento", action="append", default=[], metavar="PAVIMENTO=COD")
    ap.add_argument("--somente", action="append", default=[], metavar="COD", help="exporta só estas disciplinas")
    ap.add_argument("--processos", type=int, default=multiprocessing.cpu_count())
    args = ap.parse_args(argv)

    try:
        if not args.ifc.is_file():
            raise conv.ErroConversao(f"arquivo não encontrado: {args.ifc}")
        if args.saida.resolve() == args.ifc.resolve():
            raise conv.ErroConversao("a saída é a própria entrada")
        if args.saida.suffix.lower() != ".glb":
            raise conv.ErroConversao("a saída deve terminar em .glb")
        regras = conv.carregar_regras(args.regras)
        por_pav = {}
        for v in args.disciplina_pavimento:
            pav, sep, cod = v.rpartition("=")
            if not sep or not pav:
                raise conv.ErroConversao(f"--disciplina-pavimento inválido: {v!r}")
            por_pav[pav] = cod.strip().upper()
        somente = [s.strip().upper() for s in args.somente]
        grupos, contagem = extrair(args.ifc, regras, por_pav, somente, args.processos)
        if not grupos:
            print("Nenhum elemento com geometria para exportar.", file=sys.stderr)
            return 1
        args.saida.write_bytes(montar_glb(grupos))
    except conv.ErroConversao as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"ERRO de leitura/gravação: {exc}", file=sys.stderr)
        return 2

    print(f"{sum(contagem.values())} elementos → {args.saida} ({args.saida.stat().st_size / 1e6:.1f} MB)")
    for disciplina, n in sorted(contagem.items()):
        print(f"  {disciplina}: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
