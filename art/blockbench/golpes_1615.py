#!/usr/bin/python3
"""Clipes refeitos (ver golpes_1615_lib.py para a convenção). Cada inimigo tem jeito próprio."""
import json
import sys
from golpes_1615_lib import V, clip, poe_clipe, poe_raiz, HERE

CLIPES = {}

def pes(rz=0, ry=0, lz=0, ly=0):
    """onde os pés ficam (z negativo = à frente; y = levantado)"""
    return {"_pe_r": V(p=(0, ry, rz)), "_pe_l": V(p=(0, ly, lz))}


# ---------------- escavador autômato: braço-picareta. Máquina pesada: ergue devagar, desaba de uma vez ----------------
# m1: preparo 12, golpe 6 + volta 10 no mesmo clipe (o movimento não tem ação de volta); dano no tick 2
_esc_alto = {"root": V(p=(0, -.5, 2)), "body": V((-12, 20, 0)), "head": V((8, -14, 0)), "rightArm": V((-165, 0, 12)), "rightFore": V((-38, 0, 0)),
             "weapon": V((-10, 0, 0)), "leftArm": V((-52, 0, -16)), "leftFore": V((-22, 0, 0)), "piston-1": V((14, 0, 0)), "piston1": V((14, 0, 0)),
             "pipe": V((-8, 0, 0)), **pes(rz=4, lz=-4)}
_esc_bate = {"root": V(p=(0, -1, -11)), "body": V((26, -16, 0)), "head": V((-18, 10, 0)), "rightArm": V((-70, 0, 4)), "rightFore": V((-10, 0, 0)),
             "weapon": V((6, 0, 0)), "leftArm": V((38, 0, -20)), "leftFore": V((-10, 0, 0)), "piston-1": V((-18, 0, 0)), "piston1": V((-18, 0, 0)),
             "pipe": V((14, 0, 0)), **pes(rz=-2, lz=-15)}
_esc_passa = dict(_esc_bate, root=V(p=(0, -1.5, -12)), body=V((32, -22, 0)), rightArm=V((-52, 0, 4)), weapon=V((14, 0, 0)))
_esc_arma = {"root": V(p=(0, -1.5, 5)), "body": V((14, 42, 0)), "head": V((-10, -34, 0)), "rightArm": V((58, 0, 22)), "rightFore": V((-100, 0, 0)),
             "weapon": V((-42, 0, 0)), "leftArm": V((-86, 0, -6)), "leftFore": V((-10, 0, 0)), "piston-1": V((22, 0, 0)), "piston1": V((22, 0, 0)),
             "pipe": V((-10, 0, 0)), **pes(rz=8, lz=-5)}
_esc_estoca = {"root": V(p=(0, -1, -26)), "body": V((24, -26, 0)), "head": V((-16, 22, 0)), "rightArm": V((-98, 0, -4)), "rightFore": V((4, 0, 0)),
               "weapon": V((48, 0, 0)), "leftArm": V((56, 0, -22)), "leftFore": V((-30, 0, 0)), "piston-1": V((-26, 0, 0)), "piston1": V((-26, 0, 0)),
               "pipe": V((18, 0, 0)), **pes(rz=-14, lz=-30)}
CLIPES["escavador_automato"] = {
    "windup": clip(12, (0, {}), (3, {"body": V((6, -6, 0)), "rightArm": V((14, 0, 6)), "root": V(p=(0, -1.5, 0))}), (9, _esc_alto), (12, _esc_alto)),
    "attack": clip(20, (0, _esc_alto), (2, _esc_bate, "in"), (4, _esc_passa, "out"), (10, _esc_passa), (15, {"root": V(p=(0, 1, -5)), "body": V((10, -6, 0)), "rightArm": V((-20, 0, 2)), **pes(rz=0, lz=-6, ly=2)}), (20, {})),
    # m2: carga longa (agacha e puxa o braço para trás) e estocada com o corpo todo
    "windup_charge": clip(16, (0, {}), (8, _esc_arma), (16, dict(_esc_arma, root=V(p=(0, -2, 6)), rightArm=V((66, 0, 24))))),
    "attack_charge": clip(28, (0, dict(_esc_arma, root=V(p=(0, -2, 6)), rightArm=V((66, 0, 24)))), (2, _esc_estoca, "in"),
        (10, dict(_esc_estoca, root=V(p=(0, -1.5, -28)), body=V((28, -30, 0))), "out"),
        (19, {"root": V(p=(0, 1.5, -12)), "body": V((8, -8, 0)), "rightArm": V((-34, 0, 0)), **pes(rz=-4, ry=3, lz=-12)}), (28, {})),
}

