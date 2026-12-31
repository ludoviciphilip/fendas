"""Armas à distância a vapor (0.16.9), em caixas, a partir de docs/concept (escolhidos de 30/12).
Desenho: y = para a frente a partir do punho, z = para cima (nas armas de fogo), x = espessura (+x = lado da manivela).
No arco, y = o eixo dos braços e z- = para onde a flecha sai (como em distancia.py). `u` = px do jogo por unidade do desenho.
Cada caixa diz matéria e osso; os ossos `vd_*` mexem (addon/scripts/gen_armas.py chama `liga`)."""
import math
from materiais import h

# cinco tons por matéria, do escuro ao claro
TONS = {
    "noz": h("23130b 331d11 442818 573521 6b452c"), "noz_c": h("311c10 432817 58361f 6e4628 855833"),
    "latao": h("3a2a0f 564116 745a22 92752f b09348"), "latao_e": h("2a1e0a 3d2e0f 564216 6f5720 896f2e"),
    "ferro": h("17181a 232528 323539 45494e 5d6269"), "ferro_c": h("3b3f43 54595e 6f757b 8d949a adb3b9"),
    "bronze": h("331c0d 4b2b14 653c1d 805027 9c6736"), "bronze_c": h("47290f 653c18 845223 a36a30 c08646"),
    "cobre": h("3f1d10 5c2b18 7d3d23 9e5232 bd6d48"), "couro": h("2a130d 3d1d12 522818 683421 80432c"),
    "corda": h("5d5344 776b57 93866d ada085 c8bc9e"), "corrente": h("1d1f22 34373c 4f535a 6c727a 8d939b"),
    "preto": h("050404 0a0808 0f0c0b 15110f 1c1714"), "pena": h("8d8374 ada393 c9c0ae e0d8c8 f4eee0"),
    "teixo": h("2f1c10 472b18 603b21 7a4d2c 955f37"),
}
METAL = {"latao": (170, 80), "latao_e": (150, 100), "ferro": (130, 140), "ferro_c": (170, 100), "bronze": (150, 110), "bronze_c": (170, 90),
         "cobre": (160, 100), "corrente": (150, 110)}


class M:
    def __init__(self, u):
        self.u, self.C, self.ossos = u, [], {}

    def avanca(self, dy):
        """a mão passa a pegar `dy` mais atrás: o desenho inteiro vai para a frente"""
        s = lambda p: (p[0], p[1] + dy, p[2])
        for c in self.C:
            c["de"], c["ate"] = s(c["de"]), s(c["ate"])
            if "pivo" in c: c["pivo"] = s(c["pivo"])
        for d in self.ossos.values(): d["pivo"] = s(d["pivo"])
        return self

    def osso(self, nome, pivo, pai="vd_recuo"):
        self.ossos[nome] = {"pivo": pivo, "pai": pai}
        return nome

    def b(self, mat, x, y, z, osso="vd_recuo", rx=0, ry=0, rz=0, pivo=None):
        c = {"mat": mat, "de": (x[0], y[0], z[0]), "ate": (x[1], y[1], z[1]), "osso": osso}
        if rx or ry or rz:
            c["giro"] = (rx, ry, rz)
            c["pivo"] = pivo or ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2)
        self.C.append(c)
        return c

    def s(self, mat, ex, y, z, osso="vd_recuo", **k):
        """caixa centrada em x, com meia espessura `ex`"""
        return self.b(mat, (-ex, ex), y, z, osso, **k)

    def oito(self, mat, y, z, r, osso="vd_recuo", cx=0.0):
        """cano oitavado ao longo de y: três caixas em degrau"""
        zc = z
        for i, (a, b) in enumerate(((r, r * .42), (r * .42, r), (r * .76, r * .76))):
            e = i * .04
            self.b(mat, (cx - a, cx + a), (y[0] + e, y[1] - e), (zc - b, zc + b), osso)

    def aro(self, mat, x, cy, cz, r, gr, osso="vd_recuo", n=12):
        """aro no plano y-z (eixo x), de raio de fora `r` e grossura `gr`"""
        meio = r * math.tan(math.pi / n) * 1.04
        for i in range(n):
            e = (i % 2) * .12
            self.b(mat, (x[0] - e, x[1] + e) if e else x, (cy - meio, cy + meio), (cz + r - gr, cz + r), osso, rx=i * 360 / n, pivo=(0, cy, cz))

    def raios(self, mat, x, cy, cz, r, gr, osso="vd_recuo", n=4, giro=0):
        for i in range(n):
            e = i * .06
            self.b(mat, (x[0] + e, x[1] - e), (cy - gr / 2, cy + gr / 2), (cz - r, cz + r), osso, rx=giro + i * 180 / n + .001, pivo=(0, cy, cz))

    def engrenagem(self, mat, x, cy, cz, r, osso="vd_recuo", n=8, furo="ferro"):
        """roda dentada vista de lado (eixo x)"""
        a = r * .62
        for i in range(2):
            self.b(mat, (x[0] + i * .05, x[1] - i * .05), (cy - a, cy + a), (cz - a, cz + a), osso, rx=i * 45 + .001, pivo=(0, cy, cz))
        for i in range(n):
            self.b(mat, (x[0] + .12, x[1] - .12), (cy - r * .17, cy + r * .17), (cz + a * .8, cz + r), osso, rx=i * 360 / n + .001, pivo=(0, cy, cz))
        d = max(.35, r * .24)
        self.b(furo, (x[0] - .16, x[1] + .16), (cy - d, cy + d), (cz - d, cz + d), osso)


