"""Rainha da Lua masculina nas outras luas: mesmas caixas do desenho atual (Radiante), só a pintura muda (scripts/gen_modos.py)."""
import colorsys
from kit import hexc
import rainha_lua

# rampas do escuro para o claro; o brilho (luma) de cada pixel original escolhe o degrau
RAMPAS = {
    "sangue": "0b080d 171218 261e28 3a2a35 511825 6e2231 8a2a36 a8303c d0485a f09a9e",
    "cristal": "2e4670 486a9c 6d97c6 8fb8e0 a9d0ee bfe0f6 d3ecfb e3f4ff f2fbff ffffff",
}


def pinta(tinta, modo):
    r = [hexc(h) for h in RAMPAS[modo].split()]
    def novo(c, brilha, u, v):
        luz = (.3 * c[0] + .59 * c[1] + .11 * c[2]) / 255
        if modo == "sangue":
            if brilha: return ((255, 72, 80), True)
            h, _, s = colorsys.rgb_to_hsv(*(x / 255 for x in c))
            # o azul do pano vira preto e vinho; a prata vira conta vermelha escura
            return r[min(9, int(luz ** .8 * 10))]
        if brilha: return ((255, 255, 255), True)
        # facetas: a mesma peça, mais clara, cortada em losangos
        k = min(9, int(4 + luz * 5.5))
        a, b = (u + v) % 11, (u - v) % 11
        if a == 0 or b == 0: k = min(9, k + 1)
        elif a > 6 and b > 6: k = max(0, k - 1)
        return r[k]
    def t(f, u, v, W, H):
        q = tinta(f, u, v, W, H)
        if q is None: return None
        brilha = len(q) == 2
        return novo(q[0] if brilha else q, brilha, u, v)
    return t


def monta(A, modo):
    rainha_lua.monta(A)
    for c in A.cubos:
        c["tinta"] = pinta(c["tinta"], modo)
