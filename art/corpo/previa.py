#!/usr/bin/python3
"""Folhas de prévia do corpo, montadas a partir do pacote GERADO (imita os controladores do jogo).
Uso: previa.py <RP gerado> <pasta de saída> <prefixo> <povo> [folhas separadas por vírgula]"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "armaduras")]
import base, kit

RP, OUT, PRE = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
FUNDO = (205, 205, 208)
NOME, povo = sys.argv[4], dict(base.povos())[sys.argv[4]]
SO = sys.argv[5].split(",") if len(sys.argv) > 5 else None
T = RP / "textures/entity/corpo"
j = lambda p: json.loads((RP / p).read_text())
tx = lambda p: Image.open(p).convert("RGBA")


def filtra(g, fora):
    g = json.loads(json.dumps(g))
    for b in g["minecraft:geometry"][0]["bones"]:
        if fora(b["name"]): b.pop("cubes", None)
    return g


def cabeca(tom_=1, rosto=0, olhos=0, tatu=1):
    im = tx(T / f"{NOME}_cabeca_{tom_}.png")
    for n in [f"{NOME}_rosto{rosto}_{tom_}"] + ([f"{NOME}_tatu{tatu}"] if tatu else []) + [f"{NOME}_olho{olhos}"]:
        im.alpha_composite(tx(T / f"{n}.png"))
    return im


def pessoa(k="m1", tom_=1, rosto=0, olhos=0, tatu=1, armadura=None, cabelo=None):
    veste = {p: armadura for p in ("elmo", "peito", "calca", "bota")} if isinstance(armadura, str) else (armadura or {})
    tem = dict(peito="peito" in veste, calca="calca" in veste, perna="calca" in veste or "bota" in veste, bota="bota" in veste)
    def fora(n):
        if n[:2] not in ("c_", "k_"): return False
        p = n.split("_")[1]; return tem[p] if n[0] == "c" else not tem[p]
    L = [(filtra(j(f"models/entity/corpo/corpo_{k}.geo.json"), fora), tx(T / f"{NOME}_{k}_{tom_}.png")),
         (filtra(j(f"models/entity/corpo/cabeca_{NOME}.geo.json"), lambda n: n == "orelhas" and "elmo" in veste), cabeca(tom_, rosto, olhos, tatu))]
    for p, i in veste.items():
        L.append((j(f"models/entity/armaduras/{i}_{p}.geo.json"), tx(RP / f"textures/entity/armaduras/{i}.png")))
    if cabelo and "elmo" not in veste:
        L.append((j(f"models/entity/cabelos/{cabelo[0]}.geo.json"), tx(RP / f"textures/entity/cabelos/{cabelo[0]}_{cabelo[1]}.png")))
    if "ear" in povo.ESCONDE_PECAS and NOME == "feerico":   # as asas vêm das peças de raça
        L.append((filtra(j("models/entity/fendas_race_parts.geo.json"), lambda n: not n.startswith("feerico_wing")), tx(RP / "textures/entity/fendas_race_parts.png")))
    return L


def vistas(pares, yaws=(0, 90, 180), alto=420, pose=None, inclina=4, vao=36, centro=16.5):
    return kit.previa(pares, vistas=yaws, alto=alto, inclina=inclina, fundo=FUNDO, pose=pose, vao=vao, centro=centro)


def rotulo(im, texto, xy=(6, 4)):
    ImageDraw.Draw(im).text(xy, texto, fill=(20, 18, 26))


def grade(celulas, col, nome):
    w, h = celulas[0].size
    S = Image.new("RGB", (w * col, h * ((len(celulas) + col - 1) // col)), FUNDO)
    for i, c in enumerate(celulas): S.paste(c, (i % col * w, i // col * h))
    if max(S.size) > 1590: S = S.resize((round(S.width * 1590 / max(S.size)), round(S.height * 1590 / max(S.size))), Image.LANCZOS)
    S.save(OUT / f"h53a_{PRE}{NOME}_{nome}.png")


ref = Image.open(base.kit.RAIZ / f"docs/concept/ref_raw/{NOME}_lineup_1.webp").convert("RGB")

quer = lambda n: SO is None or n in SO
N_R, N_P = len(povo.ROSTOS), len(povo.PELES)
alt = getattr(povo, "ALTURAS", [a for _, a in base.ALTURAS])[1]

# 1) seis corpos: frente, lado, costas
if quer("corpos"):
    C = []
    for t in "mf":
        for p in range(3):
            im = vistas(pessoa(f"{t}{p}", tom_=2)); rotulo(im, f"{'masculino' if t == 'm' else 'feminino'} {base.PORTES[p]}"); C.append(im)
    grade([C[i] for i in (0, 3, 1, 4, 2, 5)], 2, "corpos")

# 2) lineup do concept em cima, os seis corpos de frente embaixo (com cabelo)
CABELOS = dict(shadar=[("longo_solto", "prata"), ("rabo_alto", "prata"), ("curto_baguncado", "prata"), ("chanel", "prata"), ("tranca", "prata"), ("coque", "prata")],
               herdeiro=[("curto_baguncado", "castanho"), ("raspado", "preto"), ("curto_baguncado", "loiro"), ("rabo_alto", "ruivo"), ("coque", "castanho"), ("ondulado", "preto")],
               ventano=[("tranca", "castanho"), ("rabo_alto", "preto"), ("raspado", "preto"), ("tranca", "preto"), ("ondulado", "castanho"), ("coque", "prata")],
               feerico=[("curto_baguncado", "rosa"), ("curto_baguncado", "verde"), ("raspado", "lilas"), ("chanel", "lilas"), ("coque", "rosa"), ("ondulado", "verde")])[NOME]
TONS = (1, 2, 0, 3, N_P - 1, N_P - 2)
if quer("lineup"):
    F = [vistas(pessoa(f"{t}{p}", tom_=TONS[i], rosto=i % N_R, olhos=i % 5, tatu=i % 5, cabelo=CABELOS[i]), yaws=(0,), alto=520, centro=16.5 / 1) for i, (t, p) in enumerate((a, b) for a in "mf" for b in range(3))]
    linha = Image.new("RGB", (F[0].width * 6, F[0].height), FUNDO)
    for i, c in enumerate(F): linha.paste(c, (i * c.width, 0))
    alvo = ref.resize((linha.width, round(ref.height * linha.width / ref.width)), Image.LANCZOS)
    S = Image.new("RGB", (linha.width, alvo.height + linha.height), FUNDO); S.paste(alvo, (0, 0)); S.paste(linha, (0, alvo.height))
    grade([S], 1, "lineup")

# 3) todos os rostos ampliados (frente e 3/4), sem marcas, com o recorte do concept
if quer("rostos"):
    CORTE = dict(shadar=(590, 250, 1100, 420), herdeiro=(540, 190, 1180, 460), ventano=(100, 230, 1080, 450), feerico=(80, 130, 1010, 420))[NOME]
    R = []
    for i in range(N_R):
        im = vistas(pessoa("m1" if i < (N_R + 1) // 2 else "f1", tom_=(1, 2, 3, 0, 4, 2)[i] % N_P, rosto=i, olhos=i % 5, tatu=0), yaws=(0, 32), alto=400, vao=17, centro=28)
        rotulo(im, povo.ROSTOS[i][0]); R.append(im)
    col = 2 if N_R == 4 else 3
    G = Image.new("RGB", (R[0].width * col, R[0].height * ((N_R + col - 1) // col)), FUNDO)
    for i, c in enumerate(R): G.paste(c, (i % col * R[0].width, i // col * R[0].height))
    a = ref.crop(CORTE); a = a.resize((G.width, round(a.height * G.width / a.width)), Image.LANCZOS)
    S = Image.new("RGB", (G.width, a.height + G.height), FUNDO); S.paste(a, (0, 0)); S.paste(G, (0, a.height)); grade([S], 1, "rostos")

# 4) olhos, marcas e peles
if quer("opcoes"):
    O = []
    for i in range(5):
        im = vistas(pessoa("m1", olhos=i, tatu=0), yaws=(0,), alto=300, vao=12, centro=28); rotulo(im, povo.OLHOS[i][0]); O.append(im)
    for i in range(5):
        im = vistas(pessoa("m1", tatu=i, rosto=1 if NOME == "shadar" else 0), yaws=(0,), alto=300, vao=12, centro=28); rotulo(im, povo.TATUAGENS[i - 1][0] if i else "Nenhuma"); O.append(im)
    for i in range(N_P):
        im = vistas(pessoa("f1", tom_=i, rosto=N_R - 1, tatu=2), yaws=(0,), alto=300, vao=24, centro=24); rotulo(im, povo.PELES[i][0]); O.append(im)
    grade(O, max(5, N_P), "opcoes")

# 5) com armadura de couro
if quer("couro"):
    A = []
    for k in ("m0", "f0", "m1", "f1", "m2", "f2"):
        im = vistas(pessoa(k, armadura="couro", cabelo=CABELOS[0]), yaws=(28, 0, 90, 180), alto=360); rotulo(im, f"{k} couro"); A.append(im)
    grade(A, 2, "couro")

# 6) cabelo, parado e andando
andar = {"rightLeg": [35, 0, 0], "leftLeg": [-35, 0, 0], "rightArm": [-35, 0, 0], "leftArm": [35, 0, 0]}
if quer("cabelo"):
    A = []
    for i, k in enumerate(("m0", "m1", "m2", "f0", "f1", "f2")):
        im = vistas(pessoa(k, tom_=TONS[i], rosto=i % N_R, cabelo=CABELOS[i]), yaws=(0, 32, 90, 208), alto=380, pose=andar if i % 2 else None, vao=36)
        rotulo(im, f"{k} {CABELOS[i][0]}"); A.append(im)
    grade(A, 2, "cabelo")
print("folhas em", OUT)
