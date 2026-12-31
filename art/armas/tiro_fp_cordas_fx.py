"""O que sai do arco nas técnicas, PRESO aos ossos da própria arma: vai no attachable (vale nas duas câmeras) como uma
geometria a mais, filha do osso que leva as caixas do arco, com o relógio `v.tt_t` do gesto. Aro de engrenagem que fecha
(firmando), soltura com riscos para a frente e a flecha encaixada. Chamado por tiro_fp_cordas."""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

h = lambda s: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in s.split()]
LATAO = h("ffe7a0 eec25a c08a38 87601f")
AMBAR = h("fff0b4 ffd05c ffa62a de6c16")
FERRO = h("b8bfc0 8b9294 666d71 474d52")
TEIXO = h("c99a5e a97c46 87602f 66461f")
COURO = h("d09a62 a8713f 7e4e2a 5a351c")
CONTORNO = (42, 24, 10)
T = 32
NM, NS = 10, 7
# tempos (s) do clipe: quando firma, quando a flecha está na corda e quando sai
CENAS = {
    "arco_curto": dict(firma=None, haste=[(.28, .35), (.38, .45), (.48, .55)], solta=[.35, .45, .55], aro=4.6, resta=.09),
    "arco_longo": dict(firma=(.10, 1.0), haste=[(.20, 1.0)], solta=[1.0], aro=8.0, resta=.30),
    "arco_roldanas": dict(firma=(.04, .40), haste=[(.10, .40)], solta=[.40], aro=6.0, resta=.24),
}


class Folha:
    def __init__(self):
        self.im = Image.new("RGBA", (T, T))
        self.d = ImageDraw.Draw(self.im)

    def linha(self, pts, cor, g=1):
        self.d.line([(round(x), round(y)) for x, y in pts], fill=(*cor, 255), width=g)

    def poli(self, pts, cor):
        self.d.polygon([(round(x), round(y)) for x, y in pts], fill=(*cor, 255))

    def borda(self):
        a = np.array(self.im)
        m = a[..., 3] > 0
        v = np.zeros_like(m)
        v[1:] |= m[:-1]
        v[:-1] |= m[1:]
        v[:, 1:] |= m[:, :-1]
        v[:, :-1] |= m[:, 1:]
        a[v & ~m] = (*CONTORNO, 255)
        return Image.fromarray(a)


def aro(f, r, giro, cor, n=8, dente=2.5, g=1, vao=.55):
    c = T / 2
    for i in range(n):
        a0 = giro + i * 2 * math.pi / n
        f.linha([(c + math.cos(a0 + k * 2 * math.pi / n * vao / 3) * r, c + math.sin(a0 + k * 2 * math.pi / n * vao / 3) * r) for k in range(4)], cor, g)
        a = a0 + math.pi / n * vao
        f.linha([(c + math.cos(a) * r, c + math.sin(a) * r), (c + math.cos(a) * (r + dente), c + math.sin(a) * (r + dente))], cor, g)


def mira(k):
    """o aro fecha em volta da ponta e as faíscas entram nela"""
    t, f, c = k / (NM - 1), Folha(), T / 2
    r = 12.5 - 6.5 * t ** 1.3
    aro(f, r, 2.4 * t, LATAO[2 if t < .5 else 1], dente=2, vao=.35 + .35 * t)
    for i in range(4):
        a = i * math.pi / 2 - 3.2 * t
        u = (t * 2 + i / 4) % 1
        rr = 15 - 10 * u
        f.linha([(c + math.cos(a) * rr, c + math.sin(a) * rr), (c + math.cos(a) * (rr - 3 + 2 * u), c + math.sin(a) * (rr - 3 + 2 * u))], AMBAR[1])
    if k >= NM - 2:
        for a in range(4):
            f.linha([(c + math.cos(a * math.pi / 2) * 3, c + math.sin(a * math.pi / 2) * 3), (c + math.cos(a * math.pi / 2) * 9, c + math.sin(a * math.pi / 2) * 9)], AMBAR[0])
    return f.borda()


def solta_aro(k):
    t, f, c = k / (NS - 1), Folha(), T / 2
    aro(f, 4 + 9 * t ** .7, .6 * t, LATAO[0 if k < 1 else 1 if t < .5 else 2], n=8, dente=2.5 - 2 * t, g=2 if k < 2 else 1, vao=.65 - .35 * t)
    for i in range(6):
        a = i * math.pi / 3 + .5
        r = 5 + 8 * t
        f.linha([(c + math.cos(a) * r, c + math.sin(a) * r), (c + math.cos(a) * (r + 4 * (1 - t)), c + math.sin(a) * (r + 4 * (1 - t)))], AMBAR[1 if t < .5 else 2])
    return f.borda()