# ------------------------------------------------------------------ Arco de Roldanas
ARCO_Y, ARCO_Z = 30.5, 10.0   # centro das roldanas
ARCO_R = 5.6
ARCO_CORDA = ARCO_Z + ARCO_R - .5   # z da corda


def arco_roldanas():
    m = M(.5)
    # punho: couro enrolado, mais estreito no meio
    m.s("couro", 1.9, (-4.5, 3.5), (-1.7, 1.7))
    for y in (-3.6, -1.2, 1.2):
        m.s("couro", 2.15, (y, y + 1.1), (-1.95, 1.95), rz=0)
    # miolo de madeira acima e abaixo do punho e as chapas de latão que avançam
    for s in (1, -1):
        Y = lambda a, b: (a, b) if s > 0 else (-b, -a)
        m.s("noz", 1.8, Y(3.5, 9.5), (-1.3, 2.6))
        m.s("noz", 1.6, Y(9.5, 13), (-1.6, 1.7))
        m.s("latao", 2.0, Y(5.5, 13), (-2.9, -1.2))
        m.s("latao_e", 2.15, Y(5.5, 6.6), (-3.3, -1.0))
        m.s("latao_e", 2.15, Y(12, 13), (-3.3, -1.0))
        m.s("ferro_c", .5, Y(11.2, 12), (-3.6, -2.9))
        m.s("ferro_c", .5, Y(6.6, 7.4), (-3.6, -2.9))
        # braço: degraus que voltam para a roldana
        for i, (a, b, z) in enumerate(((13, 15, -.9), (15, 17, -.1), (17, 19, .9), (19, 21, 2.1), (21, 23, 3.4), (23, 25, 4.8), (25, 27, 6.3), (27, 29, 7.9))):
            m.s("noz" if i % 3 else "noz_c", 1.35 - i * .02, Y(a - .15, b + .15), (z - 1.1, z + 1.8))
        m.s("noz", 1.75, Y(28.5, 31.5), (8.6, 11.4))   # a orelha que segura o eixo
    # mecanismo acima do punho: duas engrenagens e o gancho do descanso da flecha
    m.engrenagem("ferro_c", (-2.6, -1.7), 6.0, 1.6, 2.0)
    m.engrenagem("ferro_c", (1.7, 2.6), 6.0, 1.6, 2.0)
    m.engrenagem("latao_e", (-2.2, 2.2), 4.6, 3.6, 1.2, n=6)
    m.s("latao", .6, (3.6, 4.8), (-4.6, -1.5))
    m.s("latao", .6, (4.8, 6.6), (-4.6, -3.7))
    # roldanas com raios, cada uma no seu osso
    for nome, s in (("vd_roda_s", 1), ("vd_roda_i", -1)):
        cy = s * ARCO_Y
        o = m.osso(nome, (0, cy, ARCO_Z))
        for x in ((-1.5, -.5), (.5, 1.5)):
            m.aro("latao", x, cy, ARCO_Z, ARCO_R, 1.5, o)
        m.aro("latao_e", (-.45, .45), cy, ARCO_Z, ARCO_R - .8, 1.1, o)
        m.raios("latao", (-.65, .65), cy, ARCO_Z, ARCO_R - 1.0, .95, o, n=4)
        m.s("latao_e", 1.95, (cy - 1.1, cy + 1.1), (ARCO_Z - 1.1, ARCO_Z + 1.1), o)
        m.s("ferro_c", 2.15, (cy - .45, cy + .45), (ARCO_Z - .45, ARCO_Z + .45), o)
    # corda dobrada: duas metades (dobram na puxada) e o cabo de trás, que não sai do lugar
    cs = m.osso("vd_corda_s", (0, ARCO_Y, ARCO_CORDA))
    ci = m.osso("vd_corda_i", (0, -ARCO_Y, ARCO_CORDA))
    m.s("corda", .32, (0, ARCO_Y), (ARCO_CORDA - .32, ARCO_CORDA + .32), cs)
    m.s("corda", .32, (-ARCO_Y, 0), (ARCO_CORDA - .32, ARCO_CORDA + .32), ci)
    m.b("corda", (.55, 1.05), (-ARCO_Y, ARCO_Y), (ARCO_Z + ARCO_R - 2.5, ARCO_Z + ARCO_R - 2.0))
    # flecha encaixada (só aparece puxando)
    f = m.osso("vd_flecha", (0, 0, ARCO_CORDA))
    z1 = ARCO_CORDA
    m.b("teixo", (1.0, 1.7), (-.35, .35), (z1 - 27, z1), f)
    m.b("ferro_c", (.6, 2.1), (-1.0, 1.0), (z1 - 29, z1 - 27), f)
    m.b("ferro_c", (.9, 1.8), (-.45, .45), (z1 - 30.6, z1 - 29), f)
    m.b("pena", (1.2, 1.5), (-1.7, 1.7), (z1 - 6, z1 - 1), f)
    m.b("pena", (-.1, 2.8), (-.2, .2), (z1 - 6, z1 - 1), f)
    return m


