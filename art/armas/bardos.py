"""Instrumentos dos bardos: violino e tambores (Ópera da Tempestade), sinos (Carrilhão) e harpa (Fiandeira).
Desenhos: docs/concept/folha_bardos.jpg (3 e 6) e folha_bardos_novos.jpg. Flutuam junto da mão e têm partes soltas.

Mesmo formato e atlas das varinhas (art/armas/varinhas.py) e mesma pose dos cajados (POSE1 "cajado").
O gesto e a animação das partes ficam em bardos_gesto.py. Ligar em gen_armas.py depois das varinhas:
    import bardos; bardos.liga(globals())
px a partir do meio da mão: y para cima, z- = frente, x+ = direita de quem olha de frente."""
import json
import math
from PIL import Image

import varinhas as V
from focos_concept import bloco, chapa
from varinhas import barra, fecha, mat

mat("bd_corpo", "150a22 2a1642 40235f 5c3884", "metal", 120, 90)
mat("bd_borda", "341c58 5a3690 8456bc b794e4", "metal", 160, 80)
mat("bd_preto", "07050c 0f0b18 1a1426 2a2238", "metal", 60, 110)
mat("bd_prata", "4a5066 8a90a8 b9bfd4 eef0fa", "metal", 200, 60)
mat("bd_raio", "8a40e0 b878ff dcb4ff ffffff", "cristal", 0, 40, 235)
mat("bd_crina", "8c88a4 b6b2cc dcd8ee ffffff", "liso", 0, 120)
mat("bd_pele", "8f88a8 b4aecb d6d1e6 f4f1ff", "perola", 0, 160)
mat("si_bronze", "3c250e 7a5020 ab7a32 e0b860", "metal", 200, 90)
mat("si_claro", "62420e a67a2c d4a648 f8dc8a", "metal", 210, 70)
mat("si_verde", "10291f 27564a 417f6c 74b49a", "metal", 120, 150)
mat("si_corrente", "23211e 45403a 68615a 948c80", "metal", 160, 120)
mat("ha_madeira", "26110a 4a2313 6e381f 96592f", "veio", 0, 190)
mat("ha_escura", "1b0c07 33180d 4c2414 68331c", "veio", 0, 200)
mat("ha_corda", "8c7d62 bfae8e e2d5b6 fdf6e2", "liso", 0, 150, 70)
mat("ha_ferrugem", "3a1009 6a2312 93351d bd5832", "liso", 0, 200)

# ---------------------------------------------------------------- violino e arco
TOPO = 16.0
TAMANHO = 1.15                     # um pouco maior que a grade: flutuando, o instrumento precisa ler de longe
ARCO_Y = 6.4                       # altura do cavalete: onde o arco corre
OSSOS_VIOLINO = {"arco": {"pivot": (0, ARCO_Y, -2.3)}, **{f"corda{i}": {"pivot": ((i - 1) * .5, 8.0, -1.4)} for i in range(3)}}


