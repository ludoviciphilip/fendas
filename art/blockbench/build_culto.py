#!/usr/bin/env python3
"""Culto: cultista_iniciado, fanatico_adaga e a mini-chefe cleriga_corrompida.

Alvo: docs/concept/ref_raw/enemy_{cult_initiate,dagger_fanatic,cult_cleric}_1.webp.
2 px por unidade, atlas 256, determinístico. Rodar: /usr/bin/python3 art/blockbench/build_culto.py [id ...]
"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
import bandidos_kit as K
import build_bandidos as B
import culto_kit as C
from bandidos_kit import add, sub, track, unit
from build_bandidos import drop_to, idle_q, move_q, rest_q
from build_dis_desbotados import cut, hexc, mv, per, pix, tone
from culto_kit import bone_mat, gem, overlay, robe, solid, tatter

PI = math.pi


def sides():
    return (("right", 1, "r"), ("left", -1, "l"))


def span(a, b):
    return (min(a, b), max(a, b))


# ================================================================ 1. CULTISTA INICIADO
def cultista_model():
    m = K.Rig("cultista_iniciado")
    m.skeleton((2.0, 12.0, 0), (2.1, 7.0, -.7), (2.2, 2.0, .1), (0, 21.8, 0), (5.3, 20.8, 0), (6.4, 16.6, .5), (7.0, 12.2, -.6))
    for side, s, t in sides():
        m.bone(f"skirtF{t}", "body", (2.9 * s, 12.6, -2.7))
        m.bone(f"skirtF{t}2", f"skirtF{t}", (3.2 * s, 7.6, -3.0))
        m.bone(f"skirtS{t}", "body", (4.3 * s, 12.6, 0))
        m.bone(f"skirtS{t}2", f"skirtS{t}", (4.9 * s, 7.4, 0))
        m.bone(f"stole{t}", "body", (3.3 * s, 21.4, -3.2))
    m.bone("skirtC", "body", (0, 12.6, -2.6))
    m.bone("skirtC2", "skirtC", (0, 7.4, -2.9))
    m.bone("skirtB", "body", (0, 12.6, 2.6))
    m.bone("skirtB2", "skirtB", (0, 7.4, 3.0))
    m.bone("cape", "body", (0, 21.8, 2.9))
    m.bone("tail", "head", (0, 29.0, 4.6))
    m.bone("beads", "body", (0, 21.6, -3.6))
    m.bone("orb", "body", (0, 16.5, 0))

    base, lite, hi, dark = "5c356b", "7c4c92", "a06ab4", "4a2c60"

    # ---- tronco
    m.box("body", "quadril", (-4.0, 11.6, -2.3), (4.0, 14.2, 2.3), robe(dark, 1))
    m.box("body", "tronco", (-4.2, 13.6, -2.4), (4.2, 22.0, 2.4), robe(base, 2))
    sigil = ["....ggg....",
             "..gg.G.gg..",
             ".g...G...g.",
             ".gGGGGGGGg.",
             "..g..G..g..",
             ".g...G...g.",
             ".....G.....",
             "..gGGGGGg..",
             ".g...G.....",
             ".g...G..g..",
             "..gg.G.g...",
             ".....g....."]
    m.box("body", "peitilho", (-2.9, 12.8, -3.05), (2.9, 20.4, -2.3),
          overlay(robe(dark, 4), sigil, {"g": "b040f0", "G": "e08cff"}, glow="gG", at=(.5, .62)))
    for side, s, t in sides():
        x0, x1 = span(2.7 * s, 4.45 * s)
        m.box("body", f"lapela_{t}", (x0, 13.0, -2.95), (x1, 21.0, -2.2), robe(base, 5 + s))
        # estolas rasgadas que descem do capuz
        x0, x1 = span(2.25 * s, 4.55 * s)
        m.box(f"stole{t}", f"estola_{t}", (x0, 14.2, -3.85), (x1, 21.6, -3.15),
              tatter(robe("8a579e", 7 + s, edge=True), (3, 0, 2, 1, 4) if s > 0 else (1, 3, 0, 4, 2), lip=hi))
        m.cbox(f"stole{t}", f"estola_topo_{t}", (3.45 * s, 21.7, -3.3), (2.5, 1.3, 1.1), robe(hi, 2), rot=[0, 0, -10 * s])

    # ---- mantelete (ombros e costas)
    m.box("body", "gola", (-4.6, 20.6, -2.9), (4.6, 22.6, 3.3), robe(lite, 3, trim=hi))
    for side, s, t in sides():
        m.cbox("body", f"gola_ombro_{t}", (4.2 * s, 21.6, .3), (2.6, 1.7, 5.9), robe(base, 9 + s, trim=hi), rot=[0, 0, -16 * s])
    m.box("cape", "manto_costas", (-4.9, 17.0, 2.5), (4.9, 22.4, 3.6), tatter(robe(lite, 6), (1, 1, 0, 0, 1, 0), lip=hi))
    m.box("cape", "manto_costas_meio", (-4.3, 13.8, 2.9), (4.3, 17.6, 3.45), tatter(robe(base, 8), (2, 0, 1, 3, 0, 2), lip=lite))
    m.cbox("cape", "manto_vinco", (0, 18.2, 3.75), (2.2, 5.4, .5), tatter(robe(dark, 1), (3, 1, 0, 1, 3), lip=lite))

    # ---- saia em segmentos
    rune = ["....g",
            "...gG",
            "..gG.",
            "..g..",
            "gG...",
            "Gg...",
            "g.g.."]
    for side, s, t in sides():
        x0, x1 = span(1.6 * s, 4.7 * s)
        upper = overlay(robe(base, 11 + s, trim=hi), rune, {"g": "9a38d0", "G": "d478ff"}, glow="gG", at=(.6, .72), mirror=s < 0)
        m.box(f"skirtF{t}", f"saia_f_{t}", (x0, 6.8, -3.4), (x1, 12.8, -2.45), upper)
        x0b, x1b = span(3.6 * s, 5.5 * s)
        m.box(f"skirtF{t}", f"saia_f_degrau_{t}", (x0b, 6.0, -3.55), (x1b, 8.6, -2.3), robe(lite, 12, trim=hi))
        x0, x1 = span(1.5 * s, 4.9 * s)
        m.box(f"skirtF{t}2", f"saia_f_baixo_{t}", (x0, 1.7, -3.15), (x1, 7.6, -2.35),
              tatter(robe(dark, 13 + s), (1, 0, 0, 2, 0, 1), seed=s, lip=lite), rot=[0, 0, 7 * s], pivot=[3.2 * s, 7.6, -2.7])
        m.box(f"skirtF{t}2", f"saia_f_borda_{t}", (min(1.5 * s, 2.3 * s), 2.0, -3.5), (max(1.5 * s, 2.3 * s), 7.2, -3.0), robe(lite, 3, trim=hi))
        m.box(f"skirtF{t}2", f"saia_f_borda_fora_{t}", (min(4.2 * s, 5.0 * s), 2.1, -3.45), (max(4.2 * s, 5.0 * s), 7.4, -2.85), robe(lite, 5, trim=hi),
              rot=[0, 0, 9 * s], pivot=[4.6 * s, 7.4, -3.0])
        x0, x1 = span(3.9 * s, 5.1 * s)
        m.box(f"skirtS{t}", f"saia_lado_{t}", (x0, 7.0, -2.9), (x1, 12.8, 2.9),
              overlay(robe(base, 15 + s, trim=hi), rune, {"g": "9a38d0", "G": "d478ff"}, glow="gG",
                      faces=("east" if s > 0 else "west",), at=(.5, .7)))
        x0, x1 = span(4.1 * s, 5.5 * s)
        m.box(f"skirtS{t}2", f"saia_lado_baixo_{t}", (x0, 1.8, -2.7), (x1, 7.9, 3.0),
              tatter(robe(dark, 17 + s, trim=None), (2, 0, 1, 0, 3, 1), lip=lite), rot=[0, 0, 9 * s], pivot=[4.6 * s, 7.9, 0])
    m.box("skirtC", "saia_meio", (-1.9, 7.0, -3.0), (1.9, 12.8, -2.3), robe(dark, 20))
    m.box("skirtC2", "saia_meio_baixo", (-2.1, 1.9, -3.0), (2.1, 7.8, -2.4), tatter(robe(dark, 21), (0, 1, 0, 0, 2, 0), lip=base))
    m.box("skirtB", "saia_tras", (-4.7, 7.0, 2.2), (4.7, 12.8, 3.3), robe(base, 22, trim=hi))
    m.box("skirtB", "saia_tras_aba", (-2.6, 7.8, 3.1), (2.6, 13.4, 3.85), tatter(robe(lite, 23), (2, 0, 1, 0, 2), lip=hi))
    back_rune = ["gg........gg", "..Gg....gG..", "....gGGg....", "............", "g..g....g..g"]
    m.box("skirtB2", "saia_tras_baixo", (-5.1, 1.8, 2.4), (5.1, 7.8, 3.45),
          overlay(tatter(robe(dark, 24), (1, 0, 2, 0, 0, 1), lip=lite), back_rune, {"g": "8a32c0", "G": "c060f0"}, glow="gG",
                  faces=("south",), at=(.5, .25)))

    # ---- capuz fundo com abertura em degraus; dentro só o negro e os olhos
    void = "0a0510"
    face = pix(["................",
                "................",
                "................",
                "................",
                "................",
                "................",
                "................",
                "..EE........EE..",
                "..eEEE....EEEe..",
                "....ee....ee....",
                "................",
                "................",
                "................",
                "................",
                "................",
                "................"],
               {"E": "de70ff", "e": "9c28ea"}, solid(void, k=0), glow="Ee")
    m.box("head", "rosto_vazio", (-3.7, 22.0, -3.0), (3.7, 29.6, 2.0), per(solid(void, k=0), north=face))
    m.box("head", "capuz_nuca", (-4.3, 22.6, 1.6), (4.3, 29.0, 4.5), robe(base, 30))
    m.box("head", "capuz_nuca_topo", (-3.3, 28.8, 1.4), (3.3, 30.2, 4.2), robe(base, 30))
    m.box("head", "capuz_teto", (-3.2, 29.2, -4.2), (3.2, 30.8, 3.2), per(robe(base, 31), north=robe(lite, 31, trim=hi), up=robe(lite, 32)))
    m.box("head", "capuz_cume", (-1.6, 30.5, -4.5), (1.6, 31.7, 1.8), robe(lite, 33, trim=hi))
    m.box("head", "capuz_aba", (-2.4, 28.4, -4.55), (2.4, 29.6, -3.5), robe(hi, 34))
    for side, s, t in sides():
        x0, x1 = span(3.55 * s, 4.7 * s)
        m.box("head", f"capuz_lado_{t}", (x0, 23.4, -3.6), (x1, 28.2, 3.4), robe(base, 35 + s))
        m.box("head", f"capuz_borda_{t}", (min(3.25 * s, 4.45 * s), 24.2, -4.5), (max(3.25 * s, 4.45 * s), 27.8, -3.4), robe(lite, 37 + s, trim=hi))
        m.box("head", f"capuz_degrau_alto_{t}", (min(2.2 * s, 3.85 * s), 27.4, -4.4), (max(2.2 * s, 3.85 * s), 29.1, -3.4), robe(lite, 39))
        m.box("head", f"capuz_degrau_baixo_{t}", (min(2.2 * s, 3.85 * s), 22.9, -4.4), (max(2.2 * s, 3.85 * s), 24.5, -3.0), robe(lite, 40, trim=hi))
        m.box("head", f"capuz_quina_{t}", (min(2.6 * s, 4.1 * s), 28.0, -3.4), (max(2.6 * s, 4.1 * s), 29.7, 2.8), robe(base, 42))
        m.box("head", f"capuz_base_{t}", (min(2.6 * s, 4.25 * s), 22.2, -3.4), (max(2.6 * s, 4.25 * s), 23.6, 3.0), robe(dark, 41))
    m.box("head", "capuz_queixo", (-2.4, 21.7, -4.1), (2.4, 23.1, -3.0), robe(base, 43, trim=hi))
    m.cbox("tail", "capuz_bico", (0, 27.6, 5.0), (4.6, 3.6, 2.2), robe(lite, 44, trim=hi), rot=[14, 0, 0])
    m.cbox("tail", "capuz_bico_ponta", (0, 26.0, 6.2), (2.8, 3.0, 1.8), robe(base, 46, trim=hi), rot=[24, 0, 0])
    m.cbox("tail", "capuz_ponta", (0, 23.2, 5.7), (2.0, 4.6, .7), tatter(robe(base, 45), (2, 0, 3), lip=hi), rot=[8, 0, 0])
    # ---- colar de ossos
    pts = [(-3.7, 22.2), (-2.9, 21.4), (-2.0, 20.75), (-1.0, 20.35), (0, 20.2), (1.0, 20.35), (2.0, 20.75), (2.9, 21.4), (3.7, 22.2)]
    for i, (x, y) in enumerate(pts):
        m.cbox("beads", f"conta{i}", (x, y, -3.7), (.75, .7, .6), bone_mat("cbb88e" if i % 2 else "a08a66"), rot=[0, 0, x * 8])
    for i, (x, y, rz) in enumerate(((-2.2, 19.2, -16), (0, 18.5, 0), (2.2, 19.2, 16))):
        m.cbox("beads", f"osso{i}", (x, y, -3.85), (.6, 2.3, .6), bone_mat(), rot=[0, 0, rz])
        foot = mv(K.rot(0, 0, rz), (0, -1.3, 0))
        m.cbox("beads", f"osso_no{i}", (x + foot[0], y + foot[1], -3.9), (1.45, .65, .7), bone_mat("e6dab8"), rot=[0, 0, rz])

    # ---- braços, mangas largas e mãos pálidas
    for side, s, t in sides():
        L = m.limbs[side]
        sh, el, ha = L["sh"], L["el"], L["ha"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        m.seg(a, f"braco_{t}", sh, el, 3.0, 3.3, robe(base, 50 + s), .6)
        m.cbox(a, f"ombro_alto_{t}", (sh[0] + .45 * s, sh[1] + .7, sh[2]), (3.9, 2.2, 4.5), robe(lite, 52 + s, trim=hi), rot=[0, 0, 14 * s])
        m.cbox(a, f"ombro_baixo_{t}", (sh[0] + .9 * s, sh[1] - 1.2, sh[2]), (3.9, 1.7, 4.9), robe(base, 54 + s, trim=hi), rot=[0, 0, 14 * s])
        m.seg(fa, f"manga_{t}", el, add(el, sub(ha, el), .72), 3.4, 3.7, robe(base, 56 + s), .35)
        m.seg(fa, f"punho_manga_{t}", add(el, sub(ha, el), .48), add(el, sub(ha, el), .76), 4.3, 4.6, robe(lite, 58 + s, trim=hi), .1)
        m.seg(fa, f"manga_queda_{t}", add(el, sub(ha, el), .28), add(el, sub(ha, el), .58), 3.0, 5.3,
              tatter(robe(dark, 59), (2, 0, 1), lip=lite), .1)
        hand = ["....", ".kk.", ".kk.", "....", "k.k."]
        m.cbox(fa, f"mao_{t}", (ha[0], ha[1] - .3, ha[2]), (2.7, 2.9, 2.7), overlay(bone_mat("d6cfc0"), hand, {"k": "948a82"}, at=(.5, .6)))
        m.cbox(fa, f"polegar_{t}", (ha[0] - 1.45 * s, ha[1], ha[2] - .8), (.8, 1.5, 1.0), bone_mat("c0b8aa"))

    # ---- pernas e botas
    for side, s, t in sides():
        L = m.limbs[side]
        hp, kn, an = L["hp"], L["kn"], L["an"]
        m.seg(f"{side}Leg", f"coxa_{t}", hp, kn, 3.0, 3.1, robe(dark, 60), .4)
        m.seg(f"{side}Shin", f"canela_{t}", kn, an, 2.8, 2.9, robe("2e1a3a", 61), .3)
        x, z = an[0], an[2]
        m.box(f"{side}Shin", f"bota_cano_{t}", (x - 1.65, 1.7, z - 1.65), (x + 1.65, 3.6, z + 1.65), robe("4a2a44", 62, trim="66405c"))
        m.box(f"{side}Foot", f"pe_{t}", (x - 1.75, 0, z - 2.6), (x + 1.75, 2.0, z + 1.8), robe("4a2a44", 63, trim="2a1626"))
        m.box(f"{side}Foot", f"bico_{t}", (x - 1.5, 0, z - 3.3), (x + 1.5, 1.4, z - 2.4), robe("5a344e", 64, trim="2a1626"))

    # ---- orbe de sombra (dorme dentro do tronco; só sai no preparo)
    oy = 16.5
    m.cbox("orb", "orb_miolo", (0, oy, 0), (2.4, 2.4, 2.4), gem("c46cff", "f4dcff"))
    m.cbox("orb", "orb_casca_a", (0, oy, 0), (3.0, 1.3, 1.3), gem("8a2cd0", "b45cf0", 1), rot=[0, 45, 45])
    m.cbox("orb", "orb_casca_b", (0, oy, 0), (1.3, 3.0, 1.3), gem("8a2cd0", "b45cf0", 2), rot=[45, 0, 45])
    m.cbox("orb", "orb_casca_c", (0, oy, 0), (1.3, 1.3, 3.0), gem("8a2cd0", "b45cf0", 3), rot=[45, 45, 0])
    return m


def cultista():
    m = cultista_model()
    base = rest_q(m, [0, 0, -1], [0, -1, 0])
    base.update(orb=[0, 16.5, 0], os=1.0, orbspin=0.0, flare=0.0, swing=0.0, beads=0.0, stole=0.0, tail=0.0)
    OY = 16.5

    def extra(m, pose, prev, q):
        pose["orb"] = {"p": [q["orb"][0], q["orb"][1] - OY, q["orb"][2]], "s": [q["os"]] * 3,
                       "r": [0, q.get("orbspin", 0.0), 0]}
        bx = q["body_r"][0]
        pose["cape"] = {"r": [q["cape"] * .6 - max(0.0, bx) * .7, 0, 0]}
        pose["beads"] = {"r": [q["beads"] - min(0.0, bx) * .5, 0, 0]}
        for t in "rl":
            pose[f"stole{t}"] = {"r": [q["stole"] + max(0.0, -bx) * .7, 0, 0]}
        pose["tail"] = {"r": [q["tail"], 0, 0]}

    chains = [("skirtFr", "skirtFr2", ("right",), "f", 1.0), ("skirtFl", "skirtFl2", ("left",), "f", 1.0),
              ("skirtSr", "skirtSr2", ("right",), "s", 1.0), ("skirtSl", "skirtSl2", ("left",), "s", 1.0),
              ("skirtC", "skirtC2", ("right", "left"), "f", .7), ("skirtB", "skirtB2", ("right", "left"), "b", .9)]
    g = {}
    # ---- preparo: junta a sombra no ventre e ergue com as duas mãos acima do capuz
    gather = dict(body_r=[-13, 0, 0], body_p=[0, -2.0, .4], head_r=[-6, 0, 0], rh=[3.4, 15.0, -7.4], lh=[-3.4, 15.0, -7.4],
                  rp=[1, -.3, .3], lp=[-1, -.3, .3], orb=[0, 15.4, -8.2], os=.8, rf=[.7, 0, .8], lf=[-.7, 0, -1.4], orbspin=30.0)
    lift = dict(body_r=[-1, 0, 0], body_p=[0, -.8, .4], head_r=[2, 0, 0], rh=[8.6, 23.0, -7.0], lh=[-8.6, 23.0, -7.0],
                rp=[1, -.5, .2], lp=[-1, -.5, .2], orb=[0, 26.0, -10.5], os=1.1, rf=[.9, 0, 1.2], lf=[-.9, 0, -1.8], orbspin=75.0)
    peak = dict(body_r=[9, 0, 0], body_p=[0, -.3, 1.0], head_r=[-7, 0, 0], rh=[10.6, 28.2, -1.4], lh=[-10.6, 28.2, -1.4],
                rp=[1, -.4, .2], lp=[-1, -.4, .2], orb=[0, 36.2, -2.0], os=1.75, rf=[1.0, 0, 1.6], lf=[-1.0, 0, -2.2], cape=-14.0,
                flare=9.0, stole=-6.0, tail=8.0, orbspin=180.0)
    peak2 = {**peak, "body_r": [12, 0, 0], "rh": [11.0, 29.0, -.8], "lh": [-11.0, 29.0, -.8], "os": 2.1, "orb": [0, 37.0, -2.0],
             "flare": 14.0, "orbspin": 240.0}

    def windup(t):
        q = track(base, [(0, g), (7 / 24, gather), (13 / 24, lift), (18 / 24, peak), (1.0, peak2)], t, 1.2)
        k = max(0.0, t - .1)
        if t < 5 / 24:
            u = t / (5 / 24)
            q["os"] = .25 + .55 * u
            q["orb"] = K.lerp([0, OY, 0], [0, 15.4, -8.2], u * u)
        if t > 17 / 24:
            q["os"] += .1 * math.sin(k * 40)
        return q

    mid = dict(body_r=[-4, 0, 0], body_p=[0, -1.2, -.8], head_r=[2, 0, 0], rh=[5.6, 27.0, -7.6], lh=[-5.6, 27.0, -7.6],
               rp=[1, -.3, .2], lp=[-1, -.3, .2], orb=[0, 29.0, -9.0], os=1.9, rf=[1.0, 0, 1.6], lf=[-1.0, 0, -3.0], cape=-20.0,
               flare=16.0, orbspin=300.0)
    thrust = dict(body_r=[-20, 0, 0], body_p=[0, -2.2, -2.0], head_r=[15, 0, 0], rh=[3.2, 19.2, -10.4], lh=[-3.2, 19.2, -10.4],
                  rp=[1, -.4, .2], lp=[-1, -.4, .2], orb=[0, 19.0, -14.5], os=1.5, rf=[1.0, 0, 1.6], lf=[-1.0, 0, -3.0], cape=-30.0,
                  flare=22.0, stole=10.0, tail=14.0, beads=14.0, orbspin=360.0)
    follow = {**thrust, "body_r": [-24, 0, 0], "body_p": [0, -2.6, -2.2], "rh": [4.6, 17.4, -10.0], "lh": [-4.6, 17.4, -10.0],
              "orb": [0, 18.0, -18.0], "os": .02, "cape": -20.0, "flare": 14.0, "beads": 6.0}

    def attack(t):
        q = track(base, [(0, windup(1.0)), (1 / 24, mid, "in"), (3 / 24, thrust, "lin"), (.3, follow, "out")], t)
        if t >= 5 / 24 - 1e-6:  # já sumiu no projétil
            q["os"], q["orbspin"] = .02, 360.0 * max(0.0, (.3 - t) / (.3 - 4 / 24))  # volta o giro aos poucos
        return q

    sag = dict(body_r=[-19, 3, 0], body_p=[0, -2.2, -1.2], head_r=[4, -4, 0], rh=[6.0, 13.6, -6.0], lh=[-6.0, 13.6, -6.0],
               rp=[1, -.2, .5], lp=[-1, -.2, .5], rf=[.8, 0, 1.2], lf=[-.8, 0, -2.6], cape=-4.0, flare=4.0, os=.02,
               orb=[0, OY, 0])

    def recovery(t):
        q = track(base, [(0, attack(.3)), (4 / 24, sag), (.5, g)], t, 1.0)
        # o orbe (invisível) fica onde sumiu, volta para o tronco ainda minúsculo e só então recupera o tamanho
        q["os"] = .02 if t < .42 else 1.0
        q["orb"] = attack(.3)["orb"] if t < .25 else [0, OY, 0]
        q["orbspin"] = 0.0
        return q

    flinch = dict(body_r=[12, 9, -4], body_p=[0, -.8, 1.2], head_r=[13, -11, -7], rh=[8.6, 14.6, -1.0], lh=[-8.6, 15.6, -2.0],
                  cape=-10.0, flare=8.0, beads=-10.0, tail=10.0)
    hit = lambda t: track(base, [(0, g), (2 / 24, flinch, "out"), (.25, g)], t)

    reel = dict(body_r=[16, 6, -5], body_p=[0, -1.4, 1.0], head_r=[20, -8, -6], rh=[10.0, 20.0, -2.0], lh=[-10.0, 21.0, -2.0],
                lf=[-.5, 0, -1.4], cape=-10.0, flare=8.0)
    knees = dict(root_r=[0, 0, 0], body_r=[-15, -4, 4], body_p=[0, -6.4, .4], head_r=[-20, 6, 6], rh=[8.0, 9.0, -4.0], lh=[-8.0, 9.0, -4.0],
                 rp=[1, 0, .5], lp=[-1, 0, .5], rf=[.6, 0, 3.4], lf=[-.6, 0, 1.8], rfp=-30.0, lfp=-30.0, flare=4.0)
    down = dict(root_r=[-86, 0, 0], body_r=[-4, 0, 0], body_p=[0, -1.4, 0], head_r=[14, 34, 0], rh=[9.0, 25.0, -2.0], rp=[1, 0, .4],
                lh=[-9.2, 16.0, -.5], lp=[-1, 0, .4], rf=[1.0, 1.0, 1.4], lf=[-.8, 1.8, .6], rfp=-40.0, lfp=-30.0, drop=1.0)
    death = lambda t: track(base, [(0, g), (3 / 24, reel, "out"), (8 / 24, knees, "in"), (14 / 24, down, "in"), (.7, down)], t)

    def idle_extra(q, a):
        q["beads"] = 3.0 * math.sin(a - .8)
        q["stole"] = -2.0 * (1 - math.cos(a)) / 2
        q["tail"] = 2.5 * math.sin(a - 1.4)
        q["rh"] = add(base["rh"], [.5 * (1 - math.cos(a)) / 2, .5 * math.sin(a - .6), -.7 * math.sin(a)])
        q["lh"] = add(base["lh"], [-.5 * (1 - math.cos(a)) / 2, .5 * math.sin(a - 2.0), -.7 * math.sin(a - 1.2)])

    def move_over(q, a):
        s = math.cos(a)
        q["rh"] = [7.8, 12.8 + .4 * abs(s), .6 + 2.4 * s]
        q["lh"] = [-7.8, 12.8 + .4 * abs(s), .6 - 2.4 * s]
        q["rp"] = [.5, -.2, 1]
        q["lp"] = [-.5, -.2, 1]
        q["cape"] = -12 - 4 * math.sin(2 * a)
        q["flare"] = 7 + 3 * math.sin(2 * a - 1)
        q["swing"] = 4 * math.sin(2 * a - 2)
        q["beads"] = 6 + 5 * math.sin(2 * a)
        q["stole"] = 4 * math.sin(2 * a - 1)
        q["tail"] = 6 + 4 * math.sin(2 * a - .5)

    st, du, L = 8.0, .58, .9
    C.make_clips(m, {
        "windup": (1.0, "once", windup, False), "attack": (.3, "once", attack, False), "recovery": (.5, "once", recovery, False),
        "hit": (.25, "once", hit, False), "death": (.7, "once", death, True),
        "idle": (2.8, "loop", idle_q(base, 2.8, amp=.8, extra=idle_extra), False),
        "move": (L, "loop", move_q(base, L, st, 1.8, du, 1.0, 9, move_over), False)}, extra=extra, chains=chains)
    K.write(m, ("idle", "move", "windup", "attack", "recovery", "hit", "death"))
    return m, C.measure(m, lambda c: c["name"].startswith("mao"), lambda c: c["name"] in ("tronco", "rosto_vazio", "capuz_nuca"),
                        st / (du * L), [("windup", "attack"), ("attack", "recovery")])


# ================================================================ 2. FANÁTICO DA ADAGA
FSKIN = "e0d9cc"


def skin(h=FSKIN, seed=0):
    """pele cadavérica em faixas lisas: luz no alto, sombra na base."""
    c = hexc(h)

    def p(f, u, v, W, H):
        col = c
        if f == "up":
            return tone(c, .14)
        if f == "down":
            return tone(c, -.3)
        if v == 0:
            col = tone(c, .12)
        elif H > 3 and v >= H - 1:
            col = tone(c, -.2)
        if f in ("east", "west"):
            col = tone(col, -.08)
        if W > 4 and u in (0, W - 1):
            col = tone(col, -.14)
        if ((u // 3) * 7 + (v // 3) * 5 + seed) % 11 == 0:
            col = tone(col, -.07)
        return col
    return p


SCAR = {"s": "9c5a5e", "h": "a85a5c", "d": "a29a96", "D": "867e7c", "l": "e2ddd2", "k": "3a2c30"}


def fanatico_model():
    m = K.Rig("fanatico_adaga")
    m.skeleton((2.1, 12.8, 0), (2.5, 7.2, -.8), (2.8, 2.0, .1), (0, 21.8, 0), (5.6, 20.6, 0), (7.0, 16.3, .5), (7.7, 11.8, -.8))
    m.bone("loinF", "body", (0, 13.0, -2.5))
    m.bone("loinF2", "loinF", (0, 9.6, -2.8))
    m.bone("loinB", "body", (0, 13.0, 2.4))
    m.bone("loinB2", "loinB", (0, 9.6, 2.7))
    m.bone("loinR", "body", (3.6, 13.0, 0))
    m.bone("loinL", "body", (-3.6, 13.0, 0))
    m.bone("tailR", "head", (.7, 27.2, 4.0))
    m.bone("tailL", "head", (-.7, 27.2, 4.0))
    m.bone("charms", "body", (2.6, 12.8, -3.2))
    m.bone("chain", "body", (-2.2, 12.8, -3.2))
    for side, s, t in sides():
        m.bone(f"dagger{t.upper()}", f"{side}Forearm", m.limbs[side]["ha"])

    # ---- tronco nu, magro e riscado
    chest = overlay(skin(seed=1), [
        "..................",
        "...s.........s....",
        "..ss.s.....s.ss...",
        "....ssss..ssss....",
        "...s..ss..ss..s...",
        "..................",
        "ddddddd.s..ddddddd",
        ".DDDDDD.s..DDDDDD.",
        "........l.........",
    ], SCAR, at=(.5, .2))
    belly = overlay(skin(seed=2), [
        "dd....D....dd.",
        "..lll.D.lll...",
        ".s..........s.",
        "..dddDdDddd.s.",
        "..lll...lll...",
        ".s...........s",
        "...ddDdDdd....",
        "..lll...lll...",
    ], SCAR, at=(.5, .4))
    back = overlay(skin(seed=3), [
        "..s...........s...",
        "...s.........s....",
        "....s...D...s.....",
        ".....s..D..s......",
        "........D.........",
        "..s.....D......s..",
        "...s....D.....s...",
        "....s...D....s....",
        "........D.........",
    ], SCAR, faces=("south",), at=(.5, .4))
    m.box("body", "peito", (-4.6, 17.2, -2.3), (4.6, 21.9, 2.2), per(skin(seed=1), north=chest, south=back))
    m.box("body", "abdomen", (-3.5, 13.4, -2.0), (3.5, 17.6, 2.0), per(skin(seed=2), north=belly, south=back))
    for side, s, t in sides():
        m.cbox("body", f"peitoral_{t}", (2.2 * s, 19.6, -2.25), (4.2, 3.0, .9), overlay(skin("e8e2d6", 4), [
            "........", ".s.s.s..", "sssssss.", ".s.s.s..", "........", "dddddddd"], SCAR, at=(.5, .5), mirror=s < 0),
            rot=[0, 0, 4 * s])
        m.cbox("body", f"trapezio_{t}", (2.9 * s, 21.8, .1), (3.4, 1.4, 3.6), skin(seed=5), rot=[0, 0, -18 * s])
        m.cbox("body", f"deltoide_{t}", (5.3 * s, 20.8, 0), (3.1, 2.8, 3.9), overlay(skin(seed=6), [
            "..s..", ".s.s.", "....."], SCAR, faces=("north", "south", "east", "west")), rot=[0, 0, -20 * s])
        m.cbox("body", f"costela_{t}", (3.4 * s, 16.8, -.1), (.9, 2.8, 3.6), skin("b4ada2", 7), rot=[0, 0, 14 * s])
    m.cbox("body", "pescoco", (0, 22.2, .1), (3.4, 1.8, 3.2), skin("b0a89e", 8))

    # ---- cabeça
    face = pix(["................",
                "................",
                "........s.......",
                "...s............",
                "....s...........",
                "..dddd....dddd..",
                ".kkkkkd..dkkkkk.",
                ".krrrkkd.kkrrrk.",
                ".krRRrkd.krRRrk.",
                "..kkkkd..dkkkk..",
                "..ddd..kk..ddd..",
                ".dd...kkkk...dd.",
                ".d....d..d....d.",
                ".dd..kkkkkk..dd.",
                "..d.k.d..d.k.d..",
                "....d......d...."],
               {"d": "9a928e", "k": "3c1c24", "r": "e8283a", "R": "ffd8c8", "s": "8e3a40"}, skin(seed=9), glow="rR")
    side_head = overlay(skin(seed=10), ["...ss...", "..s..s..", "......s.", "........"], SCAR, faces=("east", "west"), at=(.6, .8))
    m.box("head", "cranio", (-3.7, 22.4, -3.6), (3.7, 29.8, 3.5), per(side_head, north=face, up=skin("e8e2d8", 11), south=skin(seed=12)))
    m.box("head", "queixo", (-2.6, 21.9, -3.55), (2.6, 23.0, -1.0), skin("c2bbb0", 13))
    m.box("head", "arcada", (-3.2, 26.35, -3.95), (3.2, 27.0, -3.4), skin("bcb4aa", 14))
    for side, s, t in sides():
        m.box("head", f"orelha_{t}", (min(3.6 * s, 4.45 * s), 24.6, -1.0), (max(3.6 * s, 4.45 * s), 26.8, .6), skin("b8aea4", 15))
    band = robe("43222e", 3, trim="5e3240")
    m.box("head", "faixa", (-3.95, 27.3, -3.95), (3.95, 28.7, 3.85), band)
    m.cbox("head", "gema_engaste", (0, 28.05, -4.05), (1.8, 1.8, .5), solid("2c1a30"), rot=[0, 0, 45])
    m.cbox("head", "gema", (0, 28.05, -4.3), (1.2, 2.1, .6), gem("9c3ce8", "e0a8ff"))
    m.cbox("head", "no", (0, 27.9, 4.15), (2.2, 1.7, 1.1), robe("52283a", 4), rot=[0, 0, 12])
    for s, t, Lh in ((1, "R", 5.4), (-1, "L", 4.4)):
        m.cbox(f"tail{t}", f"ponta_{t}", (1.5 * s, 27.0 - Lh / 2, 4.3), (1.3, Lh, .45),
               tatter(robe("4a2434", 5 + s, edge=False), (1, 3), lip="6e3a4a"), rot=[0, 0, 17 * s])

    # ---- braços com ataduras
    for side, s, t in sides():
        L = m.limbs[side]
        sh, el, ha = L["sh"], L["el"], L["ha"]
        a, fa = f"{side}Arm", f"{side}Forearm"
        glyph = ["......", ".s....", ".ss.s.", "...s..", "......", "......", "s.s...", ".s.s.."]
        m.seg(a, f"braco_{t}", sh, el, 3.3, 3.4, overlay(skin(seed=20 + s), glyph, SCAR, faces=("north", "south", "east", "west"), mirror=s < 0), .55)
        m.seg(fa, f"antebraco_{t}", el, ha, 2.9, 3.0, skin(seed=22), .3)
        m.seg(fa, f"atadura_{t}", add(el, sub(ha, el), .2), add(el, sub(ha, el), .86), 3.6, 3.7, B.wraps("c4b498", 3 + s), .1)
        m.seg(fa, f"atadura_tira_{t}", add(el, sub(ha, el), .34), add(el, sub(ha, el), .46), 3.9, 4.0, B.wraps("a8957a", 5), .1)
        m.cbox(fa, f"punho_{t}", (ha[0], ha[1] - .2, ha[2]), (2.8, 2.6, 2.9), skin("bab2a6", 24))
        m.cbox(fa, f"dedos_{t}", (ha[0], ha[1] - .5, ha[2] - 1.6), (2.6, 1.7, .6), overlay(skin("aaa296", 25), ["k.k..", "k.k.."], {"k": "6e6660"}))
        m.cbox(fa, f"atadura_solta_{t}", (ha[0] + 1.6 * s, ha[1] + 2.4, ha[2] + .5), (.5, 2.6, 1.0),
               B.wraps("b4a488", 1), rot=[0, 0, 24 * s])

    # ---- cinto, tanga roxa rasgada, corrente e ossos
    belt = B.leather("4a3a30", 1, "a89470")
    m.box("body", "cinto", (-3.9, 12.3, -2.6), (3.9, 13.8, 2.6), belt)
    m.cbox("body", "cinto_cruzado", (-.3, 12.7, -2.75), (8.0, .9, .4), B.leather("382a22", 2, "8a785c"), rot=[0, 0, -8])
    m.box("body", "fe_fivela", (-.1, 12.2, -3.05), (2.1, 13.9, -2.6), overlay(B.steel("9a948a", 3, .1, False), [".kk.", ".kk."], {"k": "3a3430"}))
    m.box("body", "tanga_quadril", (-3.7, 11.2, -2.35), (3.7, 12.6, 2.35), robe("4c2a52", 4))
    cloth_a, cloth_b = "5e3466", "4a2850"
    m.box("loinF", "tanga_f", (-3.2, 9.0, -3.05), (3.2, 12.7, -2.45), robe(cloth_a, 1))
    m.box("loinF2", "tanga_f_baixo", (-2.7, 5.6, -3.05), (2.9, 9.9, -2.55), tatter(robe(cloth_a, 2), (3, 6, 2, 0, 4, 1, 5), lip="7c4a82"))
    m.cbox("loinF", "tanga_dobra", (-2.6, 10.0, -3.25), (2.4, 4.6, .45), tatter(robe(cloth_b, 3), (3, 1, 2, 0), lip="6e3e74"), rot=[0, 0, -10])
    m.box("loinB", "tanga_b", (-3.5, 9.0, 2.35), (3.5, 12.7, 2.95), robe(cloth_b, 4))
    m.box("loinB2", "tanga_b_baixo", (-3.1, 6.0, 2.45), (3.3, 9.9, 2.95), tatter(robe(cloth_b, 5), (1, 4, 0, 5, 2, 3), lip="6e3e74"))
    for side, s, t in sides():
        m.box(f"loin{t.upper()}", f"tanga_lado_{t}", (min(3.45 * s, 4.15 * s), 8.0, -2.3), (max(3.45 * s, 4.15 * s), 12.7, 2.3),
              tatter(robe(cloth_b, 6 + s), (2, 5, 1, 3, 0, 4), lip="6e3e74"))
    for i, (x, ln) in enumerate(((3.0, 2.9), (1.8, 2.2))):
        m.cbox("charms", f"cordao{i}", (x, 12.2 - i * .1, -3.35), (.35, 1.8, .35), solid("7a5a3c"))
        m.cbox("charms", f"osso{i}", (x, 11.3 - ln / 2, -3.45), (.75, ln, .6), bone_mat(), rot=[0, 0, 7 - 15 * i])
        for j, dy in enumerate((0, -ln)):
            sx = (.12 if j == 0 else -.12) * (1 if i == 0 else -1) * ln
            m.cbox("charms", f"osso{i}_no{j}", (x + sx, 11.35 + dy, -3.5), (1.4, .75, .65), bone_mat("e6dab8"), rot=[0, 0, 7 - 15 * i])
    links = [(-.6, 12.0), (-1.3, 11.2), (-2.1, 10.6), (-3.0, 10.3), (-3.8, 10.7), (-4.2, 11.6)]
    for i, (x, y) in enumerate(links):
        m.cbox("chain", f"fe_elo{i}", (x, y, -3.4), (1.15, .75 if i % 2 else 1.1, .4), B.steel("8c8a92", 30 + i, .1, False),
               rot=[0, 0, (-45, -35, -15, 10, 45, 75)[i]])
    m.cbox("chain", "fe_pingente_fio", (-2.2, 9.5, -3.45), (.45, 1.9, .35), B.steel("77757d", 40, .1, False))
    m.cbox("chain", "fe_pingente", (-2.2, 8.4, -3.45), (1.5, 1.5, .4),
           overlay(B.steel("aaa6ac", 41, .05, False), ["...", ".k.", "..."], {"k": "2a2630"}), rot=[0, 0, 45])

    # ---- calça bufante e botas enfaixadas
    pants = "38323c"
    for side, s, t in sides():
        L = m.limbs[side]
        hp, kn, an = L["hp"], L["kn"], L["an"]
        m.seg(f"{side}Leg", f"coxa_{t}", hp, kn, 4.0, 4.2, robe(pants, 40 + s, edge=False), .7)
        m.seg(f"{side}Shin", f"canela_{t}", kn, add(kn, sub(an, kn), .65), 4.7, 4.9, robe("423a46", 42 + s), .3)
        x, z = an[0], an[2]
        wrap = B.wraps("6c6258", 2 + s)
        m.box(f"{side}Shin", f"bota_cano_{t}", (x - 1.85, 1.8, z - 1.8), (x + 1.85, 4.6, z + 1.9), wrap)
        m.box(f"{side}Shin", f"bota_boca_{t}", (x - 2.05, 4.2, z - 2.0), (x + 2.05, 5.0, z + 2.1), B.wraps("82766a", 4))
        m.box(f"{side}Foot", f"pe_{t}", (x - 1.95, 0, z - 2.7), (x + 1.95, 2.2, z + 2.0), wrap)
        m.box(f"{side}Foot", f"bico_{t}", (x - 1.65, 0, z - 3.5), (x + 1.65, 1.5, z - 2.5), B.wraps("5a5048", 6))
        m.box(f"{side}Foot", f"sola_{t}", (x - 2.1, 0, z - 3.1), (x + 2.1, .6, z + 2.15), solid("241e1c"))

    # ---- adagas curvas (lâmina no plano XY, apontando para fora e para baixo)
    blade = ["........mmmmll",
             "....mmmmmmmmml",
             "..mmmmmmmmmmmm",
             ".mmmmmmrrmmmm.",
             "lmmmmrrmmmm...",
             "llllllll......",
             ".rllll........",
             "..rr.........."]
    daggers = {}
    for side, s, t in sides():
        hx, hy, hz = m.limbs[side]["ha"]
        R = [0, 26 * s, -40 * s]
        b = f"dagger{t.upper()}"
        z = hz - .9

        def part(name, x0, x1, y0, y1, d, paint):
            a, c = span(hx + x0 * s, hx + x1 * s)
            m.box(b, f"{name}_{t}", (a, hy + y0, z - d / 2), (c, hy + y1, z + d / 2), paint, rot=R, pivot=[hx, hy, hz])

        part("cabo", -2.5, .9, -.55, .55, 1.0, B.wraps("5a3428", 2))
        part("fe_pomo", -3.4, -2.3, -.85, .85, 1.3, B.steel("6e6a72", 50, .1, False))
        part("fe_guarda", .8, 1.8, -1.9, 1.7, 1.3, B.steel("66626a", 51, .15, False))
        part("fe_lamina", 1.7, 9.2, -2.9, 1.3, .5, cut(blade, {"m": "8e8c96", "l": "d8d8e0", "r": "9a2630"}, mirror=s < 0))
        part("fe_dorso", 1.7, 5.8, -.1, .8, .9, B.steel("74727c", 52, .08, False, False))
        a = mv(K.rot(*R), (s, 0, 0))
        e = mv(K.rot(*R), (0, -1, 0))
        daggers[t] = (b, side, a, e)
    return m, daggers


def fanatico():
    m, daggers = fanatico_model()
    ar, er = daggers["r"][2], daggers["r"][3]
    al, el_ = daggers["l"][2], daggers["l"][3]
    base = rest_q(m, ar, er)
    base.update(wa2=list(al), we2=list(el_), flare=0.0, swing=0.0, tails=0.0, sway=0.0)
    weapons = [(daggers["r"][0], "right", ar, er, ""), (daggers["l"][0], "left", al, el_, "2")]

    def extra(m, pose, prev, q):
        bx = q["body_r"][0]
        pose["tailR"] = {"r": [-q["tails"] - max(0.0, bx), 0, q["sway"]]}
        pose["tailL"] = {"r": [-q["tails"] * .8 - max(0.0, bx), 0, q["sway"] * .7]}
        pose["charms"] = {"r": [-min(0.0, bx) * .9, 0, q["sway"] * 1.4]}
        pose["chain"] = {"r": [-min(0.0, bx) * .9, 0, -q["sway"]]}

    chains = [("loinF", "loinF2", ("right", "left"), "f", 1.05), ("loinB", "loinB2", ("right", "left"), "b", 1.0),
              ("loinR", None, ("right",), "s", 1.0), ("loinL", None, ("left",), "s", 1.0)]

    def V(*a):
        return unit(list(a))

    def both(rh, lh_, wa, we, **kw):
        """pose simétrica: espelha o lado esquerdo quando lh_ é None."""
        lh = lh_ if lh_ else [-rh[0], rh[1], rh[2]]
        q = dict(rh=rh, lh=lh, wa=wa, we=we, wa2=[-wa[0], wa[1], wa[2]], we2=[-we[0], we[1], we[2]])
        q.update(kw)
        return q

    g = {}
    # ---- preparo: agacha e abre as duas lâminas em pé, bem acima da cabeça (silhueta de louva-a-deus)
    lift = both([10.4, 20.0, -3.0], None, V(.8, .4, -.4), V(0, -.7, -.7), body_r=[-8, 0, 0], body_p=[0, -1.6, .2], rp=[1, -.3, .4],
                lp=[-1, -.3, .4], rf=[1.2, 0, 1.4], lf=[-1.2, 0, -1.6])
    ready = both([10.0, 28.6, -.4], None, V(.42, .9, .06), V(.9, -.42, 0), body_r=[4, 0, 0], body_p=[0, -2.7, 1.0], head_r=[-6, 0, 0],
                 rp=[1, -.5, .2], lp=[-1, -.5, .2], rf=[1.9, 0, 2.8], lf=[-1.9, 0, -2.6], rfy=-20.0, lfy=14.0, tails=14.0, flare=4.0)
    ready2 = both([9.6, 29.4, .8], None, V(.3, .9, .3), V(.92, -.3, -.2), body_r=[8, 0, 0], body_p=[0, -2.9, 1.5], head_r=[-11, 0, 0],
                  rp=[1, -.5, .2], lp=[-1, -.5, .2], rf=[1.9, 0, 2.8], lf=[-1.9, 0, -2.6], rfy=-20.0, lfy=14.0, tails=18.0, flare=6.0)
    windup = lambda t: track(base, [(0, g), (4 / 24, lift), (8 / 24, ready), (.5, ready2, "out")], t, 1.6)

    mid = both([11.2, 24.0, -7.0], None, V(.55, .45, -.7), V(-.7, -.2, -.69), body_r=[-12, 0, 0], body_p=[0, -2.8, -1.4],
               head_r=[8, 0, 0], rp=[1, -.2, .2], lp=[-1, -.2, .2], rf=[1.9, 0, 2.8], lf=[-1.9, 0, -2.6], rfy=-20.0, lfy=14.0, tails=26.0, flare=16.0)
    cross_ = both([2.6, 18.2, -10.6], [-2.8, 15.6, -9.8], V(-.62, .1, -.78), V(0, -.99, -.13), body_r=[-26, 0, 0],
                  body_p=[0, -3.0, -3.6], head_r=[20, 0, 0], rp=[1, -.3, .1], lp=[-1, -.3, .1], rf=[1.9, 0, 2.8], lf=[-1.9, 0, -2.6], rfy=-20.0, lfy=14.0,
                  tails=38.0, flare=24.0)
    cross_["wa2"], cross_["we2"] = V(.62, -.08, -.78), V(0, -.99, .1)
    end = dict(cross_, rh=[-.4, 17.6, -11.0], lh=[.2, 16.8, -10.4], wa=V(-.45, .12, -.88), wa2=V(.45, .05, -.89),
               body_r=[-31, 0, 0], body_p=[0, -3.2, -3.8], tails=30.0, flare=18.0)
    attack = lambda t: track(base, [(0, windup(.5)), (1 / 24, mid, "in"), (2 / 24, cross_, "lin"), (.2, end, "out")], t, .8)

    spent = both([8.0, 12.8, -8.2], [-8.2, 12.4, -7.6], V(.45, .2, -.87), V(0, -.97, -.22), body_r=[-34, -3, 2], body_p=[0, -3.0, -3.2],
                 head_r=[22, 4, 0], rp=[1, -.2, .4], lp=[-1, -.2, .4], rf=[1.9, 0, 2.8], lf=[-1.9, 0, -2.6], rfy=-20.0, lfy=14.0, tails=8.0, flare=4.0)
    pant = dict(spent, body_p=[0, -2.6, -2.8], body_r=[-30, 3, -2], head_r=[18, -5, 0])
    back = both([8.0, 11.4, -4.0], None, V(.6, -.55, -.55), V(0, -.7, .7), body_r=[-14, 0, 0], body_p=[0, -1.8, -1.2], head_r=[9, 0, 0],
                rp=[1, -.2, .5], lp=[-1, -.2, .5], rf=[1.0, 0, 1.4], lf=[-.8, 0, -3.0], tails=6.0)
    recovery = lambda t: track(base, [(0, attack(.2)), (7 / 24, spent), (11 / 24, pant), (15 / 24, back), (.8, g)], t, 1.2)

    flinch = dict(body_r=[14, -10, 5], body_p=[0, -1.0, 1.3], head_r=[15, 14, 8], rh=[9.8, 14.0, -1.0], lh=[-10.0, 16.0, -3.0],
                  tails=-6.0, sway=10.0)
    hit = lambda t: track(base, [(0, g), (2 / 24, flinch, "out"), (.25, g)], t)

    reel = dict(body_r=[20, 8, -6], body_p=[0, -1.4, 1.2], head_r=[22, -8, -6], rh=[10.8, 19.0, -1.0], lh=[-10.8, 20.0, -1.0],
                lf=[-.5, 0, -1.2], sway=9.0)
    knees = dict(body_r=[-10, -5, 5], body_p=[0, -5.6, .4], head_r=[-22, 8, 8], rh=[9.6, 9.0, -3.0], lh=[-9.6, 9.0, -3.0],
                 rp=[1, 0, .5], lp=[-1, 0, .5], rf=[.8, 0, 3.8], lf=[-.8, 0, 2.2], rfp=-35.0, lfp=-35.0, drop=.3)
    down = dict(root_r=[88, 0, 0], body_r=[0, -3, 0], body_p=[0, -.4, 0], head_r=[-8, -32, 0], rh=[10.4, 15.0, .4], rp=[1, 0, .3],
                lh=[-9.6, 24.0, .4], lp=[-1, 0, .3], rf=[1.6, 1.2, -.6], lf=[-1.2, .3, -1.6], rfp=30.0, lfp=20.0, drop=1.0)
    bounce = dict(down, root_r=[83, 0, 0], head_r=[2, -32, 0])
    death = lambda t: track(base, [(0, g), (3 / 24, reel, "out"), (6 / 24, knees), (10 / 24, down, "in"), (11 / 24, bounce, "out"),
                                   (.6, down)], t)

    def idle_extra(q, a):
        # respiração nervosa: dois ciclos de ombro e um espasmo de cabeça
        br = (1 - math.cos(2 * a)) / 2
        q["body_r"] = [-2.2 * br, 1.6 * math.sin(a), 0]
        q["head_r"] = [1.5 * br, 3.0 * math.sin(a), 3.5 * math.sin(a) ** 3]
        q["rh"] = add(base["rh"], [.35 * br, .5 * br, -.5 * math.sin(a)])
        q["lh"] = add(base["lh"], [-.35 * br, .5 * br, .5 * math.sin(a)])
        q["sway"] = 3.0 * math.sin(a - .7)
        q["tails"] = 3.0 * br

    def move_over(q, a):
        s = math.cos(a)
        q["rh"] = [8.8, 13.2 + .7 * abs(s), 3.4 + 2.6 * s]
        q["lh"] = [-8.8, 13.2 + .7 * abs(s), 3.4 - 2.6 * s]
        q["rp"] = [.6, .2, 1]
        q["lp"] = [-.6, .2, 1]
        q["wa"] = V(.55, -.3, .78)
        q["we"] = V(0, -.93, -.36)
        q["wa2"] = V(-.55, -.3, .78)
        q["we2"] = V(0, -.93, -.36)
        q["tails"] = 38 + 8 * math.sin(2 * a)
        q["flare"] = 12 + 4 * math.sin(2 * a - 1)
        q["swing"] = 5 * math.sin(2 * a - 2)
        q["sway"] = 6 * math.sin(a)

    st, du, L = 9.0, .44, .65
    C.make_clips(m, {
        "windup": (.5, "once", windup, False), "attack": (.2, "once", attack, False), "recovery": (.8, "once", recovery, False),
        "hit": (.25, "once", hit, False), "death": (.6, "once", death, True),
        "idle": (1.3, "loop", idle_q(base, 1.3, amp=.8, extra=idle_extra), False),
        "move": (L, "loop", move_q(base, L, st, 3.0, du, 2.0, 18, move_over), False)},
        weapons=weapons, extra=extra, chains=chains,
        drops=[drop_to("daggerR", (11.0, .6, 7.0), (.5, 0, -.87), (.87, 0, .5), ar, er, lambda c: c["bone"] == "daggerR"),
               drop_to("daggerL", (-11.5, .6, -2.0), (-.3, 0, -.95), (-.95, 0, .3), al, el_, lambda c: c["bone"] == "daggerL")])
    K.write(m, ("idle", "move", "windup", "attack", "recovery", "hit", "death"), ("fe_",))
    return m, C.measure(m, lambda c: c["name"].startswith(("fe_lamina", "cabo")),
                        lambda c: c["name"] in ("peito", "abdomen", "cranio", "coxa_r", "coxa_l", "canela_r", "canela_l"),
                        st / (du * L), [("windup", "attack"), ("attack", "recovery")])


BUILDERS = {"cultista_iniciado": cultista, "fanatico_adaga": fanatico}

if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_culto_cleriga.py")):
    import build_culto_cleriga
    BUILDERS["cleriga_corrompida"] = build_culto_cleriga.cleriga


def main():
    report = {}
    for name in (sys.argv[1:] or BUILDERS):
        m, meas = BUILDERS[name]()
        report[name] = meas
        for clip, v in meas.items():
            print(f"  {clip:14s}", json.dumps(v, ensure_ascii=False))
    out = os.environ.get("CULTO_REPORT")
    if out:
        with open(out, "w") as f:
            json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
