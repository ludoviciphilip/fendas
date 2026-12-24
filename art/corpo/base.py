"""Corpo do Fendas: o que é igual para todos os povos (os seis corpos e a pintura da pele). Cada povo é um arquivo art/corpo/<povo>.py.

Coordenadas como no kit das armaduras: frente = -Z, direita do personagem = -X, chão = 0, topo da cabeça = 32. Ossos e pivôs são os do
jogador (geometry.humanoid.custom), então animações, armas e armaduras continuam valendo.

O que passa da caixa do jogador comum (onde a armadura encosta) sai em ossos à parte: `c_<peça>_<osso>` é o volume inteiro, visível sem a
peça, e `k_<peça>_<osso>` é o mesmo volume aparado na caixa comum, visível com ela. Assim nada atravessa a armadura e não sobra buraco."""
import sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "armaduras"))
import kit
from kit import FACES, acaso, hexc, tom
from PIL import Image

PPU = 2
TIPOS = ("m", "f")
PORTES = ("Esguio", "Médio", "Forte")
ALTURAS = (("Baixa", .94), ("Média", 1.0), ("Alta", 1.06))   # só visual, na entidade cliente

# meia-largura e meia-profundidade do tronco (peito, cintura, quadril), braço (borda de dentro, largura, fundura; centro e largura do
# antebraço), perna (borda de fora, borda de dentro, fundura de coxa e de canela) e o quanto o busto sai
M = {
    "m0": dict(peito=(3.25, 1.5), cintura=(2.5, 1.25), quadril=(2.75, 1.5), braco=(3.25, 2.5, 2.5), ante=(5.0, 2.25), coxa=(3.0, -.4, 2.75), canela=(2.75, -.65, 2.25), busto=0),
    "m1": dict(peito=(4.0, 2.0), cintura=(3.25, 1.75), quadril=(3.5, 1.75), braco=(4.0, 3.5, 3.5), ante=(5.75, 3.5), coxa=(3.75, -.1, 3.5), canela=(3.5, -.25, 3.5), busto=0),
    "m2": dict(peito=(5.0, 2.5), cintura=(4.0, 2.25), quadril=(4.0, 2.25), braco=(5.0, 4.5, 4.5), ante=(6.75, 4.0), coxa=(4.5, .1, 4.5), canela=(4.25, 0, 4.0), busto=0),
    # femininos: `mao` = centro da mão, com folga do quadril, para o vão do braço abrir até a ponta dos dedos (vão fechado lê como buraco)
    "f0": dict(peito=(2.75, 1.25), cintura=(2.25, 1.0), quadril=(3.0, 1.25), braco=(2.75, 2.0, 2.0), ante=(4.25, 1.75), mao=4.75, coxa=(3.0, -.3, 2.5), canela=(2.5, -.7, 2.0), busto=.5),
    "f1": dict(peito=(3.5, 1.75), cintura=(2.5, 1.5), quadril=(4.25, 2.0), braco=(3.5, 2.75, 2.75), ante=(5.25, 2.5), mao=6.3, coxa=(4.25, .1, 3.75), canela=(3.25, -.5, 3.0), busto=1.25),
    "f2": dict(peito=(4.5, 2.25), cintura=(3.75, 2.25), quadril=(5.25, 2.75), braco=(4.5, 4.0, 4.0), ante=(6.6, 3.5), mao=7.85, coxa=(5.25, .1, 5.0), canela=(4.25, -.1, 4.0), busto=2.25),
}
CORPOS = tuple(f"{t}{p}" for t in TIPOS for p in range(3))   # índice 0..5: fendas:corpo = 1 + índice + 6 * altura


