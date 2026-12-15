#!/usr/bin/env python3
"""Testes do exportar_glb_disciplinas.py.

A montagem do GLB é conferida sem o IfcOpenShell: o arquivo é lido byte a byte
e comparado com a especificação do glTF 2.0 (cabeçalho, pedaços, alinhamento de
4 bytes, acessores e índices dentro do intervalo). O teste de ponta a ponta usa
o IfcOpenShell e é pulado sem ele.
"""
import importlib.util
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("exportar_glb_disciplinas", AQUI / "exportar_glb_disciplinas.py")
glb = importlib.util.module_from_spec(_spec)
sys.modules["exportar_glb_disciplinas"] = glb
_spec.loader.exec_module(glb)

_t = importlib.util.spec_from_file_location("test_auditoria_ifcclash_bonsai", AQUI / "test_auditoria_ifcclash_bonsai.py")
taud = importlib.util.module_from_spec(_t)
_t.loader.exec_module(taud)

MAGICO, JSON_CHUNK, BIN_CHUNK = 0x46546C67, 0x4E4F534A, 0x004E4942


def ler_glb(dados: bytes):
    """Lê um GLB conferindo a estrutura; devolve (json, binário)."""
    magico, versao, total = struct.unpack("<III", dados[:12])
    assert magico == MAGICO, "assinatura glTF ausente"
    assert versao == 2, versao
    assert total == len(dados), (total, len(dados))
    desl, cabecalho, binario = 12, None, None
    while desl < len(dados):
        tam, tipo = struct.unpack("<II", dados[desl:desl + 8])
        assert tam % 4 == 0, "pedaço desalinhado"
        corpo = dados[desl + 8:desl + 8 + tam]
        if tipo == JSON_CHUNK:
            cabecalho = json.loads(corpo.decode("utf-8"))
        elif tipo == BIN_CHUNK:
            binario = corpo
        desl += 8 + tam
    assert cabecalho is not None and binario is not None
    assert cabecalho["buffers"][0]["byteLength"] == len(binario)
    return cabecalho, binario


def cubo(x0, y0, z0, lado=1.0):
    return taud._cubo(x0, y0, z0, lado)


def grupo(disciplina, origem=(0.0, 0.0, 0.0)):
    v, t = cubo(*origem)
    posicoes = [c for p in v for c in p]
    indices = [i for tri in t for i in tri]
    return {disciplina: (posicoes, indices)}


class TestMontagemGlb(unittest.TestCase):
    def test_estrutura_valida_e_um_no_por_disciplina(self):
        grupos = {}
        grupos.update(grupo("EST"))
        grupos.update(grupo("HID", (5, 0, 0)))
        cab, binario = ler_glb(glb.montar_glb(grupos))
        self.assertEqual([n["name"] for n in cab["nodes"]], ["EST", "HID"])
        self.assertEqual([m["name"] for m in cab["materials"]], ["EST", "HID"])
        self.assertEqual(cab["scenes"][0]["nodes"], [0, 1])
        self.assertEqual(cab["asset"]["version"], "2.0")
        for bv in cab["bufferViews"]:
            self.assertEqual(bv["byteOffset"] % 4, 0, "bufferView desalinhado")
            self.assertLessEqual(bv["byteOffset"] + bv["byteLength"], len(binario))

    def test_indices_dentro_do_intervalo_e_min_max_corretos(self):
        cab, binario = ler_glb(glb.montar_glb(grupo("ARQ", (1, 2, 3))))
        prim = cab["meshes"][0]["primitives"][0]
        pos, idx = cab["accessors"][prim["attributes"]["POSITION"]], cab["accessors"][prim["indices"]]
        self.assertEqual(pos["type"], "VEC3")
        self.assertEqual(pos["componentType"], 5126)   # float32
        self.assertEqual(idx["componentType"], 5125)   # uint32
        self.assertEqual(pos["min"], [1.0, 2.0, 3.0])
        self.assertEqual(pos["max"], [2.0, 3.0, 4.0])
        self.assertEqual(idx["count"] % 3, 0)
        bv = cab["bufferViews"][idx["bufferView"]]
        valores = struct.unpack_from("<%dI" % idx["count"], binario, bv["byteOffset"])
        self.assertLess(max(valores), pos["count"])

    def test_cor_por_disciplina(self):
        cab, _ = ler_glb(glb.montar_glb(grupo("HID")))
        cor = cab["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"]
        self.assertEqual(tuple(cor), glb.CORES["HID"])

    def test_grupo_vazio_e_recusado(self):
        with self.assertRaises(glb.conv.ErroConversao):
            glb.montar_glb({})
        with self.assertRaises(glb.conv.ErroConversao):
            glb.montar_glb({"EST": ([], [])})

    def test_erros_de_uso(self):
        d = Path(tempfile.mkdtemp())
        f = d / "m.ifc"
        f.write_text("x", encoding="ascii")
        self.assertEqual(glb.main([str(d / "nao.ifc"), "--saida", str(d / "a.glb")]), 2)
        self.assertEqual(glb.main([str(f), "--saida", str(d / "a.obj")]), 2)
        self.assertEqual(glb.main([str(f), "--saida", str(d / "a.glb"),
                                   "--disciplina-pavimento", "semigual"]), 2)


@unittest.skipUnless(taud.TEM_IFCOPENSHELL, "IfcOpenShell não instalado")
class TestPontaAPonta(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.ifc = self.dir / "m.ifc"
        taud.escrever_modelo(self.ifc)

    def test_exporta_todas_as_disciplinas_com_eixo_y_para_cima(self):
        saida = self.dir / "m.glb"
        self.assertEqual(glb.main([str(self.ifc), "--saida", str(saida), "--processos", "1"]), 0)
        cab, _ = ler_glb(saida.read_bytes())
        self.assertEqual([n["name"] for n in cab["nodes"]], ["EST", "HID"])
        # No modelo do teste, EST é um cubo de 1 m (z 0 a 1) e HID são dois cubos
        # (z 0 a 1 e z 0,2 a 1,2). No glTF, a altura do IFC (Z) vira o eixo Y.
        alturas = {}
        for no, malha in zip(cab["nodes"], cab["meshes"]):
            acc = cab["accessors"][malha["primitives"][0]["attributes"]["POSITION"]]
            alturas[no["name"]] = round(acc["max"][1] - acc["min"][1], 3)
        self.assertEqual(alturas, {"EST": 1.0, "HID": 1.2})

    def test_filtro_somente(self):
        saida = self.dir / "m.glb"
        self.assertEqual(glb.main([str(self.ifc), "--saida", str(saida), "--processos", "1", "--somente", "hid"]), 0)
        cab, _ = ler_glb(saida.read_bytes())
        self.assertEqual([n["name"] for n in cab["nodes"]], ["HID"])

    def test_sem_elementos_da_disciplina_pedida(self):
        saida = self.dir / "m.glb"
        self.assertEqual(glb.main([str(self.ifc), "--saida", str(saida), "--processos", "1", "--somente", "PAV"]), 1)
        self.assertFalse(saida.exists())


if __name__ == "__main__":
    unittest.main()
