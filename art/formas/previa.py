#!/usr/bin/python3
"""Folhas das formas: previa.py <pasta> <forma...>  (fera asas miuda couraca mae). Gera h53c_<forma>[_clipes|_1a].png."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw
import base
from base import RAIZ, previa, em, soma, carrega, kit


def pronto(nome):
    A, m = carrega(nome)
    cor, luz, uv, lado, ppu = A.textura()
    return A, m, (A.geo(uv, lado), cor), (lado, ppu)


def jogador(armadura=None):
    """o Steve (e, se pedido, um conjunto por cima), com os ossos do jogo"""
    g = json.loads((RAIZ / "ref/vanilla_rp/models/entity/humanoid.custom.geo.json").read_text())
    G = g["minecraft:geometry"][0]
    G["bones"] = [b for b in G["bones"] if b["name"] not in ("hat", "jacket", "leftSleeve", "rightSleeve", "leftPants", "rightPants")]
    G["description"]["texture_width"] = 64
    pares = [(g, Image.open(RAIZ / "ref/vanilla_rp/steve.png").convert("RGBA"))]
    if armadura:
        A = kit.carrega(armadura); cor, _, uv, lado = A.atlas(); pares.append((A.geometria(None, uv, lado), cor))
    return pares


def junta(linhas, saida, larg_max=1560):
    """linhas = [(rótulo, imagem)] empilhadas"""
    W = max(i.width for _, i in linhas); H = sum(i.height + 14 for _, i in linhas)
    S = Image.new("RGB", (W, H), (60, 62, 68)); y = 0; d = ImageDraw.Draw(S)
    for r, i in linhas:
        d.text((4, y + 2), r, fill=(235, 235, 235)); S.paste(i, (0, y + 14)); y += i.height + 14
    k = min(1, larg_max / W, 1580 / H)
    if k < 1: S = S.resize((int(W * k), int(H * k)), Image.LANCZOS)
    S.save(saida); print(saida, S.size)


def main(pasta, nomes):
    import folhas
    for n in nomes:
        folhas.FOLHAS[n](Path(pasta))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