def pecas(k):
    """caixas do corpo: (osso, parte, de, ate). O lado esquerdo é o espelho do direito"""
    c = M[k]; L = []
    def tronco(parte, hw, hd, y0, y1, frente=None, tras=None):
        L.append(("body", parte, [-hw, y0, -hd if frente is None else frente], [hw, y1, hd if tras is None else tras]))
    tronco("peito", *c["peito"], 18.5, 24)
    if c["busto"]:   # cintura em dois degraus: a curva, e não um vão reto
        tronco("cintura", (c["peito"][0] + c["cintura"][0]) / 2, (c["peito"][1] + c["cintura"][1]) / 2, 17.25, 18.5)
        tronco("cintura", *c["cintura"], 15, 17.25)
    else: tronco("cintura", *c["cintura"], 15, 18.5)
    tronco("quadril", *c["quadril"], 12, 15)
    pw, pd = c["peito"]
    if c["busto"]:
        tronco("busto", pw - .25, pd, 19, 22, frente=-pd - c["busto"], tras=-pd)
        qw, qd = c["quadril"]; tronco("gluteo", qw - .75, qd, 12, 14.5, frente=qd, tras=qd + .5)
    elif k == "m2":
        tronco("peitoral", pw - .5, pd, 20, 23.5, frente=-pd - .5, tras=-pd)
    ix, w, d = c["braco"]; cx, aw = c["ante"]; ad = min(d, aw + .25)
    lado = []
    lado.append(("rightArm", "braco", [-(ix + w), 18, -d / 2], [-ix, 24, d / 2]))
    lado.append(("rightArm", "ante", [-(cx + aw / 2), 15, -ad / 2], [-(cx - aw / 2), 18, ad / 2]))
    mx = c.get("mao", cx)
    lado.append(("rightArm", "mao", [-(mx + aw / 2 - .1), 12, -ad / 2 + .1], [-(mx - aw / 2 + .1), 15, ad / 2 - .1]))
    if k == "m2": lado.append(("rightArm", "ombro", [-(ix + w + .5), 20.5, -d / 2 - .25], [-ix - .5, 24.25, d / 2 + .25]))
    fora, dentro, fd = c["coxa"]; lado.append(("rightLeg", "coxa", [-fora, 6, -fd / 2], [dentro, 12, fd / 2]))
    fora2, dentro2, cd = c["canela"]; lado.append(("rightLeg", "canela", [-fora2, 1, -cd / 2], [dentro2, 6, cd / 2]))
    lado.append(("rightLeg", "pe", [-fora2 - .05, 0, -cd / 2 - .75], [dentro2 + .05, 1.05, cd / 2 + .05]))
    for osso, parte, de, ate in lado:
        L.append((osso, parte, de, ate))
        L.append((osso.replace("right", "left"), parte, [-ate[0], de[1], de[2]], [-de[0], ate[1], ate[2]]))
    return L


# peça de armadura que cobre cada parte
COBRE = dict(peito="peito", cintura="peito", quadril="calca", busto="peito", gluteo="calca", peitoral="peito", braco="peito", ante="peito", mao="peito",
             ombro="peito", coxa="calca", canela="perna", pe="bota")


def apara(osso, de, ate):
    """a mesma caixa dentro da do jogador comum; None = some inteira"""
    lo, hi = [-4, 12, -2], [4, 24, 2]
    if osso.endswith("Arm"):
        # o braço fino ou de ombro estreito vai para dentro da manga (da borda do tronco comum para fora), ou sobra uma lasca ao balançar
        d = min(0, -4 - ate[0]) if osso == "rightArm" else max(0, 4 - de[0])
        de, ate = [de[0] + d, *de[1:]], [ate[0] + d, *ate[1:]]
        lo, hi = ([-8, 12, -2], [-4, 24, 2]) if osso == "rightArm" else ([4, 12, -2], [8, 24, 2])
    if osso.endswith("Leg"): lo, hi = [-4, 0, -2], [4, 12, 2]
    a = [max(v, m) for v, m in zip(de, lo)]; b = [min(v, m) for v, m in zip(ate, hi)]
    return (a, b) if all(y - x > .05 for x, y in zip(a, b)) else None


