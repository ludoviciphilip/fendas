"""Gesto em 1ª pessoa das técnicas de tiro (0.16.13). Acrescenta a cada um dos 12 attachables um relógio `v.tt_t`, em segundos
desde que o dono fez `gesto()` (classes/tiro_util.ts: `fendas:act` = tt_<arma>), e a animação `animation.fendas_tec.<arma>`.
Cada equipe escreve a sua em tiro_fp_<equipe>.py: GESTOS[arma] = f(G, t) -> ossos. `G` são os nomes do gen_armas.py
(G["na_mao"] leva um deslocamento pensado na tela para o osso `mao`; `arma` gira a peça). Só vale em 1ª pessoa."""
import json

import vapor_jogo

EQUIPES = ("cordas", "polvora", "vapor")


def provisorio(dura):
    """a arma desce e recua um pouco e volta: só para se ver que o sinal chegou"""
    def faz(G, t):
        k = f"math.sin(math.clamp({t} / {dura}, 0.0, 1.0) * 180.0)"
        return {"mao": {"position": G["na_mao"]([(k, (0.0, -1.2, -1.6), None)])}, "arma": {"rotation": [f"{k} * -8.0", 0, 0]}}
    return faz


def aplica(G):
    RP, ACT, anims = G["RP"], vapor_jogo.atos(), {}
    for equipe in EQUIPES:
        for nome, faz in __import__(f"tiro_fp_{equipe}").GESTOS.items():
            ap = RP / f"attachables/{nome}.json"
            a = json.loads(ap.read_text())
            d = a["minecraft:attachable"]["description"]
            s, i, dono = d["scripts"], ACT[f"tt_{nome}"], "c.owning_entity -> q."
            s["initialize"] = s.get("initialize", []) + ["v.tt_a_ant = -1.0;", "v.tt_b_ant = -1.0;", "v.tt_t = 99.0;"]
            s["pre_animation"] = s.get("pre_animation", []) + [
                f"v.tt_a = {dono}property('fendas:act');", f"v.tt_b = {dono}property('fendas:act_n');",
                f"v.tt_novo = (v.tt_a_ant >= 0.0 && v.tt_a == {i} && (v.tt_a != v.tt_a_ant || v.tt_b != v.tt_b_ant)) ? 1.0 : 0.0;",
                "v.tt_a_ant = v.tt_a;", "v.tt_b_ant = v.tt_b;",
                f"v.tt_t = v.tt_novo > 0.5 ? 0.0 : ((v.tt_a == {i}) ? v.tt_t + math.min(query.delta_time, 0.05) : 99.0);"]
            s["animate"] = s["animate"] + [{"tecnica": "context.is_first_person == 1.0 && v.tt_t < 90.0"}]
            d["animations"]["tecnica"] = f"animation.fendas_tec.{nome}"
            anims[f"animation.fendas_tec.{nome}"] = {"loop": True, "bones": faz(G, "v.tt_t")}
            G["grava"](ap, a)
    G["grava"](RP / "animations/fendas_tec.animation.json", {"format_version": "1.8.0", "animations": anims})


def liga(G):
    antes = G["main"]

    def main():
        antes()
        aplica(G)
    G["main"] = main
