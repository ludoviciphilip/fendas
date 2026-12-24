#!/usr/bin/python3
"""Folhas de prévia do corpo, montadas a partir do pacote GERADO (imita os controladores do jogo).
Uso: previa.py <RP gerado> <pasta de saída> <prefixo>"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "armaduras")]
import base, kit

RP, OUT, PRE = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
FUNDO = (205, 205, 208)
povo = dict(base.povos())["shadar"]
T = RP / "textures/entity/corpo"
j = lambda p: json.loads((RP / p).read_text())
tx = lambda p: Image.open(p).convert("RGBA")


def filtra(g, fora):
    g = json.loads(json.dumps(g))
    for b in g["minecraft:geometry"][0]["bones"]:
        if fora(b["name"]): b.pop("cubes", None)
    return g


def cabeca(tom_=1, rosto=0, olhos=0, tatu=1):
    im = tx(T / f"shadar_cabeca_{tom_}.png")
    for n in [f"shadar_rosto{rosto}_{tom_}"] + ([f"shadar_tatu{tatu}"] if tatu else []) + [f"shadar_olho{olhos}"]:
        im.alpha_composite(tx(T / f"{n}.png"))
    return im


def pessoa(k="m1", tom_=1, rosto=0, olhos=0, tatu=1, armadura=None, cabelo=None):
    veste = {p: armadura for p in ("elmo", "peito", "calca", "bota")} if isinstance(armadura, str) else (armadura or {})
    tem = dict(peito="peito" in veste, calca="calca" in veste, perna="calca" in veste or "bota" in veste, bota="bota" in veste)
    def fora(n):
        if n[:2] not in ("c_", "k_"): return False
        p = n.split("_")[1]; return tem[p] if n[0] == "c" else not tem[p]
    L = [(filtra(j(f"models/entity/corpo/corpo_{k}.geo.json"), fora), tx(T / f"shadar_{k}_{tom_}.png")),
         (filtra(j("models/entity/corpo/cabeca_shadar.geo.json"), lambda n: n == "orelhas" and "elmo" in veste), cabeca(tom_, rosto, olhos, tatu))]
    for p, i in veste.items():
        L.append((j(f"models/entity/armaduras/{i}_{p}.geo.json"), tx(RP / f"textures/entity/armaduras/{i}.png")))
    if cabelo and "elmo" not in veste:
        L.append((j(f"models/entity/cabelos/{cabelo[0]}.geo.json"), tx(RP / f"textures/entity/cabelos/{cabelo[0]}_{cabelo[1]}.png")))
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
    S.save(OUT / f"h52a_{PRE}_{nome}.png")


ref = Image.open(base.kit.RAIZ / "docs/concept/ref_raw/shadar_lineup_1.webp").convert("RGB")

# 1) seis corpos: frente, lado, costas
C = []
for t in "mf":
    for p in range(3):
        im = vistas(pessoa(f"{t}{p}", cabelo=("longo_solto", "prata") if False else None))
        im = im.crop((60, 0, im.width - 60, im.height)) if False else im
        rotulo(im, f"{'masculino' if t == 'm' else 'feminino'} {base.PORTES[p]}"); C.append(im)
grade([C[i] for i in (0, 3, 1, 4, 2, 5)], 2, "corpos")

# 2) só a frente, lado a lado com o lineup
F = [vistas(pessoa(f"{t}{p}", tom_=(1, 2, 0, 3, 1, 2)[i], rosto=i % 4, tatu=(1, 3, 1, 1, 2, 4)[i]), yaws=(0,), alto=520) for i, (t, p) in enumerate((a, b) for a in "mf" for b in range(3))]
linha = Image.new("RGB", (F[0].width * 6, F[0].height), FUNDO)
for i, c in enumerate(F): linha.paste(c, (i * c.width, 0))
alvo = ref.resize((linha.width, round(ref.height * linha.width / ref.width)), Image.LANCZOS)
S = Image.new("RGB", (linha.width, alvo.height + linha.height), FUNDO); S.paste(alvo, (0, 0)); S.paste(linha, (0, alvo.height))
grade([S], 1, "lineup")

# 3) quatro rostos ampliados (3/4 e frente) com o recorte do concept
R = []
for i in range(4):
    im = vistas(pessoa("m1" if i < 3 else "f1", rosto=i, tatu=1 if i == 0 else 0), yaws=(0, 32), alto=420, vao=19, centro=27.8)
    rotulo(im, povo.ROSTOS[i][0]); R.append(im)
a = ref.crop((590, 270, 735, 400)).resize((R[0].width // 2, round(130 * R[0].width // 2 / 145)), Image.LANCZOS)
b = ref.crop((860, 290, 1010, 420)).resize((R[0].width // 2, round(130 * R[0].width // 2 / 150)), Image.LANCZOS)
cel = Image.new("RGB", R[0].size, FUNDO); cel.paste(a, (0, 60)); cel.paste(b, (cel.width // 2, 60)); rotulo(cel, "concept")
cel2 = vistas(pessoa("m1", rosto=0, cabelo=("longo_solto", "prata")), yaws=(0, 32), alto=420, vao=19, centro=27.8); rotulo(cel2, "com cabelo prata")
grade([cel, R[0], R[1], R[2], R[3], cel2], 3, "rostos")

# 4) olhos, tatuagens e peles
O = []
for i in range(5):
    im = vistas(pessoa("m1", tom_=1, olhos=i, tatu=0), yaws=(0,), alto=300, vao=12, centro=28); rotulo(im, povo.OLHOS[i][0]); O.append(im)
for i in range(5):
    im = vistas(pessoa("m1", tom_=1, tatu=i), yaws=(0,), alto=300, vao=12, centro=28); rotulo(im, povo.TATUAGENS[i - 1][0] if i else "Nenhuma"); O.append(im)
for i in range(5):
    im = vistas(pessoa("f1", tom_=i, rosto=3, tatu=2), yaws=(0,), alto=300, vao=12, centro=28); rotulo(im, povo.PELES[i][0]); O.append(im)
grade(O, 5, "opcoes")

# 5) com armadura de couro e de ferro
A = []
for k in ("m0", "m2", "f0", "f2"):
    for arm in ("couro", "ferro"):
        im = vistas(pessoa(k, armadura=arm), yaws=(28, 0, 90, 180), alto=360); rotulo(im, f"{k} {arm}"); A.append(im)
grade(A, 2, "armaduras")
# só peito e calça: os pontos de emenda
A = []
for k in ("m2", "f2"):
    for arm, peca in (("ferro", ("peito",)), ("ferro", ("calca",)), ("couro", ("bota",))):
        im = vistas(pessoa(k, armadura={p: arm for p in peca}), yaws=(28, 180), alto=360); rotulo(im, f"{k} {arm} {peca[0]}"); A.append(im)
grade(A, 3, "pecas")

# 6) cabelo e andando
andar = {"rightLeg": [35, 0, 0], "leftLeg": [-35, 0, 0], "rightArm": [-35, 0, 0], "leftArm": [35, 0, 0]}
A = []
for k, cab, arm in (("m0", ("longo_solto", "prata"), None), ("f1", ("tranca", "prata"), None), ("m2", None, None), ("f0", ("chanel", "noite"), None),
                    ("m1", None, "ferro"), ("f2", ("rabo_alto", "prata"), {"peito": "couro", "calca": "couro", "bota": "couro"})):
    im = vistas(pessoa(k, armadura=arm, cabelo=cab), yaws=(28, 90, 208), alto=420, pose=andar); rotulo(im, f"{k} andando"); A.append(im)
grade(A, 3, "andando")
print("folhas em", OUT)
