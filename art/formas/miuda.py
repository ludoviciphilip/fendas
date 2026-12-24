"""3. Pele miúda: raposa de quatro patas, ágil, com a marca de osso na testa."""
from base import *

LARANJA = "b75420 c4611f d0702a e8994e"
CREME = "cdb99a ded0b4 ece2c8 fbf5e4"
MEIA = "1f1512 2e201a 3f2c22 5a4032"

pele = pelo(LARANJA, semente=4, ponta=.2)
franja = pelo(LARANJA, barra=2, semente=6)
creme = pelo(CREME, semente=8, ponta=.25)
creme_f = pelo(CREME, barra=2, semente=10)
meia = pelo(MEIA, semente=12, ponta=.15)
ROSTO = mapa([
    "llllbblll",
    "llllbblll",
    "lkklbblkk",
    "lyKllllKy",
    "cccllllcc",
    "ccccllccc",
    "cccccccccc",
], {"l": "d26a28", "k": "4a1c0e", "K": "120a08", "y": "ffc23a", "b": "e4d6b0", "c": "efe5cc"}, "y")


def monta(A):
    A.osso("m_root", None, (0, 0, 0))
    A.osso("m_body", "m_root", (0, 8, 1))
    A.osso("m_head", "m_body", (0, 10, -5.5))
    A.osso("m_tail", "m_body", (0, 9.5, 6))
    A.osso("m_tail2", "m_tail", (0, 9.5, 11))
    for n, x, z in (("fr", -2.2, -3.8), ("fl", 2.2, -3.8), ("br", -2.3, 4.6), ("bl", 2.3, 4.6)):
        A.osso(f"m_{n}", "m_root", (x, 7.5, z))

    A.box("m_body", (-2.8, 5.6, -3.5), (2.8, 10.8, 6.8), face(pele, down=creme))
    A.box("m_body", (-3.3, 5.2, -6), (3.3, 11.6, -1), face(pele, north=creme_f, down=creme))    # peito cheio
    A.box("m_body", (-2.2, 4.6, -6.6), (2.2, 9, -5.4), creme_f)
    A.box("m_body", (-3, 6.6, 3.2), (3, 11.2, 7.2), franja)                                     # anca

    A.box("m_head", (-3.6, 8.4, -10.6), (3.6, 14.4, -5.4), face(pele, north=ROSTO))
    A.par("m_head", (-5, 8.6, -9), (-3.2, 11.8, -6.2), creme_f, [0, 0, -14])                      # tufos da bochecha
    A.box("m_head", (-1.6, 8.6, -13.8), (1.6, 11, -10.4), face(creme, up=pele, north=mapa(["cccc", "cccc", "kkkk"], {"c": "efe5cc", "k": "3a1c12"})))
    A.box("m_head", (-.8, 10.2, -14.3), (.8, 11.4, -13), liso("160d0b"))                          # nariz
    orelha = face(pele, north=pontudo(mapa(["kkkk", "kppk", "kppk", "lppl"], {"k": "2e201a", "p": "e9b98a", "l": "c25d22"})), south=pontudo(meia))
    A.par("m_head", (-4.2, 13.6, -8.2), (-1.2, 19, -6.4), orelha, [0, 0, 16])

    for n in ("fr", "fl", "br", "bl"):
        x = -2.2 if n[1] == "r" else 2.2
        if n[0] == "f":
            A.box(f"m_{n}", (x - 1.2, 3.8, -5), (x + 1.2, 8.4, -2.6), pele)
            A.box(f"m_{n}", (x - .9, .9, -4.6), (x + .9, 4.2, -2.8), meia)
            A.box(f"m_{n}", (x - 1.1, 0, -5.8), (x + 1.1, 1.2, -2.8), meia)
        else:
            A.seg(f"m_{n}", (x, 8.4, 4.4), (x, 4.6, 3.4), 2.8, 3.4, pele, .4)
            A.seg(f"m_{n}", (x, 4.6, 3.4), (x, .9, 6), 1.7, 1.7, meia, .4)
            A.box(f"m_{n}", (x - 1.1, 0, 4.2), (x + 1.1, 1.2, 7), meia)

    A.seg("m_tail", (0, 9.6, 6.4), (0, 10, 11.6), 2.8, 2.8, pele)
    A.seg("m_tail2", (0, 9.9, 11), (0, 11.4, 16), 4.6, 4.6, franja)
    A.seg("m_tail2", (0, 11.2, 15.4), (0, 12.8, 19), 3, 3, creme)


