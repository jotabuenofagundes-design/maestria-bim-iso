#!/usr/bin/env python3
"""
Clash Detection 3D Multidisciplinar sobre modelos IFC (ISO 16739 / ISO 19650) — v2.0.
Melhorias v2.0:
  - Detecção automática de unidade IFC (IFCSIUNIT: mm -> m via unit_scale=0.001) para
    distâncias reais em metros e volumes reais em m³;
  - Reconhecimento normativo de aberturas/luvas estruturais (IFCOPENINGELEMENT + IFCRELVOIDSELEMENT)
    como passagens coordenadas válidas (não contabilizadas como clash crítico);
  - Separação entre Clashes Rígidos (EST/FUN/ILU/ARQ × HID) e Contatos de Apoio/Assentamento
    (PAV × EST/FUN/CER) para eliminar falsos positivos.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

HARD_CLASH_PAIRS = {
    ("EST", "HID"),
    ("FUN", "HID"),
    ("ILU", "HID"),
    ("CER", "HID"),
    ("ARQ", "HID"),
}

CONTACT_INTERFACE_PAIRS = {
    ("EST", "PAV"),
    ("FUN", "PAV"),
    ("CER", "PAV"),
    ("ILU", "PAV"),
}


def detect_unit_scale(text: str) -> tuple[float, str]:
    if re.search(r"IFCSIUNIT\s*\(\s*\*\s*,\s*\.LENGTHUNIT\.\s*,\s*\.MILLI\.\s*,\s*\.METRE\.\s*\)", text):
        return (0.001, "mm")
    if re.search(r"IFCSIUNIT\s*\(\s*\*\s*,\s*\.LENGTHUNIT\.\s*,\s*\.CENTI\.\s*,\s*\.METRE\.\s*\)", text):
        return (0.01, "cm")
    return (1.0, "m")


def parse_ifc_model(ifc_path: Path):
    text = ifc_path.read_text(errors="replace")
    unit_scale, unit_name = detect_unit_scale(text)

    points = {}
    for m in re.finditer(r"#(\d+)=IFCCARTESIANPOINT\(\(([^)]+)\)\);", text):
        coords = [float(x) * unit_scale for x in m.group(2).split(",")]
        if len(coords) >= 3:
            points[int(m.group(1))] = (coords[0], coords[1], coords[2])

    polyloops = {}
    for m in re.finditer(r"#(\d+)=IFCPOLYLOOP\(\(([^)]+)\)\);", text):
        polyloops[int(m.group(1))] = [int(x.strip()[1:]) for x in m.group(2).split(",") if x.strip().startswith("#")]

    bounds = {}
    for m in re.finditer(r"#(\d+)=IFCFACEOUTERBOUND\(#(\d+),", text):
        bounds[int(m.group(1))] = int(m.group(2))

    faces = {}
    for m in re.finditer(r"#(\d+)=IFCFACE\(\(([^)]+)\)\);", text):
        faces[int(m.group(1))] = [int(x.strip()[1:]) for x in m.group(2).split(",") if x.strip().startswith("#")]

    shells = {}
    for m in re.finditer(r"#(\d+)=IFCCLOSEDSHELL\(\(([^)]+)\)\);", text):
        shells[int(m.group(1))] = [int(x.strip()[1:]) for x in m.group(2).split(",") if x.strip().startswith("#")]

    breps = {}
    for m in re.finditer(r"#(\d+)=IFCFACETEDBREP\(#(\d+)\);", text):
        breps[int(m.group(1))] = int(m.group(2))

    reps = {}
    for m in re.finditer(r"#(\d+)=IFCSHAPEREPRESENTATION\([^,]*,[^,]*,[^,]*,\((#\d+)\)\);", text):
        reps[int(m.group(1))] = int(m.group(2)[1:])

    shapes = {}
    for m in re.finditer(r"#(\d+)=IFCPRODUCTDEFINITIONSHAPE\([^,]*,[^,]*,\((#\d+)\)\);", text):
        shapes[int(m.group(1))] = int(m.group(2)[1:])

    # Parse engineered structural voids/sleeves (IFCRELVOIDSELEMENT -> host_id, opening_id)
    voided_hosts = {}  # host_id -> set of opening descriptions/names
    opening_info = {}
    for m in re.finditer(r"#(\d+)=IFCOPENINGELEMENT\('[^']*',#\d+,'([^']*)','([^']*)'", text):
        opening_info[int(m.group(1))] = f"{m.group(2)} | {m.group(3)}"
    for m in re.finditer(r"#\d+=IFCRELVOIDSELEMENT\([^,]+,[^,]+,[^,]*,[^,]*,#(\d+),#(\d+)\);", text):
        host_id = int(m.group(1))
        op_id = int(m.group(2))
        voided_hosts.setdefault(host_id, []).append(opening_info.get(op_id, f"Opening#{op_id}"))

    elements = []
    ent_pat = re.compile(
        r"#(\d+)=(IFCWALL|IFCBEAM|IFCCOLUMN|IFCSLAB|IFCFOOTING|IFCPILE|IFCRAILING|IFCDOOR|IFCMEMBER|IFCFLOWSEGMENT|IFCBUILDINGELEMENTPROXY)\(([^;]+)\);"
    )
    for m in ent_pat.finditer(text):
        eid = int(m.group(1))
        etype = m.group(2)
        args = m.group(3)
        parts = []
        cur = []
        in_q = False
        for ch in args:
            if ch == "'":
                in_q = not in_q
                cur.append(ch)
            elif ch == "," and not in_q:
                parts.append("".join(cur))
                cur = []
            else:
                cur.append(ch)
        parts.append("".join(cur))
        name = parts[2].strip("'") if len(parts) > 2 else f"Elem_{eid}"
        disc = parts[4].strip("'") if len(parts) > 4 and parts[4] != "$" else "GEN"
        shape_ref = int(parts[6][1:]) if len(parts) > 6 and parts[6].startswith("#") else None
        if not shape_ref or shape_ref not in shapes:
            continue
        rep_id = shapes[shape_ref]
        brep_id = reps.get(rep_id)
        shell_id = breps.get(brep_id)
        if not shell_id or shell_id not in shells:
            continue

        minx = miny = minz = float("inf")
        maxx = maxy = maxz = float("-inf")
        has_pts = False
        for fid in shells[shell_id]:
            for bid in faces.get(fid, []):
                pl_id = bounds.get(bid)
                for pid in polyloops.get(pl_id, []):
                    pt = points.get(pid)
                    if pt:
                        has_pts = True
                        x, y, z = pt
                        if x < minx: minx = x
                        if y < miny: miny = y
                        if z < minz: minz = z
                        if x > maxx: maxx = x
                        if y > maxy: maxy = y
                        if z > maxz: maxz = z
        if has_pts:
            elements.append({
                "id": eid,
                "ifc_class": etype,
                "discipline": disc,
                "name": name,
                "bbox_m": [round(minx, 4), round(miny, 4), round(minz, 4), round(maxx, 4), round(maxy, 4), round(maxz, 4)],
            })
    return elements, voided_hosts, unit_name


def detect_clashes(elements, voided_hosts, tolerance_m: float = 0.02):
    hard_clashes = []
    validated_sleeves = []
    contact_interfaces = 0
    n = len(elements)
    for i in range(n):
        a = elements[i]
        ax0, ay0, az0, ax1, ay1, az1 = a["bbox_m"]
        for j in range(i + 1, n):
            b = elements[j]
            pair = tuple(sorted((a["discipline"], b["discipline"])))
            if pair not in HARD_CLASH_PAIRS and pair not in CONTACT_INTERFACE_PAIRS:
                continue
            bx0, by0, bz0, bx1, by1, bz1 = b["bbox_m"]
            ox = min(ax1, bx1) - max(ax0, bx0)
            oy = min(ay1, by1) - max(ay0, by0)
            oz = min(az1, bz1) - max(az0, bz0)
            if ox > tolerance_m and oy > tolerance_m and oz > tolerance_m:
                if pair in CONTACT_INTERFACE_PAIRS:
                    contact_interfaces += 1
                    continue
                # Check if structural host has an explicit IFCOPENINGELEMENT sleeve matching HID element
                host_voids_a = voided_hosts.get(a["id"], [])
                host_voids_b = voided_hosts.get(b["id"], [])
                matched_sleeve = None
                for vdesc in host_voids_a:
                    if f"#{b['id']}" in vdesc or b["name"] in vdesc:
                        matched_sleeve = vdesc
                        break
                for vdesc in host_voids_b:
                    if f"#{a['id']}" in vdesc or a["name"] in vdesc:
                        matched_sleeve = vdesc
                        break

                vol_m3 = round(ox * oy * oz, 5)
                center = [
                    round((max(ax0, bx0) + min(ax1, bx1)) / 2, 4),
                    round((max(ay0, by0) + min(ay1, by1)) / 2, 4),
                    round((max(az0, bz0) + min(az1, bz1)) / 2, 4),
                ]
                entry = {
                    "pair": f"{pair[0]} x {pair[1]}",
                    "elem_a": {"id": a["id"], "discipline": a["discipline"], "class": a["ifc_class"], "name": a["name"]},
                    "elem_b": {"id": b["id"], "discipline": b["discipline"], "class": b["ifc_class"], "name": b["name"]},
                    "overlap_m": [round(ox, 4), round(oy, 4), round(oz, 4)],
                    "overlap_vol_m3": vol_m3,
                    "center_m": center,
                }
                if matched_sleeve:
                    entry["status"] = "LUVA_ESTRUTURAL_VALIDADA"
                    entry["opening_ref"] = matched_sleeve
                    validated_sleeves.append(entry)
                else:
                    entry["severity"] = "CRITICO" if "HID" in pair else "ALTO"
                    hard_clashes.append(entry)

    hard_clashes.sort(key=lambda c: -c["overlap_vol_m3"])
    return hard_clashes, validated_sleeves, contact_interfaces


def main():
    ap = argparse.ArgumentParser(description="Clash Detection 3D Multidisciplinar em IFC (v2.0 — Unidades SI + Luvas IFCOPENINGELEMENT)")
    ap.add_argument("--ifc", required=True, help="Arquivo .ifc")
    ap.add_argument("--out-json", required=True, help="JSON de saída com relatório de clashes e bboxes em metros")
    ap.add_argument("--tolerance", type=float, default=0.02, help="Tolerância mínima de sobreposição em metros (padrão 0.02m = 2cm)")
    args = ap.parse_args()

    elements, voided_hosts, unit_name = parse_ifc_model(Path(args.ifc))
    hard_clashes, validated_sleeves, contact_interfaces = detect_clashes(elements, voided_hosts, tolerance_m=args.tolerance)
    crit_count = sum(1 for c in hard_clashes if c["severity"] == "CRITICO")
    high_count = sum(1 for c in hard_clashes if c["severity"] == "ALTO")
    out = {
        "ifc_file": Path(args.ifc).name,
        "ifc_length_unit": unit_name,
        "total_elements": len(elements),
        "tolerance_m": args.tolerance,
        "total_hard_clashes": len(hard_clashes),
        "critical_clashes": crit_count,
        "high_clashes": high_count,
        "validated_structural_sleeves": len(validated_sleeves),
        "expected_pavement_contacts": contact_interfaces,
        "gate_4_status": "APROVADO (0 CLASHES CRITICOS)" if crit_count == 0 else f"BLOQUEADO ({crit_count} CLASHES CRITICOS)",
        "clashes": hard_clashes,
        "sleeves": validated_sleeves,
        "elements": elements,
    }
    Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_json).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"Clash Detection 3D v2.0 ({unit_name}->m): {len(elements)} elementos | "
        f"Críticos: {crit_count} | Altos: {high_count} | "
        f"Luvas Estruturais Validadas: {len(validated_sleeves)} | "
        f"Contatos PAV esperados: {contact_interfaces} | Gate 4: {out['gate_4_status']}"
    )


if __name__ == "__main__":
    main()
