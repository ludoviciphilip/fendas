#!/usr/bin/python3
"""v0.13.12: modelos 3D das armas na mão (attachables), a partir da pixel art de art/armas/<id>_{frente,costas}.png.
Cada pixel vira um quadradinho com espessura própria (função `fundo`), juntado em caixas. A arma entra no esqueleto do jogador,
presa ao rightItem, na mesma direção que addon/scripts/lamina.py usa: rastro e golpes continuam valendo.
Arma nova: dois PNG, uma linha em ARMAS e a função de espessura."""
import json, math, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

RAIZ = Path(__file__).resolve().parents[2]
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else RAIZ / "addon"
RP, ARTE = ADDON / "RP", RAIZ / "art/armas"
SOBE = 2.0  # px do fim do braço (FIST de anim_eval.py) até o meio da mão: em 0, o cabo ficava na frente dela
PUNHO, INCLINA = (-6.0, 12.0 + SOBE, 0.0), 26  # inclinação igual a _EL (lamina.py)
# "ponta" em ARMAS: px do punho à ponta. gen_blade_paths.py leva a medida para o rastro (MEDIDA)


def cor(p):
    r, g, b = (int(v) for v in p[:3])
    if b > 90 and b > r * 1.9 and g > 120: return "ciano"
    if b > r * 1.7 and b < 130 and r < 60: return "noite"
    if r > b * 1.35 and r > 95: return "ouro"
    return "outro"


def ferro(S, j, i):
    meio = 13
    d = abs(i - meio)
    if j < 55: return (1, 1) if d >= 3 else (1.7, 1.7) if d else (.9, .9)
    if j < 60: return (2.8, 2.8) if d <= 3 else (2.1, 2.1) if d <= 8 else (1.6, 1.6)
    azul = S[j, i, 2] > S[j, i, 0] * 1.15
    if azul: return (2.6, 2.6) if d <= 3 else (.8, .8)
    if j < 77: return (2, 2) if d <= 1 else (1.6, 1.6)
    return (3, 3) if d <= 2 else (2.3, 2.3)


def celeste(S, j, i):
    d = abs(i - 9)
    c = cor(S[j, i])
    if j >= 74: return (2.6, 2.6) if d <= 2 else (1.9, 1.9)
    if j >= 63: return (1.9, 1.9) if d <= 1 else (1.4, 1.4)
    if j >= 52 and d <= 3: return (4.2, 3) if c == "ciano" and d <= 1 else (3.3, 3.3)
    if c == "noite" or c == "ciano" and d <= 2: return (1, 1)
    if c == "ouro": return (2, 2) if d > 3 else (1.9, 1.9)
    if j >= 39 and d >= 5: return (1.3, 1.3) if (i + j) % 3 else (1, 1)
    return (.7, .7) if d >= 4 else (1.2, 1.2)


ARMAS = {
    "espada_ferro": {"item": "minecraft:iron_sword", "punho": 69, "fundo": ferro, "ponta": 21.0, "icone": "iron_sword", "metal": 150},
    "espada_celeste": {"item": "fendas:celeste_sword", "punho": 69, "fundo": celeste, "ponta": 23.0, "icone": "celeste_sword", "metal": 170, "brilha": True},
}

# mesma forma da de ferro (art/armas/materiais.py): item, ícone, brilho metálico, aspereza
_F = np.asarray(Image.open(ARTE / "espada_ferro_frente.png").convert("RGBA"))
for _n, (_i, _t, _m, _a) in {
    "madeira": ("wooden", "wood", 0, 225), "pedra": ("stone", "stone", 0, 205), "cobre": ("copper", "copper", 150, 115),
    "ouro": ("golden", "gold", 200, 80), "diamante": ("diamond", "diamond", 60, 50), "netherite": ("netherite", "netherite", 130, 110),
}.items():
    ARMAS[f"espada_{_n}"] = {"item": f"minecraft:{_i}_sword", "punho": 69, "fundo": lambda S, j, i: ferro(_F, j, i), "ponta": 21.0,
                             "icone": f"{_t}_sword", "metal": _m, "aspereza": _a}
    ARMAS[f"machado_{_n}"] = {"item": f"minecraft:{_i}_axe", "icone": f"{_t}_axe", "metal": _m, "aspereza": _a}
ARMAS["machado_ferro"] = {"item": "minecraft:iron_axe", "icone": "iron_axe", "metal": 150, "aspereza": 110}


def machado(S, j, i):
    """fio fino, lâmina que engrossa até o bloco do olho; `machado.py` desenha as partes"""
    k = _MAPA[j][i]
    e = {"f": .6 if i < 2 else .9, "b": 1.3, "g": 1.9, "o": 3.4, "n": 2.3, "c": 2.1, "l": 2.3, "a": 2.6, "p": 3, "r": 3.2, "R": 3.2}[k]
    if j > 50 and k in "rR": e = 2.9 if j < 69 else 3.5
    return e, e


sys.path.insert(0, str(ARTE))
import machado as _mach
_MAPA = _mach.forma()
for _k, _v in ARMAS.items():
    if _k.startswith("machado_"): _v.update(punho=58, fundo=machado, ponta=17.7, eixo=_mach.EIXO + .5, primeira="machado")


# adaga e alabarda (art/armas/hastes.py), itens do mod nos sete materiais
import hastes as _has

VANILLA = {"madeira": "wooden", "pedra": "stone", "cobre": "copper", "ferro": "iron", "ouro": "golden", "diamante": "diamond", "netherite": "netherite"}


def _haste(arma):
    G, esp = _has.forma(arma), _has.FORMATO[arma]["esp"]
    return lambda S, j, i: (esp[G[j][i]],) * 2


for _arma, _f in _has.FORMATO.items():
    _fundo = _haste(_arma)
    for _n, _m, _a in (("madeira", 0, 225), ("pedra", 0, 205), ("cobre", 150, 115), ("ferro", 150, 110), ("ouro", 200, 80), ("diamante", 60, 50), ("netherite", 130, 110)):
        _v = VANILLA[_n]
        ARMAS[f"{_arma}_{_n}"] = {"item": f"minecraft:{_v}_spear" if _arma == "lanca" else f"fendas:{_arma}_{_n}", "icone": f"spear/{dict(wooden='wood', golden='gold').get(_v, _v)}_spear" if _arma == "lanca" else f"{_arma}_{_n}", "metal": _m, "aspereza": _a, "punho": _f["punho"], "fundo": _fundo,
                                  "ponta": _f["ponta"], "eixo": _f["eixo"] + .5, "primeira": {"alabarda": "machado", "adaga": "curta"}.get(_arma, "primeira")}


# espada curta, machadinha e tridente (0.13.48): mesmo molde das hastes, cada um no seu arquivo
import espada_curta as _cur, machadinha as _mcd, tridente as _tri


def _molde(G, esp): return lambda S, j, i: (esp[G[j][i]],) * 2


