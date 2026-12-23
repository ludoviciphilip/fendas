#!/usr/bin/python3
"""v0.13.12: modelos 3D das armas na mão (attachables), a partir da pixel art de art/armas/<id>_{frente,costas}.png.
Cada pixel vira um quadradinho com espessura própria (função `fundo`), juntado em caixas. A arma entra no esqueleto do jogador,
presa ao rightItem, na mesma direção que addon/scripts/lamina.py usa: rastro e golpes continuam valendo.
Arma nova: dois PNG, uma linha em ARMAS e a função de espessura."""
import json, math, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

RAIZ = Path(__file__).resolve().parents[2]
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else RAIZ / "addon"
RP, ARTE = ADDON / "RP", RAIZ / "art/armas"
SOBE = 2.0  # px do fim do braço (FIST de anim_eval.py) até o meio da mão: em 0, o cabo ficava na frente dela
PUNHO, INCLINA = (-6.0, 12.0 + SOBE, 0.0), 26  # inclinação igual a _EL (lamina.py)
# "ponta" em ARMAS: px do punho à ponta. gen_blade_paths.py leva a medida para o rastro (MEDIDA)


def cor(p):
    r, g, b = (int(v) for v in p[:3])
    if b > 90 and b > r * 1.9 and g > 120: return "ciano"
    if b > r * 1.7 and b < 130 and r < 60: return "noite"
    if r > b * 1.35 and r > 95: return "ouro"
    return "outro"


def ferro(S, j, i):
    meio = 13
    d = abs(i - meio)
    if j < 55: return (1, 1) if d >= 3 else (1.7, 1.7) if d else (.9, .9)
    if j < 60: return (2.8, 2.8) if d <= 3 else (2.1, 2.1) if d <= 8 else (1.6, 1.6)
    azul = S[j, i, 2] > S[j, i, 0] * 1.15
    if azul: return (2.6, 2.6) if d <= 3 else (.8, .8)
    if j < 77: return (2, 2) if d <= 1 else (1.6, 1.6)
    return (3, 3) if d <= 2 else (2.3, 2.3)


def celeste(S, j, i):
    d = abs(i - 9)
    c = cor(S[j, i])
    if j >= 74: return (2.6, 2.6) if d <= 2 else (1.9, 1.9)
    if j >= 63: return (1.9, 1.9) if d <= 1 else (1.4, 1.4)
    if j >= 52 and d <= 3: return (4.2, 3) if c == "ciano" and d <= 1 else (3.3, 3.3)
    if c == "noite" or c == "ciano" and d <= 2: return (1, 1)
    if c == "ouro": return (2, 2) if d > 3 else (1.9, 1.9)
    if j >= 39 and d >= 5: return (1.3, 1.3) if (i + j) % 3 else (1, 1)
    return (.7, .7) if d >= 4 else (1.2, 1.2)


ARMAS = {
    "espada_ferro": {"item": "minecraft:iron_sword", "punho": 69, "fundo": ferro, "ponta": 21.0, "icone": "iron_sword", "metal": 150},
    "espada_celeste": {"item": "fendas:celeste_sword", "punho": 69, "fundo": celeste, "ponta": 23.0, "icone": "celeste_sword", "metal": 170, "brilha": True},
}

# mesma forma da de ferro (art/armas/materiais.py): item, ícone, brilho metálico, aspereza
_F = np.asarray(Image.open(ARTE / "espada_ferro_frente.png").convert("RGBA"))
for _n, (_i, _t, _m, _a) in {
    "madeira": ("wooden", "wood", 0, 225), "pedra": ("stone", "stone", 0, 205), "cobre": ("copper", "copper", 150, 115),
    "ouro": ("golden", "gold", 200, 80), "diamante": ("diamond", "diamond", 60, 50), "netherite": ("netherite", "netherite", 130, 110),
}.items():
    ARMAS[f"espada_{_n}"] = {"item": f"minecraft:{_i}_sword", "punho": 69, "fundo": lambda S, j, i: ferro(_F, j, i), "ponta": 21.0,
                             "icone": f"{_t}_sword", "metal": _m, "aspereza": _a}
    ARMAS[f"machado_{_n}"] = {"item": f"minecraft:{_i}_axe", "icone": f"{_t}_axe", "metal": _m, "aspereza": _a}
