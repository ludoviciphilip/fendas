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
import gen_armaduras as G
from gen_armaduras import NUMEROS, w

warnings.filterwarnings("ignore", category=DeprecationWarning)
RP = ADDON / "RP"
# id: (número da propriedade, nome). O número fica salvo no mundo: nunca muda
CORTES = {"longo_solto": (1, "Longo solto"), "tranca": (2, "Trança no ombro"), "rabo_alto": (3, "Rabo de cavalo alto"), "coque": (4, "Coque com mechas"),
          "curto_baguncado": (5, "Curto bagunçado"), "chanel": (6, "Chanel com franja"), "raspado": (7, "Raspado dos lados"), "ondulado": (8, "Ondulado no ombro")}
CORES = {"preto": (0, "Preto"), "castanho": (1, "Castanho"), "loiro": (2, "Loiro"), "ruivo": (3, "Ruivo"), "prata": (4, "Prata"),
         "vinho": (5, "Vinho"), "noite": (6, "Azul-noite"), "rosa": (7, "Rosa"), "lilas": (8, "Lilás"), "verde": (9, "Verde")}
ABERTOS = ("rosa_negra_f", "samurai_lua_f", "sol_morto_f", "catedral_f", "inverno_f", "dragao_f", "pistoleiro_f", "rei_sitiado_f", "rei_sitiado_2_f",
           "rainha_lua_f", "rainha_lua", "astronomo_f", "bruxa_pantano_f", "bruxa_pantano_2_f", "bruxa_pantano_3_f", "coracao_bosque_f",
           "mago_astronomo", "mago_viajante", "mago_arquimago", "mago_astronomo_f", "mago_viajante_f", "mago_arquimago_f")
# chapéu, aro cruzado e galhada: a peça inteira cresce por igual; recuar só a parte de trás abriria a aba ao meio
INTEIROS = ("rainha_lua_f", "rainha_lua", "astronomo_f", "bruxa_pantano_f", "bruxa_pantano_2_f", "bruxa_pantano_3_f", "coracao_bosque_f",
            "mago_astronomo", "mago_viajante", "mago_arquimago", "mago_astronomo_f", "mago_viajante_f", "mago_arquimago_f")
COM_DISCO = ("sol_morto_f", "catedral_f")
LARGO, DISCO = 1.12, 2.0   # quanto o elmo aberto alarga; quanto o disco da nuca recua


def alarga(A):
    """o mesmo elmo por fora do cabelo: a faixa se afasta da cabeça e o disco da nuca vai para trás"""
    for c in A.cubos:
        if c["peca"] != "elmo": continue
        de, ate = c["de"], c["ate"]; tras = A.nome not in INTEIROS and de[2] > 4 and (ate[0] - de[0] > 6 or c["giro"] or de[2] > 5.4)
        if c["giro"]:
            m = [(a + b) / 2 for a, b in zip(de, ate)]; d = [0, 0, DISCO] if tras else [m[0] * (LARGO - 1), .8 if m[1] > 31 else 0, m[2] * (LARGO - 1)]
            for v in (de, ate): v[0] += d[0]; v[1] += d[1]; v[2] += d[2]
            if c["pivo"]: c["pivo"] = [c["pivo"][0] + d[0], c["pivo"][1] + d[1], c["pivo"][2] + d[2]]
        elif tras:
            de[2] += DISCO; ate[2] += DISCO
        else:
            for v in (de, ate): v[0] *= LARGO; v[2] *= LARGO; v[1] += .8 if de[1] > 31 else 0
    return A


