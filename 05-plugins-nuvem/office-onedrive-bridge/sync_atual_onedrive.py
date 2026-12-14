#!/usr/bin/env python3
"""
Sincronizador automático da pasta local 'Atual' (RF.00 -> RF.14 + Relatórios + HTMLs)
para o Microsoft OneDrive (Josejane – Pessoal) via Microsoft Graph API ($MS_GRAPH_TOKEN).
"""
import argparse
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

GRAPH = "https://graph.microsoft.com/v1.0"


def upload_file(local_path: Path, remote_folder: str, token: str):
    remote = f"{remote_folder.strip('/')}/{local_path.name}"
    url = f"{GRAPH}/me/drive/root:/{urllib.parse.quote(remote)}:/content"
    data = local_path.read_bytes()
    req = urllib.request.Request(
        url,
        data=data,
        method="PUT",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/octet-stream",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        print(f"  [OneDrive OK] {remote} ({len(data)} bytes) -> HTTP {resp.status}")


def main():
    ap = argparse.ArgumentParser(description="Espelha pasta local de entregáveis na pasta 'Atual' do Microsoft OneDrive")
    ap.add_argument("--src-dir", required=True, help="Diretório local contendo RF.14, DXFs, HTMLs e Manifesto")
    ap.add_argument("--remote-folder", default="Atual", help="Nome da pasta de destino no OneDrive (padrão: Atual)")
    args = ap.parse_args()

    token = os.environ.get("MS_GRAPH_TOKEN", "").strip()
    if not token:
        print("ERRO: MS_GRAPH_TOKEN não está salvo no cofre seguro. Salve o token OAuth (escopo Files.ReadWrite) em graph.microsoft.com.", file=sys.stderr)
        sys.exit(2)

    src = Path(args.src_dir)
    for f in sorted(src.iterdir()):
        if f.is_file():
            try:
                upload_file(f, args.remote_folder, token)
            except urllib.error.HTTPError as e:
                print(f"  [ERRO HTTP {e.code}] {f.name}: {e.read().decode(errors='replace')}", file=sys.stderr)
                sys.exit(1)


if __name__ == "__main__":
    main()
