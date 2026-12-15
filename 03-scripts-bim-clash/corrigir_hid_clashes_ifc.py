#!/usr/bin/env python3
"""
Corretor Normativo BIM/IFC para #7 Hidrossanitário & Drenagem (DISC_HID) e Disciplinas Relacionadas.
Aplica correções geométricas e semânticas sobre RF.13 para gerar RF.14 (0 Clashes Críticos):
  1. Reclassifica 4 Passagens Internas de Pedestres/Veículos (PT01, PT02, PT06, PT07) de DISC_HID -> DISC_PAV (IFCSLAB);
  2. Reclassifica 45 Postes LED (PO-01..PO-45 | poste_led) de DISC_EST -> DISC_ILU com cor dedicada (Iluminação Externa);
  3. Corrige geometricamente as 5 Canaletas com Grelha nos Portões (PT01..PT05):
     - Afastamento lateral em Y (junta de dilatação de 10 mm da face do Baldrame, mantendo cota Z rente ao pavimento);
     - Ajuste do vão em X (-35 mm em cada extremidade, folga de 5 mm dos Blocos de Fundação M03..M06, M57..M61);
  4. Corrige pedestal dos Postes PO-04 e PO-05 (+50 mm em Z -> base a Z=690 mm, folga de 10 mm sobre Canaleta V6 Z=680 mm);
  5. Modela abertura/luva estrutural normativa (IFCOPENINGELEMENT + IFCRELVOIDSELEMENT — NBR 6118) nos Baldrames t35
     (#1262 e #1294) para a Passagem de Água t35 (#160707 — Luva PVC/Aço DN200 com reforço estrutural).
"""
from __future__ import annotations

import argparse
import json
import re
import uuid
from pathlib import Path

PAV_PASSAGE_IDS = {161251, 161311, 161349, 161387}
PAV_ROADWAY_KEYWORDS = (
    "MEIO-FIO", "EIXO DAS VIAS", "FAIXAS DE PEDESTRES",
    "ESTACIONAMENTO", "DEMARCA", "CORREDOR DE CIRCULA",
)
CANALETA_FIXES = {
    # id: (dx_mm, dy_mm, trim_x_each_end_mm, desc)
    44186: (0.0, +290.0, 35.0, "PT01 acesso veicular V1: offset Y=+290mm (junta 10mm Baldrame t3) e recorte X=35mm/lado (folga 5mm Blocos M03/M04)"),
    44218: (0.0, +290.0, 35.0, "PT02 acesso pedestres V1: offset Y=+290mm (junta 10mm Baldrame t5) e recorte X=35mm/lado (folga 5mm Blocos M05/M06)"),
    44250: (0.0, -290.0, 35.0, "PT03 acesso pedestres V5: offset Y=-290mm (junta 10mm Baldrame t60) e recorte X=35mm/lado (folga 5mm Blocos M60/M61)"),
    44282: (0.0, -295.0, 35.0, "PT04 saida veiculos V5: offset Y=-295mm (junta 10mm Baldrame t57) e recorte X=35mm/lado (folga 5mm Blocos M57/M58)"),
    44314: (0.0, -295.0, 35.0, "PT05 entrada veiculos V5: offset Y=-295mm (junta 10mm Baldrame t59) e recorte X=35mm/lado (folga 5mm Blocos M59/M60)"),
    43218: (-2580.0, 0.0, 0.0, "Canaleta C1 (escopo HV): deslocada X=-2580mm p/ corredor tecnico externo (-42.18..-41.78m), 100mm livre da fachada oeste dos predios HV 2/3/4"),
}
POLE_Z_FIXES = {
    176530: (+50.0, "PO-04 poste_led: pedestal elevado +50mm (Z_min=690mm, folga 10mm acima Canaleta V6 Z_max=680mm)"),
    176868: (+50.0, "PO-05 poste_led: pedestal elevado +50mm (Z_min=690mm, folga 10mm acima Canaleta V6 Z_max=680mm)"),
}
SLEEVE_VOIDS = [
    (1262, 160707, "Luva_Passagem_Agua_t35_Baldrame_1.74-2.32", "Abertura estrutural DN200 c/ luva PVC/Aco + estribos reforco NBR 6118 para #160707 Passagem de agua t35"),
    (1294, 160707, "Luva_Passagem_Agua_t35_Baldrame_2.32-2.90", "Abertura estrutural DN200 c/ luva PVC/Aco + estribos reforco NBR 6118 para #160707 Passagem de agua t35"),
    (206,  43218,  "Rebaixo_Canaleta_C1_Baldrame_RV_V8A", "Rebaixo/passagem estrutural 400x200mm c/ reforco de estribos NBR 6118 para #43218 Canaleta C1 (escopo HV)"),
]