# ---------------- guardiã do favo: pugilista. Soco duplo de martelo (m1) e direto com o corpo inteiro (m2) ----------------
_g_alto = {"root": V(p=(0, 1.5, 3)), "body": V((-18, 0, 0)), "head": V((14, 0, 0)), "rightArm": V((-168, 0, -14)), "leftArm": V((-168, 0, 14)),
           "rightFore": V((-24, 0, 0)), "leftFore": V((-24, 0, 0)), "decoWing0": V((0, -30, -30)), "decoWing1": V((0, 30, 30)),
           "antennaR": V((-22, 0, 0)), "antennaL": V((-22, 0, 0)), **pes(rz=2, lz=-3)}
_g_bate = {"root": V(p=(0, -2.5, -8)), "body": V((34, 0, 0)), "head": V((-22, 0, 0)), "rightArm": V((-64, 0, 10)), "leftArm": V((-64, 0, -10)),
           "rightFore": V((-4, 0, 0)), "leftFore": V((-4, 0, 0)), "decoWing0": V((0, 20, 18)), "decoWing1": V((0, -20, -18)),
           "antennaR": V((24, 0, 0)), "antennaL": V((24, 0, 0)), **pes(rz=-2, lz=-12)}
_g_guarda = {"root": V(p=(0, -2, 3)), "body": V((12, -34, 0)), "head": V((-4, 26, 0)), "rightArm": V((48, 0, -10)), "rightFore": V((-108, 0, 0)),
             "leftArm": V((-72, 0, -14)), "leftFore": V((-70, 0, 0)), "decoWing0": V((0, -16, -14)), "decoWing1": V((0, 16, 14)), **pes(rz=7, lz=-5)}
_g_direto = {"root": V(p=(0, -1.5, -30)), "body": V((22, 30, 0)), "head": V((-16, -24, 0)), "rightArm": V((-96, 0, 6)), "rightFore": V((2, 0, 0)),
             "leftArm": V((44, 0, 22)), "leftFore": V((-96, 0, 0)), "decoWing0": V((0, 26, 20)), "decoWing1": V((0, -26, -20)), **pes(rz=-18, lz=-36)}
CLIPES["guardia_favo"] = {
    "windup": clip(14, (0, {}), (4, {"root": V(p=(0, -2, 0)), "body": V((12, 0, 0)), "rightArm": V((20, 0, -8)), "leftArm": V((20, 0, 8))}), (11, _g_alto), (14, _g_alto)),
    "attack": clip(8, (0, _g_alto), (2, _g_bate, "in"), (8, dict(_g_bate, body=V((30, 0, 0))), "out")),
    "recovery": clip(14, (0, dict(_g_bate, body=V((30, 0, 0)))), (5, {"root": V(p=(0, -1, -6)), "body": V((18, 0, 0)), "rightArm": V((-40, 0, 4)), "leftArm": V((-40, 0, -4)), **pes(rz=-1, lz=-8)}),
                     (10, {"root": V(p=(0, .8, -2)), "body": V((-5, 0, 0)), "rightArm": V((8, 0, 0)), "leftArm": V((8, 0, 0)), **pes(lz=-2)}), (14, {})),
    "windup_charge": clip(10, (0, {}), (7, _g_guarda), (10, _g_guarda)),
    "attack_charge": clip(20, (0, _g_guarda), (2, _g_direto, "in"), (8, dict(_g_direto, root=V(p=(0, -2, -32))), "out"),
                          (13, {"root": V(p=(0, 1, -14)), "body": V((8, 10, 0)), "rightArm": V((-40, 0, 0)), "rightFore": V((-30, 0, 0)), **pes(rz=-6, ry=3, lz=-16)}), (20, {})),
}

