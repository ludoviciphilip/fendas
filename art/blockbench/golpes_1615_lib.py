#!/usr/bin/python3
"""0.16.15: golpes e passos de inimigos refeitos quadro a quadro. Grava nos .bbmodel desta pasta (o bb_import leva ao jogo).

Poses na convenção do JSON do jogo: braço/perna x negativo = para a frente; tronco x positivo = inclina para a frente;
posição z negativa = para a frente, y positiva = para cima. Tempo em TICKS (0,05 s), o mesmo relógio do world/enemies.ts:
o impacto do golpe cai em round(attack * 0.4) e cada clipe cabe no estado que o toca.

Rodar: /usr/bin/python3 art/blockbench/golpes_1615.py   (idempotente)
Se um build_*.py regravar um destes .bbmodel, rode este script de novo.
"""
import json, math, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent

EASE = {"s": lambda u: u*u*(3-2*u), "l": lambda u: u, "in": lambda u: u*u, "out": lambda u: 1-(1-u)*(1-u)}


def V(r=(0, 0, 0), p=(0, 0, 0), s=(1, 1, 1)):
    return {"r": r, "p": p, "s": s}


def clip(T, *poses, loop="once"):
    """poses: (tick, {osso: (rx,ry,rz) | V(...)}, curva_ate_aqui). Osso ausente numa pose = repouso."""
    return {"T": T, "poses": [(p[0], p[1], p[2] if len(p) > 2 else "s") for p in poses], "loop": loop}


