"""0.16.7: clipes de corpo dos escudos -> art/blockbench/player_anims_escudo.bbmodel.
esc_ergue (levanta), hold_esc (segura em laço, mão direita livre), esc_segura (pancada defendida), esc_parry (batida para fora) e
esc_quebra (guarda quebrada). Cada pose diz o braço esquerdo, o tronco, onde fica o punho e para onde a frente do escudo olha;
o giro e o recuo de leftItem saem da conta (o escudo é filho de leftItem).
Rodar: /usr/bin/python3 art/blockbench/build_player_escudo.py  e depois o build.
Em 1ª pessoa o corpo não mexe: quem faz o gesto é o attachable (gen_escudos.py), senão o clipe arrasta o escudo para fora da tela."""
import json, math, sys, uuid
from pathlib import Path
import numpy as np

W = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(W / "addon/scripts"))
from anim_eval import rot_matrix

BB = W / "art/blockbench/player_anims_escudo.bbmodel"
NOMES = ("esc_ergue", "hold_esc", "esc_segura", "esc_parry", "esc_quebra")
R = lambda r: rot_matrix(-r[0], r[1], -r[2])     # sentido dos giros do arquivo no jogo
P_BODY, P_BRACO, P_ITEM = np.array([0, 24., 0]), np.array([5., 22, 0]), np.array([6., 15, 1])
PEGA = np.array([6., 13.5, 0])                   # punho, no espaço do leftItem (o mesmo de gen_escudos.py)
REPOUSO_Y = -90.0                                # o escudo, sem clipe, olha para fora (osso esc do attachable)
SEGURA = 18.0                                    # o jogo abaixa 18° o braço que segura item: o clipe desconta


def euler(M):
    """o inverso de R"""
    ry = math.asin(max(-1.0, min(1.0, -M[2, 0])))
    rx, rz = math.atan2(M[2, 1], M[2, 2]), math.atan2(M[1, 0], M[0, 0])
    return [-math.degrees(rx), math.degrees(ry), -math.degrees(rz)]


def pose(braco, tronco, punho, olha=(0, 0, 0), cabeca=None, perna=None, passo=0.0):
    Mb, Ma = R(tronco), R(braco)
    Ml = (Mb @ Ma).T @ R(olha) @ R((0, REPOUSO_Y, 0)).T
    d = Ma.T @ (Mb.T @ (np.array(punho, float) - P_BODY) + P_BODY - P_BRACO) + P_BRACO - P_ITEM - Ml @ (PEGA - P_ITEM)
    p = {("leftArm", "rotation"): [braco[0] + SEGURA, braco[1], braco[2]], ("leftItem", "rotation"): euler(Ml),
         ("leftItem", "position"): list(d), ("body", "rotation"): list(tronco),
         ("head", "rotation"): list(cabeca or (-.5 * tronco[0], -.85 * tronco[1], 0)),
         ("rightLeg", "rotation"): [perna or 0, 0, 0], ("root", "position"): [0, 0, passo]}
    return {k: [round(float(v), 2) + 0.0 for v in q] for k, q in p.items()}


CHAVES = [("leftArm", "rotation"), ("leftItem", "rotation"), ("leftItem", "position"), ("body", "rotation"), ("head", "rotation"), ("rightLeg", "rotation"), ("root", "position")]
NEUTRO = {k: [0.0, 0.0, 0.0] for k in CHAVES}
# (braço efetivo, tronco, punho no mundo, para onde a frente olha)
# o braço estica pouco (47°) e o escudo fica 2,5 px à frente: assim a manopla e as placas da armadura param nas costas dele
GUARDA = pose((-47, 22, 0), (2, 13, 0), (2.5, 16.5, -8.5))


