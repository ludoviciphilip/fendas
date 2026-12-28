#!/usr/bin/python3
"""Prova, sem o jogo, que o artefato da mão secundária em 1ª pessoa não depende do esqueleto do jogador e fica na tela.
confere_artefato.py [RP]

Falha se algum osso do modelo da secundária voltar a ter nome ou pai do jogador, se ele sair de uma tela 16:9 (parado, girando
e flutuando), se um clipe do jogador o mexer, ou se aparecer numa forma de corpo inteiro. Sai com código 1 se algo falhar."""
import json, re, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from confere_1a_pessoa import Jogo, W, H
from gen_artefatos import DESVIO

# quanto a mão ainda desce (olhando para cima ou girando a câmera) e sobe (olhando para baixo), medido no vídeo de 27/12
DESCE, SOBE = .09, .12

ELEMENTOS = ("fogo", "gelo", "raio", "sombra", "arcano", "tempo", "maldicao", "musica", "vida", "destino", "almas", "mascara")
# altura do corpo do Fendas (scripts.scale: povo e altura) sobre os 0,9375 da calibração; corpo 0 vale 1. Não se sabe se a escala
# vale em 1ª pessoa, então o artefato tem de caber na tela nos dois casos
ESCALAS = (.88, .92, .94, .96, 1.0, 1.06)
CLIPES = (None, "hold_f_guard", "channel", "roar")   # os que mais arrastavam o braço esquerdo


def inteiras():
    return tuple(int(x) for x in re.search(r"^INTEIRAS = \(([^)]*)\)", (AQUI / "gen_formas.py").read_text(), re.M)[1].split(","))


def pontos(jogo, d, clipe=None, t=0.0, forma=0, escala=1.0):
    v = {"context.item_slot": "off_hand", "query.life_time": t, "variable.fendas_art_a": 1.0, "variable.fendas_art_forma": float(forma)}
    polys = jogo.cena(d, clipe, min(t, 0.4) if clipe else t, extra=v, comeco="art_e_", escala=escala)
    polys = [(z, [(x, y + DESVIO * H) for x, y in p], c) for z, p, c in polys]   # onde o cliente desenha de verdade
    # escala 0 junta os vértices num ponto: não é desenho
    return [q for _, p, _ in polys if max(x for x, _ in p) - min(x for x, _ in p) > .01 or max(y for _, y in p) - min(y for _, y in p) > .01 for q in p]


def confere(jogo):
    falhas = []
    for el in ELEMENTOS:
        nome = f"artefato_{el}"
        d = json.loads((jogo.rp / f"attachables/{nome}.json").read_text())["minecraft:attachable"]["description"]
        ossos = {b["name"]: b for b in jogo.geos[d["geometry"]["default"]]["bones"]}
        meus = [n for n, b in ossos.items() if n.startswith("art_e_") and b.get("cubes")]
        if not meus: falhas.append(f"{nome}: sem caixas na mão secundária"); continue
        ruins = set()
        for n in meus:
            while n:
                if n.lower() in jogo.esqueleto: ruins.add(n)
                pai = ossos[n].get("parent")
                if pai and pai not in ossos: ruins.add(pai); break
                n = pai
        if ruins: falhas.append(f"{nome}: a secundária voltou a depender do jogador: {', '.join(sorted(ruins))}"); continue
        parado = None
        for k in range(53):   # 13 s: uma volta inteira do modelo, com a flutuação
            p = pontos(jogo, d, t=k / 4)
            if not p: falhas.append(f"{nome}: nada desenhado em 1ª pessoa (t={k / 4})"); break
            parado = parado or p
            x, y = [a for a, _ in p], [b for _, b in p]
            if min(x) < 0 or max(x) > W or min(y) - SOBE * H < 0 or max(y) + DESCE * H > H:
                falhas.append(f"{nome}: fora da tela 16:9 em t={k / 4}: x {min(x) / W:.2f}..{max(x) / W:.2f}, y {min(y) / H:.2f}..{max(y) / H:.2f}"); break
        for escala in ESCALAS:
            p = pontos(jogo, d, t=0.4, escala=escala)
            if not p or min(x for x, _ in p) < 0 or max(x for x, _ in p) > W or min(y for _, y in p) < 0 or max(y for _, y in p) > H:
                falhas.append(f"{nome}: fora da tela com o corpo na escala {escala}")
        for c in CLIPES[1:]:
            if parado and f"animation.fendas.{c}" in jogo.anims and pontos(jogo, d, c, t=0.4) != pontos(jogo, d, t=0.4):
                falhas.append(f"{nome}: o clipe {c} do jogador mexe o artefato")
        for forma in range(10):
            visto = bool(pontos(jogo, d, forma=forma))
            if visto == (forma in inteiras()): falhas.append(f"{nome}: na forma {forma} {'aparece' if visto else 'some'}")
    return falhas


if __name__ == "__main__":
    jogo = Jogo(sys.argv[1] if len(sys.argv) > 1 else AQUI.parent / "RP")
    falhas = confere(jogo)
    for f in falhas: print("FALHA", f)
    print(f"artefato em 1ª pessoa: {len(ELEMENTOS)} conferidos, {len(falhas)} falhas")
    sys.exit(1 if falhas else 0)