def solta_risco(k):
    """de baixo (a ponta da arma) para cima (para onde a flecha vai)"""
    t, f = k / (NS - 1), Folha()
    for x, alto, d in ((16, 28, 0), (11, 17, 4), (21, 19, 2), (7, 9, 8), (25, 10, 7)):
        y0 = T - 1 - d - 20 * t ** .8
        y1 = y0 - alto * (1 - t * .75)
        if y1 < y0 - 1:
            xx = x + (x - 16) * t * .5
            f.linha([(xx, y0), (xx, y1)], (LATAO if x == 16 else AMBAR)[1 if t < .45 else 2], 2 if (x == 16 and k < 3) else 1)
    return f.borda()


def haste():
    """a flecha de lado: ponta à direita, penas de couro à esquerda"""
    f = Folha()
    f.linha([(3, 16), (25, 16)], TEIXO[1], 2)
    f.poli([(31, 16), (23, 11), (25, 16), (23, 21)], FERRO[1])
    f.linha([(25, 16), (29, 16)], FERRO[0])
    for s in (-1, 1):
        f.poli([(1, 16 + s), (4, 16 + s * 6), (10, 16 + s * 6), (8, 16 + s)], COURO[1])
    f.linha([(22, 14), (22, 18)], LATAO[1])
    return f.borda()


