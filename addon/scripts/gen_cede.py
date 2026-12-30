#!/usr/bin/env python3
"""0.16.1, peça E: o corpo do inimigo cede ao golpe (o script é src/combat/cede.ts).

Um jogo de clipes por criatura, animation.fendas.cede.<ns>.<nome>.<lado>_<força>, porque cada geometria tem os
seus ossos. O clipe SOMA por cima do ataque e do preparo (nunca override). Tudo gira em volta do quadril `h`
(não do pivô do osso): a posição do tronco compensa, as pernas presas ao tronco levam o giro contrário e
ficam no chão, e o que é solto mas pertence ao alto do corpo (a auréola) vai junto.
Lado é de onde o golpe VEM, visto pela criatura; o corpo vai para o outro. No arquivo, -x é a direita dela,
-z é a frente e o cliente gira por rot_matrix(-x, y, -z).
Uso: gen_cede.py   (FENDAS_ADDON_ROOT troca a pasta do addon; roda depois de tudo que grava geometria)
"""
import json, os, re
from pathlib import Path

import numpy as np

ADDON = Path(os.environ.get("FENDAS_ADDON_ROOT") or Path(__file__).resolve().parent.parent)
RP, BP = ADDON / "RP", ADDON / "BP"


def le(f):
    s = f.read_text(encoding="utf-8-sig")
    return json.loads(re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m.group(1) or "", s, flags=re.S))


def monstros():
    """ids do Fendas com a família `monster` no comportamento"""
    ids = set()
    for f in (BP / "entities").rglob("*.json"):
        e = le(f)["minecraft:entity"]
        grupos = [e.get("components", {}), *e.get("component_groups", {}).values()]
        if any("monster" in g.get("minecraft:type_family", {}).get("family", []) for g in grupos):
            ids.add(e["description"]["identifier"])
    return {i for i in ids if i.startswith("fendas:")}

LADOS = ("esq", "dir", "frente", "tras", "cima")
# instante -> quanto do pico: ida seca, um respiro entortado, volta com peso e um leve passar do ponto
TEMPO = {
    "leve": ((0.0, 0.0), (0.06, 1.0), (0.12, 0.88), (0.18, 0.35), (0.25, -0.12), (0.36, 0.0)),
    "forte": ((0.0, 0.0), (0.07, 1.0), (0.17, 0.92), (0.25, 0.45), (0.34, -0.16), (0.50, 0.0)),
}
# pico do golpe forte: giro do tronco, giro a mais da cabeça (graus) e empurrão do corpo (px)
FORTE = {
    "frente": ((-17, 0, 0), (-22, 0, 0), (0, 0, 1.6)),
    "tras": ((14, 0, 0), (17, 0, 0), (0, 0, -1.6)),
    "esq": ((-5, -12, -16), (-3, -6, -18), (-1.5, 0, 0.3)),
    "dir": ((-5, 12, 16), (-3, 6, 18), (1.5, 0, 0.3)),
    "cima": ((10, 0, 0), (22, 0, 0), (0, -1.4, 0)),
}
LEVE = 0.4
ACHATA = {"cima": (1.06, 0.93, 1.06)}  # só no golpe forte
ACHATA_PADRAO = (1.035, 0.955, 1.035)
CHEFE = 0.5

# Criaturas do Fendas fora do padrão `body` + `head`. t: tronco; h: quadril (padrão: pivô de t); cab: cabeça;
# presos: ossos abaixo do tronco que não podem sair do lugar (padrão: as pernas); leva: soltos que vão junto;
# voa: sem chão, o empurrão é no próprio tronco.
RIGS = {
    "alcateia_sombra": {"t": "chest", "h": (0, 15, 4), "presos": ["legFR", "legFL"]},
    "urso_musgo": {"t": "chest", "presos": ["legFR", "legFL"]},
    "devorador_selva": {"cab": "mouth"},
    "experimento": {"t": "tanque", "k": 0.6},  # a figura fica presa ao vidro: o tanque balança inteiro
    "reitor": {"t": "tronco", "cab": "cabeca"},  # o homem cede; o trono não
    "ator": {"t": "tronco", "cab": "cabeca"},  # as pernas saem da raiz: ficam no chão
    "sem_volta_chifrudo": {"t": "chest"},
    "sem_volta_espreitador": {"t": "chest"},
    "sem_volta_fera": {"presos": ["legFR", "legFL", "legBR", "legBL"]},
    "rainha_mel_cristal": {"t": "thorax"},
    "verme_dunas": {"t": "seg1"},
    "vagoneta_devoradora": {"t": "base", "cab": "disguise", "presos": ["wheel0", "wheel1", "wheel2", "wheel3"], "k": 0.5},  # carga pesada
    "oco_rastejante": {"presos": ["rightArm", "leftArm"]},  # as mãos são o apoio dele
    "escavador_automato": {"cab": "neck"},
    "gralha_tempestade": {"cab": "neck", "voa": True},
    "matriarca_ninho": {"cab": "neck"},
    "atirador_quartzo": {"cab": "neck"},
    "brisante": {"t": "core", "leva": ["trail"], "voa": True},
    "zangao_celestial": {"t": "thorax", "voa": True},
    "selo_ritual": {"t": "selo", "voa": True},
    "espectro_vento": {"voa": True},
    "zefira": {"leva": ["halo"], "voa": True},
}

