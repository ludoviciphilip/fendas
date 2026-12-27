"""Prévia noturna em perspectiva da iluminação da Academia: blocos por raio e, por cima, as MESMAS peças do jogo
(academia_luz.py, texturas dos geradores, escolha por distância de world/academia_luz.ts).

    /usr/bin/python3 art/vilas/academia_luz_previas.py <pasta de saída> <nome> [vistas...]
A luz dos blocos é aproximada (inundação por cor); o Vibrant Visuals do jogo não é reproduzido."""
import math, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
import academia as A
import academia_luz as Z
import vila_kit
import gen_abadia_luz, gen_academia_luz, gen_casas_luz
from estr_comum import AIR, ROOT

arr = lambda im: np.asarray(im.convert("RGBA"), np.float32) / 255
ATL = arr(gen_academia_luz.atlas())
FEIXE = arr(gen_abadia_luz.feixe())
JANELA = arr(gen_casas_luz.pinta(gen_casas_luz.janela))
TEXS = {"acad_brilho": ATL[0:64, 0:64], "acad_chao": ATL[0:64, 0:64], "acad_aro": ATL[0:128, 64:192], "acad_reflexo_aro": ATL[0:128, 64:192],
        "acad_feixe": FEIXE, "casa_janela": JANELA,
        "acad_lume": ATL[64:128, 0:64], "acad_tubo": ATL[128:192, 192:256], "acad_pes": ATL[192:256, 0:64]}

m = A.mundo()
S = 2
MG = A.MG
TAM = (A.GW, A.H, A.D)
P = A.P
CORES = {"ambar": (255, 179, 71), "violeta": (170, 110, 255), "fria": (169, 216, 255)}


def monta():
    ids = np.zeros((TAM[0] * S, TAM[1] * S, TAM[2] * S), np.int16)
    vidro = np.zeros_like(ids)
    nomes, indice = [None], {}
    for (x, y, z), (n, st) in m.g.b.items():
        u = A.U0 - x
        n = n[10:]
        if n == "air" or n.endswith("carpet") or n.startswith("luz_") or any(s in n for s in ("short_grass", "fern")):
            continue
        k = indice.get(n)
        if k is None:
            k = indice[n] = len(nomes)
            nomes.append(n)
        st = dict(st)
        xs, ys, zs = (0, 1), (0, 1), (0, 1)
        if n.endswith("slab"):
            ys = (1,) if st.get("minecraft:vertical_half") == "top" or st.get("top_slot_bit") else (0,)
        elif n.endswith("_wall") or n.endswith("fence") or n in ("iron_chain", "candle", "lantern"):
            xs, zs = (0,), (0,)
        g = vidro if n == "glass" else ids
        for a in xs:
            for b in ys:
                for c in zs:
                    if n.endswith("stairs"):
                        alto = 1 if st.get("upside_down_bit") else 0
                        d = st.get("weirdo_direction", 0)
                        meio = (a == (0 if d == 0 else 1)) if d < 2 else (c == (1 if d == 2 else 0))
                        if b != alto and not meio:
                            continue
                    g[(u + MG) * S + a, y * S + b, z * S + c] = k
    return ids, vidro, nomes


ids, VIDRO, NOMES = monta()


def mapa_de_luz(novos):
    g = m.g.b
    solido = {p for p, (n, _) in g.items() if A.opaco(n[10:])}
    fontes = {k: [] for k in CORES}
    for p, (n, st) in g.items():
        n = n[10:]
        e = A.emissor(n, st)
        if e:
            fontes["violeta" if n in ("crying_obsidian", "amethyst_cluster") else "ambar"].append((p, e))
    for x, y, z in m.luzes:
        cor = "violeta" if A.na_ruina(x, z) else "ambar" if A.coberto(m, x, y, z) else "fria"
        fontes[cor].append(((x, y, z), 15))
    for u, y, v in A.LUZ_ROXA:
        fontes["violeta"].append(((A.U0 - u, y, v), 15))
    if novos:
        for u, y, v, c in Z.BLOCOS:
            fontes[("ambar", "violeta", "fria")[c]].append(((A.U0 - u, y, v), 15))
    out = {}
    for k in CORES:
        luz = {}
        A.espalha(luz, solido, fontes[k])
        a = np.zeros((TAM[0] + 2, TAM[1] + 2, TAM[2] + 2), np.float32)
        for (x, y, z), l in luz.items():
            a[A.U0 - x + MG + 1, y + 1, z + 1] = l / 15
        out[k] = a
    return out


