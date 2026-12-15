#!/usr/bin/env python3
"""Testes do gerar_bcf_clash.py (só a biblioteca padrão).

Para validar também contra os esquemas oficiais do BCF 2.1 (buildingSMART/BCF-XML,
ramo release_2_1, pasta Schemas), aponte BCF_XSD_DIR para a pasta com markup.xsd,
visinfo.xsd e version.xsd e instale o pacote xmlschema.
"""
import importlib.util
import json
import math
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

AQUI = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("gerar_bcf_clash", AQUI / "gerar_bcf_clash.py")
bcf = importlib.util.module_from_spec(_spec)
sys.modules["gerar_bcf_clash"] = bcf
_spec.loader.exec_module(bcf)

IFC = """ISO-10303-21;
HEADER;
FILE_SCHEMA(('IFC2X3'));
ENDSEC;
DATA;
#5=IFCPROJECT('0YvctVUKr0kugbFTf53O9L',#1,'P',$,$,$,$,(#2),#3);
#10=IFCFOOTING('1YvctVUKr0kugbFTf53O9L',#1,'Bloco M03',$,'FUN',#4,#6,$,.NOTDEFINED.);
#11=IFCBUILDINGELEMENTPROXY('2YvctVUKr0kugbFTf53O9L',#1,'Canaleta com grelha PT01',$,'HID',#4,#7,$,$);
#12=IFCBEAM('3YvctVUKr0kugbFTf53O9L',#1,'Baldrame t3',$,'EST',#4,#8,$);
#13=IFCBUILDINGELEMENTPROXY('0ZvctVUKr0kugbFTf53O9L',#1,'R08_TESTE_T36_EXT_1',$,'ARQ',#4,#9,$,$);
#14=IFCWALL('1ZvctVUKr0kugbFTf53O9L',#1,'Rodap\\X2\\00E9\\X0\\ estanque',$,'ARQ',#4,#9,$);
ENDSEC;
END-ISO-10303-21;
"""


def conflito(a, b, par, nome_a, nome_b, disc_a, disc_b):
    return {"pair": par, "elem_a": {"id": a, "discipline": disc_a, "class": "X", "name": nome_a},
            "elem_b": {"id": b, "discipline": disc_b, "class": "Y", "name": nome_b},
            "overlap_m": [0.4, 0.3, 0.2], "overlap_vol_m3": 0.024, "center_m": [10.0, 20.0, 0.5],
            "severity": "CRITICO"}


CLASHES = [
    conflito(10, 11, "FUN x HID", "Bloco M03", "Canaleta com grelha PT01", "FUN", "HID"),
    conflito(12, 11, "EST x HID", "Baldrame t3", "Canaleta com grelha PT01", "EST", "HID"),
    conflito(13, 11, "ARQ x HID", "R08_TESTE_T36_EXT_1", "Canaleta com grelha PT01", "ARQ", "HID"),
    conflito(14, 11, "ARQ x HID", "Rodap\\X2\\00E9\\X0\\ estanque", "Passagem", "ARQ", "HID"),
]


