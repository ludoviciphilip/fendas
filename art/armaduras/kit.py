"""Kit das armaduras (0.13.36). Cada conjunto é um arquivo art/armaduras/<id>.py com `def monta(A)`.

Coordenadas do arquivo Bedrock, em pixels do modelo: frente = -Z, direita do personagem = -X, chão = 0, topo da cabeça = 32.
Corpo por baixo: cabeça 8x8x8 em y 24..32; tronco x -4..4, y 12..24, z -2..2; braço direito x -8..-4, y 12..24;
perna direita x -3.9..0.1, y 0..12. Tudo que encosta no corpo começa a pelo menos .3 dele, ou pisca.

Peças: elmo, peito, calca, bota. Cada caixa diz a peça e o osso; o osso é do jogador (head, body, rightArm, leftArm,
rightLeg, leftLeg) ou um dos extras animados: capa (nas costas), saia_r e saia_l (abas presas às pernas).
"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image

PPU = 2
PECAS = ("elmo", "peito", "calca", "bota")
FACES = ("north", "south", "east", "west", "up", "down")
OSSOS = {"root": (None, [0, 0, 0]), "waist": ("root", [0, 12, 0]), "body": ("waist", [0, 24, 0]), "head": ("body", [0, 24, 0]),
         "rightArm": ("body", [-5, 22, 0]), "leftArm": ("body", [5, 22, 0]), "rightLeg": ("root", [-1.9, 12, 0]), "leftLeg": ("root", [1.9, 12, 0]),
         "capa": ("body", [0, 23.5, 2.6]), "saia_r": ("rightLeg", [-1.9, 12, 0]), "saia_l": ("leftLeg", [1.9, 12, 0]),
         "cauda": ("body", [0, 12.5, 2.6])}  # cauda: pano longo atrás, da cintura ao chão (cortes femininos)


FOLGA, GOLPE = .45, 5   # da bota ao pano; graus que a perna ainda abre nos golpes e esquivas com vestido longo (gen_armaduras.clipes_de_saia)
# cortes masculinos de túnica ou manto fechado até o pé: a saia é uma peça só, como nos vestidos
SAIA_LONGA = {"viuva_lua", "vidraca_2", "bruxa_pantano_2", "mago_astronomo", "mago_viajante", "mago_arquimago"}
longa = lambda nome: nome in SAIA_LONGA or (nome.endswith("_f") and nome not in SAIA_CURTA)
SAIA_CURTA = {"cacador_f"}   # cortes femininos em que cada lado da saia acompanha a perna


# ---------------------------------------------------------------- cor e materiais
# material: f(face, u, v, W, H) -> (r,g,b) | ((r,g,b), True = brilha) | None = furo
def hexc(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tom(c, f):
    """f<0 escurece puxando para o azul; f>0 clareia puxando para o amarelo"""
    t = (255, 246, 222) if f >= 0 else (18, 14, 28)
    f = abs(f)
    return tuple(round(c[i] + (t[i] - c[i]) * f) for i in range(3))


def acaso(*a):
    """número fixo de 0 a 1 para estes argumentos: a textura sai igual toda vez"""
    h = 2166136261
    for x in a:
        for b in str(x).encode():
            h = ((h ^ b) * 16777619) & 0xffffffff
    h ^= h >> 13
    return ((h * 1274126177) & 0xffffffff) / 0xffffffff


def _luz(c, f, u, v, W, H, borda=True):
    if f == "up": col = tom(c, .16)
    elif f == "down": col = tom(c, -.38)
    else:
        t = v / max(1, H - 1)
        col = tom(c, .12) if t < .25 else c if t < .6 else tom(c, -.20)
    if borda and W > 3 and H > 3:
        if v == H - 1 or u in (0, W - 1): col = tom(col, -.48)
        elif v == 0: col = tom(col, .22)
    return col


def liso(h, borda=True):
    c = hexc(h)
    return lambda f, u, v, W, H: _luz(c, f, u, v, W, H, borda)


def placa(h, mancha=None, quanto=.12, semente=0):
    """metal batido: manchas de 2x2 em dois tons, fio claro em cima; `mancha` = ferrugem, musgo, fuligem"""
    c, m = hexc(h), hexc(mancha) if mancha else None
    def p(f, u, v, W, H):
        r = acaso(semente, f, W, H, u // 3, v // 2)
        base = tom(c, .09) if r > .8 else tom(c, -.12) if r < .24 else c
        if m:  # poucas manchas inteiras, mais perto da barra; em volta delas, só um halo
            q = acaso("m", semente, f, W, H, u // 3, v // 3); lim = quanto * (1.7 if v > H * .55 else .5)
            if q < lim: base = m if (u % 3, v % 3) not in ((0, 0), (2, 2)) else tuple((a + b) // 2 for a, b in zip(m, base))
            elif q < lim * 1.8: base = tuple((a + 4 * b) // 5 for a, b in zip(m, base))
        return _luz(base, f, u, v, W, H)
    return p


def pano(h, dobra=5, semente=0):
    c = hexc(h)
    def p(f, u, v, W, H):
        k = (u + semente) % dobra
        col = tom(c, .13) if k == 1 else tom(c, -.20) if k == dobra - 1 else c
        if v % 7 == (u // dobra + semente) % 7: col = tom(col, -.09)
        return _luz(col, f, u, v, W, H, False)
    return p


def couro(h, ponto=None):
    c, s = hexc(h), hexc(ponto) if ponto else None
    def p(f, u, v, W, H):
        r = acaso("c", f, W, H, u // 3, v // 2)
        col = _luz(tom(c, .09) if r > .75 else tom(c, -.10) if r < .25 else c, f, u, v, W, H)
        if s and W > 5 and H > 5 and ((u in (1, W - 2) and v % 3 == 1) or (v in (1, H - 2) and u % 3 == 1)): col = s
        return col
    return p


def malha(h):
    c = hexc(h)
    def p(f, u, v, W, H):
        k = (u + (v // 2) % 2) % 2
        return _luz(tom(c, .20) if k == 0 and v % 2 == 0 else tom(c, -.34) if k else c, f, u, v, W, H, False)
    return p


def brilha(h, nucleo=None):
    c, n = hexc(h), hexc(nucleo or h)
    return lambda f, u, v, W, H: (n if 0 < u < W - 1 and 0 < v < H - 1 else c, True)


def desenho(linhas, cores, brilho="", base=None):
    """arte à mão, esticada para a face; '.' = base, ' ' = furo"""
    def p(f, u, v, W, H):
        l = linhas[min(v * len(linhas) // H, len(linhas) - 1)]
        ch = l[min(u * len(l) // W, len(l) - 1)]
        if ch == " ": return None
        if ch == ".": return base(f, u, v, W, H)
        return (hexc(cores[ch]), True) if ch in brilho else hexc(cores[ch])
    return p


def por(padrao, **faces):
    """material diferente em cada face; lados=... vale para east e west"""
    if "lados" in faces: faces["east"] = faces["west"] = faces.pop("lados")
    return lambda f, u, v, W, H: faces.get(f, padrao)(f, u, v, W, H)


def rasgado(base, fundo=5, semente=0, passo=2):
    """barra em farrapos: corta dentes desiguais na parte de baixo (só nas faces verticais)"""
    def p(f, u, v, W, H):
        if f == "down": return None
        if f != "up":
            corte = round(acaso("r", semente, f in ("east", "west"), u // passo) * fundo)
            if v >= H - corte: return None
        return base(f, u, v, W, H)
    return p


def franja(base, cor, larg=1):
    """barra de outra cor nas bordas verticais e embaixo"""
    c = hexc(cor)
    def p(f, u, v, W, H):
        if f in ("up", "down"): return base(f, u, v, W, H)
        if u < larg or u >= W - larg or v >= H - larg: return tom(c, -.18 if v > H * .6 else .05)
        return base(f, u, v, W, H)
    return p


# ---------------------------------------------------------------- modelo
def _para_o_jogo(faces):
    """quem modela pensa em `east` = x positivo e na face lida da esquerda do personagem para a direita; no jogo o x do arquivo é
    espelhado: `east` fica em x negativo e a face corre ao contrário. Topo e fundo já batem."""
    troca = {"east": "west", "west": "east"}
    return {troca.get(f, f): q if f in ("up", "down") else {"uv": [q["uv"][0] + q["uv_size"][0], q["uv"][1]], "uv_size": [-q["uv_size"][0], q["uv_size"][1]]} for f, q in faces.items()}


class Armadura:
    def __init__(self, nome): self.nome, self.cubos, self.extras = nome, [], {}

    def osso(self, nome, pai, pivo):
        """osso próprio do conjunto (ex.: segmentos de fita em corrente), filho de um dos OSSOS ou de outro extra já declarado"""
        self.extras[nome] = (pai, [round(float(v), 3) for v in pivo])

    def caixa(self, peca, osso, de, ate, tinta, giro=None, pivo=None):
        assert peca in PECAS and (osso in OSSOS or osso in self.extras), (peca, osso)
        assert all(b > a for a, b in zip(de, ate)), (self.nome, peca, osso, de, ate)
        self.cubos.append(dict(peca=peca, osso=osso, de=list(map(float, de)), ate=list(map(float, ate)), tinta=tinta, giro=giro, pivo=pivo))

    def par(self, peca, osso, de, ate, tinta, giro=None, pivo=None):
        """`osso` do lado direito (x negativo) e o espelho no esquerdo; em head/body espelha no mesmo osso"""
        outro = {"rightArm": "leftArm", "rightLeg": "leftLeg", "saia_r": "saia_l"}.get(osso, osso)
        self.caixa(peca, osso, de, ate, tinta, giro, pivo)
        esp = lambda f, u, v, W, H: tinta({"east": "west", "west": "east"}.get(f, f), u if f in ("east", "west") else W - 1 - u, v, W, H)
        self.caixa(peca, outro, (-ate[0], de[1], de[2]), (-de[0], ate[1], ate[2]), esp,
                   [giro[0], -giro[1], -giro[2]] if giro else None, [-pivo[0], pivo[1], pivo[2]] if pivo else None)

    # ---- atlas: pinta cada face; faces iguais dividem o mesmo pedaço ----
    def atlas(self, tam=256):
        faces, unicas = [], {}
        for i, c in enumerate(self.cubos):
            dx, dy, dz = (c["ate"][k] - c["de"][k] for k in range(3))
            for f in FACES:
                W, H = (max(1, round(a * PPU)) for a in {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy)}.get(f, (dx, dz)))
                px = [[c["tinta"](f, u, v, W, H) for u in range(W)] for v in range(H)]
                if all(q is None for l in px for q in l): continue
                chave = (W, H, repr(px)); unicas.setdefault(chave, (W, H, px)); faces.append((i, f, chave))
        for lado in (128, 256, 512):
            lugar, x, y, alto, cabe = {}, 0, 0, 0, True
            for ch in sorted(unicas, key=lambda k: (-k[1], -k[0])):
                W, H = ch[:2]
                if x + W > lado: x, y, alto = 0, y + alto, 0
                if y + H > lado or W > lado: cabe = False; break
                lugar[ch] = (x, y); x += W; alto = max(alto, H)
            if cabe: break
        assert cabe and lado <= tam, f"{self.nome}: textura não cabe em {tam}"
        cor, luz = Image.new("RGBA", (lado, lado)), Image.new("RGBA", (lado, lado))
        for ch, (x, y) in lugar.items():
            W, H, px = unicas[ch]
            for v in range(H):
                for u in range(W):
                    q = px[v][u]
                    if q is None: continue
                    if len(q) == 2: luz.putpixel((x + u, y + v), tuple(q[0]) + (255,)); q = q[0]
                    cor.putpixel((x + u, y + v), tuple(q) + (255,))
        uv = [{} for _ in self.cubos]
        for i, f, ch in faces: uv[i][f] = {"uv": list(lugar[ch]), "uv_size": [ch[0], ch[1]]}
        return cor, luz, uv, lado

    @property
    def saia_inteira(self):
        """vestido longo: as duas metades da saia ficam no quadril e se movem juntas. Presas às pernas, o vestido se partia ao andar"""
        return longa(self.nome)

    def faixas(self):
        """vestido longo: cada pedaço da saia vai para um osso que abre com a perna. Anéis curtos esticam em z, mais na barra e nada na
        cintura; panos compridos da frente e de trás giram no quadril. Devolve ({índice da caixa: osso}, {osso: dados})."""
        if hasattr(self, "_faixas"): return self._faixas
        dono, F = {}, {}
        for i, c in enumerate(self.cubos):
            if c["osso"] not in ("saia_r", "saia_l") or not self.saia_inteira: continue
            a, b = np.array(c["de"]), np.array(c["ate"]); R, pv = np.eye(3), np.zeros(3)
            if c["giro"]: g = c["giro"]; R, pv = _rot(-g[0], -g[1], g[2]), np.array(c["pivo"] or (a + b) / 2, float)
            P = np.array([R @ (np.array([x, y, z]) - pv) + pv for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); lo, hi = P.min(0), P.max(0)
            l = c["osso"][-1]; longo = hi[1] - lo[1] > 6
            if longo and (hi[2] < 0 or lo[2] > 0): n, tipo = f"pano_{'f' if hi[2] < 0 else 't'}_{l}", "gira"
            else: n, tipo = f"anel_{min(4, max(0, int((13 - (lo[1] + hi[1]) / 2) / 2.6)))}_{l}", "estica"
            d = F.setdefault(n, dict(tipo=tipo, lado=l, pai=c["osso"], h=0, zs=[]))
            d["h"] = max(d["h"], 12 - lo[1]); dono[i] = n
            larg = min(hi[0], 4.2) - max(lo[0], -4.2)                                   # só o pano que passa na frente ou atrás das pernas
            if larg > .3: d["zs"] += [(float(abs(v)), larg, v < 0) for v in (lo[2], hi[2]) if abs(v) > 1.5]
        def fora(zs):   # face de fora do pano: a profundidade que cobre 60% da largura, sem contar enfeite saliente
            s = 0
            for z, l, _ in sorted(zs, reverse=True):
                s += l
                if s >= .4 * sum(q[1] for q in zs) / 2: return z
            return 9.0
        for d in F.values():
            zs = d.pop("zs"); lados = [q for q in ([a for a in zs if a[2]], [a for a in zs if not a[2]]) if q]
            d["z"] = min(map(fora, lados), default=9.0)
        # os dois lados do mesmo anel abrem igual, ou a emenda aparece
        for n, d in F.items():
            o = F.get(n[:-1] + ("l" if n[-1] == "r" else "r"))
            if o: d["z"] = o["z"] = min(d["z"], o["z"]); d["h"] = o["h"] = max(d["h"], o["h"])
        # do quadril à barra, cada anel abre um pouco mais que o de cima: sem isso, um anel fino embaixo vira um degrau
        for l in "rl":
            an = sorted((n for n in F if n.startswith("anel") and n.endswith(l)), key=lambda n: F[n]["h"])
            for cima, baixo in zip(an, an[1:]):
                F[baixo]["z"] = max(F[baixo]["z"], .7 * F[cima]["z"] * F[baixo]["h"] / max(F[cima]["h"], 6))
        self._faixas = dono, F
        return self._faixas

    @property
    def pe(self):
        """do eixo da perna à ponta da bota deste conjunto, com folga"""
        return max(2.6, max((-c["de"][2] for c in self.cubos if c["osso"] in ("rightLeg", "leftLeg") and c["de"][1] < 4), default=0)) + FOLGA

    def abre(self, perna, desvira=0.0):
        """pose da saia para a prévia; `perna` = giro da perna direita. Mesma conta de gen_armaduras.saia_molang"""
        PE = self.pe; s = math.sin(math.radians(abs(perna) + GOLPE)); pose = {o: (desvira, 0, 0) for o in ("saia_r", "saia_l")}
        for n, d in self.faixas()[1].items():
            meu = perna if d["lado"] == "r" else -perna
            if d["tipo"] == "gira":
                frente = "_f_" in n; k = 1 if (meu < 0) == frente else .7
                g = max(0, abs(perna) * k + GOLPE - math.degrees((d["z"] - PE) / 12)); pose[n] = (-g if frente else g, 0, 0)
            else: pose[n] = (0, 0, 0, 1, 1, 1 + max(0, (d["h"] * s + PE) / d["z"] - 1))
        return pose

    def geometria(self, peca, uv, lado):
        ossos = []; dono, F = self.faixas(); indice = {id(c): i for i, c in enumerate(self.cubos)}
        for n, (pai, piv) in [*OSSOS.items(), *self.extras.items(), *((n, (d["pai"], d.get("pivo", [0, 12, 0]))) for n, d in F.items())]:
            if n in ("saia_r", "saia_l") and self.saia_inteira: pai, piv = "root", [0, 12, 0]
            cs = []
            for c, q in zip(self.cubos, uv):
                if dono.get(indice[id(c)], c["osso"]) != n or (peca and c["peca"] != peca): continue
                o = {"origin": [round(v, 3) for v in c["de"]], "size": [round(b - a, 3) for a, b in zip(c["de"], c["ate"])], "uv": _para_o_jogo(q)}
                if c["giro"]:
                    o["rotation"] = [c["giro"][0], -c["giro"][1], -c["giro"][2]]; o["pivot"] = c["pivo"] or [round((a + b) / 2, 3) for a, b in zip(c["de"], c["ate"])]
                cs.append(o)
            ossos.append({"name": n, "pivot": piv, **({"parent": pai} if pai else {}), **({"cubes": cs} if cs else {})})
        return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
            "identifier": f"geometry.fendas.arm_{self.nome}_{peca or 'tudo'}", "texture_width": lado, "texture_height": lado,
            "visible_bounds_width": 5, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos}]}


# ---------------------------------------------------------------- prévia (profundidade por pixel)
def _rot(rx, ry, rz):
    a, b, c = map(math.radians, (rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


def previa(pares, vistas=(28, 0, 90, 180, 208), alto=560, inclina=10, fundo=(140, 140, 140), pose=None, centro=19.5, vao=47.0):
    """pares = [(geometria, textura)], todos com os ossos do jogador; pose = {osso: (rx, ry, rz[, ex, ey, ez])}"""
    pose, esc, larg = pose or {}, alto / vao, int(alto * .86)
    tela = np.zeros((alto, larg * len(vistas), 3)); tela[:] = fundo
    for n, yaw in enumerate(vistas):
        V = _rot(inclina, 0, 0) @ _rot(0, yaw, 0); prof = np.full((alto, larg), 1e9)
        for geo, tex in pares:
            G = geo["minecraft:geometry"][0]; por_nome = {b["name"]: b for b in G["bones"]}; T = np.asarray(tex.convert("RGBA")).astype(float); mem = {}
            fx = T.shape[1] / G["description"].get("texture_width", 64)
            def mundo(nome):
                if nome not in mem:
                    b = por_nome[nome]; pv = np.array(b["pivot"], float); r = pose.get(nome, (0, 0, 0)); M = _rot(-r[0], r[1], -r[2]) @ np.diag(r[3:6] if len(r) > 3 else (1, 1, 1)); t = pv - M @ pv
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
                        return V @ (q - [0, centro, 0])
                    cantos = {"north": ((0, 1, 0), (1, 1, 0), (0, 0, 0)), "south": ((1, 1, 1), (0, 1, 1), (1, 0, 1)), "east": ((0, 1, 1), (0, 1, 0), (0, 0, 1)),
                              "west": ((1, 1, 0), (1, 1, 1), (1, 0, 0)), "up": ((0, 1, 1), (1, 1, 1), (0, 1, 0)), "down": ((0, 0, 0), (1, 0, 0), (0, 0, 1))}
                    uv = c["uv"]
                    if isinstance(uv, list):
                        u, v = uv; w, h, d = c["size"]
                        uv = {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d), "east": (u, v + d, d, h), "north": (u + d, v + d, w, h), "west": (u + d + w, v + d, d, h), "south": (u + 2 * d + w, v + d, w, h)}
                        uv = {k: {"uv": q[:2], "uv_size": q[2:]} for k, q in uv.items()}
                    for f, q in uv.items():
                        a, e1, e2 = (P(*k) for k in cantos[f]); e1, e2 = e1 - a, e2 - a; nn = np.cross(e1, e2); nn /= np.linalg.norm(nn) + 1e-9
                        det = e1[0] * e2[1] - e1[1] * e2[0]
                        if abs(det) < 1e-6: continue
                        pts = np.array([a, a + e1, a + e2, a + e1 + e2]); sx, sy = pts[:, 0] * esc + larg / 2, alto / 2 - pts[:, 1] * esc
                        x0, x1, y0, y1 = max(0, int(sx.min())), min(larg - 1, int(sx.max()) + 1), max(0, int(sy.min())), min(alto - 1, int(sy.max()) + 1)
                        if x1 < x0 or y1 < y0: continue
                        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
                        dx, dy = (X - larg / 2) / esc - a[0], (alto / 2 - Y) / esc - a[1]
                        s, r = (dx * e2[1] - dy * e2[0]) / det, (dy * e1[0] - dx * e1[1]) / det
                        z = a[2] + s * e1[2] + r * e2[2]; bom = (s >= 0) & (s < 1) & (r >= 0) & (r < 1)
                        U = ((q["uv"][0] + np.clip(s, 0, .9999) * q["uv_size"][0]) * fx).astype(int); W = ((q["uv"][1] + np.clip(r, 0, .9999) * q["uv_size"][1]) * fx).astype(int)
                        t4 = T[np.clip(W, 0, T.shape[0] - 1), np.clip(U, 0, T.shape[1] - 1)]
                        jan = prof[y0:y1 + 1, x0:x1 + 1]; bom &= (t4[..., 3] > 127) & (z < jan)
                        luz = .62 + .38 * abs(float(np.dot(nn, np.array([-.35, .75, -.56])))); jan[bom] = z[bom]
                        tela[y0:y1 + 1, n * larg + x0:n * larg + x1 + 1][bom] = t4[bom][:, :3] * luz
    return Image.fromarray(tela.clip(0, 255).astype("uint8"))


RAIZ = Path(__file__).resolve().parents[2]


def carrega(nome):
    import importlib.util
    s = importlib.util.spec_from_file_location("arm_" + nome, Path(__file__).with_name(nome + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    A = Armadura(nome); m.monta(A)
    if A.saia_inteira:   # bico comprido fura a barra: o que passa de 2.6 à frente fica com 35%
        curto = lambda z: z if z > -2.6 else -2.6 + (z + 2.6) * .35
        for c in A.cubos:
            if c["osso"] in ("rightLeg", "leftLeg") and c["de"][1] < 4 and c["de"][2] < -2.6: c["de"][2], c["ate"][2] = curto(c["de"][2]), max(curto(c["ate"][2]), curto(c["de"][2]) + .1)
    assert {"capa", "cauda"} - {c["osso"] for c in A.cubos if c["peca"] == "peito"}, f"{nome}: capa dividida entre `capa` e `cauda` se parte ao andar"
    return A


def folha(nome, destino, pose=None):
    """concept ao lado das vistas 3/4, frente, lado, costas e 3/4 de costas"""
    A = carrega(nome); cor, luz, uv, lado = A.atlas(); geo = A.geometria(None, uv, lado)
    corpo = json.loads((RAIZ / "ref/vanilla_rp/models/entity/humanoid.custom.geo.json").read_text())
    g = corpo["minecraft:geometry"][0]; g["bones"] = [b for b in g["bones"] if b["name"] not in ("hat", "jacket", "leftSleeve", "rightSleeve", "leftPants", "rightPants")]
    P = previa([(corpo, Image.open(RAIZ / "ref/vanilla_rp/steve.png")), (geo, cor)], pose=pose)
    magia = RAIZ / f"docs/concept/armaduras_magia/escolhidas/{nome}.png"
    if magia.exists():
        a = Image.open(magia).convert("RGB"); m = a.width // 2; alvo = a.crop((m - 320, 0, m + 320, 768)).resize((467, 560))
    elif nome.endswith("_f"):  # corte feminino
        a = Image.open(RAIZ / f"docs/concept/armaduras_f/escolhidas/{nome[:-2]}.png").convert("RGB"); m = a.width // 2
        alvo = a.crop((m - 320, 0, m + 320, 768)).resize((467, 560))
    else: alvo = Image.open(RAIZ / f"docs/concept/armaduras/escolhidas/{nome}.png").convert("RGB").crop((340, 0, 940, 720)).resize((467, 560))
    S = Image.new("RGB", (467 + P.width, 560)); S.paste(alvo, (0, 0)); S.paste(P, (467, 0)); S.save(destino)
    print(nome, "caixas:", len(A.cubos), {p: sum(c["peca"] == p for c in A.cubos) for p in PECAS}, "atlas", lado)


if __name__ == "__main__":
    import sys
    folha(sys.argv[1], sys.argv[2], json.loads(sys.argv[3]) if len(sys.argv) > 3 else None)