# ---------------- sentinela de mármore: estátua pesada. Levanta a lança a prumo e crava no chão ----------------
_s_alto = {"root": V(p=(0, 3, 1)), "body": V((-10, 14, 0)), "rightArm": V((-148, 0, 8)), "spear": V((-24, 0, 4)), "leftArm": V((-70, 26, -6)),
           "shield": V((0, -12, 0)), **pes(rz=2, ry=1, lz=-2, ly=1)}
_s_crava = {"root": V(p=(0, -3, -7)), "body": V((24, -12, 0)), "rightArm": V((-52, 0, 2)), "spear": V((-36, 0, 0)), "leftArm": V((34, 0, -20)),
            "shield": V((0, 18, 0)), **pes(rz=1, lz=-10)}
CLIPES["sentinela_marmore"] = {
    "windup": clip(18, (0, {}), (5, {"root": V(p=(0, -1.5, 0)), "body": V((8, -8, 0)), "rightArm": V((16, 0, 0))}), (14, _s_alto), (18, _s_alto)),
    "attack": clip(8, (0, _s_alto), (2, _s_crava, "in"), (4, dict(_s_crava, root=V(p=(0, -3.5, -7))), "out"), (8, _s_crava)),
    "recovery": clip(16, (0, _s_crava), (7, _s_crava, "l"), (12, {"root": V(p=(0, .8, -2)), "body": V((4, -2, 0)), "rightArm": V((-18, 0, 0)), "spear": V((10, 0, 0)), **pes(lz=-3, ly=1.5)}), (16, {})),
}

# ---------------- harpia: ave de rapina. Recolhe e bica com as garras; no mergulho sobe e cai como flecha ----------------
_h_prepara = {"root": V(p=(0, 3, 4)), "body": V((-22, 0, 0)), "head": V((20, 0, 0)), "rightWing": V((0, -28, -38)), "leftWing": V((0, 28, 38)),
              "rightWingSec": V((0, 0, -20)), "leftWingSec": V((0, 0, 20)), "leftArm": V((-124, 0, 0)), "rightLeg": V((24, 0, 0)), "leftLeg": V((24, 0, 0)), "tail": V((-18, 0, 0))}
_h_garra = {"root": V(p=(0, 2, -16)), "body": V((26, -14, 0)), "head": V((-18, 8, 0)), "rightWing": V((0, 32, 24)), "leftWing": V((0, -32, -24)),
            "rightWingSec": V((0, 18, 14)), "leftWingSec": V((0, -18, -14)), "leftArm": V((-52, 0, 0)), "rightLeg": V((-78, 0, 0)), "leftLeg": V((-60, 0, 0)),
            "rightKnee": V((-30, 0, 0)), "leftKnee": V((-30, 0, 0)), "tail": V((22, 0, 0))}
_h_alto = {"root": V(p=(0, 9, 6)), "body": V((-30, 0, 0)), "head": V((34, 0, 0)), "rightWing": V((0, -16, -62)), "leftWing": V((0, 16, 62)),
           "rightWingSec": V((0, 0, -26)), "leftWingSec": V((0, 0, 26)), "rightWingTip": V((0, 0, -16)), "leftWingTip": V((0, 0, 16)),
           "leftArm": V((-140, 0, 0)), "rightLeg": V((40, 0, 0)), "leftLeg": V((40, 0, 0)), "tail": V((-30, 0, 0))}
_h_mergulho = {"root": V(p=(0, 1, -50)), "body": V((52, 0, 0)), "head": V((-36, 0, 0)), "rightWing": V((0, -58, -18)), "leftWing": V((0, 58, 18)),
               "rightWingSec": V((0, -20, 0)), "leftWingSec": V((0, 20, 0)), "leftArm": V((-110, 0, 0)), "rightLeg": V((-104, 0, 0)), "leftLeg": V((-92, 0, 0)),
               "rightKnee": V((-40, 0, 0)), "leftKnee": V((-40, 0, 0)), "tail": V((34, 0, 0))}
