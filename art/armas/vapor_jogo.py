"""Grava no pacote o que art/armas/vapor.py desenha: geometria, atlas pintado face a face, gestos do próprio modelo, ícones.
Ligado em gen_armas.py por `liga(globals())`. Os gestos leem o dono (fendas:act / fendas:act_n, `sinalDoGesto`)."""
import json, math, re
from pathlib import Path
import numpy as np
from PIL import Image
import vapor as V
import vapor_icones as VI

AQUI = Path(__file__).resolve().parent
r4 = lambda v: round(float(v), 4)

# 1ª pessoa: punho (x direita, y cima, z frente) como se quer VER, para onde vai o y do desenho, que face olha, lado e escala
POSE = {
    "arco_roldanas": ((8.8, 15.6, 18.0), (.24, .97, .06), (-.85, .2, -.5), 1, .80),
    "besta_manivela": ((10.0, 17.0, 13.0), (-.57, .2, .8), (-.7, -.63, -.33), 1, .84),
    "revolver_engrenagens": ((7.8, 15.0, 14.0), (-.42, .16, .9), (-.9, -.1, -.42), 1, 1.25),
    "arpao_vapor": ((7.6, 14.3, 15.0), (-.42, .10, .9), (-.9, -.1, -.42), 1, .85),
    "morteiro_mao": ((7.6, 14.9, 16.0), (-.45, .10, .89), (-.89, -.1, -.45), 1, .75),
}
DESVIO = .21      # o cliente desenha o que se segura .21 da altura da tela abaixo da conta (gen_artefatos.DESVIO)
FOCO = .803
PUXA_TICKS = {"arco_roldanas": 36}   # combat/tiro_dados.ts


def na_conta(alvo):
    x, y, z = alvo
    return (x, y + DESVIO * z / FOCO, z)


def atos():
    t = (AQUI.parents[1] / "addon/scripts/gen_player_anims.py").read_text()
    lista = re.findall(r'"([a-z0-9_]+)"', re.sub(r"#.*", "", re.search(r"^ACTS = \[(.*?)^\]", t, re.S | re.M)[1]))
    return {n: i for i, n in enumerate(lista)}


