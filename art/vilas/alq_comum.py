"""Comum à casa alquímica e ao círculo druida: grade em coordenadas de desenho (u, y, v),
telhado de empena, checagens (água, folhas, apoio, caminho a pé, luz) e fatiamento em peças de até 32³.

(u, y, v): u = esquerda->direita da concept, v = frente->fundo. No arquivo: x = W-1-u, z = v.
"""
import json, math, random
from pathlib import Path

from estr_comum import AIR, ROOT, VIL, Build, andar, checar_peca, finalizar
from vila_kit import BLOCKS

STAIR = {"+u": 1, "-u": 0, "+v": 2, "-v": 3}       # lado ALTO -> weirdo_direction (u é espelhado)
FACE = {"north": "north", "south": "south", "west": "west", "east": "east"}


def ruido(a, b, s, k=0):
    def h(i, j):
        q = math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
        return q - math.floor(q)
    i, j = math.floor(a / s), math.floor(b / s)
    sm = lambda t: t * t * (3 - 2 * t)
    fx, fy = sm(a / s - i), sm(b / s - j)
    return (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy


class Grade:
    def __init__(self, nome, w, h, d, semente):
        self.g = Build(nome, w, h, d)
        self.g.marcos, self.g.soltos = [], set()
        self.W, self.H, self.D = w, h, d
        self.r = random.Random(semente)
        self.baus = {}

    def ok(self, u, y, v):
        return 0 <= u < self.W and 0 <= y < self.H and 0 <= v < self.D

    def set(self, u, y, v, b, **st):
        u, y, v = int(u), int(y), int(v)
        if not self.ok(u, y, v):
            return
        if isinstance(b, dict):
            b = self.r.choices(list(b), list(b.values()))[0]
        if "leaves" in b:
            st = {"persistent_bit": True, "update_bit": False}
        if b == "water":
            st = {"liquid_depth": 0}
        self.g.set(self.W - 1 - u, y, v, b, **st)

    def get(self, u, y, v):
        n = self.g.get(self.W - 1 - u, y, v)
        return n[10:] if n else None

    def estado(self, u, y, v):
        c = self.g.b.get((self.W - 1 - u, y, v))
        return dict(c[1]) if c else {}

    def vazio(self, u, y, v):
        return self.get(u, y, v) in (None, "air")

    def tira(self, u, y, v):
        self.g.b.pop((self.W - 1 - u, y, v), None)

    def tem_vizinho(self, u, y, v):
        return any(not self.vazio(u + a, y + b, v + c) for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))

    def alto(self, lado):
        return STAIR[lado]

    def stair(self, u, y, v, b, alto, cima=False):
        self.set(u, y, v, b, weirdo_direction=STAIR[alto], upside_down_bit=cima)

    def slab(self, u, y, v, b, cima=False):
        self.set(u, y, v, b, **{"minecraft:vertical_half": "top" if cima else "bottom"})

    def lanterna(self, u, y, v, pendurada=True, tipo="lantern"):
        self.set(u, y, v, tipo, hanging=pendurada)

    def porta(self, u, y, v, face, madeira="dark_oak"):
        for alto in (False, True):
            self.set(u, y + int(alto), v, madeira + "_door", upper_block_bit=alto, open_bit=False, door_hinge_bit=False,
                     **{"minecraft:cardinal_direction": face})

    def bau(self, u, y, v, face, nome):
        self.set(u, y, v, "chest", **{"minecraft:cardinal_direction": face})
        self.baus[nome] = (u, y, v)


