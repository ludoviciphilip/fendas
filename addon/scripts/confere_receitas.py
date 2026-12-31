#!/usr/bin/env python3
"""Compara todas as receitas do pacote entre si (e com os desenhos do jogo base que levam graveto).

Uso: confere_receitas.py [pasta_do_BP]     (sai com erro se houver dois desenhos iguais)

Desenho = a grade sem as bordas vazias; o espelhado conta como o mesmo. Ingredientes se sobrepõem quando são o mesmo
item ou quando um deles é uma etiqueta que o outro satisfaz.
As receitas do jogo base não estão no repositório: a lista VANILLA abaixo foi escrita à mão e cobre só as que misturam
graveto com um material. O aviso definitivo é o "[Recipes] ... has the same ingredients" no log de carga do servidor.
"""
import glob
import json
import os
import re
import sys

BP = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "BP")

# M = tábuas, pedra, cobre, ferro, ouro ou diamante; S = graveto
VANILLA = {
    "picareta": ["MMM", " S ", " S "], "machado": ["MM", "MS", " S"], "pá": ["M", "S", "S"], "enxada": ["MM", " S", " S"],
    "espada": ["M", "M", "S"], "lança": ["  M", " S ", "S  "], "placa": ["MMM", "MMM", " S "], "cerca": ["MSM", "MSM"],
    "portão de cerca": ["SMS", "SMS"], "trilho": ["M M", "MSM", "M M"], "alavanca": ["S", "M"], "tocha": ["M", "S"],
    "flecha": ["M", "S", "F"], "suporte de armadura": ["SSS", " S ", "SMS"], "vara de pesca": ["  S", " SF", "S F"],
    "gancho de armadilha": ["M", "S", "M"],
}
TAGS = {"minecraft:planks": r"minecraft:\w*planks", "minecraft:stone_tool_materials": r"minecraft:(cobblestone|cobbled_deepslate|blackstone)"}


def le(f):
    return json.loads(re.sub(r"^\s*//.*$", "", open(f, encoding="utf-8").read(), flags=re.M))


def ing(x):
    if isinstance(x, str):
        return x
    return x["item"] if "item" in x else "tag:" + x["tag"]


def mesmo(a, b):
    if a == b or "qualquer" in (a, b):
        return True
    for t, o in ((a, b), (b, a)):
        if t.startswith("tag:") and re.fullmatch(TAGS.get(t[4:], "$^"), o):
            return True
    return False


def apara(g):
    w = max(map(len, g))
    g = [list(l) + [""] * (w - len(l)) for l in g]
    g = [["" if c in (" ", "") else c for c in l] for l in g]
    while g and not any(g[0]):
        g = g[1:]
    while g and not any(g[-1]):
        g = g[:-1]
    while g and not any(l[0] for l in g):
        g = [l[1:] for l in g]
    while g and not any(l[-1] for l in g):
        g = [l[:-1] for l in g]
    return g


def iguais(a, b):
    if len(a) != len(b) or len(a[0]) != len(b[0]):
        return False
    for h in (b, [l[::-1] for l in b]):
        if all(bool(x) == bool(y) and (not x or mesmo(x, y)) for la, lb in zip(a, h) for x, y in zip(la, lb)):
            return True
    return False


grades, soltas = [], []
for f in sorted(glob.glob(os.path.join(BP, "recipes", "**", "*.json"), recursive=True)):
    j = le(f)
    nome = os.path.basename(f)[:-5]
    if "minecraft:recipe_shaped" in j:
        r = j["minecraft:recipe_shaped"]
        grades.append((nome, apara([[ing(r["key"][c]) if c != " " else "" for c in l] for l in r["pattern"]])))
    elif "minecraft:recipe_shapeless" in j:
        r = j["minecraft:recipe_shapeless"]
        soltas.append((nome, sorted(x for i in r["ingredients"] for x in [ing(i)] * (i.get("count", 1) if isinstance(i, dict) else 1))))
    elif "minecraft:recipe_smithing_transform" in j:
        r = j["minecraft:recipe_smithing_transform"]
        soltas.append((nome, ["bancada de ferraria"] + [ing(r[k]) for k in ("template", "base", "addition")]))

mc = lambda s: "minecraft:" + s
material = ["tag:minecraft:planks", "tag:minecraft:stone_tool_materials", mc("copper_ingot"), mc("iron_ingot"), mc("gold_ingot"), mc("diamond")]
base = [(f"jogo base: {n} ({m.split(':')[-1]})", apara([[{"M": m, "S": mc("stick"), "F": "qualquer"}.get(c, "") for c in l] for l in g]))
        for n, g in VANILLA.items() for m in material]

colisoes = []
for i, (n, g) in enumerate(grades):
    for m, h in grades[i + 1:] + base:
        if iguais(g, h):
            colisoes.append(f"{n} = {m}")
for i, (n, g) in enumerate(soltas):
    for m, h in soltas[i + 1:]:
        if g == h:
            colisoes.append(f"{n} = {m}")

print(f"{len(grades)} receitas com desenho e {len(soltas)} sem, contra si e {len(base)} desenhos do jogo base")
for c in colisoes:
    print("COLIDE:", c)
sys.exit(1 if colisoes else 0)
