"""Ajudantes, exportação, checagem e prévia dos artefatos flutuantes (art/artefatos/<id>.py: `repouso()` e `ataque()`).

Cada forma devolve {"ossos", "caixas", "clipes"}. Unidade: 16 px = 1 bloco; frente = -Z.
- `caixas` usa o formato do kit das armaduras: {osso, de, ate, tinta(face,u,v,W,H), giro, pivo}.
- `ossos[].rotation` e `caixas[].giro` estão na convenção de modelagem do kit (giro x positivo tomba o topo para a frente);
  `geometria()` converte para a do arquivo ([x, -y, -z]) e troca east/west.
- `clipes` já estão no formato e na convenção do arquivo de animação do Bedrock (rotação somada à do osso).

Uso: /usr/bin/python3 comum.py <id> <pasta_de_saida> <sufixo>   (um artefato por vez: folhas, tira e checagem)
"""
import importlib.util, json, math, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "armaduras"))
import kit
from kit import FACES, _rot, brilha, desenho, hexc, liso, placa, por, tom  # noqa: F401 (reexportados para os modelos)

FOLGA = .1
IMPACTO = .45
TEMPOS_TIRA = (.15, .35, .45, .6, .8)


def r2(v): return round(float(v), 3)


# ---------------------------------------------------------------- tintas próprias
def gema(escuro, meio, claro, brilho=True, moldura=True):
    """faceta: moldura escura sem brilho, miolo em 2 tons com um reflexo diagonal"""
    a, b, c = hexc(escuro), hexc(meio), hexc(claro)

    def p(f, u, v, W, H):
        if moldura and W > 2 and H > 2 and (u in (0, W - 1) or v in (0, H - 1)): return a
        d = (u + .5) / W + (v + .5) / H
        col = c if d < .72 else b
        if f == "down": col = tom(col, -.25)
        return (col, True) if brilho else col
    return p


# ---------------------------------------------------------------- construção
class Modelo:
    def __init__(self):
        self.ossos, self.caixas = [{"name": "art_raiz", "parent": None, "pivot": [0, 0, 0]}], []

    def osso(self, nome, pai="art_raiz", pivo=(0, 0, 0), giro=None):
        o = {"name": nome, "parent": pai, "pivot": [r2(v) for v in pivo]}
        if giro is not None and any(abs(v) > 1e-6 for v in giro): o["rotation"] = [r2(v) for v in giro]
        self.ossos.append(o)
        return nome

    def cx(self, osso, centro, tam, tinta, giro=None, pivo=None):
        de = [r2(c - t / 2) for c, t in zip(centro, tam)]; ate = [r2(c + t / 2) for c, t in zip(centro, tam)]
        g = [r2(v) for v in giro] if giro is not None and any(abs(v) > 1e-6 for v in giro) else None
        self.caixas.append(dict(osso=osso, de=de, ate=ate, tinta=tinta, giro=g, pivo=[r2(v) for v in (pivo or centro)] if g else None))

    def barra(self, osso, p0, p1, larg, prof, tinta, sobra=0.0):
        """caixa deitada entre dois pontos (comprimento no y local)"""
        p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0; L = float(np.linalg.norm(d)); d /= L
        giro = (math.degrees(-math.asin(max(-1, min(1, d[2])))), 0, math.degrees(math.atan2(-d[0], d[1])))
        self.cx(osso, (p0 + p1) / 2, (larg, L + sobra, prof), tinta, giro)

    def mundo(self, fn):
        """pinta a última caixa pela posição de cada texel: fn(face, ponto (x,y,z) no modelo) -> cor | (cor, True) | None"""
        c = self.caixas[-1]

        def p(f, u, v, W, H):
            (x0, y0, z0), (x1, y1, z1) = c["de"], c["ate"]
            s, t = (u + .5) / W, (v + .5) / H
            if f in ("north", "south"):
                q = (x1 - s * (x1 - x0) if f == "north" else x0 + s * (x1 - x0), y1 - t * (y1 - y0), z0 if f == "north" else z1)
            elif f in ("east", "west"):
                q = (x1 if f == "east" else x0, y1 - t * (y1 - y0), z1 - s * (z1 - z0) if f == "east" else z0 + s * (z1 - z0))
            else:
                q = (x0 + s * (x1 - x0), y1 if f == "up" else y0, z1 - t * (z1 - z0) if f == "up" else z0 + t * (z1 - z0))
            R, pv = _local(c)
            return fn(f, R @ (np.array(q) - pv) + pv)
        c["tinta"] = p

    def forma(self, clipes, escala=1.0):
        """`escala` encolhe o modelo inteiro (caixas, pivôs e deslocamentos dos clipes) em torno de (0,0,0)"""
        if escala != 1.0:
            s = lambda v: [r2(x * escala) for x in v]
            for o in self.ossos: o["pivot"] = s(o["pivot"])
            for c in self.caixas:
                c["de"], c["ate"] = s(c["de"]), s(c["ate"])
                if c["pivo"]: c["pivo"] = s(c["pivo"])
            for clipe in clipes.values():
                for canais in clipe["bones"].values():
                    p = canais.get("position")
                    if isinstance(p, dict): canais["position"] = {t: s(v) for t, v in p.items()}
                    elif p: assert not any(isinstance(x, str) for x in p), "escala não vale para molang"
        descola(self.ossos, self.caixas)
        return {"ossos": self.ossos, "caixas": self.caixas, "clipes": clipes}


