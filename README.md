# ARA 499 — Arquivista Web

![Demonstração do Arquivista Web](assets/demo.gif)

<img src="assets/logo.svg" width="96" align="left" alt="Logo do ARA 499">

**A página de hoje, guardada para sempre.**

O Arquivista Web salva páginas no **seu** disco, para leitura offline e
preservação: snapshot com data/hora, título, texto limpo em modo leitura,
links e imagens referenciadas, e o **SHA-256 do conteúdo original** para
provar que nada mudou. Dá para buscar no acervo, exportar cada snapshot
(HTML único autocontido, texto ou JSON) e comparar dois snapshots da mesma
URL para ver exatamente o que mudou.

> **Rede, só quando você manda.** A única hora em que esta ferramenta acessa
> a rede é quando você indica uma URL para arquivar — uma busca, daquela
> página, para a sua máquina. Demo, testes, busca, diff e exportação são
> 100% offline. Nada é enviado para nuvem alguma; o acervo fica numa pasta
> local sua (`~/.ara499-acervo` por padrão).

![Interface do Arquivista Web](assets/print.png)

## O que ele guarda em cada caixa

- **Data/hora da captura** e a fonte (URL indicada ou arquivo local).
- **Título** e **texto extraído limpo** (modo leitura: sem scripts, estilos
  nem menus — só o conteúdo).
- **Links e imagens referenciadas**, resolvidos para URL absoluta e listados.
- **SHA-256 do HTML original** e o tamanho em bytes — integridade provada.
- O HTML original completo, para exportação fiel.

## Exemplos reais (demo offline, valores conferidos)

A demo embute três páginas de exemplo e roda sem rede:

| Snapshot | Fonte | Data | Palavras | Bytes |
|---|---|---|---|---|
| `2f8229e1444b` Biblioteca do Bairro — Horários | exemplo.org/biblioteca | 2026-01-10 | 34 | 504 |
| `a764ee1c6bdb` Biblioteca do Bairro — Horários | exemplo.org/biblioteca | 2026-02-10 | 43 | 511 |
| `85ba426abdc4` Bolo de Fubá da Vó — Receita | arquivo local | 2026-02-11 | 29 | 373 |

- Busca por “biblioteca” no acervo da demo: **2 snapshots**.
- Diff entre os dois snapshots da biblioteca: **mudou** — o horário passou
  de “segunda a sexta, das 9h às 18h” para “segunda a sábado, das 9h às
  20h” e entrou o clube de leitura (**+3 / −1 linhas** de texto).
- O primeiro snapshot referencia **2 links** e **1 imagem** (a fachada).

![Gráfico do acervo de demonstração](assets/grafico.svg)

## Como rodar

Só Python 3.10+ da biblioteca padrão — nenhuma dependência.

```bash
./bin/ara499 demo                          # demonstração offline
./bin/ara499 arquivar https://exemplo.org/pagina   # baixa a URL indicada e guarda
./bin/ara499 arquivar --arquivo pagina.html        # importa HTML local, sem rede
./bin/ara499 listar                        # caixas do acervo
./bin/ara499 buscar biblioteca             # busca local
./bin/ara499 diff 2f8229e1444b a764ee1c6bdb        # o que mudou?
./bin/ara499 exportar 2f8229e1444b html > snapshot.html
./bin/ara499 serve                         # http://127.0.0.1:4990
```

O acervo mora em `~/.ara499-acervo` (um JSON por snapshot); mude com
`--acervo PASTA` ou a variável `ARA499_ACERVO`.

## Interface web

Em `http://127.0.0.1:4990` (só localhost) fica a sala do arquivo público:
ficha de arquivamento com carimbo de entrada, fichário de busca e a estante
de caixas-arquivo etiquetadas com carimbo de data. Clicar numa caixa abre a
leitura limpa, com links de exportação.

## API JSON

| Rota | O que faz |
|---|---|
| `GET /api/health` | saúde do agente |
| `GET /api/demo` | demo offline determinística |
| `GET /api/listar` | snapshots do acervo |
| `GET /api/buscar?q=termo` | busca local |
| `GET /api/snapshot?id=…` | snapshot completo |
| `GET /api/diff?a=…&b=…` | diff de texto entre snapshots |
| `GET /api/exportar?id=…&formato=html\|texto\|json` | exportação |
| `POST /api/arquivar` `{"url": "…"}` ou `{"html": "…"}` | arquiva (rede só na URL indicada) |

Respostas 200/400/404/405 conforme o caso.

## Testes

```bash
make test   # ou: python3 -m unittest discover -s tests -v
```

17 testes, todos offline: extração (título, texto sem script/style, links
resolvidos, imagens), SHA-256 conferido, acervo em pasta temporária, busca,
diff da mesma URL, exportações, gráfico byte a byte e o servidor HTTP real
(200/400/404/405). O CI roda em ubuntu-24.04 e confere o `grafico.svg`
byte a byte.

## Estrutura

```
bin/ara499               lançador
src/arquivista/
  core.py                extração, snapshots, acervo, busca, diff, exportação
  server.py              HTTP só em 127.0.0.1:4990
  web.py                 a sala do arquivo público (HTML/CSS/JS à mão)
  cli.py                 demo/arquivar/listar/buscar/diff/exportar/grafico/serve
exemplos/                páginas de exemplo da demo
tests/                   testes offline
tools/make_assets.py     gera print.png e demo.gif da saída real
assets/                  logo, demo.gif, print.png, grafico.svg
```

## Limitações honestas

- Arquiva o HTML que o servidor entrega; páginas que só existem depois de
  JavaScript pesado podem vir incompletas (o texto extraído é o do HTML).
- Imagens e links são **listados e referenciados**, não baixados — o
  snapshot preserva o texto e a prova de integridade, não os binários.
- Páginas acima de 5 MiB são recusadas.
- Respeite os termos dos sites que você arquiva e a lei de direitos
  autorais: isto é uma ferramenta de preservação pessoal e local.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
