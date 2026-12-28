#!/usr/bin/python3
"""O Trinco pousado no ombro (chamado por gen_aura.py): camada no PRÓPRIO jogador, como o Véu (barreira_camada.py).
Uma entidade teleportada ficaria 1 a 2 blocos atrás de quem corre; presa ao osso `body`, a ave acompanha correr, pular,
girar e agachar no quadro do cliente.

O desenho é o MESMO da entidade (fam_passaro, exportado pelo bb_import): aqui só se mudam os ossos de lugar e o tamanho
(o jogador é desenhado em 0,9375). Quem diz o que mostrar é `fendas:efeitos` (src/core/camadas.ts), bits 13 a 15:
0 nada, 1 pousado, 2 a 5 grasnando para a frente, a direita, trás e a esquerda. Em 1ª pessoa não aparece.

Também mede quanto cada peitoral levanta o ombro, para a ave pousar em cima da ombreira e não dentro dela, e grava
src/magia/passaro_dados.ts (o script faz a entidade levantar voo do mesmo ponto)."""
import json
import math
from pathlib import Path

ESC = 16 / 15
X, Y, Z = 6.6, 24.25, 0.3            # ombro esquerdo (+x no arquivo): fora da cabeça e da câmera sobre o ombro direito
TETO = 4.0                          # ombreira alta demais (espinhos) não faz a ave flutuar
BASE = "math.floor(query.property('fendas:efeitos') / 8192)"
MODO = f"math.mod({BASE}, 8)"
RC = "controller.render.fendas_luz_pas"


def _p(v):
    return [round(v[0] * ESC + X, 4), round(v[1] * ESC + Y, 4), round(v[2] * ESC + Z, 4)]


def _geo(G):
    ossos = [{"name": "pas_raiz", "parent": "body", "pivot": [X, Y, Z]}]
    for b in G["bones"]:
        n = {"name": "pas_" + b["name"], "parent": "pas_" + b["parent"] if b.get("parent") else "pas_raiz", "pivot": _p(b["pivot"])}
        if b.get("rotation"):
            n["rotation"] = b["rotation"]
        cubos = []
        for c in b.get("cubes", []):
            c = dict(c, origin=_p(c["origin"]), size=[round(s * ESC, 4) for s in c["size"]])
            if "pivot" in c:
                c["pivot"] = _p(c["pivot"])
            cubos.append(c)
        if cubos:
            n["cubes"] = cubos
        ossos.append(n)
    return ossos


def _move(v):
    """chaves de posição no tamanho do jogador (rotação e escala não mudam)"""
    if isinstance(v, list):
        return [_move(x) for x in v]
    if isinstance(v, dict):
        return {k: _move(x) for k, x in v.items()}
    return round(v * ESC, 4) if isinstance(v, (int, float)) else v


def _anim(A):
    out = {}
    for osso, canais in A["bones"].items():
        out["pas_" + osso] = {c: (_move(v) if c == "position" else v) for c, v in canais.items()}
    return out


def alturas(RP, D, rcs_arm, chave="peito"):
    """número da propriedade -> quanto (em px do modelo) o ombro sobe com aquele peitoral"""
    rc = rcs_arm.get(f"controller.render.fendas_arm_{chave}")
    if not rc:
        return {}
    geos = {}
    for f in (RP / "models").rglob("*.json"):
        for g in json.loads(f.read_text()).get("minecraft:geometry", []):
            geos[g["description"]["identifier"]] = g
    out = {}
    for k, ref in enumerate(rc["arrays"]["geometries"]["Array.g"]):
        g = geos.get(D["geometry"].get(ref.split(".", 1)[1], ""))
        if not k or not g:
            continue
        pai = {b["name"]: b.get("parent") for b in g.get("bones", [])}

        def no_ombro(n):
            while n:
                if n == "head":
                    return False
                if n in ("leftArm", "body"):
                    return True
                n = pai.get(n)
            return False
        topo = 24.0
        for b in g.get("bones", []):
            if not no_ombro(b["name"]):
                continue
            for c in b.get("cubes", []):
                i = c.get("inflate", 0)
                (x0, y0, z0), (w, h, d) = c["origin"], c["size"]
                # só o que está debaixo dos pés dela
                if x0 - i < X + 1.2 and x0 + w + i > X - 1.2 and z0 - i < 1.5 and z0 + d + i > -1.8 and y0 < 29:
                    topo = max(topo, y0 + h + i)
        sobe = round(min(TETO, topo - 24.0) * 4) / 4
        if sobe > 0.25:
            out[k] = sobe
    return out


