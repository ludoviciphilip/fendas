#!/usr/bin/python3
"""Espectro do Vento: refaz windup_reach, attack_reach, dissolve e reform no .bbmodel (0.15.48). Os clipes antigos só
desciam o osso da mão alguns pixels e o reform não tinha osso nenhum. Nomes e durações iguais; idle, move, hit e death
ficam. Idempotente. Rodar: /usr/bin/python3 art/blockbench/anims_espectro.py
Convenção do .bbmodel: braço pendurado com x+ vai para a frente; z- abre o braço direito; tronco com x- inclina à frente."""
import json
import uuid
from pathlib import Path

ARQ = Path(__file__).resolve().parent / "espectro_vento.bbmodel"


def lados(x, z, y=0):
    """o mesmo giro nos dois braços, espelhado"""
    return (x, y, -z), (x, -y, z)


def pose(braco=(0, 0), ante=0, mao=1.0, corpo=0, sobe=0, frente=0, capuz=0, manto=0):
    r, l = lados(braco[0], braco[1])
    return {
        ("rightArm", "rotation"): r, ("leftArm", "rotation"): l,
        ("rightForearm", "rotation"): (ante, 0, 0), ("leftForearm", "rotation"): (ante, 0, 0),
        ("rightHand", "scale"): (mao, mao, mao), ("leftHand", "scale"): (mao, mao, mao),
        ("body", "rotation"): (corpo, 0, 0), ("body", "position"): (0, sobe, -frente),
        ("hood", "rotation"): (capuz, 0, 0), ("cloakOuter", "rotation"): (manto, 0, 0),
    }


def vulto(larg, alt, sobe):
    return {("root", "scale"): (larg, alt, larg), ("root", "position"): (0, sobe, 0)}


GARRA = pose((45, 128), 35, 1.7, 16, 3.5, -1, 14, -14)          # braços no alto, abertos: lê de frente
CORTE = pose((100, -18), 8, 1.9, -30, -1.5, 5, -12, -40)        # as garras cruzam na frente, o corpo vai junto
CLIPES = {
    "windup_reach": [(0, pose()), (0.3, pose((25, 70), 20, 1.3, 7, 1.5, 0, 6)), (0.7, GARRA), (0.95, GARRA)],
    "attack_reach": [(0, GARRA), (0.08, CORTE), (0.2, CORTE), (0.3, pose((70, -8), 10, 1.5, -22, -1, 4, -8, -28))],
    "dissolve": [(0, {**vulto(1, 1, 0), **pose()}), (0.15, {**vulto(1.35, 0.8, 0), **pose((0, 80), 0, 1.2, 0, 0, 0, 0, -30)}),
                 (0.28, {**vulto(0.35, 1.7, 5), **pose((0, 150), 0, 1.0, 0, 0, 0, 0, -45)}),
                 (0.4, {**vulto(0.04, 0.08, 14), **pose((0, 165), 0, 1.0)})],
    "reform": [(0, {**vulto(0.04, 0.08, 14), **pose((0, 160), 0, 1.0)}), (0.12, {**vulto(0.5, 1.6, 4), **pose((20, 120), 20, 1.5, 0, 0, 0, 0, -30)}),
               (0.22, {**vulto(1.2, 1.15, 0), **pose((45, 100), 30, 1.7, 10, 1, 0, 8, -15)}), (0.35, {**vulto(1, 1, 0), **pose()})],
}


def main():
    D = json.loads(ARQ.read_text())
    grupos = {g["name"]: g["uuid"] for g in D["groups"]}
    for a in D["animations"]:
        chaves = CLIPES.get(a["name"])
        if not chaves:
            continue
        assert abs(chaves[-1][0] - a["length"]) < 1e-6, (a["name"], a["length"])
        animators = {}
        for osso, canal in chaves[0][1]:
            vals = [(t, p[(osso, canal)]) for t, p in chaves]
            parado = (1, 1, 1) if canal == "scale" else (0, 0, 0)
            if all(tuple(v) == parado for _, v in vals):
                continue
            uid = grupos[osso]
            anim = animators.setdefault(uid, {"name": osso, "type": "bone", "keyframes": []})
            anim["keyframes"] += [{
                "uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, f"espectro/{a['name']}/{osso}/{canal}/{t}")), "channel": canal, "time": t,
                "data_points": [{"x": str(v[0]), "y": str(v[1]), "z": str(v[2])}], "interpolation": "linear", "color": -1} for t, v in vals]
        a["animators"] = animators
        a["loop"] = "hold"
    ARQ.write_text(json.dumps(D, indent=2, ensure_ascii=False))
    print("anims_espectro:", ", ".join(CLIPES))


if __name__ == "__main__":
    main()
