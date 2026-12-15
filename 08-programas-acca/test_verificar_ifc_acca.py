#!/usr/bin/env python3
"""Testes do verificador de IFC ACCA (unittest, biblioteca padrão).

Execução: python3 -m unittest 08-programas-acca/test_verificar_ifc_acca.py -v
"""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

_MOD_PATH = Path(__file__).with_name("verificar_ifc_acca.py")
_spec = importlib.util.spec_from_file_location("verificar_ifc_acca", _MOD_PATH)
vif = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(vif)

CABECALHO = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');
FILE_NAME('SLMB_ARQ_R03.ifc','2026-12-15T10:00:00',('RT'),('UEG'),'IFC Engine','{origem}','');
FILE_SCHEMA(('{esquema}'));
ENDSEC;
DATA;
"""

CORPO_VALIDO = """#1=IFCORGANIZATION($,'ACCA software',$,$,$);
#2=IFCAPPLICATION(#1,'9.0','Edificius','Edificius');
#10=IFCSIUNIT(*,.LENGTHUNIT.,{prefixo},.METRE.);
#20=IFCPROJECT('0YvctVUKr0kugbFTf53O9L',$,'SLMB',$,$,$,$,$,$);
#30=IFCSITE('1YvctVUKr0kugbFTf53O9L',$,'Terreno',$,$,$,$,$,.ELEMENT.,$,$,$,$,$);
#40=IFCBUILDING('2YvctVUKr0kugbFTf53O9L',$,'Bloco',$,$,$,$,$,.ELEMENT.,$,$,$);
#50=IFCBUILDINGSTOREY('3YvctVUKr0kugbFTf53O9L',$,'Terreo',$,$,$,$,$,.ELEMENT.,0.);
#60=IFCWALL('4YvctVUKr0kugbFTf53O9L',$,'Parede',$,$,$,$,$,$);
#61=IFCCOLUMN('5YvctVUKr0kugbFTf53O9L',$,'Pilar',$,$,$,$,$,$);
#62=IFCOPENINGELEMENT('6YvctVUKr0kugbFTf53O9L',$,'Luva',$,$,$,$,$,$);
"""

RODAPE = "ENDSEC;\nEND-ISO-10303-21;\n"


def montar(esquema="IFC4", origem="Edificius", prefixo=".MILLI.", corpo=None) -> str:
    corpo = CORPO_VALIDO if corpo is None else corpo
    return CABECALHO.format(esquema=esquema, origem=origem) + corpo.format(prefixo=prefixo) + RODAPE


class TestVerificador(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _arquivo(self, conteudo: str, nome="modelo.ifc") -> Path:
        p = self.dir / nome
        p.write_text(conteudo, encoding="latin-1")
        return p

    def test_modelo_valido_aprovado(self):
        rel = vif.avaliar(self._arquivo(montar()))
        self.assertEqual(rel["situacao"], "APROVADO", rel["bloqueantes"])
        self.assertEqual(rel["esquema"], "IFC4")
        self.assertTrue(rel["origem_acca"])
        self.assertEqual(rel["unidade_comprimento"], {"prefixo": "MILLI", "nome": "METRE"})
        self.assertEqual(rel["classes_construtivas"]["IFCOPENINGELEMENT"], 1)
        self.assertEqual(len(rel["sha256"]), 64)

    def test_metro_sem_prefixo_sem_alerta_de_unidade(self):
        rel = vif.avaliar(self._arquivo(montar(prefixo="$")))
        self.assertEqual(rel["unidade_comprimento"], {"prefixo": "", "nome": "METRE"})
        self.assertFalse(any("Unidade" in a for a in rel["alertas"]))

    def test_esquema_desconhecido_reprova(self):
        rel = vif.avaliar(self._arquivo(montar(esquema="IFC1X0")))
        self.assertEqual(rel["situacao"], "REPROVADO")
        self.assertTrue(any("Esquema" in b for b in rel["bloqueantes"]))

    def test_sem_unidade_reprova(self):
        corpo = "\n".join(l for l in CORPO_VALIDO.splitlines() if "IFCSIUNIT" not in l) + "\n"
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertTrue(any("Unidade de comprimento" in b for b in rel["bloqueantes"]))

    def test_unidade_em_pes_reprova(self):
        corpo = CORPO_VALIDO.replace(".METRE.", ".FOOT.")
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertTrue(any("inesperada" in b for b in rel["bloqueantes"]))

    def test_sem_pavimentos_reprova(self):
        corpo = "\n".join(l for l in CORPO_VALIDO.splitlines() if "BUILDINGSTOREY" not in l) + "\n"
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertTrue(any("IfcBuildingStorey" in b for b in rel["bloqueantes"]))

    def test_dois_projetos_reprova(self):
        corpo = CORPO_VALIDO + "#21=IFCPROJECT('7YvctVUKr0kugbFTf53O9L',$,'X',$,$,$,$,$,$);\n"
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertTrue(any("IfcProject" in b for b in rel["bloqueantes"]))

    def test_origem_nao_acca_gera_alerta_nao_bloqueio(self):
        corpo = CORPO_VALIDO.replace("'Edificius'", "'OutroCAD'").replace("ACCA software", "Outra")
        rel = vif.avaliar(self._arquivo(montar(origem="OutroCAD", corpo=corpo)))
        self.assertEqual(rel["situacao"], "APROVADO")
        self.assertFalse(rel["origem_acca"])
        self.assertTrue(any("ACCA" in a for a in rel["alertas"]))

    def test_sem_cabecalho_iso_reprova(self):
        rel = vif.avaliar(self._arquivo(montar().replace("ISO-10303-21;\n", "", 1)))
        self.assertTrue(any("ISO-10303-21" in b for b in rel["bloqueantes"]))

    def test_extensao_ifczip_reprova_sem_ler(self):
        p = self.dir / "modelo.ifczip"
        p.write_bytes(b"PK\x03\x04")
        rel = vif.avaliar(p)
        self.assertEqual(rel["situacao"], "REPROVADO")

    def test_entidade_multilinha_e_texto_com_apostrofo(self):
        corpo = CORPO_VALIDO + "#70=IFCSLAB('8YvctVUKr0kugbFTf53O9L',$,'Laje d''agua',\n$,$,$,$,$,$);\n"
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertEqual(rel["classes_construtivas"]["IFCSLAB"], 1)

    def test_cli_json_e_codigos_de_saida(self):
        ok = self._arquivo(montar(), "ok.ifc")
        ruim = self._arquivo(montar(esquema="XYZ"), "ruim.ifc")
        saida = self.dir / "rel.json"
        self.assertEqual(vif.main([str(ok), "--json", str(saida)]), 0)
        self.assertEqual(json.loads(saida.read_text(encoding="utf-8"))["situacao_geral"], "APROVADO")
        self.assertEqual(vif.main([str(ok), str(ruim)]), 1)
        self.assertEqual(vif.main([str(self.dir / "inexistente.ifc")]), 2)


if __name__ == "__main__":
    unittest.main()