# ------------------------------------------------------------------ Besta de Manivela
BESTA_PONTA, BESTA_Y, BESTA_PUXA, BESTA_Z = 14.0, 20.0, 9.0, 3.0   # meia largura do arco, y das pontas, recuo da corda, altura


def besta_manivela():
    m = M(.45)
    # trilho: a coronha comprida, com a canaleta do virote
    m.s("noz", 2.2, (-10, 24), (-1.5, 1.7))
    for x in ((-2.2, -.6), (.6, 2.2)):
        m.b("noz_c", x, (-2, 24.6), (1.6, 2.5))
    m.s("ferro", .55, (-2, 24.4), (1.55, 1.9))
    m.s("noz_c", 2.6, (19.5, 24.8), (-1.9, .6))
    m.s("ferro_c", 2.45, (18.4, 19.6), (-1.75, 2.7))
    m.s("ferro_c", 2.45, (-1.6, -.4), (-1.75, 2.0))
    # estribo quadrado na boca
    for x in ((-3.4, -2.0), (2.0, 3.4)):
        m.b("ferro_c", x, (23, 29.5), (-1.3, .3))
    m.s("ferro_c", 3.35, (28.2, 30), (-1.35, .35))
    # arco de ferro em degraus, voltando para as pontas
    for s in (1, -1):
        X = lambda a, b: (a, b) if s > 0 else (-b, -a)
        for i, (a, b, y) in enumerate(((2.0, 5.5, 22.6), (5.3, 9, 21.6), (8.8, 11.6, 20.6), (11.4, 13.2, 19.3), (13.0, BESTA_PONTA + 1.0, 18.2))):
            m.b("ferro_c" if i % 2 == 0 else "ferro", X(a, b), (y, y + 2.3), (-.4 + i * .03, 2.6 - i * .03))
        m.b("ferro", X(BESTA_PONTA - .6, BESTA_PONTA + .9), (BESTA_Y - 1.4, BESTA_Y + .5), (2.3, BESTA_Z + .5))
    # corda reta (solta); a animação a puxa até a noz
    for nome, s in (("vd_corda_s", 1), ("vd_corda_i", -1)):
        o = m.osso(nome, (s * BESTA_PONTA, BESTA_Y, BESTA_Z))
        x = (0, BESTA_PONTA) if s > 0 else (-BESTA_PONTA, 0)
        m.b("corrente", x, (BESTA_Y - .45, BESTA_Y + .45), (BESTA_Z - .35, BESTA_Z + .35), o)
    # a noz: dois dentes no fim da canaleta, onde o vértice da corda armada se prende
    for x in ((-1.3, -.55), (.55, 1.3)):
        m.b("latao", x, (BESTA_Y - BESTA_PUXA - 1.0, BESTA_Y - BESTA_PUXA - .45), (1.7, 3.6))
    # virote no trilho
    v = m.osso("vd_virote", (0, 10, 3))
    m.s("teixo", .4, (BESTA_Y - BESTA_PUXA + .3, 23.5), (2.5, 3.3), v)
    m.s("ferro_c", .8, (23.5, 25.5), (2.35, 3.45), v)
    m.s("ferro_c", .4, (25.5, 27), (2.6, 3.2), v)
    m.s("pena", .2, (BESTA_Y - BESTA_PUXA + .6, BESTA_Y - BESTA_PUXA + 3.6), (3.2, 4.2), v)
    # pente alto no meio
    p = m.osso("vd_pente", (0, 2, 3))
    m.s("noz", 2.6, (-.8, 5.2), (2.4, 11.6), p)
    for y in (-.8, 4.5):
        for x in ((-2.9, -2.1), (2.1, 2.9)):
            m.b("ferro_c", x, (y - .15, y + .9), (2.4, 11.8), p)
    m.s("ferro_c", 3.05, (-1.2, 5.7), (2.3, 3.8), p)
    for x in ((-3.05, -1.7), (1.7, 3.05)):
        m.b("ferro_c", x, (-1.2, 5.7), (11.3, 13.2), p)
    for y in ((-1.25, .1), (4.4, 5.75)):
        m.s("ferro_c", 1.75, y, (11.35, 13.15), p)
    m.s("preto", 1.75, (.1, 4.4), (11.2, 12.2), p)
    # guarda-mato pequeno e gatilho, sem punho de pistola
    m.s("ferro_c", .45, (-1.8, 3.6), (-4.9, -4.0))
    m.s("ferro_c", .45, (-1.8, -.9), (-4.5, -1.4))
    m.s("ferro_c", .45, (2.7, 3.6), (-4.5, -1.4))
    m.s("ferro", .35, (.4, 1.3), (-3.4, -1.4), rx=-12)
    # coronha de ombro: pescoço fino e a soleira alta com a chapa de ferro
    m.s("noz", 1.7, (-12.5, -9.6), (-2.6, .9))
    m.s("noz", 2.0, (-15, -12.4), (-4.4, 1.6))
    m.s("noz_c", 2.1, (-20, -15), (-5.8, 2.3))
    m.s("noz", 2.15, (-18.6, -15.4), (2.2, 2.9))
    m.s("ferro_c", 2.35, (-21.3, -19.8), (-6.1, 2.6))
    # roda da manivela, de um lado só (+x), com o punho saindo do eixo
    r = m.osso("vd_manivela", (3.4, -5.5, -.4))
    m.b("ferro", (2.0, 3.2), (-6.7, -4.3), (-1.6, .8))
    m.aro("latao", (2.9, 4.5), -5.5, -.4, 5.2, 1.6, r)
    m.aro("latao_e", (3.2, 4.2), -5.5, -.4, 3.9, .8, r)
    m.raios("latao_e", (3.2, 4.2), -5.5, -.4, 4.0, 1.0, r, n=2)
    m.b("latao", (3.0, 5.0), (-6.7, -4.3), (-1.6, .8), r)
    for i in range(8):     # a roda é uma engrenagem: dentes escuros por fora do aro
        m.b("latao_e", (3.1, 4.3), (-6.1, -4.9), (4.5, 6.0), r, rx=i * 45 + 22.5, pivo=(0, -5.5, -.4))
    m.b("ferro_c", (4.8, 7.4), (-6.0, -5.0), (-.9, .1), r)
    m.b("ferro", (7.0, 8.4), (-6.2, -4.8), (-1.1, 3.2), r)
    m.b("noz_c", (8.3, 11.0), (-6.4, -4.6), (1.8, 3.6), r)
    return m.avanca(4.0)


