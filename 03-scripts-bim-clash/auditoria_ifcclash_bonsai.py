#!/usr/bin/env python3
"""Auditoria de coordenação no estilo do Bonsai, sem interface: IfcOpenShell + IfcClash.

Segue a skill ``01-skills-e-prompts/bonsai-bim`` (referência de coordenação):

1. validação do esquema com ``ifcopenshell.validate``;
2. verificação de dados: IfcProject, estrutura espacial, GlobalIds ausentes ou
   duplicados, elementos sem pavimento, sem geometria, sem material e sem
   propriedades, aberturas, georreferenciamento e unidade;
3. interferências **pela geometria exata** (não por caixa envolvente), com o mesmo
   motor do IfcClash do Bonsai: ``ifcopenshell.geom.tree`` (backend
   ``opencascade.trianglebvh``), modo ``intersection``, com tolerância de
   penetração e ``check_all``;
4. relatório JSON e, opcionalmente, pendências BCF 2.1 (``gerar_bcf_clash.py``).

A disciplina de cada elemento segue esta ordem:
1. as regras por nome (``--regras``, mesmo formato do conversor);
2. o ObjectType de origem, se for um código válido;
3. o pavimento de origem (``--disciplina-pavimento Drenagem=HID``);
4. o padrão pela classe.

Os pares comparados são os do motor de clash do repositório: HID contra ARQ, EST,
FUN, ILU e CER. Para incluir outros, use ``--par``.

Uso:
    python3 auditoria_ifcclash_bonsai.py MODELO.ifc --saida auditoria.json \
        [--regras regras_disciplina_slmb.json] [--disciplina-pavimento Drenagem=HID ...] \
        [--tolerancia 0.002] [--bcf pendencias.bcfzip] [--rotulo R25]

Exige o IfcOpenShell (``pip install ifcopenshell``). Códigos: 0 sem interferências;
1 com interferências; 2 erro.
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import multiprocessing
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

AQUI = Path(__file__).resolve().parent
VERSAO = "1.0.0"
PARES_PADRAO = ("ARQ x HID", "EST x HID", "FUN x HID", "ILU x HID", "CER x HID")


def _modulo(nome: str):
    spec = importlib.util.spec_from_file_location(nome, AQUI / f"{nome}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(nome, mod)
    spec.loader.exec_module(mod)
    return mod


conv = _modulo("converter_ifc_motor_clash")
bcf = _modulo("gerar_bcf_clash")


def _par(texto: str) -> Tuple[str, str]:
    a, _, b = texto.upper().replace("×", "X").partition(" X ")
    a, b = a.strip(), b.strip()
    if not a or not b:
        raise conv.ErroConversao(f"par inválido: {texto!r} (use 'EST x HID')")
    return tuple(sorted((a, b)))  # type: ignore[return-value]


def verificar_dados(modelo) -> Dict:
    """Verificações de dados da referência de coordenação da skill Bonsai."""
    import ifcopenshell.util.element as ue

    elementos = [e for e in modelo.by_type("IfcElement")
                 if not e.is_a("IfcFeatureElement") and not e.is_a("IfcVirtualElement")]
    guids = collections.Counter(e.GlobalId for e in modelo.by_type("IfcRoot"))
    sem_pav, sem_geo, sem_mat, sem_pset = [], [], [], []
    for e in elementos:
        if ue.get_container(e) is None and ue.get_aggregate(e) is None:
            sem_pav.append(e.GlobalId)
        if not e.Representation:
            sem_geo.append(e.GlobalId)
        if not ue.get_material(e, should_skip_usage=True):
            sem_mat.append(e.GlobalId)
        if not ue.get_psets(e):
            sem_pset.append(e.GlobalId)
    georef = {}
    if modelo.schema != "IFC2X3":
        georef["IfcMapConversion"] = len(modelo.by_type("IfcMapConversion"))
        georef["IfcProjectedCRS"] = len(modelo.by_type("IfcProjectedCRS"))
    sites = modelo.by_type("IfcSite")
    if sites:
        s = sites[0]
        georef["IfcSite.RefLatitude"] = bool(s.RefLatitude)
        georef["IfcSite.RefElevation"] = s.RefElevation
    unidade = None
    projeto = modelo.by_type("IfcProject")
    if projeto and projeto[0].UnitsInContext:
        for u in projeto[0].UnitsInContext.Units:
            if u.is_a("IfcNamedUnit") and u.UnitType == "LENGTHUNIT":
                unidade = f"{getattr(u, 'Prefix', None) or ''}{getattr(u, 'Name', '')}"
    return {
        "esquema": modelo.schema,
        "ifcproject": len(projeto),
        "estrutura_espacial": {c: len(modelo.by_type(c)) for c in ("IfcSite", "IfcBuilding", "IfcBuildingStorey")},
        "unidade_comprimento": unidade,
        "elementos": len(elementos),
        "classes": dict(collections.Counter(e.is_a() for e in elementos).most_common()),
        "globalids_duplicados": {g: n for g, n in guids.items() if n > 1},
        "globalids_ausentes": sum(1 for e in modelo.by_type("IfcRoot") if not e.GlobalId),
        "sem_pavimento": len(sem_pav),
        "sem_geometria": len(sem_geo),
        "sem_material": len(sem_mat),
        "sem_propriedades": len(sem_pset),
        "aberturas_ifcopeningelement": len(modelo.by_type("IfcOpeningElement")),
        "tipos_ifctypeobject": len(modelo.by_type("IfcTypeObject")),
        "georreferenciamento": georef,
        "exemplos": {"sem_pavimento": sem_pav[:5], "sem_geometria": sem_geo[:5], "sem_material": sem_mat[:5]},
    }


def validar_esquema(modelo) -> Dict:
    import ifcopenshell.validate as validate
    registro = validate.json_logger()
    validate.validate(modelo, registro)
    tipos = collections.Counter(str(s.get("type", "erro")) for s in registro.statements)
    return {"ferramenta": "ifcopenshell.validate (esquema e atributos, sem regras EXPRESS)",
            "ocorrencias": len(registro.statements), "por_tipo": dict(tipos),
            "exemplos": [str(s.get("message", s))[:300] for s in registro.statements[:5]]}


def classificar_elementos(modelo, regras, por_pavimento: Dict[str, str]) -> Dict[int, dict]:
    import ifcopenshell.util.element as ue
    saida = {}
    for e in modelo.by_type("IfcElement"):
        if e.is_a("IfcFeatureElement") or e.is_a("IfcVirtualElement") or not e.Representation:
            continue
        cont = ue.get_container(e)
        pav = cont.Name if cont is not None else None
        dado = {"nome": e.Name or "", "object_type": getattr(e, "ObjectType", None),
                "classe_origem": e.is_a(), "classe_motor": conv.classe_motor(e.is_a)}
        disc, motivo = conv.classificar(dado, regras, por_pavimento.get(pav or ""))
        if motivo == "disciplina do arquivo":
            motivo = f"pavimento {pav}"
        saida[e.id()] = dict(dado, disciplina=disc, motivo=motivo, pavimento=pav, guid=e.GlobalId, entidade=e)
    return saida


def interferencias(modelo, classes: Dict[int, dict], pares: Sequence[Tuple[str, str]],
                   tolerancia: float, processos: int) -> List[dict]:
    """IfcClash, modo intersection: mesmo motor e mesmas chamadas do Clasher do Bonsai."""
    import ifcopenshell.geom

    config = ifcopenshell.geom.settings()
    arvore = ifcopenshell.geom.tree(backend="opencascade.trianglebvh")
    alvos = [d["entidade"] for d in classes.values()]
    iterador = ifcopenshell.geom.iterator(config, modelo, max(1, processos), include=alvos)
    if not iterador.initialize():
        raise conv.ErroConversao("o IfcOpenShell não conseguiu gerar a geometria do modelo")
    while True:
        arvore.add_element(iterador.get())
        if not iterador.next():
            break
    por_disc: Dict[str, list] = collections.defaultdict(list)
    for d in classes.values():
        por_disc[d["disciplina"]].append(d["entidade"])
    vistos = set()
    achados = []
    for a, b in pares:
        grupo_a, grupo_b = por_disc.get(a, []), por_disc.get(b, [])
        if not grupo_a or not grupo_b:
            continue
        for r in arvore.clash_intersection_many(grupo_a, grupo_b, tolerance=tolerancia, check_all=True):
            chave = tuple(sorted((r.a.id(), r.b.id())))
            if chave in vistos or r.a.id() == r.b.id():
                continue
            vistos.add(chave)
            da, db = classes[r.a.id()], classes[r.b.id()]
            p1, p2 = list(r.p1), list(r.p2)
            achados.append({
                "pair": f"{a} x {b}",
                "elem_a": {"id": r.a.id(), "guid": da["guid"], "discipline": da["disciplina"],
                           "class": da["classe_origem"], "name": da["nome"], "pavimento": da["pavimento"]},
                "elem_b": {"id": r.b.id(), "guid": db["guid"], "discipline": db["disciplina"],
                           "class": db["classe_origem"], "name": db["nome"], "pavimento": db["pavimento"]},
                "tipo": str(ifcopenshell.geom.tree.get_clash_type(r.clash_type)),
                "penetracao_m": round(float(r.distance), 4),
                "p1": [round(x, 4) for x in p1], "p2": [round(x, 4) for x in p2],
                "center_m": [round((x + y) / 2, 4) for x, y in zip(p1, p2)],
                "overlap_m": [max(abs(float(r.distance)), 0.05)] * 3,
            })
    achados.sort(key=lambda c: -c["penetracao_m"])
    return achados


def _descricao(c: dict, tolerancia: float) -> str:
    a, b = c["elem_a"], c["elem_b"]
    cx, cy, cz = c["center_m"]
    return (
        f"Interferência pela geometria exata (IfcClash/IfcOpenShell, modo intersection, tolerância "
        f"{tolerancia * 1000:.0f} mm), par {c['pair']}.\n"
        f"Elemento A: {a['name']} ({a['discipline']}, {a['class']}, pavimento {a['pavimento']}, GlobalId {a['guid']}).\n"
        f"Elemento B: {b['name']} ({b['discipline']}, {b['class']}, pavimento {b['pavimento']}, GlobalId {b['guid']}).\n"
        f"Penetração: {c['penetracao_m'] * 100:.1f} cm; ponto da interferência em "
        f"({cx:.3f}; {cy:.3f}; {cz:.3f}) m.\n"
        "Confirme no modelo e defina a solução (desvio, rebaixo, luva com IfcOpeningElement ou ajuste da peça)."
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Auditoria Bonsai/IfcClash (geometria exata) de um IFC.")
    ap.add_argument("ifc", type=Path)
    ap.add_argument("--saida", required=True, type=Path, help="relatório JSON")
    ap.add_argument("--regras", type=Path, help="regras de disciplina por nome (JSON do conversor)")
    ap.add_argument("--disciplina-pavimento", action="append", default=[], metavar="PAVIMENTO=COD")
    ap.add_argument("--par", action="append", default=[], help='par extra, ex.: "EST x FUN"')
    ap.add_argument("--so-pares-informados", action="store_true", help="não usar os pares padrão do motor")
    ap.add_argument("--tolerancia", type=float, default=0.002, help="penetração mínima em metros (padrão 2 mm)")
    ap.add_argument("--nome-regex", help="só vão para o BCF conflitos com algum elemento cujo nome case")
    ap.add_argument("--excluir-regex", help="conflitos com elemento cujo nome case não vão para o BCF")
    ap.add_argument("--bcf", type=Path, help="gera também as pendências BCF 2.1 (.bcfzip)")
    ap.add_argument("--rotulo", action="append", default=[])
    ap.add_argument("--autor", default="maestria-bim")
    ap.add_argument("--processos", type=int, default=multiprocessing.cpu_count())
    args = ap.parse_args(argv)

    try:
        import ifcopenshell
    except ImportError:
        print("ERRO: instale o IfcOpenShell: pip install ifcopenshell", file=sys.stderr)
        return 2
    try:
        if not args.ifc.is_file():
            raise conv.ErroConversao(f"arquivo não encontrado: {args.ifc}")
        for destino in filter(None, (args.saida, args.bcf)):
            if destino.resolve() == args.ifc.resolve():
                raise conv.ErroConversao(f"a saída {destino} é a própria entrada")
        if args.tolerancia < 0:
            raise conv.ErroConversao("a tolerância não pode ser negativa")
        regras = conv.carregar_regras(args.regras)
        por_pav = {}
        for v in args.disciplina_pavimento:
            pav, sep, cod = v.rpartition("=")
            if not sep or not pav:
                raise conv.ErroConversao(f"--disciplina-pavimento inválido: {v!r}")
            por_pav[pav] = cod.strip().upper()
        pares = [] if args.so_pares_informados else [_par(p) for p in PARES_PADRAO]
        pares += [_par(p) for p in args.par]
        pares = list(dict.fromkeys(pares))
        modelo = ifcopenshell.open(str(args.ifc))
        classes = classificar_elementos(modelo, regras, por_pav)
        achados = interferencias(modelo, classes, pares, args.tolerancia, args.processos)
        relatorio = {
            "ferramenta": f"auditoria_ifcclash_bonsai {VERSAO} (IfcOpenShell {ifcopenshell.version})",
            "arquivo": args.ifc.name,
            "data": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "validacao_esquema": validar_esquema(modelo),
            "dados": verificar_dados(modelo),
            "disciplinas": dict(collections.Counter(d["disciplina"] for d in classes.values())),
            "motivo_disciplina": dict(collections.Counter(d["motivo"] for d in classes.values())),
            "regra_interferencia": {"modo": "intersection", "tolerancia_m": args.tolerancia,
                                    "check_all": True, "pares": [" x ".join(p) for p in pares]},
            "total_interferencias": len(achados),
            "por_par": dict(collections.Counter(c["pair"] for c in achados)),
            "interferencias": achados,
        }
        args.saida.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
        if args.bcf:
            escolhidos = bcf.escolher(achados, [], args.nome_regex, args.excluir_regex)
            if escolhidos:
                guids = {c[k]["id"]: c[k]["guid"] for c in escolhidos for k in ("elem_a", "elem_b")}
                projeto = modelo.by_type("IfcProject")[0].GlobalId
                opcoes = {"arquivo_modelo": args.ifc.name,
                          "data": relatorio["data"], "autor": args.autor, "prioridade": "Crítica",
                          "situacao": "Aberta", "tipo": "Conflito", "rotulos": ["IfcClash"] + args.rotulo}
                for c in escolhidos:
                    c["descricao"] = _descricao(c, args.tolerancia)
                bcf.gravar_zip(bcf.gerar(escolhidos, guids, projeto, opcoes), args.bcf)
    except conv.ErroConversao as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"ERRO de leitura/gravação: {exc}", file=sys.stderr)
        return 2

    d = relatorio["dados"]
    print(f"{args.ifc.name}: {d['elementos']} elementos, esquema {d['esquema']}, "
          f"{relatorio['validacao_esquema']['ocorrencias']} ocorrência(s) de validação")
    print(f"  disciplinas: {relatorio['disciplinas']}")
    print(f"  interferências (geometria exata, ≥ {args.tolerancia * 1000:.0f} mm): {len(achados)} {relatorio['por_par']}")
    return 1 if achados else 0


if __name__ == "__main__":
    sys.exit(main())
