#!/usr/bin/env python3
"""
Sincronizador automático da pasta local 'Atual' (RF.00 -> RF.14 + Relatórios + HTMLs)
para o Microsoft OneDrive (Josejane – Pessoal) via Microsoft Graph API ($MS_GRAPH_TOKEN).
Suporta envio simples (<= 4 MiB) e sessão em blocos (> 4 MiB, ex.: modelos IFC maiores).
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

GRAPH = "https://graph.microsoft.com/v1.0"
LIMITE_UPLOAD_SIMPLES = 4 * 1024 * 1024
TAMANHO_BLOCO = 327680 * 10  # 3,2 MiB (múltiplo obrigatório de 320 KiB na Graph API)


def _upload_simples(local_path: Path, remote: str, data: bytes, token: str) -> None:
    url = f"{GRAPH}/me/drive/root:/{urllib.parse.quote(remote)}:/content"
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


def _upload_em_blocos(local_path: Path, remote: str, data: bytes, token: str) -> None:
    session_url = f"{GRAPH}/me/drive/root:/{urllib.parse.quote(remote)}:/createUploadSession"
    payload = json.dumps(
        {"item": {"@microsoft.graph.conflictBehavior": "replace", "name": local_path.name}}
    ).encode("utf-8")
    req_sess = urllib.request.Request(
        session_url,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req_sess, timeout=60) as resp:
        sess_data = json.loads(resp.read().decode("utf-8"))
    upload_url = sess_data["uploadUrl"]
    total = len(data)
    inicio = 0
    status_final = 200
    while inicio < total:
        fim = min(inicio + TAMANHO_BLOCO, total) - 1
        bloco = data[inicio:fim + 1]
        req_chunk = urllib.request.Request(
            upload_url,
            data=bloco,
            method="PUT",
            headers={
                "Content-Length": str(len(bloco)),
                "Content-Range": f"bytes {inicio}-{fim}/{total}",
            },
        )
        with urllib.request.urlopen(req_chunk, timeout=120) as resp:
            status_final = resp.status
        inicio = fim + 1
    print(f"  [OneDrive OK - Sessão] {remote} ({total} bytes) -> HTTP {status_final}")


def upload_file(local_path: Path, remote_folder: str, token: str):
    remote = f"{remote_folder.strip('/')}/{local_path.name}"
    data = local_path.read_bytes()
    if len(data) <= LIMITE_UPLOAD_SIMPLES:
        _upload_simples(local_path, remote, data, token)
    else:
        _upload_em_blocos(local_path, remote, data, token)


def main():
    ap = argparse.ArgumentParser(description="Espelha pasta local de entregáveis na pasta 'Atual' do Microsoft OneDrive")
    ap.add_argument("--src-dir", required=True, help="Diretório local contendo RF.14, DXFs, HTMLs e Manifesto")
    ap.add_argument("--remote-folder", default="Atual", help="Nome da pasta de destino no OneDrive (padrão: Atual)")
    args = ap.parse_args()

    token = os.environ.get("MS_GRAPH_TOKEN", "").strip()
    if not token:
        print(
            "ERRO: MS_GRAPH_TOKEN não está salvo no cofre seguro. Salve o token OAuth (escopo Files.ReadWrite) em graph.microsoft.com.",
            file=sys.stderr,
        )
        sys.exit(2)

    src = Path(args.src_dir)
    if not src.is_dir():
        print(f"ERRO: Diretório de origem não encontrado: {src}", file=sys.stderr)
        sys.exit(1)

    for f in sorted(src.iterdir()):
        if f.is_file():
            try:
                upload_file(f, args.remote_folder, token)
            except urllib.error.HTTPError as e:
                print(f"  [ERRO HTTP {e.code}] {f.name}: {e.read().decode(errors='replace')}", file=sys.stderr)
                sys.exit(1)
            except urllib.error.URLError as e:
                print(f"  [ERRO CONEXÃO] {f.name}: {e.reason}", file=sys.stderr)
                sys.exit(1)


if __name__ == "__main__":
    main()
