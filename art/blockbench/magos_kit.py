"""Base dos três magos do mundo (build_mago_*.py): pintura em 4 tons, esqueleto com cajado, poses por
parâmetros (IK de bandidos_kit), pano com atraso e cozimento a 24 q/s.

Frente = -Z, direita do personagem = +X, 2 px por unidade, atlas 256. A pose de repouso da geometria é a guarda
(cajado na mão direita); cada clipe é a pose inteira, para um controlador que toca um por vez (fendas:estado).
"""
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
from build_dis_desbotados import hexc, mmul, mt, mv, unit

TAU = 2 * math.pi
FPS = K.FPS
K.SIZE = D.SIZE = 256


# ================================================================ pintura
def rampa(*tons):
    """4 tons, do contorno à luz."""
    return [hexc(t) for t in tons]


def _col(f, u, W):
    return W - 1 - u if f in ("south", "west") else u  # mesma coluna do mundo nas faces opostas


def pano(r, dobras=(), manchas=(), barra=None, fim=None, sobe=(3, 2, 4, 2, 5, 3, 3, 6, 2, 4), seed=0, topo=True):
    """4 tons, contorno de 1 px, dobras (fração da largura, de, até), manchas (face, fu, fv, w, h, cor).
    barra = dentes (profundidade por coluna de 2 px) recortados embaixo; fim = rampa da ponta queimada ou
    desbotada que sobe em dentes (`sobe`, px)."""
    def p(f, u, v, W, H):
        cu = _col(f, u, W)
        k = (cu // 2 + seed) if W > 3 else seed
        d = 0
        if barra:
            if f == "down":
                return None
            if f != "up":
                d = min(barra[k % len(barra)], max(0, H - 2))
                if v >= H - d:
                    return None
        if f == "up":
            return r[1] if W > 3 and u in (0, W - 1) else r[3 if topo else 2]
        if f == "down":
            return (fim or r)[0]
        t = 2
        if H > 5 and v == 0:
            t = 3
        for fu, de, ate in dobras:
            col = int(fu * W)
            if de * H <= v < ate * H:
                if cu == col or (W > 8 and cu == col + 1 and v > (de + .35) * H):
                    t = 1
        if W > 5 and cu == 0:
            t = 1
        cor = r[t]
        for mf, fu, fv, mw, mh, c in manchas:
            if mf in (f, "*") and 0 <= u - int(fu * W) < mw and 0 <= v - int(fv * H) < mh:
                cor = c
        if fim:
            s = sobe[(k + W) % len(sobe)]
            if v >= H - d - s:
                cor = fim[1 if v < H - d - s + 2 else 0]
        if v == H - d - 1 and H > 2:
            cor = (fim or r)[0]
        return cor
    return p


def liso(r, t=2):
    def p(f, u, v, W, H):
        return r[3 if f == "up" else 0 if f == "down" else t]
    return p


def bloco(r, seed=0):
    """peça sólida pequena: topo claro, borda de baixo escura, um degrau de sombra."""
    def p(f, u, v, W, H):
        if f == "up":
            return r[3]
        if f == "down":
            return r[0]
        if H > 2 and v == H - 1:
            return r[0]
        if H > 3 and v == 0:
            return r[3]
        return r[1 if ((u + seed) // 3 + v // 3) % 4 == 0 else 2]
    return p


def brilho(*tons, seed=0):
    """fogo/cristal aceso: borda mais funda, miolo claro; tudo emissivo."""
    r = rampa(*tons)

    def p(f, u, v, W, H):
        if f == "down":
            return (r[0], True)
        borda = (W > 2 and u in (0, W - 1)) or (H > 2 and v == H - 1)
        k = ((u // 2) + (v // 2) * 2 + seed) % 5
        t = 1 if borda else (3 if k == 0 else 2)
        if f == "up":
            t = 3 if k % 2 == 0 else 2
        return (r[t], True)
    return p


def mapa(linhas, pal, base, glow=""):
    def p(f, u, v, W, H):
        row = linhas[min(len(linhas) - 1, v * len(linhas) // H)]
        ch = row[min(len(row) - 1, u * len(row) // W)]
        if ch == ".":
            return base(f, u, v, W, H)
        col = hexc(pal[ch])
        return (col, True) if ch in glow else col
    return p


def per(default, **faces):
    return D.per(default, **faces)


# ================================================================ modelo
class Mago(K.Rig):
    """Rig com caixas por extremos e a lista de panos."""

    def __init__(self, stem):
        super().__init__(stem)
        self.panos = {}  # osso -> (tipo, lado)

    def B(self, osso, nome, x0, x1, y0, y1, z0, z1, tinta, rot=None, piv=None, ppu=None):
        self.box(osso, nome, (x0, y0, z0), (x1, y1, z1), tinta, rot, piv)
        if ppu:
            self.cubes[-1]["ppu"] = ppu

    def L(self, osso, nome, s, x0, x1, y0, y1, z0, z1, tinta, rot=None, piv=None, ppu=None):
        """caixa de um lado: |x| de x0 a x1, espelhada por s."""
        lo, hi = sorted((s * x0, s * x1))
        self.B(osso, nome, lo, hi, y0, y1, z0, z1, tinta, rot, piv, ppu)

    def pano_osso(self, nome, pivo, tipo, lado=0, pai="body"):
        self.bone(nome, pai, pivo)
        self.panos[nome] = (tipo, lado)


def arma_guarda(m, g):
    """IK da guarda g vira a rotação de repouso dos braços e do cajado."""
    pose = {}
    for side, h, pole in (("right", g["rh"], g["rp"]), ("left", g["lh"], g["lp"])):
        L = m.limbs[side]
        K.two_bone(m, pose, {}, f"{side}Arm", f"{side}Forearm", L["sh"], h, pole, L["el"], L["ha"], L["pa"])
    for n, v in pose.items():
        m.bones[n]["rest"] = [round(a, 2) for a in v["r"]]
    fore = m.world({})["rightForearm"][0]
    local = mmul(mt(fore), eixo_R(g["ax"], g.get("rolo", 0)))
    m.bones["cajado"]["rest"] = [round(a, 2) for a in D.to_euler(local)]


def eixo_R(ax, rolo=0.0):
    """rotação de mundo que leva o +Y do cajado a `ax`, com o rolo em volta dele."""
    a = unit(ax)
    R = D.rot_between([0, 1, 0], a)
    return mmul(R, K.rot(0, rolo, 0))


def mao_mundo(m, pose, side):
    return m.point(pose, f"{side}Forearm", m.limbs[side]["ha"])


def assenta(m, hand, ax):
    """o cajado corre na mão para a ponta de baixo nunca entrar no chão."""
    fundo = hand[1] - ax[1] * m.cajado_base
    folga = getattr(m, "folga", .5)
    if fundo >= folga:
        return hand
    if ax[1] > .35:
        return [hand[i] + ax[i] * (folga - fundo) / ax[1] for i in range(3)]
    return [hand[0], hand[1] + folga - fundo, hand[2]]


def pose_de(m, q, prev):
    """parâmetros -> pose: tronco, pernas, braços e cajado (com a ponta de baixo nunca abaixo do chão)."""
    # agachar é descer o quadril (os pés ficam no chão), não a raiz
    q = dict(q, body_p=K.add(q["body_p"], q["root_p"]), root_p=[0, 0, 0])
    # com os dois pés plantados, o que sobe é só o tronco: a perna esticada não alcança o chão de mais alto
    sobe = 0.0
    if q["rf"][1] <= 0 and q["lf"][1] <= 0 and q["body_p"][1] > 0:
        sobe = q["body_p"][1]
        q["body_p"] = [q["body_p"][0], 0.0, q["body_p"][2]]
    pose = K.body_pose(m, q, prev)
    pose["body"]["p"] = [pose["body"]["p"][0], pose["body"]["p"][1] + sobe, pose["body"]["p"][2]]
    K.arm_pose(m, pose, prev, "right", q["rh"], q["rp"])
    hand = mao_mundo(m, pose, "right")
    ax = unit(q["ax"])
    solto = q.get("solto", 0.0)
    if solto > 0:
        hand = K.lerp(hand, q["solto_p"], solto)
    hand = assenta(m, hand, ax)
    K.place(m, pose, prev, "cajado", eixo_R(ax, q.get("rolo", 0)), hand)
    lh, duas = q["lh"], q.get("duas", 0.0)
    if duas > 0:  # a mão esquerda pega o cajado logo abaixo da direita
        M, t = m.world(pose)["body"]
        alvo = mv(mt(M), [hand[i] - ax[i] * q.get("vao", 3.6) - t[i] for i in range(3)])
        lh = K.lerp(lh, alvo, duas)
    K.arm_pose(m, pose, prev, "left", lh, q["lp"])
    return pose


def assar(m, nome, dura, loop, qfn, extra=None):
    frames, prev = [], {}
    for t in K.times(dura):
        q = qfn(t)
        pose = pose_de(m, q, prev)
        frames.append((t, pose, q))
        prev = pose
    if loop == "loop":
        frames[-1] = (dura, frames[0][1], frames[0][2])
    if extra:
        for t, pose, q in frames[:-1] if loop == "loop" else frames:
            extra(m, pose, q, t)
    pano_vivo(m, frames, loop, nome)
    if loop == "loop":
        frames[-1] = (dura, frames[0][1], frames[0][2])
    m.clips[nome] = (dura, loop, frames)


# ================================================================ pano com atraso
def _inclina(M):
    """graus que o tronco inclina para a frente (x-) e para o lado, no mundo."""
    up = [M[0][1], M[1][1], M[2][1]]
    return math.degrees(math.atan2(-up[2], up[1])), math.degrees(math.atan2(up[0], up[1]))


def _mola(forca, dt, loop, k=70.0, c=9.0):
    n = len(forca)
    ang = vel = 0.0
    out = [0.0] * n
    for _ in range(4 if loop else 1):
        for i in range(n):
            for _s in range(4):
                vel += (k * (forca[i] - ang) - c * vel) * dt / 4
                ang += vel * dt / 4
            out[i] = ang
    return out


def pano_vivo(m, frames, loop, clip):
    """cada pano fica a prumo, atrasa contra a aceleração do quadril, abre na queda e não entra no chão."""
    laco = loop == "loop"
    fs = frames[:-1] if laco else frames
    n, dt = len(fs), 1 / FPS
    W = [m.world(p) for _, p, _ in fs]
    for nome, (tipo, lado) in m.panos.items():
        piv = m.bones[nome]["pivot"]
        pai = m.bones[nome]["parent"]
        pts = [[a + b for a, b in zip(mv(w[pai][0], piv), w[pai][1])] for w in W]

        def at(i):
            return pts[i % n] if laco else pts[max(0, min(n - 1, i))]

        def vel(i, e):
            return (at(i + 1)[e] - at(i - 1)[e]) / (2 * dt)

        fx, fz = [], []
        for i in range(n):
            q = fs[i][2]
            inc, lat = _inclina(W[i][pai][0])
            vy, vz, vx = vel(i, 1), vel(i, 2), vel(i, 0)
            az = (at(i + 1)[2] - 2 * at(i)[2] + at(i - 1)[2]) / dt ** 2
            ax = (at(i + 1)[0] - 2 * at(i)[0] + at(i - 1)[0]) / dt ** 2
            vento = q.get("vento", 0.0)
            # inc > 0 = tronco para a frente: o pano pendurado volta ao prumo girando para a frente (x+)
            x = max(-35, min(35, .55 * vz + .03 * az)) - vento
            z = max(-20, min(20, .35 * vx + .02 * ax)) + lat * .7
            a = q.get("abre", 0.0) + max(0, -vy) * .7
            if tipo == "barba":
                # a barba pende do queixo sem entrar no peito (que é do tronco)
                corpo = _inclina(W[i]["body"][0])[0]
                x = max(inc * .9, corpo - inc, 0) + max(0, x) * .7 + a * .4
                z = z - lat * .2
            elif tipo == "frente":
                x = inc * .95 + x * .5 + a * .55
            elif tipo == "tras":
                x = (inc * .55 if inc > 40 else min(inc * .5, 6)) + x - a * .25
            else:
                x = inc * .7 + x
                z += lado * a * .7
            if tipo == "lado":
                z += lado * 1.5
            fx.append(x)
            fz.append(z)
        rx, rz = _mola(fx, dt, laco), _mola(fz, dt, laco)
        for i in range(n):
            t, pose, q = fs[i]
            x, z = rx[i], rz[i]
            if clip in ("idle", "quebra", "conjura"):
                k = TAU * t / m.duras[clip]
                sopro = {"idle": 1.3, "quebra": 2.0, "conjura": 4.0}[clip]
                voltas = 2 if clip != "conjura" else 3
                x += sopro * math.sin(voltas * k + {"frente": 0, "tras": 2.2, "lado": 1.1, "barba": .6}[tipo]) * (-1 if tipo == "tras" else 1)
                z += .5 * sopro * math.sin(voltas * k + 1.7 + lado)
            # as pernas empurram o pano da frente e o de trás
            if tipo in ("frente", "tras") and pai == "body" and inc < 40:
                pernas = []
                for side in ("right", "left"):
                    M = W[i][f"{side}Leg"][0]  # ângulo da coxa: + = para a frente
                    pernas.append((math.degrees(math.atan2(M[2][1], M[1][1])), 1 if side == "right" else -1))
                vals = [a for a, s in pernas if not lado or s == lado]
                # a coxa está no mundo; o pano, no tronco inclinado
                if tipo == "frente":
                    x = max(x, max(vals) * .85 - 7 + inc)
                else:
                    x = min(x, min(vals) * .5 + inc)
            pose[nome] = {"r": [round(x, 3), 0, round(z, 3)]}
        if n:
            _fora_do_chao(m, nome, fs)


def _fora_do_chao(m, nome, fs):
    """encurta o pano que passaria do chão (agachado ou caído), sem girar de repente."""
    cubos = [c for c in m.cubes if c["bone"] == nome]
    if not cubos:
        return
    pts = [p for c in cubos for p in m.corners(c)]
    piv = m.bones[nome]["pivot"]
    pai = m.bones[nome]["parent"]
    for t, pose, q in fs:
        for _ in range(3):
            w = m.world(pose)
            M, tr = w[nome]
            esc = pose[nome].get("s", [1, 1, 1])
            low = min(sum(M[1][k] * (piv[k] + (p[k] - piv[k]) * esc[k]) for k in range(3))
                      + tr[1] + sum(M[1][k] * 0 for k in range(3)) for p in pts)
            # M*p + tr, com a escala aplicada em volta do pivô
            base = sum(M[1][k] * piv[k] for k in range(3)) + tr[1]
            low = min(base + sum(M[1][k] * (p[k] - piv[k]) * esc[k] for k in range(3)) for p in pts)
            if low >= -.02 or base - low < .1:
                break
            k = max(.05, (base - .02) / (base - low))
            pose[nome]["s"] = [esc[0], round(esc[1] * k, 4), esc[2]]


# ================================================================ guarda padrão
def guarda_base(rh, lh, ax, **extra):
    g = dict(root_r=[0, 0, 0], root_p=[0, 0, 0], body_r=[0, 0, 0], body_p=[0, 0, 0], head_r=[0, 0, 0],
             rf=[0, 0, 0], lf=[0, 0, 0], rknee=[.1, 0, -1], lknee=[-.1, 0, -1], rfp=0, rfy=-8, lfp=0, lfy=8,
             rh=rh, rp=[.6, -.6, .8], lh=lh, lp=[-.7, -.2, 1.0], ax=ax, rolo=0, abre=0.0, vento=0.0)
    g.update(extra)
    return g


def gravar(m, ordem, metais=()):
    K.SIZE = D.SIZE = 256
    K.write(m, ordem, metais)
