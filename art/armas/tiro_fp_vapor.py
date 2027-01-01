"""Gestos em 1ª pessoa das técnicas de tiro, equipe vapor (ver tiro_fp.py): GESTOS[arma] = f(G, t) -> ossos.

Tudo que SAI da arma (clarão, jato, laço do cabo, faísca) é malha presa aos ossos dela, no próprio attachable, e por isso
nasce na ponta nas duas câmeras: segunda geometria `tv_*` com o mesmo esqueleto da arma, um render controller por efeito e
o relógio `v.tt_t` do tiro_fp. O que voa e o que fica no alvo continua no mundo (classes/tiro_vapor.ts).
Os tempos são os das regras e dos clipes (build_player_tiro_vapor.py). Em 1ª pessoa o cano é virado para o tiro nos quadros
do disparo (`mirar`, calculado aqui a partir da pose de cada arma)."""
import json
import math

import numpy as np
from PIL import Image

import fp_cena as F
import vfx_tiro_vapor as D

LACO = .40
TIROS = [t / 20 for t in (8, 16, 23, 29, 34, 38, 42, 45, 48, 50, 52, 54, 56, 58)]
JATO, VARRE, GRANADAS = 3.20, .60, (.30, .55, .80)
ELEVA = 25.0          # graus: o arco do morteiro sai nesta inclinação (PASSOS.sobe em classes/tiro_vapor.ts)


def r3(v):
    return round(float(v), 3)


def pulso(t, t0, d):
    """0 → 1 → 0 entre t0 e t0 + d"""
    return f"(({t} >= {t0} && {t} < {r3(t0 + d)}) ? math.sin(({t} - {t0}) * {round(180 / d, 2)}) : 0.0)"


def coice(t, t0, sobe, dur):
    """bate em `sobe` segundos e volta, com peso, em `dur`"""
    x = f"math.clamp(({t} - {r3(t0 + sobe)}) / {r3(dur - sobe)}, 0.0, 1.0)"
    return f"(({t} < {r3(t0)} || {t} > {r3(t0 + dur)}) ? 0.0 : (({t} < {r3(t0 + sobe)}) ? ({t} - {r3(t0)}) * {round(1 / sobe, 2)} : math.pow(1.0 - {x}, 2.0)))"


def trecho(t, a, b, c, d):
    """sobe de a até b, segura até c, some em d"""
    return f"(math.clamp(({t} - {a}) * {r3(1 / (b - a))}, 0.0, 1.0) * math.clamp(({d} - {t}) * {r3(1 / (d - c))}, 0.0, 1.0))"


# ------------------------------------------------------------------ geometria da arma
def geo(G, nome):
    return json.loads((G["RP"] / f"models/entity/fendas_arma_{nome}.geo.json").read_text())["minecraft:geometry"][0]


def ponta(G, nome):
    """a boca no espaço do osso da arma (o cano corre em +y): o alto das caixas e o meio das que chegam lá"""
    g = geo(G, nome)
    # o ferro escondido e o arpão que sai voando não são a boca
    caixas = [c for b in g["bones"] for c in b.get("cubes", []) if b["name"] not in ("tv_quente", "vd_arpao")]
    alto = max(c["origin"][1] + c["size"][1] for c in caixas)
    fim = [c for c in caixas if c["origin"][1] + c["size"][1] > alto - 2.0]
    z = 0.0 if nome == "repetidor" else float(np.mean([c["origin"][2] + c["size"][2] / 2 for c in fim]))
    return [-6.0, r3(alto), r3(z)]


def dono_da_ponta(G, nome):
    return "vd_recuo" if any(b["name"] == "vd_recuo" for b in geo(G, nome)["bones"]) else "arma"


# ------------------------------------------------------------------ 1ª pessoa: virar o cano para o tiro
def cano_fp(G, nome, osso, delta):
    """(boca, direção do cano) no espaço da câmera com `delta` graus somados ao osso"""
    rp = G["RP"]
    d = json.loads((rp / f"attachables/{nome}.json").read_text())["minecraft:attachable"]["description"]
    anim = json.loads((rp / "animations/fendas_arma.animation.json").read_text())["animations"][d["animations"]["primeira"]]["bones"]["mao"]
    vec = lambda v, p: np.array([p] * 3 if v is None else ([v] * 3 if isinstance(v, (int, float)) else v), float)
    M = F.corpo(None, None, 0, 0, {})
    zero = np.zeros(3)
    for b in geo(G, nome)["bones"]:
        n = b["name"]
        if n not in ("mao", "arma", "vd_recuo"):
            continue
        rot = np.array(b.get("rotation", (0, 0, 0)), float) + (delta if n == osso else 0)
        pos, esc = zero, (1, 1, 1)
        if n == "mao":
            rot = rot + vec(anim.get("rotation"), 0)
            pos, esc = vec(anim.get("position"), 0), vec(anim.get("scale"), 1)
        M = M @ F.monta(pos, rot, esc, b["pivot"])
    boca = (M @ np.append(ponta(G, nome), 1))[:3] - F.CAM
    dire = M[:3, :3] @ (0, 1, 0)
    return boca, dire / np.linalg.norm(dire)


