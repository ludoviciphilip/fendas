"""Entorno dos Postos do Alto Vento: paredões com patamares de grama, quedas d'água de vidro, agulhas de rocha e
abetos castigados pelo vento, como no ventano_village_1.webp. Gera as estruturas e ventano_mata.json.
Frente da estrutura (-z) = lado voltado para a vila. A entrada (-z da vila) fica aberta.
Rodar: /usr/bin/python3 art/vilas/ventano_mata.py
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, girar, sheet, ROOT

AIR = "minecraft:air"
SUB = 6  # camadas enterradas: o terreno fora do footprint é inclinado


def pick(r, pesos):
    return r.choices(list(pesos), list(pesos.values()))[0]


def rocha(r, x, y, z, fase):
    """estratos ondulados: cinza, andesito, tufo e uma veia clara de calcita"""
    faixa = int((y + 1.6 * math.sin((x + fase) * .5) + z * .3) // 3) % 6
    return pick(r, [{"deepslate": 3, "tuff": 3, "cobbled_deepslate": 1}, {"tuff": 7, "cobblestone": 1}, {"stone": 5, "andesite": 1},
                    {"tuff": 4, "deepslate": 2}, {"stone": 3, "cobblestone": 3, "tuff": 1}, {"andesite": 5, "stone": 2}][faixa]) if y > 9 else \
        pick(r, {"deepslate": 5, "cobbled_deepslate": 2, "tuff": 2})


def patamar(b, r, x, y, z):
    """topo de coluna virado para o céu: grama sobre terra, com mato"""
    if math.sin(x * .55 + y * .9) + math.sin(z * .8 - y * .35) < .15:
        return
    b.set(x, y, z, "grass_block")
    if y > 1:
        b.set(x, y - 1, z, "dirt")
    if y > 2 and r.random() < .5:
        b.set(x, y - 2, z, pick(r, {"dirt": 2, "coarse_dirt": 1}))
    if r.random() < .45 and y + 1 < b.size[1] and (x, y + 1, z) not in b.b:
        b.set(x, y + 1, z, r.choice(["short_grass", "short_grass", "fern"]))


def abeto(b, r, x, y, z, h):
    """abeto torto pelo vento, sobre o patamar em y"""
    b.set(x, y, z, "grass_block")
    for k in range(1, h):
        b.set(x, y + k, z, "spruce_log", pillar_axis="y")
    for k in range(2, h + 2):
        raio = 0 if k >= h else (2 if (h - k) % 2 == 0 and h - k > 1 else 1)
        for dx in range(-raio, raio + 1):
            for dz in range(-raio, raio + 1):
                if abs(dx) + abs(dz) > raio or (dx < -1):  # o vento poda um lado
                    continue
                p = (x + dx, y + k, z + dz)
                if all(0 <= q < s for q, s in zip(p, b.size)) and p not in b.b:
                    b.set(*p, "spruce_leaves", persistent_bit=True, update_bit=False)


def queda(b, altura, x, w):
    """lâmina d'água de vidro encostada na frente da rocha"""
    for dx in range(w):
        col = x + dx
        zs = [z for (cx, z), a in altura.items() if cx == col]
        if not zs:
            continue
        z0 = min(zs)
        for z in range(z0, b.size[2]):  # desce do primeiro patamar alto
            if altura.get((col, z), 0) > b.size[1] * .5:
                break
        topo = min(altura.get((x + i, z), 0) or altura.get((col, z), 0) for i in range(-1, w + 1))
        for zz in range(z0, z):
            altura[col, zz] = min(altura.get((col, zz), 1), SUB + 1)
        for zz in range(0, z):
            for y in range(SUB + 2, b.size[1]):
                b.b.pop((col, y, zz), None)
        if z < 1:
            continue
        for y in range(SUB, topo + 1):
            b.set(col, y, z - 1, "white_stained_glass" if (y * 31 + col * 17 + y * y * col) % 11 < 2 else "light_blue_stained_glass")
        b.set(col, SUB, max(0, z - 2), "light_blue_stained_glass")


