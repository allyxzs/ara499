import argparse
import json
import sys
from pathlib import Path

from . import core
from .server import servir

AJUDA = """ARA 499 Arquivista Web — a página de hoje, guardada para sempre.

Uso: ara499 <comando> [opções]

Comandos:
  demo                     demonstração offline com páginas embutidas
  arquivar URL             baixa a URL indicada e guarda snapshot local
                           (único comando com rede — só a URL que você der)
  arquivar --arquivo F     importa um arquivo HTML local, sem rede
  listar                   lista os snapshots do acervo
  buscar TERMO             busca no acervo local
  diff ID_A ID_B           compara dois snapshots (mudou? o quê?)
  exportar ID [FORMATO]    exporta html (padrão), texto ou json
  grafico [ARQUIVO]        gera assets/grafico.svg (ou o caminho dado)
  serve [--porta N]        interface web em 127.0.0.1:4990
  help                     esta ajuda

O acervo fica em ~/.ara499-acervo (ou $ARA499_ACERVO, ou --acervo PASTA).
Nada é enviado para nuvem.
"""


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(AJUDA)
        return 0
    comando, resto = argv[0], argv[1:]
    p = argparse.ArgumentParser(prog=f"ara499 {comando}")
    p.add_argument("--acervo", default=None)
    try:
        if comando == "demo":
            print(json.dumps(core.demo(), ensure_ascii=False, indent=2))
        elif comando == "arquivar":
            p.add_argument("url", nargs="?")
            p.add_argument("--arquivo")
            a = p.parse_args(resto)
            if a.arquivo:
                caminho = Path(a.arquivo)
                snap = core.criar_snapshot(
                    caminho.read_text(encoding="utf-8", errors="replace"),
                    f"arquivo local: {caminho.name}")
            elif a.url:
                snap = core.criar_snapshot(core.buscar_url(a.url), a.url)
            else:
                raise core.ErroArquivo("informe uma URL ou --arquivo")
            destino = core.salvar(snap, a.acervo)
            print(f"Arquivado: {snap['titulo']} [{snap['id']}] "
                  f"{snap['palavras']} palavras, SHA-256 {snap['sha256'][:16]}…")
            print(f"Guardado em {destino}")
        elif comando == "listar":
            a = p.parse_args(resto)
            snaps = core.listar(a.acervo)
            if not snaps:
                print("Acervo vazio.")
            for s in snaps:
                print(f"{s['id']}  {s['capturado_em'][:10]}  "
                      f"{s['palavras']:>5} palavras  {s['titulo']}  <{s['fonte']}>")
        elif comando == "buscar":
            p.add_argument("termo")
            a = p.parse_args(resto)
            for achado in core.buscar(a.termo, a.acervo):
                print(f"{achado['id']}  {achado['ocorrencias']}x  {achado['titulo']}")
        elif comando == "diff":
            p.add_argument("a"); p.add_argument("b")
            a = p.parse_args(resto)
            d = core.diferenca(core.carregar(a.a, a.acervo),
                               core.carregar(a.b, a.acervo))
            print(f"Mudou: {'sim' if d['mudou'] else 'não'} · "
                  f"+{d['linhas_adicionadas']} / -{d['linhas_removidas']} linhas")
            if d["diff"]:
                print(d["diff"])
        elif comando == "exportar":
            p.add_argument("id"); p.add_argument("formato", nargs="?", default="html")
            a = p.parse_args(resto)
            print(core.exportar(core.carregar(a.id, a.acervo), a.formato), end="")
        elif comando == "grafico":
            p.add_argument("arquivo", nargs="?", default="assets/grafico.svg")
            a = p.parse_args(resto)
            Path(a.arquivo).parent.mkdir(parents=True, exist_ok=True)
            Path(a.arquivo).write_text(core.grafico_svg(), encoding="utf-8")
            print(f"Gráfico gerado em {a.arquivo}")
        elif comando == "serve":
            p.add_argument("--porta", type=int, default=4990)
            a = p.parse_args(resto)
            servir(a.porta, a.acervo)
        else:
            print(f"Comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr)
            return 2
    except (core.ErroArquivo, OSError) as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