# ------------------------------------------------------------------ Revólver de Engrenagens
TAMBOR_Y, TAMBOR_Z = 10.6, 6.6


def revolver_engrenagens():
    m = M(.37)
    # punho curvo de nogueira
    for y, z in (((2.2, 6.0), (2.4, 4.6)), ((1.0, 4.8), (.6, 2.6)), ((-.2, 3.6), (-1.4, .8)), ((-1.2, 2.8), (-3.4, -1.2)), ((-2.0, 2.2), (-5.4, -3.2))):
        m.s("noz", 1.35, y, z)
    m.s("noz_c", 1.55, (1.6, 3.6), (-1.0, 2.6))
    m.s("noz_c", 1.56, (.2, 2.4), (-3.6, -.9))
    m.s("latao_e", 1.45, (-2.2, 2.4), (-6.2, -5.3))
    m.s("latao", 1.75, (1.4, 2.4), (-.4, .6))
    # armação de latão: costas, travessa de baixo, travessa de cima e o bloco da frente
    m.s("latao", 1.15, (3.6, 6.4), (3.4, 6.2))
    m.s("latao", 1.0, (4.4, 7.0), (5.8, 9.2))
    m.s("latao", 1.1, (5.6, 16.0), (3.0, 3.9))
    m.s("latao", .8, (6.2, 15.8), (9.5, 10.4))
    m.s("latao", 1.25, (15.0, 18.0), (3.2, 4.6))
    m.s("latao_e", .9, (17.8, 19.4), (3.6, 4.6))
    m.s("ferro", 1.35, (15.0, 20.4), (4.5, 8.2))
    m.s("latao_e", 1.5, (15.0, 15.9), (4.4, 9.6))
    m.s("ferro_c", 1.55, (16.6, 18.6), (5.4, 6.2))
    for x in ((-1.55, -1.3), (1.3, 1.55)):
        m.b("latao_e", x, (5.0, 6.0), (3.6, 4.6))
    # guarda-mato e gatilho
    m.s("latao", .45, (5.4, 11.0), (-.1, .8))
    m.s("latao", .45, (10.0, 11.0), (.6, 3.2))
    m.s("latao", .45, (4.8, 5.8), (.6, 3.2))
    m.s("ferro", .35, (7.0, 8.0), (1.2, 3.2), rx=-16)
    # cão
    c = m.osso("vd_cao", (0, 5.4, 7.6))
    m.s("ferro", .55, (4.0, 5.8), (7.0, 10.0), c)
    m.s("ferro", .5, (2.6, 4.4), (9.2, 10.4), c)
    # tambor grande (gira no eixo do cano), com as caneluras e a engrenagem de trás
    t = m.osso("vd_tambor", (0, TAMBOR_Y, TAMBOR_Z))
    m.oito("ferro", (8.4, 14.8), TAMBOR_Z, 2.75, t)
    for dx, dz in ((0, 2.8), (0, -2.8), (2.8, 0), (-2.8, 0)):
        ex, ez = (.55, .12) if dx == 0 else (.12, .55)
        m.b("preto", (dx - ex, dx + ex), (10.6, 14.2), (TAMBOR_Z + dz - ez, TAMBOR_Z + dz + ez), t)
    m.oito("ferro_c", (14.2, 14.75), TAMBOR_Z, 2.9, t)
    m.oito("latao", (6.6, 8.4), TAMBOR_Z, 2.5, t)
    m.oito("latao_e", (8.3, 9.1), TAMBOR_Z, 3.0, t)
    for i in range(10):
        m.s("latao", .45, (8.2 + (i % 2) * .05, 9.2), (TAMBOR_Z + 2.6, TAMBOR_Z + 3.55), t, ry=i * 36 + .001, pivo=(0, 8.7, TAMBOR_Z))
    # engrenagem aparente, uma de cada lado do tambor
    for nome, s in (("vd_engr", 1), ("vd_engr2", -1)):
        g = m.osso(nome, (s * 3.1, 10.0, TAMBOR_Z))
        m.engrenagem("latao", (2.7, 3.5) if s > 0 else (-3.5, -2.7), 10.0, TAMBOR_Z, 1.75, g, n=8)
    # engrenagens pequenas de cobre na frente da armação
    for x in ((1.2, 1.9), (-1.9, -1.2)):
        m.engrenagem("cobre", x, 16.0, 3.4, 1.2, n=6)
        m.engrenagem("cobre", (x[0] * .95, x[1] * .95), 15.6, 5.0, .75, n=6)
    # cano longo oitavado, vareta por baixo e massa de mira
    m.oito("ferro", (20.0, 33.0), 6.6, 1.3)
    m.oito("ferro_c", (32.4, 33.6), 6.6, 1.5)
    m.s("preto", .55, (33.3, 33.75), (6.05, 7.15))
    m.s("ferro", .6, (19.0, 27.6), (3.7, 4.8))
    m.s("ferro_c", .75, (25.8, 26.8), (3.5, 5.6))
    m.s("latao_e", .45, (30.8, 32.2), (7.7, 8.9))
    return m