def caixas(k, lista=None):
    """[(osso final, pai, parte, osso do jogador, de, ate)]"""
    R = []
    for osso, parte, de, ate in lista or pecas(k):
        q = apara(osso, de, ate)
        passa = q is None or any(abs(x - y) > .1 for x, y in zip(q[0] + q[1], de + ate))
        if not passa: R.append((osso, None, parte, osso, de, ate)); continue
        R.append((f"c_{COBRE[parte]}_{osso}", osso, parte, osso, de, ate))
        if q: R.append((f"k_{COBRE[parte]}_{osso}", osso, parte, osso, *q))
    return R


# ---------------------------------------------------------------- textura
def mundo(f, u, v, W, H, de, ate):
    """posição no corpo do centro do pixel (u, v) da face"""
    fu, fv = (u + .5) / W, (v + .5) / H
    (x0, y0, z0), (x1, y1, z1) = de, ate
    lx, ly, lz = x1 - x0, y1 - y0, z1 - z0
    if f == "north": return x1 - fu * lx, y1 - fv * ly, z0
    if f == "south": return x0 + fu * lx, y1 - fv * ly, z1
    if f == "east": return x1, y1 - fv * ly, z1 - fu * lz
    if f == "west": return x0, y1 - fv * ly, z0 + fu * lz
    if f == "up": return x0 + fu * lx, y1, z1 - fv * lz
    return x0 + fu * lx, y0, z0 + fv * lz


def tamanho(f, de, ate):
    dx, dy, dz = (ate[i] - de[i] for i in range(3))
    a, b = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy)}.get(f, (dx, dz))
    return max(1, int(a * PPU + .5)), max(1, int(b * PPU + .5))


def empacota(itens, lado):
    """itens = [(chave, W, H)] -> {chave: (x, y)}; a ordem só depende dos tamanhos, então todas as peles dividem o mesmo desenho"""
    lugar, x, y, alto = {}, 0, 0, 0
    for ch, W, H in sorted(itens, key=lambda q: (-q[2], -q[1], str(q[0]))):
        if x + W > lado: x, y, alto = 0, y + alto, 0
        if y + H > lado: return None
        lugar[ch] = (x, y); x += W; alto = max(alto, H)
    return lugar


def empacota_justo(itens, lado):
    """como `empacota`, mas preenche a sobra das prateleiras de cima antes de abrir outra"""
    lugar, faixas = {}, []   # [y, altura, x livre]
    for ch, W, H in sorted(itens, key=lambda q: (-q[2], -q[1], str(q[0]))):
        fx = next((q for q in faixas if H <= q[1] and q[2] + W <= lado), None)
        if not fx:
            fx = [sum(q[1] for q in faixas), H, 0]; faixas.append(fx)
        lugar[ch] = (fx[2], fx[0]); fx[2] += W
    return lugar


def geometria(ident, ossos, lado):
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": ident, "texture_width": lado[0], "texture_height": lado[1],
            "visible_bounds_width": 5, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos}]}


def cubo(de, ate, uv, giro=None, pivo=None):
    o = {"origin": [round(v, 3) for v in de], "size": [round(b - a, 3) for a, b in zip(de, ate)], "uv": kit._para_o_jogo(uv)}
    if giro:
        o["rotation"] = [giro[0], -giro[1], -giro[2]]; o["pivot"] = pivo
    return o


ESQUELETO = [("root", None, [0, 0, 0]), ("waist", "root", [0, 12, 0]), ("body", "waist", [0, 24, 0]), ("rightArm", "body", [-5, 22, 0]),
             ("leftArm", "body", [5, 22, 0]), ("rightItem", "rightArm", [-6, 15, 1]), ("leftItem", "leftArm", [6, 15, 1]),
             ("rightLeg", "root", [-1.9, 12, 0]), ("leftLeg", "root", [1.9, 12, 0])]


# ---------------------------------------------------------------- pintura da pele e da roupa de baixo
def plano(c, f, u, v, W, H):
    """planos de luz limpos: topo claro, laterais um tom abaixo, fio de sombra na borda"""
    col = tom(c, {"up": .14, "down": -.34, "south": -.05, "east": -.12, "west": -.12}.get(f, 0))
    if f not in ("up", "down"):
        if u in (0, W - 1) and W > 4: col = tom(col, -.16)
        elif u == 1 and f == "north" and W > 6: col = tom(col, .06)
    return col


