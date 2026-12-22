"""Comum às estruturas do Overworld (acampamento, forte, torre do mago): montagem como no jogo,
marcos de jogo, checagens e folhas de revisão. Não é uma vila: não tem TUDO nem layout próprio.

Coordenadas dos marcos: dx/dz a partir do centro do sítio; dy = altura da célula, com 0 = camada do chão
(então dy = 1 é quem está de pé no terreno).
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, girar, render, sheet, ROOT
from PIL import Image, ImageDraw

AIR = "minecraft:air"
VIL = ROOT / "art/vilas"
PREV = VIL / "previews"
LADOS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
GRAVIDADE = ("minecraft:sand", "minecraft:red_sand", "minecraft:gravel", "concrete_powder", "anvil", "suspicious")


def pick(r, pesos):
    return r.choices(list(pesos), list(pesos.values()))[0]


def nova(name, w, h, d):
    b = Build(name, w, h, d)
    b.marcos, b.soltos = [], set()
    return b


def put(b, r, x, y, z, pesos):
    b.set(x, y, z, pick(r, pesos))


def tora(b, x, y, z, kind="oak_log", axis="y"):
    b.set(x, y, z, kind, pillar_axis=axis)


def livre(b, x, y, z):
    return b.get(x, y, z) in (None, AIR)


def ar(b, x0, y0, z0, x1, y1, z1):
    """ar explícito, sem sobrescrever o que já foi desenhado"""
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                if (x, y, z) not in b.b:
                    b.set(x, y, z, "air")


def bau(b, x, y, z, face):
    b.set(x, y, z, "chest", **{"minecraft:cardinal_direction": face})
    b.marcos.append(("chest", x, y, z))


def marco(b, tipo, x, y, z):
    b.marcos.append((tipo, x, y, z))


def fogueira(b, x, y, z, face="north"):
    b.set(x, y, z, "campfire", extinguished=False, **{"minecraft:cardinal_direction": face})


def lanterna(b, x, y, z, pendurada=False):
    b.set(x, y, z, "lantern", hanging=pendurada)


def escada_mao(b, x, y0, y1, z, face):
    """face = lado para onde a escada de mão olha (o apoio fica do lado oposto)"""
    for y in range(y0, y1 + 1):
        b.set(x, y, z, "ladder", facing_direction={"north": 2, "south": 3, "west": 4, "east": 5}[face])


def alcapao(b, x, y, z, madeira, direcao, aberto=True, emcima=False):
    b.set(x, y, z, "trapdoor" if madeira == "oak" else madeira + "_trapdoor", direction=direcao, open_bit=aberto, upside_down_bit=emcima)


def finalizar(b):
    """liga cercas, muros e grades (a estrutura não recalcula sozinha)"""
    for (x, y, z), (n, _) in sorted(b.b.items()):
        cerca, muro, grade = n.endswith("_fence"), n.endswith("_wall"), n == "minecraft:iron_bars"
        if not (cerca or muro or grade):
            continue
        con = {}
        for nome, (dx, dz) in LADOS.items():
            m = b.get(x + dx, y, z + dz) or AIR
            cheio = m != AIR and not any(k in m for k in ("stairs", "slab", "carpet", "trapdoor", "ladder", "lantern",
                                                          "campfire", "chest", "chain", "leaves", "rod", "candle"))
            ok = cheio and (not m.endswith(("_fence", "_wall", "iron_bars")) or (cerca and m.endswith("_fence"))
                            or (muro and m.endswith(("_wall", "iron_bars"))) or (grade and m.endswith(("_wall", "iron_bars"))))
            if muro:
                con["wall_connection_type_" + nome] = "short" if ok else "none"
            else:
                con["minecraft:connection_" + nome] = ok
        if muro:
            if (b.get(x, y + 1, z) or "").endswith("_wall"):
                con = {k: "tall" if v == "short" else v for k, v in con.items()}
            con["wall_post_bit"] = True
        b.set(x, y, z, n, **con)
    return b


# ------------------------------------------------------------------ montagem (igual a world/estruturas.ts)
def girar_ponto(facing, w, d, x, z):
    return [(x, z), (z, w - 1 - x), (w - 1 - x, d - 1 - z), (d - 1 - z, x)][facing]


def carregar(nome, mods):
    L = json.loads((VIL / f"{nome}_layout.json").read_text())
    m = VIL / f"{nome}_mata.json"
    M = json.loads(m.read_text()) if m.exists() else {"props": []}
    B = {}
    for mod in mods:
        for f in mod.TUDO:
            b = f(); B[b.name] = b
    return L, M, B


def montar(L, M, B):
    """devolve ({(x,y,z) relativo ao centro: bloco}, lista de marcos, sobreposições, {célula: peça}, soltos)"""
    out, dono, marcos, sobre, soltos = {}, {}, [], [], set()
    for i, p in enumerate(L["buildings"] + L["props"] + M.get("props", [])):
        b = B[p["id"]]; f = p.get("facing", 0)
        W, _, D = b.size
        w, d, g = girar(b, f)
        ox, oy, oz = p["dx"] - w // 2, p.get("dy", 0), p["dz"] - d // 2
        for (x, y, z), c in g.items():
            k = (ox + x, oy + y, oz + z)
            if k in out:
                if c[0] != AIR and out[k][0] != AIR:
                    sobre.append((k, dono[k], p["id"]))
                if c[0] == AIR:
                    continue
            out[k] = c; dono[k] = f"{p['id']}#{i}"
        for tipo, x, y, z in b.marcos:
            X, Z = girar_ponto(f, W, D, x, z)
            marcos.append((tipo, ox + X, oy + y, oz + Z))
        for x, y, z in b.soltos:
            X, Z = girar_ponto(f, W, D, x, z)
            soltos.add((ox + X, oy + y, oz + Z))
    return out, marcos, sobre, dono, soltos


def gravar_marcos(nome, marcos):
    pt = lambda m: {"dx": m[1], "dy": m[2], "dz": m[3]}
    de = lambda t: [pt(m) for m in sorted(marcos, key=lambda m: (m[2], m[3], m[1])) if m[0] == t]
    chefe = de("boss")
    ent = de("entrance")
    j = {"chests": de("chest"), "boss": chefe[0] if chefe else None, "guards": de("guard"), "entrance": ent[0] if ent else None}
    # o melhor baú vai primeiro
    best = de("best")
    if best:
        j["chests"] = best + j["chests"]
    (VIL / f"{nome}_marcos.json").write_text(json.dumps(j, indent=1) + "\n")
    return j


# ------------------------------------------------------------------ checagens
PASSA = ("air", "carpet", "ladder", "button", "short_grass", "fern", "vine")
NAO_APOIA = ("lantern", "candle", "carpet", "cluster", "_bud", "end_rod", "ladder", "chain", "air", "trapdoor", "vine", "short_grass", "fern")


def passa(n):
    return n is None or n == AIR or any(k in n for k in PASSA[1:])


def checar_peca(b):
    cheios = {p for p, (n, _) in b.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q); fila.append(q)
    erros = [f"solto {p} {b.get(*p)}" for p in sorted(cheios - visto - b.soltos)]

    def firme(p):
        m = b.get(*p)
        return m is not None and not any(k in m for k in NAO_APOIA)

    for (x, y, z), (n, st) in sorted(b.b.items()):
        st = dict(st)
        if any(g in n for g in GRAVIDADE):
            erros.append(f"bloco com gravidade {(x, y, z)} {n}")
        if "leaves" in n and not st.get("persistent_bit"):
            erros.append(f"folha decaindo {(x, y, z)}")
        if n.endswith(("_carpet", "candle")) and not firme((x, y - 1, z)):
            erros.append(f"sem apoio {n} {(x, y, z)}")
        if n.endswith("lantern") and n != "minecraft:sea_lantern":
            a = b.get(x, y + 1 if st["hanging"] else y - 1, z) or ""
            if not (firme((x, y + 1 if st["hanging"] else y - 1, z)) or any(k in a for k in ("fence", "wall", "chain", "trapdoor"))):
                erros.append(f"lanterna sem apoio {(x, y, z)}")
        if n.endswith("campfire") and not (b.get(x, y - 1, z) not in (None, AIR)):
            erros.append(f"fogueira sem base {(x, y, z)}")
        if n.endswith("ladder"):
            dx, dz = {2: (0, 1), 3: (0, -1), 4: (1, 0), 5: (-1, 0)}[st["facing_direction"]]
            if not firme((x + dx, y, z + dz)):
                erros.append(f"escada sem apoio {(x, y, z)}")
        if "minecraft:block_face" in st:
            dx, dy, dz = {"up": (0, -1, 0), "down": (0, 1, 0), "north": (0, 0, 1), "south": (0, 0, -1), "west": (1, 0, 0), "east": (-1, 0, 0)}[st["minecraft:block_face"]]
            if not firme((x + dx, y + dy, z + dz)):
                erros.append(f"cristal sem apoio {(x, y, z)}")
    for tipo, x, y, z in b.marcos:
        if tipo in ("chest", "best") and b.get(x, y, z) != "minecraft:chest":
            erros.append(f"marco de baú sem baú {(x, y, z)}")
    for e in erros[:10]:
        print("ERRO", b.name, e)
    return len(erros)


def alturas(v):
    """posições de pé: {(x,z): [alturas h]} com 1,8 de folga; h = altura real dos pés"""
    cols = {}
    for (x, y, z), (n, st) in v.items():
        cols.setdefault((x, z), {})[y] = (n, dict(st))

    def faixa(n, st):  # faixa vertical ocupada pelo bloco (dentro da célula)
        if passa(n):
            return None
        if n.endswith("_slab") and "double" not in n:
            return (.5, 1) if st.get("minecraft:vertical_half") == "top" else (0, .5)
        if n.endswith(("_fence", "_wall", "fence_gate")):
            return (0, 1.5)
        if n.endswith("_trapdoor"):
            if st.get("open_bit"):
                return None
            return (.81, 1) if st.get("upside_down_bit") else (0, .19)
        return (0, 1)

    pos, escadas = {}, set()
    for xz, c in cols.items():
        ocup = []
        for y, (n, st) in c.items():
            f = faixa(n, st)
            if f:
                ocup.append((y + f[0], y + f[1], n))
            if n.endswith("ladder"):
                escadas.add((xz[0], y, xz[1]))
        chao = lambda h0, h1: any(a < h1 - 1e-6 and b > h0 + 1e-6 for a, b, _ in ocup)
        hs = set()
        for a, b, n in ocup:
            if n.endswith(("_fence", "_wall", "campfire")):
                continue
            h = b
            if n.endswith("_stairs") and not c[int(a)][1].get("upside_down_bit"):
                h = b
            if not chao(h, h + 1.8):
                hs.add(h)
        for y, (n, st) in c.items():
            if n.endswith("ladder") and not chao(y, y + 1.8):
                hs.add(float(y))
        pos[xz] = sorted(hs)
    return pos, escadas


def andar(v, ini, bloqueio=()):
    """busca a pé (degrau até 1,25; queda até 3; escada de mão sobe/desce). ini = (x, y, z)"""
    pos, escadas = alturas(v)
    start = (ini[0], float(ini[1]), ini[2])
    visto, fila = {start}, [start]
    while fila:
        x, h, z = fila.pop()
        na_escada = (x, int(h), z) in escadas
        viz = []
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            xz = (x + dx, z + dz)
            if xz in bloqueio:
                continue
            for g in pos.get(xz, ()):
                if -3 <= g - h <= 1.25:
                    viz.append((xz[0], g, xz[1]))
        for g in pos.get((x, z), ()):
            if abs(g - h) <= 1.01 and (na_escada or (x, int(g), z) in escadas):
                viz.append((x, g, z))
        for q in viz:
            if q not in visto:
                visto.add(q); fila.append(q)
    return visto


def checar_sitio(nome, v, marcos, sobre, soltos, raio):
    erros = [f"sobreposição {s}" for s in sobre[:8]]
    r = max(math.hypot(x, z) for (x, y, z), (n, _) in v.items() if n != AIR and (x, y, z) not in soltos)
    if r > raio + .5:
        erros.append(f"raio {r:.1f} > {raio}")
    ent = [m[1:] for m in marcos if m[0] == "entrance"][0]
    chao = dict(v)  # fora das peças o terreno nivelado serve de piso
    for x in range(-raio, raio + 1):
        for z in range(-raio, raio + 1):
            chao.setdefault((x, 0, z), ("minecraft:grass_block", ()))
    alc = andar(chao, ent)
    for tipo, x, y, z in marcos:
        if tipo in ("guard", "boss", "entrance"):
            abaixo = v.get((x, y - 1, z), (None,))[0]
            if y > 1 and (abaixo is None or passa(abaixo)):
                erros.append(f"{tipo} sem chão {(x, y, z)} {abaixo}")
            if y == 1 and abaixo == AIR:
                erros.append(f"{tipo} sobre buraco {(x, y, z)}")
            for k in range(3):
                n = v.get((x, y + k, z), (None,))[0]
                if not (n is None or n == AIR or "carpet" in n):
                    erros.append(f"{tipo} sem 3 livres {(x, y, z)}: {n}")
            if (x, float(y), z) not in alc:
                erros.append(f"{tipo} inalcançável {(x, y, z)}")
        if tipo in ("chest", "best"):
            if not any((x + dx, float(y + dy), z + dz) in alc for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)) for dy in (0, -1)):
                erros.append(f"baú inalcançável {(x, y, z)}")
            if v.get((x, y + 1, z), (AIR,))[0] != AIR:
                erros.append(f"baú tampado {(x, y, z)}")
    for e in erros[:20]:
        print("ERRO", nome, e)
    return len(erros), alc


# ------------------------------------------------------------------ prévias
def previa(L, M, v, yaw, pitch, escala, extra=10, bg=(96, 108, 120), semente=3, corte=None):
    """sítio montado com o chão e as trilhas do layout"""
    R = M.get("footprint", L["footprint"])
    xs = [k[0] for k in v]; zs = [k[2] for k in v]; ys = [k[1] for k in v]
    H = max(R, max(map(abs, xs + zs))) + 2
    base = 5
    out = Build("sitio", 2 * H + 1, max(ys) + base + 2, 2 * H + 1)
    r = random.Random(semente)
    g = {x["block"].split(":")[1]: x["weight"] for x in L["ground"]}
    manchas = {}
    for x in range(-H, H + 1):
        for z in range(-H, H + 1):
            if math.hypot(x, z) <= R + extra - 4:
                k = ((x + r.choice((0, 0, 1))) // 3, (z + r.choice((0, 0, 1))) // 3)
                manchas.setdefault(k, pick(r, g))
                bl = manchas[k] if math.hypot(x, z) <= R else "grass_block"
                out.b[x + H, base, z + H] = ("minecraft:" + bl, ())
                out.b[x + H, base - 1, z + H] = ("minecraft:dirt", ())
    for p in L["paths"]:
        (x0, z0), (x1, z1) = p["from"], p["to"]; n = max(abs(x1 - x0), abs(z1 - z0), 1)
        for i in range(n + 1):
            for a in (0, 1):
                for c in (0, 1):
                    X, Z = round(x0 + (x1 - x0) * i / n) + a, round(z0 + (z1 - z0) * i / n) + c
                    if r.random() < .92:
                        out.b[X + H, base, Z + H] = (p["block"], ())
    for (x, y, z), c in v.items():
        k = (x + H, y + base, z + H)
        if 0 <= k[1] < out.size[1] and 0 <= k[0] < out.size[0] and 0 <= k[2] < out.size[2] and (corte is None or y <= corte):
            out.b[k] = c
    return render(out, yaw, pitch, escala, ground=False, bg=bg)


def folha(nome, concept, vistas, pecas, escala=13):
    """concept em cima, depois o sítio montado e as peças; tudo rotulado"""
    larg = 1600
    linhas = [("CONCEPT", [Image.open(concept).convert("RGB").resize((800, 450))] )]
    def fila(rot, ims, alt):
        ims = [i.resize((max(1, int(i.width * alt / i.height)), alt), Image.LANCZOS) for i in ims]
        linhas.append((rot, ims))
    linhas[0] = ("CONCEPT (alvo)  |  MONTADO", [linhas[0][1][0], vistas[0].resize((int(vistas[0].width * 450 / vistas[0].height), 450), Image.LANCZOS)])
    fila("MONTADO: outros ângulos", vistas[1:], 520)
    cur, w = [], 0
    for b in pecas:
        im = render(b, 35, 28, escala)
        if im.height > 380:
            im = im.resize((int(im.width * 380 / im.height), 380), Image.LANCZOS)
        if w + im.width > larg and cur:
            linhas.append(("peças: " + ", ".join(n for n, _ in cur), [i for _, i in cur])); cur, w = [], 0
        cur.append((b.name, im)); w += im.width + 8
    if cur:
        linhas.append(("peças: " + ", ".join(n for n, _ in cur), [i for _, i in cur]))
    montadas = []
    for rot, ims in linhas:
        W = sum(i.width for i in ims) + 8 * (len(ims) - 1); h = max(i.height for i in ims)
        s = Image.new("RGB", (W, h + 16), (25, 27, 31)); x = 0
        ImageDraw.Draw(s).text((4, 3), rot, fill=(255, 255, 255))
        for i in ims:
            s.paste(i, (x, 16)); x += i.width + 8
        if W > larg:
            s = s.resize((larg, int(s.height * larg / W)), Image.LANCZOS)
        montadas.append(s)
    out = Image.new("RGB", (larg, sum(s.height for s in montadas) + 6 * len(montadas)), (25, 27, 31)); y = 0
    for s in montadas:
        out.paste(s, ((larg - s.width) // 2, y)); y += s.height + 6
    PREV.mkdir(exist_ok=True)
    out.save(PREV / f"{nome}_folha.png")


def salvar_pecas(mod, cut=None):
    erros = 0
    pecas = [f() for f in mod.TUDO]
    for b in pecas:
        erros += checar_peca(b)
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        sheet(b, PREV / f"{b.name}.png", scale=14, cut=cut)
        print(f"{b.name} {b.size} blocos={sum(n != AIR for n, _ in b.b.values())}")
    return pecas, erros


def gravar_layout(nome, L, M=None):
    (VIL / f"{nome}_layout.json").write_text(json.dumps(L, indent=1, ensure_ascii=False) + "\n")
    if M:
        (VIL / f"{nome}_mata.json").write_text(json.dumps(M, indent=1, ensure_ascii=False) + "\n")
