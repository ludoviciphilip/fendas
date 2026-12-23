#!/usr/bin/python3
"""Cabelos 3D (0.13.43): art/cabelos/<id>.py vira geometria, uma textura por cor, ícones e a tabela do jogo.
Roda no build.sh DEPOIS de gen_armaduras.py, porque completa o jogador e o elmo. Elmo fechado esconde o cabelo; nos abertos
(ABERTOS) o elmo usa uma versão um pouco mais larga enquanto há cabelo, ou a coroa afunda nele."""
import json, sys, warnings
from pathlib import Path
from PIL import Image

ADDON = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ADDON.parent / "art/armaduras"), str(ADDON.parent / "art/cabelos"), str(ADDON / "scripts")]
import kit, pelo
from gen_armaduras import FEMININOS, w

warnings.filterwarnings("ignore", category=DeprecationWarning)
RP = ADDON / "RP"
# id: (número da propriedade, nome). O número fica salvo no mundo: nunca muda
CORTES = {"longo_solto": (1, "Longo solto"), "tranca": (2, "Trança no ombro"), "rabo_alto": (3, "Rabo de cavalo alto"), "coque": (4, "Coque com mechas"),
          "curto_baguncado": (5, "Curto bagunçado"), "chanel": (6, "Chanel com franja"), "raspado": (7, "Raspado dos lados"), "ondulado": (8, "Ondulado no ombro")}
CORES = {"preto": (0, "Preto"), "castanho": (1, "Castanho"), "loiro": (2, "Loiro"), "ruivo": (3, "Ruivo"), "prata": (4, "Prata"),
         "vinho": (5, "Vinho"), "noite": (6, "Azul-noite"), "rosa": (7, "Rosa"), "lilas": (8, "Lilás"), "verde": (9, "Verde")}
ABERTOS = ("rosa_negra_f", "samurai_lua_f", "sol_morto_f", "catedral_f", "inverno_f", "dragao_f", "pistoleiro_f", "rei_sitiado_f", "rei_sitiado_2_f")
LARGO, DISCO = 1.12, 2.0   # quanto o elmo aberto alarga; quanto o disco da nuca recua


def alarga(A):
    """o mesmo elmo por fora do cabelo: a faixa se afasta da cabeça e o disco da nuca vai para trás"""
    for c in A.cubos:
        if c["peca"] != "elmo": continue
        de, ate = c["de"], c["ate"]; tras = de[2] > 4 and (ate[0] - de[0] > 6 or c["giro"] or de[2] > 5.4)
        if c["giro"]:
            m = [(a + b) / 2 for a, b in zip(de, ate)]; d = [0, 0, DISCO] if tras else [m[0] * (LARGO - 1), .8 if m[1] > 31 else 0, m[2] * (LARGO - 1)]
            for v in (de, ate): v[0] += d[0]; v[1] += d[1]; v[2] += d[2]
            if c["pivo"]: c["pivo"] = [c["pivo"][0] + d[0], c["pivo"][1] + d[1], c["pivo"][2] + d[2]]
        elif tras:
            de[2] += DISCO; ate[2] += DISCO
        else:
            for v in (de, ate): v[0] *= LARGO; v[2] *= LARGO; v[1] += .8 if de[1] > 31 else 0
    return A


