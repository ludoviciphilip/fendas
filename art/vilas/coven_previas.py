"""Folhas de revisão do coven: blocos por raio em perspectiva, com luz por cor, névoa e o fogo (textura do jogo).
    /usr/bin/python3 art/vilas/coven_previas.py [conceito chegada alto noites]
A luz é aproximada (inundação por cor); o Vibrant Visuals do jogo não é reproduzido. A mata de fora da obra é um
faz-de-conta do bioma, só para dar o fundo."""
import importlib.util, math, random, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coven as C
import vila_kit
from estr_comum import PREV, ROOT

_s = importlib.util.spec_from_file_location("gen_coven", ROOT / "addon/scripts/gen_coven.py")
GC = importlib.util.module_from_spec(_s)
_s.loader.exec_module(GC)
sys.path.insert(0, str(ROOT / "addon/scripts"))
CONCEITO = ROOT / "docs/concept/magia_mundo/coven_1_1.webp"

m = C.mundo()
S = 4
M = 14                                  # margem de mata natural
N = C.W + 2 * M
HT = C.H + 4
MEIO = C.C + M
CORES = {"verde": (112, 255, 132), "ambar": (255, 165, 66), "violeta": (158, 96, 255)}


def blocos(ritual):
    """(u, y, v) -> (nome, estados) com a mata de fora"""
    out = {}
    r = random.Random(5)
    for (x, y, z), (n, st) in m.g.b.items():
        n = n.replace("minecraft:", "")
        if n != "air":
            out[C.C - x, y, z - C.C] = (n, dict(st))
    for u, y, v in m.velas:
        n, st = out[u, y, v]
        out[u, y, v] = (n, {**st, "lit": ritual})
    lim = C.C + M
    for u in range(-lim, lim + 1):
        for v in range(-lim, lim + 1):
            if math.hypot(u, v) > 36.4:
                out.setdefault((u, C.G, v), ("podzol" if (u * 7 + v * 13) % 5 == 0 else "grass_block", {}))
    for _ in range(420):
        g, raio = r.uniform(-180, 180), r.uniform(39, 50)
        u, v = (round(c) for c in C.polar(g, raio))
        if not C.longe_das_entradas(u, v, 4):
            continue
        alt = r.randint(5, 9) if v < -20 else r.randint(8, 13)
        for y in range(C.G + 1, C.G + alt):
            out.setdefault((u, y, v), ("dark_oak_log", {}))
        for dy, rf in ((-3, 2.0), (-2, 3.0), (-1, 3.0), (0, 2.3), (1, 1.2)):
            for du in range(-3, 4):
                for dv in range(-3, 4):
                    if math.hypot(du, dv) <= rf and abs(u + du) <= lim and abs(v + dv) <= lim:
                        out.setdefault((u + du, C.G + alt + dy, v + dv), ("dark_oak_leaves", {}))
    return {p: q for p, q in out.items() if abs(p[0]) <= lim and abs(p[2]) <= lim and 0 <= p[1] < HT}


def formas(n, st):
    """faixas em sub-blocos (x0,x1,y0,y1,z0,z1)"""
    if n.endswith("_slab"):
        return [(0, 4, 2, 4, 0, 4) if st.get("minecraft:vertical_half") == "top" else (0, 4, 0, 2, 0, 4)]
    if n.endswith("_fence"):
        out = [(1, 3, 0, 4, 1, 3)]
        for k, caixa in (("minecraft:connection_north", (1, 3, 2, 3, 0, 1)), ("minecraft:connection_south", (1, 3, 2, 3, 3, 4)),
                         ("minecraft:connection_west", (3, 4, 2, 3, 1, 3)), ("minecraft:connection_east", (0, 1, 2, 3, 1, 3))):
            if st.get(k):
                out.append(caixa)        # x do desenho é espelhado em relação ao arquivo
        return out
    if n.endswith("_wall"):
        return [(1, 3, 0, 4, 1, 3)]
    if n.endswith("chain"):
        return [(1, 2, 0, 4, 1, 2)]
    if n == "lantern":
        return [(1, 3, 1, 4, 1, 3)]
    if n.endswith("candle"):
        return [(1, 2, 0, 2, 1, 2), (3, 4, 0, 1, 2, 3)][: 1 + (st.get("candles", 0) > 0)]
    if n == "cauldron":
        return [(0, 4, 0, 3, 0, 4)]
    if n == "web" or n in ("fern", "short_dry_grass", "brown_mushroom"):
        return [(1, 3, 0, 2, 1, 2), (2, 3, 1, 3, 2, 3)]
    if n == "chest":
        return [(0, 4, 0, 3, 0, 4)]
    return [(0, 4, 0, 4, 0, 4)]