for _mod, _arma, _pri in ((_cur, "espada_curta", "media"), (_mcd, "machadinha", "machadinha")):
    _f = _mod.FORMATO.get(_arma, _mod.FORMATO)
    _g = _mod.forma(); _g = _g[0] if isinstance(_g, tuple) else _g   # machadinha.py devolve (partes, tons)
    for _n, _m, _a in (("madeira", 0, 225), ("pedra", 0, 205), ("cobre", 150, 115), ("ferro", 150, 110), ("ouro", 200, 80), ("diamante", 60, 50), ("netherite", 130, 110)):
        ARMAS[f"{_arma}_{_n}"] = {"item": f"fendas:{_arma}_{_n}", "icone": f"{_arma}_{_n}", "metal": _m, "aspereza": _a, "punho": _f["punho"], "ponta": _f["ponta"],
                                  "eixo": _f["eixo"] + .5, "fundo": _molde(_g, _f["esp"]), "primeira": _pri}
_f = _tri.FORMATO["tridente"]
ARMAS["tridente"] = {"item": "minecraft:trident", "icone": "trident", "metal": 150, "aspereza": 120, "punho": _f["punho"], "ponta": _f["ponta"], "eixo": _f["eixo"] + .5,
                     "fundo": _molde(_tri.forma("tridente"), _f["esp"]), "primeira": "primeira"}

import machado_runico as _run
_MAPA_R = _run.forma()


def runico(S, j, i):
    k = _MAPA_R[j][i]
    if k == "r": e = 1.0 if i < 26 else .9            # sulco: afunda no aço
    elif k == "R": e = 3.5                            # luz no fundo da rachadura
    elif k in "fF": e = .6 if (i == 0 or _MAPA_R[j][i - 1] == "." if k == "f" else i == _run.W - 1 or _MAPA_R[j][i + 1] == ".") else 1.0
    else: e = {"b": 1.5, "B": 1.4, "o": 4.2, "z": 3.1, "c": 2.4, "l": 2.7, "p": 3.5}[k]
    return e, e


ARMAS["machado_runico"] = {"item": "fendas:runic_axe", "icone": "runic_axe", "metal": 120, "punho": 55, "fundo": runico, "ponta": 19.5, "eixo": _run.EIXO + .5,
                           "primeira": "machado", "brilha": True}

# redondas: caixas 3D (art/armas/redondas.py), sem desenho plano
import redondas as _red
ARMAS["lanca_ventos"] = {"item": "fendas:gale_spear", "icone": "gale_spear", "metal": 120, "caixas": _red.lanca_ventos, "topo": 84, "ponta": 26.5}
ARMAS["maca_aurora"] = {"item": "fendas:dawn_mace", "icone": "dawn_mace", "metal": 140, "caixas": _red.maca_aurora, "topo": 60.5, "ponta": 18.6}
for _n, _m, _a in (("madeira", 0, 225), ("pedra", 0, 205), ("cobre", 150, 115), ("ferro", 150, 110), ("ouro", 200, 80), ("diamante", 60, 50), ("netherite", 130, 110), ("nucleo", 130, 120)):
    ARMAS[f"maca_{_n}"] = {"item": "minecraft:mace" if _n == "nucleo" else f"fendas:maca_{_n}", "icone": "mace" if _n == "nucleo" else f"maca_{_n}", "metal": _m, "aspereza": _a,
                           "caixas": _red.maca, "topo": 46.6, "ponta": 15.4, "material": _n}


# arcos e armas de fogo (0.13.30)
import distancia as _dis
for _n, _t, _p in (("arco_curto", 22, 11.5), ("arco_longo", 41, 21.0), ("arco_comum", 30, 15.5)):
    ARMAS[_n] = {"item": "minecraft:bow" if _n == "arco_comum" else f"fendas:{_n}", "icone": "bow_standby" if _n == "arco_comum" else _n, "metal": 120, "caixas": getattr(_dis, _n), "topo": _t, "ponta": _p, "primeira": "arco"}
for _n, _t, _p in (("mosquete", 68, 23.0), ("bacamarte", 42, 14.5), ("pistola", 28, 10.0), ("rifle_bobina", 65, 22.0), ("repetidor", 47, 16.0)):
    ARMAS[_n] = {"item": f"fendas:{_n}", "icone": _n, "metal": 150, "caixas": getattr(_dis, _n), "topo": _t, "ponta": _p, "primeira": "pistola" if _n == "pistola" else "fogo"}
# 0 solto, 1 puxado: o arco comum chega ao fim em 1 s; os do mod, no tempo de cada um (src/combat/distancia.ts)
PUXA = "v.puxa = query.main_hand_item_use_duration > 0.0 ? math.clamp((query.main_hand_item_max_duration - query.main_hand_item_use_duration + query.frame_alpha) / 18.0, 0.0, 1.0) : 0.0;"


def puxa(nome):
    """a corda dobra no meio e leva a flecha; cada metade gira na sua ponta e estica"""
    A = ARMAS[nome]; H, zt = _dis.CORDA[nome]; u = A["ponta"] / A["topo"]
    # o meio da corda para a 11 px do punho: além disso ela atravessa o peito de quem puxa (vídeo do Luis, 24/12)
    recuo = min(17, H * .55, 11 / u - zt)
    ang = math.degrees(math.atan(recuo / H))
    # estica 1/cos: as duas metades se encontram no meio em qualquer ponto da puxada, não só nas pontas
    g = lambda s: {"rotation": [f"v.puxa * {round(s * ang, 2)}", 0, 0], "scale": [1, f"1.0 / math.cos(v.puxa * {round(ang, 2)})", 1]}
    return {"loop": True, "bones": {"corda_s": g(SINAL), "corda_i": g(-SINAL), "flecha": {"position": [0, 0, f"v.puxa * {round(recuo * u, 2)}"], "scale": "v.puxa > 0.02 ? 1.0 : 0.0"}}}


SINAL = 1


# 1ª pessoa dos arcos (0.16.11): o corpo fica parado; o arco é que se aproxima do centro ao puxar, treme cheio e dá o tranco ao soltar
ARCO_INI = ["v.puxa = 0.0;", "v.puxa_ant = 0.0;", "v.perto = 0.0;", "v.solta = 9.0;", "v.tempo = 0.0;"]
ARCO_PRE = ["v.solta = (v.puxa_ant > 0.2 && v.puxa <= 0.0) ? 0.0 : v.solta + query.delta_time;", "v.puxa_ant = v.puxa;",
            "v.perto = v.perto + (v.puxa - v.perto) * math.min(1.0, query.delta_time * 16.0);", "v.tempo = v.tempo + query.delta_time;"]
ARCO_PERTO, ARCO_TREME, ARCO_TRANCO = (-3.2, 3.0, 0), (.09, .07, 0), (-.9, .7, 2.4)   # px do modelo na câmera (x direita, y cima, z frente)
# puxando, o arco também sobe: o punho fica na borda de baixo e a flecha encaixada entra na tela


def na_mao(partes):
    """[(fator molang, (x, y, z) na câmera, ondas por eixo | None)] -> posição do osso `mao`: o deslocamento é pensado na tela e
    levado para o espaço do braço (a mesma pose de `primeira`)"""
    from render_geo import rot_matrix as rm
    M = rm(-95, -45, -115)
    pos = []
    for eixo in range(3):
        termos = []
        for base, d, onda in partes:
            for c in range(3):
                peso = float(M[c, eixo]) * d[c]     # M.T @ d, componente por componente
                if abs(peso) < .005: continue
                termos.append(f"{base} * {round(peso, 3)}" + (f" * {onda[c]}" if onda else ""))
        pos.append(" + ".join(termos) or 0.0)
    return pos


