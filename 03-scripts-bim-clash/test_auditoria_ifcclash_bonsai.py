#!/usr/bin/env python3
"""Testes do auditoria_ifcclash_bonsai.py.

O teste de ponta a ponta precisa do IfcOpenShell e é pulado sem ele.
"""
import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("auditoria_ifcclash_bonsai", AQUI / "auditoria_ifcclash_bonsai.py")
aud = importlib.util.module_from_spec(_spec)
sys.modules["auditoria_ifcclash_bonsai"] = aud
_spec.loader.exec_module(aud)

conv_spec = importlib.util.spec_from_file_location("converter_ifc_motor_clash", AQUI / "converter_ifc_motor_clash.py")
conv = importlib.util.module_from_spec(conv_spec)
sys.modules["converter_ifc_motor_clash"] = conv
conv_spec.loader.exec_module(conv)

try:
    import ifcopenshell  # noqa: F401
    TEM_IFCOPENSHELL = True
except ImportError:
    TEM_IFCOPENSHELL = False


def _cubo(x0, y0, z0, lado=1.0):
    x1, y1, z1 = x0 + lado, y0 + lado, z0 + lado
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    t = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
         (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return v, t


def _elemento(nome, classe_motor, classe_origem, origem, disciplina, pavimento):
    v, t = _cubo(*origem)
    return {"guid": None, "nome": nome, "object_type": disciplina, "tag": None,
            "classe_origem": classe_origem, "classe_motor": classe_motor,
            "pavimento": pavimento, "elevacao": 0.0, "vertices": v, "triangulos": t}


def escrever_modelo(caminho: Path, elementos=None) -> None:
    """Modelo IFC2X3 com geometria IfcFacetedBrep em coordenadas globais."""
    elementos = elementos or [
        _elemento("Pilar M1", "IFCCOLUMN", "IfcColumn", (0, 0, 0), "EST", "Estrutura"),
        _elemento("Tubo X", "IFCFLOWSEGMENT", "IfcFlowSegment", (0.7, 0.2, 0.2), "HID", "Drenagem"),
        _elemento("Tubo longe", "IFCFLOWSEGMENT", "IfcFlowSegment", (50, 0, 0), "HID", "Drenagem"),
    ]
    texto, _ = conv.converter([("a.ifc", elementos)], [], {}, "TESTE")
    caminho.write_text(texto, encoding="ascii")


class TestUtilidades(unittest.TestCase):
    def test_par_normalizado(self):
        self.assertEqual(aud._par("hid × est"), ("EST", "HID"))
        self.assertEqual(aud._par("FUN x HID"), ("FUN", "HID"))
        with self.assertRaises(aud.conv.ErroConversao):
            aud._par("HID")

    def test_pares_padrao_sao_os_do_motor(self):
        motor_spec = importlib.util.spec_from_file_location("clash_detection_3d", AQUI / "clash_detection_3d.py")
        motor = importlib.util.module_from_spec(motor_spec)
        motor_spec.loader.exec_module(motor)
        self.assertEqual({aud._par(p) for p in aud.PARES_PADRAO},
                         {tuple(sorted(p)) for p in motor.HARD_CLASH_PAIRS})

    def test_erros_de_uso(self):
        d = Path(tempfile.mkdtemp())
        self.assertEqual(aud.main([str(d / "nao.ifc"), "--saida", str(d / "a.json")]), 2)
        f = d / "m.ifc"
        f.write_text("x", encoding="ascii")
        self.assertEqual(aud.main([str(f), "--saida", str(f)]), 2)
        self.assertEqual(aud.main([str(f), "--saida", str(d / "a.json"), "--tolerancia", "-1"]), 2)


@unittest.skipUnless(TEM_IFCOPENSHELL, "IfcOpenShell não instalado")
class TestPontaAPonta(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.ifc = self.dir / "m.ifc"
        escrever_modelo(self.ifc)

    def test_interferencia_exata_e_bcf(self):
        rel, pend = self.dir / "a.json", self.dir / "p.bcfzip"
        self.assertEqual(aud.main([str(self.ifc), "--saida", str(rel), "--bcf", str(pend), "--processos", "1"]), 1)
        r = json.loads(rel.read_text(encoding="utf-8"))
        self.assertEqual(r["disciplinas"], {"EST": 1, "HID": 2})
        self.assertEqual(r["motivo_disciplina"], {"ObjectType de origem": 3})
        self.assertEqual(r["total_interferencias"], 1)
        c = r["interferencias"][0]
        self.assertEqual({c["elem_a"]["name"], c["elem_b"]["name"]}, {"Pilar M1", "Tubo X"})
        self.assertEqual(c["pair"], "EST x HID")
        self.assertGreater(c["penetracao_m"], 0.1)
        self.assertEqual(r["validacao_esquema"]["ocorrencias"], 0)
        self.assertEqual(r["dados"]["sem_pavimento"], 0)
        self.assertEqual(r["dados"]["globalids_duplicados"], {})
        self.assertEqual(sorted(r["dados"]["estrutura_espacial"].values()), [1, 1, 2])
        with zipfile.ZipFile(pend) as z:
            markups = [n for n in z.namelist() if n.endswith("markup.bcf")]
            self.assertEqual(len(markups), 1)
            texto = z.read(markups[0]).decode("utf-8")
            self.assertIn("geometria exata", texto)
            self.assertIn("IfcClash", texto)

    def test_tolerancia_maior_que_a_penetracao_nao_acusa(self):
        rel = self.dir / "a.json"
        self.assertEqual(aud.main([str(self.ifc), "--saida", str(rel), "--tolerancia", "5", "--processos", "1"]), 0)
        self.assertEqual(json.loads(rel.read_text(encoding="utf-8"))["total_interferencias"], 0)

    def test_pares_limitam_a_comparacao(self):
        rel = self.dir / "a.json"
        self.assertEqual(aud.main([str(self.ifc), "--saida", str(rel), "--processos", "1",
                                   "--so-pares-informados", "--par", "ARQ x HID"]), 0)
        r = json.loads(rel.read_text(encoding="utf-8"))
        self.assertEqual(r["regra_interferencia"]["pares"], ["ARQ x HID"])
        self.assertEqual(r["total_interferencias"], 0)

    def test_disciplina_por_pavimento_e_filtro_de_nome(self):
        elementos = [
            _elemento("Peca sem codigo", "IFCCOLUMN", "IfcColumn", (0, 0, 0), "EST", "Estrutura"),
            _elemento("Tubo X", "IFCFLOWSEGMENT", "IfcFlowSegment", (0.7, 0.2, 0.2), "HID", "Drenagem"),
        ]
        escrever_modelo(self.ifc, elementos)
        # Apaga os códigos de disciplina do arquivo: a classificação tem de vir do pavimento.
        texto = self.ifc.read_text(encoding="ascii").replace(",'EST',", ",'P1_40X40',").replace(",'HID',", ",'TUBO_PVC',")
        self.ifc.write_text(texto, encoding="ascii")
        rel, pend = self.dir / "a.json", self.dir / "p.bcfzip"
        self.assertEqual(aud.main([str(self.ifc), "--saida", str(rel), "--bcf", str(pend), "--processos", "1",
                                   "--disciplina-pavimento", "Estrutura=EST",
                                   "--disciplina-pavimento", "Drenagem=HID",
                                   "--excluir-regex", "sem codigo"]), 1)
        r = json.loads(rel.read_text(encoding="utf-8"))
        self.assertEqual(r["disciplinas"], {"EST": 1, "HID": 1})
        self.assertEqual(r["motivo_disciplina"], {"pavimento Estrutura": 1, "pavimento Drenagem": 1})
        self.assertFalse(pend.exists())  # o único conflito foi excluído pelo nome


if __name__ == "__main__":
    unittest.main()
