#!/usr/bin/python3
"""0.16.7: os escudos (cinco, e três simples na 0.16.14) na mão -> geometria, atlas, brilho (MER), attachables, animações e ícones.
O desenho está em art/armas/escudos.py. Cada escudo entra nas duas mãos: a cadeia leftArm/leftItem é a de uso, a rightArm/rightItem
só mostra o escudo quando ele está na mão principal (quem decide é a escala de esc_mao por context.item_slot).

Estados (lidos do dono pelo attachable, combat/anim.ts `sinalDoGesto`): fendas:act = esc_ergue (erguido), esc_segura (recuo curto e
segue erguido), esc_parry (batida para fora e segue erguido), esc_quebra (guarda quebrada e baixa); qualquer outro valor = repouso.
Trocar fendas:act_n recomeça o gesto. A luz do Portão sobe um degrau por pancada (0 a 3) e apaga depois de 6 s sem levar golpe ou
quando a guarda quebra. A Meia-Lua se junta inteira no parry.

Em 3ª pessoa quem gira o braço e o escudo são os clipes do corpo (art/blockbench/build_player_escudo.py); aqui só ficam o
afastamento de cada escudo e o contrário do balanço do braço. Em 1ª pessoa o corpo não mexe e todo o gesto está aqui."""
import json, math, os, re, sys
from pathlib import Path
import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else RAIZ / "addon"
RP = ADDON / "RP"
sys.path[:0] = [str(RAIZ / "art/armas"), str(Path(__file__).resolve().parent)]
import escudos as ARTE
from anim_eval import rot_matrix

# os índices de fendas:act saem da própria lista das regras (importar gen_player_anims regravaria os clipes)
ACTS = re.findall(r'"([a-z0-9_]+)"', re.sub(r"//.*", "", re.search(r"export const ACTS = \[(.*?)\] as const", (Path(__file__).resolve().parent.parent / "src/combat/anim.ts").read_text(), re.S)[1]))
assert len(ACTS) == len(set(ACTS))
ACT = {a: ACTS.index(f"esc_{a}") for a in ("ergue", "segura", "parry", "quebra")}
TEX = "textures/entity/escudos"
# "" = rightItem; _l = leftItem, só em 3ª pessoa; _p = mão esquerda em 1ª pessoa, osso SOLTO (sem pai no jogador), como nos artefatos:
# preso ao leftItem, o cliente leva o escudo para o alto da tela, atrás das barras (visto na 0.16.7)
PEGA = {"": np.array([-6., 13.5, 0]), "_l": np.array([6., 13.5, 0]), "_p": np.array([6., 13.5, 0])}
DESVIO = .42    # no cliente tudo o que se segura aparece .21 da altura da tela mais baixo que na conta (gen_artefatos.DESVIO), em meias alturas
CAM = np.array([-1.054, 22.617, -2.584])     # a mesma de confere_1a_pessoa.py
R = lambda r: rot_matrix(-r[0], r[1], -r[2])

