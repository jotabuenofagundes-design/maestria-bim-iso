#!/usr/bin/env python3
"""Testes do converter_ifc_motor_clash.py.

A maior parte roda só com a biblioteca padrão: as malhas são sintéticas e o IFC
gerado é lido pelo próprio motor de clash e pelo verificador de IFC do
repositório. O teste de ponta a ponta com IfcOpenShell é pulado se ele não
estiver instalado.
"""
import importlib.util
import json
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent


def _carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nome] = modulo
    spec.loader.exec_module(modulo)
    return modulo


conv = _carregar("converter_ifc_motor_clash", AQUI / "converter_ifc_motor_clash.py")
motor = _carregar("clash_detection_3d", AQUI / "clash_detection_3d.py")
verif = _carregar("verificar_ifc_acca", RAIZ / "08-programas-acca" / "verificar_ifc_acca.py")

try:
    import ifcopenshell  # noqa: F401
    import ifcopenshell.api  # noqa: F401
    TEM_IFCOPENSHELL = True
except ImportError:
    TEM_IFCOPENSHELL = False


GUID_VALIDO = "0aBcDeFgHiJkLmNoPqRsTu"   # 22 caracteres no formato IFC


def cubo(x0, y0, z0, lado=1.0):
    """Malha triangulada de um cubo (8 vértices, 12 triângulos)."""
    x1, y1, z1 = x0 + lado, y0 + lado, z0 + lado
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    t = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
         (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return v, t


def elemento(nome, classe_origem, classe_motor, origem=(0, 0, 0), guid=None, object_type=None,
             lado=1.0, predefinido=None):
    v, t = cubo(*origem, lado=lado)
    return {"guid": guid or uuid.uuid4().hex[:22], "nome": nome, "object_type": object_type,
            "tag": None, "classe_origem": classe_origem, "classe_motor": classe_motor,
            "predefinido": predefinido, "pavimento": "Nivel_00", "elevacao": 0.0,
            "vertices": v, "triangulos": t}


class TestUtilidades(unittest.TestCase):
    def test_guid_tem_22_caracteres_validos_e_e_deterministico(self):
        g = conv.guid_deterministico("a", "b")
        self.assertEqual(len(g), 22)
        self.assertTrue(set(g) <= set(conv.CARACTERES_GUID))
        self.assertEqual(g, conv.guid_deterministico("a", "b"))
        self.assertNotEqual(g, conv.guid_deterministico("a", "c"))
        self.assertIn(g[0], "0123")  # 128 bits: o primeiro dígito só usa 2 bits

    def test_guid_conhecido(self):
        # Vetor de referência do IfcOpenShell: UUID nulo → 22 zeros; máximo → '3' + 21 '$'.
        self.assertEqual(conv.comprimir_guid(uuid.UUID(int=0)), "0" * 22)
        self.assertEqual(conv.comprimir_guid(uuid.UUID(int=2 ** 128 - 1)), "3" + "$" * 21)

    def test_texto_step_codifica_acentos_e_neutraliza_separadores(self):
        self.assertEqual(conv.texto_step(None), "$")
        self.assertEqual(conv.texto_step("Rodapé"), "'Rodap\\X2\\00E9\\X0\\'")
        s = conv.texto_step("a'b;c\\d")
        self.assertNotIn(";", s)
        self.assertEqual(s.count("'"), 2)  # só as aspas delimitadoras
        self.assertIn("\\\\", s)
        self.assertIn("\\X2\\2019\\X0\\", s)

    def test_texto_step_fora_do_plano_basico(self):
        self.assertEqual(conv.texto_step("\U0001F600"), "'\\X2\\D83DDE00\\X0\\'")

    def test_numero_step(self):
        self.assertEqual(conv.numero_step(1.0), "1.")
        self.assertEqual(conv.numero_step(-0.0), "0.")
        self.assertEqual(conv.numero_step(-1e-9), "0.")
        self.assertEqual(conv.numero_step(2.5), "2.5")
        with self.assertRaises(conv.ErroConversao):
            conv.numero_step(float("nan"))

    def test_classe_motor_por_heranca(self):
        def is_a_de(*classes):
            return lambda c: c in classes
        self.assertEqual(conv.classe_motor(is_a_de("IfcPipeSegment", "IfcFlowSegment", "IfcDistributionFlowElement")), "IFCFLOWSEGMENT")
        self.assertEqual(conv.classe_motor(is_a_de("IfcWallStandardCase", "IfcWall")), "IFCWALL")
        self.assertEqual(conv.classe_motor(is_a_de("IfcCurtainWall")), "IFCBUILDINGELEMENTPROXY")
        self.assertEqual(conv.classe_motor(is_a_de("IfcWindow")), "IFCBUILDINGELEMENTPROXY")

    def test_todas_as_classes_do_motor_sao_reconhecidas_pelo_motor(self):
        texto = (AQUI / "clash_detection_3d.py").read_text(encoding="utf-8")
        for classe in set(conv.ATRIBUTOS_EXTRAS) | set(alvo for _, alvo in conv.MAPA_CLASSES):
            self.assertIn(classe + "|", texto.replace(")\\(", "|"), classe)

    def test_disciplinas_do_motor_batem_com_os_pares(self):
        usados = {d for par in motor.HARD_CLASH_PAIRS | motor.CONTACT_INTERFACE_PAIRS for d in par}
        self.assertEqual(usados, set(conv.DISCIPLINAS_MOTOR))


class TestRegras(unittest.TestCase):
    def _arquivo(self, dados):
        d = tempfile.mkdtemp()
        p = Path(d) / "regras.json"
        p.write_text(json.dumps(dados), encoding="utf-8")
        return p

    def test_ordem_de_prioridade(self):
        regras = conv.carregar_regras(self._arquivo({"regras": [
            {"nome_regex": "^HID_", "disciplina": "HID"},
            {"nome_regex": "poste", "disciplina": "ILU", "classes": ["IFCCOLUMN"]},
        ]}))
        e = elemento("HID_TUBO", "IfcBuildingElementProxy", "IFCBUILDINGELEMENTPROXY", object_type="ARQ")
        self.assertEqual(conv.classificar(e, regras, "EST")[0], "HID")
        e = elemento("Poste 1", "IfcBuildingElementProxy", "IFCBUILDINGELEMENTPROXY")
        self.assertEqual(conv.classificar(e, regras, None)[0], "ARQ")  # classe não casa
        e = elemento("Poste 1", "IfcColumn", "IFCCOLUMN")
        self.assertEqual(conv.classificar(e, regras, None)[0], "ILU")
        e = elemento("X", "IfcWall", "IFCWALL", object_type="pav")
        self.assertEqual(conv.classificar(e, regras, "EST"), ("PAV", "ObjectType de origem"))
        e = elemento("X", "IfcWall", "IFCWALL", object_type="P1_40X40")
        self.assertEqual(conv.classificar(e, regras, "EST"), ("EST", "disciplina do arquivo"))
        self.assertEqual(conv.classificar(e, regras, None), ("ARQ", "padrão da classe IfcWall"))

    def test_object_type_preserva_as_disciplinas_extras(self):
        """ELE e GEN valem no ObjectType: um eletroduto não pode cair no padrão hidráulico."""
        for codigo in conv.DISCIPLINAS_EXTRAS:
            e = elemento("Eletroduto", "IfcCableSegment", "IFCFLOWSEGMENT", object_type=codigo)
            self.assertEqual(conv.classificar(e, [], None), (codigo, "ObjectType de origem"))

    def test_instalacao_nao_hidraulica_nao_vira_hid(self):
        casos = {
            "IfcPipeSegment": "HID", "IfcValve": "HID", "IfcSanitaryTerminal": "HID",
            "IfcCableSegment": "ELE", "IfcCableCarrierSegment": "ELE", "IfcJunctionBox": "ELE",
            "IfcLightFixture": "ILU",
            "IfcDuctSegment": "GEN", "IfcAirTerminal": "GEN", "IfcDistributionFlowElement": "GEN",
        }
        for classe, esperado in casos.items():
            e = elemento("X", classe, "IFCFLOWSEGMENT")
            self.assertEqual(conv.classificar(e, [], None)[0], esperado, classe)

    def test_laje_ambigua_exige_classificacao_explicita(self):
        """Laje sem PredefinedType não pode ser presumida como pavimentação."""
        e = elemento("Laje", "IfcSlab", "IFCSLAB")
        disc, motivo = conv.classificar(e, [], None)
        self.assertEqual(disc, conv.DISCIPLINA_AMBIGUA)
        self.assertIn(conv.MOTIVO_AMBIGUO, motivo)
        self.assertEqual(conv.classificar(
            elemento("Laje", "IfcSlab", "IFCSLAB", predefinido="FLOOR"), [], None)[0], "EST")
        self.assertEqual(conv.classificar(
            elemento("Laje", "IfcSlab", "IFCSLAB"), [], "PAV")[0], "PAV")

    def test_regras_invalidas(self):
        for dados in ({"x": []}, {"regras": [{"nome_regex": "a"}]},
                      {"regras": [{"disciplina": "XYZ"}]},
                      {"regras": [{"disciplina": "ARQ", "nome_regex": "("}]},
                      {"regras": [{"disciplina": "ARQ", "classes": "IFCWALL"}]}):
            with self.assertRaises(conv.ErroConversao, msg=dados):
                conv.carregar_regras(self._arquivo(dados))
        with self.assertRaises(conv.ErroConversao):
            conv.carregar_regras(Path(tempfile.mkdtemp()) / "inexistente.json")

    def test_regras_do_slmb_sao_validas(self):
        regras = conv.carregar_regras(AQUI / "regras_disciplina_slmb.json")
        self.assertGreater(len(regras), 5)
        casos = {
            "HID_R04_TUBO_R23-01_DN300": "HID", "Passagem de água t3": "HID",
            "PO-12 | poste_led": "ILU", "Bloco M12": "FUN", "Estaca M3": "FUN",
            "Pilar M4": "EST", "Gradil t2 [1-2]": "CER", "Mureta t1 [1-2]": "ARQ",
            "R08_REV04_CBUQ_EXCLUSIVO": "PAV",
        }
        for nome, esperado in casos.items():
            e = elemento(nome, "IfcBuildingElementProxy", "IFCBUILDINGELEMENTPROXY")
            self.assertEqual(conv.classificar(e, regras, None)[0], esperado, nome)


class TestDeduplicacao(unittest.TestCase):
    def test_mesmo_guid_em_arquivos_diferentes(self):
        a = dict(elemento("P1", "IfcColumn", "IFCCOLUMN", guid=GUID_VALIDO), arquivo="est.ifc")
        b = dict(elemento("P1", "IfcColumn", "IFCCOLUMN", guid=GUID_VALIDO, origem=(9, 9, 9)), arquivo="arq.ifc")
        # GlobalId fora do formato IFC não serve de prova de identidade.
        c = dict(elemento("P1", "IfcColumn", "IFCCOLUMN", guid="G1", origem=(20, 0, 0)), arquivo="est.ifc")
        d = dict(elemento("P1", "IfcColumn", "IFCCOLUMN", guid="G1", origem=(30, 0, 0)), arquivo="arq.ifc")
        self.assertEqual(len(conv.deduplicar([c, d])[0]), 2)
        mantidos, removidos, suspeitos = conv.deduplicar([a, b])
        self.assertEqual([m["arquivo"] for m in mantidos], ["est.ifc"])
        self.assertEqual(removidos[0]["mantido_arquivo"], "est.ifc")
        self.assertEqual(suspeitos, [])

    def test_mesma_caixa_e_classe_em_arquivos_diferentes(self):
        a = dict(elemento("P1", "IfcColumn", "IFCCOLUMN"), arquivo="est.ifc")
        b = dict(elemento("Pilar", "IfcColumn", "IFCCOLUMN", origem=(0.003, 0, 0)), arquivo="arq.ifc")
        c = dict(elemento("Viga", "IfcBeam", "IFCBEAM"), arquivo="arq.ifc")  # outra classe
        mantidos, removidos, suspeitos = conv.deduplicar([a, b, c])
        self.assertEqual(len(mantidos), 2)
        self.assertEqual(len(removidos), 1)
        self.assertEqual(suspeitos, [])

    def test_mesma_caixa_com_malha_diferente_nao_e_duplicata(self):
        """Caixa igual não prova que é o mesmo elemento: descartar apagaria um conflito real."""
        a = dict(elemento("Parede", "IfcWall", "IFCWALL", lado=1.0), arquivo="arq.ifc",
                 disciplina="ARQ")
        b = dict(elemento("Tubo na mesma caixa", "IfcPipeSegment", "IFCWALL", lado=1.0),
                 arquivo="hid.ifc", disciplina="HID")
        b["vertices"] = b["vertices"] + [(0.5, 0.5, 0.5)]   # malha diferente, mesma caixa
        mantidos, removidos, suspeitos = conv.deduplicar([a, b])
        self.assertEqual(len(mantidos), 2)
        self.assertEqual(removidos, [])
        self.assertEqual(len(suspeitos), 1)
        self.assertIn("mantidos", suspeitos[0]["motivo"])

    def test_mesma_caixa_e_malha_com_disciplinas_diferentes_nao_e_duplicata(self):
        a = dict(elemento("Peça", "IfcColumn", "IFCCOLUMN"), arquivo="est.ifc", disciplina="EST")
        b = dict(elemento("Peça", "IfcColumn", "IFCCOLUMN"), arquivo="arq.ifc", disciplina="ARQ")
        mantidos, removidos, suspeitos = conv.deduplicar([a, b])
        self.assertEqual(len(mantidos), 2)
        self.assertEqual(len(suspeitos), 1)

    def test_repetidos_no_mesmo_arquivo_sao_mantidos(self):
        a = dict(elemento("A", "IfcWall", "IFCWALL"), arquivo="arq.ifc")
        b = dict(elemento("B", "IfcWall", "IFCWALL"), arquivo="arq.ifc")
        self.assertEqual(len(conv.deduplicar([a, b])[0]), 2)


class TestConversaoLidaPeloMotor(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def _converter(self, por_arquivo, regras=(), disciplinas=None):
        texto, rel = conv.converter(por_arquivo, list(regras), disciplinas or {}, "TESTE")
        caminho = self.dir / "saida.ifc"
        caminho.write_text(texto, encoding="ascii")
        return caminho, rel

    def test_motor_le_todos_os_elementos_com_caixa_e_disciplina(self):
        caminho, rel = self._converter([
            ("arq.ifc", [elemento("Mureta; t1 'A'", "IfcWallStandardCase", "IFCWALL", origem=(0, 0, 0)),
                         elemento("Rodapé", "IfcWall", "IFCWALL", origem=(5, 5, 0))]),
            ("hid.ifc", [elemento("Tubo", "IfcPipeSegment", "IFCFLOWSEGMENT", origem=(0.5, 0.5, 0.5))]),
        ])
        elementos, vazios, unidade = motor.parse_ifc_model(caminho)
        self.assertEqual(len(elementos), 3)
        self.assertEqual(rel["elementos_convertidos"], 3)
        self.assertEqual(sorted(e["discipline"] for e in elementos), ["ARQ", "ARQ", "HID"])
        tubo = next(e for e in elementos if e["discipline"] == "HID")
        self.assertEqual(tubo["bbox_m"], [0.5, 0.5, 0.5, 1.5, 1.5, 1.5])
        self.assertEqual(tubo["ifc_class"], "IFCFLOWSEGMENT")
        criticos, luvas, contatos = motor.detect_clashes(elementos, vazios)
        self.assertEqual(len(criticos), 1)
        self.assertEqual(criticos[0]["pair"], "ARQ x HID")

    def test_verificador_aprova_e_declara_compatibilidade(self):
        caminho, _ = self._converter([("est.ifc", [
            elemento("P1", "IfcColumn", "IFCCOLUMN"),
            elemento("B1", "IfcFooting", "IFCFOOTING", origem=(0, 0, -1)),
            elemento("E1", "IfcPile", "IFCPILE", origem=(0, 0, -2)),
            elemento("L1", "IfcSlab", "IFCSLAB", origem=(3, 0, 0), predefinido="FLOOR"),
            elemento("G1", "IfcRailing", "IFCRAILING", origem=(6, 0, 0)),
            elemento("D1", "IfcDoor", "IFCDOOR", origem=(9, 0, 0)),
            elemento("M1", "IfcMember", "IFCMEMBER", origem=(12, 0, 0)),
            elemento("V1", "IfcBeam", "IFCBEAM", origem=(15, 0, 0)),
            elemento("X1", "IfcWindow", "IFCBUILDINGELEMENTPROXY", origem=(18, 0, 0)),
        ])])
        r = verif.avaliar(caminho)
        self.assertEqual(r["situacao"], "APROVADO", r.get("bloqueios"))
        self.assertTrue(r["compativel_motor_clash"])
        self.assertEqual(r["esquema"], "IFC2X3")
        self.assertEqual(len(motor.parse_ifc_model(caminho)[0]), 9)

    def test_saida_e_reprodutivel_exceto_data(self):
        dados = [("a.ifc", [elemento("A", "IfcWall", "IFCWALL", guid="G")])]
        t1 = conv.converter(dados, [], {}, "T")[0].splitlines()
        t2 = conv.converter(dados, [], {}, "T")[0].splitlines()
        self.assertEqual([l for l in t1 if not l.startswith("FILE_NAME")],
                         [l for l in t2 if not l.startswith("FILE_NAME")])

    def test_uma_entidade_por_linha_sem_espacos_fora_de_textos(self):
        caminho, _ = self._converter([("a.ifc", [elemento("Nome com espaço", "IfcWall", "IFCWALL")])])
        import re
        for linha in caminho.read_text(encoding="ascii").splitlines():
            if linha.startswith("#"):
                self.assertTrue(linha.endswith(";"), linha)
                self.assertNotIn(" ", re.sub(r"'[^']*'", "''", linha), linha)

    def test_triangulos_degenerados_e_elemento_sem_faces(self):
        e = elemento("Degenerado", "IfcWall", "IFCWALL", lado=1e-8)
        bom = elemento("Bom", "IfcWall", "IFCWALL", origem=(3, 0, 0))
        caminho, rel = self._converter([("a.ifc", [e, bom])])
        self.assertEqual(rel["elementos_convertidos"], 1)
        self.assertEqual(rel["descartados"][0]["nome"], "Degenerado")
        self.assertEqual(len(motor.parse_ifc_model(caminho)[0]), 1)

    def test_globalid_de_origem_e_mantido_e_sem_repeticao(self):
        bom = elemento("A", "IfcWall", "IFCWALL", guid="2o7ImcaW12fO8WnxMUsOO8")
        ruim = elemento("B", "IfcWall", "IFCWALL", guid="curto", origem=(3, 0, 0))
        repetido = elemento("C", "IfcWall", "IFCWALL", guid="2o7ImcaW12fO8WnxMUsOO8", origem=(6, 0, 0))
        caminho, _ = self._converter([("a.ifc", [bom, ruim, repetido])])
        import re
        guids = re.findall(r"=IFCWALL\('([^']+)'", caminho.read_text(encoding="ascii"))
        self.assertEqual(guids[0], "2o7ImcaW12fO8WnxMUsOO8")
        self.assertEqual(len(set(guids)), 3)
        self.assertTrue(all(conv.RE_GUID.match(g) for g in guids))

    def test_pavimentos_sao_preservados(self):
        a = elemento("A", "IfcWall", "IFCWALL")
        b = dict(elemento("B", "IfcWall", "IFCWALL", origem=(0, 0, 3)), pavimento="Pav 1", elevacao=3.0)
        caminho, rel = self._converter([("a.ifc", [a, b])])
        self.assertEqual(rel["pavimentos"], ["Nivel_00", "Pav 1"])
        texto = caminho.read_text(encoding="ascii")
        self.assertEqual(texto.count("=IFCBUILDINGSTOREY("), 2)
        self.assertEqual(texto.count("=IFCRELCONTAINEDINSPATIALSTRUCTURE("), 2)


class TestLinhaDeComando(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.entrada = self.dir / "modelo.ifc"
        self.entrada.write_text("ISO-10303-21;\n", encoding="ascii")

    def test_saida_igual_a_entrada_e_recusada(self):
        self.assertEqual(conv.main([str(self.entrada), "--saida", str(self.entrada)]), 2)
        self.assertEqual(self.entrada.read_text(encoding="ascii"), "ISO-10303-21;\n")

    def test_relatorio_igual_a_entrada_e_recusado(self):
        self.assertEqual(conv.main([str(self.entrada), "--saida", str(self.dir / "s.ifc"),
                                    "--relatorio", str(self.entrada)]), 2)

    def test_entrada_inexistente(self):
        self.assertEqual(conv.main([str(self.dir / "nao.ifc"), "--saida", str(self.dir / "s.ifc")]), 2)

    def test_disciplina_arquivo_invalida(self):
        self.assertEqual(conv.main([str(self.entrada), "--saida", str(self.dir / "s.ifc"),
                                    "--disciplina-arquivo", "modelo.ifc=XYZ"]), 2)

    def test_entradas_com_mesmo_nome(self):
        outra = self.dir / "sub"
        outra.mkdir()
        (outra / "modelo.ifc").write_text("x", encoding="ascii")
        self.assertEqual(conv.main([str(self.entrada), str(outra / "modelo.ifc"),
                                    "--saida", str(self.dir / "s.ifc")]), 2)


@unittest.skipUnless(TEM_IFCOPENSHELL, "IfcOpenShell não instalado")
class TestPontaAPontaIfcOpenShell(unittest.TestCase):
    """Cria um IFC4 com sólidos extrudados e locações relativas e converte."""

    def _modelo(self, caminho):
        import ifcopenshell.api as api
        f = api.run("project.create_file", version="IFC4")
        proj = api.run("root.create_entity", f, ifc_class="IfcProject", name="P")
        mm = api.run("unit.add_si_unit", f, unit_type="LENGTHUNIT", prefix="MILLI")
        api.run("unit.assign_unit", f, units=[mm])
        ctx = api.run("context.add_context", f, context_type="Model")
        corpo = api.run("context.add_context", f, context_type="Model", context_identifier="Body",
                        target_view="MODEL_VIEW", parent=ctx)
        site = api.run("root.create_entity", f, ifc_class="IfcSite", name="S")
        edif = api.run("root.create_entity", f, ifc_class="IfcBuilding", name="B")
        pav = api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Terreo")
        api.run("aggregate.assign_object", f, products=[site], relating_object=proj)
        api.run("aggregate.assign_object", f, products=[edif], relating_object=site)
        api.run("aggregate.assign_object", f, products=[pav], relating_object=edif)
        import numpy
        for nome, classe, x in (("Pilar M1", "IfcColumn", 10.0), ("HID_TUBO_1", "IfcBuildingElementProxy", 10.1)):
            el = api.run("root.create_entity", f, ifc_class=classe, name=nome)
            matriz = numpy.eye(4)
            matriz[0, 3] = x  # API em metros; o arquivo grava em mm e o conversor devolve metros
            api.run("geometry.edit_object_placement", f, product=el, matrix=matriz)
            rep = api.run("geometry.add_wall_representation", f, context=corpo, length=0.4, height=3.0, thickness=0.4)
            api.run("geometry.assign_representation", f, product=el, representation=rep)
            api.run("spatial.assign_container", f, products=[el], relating_structure=pav)
        f.write(str(caminho))

    def test_converte_extrudado_em_mm_para_brep_em_metros(self):
        d = Path(tempfile.mkdtemp())
        origem, saida, rel = d / "origem.ifc", d / "saida.ifc", d / "rel.json"
        self._modelo(origem)
        codigo = conv.main([str(origem), "--saida", str(saida), "--relatorio", str(rel),
                            "--regras", str(AQUI / "regras_disciplina_slmb.json")])
        self.assertEqual(codigo, 0)
        elementos, vazios, _ = motor.parse_ifc_model(saida)
        por_nome = {e["name"]: e for e in elementos}
        self.assertEqual(set(por_nome), {"Pilar M1", "HID_TUBO_1"})
        self.assertEqual(por_nome["Pilar M1"]["discipline"], "EST")
        self.assertEqual(por_nome["HID_TUBO_1"]["discipline"], "HID")
        caixa = por_nome["Pilar M1"]["bbox_m"]
        self.assertAlmostEqual(caixa[0], 10.0, places=3)
        self.assertAlmostEqual(caixa[3] - caixa[0], 0.4, places=3)
        self.assertAlmostEqual(caixa[5] - caixa[2], 3.0, places=3)
        criticos, _, _ = motor.detect_clashes(elementos, vazios)
        self.assertEqual(len(criticos), 1)  # pilar 0,40 m × tubo deslocado 0,10 m
        relatorio = json.loads(rel.read_text(encoding="utf-8"))
        self.assertEqual(relatorio["pavimentos"], ["Terreo"])
        self.assertEqual(verif.avaliar(saida)["situacao"], "APROVADO")


if __name__ == "__main__":
    unittest.main()
