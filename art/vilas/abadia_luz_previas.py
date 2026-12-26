"""Prévia noturna em perspectiva da iluminação da Abadia: blocos por raio, e por cima as MESMAS partículas do jogo
(textura de gen_abadia_luz.py, posições, tamanhos e alfas de abadia.py), somadas com teste de profundidade.

    /usr/bin/python3 art/vilas/abadia_luz_previas.py <pasta da textura/RP> [vistas...]
A luz dos blocos é aproximada (inundação por cor, como no gerador); o Vibrant Visuals do jogo não é reproduzido."""
import math, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import abadia as A
import vila_kit
from estr_comum import AIR, PREV, ROOT

RP = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "addon/RP"
ATLAS = np.asarray(Image.open(RP / "textures/particle/fendas_abadia_luz.png").convert("RGBA"), np.float32) / 255
TEXS = {"feixe": ATLAS[0:64, 0:256], "reflexo": ATLAS[64:192, 0:128], "sino": ATLAS[64:128, 128:192]}

m = A.mundo()
W, H, D = A.W, A.H, A.D
S = 2                                                   # sub-blocos por bloco (degraus e lajes)
CORES = {"ambar": (255, 179, 71), "teal": (31, 214, 208), "fria": (169, 216, 255), "sino": (255, 179, 71)}


def monta(luz_sino):
    ids = np.zeros((W * S, H * S, D * S), np.int16)
    nomes = [None]
    indice = {}
    for (x, y, z), (n, st) in m.g.b.items():
        u = W - 1 - x
        n = n[10:]
        if n == "air" or n.endswith("carpet") or n.startswith("luz_"):
            continue
        k = indice.get(n)
        if k is None:
            k = indice[n] = len(nomes)
            nomes.append(n)
        xs, ys, zs = (0, 1), (0, 1), (0, 1)
        st = dict(st)
        if n.endswith("slab"):
            ys = (1,) if st.get("minecraft:vertical_half") == "top" or st.get("top_slot_bit") else (0,)
        elif n.endswith("_wall") or n.endswith("fence") or n in ("iron_chain", "iron_bars", "candle", "lantern", "soul_lantern", "bell"):
            xs, zs = (0,), (0,)
        elif any(s in n for s in ("grass", "fern")) and n != "grass_block" or n in ("waterlily",):
            continue
        for a in xs:
            for b in ys:
                for c in zs:
                    if n.endswith("stairs"):
                        alto = 1 if st.get("upside_down_bit") else 0
                        d = st.get("weirdo_direction", 0)          # 0 leste(+x arq) 1 oeste 2 sul 3 norte
                        meio = (a == (0 if d == 0 else 1)) if d < 2 else (c == (1 if d == 2 else 0))
                        # a = 0 é o lado -u (arquivo +x)
                        if b != alto and not meio:
                            continue
                    ids[u * S + a, y * S + b, z * S + c] = k
    return ids, nomes


ids, NOMES = monta(True)


def mapa_de_luz():
    g = m.g.b
    solido = {p for p, (n, _) in g.items() if A.opaco(n[10:])}
    fontes = {k: [] for k in CORES}
    for p, (n, st) in g.items():
        n = n[10:]
        e = A.emissor(n, st)
        if e:
            fontes["teal" if n == "soul_lantern" else "fria" if n == "sea_lantern" else "ambar"].append((p, e))
    for p, c in m.luzes:
        fontes[("ambar", "teal", "fria")[c]].append((p, 15))
    for u, y, v, c in m.coloridas:
        fontes[("ambar", "teal", "fria")[c]].append(((W - 1 - u, y, v), 15))
    u, y, v = m.sino
    sino = ((W - 1 - u, y - 1, v), 11)
    out = {}
    for k in CORES:
        luz = {}
        A.espalha(luz, solido, [sino] if k == "sino" else fontes[k])
        arr = np.zeros((W + 2, H + 2, D + 2), np.float32)
        for (x, y, z), l in luz.items():
            arr[W - 1 - x + 1, y + 1, z + 1] = l / 15
        out[k] = arr
    return out