def monta(b):
    ids = np.zeros((N * S, HT * S, N * S), np.int16)
    nomes, indice = [None], {}
    for (u, y, v), (n, st) in b.items():
        if n == C.FOGO:
            continue
        chave = n + ("#lit" if n.endswith("candle") and st.get("lit") else "")
        k = indice.get(chave)
        if k is None:
            k = indice[chave] = len(nomes)
            nomes.append(chave)
        X, Y, Z = (u + MEIO) * S, y * S, (v + MEIO) * S
        for x0, x1, y0, y1, z0, z1 in formas(n, st):
            ids[X + x0:X + x1, Y + y0:Y + y1, Z + z0:Z + z1] = k
    return ids, nomes


def luzes(b, ritual):
    opaco = np.zeros((N, HT, N), bool)
    fontes = {k: [] for k in CORES}
    for (u, y, v), (n, st) in b.items():
        p = (u + MEIO, y, v + MEIO)
        if n == C.FOGO:
            fontes["verde"].append((p, 15))
        elif n == "lantern":
            fontes["ambar"].append((p, 15))
        elif n.endswith("candle") and st.get("lit"):
            fontes["ambar"].append((p, 3 * (st.get("candles", 0) + 1) + 2))
        elif formas(n, st) == [(0, 4, 0, 4, 0, 4)]:
            opaco[p] = True
    if ritual:
        for u, v, *_ in C.FOGOS:
            fontes["verde"].append(((u + MEIO, C.G + 2, v + MEIO), 15))
    for u, v in ((7, 7), (-7, 7), (7, -7), (-7, -7)):
        fontes["verde"].append(((u + MEIO, C.G + 6, v + MEIO), 15))
    for u, y, v in C.luz_das_pedras(m):
        fontes["verde"].append(((u + MEIO, y, v + MEIO), 15))
    for g in range(20, 360, 45):
        u, v = C.polar(g, 19)
        fontes["violeta"].append(((round(u) + MEIO, C.G + 7, round(v) + MEIO), 15))
    out = {}
    for cor, fs in fontes.items():
        a = np.zeros((N, HT, N), np.int16)
        for p, e in fs:
            a[p] = max(a[p], e)
        for _ in range(15):
            viz = np.zeros_like(a)
            for eixo in range(3):
                for passo in (1, -1):
                    r = np.roll(a, passo, eixo)
                    np.maximum(viz, r, out=viz)
            a = np.where(opaco, a, np.maximum(a, viz - 1))
        out[cor] = np.pad(a.astype(np.float32) / 15, 1)
    return out


def textura(n, face):
    nome, _, lit = n.partition("#")
    try:
        t = vila_kit.tex("minecraft:" + nome, face)
    except Exception:
        t = np.full((16, 16, 4), 110, np.float32)
    if lit:
        t = t.copy()
        t[..., :3] = np.array([255, 200, 90], np.float32)
    return t


CENAS = {}


def cena(ritual):
    if ritual not in CENAS:
        b = blocos(ritual)
        CENAS[ritual] = (*monta(b), luzes(b, ritual), b)
    return CENAS[ritual]


def camera(olho, alvo, fov, larg, alt):
    f = np.array(alvo, float) - olho
    f /= np.linalg.norm(f)
    r = np.array([f[2], 0, -f[0]])
    if np.linalg.norm(r) < 1e-6:
        r = np.array([1.0, 0, 0])
    r /= np.linalg.norm(r)
    cima = np.cross(f, r)
    if cima[1] < 0 or (abs(cima[1]) < 1e-6 and cima[2] < 0):
        cima = -cima
    r = r if r[0] * f[2] - r[2] * f[0] > 0 else -r
    t = math.tan(math.radians(fov) / 2)
    return f, r, cima, t


def projeta(p, olho, alvo, fov, larg, alt):
    f, r, cima, t = camera(olho, alvo, fov, larg, alt)
    d = np.array(p, float) - olho
    z = d @ f
    return ((d @ r) / z / t + 1) * larg / 2, (1 - (d @ cima) / z / (t * alt / larg)) * alt / 2