def pele(k, parte, osso, f, u, v, W, H, de, ate, cor, roupa):
    """um pixel do corpo; `roupa["extra"](q)` deixa o povo repintar por cima (roupa própria, tatuagem, pintas)"""
    atual = _pele(k, parte, osso, f, u, v, W, H, de, ate, cor, roupa)
    if "extra" not in roupa: return atual
    x, y, z = mundo(f, u, v, W, H, de, ate)
    q = SimpleNamespace(x=x, y=y, z=z, ax=abs(x), k=k, fem=k[0] == "f", parte=parte, osso=osso, f=f, u=u, v=v, W=W, H=H, cor=cor, atual=atual,
                        medida=M[k], plano=lambda base: plano(base, f, u, v, W, H))
    novo = roupa["extra"](q)
    return atual if novo is None else novo


def _pele(k, parte, osso, f, u, v, W, H, de, ate, cor, roupa):
    """pele com anatomia discreta e a roupa de baixo, sempre presente"""
    x, y, z = mundo(f, u, v, W, H, de, ate); ax = abs(x); c = M[k]; fem = k[0] == "f"; porte = int(k[1])
    s = plano(cor, f, u, v, W, H); frente, tras = f == "north", f == "south"
    pano, barra, faixa = (hexc(roupa[n]) for n in ("pano", "barra", "faixa"))
    veste = lambda base: plano(base, f, u, v, W, H)
    perto = lambda val, alvo: abs(val - alvo) < .26
    pw, pd = c["peito"]; cw = c["cintura"][0]; qw = c["quadril"][0]
    if parte in ("peito", "cintura", "quadril", "busto", "gluteo", "peitoral"):
        if roupa.get("corrente") and (frente or (parte == "peitoral" and f == "up")):   # corrente fina de prata com um pingente
            elo = int((x + 8) * 2 + y * 2) % 3
            queda = (19.9 if not fem else 22.6) + ax * ((24 - (19.9 if not fem else 22.6)) / (pw - .9))
            if y > 19.5 and ax < pw - .6 and abs(y - queda) < .3 and parte != "cintura":
                return tom(hexc(roupa["corrente"]), 0 if elo else -.38)
            topo = 19.9 if not fem else 22.6
            if ax < .55 and topo - 1.25 < y <= topo - .1: return tom(hexc(roupa["corrente"]), .2 if y > topo - .7 else -.25)
        # calção: cós com fio e costura no meio
        if y < 14.5:
            if y > 14.0: return veste(barra)
            if ax < .3 and y < 13.6 and f in ("north", "south"): return veste(tom(pano, -.3))
            return veste(pano)
        if fem:
            alto = 22.5 if parte != "busto" else 22.0
            if 19 <= y < alto:
                if y < 19.5: return veste(barra)
                if parte == "busto" and frente and ax < .3: return veste(tom(pano, -.35))     # o meio do busto
                if f != "up" and y > alto - .5: return veste(barra)
                return veste(pano)
            if parte == "peito" and y >= 22.5 and pw - 1.4 < ax < pw - .6 and f in ("north", "south", "up"): return veste(pano)   # alças
        if frente:
            if perto(y, 22.75) and .6 < ax < pw - .9: s = tom(s, .14)                  # clavícula
            if perto(y, 22.25) and .9 < ax < pw - 1.2: s = tom(s, -.14)
            if not fem:
                if perto(y, 20.25) and .2 < ax < pw - .8: s = tom(s, -.24)             # peitoral
                if perto(y, 20.75) and .6 < ax < pw - 1.2: s = tom(s, .08)
                if ax < .3 and 20.5 < y < 22.5: s = tom(s, -.14)
            if ax < .3 and 16.75 < y < (19.5 if porte else 19): s = tom(s, -.15)        # linha do abdome
            if not fem and porte == 2 and .4 < ax < 2.1 and (perto(y, 18.75) or perto(y, 17.25)): s = tom(s, -.18)
            if porte == 0 and (perto(y - ax * .35, 17.9) or (not fem and perto(y - ax * .35, 19.0))) and 1.1 < ax < pw - .3: s = tom(s, -.13)   # costelas
            if ax < .3 and perto(y, 16.0): s = tom(cor, -.34)                          # umbigo
        if tras:
            if ax < .3 and 15 < y < 23: s = tom(s, -.18)                               # espinha
            if perto(y + ax * .4, 21.6) and .8 < ax < pw - .5: s = tom(s, -.14)         # omoplatas
        if parte == "busto":
            if f == "up": s = tom(cor, .16)
            elif f == "down": s = tom(cor, -.3)
        if parte == "cintura" and frente and u in (0, W - 1): s = tom(s, -.1)
        return s
    if parte in ("braco", "ante", "mao", "ombro"):
        if parte == "braco" and frente and perto(y, 20.5): s = tom(s, -.07 if porte < 2 else -.18)
        if parte == "ombro" and f not in ("up", "down") and y < 21: s = tom(s, -.2)
        if tras and perto(y, 18.25): s = tom(s, -.2)
        if parte == "ante" and roupa.get("faixas"):                                     # faixas no antebraço, com argola de prata
            if y < 17:
                if y > 16.5: return veste(barra)
                return veste(tom(faixa, -.18) if perto((y * 2 + (x if f in ("north", "south") else z)) % 2.2, .3) else faixa)
        if parte == "mao":
            if roupa.get("faixas") and y > 14.5: return veste(faixa)
            if y < 13.5 and f in ("north", "south") and W > 3 and u % 2 == 1 and u < W - 1: s = tom(cor, -.3)   # dedos
            if perto(y, 13.75) and f in ("north", "south"): s = tom(s, .1)
        return s
    if parte == "coxa":
        if y > 10.0:
            if y < 10.5: return veste(barra)
            return veste(pano)
        if frente and perto(y, 6.25): s = tom(s, -.1)
        if (x if osso == "rightLeg" else -x) > -.5 and f in ("east", "west", "north") and y > 8.5: s = tom(s, -.12)   # sombra entre as pernas
        return s
    if parte == "canela":
        if frente and perto(y, 5.5): s = tom(s, .12)                                    # joelho
        if tras and perto(y, 5.5): s = tom(s, -.18)
        if frente and y < 4.5 and u == W // 2: s = tom(s, .07)
        if roupa.get("faixas") and y < 4.5:                                             # canelas enfaixadas
            if y > 4.0: return veste(barra)
            return veste(tom(faixa, -.2) if (y * 2 + (x if f in ("north", "south") else z) * .9) % 2.4 < .7 else faixa)
        return s
    if parte == "pe":
        if frente and W > 3 and u % 2 == 1: s = tom(cor, -.3)
        if f == "up" and W > 3 and v > H - 3 and u % 2 == 1: s = tom(cor, -.22)
        return tom(s, -.06)
    return s