CLIPES["harpia_penhasco"] = {
    "windup": clip(12, (0, {}), (9, _h_prepara), (12, _h_prepara)),
    "attack": clip(8, (0, _h_prepara), (2, _h_garra, "in"), (8, _h_garra)),
    "recovery": clip(10, (0, _h_garra), (4, {"root": V(p=(0, 2, -9)), "body": V((4, -4, 0)), "rightWing": V((0, -18, -30)), "leftWing": V((0, 18, 30)), "rightLeg": V((-24, 0, 0)), "leftLeg": V((-18, 0, 0))}), (10, {})),
    "windup_dive": clip(18, (0, {}), (5, {"root": V(p=(0, -2, 1)), "body": V((14, 0, 0)), "rightWing": V((0, 10, 22)), "leftWing": V((0, -10, -22))}), (14, _h_alto), (18, _h_alto)),
    "attack_dive": clip(28, (0, _h_alto), (2, _h_mergulho, "in"), (8, dict(_h_mergulho, root=V(p=(0, 0, -54)))),
                        (15, {"root": V(p=(0, 7, -30)), "body": V((-14, 0, 0)), "rightWing": V((0, 14, 34)), "leftWing": V((0, -14, -34)), "rightLeg": V((-20, 0, 0)), "leftLeg": V((-14, 0, 0))}),
                        (21, {"root": V(p=(0, 6, -12)), "rightWing": V((0, -12, -40)), "leftWing": V((0, 12, 40))}), (28, {})),
}

# ---------------- atiradora de quartzo: arqueira de cristal. De lado, arco à frente, puxa e o núcleo incha ----------------
_a_puxa = {"root": V(p=(0, -1, 1)), "body": V((-8, 38, 0)), "head": V((4, -32, 0)), "rightArm": V((-6, 0, 4), (-1, 2, -5)), "leftArm": V((34, 0, 26)),
           "leftHand": V((-30, 0, 0)), "core": V(s=(1.9, 1.9, 1.9)), "quiver": V((-10, 0, 0)), **pes(rz=-4, lz=5)}
_a_solta = {"root": V(p=(0, -.5, 4)), "body": V((-18, 22, 0)), "head": V((12, -18, 0)), "rightArm": V((-10, 0, 4), (-1, 2, -5)), "leftArm": V((62, 0, 44)),
            "leftHand": V((-10, 0, 0)), "core": V(s=(.7, .7, .7)), "quiver": V((14, 0, 0)), **pes(rz=-4, lz=7)}
CLIPES["atirador_quartzo"] = {
    "windup_charge": clip(16, (0, {}),
        (6, {"root": V(p=(0, -1, 0)), "body": V((6, 34, 0)), "head": V((0, -28, 0)), "rightArm": V((-6, 0, 4), (-1, 1, -3)), "leftArm": V((-84, 0, -18)), **pes(rz=-4, lz=4)}),
        (13, _a_puxa), (16, dict(_a_puxa, core=V(s=(2.2, 2.2, 2.2))))),
    "attack_shoot": clip(4, (0, dict(_a_puxa, core=V(s=(2.2, 2.2, 2.2)))), (2, _a_solta, "in"), (4, _a_solta)),
    "recovery_reload": clip(12, (0, _a_solta), (5, {"root": V(p=(0, -2, 1)), "body": V((12, 14, 0)), "head": V((-6, -10, 0)), "rightArm": V((8, 0, 2), (0, 0, -1)), "leftArm": V((-30, 0, 10)), **pes(rz=-2, lz=3)}), (12, {})),
}

# ---------------- zangão: enrola o abdômen por baixo, sobe e ferroa para a frente ----------------
_z_arma = {"root": V(p=(0, 8, 7)), "thorax": V((-30, 0, 0)), "abdomen": V((-55, 0, 0), s=(1.15, 1.15, 1.15)), "stinger": V((-30, 0, 0), s=(1.3, 1.3, 1.5)),
           "head": V((24, 0, 0)), "wing0": V((0, -20, -30)), "wing1": V((0, 20, 30)), "wing2": V((0, -10, -24)), "wing3": V((0, 10, 24)),
           "leg0l": V((-40, 0, 14)), "leg0r": V((-40, 0, -14)), "leg2l": V((30, 0, 0)), "leg2r": V((30, 0, 0))}