def direcao_para_giro(d):
    """giro (a, b, 0) que leva o eixo -Z local à direção d"""
    d = np.array(d, float); d /= np.linalg.norm(d)
    return [math.degrees(-math.asin(max(-1, min(1, d[1])))), math.degrees(math.atan2(d[0], -d[2])), 0.0]


def rot_arquivo(g):
    """convenção de modelagem -> arquivo (animação e geometria)"""
    return [r2(g[0]), r2(-g[1]), r2(-g[2])]


def curva(pontos, n=240):
    """Catmull-Rom pelos pontos de controle -> polilinha densa"""
    P = [np.array(p, float) for p in pontos]; P = [2 * P[0] - P[1], *P, 2 * P[-1] - P[-2]]
    sai = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for t in np.linspace(0, 1, n // (len(P) - 3), endpoint=False):
            sai.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    sai.append(P[-2])
    return np.array(sai)


def juntas(pontos, comprimentos):
    """juntas ao longo da curva, a partir do primeiro ponto, com os comprimentos dados"""
    C = curva(pontos, 600); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    fim = (C[-1] - C[-2]) / np.linalg.norm(C[-1] - C[-2])
    alvo = np.concatenate([[0], np.cumsum(comprimentos)])
    return [np.array([np.interp(a, s, C[:, k]) for k in range(3)]) + fim * max(0, a - s[-1]) for a in alvo]


# ---------------------------------------------------------------- transformações
def _ossos(dados): return {o["name"]: o for o in dados}


def _mundo(por_nome, nome, pose, mem):
    """(M, t) do osso em coordenadas do arquivo; pose = {osso: (rot, pos, escala)}"""
    if nome not in mem:
        b = por_nome[nome]; pv = np.array(b["pivot"], float)
        rot, pos, esc = pose.get(nome, ((0, 0, 0), (0, 0, 0), (1, 1, 1)))
        base = rot_arquivo(b.get("rotation", (0, 0, 0)))
        g = [base[i] + rot[i] for i in range(3)]
        M = _rot(-g[0], g[1], -g[2]) @ np.diag(esc); t = pv - M @ pv + np.array(pos, float)
        if b.get("parent"):
            P, q = _mundo(por_nome, b["parent"], pose, mem); M, t = P @ M, P @ t + q
        mem[nome] = (M, t)
    return mem[nome]


def _local(c):
    """(R, pivô) do giro próprio da caixa"""
    if not c.get("giro"): return np.eye(3), np.zeros(3)
    g = rot_arquivo(c["giro"])
    return _rot(-g[0], g[1], -g[2]), np.array(c["pivo"], float)


CANTOS = {"north": ((0, 1, 0), (1, 1, 0), (0, 0, 0)), "south": ((1, 1, 1), (0, 1, 1), (1, 0, 1)), "east": ((0, 1, 1), (0, 1, 0), (0, 0, 1)),
          "west": ((1, 1, 0), (1, 1, 1), (1, 0, 0)), "up": ((0, 1, 1), (1, 1, 1), (0, 1, 0)), "down": ((0, 0, 0), (1, 0, 0), (0, 0, 1))}


def _faces(ossos, caixas, pose=None):
    """(índice da caixa, face, canto, aresta1, aresta2) no mundo"""
    por_nome, pose, mem = _ossos(ossos), pose or {}, {}
    for i, c in enumerate(caixas):
        M, t = _mundo(por_nome, c["osso"], pose, mem); R, pv = _local(c)
        lim = (c["de"], c["ate"])
        for f, k in CANTOS.items():
            a, b, d = (M @ (R @ (np.array([lim[q[0]][0], lim[q[1]][1], lim[q[2]][2]], float) - pv) + pv) + t for q in k)
            yield i, f, a, b - a, d - a


# ---------------------------------------------------------------- faces no mesmo plano
def _recorta(pol, ret):
    """área da interseção de um polígono convexo com outro (Sutherland-Hodgman)"""
    def area(p): return .5 * sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))
    if area(ret) < 0: ret = ret[::-1]
    for i in range(len(ret)):
        a, b = ret[i - 1], ret[i]
        lado = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        # área de `ret` positiva aqui quer dizer sentido horário na conta acima: dentro é lado <= 0
        novo = []
        for j in range(len(pol)):
            p, q = pol[j - 1], pol[j]; sp, sq = lado(p), lado(q)
            if (sp <= 0) != (sq <= 0): novo.append(p + (q - p) * (sp / (sp - sq)))
            if sq <= 0: novo.append(q)
        pol = novo
        if not pol: return 0.0
    return abs(area(pol))


