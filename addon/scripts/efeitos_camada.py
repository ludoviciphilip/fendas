#!/usr/bin/python3
"""Efeitos longos presos ao PRÓPRIO jogador (chamado por gen_aura.py), pelo mesmo caminho das barreiras
(barreira_camada.py). Teleportada pelo servidor, a entidade de cada um ficava para trás de quem andava. O desenho é o
mesmo de art/vfx (gen_vfx grava os quadros); vários podem estar acesos ao mesmo tempo, então tudo cabe numa só
propriedade, `fendas:efeitos` (src/core/camadas.ts): bits 0-2 = ossos que restam, bits 3-5 = sinos do hino e um bit
para cada um dos outros. Em 1ª pessoa nada disto aparece: o meio da tela fica livre."""

ESC = 16 / 15                    # o jogador é desenhado em 0,9375; a entidade do efeito era em 1,0
P = "query.property('fendas:efeitos')"


def _bit(b):
    return f"math.mod(math.floor({P} / {b}), 2)"


# nome -> (efeito em art/vfx, quantos vale; os mesmos números de EFEITOS_CORPO em src/core/camadas.ts)
EFEITOS = {
    "ossos": ("mg_ossos", f"math.mod({P}, 8)"),
    "hino": ("mg_hino_coro", f"math.mod(math.floor({P} / 8), 8)"),
    "pedrinhas": ("mg_pedrinhas", _bit(64)),
    "forca": ("mg_forca", _bit(128)),
    "amparo": ("mg_amparo", _bit(256)),
    "asas": ("mg_asas", _bit(512)),
    "halo": ("mg_halo", _bit(1024)),
    "egide": ("mg_egide", _bit(2048)),
    "pressa": ("mg_pressa", _bit(4096)),
}
# ficam enquanto o motivo durar: só o nascimento cresce (o encolher do fim era pelo relógio da entidade)
SEM_PRAZO = {"ossos", "pedrinhas", "hino"}
# a auréola da Vigília fica atrás da cabeça: 1,95 bloco acima dos pés e 0,3 para trás (+z é atrás)
HALO_POS = [0, round(1.95 * 16 / .9375, 2), round(.3 * 16 / .9375, 2)]


def _troca(v, de, para):
    if isinstance(v, str):
        for a, b in zip(de, para):
            v = v.replace(a, b)
        return v
    if isinstance(v, list):
        return [_troca(x, de, para) for x in v]
    if isinstance(v, dict):
        return {k: _troca(x, de, para) for k, x in v.items()}
    return v


def corpo(V, D, rcs, grava_geo, esqueleto):
    """devolve (entradas de render_controllers, animações, {nome: (animação, condição)})"""
    lista, anims, liga = [], {}, {}
    ve = "!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && !query.is_invisible && query.is_alive"
    D["scripts"]["pre_animation"] = [x for x in D["scripts"]["pre_animation"] if "variable.fendas_ef_" not in x]
    for nome, (efeito, quanto) in EFEITOS.items():
        E = V.EFEITOS[efeito]
        N, pre, relogio = len(E["quadros"]), f"ef_{nome}_", f"variable.fendas_ef_{nome}"
        aceso = f"{quanto} >= 1"
        ossos = []
        for b in E["bones"]:
            b = dict(b, name=pre + b["name"])
            b["parent"] = pre + b["parent"] if b.get("parent") else "root"
            ossos.append(b)
        for k in range(N):
            D["textures"][f"fendas_luz_ef_{nome}_{k}"] = f"textures/entity/vfx/{efeito}_{k}"
        D["geometry"][f"fendas_luz_ef_{nome}"] = grava_geo(f"ef_{nome}", E["tam"][0], E["tam"][1], esqueleto("root") + ossos)
        if "laco" in E:
            quadro = f"math.mod(math.floor({relogio} * {E['laco']}), {N})"
        else:
            quadro = f"math.min({N - 1}, math.floor({relogio} * {round((N - 1) / (E['dura'] / 20 - .05), 2)}))"
        rc = f"controller.render.fendas_luz_ef_{nome}"
        rcs[rc] = {"arrays": {"textures": {"Array.t": [f"Texture.fendas_luz_ef_{nome}_{k}" for k in range(N)]}},
                   "geometry": f"Geometry.fendas_luz_ef_{nome}", "materials": [{"*": "Material.fendas_luz"}],
                   "textures": [f"Array.t[{quadro}]"], **({"ignore_lighting": True} if E.get("claro") else {})}
        lista.append({rc: f"{ve} && {aceso}"})

        # o relógio do efeito começa quando ele acende, não quando o jogador nasceu
        dados = _troca(E["anim"], ("query.life_time", "query.property('fendas:longe')"), (relogio, quanto))
        raiz = dict(dados.get("raiz", {}))
        escala = raiz.get("scale", 1.0)
        if nome in SEM_PRAZO:
            escala = f"math.min(1.0, 0.2 + {relogio} * 2.5)"
        tam = f"{ESC:.4f}"
        if nome == "asas":      # nas costas de quem foi salvo (com a auréola) em tamanho cheio; na bênção, menores e um pouco acima
            halo = EFEITOS["halo"][1]
            tam = f"{ESC:.4f} * ({halo} >= 1 ? 1.0 : 0.8)"
            raiz["position"] = [0, f"{halo} >= 1 ? 0.0 : {round(.2 * 16 / .9375, 2)}", 0]
        if nome == "halo":
            raiz["position"] = HALO_POS
        eixos = escala if isinstance(escala, list) else [escala] * 3
        raiz["scale"] = [f"{tam} * ({x})" for x in eixos]
        anim = f"animation.fendas.camada_ef_{nome}"
        anims[anim] = {"loop": True, "bones": {pre + n: c for n, c in {**dados, "raiz": raiz}.items()}}
        liga[f"ef_{nome}"] = (anim, f"!variable.is_first_person && {aceso}")
        D["scripts"]["pre_animation"].append(f"{relogio} = {aceso} ? ({relogio} ?? 0.0) + query.delta_time : 0.0;")
    return lista, anims, liga
