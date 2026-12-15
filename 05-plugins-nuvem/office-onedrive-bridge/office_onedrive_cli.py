#!/usr/bin/env python3
"""
CLI Plugin de acesso ao Microsoft OneDrive (Microsoft Graph API) e arquivos do Pacote Office
(Word .docx, Excel .xlsx, PowerPoint .pptx), além de validação para o 3dviewer.net.

Autenticação segura:
  Utiliza exclusivamente o token OAuth Bearer em $MS_GRAPH_TOKEN (salvo no cofre seguro).
  Nunca armazena nem imprime credenciais.
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

GRAPH_BASE = "https://graph.microsoft.com/v1.0"
SUPPORTED_3DVIEWER_EXTS = {
    ".3dm", ".3ds", ".3mf", ".amf", ".bim", ".brep", ".dae", ".fbx",
    ".fcstd", ".gltf", ".glb", ".ifc", ".iges", ".igs", ".obj", ".off",
    ".ply", ".stl", ".step", ".stp", ".wrl",
}


def _get_token() -> str:
    token = os.environ.get("MS_GRAPH_TOKEN", "").strip()
    if not token:
        print(
            "ERRO: Variável MS_GRAPH_TOKEN não configurada no cofre seguro.\n"
            "Configure um token OAuth Bearer do Microsoft Graph (escopo Files.Read) para graph.microsoft.com.",
            file=sys.stderr,
        )
        sys.exit(2)
    return token


def _graph_request(endpoint: str, binary: bool = False):
    token = _get_token()
    url = endpoint if endpoint.startswith("https://") else f"{GRAPH_BASE}{endpoint}"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "*/*" if binary else "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
            return data if binary else json.loads(data.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        print(f"ERRO HTTP {exc.code} ao acessar Microsoft Graph: {detail}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as exc:
        print(f"ERRO de conexão ao acessar Microsoft Graph: {exc.reason}", file=sys.stderr)
        sys.exit(1)


def cmd_onedrive_list(args: argparse.Namespace) -> None:
    path = args.path.strip("/")
    endpoint = "/me/drive/root/children" if not path else f"/me/drive/root:/{urllib.parse.quote(path)}:/children"
    data = _graph_request(endpoint)
    items = [
        {
            "id": item.get("id"),
            "name": item.get("name"),
            "type": "folder" if "folder" in item else "file",
            "size": item.get("size", 0),
            "lastModified": item.get("lastModifiedDateTime"),
        }
        for item in data.get("value", [])
    ]
    print(json.dumps(items, indent=2, ensure_ascii=False))


def cmd_onedrive_search(args: argparse.Namespace) -> None:
    q = urllib.parse.quote(args.query)
    data = _graph_request(f"/me/drive/root/search(q='{q}')")
    items = [
        {
            "id": item.get("id"),
            "name": item.get("name"),
            "type": "folder" if "folder" in item else "file",
            "size": item.get("size", 0),
            "webUrl": item.get("webUrl"),
        }
        for item in data.get("value", [])
    ]
    print(json.dumps(items, indent=2, ensure_ascii=False))


def cmd_onedrive_download(args: argparse.Namespace) -> None:
    content = _graph_request(f"/me/drive/items/{urllib.parse.quote(args.item_id)}/content", binary=True)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(content)
    print(f"Arquivo baixado com sucesso em: {out.resolve()} ({len(content)} bytes)")


def _read_docx(path: Path) -> str:
    with zipfile.ZipFile(path) as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines = []
    for p in root.findall(".//w:p", ns):
        texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
        if texts:
            lines.append("".join(texts))
    return "\n".join(lines)


def _ordem_numerica(nome: str):
    m = re.search(r"(\d+)\.xml$", nome)
    return (0, int(m.group(1)), nome) if m else (1, 0, nome)


def _read_pptx(path: Path) -> str:
    slides_out = []
    with zipfile.ZipFile(path) as zf:
        slide_names = sorted(
            (n for n in zf.namelist() if n.startswith("ppt/slides/slide") and n.endswith(".xml")),
            key=_ordem_numerica,
        )
        ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
        for idx, name in enumerate(slide_names, start=1):
            root = ET.fromstring(zf.read(name))
            texts = [t.text for t in root.findall(".//a:t", ns) if t.text]
            slides_out.append(f"--- Slide {idx} ---\n" + "\n".join(texts))
    return "\n\n".join(slides_out)


def _read_xlsx(path: Path) -> str:
    with zipfile.ZipFile(path) as zf:
        shared_strings = []
        if "xl/sharedStrings.xml" in zf.namelist():
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            ns_ss = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            for si in ss_root.findall("m:si", ns_ss):
                shared_strings.append("".join(t.text or "" for t in si.findall(".//m:t", ns_ss)))

        sheets = sorted(
            (n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")),
            key=_ordem_numerica,
        )
        ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        out = []
        for idx, sname in enumerate(sheets, start=1):
            root = ET.fromstring(zf.read(sname))
            rows_txt = [f"--- Planilha {idx} ({sname}) ---"]
            for row in root.findall(".//m:row", ns):
                vals = []
                for c in row.findall("m:c", ns):
                    t_attr = c.attrib.get("t")
                    if t_attr == "inlineStr":
                        is_el = c.find("m:is", ns)
                        txt_inline = "".join(t.text or "" for t in is_el.findall(".//m:t", ns)) if is_el is not None else ""
                        vals.append(txt_inline)
                        continue
                    v = c.find("m:v", ns)
                    if v is None or v.text is None:
                        vals.append("")
                    elif t_attr == "s":
                        try:
                            s_idx = int(v.text)
                            vals.append(shared_strings[s_idx] if 0 <= s_idx < len(shared_strings) else "")
                        except ValueError:
                            vals.append("")
                    else:
                        vals.append(v.text)
                if any(vals):
                    rows_txt.append(" | ".join(vals))
            out.append("\n".join(rows_txt))
        return "\n\n".join(out)


def cmd_read_office(args: argparse.Namespace) -> None:
    path = Path(args.file)
    if not path.exists():
        print(f"ERRO: Arquivo não encontrado: {path}", file=sys.stderr)
        sys.exit(1)
    ext = path.suffix.lower()
    if ext == ".docx":
        print(_read_docx(path))
    elif ext == ".xlsx":
        print(_read_xlsx(path))
    elif ext == ".pptx":
        print(_read_pptx(path))
    else:
        print(f"ERRO: Formato não suportado ({ext}). Use .docx, .xlsx ou .pptx.", file=sys.stderr)
        sys.exit(1)


def cmd_check_3dviewer(args: argparse.Namespace) -> None:
    path = Path(args.file)
    ext = path.suffix.lower()
    if ext in SUPPORTED_3DVIEWER_EXTS:
        print(
            f"COMPATÍVEL: '{path.name}' ({ext}) pode ser aberto em https://3dviewer.net/index.html "
            "(via upload local ou URL pública direta)."
        )
    elif ext == ".dwg":
        print(
            f"ATENÇÃO: '{path.name}' (.dwg) não é aberto nativamente no https://3dviewer.net/index.html.\n"
            "Exporte para .ifc, .obj, .glb ou .3dm (para visualização 3D) ou para .dxf (para auditoria CAD 2D)."
        )
    else:
        print(
            f"NÃO COMPATÍVEL: '{path.name}' ({ext}) não está na lista de formatos 3D suportados pelo 3dviewer.net."
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Plugin CLI para Microsoft OneDrive, Pacote Office (.docx/.xlsx/.pptx) e 3dviewer.net"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("onedrive-list", help="Lista arquivos/pastas no OneDrive")
    p_list.add_argument("--path", default="/", help="Caminho relativo no OneDrive")
    p_list.set_defaults(func=cmd_onedrive_list)

    p_search = sub.add_parser("onedrive-search", help="Busca arquivos no OneDrive")
    p_search.add_argument("--query", required=True, help="Termo de busca")
    p_search.set_defaults(func=cmd_onedrive_search)

    p_dl = sub.add_parser("onedrive-download", help="Baixa um arquivo do OneDrive pelo item ID")
    p_dl.add_argument("--item-id", required=True, help="ID do item no Microsoft Graph")
    p_dl.add_argument("--out", required=True, help="Caminho de destino local")
    p_dl.set_defaults(func=cmd_onedrive_download)

    p_office = sub.add_parser("read-office", help="Lê arquivos .docx, .xlsx ou .pptx (sem dependências externas)")
    p_office.add_argument("--file", required=True, help="Caminho do arquivo Office")
    p_office.set_defaults(func=cmd_read_office)

    p_3d = sub.add_parser("check-3dviewer", help="Verifica compatibilidade com https://3dviewer.net/index.html")
    p_3d.add_argument("--file", required=True, help="Nome ou caminho do arquivo")
    p_3d.set_defaults(func=cmd_check_3dviewer)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