LUZ = {False: mapa_de_luz(False), True: mapa_de_luz(True)}


def lanca(grade, olho, d, longe=420):
    n = len(d)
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


def centro_de(q):
    """peça -> (u, y, v) contínuos na grade da prévia (u já somado da margem)"""
    X = A.CX + q["x"]
    return np.array([A.U0 + 1 - X + MG, q["y"], q["z"] + A.CZ])


def escolhe(olho):
    """o mesmo que pecasDaAcademia (world/academia_luz.ts)"""
    o = centro_de({"x": Z.mundo_xz(A.TU, A.TV)[0], "y": A.TOPO + 1, "z": Z.mundo_xz(A.TU, A.TV)[1]})
    dentro = math.hypot(olho[0] - o[0], olho[2] - o[2]) <= A.TR + 1 and o[1] - 3 <= olho[1] <= o[1] + 18
    vistas = []
    for q in Z.PECAS:
        if q.get("dentro") and not dentro:
            continue
        em = centro_de(q)
        longe = math.hypot(olho[0] - em[0], olho[2] - em[2])
        if longe > q["alcance"] or (q.get("de") and (np.linalg.norm(olho - em) if q.get("linha") else longe) < q["de"]):
            continue
        if q.get("lado") and (em[0] - olho[0]) * q["lado"] + q["eixo"] < 0:       # u da prévia é espelhado
            continue
        vistas.append((1.5 if q.get("perto") and longe < q["perto"] else q["grupo"], longe, len(vistas), q, em))
    vistas.sort(key=lambda t: t[:3])
    return [(q, em, longe) for _, longe, _, q, em in vistas[:12]]