def caixas_do_povo(k, povo):
    """[(osso final, pai, parte, osso do jogador, de, ate, tinta, giro, pivo)]. O povo pode trocar as caixas (`PECAS(k)`) e acrescentar
    volume próprio (`EXTRAS_CORPO(k)` = [(osso, peça que esconde ou None, de, ate, tinta, giro, pivo)])"""
    R = [(*q, None, None, None) for q in caixas(k, povo.PECAS(k) if hasattr(povo, "PECAS") else None)]
    for osso, peca, de, ate, tinta, giro, pivo in (povo.EXTRAS_CORPO(k) if hasattr(povo, "EXTRAS_CORPO") else ()):
        R.append((f"c_{peca}_{osso}" if peca else osso, osso if peca else None, "extra", osso, de, ate, tinta, giro, pivo))
    return R


def _chaves(C):
    """nome de cada caixa que não muda de um porte para outro"""
    vistas, L = {}, []
    for q in C:
        ch = (q[3], q[2], q[0].startswith("k_")); n = vistas.get(ch, 0); vistas[ch] = n + 1; L.append((*ch, n))
    return L


def corpo(k, povo):
    """(geometria, pintor(cor_da_pele) -> textura, lado) de um dos seis corpos. Com `TEXTURA_POR_TIPO`, os três portes de um tipo dividem
    a mesma textura (desenhada no porte médio)"""
    C = caixas_do_povo(k, povo); roupa = povo.ROUPA
    if getattr(povo, "TEXTURA_POR_TIPO", False):
        ref, donos = {}, {}
        for k_ in (k[0] + "1", k[0] + "2", k[0] + "0"):
            D = caixas_do_povo(k_, povo)
            for ch, q in zip(_chaves(D), D):
                if ch not in ref: ref[ch] = q; donos[ch] = k_
        T = list(ref.values()); K = [donos[c] for c in ref]; indice = {c: i for i, c in enumerate(ref)}; qual = [indice[c] for c in _chaves(C)]
    else:
        T, K, qual = C, [k] * len(C), list(range(len(C)))
    itens = [((i, f), *tamanho(f, q[4], q[5])) for i, q in enumerate(T) for f in FACES]
    lugar = None
    for lado in ((64, 64), (128, 64), (128, 128), (256, 128), (256, 256)):
        x, y, alto, lug = 0, 0, 0, {}
        for ch, W, H in sorted(itens, key=lambda q: (-q[2], -q[1], q[0])):
            if x + W > lado[0]: x, y, alto = 0, y + alto, 0
            if y + H > lado[1]: break
            lug[ch] = (x, y); x += W; alto = max(alto, H)
        else:
            lugar = lug
        if lugar: break
    assert lugar, k
    tam = {ch: (W, H) for ch, W, H in itens}
    uv = [{f: {"uv": list(lugar[(i, f)]), "uv_size": list(tam[(i, f)])} for f in FACES} for i in qual]
    pais = {n: (p, piv) for n, p, piv in ESQUELETO}
    nomes = [n for n, _, _ in ESQUELETO] + sorted({q[0] for q in C if q[1]})
    ossos = []
    for n in nomes:
        pai, piv = pais[n] if n in pais else (next(q[1] for q in C if q[0] == n), pais[next(q[1] for q in C if q[0] == n)][1])
        cs = [cubo(q[4], q[5], uv[i], q[7], q[8]) for i, q in enumerate(C) if q[0] == n]
        ossos.append({"name": n, "pivot": piv, **({"parent": pai} if pai else {}), **({"cubes": cs} if cs else {})})

    def pinta(cor):
        im = Image.new("RGBA", lado)
        for i, (_, _, parte, osso, de, ate, tinta, _, _) in enumerate(T):
            for f in FACES:
                W, H = tam[(i, f)]; X, Y = lugar[(i, f)]
                for v in range(H):
                    for u in range(W):
                        q = tinta(hexc(cor), f, u, v, W, H) if tinta else pele(K[i], parte, osso, f, u, v, W, H, de, ate, hexc(cor), roupa)
                        if q is None: continue
                        if len(q) == 2: q = q[0]   # os materiais do kit marcam o que brilha
                        im.putpixel((X + u, Y + v), tuple(q) + (255,))
        return im
    return geometria(f"geometry.fendas.corpo_{povo.GEO + '_' if hasattr(povo, 'GEO') else ''}{k}", ossos, lado), pinta, lado


