#!/usr/bin/python3
"""Vulto da esquiva (0.16.0, peça C): a silhueta do jogador na pose da esquiva, que se desfaz em quadradinhos em 0,4 s.
Gera a entidade fendas:vulto (BP + RP), uma geometria por povo (0 = sem povo) e um quadro de textura por tick. Quem a
cria é src/combat/vulto.ts. Entidade própria, e não um efeito do gen_vfx, porque são 7 silhuetas x 8 quadros com o povo
escolhido por propriedade, e o gen_vfx só conhece uma malha por entidade. Chamado no build.sh.

Pixels sempre cheios ou vazios (entity_emissive_alpha): camada misturada esconderia neve e partículas atrás."""
import colorsys, hashlib, json, math, os, sys, warnings
from pathlib import Path
import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else RAIZ
BP, RP = ADDON / "BP", ADDON / "RP"
sys.dont_write_bytecode = True
sys.path[:0] = [str(RAIZ.parent / "art/armaduras"), str(RAIZ.parent / "art/corpo")]
warnings.filterwarnings("ignore", category=DeprecationWarning)
import base  # noqa: E402

# índice = fendas:povo (0 = sem povo; os outros são o ID permanente do povo). Três tons: sombra, meio, luz
CORES = [
    ("nenhum", "2b3a55", "8aa3c9", "f2f8ff"),     # branco azulado
    ("herdeiro", "3b2a0e", "a9741c", "ffd873"),   # ouro de estrada
    ("shadar", "1c0d38", "5c2ea2", "c795ff"),     # violeta do Véu
    ("mudapele", "0e2a12", "2e7a31", "a4ec74"),   # verde de mata
    ("feerico", "3d1034", "ad3a88", "ffa3dc"),    # rosa de orvalho
    ("ventano", "0c2455", "1f6fd6", "8fd6ff"),    # azul de céu
    ("forjado", "05292a", "0f817b", "66f7e0"),    # verde-água do núcleo
]
TAMS = [0.88, 0.92, 0.94, 0.96, 1.0, 1.06]        # as alturas do corpo (art/corpo): escolhidas pelo script no nascimento
QUADROS = 8                                        # um por tick
EIXO = {"east": 0, "west": 0, "up": 1, "down": 1, "north": 2, "south": 2}
SATURA = .85                                       # meio e luz um pouco mais apagados, para conviver com o cenário
COTA_LUZ, COTA_MEIO = .11, .19                     # fração dos pixels cheios de cada quadro; o resto é sombra
# por quadro: densidade do miolo, contorno e luz inteiros ou em xadrez, quanto já se soltou (0..1)
ETAPAS = [(.75, True, .00), (.50, True, .00), (.50, True, .12), (.50, True, .24),
          (.50, True, .36), (.25, True, .47), (.25, False, .60), (.50, False, .78)]

# ---------------------------------------------------------------- pose (a dos primeiros quadros de animation.fendas.dodge)
OSSOS = {  # nome: (pai, pivô, rotação em graus do arquivo)
    "root": (None, [0, 0, 0], [0, 0, 0]),
    "body": ("root", [0, 12, 0], [22, -6, 0]),     # gira no quadril: o vulto não pode abrir na cintura
    "head": ("body", [0, 24, 0], [-4, 4, 0]),
    "rightArm": ("body", [-5, 22, 0], [42, 0, 30]),
    "leftArm": ("body", [5, 22, 0], [8, 0, -34]),
    "rightLeg": ("root", [-1.9, 12, 0], [-36, 0, 9]),
    "leftLeg": ("root", [1.9, 12, 0], [10, 0, -9]),
}
HUMANO = [("head", [-4, 24, -4], [4, 32, 4]), ("body", [-4, 12, -2], [4, 24, 2]),
          ("rightArm", [-8, 12, -2], [-4, 24, 2]), ("leftArm", [4, 12, -2], [8, 24, 2]),
          ("rightLeg", [-3.9, 0, -2], [.1, 12, 2]), ("leftLeg", [-.1, 0, -2], [3.9, 12, 2])]


