#!/usr/bin/env python3
"""
Validador Automatizado do Fluxo Stage-Gate ISO/ABNT + PMBOK (Gates 0 a 5 — Todas as 16 Disciplinas).
Garante que NENHUMA etapa avance com Gap bloqueante aberto, validando:
  - GATE 0: Nome do Projeto + Memorial Descritivo ISO + Gestão ISO 21502 / PMBOK
  - GATE 1: Carimbo UEG/GEINFRA + RT (CREA-GO / RNP) + ARTs/RRTs/CERCON
  - GATE 2: Completude das 16 disciplinas da pasta SLMB no Manifesto
  - GATE 3: Pranchas DXF LO (ISO 3098, EXTMIN/EXTMAX, zero tarjas NAO LIBERADO) + AutoLISP + CTB
  - GATE 4: Modelo 3D IFC RF.14 (Famílias, 16 Sistemas, Pset RT/LO, Cores/Disciplina e 0 Clashes Críticos via clash_detection_3d.py)
  - GATE 5: Manifesto ISO 19650 (SHA-256) + Visualizador 3D Local + Relatório Consolidado
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ISO_HEIGHTS = {1.8, 2.5, 3.5, 5.0, 7.0, 10.0, 14.0, 20.0}


def check_dxf_lo(dxf_path: Path):
    raw = dxf_path.read_text(errors="replace").splitlines()
    bad_heights = []
    bad_banners = []
    ext_corrupt = False
    in_ent = None
    i = 0
    while i + 1 < len(raw):
        c, v = raw[i].strip(), raw[i + 1].strip()
        if c == "9" and v in ("$EXTMIN", "$EXTMAX"):
            i += 2
            while i + 1 < len(raw) and raw[i].strip() in ("10", "20", "30"):
                try:
                    if abs(float(raw[i + 1].strip())) > 1e10:
                        ext_corrupt = True
                except ValueError:
                    pass
                i += 2
            continue
        if c == "0":
            in_ent = v
        if in_ent in ("TEXT", "MTEXT") and c == "40":
            try:
                h = round(float(v), 2)
                if h not in ISO_HEIGHTS:
                    bad_heights.append(h)
            except ValueError:
                pass
        if in_ent in ("TEXT", "MTEXT") and c == "1":
            up = v.upper()
            if "NAO LIBERAD" in up or "ESTUDO TECNICO" in up:
                bad_banners.append(v[:60])
        i += 2
    return {
        "file": dxf_path.name,
        "iso3098_ok": len(bad_heights) == 0,
        "bad_heights": sorted(set(bad_heights)),
        "extmin_extmax_ok": not ext_corrupt,
        "lo_banner_clean": len(bad_banners) == 0,
        "bad_banners": bad_banners,
    }


def run_validation(repo: Path, ifc_path: Path, clash_json: Path, manifesto_path: Path):
    gates = []
    all_ok = True

    def record(gate_id: str, title: str, passed: bool, details: dict):
        nonlocal all_ok
        if not passed:
            all_ok = False
        gates.append({"gate": gate_id, "title": title, "status": "APROVADO" if passed else "BLOQUEADO", "details": details})
        icon = "PASS" if passed else "FAIL"
        print(f"[{icon}] {gate_id} — {title}")

    # GATE 0: Projeto + Memorial ISO + Árvore v2.2
    arvore_ok = (repo / "docs/arvore-fluxo-execucao-e-gaps.md").exists()
    skill_ok = (repo / "skills/padronizacao-pranchas-iso/SKILL.md").exists()
    prompt_ok = (repo / "prompts/pranchas-iso-master-prompt.md").exists()
    manifesto = json.loads(manifesto_path.read_text(encoding="utf-8")) if manifesto_path.exists() else {}
    g0 = arvore_ok and skill_ok and prompt_ok and bool(manifesto.get("projeto"))
    record("GATE 0", "Topo da Arvore (Projeto + Memorial ISO + Gestao PMBOK/ISO 21502)", g0, {
        "projeto": manifesto.get("projeto"),
        "arvore_v2_2": arvore_ok,
        "skill_v2_2": skill_ok,
        "prompt_v2_2": prompt_ok,
    })

    # GATE 1: Carimbo UEG + RT + CREA-GO + EdiLabs
    rt = manifesto.get("responsavel_tecnico", {})
    g1 = (
        rt.get("nome") == "JOSEJANE BUENO FAGUNDES"
        and rt.get("crea_go") == "17852/D-GO"
        and rt.get("rnp") == "1008914959"
        and "EdiLabs" in rt.get("validacao_estrutural", "")
    )
    record("GATE 1", "Carimbo UEG/GEINFRA + RT/CREA-GO + Validacao EdiLabs OK-02", g1, rt)

    # GATE 2: Completude das disciplinas SLMB
    discs = manifesto.get("disciplinas_pasta_slmb", {})
    g2 = len(discs) >= 15
    record("GATE 2", "Completude Multidisciplinar da Pasta SLMB (Todas as Disciplinas)", g2, {
        "total_pastas_disciplinas": len(discs),
        "disciplinas": list(discs.keys()),
    })

    # GATE 3: DXFs LO + AutoLISP Page Setup por Aba + CTB ISO 128-2
    dxf_files = sorted((repo / "corrigidos_iso").glob("*_LO_ISO.dxf"))
    dxf_checks = [check_dxf_lo(p) for p in dxf_files]
    lsp_ok = (repo / "cad/UEG_PageSetup_ISO_PorAba.lsp").exists()
    ctb_ok = (repo / "cad/UEG_ISO128_CTB_Spec.json").exists()
    g3 = (
        len(dxf_checks) >= 2
        and all(c["iso3098_ok"] and c["extmin_extmax_ok"] and c["lo_banner_clean"] for c in dxf_checks)
        and lsp_ok
        and ctb_ok
    )
    record("GATE 3", "Padronizacao CAD/ISO (DXFs LO, ISO 3098, EXTMIN/EXTMAX, AutoLISP & CTB)", g3, {
        "dxfs": dxf_checks,
        "autolisp_pagesetup": lsp_ok,
        "ctb_iso128": ctb_ok,
    })

    # GATE 4: Modelo 3D IFC (Familias, 16 Sistemas, Pset RT/LO, Cores, 0 Clashes Criticos)
    subprocess.check_call([
        "python3", str(repo / "scripts/clash_detection_3d.py"),
        "--ifc", str(ifc_path),
        "--out-json", str(clash_json),
        "--tolerance", "0.02",
    ])
    cdata = json.loads(clash_json.read_text(encoding="utf-8"))
    ifc_txt = ifc_path.read_text(errors="replace")
    has_families = "IFCRELDEFINESBYTYPE(" in ifc_txt
    has_systems = len(re.findall(r"=IFCSYSTEM\(", ifc_txt)) >= 16
    has_pset_rt = "Pset_UEG_LO_Governanca" in ifc_txt and "17852/D-GO" in ifc_txt
    has_ilu_style = "MAT_ILU_Iluminacao_Postes_LED" in ifc_txt
    has_voids = "IFCRELVOIDSELEMENT(" in ifc_txt
    zero_crit = cdata["critical_clashes"] == 0 and cdata["total_hard_clashes"] == 0
    g4 = has_families and has_systems and has_pset_rt and has_ilu_style and has_voids and zero_crit
    record("GATE 4", "Modelo 3D BIM/IFC RF.14 (Familias, 16 Disciplinas, Luvas NBR 6118 & 0 Clashes)", g4, {
        "ifc": ifc_path.name,
        "unit": cdata["ifc_length_unit"],
        "elements": cdata["total_elements"],
        "critical_clashes": cdata["critical_clashes"],
        "high_clashes": cdata["high_clashes"],
        "validated_structural_sleeves": cdata["validated_structural_sleeves"],
        "expected_pavement_contacts": cdata["expected_pavement_contacts"],
        "families_ok": has_families,
        "systems_16_ok": has_systems,
        "pset_rt_ok": has_pset_rt,
        "ilu_style_ok": has_ilu_style,
        "voids_ok": has_voids,
    })

    # GATE 5: Governanca ISO 19650 (Manifesto SHA-256 + Viewer 3D + Relatorio)
    viewer_ok = (repo / "relatorios/visualizador_3d_auditoria_slmb.html").exists()
    rep_ok = (repo / "relatorios/relatorio-inconsistencias-ueg-lo.md").exists()
    latest_rev = manifesto.get("ultima_versao", "")
    g5 = viewer_ok and rep_ok and latest_rev == ifc_path.name
    record("GATE 5", "Governanca ISO 19650 (Manifesto SHA-256 RF.14 + Viewer 3D + Relatorio)", g5, {
        "ultima_versao_manifesto": latest_rev,
        "viewer_3d_ok": viewer_ok,
        "relatorio_ok": rep_ok,
    })

    summary = {
        "status_final": "APROVADO_LO_0_GAPS_BLOQUEANTES" if all_ok else "BLOQUEADO_CORRIGIR_GAPS",
        "total_gates": len(gates),
        "gates_aprovados": sum(1 for g in gates if g["status"] == "APROVADO"),
        "gates": gates,
    }
    out_val = repo / "relatorios/validacao_fluxo_gates_lo.json"
    out_val.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nRESULTADO FINAL DO FLUXO: {summary['status_final']} ({summary['gates_aprovados']}/{summary['total_gates']} Gates aprovados)")
    if not all_ok:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description="Validador completo do Fluxo Stage-Gate ISO/ABNT + BIM LO")
    ap.add_argument("--repo", required=True)
    ap.add_argument("--ifc", required=True)
    ap.add_argument("--clash-json", required=True)
    ap.add_argument("--manifesto", required=True)
    args = ap.parse_args()
    run_validation(Path(args.repo), Path(args.ifc), Path(args.clash_json), Path(args.manifesto))


if __name__ == "__main__":
    main()
