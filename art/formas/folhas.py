"""O que vai em cada folha de prévia (ver previa.py)."""
from base import previa, em, soma
from previa import pronto, jogador, junta

VISTAS = (0, 90, 180, 32)


def _quadros(par, clip, tempos, base_pose=None, **kw):
    ims = [previa([par], vistas=(kw.get("yaw", 40),), pose=soma(base_pose or {}, em(clip, t)), **{k: v for k, v in kw.items() if k != "yaw"}) for t in tempos]
    from PIL import Image, ImageDraw
    S = Image.new("RGB", (sum(i.width for i in ims), ims[0].height))
    x = 0
    for i, t in zip(ims, tempos):
        S.paste(i, (x, 0)); ImageDraw.Draw(S).text((x + 3, 3), f"{t:.2f}", fill=(20, 20, 20)); x += i.width
    return S


def _fera(pasta, nome, vao, centro):
    A, m, par, info = pronto(nome)
    C = m.clipes()
    print(nome, "cubos:", len(A.cubos), "textura", info)
    some = {o: [0, 0, 0, 0, 0, 0, 0, 0, 0] for o in ("fp_r", "fp_l")}   # fora da 1ª pessoa não aparecem
    junta([("frente / lado / costas / 3-4", previa([par], vistas=VISTAS, vao=vao, centro=centro, alto=520, pose=some))], pasta / f"h53c_{nome}.png")
    linhas = []
    kw = dict(alto=230, larg=220, vao=vao * 1.18, centro=centro)
    e = C["estado"]
    for r, c in (("parado", e["parado"]), ("andar", e["andar"]), ("correr", e["correr"])):
        L = c["animation_length"]
        linhas.append((r, _quadros(par, c, [L * i / 6 for i in range(6)], some, yaw=68, **kw)))
    linhas.append(("ar (pular/cair)", _quadros(par, e["ar"], [0], some, yaw=68, **kw)))
    for r, c in C["golpe"].items():
        L = c["animation_length"]
        ts = [0, .06, .12, .15, .34, L * .85] if r.startswith("golpe") else [0, .05, .15, .34, .52, .66] if r == "bote" else [0, .16, .34, .62, .9, 1.1]
        linhas.append((r, _quadros(par, c, ts, some, yaw=40 if r != "bote" else 75, **kw)))
    junta(linhas, pasta / f"h53c_{nome}_clipes.png")
    l1 = []
    for r in ("golpe1", "golpe2", "golpe3", "bote", "rugido"):
        c = C["golpe"][r]
        ims = _quadros(par, c, [0, .07, .12, .24] if r != "rugido" else [0, .16, .4, .9], {f"{'f' if nome == 'fera' else 'b'}_root": [0] * 9}, primeira=True, alto=216)
        l1.append((r + " (1a pessoa)", ims))
    junta(l1, pasta / f"h53c_{nome}_1a.png")


def fera(pasta):
    _fera(pasta, "fera", 44, 19)


def mae(pasta):
    _fera(pasta, "mae", 52, 23)


def miuda(pasta):
    A, m, par, info = pronto("miuda")
    C = m.clipes()
    print("miuda cubos:", len(A.cubos), "textura", info)
    linhas = [("frente / lado / costas / 3-4", previa([par], vistas=VISTAS, vao=28, centro=9, alto=420))]
    for r, c in C["estado"].items():
        L = c["animation_length"]
        linhas.append((r, _quadros(par, c, [L * i / 6 for i in range(6)] if r != "ar" else [0], yaw=75, alto=220, larg=250, vao=28, centro=9)))
    linhas.append(("ao lado do Steve (escala)", previa([*jogador(), par], vistas=(90,), vao=40, centro=16, alto=300)))
    junta(linhas, pasta / "h53c_miuda.png")


def asas(pasta):
    A, m, par, info = pronto("asas")
    C = m.clipes()["estado"]
    print("asas cubos:", len(A.cubos), "textura", info)
    linhas = []
    for quem, pares in (("Steve", jogador()), ("armadura de ferro", jogador("ferro"))):
        for est in ("chao", "plana"):
            c = C[est]
            linhas.append((f"{quem} - {est}", previa([*pares, par], vistas=(0, 90, 180, 215), vao=58, centro=19, alto=300, larg=390, pose=em(c, 0))))
    for est in ("sobe", "mergulha"):
        c = C[est]; L = c["animation_length"]
        from PIL import Image
        ims = [previa([*jogador("ferro"), par], vistas=(180 if est == "sobe" else 90,), vao=52, centro=20, alto=250, larg=300, pose=em(c, L * i / 5)) for i in range(5)]
        S = Image.new("RGB", (1500, 250)); [S.paste(i, (k * 300, 0)) for k, i in enumerate(ims)]
        linhas.append((est, S))
    junta(linhas, pasta / "h53c_asas.png")


def couraca(pasta):
    A, m, par, info = pronto("couraca")
    C = m.clipes()
    print("couraca cubos:", len(A.cubos), "textura", info)
    linhas = []
    for quem, pares in (("Steve", jogador()), ("armadura de ferro", jogador("ferro"))):
        linhas.append((quem, previa([*pares, par], vistas=VISTAS, vao=50, centro=21, alto=420)))
    anda = {"rightLeg": [35, 0, 0], "leftLeg": [-35, 0, 0], "rightArm": [-35, 0, 0], "leftArm": [35, 0, 0]}
    ataca = {"rightArm": [-100, 0, 0]}
    linhas.append(("andando / golpe / investida", previa([*jogador("ferro"), par], vistas=(60,), vao=50, centro=21, alto=320, pose=anda)))
    from PIL import Image
    c = C["golpe"]["investida"]
    ims = [previa([*jogador(), par], vistas=(90,), vao=52, centro=21, alto=300, pose=em(c, t)) for t in (0, .1, .25, .5)]
    ims.append(previa([*jogador("ferro"), par], vistas=(32,), vao=52, centro=21, alto=300, pose=ataca))
    S = Image.new("RGB", (sum(i.width for i in ims), 300)); x = 0
    for i in ims: S.paste(i, (x, 0)); x += i.width
    linhas.append(("investida 0 / .1 / .25 / .5 | braço de golpe", S))
    junta(linhas, pasta / "h53c_couraca.png")


FOLHAS = {"fera": fera, "asas": asas, "miuda": miuda, "couraca": couraca, "mae": mae}