LUZ = mapa_de_luz()
EMITE = ("sea_lantern", "lantern", "soul_lantern", "candle")


def textura(n, face):
    nome = n
    try:
        t = vila_kit.tex("minecraft:" + nome, face)
    except Exception:
        t = np.full((16, 16, 4), 110, np.float32)
    return t


def pinhole(olho, alvo, fov, larg, alt):
    f = np.array(alvo, float) - olho
    f /= np.linalg.norm(f)
    r = np.array([f[2], 0, -f[0]])
    r /= np.linalg.norm(r)
    r = r if np.dot(r, np.cross([0, 1, 0], f)) > 0 else -r        # olhando +v, a direita é +u
    cima = np.cross(f, r)
    t = math.tan(math.radians(fov) / 2)
    px = (np.arange(larg) + .5) / larg * 2 - 1
    py = 1 - (np.arange(alt) + .5) / alt * 2
    d = f[None, None] + r[None, None] * px[None, :, None] * t + cima[None, None] * py[:, None, None] * t * alt / larg
    d = d / np.linalg.norm(d, axis=2, keepdims=True)
    return d.reshape(-1, 3), f


def lanca(olho, d, longe=230):
    """DDA na grade de sub-blocos: id, distância, face (eixo, sinal) e ponto de cada raio"""
    n = len(d)
    o = np.array(olho, float) * S
    dd = np.where(np.abs(d) < 1e-9, 1e-9, d)
    lim = np.array(ids.shape, float)
    t0 = (0 - o) / dd
    t1 = (lim - o) / dd
    ent = np.maximum(np.minimum(t0, t1).max(1), 0)
    sai = np.maximum(t0, t1).min(1)
    p = o + dd * (ent + 1e-4)[:, None]
    c = np.clip(np.floor(p).astype(np.int32), 0, np.array(ids.shape) - 1)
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
        dentro = (c[vivos, a] >= 0) & (c[vivos, a] < np.array(ids.shape)[a]) & (t[vivos] < longe * S)
        vivos = vivos[dentro]
    return hit, dist / S, eixo


