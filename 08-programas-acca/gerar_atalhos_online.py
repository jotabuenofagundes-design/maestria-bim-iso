#!/usr/bin/env python3
"""
Gera atalhos de internet para os serviços online listados em `programas-acca.json`
(fonte única dos endereços), em três formatos:

    windows/<Nome>.url      Atalho de Internet do Windows (abre no navegador padrão)
    mac/<Nome>.webloc       Atalho do macOS (Finder)
    linux/<Nome>.desktop    Atalho do Linux (freedesktop, Type=Link)

e um pacote .zip por sistema, com data fixa nos itens para que a regeração seja idêntica
(byte a byte) quando o catálogo não muda.

Uso:
    python3 gerar_atalhos_online.py [--catalogo programas-acca.json] [--saida atalhos-online]

Só biblioteca padrão (Python 3.9+). Tempo e memória O(n) no número de serviços.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlsplit
from xml.sax.saxutils import escape

PASTA = Path(__file__).resolve().parent
DATA_FIXA_ZIP = (2026, 1, 1, 0, 0, 0)
RE_INVALIDO_NOME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def nome_arquivo_seguro(nome: str) -> str:
    """Remove caracteres proibidos em nomes de arquivo do Windows/macOS/Linux."""
    limpo = RE_INVALIDO_NOME.sub("", nome).strip().rstrip(".")
    if not limpo:
        raise ValueError(f"Nome de atalho vazio após limpeza: {nome!r}")
    return limpo


def validar_endereco(url: str) -> str:
    """Aceita só HTTPS com host, sem quebras de linha (evita injeção nos formatos INI/desktop)."""
    if any(c in url for c in "\r\n\t"):
        raise ValueError(f"Endereço com caractere de controle: {url!r}")
    partes = urlsplit(url)
    if partes.scheme != "https" or not partes.hostname:
        raise ValueError(f"Endereço deve ser https com host: {url!r}")
    return url


def conteudo_url(url: str) -> str:
    return f"[InternetShortcut]\r\nURL={url}\r\n"


def conteudo_webloc(url: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
        '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0">\n<dict>\n'
        f"\t<key>URL</key>\n\t<string>{escape(url)}</string>\n"
        "</dict>\n</plist>\n"
    )


def conteudo_desktop(nome: str, url: str, comentario: str) -> str:
    linha = lambda s: s.replace("\n", " ").replace("\r", " ")  # noqa: E731
    return (
        "[Desktop Entry]\n"
        "Version=1.0\n"
        "Type=Link\n"
        f"Name={linha(nome)}\n"
        f"Comment={linha(comentario)}\n"
        f"URL={url}\n"
        "Icon=text-html\n"
    )


FORMATOS = {
    "windows": (".url", lambda s: conteudo_url(s["endereco"]), "utf-8"),
    "mac": (".webloc", lambda s: conteudo_webloc(s["endereco"]), "utf-8"),
    "linux": (".desktop", lambda s: conteudo_desktop(s["nome"], s["endereco"], s.get("funcao", "")), "utf-8"),
}


def carregar_servicos(catalogo: Path) -> List[Dict[str, str]]:
    dados = json.loads(catalogo.read_text(encoding="utf-8"))
    servicos = dados.get("servicos_nuvem", [])
    vistos = set()
    for s in servicos:
        validar_endereco(s["endereco"])
        arq = nome_arquivo_seguro(s["nome"]).lower()
        if arq in vistos:
            raise ValueError(f"Dois serviços geram o mesmo nome de arquivo: {s['nome']!r}")
        vistos.add(arq)
    return servicos


def gerar(catalogo: Path, saida: Path) -> Dict[str, List[str]]:
    servicos = carregar_servicos(catalogo)
    gerados: Dict[str, List[str]] = {}
    for sistema, (ext, montar, codificacao) in FORMATOS.items():
        pasta = saida / sistema
        pasta.mkdir(parents=True, exist_ok=True)
        # Remove atalhos antigos do mesmo formato (serviço retirado do catálogo).
        for antigo in pasta.glob(f"*{ext}"):
            antigo.unlink()
        arquivos = []
        for s in sorted(servicos, key=lambda x: x["nome"].lower()):
            nome = nome_arquivo_seguro(s["nome"]) + ext
            dados = montar(s).encode(codificacao)
            (pasta / nome).write_bytes(dados)
            arquivos.append(nome)
        caminho_zip = saida / f"atalhos-online-{sistema}.zip"
        with zipfile.ZipFile(caminho_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for nome in arquivos:
                info = zipfile.ZipInfo(nome, date_time=DATA_FIXA_ZIP)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                zf.writestr(info, (pasta / nome).read_bytes())
        gerados[sistema] = arquivos
    return gerados


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Gera atalhos online (.url, .webloc, .desktop) do catálogo ACCA.")
    ap.add_argument("--catalogo", type=Path, default=PASTA / "programas-acca.json")
    ap.add_argument("--saida", type=Path, default=PASTA / "atalhos-online")
    args = ap.parse_args(argv)
    try:
        gerados = gerar(args.catalogo, args.saida)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    for sistema, arquivos in gerados.items():
        print(f"{sistema}: {len(arquivos)} atalhos → {args.saida / sistema}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
