"""Folhas de revisão dos lugares de poder: blocos por raio em perspectiva, luz por cor e as partículas de luz.
    /usr/bin/python3 art/vilas/lugares_poder_previas.py <pasta de saída> [fogo gelo raio sombra] [--nome sufixo]
A luz é aproximada (inundação por cor); o Vibrant Visuals do jogo não é reproduzido. Nada é clareado."""
import math, random, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parents[1] / "addon/scripts"))
import lugares_poder as LP
import vila_kit
import gen_lugares_poder as G
from estr_comum import ROOT

S = 4
MEIO = 48
N = 2 * MEIO + 1
HT = 52
CORES = {"brasa": (255, 110, 30), "geada": (110, 228, 255), "raio": (160, 80, 255), "lua": (216, 226, 255), "breu": (180, 156, 255)}
FORA = {"fogo": ("sand", "coarse_dirt"), "gelo": ("snow", "snow"), "raio": ("grass_block", "grass_block"), "sombra": ("podzol", "coarse_dirt")}
CONCEITO = {"fogo": ("lugar_fogo_gelo", 0), "gelo": ("lugar_fogo_gelo", 1), "raio": ("lugar_raio_sombra", 0), "sombra": ("lugar_raio_sombra", 1)}


def formas(n, st):
    if n.endswith("_slab"):
        return [(0, 4, 0, 2, 0, 4)]
    if n.endswith("_fence"):
        return [(1, 3, 0, 4, 1, 3)]
    if n.endswith("_wall"):
        return [(1, 3, 0, 4, 1, 3)]
    if n in ("short_grass", "short_dry_grass", "fern"):
        return [(1, 2, 0, 2, 1, 2), (2, 3, 0, 3, 2, 3), (0, 1, 0, 1, 3, 4)]
    return [(0, 4, 0, 4, 0, 4)]


def blocos(nome):
    L = LP.LUGARES[nome]()
    out = {}
    for (u, y, v), (n, st) in L.b.items():
        out[u, y, v] = (n.replace("minecraft:", ""), dict(st))
    a, b = FORA[nome]
    for u in range(-MEIO, MEIO + 1):
        for v in range(-MEIO, MEIO + 1):
            out.setdefault((u, 0, v), (a if LP.ruido(u, v, 5, 91) < .7 else b, {}))
    return L, out


def chave(n, st):
    return f"{n}#{st.get('fendas:fase', 0)}" if n.startswith("fendas:") else n


def monta(b):
    ids = np.zeros((N * S, HT * S, N * S), np.int16)
    nomes, indice = [None], {}
    for (u, y, v), (n, st) in b.items():
        if n.startswith("fendas:luz_"):
            continue
        k = indice.get(chave(n, st))
        if k is None:
            k = indice[chave(n, st)] = len(nomes)
            nomes.append(chave(n, st))
        X, Y, Z = (u + MEIO) * S, y * S, (v + MEIO) * S
        for x0, x1, y0, y1, z0, z1 in formas(n, st):
            ids[X + x0:X + x1, Y + y0:Y + y1, Z + z0:Z + z1] = k
    return ids, nomes


def luzes(b):
    opaco = np.zeros((N, HT, N), bool)
    fontes = {k: [] for k in CORES}
    for (u, y, v), (n, st) in b.items():
        p = (u + MEIO, y, v + MEIO)
        if n.startswith("fendas:luz_foco_"):
            cor = n[len("fendas:luz_foco_"):]
            fontes[cor.split("_")[0]].append((p, G.FOCOS[cor][1]))
        elif n == "fendas:brasa_fenda":
            fontes["brasa"].append((p, 9))
        elif n == "fendas:veio_raio":
            fontes["raio"].append((p, 11))
        elif n == "fendas:gelo_alto":
            fontes["geada"].append((p, G.BLOCOS["gelo_alto"][1]))
            opaco[p] = True
        elif formas(n, st) == [(0, 4, 0, 4, 0, 4)] and "glass" not in n:
            opaco[p] = True
    out = {}
    for cor, fs in fontes.items():
        a = np.zeros((N, HT, N), np.int16)
        for p, e in fs:
            a[p] = max(a[p], e)
        for _ in range(15 if fs else 0):
            viz = np.zeros_like(a)
            for eixo in range(3):
                for passo in (1, -1):
                    np.maximum(viz, np.roll(a, passo, eixo), out=viz)
            # a luz sai do bloco que a emite e não atravessa os outros
            a = np.maximum(a, np.where(opaco, 0, viz - 1))
        out[cor] = np.pad(a.astype(np.float32) / 15, 1)
    return out


