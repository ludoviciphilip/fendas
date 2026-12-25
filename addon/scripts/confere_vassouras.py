#!/usr/bin/python3
"""O que as vassouras citam tem de existir no pacote final (o servidor não valida o pacote de recursos).
Uso: confere_vassouras.py <RP> <BP>"""
import json, re, sys
from pathlib import Path

RP, BP = Path(sys.argv[1]), Path(sys.argv[2])
IDS = ("bruxa", "lua", "vento", "viva")
erros = []


def le(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        erros.append(f"{p.name}: {e}")
        return {}


def junta(pasta, chave):
    d = {}
    for f in (RP / pasta).rglob("*.json"):
        d.update(le(f).get(chave, {}))
    return d


def png(rel):
    if not (RP / (rel + ".png")).exists(): erros.append(f"textura {rel}")


VOO = ("minecraft:free_camera_controlled", "minecraft:vertical_movement_action")


def alterna(E):
    """alterna os eventos como o script faz num voo e olha o que fica ligado depois de cada um"""
    G, ativos, sai, vel = E["component_groups"], [], [], "fendas:normal"
    ordem = ["minecraft:entity_spawned", "fendas:decola", "fendas:rapida", "fendas:pousa", "fendas:decola", "fendas:decola",
             "fendas:pousa", "fendas:pousa", "fendas:decola", "fendas:normal", "fendas:pousa", "fendas:rapida", "fendas:decola"]
    for ev in ordem:
        corpo = E["events"][ev]
        for passo in corpo.get("sequence", [corpo]):
            for g in passo.get("remove", {}).get("component_groups", []):
                if g in ativos: ativos.remove(g)
            ativos += [g for g in passo.get("add", {}).get("component_groups", []) if g not in ativos]
        comp = dict(E["components"])
        for g in ativos: comp.update(G[g])
        if ev in ("fendas:rapida", "fendas:normal"): vel = ev
        voa = ev == "fendas:decola" or (ev not in ("fendas:pousa", "minecraft:entity_spawned") and "fendas:decola" in ativos)
        if any((k in comp) != voa for k in VOO): sai.append(f"{ev}: controle de voo errado")
        if comp["minecraft:physics"]["has_gravity"] == voa: sai.append(f"{ev}: gravidade errada")
        if not voa and "slow_falling" not in json.dumps(comp.get("minecraft:spell_effects", {}).get("add_effects", [])):
            sai.append(f"{ev}: desce sem queda lenta")
        if comp["minecraft:flying_speed"] != G[vel]["minecraft:flying_speed"]: sai.append(f"{ev}: velocidade trocada")
        if "minecraft:rideable" not in comp: sai.append(f"{ev}: sem assento")
    return sai


anims, acs, rcs = junta("animations", "animations"), junta("animation_controllers", "animation_controllers"), junta("render_controllers", "render_controllers")
geos = {g["description"]["identifier"]: g for f in (RP / "models").rglob("*.json") for g in le(f).get("minecraft:geometry", [])}
parts = {d["particle_effect"]["description"]["identifier"]: d["particle_effect"] for d in map(le, (RP / "particles").glob("*.json")) if "particle_effect" in d}
itens = le(RP / "textures/item_texture.json").get("texture_data", {})
lang = {c: dict(l.split("=", 1) for l in (RP / "texts" / f"{c}.lang").read_text(encoding="utf-8").splitlines() if "=" in l) for c in ("pt_BR", "en_US")}

for i in IDS:
    nome = f"vassoura_{i}"
    E = le(BP / f"entities/{nome}.json")["minecraft:entity"]
    D = le(RP / f"entity/{nome}.entity.json")["minecraft:client_entity"]["description"]
    props, grupos = E["description"]["properties"], E["component_groups"]
    if D["identifier"] != E["description"]["identifier"]: erros.append(f"{nome}: ids diferentes")
    for ev, corpo in E["events"].items():
        for passo in corpo.get("sequence", [corpo]):
            for acao in ("add", "remove"):
                erros += [f"{nome}: evento {ev} cita grupo {g}" for g in passo.get(acao, {}).get("component_groups", []) if g not in grupos]
    falta = [e for e in ("fendas:decola", "fendas:pousa", "fendas:rapida", "fendas:normal") if e not in E["events"]]
    erros += [f"{nome}: falta o evento {e}" for e in falta]
    if not falta: erros += [f"{nome}: {e}" for e in alterna(E)]
    fam = E["components"]["minecraft:type_family"]["family"]
    if fam != ["fendas_vassoura"]: erros.append(f"{nome}: família {fam}")
    geo = geos.get(D["geometry"]["default"])
    if not geo: erros.append(f"{nome}: geometria"); continue
    ossos = {b["name"]: b for b in geo["bones"]}
    erros += [f"{nome}: pai de {b['name']}" for b in geo["bones"] if b.get("parent") and b["parent"] not in ossos]
    for t in D["textures"].values(): png(t)
    for curto, a in D["animations"].items():
        if a.startswith("controller."):
            if a not in acs: erros.append(f"{nome}: controlador {a}"); continue
            estados = acs[a]["states"]
            for n, s in estados.items():
                erros += [f"{nome}: {a} cita animação {x}" for x in s.get("animations", []) if x not in D["animations"]]
                erros += [f"{nome}: {a} vai para estado {k}" for t in s.get("transitions", []) for k in t if k not in estados]
                for p in s.get("particle_effects", []):
                    if p["effect"] not in D["particle_effects"]: erros.append(f"{nome}: partícula {p['effect']}")
                    if not any(p["locator"] in b.get("locators", {}) for b in geo["bones"]): erros.append(f"{nome}: localizador {p['locator']}")
        elif a not in anims: erros.append(f"{nome}: animação {a}")
        else: erros += [f"{nome}: {a} cita osso {o}" for o in anims[a].get("bones", {}) if o not in ossos]
    for r in D["render_controllers"]:
        if r not in rcs: erros.append(f"{nome}: render controller {r}"); continue
        for tipo, chave in (("Geometry", "geometry"), ("Texture", "textures"), ("Material", "materials")):
            erros += [f"{nome}: {r}: {tipo}.{n}" for n in re.findall(tipo + r"\.(\w+)", json.dumps(rcs[r])) if n not in D[chave]]
    for p in D["particle_effects"].values():
        if p not in parts: erros.append(f"{nome}: partícula {p}")
        else: png(parts[p]["description"]["basic_render_parameters"]["texture"])
    usados = json.dumps(D) + "".join(json.dumps(acs[a]) for a in D["animations"].values() if a in acs)
    erros += [f"{nome}: propriedade {q} não chega ao cliente" for q in set(re.findall(r"query\.property\('([^']+)'\)", usados))
              if not props.get(q, {}).get("client_sync")]
    it = le(BP / f"items/item_{nome}.json")["minecraft:item"]
    icone = it["components"]["minecraft:icon"]
    if icone not in itens: erros.append(f"item {nome}: ícone {icone}")
    else:
        png(itens[icone]["textures"])
        if itens[icone]["textures"] != f"textures/items/item_{nome}": erros.append(f"item {nome}: caminho do ícone")
    sensor = E["components"]["minecraft:damage_sensor"]["triggers"]
    if any(t["cause"] in ("all", "entity_attack", "projectile", "entity_explosion", "block_explosion", "lightning", "magic") for t in sensor):
        erros.append(f"{nome}: o sensor esconde golpes do script")
    if "minecraft:cooldown" in it["components"]: erros.append(f"item {nome}: tem cooldown")
    texto = E["components"]["minecraft:rideable"]["interact_text"]
    for c, l in lang.items():
        erros += [f"{c}: falta {k}" for k in (f"item.fendas:item_{nome}", f"entity.fendas:{nome}.name", texto) if k not in l]

P = le(RP / "entity/player.entity.json")["minecraft:client_entity"]["description"]
quem = [a for a in P["scripts"]["animate"] if isinstance(a, dict) and "fendas_vassoura_montado" in a]
if len(quem) != 1 or P["animations"].get("fendas_vassoura_montado") not in anims: erros.append("jogador: pose montado")
elif any(f"'fendas:vassoura_{i}'" not in next(iter(quem[0].values())) for i in IDS): erros.append("jogador: condição sem alguma vassoura")
for f in [*BP.rglob("*.json"), *RP.rglob("*.json")]:
    if "vassoura" in f.name or f.name in ("player.entity.json", "item_texture.json"): le(f)

if erros: sys.exit("VASSOURAS QUEBRADAS:\n  " + "\n  ".join(erros))
print("vassouras ok:", len(IDS), "entidades,", len(IDS), "itens")