# ------------------------------------------------------------------ atlas
def pintar(mat, w, h, face, rng):
    """um retalho w×h de uma face: tom pela orientação, veio/emenda/elo por matéria e a borda escura do desenho"""
    cs = V.TONS[mat]
    base = {"up": 3, "down": 1, "lado": 2, "ponta": 2}[face]
    T = np.full((h, w), base, int)
    yy, xx = np.mgrid[0:h, 0:w]
    if mat.startswith("noz") or mat == "teixo":      # veio corrido ao longo da arma
        listras = rng.integers(-1, 2, w + 1)
        T = T + listras[xx] * ((yy + xx * 3) % 7 != 0)
    elif mat == "couro":
        T = T + np.where((xx + yy) % 4 == 0, -1, 0) + np.where((xx + yy) % 4 == 1, 1, 0)
    elif mat == "corrente":
        T = np.where(((xx // 2 + yy) % 2) == 0, 3, 1) + np.where((xx % 4 == 0) & (yy % 2 == 0), 1, 0)
    elif mat == "pena":
        T = T + np.where((xx + yy) % 3 == 0, -1, 0)
    elif mat != "preto":
        r = rng.random(((h + 1) // 2, (w + 1) // 2)).repeat(2, 0).repeat(2, 1)[:h, :w]
        T = T + np.where(r < .16, -1, 0) + np.where(r > .88, 1, 0)
    if w >= 3 and h >= 3 and mat not in ("preto", "corda"):
        T[[0, -1], :] -= 1
        T[:, [0, -1]] -= 1
        if mat in METAL_LUZ and face != "down": T[1, 1:-1] += 1
    img = np.array(cs, np.uint8)[np.clip(T, 0, 4)]
    if mat in ("ferro", "bronze", "bronze_c", "latao_e") and w >= 3 and h >= 3:   # ferrugem e pátina discretas
        m = rng.random((h, w)) < .07
        img[m] = (104, 58, 38) if mat == "ferro" else (72, 96, 74)
    return img


METAL_LUZ = {"latao", "latao_e", "ferro_c", "bronze", "bronze_c", "cobre"}


def atlas(caixas, seed):
    """um retalho por (matéria, tamanho, orientação, variação), empacotados em prateleiras"""
    rng = np.random.default_rng(seed)
    pedidos, uso = {}, []
    for i, c in enumerate(caixas):
        d = [max(1, int(math.ceil((b - a) - .2))) for a, b in zip(c["de"], c["ate"])]
        dx, dy, dz = (min(48, v) for v in d)
        # no jogo `up` é a face +y (a ponta da frente) e `north/south` são z; o tom de cima é o de +z
        faces = {"east": (dz, dy, "lado"), "west": (dz, dy, "lado"), "up": (dx, dz, "ponta"), "down": (dx, dz, "ponta"), "south": (dx, dy, "up"), "north": (dx, dy, "down")}
        q = {f: (c["mat"], w, h, o, i % 3) for f, (w, h, o) in faces.items()}
        for k in q.values(): pedidos[k] = None
        uso.append(q)
    for lado in (128, 256, 512):
        x = y = fileira = 0
        for k in sorted(pedidos, key=lambda k: (-k[2], -k[1], k)):
            _, w, h, *_ = k
            if x + w > lado: x, y, fileira = 0, y + fileira, 0
            pedidos[k] = (x, y)
            x, fileira = x + w, max(fileira, h)
        if y + fileira <= lado: break
    else: raise AssertionError("atlas não cabe")
    cor = np.zeros((lado, lado, 4), np.uint8); mer = np.zeros((lado, lado, 3), np.uint8)
    for (mat, w, h, face, var), (x, y) in pedidos.items():
        cor[y:y + h, x:x + w, :3] = pintar(mat, w, h, face, rng); cor[y:y + h, x:x + w, 3] = 255
        metal, asp = METAL_DE.get(mat, (0, 215))
        mer[y:y + h, x:x + w] = (metal, 0, asp)
    uvs = [{f: {"uv": list(pedidos[k]), "uv_size": [k[1], k[2]]} for f, k in q.items()} for q in uso]
    return cor, mer, uvs, lado


METAL_DE = V.METAL


# ------------------------------------------------------------------ geometria
def geo_ossos(G, nome, m, uvs):
    P, u = G["PUNHO"], m.u
    pt = lambda p: [r4(P[k] + p[k] * u) for k in range(3)]
    cubos = {}
    for i, (c, uv) in enumerate(zip(m.C, uvs)):
        o = {"origin": pt(c["de"]), "size": [r4((b - a) * u) for a, b in zip(c["de"], c["ate"])], "uv": uv, "inflate": r4((i % 9) * .004)}
        if "giro" in c: o["pivot"], o["rotation"] = pt(c["pivo"]), [r4((v + 180) % 360 - 180) for v in c["giro"]]
        cubos.setdefault(c["osso"], []).append(o)
    ossos = [{"name": "vd_recuo", "parent": "arma", "pivot": list(P), **({"cubes": cubos["vd_recuo"]} if "vd_recuo" in cubos else {})}]
    for n, d in m.ossos.items():
        ossos.append({"name": n, "parent": d["pai"], "pivot": pt(d["pivo"]), **({"cubes": cubos[n]} if n in cubos else {})})
    return ossos


# ------------------------------------------------------------------ gestos do modelo
T, R, A, K = "v.vd_t", "v.vd_r", "v.vd_a", "v.vd_b"


def estado(G, nome, ACT):
    """pre_animation: relógios do tiro (vd_t) e da recarga (vd_r), e o que fica depois do gesto"""
    ini = ["v.vd_a_ant = -1.0;", "v.vd_b_ant = -1.0;", "v.vd_t = 9.0;", "v.vd_r = 99.0;", "v.vd_d = 9.0;", "v.vd_n = 0.0;", "v.vd_ang = 0.0;",
           "v.vd_giro = 0.0;", "v.vd_fora = 0.0;", "v.vd_corda = 1.0;", "v.puxa = 0.0;", "v.vd_env = 0.0;", "v.vd_k = 0.0;"]
    dono = "c.owning_entity -> q."
    pre = ["v.vd_dt = math.min(query.delta_time, 0.05);", f"{A} = {dono}property('fendas:act');", f"{K} = {dono}property('fendas:act_n');",
           f"v.vd_novo = (v.vd_a_ant >= 0.0 && ({A} != v.vd_a_ant || {K} != v.vd_b_ant)) ? 1.0 : 0.0;",
           f"v.vd_a_ant = {A};", f"v.vd_b_ant = {K};"]
    e = lambda *ns: " || ".join(f"{A} == {ACT[n]}" for n in ns)
    novo = lambda *ns: f"v.vd_novo > 0.5 && ({e(*ns)})"

    def relogio(v, *ns): pre.append(f"{v} = ({novo(*ns)}) ? 0.0 : {v} + v.vd_dt;")
    TIRO = {"besta_manivela": ("vd_bs_tiro",), "revolver_engrenagens": ("vd_rv_tiro", "vd_rv_descarga"), "arpao_vapor": ("vd_ar_tiro",), "morteiro_mao": ("vd_mo_tiro",)}
    if nome == "arco_roldanas":
        pre.append(f"v.puxa = query.main_hand_item_use_duration > 0.0 ? math.clamp((query.main_hand_item_max_duration - query.main_hand_item_use_duration + query.frame_alpha) / {PUXA_TICKS[nome]}.0, 0.0, 1.0) : 0.0;")
        ini += G["ARCO_INI"]
        pre += G["ARCO_PRE"]
    if nome == "besta_manivela":
        relogio("v.vd_t", "vd_bs_tiro"); relogio("v.vd_r", "vd_bs_recarga")
        pre += [f"v.vd_n = ({novo('vd_bs_tiro')}) ? math.min(6.0, v.vd_n + 1.0) : v.vd_n;",
                "v.vd_n = (v.vd_r > 2.2 && v.vd_r < 3.0) ? 0.0 : v.vd_n;",
                f"v.vd_ang = ({novo('vd_bs_tiro')}) ? v.vd_ang + 60.0 : v.vd_ang;",
                "v.vd_ang_s = (v.vd_ang_s ?? 0.0) + (v.vd_ang - (v.vd_ang_s ?? 0.0)) * math.min(1.0, v.vd_dt * 14.0);",
                # a corda: solta no tiro e armada de novo em 0,3 s; na recarga, puxada devagar com a manivela
                "v.vd_corda = v.vd_t < 0.08 ? 0.0 : math.min(1.0, (v.vd_t - 0.08) / 0.2);",
                "v.vd_corda = v.vd_r < 2.5 ? math.clamp((v.vd_r - 0.4) / 1.8, 0.0, 1.0) : v.vd_corda;"]
    if nome == "revolver_engrenagens":
        relogio("v.vd_t", "vd_rv_tiro"); relogio("v.vd_d", "vd_rv_descarga"); relogio("v.vd_r", "vd_rv_recarga")
        pre += [f"v.vd_ang = ({novo('vd_rv_tiro')}) ? v.vd_ang + 60.0 : v.vd_ang;",
                f"v.vd_ang = ({novo('vd_rv_descarga')}) ? v.vd_ang + 720.0 : v.vd_ang;",
                "v.vd_ang_s = (v.vd_ang_s ?? 0.0) + (v.vd_ang - (v.vd_ang_s ?? 0.0)) * math.min(1.0, v.vd_dt * (v.vd_d < 1.0 ? 6.0 : 16.0));",
                "v.vd_env = v.vd_r < 3.0 ? math.clamp(math.min((v.vd_r - 0.1) / 0.3, (2.9 - v.vd_r) / 0.3), 0.0, 1.0) : 0.0;"]
    if nome == "arpao_vapor":
        relogio("v.vd_t", "vd_ar_tiro"); relogio("v.vd_r", "vd_ar_recarga")
        pre += [f"v.vd_fora = ({novo('vd_ar_tiro')}) ? 1.0 : (({novo('vd_ar_volta')}) ? 0.0 : v.vd_fora);",
                "v.vd_fora = v.vd_t > 2.5 ? 0.0 : v.vd_fora;",   # se o sinal da volta se perder, a ponta não some para sempre
                "v.vd_giro = v.vd_giro + v.vd_dt * (v.vd_fora > 0.5 ? (v.vd_t < 0.5 ? 1100.0 : -700.0) : 0.0);"]
    if nome == "morteiro_mao":
        relogio("v.vd_t", "vd_mo_tiro"); relogio("v.vd_r", "vd_mo_recarga")
        pre += ["v.vd_env = v.vd_r < 3.5 ? math.clamp(math.min((v.vd_r - 0.2) / 0.35, (3.1 - v.vd_r) / 0.35), 0.0, 1.0) : 0.0;"]
    if nome in TIRO:
        pre.insert(next(i for i, l in enumerate(pre) if l.startswith("v.vd_r = ")) + 1, f"v.vd_r = ({novo(*TIRO[nome])}) ? 99.0 : v.vd_r;")
    return ini, pre


def coice(t, sobe, dur):
    """0 → 1 em `sobe`, volta a 0 em `dur`"""
    return f"({t} < {sobe} ? {t} / {sobe} : math.max(0.0, 1.0 - ({t} - {sobe}) / {r4(dur - sobe)}))"


# 1ª pessoa (0.16.11): coice por arma. (subida s, fim s, graus que o cano sobe, (direita, cima, frente) px na tela)
COICE = {
    "revolver_engrenagens": (.045, .34, 19.0, (.5, -.5, -2.6)),   # seco e rápido
    "besta_manivela": (.035, .24, 9.0, (.6, -.3, -3.2)),          # tranco curto, um por virote
    "arpao_vapor": (.06, .55, 15.0, (.8, -1.4, -3.6)),            # pesado
    "morteiro_mao": (.06, .65, 27.0, (1.2, -2.6, -4.8)),          # o maior
}
# recarga em 1ª pessoa: (duração da regra em s, cano sobe(+)/desce(-) graus, giro no eixo do cano, (direita, cima, frente) px, tremido px)
RECARGA_1P = {
    "besta_manivela": (2.5, -16.0, 34.0, (0, -1.0, 0), .5),
    "revolver_engrenagens": (3.0, 18.0, 14.0, (.3, -1.0, 0), .35),
    "arpao_vapor": (6.0, -20.0, -24.0, (.4, -1.6, 0), .25),
    "morteiro_mao": (3.5, 6.0, -10.0, (0, -2.4, 0), .4),
}


def passada(t, sobe, dur):
    """0 → 1 em `sobe` e volta a 0 em `dur`, passando um pouco do ponto"""
    x = f"math.clamp(({t} - {sobe}) / {r4(dur - sobe)}, 0.0, 1.0)"
    return f"({t} < {sobe} ? {t} / {sobe} : math.pow(1.0 - {x}, 2.0) * math.cos({x} * 270.0))"


def primeira_pessoa(G, nome):
    """a arma inteira recua no osso `mao` (pensado na tela) e o cano sobe no `vd_recuo` (rotação x negativa = sobe)"""
    sobe, dur, graus, puxa = COICE[nome]
    k = passada("v.vd_t", sobe, dur)
    if nome == "revolver_engrenagens":   # a descarga são seis coices seguidos
        k = f"({k} + (v.vd_d < 0.66 ? {passada('math.mod(v.vd_d, 0.11)', .035, .11)} * 0.8 : 0.0) + (v.vd_d >= 0.66 ? {passada('(v.vd_d - 0.66)', .05, .34)} : 0.0))"
    total, inclina, gira, leva, treme = RECARGA_1P[nome]
    env = f"(v.vd_r < {total} ? math.clamp(math.min(v.vd_r / 0.25, ({total} - v.vd_r) / 0.25), 0.0, 1.0) : 0.0)"
    pos = G["na_mao"]([(k, puxa, None), (env, leva, None), (env, (treme, treme, 0), ("math.sin(v.vd_r * 1100.0)", "math.sin(v.vd_r * 700.0)", "0.0"))])
    return {"loop": True, "bones": {"mao": {"position": pos}, "vd_recuo": {"rotation": [f"{k} * -{graus} - {env} * {inclina}", f"{env} * {gira}", 0]}}}


def gestos(nome, m):
    u = m.u
    B = {}
    if nome == "arco_roldanas":
        recuo = min(17, V.ARCO_Y * .55, 11 / u - V.ARCO_CORDA)
        ang = math.degrees(math.atan(recuo / V.ARCO_Y))
        for o, s in (("vd_corda_s", 1), ("vd_corda_i", -1)):
            B[o] = {"rotation": [f"v.puxa * {r4(s * ang)}", 0, 0], "scale": [1, f"1.0 / math.cos(v.puxa * {r4(ang)})", 1]}
        B["vd_flecha"] = {"position": [0, 0, f"v.puxa * {r4(recuo * u)}"], "scale": "v.puxa > 0.02 ? 1.0 : 0.0"}
        B["vd_roda_s"] = {"rotation": ["v.puxa * -140.0", 0, 0]}
        B["vd_roda_i"] = {"rotation": ["v.puxa * 140.0", 0, 0]}
    if nome == "besta_manivela":
        ang = math.degrees(math.atan(V.BESTA_PUXA / V.BESTA_PONTA))
        for o, s in (("vd_corda_s", 1), ("vd_corda_i", -1)):
            # o sinal puxa o meio para TRÁS, até a noz (com o contrário a corda armada ficava curvada para a frente)
            B[o] = {"rotation": [0, 0, f"v.vd_corda * {r4(-s * ang)}"], "scale": [f"1.0 / math.cos(v.vd_corda * {r4(ang)})", 1, 1]}
        B["vd_virote"] = {"scale": "(v.vd_corda > 0.95) ? 1.0 : 0.0"}
        B["vd_manivela"] = {"rotation": ["(v.vd_ang_s ?? 0.0) + (v.vd_r < 2.5 ? math.clamp((v.vd_r - 0.4) / 1.8, 0.0, 1.0) * 1440.0 : 0.0)", 0, 0]}
        B["vd_pente"] = {"position": [0, 0, f"-{r4(.9 * u)} * v.vd_n + (v.vd_r > 0.3 && v.vd_r < 2.2 ? math.sin((v.vd_r - 0.3) * 95.0) * {r4(3.0 * u)} : 0.0)"]}
        B["vd_recuo"] = {"rotation": ["v.vd_r < 2.5 ? math.sin(math.clamp(v.vd_r / 2.5, 0.0, 1.0) * 180.0) * 7.0 : 0.0", 0, 0]}
    if nome == "revolver_engrenagens":
        B["vd_recuo"] = {"position": [0, 0, f"-v.vd_env * {r4(3.0 * u)}"], "rotation": ["-v.vd_env * 8.0", 0, "v.vd_env * 24.0"]}
        B["vd_tambor"] = {"rotation": [0, "v.vd_ang_s ?? 0.0", 0], "position": [f"v.vd_env * {r4(3.2 * u)}", 0, f"v.vd_env * -{r4(1.2 * u)}"]}
        for o in ("vd_engr", "vd_engr2"):
            B[o] = {"rotation": ["(v.vd_ang_s ?? 0.0) * 1.0", 0, 0], "position": [f"v.vd_env * {r4(3.2 * u)}", 0, f"v.vd_env * -{r4(1.2 * u)}"]}
        B["vd_cao"] = {"rotation": [f"(v.vd_t < 0.1 ? 0.0 : (v.vd_t < 0.45 ? math.sin((v.vd_t - 0.1) * 514.0) * 38.0 : 0.0)) + (v.vd_d < 1.0 ? math.abs(math.sin(v.vd_d * 1080.0)) * 34.0 : 0.0)", 0, 0]}
    if nome == "arpao_vapor":
        B["vd_recuo"] = {"rotation": ["v.vd_r < 6.0 && v.vd_r > 0.4 ? math.sin(v.vd_r * 1500.0) * 0.5 : 0.0", 0, 0]}
        B["vd_arpao"] = {"scale": "v.vd_fora > 0.5 ? 0.0 : 1.0"}
        for o in ("vd_carretel_e", "vd_carretel_d", "vd_rolo"):
            B[o] = {"rotation": ["v.vd_giro", 0, 0]}
        B["vd_valvula"] = {"rotation": [0, "v.vd_r < 6.0 ? v.vd_r * 260.0 : 0.0", 0]}
        for i in range(3):
            # jato fino que sai de lado e some em 0,38 s: nunca vira bola na frente da vista
            f = f"math.mod(v.vd_r * 2.6 + {r4(i / 3)}, 1.0)"
            B[f"vd_vapor{i}"] = {"scale": f"(v.vd_r > 0.5 && v.vd_r < 5.6) ? math.sin({f} * 180.0) : 0.0", "position": [f"{f} * {r4(5.0 * u)}", f"-{f} * {r4(1.5 * u)}", f"{f} * {r4(1.5 * u)}"]}
    if nome == "morteiro_mao":
        B["vd_recuo"] = {"rotation": ["v.vd_env * 26.0", 0, "v.vd_env * -18.0"]}
        B["vd_mandibula"] = {"rotation": [f"32.0 * {coice('v.vd_t', .05, .6)} + v.vd_env * 24.0", 0, 0]}
        B["vd_culatra"] = {"rotation": ["v.vd_env * 62.0", 0, 0]}
    return {"loop": True, "bones": B}


# ------------------------------------------------------------------ pacote
def modelo(G, nome, Arm):
    RP = G["RP"]
    m = V.ARMAS[nome]()
    cor, mer, uvs, lado = atlas(m.C, sum(map(ord, nome)))
    idg, TX = f"fendas_arma_{nome}", RP / "textures/entity/armas"
    ACT = atos()
    G["grava"](RP / f"models/entity/{idg}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{idg}", "texture_width": lado, "texture_height": lado, "visible_bounds_width": 5, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": G["OSSOS"] + [{"name": "mao", "parent": "rightItem", "pivot": list(G["PUNHO"])},
                               {"name": "arma", "parent": "mao", "pivot": list(G["PUNHO"]), "rotation": [G["deita"](Arm), 0, 0]}] + geo_ossos(G, nome, m, uvs)}]})
    TX.mkdir(parents=True, exist_ok=True)
    Image.fromarray(cor).save(TX / f"{nome}.png"); Image.fromarray(mer).save(TX / f"{nome}_mer.png")
    G["grava"](TX / f"{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": nome, "metalness_emissive_roughness": f"{nome}_mer"}})
    ini, pre = estado(G, nome, ACT)
    an = f"animation.fendas_vapor.{nome}"
    G["VAPOR_ANIMS"][an] = gestos(nome, m)
    # o coice só existe em 1ª pessoa: em 3ª quem dá é o clipe do corpo (senão dobrava)
    eu = {"coice": f"{an}.primeira"} if nome in COICE else {"vivo": "animation.fendas_arma.arco_fp"}
    if nome in COICE: G["VAPOR_ANIMS"][f"{an}.primeira"] = primeira_pessoa(G, nome)
    G["grava"](RP / f"attachables/{nome}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": Arm["item"], "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
        "textures": {"default": f"textures/entity/armas/{nome}", "enchanted": "textures/misc/enchanted_item_glint"}, "geometry": {"default": f"geometry.{idg}"},
        "animations": {"primeira": f"animation.fendas_arma.{G['nome1'](Arm)}", "mexe": an, **eu},
        "scripts": {"initialize": ini, "pre_animation": pre, "animate": [{"primeira": "context.is_first_person == 1.0"}, "mexe", {next(iter(eu)): "context.is_first_person == 1.0"}]},
        "render_controllers": ["controller.render.item_default"]}}})
    d = RP / "textures/items"; d.mkdir(parents=True, exist_ok=True)
    VI.icone(nome).save(d / f"{nome}.png")
    G["grava"](RP / "animations/fendas_vapor.animation.json", {"format_version": "1.8.0", "animations": G["VAPOR_ANIMS"]})
    print(nome, len(m.C), "caixas, atlas", lado)


def liga(G):
    G["VAPOR_ANIMS"] = {}
    for nome, pose in POSE.items():
        alvo, cima, face, vira, esc = pose
        G["POSE1"][f"vd_{nome}"] = (na_conta(alvo), cima, face, vira, esc)
        m = V.ARMAS[nome]()
        ys = [c["ate"][1] for c in m.C if c["osso"] != "vd_flecha"]
        G["ARMAS"][nome] = {"item": f"fendas:{nome}", "icone": nome, "ponta": r4(max(ys) * m.u), "primeira": f"vd_{nome}", "vapor": True, "caixas": V.ARMAS[nome]}
    antes = G["modelo3d"]
    G["modelo3d"] = lambda nome, A: modelo(G, nome, A) if A.get("vapor") else antes(nome, A)
    municao = G["municao"]

    def com_flechas():
        municao()
        d = G["RP"] / "textures/items"
        for n in ("flecha_fogo", "flecha_gelo", "flecha_fumaca"):
            VI.icone(n).save(d / f"{n}.png")
    G["municao"] = com_flechas