def coplanares(ossos, caixas, pose=None):
    F = list(_faces(ossos, caixas, pose))
    N = np.array([np.cross(e1, e2) for *_, e1, e2 in F]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    A = np.array([a for _, _, a, _, _ in F]); D = (N * A).sum(1); S = N @ N.T
    cand = (np.abs(S) > .9995) & (np.abs(D[:, None] - np.sign(S) * D[None, :]) < FOLGA - 1e-4)
    ruins = []
    for i, j in zip(*np.nonzero(np.triu(cand, 1))):
        a, b = F[i], F[j]
        if a[0] == b[0]: continue
        u = a[3] / np.linalg.norm(a[3]); v = np.cross(N[i], u)
        quad = lambda q: [np.array([p @ u, p @ v]) for p in (q[2], q[2] + q[3], q[2] + q[3] + q[4], q[2] + q[4])]
        if _recorta(quad(a), quad(b)) > .02: ruins.append((a[0], a[1], b[0], b[1]))
    return ruins


def descola(ossos, caixas):
    """afasta para fora (0,11) a face da caixa posterior de cada par colado, até sobrar a folga"""
    eixo = {"north": ("de", 2, -1), "south": ("ate", 2, 1), "west": ("ate", 0, 1), "east": ("de", 0, -1), "up": ("ate", 1, 1), "down": ("de", 1, -1)}
    for volta in range(40):
        ruins = coplanares(ossos, caixas)
        if not ruins: return
        feitos = set()
        for _, _, j, f in ruins:
            if (j, f) in feitos: continue
            feitos.add((j, f)); k, e, s = eixo[f]; caixas[j][k][e] = r2(caixas[j][k][e] + s * (.11 + .013 * (volta % 3)))
    raise AssertionError(coplanares(ossos, caixas)[:5])


# ---------------------------------------------------------------- animação
def _molang(v, t):
    if isinstance(v, (int, float)): return float(v)
    s = v.replace("query.anim_time", f"({t})").replace("q.anim_time", f"({t})")
    m = re.fullmatch(r"(.+?)\?(.+?):(.+)", s)
    if m: s = f"(({m[2]}) if ({m[1]}) else ({m[3]}))"
    M = type("M", (), dict(sin=staticmethod(lambda x: math.sin(math.radians(x))), cos=staticmethod(lambda x: math.cos(math.radians(x))),
                           abs=abs, mod=staticmethod(math.fmod), clamp=staticmethod(lambda x, a, b: max(a, min(b, x)))))
    return float(eval(s.strip(), {"math": M}))


def _canal(tr, t):
    if isinstance(tr, list): return [_molang(x, t) for x in tr]
    if isinstance(tr, (int, float, str)): return [_molang(tr, t)] * 3
    ks = sorted((float(k), v) for k, v in tr.items())
    if t <= ks[0][0]: return _canal(ks[0][1], t)
    for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
        if t <= t1:
            a = (t - t0) / (t1 - t0)
            return [p + (q - p) * a for p, q in zip(_canal(v0, t), _canal(v1, t))]
    return _canal(ks[-1][1], t)


def pose_em(clipe, t):
    return {o: (_canal(ch.get("rotation", [0, 0, 0]), t), _canal(ch.get("position", [0, 0, 0]), t), _canal(ch.get("scale", [1, 1, 1]), t))
            for o, ch in clipe.get("bones", {}).items()}


# ---------------------------------------------------------------- exportação
def atlas(dados, tam):
    """usa o atlas do kit, com a maior densidade de texel que couber em `tam`"""
    A = kit.Armadura("art"); A.cubos = dados["caixas"]; antes = kit.PPU
    try:
        for ppu in (3, 2, 1.5, 1.25, 1, .8):
            kit.PPU = ppu
            try: cor, luz, uv, lado = A.atlas(tam)
            except AssertionError: continue
            return cor, luz, uv, lado, ppu
        raise AssertionError(f"textura não cabe em {tam}")
    finally: kit.PPU = antes


def geometria(dados, uv, lado, nome):
    ossos = []
    for o in dados["ossos"]:
        cs = []
        for c, q in zip(dados["caixas"], uv):
            if c["osso"] != o["name"]: continue
            d = {"origin": [r2(v) for v in c["de"]], "size": [r2(b - a) for a, b in zip(c["de"], c["ate"])], "uv": kit._para_o_jogo(q)}
            if c.get("giro"): d["rotation"], d["pivot"] = rot_arquivo(c["giro"]), c["pivo"]
            cs.append(d)
        b = {"name": o["name"], "pivot": o["pivot"]}
        if o.get("parent"): b["parent"] = o["parent"]
        if o.get("rotation"): b["rotation"] = rot_arquivo(o["rotation"])
        if cs: b["cubes"] = cs
        ossos.append(b)
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
        "identifier": f"geometry.fendas.art_{nome}", "texture_width": lado, "texture_height": lado,
        "visible_bounds_width": 8, "visible_bounds_height": 8, "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos}]}


# ---------------------------------------------------------------- prévia (profundidade por pixel, mesma luz do kit)
def _pontos(dados, pose):
    return np.array([p for _, _, a, e1, e2 in _faces(dados["ossos"], dados["caixas"], pose) for p in (a, a + e1, a + e2, a + e1 + e2)])


def quadro(dados, poses, vistas, larg, alto):
    """(centro, escala) que enquadra todas as poses e vistas [(yaw, inclina)]"""
    P = np.concatenate([_pontos(dados, p) for p in poses]); centro = (P.max(0) + P.min(0)) / 2
    mx = my = 1e-3
    for yaw, inc in vistas:
        q = (P - centro) @ (_rot(inc, 0, 0) @ _rot(0, yaw, 0)).T
        mx, my = max(mx, np.abs(q[:, 0]).max()), max(my, np.abs(q[:, 1]).max())
    return centro, min(larg * .47 / mx, alto * .47 / my)


def pinta(dados, tex, luz, uv, pose, yaw, inc, centro, esc, larg, alto, fundo=(128, 128, 128)):
    tela = np.zeros((alto, larg, 3)); tela[:] = fundo; prof = np.full((alto, larg), 1e9)
    T = np.asarray(tex).astype(float); G = np.asarray(luz)[..., 3] > 0; V = _rot(inc, 0, 0) @ _rot(0, yaw, 0)
    lista = [kit._para_o_jogo(q) for q in uv]
    for i, f, a, e1, e2 in _faces(dados["ossos"], dados["caixas"], pose):
        q = lista[i].get(f)
        if not q: continue
        a, e1, e2 = V @ (a - centro), V @ e1, V @ e2
        nn = np.cross(e1, e2); nn /= np.linalg.norm(nn) + 1e-9
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-6: continue
        pts = np.array([a, a + e1, a + e2, a + e1 + e2]); sx, sy = pts[:, 0] * esc + larg / 2, alto / 2 - pts[:, 1] * esc
        x0, x1, y0, y1 = max(0, int(sx.min())), min(larg - 1, int(sx.max()) + 1), max(0, int(sy.min())), min(alto - 1, int(sy.max()) + 1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        dx, dy = (X - larg / 2) / esc - a[0], (alto / 2 - Y) / esc - a[1]
        s, r = (dx * e2[1] - dy * e2[0]) / det, (dy * e1[0] - dx * e1[1]) / det
        z = a[2] + s * e1[2] + r * e2[2]; bom = (s >= -1e-4) & (s < 1) & (r >= -1e-4) & (r < 1)
        U = (q["uv"][0] + np.clip(s, 0, .999) * q["uv_size"][0]).astype(int); W = (q["uv"][1] + np.clip(r, 0, .999) * q["uv_size"][1]).astype(int)
        U, W = np.clip(U, 0, T.shape[1] - 1), np.clip(W, 0, T.shape[0] - 1)
        t4 = T[W, U]; jan = prof[y0:y1 + 1, x0:x1 + 1]; bom &= (t4[..., 3] > 127) & (z < jan)
        sombra = .62 + .38 * abs(float(np.dot(nn, np.array([-.35, .75, -.56]))))
        cor = t4[..., :3] * np.where(G[W, U], 1.0, sombra)[..., None]
        jan[bom] = z[bom]; tela[y0:y1 + 1, x0:x1 + 1][bom] = cor[bom]
    return Image.fromarray(tela.clip(0, 255).astype("uint8"))


def checa(ident, forma, d, tam):
    nomes = [o["name"] for o in d["ossos"]]; erros = []
    if len(set(nomes)) != len(nomes): erros.append("osso repetido")
    for o in d["ossos"]:
        if o["parent"] is not None and o["parent"] not in nomes[:nomes.index(o["name"])]: erros.append(f"pai de {o['name']}")
    erros += [f"caixa em osso inexistente {c['osso']}" for c in d["caixas"] if c["osso"] not in nomes]
    nome_clipe, clipe = next(iter(d["clipes"].items()))
    erros += [f"clipe cita osso inexistente {o}" for o in clipe["bones"] if o not in nomes]
    cop = coplanares(d["ossos"], d["caixas"])
    if cop: erros.append(f"{len(cop)} faces no mesmo plano")
    n = len(d["caixas"]); lo, hi = (15, 35) if forma == "repouso" else (40, 100)
    if not lo <= n <= hi: erros.append(f"{n} caixas fora de {lo}-{hi}")
    P = _pontos(d, {}); ext = P.max(0) - P.min(0)
    cor, luz, uv, lado, ppu = atlas(d, tam)
    json.dumps(geometria(d, uv, lado, f"{ident}_{forma}")); json.dumps(d["clipes"])
    moveis = len(clipe["bones"])
    print(f"{ident} {forma}: {n} caixas, {len(nomes)} ossos ({moveis} animados), atlas {lado} ({ppu} texel/px), "
          f"tamanho {ext.round(1).tolist()}, y {P[:, 1].min():.1f}..{P[:, 1].max():.1f}, clipe {nome_clipe}; erros: {erros or 'nenhum'}")


def carrega(ident):
    s = importlib.util.spec_from_file_location("art_" + ident, AQUI / (ident + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def folhas(ident, saida, sufixo=""):
    saida = Path(saida); m = carrega(ident)
    for forma, tam in (("repouso", 128), ("ataque", 256)):
        d = getattr(m, forma)(); checa(ident, forma, d, tam)
        cor, luz, uv, lado, _ = atlas(d, tam)
        clipe = next(iter(d["clipes"].values()))
        pose = pose_em(clipe, 0 if forma == "repouso" else .15)
        conc = Image.open(saida / f"{ident}_{forma}_concept.png").convert("RGB")
        k = min(340 / conc.width, 440 / conc.height); conc = conc.resize((int(conc.width * k), int(conc.height * k)), Image.NEAREST)
        inc = -24 if forma == "ataque" else -20          # negativo = câmera de cima, como no concept
        yaws = [(35, inc), (0, -8), (90, -8), (180, -8)]
        S = Image.new("RGB", (1560, 460), (128, 128, 128)); S.paste(conc, (0, (460 - conc.height) // 2))
        centro, esc = quadro(d, [pose], yaws, 304, 450)
        dr = ImageDraw.Draw(S)
        for n, (yaw, i2) in enumerate(yaws):
            S.paste(pinta(d, cor, luz, uv, pose, yaw, i2, centro, esc, 304, 450), (342 + n * 304, 10))
            dr.text((350 + n * 304, 2), ("3/4", "frente", "lado", "costas")[n], fill=(0, 0, 0))
        S.save(saida / f"{ident}_{forma}{sufixo}.png")
        if forma == "ataque":
            poses = [pose_em(clipe, t) for t in TEMPOS_TIRA]
            yaw = getattr(m, "YAW_TIRA", 65)
            centro, esc = quadro(d, poses, [(yaw, -18)], 310, 420)
            S = Image.new("RGB", (1550, 420), (128, 128, 128)); dr = ImageDraw.Draw(S)
            for n, (t, p) in enumerate(zip(TEMPOS_TIRA, poses)):
                S.paste(pinta(d, cor, luz, uv, p, yaw, -18, centro, esc, 310, 420), (n * 310, 0))
                dr.text((n * 310 + 8, 4), f"{t:.2f} s", fill=(0, 0, 0)); dr.line((n * 310, 0, n * 310, 420), fill=(90, 90, 90))
            S.save(saida / f"{ident}_tira{sufixo}.png")


if __name__ == "__main__":
    folhas(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
