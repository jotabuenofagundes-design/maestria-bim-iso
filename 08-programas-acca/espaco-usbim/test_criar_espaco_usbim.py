#!/usr/bin/env python3
"""Testes do criador de espaço usBIM (unittest, biblioteca padrão).

Execução: python3 -m unittest 08-programas-acca/espaco-usbim/test_criar_espaco_usbim.py -v
"""
from __future__ import annotations

import copy
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

_MOD = Path(__file__).with_name("criar_espaco_usbim.py")
_spec = importlib.util.spec_from_file_location("criar_espaco_usbim", _MOD)
ceu = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(ceu)

REAL = Path(__file__).with_name("espaco-usbim-slmb.json")
BASE = {
    "espaco": "TESTE", "titulo": "Projeto Teste",
    "disciplinas": [{"codigo": "ARQ", "nome": "Arquitetura"}, {"codigo": "EST", "nome": "Estrutura"}],
    "zonas": [
        {"pasta": "01_WIP", "descricao": "Em elaboração", "por_disciplina": True},
        {"pasta": "05_COORD", "descricao": "Coordenação", "por_disciplina": False, "subpastas": ["BCF"]},
    ],
}


class TestEspacoUsbim(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _def(self, d) -> Path:
        p = self.dir / "def.json"
        p.write_text(json.dumps(d), encoding="utf-8")
        return p

    def test_planejamento_esperado(self):
        caminhos = [c for c, _ in ceu.planejar(BASE)]
        self.assertEqual(caminhos, ["TESTE", "TESTE/01_WIP", "TESTE/01_WIP/ARQ", "TESTE/01_WIP/EST",
                                    "TESTE/05_COORD", "TESTE/05_COORD/BCF"])

    def test_cria_arvore_zip_e_mapa(self):
        res = ceu.criar(self._def(BASE), self.dir / "out")
        self.assertEqual(res["pastas"], 6)
        self.assertTrue((self.dir / "out/TESTE/01_WIP/EST/LEIA-ME.txt").is_file())
        with zipfile.ZipFile(self.dir / "out/TESTE.zip") as zf:
            self.assertIn("TESTE/05_COORD/BCF/LEIA-ME.txt", zf.namelist())
        self.assertIn("| `ARQ` | Arquitetura |", (self.dir / "out/TESTE_MAPA.md").read_text(encoding="utf-8"))

    def test_leia_me_com_quebra_de_linha_windows(self):
        ceu.criar(self._def(BASE), self.dir / "out")
        dados = (self.dir / "out/TESTE/01_WIP/LEIA-ME.txt").read_bytes()
        self.assertTrue(dados.endswith(b"\r\n"))
        self.assertNotIn(b"\r\r", dados)

    def test_regeracao_identica(self):
        out = self.dir / "out"
        ceu.criar(self._def(BASE), out)
        primeiro = (out / "TESTE.zip").read_bytes()
        res = ceu.criar(self._def(BASE), out)
        self.assertEqual(primeiro, (out / "TESTE.zip").read_bytes())
        self.assertEqual(res["arquivos_preservados"], [])

    def test_regeracao_preserva_arquivos_do_usuario(self):
        """Regerar não pode apagar IFC, PDF ou planilha que o usuário pôs na árvore."""
        out = self.dir / "out"
        ceu.criar(self._def(BASE), out)
        modelo = out / "TESTE/01_WIP/ARQ/SLMB_ARQ_R03.ifc"
        modelo.write_bytes(b"ISO-10303-21;")
        (out / "TESTE/sobra").mkdir()
        (out / "TESTE/sobra/nota.txt").write_text("minha nota", encoding="utf-8")
        for limpar in (False, True):   # nem --limpar pode levar arquivo do usuário
            with self.subTest(limpar=limpar):
                res = ceu.criar(self._def(BASE), out, limpar=limpar)
                self.assertEqual(modelo.read_bytes(), b"ISO-10303-21;")
                self.assertEqual((out / "TESTE/sobra/nota.txt").read_text(encoding="utf-8"), "minha nota")
                self.assertIn("01_WIP/ARQ/SLMB_ARQ_R03.ifc", res["arquivos_preservados"])
                self.assertIn("TESTE/sobra", res["pastas_fora_da_definicao"])

    def test_limpar_remove_so_o_que_foi_gerado(self):
        out = self.dir / "out"
        ceu.criar(self._def(BASE), out)
        vazia = out / "TESTE/zona_antiga/ARQ"
        vazia.mkdir(parents=True)
        (vazia / "LEIA-ME.txt").write_text("de uma geração anterior", encoding="utf-8")
        res = ceu.criar(self._def(BASE), out, limpar=True)
        self.assertFalse((out / "TESTE/zona_antiga").exists())   # só LEIA-ME.txt dentro: sai
        self.assertTrue((out / "TESTE/01_WIP/ARQ/LEIA-ME.txt").exists())
        self.assertEqual(res["pastas_fora_da_definicao"], [])

    def test_rejeita_travessia_de_diretorio_e_acentos(self):
        for campo, valor in (("espaco", "../fora"), ("espaco", "a/b"), ("espaco", "GESTÃO"), ("espaco", "")):
            with self.subTest(valor=valor):
                d = copy.deepcopy(BASE)
                d[campo] = valor
                with self.assertRaises(ValueError):
                    ceu.planejar(d)
        d = copy.deepcopy(BASE)
        d["zonas"][1]["subpastas"] = [".."]
        with self.assertRaises(ValueError):
            ceu.planejar(d)

    def test_disciplina_repetida(self):
        d = copy.deepcopy(BASE)
        d["disciplinas"].append({"codigo": "arq", "nome": "Duplicada"})
        with self.assertRaises(ValueError):
            ceu.planejar(d)

    def test_definicao_real_slmb(self):
        defin = json.loads(REAL.read_text(encoding="utf-8"))
        itens = ceu.planejar(defin)
        # 1 raiz + 7 zonas + 3 zonas x 14 disciplinas + 3 + 1 + 3 + 4 subpastas
        self.assertEqual(len(itens), 1 + 7 + 3 * 14 + 3 + 1 + 3 + 4)
        self.assertEqual(ceu.main(["--definicao", str(REAL), "--saida", str(self.dir / "real")]), 0)


if __name__ == "__main__":
    unittest.main()