# repouso = altura do centro acima do punho; saia = quanto sai a mais para o lado com vestido até o chão;
# erguido = (x, y, z) do centro sobre a guarda; alt = altura na tela em meias alturas (repouso, erguido); y = altura do centro
CFG = {
    "broquel":   {"repouso": 2.0,  "saia": 0.0, "erguido": (-.7, 1.5, 0),   "agacha": 0, "sobe": 0, "alt": (0.76, 1.00), "y": (-.70, -.50)},
    "cavaleiro": {"repouso": 3.5,  "saia": 0.0, "erguido": (-1.5, .5, 0),    "agacha": 0, "sobe": 0, "alt": (1.03, 1.28), "y": (-.68, -.52)},
    "torre":     {"repouso": -.5,  "saia": 0.0, "erguido": (-2, -.5, -.6),  "agacha": 0.25, "sobe": 0.35, "alt": (1.32, 1.89), "y": (-.70, -.34)},
    "portao":    {"repouso": -1.3, "saia": 0.0, "erguido": (-2, 0, -.6),   "agacha": 0.5, "sobe": 0.5, "alt": (1.28, 1.77), "y": (-.70, -.38)},
    "lua":       {"repouso": 2.5,  "saia": 0.0, "erguido": (-1.5, 1.0, 0),   "agacha": 0, "sobe": 0, "alt": (0.89, 1.28), "y": (-.70, -.50)},
    # 0.16.14: o encaixe dos comuns (Broquel no disco, Cavaleiro nos compridos), só ajustado à altura de cada um
    "madeira":   {"repouso": 3.3,  "saia": 0.0, "erguido": (-1.5, .5, 0),    "agacha": 0, "sobe": 0, "alt": (0.99, 1.23), "y": (-.68, -.52)},
    "ferrado":   {"repouso": 2.2,  "saia": 0.0, "erguido": (-.9, 1.1, 0),    "agacha": 0, "sobe": 0, "alt": (0.92, 1.20), "y": (-.70, -.50)},
    "ferro":     {"repouso": 3.4,  "saia": 0.0, "erguido": (-1.5, .5, 0),    "agacha": 0, "sobe": 0, "alt": (1.02, 1.27), "y": (-.68, -.52)},
}
RENTE = 2.4      # do meio do braço (2 px até a pele) às costas da placa: a alça fica em volta do antebraço, sem vão
DIR_1P = 13.0, 12.0   # distância do centro à câmera: repouso, erguido


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")


def r4(v): return round(float(v), 4) + 0.0


def retangulos(m):
    m = m.copy()
    H, W = m.shape
    out = []
    for j in range(H):
        for i in range(W):
            if not m[j, i]: continue
            melhor, larg = (0, 0, 0), W
            for h in range(1, H - j + 1):
                k = 0
                while k < larg and i + k < W and m[j + h - 1, i + k]: k += 1
                larg = min(larg, k)
                if not larg: break
                melhor = max(melhor, (larg * h, larg, h))
            _, w, h = melhor
            m[j:j + h, i:i + w] = False
            out.append((i, j, w, h))
    return out


class Atlas:
    """prateleiras; guarda cor e matéria de cada texel"""
    def __init__(self, lado=256):
        self.L, self.x, self.y, self.h = lado, 0, 0, 0
        self.cor = np.zeros((lado, lado, 4), np.uint8)
        self.mat = np.full((lado, lado), "", dtype="<U1")

    def poe(self, img, m, mat):
        h, w = m.shape
        if self.x + w > self.L: self.x, self.y, self.h = 0, self.y + self.h + 1, 0
        assert self.y + h <= self.L, "atlas cheio"
        x, y = self.x, self.y
        self.cor[y:y + h, x:x + w][m] = np.dstack([img, np.full(m.shape, 255, np.uint8)])[m]
        self.mat[y:y + h, x:x + w][m] = mat[m]
        self.x += w + 1; self.h = max(self.h, h)
        return x, y


def caixas(nome, D):
    """partes -> (atlas, [(osso, caixa sem o punho)])"""
    g, A = D["g"], Atlas()
    v, out = g.v, []
    for q in D["partes"]:
        m = q["m"]
        if not m.any(): continue
        js, is_ = np.where(m)
        j0, j1, i0, i1 = js.min(), js.max() + 1, is_.min(), is_.max() + 1
        c = np.s_[j0:j1, i0:i1]
        mm, f, b, mf, mv = m[c], q["f"][c], q["b"][c], q["mat"][c], q["matv"][c]
        fx, fy = A.poe(f, mm, mf)
        bx, by = A.poe(b[:, ::-1], mm[:, ::-1], mv[:, ::-1])
        lx, ly = A.poe((f * .62).astype(np.uint8), mm, np.where(mf == "g", "t", mf))     # laterais, mais escuras
        z0, z1 = q["z"]
        for i, j, w, h in retangulos(mm):
            cx, cy = i + i0, j + j0
            u = lambda x, y, a, b_: {"uv": [int(x), int(y)], "uv_size": [a, b_]}
            out.append((q["osso"], {
                "origin": [r4((cx - g.W / 2) * v), r4((g.H / 2 - cy - h) * v), r4(z0)], "size": [r4(w * v), r4(h * v), r4(z1 - z0)],
                "uv": {"north": u(fx + i, fy + j, w, h), "south": u(bx + (mm.shape[1] - i - w), by + j, w, h),
                       "east": u(lx + i, ly + j, 1, h), "west": u(lx + i + w - 1, ly + j, 1, h),
                       "up": u(lx + i, ly + j, w, 1), "down": u(lx + i, ly + j + h - 1, w, 1)}}))
    return A, out