ARMAS["machado_ferro"] = {"item": "minecraft:iron_axe", "icone": "iron_axe", "metal": 150, "aspereza": 110}


def machado(S, j, i):
    """fio fino, lâmina que engrossa até o bloco do olho; `machado.py` desenha as partes"""
    k = _MAPA[j][i]
    e = {"f": .6 if i < 2 else .9, "b": 1.3, "g": 1.9, "o": 3.4, "n": 2.3, "c": 2.1, "l": 2.3, "a": 2.6, "p": 3, "r": 3.2, "R": 3.2}[k]
    if j > 50 and k in "rR": e = 2.9 if j < 69 else 3.5
    return e, e


sys.path.insert(0, str(ARTE))
import machado as _mach
_MAPA = _mach.forma()
for _k, _v in ARMAS.items():
    if _k.startswith("machado_"): _v.update(punho=58, fundo=machado, ponta=17.7, eixo=_mach.EIXO + .5, primeira="machado")


# adaga e alabarda (art/armas/hastes.py), itens do mod nos sete materiais
import hastes as _has

VANILLA = {"madeira": "wooden", "pedra": "stone", "cobre": "copper", "ferro": "iron", "ouro": "golden", "diamante": "diamond", "netherite": "netherite"}


def _haste(arma):
    G, esp = _has.forma(arma), _has.FORMATO[arma]["esp"]
    return lambda S, j, i: (esp[G[j][i]],) * 2


for _arma, _f in _has.FORMATO.items():
    _fundo = _haste(_arma)
    for _n, _m, _a in (("madeira", 0, 225), ("pedra", 0, 205), ("cobre", 150, 115), ("ferro", 150, 110), ("ouro", 200, 80), ("diamante", 60, 50), ("netherite", 130, 110)):
        _v = VANILLA[_n]
        ARMAS[f"{_arma}_{_n}"] = {"item": f"minecraft:{_v}_spear" if _arma == "lanca" else f"fendas:{_arma}_{_n}", "icone": f"spear/{dict(wooden='wood', golden='gold').get(_v, _v)}_spear" if _arma == "lanca" else f"{_arma}_{_n}", "metal": _m, "aspereza": _a, "punho": _f["punho"], "fundo": _fundo,
                                  "ponta": _f["ponta"], "eixo": _f["eixo"] + .5, "primeira": "machado" if _arma == "alabarda" else "primeira"}


import machado_runico as _run
_MAPA_R = _run.forma()


def runico(S, j, i):
    k = _MAPA_R[j][i]
    if k == "r": e = 1.0 if i < 26 else .9            # sulco: afunda no aço
    elif k == "R": e = 3.5                            # luz no fundo da rachadura
    elif k in "fF": e = .6 if (i == 0 or _MAPA_R[j][i - 1] == "." if k == "f" else i == _run.W - 1 or _MAPA_R[j][i + 1] == ".") else 1.0
    else: e = {"b": 1.5, "B": 1.4, "o": 4.2, "z": 3.1, "c": 2.4, "l": 2.7, "p": 3.5}[k]
    return e, e


ARMAS["machado_runico"] = {"item": "fendas:runic_axe", "icone": "runic_axe", "metal": 120, "punho": 55, "fundo": runico, "ponta": 19.5, "eixo": _run.EIXO + .5,
                           "primeira": "machado", "brilha": True}