def quadro(olho, alvo, fov=80, larg=760, alt=430, luzes=True, forca=1.0):
    """olho e alvo em (u, y, v) do desenho"""
    olho = np.array(olho, float) + (MG, 0, 0)
    alvo = np.array(alvo, float) + (MG, 0, 0)
    f = alvo - olho
    f /= np.linalg.norm(f)
    r = np.array([f[2], 0, -f[0]])
    r /= np.linalg.norm(r)
    r = r if np.dot(r, np.cross([0, 1, 0], f)) > 0 else -r        # olhando +v, a direita é +u
    cima = np.cross(f, r)
    if cima[1] < 0:
        cima = -cima
    t = math.tan(math.radians(fov) / 2)
    px = (np.arange(larg) + .5) / larg * 2 - 1
    py = 1 - (np.arange(alt) + .5) / alt * 2
    d = f[None, None] + r[None, None] * px[None, :, None] * t + cima[None, None] * py[:, None, None] * t * alt / larg
    d = (d / np.linalg.norm(d, axis=2, keepdims=True)).reshape(-1, 3)
    hit, dist, eixo = lanca(ids, olho, d)
    vhit, vdist, veixo = lanca(VIDRO, olho, d)
    ceu = np.array([20, 23, 33], np.float32)
    img = np.tile(ceu, (len(d), 1)) + np.clip(1 - np.abs(d[:, 1]) * 4, 0, 1)[:, None] * np.array([8, 14, 24])
    # chão em volta (neve ao luar), atrás do que os raios acharem
    desce = d[:, 1] < -1e-3
    tg = np.where(desce, (0.02 - olho[1]) / np.where(desce, d[:, 1], -1), 1e9)
    chao = desce & (tg < dist) & (tg < 500)
    cg = olho + d[chao] * tg[chao][:, None]
    g = (np.sin(np.floor(cg[:, 0] / 3) * 12.9 + np.floor(cg[:, 2] / 3) * 78.2) * 43758.5) % 1
    nv = np.clip((tg[chao] - 80) / 300, 0, 1)[:, None]
    img[chao] = (np.array([48, 54, 72]) * (.7 + .5 * g)[:, None]) * (1 - nv) + np.array([26, 32, 46]) * nv
    fim = np.where(chao, tg, dist)
    idx = np.nonzero((hit != 0) & ~chao)[0]
    Pt = olho + d[idx] * dist[idx][:, None]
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
        if nome in ("shroomlight", "lantern", "ochre_froglight", "crying_obsidian", "orange_stained_glass", "campfire"):
            emissivo[hit[idx] == k] = True
    fora = np.clip(np.floor(Pt + N * .2).astype(int) + 1, 0, np.array(TAM) + 1)
    sombra = np.where(N[:, 1] > 0, 1.0, np.where(eixo[idx] == 2, .84, .7))[:, None]
    luz = np.tile(np.array([.17, .21, .33], np.float32), (len(idx), 1))
    for nome, rgb in CORES.items():
        l = LUZ[luzes][nome][fora[:, 0], fora[:, 1], fora[:, 2]]
        luz += (l ** 1.8)[:, None] * np.array(rgb, np.float32) / 255 * {"ambar": .62, "violeta": .6, "fria": .55}[nome]
    final = cor * np.minimum(luz, 1.15) * sombra
    final[emissivo] = cor[emissivo] * 1.1
    nevoa = 1 - np.exp(-np.maximum(dist[idx] - 40, 0) / 420)
    nevoa[emissivo] *= .3
    img[idx] = final * (1 - nevoa[:, None]) + ceu * nevoa[:, None]

    # vidro: fosco e transparente
    vi = np.nonzero((vhit != 0) & (vdist < fim))[0]
    if len(vi):
        Pv = olho + d[vi] * vdist[vi][:, None]
        Nv = np.zeros((len(vi), 3))
        Nv[np.arange(len(vi)), veixo[vi]] = -np.sign(d[vi, veixo[vi]])
        fv = np.clip(np.floor(Pv + Nv * .2).astype(int) + 1, 0, np.array(TAM) + 1)
        lv = np.tile(np.array([.2, .25, .38], np.float32), (len(vi), 1))
        for nome, rgb in CORES.items():
            lv += (LUZ[luzes][nome][fv[:, 0], fv[:, 1], fv[:, 2]] ** 1.8)[:, None] * np.array(rgb, np.float32) / 255 * .6
        a_ = np.where(veixo[vi] == 1, Pv[:, 0], np.where(veixo[vi] == 0, Pv[:, 2], Pv[:, 0])) % 1
        b_ = np.where(veixo[vi] == 1, Pv[:, 2], Pv[:, 1]) % 1
        borda = (a_ < .09) | (a_ > .91) | (b_ < .09) | (b_ > .91)
        op = np.where(borda, .7, .14)[:, None]
        img[vi] = img[vi] * (1 - op) + np.array([175, 200, 220]) * np.minimum(lv, 1.1) * op

    usadas = 0
    if luzes:
        def soma(T, centro, eixo_r, mr, eixo_u, mu, alfa, tinta):
            eixo_r, eixo_u = np.array(eixo_r, float), np.array(eixo_u, float)
            nrm = np.cross(eixo_r, eixo_u)
            den = d @ nrm
            den = np.where(np.abs(den) < 1e-6, 1e-6, den)
            tt = ((np.array(centro) - olho) @ nrm) / den
            q = olho + d * tt[:, None] - centro
            a, b = q @ eixo_r / mr, q @ eixo_u / mu
            vis = (tt > .05) & (np.abs(a) < 1) & (np.abs(b) < 1) & (tt < fim + .02)
            th, tw = T.shape[:2]
            c = T[((1 - b[vis]) / 2 * th).astype(int).clip(0, th - 1), ((a[vis] + 1) / 2 * tw).astype(int).clip(0, tw - 1)]
            atras = np.where(vdist[vis] < tt[vis], .85, 1.0)[:, None]
            img[vis] += c[:, :3] * np.array(tinta) * (c[:, 3] * alfa * forca)[:, None] * 255 * atras

        lado = np.cross([0, 1, 0], f)
        lado /= np.linalg.norm(lado)
        lado = lado if np.dot(lado, r) > 0 else -lado
        for q, em, longe in escolhe(olho):
            usadas += 1
            tipo, V, alfa = q["id"].split(":")[1], q["vars"], q["alfa"]
            tinta = (V.get("cr", 1), V.get("cg", 1), V.get("cb", 1))
            if q.get("fila") or q.get("ponta"):
                c4 = ((olho[2] - em[2]) / np.linalg.norm(olho - em)) ** 4
                alfa *= c4 if q.get("ponta") else 1 - .5 * c4
            if q.get("aro"):
                k = max(.7, 1 - q["aro"] / max(1, abs(olho[2] - em[2])))
                em = olho + (em - olho) * k
                V = {**V, "rx": V["rx"] * k, "rz": V["rz"] * k}
            if q.get("linha") and q.get("frente"):
                k = min(.5, q["frente"] / np.linalg.norm(olho - em))
                em = em + (olho - em) * k
                V = {n: val * (1 - k) if n in ("rx", "rz", "meio", "larg") else val for n, val in V.items()}
            elif q.get("frente"):
                k = q["frente"] / longe
                em = em + np.array([(olho[0] - em[0]) * k, 0, (olho[2] - em[2]) * k])
            if tipo in ("acad_brilho", "acad_lume"):
                soma(TEXS[tipo], em, lado, V["rx"], np.cross(f, lado) if np.cross(f, lado)[1] > 0 else -np.cross(f, lado), V["rz"], alfa, tinta)
            elif tipo == "acad_aro":
                soma(TEXS[tipo], em, (1, 0, 0), V["rx"], (0, 1, 0), V["rz"], alfa, tinta)
            elif tipo == "acad_tubo":
                e = np.array([-V["dx"], V["dy"], V["dz"]], float)
                para = olho - em
                para -= e * (para @ e)
                soma(TEXS[tipo], em, e, V["meio"], np.cross(para / np.linalg.norm(para), e), V["larg"], alfa, tinta)
            elif tipo == "acad_feixe":
                e = np.array([-V["dx"], V["dy"], V["dz"]])
                para = olho - em
                para -= e * (para @ e)
                l_ = np.cross(para / np.linalg.norm(para), e)
                soma(FEIXE, em, e, V["meio"], l_, V["larg"], alfa, (.68, .80, 1))
            elif olho[1] > em[1]:
                if tipo.startswith("acad_vidraca"):
                    px_ = int(round(V["corte"]))
                    T = ATL[0:px_, 192:224] if tipo.endswith("_z") else ATL[128:160, 0:px_]
                else:
                    T = TEXS[tipo]
                soma(T, em, (1, 0, 0), V["rx"], (0, 0, 1), V["rz"], alfa, (1, .69, .33) if tipo == "casa_janela" else tinta)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8).reshape(alt, larg, 3))
    a = np.asarray(im).astype(np.float32)
    aceso = a.mean(2) > 160
    brilho = Image.fromarray((a * aceso[..., None]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(larg / 200))
    if luzes:
        print(f"   peças nesta vista: {usadas}")
    return Image.fromarray(np.clip(a + np.asarray(brilho) * .45, 0, 255).astype(np.uint8))


TU, TV, TOPO = A.TU, A.TV, A.TOPO
# (olho, alvo, abertura) em (u, y, v) do desenho
VISTAS = {
    "print": ((56, 84, -108), (47, 24, 40), 74),
    "perto": ((55, 62, -52), (43, 34, 42), 72),
    "ponte": ((-10.5, P + 3, 18.5), (14, P + 7, 27), 92),
    "patio": ((29, P + 2.7, 33), (19, P + 22, 60), 98),
    "anel": ((34, P + 2.7, 27), (56, P + 26, 43), 96),
    "salao": ((TU - 5, TOPO + 2.7, TV + 2.5), (TU + 3, TOPO + 4.6, TV - 2), 98),
    "estufa": ((31, P + 10, 7), (52, P + 2, 29), 78),
    "ruina": ((80, P + 9, -2), (80, P + 6, 34), 74),
}
ROT = {"print": "de longe, no ângulo do print", "perto": "mais perto", "ponte": "chegada pela ponte", "patio": "do pátio, olhando para cima",
       "anel": "do pátio, o anel", "salao": "salão do observatório", "estufa": "estufa", "ruina": "ala em ruínas"}


def folha(path, linhas, larg=1560):
    prontas = []
    for rot, ims in linhas:
        cada = (larg - 8 * (len(ims) - 1)) // len(ims)
        ims = [i.resize((cada, int(i.height * cada / i.width)), Image.LANCZOS) for i in ims]
        s = Image.new("RGB", (larg, max(i.height for i in ims) + 16), (60, 30, 30))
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
    out.save(path)
    print(path, out.size)


if __name__ == "__main__":
    saida = Path(sys.argv[1])
    nome = sys.argv[2]
    linhas = []
    for v in sys.argv[3:]:
        o, a, fov = VISTAS[v]
        tam = dict(larg=1100, alt=625) if v == "print" else {}
        linhas.append((f"{ROT[v]}: ANTES | DEPOIS", [quadro(o, a, fov, luzes=False, **tam), quadro(o, a, fov, **tam)]))
    folha(saida / f"{nome}.png", linhas)
