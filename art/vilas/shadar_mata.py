"""Entorno do enclave Shadar: paredões com beiral e estalactites, agulhas de rocha negra e árvores mortas, para
recriar na superfície a caverna do concept (shadar_village_1.webp). Gera as estruturas e shadar_mata.json.
Frente da estrutura (-z) = lado voltado para a vila. A entrada (-z da vila) fica aberta.
Rodar: /usr/bin/python3 art/vilas/shadar_mata.py
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, girar, sheet, ROOT

SUB = 4  # camadas enterradas, para o pé alcançar o terreno que cai fora da clareira


def rocha(r, x, y, z, fase):
    """estratos horizontais ondulados: cada faixa com um tom, para o paredão não virar mancha preta"""
    faixa = int((y + 1.4 * math.sin((x + fase) * .55) + z * .25) // 3) % 5
    pesos = [{"deepslate": 6, "blackstone": 3}, {"blackstone": 1}, {"blackstone": 7, "basalt": 2},
             {"blackstone": 6, "smooth_basalt": 2}, {"basalt": 3, "blackstone": 6}][faixa]
    return r.choices(list(pesos), list(pesos.values()))[0]


def cristais(b, r, n, ymin):
    """tufos de ametista na face voltada para a vila (-z), apoiados no bloco atrás"""
    faces = [(x, y, z) for (x, y, z) in sorted(b.b) if y >= ymin and z > 0 and (x, y, z - 1) not in b.b and b.b[x, y, z][0] != "minecraft:cobbled_deepslate_wall"]
    for x, y, z in r.sample(faces, min(n, len(faces))):
        b.set(x, y, z, "amethyst_block")
        b.set(x, y, z - 1, "amethyst_cluster", **{"minecraft:block_face": "north"})
        for dx, dy in ((1, 0), (0, -1)):
            if (x + dx, y + dy, z) in b.b:
                b.set(x + dx, y + dy, z, "amethyst_block")
                if (x + dx, y + dy, z - 1) not in b.b and r.random() < .7:
                    b.set(x + dx, y + dy, z - 1, "large_amethyst_bud", **{"minecraft:block_face": "north"})


def paredao(name, seed, w, h, d):
    r = random.Random(seed)
    b = Build(name, w, SUB + h, d)
    fase = r.random() * 9
    picos = [(r.uniform(1, w - 2), r.uniform(.6, 1.0)) for _ in range(4)] + [(w / 2 + r.uniform(-3, 3), 1.0)]
    altura = {}
    for x in range(w):
        crista = max(a * max(0.25, 1 - abs(x - p) / 5.5) for p, a in picos)
        for z in range(d):
            borda = min(1, min(x, w - 1 - x) / 3 + .35)
            frente = [.14, .24, .36, .42, .62, .72, .9, 1, .95, .75, .5, .3, .2][min(12, z * 11 // max(1, d - 1))]
            alt = h * crista * frente * borda + r.choice([-2, -1, 0, 0, 1, 2])
            if z > 3 and r.random() < .09:
                alt += r.randint(3, 6)  # lascas pontudas
            if z == 0 and r.random() < .5:
                continue
            altura[x, z] = max(1, min(h - 1, int(alt)))
    for (x, z), alt in altura.items():
        for y in range(SUB + alt):
            b.set(x, y, z, rocha(r, x, y, z, fase))
    # beiral de caverna: lábios saindo para a frente no alto, com estalactites penduradas
    for x in range(1, w - 1):
        topo = altura.get((x, 7), 0)
        if topo < h * .45:
            continue
        y0 = SUB + int(topo * .82)
        saida = r.randint(2, 4)
        for z in range(7 - saida, 7):
            esp = 1 + (z - (7 - saida))
            for y in range(y0 - min(2, esp - 1), y0 + 2):
                if y < b.size[1]:
                    b.set(x, y, z, rocha(r, x, y, z, fase))
        z = 7 - saida + r.randint(0, 1)
        if r.random() < .55:
            baixo = y0 - min(2, z - (7 - saida))
            n = r.randint(1, 4)
            for i in range(1, n + 1):
                if (x, baixo - i, z) in b.b or baixo - i <= SUB + 4:
                    break
                b.set(x, baixo - i, z, "blackstone" if i < n - 1 else "cobbled_deepslate_wall")
    cristais(b, r, 3, SUB + 1)
    for p, (n, st) in list(b.b.items()):
        if n == "minecraft:cobbled_deepslate_wall":
            b.set(*p, "cobbled_deepslate_wall", wall_post_bit=True)
    return b


def agulha(name, seed, s, h):
    r = random.Random(seed)
    b = Build(name, s, SUB + h, s)
    c = s // 2
    fase = r.random() * 9
    for px, pz, hh, raio in [(c, c, h - 1, c - .5)] + [(c + dx, c + dz, int(h * f), 2.4) for dx, dz, f in ((-3, 1, .55), (3, -1, .4), (1, 3, .3))]:
        ix, iz = r.uniform(-1.6, 1.6), r.uniform(-1.6, 1.6)
        for y in range(SUB + hh):
            t = max(0, y - SUB) / max(1, hh)
            k = raio * (1 - t) ** .75 + .15
            ox, oz = round(px + ix * t), round(pz + iz * t)
            for x in range(s):
                for z in range(s):
                    if math.hypot(x - ox, z - oz) <= k + (r.random() - .5) * .9 or (x, z) == (ox, oz):
                        b.set(x, y, z, rocha(r, x, y, z, fase))
            if y and (ox, y - 1, oz) not in b.b:  # inclinação: mantém o núcleo contínuo
                b.set(ox, y - 1, oz, "blackstone")
    cristais(b, r, 1, SUB + 2)
    return b


def arvore_morta(name, seed, h):
    r = random.Random(seed)
    s = 13
    b = Build(name, s, SUB + h + 3, s)
    c = s // 2
    madeira = {"dark_oak_log": 6, "spruce_log": 2, "stripped_dark_oak_log": 1}
    log = lambda x, y, z, eixo="y": b.set(x, y, z, r.choices(list(madeira), list(madeira.values()))[0], pillar_axis=eixo)
    for y in range(SUB + 1):
        log(c, y, c)
    x, z = c, c
    for y in range(SUB + 1, SUB + h):
        if y == SUB + h // 2:
            nx = x + r.choice((-1, 1))
            log(nx, y - 1, z, "x")
            x = nx
        log(x, y, z)
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # raízes
        log(c + dx, SUB, c + dz, "x" if dx else "z")
        log(c + dx, SUB - 1, c + dz)
        if r.random() < .7:
            log(c + 2 * dx, SUB, c + 2 * dz, "x" if dx else "z")
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 0), (-1, 0)]
    for i, (dx, dz) in enumerate(dirs):
        y = SUB + int(h * (.45 + .1 * i)) - r.randint(0, 1)
        y = min(y, SUB + h - 1)
        px, pz = (x, z) if y >= SUB + h // 2 else (c, c)
        comp = r.randint(2, 4)
        for q in range(1, comp + 1):
            px, pz = px + dx, pz + dz
            if not (0 <= px < s and 0 <= pz < s):
                break
            log(px, y, pz, "x" if dx else "z")
            if q % 2 == 0 and y + 1 < b.size[1]:
                y += 1
                log(px, y, pz)
        if 0 <= px < s and 0 <= pz < s:
            for k in (1, 2):
                if y + k < b.size[1] and r.random() < .8:
                    b.set(px, y + k, pz, "dark_oak_fence")
    for y in range(SUB + h, SUB + h + 3):
        b.set(x, y, z, "dark_oak_fence")
    return b


TUDO = [lambda: paredao("shadar_paredao1", 5, 17, 22, 13), lambda: paredao("shadar_paredao2", 17, 17, 16, 13),
        lambda: agulha("shadar_agulha1", 23, 11, 29), lambda: agulha("shadar_agulha2", 31, 9, 21),
        lambda: arvore_morta("shadar_arvore_morta1", 41, 14), lambda: arvore_morta("shadar_arvore_morta2", 53, 10)]

# (id, graus, raio). 0 = leste (+x), 90 = fundo (+z); a frente (270) fica aberta
ANEL = [("paredao2", 338, 38), ("paredao1", 4, 39), ("paredao2", 30, 39), ("paredao2", 56, 39), ("paredao2", 82, 39),
        ("paredao2", 108, 39), ("paredao2", 134, 39), ("paredao1", 160, 39), ("paredao2", 186, 39), ("paredao2", 210, 38),
        ("agulha1", 17, 37), ("agulha1", 69, 36), ("agulha2", 96, 36), ("agulha1", 122, 37), ("agulha2", 172, 36),
        ("agulha2", 222, 35), ("agulha2", 318, 38), ("agulha2", 44, 39),
        ("arvore_morta1", 43, 40), ("arvore_morta2", 148, 35), ("arvore_morta1", 198, 35), ("arvore_morta2", 353, 34),
        ("arvore_morta2", 232, 39), ("arvore_morta2", 308, 40),
        ("arvore_morta2", 82, 34)]


def cheios(B, curto, dx, dz, facing, dy=0):
    w, d, g = girar(B["shadar_" + curto], facing)
    return {(dx - w // 2 + x, y + dy, dz - d // 2 + z) for (x, y, z), v in g.items() if v[0] != "minecraft:air"}


if __name__ == "__main__":
    A = {b.name: b for b in (f() for f in TUDO)}
    for b in A.values():
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        sheet(b, ROOT / f"art/vilas/previews/{b.name}.png", scale=12, cut=SUB + 6)
        cheio = {p for p, (n, _) in b.b.items()}
        visto = {p for p in cheio if p[1] == 0}
        fila = list(visto)
        while fila:
            x, y, z = fila.pop()
            for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
                if q in cheio and q not in visto:
                    visto.add(q)
                    fila.append(q)
        print(b.name, b.size, len(b.b), "soltos:", len(cheio - visto))
        assert not cheio - visto, sorted(cheio - visto)[:5]
    props = []
    for curto, g, raio in ANEL:
        t = math.radians(g)
        # o lado da frente (-z) olha para o centro
        facing = min((abs((g - a + 180) % 360 - 180), f) for a, f in ((90, 0), (0, 1), (270, 2), (180, 3)))[1]
        props.append({"id": "shadar_" + curto, "dx": round(math.cos(t) * raio), "dz": round(math.sin(t) * raio), "dy": -SUB, "facing": facing})
    # o entorno não pode morder as construções
    from shadar import TUDO as CASAS, PREDIOS, ADERECOS
    B = {b.name: b for b in (f() for f in CASAS)}
    casas = set()
    for c in PREDIOS + ADERECOS:
        casas |= {(x, z) for x, _, z in cheios(B, *c)}
    for p in props:
        bate = casas & {(x, z) for x, _, z in cheios(A, p["id"][7:], p["dx"], p["dz"], p["facing"])}
        assert not bate, f"{p} encosta na vila em {sorted(bate)[:4]}"
    (ROOT / "art/vilas/shadar_mata.json").write_text(json.dumps({"footprint": 38, "props": props}, indent=1) + "\n")
    print(len(props), "peças no anel")