# redondas: caixas 3D (art/armas/redondas.py), sem desenho plano
import redondas as _red
ARMAS["lanca_ventos"] = {"item": "fendas:gale_spear", "icone": "gale_spear", "metal": 120, "caixas": _red.lanca_ventos, "topo": 84, "ponta": 26.5}
ARMAS["maca_aurora"] = {"item": "fendas:dawn_mace", "icone": "dawn_mace", "metal": 140, "caixas": _red.maca_aurora, "topo": 60.5, "ponta": 18.6}
for _n, _m, _a in (("madeira", 0, 225), ("pedra", 0, 205), ("cobre", 150, 115), ("ferro", 150, 110), ("ouro", 200, 80), ("diamante", 60, 50), ("netherite", 130, 110), ("nucleo", 130, 120)):
    ARMAS[f"maca_{_n}"] = {"item": "minecraft:mace" if _n == "nucleo" else f"fendas:maca_{_n}", "icone": "mace" if _n == "nucleo" else f"maca_{_n}", "metal": _m, "aspereza": _a,
                           "caixas": _red.maca, "topo": 46.6, "ponta": 15.4, "material": _n}


# arcos e armas de fogo (0.13.30)
import distancia as _dis
for _n, _t, _p in (("arco_curto", 22, 11.5), ("arco_longo", 41, 21.0), ("arco_comum", 30, 15.5)):
    ARMAS[_n] = {"item": "minecraft:bow" if _n == "arco_comum" else f"fendas:{_n}", "icone": "bow_standby" if _n == "arco_comum" else _n, "metal": 120, "caixas": getattr(_dis, _n), "topo": _t, "ponta": _p, "primeira": "arco"}
for _n, _t, _p in (("mosquete", 68, 23.0), ("bacamarte", 42, 14.5), ("pistola", 28, 10.0), ("rifle_bobina", 65, 22.0), ("repetidor", 47, 16.0)):
    ARMAS[_n] = {"item": f"fendas:{_n}", "icone": _n, "metal": 150, "caixas": getattr(_dis, _n), "topo": _t, "ponta": _p, "primeira": "pistola" if _n == "pistola" else "fogo"}
# 0 solto, 1 puxado: o arco comum chega ao fim em 1 s; os do mod, no tempo de cada um (src/combat/distancia.ts)
PUXA = "v.puxa = query.main_hand_item_use_duration > 0.0 ? math.clamp((query.main_hand_item_max_duration - query.main_hand_item_use_duration + query.frame_alpha) / 18.0, 0.0, 1.0) : 0.0;"


def puxa(nome):
    """a corda dobra no meio e leva a flecha; cada metade gira na sua ponta e estica"""
    A = ARMAS[nome]; H, zt = _dis.CORDA[nome]; u = A["ponta"] / A["topo"]
    recuo = min(17, H * .55)
    ang = math.degrees(math.atan(recuo / H)); est = 1 / math.cos(math.radians(ang)) - 1
    g = lambda s: {"rotation": [f"v.puxa * {round(s * ang, 2)}", 0, 0], "scale": [1, f"1.0 + v.puxa * {round(est, 3)}", 1]}
    return {"loop": True, "bones": {"corda_s": g(SINAL), "corda_i": g(-SINAL), "flecha": {"position": [0, 0, f"v.puxa * {round(recuo * u, 2)}"], "scale": "v.puxa > 0.02 ? 1.0 : 0.0"}}}


SINAL = 1


def caixas(S, fundo):
    """retângulos máximos de mesma espessura"""
    H, W = S.shape[:2]
    D = [[fundo(S, j, i) if S[j, i, 3] else None for i in range(W)] for j in range(H)]
    out = []
    for j in range(H):
        for i in range(W):
            d = D[j][i]
            if d is None: continue
            melhor, w = (0, 0, 0), 99
            for h in range(1, H - j + 1):
                k = 0
                while k < w and i + k < W and D[j + h - 1][i + k] == d: k += 1
                w = min(w, k)
                if not w: break
                melhor = max(melhor, (w * h, w, h))
            _, w, h = melhor
            for y in range(j, j + h):
                for x in range(i, i + w): D[y][x] = None
            out.append((i, j, w, h, d))
    return out


OSSOS = [  # esqueleto do jogador (humanoid.custom), só até a mão
    {"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]},
    {"name": "body", "parent": "waist", "pivot": [0, 24, 0]}, {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0]},
    {"name": "rightItem", "parent": "rightArm", "pivot": [-6, 15, 1]},
]