# (metal, emissivo, rugosidade)
MER = {"f": (170, 0, 105), "r": (90, 0, 175), "p": (200, 0, 65), "m": (0, 0, 225), "c": (0, 0, 205), "n": (0, 0, 130),
       "t": (0, 0, 160), "g": (0, 0, 190), "e": (0, 150, 190)}


def texturas(nome, A, nivel=None):
    """cor, MER e passe de brilho; no Portão, um jogo por nível da rachadura"""
    cor, mat = A.cor.copy(), A.mat
    verde, alfa = 0, 0
    if nivel is not None:
        k, verde, alfa = ((.82, 70, 150), (.95, 125, 100), (1.1, 190, 55), (1.3, 255, 12))[nivel]
        m = mat == "g"
        c = cor[..., :3].astype(float)
        c[m] = np.clip(c[m] * min(k, 1) + 255 * max(0, k - 1), 0, 255)
        cor[..., :3] = c.astype(np.uint8)
    mer = np.zeros((*mat.shape, 3), np.uint8)
    mer[..., 2] = 255
    for k, v in MER.items(): mer[mat == k] = v
    glow = np.zeros_like(cor)
    if nivel is not None:
        m = mat == "g"
        mer[m, 1] = verde
        glow[m] = cor[m]; glow[m, 3] = alfa
    e = mat == "e"
    glow[e] = cor[e]; glow[e, 3] = 90
    return cor, mer, glow


def salva(nome, cor, mer, glow):
    T = RP / TEX
    T.mkdir(parents=True, exist_ok=True)
    Image.fromarray(cor).save(T / f"{nome}.png")
    Image.fromarray(mer).save(T / f"{nome}_mer.png")
    for n in (nome, *([f"{nome}_glow"] if glow[..., 3].any() else [])):
        if n != nome: Image.fromarray(glow).save(T / f"{n}.png")
        grava(T / f"{n}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": n, "metalness_emissive_roughness": f"{nome}_mer"}})
    return bool(glow[..., 3].any())


# ------------------------------------------------------------------ geometria
def ossos(D, cubos):
    B = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]}, {"name": "body", "parent": "waist", "pivot": [0, 24, 0]},
         {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0]}, {"name": "rightItem", "parent": "rightArm", "pivot": [-6, 15, 1]},
         {"name": "leftArm", "parent": "body", "pivot": [5, 22, 0]}, {"name": "leftItem", "parent": "leftArm", "pivot": [6, 15, 1]}]
    g = D["g"]
    nomes = list(dict.fromkeys(o for o, _ in cubos if o != "esc_c"))
    for suf, pai in (("", "rightItem"), ("_l", "leftItem"), ("_p", None)):
        P = PEGA[suf]
        move = lambda c: {**c, "origin": [r4(c["origin"][k] + P[k]) for k in range(3)]}
        ant = pai
        for o in ("esc_mao", "esc_pose", "esc", "esc_c"):
            B.append({"name": o + suf, **({"parent": ant} if ant else {}), "pivot": [r4(x) for x in P]})
            ant = o + suf
        B[-1]["cubes"] = [move(c) for o, c in cubos if o == "esc_c"]
        for n in nomes:
            x, y = D["voa"].get(n, (0, 0))
            B.append({"name": n + suf, "parent": "esc_c" + suf, "pivot": [r4(P[0] + x * g.v), r4(P[1] - y * g.v), r4(P[2])], "cubes": [move(c) for o, c in cubos if o == n]})
    return B