def camada(k, povo):
    """camada acesa por cima do corpo (`povo.CAMADA(k)` = [(osso, peça que esconde ou None, de, ate, (W, H), tinta, giro, pivo)]).
    O tamanho na textura é fixo, então os seis corpos dividem as mesmas texturas. Devolve (geometria, pintor(*opções) -> textura)"""
    C = povo.CAMADA(k)
    itens = [(i, *q[4]) for i, q in enumerate(C)]
    lugar = empacota(itens, 64)
    assert lugar is not None and max(lugar[i][1] + h for i, _, h in itens) <= 64, f"camada de {povo.NOME} não cabe"
    ossos = [{"name": n, "pivot": piv, **({"parent": p} if p else {})} for n, p, piv in ESQUELETO]
    ossos.append({"name": "head", "parent": "body", "pivot": [0, 24, 0]})
    pivos = {o["name"]: o["pivot"] for o in ossos}
    for i, (osso, peca, de, ate, (W, H), _, giro, pivo) in enumerate(C):
        nome = f"p_{peca}_{osso}" if peca else osso
        b = next((o for o in ossos if o["name"] == nome), None)
        if not b: b = {"name": nome, "parent": osso, "pivot": pivos[osso]}; ossos.append(b)
        uv = {f: {"uv": list(lugar[i]), "uv_size": [W, H]} for f in FACES}
        b.setdefault("cubes", []).append(cubo(de, ate, uv, giro, pivo))

    def pinta(*opcoes):
        im = Image.new("RGBA", (64, 64))
        for i, q in enumerate(C):
            (W, H), (X, Y) = q[4], lugar[i]
            for v in range(H):
                for u in range(W):
                    c = q[5](*opcoes, u, v)
                    if c is not None: im.putpixel((X + u, Y + v), tuple(c) + (255,))
        return im
    return geometria(f"geometry.fendas.camada_{povo.GEO}_{k}", ossos, (64, 64)), pinta