def arco_fp():
    x = "math.clamp((v.solta - 0.04) / 0.22, 0.0, 1.0)"
    k = f"(v.solta < 0.04 ? v.solta / 0.04 : math.pow(1.0 - {x}, 2.0) * math.cos({x} * 270.0))"
    cheio = "(v.puxa >= 1.0 ? 1.0 : 0.0)"
    pos = na_mao([("v.perto", ARCO_PERTO, None), (k, ARCO_TRANCO, None), (cheio, ARCO_TREME, ("math.sin(v.tempo * 3100.0)", "math.sin(v.tempo * 4300.0)", "0.0"))])
    return {"loop": True, "bones": {"mao": {"position": pos}, "arma": {"rotation": [f"{k} * -10.0", 0, 0]}}}

# arsenal (0.13.33/34): tiradas do concept (art/armas/arsenal.py). `teto` = meia espessura máxima por linha; `luz` = quanto cada cor brilha
def volume(alfa, teto, passo=.8, fio=.7):
    """fina na borda, cheia no miolo, em poucos níveis para juntar caixas"""
    m = np.pad(alfa > 0, 1); d = np.zeros(m.shape); r = m.copy()
    while r.any():  # distância até a borda, sem depender do scipy
        d += r
        r = r & np.roll(r, 1, 0) & np.roll(r, -1, 0) & np.roll(r, 1, 1) & np.roll(r, -1, 1)
    T = np.array([teto(j) if callable(teto) else teto for j in range(len(alfa))])[:, None]
    d = d[1:-1, 1:-1]
    # degraus largos e em blocos de 2x2: menos caixas, mesmo desenho
    H, W = d.shape
    q = np.zeros((H + H % 2, W + W % 2)); q[:H, :W] = d
    q = q.reshape(q.shape[0] // 2, 2, q.shape[1] // 2, 2).max((1, 3)).repeat(2, 0).repeat(2, 1)[:H, :W]
    e = np.minimum(T, fio + (q - 1) * passo)
    alto = np.maximum(T, 1.3)
    return np.where(e < alto * .45, np.maximum(.7, T * .32), np.where(e < alto * .8, T * .66, T)).round(2)


def _espectro(r, g, b): return 220 if g > 150 and b > 140 and r < 110 else 90 if g > r * 1.6 and b > r * 1.6 and g > 95 else 0
def _coroa(r, g, b): return 255 if r > 190 and g > 80 else 110 if r > 140 and g < 90 and b < 70 else 0
def _brasa(r, g, b): return 255 if r > 200 and g > 90 and b < 110 else 120 if r > 150 and g < 90 and b < 60 else 0
def _rosa(r, g, b): return 255 if r > 175 and g < 90 else 110 if r > 105 and g < 45 else 0
def _gelo(r, g, b): return 130 if b > 225 and g > 215 else 60 if g > r * 1.7 and b > 95 else 0
def _coral(r, g, b): return 255 if g > 205 and b > 185 and r < 200 else 80 if g > 140 and g > r * 1.35 else 0
def _espelho(r, g, b): return 120 if min(r, g, b) > 205 else 90 if b > 90 and b > g * 2.2 else 0
def _noite(r, g, b): return 200 if b > 215 and r > 130 else 70 if b > 60 and b > r * 1.7 and b > g * 1.3 else 0
def _medula(r, g, b): return 200 if r > 160 and g < 110 and r > b * 1.5 and r > g * 1.7 else 0
def _ambar(r, g, b): return 255 if r > 200 and 90 < g < 190 and b < 90 else 0
def _asa(r, g, b): return 90 if r > 215 and g > 150 and b < 150 else 0


for _n, _item, _punho, _ponta, _eixo, _teto, _luz, _metal, _pri in (
    ("noctambula", "noctambula", 83, 25.5, 9.8, lambda j: 1.2 if j < 72 else 2.4, _noite, 170, "primeira"),
    ("rosa_negra", "rosa_negra", 77, 23.4, 12.3, lambda j: 1.8 if j < 48 else 4.0, _rosa, 90, "primeira"),
    ("goela_fornalha", "goela_fornalha", 62, 20.5, 28.0, lambda j: 6.0 if j < 34 else 3.2, _brasa, 60, "machado"),
    ("estilhaco", "estilhaco", 52, 13.8, 10.3, lambda j: 1.2 if j < 42 else 2.4, _espelho, 200, "curta"),
    ("ceifa_inverno", "ceifa_inverno", 74, 23.4, 41.5, lambda j: 1.8 if j < 27 else 3.0, _gelo, 90, "machado"),
    ("punho_colosso", "punho_colosso", 56, 18.6, 20.0, lambda j: 9.0 if j < 27 else 3.6, _ambar, 20, "primeira"),
    ("espinha_dragao", "espinha_dragao", 84, 26.1, 17.6, lambda j: 1.8 if j < 24 else 4.2, _medula, 10, "primeira"),
    ("coral_abissal", "coral_abissal", 80, 24.8, 23.2, lambda j: 2.4 if j < 50 else 3.0, _coral, 40, "primeira"),
    ("asa_osso", "asa_osso", 47, 21.0, 7.5, lambda j: 1.8, _asa, 10, "arco"),
    ("epitafio", "epitafio", 92, 29.0, 25.7, lambda j: 3.0 if j < 60 else 4.0 if j < 84 else 2.8, _espectro, 10, "primeira"),
    ("sol_morto", "sol_morto", 99, 30.8, 18.5, lambda j: 2.0 if j < 56 else 3.6, _coroa, 150, "primeira"),
    ("rei_partido", "rei_partido", 60, 18.0, 14.5, lambda j: 1.8 if j < 44 else 3.6, _espectro, 90, "media"),
    ("asa_corvo", "asa_corvo", 45, 13.8, 22.5, lambda j: 2.4 if j < 28 else 2.6, _noite, 90, "machadinha"),
    ("orgao", "orgao", 72, 22.5, 11.0, lambda j: 6.0 if j < 60 else 2.4, _ambar, 200, "fogo"),
):
    _F2 = np.asarray(Image.open(ARTE / f"{_n}_frente.png").convert("RGBA"))
    _V = volume(_F2[..., 3], _teto)
    ARMAS[_n] = {"item": f"fendas:{_item}", "icone": _item, "punho": _punho, "ponta": _ponta, "eixo": _eixo, "fundo": (lambda V: lambda S, j, i: (V[j, i],) * 2)(_V),
                 "luz": _luz, "brilha": True, "metal": _metal, "aspereza": 120, "primeira": _pri, "topo": _punho + .5}


# catalisadores (art/armas/focos.py): caixas 3D, nas duas mãos
import focos as _foc
ARMAS["cajado_aprendiz"] = {"item": "fendas:cajado_aprendiz", "icone": "cajado_aprendiz", "metal": 0, "aspereza": 170, "caixas": _foc.cajado, "ossos": {"lasca": {"pivot": (0, 16.2, -.1)}}, "topo": _foc.CAJADO, "ponta": _foc.CAJADO, "foco": True, "primeira": "cajado"}
ARMAS["selo_sagrado"] = {"item": "fendas:selo_sagrado", "icone": "selo_sagrado", "metal": 140, "aspereza": 130, "caixas": _foc.selo, "topo": _foc.SELO, "ponta": _foc.SELO, "foco": True, "primeira": "selo"}
# os sete com concept (art/armas/focos_concept.py): `ossos` = peças que giram, sobem ou pulsam
import focos_concept as _fc
for _n, _fn, _o, _metal, _asp, _topo, _pri in (
    ("cajado_erudito", _fc.erudito, _fc.OSSOS_ERUDITO, 0, 200, 28.0, "cajado_alto"),
    ("cajado_tormenta", _fc.tormenta, _fc.OSSOS_TORMENTA, 90, 150, 28.0, "cajado_alto"),
    ("cajado_ventania", _fc.ventania, _fc.OSSOS_VENTANIA, 140, 130, 26.0, "cajado_alto"),
    ("cajado_ossos", _fc.ossos, _fc.OSSOS_OSSOS, 0, 190, 28.0, "cajado_alto"),
    ("cajado_familiares", _fc.familiares, _fc.OSSOS_FAMILIARES, 0, 210, 30.0, "cajado_alto"),
    ("selo_aurora", _fc.aurora, _fc.OSSOS_AURORA, 190, 90, 12.0, "pingente"),
    ("selo_eclipse", _fc.eclipse, _fc.OSSOS_ECLIPSE, 120, 110, 13.0, "pingente"),
):
    ARMAS[_n] = {"item": f"fendas:{_n}", "icone": _n, "metal": _metal, "aspereza": _asp, "caixas": _fn, "topo": _topo, "ponta": _topo, "foco": True, "primeira": _pri, "ossos": _o}
# ícones 32x32 desenhados à mão e o que faz cada um viver (placas de efeito e movimento)
import focos_icones as _ico, focos_vfx as _fx
for _n in _ico.ICONES:
    ARMAS[_n]["icone_img"] = lambda n=_n: _ico.icone(n)
# graus que o osso `arma` deita para a frente. A arma comum segue a lâmina (lamina.py); o cajado fica mais em pé; o selo, reto no braço
DEITA = {"cajado": 46, "selo": 0, "cajado_alto": 46, "pingente": 0}


def deita(A): return DEITA.get(A.get("primeira"), 90 - INCLINA)


def caixas(S, fundo):
    """retângulos máximos de mesma espessura"""
    H, W = S.shape[:2]
    D = [[fundo(S, j, i) if S[j, i, 3] else None for i in range(W)] for j in range(H)]
    out = []
    for j in range(H):
        for i in range(W):
            d = D[j][i]
            if d is None: continue
            melhor, w = (0, 0, 0), 99
            for h in range(1, H - j + 1):
                k = 0
                while k < w and i + k < W and D[j + h - 1][i + k] == d: k += 1
                w = min(w, k)
                if not w: break
                melhor = max(melhor, (w * h, w, h))
            _, w, h = melhor
            for y in range(j, j + h):
                for x in range(i, i + w): D[y][x] = None
            out.append((i, j, w, h, d))
    return out


OSSOS = [  # esqueleto do jogador (humanoid.custom), só até a mão
    {"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]},
    {"name": "body", "parent": "waist", "pivot": [0, 24, 0]}, {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0]},
    {"name": "rightItem", "parent": "rightArm", "pivot": [-6, 15, 1]},
]


def primeira(vira=1, alvo=(10., 17., 15.5), cima=(-.2, .74, .64), face=(.8, 0, .6), incl=90 - INCLINA, esquerda=False):
    """Encaixe em 1ª pessoa. Na pose do jogo (animation.player.first_person.empty_hand) a câmera olha para +z e a direita é +x.
    Resolve a rotação e a posição do osso `mao` para a arma ficar como se quer na tela."""
    from render_geo import rot_matrix as rm
    R = lambda r: rm(-r[0], r[1], -r[2])  # sentido dos giros conferido com um print do Luis (0.13.13)
    M, piv = R((95, -45, 115)), np.array([-5., 22, 0])
    T = piv - M @ piv + np.array([13.5, -10, 12]) + M @ np.array([0, 0, -1.])
    alvo = np.array(alvo, float)             # onde fica o punho
    cima = np.array(cima, float); cima /= np.linalg.norm(cima)   # para onde a lâmina aponta
    face = np.array(face, float) * vira; face -= cima * (face @ cima); face /= np.linalg.norm(face)   # a frente (com o cristal) fica virada para a câmera
    local = R((incl, 0, 0))                   # rotação fixa do osso arma
    X, Y = local @ [1, 0, 0], local @ [0, 1, 0]
    A = np.column_stack([X, Y, np.cross(X, Y)]); B = np.column_stack([face, cima, np.cross(face, cima)])
    Q = M.T @ B @ A.T
    if esquerda:  # o braço esquerdo não tem pose de 1ª pessoa: espelha a tela da direita sobre o braço parado (conferir no jogo)
        S = np.diag([-1., 1, 1]); Q = S @ B @ A.T @ S; M, T = np.eye(3), np.zeros(3)
        alvo = S @ (alvo - _CAM) + _CAM
    ry = math.asin(max(-1, min(1, -Q[2, 0]))); rx = math.atan2(Q[2, 1], Q[2, 2]); rz = math.atan2(Q[1, 0], Q[0, 0])
    rot = [-math.degrees(rx), math.degrees(ry), -math.degrees(rz)]
    assert np.allclose(R(rot), Q, atol=1e-6)
    pos = M.T @ (alvo - T) - np.array(PUNHO) * ([-1, 1, 1] if esquerda else 1)
    return [round(float(v), 2) for v in pos], [round(float(v), 2) for v in rot]


_CAM = np.array([-1.054, 22.617, -2.584])  # a mesma de ver_primeira.py


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")


def grava_geo(nome, cubos, tw, th, ossos=(), incl=90 - INCLINA):
    idg = f"fendas_arma_{nome}"
    grava(RP / f"models/entity/{idg}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{idg}", "texture_width": tw, "texture_height": th, "visible_bounds_width": 5, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": OSSOS + [{"name": "mao", "parent": "rightItem", "pivot": list(PUNHO)}, {"name": "arma", "parent": "mao", "pivot": list(PUNHO), "rotation": [incl, 0, 0], "cubes": cubos}, *ossos]}]})


def modelo(nome, A):
    F = np.asarray(Image.open(ARTE / f"{nome}_frente.png").convert("RGBA")).copy()
    C = np.asarray(Image.open(ARTE / f"{nome}_costas.png").convert("RGBA")).copy()  # vista por trás
    H, W = F.shape[:2]
    assert C.shape == F.shape and W <= 64 and H <= 128, (nome, F.shape, C.shape)
    Z = 32 if W <= 32 else 64  # largura de cada uma das quatro faixas do atlas
    u = A["ponta"] / (A["punho"] + .5)
    atlas = np.zeros((128, Z * 4, 4), np.uint8)
    tom = lambda M, k: np.dstack([np.clip(M[..., :3] * k, 0, 255), M[..., 3]]).astype(np.uint8)
    for n, M in enumerate((F, C, tom(F, .74), tom(F, 1.1))):
        atlas[:H, n * Z:n * Z + W] = M
    cubos = []
    for i, j, w, h, (df, dc) in caixas(F, A["fundo"]):
        # espessura em X (a face olha para o lado), largura em Z, comprimento em Y
        z0, y1 = (i - A.get("eixo", W / 2)) * u, (A["punho"] + .5 - j) * u
        r = lambda v: round(float(v), 4)
        cubos.append({"origin": [r(PUNHO[0] - df * u), r(PUNHO[1] + y1 - h * u), r(PUNHO[2] + z0)], "size": [r((df + dc) * u), r(h * u), r(w * u)], "uv": {
            "west": {"uv": [i, j], "uv_size": [w, h]},
            "east": {"uv": [Z + W - i - w, j], "uv_size": [w, h]},
            "north": {"uv": [Z * 2 + i, j], "uv_size": [1, h]},
            "south": {"uv": [Z * 2 + i + w - 1, j], "uv_size": [1, h]},
            "up": {"uv": [Z * 3 + i, j], "uv_size": [1, 1]},
            "down": {"uv": [Z * 2 + i, j + h - 1], "uv_size": [1, 1]}}})
    soltos = []
    if nome in _dis.CORDA:  # corda e flecha do arco desenhado
        for k, (o, cor3) in enumerate({"corda": (255, 226, 150), "teixo": (122, 78, 46), "aco": (238, 226, 196), "pluma": (222, 130, 52)}.items()):
            atlas[118:126, k * 8:k * 8 + 8] = [*cor3, 255]
        chapa = {"corda": 0, "teixo": 1, "aco": 2, "pluma": 3}
        H2, zt = _dis.CORDA[nome]
        for o, y, z in (("corda_s", H2, zt), ("corda_i", -H2, zt), ("flecha", 0, 0)):
            soltos.append({"name": o, "parent": "arma", "pivot": [PUNHO[0], r(PUNHO[1] + y * u), r(PUNHO[2] + z * u)], "cubes": [
                {"origin": [r(PUNHO[0] + c["x"] * u), r(PUNHO[1] + c["y"] * u), r(PUNHO[2] + c["z"] * u)], "size": [r(c["e"] * u), r(c["h"] * u), r(c["w"] * u)],
                 "uv": {f: {"uv": [chapa[c["mat"]] * 8 + 1, 119], "uv_size": [6, 6]} for f in ("north", "south", "east", "west", "up", "down")}} for c in _dis.cordas(H2, zt) if c["osso"] == o]})
    grava_geo(nome, cubos, Z * 4, 128, soltos)
    T = RP / "textures/entity/armas"
    T.mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(T / f"{nome}.png")
    mer = np.zeros((128, Z * 4, 3), np.uint8)
    glow = np.zeros_like(atlas)
    for y in range(128):
        for x in range(Z * 4):
            p = atlas[y, x]
            if not p[3]: continue
            c, cinza = cor(p), int(max(p[:3])) - int(min(p[:3])) < 45
            luz = A.get("brilha") and c in ("ciano", "noite")
            mer[y, x] = (A["metal"] if cinza or c == "ouro" else 0, (230 if c == "ciano" else 60) if luz else 0, A.get("aspereza", 105) if cinza or c == "ouro" or "aspereza" in A and (y < 60) else 215)
            if luz: glow[y, x] = [*p[:3], 255 if c == "ciano" else 90]
            if "luz" in A:
                k = A["luz"](*(int(v) for v in p[:3]))
                mer[y, x, 1], glow[y, x] = k * 9 // 10, ([*p[:3], k] if k else 0)
    Image.fromarray(mer).save(T / f"{nome}_mer.png")
    grava(T / f"{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": nome, "metalness_emissive_roughness": f"{nome}_mer"}})
    fim(nome, A, glow if A.get("brilha") else None, F)
    print(nome, len(cubos), "caixas")