def paredao(name, seed, w, h, d, agua=None, arvores=2):
    r = random.Random(seed)
    b = Build(name, w, SUB + h, d)
    fase = r.random() * 9
    # colunas em blocos de 2-3 de largura: fendas verticais e patamares limpos, não ruído
    faixas, x = [], 0
    while x < w:
        lw = r.choice([2, 2, 3])
        faixas.append((x, min(w, x + lw)))
        x += lw
    altura = {}
    for i, (x0, x1) in enumerate(faixas):
        crista = r.uniform(.78, 1.0)
        recuo = r.randint(0, 2)
        degraus = [r.uniform(.14, .3), r.uniform(.4, .58), r.uniform(.66, .8), 1.0]
        for x in range(x0, x1):
            ponta = min(1.0, .86 + min(x, w - 1 - x) / 14)
            for z in range(recuo, d):
                t = min(3, int((z - recuo) * 4 / max(1, d - recuo - 2)))
                costas = (1, 1, 1) if z < d - 3 else (.84, .84, .84) if z == d - 3 else (.64, .7, .6) if z == d - 2 else (.4, .46, .36)
                alt = int((h - 2) * crista * degraus[t] * ponta * costas[i % 3]) + (1 if r.random() < .12 else 0)
                altura[x, z] = SUB + max(1, min(h - 2, alt))
    for (x, z), alt in altura.items():
        for y in range(alt + 1):
            b.set(x, y, z, rocha(r, x, y, z, fase))
    if agua is not None:
        pass  # quedas de vidro removidas: no conjunto liam como faixas azuis
    livres = []
    for (x, z), alt in sorted(altura.items()):
        if "glass" in (b.get(x, alt, z) or "") or (x, alt, z) not in b.b:
            continue
        frente = altura.get((x, z - 1), 0)
        if frente < alt - 1 or z >= d - 3:
            patamar(b, r, x, alt, z)
            if 1 < x < w - 2 and 1 < z < d - 2:
                livres.append((x, alt, z))
    r.shuffle(livres)
    postos = []
    for x, y, z in livres:
        if len(postos) >= arvores:
            break
        if y + 8 < b.size[1] + 3 and y > SUB + 4 and all(abs(x - a) > 4 for a, _ in postos):
            ht = min(6, b.size[1] - y - 2)
            if ht >= 4:
                for yy in range(y + 1, y + 3):
                    b.b.pop((x, yy, z), None)
                abeto(b, r, x, y, z, ht)
                postos.append((x, z))
    # trepadeiras de folhagem caindo das quinas
    for x, y, z in livres[::5]:
        for k in range(1, r.randint(2, 4)):
            p = (x, y - k, z - 1)
            if z > 0 and p not in b.b and (x, y - k, z) in b.b and y - k > SUB:
                b.set(*p, "azalea_leaves", persistent_bit=True, update_bit=False)
    return b