def angulo(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b)))))


def mirar(G, nome, abaixo=0.0, eleva=None, sobe=0.0):
    """(osso, graus) para o cano apontar o tiro: o que está na mira a 5 blocos, ou o arco do morteiro (`eleva`)"""
    osso = dono_da_ponta(G, nome)
    osso = "mao" if osso == "arma" else osso

    def custo(x):
        boca, dire = cano_fp(G, nome, osso, x)
        if eleva is None:
            quer = np.array((0.0, -math.tan(math.radians(abaixo)) * 80 - sobe * boca[2], 80.0)) - boca
        else:
            quer = np.array((0.0, math.sin(math.radians(eleva)), math.cos(math.radians(eleva))))
        quer = quer / np.linalg.norm(quer)
        return angulo(dire, quer) + float(np.sum((x / 60.0) ** 2))
    x, passo = np.zeros(3), 24.0
    melhor = custo(x)
    while passo > .2:
        andou = False
        for i in range(3):
            for s in (1, -1):
                y = x.copy()
                y[i] += s * passo
                c = custo(y)
                if c < melhor - 1e-6:
                    x, melhor, andou = y, c, True
        if not andou:
            passo /= 2
    print(f"tv 1a: {nome}: {osso} {np.round(x, 1).tolist()} graus, sobra {custo(x) - float(np.sum((x / 60.0) ** 2)):.1f}")
    return osso, x


def soma_rot(bones, osso, env, delta, extra=None):
    q = [f"{env} * {r3(v)}" if abs(v) > .05 else "0.0" for v in delta]
    if extra:
        q = [f"{a} + {b}" for a, b in zip(q, extra)]
    bones.setdefault(osso, {})["rotation"] = q


# ------------------------------------------------------------------ 3ª pessoa: o pulso endireita o cano no disparo
SEGURA = -18.0          # animation.player.holding: o jogo soma isto ao braço de quem tem item na mão


def reto(G, nome, janela, eleva=0.0):
    """giro do osso `mao`, quadro a quadro, para o cano apontar o tiro (corpo de frente) enquanto a arma dispara; `janela` =
    (começo, fim) do trecho em que vale por inteiro, com 0,1 s de entrada e saída"""
    rp = G["RP"]
    pac = F.Pacote(rp)
    clipe = json.loads((rp / "animations/fendas_player_acts.animation.json").read_text())["animations"][f"animation.fendas.tt_{nome}"]
    L, ossos = float(clipe["animation_length"]), clipe["bones"]
    cena = F.Cena(pac, nome)
    cena.e["c.is_first_person"] = cena.e["v.is_first_person"] = 0.0
    cena.passo(1 / 60)
    parado = cena.animacoes()
    bases = {b["name"]: b for b in geo(G, nome)["bones"]}
    osso = dono_da_ponta(G, nome)
    e = math.radians(eleva)
    alvo = np.array((0.0, math.sin(e), -math.cos(e)))          # no modelo a frente é -z
    um, zero = np.ones(3), np.zeros(3)

    def braco(tt):
        M = np.eye(4)
        env = {"v.is_first_person": 0.0}
        for n, piv in F.CADEIA:
            ch = ossos.get(n, {})
            r = np.array(F.canal(ch["rotation"], tt, env), float) if "rotation" in ch else zero
            p = np.array(F.canal(ch["position"], tt, env), float) if "position" in ch else zero
            M = M @ F.monta(p, r + (SEGURA if n == "rightArm" else 0, 0, 0), um, piv)
        return M

    def cano(M, delta):
        for n in ("mao", "arma", "vd_recuo"):
            b = bases.get(n)
            if not b:
                continue
            p, r, s = parado.get(n, (zero, zero, um))
            M = M @ F.monta(p, r + np.array(b.get("rotation", (0, 0, 0)), float) + (delta if n == "mao" else 0), s, b["pivot"])
            if n == osso:
                break
        d = M[:3, :3] @ (0, 1, 0)
        return d / np.linalg.norm(d)

    quadros_, x, pior, pontas = {}, np.zeros(3), 0.0, []
    boca = np.array(ponta(G, nome) + [1.0])

    def onde(M, delta):
        """a ponta, do olho de quem está em pé: (direita, cima, frente) em blocos"""
        for n in ("mao", "arma", "vd_recuo"):
            b = bases.get(n)
            if not b:
                continue
            p, r, s = parado.get(n, (zero, zero, um))
            M = M @ F.monta(p, r + np.array(b.get("rotation", (0, 0, 0)), float) + (delta if n == "mao" else 0), s, b["pivot"])
            if n == osso:
                break
        v = (M @ boca)[:3] * .9375 / 16
        return np.array((-v[0], v[1] - 1.62, -v[2]))
    for i in range(int(round(L * 40)) + 1):
        tt = min(L, i / 40)
        peso = max(0.0, min(1.0, (tt - janela[0]) * 10 + 1, (janela[1] - tt) * 10 + 1))
        if peso > 0:
            B = braco(tt)
            custo = lambda y: angulo(cano(B, y), alvo) + float(np.sum((y / 90.0) ** 2))
            melhor, passo = custo(x), 16.0
            while passo > .2:
                andou = False
                for j in range(3):
                    for s in (1, -1):
                        y = x.copy()
                        y[j] += s * passo
                        c = custo(y)
                        if c < melhor - 1e-6:
                            x, melhor, andou = y, c, True
                if not andou:
                    passo /= 2
            pior = max(pior, angulo(cano(B, x), alvo))
        quadros_[str(round(tt, 3))] = [r3(v) for v in x * peso]
        pontas.append(onde(braco(tt), x * peso))
    print(f"tv 3a: {nome}: sobra máxima {pior:.1f} graus")
    return L, quadros_, pontas