def modelo3d(nome, A):
    """caixas soltas em volta do eixo; cada matéria tem um retalho de 16x64 em três tons no atlas"""
    C, pint = A["caixas"](), _red.do_material(A.get("material", "ferro"))
    mats = sorted({m for c in C for m in [c["mat"], *c["faces"].values()]})
    assert len(mats) <= 16, mats
    TW, TH, u, rng = 256, 192, A["ponta"] / A["topo"], np.random.default_rng(len(nome))
    atlas = np.zeros((TH, TW, 4), np.uint8); mer = np.zeros((TH, TW, 3), np.uint8); glow = np.zeros_like(atlas)
    for i, m in enumerate(mats):
        base = np.array([[pint[m](y, x, rng) for x in range(16)] for y in range(64)], float)
        luz = m in _red.LUZ
        for t, k in enumerate((1, .78, 1.12)):
            r = np.s_[t * 64:t * 64 + 64, i * 16:i * 16 + 16]
            atlas[r][..., :3] = np.clip(base * (1 if luz else k), 0, 255); atlas[r][..., 3] = 255
            fosco = m in ("madeira", "clara", "couro", "pano", "marfim")
            mer[r] = (0 if fosco or luz else A["metal"], 235 if luz else 0, 215 if fosco else A.get("aspereza", 105))
            if luz: glow[r] = atlas[r]
    r4 = lambda v: round(float(v), 4)
    cubos = []

    def uv(m, tom, w, h):
        w, h = min(16, max(.9, w)), min(64, max(.9, h))
        return {"uv": [r4(mats.index(m) * 16 + rng.integers(0, int(16 - w) + 1)), r4(tom * 64 + rng.integers(0, int(64 - h) + 1))], "uv_size": [r4(w), r4(h)]}
    for c in C:
        f, m = c["faces"], c["mat"]
        lado = f.get("lados", m)
        o = {"origin": [r4(PUNHO[0] + c["x"] * u), r4(PUNHO[1] + c["y"] * u), r4(PUNHO[2] + c["z"] * u)], "size": [r4(c["e"] * u), r4(c["h"] * u), r4(c["w"] * u)], "uv": {
            "west": uv(f.get("dentro", m), 0, c["w"], c["h"]), "east": uv(m, 0, c["w"], c["h"]), "north": uv(lado, 1, c["e"], c["h"]), "south": uv(lado, 1, c["e"], c["h"]),
            "up": uv(m, 2, c["e"], c["w"]), "down": uv(m, 1, c["e"], c["w"])}}
        if c["gira"]: o.update(pivot=list(PUNHO), rotation=[0, r4((c["gira"] + 180) % 360 - 180), 0])
        if c.get("rz"): o.update(pivot=[r4(PUNHO[k] + (c["x"] + c["e"] / 2, c["y"] + c["h"] / 2, c["z"] + c["w"] / 2)[k] * u) for k in range(3)], rotation=[0, 0, c["rz"]])
        if c.get("rx"): o.update(pivot=[r4(PUNHO[k] + c["em"][k] * u) for k in range(3)], rotation=[c["rx"], 0, 0])
        cubos.append(o)
    soltos = []
    for o in dict.fromkeys(c["osso"] for c in C if c.get("osso") and not A.get("foco")):  # corda e flecha: ossos que se mexem ao puxar
        H, zt = _dis.CORDA[nome]
        y, z = {"corda_s": (H, zt), "corda_i": (-H, zt)}.get(o, (0, 0))
        soltos.append({"name": o, "parent": "arma", "pivot": [PUNHO[0], r4(PUNHO[1] + y * u), r4(PUNHO[2] + z * u)], "cubes": [q for q, c in zip(cubos, C) if c.get("osso") == o]})
    if "ossos" in A:
        soltos = []
        for o, d in list(A["ossos"].items()) + [(o, {"pivot": (0, 0, 0)}) for o in dict.fromkeys(c.get("osso") for c in C) if o and o not in A["ossos"]]:
            b = {"name": o, "parent": d.get("pai", "arma"), "pivot": [r4(PUNHO[k] + d["pivot"][k] * u) for k in range(3)], "cubes": [q for q, c in zip(cubos, C) if c.get("osso") == o]}
            if "rot" in d: b["rotation"] = d["rot"]
            if not b["cubes"]: del b["cubes"]
            soltos.append(b)
    elif A.get("foco"):
        soltos = [{"name": o, "parent": "arma", "pivot": list(PUNHO), "cubes": [q for q, c in zip(cubos, C) if c.get("osso") == o]}
                  for o in dict.fromkeys(c["osso"] for c in C if c.get("osso"))]
    grava_geo(nome, [q for q, c in zip(cubos, C) if not c.get("osso")], TW, TH, soltos, deita(A))
    T = RP / "textures/entity/armas"
    T.mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(T / f"{nome}.png"); Image.fromarray(mer).save(T / f"{nome}_mer.png")
    grava(T / f"{nome}.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": nome, "metalness_emissive_roughness": f"{nome}_mer"}})
    fim(nome, A, glow if glow.any() else None, retrato([c for c in C if c.get("osso") != "flecha"], pint, rng))
    if A.get("foco"): duas_maos(nome, A)
    print(nome, len(cubos), "caixas")


