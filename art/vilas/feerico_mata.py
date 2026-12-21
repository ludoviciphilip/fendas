"""Mata de névoa em volta da vila Feérica: árvores altas com musgo pálido e líquen, e cogumelos selvagens gigantes.
Gera as estruturas e feerico_mata.json (posições), que addon/scripts/gen_vilas.py junta ao layout da vila."""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, sheet, girar, ROOT
import feerico as fe

SUB = 4  # camadas enterradas: as raízes alcançam o terreno que cai na borda
TRONCO = {"dark_oak_wood": 6, "spruce_wood": 3, "pale_oak_wood": 1}


def arvore(name, seed, h):
    r = random.Random(seed)
    S = 19
    c = S // 2
    b = Build(name, S, SUB + h + 6, S)
    top = SUB + h
    for y in range(top):
        k = 2.6 if y < SUB + h * .35 else 2.0
        for x, z, d in fe.disco(b, c, c, k):
            fe.put(b, r, x, y, z, TRONCO)
    a0 = r.random() * 6
    for i in range(6):  # contrafortes
        a = a0 + i * math.pi / 3 + r.uniform(-.25, .25)
        alt = r.randint(4, 8)
        for q in range(3, 14):
            d = q / 2
            x, z = c + round(math.cos(a) * d), c + round(math.sin(a) * d)
            t = SUB + max(0, round(alt * (1 - (d - 1.5) / 6)))
            for y in range(t + 1):
                fe.put(b, r, x, y, z, TRONCO)
            if t >= SUB and r.random() < .5 and fe.livre(b, x, t + 1, z):
                b.set(x, t + 1, z, "moss_carpet")
    folha = ["spruce_leaves", "spruce_leaves", "dark_oak_leaves", "dark_oak_leaves", "azalea_leaves"]
    folhas = []

    def nuvem(x, y, z, rx, ry):  # copas em patamares chatos, como no concept
        for dy in range(-ry, ry + 1):
            R = rx + .4 - abs(dy) * 1.6
            for px, pz, d in fe.disco(b, x, z, R):
                p = (px, y + dy, pz)
                if fe.dentro(b, *p) and fe.livre(b, *p) and not (d > R - 1 and r.random() < .35):
                    b.set(*p, r.choice(folha), persistent_bit=True)
                    folhas.append(p)

    a0 = r.random() * 6
    for i in range(5):
        a = a0 + i * 2 * math.pi / 5
        y = top - 2 - i - r.randint(0, 2)
        for q in range(2, 6):
            x, z = c + round(math.cos(a) * q), c + round(math.sin(a) * q)
            b.set(x, y + q // 3, z, "dark_oak_log", pillar_axis="x" if abs(math.cos(a)) > .7 else "z")
        nuvem(c + round(math.cos(a) * 5), y + 2, c + round(math.sin(a) * 5), 3, 1)
    for i, f in enumerate((.5, .68)):  # patamares baixos de folha, com véu de cipós
        a = a0 + 1.9 + i * 2.7
        y = SUB + round(h * f)
        for q in range(2, 6):
            b.set(c + round(math.cos(a) * q), y, c + round(math.sin(a) * q), "dark_oak_log", pillar_axis="x" if abs(math.cos(a)) > .7 else "z")
        nuvem(c + round(math.cos(a) * 6), y + 1, c + round(math.sin(a) * 6), 3, 1)
    nuvem(c, top + 1, c, 6, 2)
    nuvem(c, top + 4, c, 4, 1)
    # musgo pálido e cipós pendurados na copa
    fe.musgo_pendente(b, r, 70, ymin=SUB + 8, maxlen=6)
    r.shuffle(folhas)
    feitos = 0
    for x, y, z in folhas:
        if feitos >= 22:
            break
        for dx, dz, lado in ((0, -1, "s"), (1, 0, "w"), (0, 1, "n"), (-1, 0, "e")):
            p = (x + dx, y, z + dz)
            if fe.livre(b, *p) and fe.livre(b, p[0], y - 1, p[2]):
                fe.cipo(b, *p, lado, r.randint(4, 11))
                feitos += 1
                break
    fe.salpicar_liquen(b, r, 26, ymin=SUB + 2, faces=("n", "s", "e", "w"))
    return podar(b)


def podar(b):
    """tira o que ficou sem ligação com o chão (folhas soltas da borda das copas)"""
    visto = {p for p in b.b if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in b.b and q not in visto:
                visto.add(q)
                fila.append(q)
    b.b = {p: c for p, c in b.b.items() if p in visto}
    return b


def selvagem(name, seed, h, R, tipo):
    """cogumelo gigante solto na mata"""
    r = random.Random(seed)
    S = 13
    c = S // 2
    b = Build(name, S, SUB + h + 6, S)
    topo = SUB + h
    for y in range(topo + 1):
        for x, z, d in fe.disco(b, c + (1 if y > SUB + h * .6 else 0), c, 1.6 if y < SUB + 2 else 1.1):
            fe.put(b, r, x, y, z, fe.CAULE)
    fe.domo(b, r, c + 1, c, topo + 1, [R, R - .2, R - 1.3, R - 3], tipo, manchas=3 if "red" in tipo else 0)
    fe.musgo_pendente(b, r, 10, ymin=SUB + 4, maxlen=3)
    fe.salpicar_liquen(b, r, 8, ymin=SUB + 2)
    fe.bits(b)
    return b


TUDO = [lambda: arvore("feerico_arvore1", 11, 33), lambda: arvore("feerico_arvore2", 29, 27),
        lambda: selvagem("feerico_cogumelo_vermelho", 5, 9, 5.2, "red_mushroom_block"),
        lambda: selvagem("feerico_cogumelo_pardo", 8, 6, 4.6, "brown_mushroom_block")]


def posicoes(M):
    """anel aberto na entrada (-z); ajusta o raio até não atravessar nada da vila"""
    L = json.loads((ROOT / "art/vilas/feerico_layout.json").read_text())
    B = {b.name: b for b in (f() for f in fe.TUDO)}
    ocupado = set()

    def celulas(b, p):
        w, d, g = girar(b, p["facing"])
        return {(p["dx"] - w // 2 + x, p.get("dy", 0) + y, p["dz"] - d // 2 + z) for (x, y, z), c in g.items() if c[0] != fe.AIR}

    for p in L["buildings"] + L["props"]:
        ocupado |= {q for q in celulas(B[p["id"]], p) if q[1] > 0}
    props, erros = [], []
    # 0 = leste, 90 = sul (+z); a frente (-z) é 270
    plano = [(0, "arvore1"), (24, "arvore2"), (46, "cogumelo_vermelho"), (64, "arvore1"), (90, "arvore2"), (114, "arvore1"),
             (134, "cogumelo_pardo"), (153, "arvore2"), (180, "arvore1"), (206, "arvore2"), (226, "cogumelo_vermelho"),
             (314, "cogumelo_pardo"), (336, "arvore1"), (13, "cogumelo_vermelho"), (77, "cogumelo_vermelho"),
             (102, "cogumelo_pardo"), (167, "cogumelo_vermelho"), (356, "cogumelo_pardo"), (40, "arvore1"), (141, "arvore2")]
    for i, (g, nome) in enumerate(plano):
        base = 36 if "arvore" in nome else 34
        for giro, extra, f in ((a, e, f) for e in (0, 1, 2, 3, 4) for a in (0, 6, -6, 11, -11) for f in range(4)):
            d, a = min(base + extra, 40), math.radians(g + giro)
            p = {"id": "feerico_" + nome, "dx": round(math.cos(a) * d), "dz": round(math.sin(a) * d), "dy": -SUB, "facing": (i + f) % 4}
            if not celulas(M[p["id"]], p) & ocupado:
                props.append(p)
                break
        else:
            erros.append((g, nome))
    for e in erros:
        print("sem lugar (atravessaria a vila):", e)
    return props


if __name__ == "__main__":
    A = [f() for f in TUDO]
    ok = True
    for b in A:
        ok &= fe.checar(b)
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        sheet(b, ROOT / f"art/vilas/previews/{b.name}.png", scale=12, cut=SUB + 8)
        print(b.name, b.size, len(b.b))
    props = posicoes({b.name: b for b in A})
    (ROOT / "art/vilas/feerico_mata.json").write_text(json.dumps({"footprint": 38, "props": props}, indent=1) + "\n")
    print(len(props), "na mata")
    sys.exit(0 if ok else 1)