_z_ferroa = {"root": V(p=(0, 5, -20)), "thorax": V((-40, 0, 0)), "abdomen": V((-106, 0, 0), s=(1.2, 1.2, 1.2)), "stinger": V((-16, 0, 0), s=(1.2, 1.2, 1.6)),
             "head": V((44, 0, 0)), "wing0": V((0, 28, 22)), "wing1": V((0, -28, -22)), "wing2": V((0, 18, 16)), "wing3": V((0, -18, -16)),
             "leg0l": V((-64, 0, 24)), "leg0r": V((-64, 0, -24)), "leg1l": V((-30, 0, 16)), "leg1r": V((-30, 0, -16))}
CLIPES["zangao_celestial"] = {
    "windup_sting": clip(10, (0, {}), (7, _z_arma), (10, _z_arma)),
    "attack_sting": clip(12, (0, _z_arma), (2, _z_ferroa, "in"), (5, _z_ferroa), (8, {"root": V(p=(0, 2, -7)), "thorax": V((-10, 0, 0)), "abdomen": V((-22, 0, 0))}), (12, {})),
}

# ---------------- rainha do mel: presa ao trono; só tronco, cabeça, mandíbulas, asas e patas trabalham ----------------
def _patas(x):
    return {"legPatas4": V((x, 0, 0)), "legPatas3": V((x*.7, 0, 0)), "legPatas5": V((x*.7, 0, 0))}


_r_incha = {"body": V((-16, 0, 0), (0, 1, 2)), "thorax": V((-14, 0, 0), s=(1.14, 1.14, 1.14)), "head": V((-24, 0, 0)), "mandL": V((0, 30, 0)), "mandR": V((0, -30, 0)),
            "wingRight": V((0, -18, -30)), "wingLeft": V((0, 18, 30)), "antL": V((-30, 0, 0)), "antR": V((-30, 0, 0)), **_patas(40)}
_r_cospe = {"body": V((24, 0, 0), (0, -1, -6)), "thorax": V((10, 0, 0)), "head": V((6, 0, 0)), "mandL": V((0, 46, 0)), "mandR": V((0, -46, 0)),
            "wingRight": V((0, 26, 14)), "wingLeft": V((0, -26, -14)), "antL": V((26, 0, 0)), "antR": V((26, 0, 0)), "stinger": V((-30, 0, 0)), **_patas(-30)}
_r_recua = {"body": V((-26, 0, 0), (0, 2, 5)), "thorax": V((-12, 0, 0)), "head": V((-20, 0, 0)), "mandL": V((0, 52, 0)), "mandR": V((0, -52, 0)),
            "wingRight": V((0, -30, -40)), "wingLeft": V((0, 30, 40)), "antL": V((-36, 0, 0)), "antR": V((-36, 0, 0)), **_patas(55)}
_r_morde = {"body": V((40, 0, 0), (0, -3, -18)), "thorax": V((6, 0, 0)), "head": V((-12, 0, 0)), "mandL": V((0, -8, 0)), "mandR": V((0, 8, 0)),
            "wingRight": V((0, -50, -8)), "wingLeft": V((0, 50, 8)), "antL": V((34, 0, 0)), "antR": V((34, 0, 0)), "stinger": V((-24, 0, 0)), **_patas(-44)}
_r_coroa = {"body": V((-12, 0, 0), (0, 2, 0)), "thorax": V((-8, 0, 0)), "head": V((-14, 0, 0)), "crown": V((0, -20, 0), (0, 2, 0), (1.15, 1.15, 1.15)),
            "wingRight": V((0, -10, -38)), "wingLeft": V((0, 10, 38)), **_patas(34)}
