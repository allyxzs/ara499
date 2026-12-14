import hashlib
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from arquivista import core
from arquivista.server import fazer_handler

RAIZ = Path(__file__).resolve().parent.parent


class TestExtracao(unittest.TestCase):
    def test_titulo_e_texto_limpo(self):
        d = core.extrair(core.PAGINA_V1, core.FONTE_DEMO)
        self.assertEqual(d["titulo"], "Biblioteca do Bairro — Horários")
        self.assertIn("doze mil livros", d["texto"])
        self.assertNotIn("rastreador", d["texto"])  # script fora
        self.assertNotIn("color:red", d["texto"])    # style fora

    def test_links_resolvidos_e_deduplicados(self):
        d = core.extrair(core.PAGINA_V1, core.FONTE_DEMO)
        self.assertEqual([l["href"] for l in d["links"]],
                         ["https://exemplo.org/catalogo",
                          "https://exemplo.org/amigos"])

    def test_imagens_com_alt(self):
        d = core.extrair(core.PAGINA_V1, core.FONTE_DEMO)
        self.assertEqual(d["imagens"], [{"src": "https://exemplo.org/img/fachada.jpg",
                                         "alt": "Fachada da biblioteca"}])

    def test_sem_titulo(self):
        self.assertEqual(core.extrair("<p>oi</p>")["titulo"], "(sem título)")


class TestSnapshot(unittest.TestCase):
    def test_sha256_confere(self):
        s = core.demo_snaps()[0]
        esperado = hashlib.sha256(core.PAGINA_V1.encode()).hexdigest()
        self.assertEqual(s["sha256"], esperado)
        self.assertEqual(s["id"], esperado[:12])
        self.assertEqual(s["bytes"], 504)
        self.assertEqual(s["palavras"], 34)

    def test_demo_deterministica(self):
        self.assertEqual(core.demo(), core.demo())
        d = core.demo()
        self.assertEqual(len(d["snapshots"]), 3)
        self.assertEqual(d["busca_biblioteca"], 2)
        self.assertEqual(d["diff"], {"mudou": True, "linhas_adicionadas": 3,
                                     "linhas_removidas": 1})

    def test_url_invalida_sem_rede(self):
        for url in ("ftp://x", "exemplo.org", "javascript:alert(1)"):
            with self.assertRaises(core.ErroArquivo):
                core.buscar_url(url)


class TestAcervo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ara499-")
        self.pasta = self.tmp.name
        for s in core.demo_snaps():
            core.salvar(s, self.pasta)

    def tearDown(self):
        self.tmp.cleanup()

    def test_listar_ordenado(self):
        snaps = core.listar(self.pasta)
        self.assertEqual(len(snaps), 3)
        self.assertEqual(snaps[0]["titulo"], "Bolo de Fubá da Vó — Receita")

    def test_carregar_e_id_invalido(self):
        s = core.listar(self.pasta)[0]
        self.assertEqual(core.carregar(s["id"], self.pasta)["id"], s["id"])
        with self.assertRaises(core.ErroArquivo):
            core.carregar("../etc/passwd", self.pasta)
        with self.assertRaises(core.ErroArquivo):
            core.carregar("000000000000", self.pasta)

    def test_busca(self):
        achados = core.buscar("biblioteca", self.pasta)
        self.assertEqual(len(achados), 2)
        self.assertTrue(all(a["ocorrencias"] >= 2 for a in achados))
        self.assertEqual(core.buscar("xilofone", self.pasta), [])
        with self.assertRaises(core.ErroArquivo):
            core.buscar("  ", self.pasta)

    def test_diff_mesma_url(self):
        a, b = core.demo_snaps()[:2]
        d = core.diferenca(a, b)
        self.assertTrue(d["mesma_fonte"] and d["mudou"])
        self.assertIn("sábado", d["diff"])
        self.assertFalse(core.diferenca(a, a)["mudou"])

    def test_exportacoes(self):
        s = core.demo_snaps()[0]
        html = core.exportar(s, "html")
        self.assertIn("SHA-256", html)
        self.assertIn("doze mil livros", html)
        self.assertNotIn("<script>", html)
        self.assertIn("Fonte: https://exemplo.org/biblioteca",
                      core.exportar(s, "texto"))
        self.assertEqual(json.loads(core.exportar(s, "json"))["id"], s["id"])
        with self.assertRaises(core.ErroArquivo):
            core.exportar(s, "pdf")


class TestGraficoEAssets(unittest.TestCase):
    def test_grafico_byte_a_byte(self):
        esperado = (RAIZ / "assets" / "grafico.svg").read_text(encoding="utf-8")
        self.assertEqual(core.grafico_svg(), esperado)

    def test_assets_existem(self):
        for nome in ("demo.gif", "print.png", "logo.svg"):
            self.assertTrue((RAIZ / "assets" / nome).is_file(), nome)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="ara499-srv-")
        for s in core.demo_snaps():
            core.salvar(s, cls.tmp.name)
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), fazer_handler(cls.tmp.name))
        cls.porta = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.tmp.cleanup()

    def pedir(self, caminho, dados=None, metodo=None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{caminho}",
            data=json.dumps(dados).encode() if dados is not None else None,
            headers={"Content-Type": "application/json"}, method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_rotas(self):
        self.assertEqual(self.pedir("/")[0], 200)
        self.assertIn("Arquivista Web", self.pedir("/")[1])
        self.assertEqual(json.loads(self.pedir("/api/health")[1])["ok"], True)
        self.assertGreaterEqual(len(json.loads(self.pedir("/api/listar")[1])["snapshots"]), 3)
        self.assertEqual(len(json.loads(
            self.pedir("/api/buscar?q=biblioteca")[1])["achados"]), 2)
        sid = core.demo_snaps()[0]["id"]
        self.assertEqual(json.loads(
            self.pedir(f"/api/snapshot?id={sid}")[1])["id"], sid)
        sid2 = core.demo_snaps()[1]["id"]
        self.assertTrue(json.loads(
            self.pedir(f"/api/diff?a={sid}&b={sid2}")[1])["mudou"])
        self.assertIn("SHA-256", self.pedir(f"/api/exportar?id={sid}")[1])

    def test_importar_html_local(self):
        codigo, corpo = self.pedir("/api/arquivar", {
            "html": "<title>Teste</title><p>página importada</p>",
            "fonte": "arquivo local: teste.html"})
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(corpo)["titulo"], "Teste")

    def test_erros(self):
        self.assertEqual(self.pedir("/nada")[0], 404)
        self.assertEqual(self.pedir("/api/buscar?q=")[0], 400)
        self.assertEqual(self.pedir("/api/arquivar", {})[0], 400)
        self.assertEqual(self.pedir("/api/listar", metodo="PUT")[0], 405)


if __name__ == "__main__":
    unittest.main()