# ------------------------------------------------------------------ 1ª pessoa
def euler(M):
    ry = math.asin(max(-1.0, min(1.0, -M[2, 0])))
    return [-math.degrees(math.atan2(M[2, 1], M[2, 2])), math.degrees(ry), -math.degrees(math.atan2(M[1, 0], M[0, 0]))]


def encaixe(suf, centro, giro):
    """posição e giro de esc_pose para o centro do escudo cair em `centro` com o giro `giro` no mundo"""
    if suf == "_p":     # osso solto: já está no espaço do modelo
        M, T = np.eye(3), np.zeros(3)
    else:
        M, piv = R((95, -45, 115)), np.array([-5., 22, 0])
        T = piv - M @ piv + np.array([13.5, -10, 12]) + M @ np.array([0, 0, -1.])
    Q = M.T @ R(giro)
    return M.T @ (np.array(centro, float) - T) - PEGA[suf], euler(Q)


def na_tela(sx, sy, d):
    """ponto a `d` px da câmera que cai em (sx, sy): sx em meias larguras (16:9), sy em meias alturas"""
    hh = .5 / .803 * d
    return np.array([CAM[0] + sx * hh * 16 / 9, CAM[1] + sy * hh, CAM[2] + d])


def poses_1p(nome, D):
    """(posição, giro, escala) por mão: repouso, erguido e o que cada gesto soma ao erguido"""
    g, C = D["g"], CFG[nome]
    js, is_ = np.where(np.logical_or.reduce([q["m"] for q in D["partes"] if q["osso"] != "inteira"]))
    alt, larg = (js.max() - js.min() + 1) * g.v, (is_.max() - is_.min() + 1) * g.v
    out = {}
    for suf in ("", "_p"):
        lado = 1 if suf == "_p" else -1
        estados = {}
        for est, i, gr in (("repouso", 0, (4, -42, -6)), ("erguido", 1, (0, -158, -3))):
            d = DIR_1P[i]
            esc = C["alt"][i] * (.5 / .803 * d) / alt
            meia = larg * esc / 2 * abs(math.cos(math.radians(gr[1]))) / ((.5 / .803 * d) * 16 / 9)
            sx = -(.90 - meia) if i == 0 else -(.25 + meia)    # repouso no canto; erguido com a borda direita a .25 da mira
            giro = (gr[0], gr[1] * lado, gr[2] * lado)
            if suf == "": giro = (gr[0], -gr[1], -gr[2])
            estados[est] = (sx * lado, C["y"][i] + (.07 if i == 0 else 0), d, giro, esc)
        sx, sy, d, giro, esc = estados["erguido"]

        def com(dx=0, dy=0, dz=0, rx=0, ry=0, rz=0):
            return (sx + dx * lado, sy + dy, d + dz, (giro[0] + rx, giro[1] + ry * lado, giro[2] + rz * lado), esc)
        estados.update(segura=com(0, -.07, -1.6, 7, 0, -5), parry=com(-.16, .07, 3.0, -4, -34, 14), quebra=com(-.12, -.34, .5, -30, 30, 46))
        if suf == "":    # na mão principal o escudo só é mostrado
            estados = {k: estados["repouso"] for k in estados}
        res = {}
        for k, (x, y, dist, gr, e) in estados.items():
            pos, rot = encaixe(suf, na_tela(x, y + DESVIO, dist), gr)
            res[k] = (pos, np.array(rot), e)
        for k in ("erguido", "segura", "parry", "quebra"):    # o mesmo giro pelo caminho curto
            res[k] = (res[k][0], res["repouso"][1] + (res[k][1] - res["repouso"][1] + 180) % 360 - 180, res[k][2])
        out[suf] = res
    return out