def violino():
    C = []
    B = lambda *a, **k: C.append(bloco(*a, **k))
    linhas = ("....ss....",
              "...ssss...",
              "..ppnnpp..",
              "....nn....",
              "..ppnnpp..",
              "....nn....",
              "...eeee...",
              "..ebbbbe..",
              "..ebbbbe..",
              "...ebbe...",
              "...ebbe...",
              "..ebbbbe..",
              ".ebbbbbbe.",
              ".ebbbbbbe.",
              "..ebbbbe..",
              "...eeee...")
    p = .85
    leg = {"s": ("bd_borda", 0, 1.5), "p": ("bd_prata", .05, .7), "n": ("bd_preto", 0, 1.0), "e": ("bd_borda", 0, 2.1), "b": ("bd_corpo", 0, 1.7)}
    n = len(C)
    C.extend(chapa(linhas, leg, -5 * p, 15.6, p))
    for c in C[n:]:
        if c["mat"] in ("bd_corpo", "bd_borda"): c["grade"] = (linhas, -5 * p, 15.6, p)
    B(0, 10.6, -1.0, 1.25, 5.6, .35, "bd_preto")                 # espelho
    B(0, ARCO_Y - .2, -1.2, 2.0, .45, .6, "bd_prata")            # cavalete
    B(0, 3.9, -1.1, 1.1, 2.0, .4, "bd_preto")                    # estandarte
    B(0, 2.0, -.2, .8, .7, 1.2, "bd_prata")
    for s in (-1, 1):                                            # aberturas em f, acesas
        B(s * 1.75, 7.6, -1.02, .34, 1.5, .25, "bd_raio")
        B(s * 2.05, 8.6, -1.04, .55, .34, .25, "bd_raio")
        B(s * 1.45, 6.6, -1.06, .55, .34, .25, "bd_raio")
    # raios gravados no tampo, perto da barra
    for a, b in (((-2.6, 3.9), (-1.3, 5.2)), ((-1.3, 5.2), (-2.0, 5.6)), ((2.7, 5.2), (1.4, 4.1)), ((1.4, 4.1), (2.0, 3.6))):
        C.append(barra(a, b, .28, "bd_raio", z=-1.05, fundo=.24, sobra=.15))
    for i in range(3):
        B((i - 1) * .5, 8.2, -1.55, .17, 9.6, .17, "bd_raio", osso=f"corda{i}")
    # arco: desenhado em pé, no meio; o gesto o deita sobre as cordas ou o encosta ao lado
    B(0, ARCO_Y, -2.75, .42, 13.0, .42, "bd_preto", osso="arco")
    B(.55, ARCO_Y, -2.3, .22, 11.6, .22, "bd_crina", osso="arco")
    B(.25, ARCO_Y - 5.9, -2.5, 1.1, 1.1, .7, "bd_prata", osso="arco")
    B(.3, ARCO_Y + 6.2, -2.55, .9, .55, .55, "bd_borda", osso="arco")
    B(0, ARCO_Y - 7.0, -2.75, .6, .7, .6, "bd_prata", osso="arco")
    return fecha(C)


# ---------------------------------------------------------------- par de tambores e baquetas
TAMB = {"a": (-3.2, 5.6, .0), "b": (3.0, 8.4, 1.0)}
CABO = {"a": (-6.6, 11.6), "b": (6.2, 14.2)}     # ponta da mão de cada baqueta
OSSOS_TAMBORES = {}
for _k, (_x, _y, _z) in TAMB.items():
    OSSOS_TAMBORES[f"tambor_{_k}"] = {"pivot": (_x, _y, _z), "rot": [32, 0, 0]}
    OSSOS_TAMBORES[f"pele_{_k}"] = {"pivot": (_x, _y + 1.6, _z), "pai": f"tambor_{_k}"}
    OSSOS_TAMBORES[f"baqueta_{_k}"] = {"pivot": (*CABO[_k], _z - 1.6)}


def tambores():
    C = []
    B = lambda *a, **k: C.append(bloco(*a, **k))
    for k, (x, y, z) in TAMB.items():
        o = f"tambor_{k}"
        for sx, sz in ((5.4, 3.0), (3.0, 5.4), (4.5, 4.5)):      # casco: três caixas em cruz arredondam
            B(x, y, z, sx, 2.9, sz, "bd_preto", osso=o)
            B(x, y + 1.45, z, sx + .45, .55, sz + .45, "bd_prata", osso=o)
            B(x, y - 1.45, z, sx + .45, .55, sz + .45, "bd_prata", osso=o)
        for dx in (-1.1, 1.1):                                    # tirantes na frente
            B(x + dx, y, z - 2.78, .32, 2.5, .25, "bd_borda", osso=o)
        # raio aceso no casco
        for a, b in (((x - .7, y + .9), (x + .3, y + .1)), ((x + .3, y + .1), (x - .4, y - .1)), ((x - .4, y - .1), (x + .6, y - 1.0))):
            C.append(barra(a, b, .34, "bd_raio", z=z - 2.85, fundo=.22, sobra=.15, osso=o))
        pl = f"pele_{k}"
        for sx, sz in ((4.6, 2.4), (2.4, 4.6), (3.8, 3.8)):
            B(x, y + 1.78, z, sx, .28, sz, "bd_pele", osso=pl)
        for dx, dz, sx, sz in ((-.9, -.8, 1.5, .4), (.1, -.4, .4, 1.2), (.7, .4, 1.4, .4), (1.4, .9, .4, 1.0), (-.6, .5, 1.1, .35)):
            B(x + dx, y + 1.98, z + dz, sx, .2, sz, "bd_raio", osso=pl)
        cx, cy = CABO[k]; s = -1 if k == "a" else 1
        C.append(barra((cx, cy), (x + s * .5, y + 4.1), .55, "bd_borda", z=z - 1.6, sobra=.2, osso=f"baqueta_{k}"))
        B(x + s * .4, y + 4.0, z - 1.6, 1.15, 1.15, 1.15, "bd_raio", osso=f"baqueta_{k}")
        B(cx, cy, z - 1.6, .85, .85, .85, "bd_prata", osso=f"baqueta_{k}")
    return fecha(C)