def _rot(r):
    a, b, c = math.radians(-r[0]), math.radians(r[1]), math.radians(-r[2])
    X = ((1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a)))
    Y = ((math.cos(b), 0, math.sin(b)), (0, 1, 0), (-math.sin(b), 0, math.cos(b)))
    Z = ((math.cos(c), -math.sin(c), 0), (math.sin(c), math.cos(c), 0), (0, 0, 1))
    mm = lambda A, B: tuple(tuple(sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    return mm(Z, mm(Y, X))


def _euler(M):
    b = math.asin(max(-1, min(1, -M[2][0])))
    return (-math.degrees(math.atan2(M[2][1], M[2][2])), math.degrees(b), -math.degrees(math.atan2(M[1][0], M[0][0])))


# quadril quase no chão (a "perna" é a peça inteira): o pé anda por deslocamento; nos outros a perna gira no quadril
QUADRIL_BAIXO = {"escavador_automato"}


def pivos(stem):
    """pivôs na convenção do geo (o x do bbmodel é espelhado)."""
    doc = json.loads((HERE / f"{stem}.bbmodel").read_text())
    out = {}

    def anda(nos, porid):
        for n in nos:
            if isinstance(n, dict):
                g = {**porid.get(n.get("uuid"), {}), **n}
                if "origin" in g:
                    o = g["origin"]
                    out[g["name"]] = (-o[0], o[1], o[2])
                anda(n.get("children", []), porid)
    anda(doc["outliner"], {x["uuid"]: x for x in doc.get("groups", [])})
    return out


def _planta(chs_por_tick, stem):
    """_pe_r/_pe_l = para onde cada pé vai NO MUNDO; a perna (filha do tronco) desfaz o giro do tronco e o passo da raiz."""
    piv = pivos(stem)
    c = piv["body"]
    for t, pose in chs_por_tick.items():
        body = pose.get("body", {"r": (0, 0, 0), "p": (0, 0, 0)})
        root = pose.get("root", {"p": (0, 0, 0)})["p"]
        R = _rot(body["r"])
        inv = tuple(tuple(R[j][i] for j in range(3)) for i in range(3))
        for pseudo, perna in (("_pe_r", "rightLeg"), ("_pe_l", "leftLeg")):
            d = pose.pop(pseudo, {"p": (0, 0, 0)})["p"]
            h = piv[perna]
            if stem not in QUADRIL_BAIXO:
                quadril = [sum(R[i][k]*(h[k] - c[k]) for k in range(3)) + c[i] + body["p"][i] + root[i] for i in range(3)]
                alt = h[1]  # perna até o chão
                dz = h[2] + d[2] - quadril[2]
                th = max(-62.0, min(62.0, math.degrees(math.atan2(dz, max(3.0, quadril[1] - d[1])))))
                mm = _rot((th, 0, 0))
                loc = tuple(tuple(sum(inv[i][k]*mm[k][j] for k in range(3)) for j in range(3)) for i in range(3))
                sobe = max(-.6, d[1] - (quadril[1] - alt*math.cos(math.radians(th))))  # tronco que sobe leva a perna junto
                pose[perna] = {"r": _euler(loc), "p": tuple(inv[i][1]*sobe for i in range(3)), "s": (1, 1, 1)}
                continue
            alvo = [h[i] + d[i] - root[i] - c[i] - body["p"][i] for i in range(3)]
            lp = [sum(inv[i][k]*alvo[k] for k in range(3)) + c[i] - h[i] for i in range(3)]
            pose[perna] = {"r": _euler(inv), "p": tuple(lp), "s": (1, 1, 1)}


def enxuga(ks, tol):
    """tira a chave que a reta entre as vizinhas mantidas já reproduz (o tick do impacto, um pico, sempre fica)."""
    out, i = [ks[0]], 0
    while i < len(ks) - 1:
        j = i + 1
        while j + 1 < len(ks) and all(
                abs(v[e] - (ks[i][1][e] + (ks[j+1][1][e] - ks[i][1][e]) * (t - ks[i][0]) / (ks[j+1][0] - ks[i][0]))) <= tol
                for t, v in ks[i+1:j+1] for e in range(3)):
            j += 1
        out.append(ks[j])
        i = j
    return out


def amostra(c, stem):
    """{osso: {canal: [(seg, [x,y,z])]}} em chaves lineares a cada tick (a curva fica a que foi desenhada)."""
    poses = sorted(c["poses"], key=lambda p: p[0])
    ossos = sorted({b for _, pose, _ in poses for b in pose})
    zero = {"r": (0, 0, 0), "p": (0, 0, 0), "s": (1, 1, 1)}
    norm = lambda v: {**zero, **v} if isinstance(v, dict) else {**zero, "r": v}
    ticks = {}
    for i, (t, pose, e) in enumerate(poses):
        ticks[t] = {b: norm(pose.get(b, {})) for b in ossos}
        if i + 1 < len(poses):
            t1, pose1, e1 = poses[i+1]
            for q in range(int(t)+1, int(math.ceil(t1))):
                u = EASE[e1]((q - t)/(t1 - t))
                ticks[q] = {b: {ch: tuple(a + (z - a)*u for a, z in zip(norm(pose.get(b, {}))[ch], norm(pose1.get(b, {}))[ch])) for ch in zero} for b in ossos}
    if "_pe_r" in ossos or "_pe_l" in ossos:
        _planta(ticks, stem)
    out = {}
    for b in sorted({b for pose in ticks.values() for b in pose}):
        for ch, nome in (("r", "rotation"), ("p", "position"), ("s", "scale")):
            ks = [(t, [round(float(a), 2) for a in ticks[t][b][ch]]) for t in sorted(ticks)]
            if all(v == [float(z) for z in zero[ch]] for _, v in ks):
                continue
            ks = enxuga(ks, {"r": 1.2, "p": .15, "s": .02}[ch])
            out.setdefault(b, {})[nome] = [(round(t*.05, 4), v) for t, v in ks]
    return out


def json_do_jogo(c, stem):
    bones = {b: {ch: {f"{t:g}": v for t, v in ks} for ch, ks in chs.items()} for b, chs in amostra(c, stem).items()}
    d = {"animation_length": round(c["T"]*.05, 3), "bones": bones}
    if c["loop"] == "loop":
        d["loop"] = True
    return d


def _bb(canal, v):
    x, y, z = v
    if canal == "rotation":
        x, y = -x, -y
    elif canal == "position":
        x = -x
    return {"x": str(x or 0), "y": str(y or 0), "z": str(z or 0)}


def _chave(canal, t, v, ident):
    return {"uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, ident)), "channel": canal, "time": t,
            "data_points": [_bb(canal, v)], "interpolation": "linear", "color": -1}


def grupos(doc):
    g = {x["name"]: x["uuid"] for x in doc.get("groups", []) if "name" in x}

    def anda(nos):
        for n in nos:
            if isinstance(n, dict):
                if "name" in n:
                    g[n["name"]] = n["uuid"]
                anda(n.get("children", []))
    anda(doc.get("outliner", []))
    return g


def poe_clipe(doc, stem, nome, c):
    g = grupos(doc)
    a = next((x for x in doc["animations"] if x["name"] == nome), None)
    if a is None:
        a = {"uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{stem}/{nome}")), "name": nome, "override": False, "anim_time_update": "",
             "blend_weight": "", "start_delay": "", "loop_delay": ""}
        doc["animations"].append(a)
    a.update(loop=c["loop"], length=round(c["T"]*.05, 3), snapping=20)
    a["animators"] = {}
    for b, chs in amostra(c, stem).items():
        if b not in g:
            raise SystemExit(f"{stem}: o modelo não tem o osso {b} (clipe {nome})")
        a["animators"][g[b]] = {"name": b, "type": "bone", "keyframes": [
            _chave(ch, t, v, f"{stem}/{nome}/{b}/{ch}/{t}") for ch, ks in chs.items() for t, v in ks]}