def rot(r):
    """no Bedrock o arquivo gira por rot_matrix(-x, y, -z)"""
    x, y, z = math.radians(-r[0]), math.radians(r[1]), math.radians(-r[2])
    X = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Y = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Z = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Z @ Y @ X


def do_osso(nome):
    """(M, T) do osso na pose: p_modelo = M @ p + T"""
    pai, piv, r = OSSOS[nome]
    M, p = rot(r), np.array(piv, float)
    T = p - M @ p
    if pai:
        PM, PT = do_osso(pai)
        M, T = PM @ M, PM @ T + PT
    return M, T


def caixa(osso, de, ate, giro=None, pivo=None, asa=None):
    return dict(osso=osso, de=list(map(float, de)), ate=list(map(float, ate)), giro=giro, pivo=pivo, asa=asa)


def pecas(povo):
    """o corpo comum mais o volume do povo, tirado dos mesmos arquivos do corpo do Fendas"""
    L = [caixa(*c) for c in HUMANO]
    if povo == 0:
        return L
    m = dict((m.ID, m) for _, m in base.povos())[povo]
    for e in m.EXTRAS:   # cabeça: orelhas, chifres, galhada, diadema
        de, ate, giro, pivo = e[0], e[1], e[3] if len(e) > 3 else None, e[4] if len(e) > 4 else None
        if abs(ate[2] - de[2]) < .5 and abs(ate[0] - de[0]) <= 1.01 and abs(ate[1] - de[1]) <= 1.2:
            continue   # argolas: miudeza que vira pixel solto
        if abs(ate[2] - de[2]) < .5 and ate[0] - de[0] >= 7.9:
            continue   # a máscara lisa sobre o rosto: o contorno dela emoldurava a cara
        L.append(caixa("head", de, ate, giro, pivo))
    nome = CORES[povo][0]
    if nome in ("mudapele", "forjado"):   # cauda e cupins; ombreiras
        for e in m.EXTRAS_CORPO("m1"):
            if e[0].endswith("Leg") or (e[0].endswith("Arm") and e[1] is None):
                continue   # garras
            L.append(caixa(e[0], e[2], e[3], e[5] if len(e) > 5 else None, e[6] if len(e) > 6 else None))
    if nome == "ventano":   # crista e penas dos ombros
        for i, (ang, alt) in enumerate(((30, 4), (48, 5), (66, 4))):
            z = -.5 + i * 1.7
            L.append(caixa("head", [-.6, 31.6, z], [.6, 32 + alt, z + 1], [-ang, 0, 0], [0, 32, z]))
        for s, braco in ((-1, "rightArm"), (1, "leftArm")):
            x = 6 * s
            L.append(caixa(braco, [x - 2.6, 23.4, -2.5], [x + 2.6, 24.8, 2.5], [0, 0, 16 * s], [x, 23.6, 0]))
            L.append(caixa(braco, [x + .6 * s - 2, 21.6, -2.3], [x + .6 * s + 2, 22.8, 2.3], [0, 0, 30 * s], [x, 23, 0]))
    if nome == "feerico":   # as quatro asas, menores que as do povo
        for s in (-1, 1):
            for comp, alt, y, z, sobe, recuo in ((14, 6, 18.5, 2.6, 34, 22), (11, 5, 16.5, 2.9, -20, 28)):
                de, ate = [1.0, y, z], [1.0 + comp, y + alt, z]
                if s < 0:
                    de, ate = [-1.0 - comp, y, z], [-1.0, y + alt, z]
                L.append(caixa("body", de, ate, [0, -recuo * s, -sobe * s], [1.0 * s, y + 3, z], asa=s))
    return L


def cubo_mundo(c):
    """(M, T) do cubo já com a pose"""
    M, T = do_osso(c["osso"])
    if c["giro"]:
        R, p = rot(c["giro"]), np.array(c["pivo"], float)
        M, T = M @ R, M @ (p - R @ p) + T
    return M, T


def ruido(*chave):
    return int.from_bytes(hashlib.md5(repr(chave).encode()).digest()[:4], "little") / 2**32


def faces_de(c):
    if c["asa"]:
        return ("north",)   # sem espessura: uma face só, visível dos dois lados
    return base.FACES


