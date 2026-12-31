"""O comum aos construtores dos clipes `tt_<arma>` (0.16.13): clipe provisório e corpo parado em 1ª pessoa.
Cada equipe pode reescrever o seu build_player_tiro_<equipe>.py à vontade, mantendo `DURA` e `primeira_pessoa(anims)`."""
import json


def primeira_pessoa(anims, nomes):
    """em 1ª pessoa o corpo não mexe (o arco e o cano ficam na tela): quem faz o gesto é o attachable (art/armas/tiro_fp.py)"""
    fp = lambda v: [f"v.is_first_person ? 0.0 : ({x})" if x not in (0, 0.0) else 0.0 for x in v]
    for n in nomes:
        for canais in anims[f"animation.fendas.{n}"]["bones"].values():
            for c, q in canais.items():
                canais[c] = fp(q) if isinstance(q, list) else {t: ({k: fp(x) if k in ("pre", "post") else x for k, x in v.items()} if isinstance(v, dict) else fp(v)) for t, v in q.items()}


def provisorio(arquivo, DURA, familia):
    """um gesto curto por arma, saindo da mira e voltando a ela. `familia`: clipe -> "ar" (arco), "g" (longa) ou "p" (curta)"""
    import build_player_artes as art
    import build_player_distancia as dst
    import build_player_machado as mac
    from build_player_machado import bp
    D = dst.D
    pe = ([22, 0, 6], [-26, 0, -6])
    GESTO = {
        "ar": ([-10, -62, 0], -22, (.12, .12, .98), ((.04, 1, -.08), (0, .08, 1)), (.2, .1, .97), *pe, 1.0, 0),
        "g": ([-12, 40, 0], 12, (-.08, .06, .99), ((-.05, .3, .95), D), (.34, .06, .94), *pe, 1.2, 0),
        "p": ([-10, -14, 0], -4, (.1, .4, .91), ((.04, .93, .36), D), (-.4, -.88, 0), *pe, 1.0, 0),
    }
    bp.denso = lambda quadros, osso, L: quadros
    base = json.load(open(bp.W + "/art/blockbench/player_anims_machado.bbmodel"))
    bp.BB = bp.W + f"/art/blockbench/player_anims_{arquivo}.bbmodel"
    open(bp.BB, "w").write(json.dumps({**base, "name": f"player_anims_{arquivo}", "animations": []}))
    for nome, L in DURA.items():
        pf = familia[nome]
        bp.GUARD = {**mac.pose(dst.POSTURAS[pf]["mira"]), **art.ZERO}
        bp.NAMES = (nome,)
        bp.write({nome: (L, "once", bp.build([(0.0, "guard"), (round(L * .3, 2), *GESTO[pf]), (round(L * .65, 2), *GESTO[pf]), (L, "guard")]))})
        print(nome, L)
