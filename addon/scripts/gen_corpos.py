#!/usr/bin/python3
"""Corpo do Fendas (0.14): art/corpo/ vira geometrias, texturas em camadas, controladores e src/realm/corpos_dados.ts.
Roda no build.sh DEPOIS de gen_armaduras.py (usa o jogador e esconde peças de raça) e antes de gen_cabelos.py. Povo novo = um arquivo
art/corpo/<povo>.py, sem mexer aqui.

Três propriedades do jogador: fendas:corpo (0 = a skin da pessoa; 1 + corpo 0..5 + 6 * altura), fendas:pele ((povo - 1) * 8 + tom) e
fendas:face (rosto + 8 * olhos + 64 * tatuagem, tatuagem 0 = nenhuma).

Texturas: o corpo por povo, tom e corpo (ou só tipo, com TEXTURA_POR_TIPO); a cabeça por povo, tom e rosto (já com o rosto pintado);
olhos e marcas por povo. Povo com CAMADA (Forjado) tem olhos, núcleo e runas numa camada acesa, uma textura por par (olhos, marca)."""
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
    g_corpo, t_corpo = ["Geometry.arm_vazio"] * (n_povo * 6), [vazio] * (n_pele * 6)
    g_cab, t_cab = ["Geometry.arm_vazio"] * (n_povo * 8), [vazio] * (n_pele * 8)
    t_olho, t_luz, t_tatu = ([vazio] * (n_povo * 8) for _ in range(3))
    camadas = []
    for povo, m in povos:
        assert max(map(len, (m.PELES, m.ROSTOS, m.OLHOS))) <= 8 and len(m.TATUAGENS) <= 7, povo
        i = m.ID - 1
        # corpo: quem não tem caixas próprias divide as seis geometrias; a pele e a roupa de baixo é que mudam
        proprio = any(hasattr(m, a) for a in ("PECAS", "EXTRAS_CORPO"))
        if proprio: m.GEO = povo
        por_tipo = getattr(m, "TEXTURA_POR_TIPO", False)
        feitas = {}
        for c, k in enumerate(base.CORPOS):
            g, pinta, _ = base.corpo(k, m)
            nome = f"corpo_{povo}_{k}" if proprio else f"corpo_{k}"
            g_corpo[i * 6 + c] = geo(nome, g)
            for t, (_, cor) in enumerate(m.PELES):
                quem = f"{povo}_{k[0] if por_tipo else k}_{t}"
                if quem not in feitas: feitas[quem] = tex(quem, pinta(cor))
                t_corpo[(i * 8 + t) * 6 + c] = feitas[quem]
        # cabeça: o rosto já vem pintado na pele; quem tem silhueta própria por rosto (EXTRAS_POR_ROSTO) tem uma geometria para cada um
        por_rosto = getattr(m, "EXTRAS_POR_ROSTO", None)
        for r, (_, desenha) in enumerate(m.ROSTOS):
            g, pinta = base.cabeca(f"{povo}{r}" if por_rosto else povo, por_rosto[r] if por_rosto else m.EXTRAS, repete=bool(por_rosto))
            g_cab[i * 8 + r] = geo(f"cabeca_{povo}{r}" if por_rosto else f"cabeca_{povo}", g)
            for t, (_, cor) in enumerate(m.PELES):
                im = pinta(cor); rosto = Image.new("RGBA", base.LADO_CABECA); desenha(rosto, cor); im.alpha_composite(rosto)
                t_cab[(i * 8 + t) * 8 + r] = tex(f"{povo}_rosto{r}_{t}", im)
        if hasattr(m, "CAMADA"):   # olhos e marcas vão na camada acesa, uma textura por par (olhos, marca)
            m.GEO = povo; gs, texturas = [], []
            for c, k in enumerate(base.CORPOS):
                g, pinta_c = base.camada(k, m); gs.append(geo(f"camada_{povo}_{k}", g))
            for o in range(len(m.OLHOS)):
                for a in range(len(m.TATUAGENS) + 1):
                    texturas.append(tex(f"{povo}_luz{o}_{a}", pinta_c(o, a))); acende(T / f"{povo}_luz{o}_{a}.png")
            camadas.append((povo, m, gs, texturas))
            continue
        for o, (_, desenha) in enumerate(m.OLHOS):
            im = Image.new("RGBA", base.LADO_CABECA); desenha(im); t_olho[i * 8 + o] = tex(f"{povo}_olho{o}", im)
            if not m.BRILHA: continue
            br = Image.new("RGBA", base.LADO_CABECA); desenha(br, True); t_luz[i * 8 + o] = tex(f"{povo}_olho{o}_glow", br); acende(T / f"{povo}_olho{o}_glow.png")
        for a, (_, desenha) in enumerate(m.TATUAGENS, 1):
            im = Image.new("RGBA", base.LADO_CABECA); desenha(im); t_tatu[i * 8 + a] = tex(f"{povo}_tatu{a}", im)

    # olhos e marcas: a cabeça de novo, um fio maior por camada. No mesmo plano da pele o jogo desenha só a pele (Luis, 24/12)
    def por_cima(nome, folga):
        g, _ = base.cabeca(nome, [])
        for b in g["minecraft:geometry"][0]["bones"]:
            for c in b.get("cubes", []): c["inflate"] = folga
        return geo(f"cabeca_{nome}", g)
    g_tatu, g_olhos, g_luz = por_cima("por_cima_marca", .06), por_cima("por_cima_olhos", .12), por_cima("por_cima_luz", .18)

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
    g_do_corpo = f"Array.g[{povo_i} * 6 + {qual}]"
    controlador("corpo", g_do_corpo, g_corpo, t_do_corpo, t_corpo, partes=vis)
    # 1ª pessoa: só o braço (de mão vazia ou com mapa, como o do jogo), na cor da pele
    dir_ = "query.get_equipped_item_name('main_hand') == '' || variable.mainhand_map_or_photo"
    esq = "variable.offhand_map_or_photo || variable.two_handed_map"
    controlador("corpo_mao", g_do_corpo, g_corpo, t_do_corpo, t_corpo,
                partes=[{"*": False}, {"rightArm": dir_}, {"c_peito_rightArm": dir_}, {"leftArm": esq}, {"c_peito_leftArm": esq}])
    orelhas = " || ".join([f"{peca('elmo')} == 0", *(f"{peca('elmo')} == {FEMININOS[a]}" for a in ABERTOS)])
    cab = f"Array.g[{povo_i} * 8 + math.mod({FACE}, 8)]"
    controlador("cabeca", cab, g_cab, f"Array.t[{PELE} * 8 + math.mod({FACE}, 8)]", t_cab, partes=[{"*": True}, {"orelhas": orelhas}])
    controlador("tatuagem", g_tatu, None, f"Array.t[{povo_i} * 8 + math.floor({FACE} / 64)]", t_tatu)
    olho = f"Array.t[{povo_i} * 8 + math.mod(math.floor({FACE} / 8), 8)]"
    controlador("olhos", g_olhos, None, olho, t_olho)
    controlador("olhos_luz", g_luz, None, olho, t_luz, material="Material.arm_luz")
    for povo, m, gs, texturas in camadas:
        controlador(f"camada_{povo}", f"Array.g[{qual}]", gs, f"Array.t[math.mod(math.floor({FACE} / 8), 8) * {len(m.TATUAGENS) + 1} + math.floor({FACE} / 64)]",
                    texturas, material="Material.arm_luz", partes=[{"*": True}, *({f"p_{p}_*": q} for p, q in sem.items())])
    w(RP / "render_controllers/fendas_corpo.rc.json", {"format_version": "1.10.0", "render_controllers": rc})

    # ---- jogador: os do jogo param quando há corpo; os nossos entram
    lista = D["render_controllers"]
    lista[:] = [r for r in lista if not (isinstance(r, dict) and next(iter(r)).startswith(("controller.render.fendas_corpo", "controller.render.fendas_cabeca",
                "controller.render.fendas_rosto", "controller.render.fendas_tatuagem", "controller.render.fendas_olhos", "controller.render.fendas_camada")))]
    achou = set()
    for r in lista:
        if not isinstance(r, dict): continue
        (n, q), = r.items()
        if n in ("controller.render.player.first_person", "controller.render.player.third_person"):
            r[n] = q.replace(SKIN, "") + SKIN; achou.add(n)
    assert len(achou) == 2, f"controladores do jogador: {achou}"
    ver = f"!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && {CORPO} > 0"
    lista.append({"controller.render.fendas_corpo_mao": f"variable.is_first_person && !query.is_spectator && {CORPO} > 0"})
    for n, mais in (("corpo", ""), ("cabeca", ""), ("tatuagem", f" && {FACE} >= 64"), ("olhos", ""), ("olhos_luz", "")):
        lista.append({f"controller.render.fendas_{n}": ver + mais})
    for povo, m, _, _ in camadas:
        lista.append({f"controller.render.fendas_camada_{povo}": f"{ver} && math.floor({PELE} / 8) == {m.ID - 1}"})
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
