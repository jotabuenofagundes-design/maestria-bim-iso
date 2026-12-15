#!/usr/bin/env python3
"""
Conversor e Auditor CAD (DWG <-> DXF) conforme ISO 3098-1:2015 / NBR 16861:2020 / NBR 16752:2020.
Integra automaticamente ODA File Converter ou LibreDWG (dwg2dxf) quando disponíveis no host
e aplica normalização ISO 3098 + correção EXTMIN/EXTMAX + substituição de tarja para LO.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ISO_HEIGHTS = [1.8, 2.5, 3.5, 5.0, 7.0, 10.0, 14.0, 20.0]


def snap_iso(h: float) -> float:
    return min(ISO_HEIGHTS, key=lambda x: abs(x - h))


def convert_dwg_to_dxf(dwg_path: Path, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    oda = shutil.which("ODAFileConverter")
    dwg2dxf = shutil.which("dwg2dxf")
    if oda:
        subprocess.check_call([oda, str(dwg_path.parent), str(out_dir), "ACAD2018", "DXF", "0", "1", dwg_path.name])
        return out_dir / dwg_path.with_suffix(".dxf").name
    if dwg2dxf:
        out_dxf = out_dir / dwg_path.with_suffix(".dxf").name
        subprocess.check_call([dwg2dxf, "-o", str(out_dxf), str(dwg_path)])
        return out_dxf
    print(
        "AVISO: Nenhum conversor nativo DWG->DXF (ODAFileConverter / dwg2dxf) encontrado no PATH.\n"
        "Instale ODA File Converter ou LibreDWG, ou exporte o DWG para DXF ASCII no AutoCAD/DraftSight.",
        file=sys.stderr,
    )
    sys.exit(2)


def normalize_dxf_iso(src_dxf: Path, dst_dxf: Path, rt_banner: str | None = None) -> dict:
    raw = src_dxf.read_text(errors="replace").splitlines()
    xs, ys = [], []
    in_ent = None
    i = 0
    while i + 1 < len(raw):
        c, v = raw[i].strip(), raw[i + 1].strip()
        if c == "0":
            in_ent = v
        elif in_ent in ("LINE", "LWPOLYLINE", "TEXT", "MTEXT", "CIRCLE", "ARC", "POINT"):
            if c in ("10", "11"):
                try:
                    fv = float(v)
                    if abs(fv) < 1e12:
                        xs.append(fv)
                except ValueError:
                    pass
            elif c in ("20", "21"):
                try:
                    fv = float(v)
                    if abs(fv) < 1e12:
                        ys.append(fv)
                except ValueError:
                    pass
        i += 2

    min_x, max_x = (min(xs), max(xs)) if xs else (0.0, 1189.0)
    min_y, max_y = (min(ys), max(ys)) if ys else (0.0, 841.0)

    out_lines = []
    in_ent = None
    fixed_texts = 0
    replaced_banners = 0
    i = 0
    while i + 1 < len(raw):
        c, v = raw[i].strip(), raw[i + 1].strip()
        if c == "9" and v in ("$EXTMIN", "$EXTMAX"):
            is_min = v == "$EXTMIN"
            out_lines.extend([raw[i], raw[i + 1]])
            i += 2
            while i + 1 < len(raw) and raw[i].strip() in ("10", "20", "30"):
                cc = raw[i].strip()
                nv = f"{(min_x if is_min else max_x):.3f}" if cc == "10" else (f"{(min_y if is_min else max_y):.3f}" if cc == "20" else "0.0")
                out_lines.extend([raw[i], nv])
                i += 2
            continue
        if c == "0":
            in_ent = v
        if in_ent in ("TEXT", "MTEXT") and c == "40":
            try:
                old_h = float(v)
                nh = snap_iso(old_h)
                if abs(nh - old_h) > 1e-6:
                    fixed_texts += 1
                out_lines.extend([raw[i], f"{nh:.1f}"])
                i += 2
                continue
            except ValueError:
                pass
        if rt_banner and in_ent in ("TEXT", "MTEXT") and c == "1":
            up = v.upper()
            if "NAO LIBERAD" in up or "ESTUDO TECNICO" in up:
                replaced_banners += 1
                out_lines.extend([raw[i], rt_banner])
                i += 2
                continue
        out_lines.extend([raw[i], raw[i + 1]])
        i += 2
    if i < len(raw):
        out_lines.append(raw[i])

    dst_dxf.parent.mkdir(parents=True, exist_ok=True)
    dst_dxf.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    return {
        "fixed_texts": fixed_texts,
        "replaced_banners": replaced_banners,
        "extmin": [round(min_x, 2), round(min_y, 2)],
        "extmax": [round(max_x, 2), round(max_y, 2)],
    }


def main():
    ap = argparse.ArgumentParser(description="Conversor DWG->DXF e Normalizador ISO 3098 / LO")
    ap.add_argument("--input", required=True, help="Arquivo .dwg ou .dxf de entrada")
    ap.add_argument("--output", required=True, help="Arquivo .dxf corrigido de saída")
    ap.add_argument("--lo-banner", default="", help="Texto LO/RT para substituir tarja NAO LIBERADO PARA OBRA")
    args = ap.parse_args()

    inp = Path(args.input)
    out = Path(args.output)
    if not inp.is_file():
        print(f"ERRO: Arquivo de entrada não encontrado: {inp}", file=sys.stderr)
        sys.exit(1)
    if inp.suffix.lower() == ".dwg":
        inp = convert_dwg_to_dxf(inp, out.parent)
    stats = normalize_dxf_iso(inp, out, args.lo_banner or None)
    print(f"DXF normalizado em {out}: {stats}")


if __name__ == "__main__":
    main()
