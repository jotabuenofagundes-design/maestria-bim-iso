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

import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("clash_detection_3d", Path(__file__).resolve().parents[1] / "03-scripts-bim-clash" / "clash_detection_3d.py")
MOTOR = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(MOTOR)

CORPO_VALIDO = """#1=IFCORGANIZATION($,'ACCA software',$,$,$);
#2=IFCAPPLICATION(#1,'9.0','Edificius','Edificius');
#10=IFCSIUNIT(*,.LENGTHUNIT.,{prefixo},.METRE.);
#11=IFCUNITASSIGNMENT((#10));
#20=IFCPROJECT('0YvctVUKr0kugbFTf53O9L',$,'SLMB',$,$,$,$,$,#11);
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
        self.assertEqual(rel["unidade_comprimento"], {"tipo": "IFCSIUNIT", "prefixo": "MILLI", "nome": "METRE"})
        self.assertEqual(rel["classes_construtivas"]["IFCOPENINGELEMENT"], 1)
        self.assertEqual(len(rel["sha256"]), 64)

    def test_metro_sem_prefixo_sem_alerta_de_unidade(self):
        rel = vif.avaliar(self._arquivo(montar(prefixo="$")))
        self.assertEqual(rel["unidade_comprimento"], {"tipo": "IFCSIUNIT", "prefixo": "", "nome": "METRE"})
        self.assertFalse(any("Unidade" in a for a in rel["alertas"]))

    def test_esquema_desconhecido_reprova(self):
        rel = vif.avaliar(self._arquivo(montar(esquema="IFC1X0")))
        self.assertEqual(rel["situacao"], "REPROVADO")
        self.assertTrue(any("Esquema" in b for b in rel["bloqueantes"]))

    def test_sem_unidade_reprova(self):
        corpo = "\n".join(l for l in CORPO_VALIDO.splitlines() if "IFCSIUNIT" not in l) + "\n"
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertTrue(any("unidade de comprimento" in b.lower() for b in rel["bloqueantes"]))

    def test_unidade_em_pes_reprova(self):
        corpo = CORPO_VALIDO.replace(".METRE.", ".FOOT.")
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertTrue(any("não suportada" in b for b in rel["bloqueantes"]))

    def test_sem_pavimentos_reprova(self):
        corpo = "\n".join(l for l in CORPO_VALIDO.splitlines() if "BUILDINGSTOREY" not in l) + "\n"
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertTrue(any("IfcBuildingStorey" in b for b in rel["bloqueantes"]))

    def test_dois_projetos_reprova(self):
        corpo = CORPO_VALIDO + "#21=IFCPROJECT('7YvctVUKr0kugbFTf53O9L',$,'X',$,$,$,$,$,#11);\n"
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

    # --- Casos levantados na revisão do pull request ---------------------------------
    def test_entidade_com_tipo_em_outra_linha(self):
        corpo = CORPO_VALIDO.replace("#20=IFCPROJECT(", "#20=\nIFCPROJECT(").replace(
            "#10=IFCSIUNIT(*,.LENGTHUNIT.,", "#10=IFCSIUNIT(*,\n.LENGTHUNIT.,\n")
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertEqual(rel["situacao"], "APROVADO", rel["bloqueantes"])
        self.assertEqual(rel["estrutura_espacial"]["IFCPROJECT"], 1)
        self.assertEqual(rel["unidade_comprimento"]["nome"], "METRE")

    def test_unidade_em_pes_com_base_si_metro_reprova(self):
        # A IfcSIUnit em metro aparece antes, mas é só a base de conversão do pé.
        corpo = CORPO_VALIDO.replace("#11=IFCUNITASSIGNMENT((#10));", (
            "#12=IFCDIMENSIONALEXPONENTS(1,0,0,0,0,0,0);\n"
            "#13=IFCMEASUREWITHUNIT(IFCLENGTHMEASURE(0.3048),#10);\n"
            "#14=IFCCONVERSIONBASEDUNIT(#12,.LENGTHUNIT.,'FOOT',#13);\n"
            "#11=IFCUNITASSIGNMENT((#14));"))
        rel = vif.avaliar(self._arquivo(montar(prefixo="$", corpo=corpo)))
        self.assertEqual(rel["situacao"], "REPROVADO")
        self.assertEqual(rel["unidade_comprimento"]["nome"], "FOOT")

    def test_unidade_de_propriedade_nao_e_a_do_projeto(self):
        # Uma IfcSIUnit de comprimento solta (de propriedade) vem antes da unidade do projeto.
        corpo = CORPO_VALIDO.replace("#10=IFCSIUNIT(*,.LENGTHUNIT.,{prefixo},.METRE.);", (
            "#9=IFCSIUNIT(*,.LENGTHUNIT.,.KILO.,.METRE.);\n"
            "#10=IFCSIUNIT(*,.LENGTHUNIT.,{prefixo},.METRE.);"))
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertEqual(rel["unidade_comprimento"]["prefixo"], "MILLI")
        self.assertEqual(rel["situacao"], "APROVADO", rel["bloqueantes"])

    def test_projeto_sem_units_in_context_reprova(self):
        corpo = CORPO_VALIDO.replace("$,$,$,#11);", "$,$,$,$);", 1)
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertTrue(any("UnitsInContext" in b for b in rel["bloqueantes"]))

    def test_file_name_com_varios_autores(self):
        texto = montar().replace("('RT'),('UEG')", "('Autor A','Autor B','Autor C'),('UEG','GEINFRA')")
        rel = vif.avaliar(self._arquivo(texto))
        self.assertEqual(rel["sistema_origem"], "Edificius")

    def test_ponto_e_virgula_em_texto_e_comentario(self):
        corpo = ("/* comentário; com ponto e vírgula; e 'aspas' */\n"
                 + CORPO_VALIDO.replace("'Parede'", "'Parede; tipo A'"))
        rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        self.assertEqual(rel["situacao"], "APROVADO", rel["bloqueantes"])
        self.assertEqual(rel["classes_construtivas"]["IFCWALL"], 1)

    def test_registros_atravessando_blocos_de_leitura(self):
        original = vif.TAMANHO_BLOCO
        try:
            vif.TAMANHO_BLOCO = 7  # força fronteiras em todo lugar, inclusive em '/*' e "''"
            corpo = "/* x; y */\n" + CORPO_VALIDO.replace("'Parede'", "'Parede d''agua; A'")
            rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
        finally:
            vif.TAMANHO_BLOCO = original
        self.assertEqual(rel["situacao"], "APROVADO", rel["bloqueantes"])
        self.assertEqual(rel["sha256"], vif.avaliar(self._arquivo(montar(corpo=corpo), "b.ifc"))["sha256"])

    def test_json_nao_sobrescreve_entrada(self):
        ifc = self._arquivo(montar(), "ok.ifc")
        antes = ifc.read_bytes()
        self.assertEqual(vif.main([str(ifc), "--json", str(ifc)]), 2)
        link = self.dir / "atalho.json"
        link.symlink_to(ifc)
        self.assertEqual(vif.main([str(ifc), "--json", str(link)]), 2)
        self.assertEqual(ifc.read_bytes(), antes)

    def test_falha_ao_gravar_json_retorna_2(self):
        ifc = self._arquivo(montar(), "ok.ifc")
        self.assertEqual(vif.main([str(ifc), "--json", str(self.dir / "nao" / "existe" / "r.json")]), 2)

    def test_nome_edificius_sem_fabricante_acca_nao_e_acca(self):
        # Caso real: IFC gerado por script Python com aplicação chamada "..._Edificius".
        corpo = CORPO_VALIDO.replace("'ACCA software'", "'UEG - Gerencia de Infraestrutura'").replace(
            "'Edificius','Edificius'", "'SLMB_R06_OpenBIM_Edificius','SLMB_R06'")
        rel = vif.avaliar(self._arquivo(montar(origem="Python OpenBIM IFC2X3", corpo=corpo)))
        self.assertFalse(rel["origem_acca"])
        self.assertTrue(any("não foi exportado" in a for a in rel["alertas"]))
        self.assertEqual(rel["aplicacoes"][0]["fabricante"], "UEG - Gerencia de Infraestrutura")

    def test_fabricante_acca_declarado(self):
        rel = vif.avaliar(self._arquivo(montar(origem="OutroCAD")))
        self.assertTrue(rel["origem_acca"])  # fabricante da IfcApplication é 'ACCA software'

    def test_arquivo_truncado_reprova(self):
        completo = montar()
        for corte, motivo in (
            (completo.replace("ENDSEC;\nEND-ISO-10303-21;\n", ""), "sem encerramento"),
            (completo[: completo.index("#62=")] + "#62=IFCOPENINGELEMENT('6Yv", "meio do registro"),
            (completo.replace("END-ISO-10303-21;\n", "#99=IFCWALL('abc"), "texto aberto"),
            (completo + "/* comentário sem fim", "comentário aberto"),
        ):
            with self.subTest(motivo=motivo):
                rel = vif.avaliar(self._arquivo(corte))
                self.assertEqual(rel["situacao"], "REPROVADO", motivo)

    def test_varias_secoes_data_aceitas(self):
        texto = montar().replace("ENDSEC;\nEND-ISO-10303-21;", "ENDSEC;\nDATA;\n#900=IFCWALL('9Yv',$,'P2',$,'ARQ',$,$,$);\nENDSEC;\nEND-ISO-10303-21;")
        self.assertEqual(vif.avaliar(self._arquivo(texto))["situacao"], "APROVADO")

    # Geometria IfcFacetedBrep mínima (um triângulo) na sintaxe exata que o motor lê.
    GEOM = (
        "#70=IFCCARTESIANPOINT((0.,0.,0.));\n#71=IFCCARTESIANPOINT((1000.,0.,0.));\n"
        "#72=IFCCARTESIANPOINT((0.,1000.,1000.));\n#73=IFCPOLYLOOP((#70,#71,#72));\n"
        "#74=IFCFACEOUTERBOUND(#73,.T.);\n#75=IFCFACE((#74));\n#76=IFCCLOSEDSHELL((#75));\n"
        "#77=IFCFACETEDBREP(#76);\n#78=IFCSHAPEREPRESENTATION($,'Body','Brep',(#77));\n"
        "#79=IFCPRODUCTDEFINITIONSHAPE($,$,(#78));\n"
    )

    def _corpo_motor(self, parede="'ARQ'", pilar="'EST'"):
        corpo = CORPO_VALIDO.replace("'Parede',$,$,$,$", f"'Parede',$,{parede},$,#79")
        corpo = corpo.replace("'Pilar',$,$,$,$", f"'Pilar',$,{pilar},$,#79")
        return corpo + self.GEOM

    def _motor_le(self, caminho):
        return len(MOTOR.parse_ifc_model(caminho)[0])

    def test_compatibilidade_motor_clash(self):
        rel = vif.avaliar(self._arquivo(montar()))
        self.assertFalse(rel["compativel_motor_clash"])  # sem geometria no fixture básico
        caminho = self._arquivo(montar(corpo=self._corpo_motor()))
        rel = vif.avaliar(caminho)
        self.assertTrue(rel["compativel_motor_clash"], rel["alertas"])
        self.assertEqual(rel["elementos_lidos_motor"], {"IFCWALL": 1, "IFCCOLUMN": 1})
        self.assertEqual(self._motor_le(caminho), 2)
        # Uma extrusão solta no arquivo só gera alerta: os elementos continuam lidos.
        rel = vif.avaliar(self._arquivo(montar(corpo=self._corpo_motor() + "#82=IFCEXTRUDEDAREASOLID(#1,#2,#3,1.);\n")))
        self.assertTrue(rel["compativel_motor_clash"], rel["alertas"])

    # Cadeias de ObjectPlacement: identidade, deslocada e girada.
    LOCACAO = (
        "#60=IFCCARTESIANPOINT((0.,0.,0.));\n#61=IFCDIRECTION((0.,0.,1.));\n"
        "#62=IFCDIRECTION((1.,0.,0.));\n#63=IFCAXIS2PLACEMENT3D(#60,#61,#62);\n"
        "#64=IFCLOCALPLACEMENT($,#63);\n"
        "#65=IFCCARTESIANPOINT((5000.,0.,0.));\n#66=IFCAXIS2PLACEMENT3D(#65,#61,#62);\n"
        "#67=IFCLOCALPLACEMENT(#64,#66);\n"
        "#68=IFCDIRECTION((0.,1.,0.));\n#69=IFCAXIS2PLACEMENT3D(#60,#68,#62);\n"
        "#80=IFCLOCALPLACEMENT(#64,#69);\n"
    )

    def test_locacao_nao_identidade_invalida_o_clash(self):
        """O motor não aplica ObjectPlacement: BREP em coordenadas locais daria posição errada."""
        base = self._corpo_motor() + self.LOCACAO
        # Cadeia identidade (ponto na origem, eixos Z e X canônicos): continua compatível.
        rel = vif.avaliar(self._arquivo(montar(corpo=base.replace("'Parede',$,'ARQ',$,#79",
                                                                  "'Parede',$,'ARQ',#64,#79"))))
        self.assertTrue(rel["compativel_motor_clash"], rel["alertas"])
        self.assertEqual(rel["locacao_nao_identidade"], {})
        for rotulo, loc in (("deslocada", "#67"), ("girada", "#80")):
            with self.subTest(rotulo=rotulo):
                corpo = base.replace("'Parede',$,'ARQ',$,#79", f"'Parede',$,'ARQ',{loc},#79")
                rel = vif.avaliar(self._arquivo(montar(corpo=corpo)))
                self.assertEqual(rel["locacao_nao_identidade"], {"IFCWALL": 1})
                self.assertFalse(rel["compativel_motor_clash"])
                self.assertTrue(any("ObjectPlacement" in a for a in rel["alertas"]))

    def test_registro_malformado_reprova_sem_interromper_o_lote(self):
        """#10=IFCWALL('c')); não pode derrubar a execução com traceback."""
        bom = self._arquivo(montar(corpo=self._corpo_motor()))
        ruim = self._arquivo(montar(corpo=CORPO_VALIDO + "#910=IFCPROJECT('c'));\n"), nome="ruim.ifc")
        rel = vif.avaliar(ruim)
        self.assertEqual(rel["situacao"], "REPROVADO")
        self.assertTrue(any("malformado" in b for b in rel["bloqueantes"]), rel["bloqueantes"])
        destino = self.dir / "lote.json"
        self.assertEqual(vif.main([str(ruim), str(bom), "--json", str(destino)]), 1)
        dados = json.loads(destino.read_text(encoding="utf-8"))
        self.assertEqual([a["situacao"] for a in dados["arquivos"]], ["REPROVADO", "APROVADO"])

    def test_concorda_com_o_motor_nos_casos_que_ele_descarta(self):
        casos = {
            "espacos na sintaxe": self._corpo_motor().replace("#77=IFCFACETEDBREP(#76);", "#77 = IFCFACETEDBREP(#76);"),
            "Body e Axis na mesma forma": self._corpo_motor().replace(
                "#79=IFCPRODUCTDEFINITIONSHAPE($,$,(#78));", "#79=IFCPRODUCTDEFINITIONSHAPE($,$,(#78,#78));"),
            "IfcWallStandardCase": self._corpo_motor().replace("#60=IFCWALL(", "#60=IFCWALLSTANDARDCASE("),
        }
        for motivo, corpo in casos.items():
            caminho = self._arquivo(montar(corpo=corpo), nome="caso.ifc")
            rel = vif.avaliar(caminho)
            self.assertFalse(rel["compativel_motor_clash"], motivo)
            self.assertLess(self._motor_le(caminho), 2, motivo)  # o motor de fato perde elementos

    def test_disciplina_literal_como_o_motor(self):
        for valor in ("'hid'", "' HID '"):
            caminho = self._arquivo(montar(corpo=self._corpo_motor(parede=valor)), nome="d.ifc")
            rel = vif.avaliar(caminho)
            self.assertFalse(rel["compativel_motor_clash"], valor)
            disc = {e["discipline"] for e in MOTOR.parse_ifc_model(caminho)[0]}
            self.assertEqual(set(rel["disciplinas_object_type"]), disc)

    def test_escala_do_motor_diverge_da_unidade_do_projeto(self):
        # Projeto em metro, mas uma IfcSIUnit avulsa em milímetro: o motor aplica 0,001 a tudo.
        corpo = self._corpo_motor() + "#90=IFCSIUNIT(*,.LENGTHUNIT.,.MILLI.,.METRE.);\n"
        rel = vif.avaliar(self._arquivo(montar(prefixo="$", corpo=corpo)))
        self.assertFalse(rel["compativel_motor_clash"])
        self.assertTrue(any("escala" in a for a in rel["alertas"]))
        rel = vif.avaliar(self._arquivo(montar(prefixo=".MILLI.", corpo=self._corpo_motor()), nome="mm.ifc"))
        self.assertTrue(rel["compativel_motor_clash"], rel["alertas"])

    def test_classes_iguais_as_do_motor(self):
        texto = (Path(__file__).resolve().parents[1] / "03-scripts-bim-clash" / "clash_detection_3d.py").read_text(encoding="utf-8")
        import re as _re
        lista = _re.search(r"#\(\\d\+\)=\(([A-Z|]+)\)", texto).group(1).split("|")
        self.assertEqual(tuple(lista), vif.CLASSES_MOTOR_CLASH)
        self.assertFalse(set(vif.CLASSES_FORA_DO_MOTOR) & set(lista))

    def test_disciplinas_iguais_as_do_motor(self):
        motor = (Path(__file__).resolve().parents[1] / "03-scripts-bim-clash" / "clash_detection_3d.py").read_text(encoding="utf-8")
        import re as _re
        pares = _re.findall(r'\("([A-Z]{3})",\s*"([A-Z]{3})"\)', motor)
        self.assertEqual({d for p in pares for d in p}, vif.DISCIPLINAS_MOTOR_CLASH)

    def test_analisar_parametros(self):
        self.assertEqual(
            vif.analisar_parametros("'a''b',#12,.T.,$,*,(1.5,'x'),IFCLABEL('y')"),
            ["a'b", "#12", ".T.", None, "*", [1.5, "x"], ("IFCLABEL", ["y"])],
        )


if __name__ == "__main__":
    unittest.main()