# ------------------------------------------------------------------ efeitos presos à arma
RCS: dict = {}
MEXE: dict = {}


def placa(nome, pai, pivo, larg, alt, uv, giro):
    x, y, z = pivo
    u, v, w, h = uv
    return {"name": nome, "parent": pai, "pivot": list(pivo), "rotation": [0, giro, 0],
            "cubes": [{"origin": [r3(x - larg / 2), y, z], "size": [larg, alt, 0], "uv": {"north": {"uv": [u, v], "uv_size": [w, h]}}}]}


def disco(nome, pai, pivo, lado, uv):
    """folha atravessada na ponta do cano (de quem atira se vê de frente)"""
    x, y, z = pivo
    u, v, w, h = uv
    return {"name": nome, "parent": pai, "pivot": list(pivo),
            "cubes": [{"origin": [r3(x - lado / 2), y, r3(z - lado / 2)], "size": [lado, 0, lado], "uv": {"up": {"uv": [u + w, v + h], "uv_size": [-w, -h]}}}]}


def quadros(G, nome, lista):
    tex = G["RP"] / "textures/entity/vfx"
    tex.mkdir(parents=True, exist_ok=True)
    for k, q in enumerate(lista):
        q.save(tex / f"{nome}_{k}.png")
        D.mer(q).save(tex / f"{nome}_{k}_mer.png")
        G["grava"](tex / f"{nome}_{k}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"{nome}_{k}", "metalness_emissive_roughness": f"{nome}_{k}_mer"}})
    return [f"textures/entity/vfx/{nome}_{k}" for k in range(len(lista))]


def janelas(inicios, dura, n):
    """(condição, quadro) de um efeito que toca em cada instante de `inicios`"""
    t = "v.tt_t"
    ds = [r3(min(dura, inicios[i + 1] - a) if i + 1 < len(inicios) else dura) for i, a in enumerate(inicios)]
    dentro = [f"({t} >= {a} && {t} < {r3(a + d)})" for a, d in zip(inicios, ds)]
    q = " + ".join(f"({c} ? math.floor(({t} - {a}) * {r3((n - 1) / d)}) : 0.0)" for c, a, d in zip(dentro, inicios, ds))
    return " || ".join(dentro), f"math.clamp({q}, 0.0, {n - 1}.0)"


def prende(G, nome, efeitos, mexe, janela, eleva=0.0, depois=None):
    """acrescenta ao attachable da arma os `efeitos` = (apelido, ossos, texturas, (W, H), condição, quadro) e a animação
    `mexe` (vale nas duas câmeras); entra quando o tiro_fp grava o attachable"""
    caminho = G["RP"] / f"attachables/{nome}.json"
    antes = G["grava"]

    def grava(p, a):
        if p != caminho:
            return antes(p, a)
        G["grava"] = antes
        d = a["minecraft:attachable"]["description"]
        esqueleto = [{k: v for k, v in b.items() if k != "cubes"} for b in geo(G, nome)["bones"] if not b["name"].startswith("tv_")]
        d["materials"]["tv"] = "entity_emissive_alpha"
        for apelido, ossos, tex, tam, cond, q in efeitos:
            gid = f"geometry.fendas.tv_{nome}_{apelido}"
            antes(G["RP"] / f"models/entity/fendas_tv_{nome}_{apelido}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{"description": {
                "identifier": gid, "texture_width": tam[0], "texture_height": tam[1], "visible_bounds_width": 14, "visible_bounds_height": 14, "visible_bounds_offset": [0, 1.5, 0]},
                "bones": esqueleto + ossos}]})
            d["geometry"][f"tv_{apelido}"] = gid
            for k, caminho_tex in enumerate(tex):
                d["textures"][f"tv_{apelido}{k}"] = caminho_tex
            rc = f"controller.render.fendas_tv_{nome}_{apelido}"
            RCS[rc] = {"arrays": {"textures": {"Array.q": [f"Texture.tv_{apelido}{k}" for k in range(len(tex))]}}, "geometry": f"Geometry.tv_{apelido}",
                       "materials": [{"*": "Material.tv"}], "textures": [f"Array.q[{q}]"], "ignore_lighting": True}
            d["render_controllers"].append({rc: f"v.tt_t < 90.0 && ({cond})"})
        MEXE[f"animation.fendas_vapor_tv.{nome}"] = {"loop": True, "bones": mexe}
        d["animations"]["tv_mexe"] = f"animation.fendas_vapor_tv.{nome}"
        d["scripts"]["animate"] = d["scripts"]["animate"] + ["tv_mexe"]
        L, giro_, pontas = reto(G, nome, janela, eleva)
        MEXE[f"animation.fendas_vapor_tv.{nome}_reto"] = {"loop": True, "animation_length": L, "anim_time_update": f"math.min(v.tt_t, {L})", "bones": {"mao": {"rotation": giro_}}}
        d["animations"]["tv_reto"] = f"animation.fendas_vapor_tv.{nome}_reto"
        d["scripts"]["animate"] = d["scripts"]["animate"] + [{"tv_reto": f"context.is_first_person == 0.0 && v.tt_t < {L}"}]
        if depois:
            depois(d, pontas)
        antes(G["RP"] / "render_controllers/fendas_tv_tiro.rc.json", {"format_version": "1.10.0", "render_controllers": RCS})
        antes(G["RP"] / "animations/fendas_vapor_tv.animation.json", {"format_version": "1.8.0", "animations": MEXE})
        antes(p, a)
    G["grava"] = grava


