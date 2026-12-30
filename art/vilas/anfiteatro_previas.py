"""Folhas de revisão do anfiteatro: blocos por raio em perspectiva, texturas do jogo, luz de bloco por cor.
    /usr/bin/python3 art/vilas/anfiteatro_previas.py [alvo chegada centro longe alto mascaras]
A luz é aproximada (o Vibrant Visuals do jogo não é reproduzido); a mata além do raio 34 é um faz-de-conta do bioma.
Câmeras em coordenadas locais do jogo (dx, dy, dz): centro da arena em 0, olhar para +z = para o muro."""
import math, random, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anfiteatro as A
import vila_kit
from estr_comum import PREV, ROOT

ALVO = ROOT / "docs/concept/chefe_rostos/teatro_aberto.jpg"
m = A.mundo()
S, M = 4, 30
N = A.W + 2 * M
HT = A.H + 4
OFF = np.array([A.C + M + .5, A.G + 1, A.C + M + .5])          # local (0,0,0) -> grade
COR_MASCARA = {"riso": (255, 196, 58), "choro": (70, 150, 255), "furia": (255, 98, 24)}


def blocos(acesa):
    out = {}
    for (x, y, z), (n, st) in m.g.b.items():
        n = n.replace("minecraft:", "")
        if n != "air":
            out[x + M, y, z + M] = (n, dict(st))
    for nome, lista in m.mascaras.items():
        if nome == acesa or acesa == "todas":
            for u, y, v in lista:
                out[A.C - u + M, y, A.C + v + M] = ("#" + nome, {})
    r = random.Random(5)
    c = A.C + M
    for x in range(N):
        for z in range(N):
            d = math.hypot(x - c, z - c)
            if (x, A.G, z) not in out and not (d < A.CHAO_R):
                out[x, A.G, z] = ("podzol" if (x * 7 + z * 13) % 5 == 0 else "grass_block", {})
    postas = []
    for _ in range(2600):
        x, z = r.randrange(3, N - 3), r.randrange(3, N - 3)
        u, v = c - x, z - c
        if math.hypot(u, v) < 36 or (v < -25 and abs(u) < 5) or any(abs(x - a) + abs(z - b) < 6 for a, b in postas):
            continue
        postas.append((x, z))
        tronco, folha = r.choice((("spruce_log", "spruce_leaves"), ("dark_oak_log", "dark_oak_leaves"), ("oak_log", "oak_leaves")))
        alt = r.randint(6, 11)
        for y in range(A.G + 1, A.G + alt):
            out.setdefault((x, y, z), (tronco, {}))
        for dy, rf in ((-3, 2.0), (-2, 3.0), (-1, 2.6), (0, 2.0), (1, 1.0)):
            for i in range(-3, 4):
                for k in range(-3, 4):
                    if math.hypot(i, k) <= rf and 0 <= x + i < N and 0 <= z + k < N:
                        out.setdefault((x + i, A.G + alt + dy, z + k), (folha, {}))
    return out


def formas(n, st):
    """faixas em quartos de bloco (x0,x1,y0,y1,z0,z1)"""
    if n.endswith("_slab"):
        return [(0, 4, 2, 4, 0, 4) if st.get("minecraft:vertical_half") == "top" else (0, 4, 0, 2, 0, 4)]
    if n.endswith("_stairs"):
        alto = {0: (2, 4, 0, 4), 1: (0, 2, 0, 4), 2: (0, 4, 2, 4), 3: (0, 4, 0, 2)}[st.get("weirdo_direction", 0)]
        base, topo = ((2, 4), (0, 2)) if st.get("upside_down_bit") else ((0, 2), (2, 4))
        return [(0, 4, *base, 0, 4), (alto[0], alto[1], *topo, alto[2], alto[3])]
    if n.endswith("_wall") or n.endswith("_fence"):
        return [(1, 3, 0, 4, 1, 3)]
    if n == "lantern":
        return [(1, 3, 0, 3, 1, 3)]
    if n == "campfire":
        return [(0, 4, 0, 1, 0, 4), (1, 3, 1, 4, 1, 3)]
    if n == "vine":
        return [(0, 4, 0, 4, 3, 4)]
    if n == "chest":
        return [(0, 4, 0, 3, 0, 4)]
    return [(0, 4, 0, 4, 0, 4)]


