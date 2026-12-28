#!/usr/bin/python3
"""Vassouras voadoras (art/vassouras) como montarias: entidades, itens, ícones, rastro e a pose de quem monta.

O voo é o do ghast feliz, controlado pelo cliente: `minecraft:rideable` + `free_camera_controlled` +
`vertical_movement_action`, sem domar e sem arreio. Quem cria, remove e manda os eventos é o script:
  fendas:decola / fendas:pousa     liga o voo / devolve a gravidade (cai devagar, sem controle)
  fendas:rapida / fendas:normal    velocidade
  fendas:estado                    0 parada, 1 voa (solta o rastro), 2 derruba
  fendas:curva                     -30..30 graus; positivo inclina para a direita de quem monta

Roda no build.sh DEPOIS de gen_artefatos.py (gen_assets reescreve os .lang e o item_texture.json)."""
import json, math, os, sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else AQUI.parent
BP, RP = ADDON / "BP", ADDON / "RP"
sys.path.insert(0, str(AQUI.parent.parent / "art/vassouras"))
import comum as C  # noqa: E402
import icones  # noqa: E402

# voo/rapida = minecraft:flying_speed (o ghast feliz montado usa .016); sobe = velocidade ao segurar pular;
# lado/re = fração da velocidade andando de lado / de ré
NUMEROS = {
    "bruxa": dict(voo=.040, rapida=.068, sobe=.55, lado=.8, re=.5),   # a básica: a mais lenta, mas sobe melhor (Luis, 0.15.57)
    "lua":   dict(voo=.055, rapida=.092, sobe=.40, lado=.6, re=.4),   # a mais estável
    "vento": dict(voo=.060, rapida=.070, sobe=.45, lado=.8, re=.5),   # o script voa nela sempre em `rapida`
    "viva":  dict(voo=.050, rapida=.085, sobe=.32, lado=.6, re=.4),   # a que sobe mais macio
}
NOMES = {"bruxa": "Vassoura Remendada", "lua": "Vassoura das Seis Luas", "vento": "Vassoura do Gavião", "viva": "Vassoura de Outono"}
ASSENTO = [0, .25, 0]
# o que não vira dano. Golpe, flecha, explosão, raio e magia PASSAM de propósito: o script precisa do entityHurt
# (magia/vassouras.ts cancela o dano na vassoura e repassa a pancada ao dono)
SEM_DANO = ("fall", "fly_into_wall", "drowning", "suffocation", "fire", "fire_tick", "lava", "magma", "contact")
CAIXA = {"width": .7, "height": .5}
AC, ACR, RC = "controller.animation.fendas_vassoura.estado", "animation.fendas.vassoura_curva", "controller.render.fendas_vassoura"
MONTADO, CHAVE = "animation.fendas.vassoura_montado", "fendas_vassoura_montado"
TEXTO_MONTAR = "action.interact.ride.fendas_vassoura"


def grava(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def servidor(ident):
    n = NUMEROS[ident]
    vel = lambda v: {"minecraft:flying_speed": {"value": v}, "minecraft:movement": {"value": v}}
    # em sequência: os dois grupos têm os mesmos componentes, então um sai antes de o outro entrar
    troca = lambda poe, tira: {"sequence": [{"remove": {"component_groups": [tira]}}, {"add": {"component_groups": [poe]}}]}
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": f"fendas:vassoura_{ident}", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"fendas:estado": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True},
                                       "fendas:curva": {"type": "int", "range": [-30, 30], "default": 0, "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["fendas_vassoura"]},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:collision_box": CAIXA,
            "minecraft:damage_sensor": {"triggers": [{"cause": c, "deals_damage": "no"} for c in SEM_DANO]},
            "minecraft:fire_immune": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_air": True, "breathes_water": True},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:nameable": {"allow_name_tag_renaming": False, "always_show": False},
            "minecraft:loot": {"table": "loot_tables/empty.json"},
            "minecraft:transient": {},
            "minecraft:can_fly": {},
            "minecraft:movement.hover": {},
            "minecraft:jump.static": {},
            "minecraft:body_rotation_always_follows_head": {},
            "minecraft:rideable": {"seat_count": 1, "family_types": ["player"], "interact_text": TEXTO_MONTAR,
                                   "seats": [{"position": ASSENTO}]},
        },
        "component_groups": {
            "fendas:decola": {"minecraft:physics": {"has_gravity": False},
                              "minecraft:free_camera_controlled": {"strafe_speed_modifier": n["lado"], "backwards_movement_modifier": n["re"]},
                              "minecraft:vertical_movement_action": {"vertical_velocity": n["sobe"]},
                              "minecraft:spell_effects": {"remove_effects": ["slow_falling"]}},
            "fendas:pousa": {"minecraft:physics": {"has_gravity": True},
                             "minecraft:spell_effects": {"add_effects": [{"effect": "slow_falling", "duration": 999999, "visible": False,
                                                                          "display_on_screen_animation": False}]}},
            "fendas:rapida": vel(n["rapida"]),
            "fendas:normal": vel(n["voo"]),
        },
        "events": {
            "minecraft:entity_spawned": {"add": {"component_groups": ["fendas:pousa", "fendas:normal"]}},
            "fendas:decola": troca("fendas:decola", "fendas:pousa"),
            "fendas:pousa": troca("fendas:pousa", "fendas:decola"),
            "fendas:rapida": troca("fendas:rapida", "fendas:normal"),
            "fendas:normal": troca("fendas:normal", "fendas:rapida"),
        }}}