def clarao(G, nome, inicios, larg, alt, rubra=0, dura=.25, desenho=None, apelido="boca"):
    b, dono = ponta(G, nome), dono_da_ponta(G, nome)
    ossos = [placa("tv_fa", dono, b, larg, alt, (0, 0, 32, 64), 0), placa("tv_fb", dono, b, larg, alt, (0, 0, 32, 64), 90),
             disco("tv_fe", dono, b, r3(larg * .8), (32, 0, 16, 16))]
    # a estrela do desenho (linha 56 de 64) cai na ponta do cano
    for o in ossos[:2]:
        o["cubes"][0]["origin"][1] = r3(b[1] - alt * 8 / 64)
    cond, q = janelas(inicios, dura, 6)
    textura, lista = desenho or (f"tv_arma_boca{'r' if rubra else ''}", D.boca(rubra))
    if apelido != "boca":
        for o in ossos:
            o["name"] = o["name"].replace("tv_f", f"tv_{apelido}")
    return (apelido, ossos, quadros(G, textura, lista), (48, 64), cond, q)


def sopro(G, apelido, pai, pos, tomba, inicios, larg, alt, dura=.24):
    """sopro de válvula preso à peça `pai`: `tomba` (graus em z) vira o jato para o lado"""
    base = f"tv_{apelido}"
    ossos = [{"name": base, "parent": pai, "pivot": list(pos), "rotation": [0, 0, tomba]}]
    for i, g in enumerate((0, 90)):
        o = placa(f"{base}{i}", base, pos, larg, alt, (0, 0, 16, 32), g)
        o["cubes"][0]["origin"][1] = r3(pos[1] - alt * 2 / 32)
        ossos.append(o)
    cond, q = janelas(inicios, dura, 7)
    return (apelido, ossos, quadros(G, "tv_arma_valvula", D.valvula()), (16, 32), cond, q)