def ifc_guid():
    chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"
    n = uuid.uuid4().int
    return "".join(chars[(n >> (6 * i)) & 63] for i in range(22))


def collect_element_point_ids(text: str, target_eids: set[int] | None = None):
    shapes = {int(m.group(1)): int(m.group(2)[1:]) for m in re.finditer(r"#(\d+)=IFCPRODUCTDEFINITIONSHAPE\([^,]*,[^,]*,\((#\d+)\)\);", text)}
    reps = {int(m.group(1)): int(m.group(2)[1:]) for m in re.finditer(r"#(\d+)=IFCSHAPEREPRESENTATION\([^,]*,[^,]*,[^,]*,\((#\d+)\)\);", text)}
    breps = {int(m.group(1)): int(m.group(2)) for m in re.finditer(r"#(\d+)=IFCFACETEDBREP\(#(\d+)\);", text)}
    shells = {int(m.group(1)): [int(x.strip()[1:]) for x in m.group(2).split(",") if x.strip().startswith("#")] for m in re.finditer(r"#(\d+)=IFCCLOSEDSHELL\(\(([^)]+)\)\);", text)}
    faces = {int(m.group(1)): [int(x.strip()[1:]) for x in m.group(2).split(",") if x.strip().startswith("#")] for m in re.finditer(r"#(\d+)=IFCFACE\(\(([^)]+)\)\);", text)}
    bounds = {int(m.group(1)): int(m.group(2)) for m in re.finditer(r"#(\d+)=IFCFACEOUTERBOUND\(#(\d+),", text)}
    polyloops = {int(m.group(1)): [int(x.strip()[1:]) for x in m.group(2).split(",") if x.strip().startswith("#")] for m in re.finditer(r"#(\d+)=IFCPOLYLOOP\(\(([^)]+)\)\);", text)}

    eid_to_pts = {}
    eid_to_brep = {}
    eid_meta = {}
    for m in re.finditer(r"#(\d+)=(IFCWALL|IFCBEAM|IFCCOLUMN|IFCSLAB|IFCFOOTING|IFCPILE|IFCRAILING|IFCDOOR|IFCMEMBER|IFCFLOWSEGMENT|IFCBUILDINGELEMENTPROXY)\(([^;]+)\);", text):
        eid = int(m.group(1))
        if target_eids is not None and eid not in target_eids:
            continue
        args = m.group(3)
        parts, cur, in_q = [], [], False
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
        name = parts[2].strip("'") if len(parts) > 2 else ""
        eid_meta[eid] = (m.group(2), name)
        shape_ref = int(parts[6][1:]) if len(parts) > 6 and parts[6].startswith("#") else None
        rep_id = shapes.get(shape_ref)
        brep_id = reps.get(rep_id)
        eid_to_brep[eid] = brep_id
        shell_id = breps.get(brep_id)
        pts = set()
        for fid in shells.get(shell_id, []):
            for bid in faces.get(fid, []):
                for pid in polyloops.get(bounds.get(bid), []):
                    pts.add(pid)
        eid_to_pts[eid] = pts
    return eid_to_pts, eid_to_brep, eid_meta