def lanca(ids, o, d, longe=260):
    n = len(d)
    dd = np.where(np.abs(d) < 1e-9, 1e-9, d).astype(np.float32)
    o = (np.array(o, float) * S).astype(np.float32)
    lim = np.array(ids.shape, np.float32)
    t0 = (0 - o) / dd
    t1 = (lim - o) / dd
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


def quadro(olho, alvo, fov=70, larg=760, alt=430, dia=False, ritual=False):
    """olho e alvo em (u, y, v) do desenho"""
    ids, nomes, L, b = cena(ritual)
    desl = np.array([MEIO, 0, MEIO], float)
    o = np.array(olho, float) + desl
    a_ = np.array(alvo, float) + desl
    f, r, cima, t = camera(o, a_, fov, larg, alt)
    px = (np.arange(larg) + .5) / larg * 2 - 1
    py = 1 - (np.arange(alt) + .5) / alt * 2
    d = f[None, None] + r[None, None] * px[None, :, None] * t + cima[None, None] * py[:, None, None] * t * alt / larg
    d = (d / np.linalg.norm(d, axis=2, keepdims=True)).reshape(-1, 3)
    hit, dist, eixo = lanca(ids, o, d)
    if dia:
        ceu = np.array([128, 140, 164], np.float32)
        cor_nevoa = np.array([150, 134, 176], np.float32)
    else:
        ceu = np.array([20, 15, 34], np.float32)
        cor_nevoa = np.array([104, 62, 152] if ritual else [84, 58, 128], np.float32)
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
            if "leaves" in nome:
                rgb *= np.array([.42, .5, .42])
            cor[q] = rgb
        if nome == "lantern" or nome.endswith("#lit"):
            emite[hi == k] = True
    fora = np.clip(np.floor(P + nn * .2).astype(int) + 1, 0, np.array([N + 1, HT + 1, N + 1]))
    sombra = np.where(nn[:, 1] > 0, 1.0, np.where(ei == 2, .84, .68))[:, None]
    if dia:
        luz = np.ones((len(idx), 3), np.float32) * .88
        forca = .25
    else:
        luz = np.tile(np.array([.30, .28, .50], np.float32), (len(idx), 1))
        forca = 1.0
    for nome, rgb in CORES.items():
        l = L[nome][fora[:, 0], fora[:, 1], fora[:, 2]]
        luz += (l ** 1.9)[:, None] * np.array(rgb, np.float32) / 255 * forca * {"verde": .95, "ambar": .85, "violeta": .65}[nome]
    final = cor * np.minimum(luz, 1.2) * sombra
    final[emite] = np.minimum(cor[emite] * 1.25, 255)
    # névoa: distância a partir do começo dela, mais grossa rente ao chão
    ini, fim, teto = (10, 84, .86) if ritual else (14, 100, .78)
    if dia:
        teto *= .7
    baixa = np.clip(1 - (P[:, 1] - C.G) / 26, .35, 1)
    # a câmera de longe não pode sumir tudo: conta a distância a partir da clareira
    centro = desl + np.array([0, C.G, 0])
    de_fora = max(0.0, np.linalg.norm(o - centro) - 30)
    nv = np.clip((dist[idx] - de_fora - ini) / (fim - ini), 0, 1) * teto * baixa
    longe = np.clip((np.hypot(P[:, 0] - MEIO, P[:, 2] - MEIO) - 20) / 22, 0, 1) * np.clip((P[:, 2] - MEIO + 18) / 30, 0, 1)
    if not dia:
        nv = np.maximum(nv, longe * teto * np.clip(1 - (P[:, 1] - C.G) / 20, 0, 1))
    nv[emite] *= .25
    final = final * (1 - nv[:, None]) + cor_nevoa * nv[:, None]
    img[idx] = final

    def placa(centro_, eixo_r, mr, eixo_u, mu, T, aditivo, alfa):
        eixo_r, eixo_u = np.array(eixo_r, float), np.array(eixo_u, float)
        nrm = np.cross(eixo_r, eixo_u)
        den = d @ nrm
        den = np.where(np.abs(den) < 1e-6, 1e-6, den)
        tt = ((np.array(centro_) - o) @ nrm) / den
        q = o + d * tt[:, None] - centro_
        a, c = q @ eixo_r / mr, q @ eixo_u / mu
        vis = (tt > .05) & (np.abs(a) < 1) & (np.abs(c) < 1) & ((tt < dist + .02) if not aditivo else (tt < dist + 2.5))
        th, tw = T.shape[:2]
        s = T[((1 - c[vis]) / 2 * th).astype(int).clip(0, th - 1), ((a[vis] + 1) / 2 * tw).astype(int).clip(0, tw - 1)]
        if aditivo:
            img[vis] += s[:, :3] * (s[:, 3:] / 255 * alfa)
        else:
            op = s[:, 3] > 100
            alvo_ = np.nonzero(vis)[0][op]
            img[alvo_] = s[op, :3]
            dist[alvo_] = tt[alvo_]

    quadros = [np.asarray(GC.quadro(k), np.float32) for k in range(4)]
    for i, (u, v, tam, _, _) in enumerate(C.FOGOS):
        lf, h = (GC.RITUAL if ritual else GC.COMUM)[tam]
        c = np.array([u + .5, C.G + 1 + h / 32, v + .5]) + desl
        for ang in (.785, -.785):
            placa(c, (math.cos(ang), 0, math.sin(ang)), lf / 32, (0, 1, 0), h / 32, quadros[i % 4], False, 1)
    lado = np.cross([0, 1, 0], f)
    lado = lado / np.linalg.norm(lado) if np.linalg.norm(lado) > 1e-6 else np.array([1.0, 0, 0])
    alto = np.cross(f, lado)
    halo, poca, parede, ambar = (np.asarray(fn(), np.float32) for fn in GC.FOLHA)
    # as mesmas peças e alfas de world/coven.ts (luzesDo), com a força da noite cheia
    forca = (1.4 if ritual else 1) * (.35 if dia else 1)
    g = 1.3 if ritual else 1
    placa(np.array([.5, C.G + (4 if ritual else 3), .5]) + desl, lado, 4 * g, alto, 4 * g, halo, True, .34 * forca)
    placa(np.array([.5, C.G + 1.1, .5]) + desl, (1, 0, 0), 11 * g, (0, 0, 1), 11 * g, poca, True, .2 * forca)
    for dx, y, v, nx, nz in C.faces(m):
        u = -dx
        # nx, nz já estão no jogo (x = -u)
        placa(np.array([u + .5, y, v + .5]) + desl, (nz, 0, nx), 3.5, (0, 1, 0), 6 * g, parede, True, .3 * forca)
    if not ritual and not dia:
        L = C.luar()
        d_ = np.array([-L["rx"], L["ry"], L["rz"]])
        c = np.array([-L["dx"] + .5, L["dy"], L["dz"] + .5]) + desl
        l_ = np.cross(d_, o - c)
        l_ /= np.linalg.norm(l_)
        import gen_abadia_luz
        faixa = np.asarray(gen_abadia_luz.feixe(), np.float32)
        # textura deitada: comprimento na horizontal
        placa(c, d_, L["meio"], l_, L["larg"], faixa, True, .16 * 1.4)
    fontes = [(u, C.G + 6, v) for _, u, v in C.MONOLITOS] if ritual else m.lanternas
    for u, y, v in fontes:
        c = np.array([u + .5, y + .3, v + .5]) + desl
        if ritual:
            c = c + (o - c) * (4 / np.linalg.norm(o - c))
        placa(c, lado, 3 if ritual else 1.4, alto, 3 if ritual else 1.4, ambar, True, (.22 if ritual else .3) * forca)
    if ritual:
        rr = random.Random(3)
        for _ in range(26):
            c = np.array([.5 + rr.uniform(-2.6, 2.6), C.G + 2 + rr.uniform(0, 9), .5 + rr.uniform(-2.6, 2.6)]) + desl
            s = rr.uniform(.18, .5)
            placa(c, lado, s, alto, s, halo, True, .9)

    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8).reshape(alt, larg, 3))
    if dia:
        return im
    a = np.asarray(im).astype(np.float32)
    aceso = a.max(2) > 190
    brilho = Image.fromarray((a * aceso[..., None]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(larg / 130))
    return Image.fromarray(np.clip(a + np.asarray(brilho) * .6, 0, 255).astype(np.uint8))


CONC = ((0, 52, -84), (0, 11, 4), 50)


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
    if out.height > 1590 or out.width > 1590:
        k = min(1590 / out.height, 1590 / out.width)
        out = out.resize((int(out.width * k), int(out.height * k)), Image.LANCZOS)
    PREV.mkdir(exist_ok=True)
    out.save(PREV / nome)
    print(PREV / nome, out.size)


def marcada():
    olho, alvo, fov, lg, al = (0, 150, -.01), (0, 0, 0), 30, 900, 900
    im = quadro(olho, alvo, fov, lg, al, dia=True)
    d = ImageDraw.Draw(im)
    desl = np.array([MEIO, 0, MEIO], float)
    p = lambda u, v, y=C.G + 1: tuple(float(k) for k in projeta(np.array([u, y, v]) + desl, np.array(olho) + desl, np.array(alvo) + desl, fov, lg, al))
    a = C.ARENA
    d.line([p(-a, -a), p(a + 1, -a), p(a + 1, a + 1), p(-a, a + 1), p(-a, -a)], fill=(255, 220, 60), width=3)
    for i, (u, v) in enumerate(C.IRMAS):
        x, y = p(u + .5, v + .5)
        d.ellipse((x - 9, y - 9, x + 9, y + 9), outline=(255, 90, 200), width=3)
        d.text((x + 12, y - 6), f"irma {i + 1}", fill=(255, 160, 230))
    x, y = p(.5, .5)
    d.ellipse((x - 9, y - 9, x + 9, y + 9), outline=(255, 255, 255), width=3)
    for u, v, _ in C.GUARDAS:
        x, y = p(u + .5, v + .5)
        d.rectangle((x - 5, y - 5, x + 5, y + 5), fill=(255, 70, 60))
    for g in C.ENTRADAS:
        x, y = p(*(c + .5 for c in C.polar(g, C.CERCA + 1)))
        d.text((x - 20, y - 6), "entrada", fill=(255, 255, 255))
    d.text((10, 10), f"arena {2 * a + 1}x{2 * a + 1} (amarelo) | irmas (rosa) | centro (branco) | guardas (vermelho)", fill=(255, 255, 255))
    return im


if __name__ == "__main__":
    quer = sys.argv[1:] or ["conceito", "chegada", "alto", "noites"]
    conc = lambda **kw: quadro(*CONC, larg=1100, alt=614, **kw)
    if "conceito" in quer:
        c = Image.open(CONCEITO).convert("RGB")
        folha("coven_conceito.png", [("DESENHO  |  CONSTRUCAO, noite comum", [c, conc()]),
                                     ("CONSTRUCAO, noite de ritual  |  de dia", [conc(ritual=True), conc(dia=True)])])
    if "silhueta" in quer:
        im = conc()
        folha("coven_silhueta.png", [("desenho | construcao", [Image.open(CONCEITO).convert("L").convert("RGB"), im.convert("L").convert("RGB")])])
    if "chegada" in quer:
        folha("coven_chegada.png", [("chegada pela entrada da frente: de longe | no arco", [quadro((0, 8, -56), (0, 10, 0), 70), quadro((0, 5, -36), (0, 8, 4), 80)]),
                                    ("entrada da esquerda | entrada de tras", [quadro((*(v for v in (C.polar(-80, 37)[0],)), 5, C.polar(-80, 37)[1]), (6, 7, 4), 80),
                                                                              quadro((C.polar(-152, 37)[0], 5, C.polar(-152, 37)[1]), (6, 6, -4), 80)]),
                                    ("do fogo olhando as pedras | do fogo olhando as tendas", [quadro((0, 6, -12), (0, 11, 22), 90), quadro((-6, 7, 8), (20, 4, -14), 90)])])
    if "alto" in quer:
        folha("coven_alto.png", [("do alto, com a arena marcada  |  do alto, noite de ritual", [marcada(), quadro((0, 150, -.01), (0, 0, 0), 30, 900, 900, ritual=True)])])
    if "noites" in quer:
        v = ((-22, 17, -36), (0, 8, 6), 70)
        folha("coven_noites.png", [("noite comum  |  noite de ritual", [quadro(*v), quadro(*v, ritual=True)]),
                                   ("de perto: comum | ritual", [quadro((6, 8, -13), (-3, 9, 14), 85), quadro((6, 8, -13), (-3, 9, 14), 85, ritual=True)])])
