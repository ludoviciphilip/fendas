"""Tintas, peças e clipes partilhados pelos artefatos de história (tempo, maldicao, musica, vida, destino, almas, mascara).

Ataque: a entidade nasce 1,75 bloco à frente do jogador (frente = -Z), então o desenho é centrado em (0, ~20, 0).
O dano cai em IMPACTO (0,45 s), o mesmo de todos os artefatos."""
import math
import numpy as np
from comum import Modelo, hexc, kit, rot_arquivo


def luz(cor):
    """cor acesa (passe de brilho)"""
    c = hexc(cor)
    return lambda f, u, v, W, H: (c, True)


def fosco(cor, claro=None, sombra=None):
    """matéria: tampo claro, fundo escuro, um filete claro na borda de cima e sombra embaixo"""
    a = hexc(cor)
    b = hexc(claro) if claro else kit.tom(a, .18)
    d = hexc(sombra) if sombra else kit.tom(a, -.25)

    def p(f, u, v, W, H):
        if f == "up": return b
        if f == "down": return d
        if H > 2 and v == 0: return b
        if H > 2 and v == H - 1: return d
        return kit.tom(a, -.1) if (u * 5 + v * 3) % 11 == 0 else a
    return p


def brilho_borda(miolo, borda):
    """vidro aceso: borda forte, miolo claro, os dois no brilho"""
    a, b = hexc(miolo), hexc(borda)
    return lambda f, u, v, W, H: (b if (u in (0, W - 1) or v in (0, H - 1)) else a, True)


def anel(m, osso, c, raio, n, esp, tinta, plano="h", falha=(), fase=0.0):
    """aro de `n` barras; plano 'h' deitado, 'f' em pé de frente; `falha` = barras que faltam"""
    c = np.array(c, float)

    def v(i):
        a = 2 * math.pi * (i + fase) / n
        return c + ((raio * math.cos(a), 0, raio * math.sin(a)) if plano == "h" else (raio * math.cos(a), raio * math.sin(a), 0))
    for i in range(n):
        if i % n not in falha:
            m.barra(osso, v(i), v(i + 1), esp, esp, tinta, sobra=esp * .4)


def estrela(m, osso, c, t, tinta):
    """faísca em cruz"""
    x, y, z = c
    m.cx(osso, c, (t * 2.4, t * .7, t * .7), tinta)
    m.cx(osso, c, (t * .7, t * 2.4, t * .7), tinta)
    m.cx(osso, c, (t, t, t), tinta)


def k(pares):
    """quadros-chave {instante: [x, y, z]}"""
    return {str(float(t)): [round(float(x), 3) for x in v] for t, v in pares}


def e(pares):
    """escala uniforme por instante"""
    return k((t, (s, s, s)) for t, s in pares)


def giro(x, y, z):
    return rot_arquivo((x, y, z))


def brota(ini=.05, cheio=.45, fim=.9, pico=1.0):
    """escala do golpe: nasce, está inteiro no impacto e some no fim"""
    return e(((0, .1), (ini, .25), ((ini + cheio) / 2, pico * .85), (cheio, pico * 1.12), (cheio + .12, pico), (fim - .15, pico), (fim, 0)))


def flutua(ossos):
    return {"flutua": {"loop": True, "animation_length": 8.0, "bones": ossos}}


def ataca(ossos):
    return {"ataca": {"loop": "hold_on_last_frame", "animation_length": .9, "bones": ossos}}


def voa(ossos):
    return {"voa": {"loop": True, "animation_length": 2.0, "bones": ossos}}


def sobe(amp=.5, fase=0, v=90):
    return {"position": [0, f"math.sin(query.anim_time*{v}+{fase})*{amp}", 0]}


__all__ = ["Modelo", "hexc", "kit", "math", "np", "luz", "fosco", "brilho_borda", "anel", "estrela", "k", "e", "giro", "brota", "flutua", "ataca", "voa", "sobe"]