# ------------------------------------------------------------------ Arpão a Vapor
CARRETEL_Y, CARRETEL_Z = 15.0, .2


def arpao_vapor():
    m = M(.45)
    # cano de ferro escuro com três aros de latão
    m.oito("ferro", (10, 32.5), 4.8, 2.0)
    for y in (10.2, 20.0, 31.0):
        m.oito("latao", (y, y + 1.6), 4.8, 2.45)
    m.s("preto", .9, (32.3, 32.6), (3.9, 5.7))
    # arpão (some enquanto está fora)
    a = m.osso("vd_arpao", (0, 32, 4.8))
    m.s("ferro_c", .5, (30.0, 39.0), (4.35, 5.25), a)
    m.s("ferro", .9, (34.0, 35.0), (3.9, 5.7), a)
    for y, e in (((38.0, 39.6), 1.9), ((39.4, 40.8), 1.35), ((40.6, 42.0), .8), ((41.8, 43.0), .35)):
        m.s("ferro_c", .4, y, (4.8 - e, 4.8 + e), a)
    for s in (1, -1):
        m.s("ferro_c", .35, (36.4, 38.4), (4.8 + s * 1.7 - .5, 4.8 + s * 1.7 + .5), a)
        m.b("ferro_c", (s * .9 - .45, s * .9 + .45), (38.2, 39.6), (4.45, 5.15), a)
    # couro em volta da culatra
    m.oito("couro", (5.6, 10.4), 4.4, 2.6)
    for y in (6.4, 8.8):
        m.oito("noz", (y, y + 1.0), 4.4, 2.85)
    m.b("ferro_c", (2.6, 3.0), (7.0, 8.4), (3.6, 5.2))
    # caldeira de latão atrás, com cintas de ferro, válvulas e torneira
    m.oito("latao", (-3.4, 5.8), 4.9, 2.55)
    for y in (-2.6, .6, 4.0):
        m.oito("ferro", (y, y + .9), 4.9, 2.75)
    m.oito("latao_e", (-4.6, -3.3), 4.9, 1.6)
    m.s("latao", .45, (-2.0, -1.0), (7.2, 9.4))
    m.s("latao", 1.0, (-2.5, -.5), (9.2, 10.2))
    v = m.osso("vd_valvula", (0, 2.4, 7.6))
    m.s("ferro_c", .35, (2.0, 2.8), (7.2, 8.6), v)
    m.s("latao_e", 1.0, (1.9, 2.9), (8.4, 9.0), v)
    m.s("latao_e", .3, (1.4, 3.4), (8.45, 8.95), v)
    m.b("latao_e", (2.4, 3.4), (.8, 2.0), (4.2, 5.4))
    m.b("latao_e", (3.1, 3.6), (1.1, 1.7), (2.4, 4.8))
    # vapor (só na recarga)
    for i, (y, z) in enumerate(((-1.5, 11.4), (-2.6, 13.4), (-3.2, 15.6))):
        o = m.osso(f"vd_vapor{i}", (0, y, z))
        m.s("pena", .9 + i * .3, (y - .2, y + .2), (z - .2, z + .2), o)
    # corpo de madeira, guarda-mato e gatilho
    m.s("noz", 1.7, (-2.6, 10), (1.2, 2.8))
    m.s("noz", 1.3, (6, 10.6), (.2, 1.4))
    m.s("ferro", .45, (1.6, 6.8), (-1.5, -.7))
    m.s("ferro", .45, (6.0, 6.8), (-1.1, 1.3))
    m.s("ferro", .35, (3.4, 4.2), (-.3, 1.3), rx=-14)
    # punho curvo com tiras de couro
    for y, z in (((-2.2, 2.0), (.0, 1.4)), ((-3.4, .9), (-1.5, .2)), ((-4.3, -.1), (-3.0, -1.3)), ((-4.8, -.7), (-4.8, -2.8))):
        m.s("noz", 1.45, y, z)
    for y, z in (((-2.7, 1.4), (-.5, .3)), ((-3.9, .2), (-2.3, -1.5)), ((-4.7, -.5), (-3.9, -3.1))):
        m.s("couro", 1.68, y, z, rx=24)
    # carretel: um aro de cada lado do cano e a corrente enrolada entre eles
    for nome, s in (("vd_carretel_e", 1), ("vd_carretel_d", -1)):
        o = m.osso(nome, (s * 3.0, CARRETEL_Y, CARRETEL_Z))
        x = (2.5, 3.6) if s > 0 else (-3.6, -2.5)
        m.aro("latao", x, CARRETEL_Y, CARRETEL_Z, 5.4, 1.1, o)
        m.raios("noz", (x[0] + .25, x[1] - .25), CARRETEL_Y, CARRETEL_Z, 4.5, .75, o, n=2)
        m.b("latao", (x[0] - .1, x[1] + .35) if s > 0 else (x[0] - .35, x[1] + .1), (CARRETEL_Y - 1.1, CARRETEL_Y + 1.1), (CARRETEL_Z - 1.1, CARRETEL_Z + 1.1), o)
        m.b("ferro", (3.9, 4.4) if s > 0 else (-4.4, -3.9), (CARRETEL_Y - .45, CARRETEL_Y + .45), (CARRETEL_Z - .45, CARRETEL_Z + .45), o)
    o = m.osso("vd_rolo", (0, CARRETEL_Y, CARRETEL_Z))
    for i in range(3):
        e = i * .07
        m.s("corrente", 2.45 - e, (CARRETEL_Y - 3.3, CARRETEL_Y + 3.3), (CARRETEL_Z - 3.3, CARRETEL_Z + 3.3), o, rx=i * 30 + .001, pivo=(0, CARRETEL_Y, CARRETEL_Z))
    m.s("noz", 1.0, (CARRETEL_Y - .8, CARRETEL_Y + .8), (CARRETEL_Z, 3.4))
    return m