def monta(b):
    ids = np.zeros((N * S, HT * S, N * S), np.int16)
    nomes, indice = [None], {}
    for (x, y, z), (n, st) in b.items():
        if y >= HT:
            continue
        k = indice.get(n)
        if k is None:
            k = indice[n] = len(nomes)
            nomes.append(n)
        for x0, x1, y0, y1, z0, z1 in formas(n, st):
            ids[x * S + x0:x * S + x1, y * S + y0:y * S + y1, z * S + z0:z * S + z1] = k
    return ids, nomes


def luzes(acesa):
    op = A.grade_opaca(m)
    mapas = {}
    fontes = {"quente": [(p, 15) for p, _ in A.fontes_visiveis(m)] + [((u, y, v), 15) for u, y, v, c in m.luzes if c == 1],
              "fria": [((u, y, v), 13 if (y == A.G + 14 and v == 13) else 15) for u, y, v, c in m.luzes if c == 0]}
    for nome, lista in m.mascaras.items():
        fontes[nome] = [((u, y, v - 1), 9) for u, y, v in lista] if nome == acesa or acesa == "todas" else []
    for k, fs in fontes.items():
        luz = np.zeros((A.W, A.H, A.D), np.int8)
        A.espalha(op, fs, luz)
        g = np.zeros((N + 2, HT + 2, N + 2), np.float32)
        # o mapa vem em (u + C); a grade do desenho usa x = C - u
        g[M + 1:M + 1 + A.W, 1:1 + A.H, M + 1:M + 1 + A.D] = luz[::-1] / 15
        mapas[k] = g
    return mapas


CENAS = {}


def cena(acesa):
    if acesa not in CENAS:
        b = blocos(acesa)
        CENAS[acesa] = (*monta(b), luzes(acesa))
    return CENAS[acesa]


def lanca(ids, o, d, longe=330):
    n = len(d)
    dd = np.where(np.abs(d) < 1e-9, 1e-9, d).astype(np.float32)
    o = (np.array(o, float) * S).astype(np.float32)
    lim = np.array(ids.shape, np.float32)
    t0, t1 = (0 - o) / dd, (lim - o) / dd
    ent = np.maximum(np.minimum(t0, t1).max(1), 0)
    sai = np.maximum(t0, t1).min(1)
    p = o + dd * (ent + 1e-3)[:, None]
    forma = np.array(ids.shape, np.int32)
    c = np.clip(np.floor(p).astype(np.int32), 0, forma - 1)
    passo = np.sign(dd).astype(np.int32)
    tdelta = np.abs(1 / dd)
    tmax = ((c + (passo > 0)) - o) / dd
    eixo = np.minimum(t0, t1).argmax(1).astype(np.int8)
    hit = np.zeros(n, np.int16)
    dist = np.full(n, 1e9, np.float32)
    t = ent.copy()
    vivos = np.nonzero(sai > ent)[0]
    while len(vivos):
        cv = c[vivos]
        k = ids[cv[:, 0], cv[:, 1], cv[:, 2]]
        bateu = k != 0
        iv = vivos[bateu]
        hit[iv] = k[bateu]
        dist[iv] = t[iv]
        vivos = vivos[~bateu]
        if not len(vivos):
            break
        a = tmax[vivos].argmin(1)
        t[vivos] = tmax[vivos, a]
        tmax[vivos, a] += tdelta[vivos, a]
        c[vivos, a] += passo[vivos, a]
        eixo[vivos] = a
        dentro = (c[vivos, a] >= 0) & (c[vivos, a] < forma[a]) & (t[vivos] < longe * S)
        vivos = vivos[dentro]
    return hit, dist / S, eixo


BASE = {"vine": "vine", "podzol": "podzol"}


def textura(n, face):
    if n.startswith("#"):
        t = np.zeros((16, 16, 4), np.float32) + 255
        yy, xx = np.mgrid[0:16, 0:16]
        k = 1 - .28 * (np.hypot(xx - 7.5, yy - 7.5) / 10.6)
        t[..., :3] = np.array(COR_MASCARA[n[1:]], np.float32) * k[..., None] + 30 * (k[..., None] - .72) * 3
        return t.clip(0, 255)
    return vila_kit.tex("minecraft:" + n, face)