# ---------------------------------------------------------------- cabeça
# desenho fixo de 64x64, igual para a pele, o rosto, os olhos e a tatuagem de qualquer povo: faces da cabeça em 16x16; o resto é do povo
LADO_CABECA = (64, 64)
NA_CABECA = {"north": (0, 0), "south": (16, 0), "east": (32, 0), "west": (48, 0), "up": (0, 16), "down": (16, 16)}
UV_CABECA = {f: {"uv": list(p), "uv_size": [16, 16]} for f, p in NA_CABECA.items()}


def cola(im, face, linhas, cores, x=0, y=0):
    """desenho à mão numa face da cabeça; '.' não pinta"""
    X, Y = NA_CABECA[face]
    for v, l in enumerate(linhas):
        for u, ch in enumerate(l):
            if ch != "." and 0 <= u + x < 16 and 0 <= v + y < 16: im.putpixel((X + u + x, Y + v + y), tuple(cores[ch]) + (255,))


def cabeca(raca, extras, repete=False):
    """geometria da cabeça de um povo. `extras` = [(de, ate, tinta, giro, pivo)] vai no osso `orelhas`, escondido sob elmo fechado.
    Com `repete`, caixas de mesmo tamanho e material (os pares) usam o mesmo pedaço da textura.
    Devolve (geometria, pintor(cor) -> textura base)"""
    tam = [{f: tamanho(f, e[0], e[1]) for f in FACES} for e in extras]
    igual = {}
    dono = [igual.setdefault((id(e[2]), str(t)), i) if repete else i for i, (e, t) in enumerate(zip(extras, tam))]
    itens = [((i, f), *t[f]) for i, t in enumerate(tam) if dono[i] == i for f in FACES]
    lugar = empacota_justo(itens, 64) if repete else empacota(itens, 64)
    assert lugar is not None and max((lugar[c][1] + h for c, _, h in itens), default=0) <= 32, f"{raca}: extras da cabeça não cabem"
    lugar = {c: (x, y + 32) for c, (x, y) in lugar.items()}
    lugar.update({(i, f): lugar[(dono[i], f)] for i in range(len(extras)) for f in FACES})
    uv = [{f: {"uv": list(lugar[(i, f)]), "uv_size": list(t[f])} for f in FACES} for i, t in enumerate(tam)]
    ossos = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]},
             {"name": "body", "parent": "waist", "pivot": [0, 24, 0]},
             {"name": "head", "parent": "body", "pivot": [0, 24, 0], "cubes": [cubo([-4, 24, -4], [4, 32, 4], UV_CABECA)]},
             {"name": "orelhas", "parent": "head", "pivot": [0, 24, 0], **({"cubes": [cubo(e[0], e[1], uv[i], e[3], e[4]) for i, e in enumerate(extras)]} if extras else {})}]

    def pinta(cor):
        c = hexc(cor); im = Image.new("RGBA", LADO_CABECA)
        for f, (X, Y) in NA_CABECA.items():
            for v in range(16):
                for u in range(16):
                    q = plano(c, f, u, v, 16, 16)
                    if f in ("north", "south", "east", "west"):
                        if v == 0: q = tom(q, .12)
                        elif v >= 14: q = tom(q, -.09 if v == 14 else -.18)
                    im.putpixel((X + u, Y + v), q + (255,))
        for i, (de, ate, tinta, _, _) in enumerate(extras):
            for f in FACES:
                W, H = tam[i][f]; X, Y = lugar[(i, f)]
                for v in range(H):
                    for u in range(W):
                        q = tinta(c, f, u, v, W, H) if dono[i] == i else None
                        if q is None: continue
                        if len(q) == 2: q = q[0]
                        im.putpixel((X + u, Y + v), tuple(q) + (255,))
        return im
    return geometria(f"geometry.fendas.cabeca_{raca}", ossos, LADO_CABECA), pinta