class TestGerarBcf(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.ifc = self.dir / "modelo.ifc"
        self.ifc.write_text(IFC, encoding="latin-1")
        self.clash = self.dir / "clash.json"
        self.clash.write_text(json.dumps({"clashes": CLASHES}), encoding="utf-8")
        self.saida = self.dir / "p.bcfzip"

    def _rodar(self, *extra):
        return bcf.main(["--clash", str(self.clash), "--ifc", str(self.ifc), "--saida", str(self.saida), *extra])

    def _conteudo(self):
        with zipfile.ZipFile(self.saida) as z:
            return {n: z.read(n) for n in z.namelist()}

    def test_estrutura_bcf21(self):
        self.assertEqual(self._rodar("--nome-regex", "canaleta", "--excluir-regex", "teste"), 0)
        arq = self._conteudo()
        self.assertIn("bcf.version", arq)
        versao = ET.fromstring(arq["bcf.version"])
        self.assertEqual(versao.get("VersionId"), "2.1")
        markups = sorted(n for n in arq if n.endswith("/markup.bcf"))
        self.assertEqual(len(markups), 2)
        for m in markups:
            pasta = m.split("/")[0]
            self.assertIn(f"{pasta}/viewpoint.bcfv", arq)
            raiz = ET.fromstring(arq[m])
            topico = raiz.find("Topic")
            self.assertEqual(topico.get("Guid"), pasta)
            self.assertEqual(topico.get("TopicStatus"), "Aberta")
            self.assertEqual(raiz.find("Header/File").get("IfcProject"), "0YvctVUKr0kugbFTf53O9L")
            self.assertEqual(raiz.find("Viewpoints/Viewpoint").text, "viewpoint.bcfv")
            vis = ET.fromstring(arq[f"{pasta}/viewpoint.bcfv"])
            self.assertEqual(vis.get("Guid"), raiz.find("Viewpoints").get("Guid"))
            guids = {c.get("IfcGuid") for c in vis.findall("Components/Selection/Component")}
            self.assertIn("2YvctVUKr0kugbFTf53O9L", guids)  # a canaleta
            self.assertEqual(len(guids), 2)

    def test_filtro_por_par(self):
        self.assertEqual(self._rodar("--par", "HID x FUN"), 0)
        titulos = [ET.fromstring(v).find("Topic/Title").text for n, v in self._conteudo().items() if n.endswith(".bcf")]
        self.assertEqual(titulos, ["Conflito FUN × HID: Bloco M03 × Canaleta com grelha PT01"])

    def test_nomes_step_decodificados(self):
        self.assertEqual(self._rodar("--nome-regex", "rodap"), 0)
        texto = next(v for n, v in self._conteudo().items() if n.endswith(".bcf")).decode("utf-8")
        self.assertIn("Rodapé estanque", texto)
        self.assertEqual(bcf.decodificar_step("a''b\\\\c\\X\\E9"), "a'b\\cé")

    def test_guids_dos_topicos_sao_estaveis(self):
        self._rodar()
        primeiro = sorted(self._conteudo())
        self._rodar()
        self.assertEqual(sorted(self._conteudo()), primeiro)

    def test_camera_ortonormal_e_apontando_para_o_centro(self):
        cam = bcf.camera([10.0, 20.0, 0.5], [0.4, 0.3, 0.2])
        d, u = cam["direcao"], cam["cima"]
        self.assertAlmostEqual(math.sqrt(sum(x * x for x in d)), 1.0)
        self.assertAlmostEqual(math.sqrt(sum(x * x for x in u)), 1.0)
        self.assertAlmostEqual(sum(a * b for a, b in zip(d, u)), 0.0)
        self.assertGreater(u[2], 0)  # "para cima" é para cima
        alvo = [p + 5 * x for p, x in zip(cam["posicao"], d)]
        para_centro = [c - p for c, p in zip([10.0, 20.0, 0.5], cam["posicao"])]
        n = math.sqrt(sum(x * x for x in para_centro))
        self.assertTrue(all(abs(a / n - b) < 1e-9 for a, b in zip(para_centro, d)), alvo)

    def test_nenhum_conflito_escolhido(self):
        self.assertEqual(self._rodar("--nome-regex", "inexistente"), 1)
        self.assertFalse(self.saida.exists())

    def test_erros_de_uso(self):
        self.assertEqual(bcf.main(["--clash", str(self.clash), "--ifc", str(self.ifc), "--saida", str(self.dir / "x.zip")]), 2)
        self.assertEqual(self._rodar("--nome-regex", "("), 2)
        self.clash.write_text("{}", encoding="utf-8")
        self.assertEqual(self._rodar(), 2)

    def test_globalid_ausente_no_ifc(self):
        self.clash.write_text(json.dumps({"clashes": [conflito(99, 11, "FUN x HID", "X", "Y", "FUN", "HID")]}), encoding="utf-8")
        self.assertEqual(self._rodar(), 2)

    @unittest.skipUnless(os.environ.get("BCF_XSD_DIR"), "BCF_XSD_DIR não definido")
    def test_valida_contra_xsd_oficial(self):
        import xmlschema
        xsd = Path(os.environ["BCF_XSD_DIR"])
        self.assertEqual(self._rodar(), 0)
        esquemas = {".bcf": xmlschema.XMLSchema(str(xsd / "markup.xsd")),
                    ".bcfv": xmlschema.XMLSchema(str(xsd / "visinfo.xsd")),
                    ".version": xmlschema.XMLSchema(str(xsd / "version.xsd"))}
        for nome, dados in self._conteudo().items():
            esquemas[Path(nome).suffix].validate(dados.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
