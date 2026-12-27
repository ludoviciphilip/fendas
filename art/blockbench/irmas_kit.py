"""Base das Três Irmãs (build_irma_*.py): pintura em 4 tons com contorno, saia em panos inclinados (sem degraus),
poses por parâmetros (IK de bandidos_kit), tecido/véu/garrafas com atraso e cozimento a 24 q/s.

Frente = -Z, direita do personagem = +X, 2 px por unidade, atlas 256, 16 unidades = 1 bloco. Cada clipe é a pose
inteira, um por vez, escolhido por fendas:estado na ordem de CLIPES.
"""
import json
import math
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_dis_desbotados as D
import magos_kit as G
from build_dis_desbotados import hexc, mt, mv, mmul, unit
from magos_kit import TAU, bloco, brilho, liso, mapa, per, rampa

FPS = K.FPS
K.SIZE = D.SIZE = 256

CLIPES = ("idle", "anda", "observa", "golpe1", "golpe2", "magia", "solta", "area", "passo", "cansada", "luto", "cai")
LACOS = ("idle", "anda", "observa", "magia", "cansada")
IMPACTOS = {"golpe1": .6, "golpe2": .8, "solta": .25, "area": 1.1}


# ================================================================ pintura
def tec(r, trim=None, lados="", baixo=0, topo=0, dobras=(), manchas=(), dentes=None, faces="ns", seed=0,
        interno=None):
    """tecido em 4 tons. trim = rampa do galão nas bordas pedidas (lados 'l'/'r' da face vista, baixo/topo em px).
    dobras = (fu, de, ate); manchas = (fu, fv, w, h, cor); dentes = recorte da barra; interno = rampa da face sul."""
    def p(f, u, v, W, H):
        base = interno if interno and f == "south" else r
        cu = u if f not in ("south", "west") else W - 1 - u
        d = 0
        if dentes and f != "up":
            if f == "down":
                return None
            d = min(dentes[(cu // 2 + seed) % len(dentes)], max(0, H - 2))
            if v >= H - d:
                return None
        if f == "up":
            return base[3] if W > 2 and 0 < u < W - 1 else base[2]
        if f == "down":
            return base[0]
        t = 2
        for fu, de, ate in dobras:
            col = int(fu * W)
            if de * H <= v < ate * H:
                if cu == col:
                    t = 1
                elif cu == col + 1 and W > 6:
                    t = 3
        if W > 3 and (u == 0 or u == W - 1):
            t = 1
        if H > 6 and v == 0:
            t = 3
        cor = base[t]
        for fu, fv, mw, mh, c in manchas:
            if 0 <= cu - int(fu * W) < mw and 0 <= v - int(fv * H) < mh:
                cor = c
        if trim and f[0] in faces and not (interno and f == "south"):
            borda = ("l" in lados and u == 0) or ("r" in lados and u == W - 1)
            if borda:
                cor = trim[2 if (v // 3) % 3 else 3]
            if baixo and v >= H - d - baixo:
                cor = trim[3 if v == H - d - baixo else 2]
                if (cu + 1) % 5 == 0:
                    cor = trim[1]
            if topo and v < topo:
                cor = trim[3 if v == 0 else 2]
        if v == H - d - 1 and H > 2:
            cor = (trim[0] if trim and baixo and f[0] in faces else base[0])
        return cor
    return p


def metal(r, seed=0):
    """peça pequena de metal: topo claro, sombra embaixo, pontos de luz."""
    def p(f, u, v, W, H):
        if f == "up":
            return r[3]
        if f == "down":
            return r[0]
        if H > 2 and v == H - 1:
            return r[1]
        if (u + v * 2 + seed) % 7 == 0 or v == 0:
            return r[3]
        return r[2]
    return p


def casca(r, musgo=None, alt=.35, seed=0):
    """casca de árvore em veios verticais; o musgo escorre de cima em dentes irregulares."""
    cai = (3, 6, 2, 8, 4, 1, 7, 3, 5, 2, 9, 4)

    def p(f, u, v, W, H):
        if f == "down":
            return r[0]
        if f == "up":
            if musgo:
                return musgo[3 if (u // 3 + v // 2 + seed) % 3 == 0 else 2]
            return r[3 if (u // 3 + v // 2) % 3 == 0 else 2]
        cu = u if f in ("north", "east") else W - 1 - u
        veio = (cu * 5 + seed * 3) % 11
        fase = (v + cu * 3 + seed) % 13
        t = 2
        if veio in (0, 1) and fase < 9:
            t = 1
        elif veio == 2 and fase < 6:
            t = 3
        cor = r[t]
        if W > 3 and (u == 0 or u == W - 1):
            cor = r[1]
        if musgo:
            d = int(alt * H) + cai[(cu // 2 + seed) % len(cai)] - 4
            if v < d:
                cor = musgo[3 if v < 2 else 1 if v >= d - 2 else 2]
        if H > 2 and v == H - 1:
            cor = r[0]
        return cor
    return p


def recorte(base, teste):
    """alpha recortado por cima de um pintor: teste(f, u, v, W, H) True = furo."""
    def p(f, u, v, W, H):
        return None if teste(f, u, v, W, H) else base(f, u, v, W, H)
    return p


# ================================================================ modelo
class Irma(K.Rig):
    def __init__(self, stem):
        super().__init__(stem)
        self.panos = {}  # osso -> (tipo, lado)
        self.props = ()  # ossos que não contam no apoio do chão

    def B(self, osso, nome, x0, x1, y0, y1, z0, z1, tinta, rot=None, piv=None, ppu=None):
        self.box(osso, nome, (x0, y0, z0), (x1, y1, z1), tinta, rot, piv)
        if ppu:
            self.cubes[-1]["ppu"] = ppu

    def L(self, osso, nome, s, x0, x1, y0, y1, z0, z1, tinta, rot=None, piv=None, ppu=None):
        """caixa de um lado: |x| de x0 a x1; rot é dado para o lado direito e espelhado."""
        lo, hi = sorted((s * x0, s * x1))
        if rot:
            rot = (rot[0], s * rot[1], s * rot[2])
        if piv:
            piv = (s * piv[0], piv[1], piv[2])
        self.B(osso, nome, lo, hi, y0, y1, z0, z1, tinta, rot, piv, ppu)

    def pano_osso(self, nome, pivo, tipo, lado=0, pai="quadril"):
        self.bone(nome, pai, pivo)
        self.panos[nome] = (tipo, lado)

    def barra(self, osso, nome, p0, p1, w, d, tinta, ext=.35):
        """barra entre dois pontos (galho, braço, dedo)."""
        self.seg(osso, nome, p0, p1, w, d, tinta, ext)

    def painel(self, osso, nome, az, rt, rb, yt, yb, lt, tinta, esp=.6, ppu=None):
        """pano inclinado de um anel de saia: az = azimute (0 = frente, +90 = lado esquerdo do personagem),
        rt/rb = (raio x, raio z) no alto e na barra, lt = largura."""
        a = math.radians(az)
        s, c = math.sin(a), math.cos(a)
        pt = (-rt[0] * s, yt, -rt[1] * c)
        pb = (-rb[0] * s, yb, -rb[1] * c)
        fora = (pt[0] - pb[0]) * s + (pt[2] - pb[2]) * c  # quanto a barra avança no rumo do painel
        incl = math.degrees(math.atan2(fora, yt - yb))
        ln = math.hypot(fora, yt - yb)
        self.box(osso, nome, (pt[0] - lt / 2, yt - ln, pt[2] - esp / 2), (pt[0] + lt / 2, yt, pt[2] + esp / 2),
                 tinta, (round(incl, 2), az, 0), pt)
        if ppu:
            self.cubes[-1]["ppu"] = ppu


# ================================================================ pose
def guarda(rh, lh, **extra):
    g = dict(root_r=[0, 0, 0], root_p=[0, 0, 0], body_r=[0, 0, 0], body_p=[0, 0, 0], head_r=[0, 0, 0],
             rf=[0, 0, 0], lf=[0, 0, 0], rknee=[.1, 0, -1], lknee=[-.1, 0, -1], rfp=0, rfy=-6, lfp=0, lfy=6,
             rh=rh, rp=[.7, -.4, .8], lh=lh, lp=[-.7, -.4, .8], rm=[0, 0, 0], lm=[0, 0, 0], abre=0.0, vento=0.0,
             w=0.0, rw=[7, 1.5, -10], lw=[-7, 1.5, -10])
    g.update(extra)
    return g


def pose_de(m, q, prev):
    q = dict(q, body_p=K.add(q["body_p"], q["root_p"]), root_p=[0, 0, 0])
    pose = K.body_pose(m, q, prev)
    if "quadril" in m.bones:  # a saia desce com o quadril, mas não se dobra com o tronco
        pose["quadril"] = {"p": list(q["body_p"]), "r": [0, .6 * q["body_r"][1], .4 * q["body_r"][2]]}
    rh, lh = q["rh"], q["lh"]
    w = q.get("w", 0.0)
    if w > 0:  # mãos apoiadas em pontos do mundo (rw, lw), vistos do tronco
        piv = m.bones["body"]["pivot"]
        R = mt(D.euler(q["body_r"]))

        def no_tronco(p):
            return [a + b for a, b in zip(piv, mv(R, [p[i] - piv[i] - q["body_p"][i] for i in range(3)]))]
        rh, lh = K.lerp(rh, no_tronco(q["rw"]), w), K.lerp(lh, no_tronco(q["lw"]), w)
    K.arm_pose(m, pose, prev, "right", rh, q["rp"])
    K.arm_pose(m, pose, prev, "left", lh, q["lp"])
    for n, k in (("rightHand", "rm"), ("leftHand", "lm")):
        if n in m.bones:
            pose[n] = {"r": list(q[k])}
    return pose


def mundo_s(m, pose):
    """como Model.world, com a escala de osso herdada (o jogo e o raster usam)."""
    out = {}

    def get(n):
        if n not in out:
            b = m.bones[n]
            M, t = get(b["parent"]) if b["parent"] else (D.I3, [0, 0, 0])
            a = pose.get(n, {})
            R = D.euler([r + s for r, s in zip(b["rest"], a.get("r", (0, 0, 0)))])
            sc = a.get("s", (1, 1, 1))
            R = [[R[i][j] * sc[j] for j in range(3)] for i in range(3)]
            piv = b["pivot"]
            local = [piv[i] + a.get("p", (0, 0, 0))[i] - mv(R, piv)[i] for i in range(3)]
            out[n] = (mmul(M, R), [x + y for x, y in zip(mv(M, local), t)])
        return out[n]
    for n in m.bones:
        get(n)
    return out


def baixo_de(m, pose, pick):
    w = mundo_s(m, pose)
    low = 1e9
    for c in m.cubes:
        if pick(c):
            M, t = w[c["bone"]]
            low = min(low, min(sum(M[1][k] * p[k] for k in range(3)) for p in m.corners(c)) + t[1])
    return low


def ponto(m, pose, osso, p):
    M, t = mundo_s(m, pose)[osso]
    return [a + b for a, b in zip(mv(M, p), t)]


def mao_mundo(m, pose, side):
    return ponto(m, pose, f"{side}Forearm", m.limbs[side]["ha"])


def assar(m, nome, qfn, extra=None):
    dura, laco = m.duras[nome], nome in LACOS
    frames, prev = [], {}
    for t in K.times(dura):
        q = qfn(t)
        pose = pose_de(m, q, prev)
        frames.append((t, pose, q))
        prev = pose
    if laco:
        frames[-1] = (dura, frames[0][1], frames[0][2])
    soltos = set(m.panos) | set(m.props)

    def solido(c):
        b = c["bone"]
        while b:
            if b in soltos:
                return False
            b = m.bones[b]["parent"]
        return True
    for t, pose, q in frames[:-1] if laco else frames:
        low = baixo_de(m, pose, solido)
        if low < -.01:
            p = pose["root"]["p"]
            pose["root"]["p"] = [p[0], p[1] - low, p[2]]
        if extra:
            extra(m, pose, q, t, nome)
    pano_vivo(m, frames, nome)
    if not laco and nome != "cai" and "idle" in m.clips:
        fecha(m, frames, m.clips["idle"][2][0][1], dura)
        for nome_pano in m.panos:
            _fora_do_chao(m, nome_pano, frames)
        for t, pose, q in frames:  # misturar ângulos pode afundar o pé: sobe a raiz
            low = baixo_de(m, pose, lambda c: c["bone"].endswith("Foot"))
            if low < -.01:
                p = pose["root"]["p"]
                pose["root"]["p"] = [p[0], p[1] - low, p[2]]
    if laco:
        frames[-1] = (dura, frames[0][1], frames[0][2])
    m.clips[nome] = (dura, "loop" if laco else "hold", frames)


def fecha(m, frames, alvo, dura, janela=.22):
    """o clipe que segura o último quadro pousa exatamente no começo do idle."""
    zero = {"r": 0.0, "p": 0.0, "s": 1.0}
    voltas = {}  # osso -> múltiplos de 360, decididos uma vez no começo da janela
    for t, pose, q in frames:
        k = (t - (dura - janela)) / janela
        if k <= 0:
            continue
        k = K.ease(min(1.0, k), "io")
        for osso in set(pose) | set(alvo):
            a, b = pose.setdefault(osso, {}), alvo.get(osso, {})
            for c in set(a) | set(b):
                va, vb = a.get(c, [zero[c]] * 3), list(b.get(c, [zero[c]] * 3))
                if c == "r":  # o mesmo giro escrito 360 graus adiante não precisa voltar
                    off = voltas.setdefault(osso, [360 * round((x - y) / 360) for x, y in zip(va, vb)])
                    if k < 1:
                        vb = [y + o for y, o in zip(vb, off)]
                a[c] = K.lerp(va, vb, k)


# ================================================================ pano com atraso
def pano_vivo(m, frames, clip):
    laco = clip in LACOS
    fs = frames[:-1] if laco else frames
    n, dt = len(fs), 1 / FPS
    W = [m.world(p) for _, p, _ in fs]
    dura = m.duras[clip]
    for nome, (tipo, lado) in m.panos.items():
        piv = m.bones[nome]["pivot"]
        pai = m.bones[nome]["parent"]
        base = pai
        while base in m.panos:
            base = m.bones[base]["parent"]
        filho = base != pai
        pts = [[a + b for a, b in zip(mv(w[base][0], piv), w[base][1])] for w in W]

        def at(i):
            return pts[i % n] if laco else pts[max(0, min(n - 1, i))]

        def vel(i, e):
            return (at(i + 1)[e] - at(i - 1)[e]) / (2 * dt)

        fx, fz = [], []
        for i in range(n):
            q = fs[i][2]
            inc, lat = G._inclina(W[i][base][0])
            vy, vz, vx = vel(i, 1), vel(i, 2), vel(i, 0)
            az = (at(i + 1)[2] - 2 * at(i)[2] + at(i - 1)[2]) / dt ** 2
            ax = (at(i + 1)[0] - 2 * at(i)[0] + at(i - 1)[0]) / dt ** 2
            vento = q.get("vento", 0.0)
            lx = max(-30, min(30, .55 * vz + .03 * az)) - vento
            lz = max(-18, min(18, .35 * vx + .02 * ax))
            a = q.get("abre", 0.0) + max(0, -vy) * .6
            z = lz
            if tipo == "frente":
                x = inc * .9 + lx * .35 + a * .55
                z = lz * .3
            elif tipo == "tras":
                x = min(inc * .9, 5) + lx - a * .55
                z = lz * .5
            elif tipo == "lado":
                x = inc * .9 + lx * .6
                z = lz * .5 + lado * a * .7 + lat * .3
            elif tipo == "capa":
                # tronco curvado: a capa assenta nas costas; endireitado, volta a prumo
                x = min(inc * .5, 26) + lx - min(a, 20) * .45
                z = lz + lat * .5
            elif tipo == "veu":
                x = max(-6, min(inc * .85, 50)) + lx * .8 - min(a, 14) * .7
                z = lz + lat * .8 + lado * a
            elif tipo == "cabelo":
                x = max(0, inc * .9) + max(-4, lx * .4) + a * .3
                z = lz * .6 + lat * .7
            else:  # pendulo
                x = inc + lx * 1.3
                z = lz * 1.4 + lat
            if filho:  # o trecho de baixo volta a prumo quando o de cima deita nas costas
                x, z = lx * .7 - min(a, 20) * .3, lz * .6 + lado * min(a, 20) * .4
                if tipo == "capa":
                    x += max(0, min(inc, 60) * .55 - 4)
                elif tipo == "veu":  # deitada sobre as costas, a ponta escorre para o chão
                    x = lx * .6 - min(a, 14) * .3 + max(0, min(inc, 75) - 14) * .5
            fx.append(x)
            fz.append(z)
        rx, rz = G._mola(fx, dt, laco), G._mola(fz, dt, laco)
        for i in range(n):
            t, pose, q = fs[i]
            x, z = rx[i], rz[i]
            if laco:
                k = TAU * t / dura
                sopro = q.get("sopro", 1.2)
                voltas = max(1, round(dura / 2))
                fase = {"frente": 0, "tras": 2.2, "lado": 1.1 + lado, "capa": 2.6, "veu": 1.9 + lado, "cabelo": .7,
                        "pend": 0}.get(tipo, 0) + (1.4 if filho else 0)
                x += sopro * math.sin(voltas * k + fase) * (-1 if tipo in ("tras", "capa", "veu") else 1) * .8
                z += .4 * sopro * math.sin(voltas * k + 1.7 + lado)
            if tipo in ("frente", "tras", "lado") and not filho:  # as pernas empurram a saia
                M = [(W[i][f"{s}Leg"][0], 1 if s == "right" else -1) for s in ("right", "left")]
                vals = [math.degrees(math.atan2(R[2][1], R[1][1])) for R, s in M if not lado or s == lado]
                if tipo == "frente":
                    x = max(x, min(45, max(vals) * .8 - 5))
                elif tipo == "tras":
                    x = min(x, max(-45, min(vals) * .55))
            if nome in m.props_pano:
                x, z = x * m.props_pano[nome], z * m.props_pano[nome]
            pose[nome] = {"r": [round(x, 3), 0, round(z, 3)]}
    for nome in m.panos:
        _fora_do_chao(m, nome, fs)


def _fora_do_chao(m, nome, fs):
    """encurta o pano que passaria do chão (agachado ou caído)."""
    grupo = {nome}
    for n, b in m.bones.items():
        if b["parent"] in grupo:
            grupo.add(n)
    cubos = [c for c in m.cubes if c["bone"] in grupo]
    if not cubos:
        return
    for t, pose, q in fs:
        for _ in range(4):
            low = baixo_de(m, pose, lambda c: c["bone"] in grupo)
            if low >= -.02:
                break
            esc = pose[nome].get("s", [1, 1, 1])
            alto = ponto(m, pose, nome, m.bones[nome]["pivot"])[1]
            if alto - low < .1:
                break
            k = max(.04, (max(alto, .05) - .02) / (alto - low))
            pose[nome]["s"] = [esc[0], round(esc[1] * k, 4), esc[2]]


Irma.props_pano = {}


# ================================================================ gravação
def gravar(m, metais=(), ritmo=None):
    K.SIZE = D.SIZE = 256
    K.write(m, CLIPES, metais)
    bb = K.HERE / f"{m.stem}.bbmodel"
    doc = json.loads(bb.read_text())
    for anim in doc["animations"]:
        for a in anim["animators"].values():
            kfs = sorted((k for k in a["keyframes"] if k["channel"] == "rotation"), key=lambda k: k["time"])
            for k0, k1 in zip(kfs, kfs[1:]):
                if max(abs(float(k0["data_points"][0][e]) - float(k1["data_points"][0][e])) for e in "xyz") > 180:
                    k0["interpolation"] = "step"  # mesma pose escrita uma volta adiante: nunca interpolar
    bb.write_text(json.dumps(doc, indent=1))
    p = K.HERE / f"{m.stem}.json"
    man = json.loads(p.read_text())
    if ritmo:
        man["anim_time_update"] = {"anda": f"query.modified_distance_moved * {ritmo}"}
    p.write_text(json.dumps(man, indent=2) + "\n")


def andar(m, nome="anda"):
    """velocidade natural (blocos/s) e o fator do anim_time_update."""
    passada, apoio, dura = m.passada, m.apoio, m.duras[nome]
    ciclo = passada / apoio / 16
    return round(ciclo / dura, 2), round(dura / (ciclo * 4), 3)