def poe_raiz(doc, stem, nome, total, chaves):
    """um passo à frente num clipe já desenhado: só o z da raiz muda (chaves: tick, (_, _, z)); x, y e o resto ficam."""
    g = grupos(doc)
    a = next(x for x in doc["animations"] if x["name"] == nome)
    if total:
        a.update(length=round(total*.05, 3))
    an = a["animators"].setdefault(g["root"], {"name": "root", "type": "bone", "keyframes": []})
    velhas = sorted((k for k in an["keyframes"] if k["channel"] == "position"), key=lambda k: k["time"])

    def linha(pts, t):
        if not pts or t <= pts[0][0]:
            return pts[0][1] if pts else 0.0
        for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
            if t <= t1:
                return v0 + (v1 - v0)*(t - t0)/(t1 - t0)
        return pts[-1][1]

    z = [(round(t*.05, 4), float(v[2])) for t, v in chaves]
    for eixo_t, _ in z:
        if not any(abs(k["time"] - eixo_t) < .006 for k in velhas):
            dp = {e: str(round(linha([(k["time"], float(k["data_points"][0][e])) for k in velhas], eixo_t), 3)) for e in "xyz"}
            nova = _chave("position", eixo_t, [0, 0, 0], f"{stem}/{nome}/root/position/{eixo_t}")
            nova["data_points"] = [dp]
            an["keyframes"].append(nova)
    for k in an["keyframes"]:
        if k["channel"] == "position":
            k["data_points"][0]["z"] = str(round(linha(z, k["time"]), 3))


def poe_pernas(doc, stem, a, meio, sobe):
    """troca só as pernas do `move` por um passo em fases opostas (o resto do clipe fica)."""
    T = a["length"] / 0.05
    poses = []
    for i in range(9):
        f = 2 * math.pi * i / 8
        poses.append((T * i / 8, {"_pe_r": V(p=(0, sobe * max(0.0, math.sin(f)), meio * math.cos(f))),
                                  "_pe_l": V(p=(0, sobe * max(0.0, -math.sin(f)), -meio * math.cos(f)))}, "l"))
    g = grupos(doc)
    poses = [(round(t, 3), pose, e) for t, pose, e in poses]
    for b, chs in amostra({"T": T, "poses": poses, "loop": "loop"}, stem).items():
        if b not in ("rightLeg", "leftLeg"):
            continue
        a["animators"][g[b]] = {"name": b, "type": "bone", "keyframes": [
            _chave(ch, t, v, f"{stem}/move/{b}/{ch}/{t}") for ch, ks in chs.items() for t, v in ks]}