def primeira(vira=1, alvo=(10., 17., 15.5), cima=(-.2, .74, .64), face=(.8, 0, .6)):
    """Encaixe em 1ª pessoa. Na pose do jogo (animation.player.first_person.empty_hand) a câmera olha para +z e a direita é +x.
    Resolve a rotação e a posição do osso `mao` para a arma ficar como se quer na tela."""
    from render_geo import rot_matrix as rm
    R = lambda r: rm(-r[0], r[1], -r[2])  # sentido dos giros conferido com um print do Luis (0.13.13)
    M, piv = R((95, -45, 115)), np.array([-5., 22, 0])
    T = piv - M @ piv + np.array([13.5, -10, 12]) + M @ np.array([0, 0, -1.])
    alvo = np.array(alvo, float)             # onde fica o punho
    cima = np.array(cima, float); cima /= np.linalg.norm(cima)   # para onde a lâmina aponta
    face = np.array(face, float) * vira; face -= cima * (face @ cima); face /= np.linalg.norm(face)   # a frente (com o cristal) fica virada para a câmera
    local = R((90 - INCLINA, 0, 0))           # rotação fixa do osso arma
    X, Y = local @ [1, 0, 0], local @ [0, 1, 0]
    A = np.column_stack([X, Y, np.cross(X, Y)]); B = np.column_stack([face, cima, np.cross(face, cima)])
    Q = M.T @ B @ A.T
    ry = math.asin(max(-1, min(1, -Q[2, 0]))); rx = math.atan2(Q[2, 1], Q[2, 2]); rz = math.atan2(Q[1, 0], Q[0, 0])
    rot = [-math.degrees(rx), math.degrees(ry), -math.degrees(rz)]
    assert np.allclose(R(rot), Q, atol=1e-6)
    pos = M.T @ (alvo - T) - np.array(PUNHO)
    return [round(float(v), 2) for v in pos], [round(float(v), 2) for v in rot]


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")


def grava_geo(nome, cubos, tw, th, ossos=()):
    idg = f"fendas_arma_{nome}"
    grava(RP / f"models/entity/{idg}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{idg}", "texture_width": tw, "texture_height": th, "visible_bounds_width": 5, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": OSSOS + [{"name": "mao", "parent": "rightItem", "pivot": list(PUNHO)}, {"name": "arma", "parent": "mao", "pivot": list(PUNHO), "rotation": [90 - INCLINA, 0, 0], "cubes": cubos}, *ossos]}]})


def modelo(nome, A):
    F = np.asarray(Image.open(ARTE / f"{nome}_frente.png").convert("RGBA")).copy()
    C = np.asarray(Image.open(ARTE / f"{nome}_costas.png").convert("RGBA")).copy()  # vista por trás
    H, W = F.shape[:2]
    assert C.shape == F.shape and W <= 64 and H <= 128, (nome, F.shape, C.shape)
    Z = 32 if W <= 32 else 64  # largura de cada uma das quatro faixas do atlas
    u = A["ponta"] / (A["punho"] + .5)
    atlas = np.zeros((128, Z * 4, 4), np.uint8)
    tom = lambda M, k: np.dstack([np.clip(M[..., :3] * k, 0, 255), M[..., 3]]).astype(np.uint8)
    for n, M in enumerate((F, C, tom(F, .74), tom(F, 1.1))):
        atlas[:H, n * Z:n * Z + W] = M
    cubos = []
    for i, j, w, h, (df, dc) in caixas(F, A["fundo"]):
        # espessura em X (a face olha para o lado), largura em Z, comprimento em Y
        z0, y1 = (i - A.get("eixo", W / 2)) * u, (A["punho"] + .5 - j) * u
        r = lambda v: round(float(v), 4)
        cubos.append({"origin": [r(PUNHO[0] - df * u), r(PUNHO[1] + y1 - h * u), r(PUNHO[2] + z0)], "size": [r((df + dc) * u), r(h * u), r(w * u)], "uv": {
            "west": {"uv": [i, j], "uv_size": [w, h]},
            "east": {"uv": [Z + W - i - w, j], "uv_size": [w, h]},
            "north": {"uv": [Z * 2 + i, j], "uv_size": [1, h]},
            "south": {"uv": [Z * 2 + i + w - 1, j], "uv_size": [1, h]},
            "up": {"uv": [Z * 3 + i, j], "uv_size": [1, 1]},
            "down": {"uv": [Z * 2 + i, j + h - 1], "uv_size": [1, 1]}}})
    grava_geo(nome, cubos, Z * 4, 128)
    T = RP / "textures/entity/armas"
    T.mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(T / f"{nome}.png")
    mer = np.zeros((128, Z * 4, 3), np.uint8)
    glow = np.zeros_like(atlas)
    for y in range(128):
        for x in range(Z * 4):
            p = atlas[y, x]
            if not p[3]: continue
            c, cinza = cor(p), int(max(p[:3])) - int(min(p[:3])) < 45
            luz = A.get("brilha") and c in ("ciano", "noite")
            mer[y, x] = (A["metal"] if cinza or c == "ouro" else 0, (230 if c == "ciano" else 60) if luz else 0, A.get("aspereza", 105) if cinza or c == "ouro" or "aspereza" in A and (y < 60) else 215)
            if luz: glow[y, x] = [*p[:3], 255 if c == "ciano" else 90]
    Image.fromarray(mer).save(T / f"{nome}_mer.png")
    grava(T / f"{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": nome, "metalness_emissive_roughness": f"{nome}_mer"}})
    fim(nome, A, glow if A.get("brilha") else None, F)
    print(nome, len(cubos), "caixas")