def espelha_cubo(c):
    o = json.loads(json.dumps(c))
    o["origin"][0] = round(-(c["origin"][0] + c["size"][0]), 4)
    if "rotation" in o: o["pivot"][0], o["rotation"][1], o["rotation"][2] = -o["pivot"][0], -o["rotation"][1], -o["rotation"][2]
    u = o["uv"]
    o["uv"] = {{"east": "west", "west": "east"}.get(f, f): v for f, v in u.items()}
    return o


def vira_u(c):
    """placa de efeito na mão esquerda: o desenho da face da frente também se espelha"""
    for f, v in c["uv"].items():
        if f == "north": v["uv"], v["uv_size"] = [v["uv"][0] + v["uv_size"][0], v["uv"][1]], [-v["uv_size"][0], v["uv_size"][1]]
    return c


def duas_maos(nome, A):
    """o mesmo modelo preso também ao leftItem; o desenho mostra só o lado da mão em que o item está"""
    gp = RP / f"models/entity/fendas_arma_{nome}.geo.json"
    g = json.loads(gp.read_text())
    B = g["minecraft:geometry"][0]["bones"]
    direita = [b for b in B if b["name"] not in [o["name"] for o in OSSOS]]
    B += [{"name": "leftArm", "parent": "body", "pivot": [5, 22, 0]}, {"name": "leftItem", "parent": "leftArm", "pivot": [6, 15, 1]}]
    for b in direita:
        e = json.loads(json.dumps(b))
        e.update(name=b["name"] + "_l", parent="leftItem" if b["parent"] == "rightItem" else b["parent"] + "_l", pivot=[-b["pivot"][0], *b["pivot"][1:]])
        if "cubes" in e: e["cubes"] = [espelha_cubo(c) for c in e["cubes"]]
        if "rotation" in e: e["rotation"] = [e["rotation"][0], -e["rotation"][1], -e["rotation"][2]]
        B.append(e)
    grava(gp, g)
    (RP / f"render_controllers/fendas_{nome}.rc.json").unlink(missing_ok=True)
    ap = RP / f"attachables/{nome}.json"
    a = json.loads(ap.read_text())
    d = a["minecraft:attachable"]["description"]
    k = nome1(A)
    # a mão se decide dentro da animação e o desenho é o padrão, como no escudo do jogo; escolher por part_visibility
    # com context.item_slot deixava o item invisível nas duas mãos
    d["animations"] = {"lado": "animation.fendas_arma.foco_lado", "primeira": f"animation.fendas_arma.{k}"}
    d["scripts"] = {"animate": ["lado", {"primeira": "context.is_first_person == 1.0"}]}
    d["render_controllers"] = ["controller.render.item_default"]
    grava(ap, a)
    efeitos(nome, A)