V = "v.fendas_es_"


def mistura(base, partes):
    """'base + d1 * peso1 + ...' sem os termos nulos"""
    e = f"{r4(base)}"
    for d, peso in partes:
        if abs(d) > 1e-3: e += f" + {r4(d)} * {V}{peso}"
    return e if "v." in e else r4(base)


def anim_1p(P):
    bones = {}
    for suf, E in P.items():
        rep, erg = E["repouso"], E["erguido"]
        termos = lambda i, k: [(erg[i][k] - rep[i][k], "k"), *[(E[g][i][k] - erg[i][k], n) for g, n in (("segura", "r"), ("parry", "p"), ("quebra", "q"))]]
        e = mistura(rep[2], [(erg[2] - rep[2], "k")])
        bones["esc_pose" + suf] = {"position": [mistura(rep[0][k], termos(0, k)) for k in range(3)],
                                   "rotation": [mistura(rep[1][k], termos(1, k)) for k in range(3)], "scale": e}
    return {"loop": True, "bones": bones}


def endireita():
    """agachar é o gesto de erguer: o jogo deita o corpo 28° e o escudo iria junto. Giro de esc_pose_l que o põe de volta a prumo na guarda"""
    sys.path.insert(0, str(RAIZ / "art/blockbench"))
    from build_player_escudo import GUARDA as G
    braco = np.array(G[("leftArm", "rotation")]) - (18, 0, 0)
    base = R(G[("body", "rotation")])
    ri = R(G[("leftItem", "rotation")])
    de_pe = base @ R(braco) @ ri
    agachado = R((28, 0, 0)) @ base @ R(braco - (5.7, 0, 0)) @ ri
    return euler(agachado.T @ de_pe)


def anim_3p(nome):
    C = CFG[nome]
    ex, ey, ez = C["erguido"]
    dx, dy, dz = endireita()
    rz = lambda: f"-{RENTE} - {C['saia']} * {V}saia"
    return {"loop": True, "bones": {
        # o contrário do que o jogo faz no braço (segurar, andar, agachar): o escudo fica a prumo
        "esc_pose": {"rotation": [f"{V}braco_d", 0, 0]},
        "esc_pose_l": {"rotation": [f"{V}braco_e * (1.0 - {V}k) + {r4(dx)} * {V}k * {V}agacha / 5.7", f"{r4(dy)} * {V}k * {V}agacha / 5.7", f"{r4(dz)} * {V}k * {V}agacha / 5.7"]},
        "esc": {"rotation": [0, 90, 0]},
        "esc_l": {"rotation": [0, -90, 0]},
        "esc_c": {"position": [0, f"{C['repouso']} + {V}agacha * {C['agacha']}", rz()]},
        "esc_c_l": {"position": [mistura(0, [(ex, "k")]), f"{C['repouso']} + {r4(ey - C['repouso'])} * {V}k + {V}agacha * ({C['agacha']} * (1.0 - {V}k) + {C['sobe']} * {V}k)",
                                 f"(-{RENTE} - {C['saia']} * {V}saia) * (1.0 - {V}k) + {r4(-RENTE + ez)} * {V}k - {r4(C['sobe'] * 5.5)} * math.min(1.0, {V}r * 2.0) * {V}agacha / 5.7"]}}}


# ------------------------------------------------------------------ estado no cliente
def saias():
    t = (ADDON / "src/realm/armaduras_dados.ts").read_text()
    return json.loads(re.search(r"SAIAS_LONGAS = new Set<number>\((\[[^\]]*\])\)", t)[1])