def tamanho(f, de, ate):
    dx, dy, dz = (ate[i] - de[i] for i in range(3))
    a, b = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy)}.get(f, (dx, dz))
    return max(1, int(a + .5)), max(1, int(b + .5))


def na_asa(c, p):
    """contorno de libélula: estreita na raiz, redonda na ponta"""
    comp, alt = c["ate"][0] - c["de"][0], c["ate"][1] - c["de"][1]
    t = (p[0] - c["de"][0]) / comp if c["asa"] > 0 else (c["ate"][0] - p[0]) / comp
    meia = alt / 2 * min(1.0, .25 + 1.4 * max(t, 0) ** .8) * (1.0 if t < .7 else max(0.0, 1 - ((t - .7) / .31) ** 2) ** .5)
    return abs(p[1] - (c["de"][1] + c["ate"][1]) / 2) <= meia


def notas(c, i, f, u, v, W, H, grade, cheio, junta):
    """(nota de luz, nota de meio) do pixel; 0 = nunca. A luz vem do alto e marca a peça do povo; o meio só o contorno de fora"""
    fora = [(du, dv) for du, dv in ((-1, 0), (1, 0), (0, -1), (0, 1))
            if not ((u + du, v + dv) in grade and cheio[(u + du, v + dv)])]
    beira = any(not junta(u, v, du, dv) for du, dv in fora)
    anel = min(u, v, W - 1 - u, H - 1 - v)
    if i >= len(HUMANO):   # a peça que identifica o povo: o alto e o contorno dela primeiro, o miolo no tom médio
        if c["osso"] == "head" and c["ate"][2] <= -3.5:
            return 0, 0    # sobre o rosto (testeira, focinho): na sombra, para não riscar a cara
        alto = f == "up" or (f in ("north", "south") and v == 0)
        return (3.0 + (.8 if alto else 0) + (.4 if beira else 0) + .001 * grade[(u, v)][1], 1.0) if beira or alto else (0, 0 if c["asa"] else .5)
    osso = c["osso"]
    if osso == "head":
        if f == "up":      # calota de luz no alto, de trás para a frente; as duas fileiras do lado do rosto ficam fora (v alto = frente)
            if v < H - 2:
                return 4.0 - .12 * v - .06 * abs(u - (W - 1) / 2), 1.5 if anel == 0 else 0
            return 0, 1.5 if anel == 0 and v < H - 1 else 0
        if f == "south" and v < 2:
            return 2.0 - .9 * v, 1.5 if v == 0 else 0
        return 0, 0
    if f == "up" and osso.endswith("Arm"):   # topo do ombro, da borda de fora para dentro
        de_fora = u if osso == "leftArm" else W - 1 - u
        return (3.6 - .3 * de_fora if anel == 0 else 1.2), 1.5
    if f in ("north", "south") and osso.endswith(("Arm", "Leg")):
        x = grade[(u, v)][0]
        dist = x - c["de"][0] if osso.startswith("right") else c["ate"][0] - x
        if dist < 1 and beira:
            # o dorso do braço erguido (o direito) pega luz na metade de cima
            return (2.5 - .1 * v if osso == "rightArm" and f == "south" and v < H * .6 else 0), 1.0 + (.5 if osso.endswith("Arm") else 0)
        if osso == "rightArm" and f == "south" and dist < 2 and v < H * .6:
            return 1.4 - .05 * v, 0
    return 0, 0