# ---------------------------------------------------------------- sinos em corrente
SINOS = ((-6.0, 7.6, .8), (-3.4, 11.3, .95), (.2, 13.0, 1.3), (3.8, 11.3, .95), (6.3, 7.6, .8))      # (x, y da argola, tamanho)
OSSOS_SINOS = {f"sino{i}": {"pivot": (x, y, 0)} for i, (x, y, _) in enumerate(SINOS)}


def sinos():
    C = []
    B = lambda *a, **k: C.append(bloco(*a, **k))
    pts = [(-4.6, 2.4), (-6.0, 4.9), (-6.0, 7.6), (-5.1, 9.9), (-3.4, 11.3), (-1.7, 12.6), (.2, 13.0), (2.1, 12.6), (3.8, 11.3), (5.4, 9.9), (6.3, 7.6), (6.0, 4.9), (4.6, 2.4)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        C.append(barra(a, b, .5 if i % 2 else .34, "si_corrente", z=.0 if i % 2 else .1, fundo=.34 if i % 2 else .7, sobra=-.25))
    for x, y in pts[2::2]:
        B(x, y, .05, .8, .8, .8, "si_claro")
    for i, (x, y, k) in enumerate(SINOS):
        o = f"sino{i}"
        P = lambda dy, sx, sy, sz, m: B(x, y - dy * k, 0, sx * k, sy * k, sz * k, m, osso=o)
        P(.55, .45, .8, .45, "si_corrente")
        P(1.15, 1.1, .5, 1.1, "si_claro")
        P(1.85, 1.75, .95, 1.75, "si_bronze")
        P(2.7, 2.1, .8, 2.1, "si_bronze")
        P(3.25, 2.55, .35, 2.55, "si_verde")
        P(3.7, 3.05, .6, 3.05, "si_claro")
        P(4.3, .7, .7, .7, "si_corrente")
        B(x - .5 * k, y - 1.9 * k, -.9 * k, .5 * k, 1.0 * k, .2, "si_verde", osso=o)     # manchas de azinhavre
        B(x + .7 * k, y - 2.7 * k, -1.08 * k, .5 * k, .6 * k, .2, "si_verde", osso=o)
    return fecha(C)


# ---------------------------------------------------------------- harpa de madeira
CORDAS_X = (-2.5, -1.3, -.1, 1.1, 2.3)
NECK = [(-4.4, 12.2), (-2.6, 13.6), (-.4, 12.7), (1.8, 12.8), (4.2, 14.4)]


def _y_neck(x):
    for (a, ya), (b, yb) in zip(NECK, NECK[1:]):
        if a <= x <= b: return ya + (yb - ya) * (x - a) / (b - a)
    return NECK[-1][1]


def _y_caixa(x): return 1.6 + (3.6 - x) * (12.2 - 1.6) / 8.0


OSSOS_HARPA = {**{f"corda{i}": {"pivot": (x, _y_caixa(x), 0)} for i, x in enumerate(CORDAS_X)},
               "fio0": {"pivot": (-4.6, 11.4, -.6)}, "fio1": {"pivot": (4.5, 13.4, -.6)}}


def harpa():
    C = []
    B = lambda *a, **k: C.append(bloco(*a, **k))
    C.append(barra((3.6, 1.2), (4.3, 14.4), 1.25, "ha_madeira", fundo=1.5))             # coluna
    C.append(barra((3.6, 1.6), (-4.4, 12.2), 1.9, "ha_escura", fundo=2.1))              # caixa de som
    C.append(barra((3.0, 3.3), (-3.7, 12.1), .5, "ha_madeira", z=-1.15, fundo=.3))      # tampo
    for i, (a, b) in enumerate(zip(NECK, NECK[1:])):
        C.append(barra(a, b, 1.35, "ha_madeira", fundo=1.2 if i % 2 else 1.4, sobra=.5))
    B(-4.6, 12.4, 0, 1.7, 1.5, 1.7, "ha_escura"); B(4.35, 14.9, 0, 1.6, 1.1, 1.8, "ha_escura"); B(3.7, .9, 0, 2.3, 1.2, 2.3, "ha_escura")
    B(3.95, 6.0, 0, 1.6, .7, 1.8, "ha_ferrugem"); B(4.2, 11.0, 0, 1.6, .7, 1.8, "ha_ferrugem")
    for i, x in enumerate(CORDAS_X):
        y0, y1 = _y_caixa(x) + .5, _y_neck(x) - .4
        B(x, (y0 + y1) / 2, -.1, .22, y1 - y0, .22, "ha_corda", osso=f"corda{i}")
        B(x, y1 + .25, -.55, .45, .45, .5, "ha_ferrugem")
    # fios soltos com franja ferrugem, pendurados nas duas pontas
    for o, x, y in (("fio0", -4.6, 11.4), ("fio1", 4.5, 13.4)):
        for dx, comp in ((-.45, 4.6), (.15, 5.8), (.7, 3.8)):
            B(x + dx, y - comp / 2, -1.15, .2, comp, .2, "ha_corda", osso=o)
            B(x + dx, y - comp - .35, -1.15, .48, .9, .4, "ha_ferrugem", osso=o)
    return fecha(C)


INSTRUMENTOS = {
    "violino_tempestade": (violino, OSSOS_VIOLINO),
    "tambores_tempestade": (tambores, OSSOS_TAMBORES),
    "sinos_carrilhao": (sinos, OSSOS_SINOS),
    "harpa_fiandeira": (harpa, OSSOS_HARPA),
}


def _modelo(G, nome, A):
    import bardos_gesto as gv
    cubos, soltos, cor, mer, glow = V.monta(nome, G["PUNHO"], A["ponta"] / A["topo"])
    G["grava_geo"](nome, cubos, 64, 64, soltos, G["deita"](A))
    gp = G["RP"] / f"models/entity/fendas_arma_{nome}.geo.json"
    g = json.loads(gp.read_text())
    g["minecraft:geometry"][0]["bones"] = gv.ossos(G, A, g["minecraft:geometry"][0]["bones"])
    G["grava"](gp, g)
    T = G["RP"] / "textures/entity/armas"
    T.mkdir(parents=True, exist_ok=True)
    Image.fromarray(cor).save(T / f"{nome}.png"); Image.fromarray(mer).save(T / f"{nome}_mer.png")
    G["grava"](T / f"{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": nome, "metalness_emissive_roughness": f"{nome}_mer"}})
    G["fim"](nome, A, glow, cor)
    G["duas_maos"](nome, A)
    # o ícone sai daqui: o item (das regras) usa minecraft:icon = fendas_<id>
    it = G["RP"] / "textures/item_texture.json"
    if it.exists():
        d = json.loads(it.read_text()); d["texture_data"][f"fendas_{nome}"] = {"textures": f"textures/items/{nome}"}
        it.write_text(json.dumps(d, indent=1) + "\n")
    print(nome, len(cubos) + sum(len(b.get("cubes", ())) for b in soltos), "caixas")


