"""Prévia noturna em perspectiva das luzes de lugares_luz.py: os blocos por raio e, por cima, as MESMAS peças do jogo
(texturas dos geradores, o deslocamento de world/luz.ts).

    /usr/bin/python3 art/vilas/lugares_luz_previas.py <pasta de saída> <nome da folha> <lugar> [lugar...]
ISTO NÃO IMITA O VIBRANT VISUALS: a luz dos blocos é aproximada (inundação por cor, com os reforços do jogo) e a das
luzes pontuais é um raio com sombra dura; sem bloom, exposição, reflexo nem névoa volumétrica.
Os salões dos chefes são uma maquete das paredes e do fundo de world/arenas.ts."""
import math, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
import lugares_luz as Z
import vila_kit
import gen_abadia_luz, gen_academia_luz

arr = lambda im: np.asarray(im.convert("RGBA"), np.float32) / 255
ATL = arr(gen_academia_luz.atlas())
FEIXE = arr(gen_abadia_luz.feixe())
CORES = {"ambar": (255, 179, 71), "violeta": (170, 110, 255), "fria": (169, 216, 255), "teal": (60, 225, 220), "turquesa": (80, 255, 190)}
MG = 12                                   # margem em volta, e camadas abaixo do chão
FINOS = ("fence", "_wall", "chain", "candle", "lantern", "torch", "end_rod", "iron_bars", "_pane", "ladder", "web", "lever")
INVISIVEL = ("air", "carpet", "short_grass", "fern", "vine", "button", "plate", "roots", "waterlily", "deadbush", "snow_layer", "tripwire")


def emissor(n, st):
    """(cor, nível) de um bloco que ilumina, e se é uma luz fraca que o jogo reforça (atmosfera.ts)"""
    if "candle" in n:
        return ("ambar", 3 * (st.get("candles", 0) + 1), True)
    if n.startswith("soul_"):
        return ("teal", 10, True)
    if "copper_bulb" in n or "copper_lantern" in n:
        return ("ambar", 12, True)
    for nomes, cor, nivel, fraca in ((("campfire", "lantern", "torch"), "ambar", 15, True), (("magma",), "ambar", 3, True),
                                     (("sea_lantern", "end_rod"), "fria", 15, n == "end_rod"), (("verdant_froglight",), "turquesa", 15, False),
                                     (("pearlescent_froglight", "amethyst_cluster"), "violeta", 15, n == "amethyst_cluster"),
                                     (("crying_obsidian",), "violeta", 10, True), (("shroomlight", "ochre_froglight", "glowstone"), "ambar", 15, False)):
        if n in nomes or (n.endswith("_lantern") and "lantern" in nomes and n != "sea_lantern"):
            return (cor, nivel, fraca)
    return None


def salao(tema):
    """maquete do salão do chefe (arenas.ts): casca, nichos e o fundo. u em x, v em z, centro na origem"""
    par, chao = ("packed_ice", "packed_ice") if tema == "cripta_neve" else ("mud_bricks", "packed_mud")
    M, P, A = 12, 13, 9 if tema == "cripta_neve" else 10
    v = {}
    put = lambda u, h, w, n, **st: v.__setitem__((u, h, w), ("minecraft:" + n, tuple(sorted(st.items()))))
    for u in range(-P, P + 1):
        for w in range(-P, P + 1):
            put(u, 0, w, chao)
            put(u, A + 1, w, par)
            if max(abs(u), abs(w)) == P:
                for h in range(1, A + 1):
                    put(u, h, w, par)
    for u, w in [(s * P, k) for s in (-1, 1) for k in (-5, 5)] + [(k, P) for k in (-5, 5)]:
        for h in (2, 3):
            del v[(u, h, w)]
        for h in (1, 4):
            put(u, h, w, "deepslate_bricks")
        put(u, 2, w, "sea_lantern" if tema == "cripta_neve" else "candle")
    for su in (-1, 1):
        for sv in (-1, 1):
            for h in range(1, A + 1):
                put(su * 9, h, sv * 9, "verdant_froglight" if h == 4 and tema != "cripta_neve" else "deepslate_bricks" if tema != "cripta_neve" else "packed_ice")
    if tema == "cripta_neve":
        for k in range(-M, M + 1, 2):
            for h in range(1 + abs(k * 7) % 3):
                for u, w in ((k, M), (-M, k), (M, k)):
                    put(u, A - h, w, "packed_ice")
        put(0, 1, M, "chest")
    else:
        for u in range(-3, 4):
            put(u, 1, M, "deepslate_bricks")
        for u in (-3, -2, -1, 1, 2, 3):
            put(u, 2, M, "candle", candles=1)
        for h in range(3, 8):
            put(0, h, P, "verdant_froglight")
        for u in (-1, 1):
            put(u, 5, P, "verdant_froglight")
    return v


