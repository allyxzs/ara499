#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) da saída real da demo."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from arquivista import core
from PIL import Image, ImageDraw, ImageFont

W, H = 820, 460
FUNDO, MADEIRA, CAIXA, PAPEL, TINTA, VERMELHO = (
    (233, 220, 191), (107, 79, 42), (185, 156, 99), (253, 248, 234),
    (61, 44, 28), (163, 51, 51))


def fonte(tamanho, negrito=False):
    for caminho in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if negrito
                    else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def cena(snaps, carimbo_y=None, destaque=0):
    im = Image.new("RGB", (W, H), FUNDO)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 86], fill=(62, 44, 26))
    d.text((W // 2, 30), "ARQUIVO PÚBLICO · SALA DE PRESERVAÇÃO",
           font=fonte(15), fill=(233, 220, 191), anchor="mm")
    d.text((W // 2, 60), "ARA 499 — Arquivista Web", font=fonte(27, True),
           fill=(253, 248, 234), anchor="mm")
    # estante com caixas-arquivo etiquetadas (dados reais da demo)
    d.rectangle([30, 356, W - 30, 372], fill=MADEIRA)
    for i, s in enumerate(snaps):
        x = 52 + i * 248
        cor = (203, 178, 127) if i == destaque else CAIXA
        d.rectangle([x, 150, x + 216, 356], fill=cor, outline=(122, 92, 51), width=2)
        d.rounded_rectangle([x + 76, 164, x + 140, 180], 7, outline=MADEIRA, width=3)
        d.rectangle([x + 18, 196, x + 198, 300], fill=PAPEL, outline=(138, 109, 59))
        titulo = s["titulo"].replace(" — ", "\n")
        d.multiline_text((x + 108, 226), titulo, font=fonte(16, True),
                         fill=TINTA, anchor="mm", align="center")
        d.text((x + 108, 268), f"{s['palavras']} palavras · {s['bytes']} bytes",
               font=fonte(13), fill=(107, 79, 42), anchor="mm")
        d.text((x + 108, 288), "SHA-256 " + s["sha256"][:12] + "…",
               font=fonte(12), fill=(107, 79, 42), anchor="mm")
        # carimbo de data de entrada
        d.rectangle([x + 104, 316, x + 208, 342], outline=(53, 80, 122), width=2)
        d.text((x + 156, 329), s["capturado_em"][:10], font=fonte(14, True),
               fill=(53, 80, 122), anchor="mm")
    d.text((W // 2, 402), "A página de hoje, guardada para sempre.",
           font=fonte(20, True), fill=TINTA, anchor="mm")
    d.text((W // 2, 432), "acervo 100% local · busca · diff entre snapshots · "
           "exportação HTML/texto/JSON", font=fonte(14),
           fill=(122, 92, 51), anchor="mm")
    if carimbo_y is not None:  # carimbo descendo sobre a ficha
        x = 52 + destaque * 248
        d.rectangle([x + 30, carimbo_y, x + 186, carimbo_y + 40],
                    outline=VERMELHO, width=4)
        d.text((x + 108, carimbo_y + 20), "ARQUIVADO", font=fonte(22, True),
               fill=VERMELHO, anchor="mm")
    return im


def main():
    snaps = core.demo_snaps()
    raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    assets = os.path.join(raiz, "assets")
    os.makedirs(assets, exist_ok=True)
    cena(snaps, carimbo_y=104, destaque=1).save(os.path.join(assets, "print.png"))
    quadros = []
    for destaque in range(3):
        for y in (40, 72, 104):
            quadros.append(cena(snaps, carimbo_y=y, destaque=destaque))
        quadros.append(cena(snaps, carimbo_y=104, destaque=destaque))
    quadros[0].save(os.path.join(assets, "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=420, loop=0)
    print("assets gerados: print.png, demo.gif")


if __name__ == "__main__":
    main()