def liga(G):
    """G = globals() de gen_armas: registra os quatro e desvia modelo3d/efeitos só para eles"""
    import bardos_gesto as gv, bardos_icones as ico, bardos_vfx as fx
    for n, (fn, ossos) in INSTRUMENTOS.items():
        V.VARINHAS[n] = (fn, ossos)
        G["ARMAS"][n] = {"item": f"fendas:{n}", "icone": n, "metal": 0, "aspereza": 160, "caixas": fn, "ossos": ossos, "topo": TOPO, "ponta": TOPO * TAMANHO,
                         "foco": True, "primeira": "cajado", "bardo": True, "icone_img": lambda n=n: ico.icone(n)}
    modelo3d, efeitos = G["modelo3d"], G["efeitos"]

    def m3d(nome, A):
        return _modelo(G, nome, A) if A.get("bardo") else modelo3d(nome, A)

    def efx(nome, A):
        if not A.get("bardo"): return efeitos(nome, A)
        antes, G["_fx"] = G["_fx"], fx
        try: efeitos(nome, A)
        finally: G["_fx"] = antes
        gv.liga_attachable(G, nome)
        # no jogo os quadros do brilho saíam todos juntos e cobriam o instrumento (visto em 26/12)
        ap = G["RP"] / f"attachables/{nome}.json"
        a = json.loads(ap.read_text()); d = a["minecraft:attachable"]["description"]
        d["render_controllers"] = [r for r in d["render_controllers"] if "fendas_foco_fx" not in json.dumps(r)]
        G["grava"](ap, a)

    G["modelo3d"], G["efeitos"] = m3d, efx
