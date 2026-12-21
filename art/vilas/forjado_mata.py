"""Entorno da vila Forjado: paredões de montanha com veios de minério e musgo, boca de mina escorada,
passarela de trilho na rocha e agulhas. Gera as estruturas e forjado_mata.json. Frente (-z) de cada peça = lado da vila.
Rodar: /usr/bin/python3 art/vilas/forjado_mata.py [--sem-previa]
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vila_kit import Build, girar, sheet, ROOT

SUB = 6  # camadas enterradas: o terreno cai fora da clareira
W, D = 19, 13
# estratos escuros (como na caverna do concept), para o cobre saltar na frente
ESTRATOS = [{"deepslate": 8, "cobbled_deepslate": 2}, {"tuff": 5, "deepslate": 3, "cobbled_deepslate": 2},
            {"cobbled_deepslate": 6, "deepslate": 3, "blackstone": 1}, {"blackstone": 3, "basalt": 3, "deepslate": 3},
            {"deepslate": 6, "polished_basalt": 1, "tuff": 2}]
MINERIOS = ["copper_ore", "deepslate_copper_ore", "deepslate_iron_ore", "deepslate_copper_ore", "deepslate_gold_ore", "raw_copper_block"]


def pick(r, pesos):
    return r.choices(list(pesos), list(pesos.values()))[0]


def rocha(b, r, x, y, z, fase):
    faixa = int((y + 1.6 * math.sin((x + fase) * .5) + z * .3) // 3) % len(ESTRATOS)
    m = pick(r, ESTRATOS[faixa])
    b.set(x, y, z, m, **({"pillar_axis": "y"} if m in ("deepslate", "polished_basalt", "basalt") else {}))


def veios(b, r, n, ymin, ymax):
    """manchas de minério na face voltada para a vila"""
    face = {}
    for x, y, z in sorted(b.b):
        if ymin <= y <= ymax and b.b[x, y, z][0] != "minecraft:air" and (x, z) not in face.get(y, {}):
            face.setdefault(y, {})[x, z] = 1
    frente = [(x, y, z) for (x, y, z) in sorted(b.b) if ymin <= y <= ymax and z and (x, y, z - 1) not in b.b and b.b[x, y, z][0] != "minecraft:air"]
    for x, y, z in r.sample(frente, min(n, len(frente))):
        m = r.choice(MINERIOS)
        for dx, dy, dz in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (1, 1, 0), (0, 0, 1)):
            q = (x + dx, y + dy, z + dz)
            if q in b.b and b.b[q][0] != "minecraft:air" and r.random() < .75:
                b.set(*q, m)


def musgo(b, r, chance):
    topos = [(x, y, z) for (x, y, z), (n, _) in sorted(b.b.items()) if y > SUB + 1 and n != "minecraft:air" and y + 1 < b.size[1] and (x, y + 1, z) not in b.b]
    for x, y, z in topos:
        if r.random() < chance and not any(k in b.get(x, y, z) for k in ("rail", "lantern", "fence", "vine", "planks", "log")):
            b.set(x, y, z, "moss_block")
            if r.random() < .4:
                b.set(x, y + 1, z, "moss_carpet")


def cipos(b, r, n):
    """cipós escorrendo na face da frente"""
    frente = [(x, y, z) for (x, y, z), (nome, _) in sorted(b.b.items()) if y > SUB + 5 and z and (x, y, z - 1) not in b.b and "ore" not in nome
              and not any(k in nome for k in ("air", "vine", "lantern", "rail", "fence", "carpet", "planks", "log"))]
    for x, y, z in r.sample(frente, min(n, len(frente))):
        for i in range(r.randint(2, 6)):
            m = b.get(x, y - i, z)
            if m is None or "ore" in m or b.get(x, y - i, z - 1) is not None or any(k in m for k in ("air", "carpet", "fence", "vine")):
                break
            b.set(x, y - i, z - 1, "vine", vine_direction_bits=1)


def massa(b, r, alturas, fase):
    for (x, z), alt in alturas.items():
        for y in range(SUB + alt):
            rocha(b, r, x, y, z, fase)


def perfil(r, h, baixa_esq=1.0, baixa_dir=1.0):
    """altura por coluna: terraços que sobem para o fundo, com lascas; baixa_* achata uma ponta"""
    picos = [(r.uniform(2, W - 3), r.uniform(.7, 1.0)) for _ in range(3)] + [(W / 2 + r.uniform(-4, 4), 1.0)]
    out = {}
    degraus = [.12, .2, .34, .38, .55, .6, .76, .82, .95, 1, .92, .8, .65]
    for x in range(W):
        crista = max(a * max(.45, 1 - abs(x - p) / 7) for p, a in picos)
        t = x / (W - 1)
        caida = baixa_esq + (baixa_dir - baixa_esq) * t
        for z in range(D):
            alt = h * crista * caida * degraus[z] + r.choice([-2, -1, 0, 0, 0, 1, 2])
            if z > 4 and r.random() < .06:
                alt += r.randint(2, 5)
            borda = min(x, W - 1 - x)
            if borda < 3:  # pontas rasgadas: a peça não termina numa face lisa
                alt -= r.randint(0, 9 - 3 * borda)
            if z == 0 and r.random() < .55:
                continue
            out[x, z] = max(1, min(h - 1, int(alt)))
    return out


def paredao(name, seed, h, esq=1.0, dir_=1.0):
    r = random.Random(seed)
    b = Build(name, W, SUB + h + 2, D)
    massa(b, r, perfil(r, h, esq, dir_), r.random() * 9)
    veios(b, r, 7, SUB + 1, SUB + h - 4)
    musgo(b, r, .06)
    cipos(b, r, 9)
    return b


def mina():
    """boca de mina: galeria 5x5 com escoras de madeira, trilho, lanternas e minério"""
    r = random.Random(61)
    h = 22
    b = Build("forjado_mina", W, SUB + h + 2, D)
    alt = perfil(r, h)
    for x in range(4, 15):
        for z in range(D):
            alt[x, z] = max(alt.get((x, z), 0), min(h - 1, 8 + z // 2 + r.randint(0, 2)))
    massa(b, r, alt, 2.0)
    veios(b, r, 10, SUB + 1, SUB + h - 5)
    musgo(b, r, .05)
    cipos(b, r, 6)
    cx = W // 2
    for x in range(cx - 2, cx + 3):
        for z in range(0, D - 2):
            for y in range(SUB + 1, SUB + 6):
                b.set(x, y, z, "air")
            b.set(x, SUB, z, "cobblestone" if r.random() < .3 else "cobbled_deepslate")
            if b.get(x, SUB + 6, z) is None:
                rocha(b, r, x, SUB + 6, z, 2.0)
    for x in range(cx - 4, cx + 5):  # recorte na rocha para o portal aparecer de frente
        for y in range(SUB + 1, b.size[1]):
            b.b.pop((x, y, 0), None)
        b.set(x, SUB, 0, "cobblestone" if r.random() < .3 else "cobbled_deepslate")
    for z in (1, 5, 9):  # escoras
        lados = (cx - 4, cx - 3, cx + 3, cx + 4) if z == 1 else (cx - 3, cx + 3)
        for x in lados:
            for y in range(SUB + 1, SUB + 6):
                b.set(x, y, z, "stripped_spruce_log" if z == 1 else "spruce_log", pillar_axis="y")
            b.set(x, SUB, z, "cobbled_deepslate")
        for x in range(cx - 4 if z == 1 else cx - 3, cx + (5 if z == 1 else 4)):
            b.set(x, SUB + 6, z, "stripped_spruce_log" if z == 1 else "dark_oak_log", pillar_axis="x")
        for x, lado in ((cx - 2, "w"), (cx + 2, "e")):
            b.stair(x, SUB + 5, z, "spruce_stairs", lado, top=True)
    for x in range(cx - 4, cx + 5):
        b.set(x, SUB + 7, 1, "spruce_log", pillar_axis="x")
    for x in (cx - 4, cx + 4):
        b.set(x, SUB + 5, 0, "lantern", hanging=True)
        b.set(x, SUB + 6, 0, "spruce_planks")
    for z in range(D - 2):
        b.set(cx, SUB, z, "cobbled_deepslate")
        b.set(cx, SUB + 1, z, "rail", rail_direction=0)
    for z in (1, 5):
        b.set(cx - 1, SUB + 5, z, "lantern", hanging=True)
    for x, y, z, m in ((cx - 2, 1, 9, "raw_copper_block"), (cx - 2, 2, 9, "copper_ore"), (cx + 2, 1, 8, "raw_iron_block"), (cx + 2, 1, 7, "barrel")):
        b.set(x, SUB + y, z, m, **({"facing_direction": 1} if m == "barrel" else {}))
    for x in range(cx - 2, cx + 3):  # fundo escuro com veio
        for y in range(SUB + 1, SUB + 6):
            b.set(x, y, D - 2, r.choice(["blackstone", "blackstone", "deepslate_copper_ore"]))
    return b


def passarela():
    """paredão com passarela de trilho sobre mãos-francesas, como as do fundo do concept"""
    r = random.Random(77)
    h = 24
    b = Build("forjado_passarela", W, SUB + h + 2, D)
    alt = perfil(r, h)
    for x in range(W):
        for z in range(4):
            alt.pop((x, z), None)
            if z < 2 and r.random() < .5:
                alt[x, z] = r.randint(1, 2)
        for z in range(4, D):
            alt[x, z] = max(alt.get((x, z), 1), min(h - 1, 10 + (z - 4) * 2 + r.randint(-1, 2)))
    massa(b, r, alt, 5.0)
    veios(b, r, 8, SUB + 1, SUB + h - 4)
    musgo(b, r, .05)
    y = SUB + 9
    for x in range(W):
        for z in (2, 3):
            b.set(x, y, z, "spruce_planks" if (x + z) % 5 else "dark_oak_planks")
        b.set(x, y + 1, 3, "rail", rail_direction=1)
        b.set(x, y + 1, 2, "spruce_fence")
    for x in (2, 9, 16):
        for yy in range(0, y):
            b.set(x, yy, 2, "spruce_log", pillar_axis="y")
        b.set(x, y - 1, 3, "spruce_log", pillar_axis="z")
        b.set(x, y + 2, 2, "lantern", hanging=False)
    cipos(b, r, 5)
    for (x, yy, z), (n, _) in sorted(b.b.items()):
        if n == "minecraft:spruce_fence":
            b.set(x, yy, z, n, **{"minecraft:connection_east": x + 1 < W, "minecraft:connection_west": x > 0,
                                  "minecraft:connection_north": False, "minecraft:connection_south": False})
    return b


def agulha(name, seed, s, h):
    r = random.Random(seed)
    b = Build(name, s, SUB + h + 1, s)
    c = s // 2
    fase = r.random() * 9
    for px, pz, hh, raio in [(c, c, h - 1, c - .3)] + [(c + dx, c + dz, int(h * f), 2.2) for dx, dz, f in ((-2, 1, .55), (2, -1, .4))]:
        ix, iz = r.uniform(-1.2, 1.2), r.uniform(-1.2, 1.2)
        for y in range(SUB + hh):
            t = max(0, y - SUB) / max(1, hh)
            k = raio * (1 - t) ** .7 + .2
            ox, oz = round(px + ix * t), round(pz + iz * t)
            for x in range(s):
                for z in range(s):
                    if math.hypot(x - ox, z - oz) <= k + (r.random() - .5) * .9 or (x, z) == (ox, oz):
                        rocha(b, r, x, y, z, fase)
            if y and (ox, y - 1, oz) not in b.b:
                rocha(b, r, ox, y - 1, oz, fase)
    veios(b, r, 2, SUB + 1, SUB + h // 2)
    musgo(b, r, .2)
    return b


TUDO = [lambda: paredao("forjado_paredao_alto", 5, 28), lambda: paredao("forjado_paredao_medio", 19, 22),
        lambda: paredao("forjado_paredao_ponta_e", 29, 22, .25, 1.0), lambda: paredao("forjado_paredao_ponta_d", 41, 22, 1.0, .25),
        mina, passarela, lambda: agulha("forjado_agulha1", 23, 9, 19), lambda: agulha("forjado_agulha2", 37, 7, 13)]

# (id, dx, dz, facing). facing 0: frente para -z (fundo); 1: para -x (lado +x); 3: para +x (lado -x)
ANEL = [("paredao_alto", -10, 41, 0), ("paredao_alto", 9, 41, 0), ("passarela", -28, 39, 0), ("paredao_medio", 28, 40, 0),
        ("paredao_medio", 38, 36, 1), ("paredao_alto", 41, 19, 1), ("passarela", 40, 1, 1), ("paredao_ponta_d", 41, -17, 1),
        ("paredao_medio", -38, 36, 3), ("paredao_alto", -41, 24, 3), ("mina", -40, 6, 3), ("paredao_ponta_e", -41, -13, 3),
        ("agulha1", 37, -31, 0), ("agulha2", 29, -38, 1), ("agulha2", -37, -29, 2), ("agulha1", -28, -38, 3),
        ("agulha2", 27, 30, 0), ("agulha2", -27, 29, 2)]


def cheios(B, curto, dx, dz, facing):
    w, d, g = girar(B["forjado_" + curto], facing)
    return {(dx - w // 2 + x, dz - d // 2 + z) for (x, y, z), v in g.items() if v[0] != "minecraft:air"}


def checar(b):
    cheio = {p for p, (n, _) in b.b.items() if n != "minecraft:air"}
    visto = {p for p in cheio if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheio and q not in visto:
                visto.add(q)
                fila.append(q)
    erros = [f"solto {p} {b.get(*p)}" for p in sorted(cheio - visto)]
    for (x, y, z), (n, _) in b.b.items():
        if n in ("minecraft:gravel", "minecraft:rail", "minecraft:moss_carpet") and b.get(x, y - 1, z) in (None, "minecraft:air"):
            erros.append(f"sem apoio {n} {(x, y, z)}")
    for e in erros[:8]:
        print("ERRO", b.name, e)
    return not erros


if __name__ == "__main__":
    A = {b.name: b for b in (f() for f in TUDO)}
    ok = True
    for b in A.values():
        ok &= checar(b)
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        if "--sem-previa" not in sys.argv:
            sheet(b, ROOT / f"art/vilas/previews/{b.name}.png", scale=11, cut=SUB + 4)
        print(b.name, b.size, sum(n != "minecraft:air" for n, _ in b.b.values()))
    from forjado import TUDO as CASAS, PREDIOS, ADERECOS
    B = {b.name: b for b in (f() for f in CASAS)}
    casas = set()
    for c in PREDIOS + ADERECOS:
        casas |= cheios(B, *c)
    props = []
    for curto, dx, dz, facing in ANEL:
        cel = cheios(A, curto, dx, dz, facing)
        if casas & cel:
            print("ERRO entorno encosta na vila", curto, (dx, dz), sorted(casas & cel)[:4]); ok = False
        if any(max(abs(x), abs(z)) > 48 for x, z in cel):
            print("ERRO entorno passa de 48", curto, (dx, dz), max(max(abs(x), abs(z)) for x, z in cel)); ok = False
        props.append({"id": "forjado_" + curto, "dx": dx, "dz": dz, "dy": -SUB, "facing": facing})
    (ROOT / "art/vilas/forjado_mata.json").write_text(json.dumps({"footprint": 38, "props": props}, indent=1) + "\n")
    print(len(props), "peças no anel", "OK" if ok else "FALHOU")
    sys.exit(0 if ok else 1)
