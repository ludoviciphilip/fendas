#!/usr/bin/python3
"""Corpo do Fendas (0.14): art/corpo/ vira geometrias, texturas em camadas, controladores e src/realm/corpos_dados.ts.
Roda no build.sh DEPOIS de gen_armaduras.py (usa o jogador e esconde peças de raça) e antes de gen_cabelos.py. Povo novo = um arquivo
art/corpo/<povo>.py, sem mexer aqui.

Três propriedades do jogador: fendas:corpo (0 = a skin da pessoa; 1 + corpo 0..5 + 6 * altura), fendas:pele ((povo - 1) * 8 + tom) e
fendas:face (rosto + 8 * olhos + 64 * tatuagem, tatuagem 0 = nenhuma)."""
import json, sys, warnings
from pathlib import Path
from PIL import Image

ADDON = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ADDON.parent / "art/armaduras"), str(ADDON.parent / "art/corpo"), str(ADDON / "scripts")]
import base
from gen_armaduras import FEMININOS, acende, w
from gen_cabelos import ABERTOS

warnings.filterwarnings("ignore", category=DeprecationWarning)
RP = ADDON / "RP"
CORPO, PELE, FACE = (f"query.property('fendas:{q}')" for q in ("corpo", "pele", "face"))
SKIN = f" && {CORPO} == 0"   # o que se acrescenta aos controladores do jogo para a skin sair de cena