def item(ident):
    return {"format_version": "1.21.60", "minecraft:item": {
        "description": {"identifier": f"fendas:item_vassoura_{ident}", "menu_category": {"category": "items"}},
        "components": {"minecraft:icon": f"fendas_item_vassoura_{ident}", "minecraft:max_stack_size": 1, "minecraft:rarity": "rare"}}}


def textura_particula(forma):
    """8x8 branca, tingida pela partícula"""
    im = Image.new("RGBA", (8, 8)); d = ImageDraw.Draw(im); b, c = (255, 255, 255, 255), (200, 200, 200, 255)
    if forma == "faisca":
        d.rectangle((3, 1, 4, 6), fill=c); d.rectangle((1, 3, 6, 4), fill=c); d.rectangle((3, 3, 4, 4), fill=b)
    elif forma == "estrela":
        d.line((3, 0, 3, 7), fill=c); d.line((4, 0, 4, 7), fill=c); d.line((0, 3, 7, 3), fill=c); d.line((0, 4, 7, 4), fill=c)
        d.rectangle((2, 2, 5, 5), fill=b)
    elif forma == "risco":
        d.line((0, 4, 7, 4), fill=c); d.line((2, 3, 5, 3), fill=b)
    else:  # folha
        d.polygon(((0, 7), (1, 3), (4, 0), (7, 0), (7, 3), (4, 6)), fill=b, outline=c); d.line((1, 6, 5, 2), fill=(150, 150, 150, 255))
    return im


def particula(ident, r):
    s, folha, risco = r["tamanho"], r["forma"] == "folha", r["forma"] == "risco"
    some = "(1.0 - 0.7 * variable.particle_age / variable.particle_lifetime)"
    tam = [f"{C.r2(s * (2.2 if risco else 1))} * {some}", f"{C.r2(s * (.4 if risco else 1))} * {some}"]
    cores = r["cores"]
    comps = {
        "minecraft:emitter_rate_steady": {"spawn_rate": r["quantidade"], "max_particles": math.ceil(r["quantidade"] * r["vida"]) + 1},
        "minecraft:emitter_lifetime_looping": {"active_time": 1.0},
        "minecraft:emitter_shape_sphere": {"radius": .22, "direction": "outwards"},
        "minecraft:particle_initial_speed": .25,
        "minecraft:particle_lifetime_expression": {"max_lifetime": f"{r['vida']} * (0.7 + 0.3 * variable.particle_random_2)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -.9 if folha else -.1, 0], "linear_drag_coefficient": 1.2},
        "minecraft:particle_appearance_billboard": {"size": tam, "facing_camera_mode": "lookat_xyz",
                                                    "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
        "minecraft:particle_appearance_tinting": {"color": {"interpolant": "variable.particle_random_1",
                                                            "gradient": {str(i / (len(cores) - 1)): c for i, c in enumerate(cores)}}},
    }
    if folha:
        comps["minecraft:particle_initial_spin"] = {"rotation": "variable.particle_random_3 * 360", "rotation_rate": "variable.particle_random_4 * 240 - 120"}
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": f"fendas:vassoura_{ident}_rastro",
                        "basic_render_parameters": {"material": "particles_add" if r["brilha"] else "particles_alpha",
                                                    "texture": f"textures/particle/fendas_vassoura_{ident}"}},
        "components": comps}}


def cliente(ident):
    """devolve True se a vassoura tem partes acesas"""
    mod = C.carrega(ident); d = mod.modelo(); r = mod.rastro()
    cor, luz, uv, lado, _ = C.atlas(d)
    geo = C.geometria(d, uv, lado, ident)
    fim = max(c["ate"][2] for c in d["caixas"] if c["osso"].startswith(("mecha", "cerdas")))
    next(b for b in geo["minecraft:geometry"][0]["bones"] if b["name"] == "cerdas")["locators"] = {"rastro": [0, 6, C.r2(fim - 2)]}
    nome = f"vassoura_{ident}"
    grava(RP / f"models/entity/vassouras/{nome}.geo.json", geo)
    tex = RP / "textures/entity/vassouras"; tex.mkdir(parents=True, exist_ok=True)
    cor.save(tex / f"{nome}.png")
    acesa = luz.getbbox() is not None
    if acesa:
        luz.save(tex / f"{nome}_luz.png")
        grava(tex / f"{nome}_luz.texture_set.json", {"format_version": "1.16.100", "minecraft:texture_set": {
            "color": f"{nome}_luz", "metalness_emissive_roughness": [0, 255, 255]}})
    grava(RP / f"animations/fendas_{nome}.animation.json", C.animacoes(d, ident))
    grava(RP / f"particles/fendas_{nome}.json", particula(ident, r))
    (RP / "textures/particle").mkdir(parents=True, exist_ok=True)
    textura_particula(r["forma"]).save(RP / f"textures/particle/fendas_{nome}.png")
    grava(RP / f"entity/{nome}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"fendas:{nome}",
        "materials": {"default": "entity_alphatest", **({"luz": "entity_emissive_alpha"} if acesa else {})},
        "textures": {"default": f"textures/entity/vassouras/{nome}", **({"luz": f"textures/entity/vassouras/{nome}_luz"} if acesa else {})},
        "geometry": {"default": f"geometry.fendas.{nome}"},
        "animations": {**{c: f"animation.fendas.{nome}.{c}" for c in d["clipes"]}, "estado": AC, "curva": ACR},
        "particle_effects": {"rastro": f"fendas:{nome}_rastro"},
        "scripts": {"initialize": ["variable.curva = 0.0;"],
                    "pre_animation": ["variable.curva = variable.curva + (query.property('fendas:curva') - variable.curva) "
                                      "* math.min(1.0, query.delta_time * 8.0);"],
                    "animate": ["estado", "curva"]},
        "render_controllers": [RC, *([RC + "_luz"] if acesa else [])]}}})
    return acesa