def empena(c, eixo, centro, meio, beiral, de, ate, ingreme, parede_em, telha, so_acima=False,
           forro={"dark_oak_planks": 70, "spruce_planks": 30}):
    """telhado de duas águas. eixo = direção da cumeeira ("v" ou "u"); `meio` = meio vão;
    sobe `ingreme` blocos por bloco; o beiral vai 1 além do vão. parede_em = fatias com empena fechada."""
    put = (lambda a, y, b, n, **st: c.set(a, y, b, n, **st)) if eixo == "v" else (lambda a, y, b, n, **st: c.set(b, y, a, n, **st))
    pega = (lambda a, y, b: c.get(a, y, b)) if eixo == "v" else (lambda a, y, b: c.get(b, y, a))
    lados = ("+u", "-u") if eixo == "v" else ("+v", "-v")
    for d in range(meio + 2):
        y = beiral + ingreme * (meio - d) + (0 if d <= meio else 1)
        xs = [centro] if d == 0 else [centro - d, centro + d]
        for s in range(de, ate + 1):
            ponta = s in (de, ate)
            for a in xs:
                est, cheio, _ = c.r.choices(telha, [t[2] for t in telha])[0]
                if ponta or d == meio + 1:
                    est, cheio = "dark_oak_stairs", "dark_oak_planks"
                if d == 0:
                    put(a, y, s, cheio)
                    put(a, y - 1, s, cheio)
                    if ponta:
                        put(a, y + 1, s, "dark_oak_slab", **{"minecraft:vertical_half": "bottom"})
                    continue
                alto = lados[0] if a < centro else lados[1]
                put(a, y, s, est, weirdo_direction=STAIR[alto], upside_down_bit=False)
                if ingreme == 2 and d <= meio:
                    put(a, y - 1, s, cheio)
                    if d < meio and not ponta:
                        put(a, y - 2, s, cheio) if pega(a, y - 2, s) is None else None
                elif d <= meio and ponta:
                    put(a, y - 1, s, "dark_oak_planks")
                if ingreme == 2 and ponta and d < meio:
                    put(a, y - 1, s, "tuff_bricks")
    for s in parede_em:
        for d in range(meio + 1):
            topo = beiral + ingreme * (meio - d) - (ingreme if d else 1)
            for a in ({centro - d, centro + d}):
                for y in range(beiral if not so_acima else beiral + 1, topo + 1):
                    put(a, y, s, forro)
        for y in range(beiral, beiral + ingreme * meio - 1):
            put(centro, y, s, "stripped_dark_oak_log", pillar_axis="y")
        for d in range(-meio + 1, meio):
            put(centro + d, beiral, s, "stripped_dark_oak_log", pillar_axis="x" if eixo == "v" else "z")


def abrir_ar(c, dentro, y0, y1):
    """ar explícito sobre a base, para o terreno e o mato não entrarem na obra"""
    for u in range(c.W):
        for v in range(c.D):
            if dentro(u, v):
                for y in range(y0, y1 + 1):
                    if c.get(u, y, v) is None:
                        c.set(u, y, v, "air")


def ligar(c):
    """cercas, muros, grades e vidraças (a estrutura não recalcula sozinha)"""
    finalizar(c.g)
    liga = lambda n: n.endswith(("glass_pane", "copper_bars", "iron_bars"))
    for (x, y, z), (n, _) in sorted(c.g.b.items()):
        if not liga(n):
            continue
        con = {}
        for nome, (dx, dz) in (("north", (0, -1)), ("south", (0, 1)), ("east", (1, 0)), ("west", (-1, 0))):
            m = c.g.get(x + dx, y, z + dz) or AIR
            con["minecraft:connection_" + nome] = liga(m) or (m != AIR and not any(k in m for k in (
                "stairs", "slab", "carpet", "trapdoor", "ladder", "lantern", "campfire", "chest", "chain", "leaves", "rod", "candle", "fence", "door", "fern",
                "grass", "roots", "fungus", "cluster", "water", "bars", "azalea")) or m.endswith("grass_block"))
        c.g.set(x, y, z, n, **con)


CHEIO_NAO = ("stairs", "slab", "carpet", "trapdoor", "ladder", "lantern", "campfire", "chest", "chain", "leaves", "rod", "candle", "fence", "door",
             "fern", "short_grass", "roots", "fungus", "cluster", "pane", "_bars", "_wall", "mushroom", "allium", "orchid", "deadbush", "azalea",
             "brewing", "flower_pot", "petals", "vine", "cauldron", "composter", "lectern", "bed", "enchanting", "pot", "waterlily", "leaf_litter",
             "tulip", "peony", "bush", "sapling", "hanging", "moss_carpet", "lichen", "dripleaf", "berries")


def cheio(n):
    if n in (None, "air", "water"):
        return False
    if n in ("moss_block", "pale_moss_block", "mangrove_roots", "muddy_mangrove_roots", "dirt_with_roots", "grass_block", "brown_mushroom_block", "red_mushroom_block"):
        return True
    return not any(k in n for k in CHEIO_NAO)


