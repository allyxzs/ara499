import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import core
from .web import PAGINA


def fazer_handler(pasta=None):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def _json(self, codigo, obj):
            self._enviar(codigo, json.dumps(obj, ensure_ascii=False))

        def _erro(self, codigo, msg):
            self._json(codigo, {"erro": msg})

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            try:
                if u.path == "/":
                    self._enviar(200, PAGINA, "text/html; charset=utf-8")
                elif u.path == "/api/health":
                    self._json(200, {"ok": True, "agente": "ARA 499 Arquivista Web"})
                elif u.path == "/api/demo":
                    self._json(200, core.demo())
                elif u.path == "/api/listar":
                    self._json(200, {"snapshots": core.listar(pasta)})
                elif u.path == "/api/buscar":
                    termo = q.get("q", [""])[0]
                    self._json(200, {"achados": core.buscar(termo, pasta)})
                elif u.path == "/api/snapshot":
                    self._json(200, core.carregar(q.get("id", [""])[0], pasta))
                elif u.path == "/api/diff":
                    a = core.carregar(q.get("a", [""])[0], pasta)
                    b = core.carregar(q.get("b", [""])[0], pasta)
                    self._json(200, core.diferenca(a, b))
                elif u.path == "/api/exportar":
                    snap = core.carregar(q.get("id", [""])[0], pasta)
                    formato = q.get("formato", ["html"])[0]
                    tipo = {"html": "text/html; charset=utf-8",
                            "texto": "text/plain; charset=utf-8",
                            "json": "application/json; charset=utf-8"}.get(formato)
                    if tipo is None:
                        raise core.ErroArquivo("formato precisa ser html, texto ou json")
                    self._enviar(200, core.exportar(snap, formato), tipo)
                else:
                    self._erro(404, "rota não encontrada")
            except core.ErroArquivo as e:
                self._erro(400, str(e))

        def do_POST(self):
            u = urlparse(self.path)
            if u.path != "/api/arquivar":
                return self._erro(404, "rota não encontrada")
            try:
                tamanho = int(self.headers.get("Content-Length") or 0)
                if tamanho > core.LIMITE_BYTES:
                    raise core.ErroArquivo("corpo grande demais")
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
                if corpo.get("url"):
                    # Rede só aqui: a URL que o próprio usuário indicou.
                    snap = core.criar_snapshot(core.buscar_url(corpo["url"]),
                                               corpo["url"])
                elif corpo.get("html"):
                    snap = core.criar_snapshot(
                        corpo["html"], corpo.get("fonte") or "arquivo local importado")
                else:
                    raise core.ErroArquivo("informe 'url' ou 'html'")
                core.salvar(snap, pasta)
                self._json(200, {k: snap[k] for k in
                                 ("id", "fonte", "capturado_em", "titulo",
                                  "sha256", "bytes", "palavras")})
            except (ValueError, core.ErroArquivo) as e:
                self._erro(400, str(e))

        def do_PUT(self):
            self._erro(405, "método não permitido")

        do_DELETE = do_PUT
        do_PATCH = do_PUT

    return Handler


def servir(porta=4990, pasta=None):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), fazer_handler(pasta))
    print(f"ARA 499 Arquivista Web em http://127.0.0.1:{porta} (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