def textura(n, face):
    if n.startswith("fendas:"):
        nome, fase = n[7:].split("#")
        fase = int(fase)
        im = G.brasa(fase, 0) if nome == "brasa_fenda" else G.veio(fase, 6) if nome == "veio_raio" else G.claro(fase) if nome == "gelo_alto" else G.gelo(fase)
        return np.asarray(im, np.float32)
    try:
        return vila_kit.tex("minecraft:" + n, face)
    except Exception:
        return np.full((16, 16, 4), 110, np.float32)


CENAS = {}


def cena(nome):
    if nome not in CENAS:
        L, b = blocos(nome)
        CENAS[nome] = (L, *monta(b), luzes(b))
    return CENAS[nome]


def camera(olho, alvo):
    f = np.array(alvo, float) - olho
    f /= np.linalg.norm(f)
    # u cresce para a direita da tela quando se olha para +v
    r = np.array([f[2], 0, -f[0]])
    r = r / np.linalg.norm(r) if np.linalg.norm(r) > 1e-6 else np.array([1.0, 0, 0])
    cima = np.cross(f, r)
    if cima[1] < 0 or (abs(cima[1]) < 1e-6 and cima[2] < 0):
        cima = -cima
    return f, r, cima


def lanca(ids, o, d, longe=320):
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
    hit, dist, t = np.zeros(n, np.int16), np.full(n, 1e9, np.float32), ent.copy()
    vivos = np.nonzero(sai > ent)[0]
    while len(vivos):
        cv = c[vivos]
        k = ids[cv[:, 0], cv[:, 1], cv[:, 2]]
        bateu = k != 0
        iv = vivos[bateu]
        hit[iv], dist[iv] = k[bateu], t[iv]
        vivos = vivos[~bateu]
        if not len(vivos):
            break
        a = tmax[vivos].argmin(1)
        t[vivos] = tmax[vivos, a]
        tmax[vivos, a] += tdelta[vivos, a]
        c[vivos, a] += passo[vivos, a]
        eixo[vivos] = a
        vivos = vivos[(c[vivos, a] >= 0) & (c[vivos, a] < forma[a]) & (t[vivos] < longe * S)]
    return hit, dist / S, eixo


def sprite(fn):
    a = np.asarray(G.pinta(fn), np.float32)
    return a


HALO, FACHO, BAFORADA = sprite(G.halo), sprite(G.facho), sprite(G.baforada)


