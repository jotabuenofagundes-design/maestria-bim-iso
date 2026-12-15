#!/usr/bin/env python3
"""
Cria a estrutura de pastas de um espaço usBIM (ambiente comum de dados ISO 19650) a partir de
uma definição JSON, pronta para ser arrastada para o usBIM.

Gera:
    <saida>/<espaco>/...            árvore de pastas, com um LEIA-ME.txt em cada uma
                                    (pastas vazias não sobrevivem ao Git nem a vários envios)
    <saida>/<espaco>.zip            o mesmo conteúdo, com data fixa (regeração idêntica)
    <saida>/<espaco>_MAPA.md        mapa da estrutura, para criar as pastas à mão se preciso

Uso:
    python3 criar_espaco_usbim.py [--definicao espaco-usbim-slmb.json] [--saida saida] [--limpar]

Regerar nunca apaga arquivo que o script não criou: as pastas e os LEIA-ME.txt são
atualizados no lugar. Com --limpar, os LEIA-ME.txt gerados e as pastas que ficarem
vazias saem; qualquer outro arquivo (IFC, PDF, planilha) é preservado e listado.

Só biblioteca padrão (Python 3.9+). Tempo e memória O(z · d), z = zonas, d = disciplinas.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

PASTA = Path(__file__).resolve().parent
DATA_FIXA_ZIP = (2026, 1, 1, 0, 0, 0)
RE_SEGMENTO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
NOME_GERADO = "LEIA-ME.txt"   # único arquivo que este script cria (e o único que pode apagar)


def validar_segmento(seg: str) -> str:
    """Nome de pasta seguro: só letras sem acento, dígitos, _ . -; sem '..' nem barras."""
    if not RE_SEGMENTO.match(seg) or ".." in seg:
        raise ValueError(f"Nome de pasta inválido: {seg!r} (use letras, dígitos, _ . -)")
    return seg


def planejar(defin: Dict) -> List[Tuple[str, str]]:
    """Devolve a lista ordenada (caminho relativo, texto do LEIA-ME) sem tocar no disco."""
    espaco = validar_segmento(defin["espaco"])
    disciplinas = defin.get("disciplinas", [])
    codigos = [validar_segmento(d["codigo"]) for d in disciplinas]
    if len(set(c.upper() for c in codigos)) != len(codigos):
        raise ValueError("Códigos de disciplina repetidos.")

    itens: List[Tuple[str, str]] = [(espaco, (
        f"{defin['titulo']}\n{defin.get('instituicao', '')}\n\n"
        f"Estrutura conforme {defin.get('norma', 'ISO 19650')}.\n"
        f"Padrão de nome de arquivo: {defin.get('padrao_nome_arquivo', '')}\n"
    ))]
    for zona in defin["zonas"]:
        z = validar_segmento(zona["pasta"])
        base = f"{espaco}/{z}"
        itens.append((base, zona["descricao"] + "\n"))
        if zona.get("por_disciplina"):
            for d, cod in zip(disciplinas, codigos):
                itens.append((f"{base}/{cod}", f"{d['nome']} — {zona['descricao']}\n"))
        for sub in zona.get("subpastas", []):
            itens.append((f"{base}/{validar_segmento(sub)}", f"{sub.replace('_', ' ').capitalize()} — parte de {z}.\n"))
    return itens


def mapa_markdown(defin: Dict, itens: List[Tuple[str, str]]) -> str:
    linhas = [f"# Mapa do espaço usBIM — {defin['titulo']}", "", "```"]
    for caminho, _ in itens:
        nivel = caminho.count("/")
        linhas.append("    " * nivel + caminho.rsplit("/", 1)[-1] + "/")
    linhas += ["```", "", "| Zona | Uso |", "|---|---|"]
    linhas += [f"| `{z['pasta']}` | {z['descricao']} |" for z in defin["zonas"]]
    linhas += ["", "| Código | Disciplina |", "|---|---|"]
    linhas += [f"| `{d['codigo']}` | {d['nome']} |" for d in defin.get("disciplinas", [])]
    return "\n".join(linhas) + "\n"


def criar(definicao: Path, saida: Path, limpar: bool = False) -> Dict[str, object]:
    defin = json.loads(definicao.read_text(encoding="utf-8"))
    itens = planejar(defin)
    espaco = defin["espaco"]

    raiz = saida / espaco
    planejadas = {saida / c for c in (caminho for caminho, _ in itens)}
    preservados: List[str] = []
    if raiz.exists():
        # Nunca apagar o que o script não criou: o usuário pode ter posto IFC,
        # PDF ou planilha dentro da árvore entre uma geração e outra.
        preservados = sorted(
            str(p.relative_to(raiz)) for p in raiz.rglob("*")
            if p.is_file() and p.name != NOME_GERADO
        )
        if limpar:
            for p in raiz.rglob(NOME_GERADO):
                if p.is_file():
                    p.unlink()
            # De baixo para cima, para que uma pasta só suma depois das filhas.
            for p in sorted((d for d in raiz.rglob("*") if d.is_dir()),
                            key=lambda d: len(d.parts), reverse=True):
                if not any(p.iterdir()):
                    p.rmdir()
    for caminho, texto in itens:
        pasta = saida / caminho
        pasta.mkdir(parents=True, exist_ok=True)
        # Path.write_text só aceita newline a partir do Python 3.10; open() funciona no 3.9.
        with (pasta / NOME_GERADO).open("w", encoding="utf-8", newline="\r\n") as fh:
            fh.write(texto)

    caminho_zip = saida / f"{espaco}.zip"
    with zipfile.ZipFile(caminho_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for caminho, _ in itens:
            info = zipfile.ZipInfo(f"{caminho}/{NOME_GERADO}", date_time=DATA_FIXA_ZIP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, (saida / caminho / NOME_GERADO).read_bytes())

    (saida / f"{espaco}_MAPA.md").write_text(mapa_markdown(defin, itens), encoding="utf-8")
    extras = sorted(
        str(d.relative_to(saida)) for d in raiz.rglob("*")
        if d.is_dir() and d not in planejadas
    )
    return {"espaco": espaco, "pastas": len(itens), "zip": str(caminho_zip),
            "arquivos_preservados": preservados, "pastas_fora_da_definicao": extras}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Cria a estrutura de pastas ISO 19650 para um espaço usBIM.")
    ap.add_argument("--definicao", type=Path, default=PASTA / "espaco-usbim-slmb.json")
    ap.add_argument("--saida", type=Path, default=PASTA / "saida")
    ap.add_argument("--limpar", action="store_true",
                    help="apaga os LEIA-ME.txt gerados e as pastas que ficarem vazias "
                         "(arquivos que o script não criou são sempre preservados)")
    args = ap.parse_args(argv)
    try:
        res = criar(args.definicao, args.saida, args.limpar)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    print(f"Espaço {res['espaco']}: {res['pastas']} pastas → {res['zip']}")
    if res["arquivos_preservados"]:
        print(f"  arquivos preservados (não gerados por este script): {len(res['arquivos_preservados'])}")
        for rel in res["arquivos_preservados"][:10]:
            print(f"    {rel}")
    if res["pastas_fora_da_definicao"]:
        print(f"  pastas fora da definição, mantidas: {len(res['pastas_fora_da_definicao'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
