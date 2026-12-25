"""Clipes do voo mágico (src/magia/realidade.ts): voo_paira, voo_frente, voo_rapido e voo_para.

O corpo inteiro inclina pelo osso `root`, girando em torno do quadril (y = PIVO), e o jogo mantém a cabeça
no rumo do olhar sozinho (relative_to entity): desfazer a inclinação aqui a joga para o céu. Tudo em Molang com query.life_time: o script repõe o clipe a cada 2 s e,
com anim_time, a respiração daria um tranco a cada reposição. "-this + v" tira o balanço de passada que o jogo soma.
Em 1ª pessoa nada se mexe. Convenção do jogo: x+ inclina o tronco à frente e leva o braço para trás; z+ leva o que
pende para a direita; posição z- = frente."""

PIVO = 14.0
# inclinação em graus; olhar para baixo (target_x_rotation > 0) deita mais, para cima levanta
FRENTE = "(42.0 + math.clamp(query.target_x_rotation * 0.45, -22.0, 28.0))"
RAPIDO = "(76.0 + math.clamp(query.target_x_rotation * 0.7, -36.0, 30.0))"
PAIRA = "6.0"


def onda(velocidade, amp, fase=0):
    return f"math.sin(query.life_time * {velocidade} + {fase}) * {amp}"


def g(v):
    return f"v.is_first_person ? 0.0 : ({v})"


def limpo(v):
    """substitui o que o jogo pôs no osso (passada, item na mão) pelo valor v"""
    return g(f"-this + ({v})")


def inclina(t):
    """(posição y, posição z) do root para o giro ser em torno do quadril, e não dos pés"""
    return f"{PIVO} * (1.0 - math.cos({t}))", f"{PIVO} * math.sin({t})"


def corpo(t, sobe="0.0", rola="0.0"):
    y, z = inclina(t)
    s = f"math.sin({t})"
    return {
        "root": {"rotation": [g(t), 0, g(rola)], "position": [0, g(f"{y} + {sobe}"), g(z)]},
        # o olhar do jogo já é medido pela entidade (relative_to), então a cabeça ignora a inclinação: só sobe um pouco no pescoço para não afundar nas costas quando deita
        "head": {"position": [0, g(f"{s} * 1.6"), g(f"{s} * -0.4")]},
    }


def membros(bd, be, pd, pe, tronco="0.0", item=None):
    B = {"body": {"rotation": [g(tronco), 0, 0]}}
    for nome, r in (("rightArm", bd), ("leftArm", be), ("rightLeg", pd), ("leftLeg", pe)):
        B[nome] = {"rotation": [limpo(q) for q in r]}
    return B


def arrasta(anim, graus):
    """a arma acompanha o braço para trás, como um rastro, em vez de apontar para o chão"""
    anim["bones"]["rightItem"] = {"rotation": [g(graus), 0, 0]}
    return anim


def laco(*partes):
    bones = {}
    for p in partes:
        bones.update(p)
    return {"loop": True, "animation_length": 4.0, "bones": bones}


RESPIRA = onda(90, 1.0)
# pairar: quase em pé, braços soltos e um pouco abertos, a perna direita recolhida, a esquerda pendendo
P_BD = [f"-10.0 + {onda(90, 3, 40)}", 0, f"16.0 + {onda(90, 4)}"]
P_BE = [f"-16.0 + {onda(90, 3, 100)}", 0, f"-20.0 - {onda(90, 4, 30)}"]
P_PD = [f"-24.0 + {onda(90, 3, 60)}", 0, 2.0]
P_PE = [f"9.0 + {onda(90, 4, 150)}", 0, -3.0]
P_PD_SOBE = 1.6   # o "joelho": sem a junta, a perna recolhida sobe um pouco e vai à frente


def paira():
    a = laco(corpo(PAIRA, sobe=f"({onda(90, 0.9)})"),
             membros(P_BD, P_BE, P_PD, P_PE, tronco=f"{onda(90, 1.6, 20)}"))
    a["bones"]["rightLeg"]["position"] = [0, g(P_PD_SOBE), g(-0.8)]
    return a