def quadro(olho, alvo, fov=80, larg=760, alt=430, luzes=True, dia=False, forca=1.0):
    olho = np.array(olho, float)
    d, frente = pinhole(olho, alvo, fov, larg, alt)
    hit, dist, eixo = lanca(olho, d)
    n = len(d)
    ceu = np.array([34, 42, 62] if not dia else [128, 146, 168], np.float32)
    img = np.tile(ceu, (n, 1))
    img += (np.clip(d[:, 1], 0, 1)[:, None] * -10)
    tem = hit != 0
    idx = np.nonzero(tem)[0]
    P = olho + d[idx] * dist[idx][:, None]
    N = np.zeros((len(idx), 3))
    N[np.arange(len(idx)), eixo[idx]] = -np.sign(d[idx, eixo[idx]])
    cor = np.zeros((len(idx), 3), np.float32)
    emissivo = np.zeros(len(idx), bool)
    for k in np.unique(hit[idx]):
        nome = NOMES[k]
        for face in ("up", "side"):
            q = (hit[idx] == k) & ((eixo[idx] == 1) == (face == "up"))
            if not q.any():
                continue
            T = textura(nome, face)
            pp = P[q] - N[q] * 1e-3
            if face == "up":
                a, b = pp[:, 0] % 1, pp[:, 2] % 1
            else:
                a = np.where(eixo[idx][q] == 0, pp[:, 2], pp[:, 0]) % 1
                b = 1 - pp[:, 1] % 1
            th, tw = T.shape[:2]
            c = T[(b * th).astype(int).clip(0, th - 1), (a * tw).astype(int).clip(0, tw - 1)]
            rgb = c[:, :3].copy()
            rgb[c[:, 3] < 100] = T[..., :3][T[..., 3] > 100].mean(0) * .5 if (T[..., 3] > 100).any() else 40
            if nome == "water":
                rgb[:] = (30, 40, 54) if not (62 <= pp[0, 0] <= 86) else (22, 74, 98)
            cor[q] = rgb
        if nome in EMITE:
            emissivo[hit[idx] == k] = True
    # carpete azul: pintado no chão
    cel = np.floor(P - N * 1e-3).astype(int)
    tapete = (N[:, 1] > 0) & (cel[:, 1] == A.PISO) & (cel[:, 0] >= 49) & (cel[:, 0] <= 51) & (cel[:, 2] >= 47) & (cel[:, 2] < 73)
    cor[tapete] = (52, 62, 140)
    fora = np.clip(np.floor(P + N * .2).astype(int) + 1, 0, np.array([W + 1, H + 1, D + 1]))
    face_sh = np.where(N[:, 1] > 0, 1.0, np.where(eixo[idx] == 2, .84, .7))[:, None]
    if dia:
        luz = np.ones((len(idx), 3), np.float32) * .9
    else:
        luz = np.tile(np.array([.17, .21, .33], np.float32), (len(idx), 1))
        for nome, rgb in CORES.items():
            if nome == "sino" and not luzes:
                continue
            l = LUZ[nome][fora[:, 0], fora[:, 1], fora[:, 2]]
            luz += (l ** 1.8)[:, None] * np.array(rgb, np.float32) / 255 * (.62 if nome != "fria" else .55)
        luz = np.minimum(luz, 1.15)
    final = cor * luz * face_sh
    final[emissivo] = cor[emissivo] * 1.1
    vidro = np.isin(hit[idx], [i for i, nm in enumerate(NOMES) if nm in ("white_stained_glass", "light_blue_stained_glass")])
    rosa = vidro & (np.abs(P[:, 0] - 50.5) < 9) & (np.abs(P[:, 2] - 45.5) < 1.2)
    final[rosa] = cor[rosa] * np.array([.93, .97, 1.08])
    if not dia:
        nevoa = 1 - np.exp(-np.maximum(dist[idx] - 14, 0) / 190)
        nevoa[emissivo | rosa] *= .3
        final = final * (1 - nevoa[:, None]) + ceu * nevoa[:, None]
    img[idx] = final

    if luzes:
        def soma(tipo, centro, eixo_r, meio_r, eixo_u, meio_u, alfa, tinta):
            eixo_r, eixo_u = np.array(eixo_r, float), np.array(eixo_u, float)
            nrm = np.cross(eixo_r, eixo_u)
            den = d @ nrm
            den = np.where(np.abs(den) < 1e-6, 1e-6, den)
            tt = ((np.array(centro) - olho) @ nrm) / den
            q = olho + d * tt[:, None] - centro
            a, b = q @ eixo_r / meio_r, q @ eixo_u / meio_u
            vis = (tt > .05) & (np.abs(a) < 1) & (np.abs(b) < 1) & (tt < dist + .02)
            T = TEXS[tipo]
            th, tw = T.shape[:2]
            c = T[((1 - b[vis]) / 2 * th).astype(int).clip(0, th - 1), ((a[vis] + 1) / 2 * tw).astype(int).clip(0, tw - 1)]
            img[vis] += c[:, :3] * np.array(tinta) * (c[:, 3] * alfa * forca)[:, None] * 255

        for de, ate, meia, alfa in A.FEIXES:
            de, ate = np.array(de), np.array(ate)
            c = (de + ate) / 2
            e = ate - de
            meio = np.linalg.norm(e) / 2
            e /= np.linalg.norm(e)
            para = olho - c
            para -= e * (para @ e)
            lado = np.cross(para / np.linalg.norm(para), e)
            soma("feixe", c, e, meio, lado, meia, alfa, (.66, .78, 1))
        for c, rx, rz, alfa in A.REFLEXOS:
            if olho[1] > c[1]:
                soma("reflexo", np.array(c), (1, 0, 0), rx, (0, 0, 1), rz, alfa, (1, 1, 1))
        u, y, v = m.sino
        c = np.array([u + .5, y + .5, v + .5])
        r = np.cross([0, 1, 0], frente)
        r /= np.linalg.norm(r)
        soma("sino", c, r, A.SINO_RAIO, np.cross(frente, r), A.SINO_RAIO, A.SINO_ALFA, (1, 1, 1))
        longe = math.hypot(olho[0] - c[0], olho[2] - c[2])
        if longe >= A.HALO_DE:
            h = c + (olho - c) * np.array([1, 0, 1]) * A.HALO_FRENTE / longe
            soma("sino", h, r, A.HALO_RAIO, np.cross(frente, r), A.HALO_RAIO, A.HALO_ALFA, (1, 1, 1))

    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8).reshape(alt, larg, 3))
    a = np.asarray(im).astype(np.float32)
    aceso = a.mean(2) > 160
    halo = Image.fromarray((a * aceso[..., None]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))
    return Image.fromarray(np.clip(a + np.asarray(halo) * .45, 0, 255).astype(np.uint8))