def main():
    ep = RP / "entity/player.entity.json"; ent = json.loads(ep.read_text()); D = ent["minecraft:client_entity"]["description"]
    geos, tex = ["Geometry.arm_vazio"] * (len(CORTES) + 1), []
    (RP / "textures/entity/cabelos").mkdir(parents=True, exist_ok=True); (RP / "textures/ui/cabelos").mkdir(parents=True, exist_ok=True)
    for i, (k, _) in CORTES.items():
        A = pelo.carrega(i); im, _, uv, lado = A.atlas(); g = A.geometria("elmo", uv, lado)
        g["minecraft:geometry"][0]["description"]["identifier"] = f"geometry.fendas.cab_{i}"
        w(RP / f"models/entity/cabelos/{i}.geo.json", g); D["geometry"][f"cab_{i}"] = f"geometry.fendas.cab_{i}"; geos[k] = f"Geometry.cab_{i}"
        for c in CORES:
            t = pelo.tinge(im, c); t.save(RP / f"textures/entity/cabelos/{i}_{c}.png"); D["textures"][f"cab_{i}_{c}"] = f"textures/entity/cabelos/{i}_{c}"
            tex.append(f"Texture.cab_{i}_{c}")
            v = kit.previa([(g, t)], vistas=(28,), alto=96, inclina=8, fundo=(255, 0, 255), centro=27, vao=30).convert("RGBA")
            v.putdata([(0, 0, 0, 0) if q[:3] == (255, 0, 255) else q for q in v.getdata()]); v = v.crop(v.getbbox()); f = 60 / max(v.size)
            v = v.resize((max(1, round(v.width * f)), max(1, round(v.height * f))), Image.NEAREST); o = Image.new("RGBA", (64, 64)); o.paste(v, ((64 - v.width) // 2, (64 - v.height) // 2)); o.save(RP / f"textures/ui/cabelos/{i}_{c}.png")
    for c in CORES:
        t = [kit.hexc(x) + (255,) for x in pelo.CORES[c].split()]; o = Image.new("RGBA", (16, 16))
        for y in range(1, 15):
            for x in range(1, 15): o.putpixel((x, y), t[5] if x in (1, 14) or y in (1, 14) else t[min(4, max(0, (x + y) // 6))])
        o.save(RP / f"textures/ui/cabelos/cor_{c}.png")
    cab, cor, elmo = (f"query.property('fendas:{q}')" for q in ("cabelo", "cabelo_cor", "arm_elmo"))
    ver = "!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible"
    aberto = " || ".join([f"{elmo} == 0", *(f"{elmo} == {FEMININOS[a]}" for a in ABERTOS)])
    w(RP / "render_controllers/fendas_cabelos.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_cabelo": {
        "arrays": {"geometries": {"Array.g": geos}, "textures": {"Array.t": tex}}, "geometry": f"Array.g[{cab}]", "materials": [{"*": "Material.default"}],
        "textures": [f"Array.t[math.max(0, {cab} - 1) * {len(CORES)} + {cor}]"]}}})
    D["render_controllers"].append({"controller.render.fendas_cabelo": f"{ver} && {cab} > 0 && ({aberto})"})
    # elmos abertos: versão larga enquanto há cabelo
    rp = RP / "render_controllers/fendas_armaduras.rc.json"; rc = json.loads(rp.read_text())
    largo = list(rc["render_controllers"]["controller.render.fendas_arm_elmo"]["arrays"]["geometries"]["Array.g"])
    for a in ABERTOS:
        A = kit.carrega(a); _, _, uv, lado = A.atlas(); g = alarga(A).geometria("elmo", uv, lado); g["minecraft:geometry"][0]["description"]["identifier"] = f"geometry.fendas.arm_{a}_elmo_cab"
        w(RP / f"models/entity/armaduras/{a}_elmo_cab.geo.json", g); D["geometry"][f"arm_{a}_elmo_cab"] = f"geometry.fendas.arm_{a}_elmo_cab"; largo[FEMININOS[a]] = f"Geometry.arm_{a}_elmo_cab"
    for n in ("controller.render.fendas_arm_elmo", "controller.render.fendas_arm_elmo_luz"):
        C = rc["render_controllers"].get(n)
        if C: C["arrays"]["geometries"] = {**C["arrays"]["geometries"], "Array.c": largo}; C["geometry"] = f"{cab} > 0 ? Array.c[{elmo}] : Array.g[{elmo}]"
    w(rp, rc)
    # o cabelo solto cai na vertical quando a cabeça inclina, e levanta um pouco ao correr
    w(RP / "animations/fendas_cabelos.animation.json", {"format_version": "1.8.0", "animations": {"animation.fendas.cabelo": {"loop": True, "bones": {"cabelo": {"rotation": [
        "math.clamp(-query.target_x_rotation, -60.0, 40.0) * 0.85 + math.clamp(query.modified_move_speed, 0.0, 1.0) * 14.0 + math.sin(query.life_time * 65.0) * 1.2", 0,
        "variable.tcos0 * 0.05 + math.sin(query.life_time * 47.0) * 0.8"]}}}}})
    D["animations"]["fendas_cabelo"] = "animation.fendas.cabelo"; D["scripts"]["animate"].append({"fendas_cabelo": f"!variable.is_first_person && {cab} > 0"})
    ep.write_text(json.dumps(ent, indent=1))
    j = lambda T: json.dumps([{"id": i, "n": n, "nome": nome} for i, (n, nome) in T.items()], ensure_ascii=False, indent=2)
    (ADDON / "src/realm/cabelos_dados.ts").write_text(f"// Gerado por scripts/gen_cabelos.py. Não editar.\nexport interface Opcao {{ id: string; n: number; nome: string }}\nexport const CORTES: Opcao[] = {j(CORTES)};\nexport const CORES: Opcao[] = {j(CORES)};\n")
    print("cabelos:", len(CORTES), "cortes,", len(CORES), "cores,", len(ABERTOS), "elmos abertos")


if __name__ == "__main__":
    main()
