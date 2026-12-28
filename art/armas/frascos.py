"""0.15.55: os 18 frascos da Alquimia em caixas (docs/concept/v1555). Boticário (poções, óleos, arremesso), celestial (elixires)
e bruxaria (poções de bruxa e Borra).

Medidas em px do modelo: y = 0 no pé do frasco, x/z no eixo, frente = -z. `pega` = altura que vai para o meio da mão.
Peças com movimento são ossos `fr_*` (gesto e balanço em frascos_gesto.py). Vidro = casco recortado (beira e reflexos opacos, o
resto é furo) ou calotas opacas; o líquido vai por dentro e tem o passe de brilho separado, como nos catalisadores.

Ligar (addon/scripts/gen_armas.py): `import frascos; frascos.liga(globals())`. O voo do frasco arremessado é pedido pelo
gen_vfx.py (`voo`)."""
import json
import math

import numpy as np
from PIL import Image

from varinhas import fecha

# ---------------------------------------------------------------- matérias


def h(s): return [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]


# nome: (4 tons: linha, sombra, base, luz; desenho; metal; aspereza; luz própria 0..255)
MATS = {}


def mat(nome, cores, desenho="liso", metal=0, aspereza=190, luz=0): MATS[nome] = (h(cores), desenho, metal, aspereza, luz)


# vidros: casco = recortado; solido = gargalo, ombros e fundo
for _n, _c in (("verde", "3f6257 6d968a 93bcae e4fbf2"), ("escuro", "14281f 24463a 37604f 8fc2a8"), ("azul", "121a3e 222f66 33448a 9fb8ff"),
               ("claro", "57536e 8d88a8 b9b5d0 ffffff")):
    mat(f"casco_{_n}", _c, "casco", 0, 30)
    mat(f"vidro_{_n}", _c, "vidro", 0, 30)
mat("cortica", "4a2c17 7d5130 a3724a c89a6c", "cortica", 0, 230)
mat("couro", "241308 402514 5c381f 7d5230", "liso", 0, 200)
mat("latao", "4f3710 8a661f c29434 f2d479", "metal", 210, 80)
mat("ouro", "6a4608 b07d14 e8b42c ffe98a", "metal", 230, 70, 45)
mat("prata", "3d4756 76859a adbccd eef5fc", "metal", 220, 70)
mat("ferro", "25272c 454a52 6b727c a7aeb8", "metal", 170, 110)
mat("corda", "3b2c16 6a532e 96794a c2a672", "corda", 0, 235)
mat("corda_escura", "1e150a 342512 55401f 7c6236", "corda", 0, 235)
mat("fita", "3c0a10 6e141c a51f2a d9444a", "corda", 0, 220)
mat("cera", "0c0b10 17151e 242230 45425a", "liso", 0, 90)
mat("lenho", "2a1a0c 4a2f18 6b4526 93673c", "veio", 0, 220)
mat("cerda", "8a7652 b9a57e dccca6 f6ecd0", "cerda", 0, 230)
mat("barro", "150c08 29180f 3d2418 593826", "veio", 0, 225)
mat("barro_beira", "2c1a10 4f3120 704832 98684a", "liso", 0, 210)
mat("osso", "7a6c52 ab9d7e d4c8a8 f2ead2", "liso", 0, 200)
mat("erva", "3a2a12 6a5226 98803e c4ac62", "corda", 0, 235)
mat("preto", "050407 0a0810 14111c 2a2636", "chapado", 0, 60)
mat("branco", "b9c4d4 dce6f2 f2f7ff ffffff", "chapado", 0, 80, 90)
mat("pele", "55603a 7d8a52 a9b574 d3dc9c", "escama", 0, 160)
mat("sapo", "0e2a10 1b4a1c 2b6a28 56a844", "liso", 0, 90, 20)
mat("pavio", "3a2416 7a4a26 b06a30 e09450", "corda", 0, 230)
mat("brasa", "d8520c ff8a1c ffc23a fff3b0", "chapado", 0, 60, 255)
mat("pena", "6a7a86 a3b6c2 d2e2ea ffffff", "veio", 0, 220)

