"""Gesto dos instrumentos, no caminho do das varinhas (varinhas_gesto.py): `mao` > gv0 > gv > gv1 > `arma`, e o attachable lê
`fendas:conj`, `fendas:conj_t` e `fendas:conjura`. Vale em 1ª e em 3ª pessoa (as partes soltas tocam nas duas).

Estados em v.fendas_bd_e: 0 repouso, 1 juntando, 2 soltando, 3 desfeita, 4 sustentando (laço enquanto toca).
Golpe: as regras gravam `fendas:act` (229..232 toca_*, 233..236 forte_*) e alternam `fendas:act_n`; cada troca recomeça o gesto.
Enquanto esse sinal não chega, o balanço do braço do dono (v.attack_time) faz o mesmo, agachado = forte."""
import varinhas_gesto as vg

V = "v.fendas_bd_"
TOCA, FORTE = 229, 233   # primeiros índices de toca_* e forte_* em combat/anim.ts ACTS (violino, tambores, sinos, harpa)
PREPARO = 0.9            # o golpe forte arma até aqui e solta
DUR_SOLTA, DUR_CAI, DUR_TOQUE = .75, .7, .42
ANIM = "animation.fendas_bardo.{}"


def pre():
    e, t, c, n = V + "e", V + "t", V + "c", V + "n"
    L = [f"{c} = c.owning_entity -> q.property('fendas:conj');",
         f"{n} = c.owning_entity -> q.property('fendas:conj_t');",
         f"{V}mao = c.item_slot == 'main_hand';",
         f"{V}junta = {V}mao > 0.5 && {c} > 0 && {n} > 0 && {n} <= 200;",
         f"{V}solta = {V}mao > 0.5 && {n} > 200;",
         f"{V}cont = {V}mao > 0.5 && {c} > 0 && {n} == 0;",
         f"{V}novo = {V}junta && {e} != 1 ? 1.0 : (({V}solta && {V}ant < 0.5) ? 2.0 : (({e} == 1 && !{V}junta && !{V}solta) ? ({V}cont ? 4.0 : 3.0) : "
         f"(({e} == 2 && {t} >= {DUR_SOLTA}) ? ({V}cont ? 4.0 : 0.0) : (({e} == 3 && {t} >= {DUR_CAI}) ? 0.0 : (({e} == 4 && !{V}cont) ? 0.0 : (({e} == 0 && {V}cont) ? 4.0 : {e}))))));",
         f"{V}ant = {V}solta ? 1.0 : 0.0;",
         f"{t} = {V}novo != {e} ? 0.0 : {t} + query.delta_time;",
         f"{e} = {V}novo;",
         f"{V}forca = {c} > 0 ? math.mod({c} - 1.0, 5.0) : ({n} > 200 ? math.mod({n} - 201.0, 5.0) : {V}forca);",
         # golpe: toque curto ou golpe forte, pelo ato das regras ou, sem ele, pelo balanço do braço
         f"{V}an = c.owning_entity -> q.property('fendas:act_n');",
         f"{V}act = c.owning_entity -> q.property('fendas:act');",
         f"{V}novo_act = {V}mao > 0.5 && {V}an_ant >= 0.0 && {V}an != {V}an_ant && {V}act >= {TOCA} && {V}act < {FORTE + 4};",
         f"{V}desiste = {V}an_ant >= 0.0 && {V}an != {V}an_ant && {V}act < 0.5;",
         f"{V}an_ant = {V}an;",
         f"{V}sinal = {V}novo_act ? 1.0 : {V}sinal;",
         f"{V}braco = c.owning_entity -> v.attack_time;",
         f"{V}agachado = c.owning_entity -> q.is_sneaking;",
         f"{V}swing = {V}mao > 0.5 && {V}sinal < 0.5 && {V}braco > 0.0 && {V}braco_ant <= 0.0;",
         f"{V}braco_ant = {V}braco;",
         f"{V}bate = ({V}novo_act && {V}act < {FORTE}) || ({V}swing && !{V}agachado);",
         f"{V}arma = ({V}novo_act && {V}act >= {FORTE}) || ({V}swing && {V}agachado && {V}tf > 1.6);",
         f"{V}tq = {V}bate ? 0.0 : {V}tq + query.delta_time;",
         f"{V}tf = {V}arma ? 0.0 : (({V}bate || {V}desiste) ? 9.0 : {V}tf + query.delta_time);",
         # o som do toque sai em 0,15 s
         f"{V}q = math.clamp({V}tq / 0.15, 0.0, 1.0) * math.clamp(1.0 - ({V}tq - 0.2) / {DUR_TOQUE - .2:.2f}, 0.0, 1.0);",
         f"{V}u = math.clamp({V}tf / {PREPARO}, 0.0, 1.0);",
         f"{V}carga = {V}tf < {PREPARO} ? {V}u * {V}u : 0.0;",
         f"{V}soco = math.clamp(({V}tf - {PREPARO - .03:.2f}) / 0.05, 0.0, 1.0) * math.clamp(1.0 - ({V}tf - {PREPARO + .08:.2f}) / 0.45, 0.0, 1.0);",
         # envelopes: quanto toca, o acento de soltar e a queda mole
         f"{V}alvo = ({e} == 1 || {e} == 4) ? 1.0 : ({e} == 2 ? math.clamp(1.0 - ({t} - 0.45) / 0.3, 0.0, 1.0) : 0.0);",
         f"{V}s = {V}s + ({V}alvo - {V}s) * math.min(1.0, query.delta_time * 11.0);",
         f"{V}toca = math.max(math.max({V}s, {V}q), math.max({V}carga, {V}soco));",
         f"{V}k = {e} == 2 ? math.clamp({t} / 0.07, 0.0, 1.0) * math.clamp(1.0 - ({t} - 0.1) / 0.55, 0.0, 1.0) * (0.7 + 0.2 * {V}forca) : math.max({V}q * 0.55, {V}soco * 1.45);",
         f"{V}g = math.clamp({t} / 0.2, 0.0, 1.0);",
         f"{V}m = {e} == 3 ? {V}g * {V}g * (1.0 - math.clamp(({t} - 0.35) / 0.35, 0.0, 1.0)) : 0.0;",
         # força maior = gesto maior e um pouco mais rápido; juntando, acelera
         f"{V}a = {V}tf < 1.4 ? 1.35 : 0.75 + 0.16 * {V}forca;",
         f"{V}p = {e} == 1 ? math.clamp({t} * 20.0 / math.max(1.0, {n}), 0.0, 1.0) : 0.5;",
         f"{V}f = {V}bate && {V}s < 0.1 ? 0.0 : {V}f + query.delta_time * {V}toca * (520.0 + 70.0 * {V}forca) * (0.7 + 0.6 * {V}p);",
         f"{V}l = {V}l + query.delta_time;",
         f"{V}w = {V}toca * {V}a * (1.0 - {V}m);",
         f"{V}hit_a = {V}w * math.max(0.0, math.sin({V}f)) + {V}k;",
         f"{V}hit_b = {V}w * math.max(0.0, -math.sin({V}f)) + {V}k;"]
    return L


