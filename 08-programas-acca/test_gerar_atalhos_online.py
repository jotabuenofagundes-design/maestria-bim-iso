#!/usr/bin/env python3
"""Testes do gerador de atalhos online (unittest, biblioteca padrão).

Execução: python3 -m unittest 08-programas-acca/test_gerar_atalhos_online.py -v
"""
from __future__ import annotations

import configparser
import importlib.util
import json
import plistlib
import tempfile
import unittest
import zipfile
from pathlib import Path

_MOD = Path(__file__).with_name("gerar_atalhos_online.py")
_spec = importlib.util.spec_from_file_location("gerar_atalhos_online", _MOD)
gao = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(gao)


def catalogo(servicos) -> dict:
    return {"servicos_nuvem": servicos}


class TestGerador(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _cat(self, servicos) -> Path:
        p = self.dir / "cat.json"
        p.write_text(json.dumps(catalogo(servicos)), encoding="utf-8")
        return p

    def test_formatos_validos_e_legiveis(self):
        url = "https://exemplo.com/a?b=1&c=2"
        cat = self._cat([{"nome": "Serviço A", "endereco": url, "funcao": "teste"}])
        saida = self.dir / "out"
        gao.gerar(cat, saida)

        ini = configparser.ConfigParser(interpolation=None)
        ini.read(saida / "windows" / "Serviço A.url", encoding="utf-8")
        self.assertEqual(ini["InternetShortcut"]["URL"], url)
        self.assertIn(b"\r\n", (saida / "windows" / "Serviço A.url").read_bytes())

        with (saida / "mac" / "Serviço A.webloc").open("rb") as fh:
            self.assertEqual(plistlib.load(fh)["URL"], url)

        desk = configparser.ConfigParser(interpolation=None)
        desk.read(saida / "linux" / "Serviço A.desktop", encoding="utf-8")
        self.assertEqual(desk["Desktop Entry"]["Type"], "Link")
        self.assertEqual(desk["Desktop Entry"]["URL"], url)

    def test_zip_deterministico(self):
        cat = self._cat([{"nome": "B", "endereco": "https://b.com/"}, {"nome": "A", "endereco": "https://a.com/"}])
        saida = self.dir / "out"
        gao.gerar(cat, saida)
        primeiro = (saida / "atalhos-online-windows.zip").read_bytes()
        gao.gerar(cat, saida)
        self.assertEqual(primeiro, (saida / "atalhos-online-windows.zip").read_bytes())
        with zipfile.ZipFile(saida / "atalhos-online-windows.zip") as zf:
            self.assertEqual(zf.namelist(), ["A.url", "B.url"])

    def test_remove_atalho_de_servico_retirado(self):
        saida = self.dir / "out"
        gao.gerar(self._cat([{"nome": "Velho", "endereco": "https://v.com/"}]), saida)
        gao.gerar(self._cat([{"nome": "Novo", "endereco": "https://n.com/"}]), saida)
        self.assertEqual(sorted(p.name for p in (saida / "windows").iterdir()), ["Novo.url"])

    def test_rejeita_http_e_quebra_de_linha(self):
        for url in ("http://inseguro.com/", "https://a.com/\r\nURL=https://mal.com", "javascript:alert(1)", "https:///semhost",
                    "https://:443", "https://usuario@", "https://usuario@:8443/caminho"):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    gao.gerar(self._cat([{"nome": "X", "endereco": url}]), self.dir / "out")

    def test_nome_com_caracteres_proibidos(self):
        self.assertEqual(gao.nome_arquivo_seguro('a<b>:c/d\\e|f?g*"'), "abcdefg")
        with self.assertRaises(ValueError):
            gao.nome_arquivo_seguro("///")

    def test_nomes_duplicados_rejeitados(self):
        with self.assertRaises(ValueError):
            gao.gerar(self._cat([{"nome": "usBIM", "endereco": "https://a.com/"},
                                 {"nome": "USBIM", "endereco": "https://b.com/"}]), self.dir / "out")

    def test_webloc_escapa_xml(self):
        self.assertIn("&amp;", gao.conteudo_webloc("https://a.com/?x=1&y=2"))

    def test_catalogo_real_do_repositorio(self):
        real = Path(__file__).with_name("programas-acca.json")
        servicos = gao.carregar_servicos(real)
        self.assertGreaterEqual(len(servicos), 4)
        self.assertEqual(gao.main(["--catalogo", str(real), "--saida", str(self.dir / "real")]), 0)


if __name__ == "__main__":
    unittest.main()
