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


def _haste(arma):
    G, esp = _has.forma(arma), _has.FORMATO[arma]["esp"]
    return lambda S, j, i: (esp[G[j][i]],) * 2


for _arma, _f in _has.FORMATO.items():
    _fundo = _haste(_arma)
    for _n, _m, _a in (("madeira", 0, 225), ("pedra", 0, 205), ("cobre", 150, 115), ("ferro", 150, 110), ("ouro", 200, 80), ("diamante", 60, 50), ("netherite", 130, 110)):
        ARMAS[f"{_arma}_{_n}"] = {"item": f"fendas:{_arma}_{_n}", "icone": f"{_arma}_{_n}", "metal": _m, "aspereza": _a, "punho": _f["punho"], "fundo": _fundo,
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


def primeira(vira=1):
    """Encaixe em 1ª pessoa. Na pose do jogo (animation.player.first_person.empty_hand) a câmera olha para +z e a direita é +x.
    Resolve a rotação e a posição do osso `mao` para a arma ficar como se quer na tela."""
    from render_geo import rot_matrix as rm
    R = lambda r: rm(-r[0], r[1], -r[2])  # sentido dos giros conferido com um print do Luis (0.13.13)
    M, piv = R((95, -45, 115)), np.array([-5., 22, 0])
    T = piv - M @ piv + np.array([13.5, -10, 12]) + M @ np.array([0, 0, -1.])
    alvo = np.array([10., 17., 15.5])        # onde fica o punho
    cima = np.array([-.2, .74, .64]); cima /= np.linalg.norm(cima)   # para onde a lâmina aponta
    face = np.array([.8, 0, .6]) * vira; face -= cima * (face @ cima); face /= np.linalg.norm(face)   # a frente (com o cristal) fica virada para a câmera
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
    idg = f"fendas_arma_{nome}"
    grava(RP / f"models/entity/{idg}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{idg}", "texture_width": Z * 4, "texture_height": 128, "visible_bounds_width": 5, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": OSSOS + [{"name": "mao", "parent": "rightItem", "pivot": list(PUNHO)}, {"name": "arma", "parent": "mao", "pivot": list(PUNHO), "rotation": [90 - INCLINA, 0, 0], "cubes": cubos}]}]})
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
    mats, tex, rcs = {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"}, {"default": f"textures/entity/armas/{nome}", "enchanted": "textures/misc/enchanted_item_glint"}, ["controller.render.item_default"]
    if A.get("brilha"):
        Image.fromarray(glow).save(T / f"{nome}_glow.png")
        mats["glow"], tex["glow"] = "entity_emissive_alpha", f"textures/entity/armas/{nome}_glow"
        rcs.append("controller.render.fendas_arma_glow")
    grava(RP / f"attachables/{nome}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": A["item"], "materials": mats, "textures": tex, "geometry": {"default": f"geometry.{idg}"},
        "animations": {"primeira": f"animation.fendas_arma.{A.get('primeira', 'primeira')}"}, "scripts": {"animate": [{"primeira": "context.is_first_person == 1.0"}]}, "render_controllers": rcs}}})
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
    Image.fromarray(ic).save(RP / f"textures/items/{A['icone']}.png")
    print(nome, len(cubos), "caixas")


def main():
    grava(RP / "render_controllers/fendas_arma.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_arma_glow": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "textures": ["Texture.glow"]}}})
    grava(RP / "animations/fendas_arma.animation.json", {"format_version": "1.8.0", "animations": {"animation.fendas_arma.primeira": {
        "loop": True, "bones": {"mao": {**dict(zip(("position", "rotation"), primeira())), "scale": 0.8}}}, "animation.fendas_arma.machado": {  # virado: o fio vai para a frente
        "loop": True, "bones": {"mao": {**dict(zip(("position", "rotation"), primeira(-1))), "scale": 0.8}}}}})
    for n, A in ARMAS.items():
        modelo(n, A)


if __name__ == "__main__":
    main()
