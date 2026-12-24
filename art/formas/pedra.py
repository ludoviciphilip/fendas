"""Matéria comum às formas do Forjado (martelo, canhão, fortaleza, desmontado): as cores do corpo em art/corpo/forjado.py
(pedra, juntas escuras, cobre, pátina) e o cristal aceso de Brisa. Alvo: docs/concept/ref_raw/forjado_lineup_1.webp."""
from base import acaso, hexc, tom

PEDRA, JUNTA, COBRE, PATINA, BRISA, CLARO = "8b8f8c", "3f4346", "b97248", "58907a", "3fd8ea", "e8feff"
_LUZ = {"up": .15, "down": -.36, "south": -.05, "east": -.14, "west": -.14}


def pedra(semente=0, cor=PEDRA, veio=False, racha=True):
    """placa: chanfro claro em cima, sombra embaixo, manchas em blocos, rachadura e (se pedido) um veio de pátina"""
    base, friso = hexc(cor), hexc(PATINA)

    def p(f, u, v, W, H):
        r = acaso(semente, f, (u + (v // 3) % 2) // 3, v // 2)
        c = tom(base, .08) if r > .8 else tom(base, -.1) if r < .2 else base
        c = tom(c, _LUZ.get(f, 0))
        if f not in ("up", "down") and W > 3 and H > 3:
            if veio and v == int(H * .3) + (u * 2) // 6 and 1 < u < W - 2: return friso if u % 4 else tom(friso, .2)
            if v == 0: return tom(c, .24)
            if v == H - 1: return tom(c, -.45)
            if u == 0: return tom(c, .1)
            if u == W - 1: return tom(c, -.3)
            if racha and W > 6 and H > 5 and v > H * .5 and u == int(W * (.2 + .55 * acaso("x", semente, W))) + (v % 2): return tom(c, -.36)
        elif W > 3 and H > 3 and (u in (0, W - 1) or v in (0, H - 1)): return tom(c, -.18)
        return c
    return p


def cobre(semente=0, cor=COBRE, patina=.09, rebite=True):
    """chapa: borda, rebites nos cantos e poucas manchas de pátina"""
    base, verde = hexc(cor), hexc(PATINA)

    def p(f, u, v, W, H):
        c = tom(base, _LUZ.get(f, 0))
        if acaso("pt", semente, f, u // 2, v // 2) < patina: c = tom(verde, _LUZ.get(f, 0) * .6)
        if W > 2 and H > 2:
            if v == 0: c = tom(c, .24)
            elif v == H - 1: c = tom(c, -.42)
            elif u == 0: c = tom(c, .1)
            elif u == W - 1: c = tom(c, -.28)
        if rebite and W > 5 and H > 5 and (u, v) in ((1, 1), (W - 2, 1), (1, H - 2), (W - 2, H - 2)): return tom(base, .45 if v == 1 else -.45)
        return c
    return p


def junta(semente=0):
    c = hexc(JUNTA)

    def p(f, u, v, W, H):
        col = tom(c, _LUZ.get(f, .04))
        if f not in ("up", "down") and v % 3 == 1: col = tom(col, .2)   # anéis
        return col
    return p


def cristal(cor=BRISA, miolo=CLARO):
    """aceso: miolo claro, borda na cor, canto escurecido para o contorno se ler sem a camada de brilho"""
    c, m = hexc(cor), hexc(miolo)

    def p(f, u, v, W, H):
        if W > 3 and H > 3 and (u in (0, W - 1) or v in (0, H - 1)): return (tom(c, -.2), True)
        meio = abs(u - (W - 1) / 2) <= max(.5, W / 5) and abs(v - (H - 1) / 2) <= max(.5, H / 5)
        return (m if meio else c, True)
    return p


def nicho(semente=0):
    """pedra com um nicho escuro e um fio de metal onde o cristal encaixa"""
    q = pedra(semente, racha=False)

    def p(f, u, v, W, H):
        d = abs(u - (W - 1) / 2) / W + abs(v - (H - 1) / 2) / H
        if f not in ("up", "down") and d < .42: return tom(hexc(JUNTA), -.4) if d < .34 else hexc(PATINA)
        return q(f, u, v, W, H)
    return p


def musgo(semente=0, barra=2):
    cores = [hexc(h) for h in ("38521f", "527228", "739634", "9cbc4e")]

    def p(f, u, v, W, H):
        if f == "down": return None
        if f != "up" and H > 1 and v >= H - min(H - 1, int(acaso("m", semente, u // 2) * barra) + u % 2): return None
        r = acaso(semente, f, u // 2, v // 2)
        return cores[0] if r < .2 else cores[1] if r < .6 else cores[2] if r < .9 else cores[3]
    return p
