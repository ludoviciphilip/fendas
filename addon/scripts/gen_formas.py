#!/usr/bin/python3
"""Formas do Mudapele e do Forjado (0.14): art/formas/ vira geometrias, texturas, controladores e clipes, desenhados no jogador
pela propriedade fendas:forma (1 fera, 2 asas, 3 miúda, 4 couraça, 5 pele-mãe, 6 martelo, 7 canhão, 8 fortaleza, 9 desmontado).
Roda no build.sh DEPOIS de todos os geradores que mexem no jogador (gen_corpos, gen_cabelos, gen_luvas, gen_aureolas),
porque nas formas de corpo inteiro (1, 3, 5, 8, 9) tira de cena o que eles desenham.

Os ossos das formas 1, 3 e 5 (e os extras das outras) têm nomes próprios: os clipes do jogador não mexem neles.
Nas formas 6 e 7 só o braço direito (com a manga da armadura, a luva e o item) some, por escala: o resto do jogador continua.
O corpo de gente, a armadura, o cabelo e o item da mão somem por dois caminhos: os render controllers param, e uma
animação zera a escala de `root` (e com ele tudo o que se prende ao esqueleto, inclusive armas e itens vanilla)."""
import json, re, sys, warnings
from pathlib import Path

ADDON = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ADDON.parent / "art/formas"), str(ADDON.parent / "art/armaduras"), str(ADDON / "scripts")]
import base
from gen_armaduras import acende, w

warnings.filterwarnings("ignore", category=DeprecationWarning)
RP = ADDON / "RP"
# número da propriedade -> arquivo
FORMAS = {1: "fera", 2: "asas", 3: "miuda", 4: "couraca", 5: "mae", 6: "martelo", 7: "canhao", 8: "fortaleza", 9: "desmontado"}
INTEIRAS = (1, 3, 5, 8, 9)
SEM_BRACO = (6, 7)
COM_MAOS = (1, 5, 6, 7)   # as que desenham algo em 1ª pessoa (ossos fp_*)

Q = "query.property('fendas:forma')"
INTEIRA = "(" + " || ".join(f"{Q} == {n}" for n in INTEIRAS) + ")"
FORA = " && !" + INTEIRA          # o que se acrescenta aos desenhos do corpo de gente
VS = "query.vertical_speed"
NO_AR = "!query.is_on_ground && !query.is_in_water && !query.is_riding"
ANDA = "query.modified_move_speed > 0.05"
MAOS = ("fp_r", "fp_l", "fp_n")   # ossos que só aparecem em 1ª pessoa


def na_raiz(g):
    """os ossos soltos da forma ficam presos ao `root`, como as saias (que se animam); os de 1ª pessoa continuam soltos"""
    ossos = g["minecraft:geometry"][0]["bones"]
    if not any(o["name"] == "root" for o in ossos): ossos.insert(0, {"name": "root", "pivot": [0, 0, 0]})
    for o in ossos:
        if "parent" not in o and o["name"] != "root" and o["name"] not in MAOS: o["parent"] = "root"
    return g


def controlador_de_corpo(a):
    """parado, andar, correr, no ar"""
    ar, corre = {"ar": NO_AR}, {"correr": f"query.is_sprinting && {ANDA}"}
    E = {"parado": [ar, corre, {"andar": ANDA}],
         "andar": [ar, corre, {"parado": f"!({ANDA})"}],
         "correr": [ar, {"andar": f"!query.is_sprinting && {ANDA}"}, {"parado": f"!({ANDA})"}],
         "ar": [{"parado": f"!({NO_AR})"}]}
    return {"initial_state": "parado", "states": {e: {"animations": [a[e]], "transitions": t, "blend_transition": .18, "blend_via_shortest_path": True} for e, t in E.items()}}