CLIPES["rainha_mel_cristal"] = {
    "windup_honey": clip(16, (0, {}), (5, {"body": V((8, 0, 0)), "head": V((10, 0, 0))}), (13, _r_incha), (16, _r_incha)),
    "attack_honey": clip(20, (0, _r_incha), (2, _r_cospe, "in"), (5, dict(_r_cospe, head=V((10, 10, 0)))), (8, dict(_r_cospe, head=V((10, -10, 0)))),
                         (11, _r_cospe), (20, {})),
    "windup_summon": clip(24, (0, {}), (7, {"body": V((10, 0, 0)), "head": V((14, 0, 0)), "wingRight": V((0, 0, 8)), "wingLeft": V((0, 0, -8))}), (20, _r_coroa), (24, _r_coroa)),
    "cast_summon": clip(20, (0, _r_coroa), (2, {"body": V((6, 0, 0), (0, -1, 0)), "head": V((8, 0, 0)), "crown": V((0, 24, 0), (0, 1.5, 0), (1.3, 1.3, 1.3)), "wingRight": V((0, 16, 16)), "wingLeft": V((0, -16, -16)), "stinger": V((-28, 0, 0))}, "in"),
                        (9, {"crown": V((0, 8, 0), (0, 1, 0)), "wingRight": V((0, 0, -14)), "wingLeft": V((0, 0, 14))}), (20, {})),
    "windup_bite": clip(12, (0, {}), (9, _r_recua), (12, _r_recua)),
    "attack_bite": clip(28, (0, _r_recua), (3, _r_morde, "in"), (9, _r_morde),
                        (13, {"body": V((28, 10, 0), (0, -2, -12)), "head": V((-12, 8, 0)), "mandL": V((0, 30, 0)), "mandR": V((0, -30, 0)), **_patas(-30)}),
                        (17, {"body": V((30, -8, 0), (0, -2, -13)), "head": V((-12, -6, 0)), **_patas(-30)}), (28, {})),
}

# ---------------- matriarca do ninho: ave-mãe. Ergue o pescoço e bica; tempestade batendo as asas duas vezes ----------------
_m_ergue = {"root": V(p=(0, 0, 3)), "body": V((-16, 0, 0), (0, 2, 4)), "neck": V((-34, 0, 0)), "head": V((-20, 0, 0)), "beakLower": V((34, 0, 0)),
            "rightWing": V((0, -12, -30)), "leftWing": V((0, 12, 30)), "rightWingSec": V((0, 0, -14)), "leftWingSec": V((0, 0, 14)), "tail": V((-20, 0, 0)), "crest": V((-20, 0, 0)), **pes(rz=2, lz=-3)}
_m_bica = {"root": V(p=(0, -2, -12)), "body": V((18, 0, 0), (0, -2, -3)), "neck": V((36, 0, 0), (0, 0, -3)), "head": V((14, 0, 0), (0, 0, -2)), "beakLower": V((-4, 0, 0)),
           "rightWing": V((0, -34, 20)), "leftWing": V((0, 34, -20)), "tail": V((26, 0, 0)), "crest": V((26, 0, 0)), **pes(rz=-1, lz=-12)}
_m_alto = {"root": V(p=(0, 3, 4)), "body": V((-28, 0, 0)), "neck": V((-16, 0, 0)), "head": V((26, 0, 0)), "beakLower": V((38, 0, 0)),
           "rightWing": V((-30, -14, -58)), "leftWing": V((-30, 14, 58)), "rightWingSec": V((0, 0, -26)), "leftWingSec": V((0, 0, 26)),
           "rightWingTip": V((0, 0, -20)), "leftWingTip": V((0, 0, 20)), "tail": V((-28, 0, 0)), "crest": V((-28, 0, 0)), **pes(rz=1, ry=2, lz=-2, ly=2)}
_m_vento = {"root": V(p=(0, -2, -9)), "body": V((16, 0, 0)), "neck": V((22, 0, 0)), "head": V((-6, 0, 0)), "beakLower": V((44, 0, 0)),
            "rightWing": V((-20, 52, 26)), "leftWing": V((-20, -52, -26)), "rightWingSec": V((0, 30, 12)), "leftWingSec": V((0, -30, -12)),
            "rightWingTip": V((0, 24, 0)), "leftWingTip": V((0, -24, 0)), "tail": V((24, 0, 0)), **pes(rz=2, lz=-9)}