def balanco(A):
    """cada mecha no seu tempo, e a ponta atrasada em relação à raiz. Olhar para baixo ou para cima não levanta o cabelo; correr e cair, sim.
    Com capa, as de trás abrem mais, para ficar por cima do pano"""
    com_capa = sorted(NUMEROS[f.stem] for f in Path(kit.__file__).parent.glob("*.py")
                      if f.stem in NUMEROS and any(c["osso"] == "capa" for c in kit.carrega(f.stem).cubos))
    capa = "(" + " || ".join(f"query.property('fendas:arm_peito') == {k}" for k in com_capa) + ")"
    v, olha = "math.clamp(query.modified_move_speed, 0.0, 1.0)", "math.clamp(query.target_x_rotation, -60.0, 60.0)"
    cai = "math.clamp(query.vertical_speed * -2.2, 0.0, 26.0)"
    # auréola presa à nuca: o cabelo fica entre a cabeça e o disco, quase sem balançar, e o rabo de cavalo se achata para caber
    disco = "(" + " || ".join(f"query.property('fendas:arm_elmo') == {NUMEROS[i]}" for i in COM_DISCO) + ")"
    B = {"cab_gira": {"rotation": [0, f"math.clamp(query.target_y_rotation, -60.0, 60.0) * ({disco} ? -0.15 : -0.65)", 0]}}
    fundo = max((c["ate"][2] for c in A.cubos if c["osso"] == "cabelo"), default=0)
    if fundo > 7: B["cab_gira"].update(scale=[1.0, 1.0, f"{disco} ? {6.3 / fundo:.2f} : 1.0"])
    F = A.faixas()[1]
    def cede(n):   # quanto a mecha volta à vertical ao olhar para baixo: só da nuca para baixo, ou ela atravessa a cabeça
        y = F[n]["pivo"][1]; return .9 if y < 26.5 else .4 if y < 31 else 0.0
    for g, fase in (("mt_l", 0), ("mt_c", 12), ("mt_r", 24), ("mf_l", 30), ("mf_r", 200)):
        for n in (1, 2, 3):
            if f"{g}_{n}" not in F: continue
            pai = F[f"{g}_{n}"]["pai"]; primeiro = pai == "cab_gira"; desce = cede(f"{g}_{n}") - (0 if primeiro else cede(pai))
            f = fase - 65 * (n - 1); amp = (3.0, 5.0, 7.0)[n - 1]; vento = f"math.sin(query.life_time * {70 + fase // 11} + {f}) * {(1.0, 1.6, 2.4)[n - 1]}"
            passo = f"math.sin(query.modified_distance_moved * 76.34 + {f}) * {v} * {amp}"; lado = f"math.sin(query.modified_distance_moved * 38.17 + {f}) * {v} * {amp * .7:.1f} + math.sin(query.life_time * {53 + fase // 13} + {f}) * {(.8, 1.2, 1.8)[n - 1]}"
            if g[1] == "t":   # nunca para dentro das costas: o balanço soma a partir de zero
                raiz = f"math.min(0.0, {olha}) * -0.9 - math.max(0.0, {olha}) * {desce:.1f} + {v} * 12.0 + {cai} + ({capa} ? 5.0 + {v} * 8.0 : 0.0) + " if primeiro else f"math.max(0.0, {olha}) * {-desce:.1f} + {v} * 4.0 + "
                B[f"{g}_{n}"] = {"rotation": [f"({raiz}{amp} * {v} + {passo} + {vento} + 1.0) * ({disco} ? 0.12 : 1.0)", 0, f"({lado}) * ({disco} ? 0.2 : {'0.45' if primeiro else '1.0'})"]}
            else:             # frente: para fora do peito é negativo
                raiz = f"math.max(0.0, {olha}) * -0.9 - " if primeiro else "-"
                B[f"{g}_{n}"] = {"rotation": [f"{raiz}({amp * .6:.1f} * {v} + {passo.replace(str(amp), f'{amp * .6:.1f}')} + {vento} + 1.0)", 0, lado]}
    return B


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
    aberto = " || ".join([f"{elmo} == 0", *(f"{elmo} == {NUMEROS[a]}" for a in ABERTOS)])
    w(RP / "render_controllers/fendas_cabelos.rc.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.fendas_cabelo": {
        "arrays": {"geometries": {"Array.g": geos}, "textures": {"Array.t": tex}}, "geometry": f"Array.g[{cab}]", "materials": [{"*": "Material.default"}],
        "textures": [f"Array.t[math.max(0, {cab} - 1) * {len(CORES)} + {cor}]"]}}})
    D["render_controllers"].append({"controller.render.fendas_cabelo": f"{ver} && {cab} > 0 && ({aberto})"})
    # elmos abertos: versão larga enquanto há cabelo
    rp = RP / "render_controllers/fendas_armaduras.rc.json"; rc = json.loads(rp.read_text())
    largo = list(rc["render_controllers"]["controller.render.fendas_arm_elmo"]["arrays"]["geometries"]["Array.g"])
    for a in ABERTOS:
        A = kit.carrega(a); _, _, uv, lado = A.atlas(); g = alarga(A).geometria("elmo", uv, lado); g["minecraft:geometry"][0]["description"]["identifier"] = f"geometry.fendas.arm_{a}_elmo_cab"
        w(RP / f"models/entity/armaduras/{a}_elmo_cab.geo.json", g); D["geometry"][f"arm_{a}_elmo_cab"] = f"geometry.fendas.arm_{a}_elmo_cab"; largo[NUMEROS[a]] = f"Geometry.arm_{a}_elmo_cab"
    for n in ("controller.render.fendas_arm_elmo", "controller.render.fendas_arm_elmo_luz"):
        C = rc["render_controllers"].get(n)
        if C: C["arrays"]["geometries"] = {**C["arrays"]["geometries"], "Array.c": largo}; C["geometry"] = f"{cab} > 0 ? Array.c[{elmo}] : Array.g[{elmo}]"
    w(rp, rc)
    w(RP / "animations/fendas_cabelos.animation.json", {"format_version": "1.8.0", "animations": {f"animation.fendas.cabelo_{i}": {"loop": True, "bones": balanco(pelo.carrega(i))} for i in CORTES}})
    for i, (k, _) in CORTES.items():
        D["animations"][f"fendas_cabelo_{i}"] = f"animation.fendas.cabelo_{i}"; D["scripts"]["animate"].append({f"fendas_cabelo_{i}": f"!variable.is_first_person && {cab} == {k}"})
    ep.write_text(json.dumps(ent, indent=1))
    j = lambda T: json.dumps([{"id": i, "n": n, "nome": nome} for i, (n, nome) in T.items()], ensure_ascii=False, indent=2)
    (ADDON / "src/realm/cabelos_dados.ts").write_text(f"// Gerado por scripts/gen_cabelos.py. Não editar.\nexport interface Opcao {{ id: string; n: number; nome: string }}\nexport const CORTES: Opcao[] = {j(CORTES)};\nexport const CORES: Opcao[] = {j(CORES)};\n")
    print("cabelos:", len(CORTES), "cortes,", len(CORES), "cores,", len(ABERTOS), "elmos abertos")


if __name__ == "__main__":
    main()