def estados():
    dono = "c.owning_entity -> q."
    ini = [f"{V}k = 0.0;", f"{V}t = 9.0;", f"{V}h = 9.0;", f"{V}a_ant = -1.0;", f"{V}n_ant = -1.0;", f"{V}niv = 0.0;", f"{V}r = 0.0;", f"{V}p = 0.0;",
           f"{V}q = 0.0;", f"{V}j = 0.0;", f"{V}saia = 0.0;", f"{V}braco_d = 18.0;", f"{V}braco_e = 18.0;"]
    a, t = f"{V}a", f"{V}t"
    longas = " || ".join(f"{V}calca == {n}" for n in saias()) or "0.0"
    pre = [
        f"{V}dt = math.min(query.delta_time, 0.05);",
        f"{a} = {dono}property('fendas:act');",
        f"{V}n = {dono}property('fendas:act_n');",
        f"{V}novo = ({V}a_ant >= 0.0 && ({a} != {V}a_ant || {V}n != {V}n_ant)) ? 1.0 : 0.0;",
        f"{t} = {V}novo > 0.5 ? 0.0 : {t} + {V}dt;",
        f"{V}bateu = ({V}novo > 0.5 && {a} == {ACT['segura']}) ? 1.0 : 0.0;",
        f"{V}h = {V}bateu > 0.5 ? 0.0 : {V}h + {V}dt;",
        f"{V}niv = {V}bateu > 0.5 ? math.min(3.0, {V}niv + 1.0) : (({V}h > 6.0 || ({a} == {ACT['quebra']} && {t} > 0.5)) ? 0.0 : {V}niv);",
        f"{V}a_ant = {a};", f"{V}n_ant = {V}n;",
        f"{V}alvo = ({a} == {ACT['ergue']} || {a} == {ACT['segura']} || {a} == {ACT['parry']}) ? 1.0 : 0.0;",
        f"{V}k = {V}k + ({V}alvo - {V}k) * math.min(1.0, {V}dt * 16.0);",
        f"{V}r = ({a} == {ACT['segura']} && {t} < 0.3) ? math.sin({t} * 600.0) : 0.0;",
        f"{V}p = ({a} == {ACT['parry']} && {t} < 0.45) ? math.sin({t} * 400.0) : 0.0;",
        f"{V}q = ({a} == {ACT['quebra']} && {t} < 1.1) ? ({t} < 0.15 ? {t} / 0.15 : ({t} > 0.75 ? (1.1 - {t}) / 0.35 : 1.0)) : 0.0;",
        f"{V}j = ({a} == {ACT['parry']} && {t} < 0.7) ? ({t} < 0.12 ? {t} / 0.12 : ({t} < 0.45 ? 1.0 : (0.7 - {t}) / 0.25)) : 0.0;",
        f"{V}calca = {dono}property('fendas:arm_calca');",
        f"{V}saia = ({longas}) ? 1.0 : 0.0;",
        f"{V}passo = math.cos(({dono}modified_distance_moved) * 38.17) * ({dono}modified_move_speed) * 57.3;",
        f"{V}agacha = ({dono}is_sneaking) ? 5.7 : 0.0;",
        f"{V}braco_d = 18.0 + {V}passo * 0.5 + {V}agacha;",
        f"{V}braco_e = 18.0 - {V}passo * 0.5 + {V}agacha;",
    ]
    return ini, pre


def rc_portao():
    def c(mat, arr, nomes): return {"geometry": "Geometry.default", "materials": [{"*": f"Material.{mat}"}], "arrays": {"textures": {f"Array.{arr}": [f"Texture.{n}" for n in nomes]}},
                                    "textures": [f"Array.{arr}[{V}niv]"]}
    return {"controller.render.fendas_escudo_portao": c("default", "base", ("default", "n1", "n2", "n3")),
            "controller.render.fendas_escudo_portao_luz": c("glow", "luz", ("glow", "g1", "g2", "g3"))}


