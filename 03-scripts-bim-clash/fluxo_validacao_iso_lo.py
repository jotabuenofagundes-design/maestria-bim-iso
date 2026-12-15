#!/usr/bin/env python3
"""
Validador Automatizado do Fluxo Stage-Gate ISO/ABNT + PMBOK (Gates 0 a 5 — Todas as Disciplinas).
Garante que NENHUMA etapa avance com Gap bloqueante aberto, validando:
  - GATE 0: Nome do Projeto + Memorial Descritivo ISO + Gestão ISO 21502 / PMBOK + Skills
  - GATE 1: Carimbo UEG/GEINFRA + RT (CREA-GO / RNP) + ARTs/RRTs/CERCON
  - GATE 2: Completude das disciplinas da pasta SLMB no Manifesto
  - GATE 3: Pranchas DXF LO (ISO 3098, EXTMIN/EXTMAX, zero tarjas NAO LIBERADO, SHA-256) + AutoLISP + CTB
  - GATE 4: Modelo 3D IFC RF.14 (Famílias, 16 Sistemas, Pset RT/LO, Cores/Disciplina e 0 Clashes Críticos)
  - GATE 5: Manifesto ISO 19650 (SHA-256) + Visualizador 3D Local + Relatório Consolidado
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ISO_HEIGHTS = {1.8, 2.5, 3.5, 5.0, 7.0, 10.0, 14.0, 20.0}


def _pick_path(repo: Path, *candidates: str) -> Path:
    for rel in candidates:
        p = repo / rel
        if p.exists():
            return p
    return repo / candidates[0]


def _pick_dir(repo: Path, *candidates: str) -> Path:
    for rel in candidates:
        p = repo / rel
        if p.is_dir():
            return p
    return repo / candidates[0]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_dxf_lo(dxf_path: Path, expected_sha256: str | None = None):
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
    actual_sha = _sha256_file(dxf_path)
    sha_ok = True if not expected_sha256 else (actual_sha == expected_sha256)
    return {
        "file": dxf_path.name,
        "iso3098_ok": len(bad_heights) == 0,
        "bad_heights": sorted(set(bad_heights)),
        "extmin_extmax_ok": not ext_corrupt,
        "lo_banner_clean": len(bad_banners) == 0,
        "bad_banners": bad_banners,
        "sha256": actual_sha,
        "sha256_manifesto_ok": sha_ok,
    }


def run_validation(
    repo: Path,
    ifc_path: Path | None = None,
    clash_json: Path | None = None,
    manifesto_path: Path | None = None,
):
    gates = []
    all_ok = True

    rel_dir = _pick_dir(repo, "04-projetos/SLMB-UEG", "relatorios")
    if manifesto_path is None:
        manifesto_path = _pick_path(
            repo,
            "04-projetos/SLMB-UEG/MANIFESTO_ATUAL.json",
            "relatorios/MANIFESTO_ATUAL.json",
            "docs/MANIFESTO_ATUAL.json",
        )
    if clash_json is None:
        clash_json = _pick_path(
            repo,
            "04-projetos/SLMB-UEG/relatorio_clash_3d_rf14.json",
            "relatorios/relatorio_clash_3d_rf14.json",
        )

    def record(gate_id: str, title: str, passed: bool, details: dict):
        nonlocal all_ok
        if not passed:
            all_ok = False
        gates.append(
            {
                "gate": gate_id,
                "title": title,
                "status": "APROVADO" if passed else "BLOQUEADO",
                "details": details,
            }
        )
        icon = "PASS" if passed else "FAIL"
        print(f"[{icon}] {gate_id} — {title}")

    # GATE 0: Projeto + Memorial ISO + Árvore + Skills + Prompt
    arvore_path = _pick_path(
        repo,
        "00-politica-e-pop/arvore-fluxo-execucao-e-gaps.md",
        "docs/arvore-fluxo-execucao-e-gaps.md",
    )
    skill_pranchas = _pick_path(
        repo,
        "01-skills-e-prompts/padronizacao-pranchas-iso/SKILL.md",
        "skills/padronizacao-pranchas-iso/SKILL.md",
    )
    skill_fluxo = _pick_path(
        repo,
        "01-skills-e-prompts/fluxogramas-iso-bpmn/SKILL.md",
        "skills/fluxogramas-iso-bpmn/SKILL.md",
        "maestria-bim-iso/01-skills-e-prompts/fluxogramas-iso-bpmn/SKILL.md",
    )
    skill_3d = _pick_path(
        repo,
        "01-skills-e-prompts/desenho-tecnico-3d/SKILL.md",
        "skills/desenho-tecnico-3d/SKILL.md",
    )
    prompt_path = _pick_path(
        repo,
        "01-skills-e-prompts/pranchas-iso-master-prompt.md",
        "prompts/pranchas-iso-master-prompt.md",
    )
    arvore_ok = arvore_path.exists()
    skill_ok = skill_pranchas.exists() and skill_fluxo.exists() and skill_3d.exists()
    prompt_ok = prompt_path.exists()
    manifesto = json.loads(manifesto_path.read_text(encoding="utf-8")) if manifesto_path.exists() else {}
    g0 = arvore_ok and skill_ok and prompt_ok and bool(manifesto.get("projeto"))
    record(
        "GATE 0",
        "Topo da Arvore (Projeto + Memorial ISO + Gestao PMBOK/ISO 21502)",
        g0,
        {
            "projeto": manifesto.get("projeto"),
            "arvore_ok": arvore_ok,
            "skills_ok": {
                "padronizacao-pranchas-iso": skill_pranchas.exists(),
                "fluxogramas-iso-bpmn": skill_fluxo.exists(),
                "desenho-tecnico-3d": skill_3d.exists(),
            },
            "prompt_ok": prompt_ok,
        },
    )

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
    record(
        "GATE 2",
        "Completude Multidisciplinar da Pasta SLMB (Todas as Disciplinas)",
        g2,
        {
            "total_pastas_disciplinas": len(discs),
            "disciplinas": list(discs.keys()),
        },
    )

    # GATE 3: DXFs LO + SHA-256 + AutoLISP Page Setup por Aba + CTB ISO 128-2
    dxf_dir = _pick_dir(repo, "04-projetos/SLMB-UEG/dxfs-lo", "corrigidos_iso")
    dxf_sha_map = {
        item.get("arquivo"): item.get("sha256")
        for item in manifesto.get("dxfs_lo_corrigidos", [])
        if item.get("arquivo")
    }
    dxf_files = sorted(dxf_dir.glob("*_LO_ISO.dxf")) if dxf_dir.is_dir() else []
    dxf_checks = [check_dxf_lo(p, dxf_sha_map.get(p.name)) for p in dxf_files]
    lsp_ok = _pick_path(
        repo,
        "02-automacao-cad/UEG_PageSetup_ISO_PorAba.lsp",
        "cad/UEG_PageSetup_ISO_PorAba.lsp",
    ).exists()
    ctb_ok = _pick_path(
        repo,
        "02-automacao-cad/UEG_ISO128_CTB_Spec.json",
        "cad/UEG_ISO128_CTB_Spec.json",
    ).exists()
    g3 = (
        len(dxf_checks) >= 2
        and all(
            c["iso3098_ok"]
            and c["extmin_extmax_ok"]
            and c["lo_banner_clean"]
            and c["sha256_manifesto_ok"]
            for c in dxf_checks
        )
        and lsp_ok
        and ctb_ok
    )
    record(
        "GATE 3",
        "Padronizacao CAD/ISO (DXFs LO, ISO 3098, EXTMIN/EXTMAX, AutoLISP & CTB)",
        g3,
        {
            "dxfs": dxf_checks,
            "autolisp_pagesetup": lsp_ok,
            "ctb_iso128": ctb_ok,
        },
    )

    # GATE 4: Modelo 3D IFC (Familias, 16 Sistemas, Pset RT/LO, Cores, 0 Clashes Criticos)
    clash_script = _pick_path(
        repo,
        "03-scripts-bim-clash/clash_detection_3d.py",
        "scripts/clash_detection_3d.py",
    )
    if ifc_path is not None and ifc_path.is_file():
        subprocess.check_call(
            [
                sys.executable,
                str(clash_script),
                "--ifc",
                str(ifc_path),
                "--out-json",
                str(clash_json),
                "--tolerance",
                "0.02",
            ]
        )
        cdata = json.loads(clash_json.read_text(encoding="utf-8"))
        ifc_txt = ifc_path.read_text(errors="replace")
        has_families = "IFCRELDEFINESBYTYPE(" in ifc_txt
        has_systems = len(re.findall(r"=IFCSYSTEM\(", ifc_txt)) >= 16
        has_pset_rt = "Pset_UEG_LO_Governanca" in ifc_txt and "17852/D-GO" in ifc_txt
        has_ilu_style = "MAT_ILU_Iluminacao_Postes_LED" in ifc_txt
        has_voids = "IFCRELVOIDSELEMENT(" in ifc_txt
        zero_crit = cdata["critical_clashes"] == 0 and cdata["total_hard_clashes"] == 0
        g4 = has_families and has_systems and has_pset_rt and has_ilu_style and has_voids and zero_crit
        g4_details = {
            "modo_validacao": "execucao_direta_ifc",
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
        }
        ifc_nome_ref = ifc_path.name
    else:
        cdata = json.loads(clash_json.read_text(encoding="utf-8")) if clash_json.exists() else {}
        revs = manifesto.get("revisoes_sequenciais", [])
        rf14_entry = next((r for r in revs if r.get("rev") == "RF.14"), {})
        clash_ok = (
            bool(cdata)
            and cdata.get("critical_clashes") == 0
            and cdata.get("total_hard_clashes") == 0
            and cdata.get("validated_structural_sleeves", 0) >= 58
            and "APROVADO" in str(cdata.get("gate_4_status", ""))
        )
        rf14_ok = (
            rf14_entry.get("rev") == "RF.14"
            and rf14_entry.get("familias_ifc", 0) >= 11
            and rf14_entry.get("sistemas_disciplinares", 0) >= 16
            and bool(rf14_entry.get("sha256"))
            and rf14_entry.get("clashes_criticos") == 0
        )
        g4 = clash_ok and rf14_ok and clash_script.exists()
        g4_details = {
            "modo_validacao": "auditoria_artefatos_json_manifesto",
            "ifc": cdata.get("ifc_file") or rf14_entry.get("arquivo"),
            "unit": cdata.get("ifc_length_unit"),
            "elements": cdata.get("total_elements"),
            "critical_clashes": cdata.get("critical_clashes"),
            "high_clashes": cdata.get("high_clashes"),
            "validated_structural_sleeves": cdata.get("validated_structural_sleeves"),
            "expected_pavement_contacts": cdata.get("expected_pavement_contacts"),
            "clash_script_exists": clash_script.exists(),
            "rf14_manifesto_ok": rf14_ok,
        }
        ifc_nome_ref = cdata.get("ifc_file") or rf14_entry.get("arquivo", "")

    record(
        "GATE 4",
        "Modelo 3D BIM/IFC RF.14 (Familias, 16 Disciplinas, Luvas NBR 6118 & 0 Clashes)",
        g4,
        g4_details,
    )

    # GATE 5: Governanca ISO 19650 (Manifesto SHA-256 + Viewer 3D + Relatorio)
    viewer_ok = _pick_path(
        repo,
        "04-projetos/SLMB-UEG/visualizador_3d_auditoria_slmb.html",
        "relatorios/visualizador_3d_auditoria_slmb.html",
    ).exists()
    rep_ok = _pick_path(
        repo,
        "04-projetos/SLMB-UEG/relatorio-inconsistencias-ueg-lo.md",
        "relatorios/relatorio-inconsistencias-ueg-lo.md",
    ).exists()
    latest_rev = manifesto.get("ultima_versao", "")
    g5 = viewer_ok and rep_ok and bool(ifc_nome_ref) and (latest_rev == ifc_nome_ref)
    record(
        "GATE 5",
        "Governanca ISO 19650 (Manifesto SHA-256 RF.14 + Viewer 3D + Relatorio)",
        g5,
        {
            "ultima_versao_manifesto": latest_rev,
            "ifc_referencia": ifc_nome_ref,
            "viewer_3d_ok": viewer_ok,
            "relatorio_ok": rep_ok,
        },
    )

    summary = {
        "status_final": "APROVADO_LO_0_GAPS_BLOQUEANTES" if all_ok else "BLOQUEADO_CORRIGIR_GAPS",
        "total_gates": len(gates),
        "gates_aprovados": sum(1 for g in gates if g["status"] == "APROVADO"),
        "gates": gates,
    }
    out_val = rel_dir / "validacao_fluxo_gates_lo.json"
    out_val.parent.mkdir(parents=True, exist_ok=True)
    out_val.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"\nRESULTADO FINAL DO FLUXO: {summary['status_final']} "
        f"({summary['gates_aprovados']}/{summary['total_gates']} Gates aprovados)"
    )
    if not all_ok:
        sys.exit(1)


def main():
    default_repo = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description="Validador completo do Fluxo Stage-Gate ISO/ABNT + BIM LO")
    ap.add_argument("--repo", default=str(default_repo), help="Pasta raiz do repositório MaestrIA")
    ap.add_argument("--ifc", default=None, help="Arquivo .ifc para execução direta do Clash Detection 3D")
    ap.add_argument("--clash-json", default=None, help="JSON de saída/leitura do Clash Detection 3D")
    ap.add_argument("--manifesto", default=None, help="Caminho para MANIFESTO_ATUAL.json")
    args = ap.parse_args()

    run_validation(
        Path(args.repo).resolve(),
        Path(args.ifc).resolve() if args.ifc else None,
        Path(args.clash_json).resolve() if args.clash_json else None,
        Path(args.manifesto).resolve() if args.manifesto else None,
    )


if __name__ == "__main__":
    main()