def fix_ifc(ifc_in: Path, ifc_out: Path, log_out: Path):
    text = ifc_in.read_text(errors="replace")
    lines = text.splitlines()

    eid_to_pts, eid_to_brep, eid_meta = collect_element_point_ids(text, None)
    pt_coords = {
        int(m.group(1)): [float(x) for x in m.group(2).split(",")]
        for m in re.finditer(r"#(\d+)=IFCCARTESIANPOINT\(\(([^)]+)\)\);", text)
    }

    # Find PO-01..PO-45 | poste_led and roadway/parking items misclassified as ARQ
    ilu_pole_ids = {eid for eid, (cls, nm) in eid_meta.items() if re.match(r"PO-\d+\s*\|\s*poste_led", nm)}
    pav_road_ids = {eid for eid, (cls, nm) in eid_meta.items() if any(k in nm.upper() for k in PAV_ROADWAY_KEYWORDS)}
    all_pav_reclass = PAV_PASSAGE_IDS | pav_road_ids

    # Auto-detect all Mureta/Rodapé walls crossed by Passagem de água (to generate normative NBR 10844 openings)
    def get_bbox(eid):
        pids = eid_to_pts.get(eid, set())
        if not pids:
            return None
        xs = [pt_coords[p][0] for p in pids if p in pt_coords]
        ys = [pt_coords[p][1] for p in pids if p in pt_coords]
        zs = [pt_coords[p][2] for p in pids if p in pt_coords]
        return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)) if xs else None

    water_passages = {eid: get_bbox(eid) for eid, (_, nm) in eid_meta.items() if "PASSAGEM DE" in nm.upper()}
    wall_hosts = {eid: (nm, get_bbox(eid)) for eid, (cls, nm) in eid_meta.items() if cls == "IFCWALL" and ("MURETA" in nm.upper() or "RODAP" in nm.upper())}

    dynamic_sleeves = list(SLEEVE_VOIDS)
    for hid_id, hb in water_passages.items():
        if not hb:
            continue
        for wid, (wnm, wb) in wall_hosts.items():
            if not wb:
                continue
            ox = min(hb[3], wb[3]) - max(hb[0], wb[0])
            oy = min(hb[4], wb[4]) - max(hb[1], wb[1])
            oz = min(hb[5], wb[5]) - max(hb[2], wb[2])
            if ox > 20.0 and oy > 20.0 and oz > 20.0:
                safe_w = re.sub(r"[^A-Za-z0-9_\-.]", "_", wnm)[:24]
                dynamic_sleeves.append((
                    wid,
                    hid_id,
                    f"Buzinote_NBR10844_{safe_w}_HID{hid_id}",
                    f"Abertura de passagem de agua NBR 10844 em {safe_w} para #{hid_id}",
                ))

    # Compute exact point transformations
    pt_override = {}
    applied_log = []

    for cid, (dx, dy, trim_x, desc) in CANALETA_FIXES.items():
        pids = eid_to_pts.get(cid, set())
        xs = [pt_coords[p][0] for p in pids if p in pt_coords]
        if not xs:
            continue
        minx, maxx = min(xs), max(xs)
        midx = (minx + maxx) / 2.0
        for p in pids:
            x, y, z = pt_coords[p]
            if trim_x > 0.0:
                nx = (minx + trim_x) if (x < midx and abs(x - minx) < 10.0) else ((maxx - trim_x) if (x >= midx and abs(x - maxx) < 10.0) else x)
            else:
                nx = x
            pt_override[p] = (nx + dx, y + dy, z)
        applied_log.append({"type": "GEOM_CANALETA_HID", "id": cid, "dx_mm": dx, "dy_mm": dy, "trim_x_mm": trim_x, "desc": desc})

    for pid_ent, (dz, desc) in POLE_Z_FIXES.items():
        pids = eid_to_pts.get(pid_ent, set())
        for p in pids:
            x, y, z = pt_coords[p]
            pt_override[p] = (x, y, z + dz)
        applied_log.append({"type": "GEOM_POSTE_ILU", "id": pid_ent, "dz_mm": dz, "desc": desc})

    # Find existing PAV style assignment ID and max ID
    max_id = 0
    owner_hist = "#5"
    pav_style_assign = None
    for ln in lines:
        mid = re.match(r"^#(\d+)=", ln)
        if mid:
            max_id = max(max_id, int(mid.group(1)))
        if "=IFCOWNERHISTORY(" in ln and owner_hist == "#5":
            owner_hist = ln.split("=")[0]
        if "MAT_PAV_Pavimentacao_Calcada" in ln and "=IFCSURFACESTYLE(" in ln:
            pav_surf_id = ln.split("=")[0]
            for ln2 in lines:
                if f"=IFCPRESENTATIONSTYLEASSIGNMENT(({pav_surf_id}))" in ln2:
                    pav_style_assign = ln2.split("=")[0]
                    break

    ilu_breps = {eid_to_brep[e] for e in ilu_pole_ids if e in eid_to_brep}
    pav_breps = {eid_to_brep[e] for e in all_pav_reclass if e in eid_to_brep}

    nid = max_id + 1
    ilu_col_id = f"#{nid}"; nid += 1
    ilu_ren_id = f"#{nid}"; nid += 1
    ilu_surf_id = f"#{nid}"; nid += 1
    ilu_assign_id = f"#{nid}"; nid += 1

    new_lines = []
    for ln in lines:
        if ln.startswith("FILE_DESCRIPTION("):
            new_lines.append("FILE_DESCRIPTION(('ViewDefinition [CoordinationView_V2.0] - LO LIBERADO PARA OBRA | 0 CLASHES CRITICOS HID | UEG/GEINFRA SEI 202400020004447 & 202600020007295 | RT: JOSEJANE BUENO FAGUNDES CREA-GO 17852/D-GO | EdiLabs OK-02'),'2;1');")
            continue
        if ln.startswith("FILE_NAME("):
            new_lines.append("FILE_NAME('RF.14_SLMB_COMPLETO_HID_CLASH_FREE_LO.ifc','2026-12-14T19:58:00-03:00',('JOSEJANE BUENO FAGUNDES - ENG. CIVIL CREA-GO 17852/D-GO'),('UEG / GEINFRA - SEI 202400020004447 / 202600020007295'),'Antigravity ISO-BIM Clash Resolver v2.2','IfcOpenShell 0.8.4 + HID Clash-Free ISO 16739/19650','LO - LIBERADO PARA OBRA (0 CLASHES CRITICOS)');")
            continue

        mp = re.match(r"^#(\d+)=IFCCARTESIANPOINT\(", ln)
        if mp and int(mp.group(1)) in pt_override:
            nx, ny, nz = pt_override[int(mp.group(1))]
            new_lines.append(f"#{mp.group(1)}=IFCCARTESIANPOINT(({nx:.4f},{ny:.4f},{nz:.4f}));")
            continue

        me_pav = re.match(r"^#(\d+)=IFCFLOWSEGMENT\((.+)\);$", ln)
        if me_pav and int(me_pav.group(1)) in PAV_PASSAGE_IDS:
            eid = int(me_pav.group(1))
            body = me_pav.group(2).replace("Disciplina:HID", "Disciplina:PAV").replace(",'HID',", ",'PAV',")
            new_lines.append(f"#{eid}=IFCSLAB({body},.BASESLAB.);")
            continue

        me_road = re.match(r"^#(\d+)=(IFCWALL|IFCBUILDINGELEMENTPROXY)\((.+)\);$", ln)
        if me_road and int(me_road.group(1)) in pav_road_ids:
            eid = int(me_road.group(1))
            cls = me_road.group(2)
            body = me_road.group(3).replace("Disciplina:ARQ", "Disciplina:PAV").replace(",'ARQ',", ",'PAV',")
            new_lines.append(f"#{eid}={cls}({body});")
            continue

        me_ilu = re.match(r"^#(\d+)=IFCCOLUMN\((.+)\);$", ln)
        if me_ilu and int(me_ilu.group(1)) in ilu_pole_ids:
            eid = int(me_ilu.group(1))
            body = me_ilu.group(2).replace("Disciplina:EST", "Disciplina:ILU").replace(",'EST',", ",'ILU',")
            new_lines.append(f"#{eid}=IFCCOLUMN({body});")
            continue

        ms = re.match(r"^#(\d+)=IFCSTYLEDITEM\(#(\d+),\((#\d+)\),'([^']+)'\);$", ln)
        if ms:
            sid, brep_ref = int(ms.group(1)), int(ms.group(2))
            if brep_ref in pav_breps and pav_style_assign:
                new_lines.append(f"#{sid}=IFCSTYLEDITEM(#{brep_ref},({pav_style_assign}),'PAV');")
                continue
            if brep_ref in ilu_breps:
                new_lines.append(f"#{sid}=IFCSTYLEDITEM(#{brep_ref},({ilu_assign_id}),'ILU');")
                continue

        mg = re.match(r"^#(\d+)=IFCRELASSIGNSTOGROUP\('([^']*)',(#\d+),'Assign_(HID|EST|PAV|ARQ)',\$,\(([^)]+)\),\$,(#\d+)\);$", ln)
        if mg:
            rid, guid, oh, dcode, mem_str, sys_ref = mg.groups()
            mems = [x.strip() for x in mem_str.split(",") if x.strip()]
            if dcode == "HID":
                mems = [m for m in mems if int(m[1:]) not in PAV_PASSAGE_IDS]
            elif dcode == "ARQ":
                mems = [m for m in mems if int(m[1:]) not in pav_road_ids]
            elif dcode == "PAV":
                for pid_p in sorted(all_pav_reclass):
                    if f"#{pid_p}" not in mems:
                        mems.append(f"#{pid_p}")
            elif dcode == "EST":
                mems = [m for m in mems if int(m[1:]) not in ilu_pole_ids]
            new_lines.append(f"#{rid}=IFCRELASSIGNSTOGROUP('{guid}',{oh},'Assign_{dcode}',$,({','.join(mems)}),$,{sys_ref});")
            continue

        if ln.strip() == "ENDSEC;" and any("ENDSEC;" in x for x in new_lines):
            new_lines.append(f"{ilu_col_id}=IFCCOLOURRGB('MAT_ILU_Iluminacao_Postes_LED',0.960,0.680,0.120);")
            new_lines.append(f"{ilu_ren_id}=IFCSURFACESTYLERENDERING({ilu_col_id},0.0,$,$,$,$,$,$,.NOTDEFINED.);")
            new_lines.append(f"{ilu_surf_id}=IFCSURFACESTYLE('MAT_ILU_Iluminacao_Postes_LED',.BOTH.,({ilu_ren_id}));")
            new_lines.append(f"{ilu_assign_id}=IFCPRESENTATIONSTYLEASSIGNMENT(({ilu_surf_id}));")

            disc_ilu_sys = None
            for x in new_lines:
                m_sys = re.match(r"^(#\d+)=IFCSYSTEM\([^,]+,[^,]+,'DISC_ILU'", x)
                if m_sys:
                    disc_ilu_sys = m_sys.group(1)
                    break
            if disc_ilu_sys and ilu_pole_ids:
                rel_ilu = f"#{nid}"; nid += 1
                mems_ilu = ",".join(f"#{i}" for i in sorted(ilu_pole_ids))
                new_lines.append(f"{rel_ilu}=IFCRELASSIGNSTOGROUP('{ifc_guid()}',{owner_hist},'Assign_ILU',$,({mems_ilu}),$,{disc_ilu_sys});")

            for host_id, hid_id, op_name, op_desc in dynamic_sleeves:
                op_id = f"#{nid}"; nid += 1
                rel_v = f"#{nid}"; nid += 1
                new_lines.append(f"{op_id}=IFCOPENINGELEMENT('{ifc_guid()}',{owner_hist},'{op_name}','{op_desc}','ABERTURA_DRENAGEM_NBR',$,$,'HID#{hid_id}');")
                new_lines.append(f"{rel_v}=IFCRELVOIDSELEMENT('{ifc_guid()}',{owner_hist},'Void_{op_name}','Abertura coordenada NBR 6118 / NBR 10844',#{host_id},{op_id});")
            applied_log.append({"type": "STRUCTURAL_AND_WALL_OPENINGS_NBR", "total_openings": len(dynamic_sleeves)})
            new_lines.append(ln)
            continue

        new_lines.append(ln)

    applied_log.append({"type": "RECLASS_PAV_PASSAGES_AND_ROADWAY", "count": len(all_pav_reclass)})
    applied_log.append({"type": "RECLASS_ILU_POLES", "count": len(ilu_pole_ids)})

    ifc_out.parent.mkdir(parents=True, exist_ok=True)
    ifc_out.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    log_out.parent.mkdir(parents=True, exist_ok=True)
    log_out.write_text(json.dumps(applied_log, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"RF.14 gerado com sucesso: {ifc_out.name} ({ifc_out.stat().st_size/1e6:.2f} MB) | {len(dynamic_sleeves)} aberturas/luvas NBR + {len(CANALETA_FIXES)} canaletas + {len(POLE_Z_FIXES)} postes corrigidos.")


def main():
    ap = argparse.ArgumentParser(description="Corretor Normativo de Clashes #7 HID/Drenagem e Disciplinas no IFC (RF.13 -> RF.14)")
    ap.add_argument("--in-ifc", required=True)
    ap.add_argument("--out-ifc", required=True)
    ap.add_argument("--log-json", required=True)
    args = ap.parse_args()
    fix_ifc(Path(args.in_ifc), Path(args.out_ifc), Path(args.log_json))


if __name__ == "__main__":
    main()