# Monstros do Minecraft: nomes e pivôs dos ossos de Mojang/bedrock-samples (só números, nenhum arquivo do jogo).
_PERNAS = {"rightLeg": (-1.9, 12, 0), "leftLeg": (1.9, 12, 0)}
_PERNINHAS = {"rightleg": (-1.9, 12, 0), "leftleg": (1.9, 12, 0)}
_ALDEAO = {"leg0": (-2, 12, 0), "leg1": (2, 12, 0)}
_HUMANO = {"t": "waist", "p": (0, 12, 0), "pernas": _PERNAS, "bebe": True}
_PIGLIN = {"t": "body", "p": (0, 24, 0), "h": (0, 12, 0), "pernas": _PERNINHAS, "bebe": True}
_ARANHA = {"t": "body0", "p": (0, 9, 0), "k": 0.6, "pernas": {f"leg{i}": ((-4, 4)[i % 2], 9, 2 - i // 2) for i in range(8)}}
VANILLA = {
    "zombie": _HUMANO, "husk": _HUMANO, "skeleton": _HUMANO, "stray": _HUMANO, "wither_skeleton": _HUMANO, "bogged": _HUMANO,
    "drowned": {**_HUMANO, "t": "body", "p": (0, 24, 0), "h": (0, 12, 0)},
    "piglin": _PIGLIN, "piglin_brute": _PIGLIN, "zombie_pigman": _PIGLIN,
    "pillager": {"t": "waist", "p": (0, 12, 0), "pernas": {"rightLeg": (-2, 12, 0), "leftLeg": (2, 12, 0)}},
    "vindicator": {"t": "body", "p": (0, 24, 0), "h": (0, 12, 0), "pernas": _ALDEAO},
    "evocation_illager": {"t": "body", "p": (0, 24, 0), "h": (0, 12, 0), "pernas": {"rightLeg": (-2, 12, 0), "leftLeg": (2, 12, 0)}},
    "witch": {"t": "body", "p": (0, 0, 0), "h": (0, 12, 0), "pernas": _ALDEAO},
    "creeper": {"t": "body", "p": (0, 0, 0), "h": (0, 6, 0),
                "pernas": {"leg0": (-2, 6, 4), "leg1": (2, 6, 4), "leg2": (-2, 6, -4), "leg3": (2, 6, -4)}},
    "enderman": {"t": "body", "p": (0, 38, 0), "h": (0, 26, 0), "pernas": {"rightLeg": (-2, 26, 0), "leftLeg": (2, 26, 0)}},
    "spider": _ARANHA, "cave_spider": _ARANHA,
    "phantom": {"t": "body", "p": (0, 24, 0), "pernas": {}, "voa": True},
    "endermite": {"t": "section_2", "p": (0, 0, 2.5), "pernas": {}, "cab": None, "voa": True},
}


def matriz(r):
    """o giro do cliente para os ângulos do arquivo: rot_matrix(-x, y, -z)"""
    x, y, z = np.radians([-r[0], r[1], -r[2]])
    X = np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
    Y = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    Z = np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])
    return Z @ Y @ X


def angulos(M):
    """o inverso de matriz()"""
    return (-np.degrees(np.arctan2(M[2, 1], M[2, 2])), np.degrees(-np.arcsin(np.clip(M[2, 0], -1, 1))),
            -np.degrees(np.arctan2(M[1, 0], M[0, 0])))


def num(v):
    v = round(float(v), 3)
    return 0.0 if v == 0 else v


def clipe(rig, lado, forca, chefe):
    giro, cabeca, empurra = (np.array(v, float) for v in FORTE[lado])
    escala = np.array(ACHATA.get(lado, ACHATA_PADRAO), float) if forca == "forte" else np.ones(3)
    k = (1.0 if forca == "forte" else LEVE) * (CHEFE if chefe else 1.0)
    giro, cabeca, empurra = giro * k, cabeca * k, empurra * k
    escala = 1 + (escala - 1) * (CHEFE if chefe else 1.0)
    voa = rig.get("voa")
    if voa:
        empurra = empurra * rig["porte"]  # bicho miúdo voa menos para o lado
    giro, cabeca = giro * rig.get("k", 1.0), cabeca * rig.get("k", 1.0)
    ossos = {}

    def chave(osso, canal, t, v, parado=0.0):
        v = [num(a) for a in v]
        if rig.get("bebe") and canal != "rotation_cabeca":  # o filhote tem outra ossada: só a cabeça acompanha
            v = [a if a == parado else f"q.is_baby ? {parado} : {a}" for a in v]
        canal = "rotation" if canal == "rotation_cabeca" else canal
        ossos.setdefault(osso, {}).setdefault(canal, {})[str(float(t))] = v

    t_nome, p, h = rig["t"], np.array(rig["p"], float), np.array(rig.get("h", rig["p"]), float)
    for t, q in TEMPO[forca]:
        g = giro * q
        S = np.diag(1 + (escala - 1) * q)
        M = matriz(g) @ S
        pos = M @ (p - h) + h - p
        if voa:  # sem chão: o corpo inteiro leva o tranco
            pos = pos + empurra * q * 2.0
        elif lado == "cima":
            pos = pos + empurra * q
        chave(t_nome, "rotation", t, g)
        chave(t_nome, "position", t, pos)
        if forca == "forte":
            chave(t_nome, "scale", t, np.diag(S), 1.0)
        if rig.get("cab"):
            # a cabeça chega um pouco depois do tronco
            qc = q * 0.8 if t == TEMPO[forca][1][0] else min(q * 1.1, 1.0) if t == TEMPO[forca][2][0] else q
            chave(rig["cab"], "rotation_cabeca", t, cabeca * qc)
        for nome, piv in rig["presos"].items():
            piv = np.array(piv, float)
            inv = np.linalg.inv(M)
            chave(nome, "rotation", t, angulos(matriz(g).T))
            chave(nome, "position", t, inv @ (piv - h) + h - piv)
            if forca == "forte":
                chave(nome, "scale", t, 1 / np.diag(S), 1.0)
        for nome, piv in rig.get("leva", {}).items():
            piv = np.array(piv, float)
            chave(nome, "rotation", t, g)
            chave(nome, "position", t, M @ (piv - h) + h - piv + (empurra * q * 2.0 if voa else 0))
        # o solavanco no corpo todo: só nos comuns que têm `root`
        if rig.get("root") and not voa and not chefe and lado != "cima":
            chave("root", "position", t, empurra * q)
    return {"animation_length": TEMPO[forca][-1][0], "bones": ossos}


def geometrias():
    fora = {}
    for f in (RP / "models").rglob("*.json"):
        for g in le(f).get("minecraft:geometry", []):
            fora[g["description"]["identifier"]] = {b["name"]: b for b in g.get("bones", [])}
    return fora


def abaixo(ossos, nome, de):
    """`nome` pendura, direta ou indiretamente, em `de`"""
    pai = ossos[nome].get("parent")
    while pai:
        if pai == de:
            return True
        pai = ossos.get(pai, {}).get("parent")
    return False


def rig_fendas(nome, ossos):
    r = RIGS.get(nome, {})
    t = r.get("t", "body")
    if t not in ossos:
        raise SystemExit(f"cede: {nome} sem o osso de tronco {t!r} (ossos: {', '.join(ossos)}); ponha-o em RIGS")
    piv = lambda n: tuple(ossos[n].get("pivot", (0, 0, 0)))
    cab = r.get("cab", "head")
    presos = r.get("presos")
    if presos is None:  # as pernas penduradas no tronco, só a de cima de cada uma
        presos = [n for n in ossos if "leg" in n.lower() and abaixo(ossos, n, t)
                  and "leg" not in str(ossos[n].get("parent")).lower()]
    falta = [n for n in [*presos, *r.get("leva", [])] if n not in ossos]
    if falta:
        raise SystemExit(f"cede: {nome} sem os ossos {falta}")
    cab = cab if cab in ossos and abaixo(ossos, cab, t) else None
    ys = [(c["origin"][1], c["origin"][1] + c["size"][1]) for b in ossos.values() for c in b.get("cubes", [])]
    porte = min(1.0, (max(y for _, y in ys) - min(y for y, _ in ys)) / 32) if ys else 1.0
    return {"t": t, "p": piv(t), "h": r.get("h", piv(t)), "cab": cab, "voa": r.get("voa"), "root": "root" in ossos,
            "porte": porte, "k": r.get("k", 1.0),
            "presos": {n: piv(n) for n in presos}, "leva": {n: piv(n) for n in r.get("leva", [])}}


def rig_vanilla(v):
    return {**v, "h": v.get("h", v["p"]), "cab": v.get("cab", "head"), "presos": v["pernas"], "porte": 0.6}


def familias(ident):
    for f in (BP / "entities").rglob("*.json"):
        e = le(f)["minecraft:entity"]
        if e["description"]["identifier"] != ident:
            continue
        grupos = [e.get("components", {}), *e.get("component_groups", {}).values()]
        return {x for g in grupos for x in g.get("minecraft:type_family", {}).get("family", [])}
    return set()


def confere_chefes(anims, rigs):
    """chefe e mini-chefe: nenhum giro passa de metade do maior giro dos comuns"""
    pico = lambda nomes: max(abs(x) for n, a in anims.items() if n.split(".")[4] in nomes for c in a["bones"].values()
                             for v in c.get("rotation", {}).values() for x in v if not isinstance(x, str))
    chefes = {i.split(":")[1] for i, (_, c) in rigs.items() if c}
    comuns = {i.split(":")[1] for i, (_, c) in rigs.items() if not c}
    if pico(chefes) > pico(comuns) * CHEFE + 0.5:
        raise SystemExit(f"cede: chefe girando demais ({pico(chefes)} contra {pico(comuns)})")


def confere_script():
    """a lista de monstros do jogo em cede.ts tem de ser a daqui: sem clipe, o alvo ficaria parado"""
    ts = Path(__file__).resolve().parent.parent / "src/combat/cede.ts"
    m = re.search(r"DO_JOGO = new Set\(\s*\"([^\"]+)\"", ts.read_text()) if ts.exists() else None
    if not m or set(m[1].split()) != set(VANILLA):
        raise SystemExit(f"cede: DO_JOGO de cede.ts difere de VANILLA: {set(m[1].split() if m else []) ^ set(VANILLA)}")


def main():
    geos = geometrias()
    ids = monstros()
    rigs = {}
    for f in sorted((RP / "entity").glob("*.json")):
        d = le(f)["minecraft:client_entity"]["description"]
        if d["identifier"] in ids:
            ossos = geos.get(d.get("geometry", {}).get("default"))
            if not ossos:
                raise SystemExit(f"cede: {d['identifier']} sem geometria no pacote")
            fam = familias(d["identifier"])
            chefe = bool(fam & {"fendas_boss", "boss", "fendas_miniboss"})
            rigs[d["identifier"]] = (rig_fendas(d["identifier"].split(":")[1], ossos), chefe)
    faltam = ids - set(rigs)
    if faltam:
        raise SystemExit(f"cede: inimigos sem entidade no RP: {sorted(faltam)}")
    rigs.update({f"minecraft:{n}": (rig_vanilla(v), False) for n, v in VANILLA.items()})
    anims = {
        f"animation.fendas.cede.{i.replace(':', '.')}.{lado}_{forca}": clipe(rig, lado, forca, chefe)
        for i, (rig, chefe) in rigs.items() for lado in LADOS for forca in TEMPO
    }
    saida = RP / "animations/fendas_cede.animation.json"
    texto = json.dumps({"format_version": "1.8.0", "animations": anims}, separators=(",", ":")) + "\n"
    if not saida.exists() or saida.read_text() != texto:
        saida.write_text(texto)
    confere_chefes(anims, rigs)
    confere_script()
    print(f"cede: {len(rigs) - len(VANILLA)} inimigos do Fendas e {len(VANILLA)} do jogo, {len(anims)} clipes")


if __name__ == "__main__":
    main()
