"""Base das formas do Mudapele (art/formas/<forma>.py). Reaproveita o atlas e os materiais de art/armaduras/kit.py.

Coordenadas do arquivo Bedrock em pixels do modelo: frente = -Z, direita do personagem = -X, chão = 0.
Giros (de cubo e de clipe) na convenção do jogo: rx+ abaixa a frente (o que pende vai para trás), ry+ vira para a direita,
rz+ leva o que pende para a direita do personagem.
"""
import math, sys
from pathlib import Path
import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "art/armaduras"))
import kit
from kit import FACES, acaso, hexc, tom, _rot

# câmera da 1ª pessoa, calibrada em addon/scripts/ver_primeira.py
CAM, FOCO = np.array([-1.054, 22.617, -2.584]), .803


# ---------------------------------------------------------------- materiais: f(face, u, v, W, H)
def pelo(cores, barra=0, semente=0, ponta=.4, alto=0.0):
    """mechas verticais em 3 tons com ponta clara; `barra` = dentes recortados embaixo (px)"""
    d0, d1, d2, tip = (hexc(h) for h in cores.split())

    def p(f, u, v, W, H):
        lado = f not in ("up", "down")
        if barra and f == "down": return None
        if barra and lado and H > 2:
            d = min(H - 2, int(round(barra * acaso("t", semente, u // 2) + (u % 2))))
            if H - 1 - v < d: return None
            if H - 1 - v == d: return tom(tip, alto - .1 * (u % 2))
        x = (u + semente) // 2
        ln = 4 + int(acaso("l", semente, x) * 4)
        k, m = divmod(v + int(acaso("o", semente, x) * 6), ln)
        r = acaso(semente, x, k, u % 2 if W < 4 else 0)
        col = d0 if r < .28 else d1 if r < .72 else d2
        if m == ln - 1 and acaso("p", semente, x, k) < ponta: col = tip
        elif m == 0: col = tom(col, -.18)
        luz = .12 if f == "up" else -.24 if f == "down" else (.08 if v < H * .22 else -.1 if v > H * .78 else 0)
        return tom(col, luz + alto)
    return p


def osso(h="cdbf9b", racha=True, semente=0):
    c = hexc(h)

    def p(f, u, v, W, H):
        r = acaso("b", semente, u // 2, v // 2)
        col = tom(c, -.16) if r < .2 else tom(c, .1) if r > .82 else c
        if f == "up": col = tom(col, .2)
        elif f == "down": col = tom(col, -.45)
        else:
            if v == 0: col = tom(col, .24)
            elif v >= H - 1 and H > 2: col = tom(col, -.38)
            if W > 3 and u in (0, W - 1): col = tom(col, -.24)
        if racha and W > 4 and H > 3 and f != "down":
            if u == int(W * (.25 + .5 * acaso("cx", semente, W))) + (v // 2) % 2 and v < H * .7: col = tom(c, -.55)
        return col
    return p


def chifre(base="4a3f34", ponta="c6b894"):
    """anelado: escuro na base (embaixo), claro na ponta"""
    a, b = hexc(base), hexc(ponta)

    def p(f, u, v, W, H):
        t = 1 - v / max(1, H - 1) if H > 1 else .6
        col = tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
        if f == "up": return tom(b, .1)
        if (v + u // 2) % 3 == 2: col = tom(col, -.28)
        if u == 0 and W > 1: col = tom(col, .12)
        if u == W - 1 and W > 1: col = tom(col, -.25)
        return tom(col, -.25) if f == "down" else col
    return p


def afia(base):
    """recorta a face em cunha (garra, orelha, presa): a ponta é a parte de baixo"""
    def p(f, u, v, W, H):
        if f not in ("up", "down") and H > 2 and W > 1:
            corta = int((v / (H - 1)) * (W - 1) + .35)
            if u < corta // 2 or u > W - 1 - (corta + 1) // 2: return None
        return base(f, u, v, W, H)
    return p


def pontudo(base):
    """como `afia`, com a ponta em cima (orelha, espinho)"""
    q = afia(base)
    return lambda f, u, v, W, H: None if f == "up" or (f in ("east", "west") and W < 6) else q(f, u, H - 1 - v, W, H) if f != "down" else base(f, u, v, W, H)


def garras(h="d6c8a6", n=3):
    """fileira de garras ou dentes pintada: separadas por vão transparente, ponta embaixo"""
    c = hexc(h)

    def p(f, u, v, W, H):
        if f in ("up", "down"): return tom(c, -.3)
        passo = max(2, W // max(1, n))
        if H > 1 and u % passo == passo - 1: return None
        return tom(c, -.3 if v == 0 else 0 if u % passo == 0 else -.15)
    return p


def liso(h, luz=True):
    c = hexc(h)
    if not luz: return lambda f, u, v, W, H: c
    return lambda f, u, v, W, H: tom(c, .14 if f == "up" else -.3 if f == "down" else 0)


def aceso(h, miolo=None):
    c, m = hexc(h), hexc(miolo or h)
    return lambda f, u, v, W, H: (m if u == (W - 1) // 2 else c, True)


def face(padrao, **faces):
    """material diferente por face: face(pelo(..), north=...)"""
    return lambda f, u, v, W, H: faces.get(f, padrao)(f, u, v, W, H)


def mapa(linhas, cores, brilho="", base=None):
    """arte à mão esticada na face; '.' = base, ' ' = furo"""
    def p(f, u, v, W, H):
        l = linhas[min(int((v + .5) * len(linhas) / H), len(linhas) - 1)]
        ch = l[min(int((u + .5) * len(l) / W), len(l) - 1)]
        if ch == " ": return None
        if ch == ".": return base(f, u, v, W, H)
        return (hexc(cores[ch]), True) if ch in brilho else hexc(cores[ch])
    return p


# ---------------------------------------------------------------- modelo
def _esp(n):
    return n[:-2] + "_l" if n.endswith("_r") else {"rightArm": "leftArm", "rightLeg": "leftLeg"}.get(n, n)


class Forma(kit.Armadura):
    def __init__(self, nome):
        super().__init__(nome); self.ossos = {}

    def osso(self, nome, pai, pivo):
        self.ossos[nome] = (pai, [float(x) for x in pivo])

    def par_osso(self, nome, pai, pivo):
        self.osso(nome, pai, pivo); self.osso(_esp(nome), _esp(pai) if pai else pai, [-pivo[0], pivo[1], pivo[2]])

    def box(self, o, de, ate, tinta, giro=None, pivo=None):
        assert o in self.ossos, o
        assert all(b > a for a, b in zip(de, ate)), (self.nome, o, de, ate)
        if giro and pivo is None: pivo = [(a + b) / 2 for a, b in zip(de, ate)]
        self.cubos.append(dict(osso=o, de=[round(float(v), 3) for v in de], ate=[round(float(v), 3) for v in ate], tinta=tinta,
                               giro=[round(float(v), 2) for v in giro] if giro else None,
                               pivo=[round(float(v), 3) for v in pivo] if pivo else None))

    def par(self, o, de, ate, tinta, giro=None, pivo=None):
        """a caixa do lado direito (x negativo) e o espelho; a mesma tinta nos dois divide o mesmo pedaço da textura"""
        self.box(o, de, ate, tinta, giro, pivo)
        self.box(_esp(o), (-ate[0], de[1], de[2]), (-de[0], ate[1], ate[2]), tinta,
                 [giro[0], -giro[1], -giro[2]] if giro else None, [-pivo[0], pivo[1], pivo[2]] if pivo else None)

    def seg(self, o, p0, p1, w, d, tinta, sobra=.5):
        """caixa de p0 até p1; o topo da textura fica em p0"""
        dx, dy, dz = (a - b for a, b in zip(p0, p1))   # o +y da caixa vai de p1 para p0
        n = math.sqrt(dx * dx + dy * dy + dz * dz)
        rx, rz = math.degrees(math.asin(max(-1, min(1, -dz / n)))), math.degrees(math.atan2(dx, dy))
        c = [(a + b) / 2 for a, b in zip(p0, p1)]
        self.box(o, (c[0] - w / 2, c[1] - n / 2 - sobra, c[2] - d / 2), (c[0] + w / 2, c[1] + n / 2 + sobra, c[2] + d / 2), tinta, [rx, 0, rz], c)

    def par_seg(self, o, p0, p1, w, d, tinta, sobra=.5):
        self.seg(o, p0, p1, w, d, tinta, sobra)
        self.seg(_esp(o), [-p0[0], p0[1], p0[2]], [-p1[0], p1[1], p1[2]], w, d, tinta, sobra)

    def textura(self, lado_max=128):
        antes = kit.PPU
        try:
            for ppu in (2, 1.5, 1.25, 1, .85):
                kit.PPU = ppu
                try:
                    cor, luz, uv, lado = self.atlas(lado_max)
                    return cor, luz, uv, lado, ppu
                except AssertionError:
                    continue
        finally:
            kit.PPU = antes
        raise SystemExit(f"{self.nome}: textura não cabe em {lado_max}")

    def geo(self, uv, lado):
        ossos = []
        for n, (pai, piv) in self.ossos.items():
            cs = []
            for c, q in zip(self.cubos, uv):
                if c["osso"] != n: continue
                o = {"origin": c["de"], "size": [round(b - a, 3) for a, b in zip(c["de"], c["ate"])], "uv": kit._para_o_jogo(q)}
                if c["giro"]: o["rotation"], o["pivot"] = c["giro"], c["pivo"]
                cs.append(o)
            ossos.append({"name": n, "pivot": piv, **({"parent": pai} if pai else {}), **({"cubes": cs} if cs else {})})
        return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
            "identifier": f"geometry.fendas.forma_{self.nome}", "texture_width": lado, "texture_height": lado,
            "visible_bounds_width": 7, "visible_bounds_height": 6, "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos}]}


# ---------------------------------------------------------------- clipes
def clipe(dur, ossos, loop=False, **mais):
    """ossos = {nome: {"r": {t: [x,y,z]}, "p": {t: [x,y,z]}, "s": valor}}; um valor solto (lista) = constante"""
    B = {}
    for n, canais in ossos.items():
        o = {}
        for c, v in canais.items():
            k = {"r": "rotation", "p": "position", "s": "scale"}[c]
            o[k] = {f"{t:.3f}": q for t, q in sorted(v.items())} if isinstance(v, dict) else v
        B[n] = o
    r = {"animation_length": dur, "bones": B, **mais}
    if loop: r["loop"] = True
    return r


def onda(dur, amp, fase=0.0, base=(0, 0, 0), n=8, vezes=1):
    """chaves de um seno: amp = [x,y,z], fase em voltas; fecha o ciclo"""
    return {dur * i / (n * vezes): [round(base[k] + amp[k] * math.sin(2 * math.pi * (i / n + fase)), 2) for k in range(3)] for i in range(n * vezes + 1)}


def espelha(ossos):
    """o mesmo clipe para o outro lado do corpo"""
    def v(c, q):
        if isinstance(q, dict): return {t: v(c, x) for t, x in q.items()}
        if not isinstance(q, list): return q
        return [q[0], -q[1], -q[2]] if c == "r" else [-q[0], q[1], q[2]] if c == "p" else q
    return {_esp(n): {c: v(c, q) for c, q in cs.items()} for n, cs in ossos.items()}


def em(clip, t):
    """pose do clipe no instante t (interpolação linear, expressões molang valem 0)"""
    pose = {}
    for n, cs in clip["bones"].items():
        out = [0, 0, 0, 0, 0, 0, 1, 1, 1]
        for c, i in (("rotation", 0), ("position", 3), ("scale", 6)):
            q = cs.get(c)
            if q is None: continue
            if isinstance(q, dict):
                ks = sorted((float(k), x) for k, x in q.items())
                if t <= ks[0][0]: q = ks[0][1]
                elif t >= ks[-1][0]: q = ks[-1][1]
                else:
                    for (t0, a), (t1, b) in zip(ks, ks[1:]):
                        if t0 <= t <= t1:
                            f = (t - t0) / (t1 - t0); q = [x + (y - x) * f for x, y in zip(a, b)]; break
            if not isinstance(q, list): q = [q] * 3
            out[i:i + 3] = [x if isinstance(x, (int, float)) else 0 for x in q]
        pose[n] = out
    return pose


def soma(*poses):
    r = {}
    for p in poses:
        for n, q in p.items():
            a = r.get(n, [0, 0, 0, 0, 0, 0, 1, 1, 1])
            r[n] = [a[i] + q[i] for i in range(6)] + [a[i] * q[i] for i in range(6, 9)]
    return r


# ---------------------------------------------------------------- prévia
def previa(pares, vistas=(0,), alto=420, larg=None, inclina=8, fundo=(150, 152, 156), pose=None, centro=19.5, vao=46.0, primeira=False, chao=False):
    """pares = [(geometria, textura)] com ossos de mesmo nome. primeira=True: câmera da 1ª pessoa (quadro 16:9)"""
    pose = pose or {}; esc = alto / vao
    larg = larg or (int(alto * 16 / 9) if primeira else int(alto * .9))
    tela = np.zeros((alto, larg * len(vistas), 3)); tela[:] = (176, 190, 232) if primeira else fundo
    for n, yaw in enumerate(vistas):
        V = np.eye(3) if primeira else _rot(inclina, 0, 0) @ _rot(0, yaw, 0); prof = np.full((alto, larg), 1e9)
        for geo, tex in pares:
            G = geo["minecraft:geometry"][0]; por_nome = {b["name"]: b for b in G["bones"]}; T = np.asarray(tex.convert("RGBA")).astype(float); mem = {}
            fx = T.shape[1] / G["description"].get("texture_width", 64)

            def mundo(nome):
                if nome not in mem:
                    b = por_nome[nome]; pv = np.array(b.get("pivot", [0, 0, 0]), float); r = pose.get(nome, (0, 0, 0))
                    M = _rot(-r[0], r[1], -r[2]) @ np.diag(r[6:9] if len(r) > 6 else (1, 1, 1))
                    t = pv - M @ pv + np.array(r[3:6] if len(r) > 3 else (0, 0, 0), float)
                    if b.get("parent") in por_nome: P, q = mundo(b["parent"]); M, t = P @ M, P @ t + q
                    mem[nome] = (M, t)
                return mem[nome]
            for b in G["bones"]:
                for c in b.get("cubes", []):
                    M, t = mundo(b["name"]); inf = c.get("inflate", 0)
                    lo = np.array(c["origin"], float) - inf; hi = np.array(c["origin"], float) + np.array(c["size"], float) + inf
                    R, pv = (_rot(-c["rotation"][0], c["rotation"][1], -c["rotation"][2]), np.array(c["pivot"], float)) if c.get("rotation") else (np.eye(3), np.zeros(3))

                    def P(x, y, z):
                        q = M @ (R @ (np.array([(lo, hi)[x][0], (lo, hi)[y][1], (lo, hi)[z][2]]) - pv) + pv) + t
                        return q - CAM if primeira else V @ (q - [0, centro, 0])
                    cantos = {"north": ((0, 1, 0), (1, 1, 0), (0, 0, 0)), "south": ((1, 1, 1), (0, 1, 1), (1, 0, 1)), "east": ((0, 1, 1), (0, 1, 0), (0, 0, 1)),
                              "west": ((1, 1, 0), (1, 1, 1), (1, 0, 0)), "up": ((0, 1, 1), (1, 1, 1), (0, 1, 0)), "down": ((0, 0, 0), (1, 0, 0), (0, 0, 1))}
                    uv = c["uv"]
                    if isinstance(uv, list):
                        u, v = uv; w, h, d = c["size"]
                        uv = {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d), "east": (u, v + d, d, h), "north": (u + d, v + d, w, h), "west": (u + d + w, v + d, d, h), "south": (u + 2 * d + w, v + d, w, h)}
                        uv = {k: {"uv": q[:2], "uv_size": q[2:]} for k, q in uv.items()}
                    for f, q in uv.items():
                        a, e1, e2 = (P(*k) for k in cantos[f]); e1, e2 = e1 - a, e2 - a
                        nn = np.cross(e1, e2); nn /= np.linalg.norm(nn) + 1e-9
                        pts = np.array([a, a + e1, a + e2, a + e1 + e2])
                        if primeira:
                            if pts[:, 2].min() < 1: continue
                            F = FOCO * alto; sx = larg / 2 + F * pts[:, 0] / pts[:, 2]; sy = alto / 2 - F * pts[:, 1] / pts[:, 2]
                        else:
                            sx, sy = pts[:, 0] * esc + larg / 2, alto / 2 - pts[:, 1] * esc
                        x0, x1, y0, y1 = max(0, int(sx.min())), min(larg - 1, int(sx.max()) + 1), max(0, int(sy.min())), min(alto - 1, int(sy.max()) + 1)
                        if x1 < x0 or y1 < y0: continue
                        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
                        if primeira:   # raio por pixel contra o plano da face
                            F = FOCO * alto; dr = np.stack([(X - larg / 2) / F, (alto / 2 - Y) / F, np.ones_like(X)], -1)
                            m3 = np.cross(e1, e2); den = dr @ m3
                            den = np.where(np.abs(den) < 1e-9, 1e-9, den); lam = float(a @ m3) / den
                            hit = dr * lam[..., None] - a; g11, g12, g22 = e1 @ e1, e1 @ e2, e2 @ e2; det = g11 * g22 - g12 * g12
                            if det < 1e-9: continue
                            h1, h2 = hit @ e1, hit @ e2
                            s, r = (h1 * g22 - h2 * g12) / det, (h2 * g11 - h1 * g12) / det; z = lam
                        else:
                            det = e1[0] * e2[1] - e1[1] * e2[0]
                            if abs(det) < 1e-6: continue
                            dx, dy = (X - larg / 2) / esc - a[0], (alto / 2 - Y) / esc - a[1]
                            s, r = (dx * e2[1] - dy * e2[0]) / det, (dy * e1[0] - dx * e1[1]) / det
                            z = a[2] + s * e1[2] + r * e2[2]
                        bom = (s >= 0) & (s < 1) & (r >= 0) & (r < 1)
                        U = ((q["uv"][0] + np.clip(s, 0, .9999) * q["uv_size"][0]) * fx).astype(int); W = ((q["uv"][1] + np.clip(r, 0, .9999) * q["uv_size"][1]) * fx).astype(int)
                        t4 = T[np.clip(W, 0, T.shape[0] - 1), np.clip(U, 0, T.shape[1] - 1)]
                        jan = prof[y0:y1 + 1, x0:x1 + 1]; bom &= (t4[..., 3] > 127) & (z < jan)
                        luz = .62 + .38 * abs(float(np.dot(nn, np.array([-.35, .75, -.56])))); jan[bom] = z[bom]
                        tela[y0:y1 + 1, n * larg + x0:n * larg + x1 + 1][bom] = t4[bom][:, :3] * luz
        if primeira:
            cx, cy = n * larg + larg // 2, alto // 2
            tela[cy - 1:cy + 1, cx - 6:cx + 7] = (60, 50, 0); tela[cy - 6:cy + 7, cx - 1:cx + 1] = (60, 50, 0)
    return Image.fromarray(tela.clip(0, 255).astype("uint8"))


def carrega(nome):
    import importlib.util
    s = importlib.util.spec_from_file_location("forma_" + nome, Path(__file__).with_name(nome + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    A = Forma(nome); m.monta(A)
    return A, m
