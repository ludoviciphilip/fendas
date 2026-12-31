"""Gestos em 1ª pessoa das técnicas de tiro, equipe polvora (ver tiro_fp.py): GESTOS[arma] = f(G, t) -> ossos.
Deslocamentos pensados na TELA (x direita, y cima, z frente, em px da conta de gen_armas.na_mao) no osso `mao`; `arma` gira a
peça na mão (x negativo levanta o cano). Os tempos são os de POLVORA (classes/tiro_polvora.ts), em segundos.
A baioneta do mosquete nasce aqui: cubos num osso próprio da geometria, visíveis (nas duas câmeras) só durante a técnica."""
import json


def _curva(t, pontos):
    """valor por partes, suave: [(tempo, v)] -> Molang"""
    expr = f"{pontos[-1][1]}"
    for (t0, v0), (t1, v1) in reversed(list(zip(pontos, pontos[1:]))):
        k = f"math.clamp(({t} - {t0}) / {round(t1 - t0, 3)}, 0.0, 1.0)"
        if v0 == v1:
            seg = f"{v0}"
        else:
            seg = f"({v0} + {round(v1 - v0, 3)} * (3.0 * math.pow({k}, 2.0) - 2.0 * math.pow({k}, 3.0)))"
        expr = f"({t} < {t1} ? {seg} : {expr})"
    return expr


def _gesto(G, t, quadros, extra=None):
    """quadros: [(tempo, (x, y, z), giro (x, y, z))] -> ossos `mao` e `arma`"""
    eixo = lambda i, col: _curva(t, [(q[0], q[col][i]) for q in quadros])
    partes = []
    for i in range(3):
        if any(q[1][i] for q in quadros):
            d = [0.0, 0.0, 0.0]
            d[i] = 1.0
            partes.append((eixo(i, 1), tuple(d), None))
    ossos = {"mao": {"position": G["na_mao"](partes)},
             "arma": {"rotation": [eixo(i, 2) if any(q[2][i] for q in quadros) else 0 for i in range(3)]}}
    ossos.update(extra or {})
    return ossos


Z = (0, 0, 0)


def mosquete(G, t):
    lamina(G)
    return _gesto(G, t, [
        (0.00, Z, Z),
        (0.14, (1.0, 2.8, -2.2), (-4, 0, -10)),        # recolhe para o quadril, a lâmina à vista
        (0.30, (1.6, 3.2, -3.2), (-6, 0, -14)),
        (0.45, (.2, 2.4, -1.0), (2, 0, -8)),           # avança baixo
        (0.60, (-.4, 2.4, -.6), (2, 0, -6)),
        (0.70, (-3.0, 5.8, 6.0), (6, 0, 8)),           # estocada: vai fundo em direção ao centro
        (0.84, (-3.0, 5.6, 5.8), (6, 0, 8)),
        (1.04, (-.6, 3.0, .4), (0, 0, 0)),             # puxa
        (1.19, (-1.4, 4.0, 1.6), (0, 0, 0)),
        (1.25, (.2, 4.6, -3.2), (-18, 0, -6)),         # coice do tiro
        (1.40, (.2, 3.8, -2.0), (-12, 0, -4)),
        (1.70, Z, Z),
    ])


def bacamarte(G, t):
    return _gesto(G, t, [
        (0.00, Z, Z),
        (0.14, (.0, 2.8, -1.0), (-22, 0, -6)),         # ergue
        (0.24, (-.6, 2.4, .2), (-6, 0, -4)),
        (0.35, (-2.6, 4.2, 1.6), (22, 0, 10)),         # o cano vira para o chão
        (0.44, (-1.6, 4.2, -2.6), (-12, 0, -10)),      # coice que atira o corpo para cima
        (0.66, (-.2, 2.6, -1.2), (-18, 0, -16)),
        (1.05, (.0, 2.2, -.4), (4, 0, -8)),            # queda
        (1.18, (-.4, 1.6, -.2), (8, 0, -2)),           # pouso
        (1.40, Z, Z),
    ])


def pistola(G, t):
    return _gesto(G, t, [
        (0.00, Z, Z),
        (0.08, (1.0, -1.6, -1.6), (-30, 0, -14)),      # recolhe com o cano ao alto
        (0.16, (-2.0, .9, 2.2), (0, 0, 8)),            # estalo: o braço estica rumo à mira
        (0.20, (-2.0, .9, 2.4), (0, 0, 8)),
        (0.25, (-1.2, 1.6, -1.8), (-38, 0, 2)),        # o cano salta
        (0.38, (-.8, 1.0, -.8), (-22, 0, 0)),
        (0.60, Z, Z),
    ])