def main():
    ini, pre = estados()
    anims = {"animation.fendas_escudo.lado": {"loop": True, "bones": {"esc_mao": {"scale": "context.item_slot == 'main_hand' ? 1.0 : 0.0"},
                                                                      "esc_mao_l": {"scale": "(context.item_slot == 'off_hand' && !context.is_first_person) ? 1.0 : 0.0"},
                                                                      "esc_mao_p": {"scale": "(context.item_slot == 'off_hand' && context.is_first_person) ? 1.0 : 0.0"}}}}
    grava(RP / "render_controllers/fendas_escudo.rc.json", {"format_version": "1.10.0", "render_controllers": {
        "controller.render.fendas_escudo_glow": {"geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "textures": ["Texture.glow"]}, **rc_portao()}})
    medidas = {}
    for nome, fn in ARTE.ESCUDOS.items():
        D = fn(); A, cubos = caixas(nome, D)
        textura = {"default": f"{TEX}/{nome}"}
        rcs = ["controller.render.item_default"]
        brilha = salva(nome, *texturas(nome, A, 0 if nome == "portao" else None))
        if nome == "portao":
            textura["glow"] = f"{TEX}/{nome}_glow"
            for n in (1, 2, 3):
                salva(f"{nome}_n{n}", *texturas(nome, A, n))
                textura[f"n{n}"], textura[f"g{n}"] = f"{TEX}/{nome}_n{n}", f"{TEX}/{nome}_n{n}_glow"
            rcs = ["controller.render.fendas_escudo_portao", "controller.render.fendas_escudo_portao_luz"]
        elif brilha:
            textura["glow"] = f"{TEX}/{nome}_glow"
            rcs.append("controller.render.fendas_escudo_glow")
        idg = f"fendas_escudo_{nome}"
        grava(RP / f"models/entity/{idg}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.{idg}", "texture_width": A.L, "texture_height": A.L, "visible_bounds_width": 4,
                            "visible_bounds_height": 4, "visible_bounds_offset": [0, 1.5, 0]}, "bones": ossos(D, cubos)}]})
        an = lambda k: f"animation.fendas_escudo.{nome}_{k}"
        anims[an("primeira")] = anim_1p(poses_1p(nome, D))
        anims[an("terceira")] = anim_3p(nome)
        usa = {"lado": "animation.fendas_escudo.lado", "primeira": an("primeira"), "terceira": an("terceira")}
        anima = ["lado", {"primeira": "context.is_first_person == 1.0"}, {"terceira": "context.is_first_person != 1.0"}]
        if D.get("voa"):
            g, B = D["g"], {}
            for suf in PEGA:
                for n, (x, y) in D["voa"].items():    # os pedaços correm para o centro: os vãos fecham
                    B[n + suf] = {"position": [f"{r4(-x * g.v * .24)} * {V}j", f"{r4(y * g.v * .24)} * {V}j", 0]}
                B["inteira" + suf] = {"scale": f"{V}j > 0.6 ? 1.0 : 0.0"}
            anims[an("junta")] = {"loop": True, "bones": B}
            usa["junta"] = an("junta"); anima.append("junta")
        grava(RP / f"attachables/escudo_{nome}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
            "identifier": f"fendas:escudo_{nome}", "materials": {"default": "entity_alphatest", "glow": "entity_emissive_alpha"}, "textures": textura,
            "geometry": {"default": f"geometry.{idg}"}, "animations": usa, "scripts": {"initialize": ini, "pre_animation": pre, "animate": anima},
            "render_controllers": rcs}}})
        d = RP / "textures/items"
        d.mkdir(parents=True, exist_ok=True)
        ARTE.icone(nome).save(d / f"escudo_{nome}.png")
        todos = [c for o, c in cubos if o != "inteira"]
        ext = lambda k: (min(c["origin"][k] for c in todos), max(c["origin"][k] + c["size"][k] for c in todos))
        medidas[nome] = [round(float(b - a), 2) for a, b in (ext(0), ext(1), ext(2))]
        print(nome, len(cubos), "caixas; largura, altura, fundo (px):", medidas[nome])
    grava(RP / "animations/fendas_escudo.animation.json", {"format_version": "1.8.0", "animations": anims})


if __name__ == "__main__":
    main()
