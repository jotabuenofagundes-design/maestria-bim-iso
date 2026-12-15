#!/usr/bin/env python3
"""Converte um ou mais IFC para o formato lido pelo motor de clash do repositório.

O motor ``clash_detection_3d.py`` só enxerga elementos que tenham:

* geometria ``IfcFacetedBrep`` (cadeia ProductDefinitionShape → ShapeRepresentation
  com um único item → FacetedBrep → ClosedShell → Face → PolyLoop → CartesianPoint),
  com coordenadas já em coordenadas globais (ele não aplica ObjectPlacement);
* o código da disciplina (ARQ, EST, FUN, ILU, CER, HID, PAV) no ``ObjectType``;
* uma das classes que ele reconhece (IFCWALL, IFCBEAM, IFCCOLUMN, ...);
* uma entidade por linha, sem espaços (``#n=IFCX(...);``).

Modelos exportados por programas comerciais ou gerados por script quase nunca
atendem a isso (sólidos extrudados, malhas trianguladas, mapeamentos, ObjectType
vazio). Este conversor:

1. triangula cada elemento em coordenadas globais com o IfcOpenShell (metros);
2. classifica a disciplina por regras (arquivo JSON) → ObjectType de origem, se já
   for um código válido → disciplina forçada por arquivo → padrão pela classe;
3. remove duplicatas entre arquivos (mesmo GlobalId, ou mesma classe e mesma
   caixa envolvente arredondada a 1 cm) — o primeiro arquivo informado vence;
4. grava um IFC2X3 completo (projeto em metros, terreno, edificação, pavimentos,
   relações de contenção) com a geometria em IfcFacetedBrep, mantendo o GlobalId de
   origem de cada elemento.

Somente a leitura da geometria precisa do IfcOpenShell (``pip install
ifcopenshell``); a classificação e a gravação usam só a biblioteca padrão.

Uso:
    python3 converter_ifc_motor_clash.py ENTRADA.ifc [MAIS.ifc ...] \
        --saida SLMB_FED_MOTOR.ifc [--regras regras.json] \
        [--disciplina-arquivo ENTRADA.ifc=EST] [--relatorio conversao.json]

Códigos de saída: 0 convertido; 1 nenhum elemento convertido; 2 erro de uso/E-S.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

VERSAO = "1.0.0"

DISCIPLINAS_MOTOR = ("ARQ", "EST", "FUN", "ILU", "CER", "HID", "PAV")
# Disciplinas aceitas além das do motor (o motor as ignora nos pares de conflito,
# mas elas continuam no modelo, rastreáveis).
DISCIPLINAS_EXTRAS = ("ELE", "GEN")

# Classe IFC de origem (ou ancestral) → classe que o motor reconhece. A ordem
# importa: a primeira classe de que o elemento é instância vence.
MAPA_CLASSES: Tuple[Tuple[str, str], ...] = (
    ("IfcDistributionFlowElement", "IFCFLOWSEGMENT"),
    ("IfcFooting", "IFCFOOTING"),
    ("IfcPile", "IFCPILE"),
    ("IfcColumn", "IFCCOLUMN"),
    ("IfcBeam", "IFCBEAM"),
    ("IfcMember", "IFCMEMBER"),
    ("IfcSlab", "IFCSLAB"),
    ("IfcRailing", "IFCRAILING"),
    ("IfcDoor", "IFCDOOR"),
    ("IfcCurtainWall", "IFCBUILDINGELEMENTPROXY"),
    ("IfcWall", "IFCWALL"),
)
CLASSES_BASE = tuple(base for base, _ in MAPA_CLASSES)
CLASSE_PADRAO = "IFCBUILDINGELEMENTPROXY"

DISCIPLINA_POR_CLASSE = {
    "IFCFOOTING": "FUN",
    "IFCPILE": "FUN",
    "IFCCOLUMN": "EST",
    "IFCBEAM": "EST",
    "IFCMEMBER": "EST",
    "IFCSLAB": "PAV",
    "IFCRAILING": "CER",
    "IFCDOOR": "ARQ",
    "IFCWALL": "ARQ",
    "IFCFLOWSEGMENT": "HID",
    "IFCBUILDINGELEMENTPROXY": "ARQ",
}

# Atributos de cada classe IFC2X3 depois dos 8 de IfcElement (GlobalId,
# OwnerHistory, Name, Description, ObjectType, ObjectPlacement, Representation, Tag).
ATRIBUTOS_EXTRAS = {
    "IFCWALL": "",
    "IFCBEAM": "",
    "IFCCOLUMN": "",
    "IFCMEMBER": "",
    "IFCFLOWSEGMENT": "",
    "IFCSLAB": ",.NOTDEFINED.",
    "IFCRAILING": ",.NOTDEFINED.",
    "IFCFOOTING": ",.NOTDEFINED.",
    "IFCPILE": ",.NOTDEFINED.,$",
    "IFCDOOR": ",$,$",
    "IFCBUILDINGELEMENTPROXY": ",$",
}

PAVIMENTO_PADRAO = "Nivel_00"
CARACTERES_GUID = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"
RE_GUID = re.compile(r"^[0-3][0-9A-Za-z_$]{21}$")


class ErroConversao(Exception):
    """Erro de uso ou de dados que impede a conversão."""


# --------------------------------------------------------------------------- #
# Utilidades puras (sem IfcOpenShell)
# --------------------------------------------------------------------------- #
def comprimir_guid(u: uuid.UUID) -> str:
    """UUID → GlobalId IFC de 22 caracteres (base 64 do IFC)."""
    n = u.int
    saida = []
    for _ in range(22):
        saida.append(CARACTERES_GUID[n % 64])
        n //= 64
    return "".join(reversed(saida))


def guid_deterministico(*partes: str) -> str:
    """GlobalId estável para a mesma entrada (conversão reprodutível)."""
    return comprimir_guid(uuid.uuid5(uuid.NAMESPACE_URL, "maestria-bim/" + "/".join(partes)))


def texto_step(valor: Optional[str]) -> str:
    """Codifica texto como literal STEP aceito pelo motor.

    * fora do ASCII imprimível → ``\\X2\\HHHH\\X0\\`` (ISO 10303-21);
    * ``\\`` → ``\\\\``;
    * ``'`` → ``’`` e ``;`` → ``,``: o motor separa entidades por ``;`` e lê nomes
      com ``'[^']*'``, então esses dois caracteres quebrariam a leitura.
    """
    if valor is None:
        return "$"
    texto = str(valor).replace("'", "’").replace(";", ",")
    texto = re.sub(r"[\x00-\x1f\x7f]", " ", texto)
    partes: List[str] = []
    bloco: List[str] = []

    def fechar_bloco() -> None:
        if bloco:
            partes.append("\\X2\\" + "".join(bloco) + "\\X0\\")
            bloco.clear()

    for ch in texto:
        cp = ord(ch)
        if 32 <= cp <= 126:
            fechar_bloco()
            partes.append("\\\\" if ch == "\\" else ch)
        elif cp <= 0xFFFF:
            bloco.append("%04X" % cp)
        else:  # fora do plano básico: par substituto UTF-16
            cp -= 0x10000
            bloco.append("%04X" % (0xD800 + (cp >> 10)))
            bloco.append("%04X" % (0xDC00 + (cp & 0x3FF)))
    fechar_bloco()
    return "'" + "".join(partes) + "'"


def numero_step(x: float) -> str:
    """Real STEP com ponto decimal obrigatório e 6 casas (micrômetro em metros)."""
    if x != x or x in (float("inf"), float("-inf")):
        raise ErroConversao("coordenada não finita na geometria")
    s = ("%.6f" % x).rstrip("0")
    if s in ("-0.", "-0"):
        s = "0."
    return s


def classe_motor(e_instancia: Callable[[str], bool]) -> str:
    """Escolhe a classe do motor a partir de um predicado ``is_a`` do elemento."""
    for base, alvo in MAPA_CLASSES:
        if e_instancia(base):
            return alvo
    return CLASSE_PADRAO


def carregar_regras(caminho: Optional[Path]) -> List[dict]:
    """Lê e valida o arquivo de regras de disciplina."""
    if caminho is None:
        return []
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ErroConversao(f"não foi possível ler as regras {caminho}: {exc}") from exc
    regras = dados.get("regras") if isinstance(dados, dict) else None
    if not isinstance(regras, list):
        raise ErroConversao(f"{caminho}: esperado objeto com a lista 'regras'")
    validas = []
    for i, r in enumerate(regras, 1):
        if not isinstance(r, dict) or "disciplina" not in r:
            raise ErroConversao(f"{caminho}: regra {i} sem 'disciplina'")
        disc = str(r["disciplina"]).upper()
        if disc not in DISCIPLINAS_MOTOR + DISCIPLINAS_EXTRAS:
            raise ErroConversao(f"{caminho}: regra {i} com disciplina desconhecida {disc!r}")
        try:
            padrao = re.compile(r.get("nome_regex", ""), re.IGNORECASE)
        except re.error as exc:
            raise ErroConversao(f"{caminho}: regra {i} com expressão inválida: {exc}") from exc
        classes = r.get("classes")
        if classes is not None and not (isinstance(classes, list) and all(isinstance(c, str) for c in classes)):
            raise ErroConversao(f"{caminho}: regra {i}: 'classes' deve ser lista de textos")
        validas.append({
            "disciplina": disc,
            "padrao": padrao,
            "classes": {c.upper() for c in classes} if classes else None,
            "descricao": r.get("descricao", ""),
        })
    return validas


def classificar(elemento: dict, regras: Sequence[dict], disciplina_arquivo: Optional[str]) -> Tuple[str, str]:
    """Devolve (disciplina, motivo). Ordem: regra → ObjectType válido → arquivo → classe."""
    nome = elemento.get("nome") or ""
    classes = {elemento["classe_origem"].upper(), elemento["classe_motor"]}
    for r in regras:
        if r["classes"] is not None and not (r["classes"] & classes):
            continue
        if r["padrao"].search(nome):
            return r["disciplina"], "regra: " + (r["descricao"] or r["padrao"].pattern)
    ot = (elemento.get("object_type") or "").strip().upper()
    if ot in DISCIPLINAS_MOTOR:
        return ot, "ObjectType de origem"
    if disciplina_arquivo:
        return disciplina_arquivo, "disciplina do arquivo"
    return DISCIPLINA_POR_CLASSE.get(elemento["classe_motor"], "GEN"), "padrão da classe"


def caixa(vertices: Sequence[Tuple[float, float, float]]) -> Tuple[float, ...]:
    xs, ys, zs = zip(*vertices)
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def chave_duplicata(elemento: dict) -> Tuple:
    return (elemento["classe_motor"],) + tuple(round(v, 2) for v in caixa(elemento["vertices"]))


def deduplicar(elementos: Iterable[dict]) -> Tuple[List[dict], List[dict]]:
    """Remove elementos repetidos entre arquivos; o primeiro visto é mantido."""
    vistos_guid: Dict[str, dict] = {}
    vistos_caixa: Dict[Tuple, dict] = {}
    mantidos: List[dict] = []
    removidos: List[dict] = []
    for e in elementos:
        guid = e.get("guid")
        chave = chave_duplicata(e)
        original = (vistos_guid.get(guid) if guid else None) or vistos_caixa.get(chave)
        if original is not None and original["arquivo"] != e["arquivo"]:
            removidos.append({"nome": e["nome"], "arquivo": e["arquivo"], "guid": guid,
                              "mantido": original["nome"], "mantido_arquivo": original["arquivo"]})
            continue
        if guid:
            vistos_guid.setdefault(guid, e)
        vistos_caixa.setdefault(chave, e)
        mantidos.append(e)
    return mantidos, removidos


# --------------------------------------------------------------------------- #
# Gravação do IFC no formato do motor
# --------------------------------------------------------------------------- #
class EscritorIfcMotor:
    """Monta o IFC2X3 linha a linha, no formato exato que o motor lê."""

    def __init__(self, nome_projeto: str, origem: str) -> None:
        self.linhas: List[str] = []
        self.proximo = 1
        self.nome_projeto = nome_projeto
        self.origem = origem
        self.pavimentos: Dict[str, int] = {}
        self.contidos: Dict[int, List[int]] = {}
        self.guids_usados: set = set()
        self._base()

    def add(self, corpo: str) -> int:
        n = self.proximo
        self.proximo += 1
        self.linhas.append(f"#{n}={corpo};")
        return n

    def _base(self) -> None:
        a = self.add
        pessoa = a("IFCPERSON($,'MaestrIA','BIM',$,$,$,$,$)")
        org = a("IFCORGANIZATION($,'MaestrIA BIM ISO',$,$,$)")
        pessoa_org = a(f"IFCPERSONANDORGANIZATION(#{pessoa},#{org},$)")
        app = a(f"IFCAPPLICATION(#{org},'{VERSAO}','converter_ifc_motor_clash','maestria-converter')")
        self.historico = a(f"IFCOWNERHISTORY(#{pessoa_org},#{app},$,.ADDED.,$,$,$,0)")
        origem = a("IFCCARTESIANPOINT((0.,0.,0.))")
        eixo_z = a("IFCDIRECTION((0.,0.,1.))")
        eixo_x = a("IFCDIRECTION((1.,0.,0.))")
        self.eixos = a(f"IFCAXIS2PLACEMENT3D(#{origem},#{eixo_z},#{eixo_x})")
        self.contexto = a(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#{self.eixos},$)")
        u_comp = a("IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)")
        u_area = a("IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.)")
        u_vol = a("IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.)")
        u_ang = a("IFCSIUNIT(*,.PLANEANGLEUNIT.,$,.RADIAN.)")
        unidades = a(f"IFCUNITASSIGNMENT((#{u_comp},#{u_area},#{u_vol},#{u_ang}))")
        h = self.historico
        self.projeto = a(f"IFCPROJECT('{guid_deterministico(self.origem, 'projeto')}',#{h},"
                         f"{texto_step(self.nome_projeto)},$,$,$,$,(#{self.contexto}),#{unidades})")
        self.loc_terreno = a(f"IFCLOCALPLACEMENT($,#{self.eixos})")
        self.terreno = a(f"IFCSITE('{guid_deterministico(self.origem, 'terreno')}',#{h},'Terreno',$,$,"
                         f"#{self.loc_terreno},$,$,.ELEMENT.,$,$,$,$,$)")
        self.loc_edificacao = a(f"IFCLOCALPLACEMENT(#{self.loc_terreno},#{self.eixos})")
        self.edificacao = a(f"IFCBUILDING('{guid_deterministico(self.origem, 'edificacao')}',#{h},'Edificacao',$,$,"
                            f"#{self.loc_edificacao},$,$,.ELEMENT.,$,$,$)")
        a(f"IFCRELAGGREGATES('{guid_deterministico(self.origem, 'agr-projeto')}',#{h},$,$,#{self.projeto},(#{self.terreno}))")
        a(f"IFCRELAGGREGATES('{guid_deterministico(self.origem, 'agr-terreno')}',#{h},$,$,#{self.terreno},(#{self.edificacao}))")

    def pavimento(self, nome: str, elevacao: float) -> Tuple[int, int]:
        if nome not in self.pavimentos:
            loc = self.add(f"IFCLOCALPLACEMENT(#{self.loc_edificacao},#{self.eixos})")
            pid = self.add(f"IFCBUILDINGSTOREY('{guid_deterministico(self.origem, 'pav', nome)}',#{self.historico},"
                           f"{texto_step(nome)},$,$,#{loc},$,$,.ELEMENT.,{numero_step(elevacao)})")
            self.pavimentos[nome] = pid
            self._loc_pav = getattr(self, "_loc_pav", {})
            self._loc_pav[pid] = loc
        pid = self.pavimentos[nome]
        return pid, self._loc_pav[pid]

    def elemento(self, e: dict) -> int:
        """Grava a malha do elemento como IfcFacetedBrep e devolve o id da entidade."""
        indices: Dict[Tuple[float, float, float], int] = {}
        ids_vertices: List[int] = []
        for v in e["vertices"]:
            chave = (round(v[0], 6), round(v[1], 6), round(v[2], 6))
            if chave not in indices:
                indices[chave] = self.add("IFCCARTESIANPOINT((%s,%s,%s))" % tuple(numero_step(c) for c in chave))
            ids_vertices.append(indices[chave])
        faces = []
        for tri in e["triangulos"]:
            pts = [ids_vertices[i] for i in tri]
            if len(set(pts)) < 3:  # triângulo degenerado após o arredondamento
                continue
            laco = self.add("IFCPOLYLOOP((%s))" % ",".join(f"#{p}" for p in pts))
            limite = self.add(f"IFCFACEOUTERBOUND(#{laco},.T.)")
            faces.append(self.add(f"IFCFACE((#{limite}))"))
        if not faces:
            raise ErroConversao(f"elemento {e['nome']!r} sem faces válidas")
        casca = self.add("IFCCLOSEDSHELL((%s))" % ",".join(f"#{f}" for f in faces))
        brep = self.add(f"IFCFACETEDBREP(#{casca})")
        rep = self.add(f"IFCSHAPEREPRESENTATION(#{self.contexto},'Body','Brep',(#{brep}))")
        forma = self.add(f"IFCPRODUCTDEFINITIONSHAPE($,$,(#{rep}))")
        pav, loc_pav = self.pavimento(e.get("pavimento") or PAVIMENTO_PADRAO, e.get("elevacao") or 0.0)
        # Geometria já está em coordenadas globais; a locação do elemento é a
        # identidade relativa ao pavimento, que também é a identidade.
        loc = self.add(f"IFCLOCALPLACEMENT(#{loc_pav},#{self.eixos})")
        classe = e["classe_motor"]
        descricao = f"Origem: {e['classe_origem']} | {e['arquivo']}"
        # Mantém o GlobalId de origem (rastreabilidade: tópicos BCF valem no IFC original e no
        # convertido). Só gera outro se estiver ausente, malformado ou já usado.
        guid = e.get("guid")
        if not (isinstance(guid, str) and RE_GUID.match(guid)) or guid in self.guids_usados:
            guid = guid_deterministico(self.origem, e["arquivo"], str(e.get("guid")), e["nome"])
        self.guids_usados.add(guid)
        eid = self.add(
            f"{classe}('{guid}',#{self.historico},{texto_step(e['nome'])},{texto_step(descricao)},"
            f"'{e['disciplina']}',#{loc},#{forma},{texto_step(e.get('tag'))}{ATRIBUTOS_EXTRAS[classe]})"
        )
        self.contidos.setdefault(pav, []).append(eid)
        return eid

    def texto(self, descricao_arquivo: str) -> str:
        for pav, ids in self.contidos.items():
            self.add(f"IFCRELCONTAINEDINSPATIALSTRUCTURE('{guid_deterministico(self.origem, 'cont', str(pav))}',"
                     f"#{self.historico},$,$,(%s),#{pav})" % ",".join(f"#{i}" for i in ids))
        if self.pavimentos:
            self.add(f"IFCRELAGGREGATES('{guid_deterministico(self.origem, 'agr-edif')}',#{self.historico},$,$,"
                     f"#{self.edificacao},(%s))" % ",".join(f"#{p}" for p in self.pavimentos.values()))
        agora = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        cabecalho = [
            "ISO-10303-21;",
            "HEADER;",
            f"FILE_DESCRIPTION(('ViewDefinition [CoordinationView]',{texto_step(descricao_arquivo)}),'2;1');",
            f"FILE_NAME({texto_step(self.nome_projeto + '.ifc')},'{agora}',('MaestrIA'),('MaestrIA BIM ISO'),"
            f"'converter_ifc_motor_clash {VERSAO}','converter_ifc_motor_clash {VERSAO}','');",
            "FILE_SCHEMA(('IFC2X3'));",
            "ENDSEC;",
            "DATA;",
        ]
        return "\n".join(cabecalho + self.linhas + ["ENDSEC;", "END-ISO-10303-21;", ""])


# --------------------------------------------------------------------------- #
# Leitura da geometria (IfcOpenShell)
# --------------------------------------------------------------------------- #
def _importar_ifcopenshell():
    try:
        import ifcopenshell  # noqa: F401
        import ifcopenshell.geom  # noqa: F401
    except ImportError as exc:  # pragma: no cover - depende do ambiente
        raise ErroConversao(
            "o IfcOpenShell é necessário para ler a geometria: pip install ifcopenshell"
        ) from exc
    return ifcopenshell


def _pavimento_de(elemento) -> Tuple[Optional[str], float]:
    try:
        import ifcopenshell.util.element as ue
        contenedor = ue.get_container(elemento)
    except Exception:  # pragma: no cover - utilitário opcional
        contenedor = None
    while contenedor is not None and not contenedor.is_a("IfcBuildingStorey"):
        try:
            contenedor = ue.get_aggregate(contenedor)
        except Exception:  # pragma: no cover
            contenedor = None
    if contenedor is None:
        return None, 0.0
    elev = getattr(contenedor, "Elevation", None)
    return contenedor.Name or PAVIMENTO_PADRAO, float(elev or 0.0)


def extrair_elementos(caminho: Path, processos: int = 1) -> Tuple[List[dict], List[dict]]:
    """Triangula os elementos de um IFC em coordenadas globais (metros).

    Devolve (elementos_com_geometria, elementos_sem_geometria).
    """
    ifcopenshell = _importar_ifcopenshell()
    try:
        modelo = ifcopenshell.open(str(caminho))
    except Exception as exc:
        raise ErroConversao(f"não foi possível abrir {caminho}: {exc}") from exc
    alvos = [
        e for e in modelo.by_type("IfcElement")
        if not e.is_a("IfcFeatureElement") and not e.is_a("IfcVirtualElement")
    ]
    config = ifcopenshell.geom.settings()
    config.set("use-world-coords", True)
    config.set("disable-opening-subtractions", True)
    por_id = {}
    sem_geometria = []
    if alvos:
        iterador = ifcopenshell.geom.iterator(config, modelo, max(1, processos), include=alvos)
        if iterador.initialize():
            while True:
                forma = iterador.get()
                v = forma.geometry.verts
                f = forma.geometry.faces
                if v and f:
                    por_id[forma.id] = (
                        [(v[i], v[i + 1], v[i + 2]) for i in range(0, len(v), 3)],
                        [(f[i], f[i + 1], f[i + 2]) for i in range(0, len(f), 3)],
                    )
                if not iterador.next():
                    break
    elementos = []
    for e in alvos:
        pav, elev = _pavimento_de(e)
        base = {
            "guid": e.GlobalId,
            "nome": e.Name or f"{e.is_a()}_{e.id()}",
            "object_type": getattr(e, "ObjectType", None),
            "tag": getattr(e, "Tag", None),
            "classe_origem": e.is_a(),
            "classe_motor": classe_motor(e.is_a),
            "pavimento": pav,
            "elevacao": elev,
            "arquivo": caminho.name,
        }
        if e.id() in por_id:
            base["vertices"], base["triangulos"] = por_id[e.id()]
            elementos.append(base)
        else:
            sem_geometria.append({k: base[k] for k in ("guid", "nome", "classe_origem", "arquivo")})
    return elementos, sem_geometria


# --------------------------------------------------------------------------- #
# Orquestração
# --------------------------------------------------------------------------- #
def converter(
    elementos_por_arquivo: Sequence[Tuple[str, List[dict]]],
    regras: Sequence[dict],
    disciplinas_arquivo: Dict[str, str],
    nome_projeto: str,
) -> Tuple[str, dict]:
    """Classifica, deduplica e grava. Função pura: recebe as malhas já extraídas."""
    todos: List[dict] = []
    for arquivo, elementos in elementos_por_arquivo:
        for e in elementos:
            e = dict(e, arquivo=arquivo)
            e["disciplina"], e["motivo"] = classificar(e, regras, disciplinas_arquivo.get(arquivo))
            todos.append(e)
    mantidos, removidos = deduplicar(todos)
    origem = hashlib.sha256("|".join(a for a, _ in elementos_por_arquivo).encode("utf-8")).hexdigest()[:16]
    escritor = EscritorIfcMotor(nome_projeto, origem)
    contagem: Dict[str, Dict[str, int]] = {}
    motivos: Dict[str, int] = {}
    descartados = []
    for e in mantidos:
        try:
            escritor.elemento(e)
        except ErroConversao as exc:
            descartados.append({"nome": e["nome"], "arquivo": e["arquivo"], "motivo": str(exc)})
            continue
        contagem.setdefault(e["disciplina"], {}).setdefault(e["classe_motor"], 0)
        contagem[e["disciplina"]][e["classe_motor"]] += 1
        motivos[e["motivo"]] = motivos.get(e["motivo"], 0) + 1
    convertidos = sum(sum(c.values()) for c in contagem.values())
    texto = escritor.texto(f"Convertido para o motor de clash a partir de {len(elementos_por_arquivo)} arquivo(s)")
    relatorio = {
        "versao_conversor": VERSAO,
        "entradas": [a for a, _ in elementos_por_arquivo],
        "elementos_lidos": len(todos),
        "elementos_convertidos": convertidos,
        "duplicatas_removidas": removidos,
        "descartados": descartados,
        "por_disciplina": contagem,
        "motivo_classificacao": motivos,
        "pavimentos": sorted(escritor.pavimentos),
    }
    return texto, relatorio


def _ler_disciplinas_arquivo(valores: Sequence[str]) -> Dict[str, str]:
    saida = {}
    for v in valores:
        caminho, sep, disc = v.rpartition("=")
        disc = disc.strip().upper()
        if not sep or not caminho or disc not in DISCIPLINAS_MOTOR + DISCIPLINAS_EXTRAS:
            raise ErroConversao(f"--disciplina-arquivo inválido: {v!r} (use ARQUIVO.ifc=EST)")
        saida[Path(caminho).name] = disc
    return saida


def _mesmo_arquivo(a: Path, b: Path) -> bool:
    try:
        return a.exists() and b.exists() and a.samefile(b)
    except OSError:
        return False


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Converte IFC para o formato do motor de clash (IfcFacetedBrep + ObjectType de disciplina).")
    ap.add_argument("entradas", nargs="+", type=Path, help="IFC(s) de origem; o primeiro vence nas duplicatas")
    ap.add_argument("--saida", required=True, type=Path, help="IFC2X3 convertido")
    ap.add_argument("--regras", type=Path, help="JSON com as regras de disciplina por nome/classe")
    ap.add_argument("--disciplina-arquivo", action="append", default=[], metavar="ARQUIVO=COD",
                    help="disciplina padrão dos elementos de um arquivo (antes do padrão por classe)")
    ap.add_argument("--nome-projeto", default="MODELO_FEDERADO_MOTOR")
    ap.add_argument("--relatorio", type=Path, help="JSON com o resumo da conversão")
    ap.add_argument("--processos", type=int, default=1, help="processos da triangulação (padrão 1)")
    args = ap.parse_args(argv)

    try:
        nomes = [p.name for p in args.entradas]
        if len(set(nomes)) != len(nomes):
            raise ErroConversao("duas entradas com o mesmo nome de arquivo; renomeie uma delas")
        for p in args.entradas:
            if not p.is_file():
                raise ErroConversao(f"entrada não encontrada: {p}")
            for destino in filter(None, (args.saida, args.relatorio)):
                if destino.resolve() == p.resolve() or _mesmo_arquivo(destino, p):
                    raise ErroConversao(f"a saída {destino} é a própria entrada {p}")
        regras = carregar_regras(args.regras)
        disciplinas = _ler_disciplinas_arquivo(args.disciplina_arquivo)
        lidos = []
        sem_geometria: List[dict] = []
        for p in args.entradas:
            elementos, sem = extrair_elementos(p, args.processos)
            lidos.append((p.name, elementos))
            sem_geometria.extend(sem)
        texto, relatorio = converter(lidos, regras, disciplinas, args.nome_projeto)
        relatorio["sem_geometria"] = sem_geometria
        relatorio["saida"] = str(args.saida)
        args.saida.write_text(texto, encoding="ascii")
        relatorio["sha256_saida"] = hashlib.sha256(texto.encode("ascii")).hexdigest()
        if args.relatorio:
            args.relatorio.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    except ErroConversao as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"ERRO de leitura/gravação: {exc}", file=sys.stderr)
        return 2

    print(f"Convertidos {relatorio['elementos_convertidos']} de {relatorio['elementos_lidos']} elementos "
          f"→ {args.saida}")
    for disc, classes in sorted(relatorio["por_disciplina"].items()):
        print(f"  {disc}: " + ", ".join(f"{c} {n}" for c, n in sorted(classes.items())))
    if relatorio["duplicatas_removidas"]:
        print(f"  duplicatas removidas: {len(relatorio['duplicatas_removidas'])}")
    if sem_geometria:
        print(f"  sem geometria (não convertidos): {len(sem_geometria)}")
    return 0 if relatorio["elementos_convertidos"] else 1


if __name__ == "__main__":
    sys.exit(main())
