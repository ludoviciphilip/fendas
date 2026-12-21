"""Vila Ventano, "Postos do Alto Vento" (docs/concept/ref_raw/ventano_village_1.webp).

Observatório de Correntes, seis torres sobre pedestais de rocha, duas pontes e seis adereços.
Porta em z = 0 (x = largura//2); y = 0 é o piso. Só luz fria (lanterna-do-mar, haste do End).
CHESTS/DOORS alimentam a checagem. Rodar: /usr/bin/python3 art/vilas/ventano.py
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, BLOCKS, girar, render, sheet, ROOT
from PIL import Image, ImageChops, ImageDraw

AIR = "minecraft:air"
CHESTS, DOORS = {}, {}  # nome -> posição do baú / (x, z da boca)

ALVA = {"calcite": 22, "diorite": 2, "polished_diorite": 1}  # corpo das torres
BASE = {"tuff_bricks": 5, "stone_bricks": 3, "cracked_stone_bricks": 1, "mossy_stone_bricks": 1}
QUINA = {"stone_bricks": 4, "tuff_bricks": 3, "cracked_stone_bricks": 1}
ROCHA = {"stone": 5, "andesite": 4, "cobblestone": 2, "tuff": 2}
ESCURA = {"tuff": 4, "cobblestone": 2, "stone": 2, "mossy_cobblestone": 1}
COBRE = {"waxed_oxidized_copper": 3, "waxed_oxidized_cut_copper": 3, "waxed_weathered_cut_copper": 1}
LADOS = {"n": (0, -1), "s": (0, 1), "e": (1, 0), "w": (-1, 0)}
DENTRO = {"n": "s", "s": "n", "e": "w", "w": "e"}
HASTE = {"down": 0, "up": 1, "n": 2, "s": 3, "w": 4, "e": 5}  # facing_direction


# ------------------------------------------------------------------ utilidades
def pick(r, pesos):
    return r.choices(list(pesos), list(pesos.values()))[0]


def put(b, r, x, y, z, pesos):
    b.set(x, y, z, pick(r, pesos))


def dentro(b, x, y, z):
    return all(0 <= q < s for q, s in zip((x, y, z), b.size))


def opt(b, x, y, z, block, **st):
    """só se couber e a célula estiver vazia"""
    if dentro(b, x, y, z) and b.get(x, y, z) in (None, AIR):
        b.set(x, y, z, block, **st)


def vazio(b, x0, y0, z0, x1, y1, z1):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                b.set(x, y, z, "air")


def lanterna(b, x, y, z, pendurada=True):
    b.set(x, y, z, "waxed_oxidized_copper_lantern", hanging=pendurada)


def corrente(b, x, y, z, eixo="y"):
    b.set(x, y, z, "iron_chain", pillar_axis=eixo)


def haste(b, x, y, z, lado="up", tipo="waxed_lightning_rod"):
    b.set(x, y, z, tipo, facing_direction=HASTE[lado])


def luz(b, x, y, z, lado="up"):
    b.set(x, y, z, "end_rod", facing_direction=HASTE[lado])


def bau(b, x, y, z, f):
    b.set(x, y, z, "chest", **{"minecraft:cardinal_direction": f})
    CHESTS[b.name] = (x, y, z)


def face(cx, cz, f, u, hw, out=0):
    """célula na face f de um prisma de meia largura hw; u corre pela face, out sai dela"""
    k = hw + out
    return {"n": (cx + u, cz - k), "s": (cx - u, cz + k), "e": (cx + k, cz + u), "w": (cx - k, cz - u)}[f]


def fset(b, cx, cz, f, u, hw, y, block, out=0, **st):
    x, z = face(cx, cz, f, u, hw, out)
    if dentro(b, x, y, z):
        b.set(x, y, z, block, **st)


def fstair(b, cx, cz, f, u, hw, y, block, out=0, top=False, high=None):
    x, z = face(cx, cz, f, u, hw, out)
    if dentro(b, x, y, z):
        b.stair(x, y, z, block, high or DENTRO[f], top)


def ligar(b):
    """cercas, muros e barras: a estrutura não recalcula as conexões sozinha"""
    lados = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
    nao = ("stairs", "slab", "carpet", "lantern", "chain", "end_rod", "lightning_rod", "chest", "trapdoor", "leaves", "short_grass", "fern", "bell")
    for (x, y, z), (n, _) in sorted(b.b.items()):
        props = BLOCKS[n]
        muro = any(k.startswith("wall_connection_type") for k in props)
        cerca = "minecraft:connection_north" in props
        if not (muro or cerca):
            continue
        con = {}
        for nome, (dx, dz) in lados.items():
            m = b.get(x + dx, y, z + dz) or AIR
            ok = m != AIR and not any(k in m for k in nao)
            if cerca:
                con["minecraft:connection_" + nome] = ok
            else:
                con["wall_connection_type_" + nome] = "short" if ok else "none"
        if muro:
            if (b.get(x, y + 1, z) or "").endswith("_wall"):
                con = {k: "tall" if v == "short" else v for k, v in con.items()}
            con["wall_post_bit"] = True
        b.set(x, y, z, n, **con)


def finalizar(b, seed=1):
    """piso sob tudo que está em y=1; conexões"""
    r = random.Random(seed)
    for x, z in sorted({(x, z) for (x, y, z), (n, _) in b.b.items() if y == 1 and n != AIR}):
        if b.get(x, 0, z) in (None, AIR):
            put(b, r, x, 0, z, ROCHA)
    ligar(b)
    return b


# ------------------------------------------------------------------ rocha
def estrato(r, x, y, z):
    faixa = int((y + 1.3 * math.sin(x * .7) + .9 * math.sin(z * .9)) // 2) % 4
    return pick(r, [ROCHA, ESCURA, {"andesite": 3, "stone": 2, "tuff": 1}, ROCHA][faixa])


def coluna(b, r, x, z, h, grama=.5):
    """coluna de rocha de y=0 a y=h; alguns topos viram patamar de grama"""
    verde = r.random() < grama
    for y in range(0, h + 1):
        b.set(x, y, z, estrato(r, x, y, z))
    if verde and h > 0:
        b.set(x, h, z, "grass_block")
        if h > 2:
            b.set(x, h - 1, z, "dirt")
        if r.random() < .55 and h + 1 < b.size[1]:
            opt(b, x, h + 1, z, r.choice(["short_grass", "short_grass", "fern"]))


def pedestal(b, r, cx, cz, hp, rx, rz, nucleo, frente=1):
    """maciço em colunas: cheio até hp no núcleo (x0,z0,x1,z1), escalonado para fora"""
    x0, z0, x1, z1 = nucleo
    w, _, d = b.size
    for x in range(w):
        for z in range(frente, d):
            if x0 <= x <= x1 and z0 <= z <= z1:
                for y in range(hp + 1):
                    b.set(x, y, z, estrato(r, x, y, z))
                continue
            q = abs(x - cx) ** 3 / rx ** 3 + abs(z - cz) ** 3 / rz ** 3 + r.uniform(-.18, .18)
            if q > 1.25:
                continue
            h = int(hp * max(.12, min(1, 1.55 - q * 1.15))) - r.choice([0, 0, 1, 2])
            coluna(b, r, x, z, max(0, min(hp - 1, h)), .6)


def escadaria(b, r, x, z0, hp, livre=3, corrimao=None):
    """escada encostada no maciço subindo em +z, de y=1 até hp"""
    for i in range(hp):
        z, y = z0 + i, 1 + i
        for yy in range(y):
            put(b, r, x, yy, z, BASE)
        b.stair(x, y, z, "stone_brick_stairs" if i % 3 else "tuff_brick_stairs", "s")
        for k in range(1, livre + 1):
            if y + k < b.size[1]:
                b.set(x, y + k, z, "air")
        if corrimao is not None and i % 2 == 1:
            b.set(corrimao, y, z, "tuff_bricks")
            b.set(corrimao, y + 1, z, "spruce_fence")
            for yy in range(y):
                if b.get(corrimao, yy, z) in (None, AIR):
                    put(b, r, corrimao, yy, z, ROCHA)


def ameias(b, r, x0, z0, x1, z1, y, pula=(), apoio=False):
    """parapeito denteado no contorno do retângulo"""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x not in (x0, x1) and z not in (z0, z1):
                continue
            if (x, z) in pula or b.get(x, y, z) not in (None, AIR):
                continue
            if apoio and (b.get(x, y - 1, z) in (None, AIR) or "grass" in b.get(x, y - 1, z) or "fern" in b.get(x, y - 1, z)):
                continue
            if (x + z) % 2 == 0:
                put(b, r, x, y, z, {"stone_bricks": 2, "tuff_bricks": 2, "calcite": 1})
            else:
                b.set(x, y, z, "stone_brick_wall" if (x * 3 + z) % 4 else "tuff_brick_wall")


# ------------------------------------------------------------------ alvenaria
def fuste(b, r, cx, cz, hw, y0, y1, mat=ALVA, rodape=2, oco=True):
    """torre quadrada: quinas de cantaria alternadas, rodapé escuro que se desfaz no branco"""
    for y in range(y0, y1 + 1):
        for x in range(cx - hw, cx + hw + 1):
            for z in range(cz - hw, cz + hw + 1):
                bx, bz = abs(x - cx) == hw, abs(z - cz) == hw
                if bx and bz:
                    put(b, r, x, y, z, QUINA if (y % 2 or y - y0 < 2) else ALVA)
                elif bx or bz:
                    k = y - y0
                    escuro = k < rodape or (k == rodape and r.random() < .5) or r.random() < .025
                    # dentes da cantaria entrando na parede
                    dente = (bx and abs(z - cz) == hw - 1 or bz and abs(x - cx) == hw - 1) and y % 5 == 0
                    put(b, r, x, y, z, BASE if escuro or dente else mat)
                elif oco:
                    b.set(x, y, z, "air")


def laje(b, r, cx, cz, hw, y, mat):
    for x in range(cx - hw, cx + hw + 1):
        for z in range(cz - hw, cz + hw + 1):
            put(b, r, x, y, z, mat)


def cornija(b, cx, cz, hw, y, stair="stone_brick_stairs", passo=1):
    """moldura saliente de escadas invertidas (passo 2 = cachorros)"""
    for f in "nsew":
        for u in range(-hw, hw + 1):
            if (u + hw) % passo == 0:
                fstair(b, cx, cz, f, u, hw, y, stair, out=1, top=True)


def janela(b, cx, cz, f, u, hw, y, alt=2, peitoril=True, verga=True):
    for k in range(alt):
        fset(b, cx, cz, f, u, hw, y + k, "tinted_glass")
    if peitoril:
        fstair(b, cx, cz, f, u, hw, y - 1, "stone_brick_stairs", out=1, top=True)
    if verga:
        x, z = face(cx, cz, f, u, hw, 1)
        if dentro(b, x, y + alt, z):
            b.slab(x, y + alt, z, "dark_oak_slab")


def olho(b, cx, cz, f, hw, y):
    """a lanterna grande do concept: vão no alto com bloco aceso, peitoril e toldo"""
    fset(b, cx, cz, f, 0, hw, y, "sea_lantern")
    fset(b, cx, cz, f, 0, hw, y + 1, "tinted_glass")
    for u in (-1, 0, 1):
        fstair(b, cx, cz, f, u, hw, y - 1, "tuff_brick_stairs", out=1, top=True)
    for u in (-1, 1):
        x, z = face(cx, cz, f, u, hw, 1)
        if dentro(b, x, y, z):
            b.set(x, y, z, "spruce_trapdoor", direction={"n": 0, "s": 1, "w": 2, "e": 3}[f], open_bit=False, upside_down_bit=True)


def telhado(b, r, cx, cz, hw, y, ripa="spruce", beiral="dark_oak", cheio="spruce_planks", ingreme=1):
    """pirâmide de escadas com beiral; devolve o primeiro y livre acima"""
    k = hw + 1
    while k >= 1:
        alt = 1 if k == hw + 1 else ingreme
        for i in range(alt):
            topo = i == alt - 1
            for x in range(cx - k, cx + k + 1):
                for z in range(cz - k, cz + k + 1):
                    borda = max(abs(x - cx), abs(z - cz)) == k
                    if topo != borda and dentro(b, x, y, z):
                        b.set(x, y, z, cheio)
            if topo:
                mad = (beiral if k == hw + 1 else ripa) + "_stairs"
                for f in "nsew":
                    for u in range(-k, k + 1):
                        fstair(b, cx, cz, f, u, k, y, mad)
                for sx in (-1, 1):
                    for sz in (-1, 1):
                        if dentro(b, cx + sx * k, y, cz + sz * k):
                            b.set(cx + sx * k, y, cz + sz * k, (beiral if k == hw + 1 else ripa) + "_planks")
            y += 1
        k -= 1
    b.set(cx, y, cz, beiral + "_planks")
    return y + 1


def cupula(b, r, cx, cz, raios, y):
    """cúpula de cobre oxidado em anéis redondos"""
    for i, R in enumerate(raios):
        prox = raios[i + 1] if i + 1 < len(raios) else -1
        n = int(R) + 1
        for x in range(cx - n, cx + n + 1):
            for z in range(cz - n, cz + n + 1):
                dist = math.hypot(x - cx, z - cz)
                if dist > R or not dentro(b, x, y, z):
                    continue
                if i and dist > prox + .2 and dist > .5:
                    dx, dz = x - cx, z - cz
                    h = ("w" if dx > 0 else "e") if abs(dx) >= abs(dz) else ("n" if dz > 0 else "s")
                    b.stair(x, y, z, "waxed_oxidized_cut_copper_stairs" if (x + z) % 4 else "waxed_weathered_cut_copper_stairs", h)
                elif i == 0:
                    b.set(x, y, z, "waxed_weathered_cut_copper" if dist > R - 1 else "spruce_planks")
                else:
                    put(b, r, x, y, z, COBRE)
        y += 1
    return y


def bandeira(b, x, y, z, comp=5, altura=3, cor=("cyan_wool", "light_blue_wool"), sentido=1):
    """mastro a partir de (x,y,z) e flâmula rasgada ondulando no topo"""
    topo = min(b.size[1] - 1, y + altura - 1)
    for yy in range(y, topo + 1):
        b.set(x, yy, z, "spruce_fence")
    forma = [(1, 0), (2, 0), (2, -1), (3, -1), (3, 0), (4, -1), (5, -1), (5, 0), (6, 0)]
    for i, (dx, dy) in enumerate(forma):
        if dx > comp or not dentro(b, x + dx * sentido, topo + dy, z):
            continue
        b.set(x + dx * sentido, topo + dy, z, cor[1] if i in (2, 6, 8) else cor[0])


def pendao(b, cx, cz, f, hw, y, n=4, cor=("cyan_wool", "light_blue_wool"), u=0):
    """pano pendurado na parede, um bloco saliente, terminando em alçapão"""
    for k in range(n):
        fset(b, cx, cz, f, u, hw, y - k, cor[0] if k % 3 != 1 else cor[1], out=1)
    fset(b, cx, cz, f, u, hw, y + 1, "dark_oak_slab", out=1)
    x, z = face(cx, cz, f, u, hw, 1)
    if dentro(b, x, y - n, z):
        b.set(x, y - n, z, "warped_trapdoor", direction={"n": 2, "s": 3, "w": 0, "e": 1}[f], open_bit=True, upside_down_bit=False)


def sacada(b, cx, cz, hw, y, faces="nsew", madeira="spruce", canto=True):
    """passadiço de madeira em volta: lajes altas, guarda-corpo e mísulas"""
    for f in faces:
        for u in range(-hw - 1, hw + 2):
            x, z = face(cx, cz, f, u, hw, 1)
            if not dentro(b, x, y, z) or (abs(u) == hw + 1 and not canto):
                continue
            b.slab(x, y, z, madeira + "_slab", top=True)
            if y + 1 < b.size[1] and b.get(x, y + 1, z) in (None, AIR):
                b.set(x, y + 1, z, "spruce_fence")
        for u in (-hw, hw, 0):
            x, z = face(cx, cz, f, u, hw, 1)
            if dentro(b, x, y - 1, z) and b.get(x, y - 1, z) in (None, AIR):
                b.stair(x, y - 1, z, "dark_oak_stairs", DENTRO[f], top=True)


def sala(b, r, cx, hp, fachada=BASE):
    """sala do NPC dentro do pedestal + portal com toldo de madeira; boca em (cx, z=0)"""
    DOORS[b.name] = (cx, 0)
    for x in range(cx - 3, cx + 4):  # fachada: cantaria na altura da porta, rocha viva acima
        for y in range(0, hp + 1):
            if y <= 5:
                put(b, r, x, y, 1, QUINA if abs(x - cx) == 3 and y % 2 else BASE if y < 4 or r.random() < .45 else ALVA)
            elif abs(x - cx) < 3 or (y + x) % 3 == 0:
                b.set(x, y, 1, estrato(r, x, y, 1))
            else:
                b.set(x, y, 1, "air")
    b.set(cx, 5, 1, "tinted_glass")
    for x in (cx - 2, cx + 2):
        b.stair(x, 5, 0, "stone_brick_stairs", "s", top=True)
    if hp > 5:
        for x in range(cx - 3, cx + 4):
            if b.get(x, hp, 1) not in (None, AIR) and abs(x - cx) == 2:
                b.set(x, hp, 1, "grass_block")
    for x in range(cx - 3, cx + 4):  # forro, paredes e piso
        for z in range(2, 8):
            if abs(x - cx) == 3 or z == 7:
                for y in range(1, 5):
                    put(b, r, x, y, z, ALVA if y > 1 else BASE)
            put(b, r, x, 0, z, {"spruce_planks": 5, "stripped_spruce_log": 1})
            if abs(x - cx) < 3 and z < 7:
                b.set(x, 5, z, "spruce_planks" if z % 2 else "dark_oak_planks") if hp >= 5 else None
    vazio(b, cx - 2, 1, 2, cx + 2, 4, 6)
    for x in (cx - 2, cx + 2):  # vigas
        for z in (2, 6):
            for y in (1, 2, 3, 4):
                b.set(x, y, z, "stripped_spruce_log", pillar_axis="y")
    b.set(cx, 5, 4, "sea_lantern")
    vazio(b, cx - 1, 1, 0, cx + 1, 2, 1)
    vazio(b, cx, 3, 0, cx, 3, 1)
    b.stair(cx - 1, 3, 1, "tuff_brick_stairs", "w", top=True)
    b.stair(cx + 1, 3, 1, "tuff_brick_stairs", "e", top=True)
    for x in (cx - 1, cx, cx + 1):
        put(b, r, x, 0, 0, {"stone_bricks": 2, "polished_andesite": 2, "tuff_bricks": 1})
        put(b, r, x, 0, 1, {"stone_bricks": 2, "polished_andesite": 2})
    for s in (-1, 1):  # esteios do toldo e lanternas
        put(b, r, cx + s * 2, 0, 0, BASE)
        for y in (1, 2, 3):
            b.set(cx + s * 2, y, 0, "spruce_fence")
        b.set(cx + s * 3, 1, 0, "tuff_brick_wall")
        put(b, r, cx + s * 3, 0, 0, BASE)
        b.set(cx + s * 3, 2, 0, "sea_lantern")
    for x in range(cx - 3, cx + 4):
        if abs(x - cx) == 3:
            b.stair(x, 4, 0, "dark_oak_stairs", "w" if x > cx else "e")
        else:
            b.slab(x, 4, 0, "dark_oak_slab" if abs(x - cx) == 2 else "spruce_slab")


def banco_interno(b, cx, itens):
    for (dx, y, z), (nome, st) in itens.items():
        b.set(cx + dx, y, z, nome, **st)


B_ = lambda f=1: ("barrel", {"facing_direction": f})


def ceu(b, hp, cx):
    """tira o mato que ficou flutuando depois de abrir vãos"""
    for (x, y, z), (n, _) in sorted(b.b.items()):
        if n.endswith(("short_grass", "fern")) and b.get(x, y - 1, z) not in ("minecraft:grass_block",):
            b.set(x, y, z, "air")


# ------------------------------------------------------------------ Observatório de Correntes
def observatorio():
    r = random.Random(7)
    b = Build("ventano_observatorio", 17, 36, 17)
    cx, cz, hp = 8, 10, 6
    pedestal(b, r, cx, cz - 1, hp, 9.2, 8.6, (cx - 5, 5, cx + 5, 15))
    # escadaria frontal de 3 de largura, com pilares de lanterna
    for x in (cx - 1, cx, cx + 1):
        escadaria(b, r, x, 0, hp)
    for s in (-1, 1):
        x = cx + s * 2
        for i in range(hp):
            z, y = i, 1 + i
            for yy in range(y + 1):
                put(b, r, x, yy, z, BASE)
            for yy in range(y + 1, y + 5):
                if yy < b.size[1]:
                    b.set(x, yy, z, "air")
            if i in (0, 3):
                b.set(x, y + 1, z, "stone_brick_wall")
                b.set(x, y + 2, z, "sea_lantern")
                b.slab(x, y + 3, z, "stone_brick_slab")
            elif i % 2:
                b.set(x, y + 1, z, "stone_brick_wall")
    ameias(b, r, cx - 5, 5, cx + 5, 15, hp + 1, pula={(x, 5) for x in range(cx - 2, cx + 3)})
    # ---- torreão 9x9 (porta de guarita) y7..14
    k0, k1 = hp + 1, 12
    fuste(b, r, cx, cz, 4, k0, k1, rodape=1)
    for f in "nsew":  # pilastras salientes nas quinas
        for u in (-4, 4):
            x, z = face(cx, cz, f, u, 4, 1)
            for y in range(k0, k1 - 1):
                if dentro(b, x, y, z):
                    put(b, r, x, y, z, QUINA if y % 2 else ALVA)
            fstair(b, cx, cz, f, u, 4, k1 - 1, "stone_brick_stairs", out=1)
    for f in "nsew":
        for u in (-2, 2):
            janela(b, cx, cz, f, u, 4, k0 + 2, 2)
    vazio(b, cx - 1, k0, cz - 4, cx + 1, k0 + 2, cz - 4)  # portão no alto da escada
    for s, h in ((-1, "w"), (1, "e")):
        b.stair(cx + s, k0 + 2, cz - 4, "tuff_brick_stairs", h, top=True)
    for u in (-2, 2):
        fset(b, cx, cz, "n", u, 4, k0 + 1, "sea_lantern", out=0)
    b.set(cx, k0 + 5, cz - 4, "sea_lantern")
    for u in (-2, -1, 0, 1, 2):
        fstair(b, cx, cz, "n", u, 4, k0 + 3, "dark_oak_stairs", out=1, top=True)
        x, z = face(cx, cz, "n", u, 4, 1)
        b.slab(x, k0 + 4, z, "spruce_slab")
    b.set(cx, k0, cz, "sea_lantern")
    cornija(b, cx, cz, 4, k1, "stone_brick_stairs", passo=2)
    laje(b, r, cx, cz, 4, k1 + 1, ALVA)
    ameias(b, r, cx - 5, cz - 5, cx + 5, cz + 5, k1 + 1)
    for f in "nsew":
        for u in range(-5, 6):
            x, z = face(cx, cz, f, u, 5)
            if dentro(b, x, k1 + 2, z) and (u + 5) % 2 == 0:
                put(b, r, x, k1 + 2, z, {"calcite": 4, "stone_bricks": 1})
    # ---- fuste 7x7 y15..23
    s0, s1 = k1 + 2, 22
    fuste(b, r, cx, cz, 3, s0, s1, rodape=1)
    for f in "nsew":
        for y in range(s0, s0 + 5):  # contraforte central estreito
            if f != "n":
                fset(b, cx, cz, f, 0, 3, y, pick(r, QUINA), out=1)
        janela(b, cx, cz, f, 0, 3, s1 - 3, 3)
        for u in (-2, 2):
            janela(b, cx, cz, f, u, 3, s0 + 3, 1, verga=False)
    pendao(b, cx, cz, "n", 3, s0 + 4, 4, ("cyan_wool", "light_blue_wool"), u=0)
    pendao(b, cx, cz, "e", 3, s1 - 2, 5, ("light_blue_wool", "blue_wool"), u=2)
    cornija(b, cx, cz, 3, s1, "dark_oak_stairs", passo=2)
    # ---- galeria de madeira e braços de cobre com setas
    g = s1 + 1
    laje(b, r, cx, cz, 3, g, {"spruce_planks": 1})
    sacada(b, cx, cz, 3, g, madeira="dark_oak")
    for f in "nsew":
        for u in (-3, 3):
            for y in (g - 2, g - 1):
                fset(b, cx, cz, f, u, 3, y, "dark_oak_fence", out=1)
    for dx, lado in ((-1, "w"), (1, "e")):  # longos braços vermelhos laterais
        for k in range(5, 8):
            b.set(cx + dx * k, g, cz, "waxed_copper" if k < 7 else "waxed_cut_copper")
        haste(b, cx + dx * 8, g, cz, lado)
        haste(b, cx + dx * 7, g + 1, cz, "up")
        b.set(cx + dx * 7, g - 1, cz, "waxed_cut_copper_stairs", weirdo_direction=0 if dx < 0 else 1, upside_down_bit=True)
        haste(b, cx + dx * 7, g - 2, cz, "down")
    for k in range(5, 7):
        b.set(cx, g, cz - k, "waxed_cut_copper")
    haste(b, cx, g, cz - 7, "n")
    # ---- lanternim 5x5
    fuste(b, r, cx, cz, 2, g + 1, g + 3, rodape=0)
    for f in "nsew":
        fset(b, cx, cz, f, 0, 2, g + 1, "sea_lantern")
        fset(b, cx, cz, f, 0, 2, g + 2, "tinted_glass")
        for u in (-1, 1):
            fset(b, cx, cz, f, u, 2, g + 2, "dark_oak_planks")
        for u in (-1, 0, 1):
            fstair(b, cx, cz, f, u, 2, g + 3, "dark_oak_stairs", out=1, top=True)
    y = cupula(b, r, cx, cz, [3.0, 2.2, 1.2], g + 4)  # y28..30
    # ---- cata-vento: mastro, grande X de pás no plano da fachada e travessas com pontas
    hub = 31
    for yy in range(y - 1, 33):
        b.set(cx, yy, cz, "waxed_weathered_copper")
    b.set(cx, hub, cz, "waxed_chiseled_copper")
    for yy in (33, 34):  # seta vermelha no topo
        b.set(cx, yy, cz, "waxed_cut_copper")
    haste(b, cx, 35, cz, "up")
    for dx, lado, alto, baixo in ((-1, "w", "w", "e"), (1, "e", "e", "w")):
        b.set(cx + dx, 33, cz, "waxed_cut_copper_slab", **{"minecraft:vertical_half": "bottom"})
        haste(b, cx + dx, 34, cz, "up") if False else haste(b, cx + dx * 2, 33, cz, lado)
        for dy in (-1, 1):
            b.set(cx + dx, hub, cz, "waxed_weathered_cut_copper")
            x, yy = cx + dx, hub
            for i in range(3):  # braço diagonal fino: pares de escadas
                x += dx
                if dy > 0:
                    b.stair(x, yy, cz, "waxed_weathered_cut_copper_stairs", baixo, top=True)
                    yy += 1
                    b.stair(x, yy, cz, "waxed_weathered_cut_copper_stairs", alto)
                else:
                    b.stair(x, yy, cz, "waxed_weathered_cut_copper_stairs", baixo)
                    yy -= 1
                    b.stair(x, yy, cz, "waxed_weathered_cut_copper_stairs", alto, top=True)
            for k in (1, 2):  # pá: moldura verde
                for py in (yy - 1, yy, yy + 1):
                    if k == 1 and py == yy:
                        b.set(x + dx, py, cz, "waxed_oxidized_copper_grate")
                    elif py < 36:
                        b.set(x + dx * k, py, cz, "waxed_oxidized_copper" if k == 2 else "waxed_oxidized_cut_copper")
            haste(b, x + dx * 3, yy, cz, lado) if 0 <= x + dx * 3 < 17 else None
    for k in range(1, 4):  # travessa em profundidade
        b.set(cx, hub, cz - k, "waxed_weathered_cut_copper")
        b.set(cx, hub, cz + k, "waxed_weathered_cut_copper")
    haste(b, cx, hub, cz - 4, "n")
    haste(b, cx, hub, cz + 4, "s")
    # ---- torrinhas laterais com telhado de madeira e passarela em arco
    for s, topo, cor in ((-1, 17, ("cyan_wool", "light_blue_wool")), (1, 14, ("light_blue_wool", "cyan_wool"))):
        tx, tz = cx + s * 6, 14
        for x in range(tx - 1, tx + 2):
            for z in range(tz - 1, tz + 2):
                for yy in range(0, hp + 1):
                    b.set(x, yy, z, estrato(r, x, yy, z))
        fuste(b, r, tx, tz, 1, hp + 1, topo, rodape=2, oco=False)
        b.set(tx, topo - 2, tz - 1, "sea_lantern")
        janela(b, tx, tz, "n", 0, 1, topo - 6, 2, verga=False)
        cornija(b, tx, tz, 1, topo, "stone_brick_stairs")
        yy = telhado(b, r, tx, tz, 1, topo + 1)
        bandeira(b, tx, yy, tz, 2, 4, cor, -s)
        for k in range(4, 6):  # passarela coberta até o torreão
            x = cx + s * k
            for z in (tz,):
                opt(b, x, 15, z, "spruce_planks")
                opt(b, x, 16, z, "spruce_fence")
                opt(b, x, 14, z, "dark_oak_stairs", weirdo_direction=1 if k == 4 else 0, upside_down_bit=True)
    ceu(b, hp, cx)
    return finalizar(b, 7)


# ------------------------------------------------------------------ torres
def base_torre(name, seed, hp, escada_lado, grama_extra=True, h=24):
    r = random.Random(seed)
    b = Build(name, 13, h, 13)
    cx = 6
    pedestal(b, r, cx, 6, hp, 5.7, 6.0, (cx - 3, 2, cx + 3, 10))
    for s_ in (-1, 1):  # flancos do núcleo em alturas quebradas
        x = cx + s_ * 4
        for z in range(2, 11):
            coluna(b, r, x, z, hp if s_ == escada_lado and z >= hp + 1 else max(1, hp - (3 if z < 4 else r.choice([0, 0, 1, 2]))), .5)
    sala(b, r, cx, hp)
    if escada_lado:
        x = cx + escada_lado * 5
        escadaria(b, r, x, 2, hp, corrimao=x + escada_lado)
        for z in (2 + hp, 3 + hp):
            if z < 13:
                for y in range(hp + 1):
                    put(b, r, x, y, z, ROCHA)
                for y in range(hp + 1, hp + 4):
                    b.set(x, y, z, "air")
    pula = {(cx + escada_lado * 4, z) for z in range(hp + 1, hp + 4)}
    ameias(b, r, cx - 4, 1, cx + 4, 10, hp + 1, pula, apoio=True)
    return r, b, cx


def porta_terraco(b, cx, tz, hw, y):
    vazio(b, cx, y, tz - hw, cx, y + 1, tz - hw)
    b.slab(cx, y + 2, tz - hw - 1, "dark_oak_slab")


def torre_mercador():
    """torre do olho com telhado de madeira e anexo de ameias; toldo de mercador"""
    hp = 5
    r, b, cx = base_torre("ventano_torre_mercador", 21, hp, -1)
    tx, tz = 5, 7
    fuste(b, r, tx, tz, 2, hp + 1, 16)
    porta_terraco(b, tx, tz, 2, hp + 1)
    for f in "nsew":
        olho(b, tx, tz, f, 2, 14)
        janela(b, tx, tz, f, 0, 2, 10, 2, verga=f != "n")
    cornija(b, tx, tz, 2, 16, "dark_oak_stairs", passo=2)
    y = telhado(b, r, tx, tz, 2, 17)
    bandeira(b, tx, y, tz, 5, 3, ("cyan_wool", "light_blue_wool"))
    # anexo mais baixo com ameias (o corpo largo atrás da torre no concept)
    for x in range(8, 11):
        for z in range(6, 11):
            for yy in range(hp + 1, 12):
                if x in (10,) or z in (6, 10):
                    put(b, r, x, yy, z, ALVA if yy > hp + 1 else BASE)
                else:
                    b.set(x, yy, z, "air")
            b.set(x, 12, z, "spruce_planks")
    for z in (7, 9):
        b.set(10, 8, z, "tinted_glass")
    b.set(9, 9, 6, "tinted_glass")
    ameias(b, r, 8, 6, 10, 10, 13)
    # tenda: mastros e pano listrado no terraço
    for x, z in ((8, 2), (10, 2), (8, 4), (10, 4)):
        for yy in (hp + 1, hp + 2):
            b.set(x, yy, z, "spruce_fence")
    for x in range(8, 11):
        for z in range(1, 6):
            b.set(x, hp + 3 + (1 if 2 <= z <= 4 else 0), z, "light_blue_wool" if x % 2 else "cyan_wool")
        b.set(x, hp + 3, 2, "light_blue_wool" if x % 2 else "cyan_wool")
        b.set(x, hp + 3, 4, "light_blue_wool" if x % 2 else "cyan_wool")
    b.set(9, hp + 1, 3, "barrel", facing_direction=1)
    corrente(b, 9, hp + 3, 3)
    pendao(b, tx, tz, "w", 2, 13, 4)
    # loja
    b.set(cx - 2, 1, 3, "barrel", facing_direction=1)
    b.set(cx - 2, 1, 4, "composter", composter_fill_level=5)
    b.set(cx - 2, 1, 5, "barrel", facing_direction=1)
    b.set(cx - 2, 2, 5, "barrel", facing_direction=4)
    b.set(cx + 2, 1, 3, "spruce_slab", **{"minecraft:vertical_half": "top"})
    b.set(cx + 2, 1, 4, "spruce_slab", **{"minecraft:vertical_half": "top"})
    bau(b, cx + 1, 1, 6, "north")
    b.set(cx - 1, 1, 6, "barrel", facing_direction=2)
    for x in (cx - 1, cx, cx + 1):
        for z in (3, 4):
            b.set(x, 1, z, "cyan_carpet" if x == cx else "light_gray_carpet")
    ceu(b, hp, cx)
    return finalizar(b, 21)


def torre_mestre():
    """cúpula de cobre oxidado sobre torre oitavada com sacada em anel"""
    hp = 7
    r, b, cx = base_torre("ventano_torre_mestre", 31, hp, 1)
    tx, tz = 6, 7
    fuste(b, r, tx, tz, 3, hp + 1, 14)
    for sx in (-1, 1):  # quinas chanfradas: oitavado
        for sz in (-1, 1):
            for y in range(hp + 1, 15):
                b.set(tx + sx * 3, y, tz + sz * 3, "air")
                put(b, r, tx + sx * 2, y, tz + sz * 2, QUINA)
    porta_terraco(b, tx, tz, 3, hp + 1)
    for f in "nsew":
        for u in (-1, 1):
            janela(b, tx, tz, f, u, 3, 10, 2, verga=False)
    laje(b, r, tx, tz, 2, 14, {"spruce_planks": 1})
    sacada(b, tx, tz, 3, 14, canto=False)
    fuste(b, r, tx, tz, 2, 15, 17, rodape=0)
    for f in "nsew":
        for u in (-1, 0, 1):
            fset(b, tx, tz, f, u, 2, 16, "tinted_glass")
        fset(b, tx, tz, f, 0, 2, 16, "sea_lantern")
    cornija(b, tx, tz, 2, 17, "stone_brick_stairs")
    y = cupula(b, r, tx, tz, [3.7, 3.0, 2.3, 1.2], 18)
    b.set(tx, y, tz, "waxed_copper")
    haste(b, tx, y + 1, tz)
    for dx, lado in ((-1, "w"), (1, "e")):
        haste(b, tx + dx, y, tz, lado)
    pendao(b, tx, tz, "n", 3, 12, 3, ("cyan_wool", "light_blue_wool"))
    # sala do mestre: estantes e púlpito
    for x in (cx - 1, cx, cx + 1):
        b.set(x, 1, 6, "bookshelf")
        b.set(x, 2, 6, "bookshelf")
    b.set(cx - 2, 1, 4, "lectern", **{"minecraft:cardinal_direction": "east"})
    b.set(cx - 2, 1, 3, "bookshelf")
    b.set(cx + 2, 1, 3, "bookshelf")
    bau(b, cx + 2, 1, 5, "west")
    for x in (cx - 1, cx, cx + 1):
        for z in (3, 4, 5):
            b.set(x, 1, z, "light_blue_carpet" if (x + z) % 2 else "white_carpet")
    ceu(b, hp, cx)
    return finalizar(b, 31)


def torre_missoes():
    """campanário aberto com sino, sob telhado de madeira"""
    hp = 5
    r, b, cx = base_torre("ventano_torre_missoes", 41, hp, 1)
    tx, tz = 6, 8
    fuste(b, r, tx, tz, 2, hp + 1, 14)
    porta_terraco(b, tx, tz, 2, hp + 1)
    for f in "nsew":
        janela(b, tx, tz, f, 0, 2, 9, 2)
        janela(b, tx, tz, f, 0, 2, 12, 1, peitoril=False)
    cornija(b, tx, tz, 2, 14, "stone_brick_stairs")
    laje(b, r, tx, tz, 2, 15, {"spruce_planks": 1})
    for f in "nsew":  # guarda-corpo saliente
        for u in range(-3, 4):
            x, z = face(tx, tz, f, u, 3)
            if not dentro(b, x, 15, z):
                continue
            b.slab(x, 15, z, "spruce_slab", top=True)
            if abs(u) < 3:
                opt(b, x, 16, z, "spruce_fence")
    for sx in (-1, 1):
        for sz in (-1, 1):
            for y in (16, 17, 18):
                put(b, r, tx + sx * 2, y, tz + sz * 2, ALVA)
            b.set(tx + sx * 2, 18, tz + sz * 2, "chiseled_tuff_bricks")
    for f in "nsew":  # arcos do campanário
        for u, s in ((-1, -1), (1, 1)):
            alto = {"n": ("w", "e"), "s": ("e", "w"), "e": ("n", "s"), "w": ("s", "n")}[f][s > 0]
            fstair(b, tx, tz, f, u, 2, 18, "stone_brick_stairs", top=True, high=alto)
        fset(b, tx, tz, f, 0, 2, 18, "tuff_bricks")
    for x in range(tx - 2, tx + 3):
        b.set(x, 18, tz, "dark_oak_log", pillar_axis="x")
    b.set(tx, 17, tz, "bell", attachment="hanging", direction=0, toggle_bit=False)
    luz(b, tx, 16, tz)
    y = telhado(b, r, tx, tz, 2, 19)
    for yy in range(y, min(24, y + 1)):
        haste(b, tx, yy, tz)
    bandeira(b, tx - 2, 20, tz - 3 + 0, 0, 1) if False else None
    pendao(b, tx, tz, "n", 2, 13, 4, ("light_blue_wool", "cyan_wool"), u=-1)
    # mural de avisos e vela de vento no terraço
    for yy in range(hp + 1, hp + 8):
        b.set(2, yy, 4, "stripped_spruce_log", pillar_axis="y")
    for i, n in enumerate((3, 3, 2, 2, 1)):
        for k in range(1, n + 1):
            b.set(2 - min(k, 2), hp + 7 - i, 4 + (k - 1) // 2 * 0, "white_wool" if k < n else "light_blue_wool")
    b.set(cx - 2, 1, 6, "cartography_table")
    b.set(cx - 1, 1, 6, "barrel", facing_direction=1)
    b.set(cx + 2, 1, 4, "loom", direction=1)
    bau(b, cx + 1, 1, 6, "north")
    b.set(cx - 2, 1, 4, "lectern", **{"minecraft:cardinal_direction": "east"})
    for x in (cx - 1, cx, cx + 1):
        for z in (3, 4, 5):
            b.set(x, 1, z, "light_blue_carpet" if x == cx else "cyan_carpet")
    ceu(b, hp, cx)
    return finalizar(b, 41)


def torre_guarda():
    """forte: corpo largo com ameias e torre de vigia no canto, como o bloco da direita do concept"""
    hp = 5
    r, b, cx = base_torre("ventano_torre_guarda", 51, hp, -1)
    # corpo
    for y in range(hp + 1, 10):
        for x in range(3, 11):
            for z in range(5, 11):
                if x in (3, 10) or z in (5, 10):
                    put(b, r, x, y, z, QUINA if x in (3, 10) and z in (5, 10) else (BASE if y < hp + 3 else ALVA))
                else:
                    b.set(x, y, z, "air")
    for x in range(3, 11):
        for z in range(5, 11):
            b.set(x, 10, z, "spruce_planks")
    ameias(b, r, 3, 4, 10, 11, 11)
    for x in range(3, 11):
        for z, h in ((4, "s"), (11, "n")):
            b.stair(x, 10, z, "stone_brick_stairs", h, top=True)
    vazio(b, 5, hp + 1, 5, 5, hp + 2, 5)
    for x in (4, 5, 6):
        b.stair(x, hp + 3, 4, "spruce_stairs", "s")
    for x in (7, 8):
        b.set(x, 8, 5, "tinted_glass")
    for z in (7, 9):
        b.set(3, 8, z, "tinted_glass")
        b.set(10, 9, z, "tinted_glass")
    # torre de vigia
    tx, tz = 8, 7
    fuste(b, r, tx, tz, 2, hp + 1, 17)
    vazio(b, tx - 2, hp + 1, tz, tx - 2, hp + 2, tz)
    for f in "nsew":
        olho(b, tx, tz, f, 2, 15)
    janela(b, tx, tz, "n", 0, 2, 11, 2)
    janela(b, tx, tz, "e", 0, 2, 11, 2)
    cornija(b, tx, tz, 2, 17, "dark_oak_stairs", passo=2)
    y = telhado(b, r, tx, tz, 2, 18)
    bandeira(b, tx, y, tz, 4, 2, ("light_blue_wool", "cyan_wool"), -1)
    pendao(b, 6, 7, "n", 2, 8, 2, ("blue_wool", "cyan_wool"), u=-2)
    # arsenal
    b.set(cx - 2, 1, 3, "grindstone", attachment="standing", direction=0)
    b.set(cx - 2, 1, 5, "smithing_table")
    for x in (cx - 1, cx):
        b.set(x, 1, 6, "spruce_fence")
        b.set(x, 2, 6, "waxed_lightning_rod", facing_direction=1)
    bau(b, cx + 2, 1, 5, "west")
    b.set(cx + 2, 1, 3, "barrel", facing_direction=1)
    b.set(cx + 2, 1, 4, "barrel", facing_direction=1)
    for x in (cx - 1, cx, cx + 1):
        for z in (3, 4):
            b.set(x, 1, z, "blue_carpet")
    ceu(b, hp, cx)
    return finalizar(b, 51)


def torre_morador1():
    """agulha: a mais esguia, pedestal alto, flecha de cobre"""
    hp = 7
    r, b, cx = base_torre("ventano_torre_morador1", 61, hp, -1)
    tx, tz = 6, 7
    fuste(b, r, tx, tz, 2, hp + 1, 17)
    porta_terraco(b, tx, tz, 2, hp + 1)
    for f in "nsew":
        janela(b, tx, tz, f, 0, 2, 14, 2, peitoril=False)
        for u in (-2, 2):  # pilaretes salientes
            fset(b, tx, tz, f, u, 2, 16, "stone_brick_wall", out=1)
            fstair(b, tx, tz, f, u, 2, 15, "stone_brick_stairs", out=1, top=True)
        fset(b, tx, tz, f, 0, 2, 17, "sea_lantern")
    cornija(b, tx, tz, 2, 17, "stone_brick_stairs")
    y = 18
    for k, alt in ((2, 2), (1, 2)):
        for i in range(alt):
            topo = i == alt - 1
            for x in range(tx - k, tx + k + 1):
                for z in range(tz - k, tz + k + 1):
                    borda = max(abs(x - tx), abs(z - tz)) == k
                    if topo != borda:
                        put(b, r, x, y, z, COBRE)
            if topo:
                for f in "nsew":
                    for u in range(-k, k + 1):
                        fstair(b, tx, tz, f, u, k, y, "waxed_oxidized_cut_copper_stairs" if k > 1 else "waxed_weathered_cut_copper_stairs")
                for sx in (-1, 1):
                    for sz in (-1, 1):
                        b.set(tx + sx * k, y, tz + sz * k, "waxed_oxidized_cut_copper")
            y += 1
    b.set(tx, y, tz, "waxed_copper")
    haste(b, tx, y + 1, tz)
    b.set(tx - 1, y, tz, "waxed_copper_bars")
    b.set(tx - 2, y, tz, "waxed_copper_bars")
    sacada(b, tx, tz, 2, 12, faces="ne", canto=True)
    pendao(b, tx, tz, "w", 2, 16, 6)
    # casa
    b.set(cx - 2, 1, 5, "crafting_table")
    b.set(cx - 2, 1, 3, "barrel", facing_direction=1)
    for z in (4, 5):
        b.set(cx + 2, 1, z, "white_wool" if z == 4 else "cyan_wool")
    bau(b, cx + 1, 1, 6, "north")
    b.set(cx - 1, 1, 6, "cauldron", cauldron_liquid="water", fill_level=0)
    for x in (cx - 1, cx, cx + 1):
        for z in (3, 4):
            b.set(x, 1, z, "light_gray_carpet")
    ceu(b, hp, cx)
    return finalizar(b, 61)


def torre_morador2():
    """torre baixa de telhado largo com vela de vento e varanda coberta"""
    hp = 6
    r, b, cx = base_torre("ventano_torre_morador2", 71, hp, 1)
    tx, tz = 5, 7
    fuste(b, r, tx, tz, 3, hp + 1, 12, rodape=1)
    porta_terraco(b, tx, tz, 3, hp + 1)
    for f in "nsew":
        for u in (-1, 1):
            janela(b, tx, tz, f, u, 3, 9, 2, verga=False)
    cornija(b, tx, tz, 3, 12, "dark_oak_stairs", passo=2)
    y = telhado(b, r, tx, tz, 3, 13)
    # lucarna com o olho
    for x in (tx - 1, tx, tx + 1):
        for yy in (14, 15):
            put(b, r, x, yy, tz - 3, ALVA)
        b.stair(x, 16, tz - 3, "dark_oak_stairs", "e" if x < tx else "w" if x > tx else "s")
    b.set(tx, 15, tz - 3, "sea_lantern")
    bandeira(b, tx, y, tz, 4, 3, ("cyan_wool", "light_blue_wool"))
    # vela triangular num mastro
    for yy in range(hp + 1, 22):
        b.set(10, yy, 4, "stripped_spruce_log", pillar_axis="y")
    for i, n in enumerate((1, 1, 2, 2, 2, 2)):
        for k in range(1, n + 1):
            b.set(10 + k, 20 - i, 4, "white_wool" if (i + k) % 3 else "light_blue_wool")
    b.set(10, 22, 4, "waxed_lightning_rod", facing_direction=1)
    # casa
    b.set(cx - 2, 1, 3, "barrel", facing_direction=1)
    b.set(cx - 2, 1, 5, "loom", direction=3)
    b.set(cx - 2, 2, 3, "flower_pot")
    for z, m in ((4, "white_wool"), (5, "light_blue_wool")):
        b.set(cx + 2, 1, z, m)
    bau(b, cx - 1, 1, 6, "north")
    b.set(cx + 1, 1, 6, "crafting_table")
    for x in (cx - 1, cx, cx + 1):
        for z in (3, 4, 5):
            b.set(x, 1, z, "cyan_carpet" if z == 4 else "white_carpet")
    ceu(b, hp, cx)
    return finalizar(b, 71)


# ------------------------------------------------------------------ pontes
def pilar(b, r, x0, x1, topo, z0=1, z1=5):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            quina = x in (x0, x1) and z in (z0, z1)
            h = topo - (r.choice([1, 2, 3]) if quina else 0)
            for y in range(h + 1):
                b.set(x, y, z, estrato(r, x, y, z) if y < topo - 3 else pick(r, BASE))
            if quina and r.random() < .7:
                b.set(x, h, z, "grass_block")
                opt(b, x, h + 1, z, "short_grass")


def lanterna_gaiola(b, x, y, z, elos):
    """gaiola pendurada: corrente, tampa, lanterna-do-mar e fundo"""
    for k in range(elos):
        corrente(b, x, y - k, z)
    yy = y - elos
    b.slab(x, yy, z, "dark_oak_slab", top=False)
    b.set(x, yy - 1, z, "sea_lantern")
    b.set(x, yy - 2, z, "spruce_trapdoor", direction=0, open_bit=False, upside_down_bit=True)


def ponte(name, seed, deck, arco):
    r = random.Random(seed)
    b = Build(name, 15, 14, 7)
    pilar(b, r, 0, 2, deck)
    pilar(b, r, 12, 14, deck - 1)
    for x in range(1, 14):  # tabuado
        yd = deck - (1 if x >= 10 else 0)
        for z in (2, 3, 4):
            if x <= 2 or x >= 12:
                b.set(x, yd, z, "spruce_planks")
            elif z == 3 and x % 3 == 0:
                b.set(x, yd, z, "stripped_spruce_log", pillar_axis="z")
            else:
                put(b, r, x, yd, z, {"spruce_planks": 4, "dark_oak_planks": 1})
        for z in (1, 5):
            b.set(x, yd, z, "stripped_dark_oak_log", pillar_axis="x")
            b.set(x, yd + 1, z, "dark_oak_fence")
            if x % 3 == 1:
                b.set(x, yd + 2, z, "spruce_trapdoor", direction=0, open_bit=False, upside_down_bit=False)
    b.set(9, deck, 1, "stripped_dark_oak_log", pillar_axis="x")
    b.set(9, deck, 5, "stripped_dark_oak_log", pillar_axis="x")
    for z in (1, 5):  # mísulas em arco sob o tabuado
        if arco:
            for i in range(4):
                for x, alto, s in ((3 + i, "e", 0), (11 - i, "w", 1)):
                    y = deck - 4 + i - s
                    b.stair(x, y, z, "dark_oak_stairs", "w" if alto == "e" else "e", top=True)
                    for yy in range(y + 1, deck - s):
                        if b.get(x, yy, z) in (None, AIR):
                            b.set(x, yy, z, "spruce_fence" if i % 2 == 0 else "dark_oak_planks")
            for x in (7,):
                opt(b, x, deck - 1, z, "dark_oak_planks")
        else:
            for x, alto, yd in ((3, "w", deck), (11, "e", deck - 1)):
                b.stair(x, yd - 1, z, "dark_oak_stairs", alto, top=True)
                b.stair(x, yd - 2, z, "dark_oak_stairs", alto, top=True) if False else None
    # postes altos e correntes em catenária
    for x, yd in ((1, deck), (13, deck - 1)):
        for z in (1, 5):
            for y in range(yd + 1, yd + 5):
                b.set(x, y, z, "stripped_spruce_log", pillar_axis="y")
            b.slab(x, yd + 4, z, "dark_oak_slab")
    perfil = [4, 4, 3, 3, 2, 2, 2, 2, 2, 3, 3]
    for z in (1, 5):
        ant = perfil[0]
        for i, h in enumerate(perfil):
            x = 2 + i
            yd = deck - (1 if x >= 10 else 0)
            y = min(13, yd + h)
            prev = y if not i else prev
            corrente(b, x, y, z, "x")
            if i and y != prev:
                for yy in range(min(y, prev), max(y, prev) + 1):
                    if b.get(x, yy, z) in (None, AIR):
                        corrente(b, x, yy, z, "y")
            prev = y
            if x in (5, 9):
                for yy in range(yd + 2, y):
                    opt(b, x, yy, z, "iron_chain", pillar_axis="y")
    lanterna_gaiola(b, 6 if arco else 7, deck - 1, 3, 2 if arco else 3)
    for s, x in ((1, 1), (-1, 13)):
        b.set(x, deck - 3, 0, "sea_lantern")
        b.slab(x, deck - 2, 0, "stone_brick_slab")
        b.stair(x, deck - 4, 0, "stone_brick_stairs", "s", top=True)
    for x, z in ((3, 2), (3, 4), (11, 2), (11, 4), (3, 1), (11, 5)):
        coluna(b, r, x, z, r.randint(0, 1), .7)
    return finalizar(b, seed)


def ponte_arco():
    return ponte("ventano_ponte_arco", 81, 9, True)


def ponte_correntes():
    return ponte("ventano_ponte_correntes", 82, 7, False)


# ------------------------------------------------------------------ adereços
def rocha_base(b, r, cx, cz, raio, h):
    w, _, d = b.size
    for x in range(w):
        for z in range(d):
            q = math.hypot(x - cx, z - cz) + r.uniform(-.6, .6)
            if q <= raio:
                coluna(b, r, x, z, max(0, min(h, int(h * (1.5 - q / raio)) - r.choice([0, 0, 1]))), .55)


def sino_vento():
    r = random.Random(91)
    b = Build("ventano_sino_vento", 9, 10, 5)
    rocha_base(b, r, 4, 2, 4.2, 1)
    for x in (1, 7):
        for y in range(0, 8):
            if y < 3:
                put(b, r, x, y, 2, BASE)
            else:
                b.set(x, y, 2, "stripped_spruce_log", pillar_axis="y")
        b.stair(x, 1, 1, "stone_brick_stairs", "s")
        b.stair(x, 1, 3, "stone_brick_stairs", "n")
    for x in range(0, 9):
        b.set(x, 8, 2, "dark_oak_log", pillar_axis="x")
        if x in (0, 8):
            b.stair(x, 9, 2, "dark_oak_stairs", "w" if x == 0 else "e")
        else:
            b.slab(x, 9, 2, "waxed_oxidized_cut_copper_slab")
    for x, n in ((2, 1), (3, 3), (5, 2), (6, 1)):
        for k in range(n):
            b.set(x, 7 - k, 2, "waxed_copper_chain", pillar_axis="y")
        b.set(x, 7 - n, 2, "waxed_copper_lantern" if x != 5 else "waxed_oxidized_copper_lantern", hanging=True)
    b.set(4, 7, 2, "bell", attachment="hanging", direction=0, toggle_bit=False)
    b.stair(2, 7, 1, "spruce_stairs", "s", top=True)
    b.stair(6, 7, 1, "spruce_stairs", "s", top=True)
    return finalizar(b, 91)


def moinho():
    r = random.Random(92)
    b = Build("ventano_moinho", 9, 12, 7)
    rocha_base(b, r, 4, 4, 3.6, 2)
    for x in range(3, 6):
        for z in range(3, 6):
            for y in range(0, 7):
                put(b, r, x, y, z, BASE if y < 3 else ALVA)
    b.set(4, 4, 3, "tinted_glass")
    telhado(b, r, 4, 4, 1, 7)
    hy = 6
    b.set(4, hy, 2, "stripped_dark_oak_log", pillar_axis="z")
    b.set(4, hy, 1, "stripped_dark_oak_log", pillar_axis="z")
    for dx, dy in ((1, 1), (-1, -1), (-1, 1), (1, -1)):  # quatro pás em X com pano
        x, y = 4, hy
        for i in range(3):
            x += dx
            b.set(x, y, 1, "dark_oak_fence")
            y += dy
            b.set(x, y, 1, "dark_oak_fence")
            if i:
                opt(b, x - dx, y, 1, "white_wool" if i == 1 else "light_blue_wool")
    b.set(4, hy, 0, "waxed_lightning_rod", facing_direction=2)
    return finalizar(b, 92)


def totem_penas():
    r = random.Random(93)
    b = Build("ventano_totem_penas", 7, 12, 5)
    rocha_base(b, r, 3, 2, 3.2, 2)
    for y in range(0, 10):
        b.set(3, y, 2, "tuff_bricks" if y < 3 else "stripped_spruce_log" if y % 3 else "chiseled_tuff_bricks", **({"pillar_axis": "y"} if y >= 3 and y % 3 else {}))
    for y, n, cor in ((5, 2, "cyan_wool"), (8, 3, "white_wool")):
        for s in (-1, 1):
            for k in range(1, n + 1):
                b.set(3 + s * k, y, 2, "stripped_dark_oak_log", pillar_axis="x")
            b.set(3 + s * n, y - 1, 2, cor)
            b.set(3 + s * n, y - 2, 2, "pale_oak_fence")
            b.set(3 + s * (n - 1), y - 1, 2, "pale_oak_fence")
            b.stair(3 + s * n, y + 1, 2, "pale_oak_stairs", "e" if s > 0 else "w")
    b.set(3, 10, 2, "waxed_oxidized_copper")
    haste(b, 3, 11, 2)
    b.stair(2, 10, 2, "waxed_oxidized_cut_copper_stairs", "e")
    b.stair(4, 10, 2, "waxed_oxidized_cut_copper_stairs", "w")
    b.set(3, 9, 1, "sea_lantern")
    return finalizar(b, 93)


def harpa():
    r = random.Random(94)
    b = Build("ventano_harpa", 9, 10, 5)
    for x in range(9):
        for z in (1, 2, 3):
            put(b, r, x, 0, z, BASE)
    for x in range(1, 8):
        put(b, r, x, 1, 2, BASE)
        if x in (1, 7):
            b.slab(x, 1, 1, "tuff_brick_slab")
            b.slab(x, 1, 3, "tuff_brick_slab")
    topos = {1: 9, 2: 8, 3: 8, 4: 7, 5: 6, 6: 5, 7: 5}
    for y in range(2, 10):
        b.set(1, y, 2, "waxed_weathered_cut_copper")
    for y in range(2, 6):
        b.set(7, y, 2, "waxed_weathered_cut_copper")
    ant = 9
    for x in range(2, 7):
        t = topos[x]
        for y in range(t, ant + 1):
            b.set(x, y, 2, "waxed_oxidized_cut_copper")
        ant = t
        for y in range(2, t):
            b.set(x, y, 2, "waxed_copper_chain", pillar_axis="y")
    haste(b, 7, 6, 2)
    b.set(0, 9, 2, "waxed_cut_copper_stairs", weirdo_direction=0, upside_down_bit=False)
    luz(b, 0, 2, 2)
    b.set(0, 1, 2, "stone_bricks")
    luz(b, 8, 2, 2)
    b.set(8, 1, 2, "stone_bricks")
    return finalizar(b, 94)


def rochedo():
    r = random.Random(95)
    b = Build("ventano_rochedo", 9, 12, 9)
    rocha_base(b, r, 4, 4, 4.3, 5)
    for x, z, h in ((4, 5, 9), (5, 5, 7), (3, 4, 6)):
        coluna(b, r, x, z, h, 0)
    b.set(4, 10, 5, "cobblestone_wall")
    haste(b, 4, 11, 5)
    return finalizar(b, 95)


def lampiao():
    r = random.Random(96)
    b = Build("ventano_lampiao", 5, 9, 3)
    for x in range(1, 4):
        for z in range(3):
            put(b, r, x, 0, z, BASE)
    put(b, r, 1, 1, 1, BASE)
    for y in range(2, 8):
        b.set(1, y, 1, "spruce_fence")
    for x in (1, 2, 3):
        b.set(x, 8, 1, "dark_oak_log", pillar_axis="x")
    b.stair(2, 7, 1, "dark_oak_stairs", "w", top=True)
    lanterna_gaiola(b, 3, 7, 1, 2)
    b.set(0, 6, 1, "light_blue_wool")
    b.set(0, 7, 1, "cyan_wool")
    b.set(0, 8, 1, "cyan_wool")
    b.set(1, 8, 1, "dark_oak_log", pillar_axis="x")
    return finalizar(b, 96)


TORRES = [torre_mercador, torre_mestre, torre_missoes, torre_guarda, torre_morador1, torre_morador2]
TUDO = [observatorio] + TORRES + [ponte_arco, ponte_correntes, sino_vento, moinho, totem_penas, harpa, rochedo, lampiao]


# ------------------------------------------------------------------ layout
# +x = esquerda da imagem, -z = primeiro plano. facing: 0 norte(-z), 1 oeste(-x), 2 sul(+z), 3 leste(+x)
P = "ventano_"
PREDIOS = [("observatorio", 0, 8, 0), ("torre_guarda", 21, -4, 0), ("torre_mestre", 20, 14, 0),
           ("torre_mercador", -21, -4, 0), ("torre_missoes", -20, 14, 0), ("torre_morador1", 9, 29, 0),
           ("torre_morador2", -9, 29, 0)]
ADERECOS = [("ponte_arco", 14, -19, 0), ("ponte_correntes", -14, -19, 0), ("sino_vento", -17, -30, 0),
            ("moinho", 34, 5, 0), ("totem_penas", 33, -8, 0), ("harpa", -34, 5, 0), ("rochedo", 28, -19, 0),
            ("rochedo", -28, -19, 1), ("lampiao", 6, -8, 0), ("lampiao", -6, -8, 2),
            ("totem_penas", -33, -8, 0), ("lampiao", 18, -29, 0)]
SOLO = {"tuff": 34, "stone": 24, "andesite": 14, "cobbled_deepslate": 12, "grass_block": 10, "coarse_dirt": 6}
CAMINHOS = [((0, -36), (0, -10), "stone_bricks"), ((0, -10), (0, -2), "polished_andesite"),
            ((0, -10), (-10, -11), "spruce_planks"), ((-10, -11), (-22, -12), "spruce_planks"),
            ((0, -10), (10, -11), "spruce_planks"), ((10, -11), (22, -12), "spruce_planks"),
            ((10, -11), (12, 6), "stone_bricks"), ((12, 6), (21, 7), "stone_bricks"), ((12, 6), (11, 20), "tuff_bricks"),
            ((-11, -11), (-13, 6), "stone_bricks"), ((-13, 6), (-22, 7), "stone_bricks"), ((-13, 6), (-12, 20), "tuff_bricks"),
            ((11, 20), (-12, 20), "tuff_bricks")]
RAIO = 40
NOTAS = ("Postos do Alto Vento: observatório no centro, torres em meia-lua sobre pedestais, pontes na frente; "
         "entrada em -z. Cercar com ventano_mata (paredões, mais altos atrás). Só luz fria. "
         "dx/dz = célula central da construção já girada.")


def layout_json():
    item = lambda i, x, z, f: {"id": P + i, "dx": x, "dz": z, "facing": f}
    return {"footprint": RAIO, "landmark": P + "observatorio",
            "buildings": [item(*p) for p in PREDIOS], "props": [item(*p) for p in ADERECOS],
            "ground": [{"block": "minecraft:" + k, "weight": w} for k, w in SOLO.items()],
            "paths": [{"from": list(a), "to": list(c), "block": "minecraft:" + m} for a, c, m in CAMINHOS],
            "notes": NOTAS}


# ------------------------------------------------------------------ checagem
GRAVIDADE = ("sand", "gravel", "concrete_powder", "anvil", "scaffolding", "water", "lava", "redstone", "command_block", "campfire", "torch", "fire")


def checar(b):
    """sem blocos soltos; apoios; NPCs: boca livre nas 4 rotações, sala alcançável, baú"""
    cheios = {p for p, (n, _) in b.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    erros = [f"solto {p} {b.get(*p)}" for p in sorted(cheios - visto)]
    nao_apoia = ("lantern", "carpet", "end_rod", "lightning_rod", "chain", "short_grass", "fern", "bell")

    def firme(p):
        m = b.get(*p)
        return m not in (None, AIR) and not any(k in m for k in nao_apoia if not (k == "lantern" and m.endswith("sea_lantern")))

    for (x, y, z), (n, st) in sorted(b.b.items()):
        st, s = dict(st), n[10:]
        if any(s == g or s.endswith("_" + g) for g in GRAVIDADE):
            erros.append(f"bloco proibido {s}")
        if s.endswith(("_carpet", "short_grass", "fern", "flower_pot")) and not firme((x, y - 1, z)):
            erros.append(f"sem apoio {s} {(x, y, z)}")
        if s.endswith("lantern") and s != "sea_lantern":
            q = (x, y + 1 if st["hanging"] else y - 1, z)
            if not (firme(q) or "chain" in (b.get(*q) or "")):
                erros.append(f"lanterna sem apoio {(x, y, z)}")
        if s == "bell" and not firme((x, y + 1, z)):
            erros.append(f"sino sem apoio {(x, y, z)}")
        if s == "end_rod" or s.endswith("lightning_rod"):
            dx, dy, dz = {0: (0, 1, 0), 1: (0, -1, 0), 2: (0, 0, 1), 3: (0, 0, -1), 4: (1, 0, 0), 5: (-1, 0, 0)}[st["facing_direction"]]
            if not firme((x + dx, y + dy, z + dz)) and not (s.endswith("lightning_rod") and "fence" in (b.get(x, y - 1, z) or "")):
                erros.append(f"haste sem apoio {(x, y, z)}")
        if s.endswith("leaves") and not st.get("persistent_bit"):
            erros.append(f"folha que apodrece {(x, y, z)}")
    if b.name in DOORS:
        cx = b.size[0] // 2
        if DOORS[b.name] != (cx, 0):
            erros.append("boca fora do lugar")
        for facing in range(4):
            w, d, g = girar(b, facing)
            W, _, D = b.size
            for z in (0, 1, 2):
                lx, lz = [(cx, z), (D - 1 - z, cx), (W - 1 - cx, D - 1 - z), (z, W - 1 - cx)][{0: 0, 3: 1, 2: 2, 1: 3}[facing]]
                for y in (1, 2):
                    v = g.get((lx, y, lz), (None,))[0]
                    if v != AIR and not (v or "").endswith("_carpet"):
                        erros.append(f"boca obstruída rot{facing} {(lx, y, lz)} {v}")
                if g.get((lx, 0, lz), (AIR,))[0] == AIR:
                    erros.append(f"sem piso rot{facing} {(lx, lz)}")

        def livre(x, z, alt=2):
            return all(b.get(x, y, z) == AIR or (y == 1 and "carpet" in (b.get(x, y, z) or "")) for y in range(1, alt + 1))
        alc, fila = {(cx, 0)}, [(cx, 0)]
        while fila:
            x, z = fila.pop()
            for q in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                if q not in alc and 0 <= q[1] and livre(*q):
                    alc.add(q)
                    fila.append(q)
        if not any(all((x + i, z + j) in alc and livre(x + i, z + j, 3) for i in (-1, 0, 1) for j in (-1, 0, 1)) for x, z in alc):
            erros.append("sem sala 3x3x3 alcançável")
        x, y, z = CHESTS[b.name]
        if b.get(x, y, z) != "minecraft:chest" or b.get(x, y + 1, z) not in (AIR, None):
            erros.append(f"baú {CHESTS[b.name]} {b.get(x, y + 1, z)}")
        if not any(q in alc for q in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1))):
            erros.append("baú inalcançável")
        if sum(n == "minecraft:chest" for n, _ in b.b.values()) != 1:
            erros.append("número de baús != 1")
    lim = (17, 36, 17) if b.name.endswith("observatorio") else (13, 24, 13) if "torre" in b.name else (15, 14, 7) if "ponte" in b.name else (9, 12, 9)
    if any(a > c for a, c in zip(b.size, lim)):
        erros.append(f"tamanho {b.size} > {lim}")
    for e in erros[:12]:
        print("ERRO", b.name, e)
    return not erros


def caixas(B):
    out = []
    for i, (curto, dx, dz, f) in enumerate(PREDIOS + ADERECOS):
        w, d, g = girar(B[P + curto], f)
        x0, z0 = dx - w // 2, dz - d // 2
        out.append((curto, (x0, z0, x0 + w - 1, z0 + d - 1), i < len(PREDIOS), g))
    return out


def checar_layout(B):
    erros, feitos = [], []
    cx_ = caixas(B)
    for curto, c, predio, g in cx_:
        if any(math.hypot(x, z) > RAIO for x in c[0::2] for z in c[1::2]):
            erros.append(f"{curto} {c} fora do footprint")
        for n2, c2 in feitos:
            folga = max(c2[0] - c[2], c[0] - c2[2], c2[1] - c[3], c[1] - c2[3]) - 1
            if folga < 2:
                erros.append(f"{curto} {c} encosta em {n2} {c2} (folga {folga})")
        feitos.append((curto, c))
    cheias = {(c[0] + x, c[1] + z) for _, c, _, g in cx_ for (x, y, z), v in g.items() if y in (1, 2) and v[0] != AIR}
    for curto, dx, dz, f in PREDIOS:
        b = B[P + curto]
        if b.name not in DOORS:
            continue
        w, _, d = b.size
        n = {0: 0, 3: 1, 2: 2, 1: 3}[f]
        rw, rd = (d, w) if n % 2 else (w, d)
        for u in (w // 2 - 1, w // 2, w // 2 + 1):
            for z in (-1, -2, -3):
                q = [(u, z), (d - 1 - z, u), (w - 1 - u, d - 1 - z), (z, w - 1 - u)][n]
                p = (dx - rw // 2 + q[0], dz - rd // 2 + q[1])
                if p in cheias:
                    erros.append(f"frente de {curto} ocupada em {p}")
    for e in erros[:30]:
        print("ERRO layout:", e)
    return not erros


# ------------------------------------------------------------------ prévias
CONCEITO = ROOT / "docs/concept/ref_raw/ventano_village_1.webp"
FUNDO = (112, 124, 138)


def folha_vila(builds, path):
    cards = []
    for b in builds:
        im = render(b, 22, 16, 17 if b.size[0] > 9 else 20, bg=FUNDO)
        card = Image.new("RGB", (max(im.width, 160), im.height + 18), (30, 32, 36))
        card.paste(im, (0, 18))
        ImageDraw.Draw(card).text((4, 4), b.name, fill=(255, 255, 255))
        cards.append(card)
    W = 1600
    linhas, linha, larg = [], [], 0
    for im in cards:
        if larg + im.width > W and linha:
            linhas.append(linha)
            linha, larg = [], 0
        linha.append(im)
        larg += im.width + 8
    linhas.append(linha)
    s = Image.new("RGB", (W, 908 + sum(max(i.height for i in l) + 8 for l in linhas)), (30, 32, 36))
    s.paste(Image.open(CONCEITO).convert("RGB").resize((W, 900)), (0, 0))
    y = 908
    for l in linhas:
        x = 0
        for im in l:
            s.paste(im, (x, y + max(i.height for i in l) - im.height))
            x += im.width + 8
        y += max(i.height for i in l) + 8
    s.save(path)


def previa_montada(B):
    """vista baixa no ângulo do concept, com o chão e as trilhas do layout e o entorno"""
    L = layout_json()
    props = L["buildings"] + L["props"]
    mata = ROOT / "art/vilas/ventano_mata.json"
    if mata.exists():
        import ventano_mata
        B = B | {b.name: b for b in (f() for f in ventano_mata.TUDO)}
        props += json.loads(mata.read_text())["props"]
    r = random.Random(3)
    H, Y = 50, 6
    v = Build("previa", 2 * H, 56, 2 * H)
    for x in range(2 * H):
        for z in range(2 * H):
            if math.hypot(x - H, z - H) <= RAIO:
                v.set(x, Y, z, pick(r, SOLO))
    for p in L["paths"]:
        (x0, z0), (x1, z1) = p["from"], p["to"]
        n = max(abs(x1 - x0), abs(z1 - z0), 1)
        for i in range(n + 1):
            for a in (0, 1):
                for c in (0, 1):
                    v.set(H + round(x0 + (x1 - x0) * i / n) + a, Y, H + round(z0 + (z1 - z0) * i / n) + c, p["block"])
    for p in props:
        w, d, g = girar(B[p["id"]], p.get("facing", 0))
        for (x, y, z), c in g.items():
            k = (H + p["dx"] - w // 2 + x, Y + p.get("dy", 0) + y, H + p["dz"] - d // 2 + z)
            if dentro(v, *k):
                v.b[k] = c
    for k in [k for k in v.b if k[1] < Y]:
        del v.b[k]
    im = render(v, 6, 14, 14, ground=False, bg=FUNDO)
    box = ImageChops.difference(im, Image.new("RGB", im.size, FUNDO)).getbbox()
    im = im.crop((box[0], max(0, box[1] - 20), box[2], box[3]))
    conceito = Image.open(CONCEITO).convert("RGB")
    conceito = conceito.resize((im.width, round(im.width * 9 / 16)))
    s = Image.new("RGB", (im.width, conceito.height + im.height + 8), (30, 32, 36))
    s.paste(conceito, (0, 0))
    s.paste(im, (0, conceito.height + 8))
    s.save(ROOT / "art/vilas/previews/ventano_vila_montada.png")


if __name__ == "__main__":
    sys.modules["ventano"] = sys.modules[__name__]
    prev = ROOT / "art/vilas/previews"
    builds, ok = [], True
    for f in TUDO:
        b = f()
        ok &= checar(b)
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        sheet(b, prev / f"{b.name}.png", scale=18 if b.size[0] > 9 else 24, cut=3 if b.name in DOORS else b.size[1])
        builds.append(b)
        print(b.name, b.size, "baú", CHESTS.get(b.name), sum(n != AIR for n, _ in b.b.values()), "blocos +", sum(n == AIR for n, _ in b.b.values()), "ar")
    B = {b.name: b for b in builds}
    folha_vila(builds, prev / "ventano_vila.png")
    ok &= checar_layout(B)
    (ROOT / "art/vilas/ventano_layout.json").write_text(json.dumps(layout_json(), ensure_ascii=False, indent=1) + "\n")
    previa_montada(B)
    print("OK" if ok else "FALHOU")
    sys.exit(0 if ok else 1)