def clipes():
    def patas(L, amp, pares, sobe):
        o = {}
        for n, fase in pares.items():
            o[f"m_{n}"] = {"r": onda(L, (amp, 0, 0), fase), "p": onda(L, (0, sobe, 0), fase + .25, (0, sobe * .3, 0))}
        return o
    parado = clipe(2.6, {
        "m_body": {"p": onda(2.6, (0, .15, 0))},
        "m_head": {"r": onda(2.6, (-3, 6, 0), .1)},
        "m_tail": {"r": onda(2.6, (0, 18, 0), 0, (8, 0, 0))}, "m_tail2": {"r": onda(2.6, (0, 22, 0), -.15, (6, 0, 0))},
    }, loop=True)
    V = 6.0
    andar = clipe(V, {**patas(V, 30, {"fr": 0, "bl": .03, "fl": .5, "br": .53}, .9),
                      "m_body": {"r": onda(V, (0, 0, 2.5)), "p": onda(V, (0, .4, 0), 0, (0, 0, 0), 8, 2)},
                      "m_head": {"r": onda(V, (3, 0, 0), .2)},
                      "m_tail": {"r": onda(V, (0, 14, 0))}, "m_tail2": {"r": onda(V, (0, 18, 0), -.18)}},
                  loop=True, anim_time_update="query.modified_distance_moved")
    D = 7.5   # galope: as duas da frente juntas, as de trás juntas, o corpo estica e encolhe
    correr = clipe(D, {**patas(D, 52, {"fr": 0, "fl": .08, "br": .52, "bl": .6}, 1.6),
                       "m_body": {"r": onda(D, (10, 0, 0), .2), "p": onda(D, (0, 1.6, 0), .1, (0, .6, 0))},
                       "m_head": {"r": onda(D, (-9, 0, 0), .2, (4, 0, 0))},
                       "m_tail": {"r": onda(D, (14, 0, 0), .45, (-4, 0, 0))}, "m_tail2": {"r": onda(D, (18, 0, 0), .25)}},
                   loop=True, anim_time_update="query.modified_distance_moved")
    vs = "math.clamp(query.vertical_speed, -9.0, 7.0)"
    ar = clipe(1.0, {
        "m_body": {"r": [f"-{vs} * 2.6", 0, 0]},
        "m_fr": {"r": [f"-48.0 + {vs} * 2.0", 0, 0]}, "m_fl": {"r": [f"-38.0 + {vs} * 2.0", 0, 0]},
        "m_br": {"r": [48, 0, 0]}, "m_bl": {"r": [38, 0, 0]},
        "m_tail": {"r": [f"{vs} * 3.0", 0, 0]}, "m_tail2": {"r": [f"{vs} * 2.0", 0, 0]},
        "m_head": {"r": [f"{vs} * 1.6", 0, 0]},
    }, loop=True)
    olha = clipe(1.0, {
        "m_head": {"r": ["query.target_x_rotation * 0.5", "math.clamp(query.target_y_rotation, -60.0, 60.0) * 0.7", 0]},
        "m_body": {"p": [0, "query.is_sneaking ? -1.8 : 0.0", 0]},
    }, loop=True)
    return {"laco": {"olha": olha}, "estado": {"parado": parado, "andar": andar, "correr": correr, "ar": ar}, "golpe": {}}