def desenha(povo):
    """geometria e os quadros de um povo"""
    L = pecas(povo)
    tfs = [cubo_mundo(c) for c in L]
    # pés no chão: desce tudo até a sola mais baixa
    chao = min((M @ np.array([x, y, z]) + T)[1] for c, (M, T) in zip(L, tfs) if c["osso"].endswith("Leg")
               for x in (c["de"][0], c["ate"][0]) for y in (c["de"][1], c["ate"][1]) for z in (c["de"][2], c["ate"][2]))

    def dentro(q, eu, folga):
        """o ponto do mundo está dentro de outra caixa?"""
        for j, (c, (M, T)) in enumerate(zip(L, tfs)):
            if j == eu or c["asa"]:
                continue
            p = M.T @ (q - T)
            if all(c["de"][k] - folga < p[k] < c["ate"][k] + folga for k in range(3)):
                return True
        return False

    itens = [((i, f), *tamanho(f, c["de"], c["ate"])) for i, c in enumerate(L) for f in faces_de(c)]
    itens.append((("cheio",), 2, 2))
    lado = next(s for s in ((64, 64), (128, 64), (128, 128)) if base.empacota_justo(itens, s[0]) and
                max(base.empacota_justo(itens, s[0])[k][1] + h for k, _, h in itens) <= s[1])
    onde = base.empacota_justo(itens, lado[0])

    texels = []   # (x, y, ponto no mundo, borda 0|1|2, u, v)
    for i, c in enumerate(L):
        M, T = tfs[i]
        for f in faces_de(c):
            W, H = tamanho(f, c["de"], c["ate"])
            x0, y0 = onde[(i, f)]
            grade = {(u, v): np.array(base.mundo(f, u, v, W, H, c["de"], c["ate"]), float) for u in range(W) for v in range(H)}
            cheio = {k: (not c["asa"]) or na_asa(c, p) for k, p in grade.items()}

            def junta(u, v, du, dv):
                """passo para fora da face a partir da borda: cai dentro de outra caixa, então é emenda e não contorno"""
                passo = np.array(base.mundo(f, u + du, v + dv, W, H, c["de"], c["ate"]), float) - grade[(u, v)]
                return dentro(M @ (grade[(u, v)] + passo / (np.linalg.norm(passo) or 1) * 1.1) + T, i, .3)

            for (u, v), pl in grade.items():
                if not cheio[(u, v)]:
                    continue
                p = M @ pl + T
                if dentro(p, i, .05):
                    continue   # face escondida: apareceria pelos furos como risco
                luz, meio = notas(c, i, f, u, v, W, H, grade, cheio, junta)
                # xadrez pela posição na caixa, igual nas duas faces opostas: os furos se alinham e dá para ver através
                a, b = [int(math.floor(pl[k] - c["de"][k])) for k in range(3) if k != EIXO[f]]
                texels.append((x0 + u, y0 + v, p, luz, meio, a, b))

    ys = [t[2][1] for t in texels]
    ymin, ymax = min(ys), max(ys)
    def cor(h, satura=1.0):
        r, g, b = (int(h[k:k + 2], 16) / 255 for k in (0, 2, 4))
        hu, sa, va = colorsys.rgb_to_hsv(r, g, b)
        return tuple(round(n * 255) for n in colorsys.hsv_to_rgb(hu, sa * satura, va)) + (255,)

    sombra, meio_, luz_ = CORES[povo][1:]
    tons = [cor(sombra), cor(meio_, SATURA), cor(luz_, SATURA)]
    quadros = []
    for k, (miolo, borda_cheia, solto) in enumerate(ETAPAS):
        im = Image.new("RGBA", lado)
        vivos = []   # (x, y, nota de luz, nota de meio, no xadrez do miolo)
        for x, y, p, luz, meio, u, v in texels:
            # solta-se de baixo para cima, em pedaços de 3 px: os pés vão primeiro, a cabeça e os ombros por último
            fica = .55 * (p[1] - ymin) / (ymax - ymin) + .45 * ruido(povo, *(int(math.floor(n / 3)) for n in p))
            if fica < solto:
                continue
            if miolo >= .75:
                xadrez = not (u % 2 == 1 and v % 2 == 1)
            elif miolo >= .5:
                xadrez = (u + v) % 2 == 0
            else:
                xadrez = u % 2 == 0 and v % 2 == 0
            linha = (luz or meio) and (borda_cheia or (u + v) % 2 == 0)
            if xadrez or linha:
                vivos.append((x, y, luz, meio, xadrez))
        total = len(vivos)
        for _ in range(4):   # a cota é sobre o que de fato sai: contorno sem tom fora do xadrez não sai
            claros = set(sorted((n for n in range(len(vivos)) if vivos[n][2]), key=lambda n: (-vivos[n][2], n))[:round(COTA_LUZ * total)])
            medios = set(sorted((n for n in range(len(vivos)) if vivos[n][3] and n not in claros), key=lambda n: (-vivos[n][3], n))[:round(COTA_MEIO * total)])
            total = sum(1 for n in range(len(vivos)) if n in claros or n in medios or vivos[n][4])
        for n, (x, y, _, _, xadrez) in enumerate(vivos):
            nivel = 2 if n in claros else 1 if n in medios else 0
            if nivel or xadrez:   # o que só estava de pé por ser contorno e ficou sem tom volta ao xadrez
                im.putpixel((x, y), tons[nivel])
        cx, cy = onde[("cheio",)]
        for dx in range(2):
            for dy in range(2):
                im.putpixel((cx + dx, cy + dy), tons[2 if k < 7 else 1])
        quadros.append(im)

    # ---- geometria: os mesmos ossos, com a pose parada neles
    ossos = []
    for nome, (pai, piv, r) in OSSOS.items():
        b = {"name": nome, "pivot": list(piv), "cubes": []}
        if pai:
            b["parent"] = pai
        if any(r):
            b["rotation"] = r
        ossos.append(b)
    for i, c in enumerate(L):
        uv = {}
        for f in faces_de(c):
            W, H = tamanho(f, c["de"], c["ate"])
            uv[f] = {"uv": list(onde[(i, f)]), "uv_size": [W, H]}
        q = {"origin": [round(v, 3) for v in c["de"]], "size": [round(b - a, 3) for a, b in zip(c["de"], c["ate"])], "uv": uv}
        if c["giro"]:
            q["rotation"], q["pivot"] = c["giro"], c["pivo"]
        next(b for b in ossos if b["name"] == c["osso"])["cubes"].append(q)
    # a sola no chão: desce pivôs e caixas juntos (os giros continuam valendo)
    for b in ossos:
        b["pivot"] = [b["pivot"][0], round(b["pivot"][1] - chao, 3), b["pivot"][2]]
        for q in b["cubes"]:
            q["origin"][1] = round(q["origin"][1] - chao, 3)
            if "pivot" in q:
                q["pivot"] = [q["pivot"][0], round(q["pivot"][1] - chao, 3), q["pivot"][2]]
    cx, cy = onde[("cheio",)]
    for n, (x, y, z, s, _, _) in enumerate(MOTAS):
        face = {"uv": [cx, cy], "uv_size": [2, 2]}
        ossos.append({"name": f"q{n}", "parent": "root", "pivot": [x, y, z],
                      "cubes": [{"origin": [x - s / 2, y - s / 2, z - s / 2], "size": [s, s, s], "uv": {f: face for f in base.FACES}}]})
    geo = {"description": {"identifier": f"geometry.fendas.vulto_{CORES[povo][0]}", "texture_width": lado[0], "texture_height": lado[1],
                           "visible_bounds_width": 4, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1.5, 0]},
           "bones": ossos}
    return geo, quadros