def quadro(nome, olho, alvo, fov, larg, alt, dia=False):
    """olho e alvo em (u, y, v) do desenho, medidos no meio dos blocos"""
    L, ids, nomes, Lz = cena(nome)
    desl = np.array([MEIO + .5, 0, MEIO + .5])
    o = np.array(olho, float) + desl
    f, r, cima = camera(o, np.array(alvo, float) + desl)
    t = math.tan(math.radians(fov) / 2)
    px = (np.arange(larg) + .5) / larg * 2 - 1
    py = 1 - (np.arange(alt) + .5) / alt * 2
    d = f[None, None] + r[None, None] * px[None, :, None] * t + cima[None, None] * py[:, None, None] * t * alt / larg
    d = (d / np.linalg.norm(d, axis=2, keepdims=True)).reshape(-1, 3)
    hit, dist, eixo = lanca(ids, o, d)
    ceu = np.array([138, 170, 214] if dia else [13, 13, 27], np.float32)
    img = np.tile(ceu, (len(d), 1))
    if not dia:
        rr = np.random.default_rng(4)
        est = rr.random(len(d)) < .0012
        img[est & (d[:, 1] > .02)] = (150, 160, 190)
    idx = np.nonzero(hit)[0]
    P = o + d[idx] * dist[idx][:, None]
    nn = np.zeros((len(idx), 3))
    nn[np.arange(len(idx)), eixo[idx]] = -np.sign(d[idx, eixo[idx]])
    cor = np.zeros((len(idx), 3), np.float32)
    emite = np.zeros(len(idx), np.float32)
    hi, ei = hit[idx], eixo[idx]
    for k in np.unique(hi):
        n = nomes[k]
        for face in ("up", "side"):
            q = (hi == k) & ((ei == 1) == (face == "up"))
            if not q.any():
                continue
            T = textura(n, face)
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
                rgb[buraco] = T[..., :3][T[..., 3] > 100].mean(0) * .6
            if n in ("short_grass",):
                rgb *= np.array([.6, .75, .45])
            cor[q] = rgb
        if n.startswith(("fendas:brasa", "fendas:veio")):
            emite[hi == k] = 1
        elif n.startswith("fendas:gelo_alto"):
            emite[hi == k] = .28                    # emissivo suave do MER
    fora = np.clip(np.floor(P + nn * .2).astype(int) + 1, 0, np.array([N + 1, HT + 1, N + 1]))
    sombra = np.where(nn[:, 1] > 0, 1.0, np.where(ei == 2, .84, .68))[:, None]
    luz = np.full((len(idx), 3), .92, np.float32) if dia else np.tile(np.array([.25, .27, .42], np.float32), (len(idx), 1))
    for c_, rgb in CORES.items():
        l = Lz[c_][fora[:, 0], fora[:, 1], fora[:, 2]]
        luz += (l ** 2.0)[:, None] * np.array(rgb, np.float32) / 255 * (.2 if dia else .95)
    final = cor * np.minimum(luz, 1.2) * sombra
    final = final * (1 - emite[:, None]) + np.minimum(cor * 1.05, 255) * emite[:, None]
    # névoa do horizonte
    nv = np.clip((dist[idx] - 45) / 160, 0, .55)
    final = final * (1 - nv[:, None]) + ceu * nv[:, None]
    img[idx] = final

    def placa(centro, er, mr, eu, mu, T, rgb, alfa, aditivo=True):
        er, eu = np.array(er, float), np.array(eu, float)
        nrm = np.cross(er, eu)
        den = d @ nrm
        den = np.where(np.abs(den) < 1e-6, 1e-6, den)
        tt = ((np.array(centro) - o) @ nrm) / den
        q = o + d * tt[:, None] - centro
        a, c = q @ er / mr, q @ eu / mu
        vis = (tt > .05) & (np.abs(a) < 1) & (np.abs(c) < 1) & (tt < dist + (2.0 if aditivo else .02))
        th, tw = T.shape[:2]
        s = T[((1 - c[vis]) / 2 * th).astype(int).clip(0, th - 1), ((a[vis] + 1) / 2 * tw).astype(int).clip(0, tw - 1)]
        k = s[:, 3:] / 255 * alfa
        tinta = np.array(rgb, np.float32) * 255
        if aditivo:
            img[vis] += tinta * k
        else:
            img[vis] = img[vis] * (1 - k) + tinta * k

    lado = np.cross([0, 1, 0], f)
    lado = lado / np.linalg.norm(lado) if np.linalg.norm(lado) > 1e-6 else np.array([1.0, 0, 0])
    alto = np.cross(f, lado)
    forca = .35 if dia else 1
    meio = np.array([MEIO + .5, 0, MEIO + .5])
    rr = random.Random(8)
    for e in L.efeitos:
        for i in range(max(1, round(e["vida"] / (e["cada"] * .5)))):
            c = meio + np.array([e["u"], e["y"], e["v"]], float)
            k = e["id"].rsplit("_", 1)[1]
            if k == "nevoa":
                c += (rr.uniform(-1, 1), rr.uniform(0, .5), rr.uniform(-1, 1))
                placa(c, lado, 2.8, alto, 1.4, BAFORADA, e["cor"], .3, aditivo=False)
            elif k == "brasa":
                c += (rr.uniform(-1.2, 1.2), rr.uniform(0, 4), rr.uniform(-1.2, 1.2))
                placa(c, lado, .22, alto, .22, HALO, e["cor"], 1.6)
            elif k == "faisca":
                c += (rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))
                placa(c, lado, .25, alto, .25, HALO, e["cor"], 1.6)
            else:
                c += (0, rr.uniform(-.5, .5), 0)
                placa(c, lado, .32, alto, .32, np.asarray(G.pedra_img(), np.float32), (1, 1, 1), 1, aditivo=False)
    for q in L.pecas_luz:
        c = meio + np.array([q["u"], q["y"], q["v"]], float)
        V = q["vars"]
        rgb = (V["r"], V["g"], V["b"])
        if q["id"].endswith("halo"):
            vem = q["frente"] / max(1e-6, np.linalg.norm(o - c)) if q["frente"] else 0
            c2 = c + (o - c) * min(vem, .5)
            placa(c2, lado, V["rx"], alto, V["rz"], HALO, rgb, q["alfa"] * forca)
        else:
            eixo_ = np.array([-V["dx"], V["dy"], V["dz"]])       # x do jogo = -u
            l = np.cross(eixo_, o - c)
            l /= np.linalg.norm(l)
            placa(c, eixo_, V["meio"], l, V["larg"], FACHO, rgb, q["alfa"] * (.45 if dia else 1.1))

    a = np.clip(img, 0, 255).astype(np.uint8).reshape(alt, larg, 3)
    im = Image.fromarray(a)
    if dia:
        return im
    a = a.astype(np.float32)
    aceso = a.max(2) > 185
    brilho = Image.fromarray((a * aceso[..., None]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(larg / 130))
    return Image.fromarray(np.clip(a + np.asarray(brilho) * .45, 0, 255).astype(np.uint8))


def recorte(nome):
    arq, lado = CONCEITO[nome]
    im = Image.open(ROOT / f"docs/concept/magia_mundo/{arq}.webp").convert("RGB")
    w, h = im.size
    return im.crop((0, 0, int(w * .497), h) if lado == 0 else (int(w * .503), 0, w, h))


# câmera parecida com a do desenho: (olho, alvo, abertura)
DESENHO = {"fogo": ((0, 25, -48), (0, 9, 6), 50), "gelo": ((0, 27, -50), (0, 9, 3), 52),
           "raio": ((0, 22, -44), (0, 14, 8), 58), "sombra": ((0, 24, -42), (0, 9, 2), 62)}


def folha(nome, saida):
    olho, alvo, fov = DESENHO[nome]
    c = recorte(nome)
    c = c.resize((int(c.width * 560 / c.height), 560), Image.LANCZOS)
    lw = (1580 - c.width - 12) // 2
    linhas = []
    linhas.append(("desenho | jogo de noite | jogo de dia", [c, quadro(nome, olho, alvo, fov, lw, 560), quadro(nome, olho, alvo, fov, lw, 560, dia=True)]))
    linhas.append(("vista do jogador (a 24 blocos, olhos a 1,6): noite | dia",
                   [quadro(nome, (3, 2.6, -24), (0, 8, 6), 80, 786, 440), quadro(nome, (3, 2.6, -24), (0, 8, 6), 80, 786, 440, dia=True)]))
    longe = ((-34, 9, -74), (0, 12, 4), 56)
    linhas.append(("de longe (80 blocos): noite | dia  ||  de cima (amarelo = arena 21x21, rosa = guardião)",
                   [quadro(nome, *longe, 524, 440), quadro(nome, *longe, 524, 440, dia=True), de_cima(nome, 440)]))
    H = sum(max(i.height for i in ims) + 16 for _, ims in linhas)
    out = Image.new("RGB", (1590, H), (30, 32, 36))
    y = 0
    for rot, ims in linhas:
        ImageDraw.Draw(out).text((4, y + 3), f"LUGAR_{nome.upper()} - {rot}", fill=(255, 255, 255))
        x = 0
        for i in ims:
            out.paste(i, (x, y + 16))
            x += i.width + 6
        y += max(i.height for i in ims) + 16
    k = min(1, 1595 / max(out.size))
    out = out.resize((int(out.width * k), int(out.height * k)), Image.LANCZOS)
    out.save(saida)
    print(saida, out.size)


def de_cima(nome, lado):
    olho, alvo, fov = (0, 120, -.01), (0, 0, 0), 24
    im = quadro(nome, olho, alvo, fov, lado, lado, dia=True)
    L = cena(nome)[0]
    d = ImageDraw.Draw(im)
    desl = np.array([MEIO + .5, 0, MEIO + .5])
    o = np.array(olho, float) + desl
    f, r, cima = camera(o, np.array(alvo, float) + desl)
    t = math.tan(math.radians(fov) / 2)

    def p(u, v):
        q = np.array([u, 1, v], float) + desl - o
        z = q @ f
        return (float((q @ r) / z / t + 1) * lado / 2, float(1 - (q @ cima) / z / t) * lado / 2)
    a, c = LP.ARENA + .5, L.arena_v
    d.line([p(-a, c - a), p(a, c - a), p(a, c + a), p(-a, c + a), p(-a, c - a)], fill=(255, 220, 60), width=2)
    x, y = p(L.guarda[0], L.guarda[2])
    d.ellipse((x - 5, y - 5, x + 5, y + 5), outline=(255, 90, 200), width=3)
    return im


if __name__ == "__main__":
    args = sys.argv[1:]
    sufixo = ""
    if "--nome" in args:
        i = args.index("--nome")
        sufixo = args[i + 1]
        del args[i:i + 2]
    pasta = Path(args[0])
    pasta.mkdir(parents=True, exist_ok=True)
    for nome in args[1:] or list(LP.LUGARES):
        folha(nome, pasta / f"{sufixo}_{nome}.png")
        CENAS.clear()