# ---------------------------------------------------------------- rostos e olhos: ajudas comuns aos povos
def metade(linhas, x=()):
    """rosto escrito pela metade esquerda (8 colunas) e espelhado; `x` = [(coluna, linha, letra)] para o que é de um lado só"""
    assert len(linhas) == 16 and all(len(l) == 8 for l in linhas), linhas
    g = [list(l + l[::-1]) for l in linhas]
    for u, v, ch in x: g[v][u] = ch
    return ["".join(l) for l in g]


def mistura(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def cores_rosto(pele_, labio=(150, 80, 90), barba=(62, 40, 28), sobrancelha=None):
    """s/S sombra, l luz, b sobrancelha e cílio, m linha da boca, p lábio, r corado, h/H/g barba, c cicatriz, f sarda, t dente"""
    c = hexc(pele_)
    return dict(s=tom(c, -.13), S=tom(c, -.27), l=tom(c, .14), b=sobrancelha or mistura(c, (28, 18, 20), .7), m=tom(c, -.46),
                p=mistura(tom(c, -.1), labio, .45), r=mistura(c, (214, 92, 96), .3), h=mistura(c, barba, .84), H=mistura(c, tom(barba, -.35), .9),
                g=mistura(c, tom(barba, .35), .8), c=mistura(tom(c, .3), (232, 150, 140), .35), f=mistura(c, (130, 62, 30), .42), t=(232, 228, 220))


def rosto(linhas, cores, lado=2):
    """desenha a frente e a sombra do queixo vista de lado (`lado` = colunas)"""
    def d(im, pele_):
        c = cores(pele_); cola(im, "north", linhas, c)
        for i in range(lado):
            y = 11 + i // 2 + i % 2
            cola(im, "west", ["s"], c, i, y); cola(im, "east", ["s"], c, 15 - i, y)
    return d


def olho(linhas, cores):
    """desenho do olho da esquerda de quem olha (linhas 7 e 8, colunas 2-5); o outro é espelho. Só v e V acendem."""
    def d(im, so_brilho=False):
        for x, l in ((2, linhas), (10, [q[::-1] for q in linhas])):
            cola(im, "north", ["".join(ch if ch in "vV" else "." for ch in q) for q in l] if so_brilho else l, cores, x, 7)
    return d


def carrega(nome):
    import importlib.util
    s = importlib.util.spec_from_file_location("povo_" + nome, Path(__file__).with_name(nome + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def povos():
    """todo art/corpo/<povo>.py com um ID, na ordem do número permanente"""
    L = [(p.stem, carrega(p.stem)) for p in Path(__file__).parent.glob("*.py") if p.stem not in ("base", "previa")]
    return sorted(((n, m) for n, m in L if hasattr(m, "ID")), key=lambda q: q[1].ID)