# os quadradinhos que sobem no fim: (x, y, z, lado, nasce em s, velocidade em px/s)
MOTAS = [(-3, 29, 0, 1.5, .17, 34), (4, 26, 1, 1.0, .20, 44), (1, 33, -1, 1.0, .22, 30), (-6, 20, 2, 1.0, .24, 40),
         (6, 18, -1, 1.5, .27, 36), (-2, 17, 3, 1.0, .29, 50), (2, 23, -2, 1.0, .31, 46), (0, 28, 3, 1.5, .25, 28)]


def grava(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, indent=1) + "\n")


def main():
    TEX = RP / "textures/entity/vulto"
    TEX.mkdir(parents=True, exist_ok=True)
    geos, texturas = [], {}
    for povo, (nome, *_) in enumerate(CORES):
        geo, quadros = desenha(povo)
        geos.append(geo)
        for k, q in enumerate(quadros):
            q.save(TEX / f"{nome}_{k}.png")
            grava(TEX / f"{nome}_{k}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"{nome}_{k}", "metalness_emissive_roughness": [0, 90, 255]}})
            texturas[f"{nome}_{k}"] = f"textures/entity/vulto/{nome}_{k}"
    Image.new("RGBA", (64, 64)).save(TEX / "vazio.png")
    texturas["vazio"] = "textures/entity/vulto/vazio"
    grava(RP / "models/entity/fendas_vulto.geo.json", {"format_version": "1.12.0", "minecraft:geometry": geos})

    povo_q = "query.property('fendas:povo')"
    grava(RP / "render_controllers/fendas_vulto.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_vulto": {
        "arrays": {"geometries": {"Array.g": [f"Geometry.{n}" for n, *_ in CORES]},
                   "textures": {"Array.t": [f"Texture.{n}_{k}" if k < QUADROS else "Texture.vazio" for n, *_ in CORES for k in range(QUADROS + 1)]}},
        "geometry": f"Array.g[{povo_q}]",
        "materials": [{"*": "Material.default"}],
        "textures": [f"Array.t[{povo_q} * {QUADROS + 1} + math.min({QUADROS}, math.floor(query.life_time * 20.0))]"],
        # quem esquiva tem a câmera na altura dos olhos (1,62 acima do pé do vulto): 2,4 cobre até ~1,8 bloco de distância no chão
        "part_visibility": [{"*": "query.distance_from_camera > 2.4"}]}}})

    anim = {}
    for n, (x, y, z, s, nasce, vel) in enumerate(MOTAS):
        anim[f"q{n}"] = {"scale": f"query.anim_time > {nasce} ? 1.0 : 0.0",
                         "position": [0, f"math.max(0.0, query.anim_time - {nasce}) * {vel}", 0]}
    grava(RP / "animations/fendas_vulto.animation.json", {"format_version": "1.8.0", "animations": {
        "animation.fendas.vulto": {"loop": True, "animation_length": 10.0, "bones": anim}}})

    grava(RP / "entity/vulto.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "fendas:vulto", "materials": {"default": "entity_emissive_alpha"}, "textures": texturas,
        "geometry": {n: f"geometry.fendas.vulto_{n}" for n, *_ in CORES}, "animations": {"vive": "animation.fendas.vulto"},
        "scripts": {"scale": "0.9375 * query.property('fendas:tam')", "animate": ["vive"]},
        "render_controllers": ["controller.render.fendas_vulto"]}}})

    # povo e altura entram pelo evento de nascimento: com setProperty o 1º quadro sairia na cor padrão
    eventos = {f"fendas:v{p}_{t}": {"set_property": {"fendas:povo": p, "fendas:tam": tam}} for p in range(len(CORES)) for t, tam in enumerate(TAMS)}
    eventos["fendas:some"] = {"add": {"component_groups": ["fendas:some"]}}
    grava(BP / "entities/vulto.json", {"format_version": "1.21.60", "minecraft:entity": {"description": {
        "identifier": "fendas:vulto", "is_spawnable": False, "is_summonable": True, "is_experimental": False, "properties": {
            "fendas:povo": {"type": "int", "range": [0, len(CORES) - 1], "default": 0, "client_sync": True},
            "fendas:tam": {"type": "float", "range": [0.5, 1.5], "default": 1.0, "client_sync": True}}},
        # as mesmas famílias e componentes dos efeitos (gen_vfx): sem colisão, física, alvo nem dano
        "components": {"minecraft:type_family": {"family": ["fendas_vfx", "inanimate"]}, "minecraft:collision_box": {"width": 0.01, "height": 0.01},
                       "minecraft:custom_hit_test": {"hitboxes": [{"width": 0.0, "height": 0.0, "pivot": [0, -60, 0]}]}, "minecraft:health": {"value": 1, "max": 1},
                       "minecraft:physics": {"has_gravity": False, "has_collision": False}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                       "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]}, "minecraft:fire_immune": {},
                       "minecraft:timer": {"looping": False, "time": 1.0, "time_down_event": {"event": "fendas:some"}}},
        "component_groups": {"fendas:some": {"minecraft:instant_despawn": {}}}, "events": eventos}})
    print("gen_vulto:", len(geos), "silhuetas,", QUADROS, "quadros")


if __name__ == "__main__":
    main()