def frente():
    # braço da arma para trás e aberto, o outro estendido ao rumo; pernas soltas, uma mais caída
    a = laco(corpo(FRENTE, sobe=f"({onda(140, 0.6)})", rola=onda(70, 2.5)),
             membros([f"26.0 + {onda(140, 3)}", 0, f"17.0 + {onda(140, 3, 80)}"],
                     [f"-118.0 + {onda(140, 3, 60)}", 0, -10.0],
                     [f"7.0 + {onda(140, 4)}", 0, 2.5],
                     [f"-15.0 + {onda(140, 5, 130)}", 0, -2.5], tronco=f"2.0 + {onda(140, 1.2)}"))
    return arrasta(a, 62.0)


def rapido():
    # quase deitado, braços abertos para trás como asas de andorinha, pernas juntas
    return arrasta(laco(corpo(RAPIDO, sobe=f"({onda(220, 0.35)})", rola=onda(110, 4)),
                membros([f"17.0 + {onda(220, 2)}", 0, f"26.0 + {onda(220, 2.5, 40)}"],
                        [f"17.0 + {onda(220, 2, 180)}", 0, f"-26.0 - {onda(220, 2.5, 40)}"],
                        [f"3.0 + {onda(220, 2.5)}", 0, -0.8],
                        [f"2.0 + {onda(220, 2.5, 180)}", 0, 0.8])), 96.0)


def _num(v):
    """o valor de repouso de um termo do pairar (sem a onda)"""
    return float(str(v).split(" ")[0])


def para():
    """freia arqueando para trás (pernas à frente, braços abertos no alto) e assenta na pose de pairar"""
    #          t     inclina  braço d          braço e          perna d        perna e
    chaves = [(0.00, 38.0, (24, 0, 16), (-102, 0, -10), (6, 0, 2), (-13, 0, -2)),
              (0.20, -24.0, (-52, 0, 62), (-60, 0, -66), (-34, 0, 4), (-18, 0, -4)),
              (0.34, -28.0, (-58, 0, 70), (-66, 0, -74), (-38, 0, 4), (-22, 0, -4)),
              (0.55, -2.0, (-24, 0, 36), (-30, 0, -40), (-28, 0, 2), (2, 0, -3)),
              (0.75, float(PAIRA), tuple(_num(x) for x in P_BD), tuple(_num(x) for x in P_BE),
               tuple(_num(x) for x in P_PD), tuple(_num(x) for x in P_PE))]
    B = {}

    def poe(osso, canal, t, v):
        B.setdefault(osso, {}).setdefault(canal, {})[f"{t:.3f}"] = v
    for t, inc, bd, be, pd, pe in chaves:
        r = math.radians(inc)
        y, z = round(PIVO * (1 - math.cos(r)), 2), round(PIVO * math.sin(r), 2)
        poe("root", "rotation", t, [g(inc), 0, 0]); poe("root", "position", t, [0, g(y), g(z)])
        poe("head", "position", t, [0, g(round(max(0, math.sin(r)) * 1.6, 2)), 0])
        poe("rightItem", "rotation", t, [g({0.0: 62.0, 0.2: 20.0}.get(t, 0.0)), 0, 0])
        poe("body", "rotation", t, [g(round(min(0, inc) * 0.3, 2)), 0, 0])
        for nome, q in (("rightArm", bd), ("leftArm", be), ("rightLeg", pd), ("leftLeg", pe)):
            poe(nome, "rotation", t, [limpo(x) for x in q])
        poe("rightLeg", "position", t, [0, g(P_PD_SOBE if t >= .5 else 0.6), g(-0.8 if t >= .5 else 0)])
    return {"animation_length": 0.75, "bones": B}


import math

CLIPES = {"voo_paira": paira(), "voo_frente": frente(), "voo_rapido": rapido(), "voo_para": para()}


def saia(nome):
    """vestido longo: as pernas não abrem nem se recolhem, só o pé vai um pouco para trás"""
    import json
    a = json.loads(json.dumps(CLIPES[nome]))
    for osso in ("rightLeg", "leftLeg"):
        a["bones"][osso] = {"rotation": [limpo(2.0), limpo(0), limpo(0)]}
    return a