def revolver_engrenagens(G, t):
    q = [
        (0.00, Z, Z),
        (0.16, (-.4, -1.2, -.8), (14, 0, -10)),
        (0.34, (-1.8, .2, .8), (0, 6, 14)),            # a mira passeia: o revólver deita um pouco
        (0.66, (-.9, .2, .8), (0, -5, 14)),
        (0.98, (-1.9, .3, .8), (0, 7, 14)),
        (1.20, (-1.4, .4, 1.0), (0, 0, 10)),
    ]
    for i in range(6):
        a = round(1.30 + i * 0.20, 2)
        q += [(a, (-1.4, .4, 1.0), (0, 0, 10)), (round(a + 0.05, 2), (-.6 + (.5 if i % 2 else -.5), .5, -1.8), (-17, 0, 3 if i % 2 else 17))]
    q += [(2.40, (.4, -.4, .0), (-24, 0, -10)), (2.58, (.4, -.3, .0), (-26, 0, -10)), (2.80, Z, Z)]
    return _gesto(G, t, q)


def lamina(G):
    """põe a baioneta no mosquete: três peças de aço e o anel de latão, num osso próprio, escondido fora da técnica"""
    RP, grava = G["RP"], G["grava"]
    geo = RP / "models/entity/fendas_arma_mosquete.geo.json"
    g = json.loads(geo.read_text())
    ossos = g["minecraft:geometry"][0]["bones"]
    arma = next(b for b in ossos if b["name"] == "arma")
    if any(b["name"] == "baioneta" for b in ossos):
        return
    s = 1.0147 / 3.0                                   # px do desenho -> px do modelo
    px, py, pz = arma["pivot"]
    # as faces do cano (aço) e de uma braçadeira (latão) já pintadas no atlas
    por = lambda dy, dz: min(arma["cubes"], key=lambda c: abs(c["size"][1] - dy * s) + abs(c["size"][2] - dz * s))
    aco, latao = por(62, 2.6), por(1.8, 5.8)

    def peca(x, dx, y, dy, z, dz, de):
        uv = {f: {"uv": v["uv"], "uv_size": [min(abs(v["uv_size"][0]), 3), v["uv_size"][1] if f not in ("up", "down") else min(v["uv_size"][1], 3)]} for f, v in de["uv"].items()}
        return {"origin": [round(px + x * s, 4), round(py + y * s, 4), round(pz + z * s, 4)], "size": [round(dx * s, 4), round(dy * s, 4), round(dz * s, 4)], "uv": uv}

    ossos.append({"name": "baioneta", "parent": "arma", "pivot": [px, round(py + 66 * s, 4), round(pz + 1.6 * s, 4)], "cubes": [
        peca(-2.2, 4.4, 62.4, 4.0, -.3, 3.8, latao),   # anel no cano
        peca(-.8, 1.6, 66, 4, 3.0, 2.4, latao),        # pescoço
        peca(-.55, 1.1, 69, 17, 2.9, 3.0, aco),        # lâmina em três passos
        peca(-.45, .9, 86, 9, 3.2, 2.1, aco),
        peca(-.35, .7, 95, 6, 3.5, 1.2, aco),
    ]})
    grava(geo, g)
    anim = RP / "animations/fendas_tec_lamina.animation.json"
    grava(anim, {"format_version": "1.8.0", "animations": {"animation.fendas_tec.mosquete_lamina": {"loop": True, "bones": {
        "baioneta": {"scale": "(v.tt_t >= 0.08 && v.tt_t < 1.68) ? 1.0 : 0.0"}}}}})
    # o attachable é gravado logo depois desta função pelo tiro_fp.aplica: a lâmina entra nessa gravação
    def com_lamina(caminho, obj):
        if caminho.name == "mosquete.json" and "minecraft:attachable" in obj:
            d = obj["minecraft:attachable"]["description"]
            d["animations"]["lamina"] = "animation.fendas_tec.mosquete_lamina"
            d["scripts"]["animate"].append("lamina")
            G["grava"] = grava
        grava(caminho, obj)

    G["grava"] = com_lamina


GESTOS = {"mosquete": mosquete, "bacamarte": bacamarte, "pistola": pistola, "revolver_engrenagens": revolver_engrenagens}