def modelo3d(nome, A):
    """caixas soltas em volta do eixo; cada matéria tem um retalho de 16x64 em três tons no atlas"""
    C, pint = A["caixas"](), _red.do_material(A.get("material", "ferro"))
    mats = sorted({m for c in C for m in [c["mat"], *c["faces"].values()]})
    assert len(mats) <= 16, mats
    TW, TH, u, rng = 256, 192, A["ponta"] / A["topo"], np.random.default_rng(len(nome))
    atlas = np.zeros((TH, TW, 4), np.uint8); mer = np.zeros((TH, TW, 3), np.uint8); glow = np.zeros_like(atlas)
    for i, m in enumerate(mats):
        base = np.array([[pint[m](y, x, rng) for x in range(16)] for y in range(64)], float)
        luz = m in _red.LUZ
        for t, k in enumerate((1, .78, 1.12)):
            r = np.s_[t * 64:t * 64 + 64, i * 16:i * 16 + 16]
            atlas[r][..., :3] = np.clip(base * (1 if luz else k), 0, 255); atlas[r][..., 3] = 255
            fosco = m in ("madeira", "clara", "couro", "pano", "marfim")
            mer[r] = (0 if fosco or luz else A["metal"], 235 if luz else 0, 215 if fosco else A.get("aspereza", 105))
            if luz: glow[r] = atlas[r]
    r4 = lambda v: round(float(v), 4)
    cubos = []

    def uv(m, tom, w, h):
        w, h = min(16, max(.9, w)), min(64, max(.9, h))
        return {"uv": [r4(mats.index(m) * 16 + rng.integers(0, int(16 - w) + 1)), r4(tom * 64 + rng.integers(0, int(64 - h) + 1))], "uv_size": [r4(w), r4(h)]}
    for c in C:
        f, m = c["faces"], c["mat"]
        lado = f.get("lados", m)
        o = {"origin": [r4(PUNHO[0] + c["x"] * u), r4(PUNHO[1] + c["y"] * u), r4(PUNHO[2] + c["z"] * u)], "size": [r4(c["e"] * u), r4(c["h"] * u), r4(c["w"] * u)], "uv": {
            "west": uv(f.get("dentro", m), 0, c["w"], c["h"]), "east": uv(m, 0, c["w"], c["h"]), "north": uv(lado, 1, c["e"], c["h"]), "south": uv(lado, 1, c["e"], c["h"]),
            "up": uv(m, 2, c["e"], c["w"]), "down": uv(m, 1, c["e"], c["w"])}}
        if c["gira"]: o.update(pivot=list(PUNHO), rotation=[0, r4((c["gira"] + 180) % 360 - 180), 0])
        cubos.append(o)
    soltos = []
    for o in dict.fromkeys(c["osso"] for c in C if c.get("osso")):  # corda e flecha: ossos que se mexem ao puxar
        H, zt = _dis.CORDA[nome]
        y, z = {"corda_s": (H, zt), "corda_i": (-H, zt)}.get(o, (0, 0))
        soltos.append({"name": o, "parent": "arma", "pivot": [PUNHO[0], r4(PUNHO[1] + y * u), r4(PUNHO[2] + z * u)], "cubes": [q for q, c in zip(cubos, C) if c.get("osso") == o]})
    grava_geo(nome, [q for q, c in zip(cubos, C) if not c.get("osso")], TW, TH, soltos)
    T = RP / "textures/entity/armas"
    T.mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(T / f"{nome}.png"); Image.fromarray(mer).save(T / f"{nome}_mer.png")
    grava(T / f"{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": nome, "metalness_emissive_roughness": f"{nome}_mer"}})
    fim(nome, A, glow if glow.any() else None, retrato([c for c in C if c.get("osso") != "flecha"], pint, rng))
    print(nome, len(cubos), "caixas")