def brasa(G):
    """tinta de ferro em brasa num canto vazio do atlas do repetidor (cor e brilho)"""
    rp = G["RP"]
    base, luz = rp / "textures/entity/armas/repetidor.png", rp / "textures/entity/armas/repetidor_glow.png"
    a, b = Image.open(base).convert("RGBA"), Image.open(luz).convert("RGBA")
    w, h = a.size
    x, y = next((x, y) for y in range(h - 16, -1, -4) for x in range(w - 8, -1, -4) if not a.crop((x, y, x + 8, y + 16)).getbbox())
    alfa = b.crop((16, 94, 24, 100)).split()[3].getextrema()[1] or 255
    tons = [(255, 176, 64), (255, 128, 36), (232, 82, 24), (196, 48, 18), (150, 30, 14), (112, 22, 12)]
    for j in range(16):
        for i in range(8):
            c = tons[min(5, j // 3 + (i + j) % 5 // 4)]
            a.putpixel((x + i, y + j), (*c, 255))
            b.putpixel((x + i, y + j), (*c, alfa))
    a.save(base)
    b.save(luz)
    return [x, y]


def canos(G):
    """os seis canos e os aros passam para `tv_canos` (gira no eixo da arma); o ferro em brasa fica dentro do eixo"""
    f = G["RP"] / "models/entity/fendas_arma_repetidor.geo.json"
    g = json.loads(f.read_text())
    ossos = g["minecraft:geometry"][0]["bones"]
    if any(b["name"] == "tv_canos" for b in ossos):
        return
    arma = next(b for b in ossos if b["name"] == "arma")
    eixo = arma["pivot"]
    gira = [c for c in arma["cubes"] if c["origin"][1] >= 20.4 and (c["size"][1] > 9 or (c["size"][0] > 2.5 and c["size"][1] < .7))]
    assert len(gira) >= 8, len(gira)
    arma["cubes"] = [c for c in arma["cubes"] if c not in gira]
    face = {"uv": brasa(G), "uv_size": [8, 16]}
    quente = [{"origin": [eixo[0] + .18, 23.2, eixo[2] - .12], "size": [.24, 7.0, .24], "pivot": eixo, "rotation": [0, i * 60 + 30, 0],
               "uv": {k: face for k in ("north", "south", "east", "west", "up", "down")}} for i in range(6)]
    ossos += [{"name": "tv_canos", "parent": "arma", "pivot": eixo, "cubes": gira}, {"name": "tv_quente", "parent": "tv_canos", "pivot": eixo, "cubes": quente}]
    G["grava"](f, g)


# ------------------------------------------------------------------ os quatro gestos
def rifle(G, t):
    arma = trecho(t, .02, .20, .30, .38)      # traz para o meio e rola o rifle para armar o carretel
    bate = coice(t, LACO, .05, .45)
    sobe = coice(t, LACO + .17, .07, .36)     # o cano só sobe depois de o laço ter saído
    volta = trecho(t, .70, .86, .90, 1.08)
    osso, delta = mirar(G, "rifle_bobina", sobe=.16 / F.FOCO)
    # o rifle mal aparece parado: sobe 16% da altura da tela enquanto arma e dispara, com a boca abaixo da mira
    alto = .16 * float(cano_fp(G, "rifle_bobina", osso, delta)[0][2]) / F.FOCO
    pos = G["na_mao"]([(arma, (-1.4, 1.6, .4), None), (bate, (.5, -.4, -3.0), None), (volta, (.2, -.9, 0), None),
                       (trecho(t, .0, .2, .85, 1.08), (0, r3(alto), 0), None)])
    bones = {"mao": {"position": pos}, "arma": {"rotation": [f"{sobe} * -20.0 + {arma} * 9.0", 0, f"{arma} * -16.0"]}}
    soma_rot(bones, osso, trecho(t, .22, .37, .62, .80), delta)
    b, dono = ponta(G, "rifle_bobina"), dono_da_ponta(G, "rifle_bobina")
    aros, mexe = [], {}
    for i in range(3):
        n, t0 = f"tv_r{i}", r3(.06 + i * .07)
        lado = 6.5 - i * .5
        aros.append(disco(n, dono, b, lado, (0, 0, 16, 16)))
        anda = f"math.clamp((v.tt_t - {t0}) * 5.0, 0.0, 1.0)"
        cabe = f"((v.tt_t >= {t0} && v.tt_t < {LACO}) ? 1.25 - {anda} * 0.4 : 0.0)"
        mexe[n] = {"position": [0, f"v.tt_t < 90.0 ? -13.0 + {anda} * {r3(12.0 - i * 3.5)} : 0.0", 0], "scale": [cabe, 1, cabe]}
    fios = [placa(f"tv_a{i}", dono, [b[0], r3(b[1] - 15), b[2]], 8, 16, (0, 0, 16, 32), i * 90 + 45) for i in range(2)]
    prende(G, "rifle_bobina", [
        ("carga", aros, quadros(G, "tv_arma_aro", D.aro_carga()), (16, 16), f"v.tt_t >= 0.06 && v.tt_t < {LACO}", "math.mod(math.floor(v.tt_t * 18.0), 6.0)"),
        ("arcos", fios, quadros(G, "tv_arma_arcos", D.arcos_cano()), (16, 32), f"v.tt_t >= 0.12 && v.tt_t < {LACO}", "math.mod(math.floor(v.tt_t * 20.0), 6.0)"),
        clarao(G, "rifle_bobina", [LACO], 11, 18, dura=.3, desenho=("tv_arma_bocab", D.boca_bobina())),
    ], mexe, (LACO, LACO + .17))
    return bones


def repetidor(G, t):
    canos(G)
    firma = trecho(t, 0, .34, 3.45, 3.78)
    partes = [(firma, (-.8, -.5, .4), None)]
    soma = []
    for i, t0 in enumerate(TIROS):
        k = i / (len(TIROS) - 1)
        d = min(.22, (TIROS[i + 1] - t0) * 1.15 if i + 1 < len(TIROS) else .2)
        soma.append(f"{pulso(t, t0, round(d, 3))} * {round(.65 + .65 * k, 2)}")
    bala = "(" + " + ".join(soma) + ")"
    treme = trecho(t, 1.7, 2.8, 3.0, 3.12)
    recua = trecho(t, 2.98, 3.10, 3.14, 3.22)
    jato = coice(t, JATO, .06, .55)
    sobe = coice(t, JATO + .17, .08, .40)
    partes += [(bala, (.25, -.25, -1.3), None), (treme, (.28, .22, 0), (f"math.sin({t} * 2900.0)", f"math.sin({t} * 3700.0)", "0.0")),
               (recua, (.4, -.9, -2.0), None), (jato, (.3, -.4, -2.0), None)]
    osso, delta = mirar(G, "repetidor", abaixo=3.5)
    bones = {"mao": {"position": G["na_mao"](partes)}, "arma": {"rotation": [f"{sobe} * -18.0", 0, 0]}}
    soma_rot(bones, osso, trecho(t, .10, .36, 3.40, 3.70), delta)
    # em 1ª pessoa o jato é mais fino e mais curto, para se ver o alvo
    bones["tv_jato"] = {"scale": [.72, 1.0, .72]}
    # o giro acelera (integral de uma velocidade crescente) e para num múltiplo de 60 graus, que os canos iguais escondem
    anda = "math.clamp(v.tt_t - .3, 0.0, 2.8)"
    total = 2.8 * 130 + 2.8 * 2.8 * 265 + .4 * 900
    giro = f"(({anda} * 130.0 + {anda} * {anda} * 265.0 + math.clamp(v.tt_t - 3.1, 0.0, 0.4) * 900.0) * {round(2820 / total, 6)})"
    calor = "(math.clamp((v.tt_t - .5) * .5, 0.0, 1.0) * math.clamp((3.75 - v.tt_t) * 3.0, 0.0, 1.0))"
    pulsa = f"(1.0 + {calor} * 1.6 + {calor} * math.sin(v.tt_t * 1500.0) * .12)"
    b = ponta(G, "repetidor")
    jatos = [placa(f"tv_j{i}", "tv_jato", b, 26, 80, (0, 0, 48, 128), i * 60 + 5) for i in range(3)]
    for o in jatos:
        o["cubes"][0]["origin"][1] = r3(b[1] - 80 * 2 / 128)  # a estrela do desenho (linha 126 de 128) cai na ponta
    fogo = ("jato", [{"name": "tv_jato", "parent": "arma", "pivot": b}] + jatos, quadros(G, "tv_arma_jato", D.jato()), (48, 128),
            f"v.tt_t >= {JATO} && v.tt_t < {r3(JATO + .7)}", f"math.clamp(math.floor((v.tt_t - {JATO}) * 12.9), 0.0, 9.0)")
    # o metal dos canos passa de cobre a vermelho e laranja
    osso_canos = next(o for o in geo(G, "repetidor")["bones"] if o["name"] == "tv_canos")
    face = {"uv": [0, 0], "uv_size": [8, 16]}
    capa = [{**c, "inflate": .09, "uv": {k: face for k in ("north", "south", "east", "west", "up", "down")}} for c in osso_canos["cubes"]]
    eixo = osso_canos["pivot"]
    quente = [{"name": "tv_canos", "parent": "arma", "pivot": eixo}, {"name": "tv_capa", "parent": "tv_canos", "pivot": eixo, "cubes": capa}]
    metal = ("metal", quente, quadros(G, "tv_arma_calor", D.calor()), (8, 16), "v.tt_t >= 0.6 && v.tt_t < 3.75",
             "math.clamp(math.min(math.floor((v.tt_t - 0.6) * 2.7) + 1.0, math.floor((3.75 - v.tt_t) * 12.0)), 0.0, 6.0)")
    # válvulas nos lados da caixa, abaixo dos canos: o vapor sai para fora e para baixo, longe da mira
    baixo = r3(max(c["origin"][1] + c["size"][1] for c in osso_canos["cubes"]) - 9.0)
    valvulas = [sopro(G, f"val{i}", "arma", [r3(eixo[0] + s * 2.4), baixo, r3(eixo[2])], s * -68, TIROS[i::2] + ([JATO] if i == 0 else [JATO + .02]), 10, 17)
                for i, s in enumerate((-1, 1))]
    bocas = [clarao(G, "repetidor", TIROS[:7], 7, 12, dura=.2), clarao(G, "repetidor", TIROS[7:], 8, 13, rubra=1, dura=.2, apelido="rubra")]
    prende(G, "repetidor", bocas + [fogo, metal] + valvulas,
           {"tv_canos": {"rotation": [0, f"v.tt_t < 90.0 ? {giro} : 0.0", 0]}, "tv_quente": {"scale": [pulsa, 1, pulsa]}}, (TIROS[0], JATO + .17))
    return bones


CABO = (.57, 1.05)      # o trecho em que a boca, em 1ª pessoa, fica onde a ponta da 3ª aparece na tela


def cabo_na_ponta(G, osso, delta):
    """em 1ª pessoa a boca vai para o ponto da tela onde está a ponta em 3ª: assim o cabo que o mundo desenha a partir dela
    nasce na arma nas duas câmeras. Imprime a tabela PONTA_CABO de classes/tiro_vapor.ts (um ponto por tick desde o golpe)"""
    def depois(d, pontas):
        boca0 = cano_fp(G, "arpao_vapor", osso, delta)[0]
        R = F.corpo(None, None, 0, 0, {})[:3, :3]
        quadros_, tabela = {}, []
        for i, P in enumerate(pontas):
            tt = i / 40
            peso = max(0.0, min(1.0, (tt - CABO[0]) / .13 + 1, 1 - (tt - CABO[1]) / .15))
            puxa = max(0.0, math.sin(min(1.0, max(0.0, (tt - .72) / .3)) * math.pi))
            z = boca0[2] - 1.6 * puxa
            alvo = np.array((P[0] / P[2], P[1] / P[2] + F.DESVIO / F.FOCO, 1.0)) * z
            quadros_[str(round(tt, 3))] = [r3(v) for v in R.T @ (alvo - boca0) * peso]
            if i % 2 == 0 and 12 <= i // 2 <= 22:
                tabela.append([r3(v) for v in P])
        print("tv cabo:", tabela)
        L = len(pontas)
        nome = "animation.fendas_vapor_tv.arpao_vapor_cabo_fp"
        MEXE[nome] = {"loop": True, "animation_length": r3((L - 1) / 40), "anim_time_update": f"math.min(v.tt_t, {r3((L - 1) / 40)})", "bones": {"mao": {"position": quadros_}}}
        d["animations"]["tv_cabo_fp"] = nome
        d["scripts"]["animate"] = d["scripts"]["animate"] + [{"tv_cabo_fp": f"context.is_first_person == 1.0 && v.tt_t < {r3((L - 1) / 40)}"}]
    return depois


def arpao(G, t):
    roda = trecho(t, .02, .14, .42, .54)
    pos = G["na_mao"]([(roda, (1.3, 1.0, 0), (f"math.cos({t} * 1050.0)", f"math.sin({t} * 1050.0)", "0.0")), (roda, (-.6, .8, -1.2), None)])
    carretel = f"(math.clamp({t}, 0.0, .6) * 1500.0 - math.clamp({t} - .78, 0.0, .36) * 2200.0)"
    osso, delta = mirar(G, "arpao_vapor")
    bones = {"mao": {"position": pos}, "arma": {"rotation": [f"{roda} * math.sin({t} * 1050.0) * 9.0", 0, f"{roda} * math.cos({t} * 1050.0) * 14.0"]},
             "vd_carretel_e": {"rotation": [carretel, 0, 0]}, "vd_carretel_d": {"rotation": [carretel, 0, 0]}, "vd_rolo": {"rotation": [carretel, 0, 0]}}
    soma_rot(bones, osso, trecho(t, .44, .57, 1.05, 1.20), delta)
    # perto da câmera a varrida é menor
    bones["tv_vr"] = {"scale": [.6, .6, .6]}
    b = ponta(G, "arpao_vapor")
    dono = dono_da_ponta(G, "arpao_vapor")
    # o gancho roda uma vez em volta da boca, na ponta de um cabo curto (1,75 bloco): só durante o giro
    varrida = [{"name": "tv_vg", "parent": dono, "pivot": b}, {"name": "tv_vr", "parent": "tv_vg", "pivot": b, "rotation": [0, 0, 90]}]
    for lado, g in (("a", 0), ("b", 90)):
        varrida.append(placa(f"tv_vc{0 if lado == 'a' else 1}", "tv_vr", b, 5, 22, (0, 0, 8, 16), g))
        varrida.append(placa(f"tv_vh{lado}", "tv_vr", [b[0], r3(b[1] + 22), b[2]], 7, 7, (16, 0, 16, 16), g))
    ini, fim = .10, .54
    cresce = f"math.clamp((v.tt_t - {ini}) * 10.0, 0.2, 1.0) * math.clamp(({fim} - v.tt_t) * 9.0, 0.0, 1.0)"
    prende(G, "arpao_vapor",
           [("varre", varrida, quadros(G, "tv_arma_cabo", D.cabos()), (32, 16), f"v.tt_t >= {ini} && v.tt_t < {fim}", "math.mod(math.floor(v.tt_t * 14.0), 6.0)"),
            clarao(G, "arpao_vapor", [VARRE], 6, 10),
            sopro(G, "vale", dono, [r3(b[0] - 2.0), r3(b[1] - 11), b[2]], -115, [VARRE - .02, VARRE + .24], 6, 9),
            sopro(G, "vald", dono, [r3(b[0] + 2.0), r3(b[1] - 11), b[2]], 115, [VARRE - .02, VARRE + .24], 6, 9)],
           {"tv_vg": {"rotation": [0, f"(v.tt_t - {ini}) * -820.0", 0], "scale": [cresce, cresce, cresce]},
            "vd_arpao": {"scale": "(v.tt_t > 0.12 && v.tt_t < 1.04) ? 0.0 : 1.0"}}, (VARRE, CABO[1]), depois=cabo_na_ponta(G, osso, delta))
    return bones


def morteiro(G, t):
    k = [coice(t, g, .05, .25) for g in GRANADAS[:2]] + [coice(t, GRANADAS[2], .06, .55)]
    soma = f"({k[0]} * .8 + {k[1]} * 1.0 + {k[2]} * 1.5)"
    firma = trecho(t, 0, .2, 1.1, 1.5)
    baixa = trecho(t, 1.2, 1.5, 1.8, 2.25)
    pos = G["na_mao"]([(firma, (-1.0, -.4, .3), None), (soma, (.4, -.8, -2.4), None), (baixa, (-.6, -1.2, -.4), None)])
    boca = " + ".join(f"{coice(t, g, .04, .22)} * 30.0" for g in GRANADAS)
    osso, delta = mirar(G, "morteiro_mao", eleva=ELEVA)
    bones = {"mao": {"position": pos}, "vd_mandibula": {"rotation": [boca, 0, 0]}}
    ultima = coice(t, GRANADAS[2] + .17, .08, .45)
    soma_rot(bones, osso, trecho(t, .10, .27, 1.00, 1.30), delta, (f"{baixa} * 16.0 - {ultima} * 16.0", "0.0", f"{baixa} * -16.0"))
    b, dono = ponta(G, "morteiro_mao"), dono_da_ponta(G, "morteiro_mao")
    chia = [placa(f"tv_p{i}", dono, [b[0], r3(b[1] - 3.5), b[2]], 9, 9, (0, 0, 16, 16), i * 90 + 45) for i in range(2)]
    entre = " || ".join(f"(v.tt_t >= {r3(a)} && v.tt_t < {r3(z)})" for a, z in ((.04, GRANADAS[0]), (GRANADAS[0] + .14, GRANADAS[1]), (GRANADAS[1] + .14, GRANADAS[2])))
    prende(G, "morteiro_mao", [
        clarao(G, "morteiro_mao", list(GRANADAS), 13, 17, dura=.24, desenho=("tv_arma_bocam", D.boca_morteiro())),
        ("pavio", chia, quadros(G, "tv_arma_pavio", D.pavio_boca()), (16, 16), entre, "math.mod(math.floor(v.tt_t * 22.0), 6.0)"),
    ], {}, (GRANADAS[0], GRANADAS[-1] + .17), ELEVA)
    return bones


GESTOS = {"rifle_bobina": rifle, "repetidor": repetidor, "arpao_vapor": arpao, "morteiro_mao": morteiro}