# ------------------------------------------------------------------ Morteiro de Mão
def morteiro_mao():
    m = M(.52)
    # coronha grossa: soleira de ferro, duas cintas de couro e o pulso fino
    m.s("noz", 2.5, (-15.0, -8.6), (-4.4, 4.4))
    m.s("noz_c", 2.62, (-13.6, -9.6), (-3.6, 3.2))
    m.s("ferro_c", 2.8, (-16.4, -14.8), (-4.8, 4.8))
    for y in (-13.8, -9.8):
        m.s("couro", 2.85, (y, y + 1.3), (-4.65, 4.65))
    m.b("ferro_c", (2.6, 3.2), (-10.8, -9.2), (-1.2, .6))
    m.b("couro", (2.6, 3.1), (-10.4, -9.6), (-2.8, -1.0))
    m.s("noz", 2.1, (-8.8, -6.0), (-3.0, 3.4))
    m.s("noz", 1.7, (-6.2, -3.4), (-1.8, 2.9))
    m.s("noz", 1.6, (-3.6, -.8), (-1.0, 3.0))
    # caixa do mecanismo: madeira escura, cinta de ferro e engrenagens nos dois lados
    m.s("noz", 2.4, (-1.0, 12.6), (-1.0, 3.6))
    m.s("noz", 1.9, (6.0, 12.0), (-2.0, -.8))
    for x in ((-2.75, -2.3), (2.3, 2.75)):
        m.b("ferro_c", x, (3.6, 12.2), (2.2, 3.1))
        m.b("ferro_c", x, (11.2, 12.2), (-1.0, 2.4))
        m.engrenagem("latao", (x[0] - .1, x[1] + .1), 1.6, .9, 1.55, n=6)
        m.engrenagem("latao_e", x, 4.4, 1.6, 1.4, n=6)
        m.engrenagem("ferro_c", x, 7.0, .7, 1.0, n=4)
    # guarda-mato e gatilho
    m.s("ferro_c", .5, (-.6, 3.8), (-3.9, -3.0))
    m.s("ferro_c", .5, (-.6, .3), (-3.4, -.9))
    m.s("ferro_c", .5, (2.9, 3.8), (-3.4, -.9))
    m.s("ferro", .4, (1.3, 2.3), (-2.4, -.9), rx=-14)
    # culatra (abre na recarga): tampa de ferro em cima, atrás do cano, com o cão
    k = m.osso("vd_culatra", (0, 3.4, 6.6))
    m.s("ferro", 2.3, (-.4, 3.4), (3.5, 6.6), k)
    m.s("ferro_c", 2.5, (.6, 1.6), (3.4, 6.9), k)
    m.s("ferro", .6, (-.9, .4), (6.4, 8.6), k)
    m.s("ferro", .55, (-2.0, -.6), (7.8, 9.0), k)
    # cano grosso de bronze com cintas em relevo
    m.oito("bronze", (3.4, 13.4), 5.2, 3.1)
    for y in (3.6, 7.6, 11.4):
        m.oito("bronze_c", (y, y + 1.4), 5.2, 3.45)
    m.s("preto", 1.8, (12.6, 13.0), (3.4, 7.0))
    # cabeça de fera: testa, focinho com narinas, sobrancelhas, olhos e presas; a boca aberta, funda, vista também de lado
    m.s("bronze", 3.9, (13.0, 15.0), (.0, 8.2))
    m.s("preto", 2.3, (14.8, 15.2), (.8, 5.6))
    for x in ((-3.9, -2.3), (2.3, 3.9)):
        m.b("bronze_c", x, (14.8, 16.0), (4.2, 5.8))          # canto da boca
        m.b("bronze_c", (x[0] * .72, x[1] * .72), (14.6, 16.8), (8.0, 9.3))   # sobrancelha
        m.b("preto", (x[0] - .1, x[0] + .5) if x[0] < 0 else (x[1] - .5, x[1] + .1), (15.4, 16.4), (6.6, 7.6))           # olho
    m.s("bronze_c", 3.3, (15.0, 22.0), (5.8, 8.0))
    m.s("bronze", 3.5, (14.8, 18.4), (7.3, 8.6))
    m.s("bronze_c", 2.8, (20.6, 23.0), (5.6, 8.3))
    for x in ((-2.2, -.9), (.9, 2.2)):
        m.b("bronze_c", x, (21.2, 22.6), (8.2, 9.0))
        m.b("preto", x, (22.9, 23.15), (6.8, 7.6))
    for x in ((-3.0, -1.9), (1.9, 3.0)):
        m.b("pena", x, (21.2, 22.4), (3.8, 5.8))
        m.b("pena", x, (17.8, 18.8), (4.5, 5.9))
    m.b("pena", (-.5, .5), (21.6, 22.6), (4.6, 5.7))
    # mandíbula (abre no tiro e na recarga)
    j = m.osso("vd_mandibula", (0, 14.4, -.2))
    m.s("bronze", 3.5, (13.4, 16.6), (-3.2, .2), j)
    m.s("bronze_c", 3.2, (16.4, 21.8), (-3.2, -1.2), j)
    m.s("preto", 1.9, (15.0, 19.6), (-1.25, -1.0), j)
    for x in ((-2.9, -1.8), (1.8, 2.9)):
        m.b("pena", x, (20.4, 21.6), (-1.3, .9), j)
        m.b("pena", x, (17.6, 18.6), (-1.3, .0), j)
    for x in ((-1.0, -.4), (.4, 1.0)):
        m.b("pena", x, (20.8, 21.7), (-1.3, -.2), j)
    return m


ARMAS = {"arco_roldanas": arco_roldanas, "besta_manivela": besta_manivela, "revolver_engrenagens": revolver_engrenagens,
         "arpao_vapor": arpao_vapor, "morteiro_mao": morteiro_mao}