def comuns():
    E = "query.property('fendas:estado')"
    estados = ("parada", "voa", "derruba")
    grava(RP / "animation_controllers/fendas_vassouras.ac.json", {"format_version": "1.10.0", "animation_controllers": {AC: {
        "initial_state": "parada",
        "states": {nome: {"animations": [nome], "blend_transition": .1 if nome == "derruba" else .25,
                          **({"particle_effects": [{"effect": "rastro", "locator": "rastro"}]} if nome == "voa" else {}),
                          "transitions": [{outro: f"{E} == {i}"} for i, outro in enumerate(estados) if outro != nome]}
                   for nome in estados}}}})
    grava(RP / "animations/fendas_vassouras.animation.json", {"format_version": "1.8.0", "animations": {
        ACR: {"loop": True, "bones": {"inclina": {"rotation": [0, 0, "-variable.curva"]}}},
        # jogador: as duas mãos à frente, juntas no santantônio
        MONTADO: {"loop": True, "bones": {"rightArm": {"rotation": ["-30.0 - this", "-this", "-14.0 - this"]},
                                          "leftArm": {"rotation": ["-30.0 - this", "-this", "14.0 - this"]}}}}})
    base = {"geometry": "Geometry.default", "textures": ["Texture.default"], "materials": [{"*": "Material.default"}]}
    grava(RP / "render_controllers/fendas_vassouras.rc.json", {"format_version": "1.10.0", "render_controllers": {
        RC: base, RC + "_luz": {"geometry": "Geometry.default", "textures": ["Texture.luz"], "materials": [{"*": "Material.luz"}],
                                "ignore_lighting": True}}})


def jogador():
    """só vale montado numa vassoura: cavalo, barco e carrinho continuam com a pose do jogo"""
    ep = RP / "entity/player.entity.json"
    ent = json.loads(ep.read_text()); D = ent["minecraft:client_entity"]["description"]
    D["animations"][CHAVE] = MONTADO
    S = D["scripts"]
    S["animate"] = [a for a in S["animate"] if not (isinstance(a, dict) and CHAVE in a)]
    quais = ", ".join(f"'fendas:vassoura_{i}'" for i in C.IDS)
    S["animate"].append({CHAVE: f"!variable.is_first_person && variable.attack_time <= 0.0 && !query.is_using_item && "
                                f"query.is_riding_any_entity_of_type({quais})"})
    ep.write_text(json.dumps(ent, indent=1))


def textos():
    linhas = {TEXTO_MONTAR: "Montar"}
    for i in C.IDS:
        linhas[f"item.fendas:item_vassoura_{i}"] = NOMES[i]
        linhas[f"entity.fendas:vassoura_{i}.name"] = NOMES[i]
    for code in ("pt_BR", "en_US"):
        p = RP / "texts" / f"{code}.lang"
        velhas = [l for l in p.read_text(encoding="utf-8").splitlines() if l.split("=", 1)[0] not in linhas]
        p.write_text("\n".join(velhas + [f"{k}={v}" for k, v in linhas.items()]) + "\n", encoding="utf-8")
    p = RP / "textures/item_texture.json"
    t = json.loads(p.read_text())
    for i in C.IDS:
        t["texture_data"][f"fendas_item_vassoura_{i}"] = {"textures": f"textures/items/item_vassoura_{i}"}
    p.write_text(json.dumps(t, indent=1) + "\n")


def main():
    (RP / "textures/items").mkdir(parents=True, exist_ok=True)
    acesas = []
    for i in C.IDS:
        grava(BP / f"entities/vassoura_{i}.json", servidor(i))
        grava(BP / f"items/item_vassoura_{i}.json", item(i))
        icones.icone(i).save(RP / f"textures/items/item_vassoura_{i}.png")
        if cliente(i): acesas.append(i)
    comuns()
    jogador()
    textos()
    print("vassouras:", ", ".join(C.IDS), "| com brilho:", ", ".join(acesas))


if __name__ == "__main__":
    main()
