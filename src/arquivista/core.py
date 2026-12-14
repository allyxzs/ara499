"""Núcleo do Arquivista Web ARA 499.

Rede SOMENTE quando o usuário indica uma URL para arquivar. Demo, testes e
CI são 100% offline, com páginas de exemplo embutidas. O acervo fica numa
pasta local; nada é enviado para nuvem alguma.
"""
import difflib
import hashlib
import html as html_mod
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

LIMITE_BYTES = 5 * 1024 * 1024


class ErroArquivo(ValueError):
    pass


class Extrator(HTMLParser):
    """Extrai título, texto limpo (modo leitura), links e imagens."""

    IGNORAR = {"script", "style", "noscript", "svg", "head"}
    BLOCOS = {"p", "div", "section", "article", "li", "h1", "h2", "h3",
              "h4", "h5", "h6", "blockquote", "tr", "br", "pre"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.titulo = ""
        self._em_titulo = False
        self._ignorando = 0
        self.partes = []
        self.links = []
        self.imagens = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._em_titulo = True
        elif tag in self.IGNORAR:
            self._ignorando += 1
        if tag == "a" and a.get("href"):
            self.links.append({"href": a["href"], "texto": ""})
        if tag == "img" and a.get("src"):
            self.imagens.append({"src": a["src"], "alt": a.get("alt", "")})
        if tag in self.BLOCOS:
            self.partes.append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self._em_titulo = False
        elif tag in self.IGNORAR and self._ignorando:
            self._ignorando -= 1
        if tag in self.BLOCOS:
            self.partes.append("\n")

    def handle_data(self, dados):
        if self._em_titulo:
            self.titulo += dados
        elif not self._ignorando:
            self.partes.append(dados)
            if self.links and dados.strip():
                self.links[-1]["texto"] = (self.links[-1]["texto"] + " "
                                           + dados.strip()).strip()


def extrair(html_texto, base_url=""):
    ex = Extrator()
    ex.feed(html_texto)
    ex.close()
    linhas = [re.sub(r"\s+", " ", l).strip() for l in "".join(ex.partes).split("\n")]
    texto = "\n\n".join(l for l in linhas if l)
    links, vistos = [], set()
    for l in ex.links:
        href = urljoin(base_url, l["href"]) if base_url else l["href"]
        if href not in vistos and not href.startswith(("#", "javascript:")):
            vistos.add(href)
            links.append({"href": href, "texto": l["texto"][:120]})
    imagens, vistos = [], set()
    for im in ex.imagens:
        src = urljoin(base_url, im["src"]) if base_url else im["src"]
        if src not in vistos:
            vistos.add(src)
            imagens.append({"src": src, "alt": im["alt"][:120]})
    return {"titulo": re.sub(r"\s+", " ", ex.titulo).strip() or "(sem título)",
            "texto": texto, "links": links, "imagens": imagens}


def criar_snapshot(html_texto, fonte, capturado_em=None):
    dados = extrair(html_texto, fonte if fonte.startswith("http") else "")
    bruto = html_texto.encode("utf-8")
    sha = hashlib.sha256(bruto).hexdigest()
    quando = capturado_em or datetime.now(timezone.utc).isoformat(timespec="seconds")
    return {"id": sha[:12], "fonte": fonte, "capturado_em": quando,
            "titulo": dados["titulo"], "texto": dados["texto"],
            "links": dados["links"], "imagens": dados["imagens"],
            "sha256": sha, "bytes": len(bruto),
            "palavras": len(dados["texto"].split()), "html": html_texto}


def buscar_url(url):
    """Único ponto com rede: só a URL que o usuário mandou arquivar."""
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.netloc:
        raise ErroArquivo("URL precisa começar com http:// ou https://")
    req = urllib.request.Request(url, headers={"User-Agent": "ARA499-Arquivista/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            bruto = r.read(LIMITE_BYTES + 1)
            charset = r.headers.get_content_charset() or "utf-8"
    except Exception as e:  # rede do usuário, erro honesto
        raise ErroArquivo(f"não consegui baixar a URL indicada: {e}")
    if len(bruto) > LIMITE_BYTES:
        raise ErroArquivo("página maior que 5 MiB; não arquivei")
    return bruto.decode(charset, errors="replace")


def pasta_acervo(pasta=None):
    return Path(pasta or os.environ.get("ARA499_ACERVO")
                or Path.home() / ".ara499-acervo")


def salvar(snap, pasta=None):
    destino = pasta_acervo(pasta)
    destino.mkdir(parents=True, exist_ok=True)
    arq = destino / f"{snap['id']}.json"
    arq.write_text(json.dumps(snap, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    return arq


def listar(pasta=None):
    destino = pasta_acervo(pasta)
    if not destino.is_dir():
        return []
    snaps = []
    for arq in sorted(destino.glob("*.json")):
        try:
            s = json.loads(arq.read_text(encoding="utf-8"))
            snaps.append({k: s[k] for k in
                          ("id", "fonte", "capturado_em", "titulo",
                           "sha256", "bytes", "palavras")})
        except (ValueError, KeyError):
            continue
    return sorted(snaps, key=lambda s: s["capturado_em"], reverse=True)


def carregar(snap_id, pasta=None):
    if not re.fullmatch(r"[0-9a-f]{12}", snap_id or ""):
        raise ErroArquivo("id de snapshot inválido")
    arq = pasta_acervo(pasta) / f"{snap_id}.json"
    if not arq.is_file():
        raise ErroArquivo("snapshot não encontrado no acervo")
    return json.loads(arq.read_text(encoding="utf-8"))


def buscar(termo, pasta=None, snaps=None):
    termo = (termo or "").strip().lower()
    if not termo:
        raise ErroArquivo("busca vazia")
    achados = []
    if snaps is None:
        snaps = [carregar(s["id"], pasta) for s in listar(pasta)]
    for s in snaps:
        campos = (s["titulo"] + "\n" + s["texto"] + "\n" + s["fonte"]).lower()
        n = campos.count(termo)
        if n:
            pos = campos.find(termo)
            trecho = (s["titulo"] + " — " + s["texto"]).replace("\n", " ")
            achados.append({"id": s["id"], "titulo": s["titulo"],
                            "fonte": s["fonte"], "ocorrencias": n,
                            "trecho": trecho[max(0, pos - 60):pos + 120]})
    return sorted(achados, key=lambda a: -a["ocorrencias"])


def diferenca(a, b):
    """Diff de texto entre dois snapshots (ex.: mesma URL em datas distintas)."""
    linhas = list(difflib.unified_diff(
        a["texto"].splitlines(), b["texto"].splitlines(),
        fromfile=f"{a['id']} {a['capturado_em']}",
        tofile=f"{b['id']} {b['capturado_em']}", lineterm=""))
    adicionadas = sum(1 for l in linhas if l.startswith("+") and not l.startswith("+++"))
    removidas = sum(1 for l in linhas if l.startswith("-") and not l.startswith("---"))
    return {"de": a["id"], "para": b["id"], "mesma_fonte": a["fonte"] == b["fonte"],
            "mudou": a["sha256"] != b["sha256"],
            "linhas_adicionadas": adicionadas, "linhas_removidas": removidas,
            "diff": "\n".join(linhas)}


def exportar(snap, formato="html"):
    if formato == "json":
        return json.dumps(snap, ensure_ascii=False, indent=2)
    if formato == "texto":
        return (f"{snap['titulo']}\nFonte: {snap['fonte']}\n"
                f"Capturado em: {snap['capturado_em']}\n"
                f"SHA-256: {snap['sha256']}\n\n{snap['texto']}\n")
    if formato == "html":
        e = html_mod.escape
        paragrafos = "\n".join(f"<p>{e(p)}</p>" for p in snap["texto"].split("\n\n"))
        links = "\n".join(f'<li><a href="{e(l["href"])}">{e(l["texto"] or l["href"])}</a></li>'
                          for l in snap["links"])
        return ("<!DOCTYPE html>\n<html lang=\"pt-BR\"><head><meta charset=\"utf-8\">"
                f"<title>{e(snap['titulo'])} — snapshot ARA 499</title>"
                "<style>body{font-family:Georgia,serif;max-width:44em;margin:2em auto;"
                "padding:0 1em;line-height:1.6;color:#222}header{border-bottom:3px double "
                "#555;padding-bottom:1em;font-size:.9em}</style></head><body>"
                f"<header><strong>Snapshot arquivado localmente</strong><br>"
                f"Fonte: {e(snap['fonte'])}<br>Capturado em: {e(snap['capturado_em'])}<br>"
                f"SHA-256: <code>{snap['sha256']}</code></header>"
                f"<h1>{e(snap['titulo'])}</h1>{paragrafos}"
                f"<h2>Links referenciados</h2><ul>{links}</ul></body></html>\n")
    raise ErroArquivo("formato precisa ser html, texto ou json")


PAGINA_V1 = """<!DOCTYPE html><html lang="pt-BR"><head><title>Biblioteca do Bairro — Horários</title>
<style>body{color:red}</style><script>rastreador()</script></head><body>
<h1>Biblioteca do Bairro</h1>
<p>A biblioteca abre de segunda a sexta, das 9h às 18h.</p>
<p>O acervo tem doze mil livros e uma sala de leitura com vista para a praça.</p>
<a href="/catalogo">Catálogo</a> <a href="https://exemplo.org/amigos">Amigos da biblioteca</a>
<img src="/img/fachada.jpg" alt="Fachada da biblioteca">
</body></html>"""

PAGINA_V2 = """<!DOCTYPE html><html lang="pt-BR"><head><title>Biblioteca do Bairro — Horários</title></head><body>
<h1>Biblioteca do Bairro</h1>
<p>A biblioteca abre de segunda a sábado, das 9h às 20h.</p>
<p>O acervo tem doze mil livros e uma sala de leitura com vista para a praça.</p>
<p>Em janeiro estreia o clube de leitura das quintas-feiras.</p>
<a href="/catalogo">Catálogo</a> <a href="https://exemplo.org/amigos">Amigos da biblioteca</a>
<img src="/img/fachada.jpg" alt="Fachada da biblioteca">
</body></html>"""

PAGINA_RECEITA = """<!DOCTYPE html><html lang="pt-BR"><head><title>Bolo de Fubá da Vó — Receita</title></head><body>
<h1>Bolo de Fubá da Vó</h1>
<p>Misture o fubá, o açúcar e o fermento numa tigela grande.</p>
<p>Asse por quarenta minutos em forno médio, até dourar as bordas.</p>
<a href="/receitas">Mais receitas</a>
<img src="bolo.jpg" alt="Bolo de fubá fatiado">
</body></html>"""

FONTE_DEMO = "https://exemplo.org/biblioteca"


def demo_snaps():
    return [criar_snapshot(PAGINA_V1, FONTE_DEMO, "2026-01-10T12:00:00+00:00"),
            criar_snapshot(PAGINA_V2, FONTE_DEMO, "2026-02-10T12:00:00+00:00"),
            criar_snapshot(PAGINA_RECEITA, "arquivo local: bolo-de-fuba.html",
                           "2026-02-11T12:00:00+00:00")]


def demo():
    snaps = demo_snaps()
    dif = diferenca(snaps[0], snaps[1])
    return {"agente": "ARA 499 Arquivista Web",
            "snapshots": [{k: s[k] for k in ("id", "fonte", "capturado_em",
                                             "titulo", "sha256", "bytes",
                                             "palavras")} for s in snaps],
            "links_primeiro": len(snaps[0]["links"]),
            "imagens_primeiro": len(snaps[0]["imagens"]),
            "busca_biblioteca": len(buscar("biblioteca", snaps=snaps)),
            "diff": {k: dif[k] for k in ("mudou", "linhas_adicionadas",
                                         "linhas_removidas")}}


def grafico_svg(snaps=None):
    snaps = snaps if snaps is not None else demo_snaps()
    largura, altura = 820, 460
    maior = max(s["palavras"] for s in snaps) or 1
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" '
              f'height="{altura}" viewBox="0 0 {largura} {altura}">',
              f'<rect width="{largura}" height="{altura}" fill="#f3ead8"/>',
              '<text x="48" y="46" font-family="Georgia,serif" font-size="24" '
              'fill="#4a3826">Acervo de demonstração — palavras por snapshot</text>']
    y = 96
    for s in snaps:
        w = int(560 * s["palavras"] / maior)
        partes.append(f'<text x="48" y="{y}" font-family="monospace" '
                      f'font-size="14" fill="#4a3826">{s["id"]} '
                      f'{s["capturado_em"][:10]}</text>')
        partes.append(f'<rect x="48" y="{y + 10}" width="{w}" height="34" '
                      f'fill="#8a6d3b"/>')
        partes.append(f'<text x="{56 + w}" y="{y + 33}" font-family="monospace" '
                      f'font-size="15" fill="#4a3826">{s["palavras"]} palavras · '
                      f'{s["bytes"]} bytes</text>')
        y += 92
    partes.append('<text x="48" y="428" font-family="monospace" font-size="12" '
                  'fill="#7a6448">ARA 499 Arquivista Web — gerado localmente, '
                  'sem rede</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