def controlador_de_asas(a):
    sobe, cai = f"{NO_AR} && {VS} > 0.6", f"{NO_AR} && {VS} < -7.0"
    E = {"chao": [{"sobe": sobe}, {"mergulha": cai}, {"plana": NO_AR}],
         "sobe": [{"chao": f"!({NO_AR})"}, {"mergulha": cai}, {"plana": f"{VS} < 0.2"}],
         "plana": [{"chao": f"!({NO_AR})"}, {"sobe": sobe}, {"mergulha": cai}],
         "mergulha": [{"chao": f"!({NO_AR})"}, {"sobe": sobe}, {"plana": f"{VS} > -5.5"}]}
    return {"initial_state": "chao", "states": {e: {"animations": [a[e]], "transitions": t, "blend_transition": .25, "blend_via_shortest_path": True} for e, t in E.items()}}


def main():
    ep = RP / "entity/player.entity.json"; ent = json.loads(ep.read_text()); D = ent["minecraft:client_entity"]["description"]
    T = RP / "textures/entity/formas"; T.mkdir(parents=True, exist_ok=True)
    geos, texs, luzes = ["Geometry.arm_vazio"] * (len(FORMAS) + 1), ["Texture.default"] * (len(FORMAS) + 1), ["Texture.default"] * (len(FORMAS) + 1)
    anims, ctrls, animar, brilham, resumo = {}, {}, [], [], []
    for n, nome in FORMAS.items():
        A, m = base.carrega(nome)
        cor, luz, uv, lado, _ = A.textura()
        chave = f"fendas_forma_{nome}"
        w(RP / f"models/entity/formas/{nome}.geo.json", na_raiz(A.geo(uv, lado))); D["geometry"][chave] = f"geometry.fendas.forma_{nome}"; geos[n] = f"Geometry.{chave}"
        cor.save(T / f"{nome}.png"); D["textures"][chave] = f"textures/entity/formas/{nome}"; texs[n] = f"Texture.{chave}"
        if luz.getbbox():
            luz.save(T / f"{nome}_glow.png"); acende(T / f"{nome}_glow.png")
            D["textures"][chave + "_glow"] = f"textures/entity/formas/{nome}_glow"; luzes[n] = f"Texture.{chave}_glow"; brilham.append(n)
        C = m.clipes()
        meu, sou = {}, f"{Q} == {n}"
        for grupo in ("laco", "estado", "golpe"):
            for k, c in C[grupo].items():
                anims[f"animation.fendas.forma_{nome}_{k}"] = c
                if grupo != "golpe":   # os golpes são tocados pelo script (/playanimation)
                    D["animations"][f"{chave}_{k}"] = f"animation.fendas.forma_{nome}_{k}"; meu[k] = f"{chave}_{k}"
                if grupo == "laco": animar.append({f"{chave}_{k}": sou})
        if C["estado"]:
            cid = f"controller.animation.fendas.forma_{nome}"
            ctrls[cid] = controlador_de_asas(meu) if nome == "asas" else controlador_de_corpo(meu)
            D["animations"][chave] = cid; animar.append({chave: sou})
        resumo.append(f"{nome} {len(A.cubos)} cubos {lado}px")

    anims["animation.fendas.forma_some"] = {"loop": True, "bones": {o: {"scale": 0.0} for o in ("rightItem", "leftItem")}}   # o `root` não: os ossos da forma são filhos dele
    D["animations"]["fendas_forma_some"] = "animation.fendas.forma_some"
    animar.insert(0, {"fendas_forma_some": INTEIRA})
    anims["animation.fendas.forma_sem_braco"] = {"loop": True, "bones": {o: {"scale": 0.0} for o in ("rightArm", "rightItem")}}
    D["animations"]["fendas_forma_sem_braco"] = "animation.fendas.forma_sem_braco"
    animar.insert(1, {"fendas_forma_sem_braco": " || ".join(f"{Q} == {n}" for n in SEM_BRACO)})
    # um arquivo por forma: um erro em uma não derruba as outras
    grupos = {}
    for k, c in anims.items(): grupos.setdefault(next((n for n in FORMAS.values() if k.startswith(f"animation.fendas.forma_{n}_")), "geral"), {})[k] = c
    (RP / "animations/fendas_formas.animation.json").unlink(missing_ok=True)
    for n, a in grupos.items(): w(RP / f"animations/fendas_forma_{n}.animation.json", {"format_version": "1.8.0", "animations": a})
    w(RP / "animation_controllers/fendas_formas.animation_controllers.json", {"format_version": "1.10.0", "animation_controllers": ctrls})
    D["scripts"]["animate"] = [a for a in D["scripts"]["animate"] if not (isinstance(a, dict) and next(iter(a)).startswith("fendas_forma"))] + animar

    # ---- desenhos
    def rc(textura, material="Material.default", partes=None):
        return {"arrays": {"geometries": {"Array.g": geos}, "textures": {"Array.t": textura}}, "geometry": f"Array.g[{Q}]", "materials": [{"*": material}],
                "textures": [f"Array.t[{Q}]"], **({"part_visibility": partes} if partes else {})}
    D["materials"]["arm_luz"] = "entity_emissive_alpha"
    sem_maos = [{"*": True}] + [{o: False} for o in MAOS]
    so_maos = [{"*": False}] + [{o: True} for o in MAOS]
    w(RP / "render_controllers/fendas_formas.rc.json", {"format_version": "1.10.0", "render_controllers": {
        # o corpo do jogo, invisível: sem ele em cena o jogo não anima o item na mão nem os ossos novos (Luis, 24/12)
        "controller.render.fendas_esqueleto": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
                                               "part_visibility": [{"*": False}, {"rightItem": f"!{INTEIRA}"}, {"leftItem": f"!{INTEIRA}"}]},
        "controller.render.fendas_forma": rc(texs, partes=sem_maos),
        "controller.render.fendas_forma_luz": rc(luzes, "Material.arm_luz", sem_maos),
        "controller.render.fendas_forma_mao": rc(texs, partes=so_maos),
        "controller.render.fendas_forma_mao_luz": rc(luzes, "Material.arm_luz", so_maos)}})

    lista = []
    for r in D["render_controllers"]:
        nome, cond = next(iter(r.items())) if isinstance(r, dict) else (r, "1.0")
        if nome.startswith(("controller.render.fendas_forma", "controller.render.fendas_esqueleto")): continue
        if not nome.endswith(("spectator", ".map")): cond = re.sub(r" && !\(query\.property\('fendas:forma'\)[^&]*\)$", "", cond) + FORA
        lista.append({nome: cond})
    ver = f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && {Q} > 0 && {Q} <= {len(FORMAS)}"
    lista.append({"controller.render.fendas_forma": ver})
    lista.append({"controller.render.fendas_forma_luz": f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && ({' || '.join(f'{Q} == {n}' for n in brilham)})"})
    lista.append({"controller.render.fendas_forma_mao": "variable.is_first_person && !query.is_spectator && !query.is_invisible && (" + " || ".join(f"{Q} == {n}" for n in COM_MAOS) + ")"})
    lista.append({"controller.render.fendas_forma_mao_luz": "variable.is_first_person && !query.is_spectator && !query.is_invisible && (" + " || ".join(f"{Q} == {n}" for n in COM_MAOS if n in brilham) + ")"})
    lista.insert(0, {"controller.render.fendas_esqueleto": "!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible"
                     f" && (query.property('fendas:corpo') > 0 || {INTEIRA})"})
    D["render_controllers"] = lista

    # ---- a altura do corpo do Fendas não vale para a fera
    antes = re.sub(r"^\(query\.property\('fendas:forma'\) == [^?]*\? 0\.9375 : \((.*)\)$", r"\1", D["scripts"].get("scale", "0.9375"))
    marca = f"{INTEIRA} ? 0.9375 : "
    if not antes.startswith(marca): D["scripts"]["scale"] = f"{marca}({antes})"
    ep.write_text(json.dumps(ent, indent=1))
    print("formas:", ", ".join(resumo), "| brilho:", brilham, "| clipes:", len(anims))


if __name__ == "__main__":
    main()