class Cena:
    def __init__(self, nome):
        self.salao = nome.startswith("salao_")
        if self.salao:
            tema = nome[len("salao_"):]
            tema = "cripta_neve" if tema == "neve" else "cripta_afundada"
            self.v, self.raio = salao(tema), 14
            self.pecas = [{**q, "x": q["u"] + .5, "y": q["h"], "z": q["v"] + .5} for q in Z.SALOES[tema]]
            self.blocos = [[u, h, w, i] for u, h, w, i in Z.SALOES_BLOCOS[tema]]
        else:
            L = next(q for q in Z.lugares() if q.nome == nome)
            self.v, self.raio, self.pecas, self.blocos = dict(L.v), L.raio, L.pecas, L.blocos
            import json, random
            lay = json.loads((Z.E.VIL / f"{nome}_layout.json").read_text())
            g = {q["block"].split(":")[1]: q["weight"] for q in lay["ground"]}
            r = random.Random(3)
            manchas = {}
            trilha = {}
            for p in lay["paths"]:
                (x0, z0), (x1, z1) = p["from"], p["to"]
                n = max(abs(x1 - x0), abs(z1 - z0), 1)
                for i in range(n + 1):
                    for a in (0, 1):
                        for c in (0, 1):
                            trilha[round(x0 + (x1 - x0) * i / n) + a, round(z0 + (z1 - z0) * i / n) + c] = p["block"]
            for x in range(-self.raio, self.raio + 1):
                for z in range(-self.raio, self.raio + 1):
                    if math.hypot(x, z) <= self.raio and (x, 0, z) not in self.v:
                        m = manchas.setdefault((x // 3, z // 3), r.choices(list(g), list(g.values()))[0])
                        self.v[x, 0, z] = (trilha.get((x, z), "minecraft:" + m), ())
        xs, ys, zs = zip(*self.v)
        self.o = np.array([min(xs) - 2, min(min(ys), -1), min(zs) - 2])
        self.tam = (max(xs) - self.o[0] + 3, max(ys) - self.o[1] + 6, max(zs) - self.o[2] + 3)
        self.grade()
        self.LUZ = {False: self.luz(False), True: self.luz(True)}

    def grade(self):
        S = 2
        ids = np.zeros((self.tam[0] * S, self.tam[1] * S, self.tam[2] * S), np.int16)
        nomes, indice = [None], {}
        for (x, y, z), (n, st) in self.v.items():
            n = n[10:]
            if n == "air" or any(k in n for k in INVISIVEL if k != "air") or n.startswith("light"):
                continue
            k = indice.get(n)
            if k is None:
                k = indice[n] = len(nomes)
                nomes.append(n)
            st = dict(st)
            xs, ys, zs = (0, 1), (0, 1), (0, 1)
            if n.endswith("slab") and "double" not in n:
                ys = (1,) if st.get("minecraft:vertical_half") == "top" else (0,)
            elif any(q in n for q in FINOS) and n != "sea_lantern":
                xs, zs = (0,), (0,)
            elif n.endswith("campfire") or n.endswith("trapdoor"):
                ys = (0,)
            X, Y, Zz = np.array([x, y, z]) - self.o
            for a in xs:
                for b in ys:
                    for c in zs:
                        if n.endswith("stairs"):
                            alto = 1 if st.get("upside_down_bit") else 0
                            d = st.get("weirdo_direction", 0)
                            meio = (a == (1 if d == 0 else 0)) if d < 2 else (c == (1 if d == 2 else 0))
                            if b != alto and not meio:
                                continue
                        ids[X * S + a, Y * S + b, Zz * S + c] = k
        self.ids, self.nomes = ids, nomes

    def luz(self, novos):
        shape = tuple(t + 2 for t in self.tam)
        solido = np.zeros(shape, bool)
        fontes = {k: np.zeros(shape, np.int8) for k in CORES}
        reforcos = []
        for (x, y, z), (n, st) in self.v.items():
            n = n[10:]
            p = tuple(np.array([x, y, z]) - self.o + 1)
            e = emissor(n, dict(st))
            if e:
                fontes[e[0]][p] = max(fontes[e[0]][p], e[1])
                if e[2] and not self.salao and not any(math.dist(p, q) < 4 for q in reforcos):
                    reforcos.append(p)
                    fontes[e[0]][p] = 15
            elif not (n == "air" or any(q in n for q in FINOS + INVISIVEL[1:] + ("slab", "stairs", "leaves", "glass", "trapdoor", "water"))):
                solido[p] = True
        out = {}
        for k, a in fontes.items():
            a = a.astype(np.int8)
            if a.any():
                for _ in range(15):
                    m = a.copy()
                    for eixo in range(3):
                        for s in (1, -1):
                            viz = np.roll(a, s, eixo) - 1
                            m = np.where(solido, m, np.maximum(m, viz))
                    a = m
            out[k] = a.astype(np.float32) / 15
        return out


def lanca(grade, olho, d, longe=420):
    S, n = 2, len(d)
    o = np.array(olho, float) * S
    dd = np.where(np.abs(d) < 1e-9, 1e-9, d)
    lim = np.array(grade.shape, float)
    t0, t1 = (0 - o) / dd, (lim - o) / dd
    ent = np.maximum(np.minimum(t0, t1).max(1), 0)
    sai = np.maximum(t0, t1).min(1)
    p = o + dd * (ent + 1e-4)[:, None]
    forma = np.array(grade.shape)
    c = np.clip(np.floor(p).astype(np.int32), 0, forma - 1)
    passo = np.sign(dd).astype(np.int32)
    tdelta = np.abs(1 / dd)
    tmax = ((c + (passo > 0)) - o) / dd
    eixo = np.minimum(t0, t1).argmax(1).astype(np.int8)
    hit = np.zeros(n, np.int16)
    dist = np.full(n, 1e9)
    t = ent.copy()
    vivos = np.nonzero(sai > ent)[0]
    while len(vivos):
        cv = c[vivos]
        k = grade[cv[:, 0], cv[:, 1], cv[:, 2]]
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


def quadro(C, olho, alvo, fov, luzes, larg=760, alt=390):
    """olho e alvo em blocos do lugar (y = 1 é o chão onde se pisa)"""
    olho = np.array(olho, float) - C.o
    alvo = np.array(alvo, float) - C.o
    f = alvo - olho
    f /= np.linalg.norm(f)
    r = np.cross([0, 1, 0], f)
    r /= np.linalg.norm(r)
    cima = np.cross(f, r)
    if cima[1] < 0:
        cima = -cima
    t = math.tan(math.radians(fov) / 2)
    px = (np.arange(larg) + .5) / larg * 2 - 1
    py = 1 - (np.arange(alt) + .5) / alt * 2
    d = f[None, None] + r[None, None] * px[None, :, None] * t + cima[None, None] * py[:, None, None] * t * alt / larg
    d = (d / np.linalg.norm(d, axis=2, keepdims=True)).reshape(-1, 3)
    hit, dist, eixo = lanca(C.ids, olho, d)
    ceu = np.array([16, 19, 28], np.float32)
    img = np.tile(ceu, (len(d), 1)) + np.clip(1 - np.abs(d[:, 1]) * 4, 0, 1)[:, None] * np.array([7, 11, 20])
    plano = 1 - C.o[1]
    desce = d[:, 1] < -1e-3
    tg = np.where(desce, (plano - olho[1]) / np.where(desce, d[:, 1], -1), 1e9)
    chao = desce & (tg < dist) & (tg < 400) & (tg > 0)
    cg = olho + d[chao] * tg[chao][:, None] + C.o
    fora = np.hypot(cg[:, 0], cg[:, 2]) > C.raio - 1
    ch = np.zeros(len(d), bool)
    ch[np.nonzero(chao)[0][fora]] = True
    g = (np.sin(np.floor(cg[fora, 0] / 3) * 12.9 + np.floor(cg[fora, 2] / 3) * 78.2) * 43758.5) % 1
    img[ch] = np.array([20, 30, 30]) * (.8 + .4 * g)[:, None]
    hit = np.where(ch, 0, hit)
    fim = np.where(ch, tg, dist)
    idx = np.nonzero(hit != 0)[0]
    Pt = olho + d[idx] * dist[idx][:, None]
    N = np.zeros((len(idx), 3))
    N[np.arange(len(idx)), eixo[idx]] = -np.sign(d[idx, eixo[idx]])
    cor = np.zeros((len(idx), 3), np.float32)
    emis = np.zeros(len(idx), bool)
    for k in np.unique(hit[idx]):
        nome = C.nomes[k]
        for face in ("up", "side"):
            q = (hit[idx] == k) & ((eixo[idx] == 1) == (face == "up"))
            if not q.any():
                continue
            try:
                T = vila_kit.tex("minecraft:" + nome, face)
            except Exception:
                T = np.full((16, 16, 4), 110, np.float32)
            pp = Pt[q] - N[q] * 1e-3
            if face == "up":
                a, b = pp[:, 0] % 1, pp[:, 2] % 1
            else:
                a = np.where(eixo[idx][q] == 0, pp[:, 2], pp[:, 0]) % 1
                b = 1 - pp[:, 1] % 1
            th, tw = T.shape[:2]
            c = T[(b * th).astype(int).clip(0, th - 1), (a * tw).astype(int).clip(0, tw - 1)]
            rgb = c[:, :3].copy()
            if (T[..., 3] > 100).any():
                rgb[c[:, 3] < 100] = T[..., :3][T[..., 3] > 100].mean(0) * .5
            cor[q] = rgb
        if any(s in nome for s in ("lantern", "froglight", "shroomlight", "campfire", "torch", "candle", "end_rod", "stained_glass", "magma", "amethyst_cluster")):
            emis[hit[idx] == k] = True
    fora_ = np.clip(np.floor(Pt + N * .2).astype(int) + 1, 0, np.array(C.tam) + 1)
    sombra = np.where(N[:, 1] > 0, 1.0, np.where(eixo[idx] == 2, .84, .7))[:, None]
    base = [.13, .15, .22] if C.salao else [.17, .21, .33]
    luz = np.tile(np.array(base, np.float32), (len(idx), 1))
    for nome, rgb in CORES.items():
        l = C.LUZ[luzes][nome][fora_[:, 0], fora_[:, 1], fora_[:, 2]]
        luz += (l ** 2.0)[:, None] * np.array(rgb, np.float32) / 255 * .6
    if luzes:
        # luz pontual: do centro do bloco, com sombra
        for x, y, z, nome in C.blocos:
            fonte = np.array([x, y, z]) - C.o + .5
            alvo_ = Pt + N * .02 - fonte
            L = np.linalg.norm(alvo_, axis=1)
            forca = 11 if nome.endswith("_fraco") else 15
            q = np.nonzero(L < forca)[0]
            if not len(q):
                continue
            u = alvo_[q] / L[q, None]
            h, dd, _ = lanca(C.ids, fonte, u, 20)
            livre = (h == 0) | (dd > L[q] - .06)
            lambert = np.clip(-(u * N[q]).sum(1), 0, 1)
            k = livre * lambert * (1 - L[q] / forca) ** 1.3 * 1.1
            luz[q] += k[:, None] * np.array(CORES[nome.split("_foco_")[1].replace("_fraco", "")], np.float32) / 255
    final = cor * np.minimum(luz, 1.25) * sombra
    final[emis] = cor[emis] * 1.05
    nevoa = 1 - np.exp(-np.maximum(dist[idx] - 30, 0) / 300)
    nevoa[emis] *= .3
    img[idx] = final * (1 - nevoa[:, None]) + ceu * nevoa[:, None]

    if luzes:
        lado = r
        def soma(T, centro, er, mr, eu, mu, alfa, tinta):
            er, eu = np.array(er, float), np.array(eu, float)
            nrm = np.cross(er, eu)
            den = d @ nrm
            den = np.where(np.abs(den) < 1e-6, 1e-6, den)
            tt = ((centro - olho) @ nrm) / den
            q = olho + d * tt[:, None] - centro
            a, b = q @ er / mr, q @ eu / mu
            vis = (tt > .05) & (np.abs(a) < 1) & (np.abs(b) < 1) & (tt < fim + .02)
            th, tw = T.shape[:2]
            c = T[((1 - b[vis]) / 2 * th).astype(int).clip(0, th - 1), ((a[vis] + 1) / 2 * tw).astype(int).clip(0, tw - 1)]
            img[vis] += c[:, :3] * np.array(tinta) * (c[:, 3] * alfa)[:, None] * 255
        for q in C.pecas:
            em = np.array([q["x"], q["y"], q["z"]]) - C.o
            reto = np.linalg.norm(olho - em)
            if math.hypot(*(olho - em)[[0, 2]]) > q["alcance"]:
                continue
            if "dentro" in q:
                x, z, raio, alto = q["dentro"]
                de = olho + C.o
                if math.hypot(de[0] - x - .5, de[2] - z - .5) > raio or de[1] > alto:
                    continue
            tipo, V, alfa = q["id"].split(":")[1], dict(q["vars"]), q["alfa"]
            tinta = (V.get("cr", 1), V.get("cg", 1), V.get("cb", 1))
            if q.get("linha") and q.get("frente"):
                k = min(.5, q["frente"] / reto)
                em = em + (olho - em) * k
                V = {n: val * (1 - k) if n in ("rx", "rz") else val for n, val in V.items()}
            if tipo == "acad_brilho":
                up = np.cross(f, lado)
                soma(ATL[0:64, 0:64], em, lado, V["rx"], up if up[1] > 0 else -up, V["rz"], alfa, tinta)
            elif tipo == "acad_feixe":
                e = np.array([V["dx"], V["dy"], V["dz"]])
                para = olho - em
                para -= e * (para @ e)
                soma(FEIXE, em, e, V["meio"], np.cross(para / np.linalg.norm(para), e), V["larg"], alfa, (.68, .80, 1))
            elif olho[1] > em[1]:
                soma(ATL[0:64, 0:64], em, (1, 0, 0), V["rx"], (0, 0, 1), V["rz"], alfa, tinta)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8).reshape(alt, larg, 3))
    a = np.asarray(im).astype(np.float32)
    aceso = a.mean(2) > 160
    brilho = Image.fromarray((a * aceso[..., None]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(larg / 200))
    return Image.fromarray(np.clip(a + np.asarray(brilho) * .45, 0, 255).astype(np.uint8))


# (olho, alvo, abertura): na altura do jogador (y = 2.6) e de fora
VISTAS = {
    "castelo": [("salão do trono, jogador", (-11, 2.6, -2), (-30, 8, -3), 92), ("de fora, ao longe", (-24, 34, -82), (0, 18, 10), 68)],
    "forte": [("pátio, jogador", (-1, 2.6, -13), (-7, 3, 5), 90), ("de fora", (20, 24, -44), (-2, 2, 2), 68)],
    "acampamento": [("chegada, jogador", (1, 2.6, -14), (0, 2, 2), 84), ("de fora", (14, 16, -30), (0, 1, 0), 68)],
    "cripta_neve": [("chegada, jogador", (0, 2.6, -22), (0, 6, -6), 82), ("de fora", (24, 18, -40), (0, 6, -2), 68)],
    "cripta_afundada": [("chegada, jogador", (0, 2.6, -21), (0, 5, -6), 82), ("de fora", (-24, 18, -38), (0, 5, -2), 68)],
    "herdeiro": [("forja, jogador", (-3, 2.6, -4), (-4, 4, 11), 84), ("vila de fora", (10, 34, -62), (-2, 2, 0), 68)],
    "feerico": [("trono, jogador", (2, 2.6, -24), (0, 8, -4), 84), ("vila de fora", (16, 36, -62), (0, 4, 0), 68)],
    "shadar": [("torre, jogador", (-7, 2.6, -12), (-7, 10, 4), 92), ("vila de fora", (10, 34, -62), (-4, 8, 2), 68)],
    "mudapele": [("fogueira, jogador", (3, 2.6, -24), (4, 3, -4), 84), ("vila de fora", (18, 34, -58), (0, 3, -2), 68)],
    "ventano": [("praça, jogador", (3, 2.6, -18), (0, 13, 8), 90), ("vila de fora", (18, 38, -70), (0, 10, 6), 68)],
    "forjado": [("coração, jogador", (2, 2.6, -18), (0, 5, 4), 84), ("vila de fora", (16, 34, -60), (0, 4, 2), 68)],
    "salao_neve": [("entrada do salão", (0, 2.6, -11), (0, 3.4, 12), 84), ("do meio, alto", (-5, 7, -5), (2, 2, 10), 90)],
    "salao_afundada": [("entrada do salão", (0, 2.6, -11), (0, 3.4, 12), 84), ("do meio, alto", (-5, 7, -5), (2, 2, 10), 90)],
}


def folha(path, linhas, larg=1560):
    prontas = []
    for rot, ims in linhas:
        s = Image.new("RGB", (larg, ims[0].height + 16), (60, 30, 30))
        ImageDraw.Draw(s).text((4, 3), rot, fill=(255, 255, 255))
        for k, i in enumerate(ims):
            s.paste(i, (k * (i.width + 8), 16))
        prontas.append(s)
    out = Image.new("RGB", (larg, sum(s.height + 6 for s in prontas) - 6), (22, 23, 28))
    y = 0
    for s in prontas:
        out.paste(s, (0, y))
        y += s.height + 6
    if out.height > 1590:
        out = out.resize((int(out.width * 1590 / out.height), 1590), Image.LANCZOS)
    out.save(path)
    print(path, out.size)


if __name__ == "__main__":
    saida, nome = Path(sys.argv[1]), sys.argv[2]
    linhas = []
    for lugar in sys.argv[3:]:
        C = Cena(lugar)
        for rot, o, a, fov in VISTAS[lugar]:
            linhas.append((f"{lugar} - {rot}: SEM | COM", [quadro(C, o, a, fov, False), quadro(C, o, a, fov, True)]))
    folha(saida / f"{nome}.png", linhas)