def main():
    ep = RP / "entity/player.entity.json"; ent = json.loads(ep.read_text()); D = ent["minecraft:client_entity"]["description"]
    T = RP / "textures/entity/corpo"; T.mkdir(parents=True, exist_ok=True)
    povos = base.povos()
    n_pele = max((m.ID - 1) * 8 + len(m.PELES) for _, m in povos)
    n_povo = max(m.ID for _, m in povos)

    def tex(nome, im):
        im.save(T / f"{nome}.png"); D["textures"][f"fendas_c_{nome}"] = f"textures/entity/corpo/{nome}"
        return f"Texture.fendas_c_{nome}"

    def geo(nome, g):
        w(RP / f"models/entity/corpo/{nome}.geo.json", g); D["geometry"][f"fendas_{nome}"] = g["minecraft:geometry"][0]["description"]["identifier"]
        return f"Geometry.fendas_{nome}"

    vazio = tex("vazio", Image.new("RGBA", base.LADO_CABECA))
    g_corpo, t_corpo = [], [vazio] * (n_pele * 6)
    g_cab, t_cab = ["Geometry.arm_vazio"] * n_povo, [vazio] * n_pele
    t_rosto = [vazio] * (n_pele * 8)
    t_olho, t_luz, t_tatu = ([vazio] * (n_povo * 8) for _ in range(3))
    # o desenho dos seis corpos é o mesmo para todo povo; a pele e a roupa de baixo é que mudam
    for c, k in enumerate(base.CORPOS):
        for j, (povo, m) in enumerate(povos):
            g, pinta, _ = base.corpo(k, m.ROUPA)
            if j == 0: g_corpo.append(geo(f"corpo_{k}", g))
            for t, (_, cor) in enumerate(m.PELES):
                p = (m.ID - 1) * 8 + t
                t_corpo[p * 6 + c] = tex(f"{povo}_{k}_{t}", pinta(cor))
    for povo, m in povos:
        assert max(map(len, (m.PELES, m.ROSTOS, m.OLHOS))) <= 8 and len(m.TATUAGENS) <= 7, povo
        i = m.ID - 1
        g, pinta = base.cabeca(povo, m.EXTRAS); g_cab[i] = geo(f"cabeca_{povo}", g)
        for t, (_, cor) in enumerate(m.PELES):
            p = i * 8 + t; t_cab[p] = tex(f"{povo}_cabeca_{t}", pinta(cor))
            for r, (_, desenha) in enumerate(m.ROSTOS):
                im = Image.new("RGBA", base.LADO_CABECA); desenha(im, cor); t_rosto[p * 8 + r] = tex(f"{povo}_rosto{r}_{t}", im)
        for o, (_, desenha) in enumerate(m.OLHOS):
            im = Image.new("RGBA", base.LADO_CABECA); desenha(im); t_olho[i * 8 + o] = tex(f"{povo}_olho{o}", im)
            if not m.BRILHA: continue
            br = Image.new("RGBA", base.LADO_CABECA); desenha(br, True); t_luz[i * 8 + o] = tex(f"{povo}_olho{o}_glow", br); acende(T / f"{povo}_olho{o}_glow.png")
        for a, (_, desenha) in enumerate(m.TATUAGENS, 1):
            im = Image.new("RGBA", base.LADO_CABECA); desenha(im); t_tatu[i * 8 + a] = tex(f"{povo}_tatu{a}", im)

    # ---- controladores
    qual = f"math.mod({CORPO} - 1, 6)"
    povo_i = f"math.floor({PELE} / 8)"
    rc = {}
    peca = lambda p: f"query.property('fendas:arm_{p}')"
    sem = dict(peito=f"{peca('peito')} == 0", calca=f"{peca('calca')} == 0", perna=f"{peca('calca')} == 0 && {peca('bota')} == 0", bota=f"{peca('bota')} == 0")
    vis = [{"*": True}]
    for p, q in sem.items():
        vis += [{f"c_{p}_*": q}, {f"k_{p}_*": f"!({q})"}]
    def controlador(nome, geom, arr_g, textura, arr_t, material="Material.default", partes=None):
        arr = {"textures": {"Array.t": arr_t}}
        if arr_g: arr["geometries"] = {"Array.g": arr_g}
        rc[f"controller.render.fendas_{nome}"] = {"arrays": arr, "geometry": geom, "materials": [{"*": material}], "textures": [textura],
                                                  **({"part_visibility": partes} if partes else {})}
    t_do_corpo = f"Array.t[{PELE} * 6 + {qual}]"
    controlador("corpo", f"Array.g[{qual}]", g_corpo, t_do_corpo, t_corpo, partes=vis)
    # 1ª pessoa: só o braço (de mão vazia ou com mapa, como o do jogo), na cor da pele
    dir_ = "query.get_equipped_item_name('main_hand') == '' || variable.mainhand_map_or_photo"
    esq = "variable.offhand_map_or_photo || variable.two_handed_map"
    controlador("corpo_mao", f"Array.g[{qual}]", g_corpo, t_do_corpo, t_corpo,
                partes=[{"*": False}, {"rightArm": dir_}, {"c_peito_rightArm": dir_}, {"leftArm": esq}, {"c_peito_leftArm": esq}])
    orelhas = " || ".join([f"{peca('elmo')} == 0", *(f"{peca('elmo')} == {FEMININOS[a]}" for a in ABERTOS)])
    cab = f"Array.g[{povo_i}]"
    controlador("cabeca", cab, g_cab, f"Array.t[{PELE}]", t_cab, partes=[{"*": True}, {"orelhas": orelhas}])
    controlador("rosto", cab, g_cab, f"Array.t[{PELE} * 8 + math.mod({FACE}, 8)]", t_rosto)
    controlador("tatuagem", cab, g_cab, f"Array.t[{povo_i} * 8 + math.floor({FACE} / 64)]", t_tatu)
    olho = f"Array.t[{povo_i} * 8 + math.mod(math.floor({FACE} / 8), 8)]"
    controlador("olhos", cab, g_cab, olho, t_olho)
    controlador("olhos_luz", cab, g_cab, olho, t_luz, material="Material.arm_luz")
    w(RP / "render_controllers/fendas_corpo.rc.json", {"format_version": "1.10.0", "render_controllers": rc})

    # ---- jogador: os do jogo param quando há corpo; os nossos entram
    lista = D["render_controllers"]
    lista[:] = [r for r in lista if not (isinstance(r, dict) and next(iter(r)).startswith(("controller.render.fendas_corpo", "controller.render.fendas_cabeca",
                "controller.render.fendas_rosto", "controller.render.fendas_tatuagem", "controller.render.fendas_olhos")))]
    achou = set()
    for r in lista:
        if not isinstance(r, dict): continue
        (n, q), = r.items()
        if n in ("controller.render.player.first_person", "controller.render.player.third_person"):
            r[n] = q.replace(SKIN, "") + SKIN; achou.add(n)
    assert len(achou) == 2, f"controladores do jogador: {achou}"
    ver = f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && {CORPO} > 0"
    lista.append({"controller.render.fendas_corpo_mao": f"variable.is_first_person && !query.is_spectator && {CORPO} > 0"})
    for n, mais in (("corpo", ""), ("cabeca", ""), ("rosto", ""), ("tatuagem", f" && {FACE} >= 64"), ("olhos", ""), ("olhos_luz", "")):
        lista.append({f"controller.render.fendas_{n}": ver + mais})
    D["materials"]["arm_luz"] = "entity_emissive_alpha"
    escala = f"math.floor(({CORPO} - 1) / 6)"
    faixa = lambda a: f"({escala} == 0 ? {a[0]} : ({escala} == 1 ? {a[1]} : {a[2]}))"
    alt = faixa([a for _, a in base.ALTURAS])
    for _, m in povos:   # povo com faixa própria de altura (mesmos nomes Baixa/Média/Alta)
        if hasattr(m, "ALTURAS"): alt = f"({povo_i} == {m.ID - 1} ? {faixa(m.ALTURAS)} : {alt})"
    D["scripts"]["scale"] = f"{CORPO} > 0 ? 0.9375 * {alt} : 0.9375"
    ep.write_text(json.dumps(ent, indent=1))

    # ---- chifres, gola etc. de "usar a minha skin" não entram no corpo do Fendas
    rp = RP / "render_controllers/fendas_race.rc.json"; race = json.loads(rp.read_text())
    for v in race["render_controllers"]["controller.render.fendas_race"]["part_visibility"]:
        (b, q), = v.items()
        if isinstance(q, str) and any(b.startswith(f"{povo}_{peca_}") for povo, m in povos for peca_ in m.ESCONDE_PECAS):
            v[b] = q.replace(SKIN, "") + SKIN
    w(rp, race)

    # ---- tabela do jogo
    T_ = {povo: {"n": m.ID, "nome": m.NOME, "peles": [n for n, _ in m.PELES], "rostos": [n for n, _ in m.ROSTOS],
                 "olhos": [n for n, _ in m.OLHOS], "tatuagens": ["Nenhuma", *(n for n, _ in m.TATUAGENS)]} for povo, m in povos}
    j = lambda o: json.dumps(o, ensure_ascii=False, indent=2)
    (ADDON / "src/realm/corpos_dados.ts").write_text(
        "// Gerado por scripts/gen_corpos.py. Não editar. Os índices ficam salvos no jogador: as listas só crescem no fim.\n"
        "export interface PovoCorpo { n: number; nome: string; peles: string[]; rostos: string[]; olhos: string[]; tatuagens: string[] }\n"
        f"export const POVOS_CORPO: Record<string, PovoCorpo> = {j(T_)};\n"
        f"export const PORTES: string[] = {j(list(base.PORTES))};\nexport const ALTURAS: string[] = {j([n for n, _ in base.ALTURAS])};\n")
    print("corpos:", len(g_corpo), "corpos,", len(povos), "povos,", sum(k.startswith("fendas_c_") for k in D["textures"]), "texturas")


if __name__ == "__main__":
    main()