def corpo(V, D, rcs, RP, ADDON, COM_ARMA):
    """devolve (entradas de render_controllers, animações, {nome: (animação, condição)})"""
    geo = json.loads((RP / "models/entity/fam_passaro.geo.json").read_text())["minecraft:geometry"][0]
    clipes = json.loads((RP / "animations/fam_passaro.animation.json").read_text())["animations"]
    idg = "geometry.fendas.pas_ombro"
    ossos = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]},
             {"name": "body", "parent": "waist", "pivot": [0, 24, 0]}] + _geo(geo)
    dest = RP / "models/entity/camadas/pas_ombro.geo.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"format_version": "1.16.0", "minecraft:geometry": [{
        "description": dict(geo["description"], identifier=idg, visible_bounds_width=4, visible_bounds_height=4,
                            visible_bounds_offset=[0, 1.5, 0]), "bones": ossos}]}) + "\n")

    D["geometry"]["fendas_luz_pas"] = idg
    D["textures"]["fendas_luz_pas"] = "textures/entity/fam_passaro"
    D["textures"]["fendas_luz_pas_glow"] = "textures/entity/fam_passaro_glow"
    D["materials"]["fendas_pas"] = "entity_alphatest"
    ve = (f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && query.is_alive"
          f" && {COM_ARMA} && {MODO} > 0")
    asas = [{"*": True}, {"pas_wing*": False}]
    lista = []
    for nome, tex, mat in (("", "fendas_luz_pas", "fendas_pas"), ("_glow", "fendas_luz_pas_glow", "fendas_luz")):
        rcs[RC + nome] = {"geometry": "Geometry.fendas_luz_pas", "materials": [{"*": f"Material.{mat}"}],
                          "textures": [f"Texture.{tex}"], "part_visibility": asas}
        lista.append({RC + nome: ve})

    rc_arm = RP / "render_controllers/fendas_armaduras.rc.json"
    alto = alturas(RP, D, json.loads(rc_arm.read_text())["render_controllers"] if rc_arm.exists() else {})
    (ADDON / "src/magia/passaro_dados.ts").write_text(
        "// Gerado por scripts/passaro_camada.py (gen_aura.py). Não editar.\n"
        "/** ombro esquerdo em px do modelo do jogador, e quanto cada peitoral (fendas:arm_peito) o levanta */\n"
        f"export const OMBRO = {{ lado: {X}, alto: {Y} }};\n"
        f"export const OMBRO_PEITO: Record<number, number> = {json.dumps({str(k): v for k, v in alto.items()})};\n")

    q = "query.property('fendas:arm_peito')"
    por_altura = {}
    for k, v in alto.items():
        por_altura.setdefault(v, []).append(k)
    sobe = " + ".join(f"(({' || '.join(f'{q} == {k}' for k in ks)}) ? {round(v - 0.25 + 0.0, 2)} : 0.0)" for v, ks in sorted(por_altura.items())) or "0.0"
    A = lambda n: clipes[f"animation.fendas.fam_passaro.{n}"]
    lado = lambda frente, direita, tras, esquerda: f"{MODO} == 3 ? {direita} : ({MODO} == 4 ? {tras} : ({MODO} == 5 ? {esquerda} : {frente}))"
    anims = {
        "animation.fendas.camada_pas_ombro": {"loop": True, "animation_length": A("ombro")["animation_length"], "bones": _anim(A("ombro"))},
        "animation.fendas.camada_pas_grasna": {"loop": True, "animation_length": A("grasna")["animation_length"],
                                               "bones": {k: v for k, v in _anim(A("grasna")).items() if not k.startswith(("pas_wing", "pas_dobrada"))}},
        # o lugar (em cima da ombreira) e, ao grasnar, para que lado ela se vira
        "animation.fendas.camada_pas_lugar": {"loop": True, "bones": {"pas_raiz": {
            "position": [0, sobe, 0], "rotation": [0, lado("0.0", "60.0", "160.0", "-60.0"), 0]}}},
    }
    liga = {"pas_lugar": ("animation.fendas.camada_pas_lugar", f"!variable.is_first_person && {MODO} > 0"),
            "pas_ombro": ("animation.fendas.camada_pas_ombro", f"!variable.is_first_person && {MODO} > 0"),
            "pas_grasna": ("animation.fendas.camada_pas_grasna", f"!variable.is_first_person && {MODO} > 1")}
    return lista, anims, liga