def checar_base(c, nome, G):
    erros = 0
    g = c.g.b
    cheios = {p for p, (n, _) in g.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    soltos = cheios - visto
    # o que sobrar solto é adorno (tufo, pá de roda): apaga e avisa
    if soltos:
        print("podados (sem apoio):", len(soltos), sorted((c.W - 1 - x, y, z, g[x, y, z][0][10:]) for x, y, z in soltos)[:12])
        for p in soltos:
            g[p] = (AIR, ())
    # plantas e tapetes precisam de chão
    tirados = 0
    for (x, y, z), (n, _) in sorted(g.items(), key=lambda kv: kv[0][1]):
        s = n[10:]
        if s.endswith(("carpet", "_roots", "fungus", "allium", "orchid", "fern", "short_grass", "deadbush", "azalea", "red_mushroom", "brown_mushroom", "flower_pot", "petals")) \
                and s not in ("mangrove_roots", "muddy_mangrove_roots", "dirt_with_roots"):
            baixo = g.get((x, y - 1, z), (AIR,))[0][10:]
            if not (cheio(baixo) or baixo.endswith("_slab") and dict(g[x, y - 1, z][1]).get("minecraft:vertical_half") == "top" or s.endswith("carpet") and "leaves" in baixo):
                g[x, y, z] = (AIR, ())
                tirados += 1
    print("enfeites sem chão tirados:", tirados)
    erros += checar_peca(c.g)
    vaza = []
    for (x, y, z), (n, st) in g.items():
        if n != "minecraft:water":
            continue
        if dict(st).get("liquid_depth", 0):          # queda d'água: só vale se cair sobre água
            if g.get((x, y - 1, z), (None,))[0] != "minecraft:water":
                vaza.append((c.W - 1 - x, y, z, "queda sem água embaixo"))
            continue
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y - 1, z)):
            v = g.get(q)
            s = v[0][10:] if v else None
            if s != "water" and not cheio(s):
                vaza.append((c.W - 1 - x, y, z, s))
    agua = sum(n == "minecraft:water" for n, _ in g.values())
    print(f"água: {agua} blocos, vazamentos: {len(vaza)}", vaza[:8])
    erros += len(vaza)
    folhas = [p for p, (n, st) in g.items() if "leaves" in n and not dict(st).get("persistent_bit")]
    print("folhas não persistentes:", len(folhas))
    erros += len(folhas)
    tapadas = []
    for (x, y, z), (n, st) in g.items():
        st = dict(st)
        if n.endswith("_door") and not st.get("upper_block_bit"):
            dx, dz = (0, 1) if st["minecraft:cardinal_direction"] in ("north", "south") else (1, 0)
            for s in (-1, 1):
                for k in (0, 1):
                    v = g.get((x + dx * s, y + k, z + dz * s))
                    if v and v[0] != AIR and not v[0].endswith("carpet"):
                        tapadas.append((c.W - 1 - x, y + k, z, v[0][10:]))
        if n == "minecraft:chest":
            v = g.get((x, y + 1, z))
            if v and cheio(v[0][10:]):
                tapadas.append(("baú", c.W - 1 - x, y, z))
    print("portas/baús tapados:", len(tapadas), tapadas[:6])
    erros += len(tapadas)
    ruins = [n for n, _ in g.values() if n not in BLOCKS or "light_block" in n or n.startswith("fendas:")]
    print("blocos inválidos:", len(ruins))
    return erros + len(ruins)


def vista_a_pe(c):
    """cópia para a busca de caminho: porta abre, água e planta não são chão"""
    v = {}
    for (x, y, z), (n, st) in c.g.b.items():
        k = (c.W - 1 - x, y, z)
        s = n[10:]
        if s.endswith("_door") or s.endswith(("fungus", "allium", "orchid", "deadbush", "azalea", "petals", "red_mushroom", "brown_mushroom", "cluster", "brewing_stand", "flower_pot")) or s.endswith("_roots") and s not in ("mangrove_roots", "muddy_mangrove_roots", "dirt_with_roots"):
            v[k] = (AIR, ())
        elif s == "water":
            v[k] = ("minecraft:agua_fence", ())
        else:
            v[k] = (n, st)
    return v