def iniciais():
    z = ["e", "t", "ant", "forca", "c", "n", "s", "f", "l", "toca", "k", "m", "a", "w", "q", "hit_a", "hit_b"]
    return [f"{V}{n} = 0.0;" for n in z + ["sinal", "braco_ant", "carga", "soco"]] + [f"{V}an_ant = -1.0;", f"{V}tq = 9.0;", f"{V}tf = 9.0;"]


def ossos(G, A, soltos):
    return vg.ossos(G, A, soltos)


# ---------------------------------------------------------------- o que cada um faz
T, W, K, M, F, L_, C = V + "toca", V + "w", V + "k", V + "m", V + "f", V + "l", V + "carga"


def _corpo(x="0.0", y="0.0", z="0.0", a="0.0", b="0.0"):
    """o instrumento inteiro (osso gv, eixos da câmera): flutua, avança no acento e cai mole quando a conjuração se desfaz"""
    return {"position": [f"{x} + {M} * 0.8 + {C} * 0.2 * math.sin({L_} * 2600.0)", f"{y} + 0.35 * math.sin({L_} * 130.0) + {K} * 0.7 - {M} * 3.0 + {C} * 1.8", f"{z} + {K} * 1.5 - {C} * 1.0"],
            "rotation": [f"{a} - {M} * 14.0 + {C} * 14.0", "context.is_first_person == 1.0 ? 46.0 : 0.0", f"{b} + {M} * 34.0"]}


def violino():
    serra = f"math.sin({F} * 0.62)"
    B = {"gv": _corpo(a=f"-{T} * 7.0 - {K} * 9.0", b=f"{W} * 14.0 + {K} * 8.0 + {W} * {serra} * 2.5"),
         # em repouso o arco fica em pé ao lado; tocando, deita sobre o cavalete e corre ao longo de si
         "arco": {"position": [f"-7.8 * (1.0 - {T}) + {T} * {serra} * 2.6 * {V}a * (1.0 - {M}) - {K} * 3.6",
                               f"{T} * {serra} * 0.7 * {V}a + {K} * 1.6 - {M} * 2.0 + 0.3 * math.sin({L_} * 130.0 + 70.0) * (1.0 - {T})", f"-{K} * 0.8"],
                  "rotation": [0.0, 0.0, f"2.0 * (1.0 - {T}) - 76.0 * {T} - {M} * 25.0"]}}
    for i in range(3):
        B[f"corda{i}"] = {"position": [f"{W} * 0.16 * math.sin({L_} * 2900.0 + {i * 120}.0)", 0.0, 0.0],
                          "scale": [f"1.0 + ({W} + {K}) * 1.6 * math.abs(math.sin({L_} * 1900.0 + {i * 70}.0))", 1.0, 1.0]}
    return B


