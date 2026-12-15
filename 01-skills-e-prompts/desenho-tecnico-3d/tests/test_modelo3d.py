import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN_DIR = os.path.join(SKILL_DIR, "bin")
SCRIPT_PATH = os.path.join(BIN_DIR, "modelo3d.py")
EXEMPLO_STL = os.path.join(SKILL_DIR, "exemplo", "viga-apoio.stl")
SKILL_MD = os.path.join(SKILL_DIR, "SKILL.md")

sys.path.insert(0, BIN_DIR)
import modelo3d  # noqa: E402


def _cubo_triangulos(ox=0.0, oy=0.0, oz=0.0, lx=1.0, ly=1.0, lz=1.0, omitir_ultimo=False):
    pts = [
        (ox, oy, oz),
        (ox + lx, oy, oz),
        (ox + lx, oy + ly, oz),
        (ox, oy + ly, oz),
        (ox, oy, oz + lz),
        (ox + lx, oy, oz + lz),
        (ox + lx, oy + ly, oz + lz),
        (ox, oy + ly, oz + lz),
    ]
    faces = [
        (0, 3, 2, 1),  # z min
        (4, 5, 6, 7),  # z max
        (0, 1, 5, 4),  # y min
        (2, 3, 7, 6),  # y max
        (1, 2, 6, 5),  # x max
        (3, 0, 4, 7),  # x min
    ]
    if omitir_ultimo:
        faces = faces[:-1]
    tris = []
    for a, b, c, d in faces:
        tris.append((pts[a], pts[b], pts[c]))
        tris.append((pts[a], pts[c], pts[d]))
    return tris