def poses():
    G = GUARDA
    respira = {**G, ("leftArm", "rotation"): [G[("leftArm", "rotation")][0] + 1.2, *G[("leftArm", "rotation")][1:]]}
    passa = pose((-58, 25, 0), (-1, 17, 0), (2.0, 17.6, -9.3))
    pancada = pose((-38, 26, 0), (-5, 7, 0), (2.6, 16.2, -8.5), (-5, 0, 0), (8, -4, 0), 8, .8)
    arma_ = pose((-40, 34, 0), (4, 24, 0), (.8, 16.0, -7.1), (0, 18, 0))
    bate = pose((-74, -20, 0), (-3, -16, 0), (7.5, 18.0, -11.5), (-6, -42, -10), (0, 12, 0), None, -.8)
    voa = pose((-112, -48, -14), (-15, -22, 0), (11.5, 21.0, -3.5), (-34, -62, 24), (-16, 16, 0), 20, 1.8)
    voa2 = pose((-102, -52, -18), (-11, -19, 0), (12.0, 19.5, -2.5), (-30, -68, 30), (-6, 14, 6), 18, 1.6)
    cai = pose((-28, -24, -8), (11, -8, 0), (10.5, 12.0, -2.5), (20, -40, 16), (18, 4, 0), 8, .7)
    return {  # nome: (duração, laço, [(t, pose)])
        "esc_ergue": (.25, "once", [(0, NEUTRO), (.15, passa), (.25, G)]),
        "hold_esc": (2.0, "loop", [(0, G), (1.0, respira), (2.0, G)]),
        "esc_segura": (.35, "once", [(0, G), (.06, pancada), (.14, pancada), (.35, G)]),
        "esc_parry": (.5, "once", [(0, G), (.08, arma_), (.16, bate), (.28, bate), (.5, G)]),
        "esc_quebra": (1.1, "once", [(0, G), (.1, voa), (.45, voa2), (.75, cai), (1.1, NEUTRO)]),
    }


def clipes():
    """os clipes no formato do jogo (3ª pessoa); gen_player_anims.py os usa como base e bb_player_anims.py troca pelos do .bbmodel"""
    out = {}
    for nome, (L, laco, ks) in poses().items():
        ossos = {}
        for o, canal in CHAVES:
            if any(any(p[(o, canal)]) for _, p in ks):
                ossos.setdefault(o, {})[canal] = {f"{t:.2f}": p[(o, canal)] for t, p in ks}
        out[nome] = {"animation_length": L, "bones": ossos, **({"loop": True} if laco == "loop" else {})}
    return out


def primeira_pessoa(anims):
    """corpo parado em 1ª pessoa (depois do bb_player_anims; assa_formulas.py transforma em quadros simples no fim)"""
    fp = lambda v: [f"v.is_first_person ? 0.0 : ({x})" if x not in (0, 0.0) else 0.0 for x in v]
    for n in NOMES:
        for canais in anims[f"animation.fendas.{n}"]["bones"].values():
            for c, q in canais.items():
                canais[c] = fp(q) if isinstance(q, list) else {t: {k: fp(x) if k in ("pre", "post") else x for k, x in v.items()} if isinstance(v, dict) else fp(v) for t, v in q.items()}


def grava():
    d = json.loads((W / "art/blockbench/player_anims_espada.bbmodel").read_text())     # o mesmo esqueleto
    grupos = {g["name"]: g["uuid"] for g in d["groups"]}
    d["animations"] = []
    for nome, a in clipes().items():
        an = {}
        for osso, canais in a["bones"].items():
            for canal, q in canais.items():
                for i, (t, v) in enumerate(q.items()):
                    an.setdefault(grupos[osso], {"name": osso, "type": "bone", "keyframes": []})["keyframes"].append(
                        {"channel": canal, "data_points": [{e: str(float(x)) for e, x in zip("xyz", v)}],
                         "uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{nome}/{osso}/{canal}/{i}")), "time": float(t), "interpolation": "linear", "color": -1})
        d["animations"].append({"uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, nome)), "name": nome, "loop": "loop" if a.get("loop") else "once",
                                "length": a["animation_length"], "snapping": 100, "override": False, "selected": False,
                                "anim_time_update": "", "blend_weight": "", "start_delay": "", "loop_delay": "", "animators": an})
    BB.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    grava()
    for n, a in clipes().items(): print(n, a["animation_length"], sorted(a["bones"]))
    print("guarda:", {f"{o}.{c}": v for (o, c), v in GUARDA.items()})