def tambores():
    ha, hb = V + "hit_a", V + "hit_b"
    B = {"gv": _corpo(y=f"-({ha} + {hb}) * 0.28", b=f"({hb} - {ha}) * 3.0", a=f"-{K} * 6.0")}
    for k, h, s in (("a", ha, 1), ("b", hb, -1)):
        h1 = f"math.min(1.25, {h})"
        # em repouso a baqueta paira; tocando, sobe e desce batendo na pele
        B[f"baqueta_{k}"] = {"position": [0.0, f"{T} * 0.9 - {h1} * 1.7 - {M} * 2.5", 0.0],
                             "rotation": [0.0, 0.0, f"{s} * ({T} * 17.0 - {h1} * 40.0 + {M} * 30.0) + {s} * 3.0 * math.sin({L_} * 130.0) * (1.0 - {T})"]}
        B[f"pele_{k}"] = {"position": [0.0, f"-{h1} * 0.35 + {h1} * 0.25 * math.sin({L_} * 2600.0)", 0.0],
                          "scale": [f"1.0 + {h1} * 0.07 * math.sin({L_} * 2100.0)", f"1.0 + {h1} * 0.8 * math.abs(math.sin({L_} * 1700.0))", f"1.0 + {h1} * 0.07 * math.sin({L_} * 2100.0)"]}
        B[f"tambor_{k}"] = {"position": [0.0, f"-{h1} * 0.4", 0.0]}
    return B


def sinos():
    B = {"gv": _corpo(a=f"-{K} * 16.0 + {W} * 3.0 * math.sin({F} * 0.5)", b=f"{W} * 7.0 * math.sin({F} * 0.5 + 90.0)")}
    for i in range(5):
        B[f"sino{i}"] = {"rotation": [f"-{K} * 34.0 * math.abs(math.sin({L_} * 700.0 + {i * 25}.0))", 0.0,
                                      f"3.5 * math.sin({L_} * 110.0 + {i * 63}.0) + {W} * 34.0 * math.sin({F} * 0.6 + {i * 72}.0) + {K} * 40.0 * math.sin({L_} * 900.0 + {i * 40}.0)"],
                         "scale": [f"1.0 + {K} * 0.16", f"1.0 + {K} * 0.16", f"1.0 + {K} * 0.16"]}
    return B


def harpa():
    B = {"gv": _corpo(a=f"-{T} * 5.0 - {K} * 8.0", b=f"-{W} * 8.0 + {W} * 2.0 * math.sin({F} * 0.5)")}
    for i in range(5):
        onda = f"math.max(0.0, math.sin({F} * 0.8 - {i * 58}.0))"
        p = f"math.min(1.0, {W} * {onda} + {K} * 0.6)"
        B[f"corda{i}"] = {"position": [f"{p} * 0.45 * math.sin({L_} * 2400.0 + {i * 50}.0)", 0.0, f"-{p} * 1.3"],
                          "scale": [f"1.0 + {p} * 1.5", 1.0, 1.0]}
    for i in range(2):
        B[f"fio{i}"] = {"rotation": [0.0, 0.0, f"4.0 * math.sin({L_} * 100.0 + {i * 160}.0) + {W} * 14.0 * math.sin({F} * 0.5 + {i * 120}.0)"],
                        "scale": [1.0, f"1.0 + {T} * 0.22 + {K} * 0.55 - {M} * 0.2", 1.0]}
    return B


GESTOS = {"violino_tempestade": violino, "tambores_tempestade": tambores, "sinos_carrilhao": sinos, "harpa_fiandeira": harpa}


def liga_attachable(G, nome):
    """acrescenta o gesto à descrição do attachable (depois de `efeitos`, que já pôs CONJURA no pre_animation)"""
    f = G["RP"] / "animations/fendas_bardo.animation.json"
    d = __import__("json").loads(f.read_text()) if f.exists() else {"format_version": "1.8.0", "animations": {}}
    an = ANIM.format(nome)
    d["animations"][an] = {"loop": True, "bones": GESTOS[nome]()}
    # como nas varinhas: em 3ª pessoa o braço erguido levaria o instrumento ao rosto; ele tomba junto
    d["animations"][ANIM.format("aponta")] = {"loop": True, "bones": {"arma": {"rotation": [75, 0, 0]}}}
    # em 3ª pessoa o instrumento flutua para fora da mão, ou cobre o peito e o rosto
    d["animations"][ANIM.format("fora")] = {"loop": True, "bones": {"arma": {"position": [-4.6, 0.0, -1.0]}}}
    G["grava"](f, d)
    ap = G["RP"] / f"attachables/{nome}.json"
    a = __import__("json").loads(ap.read_text())
    desc = a["minecraft:attachable"]["description"]
    desc["animations"].update(gesto=an, aponta=ANIM.format("aponta"), fora=ANIM.format("fora"))
    sc = desc["scripts"]
    sc["initialize"] = sc["initialize"] + iniciais()
    sc["pre_animation"] = [x.replace("* 0.2;", "* math.min(1.0, query.delta_time * 13.0);") for x in sc["pre_animation"]] + pre()
    sc["animate"] += ["gesto", {"fora": "context.is_first_person != 1.0"}, {"aponta": "context.is_first_person == 1.0 ? 0.0 : (v.fendas_conj ?? 0.0)"}]
    G["grava"](ap, a)