class TestModelo3D(unittest.TestCase):
    def test_exemplo_viga_stl_binario(self):
        tri = modelo3d.ler_malha(EXEMPLO_STL)
        stats = modelo3d.estatisticas(tri, unidade="m")
        self.assertEqual(stats["triangulos"], 20)
        self.assertAlmostEqual(stats["volume"], 0.30, places=5)
        self.assertAlmostEqual(stats["area_superficie"], 4.56, places=5)
        self.assertEqual(stats["unidade"], "m")
        self.assertTrue(stats["unidade_declarada"])
        self.assertTrue(stats["integridade"]["malha_fechada"])
        self.assertTrue(stats["integridade"]["orientacao_consistente"])
        self.assertTrue(stats["integridade"]["volume_confiavel"])
        self.assertEqual(stats["alertas"], [])

    def test_ler_stl_ascii_com_poligono(self):
        conteudo = """solid placa
  facet normal 0 0 1
    outer loop
      vertex 0.0   0.0 0.0
      vertex 2.0   0.0 0.0
      vertex 2.0   1.0 0.0
      vertex 0.0   1.0 0.0
    endloop
  endfacet
endsolid placa
"""
        with tempfile.TemporaryDirectory() as tmp:
            arq = os.path.join(tmp, "placa.stl")
            with open(arq, "w", encoding="utf-8") as f:
                f.write(conteudo)
            tri = modelo3d.ler_stl(arq)
            self.assertEqual(len(tri), 2)
            stats = modelo3d.estatisticas(tri)
            self.assertAlmostEqual(stats["area_superficie"], 2.0, places=6)

    def test_ler_obj_comentarios_indices_negativos_e_erros(self):
        obj_ok = """# Comentário inicial
v 0 0 0 # vértice 1
v 1 0 0
v 1 1 0
v 0 1 0
vt 0 0
vn 0 0 1
f 1/1/1 2/1/1 -2/1/1 -1/1/1 # quad com índice negativo
"""
        obj_zero = "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 0 2 3\n"
        obj_fora = "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 9\n"
        with tempfile.TemporaryDirectory() as tmp:
            p_ok = os.path.join(tmp, "ok.obj")
            with open(p_ok, "w", encoding="utf-8") as f:
                f.write(obj_ok)
            tri = modelo3d.ler_obj(p_ok)
            self.assertEqual(len(tri), 2)

            p_zero = os.path.join(tmp, "zero.obj")
            with open(p_zero, "w", encoding="utf-8") as f:
                f.write(obj_zero)
            with self.assertRaises(ValueError):
                modelo3d.ler_obj(p_zero)

            p_fora = os.path.join(tmp, "fora.obj")
            with open(p_fora, "w", encoding="utf-8") as f:
                f.write(obj_fora)
            with self.assertRaises(ValueError):
                modelo3d.ler_obj(p_fora)

    def test_ler_ply_ascii_e_binario_little_big(self):
        # Ordem não padrão: z, x, y + propriedade extra intensity
        ply_ascii = """ply
format ascii 1.0
comment ordem nao padrao
element vertex 4
property float intensity
property float z
property float x
property float y
element face 1
property uchar flag
property list uchar int vertex_indices
end_header
0.5 0.0 0.0 0.0
0.5 0.0 2.0 0.0
0.5 0.0 2.0 1.0
0.5 0.0 0.0 1.0
1 4 0 1 2 3
"""
        with tempfile.TemporaryDirectory() as tmp:
            p_asc = os.path.join(tmp, "ascii.ply")
            with open(p_asc, "w", encoding="utf-8") as f:
                f.write(ply_ascii)
            tri_asc = modelo3d.ler_ply(p_asc)
            self.assertEqual(len(tri_asc), 2)
            self.assertAlmostEqual(modelo3d.estatisticas(tri_asc)["area_superficie"], 2.0, places=6)

            for fmt_nome, endian in [
                ("binary_little_endian", "<"),
                ("binary_big_endian", ">"),
            ]:
                header = (
                    "ply\n"
                    f"format {fmt_nome} 1.0\n"
                    "element vertex 4\n"
                    "property float x\n"
                    "property float y\n"
                    "property float z\n"
                    "property uchar red\n"
                    "element face 1\n"
                    "property list uchar int vertex_indices\n"
                    "end_header\n"
                ).encode("ascii")
                verts = [
                    (0.0, 0.0, 0.0, 255),
                    (3.0, 0.0, 0.0, 255),
                    (3.0, 2.0, 0.0, 255),
                    (0.0, 2.0, 0.0, 255),
                ]
                corpo = bytearray()
                for x, y, z, r in verts:
                    corpo.extend(struct.pack(f"{endian}fffB", x, y, z, r))
                corpo.extend(struct.pack(f"{endian}B4i", 4, 0, 1, 2, 3))
                p_bin = os.path.join(tmp, f"{fmt_nome}.ply")
                with open(p_bin, "wb") as f:
                    f.write(header + corpo)
                tri_bin = modelo3d.ler_ply(p_bin)
                self.assertEqual(len(tri_bin), 2)
                self.assertAlmostEqual(
                    modelo3d.estatisticas(tri_bin)["area_superficie"], 6.0, places=5
                )

    def test_fmt_zero_e_modelo_plano_svg(self):
        self.assertEqual(modelo3d.fmt(0.0), "0")
        self.assertEqual(modelo3d.fmt(-0.0), "0")
        self.assertEqual(modelo3d.fmt(1e-15), "0")
        self.assertEqual(modelo3d.fmt(3.0), "3")
        tri_plano = [((0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 1.0, 0.0))]
        svg = modelo3d.svg_vista(tri_plano, "frontal", 0, 2, "X", "Z", unidade="m")
        self.assertIn("X = 2 m", svg)
        self.assertIn("Z = 0 m", svg)

    def test_deteccao_malha_aberta(self):
        tris_aberta = _cubo_triangulos(omitir_ultimo=True)
        stats = modelo3d.estatisticas(tris_aberta)
        self.assertFalse(stats["integridade"]["malha_fechada"])
        self.assertGreater(stats["integridade"]["arestas_abertas"], 0)
        self.assertFalse(stats["integridade"]["volume_confiavel"])
        self.assertTrue(any("estanque" in a for a in stats["alertas"]))

    def test_precisao_volume_coordenadas_utm(self):
        tris_utm = _cubo_triangulos(ox=680000.0, oy=8150000.0, oz=750.0, lx=1.0, ly=1.0, lz=1.0)
        stats = modelo3d.estatisticas(tris_utm, unidade="m")
        self.assertAlmostEqual(stats["volume"], 1.0, places=6)
        self.assertAlmostEqual(stats["area_superficie"], 6.0, places=6)
        self.assertTrue(stats["integridade"]["volume_confiavel"])

    def test_filtro_arestas_coplanares_svg(self):
        tri = modelo3d.ler_malha(EXEMPLO_STL)
        svg_filtrado = modelo3d.svg_vista(tri, "frontal", 0, 2, "X", "Z", todas_arestas=False)
        svg_bruto = modelo3d.svg_vista(tri, "frontal", 0, 2, "X", "Z", todas_arestas=True)
        n_filtrado = len(re.findall(r"<line ", svg_filtrado))
        n_bruto = len(re.findall(r"<line ", svg_bruto))
        self.assertLess(n_filtrado, n_bruto)
        self.assertEqual(n_filtrado, 6 + 10)  # 6 arestas do contorno L + 10 linhas de cota/chamada

    def test_visualizador_escape_seguro_pasta_pai_e_dwg(self):
        with tempfile.TemporaryDirectory() as tmp:
            stl_especial = os.path.join(tmp, 'teste "1" <svg>.stl')
            with open(EXEMPLO_STL, "rb") as src, open(stl_especial, "wb") as dst:
                dst.write(src.read())

            html_doc = modelo3d.pagina_visualizador(stl_especial)
            self.assertIn("teste &quot;1&quot; &lt;svg&gt;.stl", html_doc)
            self.assertIn(json.dumps('teste "1" <svg>.stl'), html_doc)
            self.assertIn('typeof OV === "undefined"', html_doc)

            saida_nested = os.path.join(tmp, "subpasta", "aninhada", "vis.html")
            proc = subprocess.run(
                [sys.executable, SCRIPT_PATH, "visualizador", stl_especial, "--saida", saida_nested],
                capture_output=True,
                text=True,
                check=True,
            )
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["visualizador"], saida_nested)
            self.assertTrue(os.path.isfile(saida_nested))

            dwg_fake = os.path.join(tmp, "planta.dwg")
            with open(dwg_fake, "wb") as f:
                f.write(b"AC1032")
            with self.assertRaises(ValueError) as ctx:
                modelo3d.pagina_visualizador(dwg_fake)
            self.assertIn(".dwg", str(ctx.exception))

            proc_dwg = subprocess.run(
                [sys.executable, SCRIPT_PATH, "verificar", dwg_fake],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_dwg.returncode, 1)
            info_dwg = json.loads(proc_dwg.stdout)
            self.assertEqual(info_dwg["situacao"], "incompativel_requer_conversao")

    def test_skill_md_frontmatter_e_caminhos(self):
        with open(SKILL_MD, "r", encoding="utf-8") as f:
            conteudo = f.read()
        self.assertTrue(conteudo.startswith("---\n"))
        m = re.match(r"^---\n(.*?)\n---\n", conteudo, re.DOTALL)
        self.assertIsNotNone(m, "SKILL.md deve ter frontmatter YAML válido")
        fm = m.group(1)
        self.assertIn("name: desenho-tecnico-3d", fm)
        self.assertIn("description:", fm)
        self.assertNotIn("~/workspace", conteudo)


if __name__ == "__main__":
    unittest.main()