def alcance(c, ini):
    return andar(vista_a_pe(c), (ini[0], float(ini[1]), ini[2]))


LUZ = {"lantern": 15, "purpur_block": 0, "soul_lantern": 10, "shroomlight": 15, "campfire": 15, "pearlescent_froglight": 15, "verdant_froglight": 15,
       "ochre_froglight": 15, "amethyst_cluster": 5, "brewing_stand": 1, "enchanting_table": 7, "sea_lantern": 15, "glowstone": 15}


def mapa_luz(c):
    luz, fila = {}, []
    for (x, y, z), (n, st) in c.g.b.items():
        s = n[10:]
        e = LUZ.get(s, 0)
        if s.endswith("candle"):
            st = dict(st)
            e = 3 * (st.get("candles", 0) + 1) if st.get("lit") else 0
        if e:
            p = (c.W - 1 - x, y, z)
            luz[p] = e
            fila.append(p)
    i = 0
    while i < len(fila):
        u, y, v = fila[i]
        i += 1
        e = luz[u, y, v] - 1
        if e <= 0:
            continue
        for q in ((u + 1, y, v), (u - 1, y, v), (u, y + 1, v), (u, y - 1, v), (u, y, v + 1), (u, y, v - 1)):
            if c.ok(*q) and luz.get(q, 0) < e and not (cheio(c.get(*q)) and "glass" not in c.get(*q)):
                luz[q] = e
                fila.append(q)
    return luz


def cantos_escuros(c, caixas, minimo=7):
    luz = mapa_luz(c)
    out = []
    for u0, y0, v0, u1, y1, v1 in caixas:
        for u in range(u0, u1 + 1):
            for y in range(y0, y1 + 1):
                for v in range(v0, v1 + 1):
                    chao = c.get(u, y - 1, v)
                    if not cheio(chao) or "glass" in chao or not (c.vazio(u, y, v) and c.vazio(u, y + 1, v)):
                        continue
                    if luz.get((u, y, v), 0) < minimo:
                        out.append((u, y, v, luz.get((u, y, v), 0)))
    return out


PASSO = 32


def fatiar(c, nome, G, cx, cz):
    """grava as peças e devolve [(Build, origem)], [props do layout]"""
    for velho in (ROOT / "addon/BP/structures/fendas").glob(f"{nome}_*.mcstructure"):
        velho.unlink()
    baldes = {}
    for p in c.g.b:
        baldes.setdefault(tuple(k // PASSO for k in p), []).append(p)
    pecas, lay = [], []
    for (i, j, k), cs in sorted(baldes.items()):
        lo = [min(p[a] for p in cs) for a in range(3)]
        hi = [max(p[a] for p in cs) for a in range(3)]
        b = Build(f"{nome}_{i}_{j}_{k}", *(hi[a] - lo[a] + 1 for a in range(3)))
        for p in cs:
            b.b[tuple(p[a] - lo[a] for a in range(3))] = c.g.b[p]
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        w, _, d = b.size
        e = {"id": b.name, "dx": lo[0] - cx + w // 2, "dz": lo[2] - cz + d // 2, "facing": 0}
        if lo[1] - G:
            e["dy"] = lo[1] - G
        lay.append(e)
        pecas.append((b, lo))
    return pecas, lay


def gravar_layout(nome, props, footprint):
    L = {"footprint": footprint, "ground": [{"block": "minecraft:podzol", "weight": 1}], "paths": [], "buildings": [], "props": props}
    (VIL / f"{nome}_layout.json").write_text(json.dumps(L, indent=1) + "\n")


def resumo(c, nome, pecas):
    blocos = sum(n != AIR for n, _ in c.g.b.values())
    ps = [(c.W - 1 - x, y, z) for (x, y, z), (n, _) in c.g.b.items() if n != AIR]
    tam = [max(p[i] for p in ps) - min(p[i] for p in ps) + 1 for i in range(3)]
    bytes_ = sum((ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure").stat().st_size for b, _ in pecas)
    print(f"{nome}: {tam[0]} x {tam[2]} de planta, {tam[1]} de altura | blocos {blocos} | ar explícito {len(c.g.b) - blocos} | peças {len(pecas)} ({bytes_ / 1e3:.0f} kB)")