CLIPES["matriarca_ninho"] = {
    "windup": clip(16, (0, {}), (5, {"body": V((10, 0, 0), (0, -2, 0)), "neck": V((16, 0, 0))}), (13, _m_ergue), (16, _m_ergue)),
    "attack": clip(8, (0, _m_ergue), (3, _m_bica, "in"), (8, dict(_m_bica, neck=V((30, 0, 0), (0, 0, -3))), "out")),
    "recovery": clip(18, (0, dict(_m_bica, neck=V((30, 0, 0), (0, 0, -3)))), (6, {"root": V(p=(0, -1, -8)), "body": V((12, 0, 0)), "neck": V((8, 24, 0)), "head": V((0, 16, 0)), **pes(lz=-8)}),
                     (12, {"root": V(p=(0, 1, -2)), "neck": V((-8, -12, 0)), "head": V((0, -10, 0)), **pes(lz=-2, ly=2)}), (18, {})),
    "windup_wingstorm": clip(20, (0, {}), (6, {"body": V((14, 0, 0), (0, -2, 0)), "neck": V((20, 0, 0)), "rightWing": V((0, 18, 18)), "leftWing": V((0, -18, -18))}), (16, _m_alto), (20, _m_alto)),
    "attack_wingstorm": clip(32, (0, _m_alto), (3, _m_vento, "in"), (6, _m_vento), (10, dict(_m_alto, root=V(p=(0, 1, -5)), body=V((-12, 0, 0)))),
                             (13, _m_vento, "in"), (19, _m_vento), (32, {})),
}

# ---------------- gralha da tempestade: empina no ar e desce em bicada ----------------
_gr_prepara = {"root": V(p=(0, 5, 5)), "body": V((-24, 0, 0)), "neck": V((-24, 0, 0)), "head": V((30, 0, 0)), "rightWing": V((0, -16, -48)), "leftWing": V((0, 16, 48)),
               "rightWingSec": V((0, 0, -24)), "leftWingSec": V((0, 0, 24)), "tail": V((-26, 0, 0)), "rightLeg": V((30, 0, 0)), "leftLeg": V((30, 0, 0))}
_gr_bica = {"root": V(p=(0, -4, -24)), "body": V((38, 0, 0)), "neck": V((34, 0, 0), (0, 0, -3)), "head": V((-10, 0, 0)), "rightWing": V((0, -54, -16)), "leftWing": V((0, 54, 16)),
            "rightWingSec": V((0, -18, 0)), "leftWingSec": V((0, 18, 0)), "tail": V((28, 0, 0)), "rightLeg": V((-62, 0, 0)), "leftLeg": V((-44, 0, 0))}
CLIPES["gralha_tempestade"] = {
    "windup": clip(14, (0, {}), (4, {"root": V(p=(0, -2, 0)), "body": V((14, 0, 0)), "rightWing": V((0, 8, 20)), "leftWing": V((0, -8, -20))}), (11, _gr_prepara), (14, _gr_prepara)),
    "attack": clip(8, (0, _gr_prepara), (2, _gr_bica, "in"), (8, _gr_bica)),
    "recovery": clip(12, (0, _gr_bica), (5, {"root": V(p=(0, 3, -12)), "body": V((-8, 0, 0)), "rightWing": V((0, 8, 30)), "leftWing": V((0, -8, -30))}),
                     (9, {"root": V(p=(0, 2, -4)), "rightWing": V((0, -10, -28)), "leftWing": V((0, 10, 28))}), (12, {})),
}

# ---------------- vagoneta: a boca escancara e SEGURA; na investida ela salta do lugar ----------------
_vg_aberta = {"disguise": V((6, -10, 0), (0, 1.4, 0)), "jaw": V((32, 0, 0))}
_vg_nhac = {"jaw": V((-30, 0, 0)), "tongue": V((-18, 0, 0), (0, 0, -3), (1, 1, 1.5)), "disguise": V((-4, 0, 0))}
CLIPES["vagoneta_devoradora"] = {
    "windup_reveal": clip(10, (0, {}), (2, {"disguise": V((-1, 2, 0), (0, -.3, 0)), "jaw": V((-6, 0, 0))}), (8, _vg_aberta), (10, _vg_aberta)),
    "attack_bite": clip(14, (0, _vg_aberta), (2, _vg_nhac, "in"), (6, _vg_nhac), (14, {})),
    "attack_rail": clip(32, (0, {}), (2, {"base": V((-6, 0, 0), (0, 2, 3)), "jaw": V((36, 0, 0))}),
                        (4, {"base": V((8, 0, 0), (0, 2, -34)), "jaw": V((-8, 0, 0)), "tongue": V((-12, 0, 0), (0, 0, -5), (1, 1, 2.4))}, "in"),
                        (10, {"base": V((4, 0, 0), (0, 0, -36)), "jaw": V((-28, 0, 0)), "tongue": V((-6, 0, 0), (0, 0, -3), (1, 1, 1.6))}),
                        (24, {"base": V((0, 0, 0), (0, 1, -8))}), (32, {})),
}