def quadro(olho, alvo, fov=70, larg=780, alt=440, dia=False, acesa=None):
    ids, nomes, L = cena(acesa)
    o = np.array(olho, float) + OFF
    f = np.array(alvo, float) + OFF - o
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0]) if abs(f[1]) < .999 else np.array([-1.0, 0, 0])
    r /= np.linalg.norm(r)
    cima = np.cross(r, f)
    t = math.tan(math.radians(fov) / 2)
    px = (np.arange(larg) + .5) / larg * 2 - 1
    py = 1 - (np.arange(alt) + .5) / alt * 2
    d = f[None, None] + r[None, None] * px[None, :, None] * t + cima[None, None] * py[:, None, None] * t * alt / larg
    d = (d / np.linalg.norm(d, axis=2, keepdims=True)).reshape(-1, 3)
    hit, dist, eixo = lanca(ids, o, d)
    ceu = np.array([146, 164, 190] if dia else [15, 18, 34], np.float32)
    nevoa = np.array([170, 184, 200] if dia else [46, 58, 82], np.float32)
    img = np.tile(ceu, (len(d), 1))
    idx = np.nonzero(hit)[0]
    P = o + d[idx] * dist[idx][:, None]
    nn = np.zeros((len(idx), 3))
    nn[np.arange(len(idx)), eixo[idx]] = -np.sign(d[idx, eixo[idx]])
    cor = np.zeros((len(idx), 3), np.float32)
    emite = np.zeros(len(idx), bool)
    hi, ei = hit[idx], eixo[idx]
    for k in np.unique(hi):
        nome = nomes[k]
        for face in ("up", "side"):
            q = (hi == k) & ((ei == 1) == (face == "up"))
            if not q.any():
                continue
            T = textura(nome, face)
            pp = P[q] - nn[q] * 1e-3
            if face == "up":
                a, c = pp[:, 0] % 1, pp[:, 2] % 1
            else:
                a = np.where(ei[q] == 0, pp[:, 2], pp[:, 0]) % 1
                c = 1 - pp[:, 1] % 1
            th, tw = T.shape[:2]
            s = T[(c * th).astype(int).clip(0, th - 1), (a * tw).astype(int).clip(0, tw - 1)]
            rgb = s[:, :3].copy()
            buraco = s[:, 3] < 100
            if buraco.any() and (T[..., 3] > 100).any():
                rgb[buraco] = T[..., :3][T[..., 3] > 100].mean(0) * .55
            if "leaves" in nome or nome == "vine":
                rgb *= np.array([.62, .7, .6])
            cor[q] = rgb
        if nome.startswith("#") or nome == "lantern":
            emite[hi == k] = True
    fora = np.clip(np.floor(P + nn * .2).astype(int) + 1, 0, np.array([N + 1, HT + 1, N + 1]))
    sombra = np.where(nn[:, 1] > 0, 1.0, np.where(ei == 2, .84, .68))[:, None]
    if dia:
        luz = np.ones((len(idx), 3), np.float32) * .92
        forca = .2
    else:
        luz = np.tile(np.array([.25, .30, .46], np.float32), (len(idx), 1))
        forca = 1.0
    cores = {"quente": ((255, 162, 72), .95), "fria": ((150, 185, 255), .36), "riso": (COR_MASCARA["riso"], 1.0),
             "choro": (COR_MASCARA["choro"], 1.0), "furia": (COR_MASCARA["furia"], 1.0)}
    for nome, (rgb, k) in cores.items():
        l = L[nome][fora[:, 0], fora[:, 1], fora[:, 2]]
        luz += (l ** 2.1)[:, None] * np.array(rgb, np.float32) / 255 * forca * k
    final = cor * np.minimum(luz, 1.25) * sombra
    final[emite] = np.minimum(cor[emite] * 1.15, 255)
    centro = OFF
    de_fora = max(0.0, np.linalg.norm(o - centro) - 36)
    nv = np.clip((dist[idx] - de_fora - 26) / 130, 0, 1) * (.55 if dia else .7)
    nv[emite] *= .2
    final = final * (1 - nv[:, None]) + nevoa * nv[:, None]
    img[idx] = final
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8).reshape(alt, larg, 3))
    if dia:
        return im
    a = np.asarray(im).astype(np.float32)
    forte = (a.max(2) > 185)
    brilho = Image.fromarray((a * forte[..., None]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(larg / 150))
    return Image.fromarray(np.clip(a + np.asarray(brilho) * .45, 0, 255).astype(np.uint8))


def folha(nome, linhas, larg=1560):
    prontas = []
    for rot, ims in linhas:
        cada = (larg - 8 * (len(ims) - 1)) // len(ims)
        ims = [i.resize((cada, int(i.height * cada / i.width)), Image.LANCZOS) for i in ims]
        s = Image.new("RGB", (larg, max(i.height for i in ims) + 16), (22, 23, 28))
        ImageDraw.Draw(s).text((4, 3), rot, fill=(255, 255, 255))
        for k, i in enumerate(ims):
            s.paste(i, (k * (cada + 8), 16))
        prontas.append(s)
    out = Image.new("RGB", (larg, sum(s.height + 6 for s in prontas) - 6), (22, 23, 28))
    y = 0
    for s in prontas:
        out.paste(s, (0, y))
        y += s.height + 6
    if out.height > 1590:
        out = out.resize((int(out.width * 1590 / out.height), 1590), Image.LANCZOS)
    PREV.mkdir(exist_ok=True)
    out.save(PREV / nome)
    print(PREV / nome, out.size, flush=True)


# o ângulo do alvo: de cima da mata, da frente e um pouco à direita de quem entra, o muro ao fundo à direita
VISTA_ALVO = ((23, 40, -62), (0, 9, -5), 69)
ENTRADA = ((0, 1.6, -37), (0, 6, 16), 70)
CENTRO = ((0, 1.6, -1), (0, 9.5, 19), 82)
LONGE = ((-30, 27, -66), (0, 8, 6), 46)

if __name__ == "__main__":
    quer = sys.argv[1:] or ["alvo", "chegada", "centro", "longe", "alto", "mascaras"]
    Q = lambda v, **kw: quadro(v[0], v[1], v[2], **kw)
    if "alvo" in quer:
        folha("anfiteatro3_alvo.png", [("ALVO  |  construcao, noite (mascaras apagadas)", [Image.open(ALVO).convert("RGB"), Q(VISTA_ALVO)]),
                                      ("noite, riso aceso  |  de dia", [Q(VISTA_ALVO, acesa="riso"), Q(VISTA_ALVO, dia=True)])])
    if "chegada" in quer:
        folha("anfiteatro3_chegada.png", [("da entrada: noite | dia", [Q(ENTRADA), Q(ENTRADA, dia=True)]),
                                         ("no vao, olhando o assento: noite | dia", [quadro((0, 1.6, -14), (0, 3, 16), 62), quadro((0, 1.6, -14), (0, 3, 16), 62, dia=True)])])
    if "centro" in quer:
        folha("anfiteatro3_centro.png", [("do centro: noite apagadas | choro aceso", [Q(CENTRO), Q(CENTRO, acesa="choro")]),
                                        ("do centro: furia acesa | dia", [Q(CENTRO, acesa="furia"), Q(CENTRO, dia=True)]),
                                        ("do centro olhando a entrada | do palco olhando a arquibancada", [quadro((0, 1.6, 4), (0, 3, -20), 85), quadro((-9, 5, 17), (8, 0, -10), 85)])])
    if "longe" in quer:
        folha("anfiteatro3_longe.png", [("de longe, acima das arvores: noite (riso) | dia", [Q(LONGE, acesa="riso"), Q(LONGE, dia=True)]),
                                       ("por tras e de lado: dia", [quadro((50, 24, 40), (0, 6, 0), 55, dia=True), quadro((-55, 20, -5), (0, 6, 0), 55, dia=True)])])
    if "alto" in quer:
        folha("anfiteatro3_alto.png", [("de cima: dia | noite", [quadro((0, 100, -.01), (0, 0, 0), 40, 760, 760, dia=True), quadro((0, 100, -.01), (0, 0, 0), 40, 760, 760)])])
    if "mascaras" in quer:
        linhas = []
        for dia, rot in ((False, "noite"), (True, "dia")):
            linhas.append((f"a 40 blocos, {rot}: riso | choro | furia",
                           [quadro((0, 1.6, -22), (dx, 14 + 2 * (n == "choro"), 18), 25, 500, 500, dia=dia, acesa=n) for n, dx in (("riso", 14), ("choro", 0), ("furia", -14))]))
        linhas.append(("a 40 blocos, noite, as tres juntas (acesas | apagadas)", [quadro((0, 1.6, -22), (0, 12, 18), 46, 780, 340, acesa="todas"), quadro((0, 1.6, -22), (0, 12, 18), 46, 780, 340)]))
        folha("anfiteatro3_mascaras.png", linhas)