def atlas():
    folhas = [mira(k) for k in range(NM)] + [solta_aro(k) for k in range(NS)] + [solta_risco(k) for k in range(NS)] + [haste()]
    W = 8
    A = Image.new("RGBA", (W * T, T * math.ceil(len(folhas) / W)))
    mer = np.zeros((A.height, A.width, 3), np.uint8)
    mer[..., 2] = 200
    for i, q in enumerate(folhas):
        x, y = i % W * T, i // W * T
        A.paste(q, (x, y))
        if i < len(folhas) - 1:   # tudo acende, menos a flecha
            a = np.array(q)
            mer[y:y + T, x:x + T, 1] = np.where((a[..., 3] > 0) & (a[..., :3].sum(-1) > 250), 210, 0)
    return A, Image.fromarray(mer), [(i % W * T, i // W * T) for i in range(len(folhas))]


def liga_janela(t, ini, fim):
    return f"(({t} >= {ini} && {t} < {fim}) ? 1.0 : 0.0)"


MIRA = Path(__file__).with_name("tiro_fp_cordas_mira.json")   # feito por medição (giro que aponta a flecha no disparo)


def giro(chaves, t="v.tt_t"):
    """[[tempo, [x, y, z]], ...] -> três expressões de Molang com interpolação linear"""
    eixos = []
    for i in range(3):
        e = str(chaves[-1][1][i])
        for (t0, a), (t1, b) in reversed(list(zip(chaves, chaves[1:]))):
            e = f"({t} < {t1} ? {a[i]} + ({b[i] - a[i]:.1f}) * ({t} - {t0}) / {t1 - t0:.3f} : {e})"
        eixos.append(e)
    return eixos


def apontar(G, nome, d):
    """a flecha aponta para onde a técnica atira: em 1ª soma ao gesto, em 3ª (para todos verem) vai numa animação própria"""
    if not MIRA.exists():
        return
    chaves = json.loads(MIRA.read_text())[nome]
    arq = G["RP"] / f"animations/fendas_tc_{nome}.animation.json"
    A = json.loads(arq.read_text())
    for cam, cond in (("1a", "context.is_first_person == 1.0"), ("3a", "context.is_first_person == 0.0")):
        A["animations"][f"animation.fendas_tc.{nome}_{cam}"] = {"loop": True, "bones": {"mao": {"rotation": giro(chaves[cam])}}}
        d["animations"][f"tc_{cam}"] = f"animation.fendas_tc.{nome}_{cam}"
        d["scripts"]["animate"] = d["scripts"]["animate"] + [{f"tc_{cam}": f"{cond} && v.tt_t < 90.0"}]
    G["grava"](arq, A)


def monta(G, nome, d):
    """põe a camada no attachable `d` (já com o relógio do gesto) e devolve o que se mediu: a ponta, em px da geometria"""
    RP, C = G["RP"], CENAS[nome]
    base = json.loads((RP / f"models/entity/fendas_arma_{nome}.geo.json").read_text())["minecraft:geometry"][0]
    ossos = {b["name"]: b for b in base["bones"]}
    pai = "vd_recuo" if "vd_recuo" in ossos else "arma"
    punho = ossos["arma"]["pivot"]
    frente = min(c["origin"][2] for c in ossos[pai]["cubes"] if abs(c["origin"][1] + c["size"][1] / 2 - punho[1]) < 5)
    ponta = [punho[0], punho[1], round(frente - .3, 2)]          # o descanso da flecha, na frente do punho
    corda = next(b for n, b in ossos.items() if n.endswith("corda_s"))["pivot"][2]
    img, mer, uvs = atlas()
    TXT = RP / "textures/entity/armas"
    img.save(TXT / f"tc_{nome}.png")
    mer.save(TXT / f"tc_{nome}_mer.png")
    G["grava"](TXT / f"tc_{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"tc_{nome}", "metalness_emissive_roughness": f"tc_{nome}_mer"}})

    def uv(i, inverte=False):
        u, v = uvs[i]
        return {"uv": [u + T, v + T], "uv_size": [-T, -T]} if inverte else {"uv": [u, v], "uv_size": [T, T]}

    x, y, z = ponta
    r = C["aro"]
    esq = [{k: v for k, v in b.items() if k != "cubes"} for b in base["bones"]]
    novos, anim = [], {}
    t = "v.tt_t"

    def osso(n, cubos, **canais):
        novos.append({"name": n, "parent": pai, "pivot": ponta, "cubes": cubos})
        anim[n] = canais

    def placa(i):   # de frente para o eixo da flecha
        return {"origin": [x - r / 2, y - r / 2, z], "size": [r, r, 0], "uv": {"north": uv(i), "south": uv(i)}}

    if C["firma"]:
        a, b = C["firma"]
        passo = (b - a) / NM
        for k in range(NM):
            osso(f"tc_m{k}", [placa(k)], scale=liga_janela(t, round(a + k * passo, 3), round(a + (k + 1) * passo, 3)))
    passo = C["resta"] / (NS - 1)
    for k in range(NS):
        liga = " + ".join(liga_janela(t, round(s + k * passo, 3), round(s + (k + 1) * passo, 3)) for s in C["solta"])
        L = r * 1.5
        u, v = uvs[NM + NS + k]
        cima = {"uv": [u + T, v + T], "uv_size": [-T, -T]}
        lado = [{"origin": [x - r * .35, y, z - L], "size": [r * .7, 0, L], "uv": {"up": cima}},
                {"origin": [x, y - r * .35, z - L], "size": [0, r * .7, L], "rotation": [0, 0, 0], "uv": {}}]
        # o plano em pé usa a mesma folha girada: um cubo deitado, posto de pé pela rotação em volta do eixo
        lado[1] = {**lado[0], "rotation": [0, 0, 90], "pivot": ponta}
        osso(f"tc_s{k}", [placa(NM + k), *lado], scale=f"(({liga}) > 0.5 ? 1.0 : 0.0)")
    # a flecha encaixada: a ponta recua com a puxada e o couro fica na corda
    L = max(9.0, corda - z + 6.0)
    u, v = uvs[-1]
    empe = {"origin": [x, y - 2.0, z - 1.5], "size": [0, 4.4, L], "uv": {"east": {"uv": [u, v], "uv_size": [T, T]}, "west": {"uv": [u + T, v], "uv_size": [-T, T]}}}
    liga = " + ".join(liga_janela(t, a, b) for a, b in C["haste"])
    puxa = " + ".join(f"{liga_janela(t, a, b)} * math.min(1.0, ({t} - {a}) / {round((b - a) * .7, 3)})" for a, b in C["haste"])
    osso("tc_haste", [empe], scale=f"(({liga}) > 0.5 ? 1.0 : 0.0)", position=[0, 0, f"({puxa}) * {round(min(5.0, corda - z), 2)}"])
    idg = f"geometry.fendas_tc_{nome}"
    G["grava"](RP / f"models/entity/fendas_tc_{nome}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {**base["description"], "identifier": idg, "texture_width": img.width, "texture_height": img.height}, "bones": esq + novos}]})
    d["geometry"]["tc"] = idg
    d["textures"]["tc"] = f"textures/entity/armas/tc_{nome}"
    d["materials"]["tc"] = "entity_emissive_alpha"
    d["animations"]["tc_fx"] = f"animation.fendas_tc.{nome}"
    d["scripts"]["animate"] = d["scripts"]["animate"] + [{"tc_fx": "v.tt_t < 90.0"}]
    d["render_controllers"] = d["render_controllers"] + [{"controller.render.fendas_tc": "v.tt_t < 2.0"}]
    G["grava"](RP / "render_controllers/fendas_tc.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_tc": {
        "geometry": "Geometry.tc", "materials": [{"*": "Material.tc"}], "textures": ["Texture.tc"]}}})
    G["grava"](RP / f"animations/fendas_tc_{nome}.animation.json", {"format_version": "1.8.0", "animations": {f"animation.fendas_tc.{nome}": {"loop": True, "bones": anim}}})
    apontar(G, nome, d)


def com_camada(nome, faz):
    """embrulha o gesto: na hora em que o tiro_fp grava o attachable desta arma, a camada entra junto"""
    def gesto(G, t):
        ossos = faz(G, t)
        antes = G["grava"]

        def grava(p, dados):
            if p.parent.name == "attachables" and p.name == f"{nome}.json":
                G["grava"] = antes
                monta(G, nome, dados["minecraft:attachable"]["description"])
            antes(p, dados)

        G["grava"] = grava
        return ossos
    return gesto
