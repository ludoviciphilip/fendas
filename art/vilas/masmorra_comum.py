"""Base comum das entradas de dungeon (cripta_neve, templo_selva, mina_deserto, cripta_afundada).

Peça principal: y = dy + SUB, com SUB = 6 camadas enterradas e G = SUB a camada do chão.
Centro (w//2, d//2) = patamar onde o código cava o poço. Porta/fachada em -z.
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "addon/scripts"))
from vila_kit import Build, girar, render, sheet, ROOT
from PIL import Image, ImageChops, ImageDraw

AIR = "minecraft:air"
SUB = G = 6
ART = ROOT / "art/vilas"
LADOS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


def pick(r, pesos):
    return r.choices(list(pesos), list(pesos.values()))[0]


def put(b, x, y, z, block, **st):
    """como set, mas ignora o que cai fora da peça (ornamentos e folhas na borda)"""
    if all(0 <= q < s for q, s in zip((x, y, z), b.size)):
        b.set(x, y, z, block, **st)


def caixa(b, r, x0, y0, z0, x1, y1, z1, pesos):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                put(b, x, y, z, pick(r, pesos))


def limpa(b, x0, y0, z0, x1, y1, z1):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                put(b, x, y, z, "air")


def vazio(b, x, y, z):
    return b.get(x, y, z) in (None, AIR)


def cheio(n):
    """bloco que ocupa o cubo inteiro (serve de piso, apoio e parede de água)"""
    if n in (None, AIR):
        return False
    s = n[10:]
    if s in ("water", "vine", "chest", "rail", "snow_layer", "iron_chain", "mangrove_roots"):
        return s == "mangrove_roots"
    return not any(k in s for k in ("stairs", "slab", "fence", "_wall", "trapdoor", "carpet", "lantern", "candle", "bud", "cluster", "fern", "grass_", "short_grass", "seagrass"))


def cai(s):
    return s in ("sand", "red_sand", "gravel", "suspicious_sand", "suspicious_gravel") or s.endswith("_concrete_powder")


def segura(n):
    """apoio de bloco que cai: cheio() aceita fogueira, caldeirão, escada de mão e baú, que o viram item"""
    return cheio(n) and not any(k in n for k in ("campfire", "cauldron", "ladder", "torch", "chest", "pressure_plate", "web", "luz_", "end_rod", "chain"))


def cipo(b, x, y, z, apoio, n=1, ymin=1):
    """apoio = lado onde está o bloco que segura; desce n blocos enquanto a célula estiver livre"""
    bit, (dx, dz) = {"s": (1, (0, 1)), "w": (2, (-1, 0)), "n": (4, (0, -1)), "e": (8, (1, 0))}[apoio]
    if not all(0 <= q < s for q, s in zip((x, y, z), b.size)) or not cheio(b.get(x + dx, y, z + dz)):
        return
    for i in range(n):
        if y - i < ymin or (x, y - i, z) in b.b:
            break
        b.set(x, y - i, z, "vine", vine_direction_bits=bit)


def cipos(b, r, n, caixa_, maxlen=5, apoios="s"):
    """espalha n cipós em faces expostas de blocos cheios dentro de caixa_ (x0,y0,z0,x1,y1,z1)"""
    x0, y0, z0, x1, y1, z1 = caixa_
    cand = []
    for (x, y, z), (nome, _) in sorted(b.b.items()):
        if not cheio(nome):
            continue
        for a in apoios:
            dx, dz = {"s": (0, 1), "w": (-1, 0), "n": (0, -1), "e": (1, 0)}[a]
            p = (x - dx, y, z - dz)
            if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and z0 <= p[2] <= z1 and p not in b.b:
                cand.append((p, a))
    for p, a in r.sample(cand, min(n, len(cand))):
        cipo(b, *p, a, r.randint(2, maxlen), ymin=y0)


def finalizar(b):
    """liga cercas e muros (a estrutura não recalcula sozinha)"""
    for (x, y, z), (n, _) in sorted(b.b.items()):
        cerca, muro = n.endswith("_fence"), n.endswith("_wall")
        if not (cerca or muro):
            continue
        con = {}
        for nome, (dx, dz) in LADOS.items():
            m = b.get(x + dx, y, z + dz)
            ok = cheio(m) or bool(m) and ((cerca and m.endswith("_fence")) or (muro and m.endswith("_wall")))
            if cerca:
                con["minecraft:connection_" + nome] = ok
            else:
                con["wall_connection_type_" + nome] = "short" if ok else "none"
        if muro:
            if (b.get(x, y + 1, z) or "").endswith("_wall"):
                con = {k: "tall" if v == "short" else v for k, v in con.items()}
            con["wall_post_bit"] = True
        b.set(x, y, z, n, **con)
    return b


def poco(b, r, parede, piso, degrau, bau_face="north"):
    """escadaria da porta ao patamar, fechada por todos os lados, e nicho escondido do baú.

    Porta em z = cz-8; cinco degraus em z = cz-7..cz-3 descendo do chão até o patamar (piso y=1)."""
    cx, cz = b.size[0] // 2, b.size[2] // 2
    zp = cz - 8
    caixa(b, r, cx - 3, 0, zp, cx + 3, G, cz + 3, parede)
    caixa(b, r, cx + 3, 0, cz - 1, cx + 5, 5, cz + 3, parede)  # casca do nicho
    caixa(b, r, cx - 2, G, zp, cx + 2, G, zp, piso)
    limpa(b, cx - 2, G + 1, zp - 1, cx + 2, G + 4, zp)
    for i in range(1, 6):
        z, y = cz - 8 + i, G + 1 - i
        for x in range(cx - 2, cx + 3):
            b.stair(x, y, z, degrau, "n")
        limpa(b, cx - 2, y + 1, z, cx + 2, y + 4, z)
    caixa(b, r, cx - 2, 1, cz - 2, cx + 2, 1, cz + 2, piso)
    limpa(b, cx - 2, 2, cz - 2, cx + 2, 4, cz + 2)
    limpa(b, cx + 3, 2, cz + 2, cx + 4, 3, cz + 2)  # passagem em L até o baú
    limpa(b, cx + 4, 2, cz + 1, cx + 4, 3, cz + 1)
    b.set(cx + 4, 2, cz + 1, "chest", **{"minecraft:cardinal_direction": "south"})


def marcos(b, guardas, extra=None):
    """pontos relativos ao centro: dx, dy acima do chão, dz"""
    cx, cz = b.size[0] // 2, b.size[2] // 2
    rel = lambda x, y, z: {"dx": x - cx, "dy": y - SUB, "dz": z - cz}
    baus = [k for k, v in sorted(b.b.items()) if v[0] == "minecraft:chest"]
    return {"chests": [rel(*p) for p in baus], "boss": None, "guards": [rel(*p) for p in guardas],
            "entrance": rel(cx, G + 1, cz - 8), "landing": {"dx": 0, "dy": -4, "dz": 0}}


# ------------------------------------------------------------------ checagem
def checar(b, principal=False, guardas=()):
    erros = []
    W, H, D = b.size
    if max(b.size) > 32:
        erros.append(f"grande demais {b.size}")
    cheios = {p for p, (n, _) in b.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0 or principal and p[1] == G}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    erros += [f"solto {p} {b.get(*p)}" for p in sorted(cheios - visto)]
    for (x, y, z), (n, st) in sorted(b.b.items()):
        st, s = dict(st), n[10:]
        baixo, cima = b.get(x, y - 1, z), b.get(x, y + 1, z)
        apoio_baixo = cheio(baixo) or bool(baixo) and (baixo.endswith(("_fence", "_wall")) or baixo == "minecraft:iron_chain")
        if s in ("gravel", "powder_snow", "ice", "frosted_ice", "lava", "mob_spawner", "scaffolding") or "suspicious" in s or "command" in s or "redstone" in s:
            erros.append(f"proibido {s} {(x, y, z)}")
        if cai(s) and not (y > 0 and segura(baixo)):
            erros.append(f"bloco que cai sem apoio {s} {(x, y, z)} sobre {baixo}")
        if "leaves" in s and not st.get("persistent_bit"):
            erros.append(f"folha que decai {(x, y, z)}")
        if (s in ("rail", "snow_layer") or s.endswith("carpet")) and not cheio(baixo):
            erros.append(f"sem piso {s} {(x, y, z)}")
        if s.endswith("lantern") and s != "sea_lantern":
            if not (cima not in (None, AIR) and st.get("hanging") or apoio_baixo and not st.get("hanging")):
                erros.append(f"lanterna sem apoio {(x, y, z)}")
        if s == "iron_chain" and cima in (None, AIR):
            erros.append(f"corrente sem apoio {(x, y, z)}")
        if s == "vine":
            dx, dz = {1: (0, 1), 2: (-1, 0), 4: (0, -1), 8: (1, 0)}[st["vine_direction_bits"]]
            if not (cheio(b.get(x + dx, y, z + dz)) or b.b.get((x, y + 1, z)) == b.b[x, y, z]):
                erros.append(f"cipó sem apoio {(x, y, z)}")
        if s == "water":
            if not cheio(baixo):
                erros.append(f"água sem fundo {(x, y, z)}")
            for dx, dz in LADOS.values():
                m = b.get(x + dx, y, z + dz)
                if m != n and not cheio(m):
                    erros.append(f"água vaza {(x, y, z)} -> {m}")
            if baixo == n or st.get("liquid_depth") != 0:
                erros.append(f"água funda/corrente {(x, y, z)}")
        if n == AIR and y <= G and principal:  # abaixo do chão nada pode dar para o terreno cru
            viz = [(x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1)] + ([(x, y - 1, z)] if y < G else [])
            frente = getattr(b, "aberto", -1)  # fosso que continua na peça vizinha (-z); furos_montado confere
            if any(q not in b.b and not (q[2] < 0 and abs(x - W // 2) <= frente) for q in viz):
                erros.append(f"buraco aberto {(x, y, z)}")
    if principal:
        cx, cz = W // 2, D // 2
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                if not cheio(b.get(cx + dx, 1, cz + dz)):
                    erros.append(f"patamar sem piso {(dx, dz)}")
                erros += [f"patamar obstruído {(dx, y, dz)}" for y in (2, 3, 4) if b.get(cx + dx, y, cz + dz) != AIR]
        # corredor 3x3 da porta ao patamar: (z, altura dos pés)
        rota = [(z, G + 1) for z in range(cz - 10, cz - 7)] + [(cz - 8 + i, G + 2 - i) for i in range(1, 6)] + [(z, 2) for z in range(cz - 2, cz + 1)]
        for z, pe in rota:
            for x in range(cx - 1, cx + 2):
                sob = b.get(x, pe - 1, z)
                if not (cheio(sob) or sob and sob.endswith(("stairs", "_slab"))):
                    erros.append(f"caminho sem piso {(x, pe - 1, z)} {sob}")
                for y in range(pe, pe + 3):
                    m = b.get(x, y, z)
                    if not (m == AIR or m == "minecraft:rail" and y == pe or m is None and y > G):
                        erros.append(f"caminho obstruído {(x, y, z)} {m}")
        if not _anda(b, (cx, G + 1, 0), (cx, 2, cz)):
            erros.append("sem caminho andando de fora até o patamar")
        baus = [p for p, v in b.b.items() if v[0] == "minecraft:chest"]
        if len(baus) != 1 or b.get(baus[0][0], baus[0][1] + 1, baus[0][2]) != AIR:
            erros.append(f"baú {baus}")
        if len(guardas) != 2:
            erros.append("precisa de 2 guardas")
        for x, y, z in guardas:
            if not cheio(b.get(x, y - 1, z)) or any(not vazio(b, x, y + k, z) for k in range(3)):
                erros.append(f"guarda {(x, y, z)} {b.get(x, y - 1, z)}")
    for e in erros[:25]:
        print("ERRO", b.name, e)
    return not erros


def furos_montado(v):
    """na montagem (chão em y = SUB), todo ar abaixo do chão precisa de parede e piso definidos"""
    e = [(x, y, z) for (x, y, z), c in v.b.items() if c[0] == AIR and y < SUB
         and any(q not in v.b for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y - 1, z)))]
    for p in e[:10]:
        print("ERRO furo na montagem", p)
    return not e


def _anda(b, a, alvo):
    """busca em largura com passo/queda de 1 bloco e 2 de altura livres (3 no corredor é checado à parte)"""
    W, H, D = b.size
    livre = lambda x, y, z: b.get(x, y, z) in (AIR, "minecraft:rail") or b.get(x, y, z) is None and y > G
    def pisa(x, y, z):
        s = b.get(x, y - 1, z)
        return (cheio(s) or bool(s) and s.endswith(("stairs", "_slab"))) and livre(x, y, z) and livre(x, y + 1, z)
    fila, visto = [a], {a}
    while fila:
        x, y, z = fila.pop()
        if (x, y, z) == alvo:
            return True
        for dx, dz in LADOS.values():
            for dy in (0, -1, 1):
                q = (x + dx, y + dy, z + dz)
                if q not in visto and 0 <= q[0] < W and 0 <= q[2] < D and 0 < q[1] < H - 2 and pisa(*q):
                    visto.add(q)
                    fila.append(q)
    return False


# ------------------------------------------------------------------ prévias
def acima(b, corte=SUB):
    """cópia sem as camadas enterradas (abaixo de corte), para a prévia não virar um caixote"""
    v = Build(b.name, b.size[0], b.size[1] - corte, b.size[2])
    v.b = {(x, y - corte, z): c for (x, y, z), c in b.b.items() if y >= corte}
    return v


def compor(mod, L, nome, raio=26, alt=44, corte=0):
    """monta layout sobre o chão do tema; devolve um Build com o chão em y = SUB"""
    B = {b.name: b for b in (f() for f in mod.TUDO)}
    r = random.Random(5)
    g = {x["block"][10:]: x["weight"] for x in L["ground"]}
    lado = 2 * raio + 1
    v = Build(nome, lado, alt, lado)
    for x in range(lado):
        for z in range(lado):
            v.set(x, SUB, z, pick(r, g))
    for p in L["paths"]:
        (x0, z0), (x1, z1) = p["from"], p["to"]
        n = max(abs(x1 - x0), abs(z1 - z0), 1)
        for i in range(n + 1):
            for a in (0, 1):
                for c in (0, 1):
                    put(v, raio + round(x0 + (x1 - x0) * i / n) + a, SUB, raio + round(z0 + (z1 - z0) * i / n) + c, p["block"][10:])
    for p in L["buildings"] + L["props"]:
        w, d, blocos = girar(B[p["id"]], p.get("facing", 0))
        for (x, y, z), c in blocos.items():
            k = (raio + p["dx"] - w // 2 + x, SUB + p.get("dy", 0) + y, raio + p["dz"] - d // 2 + z)
            if all(0 <= q < s for q, s in zip(k, v.size)):
                v.b[k] = c
    return v


def aparar(im, bg):
    x0, y0, x1, y1 = ImageChops.difference(im, Image.new("RGB", im.size, bg)).getbbox()
    return im.crop((max(0, x0 - 8), max(0, y0 - 8), min(im.width, x1 + 8), min(im.height, y1 + 8)))


def folha(mod, L, nome, b, yaw, pitch, bg, corte_pit=0):
    """concept em cima; vista montada no ângulo do concept; vista alta e corte da escadaria"""
    W = 1500
    conceito = Image.open(ROOT / f"docs/concept/ref_raw/estr_{nome}_1.webp").convert("RGB")
    conceito = conceito.resize((W, round(conceito.height * W / conceito.width)))
    v = compor(mod, L, nome)
    cena = acima(v, SUB - corte_pit)
    frente = aparar(render(cena, yaw, pitch, 20, ground=False, bg=bg), bg)
    alto = aparar(render(cena, 35, 38, 11, ground=False, bg=bg), bg)
    meia = Build(nome, *b.size)
    meia.b = {p: c for p, c in b.b.items() if p[0] >= b.size[0] // 2}
    corte = aparar(render(meia, -90, 4, 13, ground=False, bg=(200, 90, 160)), (200, 90, 160))
    fit = lambda im, w: im.resize((w, round(im.height * w / im.width)), Image.LANCZOS) if im.width > w else im
    frente = fit(frente, W)
    a1, a2 = fit(alto, W // 2 - 4), fit(corte, W // 2 - 4)
    s = Image.new("RGB", (W, conceito.height + frente.height + max(a1.height, a2.height) + 16), (30, 32, 36))
    s.paste(conceito, (0, 0))
    s.paste(frente, ((W - frente.width) // 2, conceito.height + 8))
    y = conceito.height + frente.height + 16
    s.paste(a1, (0, y))
    s.paste(a2, (W // 2 + 4, y))
    d = ImageDraw.Draw(s)
    for t, p in (("CONCEPT", (6, 6)), (f"MONTADO {nome}", (6, conceito.height + 12)), ("ALTO", (6, y + 4)), ("CORTE DA ESCADARIA (porta a esquerda)", (W // 2 + 10, y + 4))):
        d.text(p, t, fill=(255, 255, 0))
    s.save(ART / f"previews/{nome}_folha.png")


def gerar(mod, nome, predio, props, solo, trilha, notas, guardas, vista):
    """constrói, checa, salva estruturas, layout, marcos e prévias. predio = função da peça principal"""
    ok = True
    for f in mod.TUDO:
        b = f()
        principal = f is predio
        ok &= checar(b, principal, guardas if principal else ())
        b.save(ROOT / f"addon/BP/structures/fendas/{b.name}.mcstructure")
        v = acima(b, SUB - 4) if principal else b
        sheet(v, ART / f"previews/{b.name}.png", scale=14 if max(b.size) > 20 else 20)
        print(b.name, b.size, sum(n != AIR for n, _ in b.b.values()), "blocos +", sum(n == AIR for n, _ in b.b.values()), "ar")
    b = predio()
    L = {"footprint": 24, "landmark": b.name,
         "buildings": [{"id": b.name, "dx": 0, "dz": 0, "facing": 0, "dy": -SUB}],
         "props": [dict({"id": i, "dx": x, "dz": z, "facing": f}, **({"dy": dy} if dy else {})) for i, x, z, f, dy in props],
         "ground": [{"block": "minecraft:" + k, "weight": w} for k, w in solo.items()],
         "paths": [{"from": list(a), "to": list(c), "block": "minecraft:" + m} for a, c, m in trilha],
         "notes": notas}
    (ART / f"{nome}_layout.json").write_text(json.dumps(L, ensure_ascii=False, indent=1) + "\n")
    (ART / f"{nome}_marcos.json").write_text(json.dumps(marcos(b, guardas), ensure_ascii=False, indent=1) + "\n")
    # peças não podem se sobrepor nem sair do raio
    B = {q.name: q for q in (f() for f in mod.TUDO)}
    caixas = []
    for p in L["buildings"] + L["props"]:
        w, d, _ = girar(B[p["id"]], p["facing"])
        c = (p["dx"] - w // 2, p["dz"] - d // 2, p["dx"] - w // 2 + w - 1, p["dz"] - d // 2 + d - 1)
        if max(map(abs, c)) > L["footprint"]:
            print("ERRO fora do raio", p["id"], c)
            ok = False
        for i2, c2 in caixas:
            if not (c2[0] > c[2] or c[0] > c2[2] or c2[1] > c[3] or c[1] > c2[3]):
                print("ERRO sobrepõe", p["id"], (p["dx"], p["dz"]), i2)
                ok = False
        caixas.append((p["id"], c))
    ok &= furos_montado(compor(mod, L, nome))
    folha(mod, L, nome, b, *vista)
    return ok


def podar(b):
    """apaga o que não está ligado (6 vizinhos) à camada y = 0, como folhas soltas na diagonal"""
    cheios = {p for p, (n, _) in b.b.items() if n != AIR}
    visto = {p for p in cheios if p[1] == 0}
    fila = list(visto)
    while fila:
        x, y, z = fila.pop()
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in cheios and q not in visto:
                visto.add(q)
                fila.append(q)
    for p in cheios - visto:
        del b.b[p]
    return b