# conjurando? lido do dono; sobe e desce em ~0,2 s. Se a leitura falhar, fica em 0 e o repouso segue igual
CONJURA = ["v.fendas_alvo = (c.owning_entity -> q.property('fendas:conjura')) ? 1.0 : 0.0;",
           "v.fendas_conj = (v.fendas_conj ?? 0.0) + ((v.fendas_alvo ?? 0.0) - (v.fendas_conj ?? 0.0)) * 0.2;"]


def efeitos(nome, A):
    """placas com quadros (geometrias fx = sempre, fxc = só conjurando), textura própria e animações de repouso/conjuração"""
    L = _fx.camadas(nome)
    gp = RP / f"models/entity/fendas_arma_{nome}.geo.json"
    base = json.loads(gp.read_text())["minecraft:geometry"][0]
    nomes = {b["name"] for b in base["bones"]}
    # atlas: uma fileira de quadros por camada
    TW = max(l["quadros"][0].width * len(l["quadros"]) for l in L)
    TH = sum(l["quadros"][0].height for l in L)
    atlas = Image.new("RGBA", (TW, TH)); y = 0
    geos, quadros, u = {False: [], True: []}, {}, A["ponta"] / A["topo"]
    r4 = lambda v: round(float(v), 4)
    P = lambda p: [r4(PUNHO[k] + p[k] * u) for k in range(3)]
    for l in L:
        qs, (w, h), (x, cy, z) = l["quadros"], l["tam"], l["em"]
        fw, fh = qs[0].size
        assert l["pai"] in nomes, (nome, l["pai"])
        for i, q in enumerate(qs):
            atlas.paste(q, (i * fw, y))
            cubos = []
            for p in l["planos"]:
                if p == "l": c = {"origin": P((x, cy - h / 2, z - w / 2)), "size": [0, r4(h * u), r4(w * u)], "uv": {"east": {"uv": [i * fw, y], "uv_size": [fw, fh]}}}
                else:
                    zz = 2 * l["pivo"][2] - z if p == "t" else z
                    c = {"origin": P((x - w / 2, cy - h / 2, zz)), "size": [r4(w * u), r4(h * u), 0], "uv": {"north": {"uv": [i * fw, y], "uv_size": [fw, fh]}}}
                cubos.append(c)
            osso = f"fx_{l['nome']}_{i}"
            b = {"name": osso, "parent": l["pai"], "pivot": P(l["em"]), "cubes": cubos}
            if l["rot"] is not None:
                b["pivot"] = P(l["pivo"]); b["rotation"] = [l["rot"], 0, 0]
            e = json.loads(json.dumps(b))
            e.update(name=osso + "_l", parent=l["pai"] + "_l", pivot=[-b["pivot"][0], *b["pivot"][1:]], cubes=[vira_u(espelha_cubo(c)) for c in cubos])
            geos[l["conj"]] += [b, e]
            quadros[osso] = quadros[osso + "_l"] = {"scale": _fx.quadros_chave(len(qs), l["dt"], i)}
        y += fh
    T = RP / "textures/entity/armas"
    atlas.save(T / f"{nome}_fx.png")
    grava(T / f"{nome}_fx.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {"color": f"{nome}_fx", "metalness_emissive_roughness": [0, 255, 255]}})
    ossos = [{k: v for k, v in b.items() if k != "cubes"} for b in base["bones"]]
    for conj, suf in ((False, "fx"), (True, "fxc")):
        idg = f"geometry.fendas_arma_{nome}_{suf}"
        grava(RP / f"models/entity/fendas_arma_{nome}_{suf}.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {**base["description"], "identifier": idg, "texture_width": TW, "texture_height": TH}, "bones": ossos + geos[conj]}]})
    R, K, G = _fx.movimentos(nome)
    for mov in (R, K, G): assert set(mov) <= nomes, (nome, set(mov) - nomes)
    an = f"animation.fendas_foco.{nome}"
    anims = {f"{an}.quadros": {"loop": True, "animation_length": _fx.CICLO, "bones": quadros},
             f"{an}.repouso": _fx.animacao({**R, **_fx.espelha_mov(R)}, _fx.REP, .2 if nome != "selo_eclipse" else .1),
             f"{an}.conjura": _fx.animacao({**K, **_fx.espelha_mov(K)}, _fx.CONJ, .05)}
    if G: anims[f"{an}.giro"] = _fx.animacao({**G, **_fx.espelha_mov(G)}, _fx.REP, .5)
    ap = RP / f"animations/fendas_foco_{nome}.animation.json"   # sem indentação: são milhares de quadros-chave
    ap.parent.mkdir(parents=True, exist_ok=True)
    ap.write_text(json.dumps({"format_version": "1.8.0", "animations": anims}, separators=(",", ":")) + "\n")
    ap = RP / f"attachables/{nome}.json"
    a = json.loads(ap.read_text())
    d = a["minecraft:attachable"]["description"]
    d["materials"]["fx"] = "entity_emissive_alpha"
    d["textures"]["fx"] = f"textures/entity/armas/{nome}_fx"
    d["geometry"].update(fx=f"geometry.fendas_arma_{nome}_fx", fxc=f"geometry.fendas_arma_{nome}_fxc")
    d["animations"].update(repouso=f"{an}.repouso", quadros=f"{an}.quadros", conjura=f"{an}.conjura", **({"giro": f"{an}.giro"} if G else {}))
    d["scripts"]["initialize"] = ["v.fendas_conj = 0.0;"]
    d["scripts"]["pre_animation"] = CONJURA
    d["scripts"]["animate"] += ["repouso", "quadros", {"conjura": "v.fendas_conj ?? 0.0"}, *([{"giro": "1.0 - (v.fendas_conj ?? 0.0)"}] if G else [])]
    d["render_controllers"] = ["controller.render.item_default", "controller.render.fendas_foco_fx", {"controller.render.fendas_foco_fxc": "(v.fendas_conj ?? 0.0) > 0.3"}]
    grava(ap, a)


def pose_foco(A):
    """a 1ª pessoa do catalisador: as duas mãos na mesma animação (o lado vazio já está encolhido)"""
    a, c, f, v, _ = POSE1[A["primeira"]]
    bones = {}
    for suf, esq in (("", False), ("_l", True)):
        pos, rot = primeira(v, a, c, f, deita(A), esq)
        bones["mao" + suf] = {"position": pos, "rotation": rot, "scale": escala1(A)}
        if A["primeira"] in ("selo", "pingente"): bones["laco" + suf] = {"scale": 0.0}
    return {f"animation.fendas_arma.{nome1(A)}": {"loop": True, "bones": bones}}


def _so(mao): return [f"c.item_slot == '{mao}' ? 1.0 : 0.0"] * 3


FOCO_LADO = {"loop": True, "bones": {"arma": {"scale": _so("main_hand")}, "arma_l": {"scale": _so("off_hand")}}}


def retrato(C, pint, rng):
    """vista de frente das caixas, em pixels, para o ícone"""
    topo, base = max(c["y"] + c["h"] for c in C), min(c["y"] for c in C)
    H, W = int(math.ceil(topo - base)), 34
    F = np.zeros((H, W, 4), np.uint8)
    faces = []
    for c in C:
        a = math.radians(c["gira"]); co, se = math.cos(a), math.sin(a)
        q = [(x * co + z * se, z * co - x * se) for x in (c["x"], c["x"] + c["e"]) for z in (c["z"], c["z"] + c["w"])]
        faces.append((max(p[0] for p in q), min(p[1] for p in q), max(p[1] for p in q), c, abs(co)))
    for _, z0, z1, c, luz in sorted(faces, key=lambda v: v[0]):
        for y in range(max(0, round(topo - c["y"] - c["h"])), min(H, max(round(topo - c["y"]), round(topo - c["y"] - c["h"]) + 1))):
            for x in range(max(0, round(z0 + W / 2)), min(W, max(round(z1 + W / 2), round(z0 + W / 2) + 1))):
                F[y, x] = [*(min(255, int(v * (.72 + .33 * luz))) for v in pint[c["mat"]](y, x % 16, rng)), 255]
    return F


# 1ª pessoa, por jeito de segurar: punho (x direita, y cima, z frente), para onde a ponta vai, para onde a face olha, lado e escala.
# O cabo tem de sair pela borda de baixo: não há mão desenhada, e com o cabo inteiro à vista a arma parece flutuar. Conferir com ver_primeira.py
POSE1 = {
    "primeira": ((9.6, 14.6, 14.5), (-.22, .76, .6), (.8, 0, .6), 1, .95),
    "machado": ((9.6, 14.6, 14.5), (-.22, .76, .6), (.8, 0, .6), -1, .95),   # virado: o fio vai para a frente
    "curta": ((9.2, 13.2, 14.5), (-.3, .8, .5), (.8, 0, .6), 1, 1.75),
    "media": ((9.4, 13.9, 14.5), (-.26, .78, .55), (.8, 0, .6), 1, 1.3),         # espada curta
    "machadinha": ((9.4, 13.6, 14.5), (-.26, .78, .55), (.8, 0, .6), -1, 1.3),   # fio para a frente
    "arco": ((9, 15.5, 17), (.12, .98, .1), (-1, .1, .1), 1, .8),
    "fogo": ((8, 13.2, 11.5), (-.14, .1, 1), (-1, 0, -.14), 1, 1.15),
    "pistola": ((8.2, 14.2, 13.5), (-.16, .2, 1), (-1, 0, -.16), 1, 1.9),
    "cajado": ((9.4, 15.6, 16), (-.2, .93, .3), (.9, 0, .45), 1, .86),           # quase em pé, a lasca à vista no alto
    "selo": ((6.8, 20.6, 13.5), (-.12, .96, .24), (1, 0, .18), 1, 1.0),          # o medalhão erguido no canto, de face
    "cajado_alto": ((10.4, 14.6, 17), (-.14, .95, .28), (.9, 0, -.42), 1, .78),  # os com cabeça grande: de frente, no alto à direita
    "pingente": ((8.2, 25.6, 16), (-.06, 1, .06), (.9, 0, -.36), 1, .9),          # a mão no meio, o pingente caindo abaixo
    "foice": ((11.8, 12.4, 14.5), (.1, .71, .69), (.55, 0, .84), -1, .9),        # lâmina larga: cabo aberto para a direita, fora da mira
}


def pose1(A): return POSE1[A.get("primeira", "primeira")][:4]


def escala1(A):
    """tamanho em 1ª pessoa; as curtas de cada tipo crescem um pouco, para não sumirem no canto"""
    k, e = A.get("primeira", "primeira"), 0
    e = POSE1[k][4]
    if k in ("fogo", "arco"): e *= min(1.45, max(1, 21 / A["ponta"]))
    elif k in ("primeira", "machado"): e *= min(1.4, max(1, 17.5 / A["ponta"]))
    return round(e, 2)


def nome1(A): return f"{A.get('primeira', 'primeira')}_{round(escala1(A) * 100)}"


def fim(nome, A, glow, F):
    """attachable e ícone"""
    idg, T = f"fendas_arma_{nome}", RP / "textures/entity/armas"
    H, W = F.shape[:2]
    mats, tex, rcs = {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"}, {"default": f"textures/entity/armas/{nome}", "enchanted": "textures/misc/enchanted_item_glint"}, ["controller.render.item_default"]
    if glow is not None:
        Image.fromarray(glow).save(T / f"{nome}_glow.png")
        mats["glow"], tex["glow"] = "entity_emissive_alpha", f"textures/entity/armas/{nome}_glow"
        rcs.append("controller.render.fendas_arma_glow")
    grava(RP / f"attachables/{nome}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": A["item"], "materials": mats, "textures": tex, "geometry": {"default": f"geometry.{idg}"},
        "animations": {"primeira": f"animation.fendas_arma.{nome1(A)}", **({"puxa": f"animation.fendas_arma.puxa_{nome}", "vivo": "animation.fendas_arma.arco_fp"} if nome in _dis.CORDA else {})},
        "scripts": {**({"initialize": ARCO_INI, "pre_animation": [PUXA, *ARCO_PRE]} if nome in _dis.CORDA else {}), "animate": [{"primeira": "context.is_first_person == 1.0"}, *(["puxa", {"vivo": "context.is_first_person == 1.0"}] if nome in _dis.CORDA else [])]}, "render_controllers": rcs}}})
    # ícone do inventário: a mesma arma na diagonal
    g = Image.fromarray(F).resize((W * 8, H * 8), 0)
    q = Image.new("RGBA", (H * 8, H * 8)); q.paste(g, ((H - W) * 4, 0))
    q = q.rotate(-45, Image.NEAREST, expand=True); q = q.crop(q.getbbox())
    lado = max(q.size); s = Image.new("RGBA", (lado, lado)); s.paste(q, ((lado - q.width) // 2, (lado - q.height) // 2))
    P = np.asarray(s).astype(float); k = lado / 32; ic = np.zeros((32, 32, 4), np.uint8)
    for y in range(32):
        for x in range(32):
            b = P[int(y * k):int((y + 1) * k), int(x * k):int((x + 1) * k)].reshape(-1, 4); v = b[b[:, 3] > 0]
            if len(v) > .42 * len(b): ic[y, x] = [*np.median(v[:, :3], 0), 255]
    d = RP / f"textures/items/{A['icone']}.png"; d.parent.mkdir(parents=True, exist_ok=True)
    (A["icone_img"]() if "icone_img" in A else Image.fromarray(ic)).save(d)


def municao():
    """ícones da munição, desenhados pixel a pixel (16x16)"""
    P = {"k": "1c1e22", "s": "4c545b", "m": "7c868d", "l": "b4bec4", "w": "e8eef0", "c": "954a2c", "o": "df9561", "y": "ffd84a", "z": "fffbd8"}
    D = {"bala_chumbo": ["......kkkk......", ".....kmmmmk.....", "....kmllmmsk....", "....kmlwmmsk....", "....kmmmmssk.kk.", ".kk.ksmmssskkmmk", "kmmkkksssskkmllk", "kmlmk.kkkkkmmwmk",
                         "mlwmsk...ksmmmsk", "mmmmsk....kssskk", "ksmssk.kkk.kkk..", ".ksskkkmmmk.....", "..kkkkmlwmsk....", ".....kmmmmsk....", "......kssskk....", ".......kkk......"],
         "celula_raio": ["......kkkk......", ".....koooock....", ".....kccccck....", "....kkkkkkkkk...", "....klmmmmmsk...", "....kmyyyyysk...", "....kmyzzyysk...", "....kmyyzzysk...",
                         "....kmyzzyysk...", "....kmyyzyysk...", "....kmyyyyysk...", "....klmmmmmsk...", "....kkkkkkkkk...", ".....koooock....", ".....kccccck....", "......kkkkk....."]}
    for n, linhas in D.items():
        im = np.zeros((16, 16, 4), np.uint8)
        for y, l in enumerate(linhas):
            for x, q in enumerate(l[:16]):
                if q in P: im[y, x] = [*(int(P[q][i:i + 2], 16) for i in (0, 2, 4)), 255]
        Image.fromarray(im).save(RP / f"textures/items/{n}.png")


RC_FOCO = {"format_version": "1.10.0", "render_controllers": {f"controller.render.fendas_foco_{s}": {
    "geometry": f"Geometry.{s}", "materials": [{"*": "Material.fx"}], "textures": ["Texture.fx"]} for s in ("fx", "fxc")}}


def main():
    grava(RP / "render_controllers/fendas_arma.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_arma_glow": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "textures": ["Texture.glow"]}}})
    grava(RP / "render_controllers/fendas_foco.rc.json", RC_FOCO)
    encaixe = {k: primeira(v, a, c, f, DEITA.get(k, 90 - INCLINA)) for k, (a, c, f, v, _) in POSE1.items()}
    grava(RP / "animations/fendas_arma.animation.json", {"format_version": "1.8.0", "animations": {
        **{f"animation.fendas_arma.{nome1(A)}": {"loop": True, "bones": {"mao": {**dict(zip(("position", "rotation"), encaixe[A.get("primeira", "primeira")])), "scale": escala1(A)}}} for A in ARMAS.values() if not A.get("foco")},
        **{k: v for A in ARMAS.values() if A.get("foco") for k, v in pose_foco(A).items()},
        "animation.fendas_arma.foco_lado": FOCO_LADO,
        **{f"animation.fendas_arma.puxa_{n}": puxa(n) for n in _dis.CORDA},
        "animation.fendas_arma.arco_fp": arco_fp()}})
    municao()
    for n, A in ARMAS.items():
        (modelo3d if "caixas" in A else modelo)(n, A)


# 0.15.11: varinhas (art/armas/varinhas.py): atlas, efeitos e ícones próprios
import varinhas; varinhas.liga(globals())
# 0.15.25: instrumentos dos bardos (art/armas/bardos.py): flutuam, com partes e gesto próprios; pose dos cajados
import bardos; bardos.liga(globals())
# 0.15.25: gesto de conjuração dos cajados (art/armas/cajados_gesto.py)
import cajados_gesto; cajados_gesto.liga(globals())
# 0.15.55: os frascos da Alquimia em caixas (art/armas/frascos.py): atlas, poses e gestos próprios, fora de ARMAS
import frascos; frascos.liga(globals())
# 0.16.2: as foices (art/armas/foices.py): camadas traçadas do desenho, osso próprio na estrela e no sininho
import foices; foices.liga(globals())
# 0.16.9: as cinco armas a vapor (art/armas/vapor.py): partes em ossos próprios e gestos lidos do dono
import vapor_jogo; vapor_jogo.liga(globals())
# 0.16.13: gesto em 1ª pessoa das técnicas de tiro (art/armas/tiro_fp.py; um arquivo por equipe)
import tiro_fp; tiro_fp.liga(globals())


if __name__ == "__main__":
    main()