def retrato(C, pint, rng):
    """vista de frente das caixas, em pixels, para o ícone"""
    topo, base = max(c["y"] + c["h"] for c in C), min(c["y"] for c in C)
    H, W = int(math.ceil(topo - base)), 34
    F = np.zeros((H, W, 4), np.uint8)
    faces = []
    for c in C:
        a = math.radians(c["gira"]); co, se = math.cos(a), math.sin(a)
        q = [(x * co + z * se, z * co - x * se) for x in (c["x"], c["x"] + c["e"]) for z in (c["z"], c["z"] + c["w"])]
        faces.append((max(p[0] for p in q), min(p[1] for p in q), max(p[1] for p in q), c, abs(co)))
    for _, z0, z1, c, luz in sorted(faces, key=lambda v: v[0]):
        for y in range(max(0, round(topo - c["y"] - c["h"])), min(H, max(round(topo - c["y"]), round(topo - c["y"] - c["h"]) + 1))):
            for x in range(max(0, round(z0 + W / 2)), min(W, max(round(z1 + W / 2), round(z0 + W / 2) + 1))):
                F[y, x] = [*(min(255, int(v * (.72 + .33 * luz))) for v in pint[c["mat"]](y, x % 16, rng)), 255]
    return F


def fim(nome, A, glow, F):
    """attachable e ícone"""
    idg, T = f"fendas_arma_{nome}", RP / "textures/entity/armas"
    H, W = F.shape[:2]
    mats, tex, rcs = {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"}, {"default": f"textures/entity/armas/{nome}", "enchanted": "textures/misc/enchanted_item_glint"}, ["controller.render.item_default"]
    if glow is not None:
        Image.fromarray(glow).save(T / f"{nome}_glow.png")
        mats["glow"], tex["glow"] = "entity_emissive_alpha", f"textures/entity/armas/{nome}_glow"
        rcs.append("controller.render.fendas_arma_glow")
    grava(RP / f"attachables/{nome}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": A["item"], "materials": mats, "textures": tex, "geometry": {"default": f"geometry.{idg}"},
        "animations": {"primeira": f"animation.fendas_arma.{A.get('primeira', 'primeira')}", **({"puxa": f"animation.fendas_arma.puxa_{nome}"} if "caixas" in A and nome in _dis.CORDA else {})},
        "scripts": {**({"pre_animation": [PUXA]} if nome in _dis.CORDA else {}), "animate": [{"primeira": "context.is_first_person == 1.0"}, *(["puxa"] if nome in _dis.CORDA else [])]}, "render_controllers": rcs}}})
    # ícone do inventário: a mesma arma na diagonal
    g = Image.fromarray(F).resize((W * 8, H * 8), 0)
    q = Image.new("RGBA", (H * 8, H * 8)); q.paste(g, ((H - W) * 4, 0))
    q = q.rotate(-45, Image.NEAREST, expand=True); q = q.crop(q.getbbox())
    lado = max(q.size); s = Image.new("RGBA", (lado, lado)); s.paste(q, ((lado - q.width) // 2, (lado - q.height) // 2))
    P = np.asarray(s).astype(float); k = lado / 32; ic = np.zeros((32, 32, 4), np.uint8)
    for y in range(32):
        for x in range(32):
            b = P[int(y * k):int((y + 1) * k), int(x * k):int((x + 1) * k)].reshape(-1, 4); v = b[b[:, 3] > 0]
            if len(v) > .42 * len(b): ic[y, x] = [*np.median(v[:, :3], 0), 255]
    d = RP / f"textures/items/{A['icone']}.png"; d.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(ic).save(d)


def municao():
    """ícones da munição, desenhados pixel a pixel (16x16)"""
    P = {"k": "1c1e22", "s": "4c545b", "m": "7c868d", "l": "b4bec4", "w": "e8eef0", "c": "954a2c", "o": "df9561", "y": "ffd84a", "z": "fffbd8"}
    D = {"bala_chumbo": ["......kkkk......", ".....kmmmmk.....", "....kmllmmsk....", "....kmlwmmsk....", "....kmmmmssk.kk.", ".kk.ksmmssskkmmk", "kmmkkksssskkmllk", "kmlmk.kkkkkmmwmk",
                         "mlwmsk...ksmmmsk", "mmmmsk....kssskk", "ksmssk.kkk.kkk..", ".ksskkkmmmk.....", "..kkkkmlwmsk....", ".....kmmmmsk....", "......kssskk....", ".......kkk......"],
         "celula_raio": ["......kkkk......", ".....koooock....", ".....kccccck....", "....kkkkkkkkk...", "....klmmmmmsk...", "....kmyyyyysk...", "....kmyzzyysk...", "....kmyyzzysk...",
                         "....kmyzzyysk...", "....kmyyzyysk...", "....kmyyyyysk...", "....klmmmmmsk...", "....kkkkkkkkk...", ".....koooock....", ".....kccccck....", "......kkkkk....."]}
    for n, linhas in D.items():
        im = np.zeros((16, 16, 4), np.uint8)
        for y, l in enumerate(linhas):
            for x, q in enumerate(l[:16]):
                if q in P: im[y, x] = [*(int(P[q][i:i + 2], 16) for i in (0, 2, 4)), 255]
        Image.fromarray(im).save(RP / f"textures/items/{n}.png")


def main():
    grava(RP / "render_controllers/fendas_arma.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_arma_glow": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "textures": ["Texture.glow"]}}})
    grava(RP / "animations/fendas_arma.animation.json", {"format_version": "1.8.0", "animations": {"animation.fendas_arma.primeira": {
        "loop": True, "bones": {"mao": {**dict(zip(("position", "rotation"), primeira())), "scale": 0.8}}}, "animation.fendas_arma.machado": {  # virado: o fio vai para a frente
        "loop": True, "bones": {"mao": {**dict(zip(("position", "rotation"), primeira(-1))), "scale": 0.8}}},
        "animation.fendas_arma.arco": {"loop": True, "bones": {"mao": {**dict(zip(("position", "rotation"), primeira(1, (9, 15.5, 17), (.12, .98, .1), (-1, .1, .1)))), "scale": 0.8}}},
        "animation.fendas_arma.fogo": {"loop": True, "bones": {"mao": {**dict(zip(("position", "rotation"), primeira(1, (8, 13.5, 13), (-.1, .06, 1), (-1, 0, -.1)))), "scale": 0.8}}},
        "animation.fendas_arma.pistola": {"loop": True, "bones": {"mao": {**dict(zip(("position", "rotation"), primeira(1, (9, 14.5, 17), (-.1, .08, 1), (-1, 0, -.1)))), "scale": 0.8}}},
        **{f"animation.fendas_arma.puxa_{n}": puxa(n) for n in _dis.CORDA}}})
    municao()
    for n, A in ARMAS.items():
        (modelo3d if "caixas" in A else modelo)(n, A)


if __name__ == "__main__":
    main()