# líquido: (claro, base, fundo, faísca); o nome é o do item
LIQUIDOS = {
    "pocao_cura_1": "ff7a6a d8323a 8c1826 ffd6c0", "pocao_cura_2": "ff6a60 cc2634 82101f ffd0b8", "pocao_cura_3": "ff5a5a c0152a 74061a ffe0a0",
    "pocao_mana": "74c4ff 3a6ce0 24308c e0f4ff", "pocao_folego": "a6f07c 4cbc62 1f7250 eaffd0",
    "elixir_prata": "f4f8ff b4c0d8 74809c ffffff", "elixir_coruja": "ffa434 d9761c 8a420c fff2c0",
    "oleo_fogo": "ffab3c e4551c 992012 ffe88a", "oleo_gelo": "a4ecfa 45a8dc 235a92 ffffff", "oleo_sagrado": "ffe478 e0aa24 946010 fffdf0",
    "frasco_nevoa": "c8c2dc 8f89aa 565072 f4f2ff", "frasco_acido": "c2f93c 74c416 3e7610 f6ffb0", "frasco_gelo": "8ce8fc 3fb0dc 2468a0 ffffff",
    "bruxa_trocapele": "dca2f4 9a54c4 5a2a78 f6ddff", "bruxa_sapo": "a8ec6a 58ac38 2a6a30 fff27a",
    "bruxa_mentira": "ffa2cc e0509a 92245c ffffff", "bruxa_lua": "8aa8ff 4560cc 252e78 eef4ff",
    "borra": "a2ae58 74802e 4a5420 c8cf84",
}
for _n, _c in LIQUIDOS.items():
    a, b, c, f = h(_c)
    _l = 120 if _n != "borra" else 30
    MATS[f"liq_{_n}"] = ([c, b, a, f], "liquido", 0, 30, _l)
    _meio = tuple((x + y) // 2 for x, y in zip(a, b))
    for _s, _cor in (("_s", c), ("_m", b), ("_c", _meio)):
        MATS[f"liq_{_n}{_s}"] = ([c, _cor, a, f], "redondo", 0, 30, _l)

# ---------------------------------------------------------------- caixas


class M:
    """um modelo: caixas (no formato de focos_concept) e os ossos soltos com o pivô de cada um"""

    def __init__(self):
        self.C, self.ossos = [], {}

    def b(self, x, y, z, e, a, w, m, osso=None, **k):
        """caixa com o centro em (x, z) e o pé em y"""
        c = {"x": x - e / 2, "y": y, "z": z - w / 2, "e": e, "h": a, "w": w, "mat": m, **k}
        if osso: c["osso"] = osso
        self.C.append(c)
        return c

    def anel(self, y, lado, a, t, m, osso=None, x=0.0, z=0.0):
        """moldura quadrada deitada, vazada no meio"""
        d = (lado - t) / 2
        for s in (-1, 1):
            self.b(x, y, z + s * d, lado, a, t, m, osso)
            self.b(x + s * d, y + .03, z, t, a - .06, lado - 2 * t, m, osso)

    def bola(self, y, perfil, m, osso=None):
        """corpo redondo: cada camada são três caixas cruzadas (oito lados de qualquer ângulo). perfil = [(altura, diâmetro)]"""
        liq = m.startswith("liq_") and len(perfil) > 1
        for k, (a, d) in enumerate(perfil):
            mm = m + ("_s" if k == 0 else "_c" if k >= len(perfil) - 2 and k else "_m") if liq else m
            if k in (0, len(perfil) - 1) and len(perfil) > 1:       # as pontas: uma caixa só
                self.b(0, y, 0, d * .84, a, d * .84, mm, osso)
            else:                                                    # o miolo: cruz de duas, mais o enchimento na barriga
                fundo = mm + "*" if liq else mm              # reflexo só na da frente: nas três, os pedaços formavam um "E"
                self.b(0, y, 0, d, a, d * .6, fundo, osso)
                self.b(0, y + .11, 0, d * .6, a, d, mm, osso)
                if a >= 1: self.b(0, y - .11, 0, d * .83, a, d * .83, fundo, osso)
            y += a

    def aro8(self, y, r, a, t, m, osso=None):
        """aro deitado de oito lados, em volta do eixo"""
        lado = 2 * r * math.tan(math.radians(22.5)) + t * .5
        for k in range(8):
            c = self.b(0, y + (.035 if k % 2 else 0), -r, lado, a, t, m, osso)
            if k: c["gira"] = 45 * k

    def osso(self, n, x, y, z, pai="fr_corpo"):
        self.ossos[n] = {"pivot": (x, y, z), "pai": pai}
        return n


def pocao(nome):
    m = M()
    L = f"liq_{nome}"
    W, H = {"pocao_cura_1": (3.6, 3.3), "pocao_cura_2": (4.3, 4.0), "pocao_cura_3": (5.0, 4.6), "pocao_mana": (4.4, 3.7), "pocao_folego": (3.8, 4.6)}[nome]
    B, C = m.b, "casco_verde"
    B(0, 0, 0, W - .7, .6, W - .7, "vidro_verde")                                  # pé
    B(0, .45, 0, W, H, W, C)                                                       # bojo recortado
    liq = m.osso("fr_liq", 0, .8, 0)
    B(0, .8, 0, W - .95, H * .8, W - .95, L, liq)
    top = .45 + H
    B(0, top - .12, 0, W - .8, .65, W - .8, "vidro_verde")
    B(0, top + .45, 0, W - 1.9, .5, W - 1.9, "vidro_verde")
    n = top + .9
    g = 1.5 if W < 4 else 1.7
    B(0, n, 0, g, 1.35, g, "vidro_verde")
    B(0, n + 1.2, 0, g + .8, .6, g + .8, "vidro_verde")
    boca = n + 1.8
    rolha = m.osso("fr_rolha", 0, boca, 0)
    if nome == "pocao_mana":                                                       # tampa de cristal lapidado, colar de prata
        B(0, boca, 0, g + .1, .45, g + .1, "prata", rolha)
        B(0, boca + .4, 0, 1.4, 1.1, 1.4, "liq_pocao_mana", rolha, gira=45)
        B(0, boca + 1.45, 0, .9, .55, .9, "liq_pocao_mana", rolha, gira=45)
        B(0, boca + 1.95, 0, .4, .45, .4, "branco", rolha)
        m.anel(n + .35, g + .7, .5, .4, "prata")
        for s in (-1, 1):                                                          # asinhas de prata nos ombros
            B(s * (W / 2 + .15), top - .55, 0, .5, 1.3, 1.0, "prata")
            B(s * (W / 2 + .5), top + .35, 0, .5, .7, .7, "prata")
    else:
        B(0, boca - .2, 0, g - .25, 1.35, g - .25, "cortica", rolha)
        B(0, boca + 1.05, 0, g - .1, .35, g - .1, "cortica", rolha)
    if nome == "pocao_cura_1":                                                     # só barbante com nó e ponta solta
        m.anel(n + .5, g + .55, .35, .32, "corda")
        B(.5, n + .35, -g / 2 - .4, .55, .6, .35, "corda")
        B(.75, n - .5, -g / 2 - .5, .28, 1.0, .25, "corda", rz=12)
    elif nome in ("pocao_cura_2", "pocao_cura_3"):                                 # cinta de couro com fivela
        m.anel(n + .25, g + .7, .75, .45, "couro")
        B(.35, n + .12, -g / 2 - .5, .95, 1.0, .35, "latao")
        B(.35, n + .42, -g / 2 - .7, .35, .4, .2, "couro")
        B(-g / 2 - .25, n - .5, -g / 2 - .2, .45, 1.2, .3, "couro", rz=-14)
    if nome == "pocao_cura_3":                                                     # cantoneiras de latão, selo de coração, coroa
        for sx in (-1, 1):
            for sz in (-1, 1):
                x, z = sx * (W / 2 - .3), sz * (W / 2 - .3)
                B(x, .2, z, 1.0, 1.0, 1.0, "latao")
                B(x, top - .55, z, .9, .9, .9, "latao")
        B(0, 1.55, -W / 2 - .12, 2.0, 1.9, .35, "latao")
        B(0, 2.3, -W / 2 - .34, 1.3, .75, .2, "fita")
        B(0, 1.85, -W / 2 - .37, .7, .6, .2, "fita")
        m.anel(n + 1.95, g + .65, .35, .35, "latao")
    if nome == "pocao_folego":                                                     # alça de vidro de um lado e uma pena amarrada
        B(W / 2 + .65, n + .5, 0, 1.9, .55, .8, "vidro_verde")
        B(W / 2 + 1.3, top - 1.4, 0, .55, n - top + 2.2, .7, "vidro_verde")
        B(W / 2 + .55, top - 1.6, 0, 1.6, .55, .75, "vidro_verde")
        m.anel(n + .5, g + .55, .35, .32, "corda")
        pend = m.osso("fr_pend", -g / 2 - .3, n + .5, -g / 2)
        B(-g / 2 - .5, n - .9, -W / 2 - .2, .25, 1.6, .25, "corda", pend, rz=-8)
        B(-g / 2 - .8, n - 2.9, -W / 2 - .28, 1.0, 2.1, .2, "pena", pend, rz=-20)
        B(-g / 2 - 1.15, n - 3.45, -W / 2 - .3, .55, .8, .18, "pena", pend, rz=-32)
    else:
        B(-W / 2 + .75, .45 + H * .5, -W / 2 - .06, .35, H * .34, .12, "branco")   # reflexo no vidro
    for i, (x, z) in enumerate(((-.55, -1), (.6, 1))):                             # bolhas presas ao líquido
        o = m.osso(f"fr_bol{i + 1}", x, 1.1, 0)
        B(x, 1.0, z * ((W - .95) / 2 + .02), .45, .45, .2, "branco", o)
    return m, {"pega": .45 + H * .55, "liq": (.8, H * .8), "forma": "pocao", "boca": boca}


def elixir(nome):
    m = M()
    B, W, H = m.b, 3.2, 4.8
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * W / 2, sz * W / 2
            B(x, .25, z, .34, H + .2, .34, "ouro")                                 # quatro colunas finas
            B(x * 1.02, 0, z * 1.02, .7, .65, .7, "ouro")                          # pés
    m.anel(.12, W + .14, .34, .3, "ouro")
    B(0, .3, 0, W - .5, .4, W - .5, "vidro_azul")
    B(0, .45, 0, W - .2, H, W - .2, "casco_azul")
    liq = m.osso("fr_liq", 0, .9, 0)
    B(0, .9, 0, W - 1.0, H * .76, W - 1.0, f"liq_{nome}", liq)
    top = .45 + H
    m.anel(top - .22, W + .22, .34, .34, "ouro")
    for k, (dx, a) in enumerate(((0, .9), (-.45, .4), (.45, .4))):            # filigrana na frente
        B(dx, .4, -W / 2 - .03 - .01 * k, .3, a, .14, "ouro")
    B(0, top - .05, 0, W - .1, .55, W - .1, "vidro_azul")
    B(0, top + .45, 0, W - 1.0, .55, W - 1.0, "vidro_azul")
    B(0, top + .95, 0, W - 1.8, .5, W - 1.8, "vidro_azul")
    n = top + 1.4
    B(0, n, 0, 1.05, 3.0, 1.05, "vidro_azul")
    B(0, n + 2.85, 0, 1.75, .6, 1.75, "vidro_azul")
    anel = m.osso("fr_anel", 0, n + 1.7, 0)
    m.aro8(n + 1.6, 2.05, .2, .24, "ouro", anel)                                   # anel de ouro que flutua em volta do gargalo
    boca = n + 3.45
    rolha = m.osso("fr_rolha", 0, boca, 0)
    B(0, boca - .1, 0, 1.35, .55, 1.35, "ouro", rolha)
    y = boca + .35
    if nome == "elixir_prata":                                                     # lua crescente: barriga grossa, pontas finas
        B(.1, y, 0, 1.3, .6, .66, "ouro", rolha)
        B(-.6, y + .4, 0, .85, .75, .72, "ouro", rolha)
        B(-.85, y + 1.05, 0, .72, 1.25, .66, "ouro", rolha)
        B(-.55, y + 2.2, 0, .8, .65, .6, "ouro", rolha)
        B(.05, y + 2.7, 0, .85, .48, .48, "ouro", rolha)
        B(.7, y + 2.95, 0, .6, .32, .34, "ouro", rolha)
        B(.95, y + .38, 0, .6, .5, .5, "ouro", rolha)
        B(1.3, y + .75, 0, .34, .5, .34, "ouro", rolha)
    else:                                                                          # olho de coruja com penachos
        B(0, y, 0, .8, .5, .7, "ouro", rolha)
        B(0, y + .4, 0, 2.6, 2.0, .8, "ouro", rolha)
        B(0, y + .15, 0, 1.7, 2.5, .65, "ouro", rolha)
        for s in (-1, 1):
            B(0, y + .7, s * .53, 1.45, 1.4, .24, "liq_elixir_coruja", rolha)
            B(0, y + .93, s * .74, .62, .86, .24, "preto", rolha)
        B(-.2, y + 1.45, -.93, .24, .24, .2, "branco", rolha)
        for s in (-1, 1):
            B(s * 1.15, y + 2.25, 0, .65, .7, .55, "ouro", rolha)
            B(s * 1.5, y + 2.8, 0, .4, .6, .4, "ouro", rolha)
    for i, (x, z) in enumerate(((-.5, -1), (.45, 1))):                             # faíscas dentro do líquido
        o = m.osso(f"fr_bol{i + 1}", x, 1.3, 0)
        B(x, 1.2, z * ((W - 1.0) / 2 + .02), .32, .32, .2, "branco", o)
    return m, {"pega": 2.7, "liq": (.9, H * .76), "forma": "elixir", "boca": boca}


def oleo(nome):
    m = M()
    B, W, H = m.b, 5.0, 3.6
    B(0, 0, 0, W - .8, .55, W - .8, "vidro_escuro")
    B(0, .4, 0, W, H, W - .4, "casco_escuro")
    for sx in (-1, 1):                                                             # nervuras do pote
        B(sx * (W / 2 - .12), .3, -(W - .4) / 2 + .12, .5, H + .2, .5, "vidro_escuro")
    liq = m.osso("fr_liq", 0, .75, 0)
    B(0, .75, 0, W - .9, H * .68, W - 1.3, f"liq_{nome}", liq)
    top = .4 + H
    B(0, top - .1, 0, W - .7, .65, W - 1.0, "vidro_escuro")
    B(0, top + .5, 0, 3.2, .8, 3.2, "vidro_escuro")
    B(0, top + 1.2, 0, 3.6, .5, 3.6, "vidro_escuro")
    m.anel(top + .62, 3.8, .42, .4, "corda")
    B(1.0, top + .45, -2.0, .75, .75, .4, "corda")
    B(.55, top - .5, -2.3, .28, 1.0, .22, "corda", rz=-18)
    boca = top + 1.7
    rolha = m.osso("fr_rolha", 0, boca, 0)
    m.bola(boca - .1, ((1.1, 3.1),), "cera", rolha)
    m.bola(boca + .85, ((.45, 3.5),), "cera", rolha)
    B(-1.0, boca - .7, -1.55, .7, .9, .3, "cera", rolha)                           # pingo de cera
    selo = {"oleo_fogo": "brasa", "oleo_gelo": "liq_oleo_gelo", "oleo_sagrado": "ouro"}[nome]
    if nome == "oleo_sagrado":
        B(0, boca + 1.45, 0, .5, .25, 1.8, selo, rolha)
        B(0, boca + 1.48, -.3, 1.4, .25, .45, selo, rolha)
    elif nome == "oleo_gelo":
        B(0, boca + 1.45, 0, .45, .3, 1.7, selo, rolha)
        B(0, boca + 1.47, 0, 1.7, .3, .45, selo, rolha)
        B(0, boca + 1.49, 0, 1.1, .34, 1.1, selo, rolha, gira=45)
    else:
        B(0, boca + 1.45, 0, 1.1, .5, 1.1, selo, rolha, gira=45)
        B(0, boca + 1.9, 0, .5, .45, .5, selo, rolha)
    # o pincel pendurado no barbante, do lado direito: cabo, virola e cerdas
    p = m.osso("fr_pincel", 3.0, top + .6, -1.6)
    B(2.55, top - 1.1, -2.2, .62, 2.6, .62, "lenho", p, rz=14)
    B(2.95, top - 1.95, -2.2, .9, .95, .75, "ferro", p, rz=14)
    B(3.3, top - 3.5, -2.2, 1.5, 1.65, .7, "cerda", p, rz=14)
    g = m.osso("fr_gota", 3.4, top - 3.3, -2.2, "fr_pincel")
    B(3.65, top - 4.05, -2.2, .8, .65, .55, f"liq_{nome}", g)
    B(-W / 2 + .9, 1.6, -(W - .4) / 2 - .06, .4, 1.3, .12, "branco")
    return m, {"pega": 2.4, "liq": (.75, H * .68), "forma": "oleo", "boca": boca}


def arremesso(nome):
    m = M()
    B, L, G = m.b, f"liq_{nome}", "vidro_verde"
    B(0, 0, 0, 2.6, .6, 2.6, G)                                                    # fundo
    B(0, .45, 0, 3.6, .55, 3.6, G)
    liq = m.osso("fr_liq", 0, .9, 0)
    m.bola(.9, ((.7, 4.2), (.75, 5.3), (1.7, 5.9), (.75, 5.3), (.6, 4.2)), L, liq)
    B(0, 5.3, 0, 3.6, .55, 3.6, G)
    B(0, 5.75, 0, 2.6, .5, 2.6, G)
    B(0, 6.15, 0, 1.7, .8, 1.7, G)
    B(0, 6.8, 0, 2.6, .6, 2.6, G)
    # rede de corda escura: três aros e um X em cada um dos quatro lados
    m.aro8(5.3, 2.1, .36, .36, "corda_escura")
    m.aro8(.72, 2.2, .36, .36, "corda_escura")
    m.aro8(6.45, 1.05, .34, .3, "corda_escura")
    comp, ang = 5.6, 40
    for s in (-1, 1):
        for t in (-1, 1):
            f = 3.02 + (.09 if t > 0 else 0)
            B(0, 3.2 - comp / 2, s * f, .34, comp, .24, "corda_escura", rz=ang * t)
            B(s * f, 3.2 - comp / 2, 0, .24, comp, .34, "corda_escura", rx=ang * t, em=(s * f, 3.2, 0))
    boca = 7.45
    B(0, boca - .2, 0, 1.6, 1.35, 1.6, "cortica")
    pv = m.osso("fr_pavio", 0, boca + 1.1, 0)
    B(0, boca + 1.05, 0, .42, 1.0, .42, "pavio", pv)
    B(.3, boca + 1.8, 0, .42, .8, .42, "pavio", pv, rz=28)
    br = m.osso("fr_brasa", .55, boca + 2.6, 0, "fr_pavio")
    B(.62, boca + 2.4, 0, .62, .62, .62, "brasa", br)
    B(-.75, 3.2, -3.0, .45, 1.1, .12, "branco")
    B(-.95, 2.5, -3.01, .4, .4, .12, "branco")
    return m, {"pega": 3.0, "liq": (.9, 4.5), "forma": "arremesso", "boca": boca}


def bruxa(nome):
    m = M()
    B, L, G = m.b, f"liq_{nome}", "vidro_claro"
    B(0, 0, 0, 2.8, .6, 2.8, G)
    liq = m.osso("fr_liq", 0, .5, 0)
    m.bola(.5, ((.55, 3.6), (.6, 4.6), (1.4, 5.1), (.55, 4.4), (.45, 3.0)), L, liq)   # bojo de baixo
    B(0, 4.05, 0, 1.7, .9, 1.7, G)                                                 # cintura
    m.bola(4.95, ((.45, 2.6), (1.1, 3.4), (.4, 2.5)), L, liq)                      # bojo de cima
    B(0, 6.9, 0, 1.8, .45, 1.8, G)
    B(.1, 7.2, 0, 1.3, .95, 1.3, G)                                               # gargalo torto
    B(.55, 7.85, 0, 1.25, 1.25, 1.25, G, rz=34)
    B(1.15, 8.75, 0, 1.8, .5, 1.8, G, rz=42)
    boca = 9.2
    rolha = m.osso("fr_rolha", 1.4, boca, 0)
    B(1.6, boca - .2, 0, 1.0, .9, 1.0, "cortica", rolha, rz=42)
    for x, y, z, a, ang in ((2.0, 9.5, -.25, 1.9, 20), (2.2, 9.55, .2, 1.7, 42), (2.35, 9.3, -.05, 1.8, 66), (1.75, 9.65, .3, 1.5, 4)):
        B(x, y, z, .38, a, .38, "erva", rolha, rz=ang)
        r = math.radians(ang)
        B(x + math.sin(r) * a / 2, y + a / 2 + math.cos(r) * a / 2 - .2, z, .62, .62, .55, "erva", rolha, rz=ang)
    cordao = {"bruxa_sapo": "corda", "bruxa_trocapele": "couro"}.get(nome, "fita")
    m.aro8(4.25, 1.15, .55, .42, cordao)
    B(.2, 4.1, -1.55, .9, .85, .55, cordao)                                        # nó e laçadas
    B(-.65, 4.4, -1.7, 1.1, .42, .35, cordao, rz=-28)
    B(1.05, 4.4, -1.7, 1.1, .42, .35, cordao, rz=28)
    B(.75, 2.9, -2.68, .26, 1.5, .24, cordao, rz=16)
    pend = m.osso("fr_pend", .2, 4.0, -1.8)
    B(.2, 2.6, -2.72, .26, 1.5, .24, cordao, pend)
    z = -2.95
    if nome == "bruxa_trocapele":                                                  # pele trocada: tira de escamas enrolando
        B(.2, 1.7, z, 1.25, 1.1, .35, "pele", pend)
        B(.55, .85, z, .9, 1.0, .3, "pele", pend, rz=18)
        B(.6, .1, z, .65, .9, .26, "pele", pend, rz=-20)
        B(-.1, 2.3, z - .22, .3, .3, .15, "preto", pend)
        B(.5, 2.3, z - .22, .3, .3, .15, "preto", pend)
    elif nome == "bruxa_sapo":                                                     # sapinho agarrado no cordão
        B(.2, 1.2, z - .1, 1.7, 1.2, .9, "sapo", pend)
        for s in (-1, 1):
            B(.2 + s * .55, 2.25, z - .15, .75, .7, .65, "brasa", pend)
            B(.2 + s * .55, 2.42, z - .55, .3, .34, .15, "preto", pend)
            B(.2 + s * 1.1, .8, z - .1, .55, .75, .6, "sapo", pend, rz=s * 30)
        B(.2, 1.5, z - .6, 1.0, .2, .15, "preto", pend)
    elif nome == "bruxa_mentira":                                                  # máscara de duas caras
        B(-.27, .95, z - .1, .95, 1.8, .45, "branco", pend)
        B(.68, .95, z - .1, .95, 1.8, .45, "cera", pend)
        B(-.27, 1.95, z - .4, .42, .3, .15, "preto", pend)
        B(.68, 1.95, z - .4, .42, .3, .15, "branco", pend)
        B(-.15, 1.3, z - .4, .5, .22, .15, "fita", pend)
        B(.56, 1.45, z - .4, .5, .22, .15, "fita", pend)
        B(.2, .5, z - .1, 1.0, .5, .4, "branco", pend)
    else:                                                                          # lua de prata (branca, para ler sobre o azul)
        B(.3, .55, z, 1.3, .55, .45, "branco", pend)
        B(-.35, .95, z, .65, 1.4, .5, "branco", pend)
        B(.05, 2.2, z, 1.2, .55, .45, "branco", pend)
        B(.95, .9, z, .45, .5, .35, "branco", pend)
        B(.8, 2.0, z, .4, .45, .32, "branco", pend)
        B(.45, 1.35, z, .4, .4, .3, "ouro", pend)
    B(-1.55, 2.0, -2.56, .4, 1.0, .12, "branco")
    B(-.9, 5.3, -1.66, .35, .6, .12, "branco")
    for i, (x, zz) in enumerate(((-.7, -1), (.8, 1))):
        o = m.osso(f"fr_bol{i + 1}", x, 1.4, 0)
        B(x, 1.3, zz * 2.53, .4, .4, .18, "branco", o)
    return m, {"pega": 2.6, "liq": (.5, 5.85), "forma": "bruxa", "boca": boca}


def borra(nome):
    m = M()
    B = m.b
    m.bola(0, ((.6, 4.0), (.9, 5.6)), "barro")
    m.aro8(1.45, 2.8, 1.15, 1.0, "barro")
    m.aro8(2.55, 3.15, 1.15, .9, "barro")
    m.aro8(3.67, 3.4, .5, .7, "barro_beira")
    liq = m.osso("fr_liq", 0, 1.5, 0)
    m.bola(1.5, ((1.85, 5.4),), "liq_borra", liq)
    for i, (x, z, e) in enumerate(((-1.2, -.6, .95), (.9, .7, .75), (.2, -1.6, .55))):   # grumos que sobem
        o = m.osso(f"fr_bol{i + 1}", x, 3.4, z, "fr_liq")
        B(x, 3.1, z, e, e * .8, e, "liq_borra", o)
    for i, (x, y, z, e) in enumerate(((-1.4, 5.2, 0, .9), (-.2, 6.5, .5, .65))):         # bolhas soltas no ar
        o = m.osso(f"fr_ar{i + 1}", x, y, z)
        B(x, y, z, e, e, e, "vidro_claro", o)
    for x, z, a, ang in ((2.0, -.3, 3.0, 28), (2.35, .25, 2.4, 52), (1.75, .6, 2.2, 8)):   # gravetos
        B(x, 3.0, z, .4, a, .4, "lenho", rz=ang)
    pend = m.osso("fr_pend", 3.5, 3.9, -1.2)
    B(3.55, 3.75, -1.2, .9, .5, .5, "corda", pend)
    B(3.95, 1.9, -1.2, .36, 2.1, .36, "corda", pend)
    B(4.2, .7, -1.2, .36, 1.4, .36, "corda", pend, rz=26)
    B(4.6, .15, -1.2, .7, .5, .45, "corda", pend)
    return m, {"pega": 1.7, "liq": (1.5, 1.85), "forma": "borra", "boca": 4.2}


FRASCOS = {
    **{n: pocao for n in ("pocao_cura_1", "pocao_cura_2", "pocao_cura_3", "pocao_mana", "pocao_folego")},
    **{n: elixir for n in ("elixir_prata", "elixir_coruja")},
    **{n: oleo for n in ("oleo_fogo", "oleo_gelo", "oleo_sagrado")},
    **{n: arremesso for n in ("frasco_nevoa", "frasco_acido", "frasco_gelo")},
    **{n: bruxa for n in ("bruxa_trocapele", "bruxa_sapo", "bruxa_mentira", "bruxa_lua")},
    "borra": borra,
}


def modelo(nome):
    m, info = FRASCOS[nome](nome)
    fecha(m.C)
    return m, info


# ---------------------------------------------------------------- textura: cada face desenhada, sem ruído

FACES = ("north", "south", "east", "west", "up", "down")


def pinta(nm, w, a, face):
    """(rgba a x w, luz própria a x w)"""
    liso, nm = nm.endswith("*"), nm.rstrip("*")
    cores, desenho, _, _, luz = MATS[nm]
    linha, sombra, base, claro = (np.array(c, float) for c in cores)
    px = np.zeros((a, w, 4)); px[..., :3] = base; px[..., 3] = 255
    lz = np.full((a, w), luz)
    if desenho == "casco":
        px[..., 3] = 0

        def poe(y, x, c): px[y, x] = [*c, 255]
        if face in ("up", "down"):
            for x in range(w): poe(0, x, sombra); poe(a - 1, x, sombra)
            for y in range(a): poe(y, 0, sombra); poe(y, w - 1, sombra)
        else:
            for x in range(w): poe(0, x, claro); poe(a - 1, x, sombra)
            for y in range(a): poe(y, 0, base); poe(y, w - 1, sombra)
            if face in ("north", "east") and w >= 6 and a >= 5:      # o reflexo que faz ler como vidro
                for y in range(1, min(a - 2, 1 + max(2, a // 2))): poe(y, 1, claro)
                poe(1, 2, claro); poe(a - 2, w - 2, base)
    elif desenho == "vidro":
        if w >= 3: px[:, -1, :3] = sombra; px[:, 0, :3] = sombra; px[:, 1, :3] = claro
        if a >= 3: px[-1, :, :3] = sombra
        if face == "up": px[..., :3] = base; px[0, :, :3] = claro; px[:, 0, :3] = claro
    elif desenho == "liquido":
        fundo, meio, clar, faisca = linha, sombra, base, claro
        px[..., :3] = meio
        if face == "up":
            px[..., :3] = clar
            px[max(0, a // 4):max(1, a // 4 + 1), max(0, w // 4):max(1, w // 2), :3] = faisca
        elif face == "down":
            px[..., :3] = fundo
        else:
            px[:max(1, a // 5), :, :3] = clar                         # a linha da superfície
            px[a - max(1, a // 4):, :, :3] = fundo
            if w >= 3: px[1:, -1, :3] = fundo
            if w >= 4 and a >= 4:
                px[a // 4 + 1:a * 3 // 4, 1, :3] = clar
                px[a // 4 + 1, 1, :3] = faisca
            if w >= 7 and a >= 6: px[a * 2 // 3, w * 2 // 3, :3] = faisca
        lz[px[..., 0] == fundo[0]] = luz // 2
    elif desenho == "redondo":
        px[..., :3] = sombra
        if face == "up": px[..., :3] = sombra * .6 + base * .4
        if face == "north" and w >= 6 and a >= 4 and not liso: px[1:max(2, a - 1), 1, :3] = base; px[1, 1, :3] = claro
    elif desenho == "chapado":
        if a >= 3 and w >= 3: px[0, :, :3] = claro; px[-1, :, :3] = sombra
    elif desenho == "cortica":
        px[0, :, :3] = claro
        for y in range(a):
            for x in range(w):
                if (x * 3 + y * 5) % 11 == 4: px[y, x, :3] = sombra
        if a >= 3: px[-1, :, :3] = sombra
    elif desenho == "corda":
        for y in range(a):
            for x in range(w):
                k = (x + y) % 3
                px[y, x, :3] = claro if k == 0 else base if k == 1 else sombra
    elif desenho == "cerda":
        for x in range(w): px[:, x, :3] = claro if x % 3 == 0 else base if x % 3 == 1 else sombra
        px[0, :, :3] = sombra
    elif desenho == "escama":
        for y in range(a):
            for x in range(w):
                if (x + 2 * (y % 2)) % 3 == 0: px[y, x, :3] = sombra
        px[0, :, :3] = claro
    else:                                                             # liso, metal, veio
        if w >= 3: px[:, -1, :3] = sombra; px[:, 0, :3] = claro if desenho == "metal" else base
        if a >= 3: px[-1, :, :3] = sombra; px[0, :, :3] = claro
        if desenho == "veio" and w >= 3: px[1:-1 or None, w // 2, :3] = sombra
        if desenho == "metal" and w >= 2 and a >= 2: px[0, 0, :3] = claro
    k = {"north": 1.0, "south": .95, "east": .86, "west": .86, "up": 1.08, "down": .72}[face]
    if luz: k = {"down": .85, "east": .93, "west": .93}.get(face, 1.0)
    px[..., :3] = np.clip(px[..., :3] * k, 0, 255)
    return px.astype(np.uint8), lz


def atlas(C):
    """empacota os retalhos (iguais são divididos); devolve cor, mer, brilho, uv de cada caixa e o lado da textura"""
    for lado, tx in ((64, 2.6), (64, 2.2), (64, 2.0), (128, 2.6), (128, 2.0), (64, 1.5)):
        vistos, chaves = {}, []
        for c in C:
            e, a, w = c["e"], c["h"], c["w"]
            for f, (du, dv) in zip(FACES, ((e, a), (e, a), (w, a), (w, a), (e, w), (e, w))):
                pw, pa = max(1, int(round(du * tx))), max(1, int(round(dv * tx)))
                px, lz = pinta(c["mat"], pw, pa, f)
                k = (pw, pa, MATS[c["mat"].rstrip("*")][2:4], px.tobytes(), lz.tobytes())
                vistos.setdefault(k, (px, lz)); chaves.append(k)
        lugar, x, y, alt = {}, 0, 0, 0
        for k in sorted(vistos, key=lambda k: (-k[1], -k[0])):
            w, a = k[0], k[1]
            if x + w > lado: x, y, alt = 0, y + alt, 0
            if y + a > lado: break
            lugar[k] = (x, y); x += w; alt = max(alt, a)
        else:
            break
    else:
        raise AssertionError("atlas cheio")
    cor = np.zeros((lado, lado, 4), np.uint8); mer = np.zeros((lado, lado, 3), np.uint8); glow = np.zeros_like(cor)
    for k, (x, y) in lugar.items():
        w, a, (metal, asp) = k[:3]
        px, lz = vistos[k]
        sel = px[..., 3] > 0
        cor[y:y + a, x:x + w] = px
        mer[y:y + a, x:x + w] = np.dstack([np.full((a, w), metal), np.where(sel, lz * 8 // 10, 0), np.full((a, w), asp)])
        g = np.where((sel & (lz > 0))[..., None], px, 0)
        g[..., 3] = np.where(sel & (lz > 0), np.clip(255 - lz, 40, 235), 0)
        glow[y:y + a, x:x + w] = g
    uvs = [{f: {"uv": list(lugar[chaves[i * 6 + j]]), "uv_size": [chaves[i * 6 + j][0], chaves[i * 6 + j][1]]} for j, f in enumerate(FACES)} for i in range(len(C))]
    return cor, mer, glow, uvs, lado


# ---------------------------------------------------------------- caixas no formato do .geo.json

r4 = lambda v: round(float(v), 4)


def cubos(C, uvs, base):
    """`base` = onde fica o (0, 0, 0) do modelo"""
    P = lambda p: [r4(base[k] + p[k]) for k in range(3)]
    out = []
    for c, uv in zip(C, uvs):
        o = {"origin": P((c["x"], c["y"], c["z"])), "size": [r4(c["e"]), r4(c["h"]), r4(c["w"])], "uv": uv}
        if c.get("gira"): o.update(pivot=P((0, 0, 0)), rotation=[0, r4((c["gira"] + 180) % 360 - 180), 0])
        if c.get("rz"): o.update(pivot=P((c["x"] + c["e"] / 2, c["y"] + c["h"] / 2, c["z"] + c["w"] / 2)), rotation=[0, 0, c["rz"]])
        if c.get("rx"): o.update(pivot=P(c["em"]), rotation=[c["rx"], 0, 0])
        out.append(o)
    return out


def grava_tex(G, T, nome, cor, mer, glow):
    T.mkdir(parents=True, exist_ok=True)
    Image.fromarray(cor).save(T / f"{nome}.png"); Image.fromarray(mer).save(T / f"{nome}_mer.png"); Image.fromarray(glow).save(T / f"{nome}_glow.png")
    for n, c in ((nome, nome), (f"{nome}_glow", f"{nome}_glow")):
        G["grava"](T / f"{n}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": c, "metalness_emissive_roughness": f"{nome}_mer"}})


def liga(G):
    """G = globals() de gen_armas: gera os frascos depois das armas"""
    import frascos_gesto
    antes = G["main"]

    def main():
        antes()
        frascos_gesto.gera(G)

    G["main"] = main
