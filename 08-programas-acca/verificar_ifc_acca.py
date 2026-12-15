#!/usr/bin/env python3
"""
Pré-verificação de arquivos IFC exportados pelos programas ACCA (Edificius, EdiLus-BRASIL)
antes do clash 3D (Gate 4) e do envio ao usBIM.

Lê o arquivo STEP (ISO 10303-21) em fluxo contínuo e o divide em registros completos,
terminados em ';' fora de textos ('...') e comentários (/* ... */), de modo que entidades
quebradas em várias linhas são tratadas corretamente. O hash SHA-256 é calculado sobre os
bytes originais.

Complexidade: tempo O(n) no tamanho do arquivo; memória O(r + u), onde r é o maior registro
e u o número de entidades de unidade (normalmente dezenas). Só biblioteca padrão (3.9+).

Uso:
    python3 verificar_ifc_acca.py ARQ.ifc EST.ifc [--json relatorio.json]

Códigos de saída: 0 = aprovado, 1 = reprovação bloqueante, 2 = erro de uso, leitura ou escrita.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

ESQUEMAS_ACEITOS = {"IFC2X3", "IFC4", "IFC4X3", "IFC4X3_ADD2"}
PREFIXOS_ACEITOS = {"": "metro", "MILLI": "milímetro", "CENTI": "centímetro"}

CLASSES_CONSTRUTIVAS = (
    "IFCWALL", "IFCWALLSTANDARDCASE", "IFCSLAB", "IFCCOLUMN", "IFCBEAM", "IFCFOOTING",
    "IFCPILE", "IFCDOOR", "IFCWINDOW", "IFCSTAIR", "IFCROOF", "IFCRAILING",
    "IFCPIPESEGMENT", "IFCFLOWSEGMENT", "IFCOPENINGELEMENT", "IFCSPACE",
)
# Contrato do motor 03-scripts-bim-clash/clash_detection_3d.py (manter igual a HARD_CLASH_PAIRS e
# CONTACT_INTERFACE_PAIRS de lá; um teste confere): ele só lê geometria IfcFacetedBrep e usa o
# ObjectType do elemento como código de disciplina.
DISCIPLINAS_MOTOR_CLASH = {"ARQ", "EST", "FUN", "ILU", "CER", "HID", "PAV"}
GEOMETRIA_MOTOR_CLASH = "IFCFACETEDBREP"
GEOMETRIAS_NAO_LIDAS = (
    "IFCEXTRUDEDAREASOLID", "IFCTRIANGULATEDFACESET", "IFCPOLYGONALFACESET", "IFCMAPPEDITEM",
    "IFCBOOLEANCLIPPINGRESULT", "IFCBOOLEANRESULT", "IFCADVANCEDBREP", "IFCSWEPTDISKSOLID",
    "IFCREVOLVEDAREASOLID", "IFCFACEBASEDSURFACEMODEL", "IFCSHELLBASEDSURFACEMODEL",
)
# Classes que o motor lê (lista de ent_pat em clash_detection_3d.py; um teste confere).
CLASSES_MOTOR_CLASH = (
    "IFCWALL", "IFCBEAM", "IFCCOLUMN", "IFCSLAB", "IFCFOOTING", "IFCPILE", "IFCRAILING",
    "IFCDOOR", "IFCMEMBER", "IFCFLOWSEGMENT", "IFCBUILDINGELEMENTPROXY",
)
# Classes construtivas com geometria que o motor descarta em silêncio (subclasses ou irmãs
# das que ele lê). Presentes no modelo, o resultado do clash fica incompleto.
CLASSES_FORA_DO_MOTOR = (
    "IFCWALLSTANDARDCASE", "IFCWALLELEMENTEDCASE", "IFCSLABSTANDARDCASE", "IFCSLABELEMENTEDCASE",
    "IFCBEAMSTANDARDCASE", "IFCCOLUMNSTANDARDCASE", "IFCMEMBERSTANDARDCASE", "IFCDOORSTANDARDCASE",
    "IFCWINDOW", "IFCWINDOWSTANDARDCASE", "IFCSTAIR", "IFCSTAIRFLIGHT", "IFCRAMP", "IFCRAMPFLIGHT",
    "IFCROOF", "IFCCOVERING", "IFCPLATE", "IFCCURTAINWALL", "IFCBUILTELEMENT",
    "IFCPIPESEGMENT", "IFCPIPEFITTING", "IFCDUCTSEGMENT", "IFCDUCTFITTING", "IFCCABLESEGMENT",
    "IFCCABLECARRIERSEGMENT", "IFCFLOWFITTING", "IFCFLOWTERMINAL", "IFCSANITARYTERMINAL",
    "IFCVALVE", "IFCFLOWCONTROLLER", "IFCDISTRIBUTIONCHAMBERELEMENT", "IFCLIGHTFIXTURE",
)
ESCALA_PREFIXO = {"": 1.0, "MILLI": 0.001, "CENTI": 0.01}

# Expressões do motor (clash_detection_3d.py), aplicadas registro a registro. Elas exigem a
# sintaxe exata que o motor aceita: sem espaços, uma entidade por registro. Assim a
# compatibilidade é decidida pelo que o motor de fato extrai, não por contagens.
_M = {
    "ponto": re.compile(r"#(\d+)=IFCCARTESIANPOINT\(\(([^)]+)\)\);"),
    "laco": re.compile(r"#(\d+)=IFCPOLYLOOP\(\(([^)]+)\)\);"),
    "limite": re.compile(r"#(\d+)=IFCFACEOUTERBOUND\(#(\d+),"),
    "face": re.compile(r"#(\d+)=IFCFACE\(\(([^)]+)\)\);"),
    "casca": re.compile(r"#(\d+)=IFCCLOSEDSHELL\(\(([^)]+)\)\);"),
    "brep": re.compile(r"#(\d+)=IFCFACETEDBREP\(#(\d+)\);"),
    "rep": re.compile(r"#(\d+)=IFCSHAPEREPRESENTATION\([^,]*,[^,]*,[^,]*,\((#\d+)\)\);"),
    "forma": re.compile(r"#(\d+)=IFCPRODUCTDEFINITIONSHAPE\([^,]*,[^,]*,\((#\d+)\)\);"),
    "elemento": re.compile(r"#(\d+)=(" + "|".join(CLASSES_MOTOR_CLASH) + r")\(([^;]+)\);"),
}
# O motor NÃO aplica ObjectPlacement: ele lê as coordenadas do BREP como se fossem
# globais. Estas expressões são do verificador (não do motor) e servem para conferir
# se a cadeia de locação de cada elemento é a identidade.
_P = {
    "direcao": re.compile(r"#(\d+)=IFCDIRECTION\(\(([^)]+)\)\);"),
    "eixos": re.compile(r"#(\d+)=IFCAXIS2PLACEMENT3D\(([^;]+)\);"),
    "local": re.compile(r"#(\d+)=IFCLOCALPLACEMENT\(([^;]+)\);"),
}
PROFUNDIDADE_LOCACAO = 64   # corta cadeias cíclicas ou absurdas


def _numeros(texto: str) -> List[float]:
    try:
        return [float(x) for x in texto.split(",")]
    except ValueError:
        return []


_M_MILLI = re.compile(r"IFCSIUNIT\s*\(\s*\*\s*,\s*\.LENGTHUNIT\.\s*,\s*\.MILLI\.\s*,\s*\.METRE\.\s*\)")
_M_CENTI = re.compile(r"IFCSIUNIT\s*\(\s*\*\s*,\s*\.LENGTHUNIT\.\s*,\s*\.CENTI\.\s*,\s*\.METRE\.\s*\)")


def _refs(texto: str) -> List[int]:
    return [int(x.strip()[1:]) for x in texto.split(",") if x.strip().startswith("#")]


def _argumentos_motor(args: str) -> List[str]:
    """Divide os argumentos como o motor faz (vírgulas fora de apóstrofos)."""
    partes, atual, aspas = [], [], False
    for ch in args:
        if ch == "'":
            aspas = not aspas
            atual.append(ch)
        elif ch == "," and not aspas:
            partes.append("".join(atual))
            atual = []
        else:
            atual.append(ch)
    partes.append("".join(atual))
    return partes


class EmuladorMotor:
    """Reproduz a extração do motor de clash para dizer o que ele realmente lê."""

    def __init__(self) -> None:
        self.pontos: set = set()
        self.lacos: Dict[int, List[int]] = {}
        self.limites: Dict[int, int] = {}
        self.faces: Dict[int, List[int]] = {}
        self.cascas: Dict[int, List[int]] = {}
        self.breps: Dict[int, int] = {}
        self.reps: Dict[int, int] = {}
        self.formas: Dict[int, int] = {}
        self.elementos: List[Tuple[str, str, Optional[int], Optional[int]]] = []
        self.milli = self.centi = False
        # Locação: guardam-se só os ids canônicos (origem e eixos Z/X), que são poucos;
        # qualquer id fora deles já é deslocamento ou rotação.
        self.pontos_origem: set = set()
        self.direcoes: Dict[int, str] = {}
        self.eixos: Dict[int, Tuple[Optional[int], Optional[int], Optional[int]]] = {}
        self.locais: Dict[int, Tuple[Optional[int], Optional[int]]] = {}

    def registro(self, reg: str) -> None:
        txt = reg.strip() + ";"
        if not txt.startswith("#"):
            return
        if not self.milli and _M_MILLI.search(txt):
            self.milli = True
        if not self.centi and _M_CENTI.search(txt):
            self.centi = True
        m = _M["ponto"].match(txt)
        if m:
            coords = m.group(2).split(",")
            if len(coords) >= 3:
                self.pontos.add(int(m.group(1)))
                valores = _numeros(m.group(2))
                if len(valores) >= 3 and not any(abs(v) > 1e-9 for v in valores[:3]):
                    self.pontos_origem.add(int(m.group(1)))
            return
        m = _P["direcao"].match(txt)
        if m:
            v = _numeros(m.group(2))
            if len(v) >= 3:
                if abs(v[0]) < 1e-9 and abs(v[1]) < 1e-9 and v[2] > 0:
                    self.direcoes[int(m.group(1))] = "z"
                elif v[0] > 0 and abs(v[1]) < 1e-9 and abs(v[2]) < 1e-9:
                    self.direcoes[int(m.group(1))] = "x"
            return
        m = _P["eixos"].match(txt)
        if m:
            a = _argumentos_motor(m.group(2))
            def _ref(i):
                return int(a[i][1:]) if len(a) > i and a[i].startswith("#") else None
            self.eixos[int(m.group(1))] = (_ref(0), _ref(1), _ref(2))
            return
        m = _P["local"].match(txt)
        if m:
            a = _argumentos_motor(m.group(2))
            def _ref2(i):
                return int(a[i][1:]) if len(a) > i and a[i].startswith("#") else None
            self.locais[int(m.group(1))] = (_ref2(0), _ref2(1))
            return
        for chave, destino in (("laco", self.lacos), ("face", self.faces), ("casca", self.cascas)):
            m = _M[chave].match(txt)
            if m:
                destino[int(m.group(1))] = _refs(m.group(2))
                return
        for chave, destino in (("limite", self.limites), ("brep", self.breps)):
            m = _M[chave].match(txt)
            if m:
                destino[int(m.group(1))] = int(m.group(2))
                return
        for chave, destino in (("rep", self.reps), ("forma", self.formas)):
            m = _M[chave].match(txt)
            if m:
                destino[int(m.group(1))] = int(m.group(2)[1:])
                return
        m = _M["elemento"].match(txt)
        if m:
            partes = _argumentos_motor(m.group(3))
            disc = partes[4].strip("'") if len(partes) > 4 and partes[4] != "$" else "GEN"
            forma = int(partes[6][1:]) if len(partes) > 6 and partes[6].startswith("#") else None
            loc = int(partes[5][1:]) if len(partes) > 5 and partes[5].startswith("#") else None
            self.elementos.append((m.group(2), disc, forma, loc))

    def _tem_pontos(self, forma: Optional[int]) -> bool:
        if not forma or forma not in self.formas:
            return False
        casca = self.breps.get(self.reps.get(self.formas[forma]))
        if not casca or casca not in self.cascas:
            return False
        for f in self.cascas[casca]:
            for b in self.faces.get(f, []):
                if any(p in self.pontos for p in self.lacos.get(self.limites.get(b), [])):
                    return True
        return False

    def _eixos_identidade(self, eid: Optional[int]) -> bool:
        if eid is None:
            return True                      # sem eixos declarados: identidade implícita
        if eid not in self.eixos:
            return False                     # referência que não é um IfcAxis2Placement3D
        ponto, z, x = self.eixos[eid]
        return (
            (ponto is None or ponto in self.pontos_origem)
            and (z is None or self.direcoes.get(z) == "z")
            and (x is None or self.direcoes.get(x) == "x")
        )

    def locacao_identidade(self, loc: Optional[int]) -> bool:
        """A cadeia de ObjectPlacement é a identidade (geometria já em coordenadas globais)?"""
        visitados = set()
        atual = loc
        for _ in range(PROFUNDIDADE_LOCACAO):
            if atual is None:
                return True
            if atual in visitados or atual not in self.locais:
                return False
            visitados.add(atual)
            pai, eixos = self.locais[atual]
            if not self._eixos_identidade(eixos):
                return False
            atual = pai
        return False

    def resultado(self) -> Dict[str, Any]:
        lidos: Counter = Counter()
        nao_lidos: Counter = Counter()
        disciplinas: Counter = Counter()
        locados: Counter = Counter()
        for classe, disc, forma, loc in self.elementos:
            if self._tem_pontos(forma):
                lidos[classe] += 1
                disciplinas[disc] += 1
                if not self.locacao_identidade(loc):
                    locados[classe] += 1
            else:
                nao_lidos[classe] += 1
        escala = 0.001 if self.milli else 0.01 if self.centi else 1.0
        return {"lidos": lidos, "nao_lidos": nao_lidos, "disciplinas": disciplinas,
                "escala": escala, "locacao_nao_identidade": locados}

# Entidades guardadas por id para resolver a unidade de comprimento do projeto.
ENTIDADES_UNIDADE = {"IFCUNITASSIGNMENT", "IFCSIUNIT", "IFCCONVERSIONBASEDUNIT",
                     "IFCCONVERSIONBASEDUNITWITHOFFSET"}

TAMANHO_BLOCO = 1 << 20
RE_DELIMITADOR = re.compile(r"[;'/*]")
RE_ENTIDADE = re.compile(r"^\s*#(\d+)\s*=\s*([A-Za-z0-9_]+)\s*\((.*)\)\s*$", re.DOTALL)
RE_CABECALHO = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)\s*$", re.DOTALL)
RE_TOKEN = re.compile(
    r"\s*(?:(?P<str>'(?:[^']|'')*')|(?P<ref>#\d+)|(?P<enum>\.[A-Za-z0-9_]+\.)"
    r"|(?P<num>[+-]?(?:\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?))"
    r"|(?P<kw>[A-Za-z_][A-Za-z0-9_]*)|(?P<sym>[(),$*]))"
)


# ---------------------------------------------------------------------------
# Leitura de registros
# ---------------------------------------------------------------------------
def registros_step(fh, sha, estado: Optional[Dict[str, bool]] = None) -> Iterator[str]:
    """Divide o fluxo em registros STEP, ignorando ';' dentro de textos e comentários.

    O escape '' dentro de texto funciona por alternância: fechar e reabrir o texto
    resulta no mesmo estado, então não é preciso olhar o caractere seguinte.
    """
    em_texto = False
    em_comentario = False
    anterior = ""          # último caractere do bloco anterior (para '/*' e '*/' na fronteira)
    partes: List[str] = []
    while True:
        bloco_b = fh.read(TAMANHO_BLOCO)
        if not bloco_b:
            break
        sha.update(bloco_b)
        bloco = bloco_b.decode("latin-1")
        inicio = 0
        for m in RE_DELIMITADOR.finditer(bloco):
            c, pos = m.group(), m.start()
            antes = bloco[pos - 1] if pos > 0 else anterior
            if em_comentario:
                if c == "/" and antes == "*":
                    em_comentario = False
                    inicio = pos + 1
                continue
            if c == "'":
                em_texto = not em_texto
            elif em_texto:
                continue
            elif c == "*" and antes == "/":
                trecho = bloco[inicio:pos - 1] if pos > 0 else ""
                if pos == 0 and partes:          # a '/' ficou no bloco anterior
                    partes[-1] = partes[-1][:-1]
                partes.append(trecho)
                em_comentario = True
            elif c == ";":
                partes.append(bloco[inicio:pos])
                yield "".join(partes)
                partes = []
                inicio = pos + 1
        if not em_comentario:
            partes.append(bloco[inicio:])
        anterior = bloco[-1]
    resto = "".join(partes).strip()
    if estado is not None:
        # Texto, comentário ou registro sem ';' no fim indicam arquivo truncado.
        estado["fim_incompleto"] = em_texto or em_comentario or bool(resto)
    if resto:
        yield resto


# ---------------------------------------------------------------------------
# Interpretação de parâmetros STEP
# ---------------------------------------------------------------------------
def analisar_parametros(texto: str) -> List[Any]:
    """Converte a lista de parâmetros STEP em listas Python aninhadas.

    Textos viram str (com '' desfeito), referências '#n', enumerações '.X.',
    números float, '$' None, '*' '*', e valores tipados ('IFCLABEL', [args]).
    """
    tokens = [(m.lastgroup, m.group(m.lastgroup)) for m in RE_TOKEN.finditer(texto) if m.lastgroup]
    pos = 0

    def valor() -> Any:
        nonlocal pos
        tipo, t = tokens[pos]
        pos += 1
        if tipo == "str":
            return t[1:-1].replace("''", "'")
        if tipo == "num":
            return float(t)
        if tipo in ("ref", "enum"):
            return t.upper() if tipo == "enum" else t
        if tipo == "kw":
            if pos < len(tokens) and tokens[pos] == ("sym", "("):
                pos += 1
                return (t.upper(), lista())
            return t
        if t == "(":
            return lista()
        if t == "$":
            return None
        if t == "*":
            return "*"
        raise ValueError(f"Símbolo inesperado {t!r}")

    def lista() -> List[Any]:
        nonlocal pos
        itens: List[Any] = []
        while pos < len(tokens):
            if tokens[pos] == ("sym", ")"):
                pos += 1
                return itens
            if tokens[pos] == ("sym", ","):
                pos += 1
                continue
            itens.append(valor())
        return itens

    resultado = []
    while pos < len(tokens):
        if tokens[pos] == ("sym", ","):
            pos += 1
            continue
        resultado.append(valor())
    return resultado


# ---------------------------------------------------------------------------
# Análise do arquivo
# ---------------------------------------------------------------------------
def _resolver_unidade(projetos: List[List[Any]], unidades: Dict[str, Tuple[str, str]]) -> Tuple[Optional[Dict[str, str]], Optional[str]]:
    """Segue IfcProject.UnitsInContext → IfcUnitAssignment → unidade de comprimento.

    Devolve (unidade, problema). unidade = {'tipo','prefixo','nome'}.
    """
    if len(projetos) != 1:
        return None, None  # o problema de quantidade de IfcProject é relatado à parte
    args = projetos[0]
    ref = args[8] if len(args) > 8 else None
    if not isinstance(ref, str) or not ref.startswith("#"):
        return None, "IfcProject sem UnitsInContext (unidades do projeto não declaradas)."
    alvo = unidades.get(ref)
    if alvo is None or alvo[0] != "IFCUNITASSIGNMENT":
        return None, f"UnitsInContext {ref} não aponta para um IfcUnitAssignment."
    lista = analisar_parametros(alvo[1])
    refs = lista[0] if lista and isinstance(lista[0], list) else []
    for r in refs:
        ent = unidades.get(r) if isinstance(r, str) else None
        if ent is None:
            continue
        tipo, bruto = ent
        a = analisar_parametros(bruto)
        if tipo == "IFCSIUNIT" and len(a) >= 4 and a[1] == ".LENGTHUNIT.":
            prefixo = a[2].strip(".") if isinstance(a[2], str) else ""
            return {"tipo": "IFCSIUNIT", "prefixo": prefixo, "nome": str(a[3]).strip(".")}, None
        if tipo.startswith("IFCCONVERSIONBASEDUNIT") and len(a) >= 3 and a[1] == ".LENGTHUNIT.":
            return {"tipo": tipo, "prefixo": "", "nome": str(a[2]).upper()}, None
    return None, "IfcUnitAssignment do projeto não contém unidade de comprimento."


def analisar_ifc(caminho: Path) -> Dict[str, Any]:
    """Lê o IFC uma vez e devolve fatos brutos (sem julgamento de aprovação)."""
    contagem: Counter = Counter()
    sha = hashlib.sha256()
    cabecalho: Dict[str, List[Any]] = {}
    projetos: List[List[Any]] = []
    aplicacoes: List[List[Any]] = []
    organizacoes: Dict[str, str] = {}   # id → nome, para achar o fabricante declarado da aplicação
    unidades: Dict[str, Tuple[str, str]] = {}
    primeiro_registro: Optional[str] = None
    ultimo_registro = ""
    secoes: List[str] = []           # sequência de HEADER/DATA/ENDSEC, para conferir a estrutura
    emulador = EmuladorMotor()
    estado: Dict[str, bool] = {}

    with caminho.open("rb") as fh:
        for reg in registros_step(fh, sha, estado):
            limpo = reg.strip().upper()
            if primeiro_registro is None:
                primeiro_registro = limpo
            ultimo_registro = limpo
            if limpo in ("HEADER", "DATA", "ENDSEC"):
                secoes.append(limpo)
                continue
            emulador.registro(reg)
            m = RE_ENTIDADE.match(reg)
            if m:
                ident, tipo, args = "#" + m.group(1), m.group(2).upper(), m.group(3)
                contagem[tipo] += 1
                if tipo == "IFCPROJECT":
                    projetos.append(analisar_parametros(args))
                elif tipo == "IFCAPPLICATION":
                    aplicacoes.append(analisar_parametros(args))
                elif tipo == "IFCORGANIZATION":
                    a = analisar_parametros(args)
                    organizacoes[ident] = a[1] if len(a) > 1 and isinstance(a[1], str) else ""
                elif tipo in ENTIDADES_UNIDADE:
                    unidades[ident] = (tipo, args)
                continue
            m = RE_CABECALHO.match(reg)
            if m and m.group(1).upper() in ("FILE_NAME", "FILE_SCHEMA", "FILE_DESCRIPTION"):
                cabecalho.setdefault(m.group(1).upper(), analisar_parametros(m.group(2)))

    esquema = None
    fs = cabecalho.get("FILE_SCHEMA")
    if fs and isinstance(fs[0], list) and fs[0] and isinstance(fs[0][0], str):
        esquema = fs[0][0].strip().upper()

    fn = cabecalho.get("FILE_NAME", [])
    # FILE_NAME(name, time_stamp, (author), (organization), preprocessor, originating_system, authorization)
    sistema_origem = fn[5] if len(fn) > 5 and isinstance(fn[5], str) else ""

    unidade, problema_unidade = _resolver_unidade(projetos, unidades)
    # HEADER; ... ENDSEC; seguido de uma ou mais seções DATA; ... ENDSEC; (ISO 10303-21).
    corpo = secoes[2:]
    estrutura_ok = (
        secoes[:2] == ["HEADER", "ENDSEC"]
        and len(corpo) >= 2
        and corpo == ["DATA", "ENDSEC"] * (len(corpo) // 2)
    )
    return {
        "cabecalho_iso": primeiro_registro == "ISO-10303-21",
        "encerramento_ok": ultimo_registro == "END-ISO-10303-21" and estrutura_ok,
        "fim_incompleto": bool(estado.get("fim_incompleto")),
        "motor": emulador.resultado(),
        "esquema": esquema,
        "sistema_origem": sistema_origem,
        # IfcApplication(ApplicationDeveloper, Version, ApplicationFullName, ApplicationIdentifier)
        "aplicacoes": [
            {
                "fabricante": organizacoes.get(ap[0], "") if ap and isinstance(ap[0], str) else "",
                "versao": ap[1] if len(ap) > 1 and isinstance(ap[1], str) else "",
                "nome": ap[2] if len(ap) > 2 and isinstance(ap[2], str) else "",
            }
            for ap in aplicacoes
        ],
        "unidade_comprimento": unidade,
        "problema_unidade": problema_unidade,
        "contagem": contagem,
        "sha256": sha.hexdigest(),
    }


# ---------------------------------------------------------------------------
# Regras MaestrIA
# ---------------------------------------------------------------------------
def avaliar(caminho: Path) -> Dict[str, Any]:
    """Aplica as regras MaestrIA e devolve o relatório de um arquivo."""
    bloqueantes: List[str] = []
    alertas: List[str] = []
    relatorio: Dict[str, Any] = {"arquivo": str(caminho)}

    if caminho.suffix.lower() != ".ifc":
        bloqueantes.append(
            f"Extensão '{caminho.suffix}' não suportada: exporte em .ifc (STEP). "
            "Arquivos .ifczip ou .ifcxml devem ser convertidos antes."
        )
        relatorio.update(situacao="REPROVADO", bloqueantes=bloqueantes, alertas=alertas)
        return relatorio

    try:
        fatos = analisar_ifc(caminho)
    except ValueError as exc:
        # Registro STEP malformado: reprova este arquivo e segue para os próximos,
        # em vez de interromper o lote com traceback.
        bloqueantes.append(f"Registro STEP malformado, o arquivo não pôde ser lido: {exc}")
        relatorio.update(situacao="REPROVADO", bloqueantes=bloqueantes, alertas=alertas)
        return relatorio
    contagem: Counter = fatos["contagem"]

    if not fatos["cabecalho_iso"]:
        bloqueantes.append("Cabeçalho 'ISO-10303-21' ausente: o arquivo não é um IFC STEP válido.")
    if fatos["fim_incompleto"]:
        bloqueantes.append("Arquivo termina no meio de um registro, texto ou comentário: exportação interrompida.")
    if not fatos["encerramento_ok"]:
        bloqueantes.append(
            "Encerramento STEP ausente ou fora de ordem (HEADER/ENDSEC/DATA/ENDSEC/END-ISO-10303-21): "
            "o arquivo pode estar truncado."
        )

    esquema = fatos["esquema"]
    if not esquema:
        bloqueantes.append("FILE_SCHEMA ausente no cabeçalho.")
    elif esquema not in ESQUEMAS_ACEITOS:
        bloqueantes.append(f"Esquema '{esquema}' fora dos aceitos: {sorted(ESQUEMAS_ACEITOS)}.")

    n_proj = contagem.get("IFCPROJECT", 0)
    if n_proj != 1:
        bloqueantes.append(f"Esperado exatamente 1 IfcProject; encontrado {n_proj}.")
    if contagem.get("IFCBUILDINGSTOREY", 0) == 0:
        bloqueantes.append("Nenhum IfcBuildingStorey: os pavimentos não foram exportados.")
    for classe in ("IFCSITE", "IFCBUILDING"):
        if contagem.get(classe, 0) == 0:
            alertas.append(f"{classe} ausente: a estrutura espacial está incompleta.")

    unidade = fatos["unidade_comprimento"]
    if fatos["problema_unidade"]:
        bloqueantes.append(fatos["problema_unidade"])
    elif unidade is None and n_proj == 1:
        bloqueantes.append("Unidade de comprimento do projeto não encontrada.")
    elif unidade is not None:
        if unidade["tipo"] != "IFCSIUNIT" or unidade["nome"] != "METRE" or unidade["prefixo"] not in PREFIXOS_ACEITOS:
            bloqueantes.append(
                f"Unidade de comprimento do projeto não suportada pelo motor de clash: {unidade}. "
                "Exporte em metro ou milímetro."
            )
        elif unidade["prefixo"]:
            alertas.append(
                f"Unidade em {PREFIXOS_ACEITOS[unidade['prefixo']]}: o motor de clash converte para SI (m); "
                "confirme a conversão no relatório de clash."
            )

    if contagem.get("IFCOPENINGELEMENT", 0) == 0:
        alertas.append("Nenhum IfcOpeningElement: luvas e aberturas não serão conferidas no Gate 4.")

    # Compatibilidade com o motor de clash do repositório (não reprova o IFC, mas invalida o clash).
    # Decidida pelo que o motor de fato extrai (emulação das expressões dele), não por contagens.
    motor = fatos["motor"]
    problemas_motor: List[str] = []
    n_lidos = sum(motor["lidos"].values())
    if n_lidos == 0:
        problemas_motor.append(
            "O motor de clash não extrai nenhum elemento deste arquivo: um resultado de 0 conflitos não teria valor."
        )
    if motor["nao_lidos"]:
        problemas_motor.append(
            f"Elementos que o motor descarta por não achar geometria IfcFacetedBrep na sintaxe que ele lê "
            f"(uma representação por forma, sem espaços): {dict(motor['nao_lidos'])}."
        )
    ignoradas = {c: contagem[c] for c in CLASSES_FORA_DO_MOTOR if contagem.get(c)}
    if ignoradas:
        problemas_motor.append(f"Classes construtivas que o motor não lê e ignora em silêncio: {ignoradas}.")
    locados = motor["locacao_nao_identidade"]
    if locados:
        problemas_motor.append(
            f"Elementos cuja cadeia de ObjectPlacement não é a identidade: {dict(locados)}. "
            "O motor não aplica a locação: ele leria as coordenadas locais do BREP como se "
            "fossem globais, comparando posições erradas. Converta para coordenadas globais "
            "(converter_ifc_motor_clash.py grava assim)."
        )
    fora = {k: v for k, v in motor["disciplinas"].items() if k not in DISCIPLINAS_MOTOR_CLASH}
    if fora:
        problemas_motor.append(
            f"ObjectType fora dos códigos exatos do motor {sorted(DISCIPLINAS_MOTOR_CLASH)} "
            f"(maiúsculas, sem espaços): {fora}. Esses elementos não são comparados."
        )
    if unidade is not None and unidade.get("tipo") == "IFCSIUNIT" and unidade.get("prefixo") in ESCALA_PREFIXO:
        escala_projeto = ESCALA_PREFIXO[unidade["prefixo"]]
        if abs(escala_projeto - motor["escala"]) > 1e-12:
            problemas_motor.append(
                f"O motor aplicaria a escala {motor['escala']} (achou uma IfcSIUnit de comprimento com prefixo "
                f"em qualquer ponto do arquivo), mas a unidade do projeto dá {escala_projeto}: as medidas sairiam erradas."
            )
    outras = {g: contagem[g] for g in GEOMETRIAS_NAO_LIDAS if contagem.get(g)}
    if outras:
        alertas.append(f"[Motor de clash] Geometrias que o motor não lê, presentes no arquivo: {outras}.")
    for prob in problemas_motor:
        alertas.append(f"[Motor de clash] {prob}")

    # Rastreabilidade: só conta como ACCA quem DECLARA a ACCA como sistema de origem ou fabricante.
    # Citar "Edificius" ou "EdiLus" só no nome da aplicação não basta (um script pode usar o nome).
    declarado = " ".join([fatos["sistema_origem"]] + [a["fabricante"] for a in fatos["aplicacoes"]])
    eh_acca = bool(re.search(r"\bACCA\b", declarado, re.IGNORECASE))
    nomes = " ".join(a["nome"] for a in fatos["aplicacoes"])
    if not eh_acca:
        if re.search(r"EDIFICIUS|EDILUS|USBIM", nomes, re.IGNORECASE):
            alertas.append(
                f"A aplicação se chama '{nomes.strip()}', mas o sistema de origem é "
                f"'{fatos['sistema_origem']}' e o fabricante não é a ACCA: o arquivo não foi exportado "
                "por um programa ACCA."
            )
        else:
            alertas.append("Programa de origem não identificado como ACCA: confira a rastreabilidade.")

    relatorio.update(
        situacao="REPROVADO" if bloqueantes else "APROVADO",
        esquema=esquema,
        sistema_origem=fatos["sistema_origem"],
        aplicacoes=fatos["aplicacoes"],
        origem_acca=eh_acca,
        unidade_comprimento=unidade,
        total_entidades=sum(contagem.values()),
        estrutura_espacial={
            c: contagem.get(c, 0) for c in ("IFCPROJECT", "IFCSITE", "IFCBUILDING", "IFCBUILDINGSTOREY")
        },
        classes_construtivas={c: contagem[c] for c in CLASSES_CONSTRUTIVAS if contagem.get(c)},
        disciplinas_object_type=dict(motor["disciplinas"]),
        elementos_lidos_motor=dict(motor["lidos"]),
        locacao_nao_identidade=dict(motor["locacao_nao_identidade"]),
        compativel_motor_clash=not problemas_motor,
        sha256=fatos["sha256"],
        bloqueantes=bloqueantes,
        alertas=alertas,
    )
    return relatorio


# ---------------------------------------------------------------------------
# Linha de comando
# ---------------------------------------------------------------------------
def _mesmo_arquivo(a: Path, b: Path) -> bool:
    """Compara pelo caminho real e, se ambos existem, pelo inode (cobre links)."""
    try:
        if a.resolve() == b.resolve():
            return True
        return a.exists() and b.exists() and os.path.samefile(a, b)
    except OSError:
        return False


def _imprimir(rel: Dict[str, Any]) -> None:
    print(f"\n== {rel['arquivo']}  →  {rel['situacao']}")
    for chave in ("esquema", "sistema_origem", "unidade_comprimento", "total_entidades", "sha256"):
        if chave in rel:
            print(f"   {chave}: {rel[chave]}")
    if rel.get("classes_construtivas"):
        print(f"   classes: {rel['classes_construtivas']}")
    for b in rel["bloqueantes"]:
        print(f"   [BLOQUEANTE] {b}")
    for a in rel["alertas"]:
        print(f"   [ALERTA] {a}")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Pré-verificação de IFC exportado por programas ACCA.")
    ap.add_argument("arquivos", nargs="+", type=Path, help="Arquivos .ifc a verificar")
    ap.add_argument("--json", type=Path, help="Grava o relatório consolidado em JSON")
    args = ap.parse_args(argv)

    if args.json and any(_mesmo_arquivo(args.json, e) for e in args.arquivos):
        print(f"Erro: o destino --json ({args.json}) é um dos arquivos de entrada.", file=sys.stderr)
        return 2

    relatorios = []
    for caminho in args.arquivos:
        if not caminho.is_file():
            print(f"Erro: arquivo não encontrado: {caminho}", file=sys.stderr)
            return 2
        try:
            rel = avaliar(caminho)
        except OSError as exc:
            print(f"Erro ao ler {caminho}: {exc}", file=sys.stderr)
            return 2
        relatorios.append(rel)
        _imprimir(rel)

    aprovado = all(r["situacao"] == "APROVADO" for r in relatorios)
    consolidado = {
        "ferramenta": "08-programas-acca/verificar_ifc_acca.py",
        "situacao_geral": "APROVADO" if aprovado else "REPROVADO",
        "arquivos": relatorios,
    }
    if args.json:
        try:
            args.json.write_text(json.dumps(consolidado, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            print(f"Erro ao gravar o relatório JSON {args.json}: {exc}", file=sys.stderr)
            return 2
        print(f"\nRelatório JSON: {args.json}")
    print(f"\nSituação geral: {consolidado['situacao_geral']}")
    return 0 if aprovado else 1


if __name__ == "__main__":
    sys.exit(main())
