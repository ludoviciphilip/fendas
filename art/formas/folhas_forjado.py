#!/usr/bin/python3
"""Folhas das formas do Forjado e da couraça: folhas_forjado.py <pasta> <RP gerado> [nomes...]. Gera h55c_<nome>[_clipes|_1a].png.
O corpo Forjado e a armadura de ferro vêm do jogo, com o braço direito retirado nas formas 6 e 7 (como na animação sem_braco)."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw
import base
from base import previa, em, soma
from previa import pronto, jogador, junta

OUT, RP = Path(sys.argv[1]), Path(sys.argv[2])
FP = ("fp_r", "fp_l", "fp_n")
VISTAS = (0, 90, 180, 32)


def filtra(par, fica):
    g, tex = par
    g = json.loads(json.dumps(g))
    for b in g["minecraft:geometry"][0]["bones"]:
        if not fica(b["name"]): b.pop("cubes", None)
    return (g, tex)


def forjado():
    j = lambda p: json.loads((RP / p).read_text()); t = RP / "textures/entity/corpo"
    tx = lambda n: Image.open(t / n).convert("RGBA")
    cab = next(p for p in ("models/entity/corpo/cabeca_forjado0.geo.json", "models/entity/corpo/cabeca_forjado.geo.json") if (RP / p).exists())
    pele = next(n for n in ("forjado_m1_1.png", "forjado_m_1.png") if (t / n).exists())
    L = [(j("models/entity/corpo/corpo_forjado_m1.geo.json"), tx(pele)), (j(cab), tx("forjado_rosto0_1.png")),
         (j("models/entity/corpo/camada_forjado_m1.geo.json"), tx("forjado_luz0_1.png"))]
    fora = lambda n: not n.startswith("k_")   # sem armadura: as caixas `c_` aparecem, as `k_` não
    return [filtra(q, fora) for q in L]


def gente(quem, sem_braco):
    pares = jogador() if quem == "steve" else jogador("ferro") if quem == "ferro" else forjado()
    return [filtra(q, lambda n: "rightArm" not in n) for q in pares] if sem_braco else pares


def tira(celulas, tempos):
    S = Image.new("RGB", (sum(i.width for i in celulas), celulas[0].height)); x = 0
    for i, t in zip(celulas, tempos):
        S.paste(i, (x, 0)); ImageDraw.Draw(S).text((x + 3, 3), t if isinstance(t, str) else f"{t:.2f}", fill=(20, 20, 20)); x += i.width
    return S


def forma(nome):
    A, m, par, info = pronto(nome)
    C = m.clipes()
    print(nome, "cubos:", len(A.cubos), "textura:", info)
    corpo = filtra(par, lambda n: n not in FP and not (nome == "desmontado" and n.startswith("d_pedra")))
    mao = filtra(par, lambda n: n in FP)
    laco = soma(*(em(c, 0) for c in C["laco"].values())) if C["laco"] else {}
    braco = nome in ("martelo", "canhao")
    vao = dict(martelo=42, canhao=42, fortaleza=36, desmontado=38)[nome]
    linhas = [("sozinho: frente / lado / costas / 3-4", previa([corpo], vistas=VISTAS, vao=36, centro=16, alto=360, larg=390, pose=laco))]
    if braco:
        for q, rot in (("steve", "Steve"), ("forjado", "corpo Forjado"), ("ferro", "armadura de ferro")):
            linhas.append((rot, previa([*gente(q, True), corpo], vistas=VISTAS, vao=vao, centro=17, alto=360, larg=390, pose=laco)))
    else:
        linhas.append(("escala: Steve / corpo Forjado / forma", tira([previa(gente("steve", False), vistas=(32,), vao=38, centro=17, alto=360),
                       previa(gente("forjado", False), vistas=(32,), vao=38, centro=17, alto=360), previa([corpo], vistas=(32,), vao=38, centro=17, alto=360, pose=laco)], ["", "", ""])))
    junta(linhas, OUT / f"h55c_{nome}.png")

    def quadros(clip, tempos, pares, yaw, **kw):
        k = dict(vao=vao * 1.15, centro=17, alto=250, larg=250); k.update(kw)
        return tira([previa(pares, vistas=(yaw,), pose=soma(laco, em(clip, t)), **k) for t in tempos], tempos)

    G = C["golpe"]; linhas = []
    if nome == "martelo":
        for n, c in G.items():
            L = c["animation_length"]; ts = [0, .18, .24, m.IMPACTO, .40, L - .12]
            linhas.append((f"{n}: lado (impacto {m.IMPACTO}s)", quadros(c, ts, [*gente("ferro", True), corpo], 70)))
            linhas.append((f"{n}: frente", quadros(c, ts, [*gente("forjado", True), corpo], 12)))
    if nome == "canhao":
        for yaw in (75, 20):
            linhas.append(("carga", quadros(G["carga"], [0, .25, .5, .9, 1.25, 1.5], [*gente("ferro" if yaw > 40 else "forjado", True), corpo], yaw)))
            linhas.append(("disparo (coice)", quadros(G["disparo"], [0, .05, .08, .18, .3, .45], [*gente("ferro" if yaw > 40 else "forjado", True), corpo], yaw)))
    if nome == "fortaleza":
        for yaw in (32, 90):
            linhas.append(("entra", quadros(G["entra"], [0, .12, .24, .31, .40, .55], [corpo], yaw, vao=44, centro=18)))
            linhas.append(("sai", quadros(G["sai"], [0, .1, .2, .3, .4, .5], [corpo], yaw, vao=44, centro=18)))
        linhas.append(("ergue (no jogador que reaparece)", quadros(G["ergue"], [0, .1, .2, .25, .3, .4], gente("steve", False), 70)))
    if nome == "desmontado":
        c = G["cai"]; todo = filtra(par, lambda n: n not in FP)
        for ts in ([0, .15, .25, .35, .5, 1.1], [1.6, 2.19, 2.4, 2.7, 2.9, 3.04], [3.15, 3.3, 3.45, 3.62, 3.8, 4.0]):
            linhas.append(("cai / pulsa / remonta", quadros(c, ts, [todo], 32)))
        linhas.append(("o monte: frente / lado / costas / cima-3-4", previa([todo], vistas=VISTAS, vao=30, centro=8, alto=320, pose=em(c, 1.1), inclina=22)))
    junta(linhas, OUT / f"h55c_{nome}_clipes.png")

    if braco:
        linhas = []
        for n, c in G.items():
            L = c["animation_length"]
            ts = [0, .18, .24, m.IMPACTO, .42] if nome == "martelo" else [0, .25, .9, 1.5] if n == "carga" else [0, .08, .22, .45]
            linhas.append((f"{n} (1a pessoa)", quadros(c, ts, [mao], 0, primeira=True, alto=216, larg=None, vao=46, centro=19.5)))
        junta(linhas, OUT / f"h55c_{nome}_1a.png")


def couraca(_):
    A, m, par, info = pronto("couraca")
    print("couraca cubos:", len(A.cubos), "textura:", info)
    linhas = []
    for q, rot in (("steve", "Steve"), ("ferro", "armadura de ferro"), ("forjado", "corpo do Fendas (caixas do Forjado, só p/ volume)")):
        linhas.append((rot, previa([*gente(q, False), par], vistas=VISTAS, vao=44, centro=20, alto=390)))
    anda = {"rightLeg": [35, 0, 0], "leftLeg": [-35, 0, 0], "rightArm": [-35, 0, 0], "leftArm": [35, 0, 0]}
    c = m.clipes()["golpe"]["investida"]
    cel = [previa([*gente("ferro", False), par], vistas=(60,), vao=46, centro=20, alto=300, pose=anda),
           previa([*gente("steve", False), par], vistas=(90,), vao=46, centro=20, alto=300, pose=em(c, .25)),
           previa([*gente("ferro", False), par], vistas=(32,), vao=46, centro=20, alto=300, pose={"rightArm": [-100, 0, 0]}),
           previa([par], vistas=(215,), vao=40, centro=22, alto=300)]
    linhas.append(("andando / investida / golpe / só a forma por trás", tira(cel, ["", "", "", ""])))
    junta(linhas, OUT / "h55c_couraca.png")


for n in sys.argv[3:] or ("martelo", "canhao", "fortaleza", "desmontado", "couraca"):
    (couraca if n == "couraca" else forma)(n)