# (olho, alvo, abertura) em (u, y, v) do desenho
m_u, m_y, m_v = m.sino
SINO = (m_u + .5, m_y + .5, m_v + .5)
VISTAS = {
    "conceito": ((55, 39, -20), (43, 11, 48), 64),
    "chegada": ((50.5, 7.6, 3), (48, 16, 45), 80),
    "ponte": ((50.5, 11.5, 17), (50.5, 8, 45), 80),
    "nave_rosacea": ((50.5, 6.6, 75), (50.5, 14, 46), 92),
    "nave_lado": ((43, 8.5, 71), (53, 12, 49), 88),
    "nave_altar": ((50.5, 9, 47.5), (50.5, 6, 70), 92),
    "longe": ((66, 13, -62), (36, 20, 30), 66),
    "longe_torre": ((-22, 16, -40), (30, 22, 30), 66),
    "torre": ((29, 24, -14), (SINO[0] + 1, SINO[1] - 4, SINO[2]), 60),
    "alto_nave": ((50.5, 20.5, 76), (50.5, 8, 52), 80),
}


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
    out = Image.new("RGB", (larg, sum(s.height + 6 for s in prontas)), (22, 23, 28))
    y = 0
    for s in prontas:
        out.paste(s, (0, y))
        y += s.height + 6
    if out.height > 1590:
        out = out.resize((int(out.width * 1590 / out.height), 1590), Image.LANCZOS)
    PREV.mkdir(exist_ok=True)
    out.save(PREV / nome)
    print(PREV / nome, out.size)


def par(n, **kw):
    o, a, f = VISTAS[n]
    return [quadro(o, a, f, luzes=False), quadro(o, a, f, **kw)]


def v(n, **kw):
    o, a, f = VISTAS[n]
    return quadro(o, a, f, **kw)


if __name__ == "__main__":
    quer = sys.argv[2:] or ["concept", "nave", "chegada"]
    if "concept" in quer:
        concept = Image.open(ROOT / "docs/concept/magia_mundo/academia_3_1.webp").convert("RGB")
        folha("abadia_luz_conceito.png", [("CONCEITO | jogo com a iluminação (noite)", [concept, v("conceito", larg=1100, alt=614)]),
                                          ("de longe, com a torre: ANTES | DEPOIS", par("longe")),
                                          ("campanário: ANTES | DEPOIS", par("torre"))])
    if "chegada" in quer:
        folha("abadia_luz_ponte.png", [("chegada, no pé da ponte: ANTES | DEPOIS", par("chegada")),
                                       ("na ponte, o reflexo: ANTES | DEPOIS", par("ponte")),
                                       ("de longe pela esquerda: ANTES | DEPOIS", par("longe_torre"))])
    if "nave" in quer:
        folha("abadia_luz_nave.png", [("do altar olhando a rosácea: ANTES | DEPOIS", par("nave_rosacea")),
                                      ("da porta olhando o altar: ANTES | DEPOIS", par("nave_altar")),
                                      ("de lado | do alto do fundo", [v("nave_lado"), v("alto_nave")])])