# ---------------- só o que falta de alcance em clipes já aprovados: um passo da raiz, o resto intacto ----------------
# (stem, clipe, comprimento em ticks ou None, [(tick, posição da raiz)])
PASSOS_RAIZ = [
    ("carcereiro_diretor", "attack", None, [(0, (0, .2, 0)), (3, (0, -.78, -14)), (8, (0, -.74, -14))]),
    ("carcereiro_diretor", "recovery", None, [(0, (0, -.74, -14)), (8, (0, .19, -6)), (16, (0, 0, 0))]),
    ("carcereiro_escudo", "attack", None, [(0, (0, -.32, 0)), (3, (0, -.45, -11)), (7, (0, -.45, -11))]),
    ("carcereiro_escudo", "recovery", None, [(0, (0, -.45, -11)), (9, (0, .27, -5)), (18, (0, 0, 0))]),
    ("espectro_vento", "attack_reach", 24, [(0, (0, 0, 0)), (2, (0, 0, -9)), (14, (0, 0, -9)), (24, (0, 0, 0))]),
]


# cada grupo é um commit: (inimigo, clipes) — None = todos os dele
GRUPOS = {
    "escavador": {"escavador_automato": None},
    "tranco": {"guardia_favo": ("windup", "attack", "recovery"), "sentinela_marmore": None, "harpia_penhasco": None,
               "vagoneta_devoradora": ("windup_reveal", "attack_bite"), "rainha_mel_cristal": ("windup_summon", "cast_summon")},
    "parados": {"atirador_quartzo": None, "zangao_celestial": None, "matriarca_ninho": None, "gralha_tempestade": None,
                "rainha_mel_cristal": ("windup_honey", "attack_honey", "windup_bite", "attack_bite"), "guardia_favo": ("windup_charge", "attack_charge")},
    "alcance": {"vagoneta_devoradora": ("attack_rail",), "carcereiro_diretor": (), "carcereiro_escudo": (), "espectro_vento": ()},
}


def aplica(grupos=None):
    quer = {}
    for g in grupos or GRUPOS:
        for stem, cs in GRUPOS[g].items():
            quer.setdefault(stem, set()).update(CLIPES[stem] if cs is None else cs)
            if g == "alcance":
                quer[stem].update("raiz:" + n for s_, n, _, _ in PASSOS_RAIZ if s_ == stem)
    for stem, nomes in quer.items():
        arq = HERE / f"{stem}.bbmodel"
        bruto = arq.read_text()
        doc = json.loads(bruto)
        for nome, c in CLIPES.get(stem, {}).items():
            if nome in nomes:
                poe_clipe(doc, stem, nome, c)
        for s_, nome, total, chaves in PASSOS_RAIZ:
            if s_ == stem and "raiz:" + nome in nomes:
                poe_raiz(doc, stem, nome, total, chaves)
        linhas = bruto.split("\n", 2)
        recuo = len(linhas[1]) - len(linhas[1].lstrip(" ")) if len(linhas) > 1 and linhas[1] else None
        texto = json.dumps(doc, indent=recuo, separators=None if recuo else (",", ":"), ensure_ascii="\\u" in bruto)
        arq.write_text(texto + ("\n" if bruto.endswith("\n") else ""))
        fora = [n for n in CLIPES.get(stem, {}) if n not in json.loads((HERE / f"{stem}.json").read_text()).get("animations", [n])]
        assert not fora, (stem, fora)
        print(stem, sorted(nomes))


if __name__ == "__main__":
    aplica(sys.argv[1:])