def agulha(name, seed, s, h):
    """pináculo em degraus com capa de grama e um abeto"""
    r = random.Random(seed)
    b = Build(name, s, SUB + h, s)
    c = s // 2
    fase = r.random() * 9
    topo = SUB + h - 8
    partes = [(c, c, topo, c - .6), (c - 2, c + 1, SUB + int(h * .42), 2.3), (c + 2, c - 1, SUB + int(h * .25), 2.2)]
    for px, pz, alt, raio in partes:
        for y in range(alt + 1):
            t = max(0, y - SUB) / max(1, alt - SUB)
            k = raio * (1 - .55 * t) + (.45 if (y // 4) % 2 else 0)
            for x in range(s):
                for z in range(s):
                    if math.hypot(x - px, z - pz) <= k:
                        b.set(x, y, z, rocha(r, x, y, z, fase))
    for x in range(s):
        for z in range(s):
            ys = [y for y in range(SUB + h) if (x, y, z) in b.b]
            if ys and max(ys) > SUB + 2:
                patamar(b, r, x, max(ys), z)
    for yy in range(topo + 1, topo + 3):
        b.b.pop((c, yy, c), None)
    abeto(b, r, c, topo, c, 6)
    return b


W = 15  # largura dos paredões
TUDO = [lambda: paredao("ventano_paredao_alto1", 5, W, 33, 11, agua=9, arvores=2),
        lambda: paredao("ventano_paredao_alto2", 17, W, 29, 11, arvores=2),
        lambda: paredao("ventano_paredao_medio1", 29, W, 24, 10, agua=3),
        lambda: paredao("ventano_paredao_medio2", 43, W, 20, 10),
        lambda: paredao("ventano_paredao_baixo", 57, W, 15, 9, arvores=1),
        lambda: agulha("ventano_agulha1", 61, 9, 32), lambda: agulha("ventano_agulha2", 73, 7, 26)]

# (id, dx, dz, facing). facing 0: frente para -z (fundo); 1: frente para -x (lado +x); 3: frente para +x (lado -x)
PECAS = [("paredao_alto1", 7, 43, 0), ("paredao_alto2", -8, 43, 0),
         ("paredao_alto2", 22, 42, 0), ("paredao_alto1", -23, 42, 0),
         ("paredao_medio1", 36, 35, 0), ("paredao_medio1", -37, 35, 0),
         ("paredao_medio1", 43, 20, 1), ("paredao_medio2", -43, 20, 3),
         ("paredao_medio2", 43, 6, 1), ("paredao_medio1", -43, 6, 3),
         ("paredao_medio2", 43, -8, 1), ("paredao_medio1", -43, -7, 3),
         ("paredao_baixo", 42, -23, 1), ("paredao_baixo", -42, -23, 3),
         ("agulha1", 30, 27, 0), ("agulha1", -29, 27, 0), ("agulha2", 36, -34, 0), ("agulha2", -36, -34, 0),
         ("agulha2", 26, -39, 0), ("agulha2", -25, -38, 1)]


def cheios(B, curto, dx, dz, facing, dy=0):
    w, d, g = girar(B["ventano_" + curto], facing)
    return {(dx - w // 2 + x, y + dy, dz - d // 2 + z) for (x, y, z), v in g.items() if v[0] != AIR}


def soltos(b):
    cheio = {p for p, (n, _) in b.b.items() if n != AIR}
    visto = {p for p in cheio if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheio and q not in visto:
                visto.add(q)
                fila.append(q)
    return sorted(cheio - visto)


if __name__ == "__main__":
    A = {b.name: b for b in (f() for f in TUDO)}
    ok = True
    for b in A.values():
        # mato que ficou sem chão
        for (x, y, z), (n, _) in sorted(b.b.items()):
            assert not n.endswith(("short_grass", "fern")) or b.get(x, y - 1, z) == "minecraft:grass_block", (b.name, x, y, z)
        s = soltos(b)
        ok &= not s
        print(b.name, b.size, len(b.b), "soltos:", len(s), s[:4])
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        sheet(b, ROOT / f"art/vilas/previews/{b.name}.png", scale=10, cut=b.size[1])
    from ventano import TUDO as CASAS, PREDIOS, ADERECOS
    B = {b.name: b for b in (f() for f in CASAS)}
    casas = set()
    for c in PREDIOS + ADERECOS:
        casas |= {(x, z) for x, _, z in cheios(B, *c)}
    props = []
    for curto, dx, dz, facing in PECAS:
        col = {(x, z) for x, _, z in cheios(A, curto, dx, dz, facing)}
        bate = casas & col
        if bate:
            ok = False
            print("ERRO", curto, dx, dz, "encosta na vila em", sorted(bate)[:4])
        if max(max(abs(x), abs(z)) for x, z in col) > 48:
            ok = False
            print("ERRO", curto, dx, dz, "passa de 48")
        props.append({"id": "ventano_" + curto, "dx": dx, "dz": dz, "dy": -SUB, "facing": facing})
    (ROOT / "art/vilas/ventano_mata.json").write_text(json.dumps({"props": props}, indent=1) + "\n")
    print(len(props), "peças no entorno", "OK" if ok else "FALHOU")
    sys.exit(0 if ok else 1)
