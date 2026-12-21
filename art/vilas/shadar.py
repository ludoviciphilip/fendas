"""Vila Shadar-kai, "Enclave das Torres Baixas" (docs/concept/ref_raw/shadar_village_1.webp).

Torre do Véu, cinco casas-torre, mercado noturno e seis adereços. Porta em z = 0; y = 0 é o piso.
Só luz fria (lanterna de alma, ametista). CHESTS/DOORS alimentam a checagem.
Rodar: /usr/bin/python3 art/vilas/shadar.py
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, BLOCKS, girar, render, sheet, ROOT
from PIL import Image, ImageDraw

AIR = "minecraft:air"
CHESTS, DOORS = {}, {}  # nome -> posição do baú / (x, z da boca)

# paredes: três famílias de valor diferente, para os volumes não se fundirem à noite
MEDIA = {"deepslate_bricks": 6, "cracked_deepslate_bricks": 2, "tuff_bricks": 2, "cobbled_deepslate": 1}
ESCURA = {"polished_blackstone_bricks": 6, "cracked_polished_blackstone_bricks": 2, "blackstone": 2}
TEAL = {"deepslate_bricks": 5, "dark_prismarine": 3, "tuff_bricks": 2, "cracked_deepslate_bricks": 1}
CLARA = {"tuff_bricks": 5, "deepslate_bricks": 3, "polished_tuff": 1, "cracked_deepslate_bricks": 1}
PISO = {"polished_andesite": 3, "tuff_bricks": 4, "polished_tuff": 2, "cobbled_deepslate": 1}
FORA = {"n": (0, -1), "s": (0, 1), "e": (1, 0), "w": (-1, 0)}
DENTRO = {"n": "s", "s": "n", "e": "w", "w": "e"}  # lado alto de uma escada encostada/telhado


# ------------------------------------------------------------------ utilidades
def pick(r, pesos):
    return r.choices(list(pesos), list(pesos.values()))[0]


def put(b, r, x, y, z, pesos):
    b.set(x, y, z, pick(r, pesos))


def dentro(b, x, y, z):
    return all(0 <= q < s for q, s in zip((x, y, z), b.size))


def vazio(b, x0, y0, z0, x1, y1, z1):
    """ar explícito (sem sobrescrever o que já foi desenhado)"""
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                if (x, y, z) not in b.b:
                    b.set(x, y, z, "air")


def face(cx, cz, f, u, hw, out=0):
    """célula (x, z) na face f de um prisma de meia largura hw; u corre ao longo da face, out sai dela"""
    k = hw + out
    return {"n": (cx + u, cz - k), "s": (cx - u, cz + k), "e": (cx + k, cz + u), "w": (cx - k, cz - u)}[f]


def fst(b, cx, cz, f, u, hw, y, block, out=0, **st):
    x, z = face(cx, cz, f, u, hw, out)
    b.set(x, y, z, block, **st)


def fstair(b, cx, cz, f, u, hw, y, block, out=0, top=False, high=None):
    x, z = face(cx, cz, f, u, hw, out)
    b.stair(x, y, z, block, high or DENTRO[f], top)


def paredes(b, r, cx, cz, hw, y0, y1, mat, quina="polished_blackstone_bricks", oco=True):
    """prisma quadrado oco com quinas marcadas"""
    for y in range(y0, y1 + 1):
        for x in range(cx - hw, cx + hw + 1):
            for z in range(cz - hw, cz + hw + 1):
                bx, bz = abs(x - cx) == hw, abs(z - cz) == hw
                if bx and bz:
                    b.set(x, y, z, quina)
                elif bx or bz:
                    put(b, r, x, y, z, mat)
                elif oco:
                    b.set(x, y, z, "air")


def laje(b, r, cx, cz, hw, y, mat):
    for x in range(cx - hw, cx + hw + 1):
        for z in range(cz - hw, cz + hw + 1):
            put(b, r, x, y, z, mat)


def cornija(b, cx, cz, hw, y, stair="deepslate_tile_stairs", canto="deepslate_tiles"):
    """moldura saliente de escadas invertidas em volta do prisma"""
    for f in "nsew":
        for u in range(-hw, hw + 1):
            fstair(b, cx, cz, f, u, hw, y, stair, out=1, top=True)
    for sx in (-1, 1):
        for sz in (-1, 1):
            if dentro(b, cx + sx * (hw + 1), y, cz + sz * (hw + 1)):
                b.slab(cx + sx * (hw + 1), y, cz + sz * (hw + 1), "deepslate_tile_slab", top=True)


def beiral(b, cx, cz, hw, y, stair="deepslate_tile_stairs", canto="deepslate_tiles"):
    """anel de telhado: escadas de meia largura hw na altura y"""
    for f in "nsew":
        for u in range(-hw, hw + 1):
            fstair(b, cx, cz, f, u, hw, y, stair)
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.set(cx + sx * hw, y, cz + sz * hw, canto)


def agulha(b, r, cx, cz, hw, y, ripa=("deepslate_tile_stairs", "deepslate_tiles"), ingreme=2, haste=2):
    """telhado em pirâmide pontuda: cada recuo sobe `ingreme` blocos; termina em haste"""
    stair, cheio = ripa
    for k in range(hw, 0, -1):
        alt = ingreme if k < hw else 1
        for i in range(alt):
            topo = i == alt - 1
            for x in range(cx - k, cx + k + 1):
                for z in range(cz - k, cz + k + 1):
                    borda = max(abs(x - cx), abs(z - cz)) == k
                    if not borda and topo:
                        b.set(x, y, z, cheio)  # miolo: apoio do próximo recuo
                    elif borda and not topo:
                        b.set(x, y, z, cheio)
            if topo:
                beiral(b, cx, cz, k, y, stair, cheio)
                for sx in (-1, 1):
                    for sz in (-1, 1):
                        b.slab(cx + sx * k, y, cz + sz * k, "deepslate_tile_slab")
            y += 1
    for i in range(haste):
        if y + i < b.size[1]:
            b.set(cx, y + i, cz, "polished_blackstone_wall" if i < haste - 1 or haste == 1 else "end_rod",
                  **({} if i < haste - 1 or haste == 1 else {"facing_direction": 1}))
    return y + haste - 1


def janela(b, cx, cz, f, u, hw, y, alt=3, larg=1, vidro=("purple", "purple", "magenta"), arco=True, peitoril=True, seed=0):
    """vitral na face: mosaico de vidro, arco de escadas e peitoril saliente"""
    r = random.Random(seed * 97 + u * 13 + y * 7 + "nsew".index(f))
    meia = larg // 2
    for du in range(-meia, meia + 1):
        for dy in range(alt):
            fst(b, cx, cz, f, u + du, hw, y + dy, r.choice(vidro) + "_stained_glass")
    lado = {"n": ("w", "e"), "s": ("e", "w"), "e": ("n", "s"), "w": ("s", "n")}[f]  # sentido -u, +u
    if arco:
        if larg == 1:
            fstair(b, cx, cz, f, u, hw, y + alt, "deepslate_tile_stairs", out=1, top=True)
        else:
            for du in range(-meia, meia + 1):
                if du:
                    fstair(b, cx, cz, f, u + du, hw, y + alt - 1, "deepslate_tile_stairs", top=True,
                           high=lado[0] if du < 0 else lado[1])
            fstair(b, cx, cz, f, u, hw, y + alt, "deepslate_tile_stairs", out=1, top=True)
    if peitoril:
        for du in range(-meia, meia + 1):
            fstair(b, cx, cz, f, u + du, hw, y - 1, "polished_blackstone_brick_stairs", out=1, top=True)


def lanterna(b, x, y, z, pendurada=True):
    b.set(x, y, z, "soul_lantern", hanging=pendurada)


def corrente(b, x, y, z, eixo="y"):
    b.set(x, y, z, "iron_chain", pillar_axis=eixo)


def cristal(b, x, y, z, face_="up", tipo="amethyst_cluster"):
    b.set(x, y, z, tipo, **{"minecraft:block_face": face_})


def bau(b, x, y, z, f):
    b.set(x, y, z, "chest", **{"minecraft:cardinal_direction": f})
    CHESTS[b.name] = (x, y, z)


def velas(b, x, y, z, n=3, cor="black"):
    b.set(x, y, z, cor + "_candle", candles=n - 1, lit=True)


def chao(b, r, cx, cz, rx, rz, pesos=PISO):
    """calçada de contorno irregular"""
    w, _, d = b.size
    for x in range(w):
        for z in range(d):
            if ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2 <= 1 + r.uniform(-.2, .2):
                put(b, r, x, 0, z, pesos)


def porta(b, cx, z0, z1, alt=3):
    """abre a boca (1 de largura) de z0 até z1"""
    DOORS[b.name] = (cx, z0)
    for z in range(z0, z1 + 1):
        for y in range(1, alt + 1):
            b.set(cx, y, z, "air")
        if b.get(cx, 0, z) in (None, AIR):
            b.set(cx, 0, z, "polished_andesite")


def portico(b, r, cx, zf, zw, meia=2, alt=3, lanternas=True, ripa="deepslate_tile_stairs", cheio="deepslate_tiles"):
    """portal avançado: pilares em zf, empena pontuda até a parede em zw"""
    for s in (-1, 1):
        for y in range(1, alt + 1):
            for z in range(zf, zw):
                b.set(cx + s * meia, y, z, "polished_basalt" if z == zf else "deepslate_bricks", **({"pillar_axis": "y"} if z == zf else {}))
    for z in range(zf, zw):
        for i in range(meia + 1):
            for s in (-1, 1):
                x, y = cx + s * (meia - i), alt + 1 + i
                if i < meia:
                    b.stair(x, y, z, ripa, "w" if s > 0 else "e")
                    for xx in range(min(cx, x - s), max(cx, x - s) + 1):  # miolo da empena
                        if abs(xx - cx) < meia - i:
                            b.set(xx, y, z, cheio if z > zf else "tuff_bricks")
                else:
                    b.set(cx, y, z, cheio)
        b.slab(cx, alt + meia + 2, z, "deepslate_tile_slab")
    for s in (-1, 1):  # arco sobre a boca
        b.stair(cx + s, alt, zf, "polished_blackstone_brick_stairs", "w" if s < 0 else "e", top=True) if meia > 1 else None
    b.set(cx, alt + 1, zf, "chiseled_deepslate")
    if lanternas:
        for s in (-1, 1):
            x = cx + s * (meia + 1)
            if dentro(b, x, 1, zf):
                b.set(x, 0, zf, "polished_blackstone")
                b.set(x, 1, zf, "polished_blackstone_wall")
                lanterna(b, x, 2, zf, False)


def contraforte(b, r, x, z, dx, dz, h, mat="polished_blackstone_bricks"):
    """contraforte encostado: (dx,dz) aponta para a parede; topo em escada"""
    alto = {(1, 0): "e", (-1, 0): "w", (0, 1): "s", (0, -1): "n"}[(dx, dz)]
    for y in range(1, h):
        b.set(x, y, z, mat)
    b.stair(x, h, z, "polished_blackstone_brick_stairs", alto)
    if b.get(x, 0, z) in (None, AIR):
        b.set(x, 0, z, "polished_blackstone")


def ligar(b):
    """cercas, muros, grades: a estrutura não recalcula as conexões sozinha"""
    lados = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
    nao = ("stairs", "slab", "carpet", "lantern", "candle", "cluster", "_bud", "chain", "end_rod", "vine", "chest")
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
            acima = b.get(x, y + 1, z) or ""
            if acima.endswith("_wall"):
                con = {k: "tall" if v == "short" else v for k, v in con.items()}
            con["wall_post_bit"] = True
        b.set(x, y, z, n, **con)


def finalizar(b, seed=1):
    """piso sob tudo que está em y=1; liga muros"""
    r = random.Random(seed)
    for x, z in sorted({(x, z) for (x, y, z), (n, _) in b.b.items() if y == 1 and n != AIR}):
        if b.get(x, 0, z) in (None, AIR):
            put(b, r, x, 0, z, PISO)
    ligar(b)
    return b


# ------------------------------------------------------------------ Torre do Véu
def torre_veu():
    r = random.Random(7)
    b = Build("shadar_torre_veu", 15, 34, 15)
    cx = cz = 7
    chao(b, r, cx, cz, 7.4, 7.4)
    # ---- corpo da base 9x9
    paredes(b, r, cx, cz, 3, 1, 10, CLARA)
    for sx in (-1, 1):  # contrafortes das quinas, em dois degraus
        for sz in (-1, 1):
            x, z = cx + sx * 4, cz + sz * 4
            contraforte(b, r, x, cz + sz * 3, -sx, 0, 8)
            contraforte(b, r, cx + sx * 3, z, 0, -sz, 8)
            contraforte(b, r, x, z, -sx, 0, 5)
    # ---- alas laterais com empena voltada para fora
    for s, f in ((1, "e"), (-1, "w")):
        for x in (cx + s * 4, cx + s * 5):
            for z in range(cz - 2, cz + 3):
                for y in (1, 2, 3, 4):
                    if x == cx + s * 5 or abs(z - cz) == 2:
                        put(b, r, x, y, z, MEDIA)
                    else:
                        b.set(x, y, z, "air")
            for sz in (-1, 1):
                b.stair(x, 4, cz + sz * 3, "deepslate_tile_stairs", "n" if sz > 0 else "s")
                b.stair(x, 5, cz + sz * 2, "deepslate_tile_stairs", "n" if sz > 0 else "s")
                b.stair(x, 6, cz + sz, "deepslate_tile_stairs", "n" if sz > 0 else "s")
                b.set(x, 5, cz + sz, "deepslate_tiles")
            b.set(x, 4, cz + 2, "deepslate_tiles")
            b.set(x, 4, cz - 2, "deepslate_tiles")
            for y in (5, 6):
                b.set(x, y, cz, "deepslate_tiles")
            b.slab(x, 7, cz, "deepslate_tile_slab")
        x = cx + s * 6  # beiral da empena
        for sz in (-1, 1):
            for dz, y in ((3, 4), (2, 5), (1, 6)):
                b.stair(x, y, cz + sz * dz, "polished_blackstone_brick_stairs", "n" if sz > 0 else "s")
        b.set(x, 7, cz, "polished_blackstone_bricks")
        for y in (2, 3):
            b.set(cx + s * 5, y, cz, "purple_stained_glass")
        b.stair(cx + s * 6, 4, cz, "deepslate_tile_stairs", "w" if s > 0 else "e", top=True)
        b.stair(cx + s * 6, 1, cz, "polished_blackstone_brick_stairs", "w" if s > 0 else "e", top=True)
        lanterna(b, cx + s * 4, 4, cz, False) if False else None
    # ---- portal da frente
    portico(b, r, cx, 1, cz - 3, meia=3, alt=4, lanternas=False, ripa="deepslate_tile_stairs")
    for y in (1, 2, 3, 4):
        for dx in (-1, 0, 1):
            for z in range(1, 5):
                if not (y == 4 and dx):
                    b.set(cx + dx, y, z, "air")
        for s in (-1, 1):
            b.set(cx + s * 2, y, 1, "dark_prismarine" if y < 4 else "chiseled_deepslate")
    for s in (-1, 1):
        b.stair(cx + s, 4, 1, "dark_prismarine_stairs", "w" if s < 0 else "e", top=True)
    for dx, dy in ((0, 6), (0, 7), (-1, 6), (1, 6), (0, 5)):  # rosácea fria
        b.set(cx + dx, dy, 1, "cyan_stained_glass" if (dx, dy) != (0, 6) else "light_blue_stained_glass")
    for s in (-1, 1):  # lampiões do patamar
        x = cx + s * 4
        b.set(x, 0, 0, "polished_blackstone")
        b.set(x, 1, 0, "polished_blackstone_bricks")
        b.set(x, 2, 0, "polished_blackstone_wall")
        lanterna(b, x, 3, 0, False)
    for dx in range(-2, 3):
        b.slab(cx + dx, 1, 0, "polished_tuff_slab") if abs(dx) == 2 else None
    # altar dentro, visto pela porta
    b.set(cx, 1, cz + 2, "crying_obsidian")
    lanterna(b, cx, 2, cz + 2, False)
    for s in (-1, 1):
        cristal(b, cx + s * 2, 1, cz + 2)
        b.set(cx + s * 2, 7, cz, "polished_blackstone_bricks")
    laje(b, r, cx, cz, 2, 9, {"deepslate_tiles": 1})
    lanterna(b, cx, 8, cz)
    for f in "nsew":
        for u in (-2, 2):
            janela(b, cx, cz, f, u, 3, 7, 2, peitoril=False)
    # ---- ombros da base até o fuste
    cornija(b, cx, cz, 3, 10)
    laje(b, r, cx, cz, 3, 11, {"deepslate_tiles": 3, "polished_blackstone_bricks": 1})
    for f in "nsew":
        for u in range(-3, 4):
            fstair(b, cx, cz, f, u, 3, 12, "deepslate_tile_stairs") if abs(u) > 0 else None
        fst(b, cx, cz, f, 0, 3, 12, "chiseled_deepslate")
        fst(b, cx, cz, f, 0, 3, 13, "polished_blackstone_wall")
    # ---- fuste 5x5: lancetas roxas
    paredes(b, r, cx, cz, 2, 12, 20, MEDIA)
    for f in "nsew":
        janela(b, cx, cz, f, 0, 2, 14, 4, peitoril=False, seed=1)
        for y in range(12, 17):  # pilastras nas quinas
            for u in (-2, 2):
                fst(b, cx, cz, f, u, 2, y, "polished_basalt", out=1, pillar_axis="y")
        for u in (-2, 2):
            fstair(b, cx, cz, f, u, 2, 17, "polished_blackstone_brick_stairs", out=1)
    laje(b, r, cx, cz, 1, 20, {"deepslate_tiles": 1})
    lanterna(b, cx, 19, cz)
    cornija(b, cx, cz, 2, 20, "polished_blackstone_brick_stairs")
    # ---- campanário com janelas ciano
    paredes(b, r, cx, cz, 2, 21, 26, CLARA)
    for f in "nsew":
        janela(b, cx, cz, f, 0, 2, 22, 3, vidro=("cyan", "light_blue", "cyan"), peitoril=False, seed=2)
    for y in (22, 24):
        lanterna(b, cx, y, cz) if y == 24 else None
    for y in (25, 26):
        corrente(b, cx, y, cz)
    laje(b, r, cx, cz, 2, 27, {"deepslate_tiles": 1})
    b.set(cx, 25, cz, "iron_chain", pillar_axis="y")
    lanterna(b, cx, 24, cz)
    # ---- coroa aberta: mísulas, parapeito, quatro pináculos e o facho
    cornija(b, cx, cz, 2, 26, "deepslate_tile_stairs")
    for x in range(cx - 3, cx + 4):
        for z in range(cz - 3, cz + 4):
            if max(abs(x - cx), abs(z - cz)) == 3:
                b.set(x, 27, z, "polished_blackstone_bricks")
    for f in "nsew":
        for u in (-1, 1):
            fst(b, cx, cz, f, u, 3, 28, "polished_blackstone_wall")
        fst(b, cx, cz, f, 0, 3, 28, "polished_blackstone_bricks")
        fst(b, cx, cz, f, 0, 3, 29, "cyan_stained_glass")
        fst(b, cx, cz, f, 0, 3, 30, "soul_lantern", hanging=False)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = cx + sx * 3, cz + sz * 3
            for y in (28, 29, 30):
                b.set(x, y, z, "polished_blackstone_bricks" if y < 30 else "deepslate_tiles")
            b.set(x, 31, z, "cyan_stained_glass")
            lanterna(b, x, 32, z, False)
    # núcleo do farol
    for y, m in ((28, "sea_lantern"), (29, "sea_lantern")):
        b.set(cx, y, cz, m)
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        b.set(cx + dx, 28, cz + dz, "light_blue_stained_glass")
        lanterna(b, cx + dx, 29, cz + dz, False)
    b.set(cx, 30, cz, "light_blue_stained_glass")
    for y in (31, 32, 33):
        b.set(cx, y, cz, "end_rod", facing_direction=1)
    elevar(b)
    terraco(b, r)
    # ---- correntes até os marcos, com lanternas penduradas
    for s in (-1, 1):
        x = cx + s * 7
        b.set(x, 2, cz, "polished_blackstone")
        for y in range(3, 11):
            b.set(x, y, cz, "polished_blackstone_bricks" if y < 5 else "polished_blackstone_wall")
        for y in (0, 1):
            b.set(x, y, cz, "deepslate_bricks")
        b.set(x, 11, cz, "chiseled_deepslate")
        lanterna(b, x, 12, cz, False)
        # escada de elos do fuste ao marco
        for dx, y, e in ((3, 18, "y"), (3, 17, "y"), (4, 17, "x"), (4, 16, "y"), (4, 15, "y"), (5, 15, "x"), (5, 14, "y"),
                         (6, 14, "x"), (6, 13, "y"), (6, 12, "y"), (7, 12, "x"), (6, 11, "x")):
            corrente(b, x if dx == 7 else cx + s * dx, y, cz, e)
        for y in (13, 12):  # pingente
            corrente(b, cx + s * 5, y, cz)
        lanterna(b, cx + s * 5, 11, cz)
    # faixas de prismarinho e lanternas sob as mísulas: o fuste lê em teal no escuro
    for y, hw in ((12, 3), (21, 2)):
        for f in "nsew":
            for u in (-hw + 1, hw - 1):
                x, z = face(cx, cz, f, u, hw, 1)
                if b.get(x, y - 1, z) in (None, AIR) and b.get(x, y, z) not in (None, AIR):
                    lanterna(b, x, y - 1, z)
    for y in (15, 23):
        for f in "nsew":
            for u in (-1, 1):
                x, z = face(cx, cz, f, u, 2)
                if "glass" not in b.get(x, y, z):
                    b.set(x, y, z, "dark_prismarine")
    return finalizar(b)


def elevar(b):
    """sobe a torre 2 blocos para o terraço do concept, tirando duas fiadas lisas do fuste para caber em 34"""
    novo = {}
    for (x, y, z), c in b.b.items():
        if y not in (13, 19):
            novo[x, y + (2 if y < 13 else 1 if y < 19 else 0), z] = c
    b.b = novo


def terraco(b, r):
    """plataforma de rocha sob a torre, com escadaria na frente e lampiões"""
    pedra = {"deepslate": 3, "cobbled_deepslate": 3, "tuff": 3, "deepslate_bricks": 1}
    for x, z in sorted({(x, z) for (x, y, z) in b.b if y == 2}):
        for y in (0, 1):
            put(b, r, x, y, z, pedra)
    for x in (6, 7, 8):
        b.stair(x, 1, 0, "deepslate_brick_stairs", "s")
        b.b.pop((x, 2, 0), None)
        b.set(x, 2, 0, "air")
        put(b, r, x, 1, 1, pedra)
        b.stair(x, 2, 1, "deepslate_brick_stairs", "s")


# ------------------------------------------------------------------ Mestre: torre em três degraus
def torre_mestre():
    r = random.Random(21)
    b = Build("shadar_torre_mestre", 11, 20, 11)
    cx, cz = 5, 5
    chao(b, r, cx, cz, 5.6, 5.6)
    paredes(b, r, cx, cz, 3, 1, 4, TEAL)
    for sx in (-1, 1):
        for sz in (-1, 1):
            contraforte(b, r, cx + sx * 4, cz + sz * 3, -sx, 0, 4)
            contraforte(b, r, cx + sx * 3, cz + sz * 4, 0, -sz, 4)
    for f in "ew":
        janela(b, cx, cz, f, 0, 3, 2, 2, seed=3)
    janela(b, cx, cz, "s", 0, 3, 2, 2, seed=4)
    # sacadas-platibanda entre os degraus
    for y, hw in ((5, 3), (10, 2)):
        cornija(b, cx, cz, hw, y)
        laje(b, r, cx, cz, hw, y, {"deepslate_tiles": 3, "polished_blackstone_bricks": 1})
        for sx in (-1, 1):
            for sz in (-1, 1):
                x, z = cx + sx * hw, cz + sz * hw
                b.set(x, y + 1, z, "polished_blackstone_bricks")
                b.set(x, y + 2, z, "polished_blackstone_wall")
    paredes(b, r, cx, cz, 2, 6, 9, TEAL)
    for f in "nsew":
        janela(b, cx, cz, f, 0, 2, 6, 3, peitoril=False, seed=5)
        # gablete sobre cada vitral
        for u, y, h in ((-1, 10, 0), (1, 10, 1)):
            x, z = face(cx, cz, f, u, 2, 1)
            lado = {"n": ("e", "w"), "s": ("w", "e"), "e": ("s", "n"), "w": ("n", "s")}[f]
            b.stair(x, y, z, "polished_blackstone_brick_stairs", lado[h])
        fst(b, cx, cz, f, 0, 2, 10, "chiseled_deepslate", out=1)
        fst(b, cx, cz, f, 0, 2, 11, "polished_blackstone_brick_slab", out=1)
    paredes(b, r, cx, cz, 1, 11, 13, ESCURA)
    for f in "nsew":
        janela(b, cx, cz, f, 0, 1, 11, 2, arco=False, peitoril=False, seed=6)
    lanterna(b, cx, 9, cz)
    lanterna(b, cx, 13, cz)
    laje(b, r, cx, cz, 1, 14, {"deepslate_tiles": 1})
    cornija(b, cx, cz, 1, 14)
    agulha(b, r, cx, cz, 2, 15, ingreme=2, haste=1)
    for y in (18, 19):
        b.set(cx, y, cz, "polished_blackstone_wall") if y == 18 else b.set(cx, y, cz, "end_rod", facing_direction=1)
    # entrada
    portico(b, r, cx, 0, cz - 3, meia=2, alt=3, lanternas=True)
    porta(b, cx, 0, 2)
    vazio(b, cx - 2, 1, cz - 2, cx + 2, 4, cz + 2)
    # interior
    bau(b, cx + 2, 1, cz + 2, "west")
    b.set(cx - 2, 1, cz + 2, "lectern", **{"minecraft:cardinal_direction": "north"})
    b.set(cx - 2, 1, cz + 1, "bookshelf")
    b.set(cx - 2, 2, cz + 1, "black_candle", candles=2, lit=True)
    lanterna(b, cx, 4, cz)
    b.set(cx, 1, cz, "black_carpet")
    cristal(b, cx + 2, 1, cz - 2)
    return finalizar(b)


# ------------------------------------------------------------------ Guarda: torre de vigia fina
def torre_guarda():
    r = random.Random(31)
    b = Build("shadar_torre_guarda", 9, 20, 9)
    cx = cz = 4
    chao(b, r, cx, cz, 4.6, 4.6)
    paredes(b, r, cx, cz, 2, 1, 5, CLARA, quina="polished_basalt")
    for y in range(1, 6):
        for sx in (-1, 1):
            for sz in (-1, 1):
                b.set(cx + sx * 2, y, cz + sz * 2, "polished_basalt", pillar_axis="y")
    for sx in (-1, 1):
        for sz in (-1, 1):
            contraforte(b, r, cx + sx * 3, cz + sz * 2, -sx, 0, 4, "deepslate_bricks")
            contraforte(b, r, cx + sx * 2, cz + sz * 3, 0, -sz, 4, "deepslate_bricks")
    # balcão de vigia
    cornija(b, cx, cz, 2, 6)
    laje(b, r, cx, cz, 2, 6, {"deepslate_tiles": 1})
    for f in "nsew":
        for u in range(-3, 4):
            fst(b, cx, cz, f, u, 3, 7, "polished_blackstone_wall") if u in (-3, -1, 1, 3) else fst(b, cx, cz, f, u, 3, 7, "iron_bars")
        for u in (-2, 2):
            fst(b, cx, cz, f, u, 3, 7, "iron_bars")
    for f in "nsew":  # o piso do balcão vai até o parapeito
        for u in range(-3, 4):
            x, z = face(cx, cz, f, u, 3)
            if b.get(x, 6, z) is None or "slab" in b.get(x, 6, z):
                b.set(x, 6, z, "deepslate_tiles")
    paredes(b, r, cx, cz, 1, 7, 12, CLARA, quina="polished_blackstone_bricks")
    for f in "nsew":
        janela(b, cx, cz, f, 0, 1, 9, 2, vidro=("cyan", "purple"), arco=False, peitoril=False, seed=7)
        for y in (7, 8, 9):
            for u in (-1, 1):
                pass
    lanterna(b, cx, 12, cz)
    cornija(b, cx, cz, 1, 12, "polished_blackstone_brick_stairs")
    laje(b, r, cx, cz, 2, 13, {"deepslate_tiles": 1})
    beiral(b, cx, cz, 3, 13)
    paredes(b, r, cx, cz, 1, 14, 15, ESCURA)
    for f in "nsew":
        fst(b, cx, cz, f, 0, 1, 14, "purple_stained_glass")
    lanterna(b, cx, 14, cz, False)
    b.set(cx, 13, cz, "deepslate_tiles")
    agulha(b, r, cx, cz, 2, 16, ingreme=2, haste=1)
    b.set(cx, 19, cz, "end_rod", facing_direction=1)
    portico(b, r, cx, 0, cz - 2, meia=2, alt=3, lanternas=False)
    for s in (-1, 1):  # braços com lanterna
        b.set(cx + s * 3, 3, 0, "polished_blackstone_wall")
        lanterna(b, cx + s * 3, 2, 0, True)
    porta(b, cx, 0, 2)
    vazio(b, cx - 1, 1, cz - 1, cx + 1, 5, cz + 1)
    for y in (1, 2):  # nichos nas paredes para o baú e o rebolo caberem sem roubar a sala
        for s in (-1, 1):
            b.set(cx + s * 3, y, cz, "polished_blackstone_bricks")
            b.set(cx + s * 2, y, cz, "air")
    bau(b, cx + 2, 1, cz, "west")
    b.set(cx - 2, 1, cz, "grindstone", attachment="standing", direction=0)
    lanterna(b, cx, 5, cz)
    return finalizar(b)


# ------------------------------------------------------------------ casas
def empena_z(b, r, cx, z0, z1, meia, y0, parede=MEDIA, ripa="deepslate_tile_stairs", cheio="deepslate_tiles",
             borda="polished_blackstone_brick_stairs", oco=True, passo=1):
    """telhado de duas águas com cumeeira ao longo de z; empenas em z0 e z1, beiral saliente 1 para fora"""
    for i in range(meia + 2):
        k = meia + 1 - i  # meia largura do degrau
        y = y0 + i * passo
        if y >= b.size[1]:
            break
        for z in range(max(z0 - 1, 0), min(z1 + 2, b.size[2])):
            fora = z in (z0 - 1, z1 + 1)
            for s in (-1, 1):
                if k:
                    x = cx + s * k
                    b.stair(x, y, z, borda if fora else ripa, "w" if s > 0 else "e")
                    for p in range(1, passo):
                        b.set(x - s, y + p, z, cheio)
                    if k >= 1 and i > 0:
                        pass
                    b.set(x - s, y, z, cheio) if abs(x - s - cx) < k and (not fora) and (x - s, y, z) not in b.b else None
            if k == 0:
                b.set(cx, y, z, "polished_blackstone_bricks" if fora else cheio)
        for z in (z0, z1):  # pano da empena
            for x in range(cx - k + 1, cx + k):
                for p in range(passo):
                    if i < meia + 1 and y + p < b.size[1]:
                        put(b, r, x, y + p, z, parede)
        if oco and k > 1:
            for z in range(z0 + 1, z1):
                for x in range(cx - k + 2, cx + k - 1):
                    if (x, y, z) not in b.b:
                        b.set(x, y, z, "air")
    return y0 + (meia + 1) * passo


def caixa(b, r, x0, z0, x1, z1, y0, y1, mat, quina="polished_blackstone_bricks", oco=True):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                bx, bz = x in (x0, x1), z in (z0, z1)
                if bx and bz:
                    b.set(x, y, z, quina, **({"pillar_axis": "y"} if quina == "polished_basalt" else {}))
                elif bx or bz:
                    put(b, r, x, y, z, mat)
                elif oco:
                    b.set(x, y, z, "air")


def vitral_z(b, x0, x1, y0, y1, z, seed=0, cores=("purple", "purple", "magenta", "cyan")):
    r = random.Random(seed)
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            b.set(x, y, z, r.choice(cores) + "_stained_glass")


def torre_missoes():
    """sobrado: térreo de pedra, andar saliente com vitral e empena alta; torreão no canto"""
    r = random.Random(41)
    b = Build("shadar_torre_missoes", 11, 18, 11)
    cx = 5
    chao(b, r, cx, 5, 5.6, 5.6)
    caixa(b, r, 2, 2, 8, 8, 1, 5, MEDIA, quina="polished_basalt")
    for x, z in ((2, 1), (8, 1)):
        contraforte(b, r, x, z, 0, 1, 4)
    for x, z, dx in ((1, 2, 1), (1, 8, 1), (9, 2, -1), (9, 8, -1)):
        contraforte(b, r, x, z, dx, 0, 4)
    # laje e saia de telhado entre os andares
    laje(b, r, cx, 5, 3, 6, {"deepslate_tiles": 1})
    for u in range(-4, 5):
        fstair(b, cx, 5, "n", u, 4, 6, "deepslate_tile_stairs") if abs(u) < 4 else None
        for f in "sew":
            fstair(b, cx, 5, f, u, 4, 6, "deepslate_tile_stairs")
    for x in (1, 9):
        b.slab(x, 6, 1, "deepslate_tile_slab")
    caixa(b, r, 2, 2, 8, 8, 7, 10, TEAL)
    vitral_z(b, 4, 6, 7, 9, 2, seed=3)
    vitral_z(b, 5, 5, 10, 10, 2, seed=4)
    for x in (3, 7):  # montantes salientes do vitral
        for y in (7, 8, 9):
            b.set(x, y, 1, "polished_blackstone_wall")
    for x in (4, 5, 6):
        b.stair(x, 10, 1, "polished_blackstone_brick_stairs", "s", top=True)
    for f in "ew":
        for u in (-1, 1):
            janela(b, cx, 5, f, u, 3, 8, 2, arco=False, peitoril=False, seed=8)
    janela(b, cx, 5, "s", 0, 3, 7, 3, seed=9)
    empena_z(b, r, cx, 2, 8, 3, 11)
    vitral_z(b, 5, 5, 12, 13, 2, seed=5)
    b.set(cx, 16, 2, "polished_blackstone_wall")
    b.set(cx, 17, 2, "end_rod", facing_direction=1)
    b.set(cx, 16, 8, "polished_blackstone_wall")
    # torreão no canto de trás
    for y in range(7, 15):
        b.set(8, y, 8, "polished_basalt", pillar_axis="y")
        for p in ((9, 8), (8, 9), (9, 9)):
            put(b, r, p[0], y, p[1], ESCURA)
    for p in ((9, 9), (8, 9), (9, 8)):
        for y in range(4, 7):
            put(b, r, p[0], y, p[1], ESCURA)
    b.stair(9, 3, 9, "deepslate_tile_stairs", "w", top=True)
    for y in (11, 12):
        b.set(9, y, 9, "purple_stained_glass")
    for p, h in (((9, 8), "s"), ((8, 9), "e"), ((9, 9), "n"), ((8, 8), "s")):
        b.stair(p[0], 15, p[1], "deepslate_tile_stairs", h)
    b.set(9, 16, 9, "polished_blackstone_wall")
    # sacada/porta
    portico(b, r, cx, 0, 2, meia=2, alt=3, lanternas=True)
    porta(b, cx, 0, 2)
    for x in (3, 7):
        b.set(x, 2, 2, "purple_stained_glass")
        b.set(x, 3, 2, "purple_stained_glass")
    vazio(b, 3, 1, 3, 7, 5, 7)
    bau(b, 7, 1, 7, "west")
    b.set(3, 1, 7, "bookshelf")
    b.set(3, 2, 7, "black_candle", candles=1, lit=True)
    b.set(3, 1, 6, "barrel", facing_direction=1)
    lanterna(b, cx, 5, 5)
    lanterna(b, cx, 10, 5) if False else None
    for y in (10, 9):
        corrente(b, cx, y, 5) if y == 10 else lanterna(b, cx, y, 5)
    for x in range(3, 8):
        b.set(x, 11, 5, "stripped_dark_oak_log", pillar_axis="x")
    corrente(b, cx, 10, 5)
    return finalizar(b)


def torre_morador1():
    """casa baixa de empenão: água única enorme, ala com vitral e alpendre de lanterna"""
    r = random.Random(51)
    b = Build("shadar_torre_morador1", 11, 14, 11)
    cx = 5
    chao(b, r, cx, 5, 5.6, 5.6)
    # corpo principal (atrás), cumeeira em z
    caixa(b, r, 2, 3, 8, 9, 1, 4, MEDIA, quina="polished_basalt")
    empena_z(b, r, cx, 3, 9, 3, 5)
    vitral_z(b, 4, 6, 5, 6, 3, seed=11)
    vitral_z(b, 5, 5, 7, 7, 3, seed=12)
    vitral_z(b, 4, 6, 2, 3, 9, seed=13)
    b.set(cx, 10, 3, "polished_blackstone_wall")
    b.set(cx, 11, 3, "polished_blackstone_wall")
    b.set(cx, 12, 3, "end_rod", facing_direction=1)
    # ala frontal esquerda (x altos) com vitral alto
    caixa(b, r, 6, 1, 10, 5, 1, 5, ESCURA)
    empena_z(b, r, 8, 1, 4, 1, 6, parede=ESCURA, oco=False)
    vitral_z(b, 7, 9, 2, 5, 1, seed=14)
    vitral_z(b, 8, 8, 6, 6, 1, seed=15)
    for x in (7, 9):
        b.stair(x, 5, 0, "deepslate_tile_stairs", "s", top=True)
    for x in (7, 8, 9):
        b.stair(x, 1, 0, "polished_blackstone_brick_stairs", "s", top=True)
    b.set(8, 8, 1, "polished_blackstone_wall")
    b.set(8, 9, 1, "polished_blackstone_wall")
    # alpendre sobre a entrada
    for y in (1, 2, 3):
        b.set(2, y, 0, "stripped_dark_oak_log" if y > 1 else "polished_blackstone_bricks", **({"pillar_axis": "y"} if y > 1 else {}))
    for x in range(1, 6):
        b.stair(x, 4, 0, "deepslate_tile_stairs", "s")
        b.set(x, 4, 1, "deepslate_tiles")
        b.stair(x, 5, 1, "deepslate_tile_stairs", "s")
        b.set(x, 4, 2, "deepslate_tiles")
        b.set(x, 5, 2, "deepslate_tiles")
    lanterna(b, 3, 3, 1)
    # chaminé/contraforte lateral
    for y in range(1, 9):
        b.set(1, y, 7, "cobbled_deepslate" if y % 3 else "polished_blackstone_bricks")
    b.set(1, 9, 7, "polished_blackstone_wall")
    contraforte(b, r, 1, 3, 1, 0, 3)
    contraforte(b, r, 1, 9, 1, 0, 3)
    contraforte(b, r, 9, 9, -1, 0, 3)
    porta(b, cx, 0, 3)
    for x in (4, 5):
        pass
    b.set(3, 2, 3, "purple_stained_glass")
    janela(b, cx, 6, "w", 0, 3, 2, 2, arco=False, seed=16)
    vazio(b, 3, 1, 4, 7, 4, 8)
    vazio(b, 7, 1, 2, 9, 4, 4)
    for y in (1, 2, 3):  # passagem para a ala
        for z in (4,):
            b.set(6, y, z, "air")
            b.set(8, y, 5, "air") if y < 3 else None
    bau(b, 7, 1, 8, "west")
    b.set(3, 1, 8, "barrel", facing_direction=1)
    b.set(3, 2, 8, "black_candle", candles=2, lit=True)
    b.set(9, 1, 2, "barrel", facing_direction=1)
    cristal(b, 9, 2, 2)
    lanterna(b, cx, 4, 6, False) if False else None
    b.fill(3, 5, 6, 7, 5, 6, "stripped_dark_oak_log", pillar_axis="x")
    lanterna(b, cx, 4, 6)
    b.set(4, 0, 0, "polished_andesite")
    # cristal na soleira
    b.set(0, 0, 1, "amethyst_block")
    cristal(b, 0, 1, 1)
    return finalizar(b)


def torre_morador2():
    """duas caixas empilhadas com recuo, vitrais grandes em cruz e telhado em escada"""
    r = random.Random(61)
    b = Build("shadar_torre_morador2", 11, 20, 11)
    cx = cz = 5
    chao(b, r, cx, cz, 5.6, 5.6)
    paredes(b, r, cx, cz, 3, 1, 6, ESCURA, quina="polished_basalt")
    for y in range(1, 7):
        for sx in (-1, 1):
            for sz in (-1, 1):
                b.set(cx + sx * 3, y, cz + sz * 3, "polished_basalt", pillar_axis="y")
    for sx in (-1, 1):
        contraforte(b, r, cx + sx * 4, cz - 2, -sx, 0, 5, "deepslate_bricks")
        contraforte(b, r, cx + sx * 4, cz + 2, -sx, 0, 5, "deepslate_bricks")

    def cruz(f, hw, y):  # vitral em cruz como no concept
        g = random.Random(y * 5 + "nsew".index(f))
        for u, dy in ((-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):
            fst(b, cx, cz, f, u, hw, y + dy, ("cyan" if u == 0 else g.choice(["purple", "purple", "magenta"])) + "_stained_glass")
        for u in (-1, 0, 1):
            fstair(b, cx, cz, f, u, hw, y - 1, "deepslate_tile_stairs", out=1, top=True)

    for f in "ew":
        cruz(f, 3, 2)
    cruz("s", 3, 2)
    cruz("n", 3, 5) if False else None
    vitral_z(b, 4, 6, 5, 5, 2, seed=21, cores=("purple", "cyan", "purple", "magenta"))
    cornija(b, cx, cz, 3, 7)
    laje(b, r, cx, cz, 3, 7, {"deepslate_tiles": 1})
    beiral(b, cx, cz, 4, 9) if False else None
    for f in "nsew":
        for u in range(-4, 5):
            fstair(b, cx, cz, f, u, 4, 7, "deepslate_tile_stairs")
    paredes(b, r, cx, cz, 2, 8, 11, MEDIA)
    for f in "nsew":
        cruz(f, 2, 9)
    cornija(b, cx, cz, 2, 12)
    laje(b, r, cx, cz, 2, 12, {"deepslate_tiles": 1})
    beiral(b, cx, cz, 3, 13)
    laje(b, r, cx, cz, 2, 13, {"deepslate_tiles": 1})
    agulha(b, r, cx, cz, 2, 14, ingreme=3, haste=2)
    lanterna(b, cx, 11, cz)
    portico(b, r, cx, 0, cz - 3, meia=2, alt=3, lanternas=True)
    porta(b, cx, 0, 2)
    vazio(b, cx - 2, 1, cz - 2, cx + 2, 6, cz + 2)
    bau(b, cx + 2, 1, cz + 2, "west")
    b.set(cx - 2, 1, cz + 2, "barrel", facing_direction=1)
    b.set(cx - 2, 2, cz + 2, "black_candle", candles=2, lit=True)
    b.set(cx - 2, 1, cz + 1, "loom", direction=3)
    lanterna(b, cx, 6, cz)
    return finalizar(b)


# ------------------------------------------------------------------ mercado noturno
def banca(b, r, x0, z0, x1, z1, pano, alt=3, frente="n"):
    """quatro esteios, toldo de lajes em duas cores com saia, balcão com mercadoria"""
    claro, escuro = pano
    for x in (x0, x1):
        for z in (z0, z1):
            for y in range(1, alt + 1):
                b.set(x, y, z, "dark_oak_fence")
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            m = claro if (x - x0) % 2 == 0 else escuro
            if x in (x0, x1) or z in (z0, z1):
                b.slab(x, alt + 1, z, m + "_slab", top=False)
            else:
                b.set(x, alt + 1, z, m + "s" if m.endswith("brick") else {"dark_prismarine": "dark_prismarine",
                      "polished_blackstone": "polished_blackstone", "deepslate_tile": "deepslate_tiles", "warped": "warped_planks"}[m])


def banca_mesa(b, r, x0, x1, z, seed):
    g = random.Random(seed)
    for x in range(x0, x1 + 1):
        b.set(x, 1, z, "barrel" if x in (x0, x1) else "stripped_dark_oak_log",
              **({"facing_direction": 1} if x in (x0, x1) else {"pillar_axis": "x"}))
    itens = ["vela", "cristal", "pote", "vela", "tapete"]
    for x in range(x0 + 1, x1):
        it = g.choice(itens)
        if it == "vela":
            velas(b, x, 2, z, g.randint(2, 4), "purple")
        elif it == "cristal":
            cristal(b, x, 2, z, tipo=g.choice(["amethyst_cluster", "large_amethyst_bud"]))
        elif it == "pote":
            b.set(x, 2, z, "decorated_pot", direction=0)
        else:
            b.set(x, 2, z, "purple_carpet")


def mercado_mercador():
    r = random.Random(71)
    b = Build("shadar_mercado_mercador", 15, 8, 13)
    cx = 7
    chao(b, r, cx, 6, 7.6, 6.6)
    TEALP = ("dark_prismarine", "polished_blackstone")
    ROXO = ("deepslate_tile", "polished_blackstone")
    # bancas da frente
    banca(b, r, 1, 2, 4, 4, TEALP, alt=2)
    banca_mesa(b, r, 1, 4, 2, 1)
    banca(b, r, 10, 1, 13, 3, ROXO, alt=2)
    banca_mesa(b, r, 10, 13, 1, 2)
    # bancas laterais, baixas e separadas do pavilhão
    banca(b, r, 0, 7, 2, 10, ROXO, alt=2)
    banca(b, r, 12, 6, 14, 9, TEALP, alt=2)
    for x, z in ((0, 9), (14, 8)):
        b.set(x, 1, z, "barrel", facing_direction=1)
        cristal(b, x, 2, z)
    # tenda do mercador ao fundo: toldo estreito de duas águas, 3 de vão
    for x in (4, 10):
        for z in (8, 11):
            for y in range(1, 4):
                b.set(x, y, z, "dark_oak_fence")
    for x in range(5, 10):
        for y in (1, 2, 3):
            put(b, r, x, y, 12, MEDIA if y == 1 else ESCURA)
    for x in range(4, 11):
        m = "dark_prismarine" if x % 2 else "polished_blackstone_brick"
        cheio = "dark_prismarine" if x % 2 else "polished_blackstone_bricks"
        b.stair(x, 4, 7, m + "_stairs", "s")
        b.set(x, 4, 8, cheio)
        b.stair(x, 5, 8, m + "_stairs", "s")
        b.set(x, 5, 9, cheio)
        b.slab(x, 6, 9, "polished_blackstone_brick_slab")
        b.set(x, 5, 10, cheio)
        b.stair(x, 5, 11, m + "_stairs", "n")
        b.set(x, 4, 11, cheio)
        b.stair(x, 4, 12, m + "_stairs", "n")
    for y in (1, 2, 3):
        for x in (5, 9):
            if y == 1:
                b.set(x, y, 12, "polished_blackstone_bricks")
            else:
                b.set(x, y, 12, "purple_stained_glass")
    b.set(cx, 3, 12, "cyan_stained_glass")
    b.set(5, 1, 9, "barrel", facing_direction=1)
    cristal(b, 5, 2, 9)
    b.set(9, 1, 9, "barrel", facing_direction=1)
    velas(b, 9, 2, 9, 4, "purple")
    b.set(5, 1, 11, "barrel", facing_direction=1)
    b.set(5, 2, 11, "barrel", facing_direction=2)
    bau(b, 9, 1, 11, "north")
    b.set(8, 1, 11, "barrel", facing_direction=1)
    velas(b, 8, 2, 11, 3, "purple")
    b.set(cx, 1, 11, "amethyst_block")
    cristal(b, cx, 2, 11)
    for x in (6, 8):
        b.set(x, 4, 9, "dark_prismarine" if x % 2 else "polished_blackstone_bricks")
        lanterna(b, x, 3, 9)
    for z in (9, 10):
        for x in (6, 7, 8):
            b.set(x, 1, z, "purple_carpet" if x == 7 else "black_carpet")
    # arco de entrada com lanternas
    for x in (5, 9):
        b.set(x, 1, 0, "polished_blackstone_bricks")
        for y in (2, 3):
            b.set(x, y, 0, "polished_blackstone_wall")
        b.set(x, 4, 0, "polished_blackstone_bricks")
        cristal(b, x, 5, 0)
    for x in (6, 7, 8):
        b.slab(x, 4, 0, "polished_blackstone_brick_slab", top=True)
    lanterna(b, 6, 3, 0)
    lanterna(b, 8, 3, 0)
    # luz nas bancas
    for x, y, z in ((4, 2, 3), (10, 2, 2), (2, 2, 8), (12, 2, 7)):
        b.set(x, y + 1, z, b.get(x, y + 1, z) or "polished_blackstone")
        lanterna(b, x, y, z)
    # caixotes e cristais no chão
    for x, z, m in ((0, 4, "barrel"), (14, 4, "composter"), (3, 6, "barrel")):
        if m == "barrel":
            b.set(x, 1, z, m, facing_direction=1)
        else:
            b.set(x, 1, z, m, composter_fill_level=3)
    for x, z in ((0, 0), (14, 11), (1, 12)):
        b.set(x, 0, z, "amethyst_block")
        cristal(b, x, 1, z)
    DOORS[b.name] = (cx, 0)
    vazio(b, 6, 1, 0, 8, 3, 7)
    vazio(b, 5, 1, 8, 9, 3, 10)
    return finalizar(b)


# ------------------------------------------------------------------ adereços
def obelisco():
    r = random.Random(81)
    b = Build("shadar_obelisco", 9, 12, 5)
    chao(b, r, 4, 2, 4.6, 2.6)
    for x, h in ((1, 10), (7, 8)):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx and dz:
                    b.slab(x + dx, 1, 2 + dz, "polished_blackstone_brick_slab")
                else:
                    put(b, r, x + dx, 1, 2 + dz, ESCURA)
        for y in range(2, h - 1):
            b.set(x, y, 2, "polished_basalt" if y < h - 3 else "polished_blackstone_bricks",
                  **({"pillar_axis": "y"} if y < h - 3 else {}))
        for f, p in (("n", (x, 1)), ("s", (x, 3))):
            b.stair(p[0], 2, p[1], "polished_blackstone_brick_stairs", DENTRO[f])
        b.set(x, h - 1, 2, "chiseled_polished_blackstone")
        b.set(x, h, 2, "polished_blackstone_wall")
        cristal(b, x, h + 1, 2)
    for x, y, e in ((2, 7, "x"), (3, 7, "y"), (3, 6, "x"), (4, 6, "x"), (5, 6, "x"), (5, 5, "y"), (6, 5, "x")):
        corrente(b, x, y, 2, e)
    corrente(b, 4, 5, 2)
    lanterna(b, 4, 4, 2)
    return finalizar(b)


def poste():
    r = random.Random(82)
    b = Build("shadar_poste", 3, 7, 3)
    for x, z in ((1, 1), (0, 1), (2, 1), (1, 0), (1, 2)):
        put(b, r, x, 0, z, PISO)
    b.set(1, 1, 1, "polished_blackstone_bricks")
    for y in (2, 3, 4):
        b.set(1, y, 1, "polished_blackstone_wall")
    b.set(1, 5, 1, "polished_blackstone_wall")
    b.set(0, 5, 1, "polished_blackstone_wall")
    lanterna(b, 0, 4, 1)
    b.set(1, 6, 1, "end_rod", facing_direction=1)
    return finalizar(b)


def ametista():
    r = random.Random(83)
    b = Build("shadar_ametista", 7, 7, 7)
    chao(b, r, 3, 3, 3.6, 3.6, {"tuff": 3, "cobbled_deepslate": 2, "smooth_basalt": 2})
    ROCHA = {"deepslate": 3, "smooth_basalt": 2, "amethyst_block": 2, "calcite": 1}
    alturas = {(3, 3): 4, (2, 3): 3, (3, 4): 2, (4, 3): 2, (4, 4): 1, (2, 2): 1, (3, 2): 1, (1, 3): 1, (5, 2): 1, (1, 5): 1}
    for (x, z), h in alturas.items():
        for y in range(0, h + 1):
            put(b, r, x, y, z, ROCHA) if y else b.set(x, 0, z, "tuff")
        b.set(x, h, z, "amethyst_block" if (x + z) % 3 else "budding_amethyst")
        cristal(b, x, h + 1, z, tipo="amethyst_cluster" if h != 1 or x % 2 else "large_amethyst_bud")
    for (x, y, z), f in (((3, 3, 2), "north"), ((1, 2, 3), "west"), ((4, 3, 3), "east"), ((3, 2, 5), "south")):
        if (x, y, z) not in b.b:
            dx, dz = {"north": (0, 1), "south": (0, -1), "west": (1, 0), "east": (-1, 0)}[f]
            if b.get(x + dx, y, z + dz) not in (None, AIR) and "cluster" not in b.get(x + dx, y, z + dz):
                cristal(b, x, y, z, f)
    return finalizar(b)


def santuario():
    r = random.Random(84)
    b = Build("shadar_santuario", 7, 8, 5)
    chao(b, r, 3, 2, 3.6, 2.6)
    for x in range(1, 6):
        for z in (2, 3):
            put(b, r, x, 1, z, ESCURA)
        b.stair(x, 1, 1, "polished_blackstone_brick_stairs", "s")
    for x in (1, 5):
        for y in (2, 3, 4):
            b.set(x, y, 3, "polished_blackstone_wall")
        b.set(x, 5, 3, "iron_bars")
        velas(b, x, 2, 2, 3 if x == 1 else 4, "white")
    for x, y in ((2, 2), (3, 2), (4, 2), (2, 3), (4, 3)):
        b.set(x, y, 3, "iron_bars" if y == 3 else "polished_blackstone_bricks")
    b.set(3, 3, 3, "crying_obsidian")
    b.set(3, 4, 3, "chiseled_polished_blackstone")
    b.set(2, 4, 3, "polished_blackstone_bricks")
    b.set(4, 4, 3, "polished_blackstone_bricks")
    b.stair(2, 5, 3, "deepslate_tile_stairs", "e")
    b.stair(4, 5, 3, "deepslate_tile_stairs", "w")
    b.set(3, 5, 3, "bone_block")
    b.set(3, 6, 3, "iron_bars")
    b.set(3, 7, 3, "end_rod", facing_direction=1)
    lanterna(b, 3, 2, 2, False)
    return finalizar(b)


def arco():
    r = random.Random(85)
    b = Build("shadar_arco", 9, 10, 3)
    chao(b, r, 4, 1, 4.6, 1.8)
    for x, h in ((1, 7), (7, 5)):
        for y in range(1, h + 1):
            put(b, r, x, y, 1, MEDIA)
        for z in (0, 2):
            contraforte(b, r, x, z, 0, 1 if z == 0 else -1, 3)
    for x, y in ((1, 8), (2, 7), (2, 8), (3, 8), (3, 9), (4, 9)):
        put(b, r, x, y, 1, MEDIA)
    b.stair(2, 6, 1, "deepslate_brick_stairs", "w", top=True)
    b.stair(3, 7, 1, "deepslate_brick_stairs", "w", top=True)
    b.stair(1, 9, 1, "deepslate_tile_stairs", "e")
    b.stair(5, 9, 1, "deepslate_tile_stairs", "w", top=True)
    b.stair(7, 6, 1, "deepslate_brick_stairs", "e")
    b.stair(6, 5, 1, "deepslate_brick_stairs", "e", top=True)
    corrente(b, 4, 8, 1)
    corrente(b, 4, 7, 1)
    lanterna(b, 4, 6, 1)
    for x, z, m in ((5, 0, "deepslate_brick_slab"), (6, 2, "cobbled_deepslate"), (4, 2, "polished_blackstone_brick_slab")):
        b.slab(x, 1, z, m) if m.endswith("slab") else b.set(x, 1, z, m)
    return finalizar(b)


def muro():
    """pedaço de ponte-muralha do concept: parapeito com vão em arco e lanterna"""
    r = random.Random(86)
    b = Build("shadar_muro", 9, 6, 3)
    for x in range(9):
        put(b, r, x, 0, 1, PISO)
        if x in (0, 1, 7, 8):
            for y in (1, 2):
                put(b, r, x, y, 1, MEDIA)
        put(b, r, x, 3, 1, {"deepslate_tiles": 2, "polished_blackstone_bricks": 1})
        b.set(x, 4, 1, "deepslate_brick_wall")
    b.stair(2, 2, 1, "deepslate_brick_stairs", "w", top=True)
    b.stair(6, 2, 1, "deepslate_brick_stairs", "e", top=True)
    for x in (0, 8):
        b.set(x, 4, 1, "polished_blackstone_bricks")
    lanterna(b, 0, 5, 1, False)
    cristal(b, 4, 2, 1, "down")
    return finalizar(b)


# ------------------------------------------------------------------ checagem
APOIO_FACE = {"up": (0, -1, 0), "down": (0, 1, 0), "north": (0, 0, 1), "south": (0, 0, -1), "west": (1, 0, 0), "east": (-1, 0, 0)}
NAO_APOIA = ("lantern", "candle", "carpet", "cluster", "_bud", "end_rod")


def checar(b):
    """sem blocos soltos; apoios; nas casas: boca livre nas 4 rotações, interior, baú"""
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

    def firme(p):
        m = b.get(*p)
        return m not in (None, AIR) and not any(k in m for k in NAO_APOIA)

    for (x, y, z), (n, st) in sorted(b.b.items()):
        st = dict(st)
        if n.endswith(("_carpet", "candle", "decorated_pot")) and not firme((x, y - 1, z)):
            erros.append(f"sem apoio {n} {(x, y, z)}")
        if n.endswith("soul_lantern") and not firme((x, y + 1 if st["hanging"] else y - 1, z)):
            erros.append(f"lanterna sem apoio {(x, y, z)}")
        if "minecraft:block_face" in st:
            d = APOIO_FACE[st["minecraft:block_face"]]
            if not firme((x + d[0], y + d[1], z + d[2])):
                erros.append(f"cristal sem apoio {(x, y, z)}")
        if n.endswith("end_rod") and not (firme((x, y - 1, z)) or b.get(x, y - 1, z) == n):
            erros.append(f"haste sem apoio {(x, y, z)}")
    if b.name in DOORS:
        cx, z0 = DOORS[b.name]
        if (cx, z0) != (b.size[0] // 2, 0):
            erros.append(f"boca fora do lugar {(cx, z0)}")
        for facing in range(4):
            w, d, g = girar(b, facing)
            for z in (0, 1):  # as duas primeiras células para dentro
                W, _, D = b.size
                lx, lz = [(cx, z), (D - 1 - z, cx), (W - 1 - cx, D - 1 - z), (z, W - 1 - cx)][{0: 0, 3: 1, 2: 2, 1: 3}[facing]]
                for y in (1, 2):
                    if g.get((lx, y, lz), (None,))[0] != AIR:
                        erros.append(f"boca obstruída rot{facing} {(lx, y, lz)} {g.get((lx, y, lz))}")
                if g.get((lx, 0, lz), (AIR,))[0] == AIR:
                    erros.append(f"sem piso rot{facing} {(lx, lz)}")
        # interior: ao menos um quadrado 3x3 com 3 de altura, alcançável a pé a partir da boca
        def livre(x, z, alt=2):
            return all((b.get(x, y, z) == AIR or "carpet" in (b.get(x, y, z) or "")) for y in range(1, alt + 1))
        alc, fila = {(cx, 0)}, [(cx, 0)]
        while fila:
            x, z = fila.pop()
            for q in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                if q not in alc and livre(*q):
                    alc.add(q)
                    fila.append(q)
        salas = [(x, z) for x, z in alc if all((x + i, z + j) in alc and livre(x + i, z + j, 3) for i in (-1, 0, 1) for j in (-1, 0, 1))]
        if not salas:
            erros.append("sem sala 3x3x3 alcançável")
        x, y, z = CHESTS[b.name]
        if b.get(x, y, z) != "minecraft:chest" or b.get(x, y + 1, z) not in (AIR, None):
            erros.append(f"baú {CHESTS[b.name]} {b.get(x, y + 1, z)}")
        if not any(q in alc for q in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1))):
            erros.append("baú inalcançável")
        if sum(n == "minecraft:chest" for n, _ in b.b.values()) != 1:
            erros.append("número de baús != 1")
    for e in erros[:12]:
        print("ERRO", b.name, e)
    return not erros


TUDO = [torre_veu, torre_mestre, torre_missoes, torre_guarda, torre_morador1, torre_morador2, mercado_mercador,
        obelisco, poste, ametista, santuario, arco, muro]


# ------------------------------------------------------------------ layout
# +x = esquerda da imagem, -z = primeiro plano. facing: 0 norte(-z), 1 oeste(-x), 2 sul(+z), 3 leste(+x)
P = "shadar_"
PREDIOS = [("torre_veu", -7, 7, 0), ("torre_mestre", 13, 14, 0), ("torre_guarda", 25, 6, 1), ("torre_missoes", 9, -3, 0),
           ("torre_morador1", 22, -9, 0), ("torre_morador2", -22, -6, 3), ("mercado_mercador", -2, -18, 0)]
ADERECOS = [("obelisco", -9, 22, 0), ("obelisco", -19, 15, 1), ("poste", 4, -27, 0), ("poste", -9, -27, 2), ("poste", 1, -7, 0),
            ("poste", 17, 1, 0), ("poste", -12, -15, 2), ("poste", 13, -19, 0), ("ametista", 20, -20, 0), ("ametista", -27, 5, 1),
            ("ametista", 12, -26, 2), ("ametista", -17, -23, 3), ("ametista", 0, 27, 0), ("ametista", 9, 25, 1),
            ("santuario", 0, 19, 0), ("arco", -20, 5, 3), ("arco", 21, 17, 1), ("muro", -20, -15, 0), ("muro", 11, -14, 0),
            ("muro", -9, -6, 1)]
SOLO = {"tuff": 44, "andesite": 24, "cobbled_deepslate": 18, "smooth_basalt": 9, "soul_soil": 5}
CAMINHOS = [((0, -34), (-2, -26), "polished_tuff"), ((-2, -26), (-2, -23), "polished_tuff"),
            ((-2, -26), (6, -18), "tuff_bricks"), ((6, -18), (8, -12), "tuff_bricks"),
            ((8, -12), (2, -7), "polished_andesite"), ((2, -7), (-6, -4), "polished_andesite"),
            ((8, -12), (18, -17), "tuff_bricks"), ((8, -12), (15, -2), "tuff_bricks"), ((15, -2), (17, 8), "tuff_bricks"),
            ((15, -2), (10, 4), "polished_andesite"), ((-6, -4), (-13, -6), "tuff_bricks"), ((-13, -6), (-14, 6), "tuff_bricks"),
            ((2, -7), (2, 6), "polished_tuff"), ((2, 6), (0, 13), "polished_tuff")]
RAIO = 36
NOTAS = ("Enclave escuro: Torre do Véu à direita do eixo de chegada (-z), mercado noturno na frente como único cluster de luz "
         "no chão, casas-torre em meia-lua. Cercar com shadar_mata (espigões e árvores mortas). Só luz fria. "
         "Caminhos com 2 blocos de largura; dx/dz = célula central da construção já girada.")


def caixas_layout(B):
    out = []
    for i, (curto, dx, dz, f) in enumerate(PREDIOS + ADERECOS):
        w, d, g = girar(B[P + curto], f)
        x0, z0 = dx - w // 2, dz - d // 2
        out.append((curto, (x0, z0, x0 + w - 1, z0 + d - 1), i < len(PREDIOS), g, dx, dz, f))
    return out


def layout(B):
    erros, feitos = [], []
    for curto, c, predio, g, *_ in caixas_layout(B):
        if any(math.hypot(x, z) > RAIO - 3 for x in c[0::2] for z in c[1::2]):
            erros.append(f"{curto} {c} fora do footprint")
        for n2, c2, p2 in feitos:
            folga = max(c2[0] - c[2], c[0] - c2[2], c2[1] - c[3], c[1] - c2[3]) - 1
            if folga < (2 if predio and p2 else 1):
                erros.append(f"{curto} {c} encosta em {n2} {c2} (folga {folga})")
        feitos.append((curto, c, predio))
    # frente das portas livre (inclui o posto do NPC)
    cheias = {(c[0] + x, c[1] + z) for _, c, _, g, *_ in caixas_layout(B) for (x, y, z), v in g.items() if y in (1, 2) and v[0] != AIR}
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
    item = lambda i, x, z, f: {"id": P + i, "dx": x, "dz": z, "facing": f}
    L = {"footprint": RAIO, "landmark": P + "torre_veu",
         "buildings": [item(*p) for p in PREDIOS], "props": [item(*p) for p in ADERECOS],
         "ground": [{"block": "minecraft:" + k, "weight": w} for k, w in SOLO.items()],
         "paths": [{"from": list(a), "to": list(c), "block": "minecraft:" + m} for a, c, m in CAMINHOS],
         "notes": NOTAS}
    (ROOT / "art/vilas/shadar_layout.json").write_text(json.dumps(L, ensure_ascii=False, indent=1) + "\n")
    return not erros


# ------------------------------------------------------------------ prévias
CONCEITO = ROOT / "docs/concept/ref_raw/shadar_village_1.webp"
FUNDO = (34, 48, 58)


def folha_vila(builds, path):
    cards = []
    for b in builds:
        im = render(b, 25, 20, 16 if b.size[0] > 8 else 20, bg=(70, 86, 100))
        card = Image.new("RGB", (max(im.width, 150), im.height + 18), (30, 32, 36))
        card.paste(im, (0, 18))
        ImageDraw.Draw(card).text((4, 4), b.name, fill=(255, 255, 255))
        cards.append(card)
    W = 1600
    conceito = Image.open(CONCEITO).convert("RGB").resize((W, 900))
    linhas, linha, larg = [], [], 0
    for im in cards:
        if larg + im.width > W and linha:
            linhas.append(linha)
            linha, larg = [], 0
        linha.append(im)
        larg += im.width + 8
    linhas.append(linha)
    s = Image.new("RGB", (W, 908 + sum(max(i.height for i in l) + 8 for l in linhas)), (30, 32, 36))
    s.paste(conceito, (0, 0))
    y = 908
    for l in linhas:
        x = 0
        for im in l:
            s.paste(im, (x, y))
            x += im.width + 8
        y += max(i.height for i in l) + 8
    s.save(path)


def previa_montada(B):
    """vista no ângulo do concept, com o chão e as trilhas do layout (montar.py usa grama) e o entorno, se já gerado"""
    L = json.loads((ROOT / "art/vilas/shadar_layout.json").read_text())
    props = L["buildings"] + L["props"]
    mata = ROOT / "art/vilas/shadar_mata.json"
    if mata.exists():
        import shadar_mata
        B = B | {b.name: b for b in (f() for f in shadar_mata.TUDO)}
        props += json.loads(mata.read_text())["props"]
    def mancha(x, z):  # mesmo ruído suave do jogo (estruturas.ts), para o chão não virar chuvisco
        h = lambda a, c: (math.sin(a * 127.1 + c * 311.7) * 43758.5453) % 1
        gx, gz = x // 5, z // 5
        sm = lambda t: t * t * (3 - 2 * t)
        fx, fz = sm(x / 5 - gx), sm(z / 5 - gz)
        n = (h(gx, gz) * (1 - fx) + h(gx + 1, gz) * fx) * (1 - fz) + (h(gx, gz + 1) * (1 - fx) + h(gx + 1, gz + 1) * fx) * fz
        k = min(.999, min(1, max(0, (n - .18) / .64)) * .8 + h(x, z) * .2) * sum(SOLO.values())
        for bloco, peso in SOLO.items():
            k -= peso
            if k < 0:
                return bloco
    r = random.Random(3)
    H, Y = 48, 4
    v = Build("previa", 2 * H, 48, 2 * H)
    for x in range(2 * H):
        for z in range(2 * H):
            if math.hypot(x - H, z - H) <= 45:
                v.set(x, Y, z, mancha(x, z))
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
    im = render(v, 6, 21, 15, ground=False, bg=(30, 44, 54))
    from PIL import ImageChops
    box = ImageChops.difference(im, Image.new("RGB", im.size, (30, 44, 54))).getbbox()
    im = im.crop((box[0], box[1] - 20, box[2], box[3]))
    conceito = Image.open(CONCEITO).convert("RGB").resize((im.width, round(im.width * 9 / 16)))
    s = Image.new("RGB", (im.width, conceito.height + im.height + 8), (30, 32, 36))
    s.paste(conceito, (0, 0))
    s.paste(im, (0, conceito.height + 8))
    s.save(ROOT / "art/vilas/previews/shadar_vila_montada.png")


if __name__ == "__main__":
    prev = ROOT / "art/vilas/previews"
    builds, ok = [], True
    for f in TUDO:
        b = f()
        ok &= checar(b)
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        sheet(b, prev / f"{b.name}.png", scale=20 if b.size[0] > 7 else 30, cut=4 if b.name in DOORS else b.size[1])
        builds.append(b)
        print(b.name, b.size, "baú", CHESTS.get(b.name), sum(n != AIR for n, _ in b.b.values()), "blocos +", sum(n == AIR for n, _ in b.b.values()), "ar")
    folha_vila(builds, prev / "shadar_vila.png")
    ok &= layout({b.name: b for b in builds})
    previa_montada({b.name: b for b in builds})
    print("OK" if ok else "FALHOU")
    sys.exit(0 if ok else 1)
