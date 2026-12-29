"""Onde a lâmina está de verdade no jogo (v0.13.2), medido no vídeo do Luis de 2026-12-22 (18h42).
O rastro errava porque supunha a espada reta na mão, girava Y e Z ao contrário e ignorava o que o Minecraft soma:
o braço abaixado por segurar um item e o golpe padrão nos primeiros 0,3 s."""
import math
import numpy as np
import anim_eval as ae

SEGURA = -18.0  # animation.player.holding
_EL, _AZ = math.radians(26), 0.0  # inclinação para cima e para fora
LAMINA = np.array([-math.cos(_EL) * math.sin(_AZ), math.sin(_EL), -math.cos(_EL) * math.cos(_AZ)])
CABO, PONTA = 2.5, 17.0  # px a partir do punho
# para onde a lâmina curva da foice sai do cabo (o fio dos golpes)
FIO = np.array([0.0, -math.cos(_EL), -math.sin(_EL)])
ADIANTA = 0.02  # o golpe padrão começa junto com o nosso clipe


def padrao(a):
    """animation.player.attack.rotations: (braço direito x, y; tronco y)"""
    if not 0 < a < 1:
        return 0.0, 0.0, 0.0
    s = math.sin(math.radians((1 - (1 - a) ** 4) * 180))
    return -(s * 1.2 + math.sin(math.radians(a * 180))) * 30, 90 * s - 30, math.sin(math.radians(360 * math.sqrt(a))) * 10


def pose_jogo(anim, t, golpe=True):
    """pose como o jogo mostra: soma o padrão e desfaz o espelho de anim_eval"""
    p = {k: ([*r] if r else None, q) for k, (r, q) in ae.pose_at(anim, t).items()}
    ax, ay, by = padrao((t + ADIANTA) / 0.3) if golpe else (0, 0, 0)
    for osso, d in (("rightArm", (SEGURA + ax, ay, 0)), ("body", (0, by, 0))):
        r, q = p.get(osso, (None, None))
        p[osso] = ([a + b for a, b in zip(r or (0, 0, 0), d)], q)
    return {k: ([r[0], -r[1], -r[2]] if r else None, q) for k, (r, q) in p.items()}


def lamina_em(anim, t, golpe=True):
    """(cabo, ponta) em (direita, cima, frente), blocos"""
    return lamina_e_braco(anim, t, golpe)[:2]


def lamina_e_braco(anim, t, golpe=True):
    """cabo, ponta e quanto anda 1 px subindo pelo braço"""
    M, T = ae.world_tf("rightItem", pose_jogo(anim, t, golpe), {})
    f = M @ ae.FIST + T
    v = M @ LAMINA
    a, b = ae.to_rel(f), ae.to_rel(f + M @ np.array([0, 1.0, 0]))
    return ae.to_rel(f + v * CABO), ae.to_rel(f + v * PONTA), [float(y - x) for x, y in zip(a, b)]
