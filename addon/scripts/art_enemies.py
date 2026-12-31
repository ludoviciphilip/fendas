#!/usr/bin/env python3
"""Gera modelos, texturas, animações e entidades (RP+BP) do roster de inimigos do
Overworld 0.11 ("O Mundo Vivo" — ver docs/concept/inimigos.md).

Separado de art_mobs.py/art_npcs.py (não os edita): reaproveita helpers de IO,
Atlas/Geo, escritores de RP/BP e utilidades de cor de art_mobs.py por import direto
do arquivo (sem rodar seu bloco __main__).

Texturas aqui são "cel-shaded" por bandas planas (3-4 tons) + contorno de 1px, SEM
ruído procedural (diferente do padrão de art_mobs.py/art_npcs.py) — pedido explícito
da brief de inimigos 0.11.

Telegrafia: todo inimigo tem animações windup/attack/recovery/hit/death tocadas por
uma animation controller lida pela propriedade de entidade `fendas:acao` (int,
0=idle/livre, 1..N=ação específica, ver ACAO por entidade). Bosses de fase múltipla
também têm `fendas:fase` (int) trocada por minecraft:environment_sensor (actor_health)
+ evento set_property — ver docs/concept/inimigos_impl.md.

Rodar: FENDAS_ADDON_ROOT=/caminho/addon /usr/bin/python3 addon/scripts/art_enemies.py
(idempotente, seeds fixas). Escreve SOMENTE em
  RP/{models,textures,animations,animation_controllers,entity,render_controllers}/...
  BP/{entities,loot_tables}/...
  art_previews/...
sob o ROOT (default: addon/, mas respeita FENDAS_ADDON_ROOT para redirecionar saída —
NUNCA aponta para addon/RP|BP reais quando usado por um subagente/sandbox).
"""
import importlib.util
import json
import math
import os
from pathlib import Path

from PIL import Image

import anim_lib

# --------------------------------------------------------- import art_mobs ----
_ART_MOBS_PATH = Path(__file__).resolve().parent / "art_mobs.py"
_spec = importlib.util.spec_from_file_location("art_mobs", _ART_MOBS_PATH)
art_mobs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(art_mobs)  # define funcoes/classes; nao roda o bloco __main__

Atlas = art_mobs.Atlas
Geo = art_mobs.Geo
w = art_mobs.w
wpng = art_mobs.wpng
shade = art_mobs.shade
with_alpha = art_mobs.with_alpha
lerp = art_mobs.lerp
clamp = art_mobs.clamp
outlined = art_mobs.outlined
ragged_bottom = art_mobs.ragged_bottom
eye_slit = art_mobs.eye_slit
rune_strip = art_mobs.rune_strip
write_rp = art_mobs.write_rp
write_bp = art_mobs.write_bp
base_targeting = art_mobs.base_targeting
build_biped_leg = art_mobs.build_biped_leg
write_loot_empty = art_mobs.write_loot_empty
LOOT_EMPTY_PATH = art_mobs.LOOT_EMPTY_PATH
OUTLINE = art_mobs.OUTLINE

ROOT = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else _ART_MOBS_PATH.resolve().parent.parent
RP, BP = ROOT / "RP", ROOT / "BP"
PREV = ROOT / "art_previews"

TRANSPARENT = lambda x, y, w_, h_: (0, 0, 0, 0)

# ===================================================================== pintura
# Convenção desta brief: SEM ruído procedural. Cel-shading por bandas planas +
# contorno/AO de 1px crisp (reaproveitando `outlined` de art_mobs, que já é flat).

def _gate(k):
    """v0.11.1: 'move' só toca andando (clipes do Blockbench não multiplicam pela velocidade);
    'idle' some quando anda. Peso de blend pela velocidade."""
    if k == "move":
        return {k: "math.clamp(query.modified_move_speed * 6, 0, 1)"}
    if k == "idle":
        return {k: "1 - math.clamp(query.modified_move_speed * 6, 0, 1)"}
    return k


def flat(color):
    def f(x, y, w_, h_):
        return color
    return f


def cel_v(colors):
    """bandas horizontais cel-shaded (topo->base = colors[0]->colors[-1]), planas."""
    n = len(colors)
    def f(x, y, w_, h_):
        t = y / max(1, h_ - 1)
        idx = min(n - 1, int(t * n))
        return colors[idx]
    return f


def cel_h(colors):
    n = len(colors)
    def f(x, y, w_, h_):
        t = x / max(1, w_ - 1)
        idx = min(n - 1, int(t * n))
        return colors[idx]
    return f


def stripes_v(c1, c2, period=2):
    def f(x, y, w_, h_):
        return c1 if (x // period) % 2 == 0 else c2
    return f


def patchwork(colors, size=3):
    """retalhos quadrados de cores variadas (armadura remendada), flat, determinístico."""
    n = len(colors)
    def f(x, y, w_, h_):
        idx = ((x // size) * 3 + (y // size) * 7) % n
        return colors[idx]
    return f


def scar_marks(base, scar, n=3):
    """cicatrizes rituais: riscos diagonais finos deterministicos sobre pele."""
    def f(x, y, w_, h_):
        for i in range(n):
            cx = (i + 1) * w_ / (n + 1)
            if abs((x - cx) - (y - h_ / 2) * 0.35) < 0.6:
                return scar
        return base
    return f


def glow_box(color, cx=0.5, cy=0.5, rw=0.22, rh=0.22, alpha=220):
    def f(x, y, w_, h_):
        fx = x / max(1, w_ - 1)
        fy = y / max(1, h_ - 1)
        if abs(fx - cx) < rw and abs(fy - cy) < rh:
            return with_alpha(color, alpha)
        return (0, 0, 0, 0)
    return f


def crack_pattern(base, crack, period=4):
    """rachaduras finas periódicas (armadura de gelo/pedra quebrada)."""
    def f(x, y, w_, h_):
        if (x * 3 + y * 5) % (period * 3) in (0, 1):
            return crack
        return base
    return f


# =========================================================== animação (ease) =

def trapezoid(peak, rise, hold, fall):
    """string molang: sobe linear 0->peak em `rise`s, segura `hold`s, desce em `fall`s.
    Usa apenas query.anim_time e math.clamp (suportado por render_geo.eval_pose)."""
    total = rise + hold + fall
    return (f"{peak} * math.clamp(query.anim_time/{rise:.3f},0,1) * "
            f"math.clamp(({total:.3f}-query.anim_time)/{fall:.3f},0,1)")


def trapezoid_len(rise, hold, fall):
    return round(rise + hold + fall, 3)


def rot_track(x=None, y=None, z=None):
    r = [x if x is not None else 0, y if y is not None else 0, z if z is not None else 0]
    return r


# ===================================================== action clip factory ===
ACAO_ORDER = ["windup", "attack", "recovery", "hit", "death"]


def make_action_anim(name, short, bone_tracks, rise, hold, fall, loop=False, secondary=None):
    """bone_tracks: {bone: {"rotation": (xpeak,ypeak,zpeak), "position": (...)=None}}

    v0.11: golpes usam keyframes catmullrom reais (anim_lib.weighted_action_bones)
    com antecipação + overshoot de impacto + assentamento amortecido, em vez da
    fórmula molang em trapézio linear (`trapezoid`, mantida abaixo só para quem
    ainda a chama direto). NÃO muda `animation_length` nem os nomes dos clipes
    (rise+hold+fall continuam a duração que o AI em enemies.ts espera).
    `secondary`: opcional {bone_secundario: (bone_pai, lag_s, falloff)} para
    capas/rabos/cabelo -- movimento de 2ª ordem (ver anim_lib.follow_through)."""
    length = trapezoid_len(rise, hold, fall)
    bones = anim_lib.weighted_action_bones(bone_tracks, rise, hold, fall, secondary=secondary)
    return {"loop": loop, "animation_length": length, "bones": bones}


def make_death_anim(bone_tracks, length=1.0):
    bones = {}
    for bone, tr in bone_tracks.items():
        entry = {}
        if "rotation" in tr:
            px, py, pz = tr["rotation"]
            entry["rotation"] = [
                f"{px} * math.clamp(query.anim_time/{length},0,1)" if px else 0,
                f"{py} * math.clamp(query.anim_time/{length},0,1)" if py else 0,
                f"{pz} * math.clamp(query.anim_time/{length},0,1)" if pz else 0,
            ]
        if "position" in tr:
            px, py, pz = tr["position"]
            entry["position"] = [
                f"{px} * math.clamp(query.anim_time/{length},0,1)" if px else 0,
                f"{py} * math.clamp(query.anim_time/{length},0,1)" if py else 0,
                f"{pz} * math.clamp(query.anim_time/{length},0,1)" if pz else 0,
            ]
        bones[bone] = entry
    return {"loop": False, "animation_length": length, "bones": bones}


def make_idle_move(idle_bones, move_bones):
    anims = {}
    anims["idle"] = {"loop": True, "bones": idle_bones}
    anims["move"] = {"loop": True, "bones": move_bones}
    return anims


def write_controller(name, acao_map):
    """acao_map: {acao_int: apelido da animação NA ENTIDADE}. O jogo ignora em silêncio o id completo
    ("animation.fendas.x.windup"): até a 0.11.21 nenhum golpe tocava por causa disso. fix_acoes.py confere no build.
    O estado segue fendas:acao (o script zera no fim do golpe) e segura a última pose até o valor mudar."""
    ctrl_id = f"controller.animation.{name}.acao"
    vai = {v: {f"ac_{v}": f"query.property('fendas:acao') == {v}"} for v in acao_map}
    states = {"default": {"transitions": list(vai.values()), "blend_transition": 0.12, "blend_via_shortest_path": True}}
    for v, short in acao_map.items():
        states[f"ac_{v}"] = {
            "animations": [short],
            "transitions": [vai[q] for q in acao_map if q != v] + [{"default": "query.property('fendas:acao') == 0"}],
            "blend_transition": 0.08,
            "blend_via_shortest_path": True,  # sem isso, sair de 360 graus desgira o corpo inteiro
        }
    w(RP / "animation_controllers" / f"{name}.ac.json", {
        "format_version": "1.10.0",
        "animation_controllers": {ctrl_id: {"initial_state": "default", "states": states}},
    })
    return ctrl_id


def write_entity_full(name, geo, atlas, idle_move_anims, action_clips, acao_map,
                       scale="1.0", spawn_egg=("#8c2c2c", "#3c342a")):
    """Escreve geo+textura+anims+entity.json (client) com controller de acao embutido,
    sem depender de write_rp (que nao sabe de animation_controllers/eventos).

    v0.11: se existir `art/blockbench/<name>.bbmodel` + manifest sidecar, esse
    bicho e' "dono do Blockbench" (ver anim_lib.bb_manifest / art/blockbench/README.md):
    o geo/atlas ainda e' CONSTRUIDO em memoria pela funcao chamadora (custo de
    CPU, sem efeito), mas NAO escrevemos geometry/texture/animation.json aqui
    -- quem escreve esses arquivos e' `bb_import.py` (roda logo depois dos
    geradores de arte no build.sh), usando os MESMOS nomes/identificadores
    que escreveriamos. Continuamos escrevendo controller + entity.json (RP)
    aqui, referenciando os nomes de animacao/geometria do manifest, pra tudo
    ficar consistente nao importa a ordem relativa dentro do build.sh."""
    bb = anim_lib.bb_manifest(name)
    if bb is not None:
        anim_ids = {short: f"animation.fendas.{name}.{short}" for short in bb["animations"]}
        geo_ident = bb.get("geometry_identifier", geo.ident)
        tex = bb.get("textures", {"color": name})
        has_glow = bool(tex.get("glow"))
    else:
        img, tw, th, glow_img = atlas.finish()
        wpng(RP / "textures" / "entity" / f"{name}.png", img)
        w(RP / "models" / "entity" / f"{name}.geo.json", geo.to_json(tw, th))

        anim_ids = {}
        all_anims = {}
        for short, clip in idle_move_anims.items():
            anim_ids[short] = f"animation.fendas.{name}.{short}"
            all_anims[anim_ids[short]] = clip
        for short, clip in action_clips.items():
            anim_ids[short] = f"animation.fendas.{name}.{short}"
            all_anims[anim_ids[short]] = clip
        w(RP / "animations" / f"{name}.animation.json", {
            "format_version": "1.8.0",
            "animations": all_anims,
        })
        geo_ident = geo.ident
        has_glow = glow_img is not None

    ctrl_acao_map = {v: short for v, short in acao_map.items() if short in anim_ids}
    anim_ids["acao"] = write_controller(name, ctrl_acao_map)  # o controlador também precisa de apelido

    textures = {"default": f"textures/entity/{name}"}
    render_controllers = ["controller.render.default"]
    materials = {"default": "entity_alphatest"}
    if bb is not None:
        if has_glow:
            textures["glow"] = f"textures/entity/{name}_glow"
            render_controllers = [f"controller.render.{name}_base", f"controller.render.{name}_glow"]
            materials = {"default": "entity_alphatest", "glow": "entity_emissive_alpha"}
            w(RP / "render_controllers" / f"{name}.rc.json", {
                "format_version": "1.10.0",
                "render_controllers": {
                    f"controller.render.{name}_base": {
                        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                        "textures": ["Texture.default"],
                    },
                    f"controller.render.{name}_glow": {
                        "geometry": "Geometry.default", "materials": [{"*": "Material.glow"}],
                        "textures": ["Texture.glow"],
                    },
                },
            })
        animate_list = [_gate(k) if "move" in anim_ids else k for k in idle_move_anims.keys() if k in anim_ids] + ["acao"]  # sem "move" (flutua): idle sempre em peso 1
        w(RP / "entity" / f"{name}.entity.json", {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": f"fendas:{name}",
                    "materials": materials,
                    "textures": textures,
                    "geometry": {"default": geo_ident},
                    "animations": anim_ids,
                    "scripts": {"scale": scale, "animate": animate_list},
                    "render_controllers": render_controllers,
                    "spawn_egg": {"base_color": spawn_egg[0], "overlay_color": spawn_egg[1]},
                },
            },
        })
        return (0, 0)
    if has_glow:
        wpng(RP / "textures" / "entity" / f"{name}_glow.png", glow_img)
        textures["glow"] = f"textures/entity/{name}_glow"
        mer_img = Image.new("RGB", (tw, th), (0, 0, 170))
        glow_px = glow_img.load()
        mer_px = mer_img.load()
        for yy in range(th):
            for xx in range(tw):
                _, _, _, a = glow_px[xx, yy]
                mer_px[xx, yy] = (0, a, 170)
        wpng(RP / "textures" / "entity" / f"{name}_mer.png", mer_img)
        w(RP / "textures" / "entity" / f"{name}.texture_set.json", {
            "format_version": "1.16.100",
            "minecraft:texture_set": {"color": name, "metalness_emissive_roughness": f"{name}_mer"},
        })
        w(RP / "render_controllers" / f"{name}.rc.json", {
            "format_version": "1.10.0",
            "render_controllers": {
                f"controller.render.{name}_base": {
                    "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                    "textures": ["Texture.default"],
                },
                f"controller.render.{name}_glow": {
                    "geometry": "Geometry.default", "materials": [{"*": "Material.glow"}],
                    "textures": ["Texture.glow"],
                },
            },
        })
        materials = {"default": "entity_alphatest", "glow": "entity_emissive_alpha"}
        render_controllers = [f"controller.render.{name}_base", f"controller.render.{name}_glow"]

    animate_list = [_gate(k) for k in idle_move_anims.keys() if k in anim_ids] + ["acao"]
    w(RP / "entity" / f"{name}.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": f"fendas:{name}",
                "materials": materials,
                "textures": textures,
                "geometry": {"default": geo.ident},
                "animations": anim_ids,
                "scripts": {"scale": scale, "animate": animate_list},
                "render_controllers": render_controllers,
                "spawn_egg": {"base_color": spawn_egg[0], "overlay_color": spawn_egg[1]},
            },
        },
    })
    return tw, th


def render_preview(name, pose_anim=None, pose_t=0.0):
    import subprocess
    geo_file = RP / "models" / "entity" / f"{name}.geo.json"
    tex_file = RP / "textures" / "entity" / f"{name}.png"
    out = PREV / f"{name}.png"
    PREV.mkdir(parents=True, exist_ok=True)
    cmd = ["/usr/bin/python3", str(_ART_MOBS_PATH.parent / "render_geo.py"), str(geo_file), str(tex_file), str(out)]
    if pose_anim:
        anim_file = RP / "animations" / f"{name}.animation.json"
        cmd += ["--pose", f"{anim_file}:animation.fendas.{name}.{pose_anim}:{pose_t}"]
    subprocess.run(cmd, check=True)
    return out


# ============================================================== paletas comuns
BANDIT_BASE = (90, 76, 60, 255)
BANDIT_MID = (66, 56, 44, 255)
BANDIT_DARK = (46, 40, 32, 255)
BANDIT_SCARF = (140, 44, 44, 255)
BANDIT_SCARF_D = (100, 30, 30, 255)
LEATHER = (74, 56, 36, 255)
LEATHER_D = (52, 38, 24, 255)
SKIN = (196, 158, 122, 255)
SKIN_D = (150, 116, 86, 255)
STEEL = (170, 174, 182, 255)
STEEL_D = (110, 114, 122, 255)
WOOD = (74, 56, 40, 255)

CAPTAIN_PIECE_A = (107, 109, 114, 255)
CAPTAIN_PIECE_B = (122, 92, 56, 255)
CAPTAIN_PIECE_C = (60, 60, 64, 255)
CAPTAIN_CAPE = (168, 44, 44, 255)
CAPTAIN_CAPE_D = (120, 28, 28, 255)

CULT_ROBE = (60, 44, 68, 255)
CULT_ROBE_D = (40, 28, 46, 255)
CULT_SYMBOL = (180, 88, 216, 255)
CULT_SKIN = (140, 140, 144, 255)

FANATIC_SKIN = (200, 184, 176, 255)
FANATIC_SCAR = (140, 32, 48, 255)
FANATIC_EYE = (216, 48, 48, 255)
FANATIC_PANTS = (44, 40, 48, 255)

CLERIC_ROBE_A = (44, 32, 50, 255)
CLERIC_ROBE_B = (32, 24, 38, 255)
CLERIC_ROBE_C = (28, 20, 32, 255)
CLERIC_CRYSTAL = (216, 80, 255, 255)

WOLF_FUR = (48, 44, 48, 255)
WOLF_FUR_D = (28, 26, 30, 255)
WOLF_RIB = (70, 66, 68, 255)
WOLF_EYE = (140, 255, 216, 255)

WORM_BASE = (200, 168, 104, 255)
WORM_MID = (168, 132, 76, 255)
WORM_DARK = (140, 112, 64, 255)
WORM_MOUTH = (216, 48, 48, 255)

BEAR_FUR = (76, 64, 52, 255)
BEAR_FUR_D = (54, 46, 38, 255)
BEAR_MOSS = (92, 132, 80, 255)
BEAR_SHROOM = (216, 144, 92, 255)

ICE_SHELL = (184, 224, 240, 210)
ICE_CRACK = (92, 144, 168, 255)
ICE_CORE = (44, 200, 255, 255)
ICE_BODY = (120, 130, 150, 255)

JUNGLE_BASE = (44, 80, 48, 255)
JUNGLE_DARK = (28, 52, 32, 255)
JUNGLE_MOUTH = (216, 48, 80, 255)
JUNGLE_VINE = (60, 100, 56, 255)

KING_ROBE = (92, 28, 44, 255)
KING_ROBE_D = (64, 18, 30, 255)
KING_GOLD = (140, 120, 56, 255)
KING_GOLD_D = (100, 86, 40, 255)
KING_BONE = (214, 210, 198, 255)
KING_BONE_D = (160, 156, 146, 255)
KING_EYE = (216, 216, 224, 255)


# ===================================================== rosto / profundidade ==
# v0.11 QA (playtest real): inimigos humanoides nao tinham rosto nenhum ("chapado") e
# o Rei Sitiado renderizava corpo/membros quase sem detalhe de textura + capa solta
# atras das pernas (pivot errado). Helpers abaixo dao: (1) olhos de verdade (2 pontos
# emissivos com brilho central, nao uma unica faixa), (2) sobrancelha/sombra de capuz,
# (3) boca/mascara, (4) composicao de camadas (overlay) para pintar rosto sobre a
# textura existente sem recriar cada paleta.
EYE_HI = (255, 255, 255, 255)


def two_eyes_glow(glow, hi=EYE_HI, gap=0.27, eye_w=0.13, eye_h=0.22, eye_y=0.5):
    """Dois olhos emissivos distintos com brilho central mais claro (nao uma faixa
    unica) -- usar em glow_faces (vai para a textura _glow / entity_emissive_alpha).
    Usa banda em PIXELS absolutos (como `eye_slit` de art_mobs), nao fracao normalizada
    de y: cubos de olho sao propositalmente finos (1-2px de altura) e `y/(h_-1)` zera
    sempre que h_==1, apagando o olho inteiro -- bug real encontrado no QA v0.11."""
    def f(x, y, w_, h_):
        fx = x / max(1, w_ - 1)
        cy = (h_ - 1) * eye_y
        band = max(0.6, h_ * max(eye_h, 0.14))
        if abs(y - cy) < band:
            for cxf in (gap, 1 - gap):
                if abs(fx - cxf) < eye_w:
                    if abs(fx - cxf) < eye_w * 0.4 and abs(y - cy) < band * 0.5:
                        return with_alpha(hi, 255)
                    return with_alpha(glow, 165)
        return (0, 0, 0, 0)
    return f


def brow_bar(color, y=0.22, thickness=0.09, gap=0.27, brow_w=0.17):
    """Barra de sombra/sobrancelha alinhada com two_eyes_glow; usar via `overlay`."""
    def f(x, y_, w_, h_):
        fx = x / max(1, w_ - 1)
        fy = y_ / max(1, h_ - 1)
        if abs(fy - y) < thickness:
            for cxf in (gap, 1 - gap):
                if abs(fx - cxf) < brow_w:
                    return color
        return None
    return f


def mouth_bar(color, y=0.76, thickness=0.08, w_frac=0.42):
    """Boca/sombra de mascara/barba; usar via `overlay`."""
    def f(x, y_, w_, h_):
        fx = x / max(1, w_ - 1)
        fy = y_ / max(1, h_ - 1)
        if abs(fy - y) < thickness and abs(fx - 0.5) < w_frac / 2:
            return color
        return None
    return f


def overlay(*fns):
    """Compoe pintores de face: cada fn em `fns` (do ultimo pro primeiro) pode
    retornar None para deixar o pixel passar para a camada de baixo. A primeira
    (fns[0]) e a base e deve sempre retornar uma cor."""
    def f(x, y, w_, h_):
        for fn in reversed(fns):
            c = fn(x, y, w_, h_) if callable(fn) else fn
            if c is not None:
                return c
        return (0, 0, 0, 0)
    return f


# ================================================================= helpers ===

def arm_bone(geo, atlas, body_name, side, shoulder_piv, upper_size, fore_size, upper_fn, fore_fn):
    sx = -1 if side == "right" else 1
    arm = geo.bone(f"{side}Arm", body_name, pivot=shoulder_piv)
    uw, uh, ud = upper_size
    ox = shoulder_piv[0] - (0 if sx > 0 else uw)
    geo.cube(arm, atlas, (ox, shoulder_piv[1] - uh, shoulder_piv[2] - ud / 2), upper_size, {"all": upper_fn})
    fw_, fh_, fd_ = fore_size
    fox = shoulder_piv[0] - (0 if sx > 0 else fw_)
    geo.cube(arm, atlas, (fox, shoulder_piv[1] - uh - fh_, shoulder_piv[2] - fd_ / 2), fore_size, {"all": fore_fn})
    return arm


def quiver_bone(geo, atlas, body_name, piv, body_fn, feather_fn):
    q = geo.bone("quiver", body_name, pivot=piv)
    geo.cube(q, atlas, (piv[0] - 1, piv[1] - 5, piv[2] - 1), (2, 6, 2), {"all": body_fn})
    for i, dx in enumerate((-0.4, 0.3, 1.0)):
        geo.cube(q, atlas, (piv[0] + dx, piv[1], piv[2] + 0.3), (0.5, 4, 0.5), {"all": feather_fn}, rotation=(16, 0, (i - 1) * 8))
    return q


# ============================================================ 1) BANDIDO RASO
def build_bandido_raso():
    rng_seed = 1001
    geo = Geo("geometry.fendas.bandido_raso", 3, 3, (0, 1.4, 0))
    atlas = Atlas(with_glow=True)  # v0.11 fix: precisa de glow p/ olhos pintados (rosto)

    cloth = cel_v([BANDIT_BASE, BANDIT_MID, BANDIT_DARK])
    skin_fn = cel_v([SKIN, SKIN_D])
    scarf_fn = cel_v([BANDIT_SCARF, BANDIT_SCARF_D])
    leather_fn = cel_v([LEATHER, LEATHER_D])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-3.5, 12, -3), (7, 10, 6), {"all": outlined(leather_fn, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-3.7, 12, -3.2), (7.4, 3, 6.4), {"all": cloth}, inflate=0.3)  # colete sobreposto (camada externa)
    geo.cube(body, atlas, (-0.6, 16.5, -3.3), (1.2, 1.4, 0.3), {"all": cel_v([STEEL, STEEL_D])})  # fivela do cinto
    geo.cube(body, atlas, (2.2, 14, -3.3), (1.6, 2, 1.4), {"all": leather_fn})  # bolsa pendurada no cinto

    head = geo.bone("head", "body", pivot=(0, 22, 0))
    # v0.11 fix: humanoides sem rosto ("chapado") -- olhos de verdade acima do lenco
    # (brilho fraco, 2 pontos) + sombra de sobrancelha, visiveis entre o lenco e a testa.
    geo.cube(head, atlas, (-3, 22, -3), (6, 6, 6),
             {"north": overlay(skin_fn, brow_bar(shade(SKIN_D, 0.7), y=0.3)), "all": skin_fn},
             glow_faces={"north": two_eyes_glow((150, 210, 255, 255), eye_y=0.1), "all": TRANSPARENT})
    geo.cube(head, atlas, (-3.2, 23.2, -3.3), (6.4, 1.6, 6.6), {"north": outlined(scarf_fn, OUTLINE, 1, "tb"), "all": outlined(scarf_fn, OUTLINE, 1, "tb")}, inflate=0.25)  # lenço no rosto (camada externa)

    cape = geo.bone("cape", "body", pivot=(0, 22, 3))
    geo.cube(cape, atlas, (-3.6, 10, 3), (7.2, 11, 1), {"all": outlined(ragged_bottom(cloth, 7.2, 11, 3), OUTLINE, 1, "t")})

    arm_bone(geo, atlas, "body", "right", (-4, 20, 0), (2.4, 8, 2.6), (2.1, 4, 2.3), leather_fn, skin_fn)
    axe_arm = arm_bone(geo, atlas, "body", "left", (4, 20, 0), (2.4, 8, 2.6), (2.1, 4, 2.3), leather_fn, skin_fn)
    axe = geo.bone("axe", "leftArm", pivot=(4, 8, 0))
    geo.cube(axe, atlas, (3.6, 2, -0.4), (0.8, 8, 0.8), {"all": cel_v([WOOD, shade(WOOD, 0.7)])})
    geo.cube(axe, atlas, (2.6, 7, -1.6), (3, 3, 0.6), {"all": cel_v([STEEL, STEEL_D])}, rotation=(0, 0, -8))

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.6, 12, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     leather_fn, leather_fn, cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.6, 12, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     leather_fn, leather_fn, cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]))

    idle_move = make_idle_move(
        {"body": {"rotation": ["math.sin(query.life_time * 30) * 2 + 4", 0, 0]}},
        {"rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 20) * 24", 0, 0]},
         "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 20) * 24", 0, 0]},
         "rightArm": {"rotation": ["-math.sin(query.modified_distance_moved * 20) * 16", 0, 0]},
         "leftArm": {"rotation": ["math.sin(query.modified_distance_moved * 20) * 16", 0, 0]}})

    actions = {
        "windup": make_action_anim("bandido_raso", "windup", {
            "leftArm": {"rotation": (-150, 0, 0)}, "body": {"rotation": (-8, 0, 0)}}, 0.45, 0.25, 0.0),
        "attack": make_action_anim("bandido_raso", "attack", {
            "leftArm": {"rotation": (90, 0, 40)}, "body": {"rotation": (18, 0, 0)}}, 0.08, 0.05, 0.12),
        "recovery": make_action_anim("bandido_raso", "recovery", {
            "leftArm": {"rotation": (20, 0, -10)}, "body": {"rotation": (6, 0, 0)}}, 0.1, 0.2, 0.3),
        "hit": make_action_anim("bandido_raso", "hit", {
            "body": {"rotation": (-14, 0, 0), "position": (0, -0.6, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({
            "body": {"rotation": (70, 0, 0), "position": (0, -8, 2)},
            "root": {"rotation": (0, 0, 70)}}, 0.6),
    }
    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death"}
    write_entity_full("bandido_raso", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#5a4c3c", "#8c2c2c"))

    comps = {
        **base_targeting(20, 20),
        # v0.11: dano real sai do script (enemies.ts), sincronizado com fendas:acao (telegrafia
        # souls-like); o componente vanilla so fica de "aproximacao" (melee_attack ainda persegue
        # o alvo, mas com damage=0 para nao bater em dobro com o dano scriptado).
        "minecraft:attack": {"damage": 0},
        "minecraft:behavior.melee_attack": {"priority": 3, "speed_multiplier": 1.0, "track_target": True},
        "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.8},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.random_look_around": {"priority": 8},
        "minecraft:collision_box": {"width": 0.6, "height": 1.9},
        "minecraft:movement": {"value": 0.26},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True},
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 16, "max": 16},
        "minecraft:follow_range": {"value": 28, "max": 28},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "bandido_raso"]},
    }
    write_bp("bandido_raso", comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 5], "default": 0, "client_sync": True}}})
    print(f"bandido_raso: {geo.cube_count} cubos")
    return geo.cube_count


# ======================================================== 2) BANDIDO ARQUEIRO
def build_bandido_arqueiro():
    geo = Geo("geometry.fendas.bandido_arqueiro", 3, 3, (0, 1.4, 0))
    atlas = Atlas(with_glow=True)  # v0.11 fix: precisa de glow p/ olhos pintados (rosto)

    cloth = cel_v([BANDIT_BASE, BANDIT_MID, BANDIT_DARK])
    skin_fn = cel_v([SKIN, SKIN_D])
    scarf_fn = cel_v([BANDIT_SCARF, BANDIT_SCARF_D])
    leather_fn = cel_v([LEATHER, LEATHER_D])
    hood_fn = cel_v([BANDIT_MID, BANDIT_DARK])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-3.3, 12, -2.8), (6.6, 9, 5.6), {"all": outlined(leather_fn, OUTLINE, 1, "tb")})

    head = geo.bone("head", "body", pivot=(0, 21, 0))
    # v0.11 fix: arqueiro sem rosto nenhum -- olhos por baixo do capuz (so o brilho,
    # a concept diz "capuz baixo cobrindo os olhos") + sombra de sobrancelha no capuz.
    geo.cube(head, atlas, (-2.8, 21, -2.8), (5.6, 5.6, 5.6),
             {"north": skin_fn, "all": skin_fn},
             glow_faces={"north": two_eyes_glow((150, 210, 255, 255), eye_y=0.58, eye_h=0.16), "all": TRANSPARENT})
    geo.cube(head, atlas, (-3.1, 24.2, -3.1), (6.2, 2.8, 6.2), {"all": outlined(ragged_bottom(overlay(hood_fn, brow_bar(shade(BANDIT_DARK, 0.6), y=0.75, thickness=0.14)), 6.2, 2.8, 2), OUTLINE, 1, "b")}, inflate=0.3)  # capuz baixo (camada externa)
    geo.cube(head, atlas, (-3.1, 22.4, -3.1), (6.2, 1.4, 6.2), {"north": outlined(scarf_fn, OUTLINE, 1, "tb"), "all": scarf_fn})

    quiver_bone(geo, atlas, "body", (2.6, 18, 2.6), leather_fn, cel_v([BANDIT_SCARF, BANDIT_SCARF_D]))
    geo.cube(body, atlas, (-3.3, 18, -2.9), (0.6, 4, 0.6), {"all": leather_fn}, inflate=0.1)  # tira do peito segurando a aljava

    arm_bone(geo, atlas, "body", "right", (-3.6, 19, 0), (2.1, 7, 2.3), (1.8, 3.6, 2), leather_fn, skin_fn)
    bow_arm = arm_bone(geo, atlas, "body", "left", (3.6, 19, 0), (2.1, 7, 2.3), (1.8, 3.6, 2), leather_fn, skin_fn)
    bow = geo.bone("bow", "leftArm", pivot=(3.6, 8, 0))
    for i, yy in enumerate((2, 6, 10, 14)):
        geo.cube(bow, atlas, (3.2, yy, -0.4), (0.8, 4, 0.8), {"all": cel_v([WOOD, shade(WOOD, 0.7)])}, rotation=(0, 0, (yy - 8) * 5))
    geo.cube(bow, atlas, (3.4, 3, -0.2), (0.4, 11, 0.4), {"all": flat((224, 218, 200, 230))})

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.4, 12, 0), (1.9, 5, 2), (1.6, 4, 1.8), (2, 1.3, 3.2),
                     leather_fn, leather_fn, cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.4, 12, 0), (1.9, 5, 2), (1.6, 4, 1.8), (2, 1.3, 3.2),
                     leather_fn, leather_fn, cel_v([BANDIT_DARK, shade(BANDIT_DARK, 0.7)]))

    idle_move = make_idle_move(
        {"body": {"rotation": ["math.sin(query.life_time * 28) * 1.5 + 2", 0, 0]}},
        {"rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 20) * 22", 0, 0]},
         "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 20) * 22", 0, 0]}})

    actions = {
        "windup": make_action_anim("bandido_arqueiro", "windup", {
            "leftArm": {"rotation": (0, -40, 10)}, "rightArm": {"rotation": (0, 0, -70)},
            "body": {"rotation": (0, 14, 0)}}, 0.55, 0.25, 0.0),
        "attack": make_action_anim("bandido_arqueiro", "attack", {
            "rightArm": {"rotation": (0, 0, 10)}, "body": {"rotation": (0, 2, 0)}}, 0.05, 0.05, 0.1),
        "recovery": make_action_anim("bandido_arqueiro", "recovery", {
            "rightArm": {"rotation": (0, 0, -30)}, "body": {"rotation": (-6, 0, 0)}}, 0.1, 0.2, 0.3),
        "hit": make_action_anim("bandido_arqueiro", "hit", {
            "body": {"rotation": (-12, 0, 0), "position": (0, -0.5, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({
            "body": {"rotation": (65, 0, 0), "position": (0, -8, 2)},
            "root": {"rotation": (0, 0, -60)}}, 0.6),
    }
    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death"}
    write_entity_full("bandido_arqueiro", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#5a4c3c", "#4a3828"))

    comps = {
        **base_targeting(22, 22),
        # v0.11: ataque a distancia sai do script (enemies.ts: windup -> launch() de
        # combat/projectiles.ts), por isso sem minecraft:behavior.ranged_attack/shooter
        # vanilla aqui (so kite/evasao vanilla + telegrafia/dano scriptados).
        "minecraft:behavior.avoid_mob_type": {"priority": 1, "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 6, "sprint_speed_multiplier": 1.3}]},
        "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.8},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:collision_box": {"width": 0.6, "height": 1.85},
        "minecraft:movement": {"value": 0.27},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True},
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 14, "max": 14},
        "minecraft:follow_range": {"value": 28, "max": 28},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "bandido_arqueiro"]},
    }
    write_bp("bandido_arqueiro", comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 5], "default": 0, "client_sync": True}}})
    print(f"bandido_arqueiro: {geo.cube_count} cubos")
    return geo.cube_count


# ========================================================= 3) CAPITAO BANDIDO
def build_capitao_bandido():
    geo = Geo("geometry.fendas.capitao_bandido", 4, 4, (0, 1.6, 0))
    atlas = Atlas(with_glow=True)

    patch_fn = patchwork([CAPTAIN_PIECE_A, CAPTAIN_PIECE_B, CAPTAIN_PIECE_C], 3)
    skin_fn = cel_v([SKIN, SKIN_D])
    cape_fn = cel_v([CAPTAIN_CAPE, CAPTAIN_CAPE_D])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 13, 0))
    geo.cube(body, atlas, (-4, 13, -3.2), (8, 11, 6.4), {"all": outlined(patch_fn, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-4.3, 20, -3.5), (8.6, 3, 7), {"all": cel_v([CAPTAIN_PIECE_A, STEEL_D])}, inflate=0.3)  # peitoral extra (camada externa)
    geo.cube(body, atlas, (-0.7, 15.5, -3.6), (1.4, 1.6, 0.4), {"all": cel_v([KING_GOLD, KING_GOLD_D])})  # fivela do cinto
    geo.cube(body, atlas, (2.6, 14.5, -3.6), (1.8, 2.2, 1.6), {"all": patch_fn})  # bolsa de saque no cinto

    head = geo.bone("head", "body", pivot=(0, 24, 0))
    # v0.11 fix: capitao sem rosto nenhum ("chapado") -- rosto marcado (cicatriz de
    # batalha), sobrancelha carrancuda e olhos por baixo do elmo.
    geo.cube(head, atlas, (-3.2, 24, -3.2), (6.4, 6.4, 6.4),
             {"north": overlay(scar_marks(SKIN, (90, 40, 40, 255), 2), brow_bar(shade(SKIN_D, 0.6), y=0.3, thickness=0.1), mouth_bar(shade(SKIN_D, 0.55), y=0.78)), "all": skin_fn},
             glow_faces={"north": two_eyes_glow((255, 210, 140, 255), eye_y=0.5, eye_h=0.14), "all": TRANSPARENT})
    geo.cube(head, atlas, (-3.4, 28.8, -3.4), (6.8, 1.6, 6.8), {"all": cel_v([CAPTAIN_PIECE_A, STEEL_D])}, inflate=0.3)  # elmo (camada externa)
    geo.cube(head, atlas, (-3.5, 26.5, -3.6), (0.8, 2.2, 0.3), {"all": cel_v([CAPTAIN_PIECE_A, STEEL_D])})  # tira de couro do elmo
    geo.cube(head, atlas, (2.7, 26.5, -3.6), (0.8, 2.2, 0.3), {"all": cel_v([CAPTAIN_PIECE_A, STEEL_D])})

    cape1 = geo.bone("cape1", "body", pivot=(0, 24, 3.2))
    geo.cube(cape1, atlas, (-4.4, 10, 3.2), (8.8, 14, 1), {"all": outlined(ragged_bottom(cape_fn, 8.8, 14, 2), OUTLINE, 1, "t")})

    arm_bone(geo, atlas, "body", "right", (-4.6, 22, 0), (2.8, 9, 3), (3.4, 4.6, 3.6), patch_fn, patch_fn)  # braco de guerra (manopla maior)
    arm_bone(geo, atlas, "body", "left", (4.6, 22, 0), (2.6, 9, 2.8), (2.3, 4.4, 2.6), patch_fn, patch_fn)

    sword = geo.bone("sword", "rightArm", pivot=(-4.6, 8, 0))
    geo.cube(sword, atlas, (-5, 0, -0.6), (1.2, 20, 1.2), {"all": cel_v([STEEL, STEEL_D])})
    geo.cube(sword, atlas, (-6, 19, -1.6), (3.2, 1.2, 2), {"all": cel_v([KING_GOLD, KING_GOLD_D])})

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-2, 13, 0), (2.6, 6, 2.8), (2.3, 5, 2.5), (2.8, 1.6, 4.2),
                     patch_fn, patch_fn, cel_v([CAPTAIN_PIECE_C, shade(CAPTAIN_PIECE_C, 0.7)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (2, 13, 0), (2.6, 6, 2.8), (2.3, 5, 2.5), (2.8, 1.6, 4.2),
                     patch_fn, patch_fn, cel_v([CAPTAIN_PIECE_C, shade(CAPTAIN_PIECE_C, 0.7)]))

    idle_move = make_idle_move(
        {"body": {"rotation": ["math.sin(query.life_time * 24) * 1.5 + 3", 0, 0]},
         "cape1": {"rotation": ["6 + math.sin(query.life_time * 50) * 6", 0, 0]}},
        {"rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 16) * 20", 0, 0]},
         "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 16) * 20", 0, 0]}})

    actions = {
        "windup_spin": make_action_anim("capitao_bandido", "windup_spin", {
            "rightArm": {"rotation": (-170, 0, 0)}, "body": {"rotation": (0, 0, 0)}}, 0.7, 0.3, 0.0,
            secondary={"cape1": ("rightArm", 0.08, 1.2)}),
        "attack_spin": make_action_anim("capitao_bandido", "attack_spin", {
            "rightArm": {"rotation": (0, 360, 0)}, "body": {"rotation": (0, 25, 0)}}, 0.12, 0.08, 0.1,
            secondary={"cape1": ("body", 0.1, 1.4)}),
        "windup_charge": make_action_anim("capitao_bandido", "windup_charge", {
            "body": {"rotation": (-30, 0, 0), "position": (0, -2, 0)}}, 0.55, 0.25, 0.0,
            secondary={"cape1": ("body", 0.1, 1.3)}),
        "attack_charge": make_action_anim("capitao_bandido", "attack_charge", {
            "body": {"rotation": (6, 0, 0), "position": (0, 0, 10)}, "rightArm": {"rotation": (-40, 0, 0)}}, 0.06, 0.1, 0.2,
            secondary={"cape1": ("body", 0.12, 1.5)}),
        "enrage": make_action_anim("capitao_bandido", "enrage", {
            "cape1": {"rotation": (30, 0, 0)}, "head": {"rotation": (-14, 0, 0)}}, 0.3, 0.4, 0.3),
        "hit": make_action_anim("capitao_bandido", "hit", {
            "body": {"rotation": (-10, 0, 0), "position": (0, -0.5, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({
            "body": {"rotation": (55, 0, 0)}, "rightArm": {"rotation": (0, 0, -40)},
            "root": {"position": (0, -3, 0)}}, 1.2),
    }
    acao_map = {1: "windup_spin", 2: "attack_spin", 3: "windup_charge", 4: "attack_charge",
                5: "hit", 6: "death", 7: "enrage", 8: "recovery_spin", 9: "recovery_charge",
                10: "windup_combo", 11: "attack_combo", 12: "windup_finta", 13: "attack_finta", 14: "recuo",
                15: "windup_areia", 16: "attack_areia", 17: "assobio", 18: "punhal", 19: "ofegante", 20: "aparar"}
    write_entity_full("capitao_bandido", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#7a5c38", "#a82c2c"))

    comps = {
        **base_targeting(26, 26),
        "minecraft:attack": {"damage": 0},  # v0.11: dano real via script (fendas:acao)
        "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 1.1, "track_target": True},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.random_look_around": {"priority": 8},
        "minecraft:knockback_resistance": {"value": 0.4},
        "minecraft:collision_box": {"width": 1.0, "height": 2.5},
        "minecraft:movement": {"value": 0.25},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True},
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 80, "max": 80},
        "minecraft:follow_range": {"value": 32, "max": 32},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "capitao_bandido", "fendas_miniboss"]},
        "minecraft:boss": {"should_darken_sky": False, "hud_range": 55},
        "minecraft:environment_sensor": {
            "triggers": [{
                "filters": {"test": "actor_health", "subject": "self", "operator": "<=", "value": 50},
                "event": "fendas:enrage", "target": "self",
            }],
        },
    }
    write_bp("capitao_bandido", comps, {
        "properties": {
            "fendas:acao": {"type": "int", "range": [0, 20], "default": 0, "client_sync": True},
            "fendas:fase": {"type": "int", "range": [0, 1], "default": 0, "client_sync": True},
        },
        "events": {"fendas:enrage": {"set_property": {"fendas:fase": 1}}},
    })
    print(f"capitao_bandido: {geo.cube_count} cubos")
    return geo.cube_count


# ======================================================== 4) CULTISTA INICIADO
def build_cultista_iniciado():
    geo = Geo("geometry.fendas.cultista_iniciado", 3, 3, (0, 1.6, 0))
    atlas = Atlas(with_glow=True)

    robe_fn = cel_v([CULT_ROBE, CULT_ROBE_D])
    skin_fn = cel_v([CULT_SKIN, shade(CULT_SKIN, 0.8)])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 11, 0))
    geo.cube(body, atlas, (-3.5, 11, -3), (7, 11, 6), {"all": outlined(robe_fn, OUTLINE, 1, "t")})

    # v0.11 fix: a saia ficava flutuando a 7 unidades abaixo do corpo (pivot/posicao
    # nao batiam com a base do bone "body", que termina em y=11) e nao havia pernas —
    # agora a saia encosta exatamente na base do corpo e ha pernas por baixo (robe_fn).
    robe_skirt = geo.bone("robeSkirt", "body", pivot=(0, 11, 0))
    geo.cube(robe_skirt, atlas, (-4, 3, -3.6), (8, 8, 7.2), {"all": ragged_bottom(robe_fn, 8, 8, 3)})

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.6, 11, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     robe_fn, robe_fn, cel_v([CULT_ROBE_D, shade(CULT_ROBE_D, 0.7)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.6, 11, 0), (2, 5, 2.2), (1.8, 4, 2), (2.2, 1.4, 3.6),
                     robe_fn, robe_fn, cel_v([CULT_ROBE_D, shade(CULT_ROBE_D, 0.7)]))

    head = geo.bone("head", "body", pivot=(0, 22, 0))
    geo.cube(head, atlas, (-2.8, 22, -2.8), (5.6, 5.6, 5.6), {"north": skin_fn, "all": skin_fn})
    geo.cube(head, atlas, (-3.4, 23.5, -3.4), (6.8, 6, 6.8), {"all": overlay(ragged_bottom(robe_fn, 6.8, 6, 2), brow_bar(shade(CULT_ROBE_D, 0.6), y=0.52, thickness=0.12))}, inflate=0.35)  # capuz fundo (camada externa)
    geo.cube(head, atlas, (-2, 23.8, -3.2), (4, 1.4, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": two_eyes_glow(CULT_SYMBOL, eye_y=0.5, eye_w=0.3, gap=0.3), "all": TRANSPARENT})
    geo.cube(head, atlas, (-1.2, 22.4, -3.1), (2.4, 0.8, 0.3), {"all": overlay(skin_fn, mouth_bar(shade(CULT_SKIN, 0.55), y=0.5, w_frac=0.8))})  # boca/queixo visivel abaixo do capuz

    geo.cube(body, atlas, (-2.2, 15, -3.1), (4.4, 4.4, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": lambda x, y, w_, h_: with_alpha(CULT_SYMBOL, 200) if (x in (0, 3) or y in (0, 3) or (x, y) in ((1, 1), (2, 2), (1, 2), (2, 1))) else (0, 0, 0, 0),
                         "all": TRANSPARENT})  # simbolo bordado

    arm_bone(geo, atlas, "body", "right", (-3.6, 19, 0), (1.8, 8, 2), (1.6, 4, 1.8), robe_fn, skin_fn)
    arm_bone(geo, atlas, "body", "left", (3.6, 19, 0), (1.8, 8, 2), (1.6, 4, 1.8), robe_fn, skin_fn)

    idle_move = make_idle_move(
        {"body": {"rotation": ["math.sin(query.life_time * 26) * 1.6 + 2", 0, 0]},
         "robeSkirt": {"rotation": ["math.sin(query.life_time * 40) * 3", 0, 0]}},
        {"body": {"position": [0, "math.sin(query.modified_distance_moved * 20) * 0.6", 0]},
         "rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 20) * 20", 0, 0]},
         "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 20) * 20", 0, 0]}})

    actions = {
        "windup": make_action_anim("cultista_iniciado", "windup", {
            "rightArm": {"rotation": (-130, 0, 40)}, "leftArm": {"rotation": (-130, 0, -40)}}, 0.6, 0.4, 0.0),
        "attack": make_action_anim("cultista_iniciado", "attack", {
            "body": {"rotation": (-10, 0, 0)}, "rightArm": {"rotation": (-100, 0, 20)}, "leftArm": {"rotation": (-100, 0, -20)}}, 0.1, 0.1, 0.1),
        "recovery": make_action_anim("cultista_iniciado", "recovery", {
            "body": {"rotation": (0, 0, 10)}}, 0.1, 0.2, 0.2),
        "hit": make_action_anim("cultista_iniciado", "hit", {
            "body": {"rotation": (-10, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"body": {"rotation": (60, 0, 0)}, "root": {"position": (0, -6, 0)}}, 0.7),
    }
    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death"}
    write_entity_full("cultista_iniciado", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#3c2c44", "#b458d8"))

    comps = {
        **base_targeting(18, 18),
        # v0.11: ataque a distancia sai do script (ver bandido_arqueiro acima).
        "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.7},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:collision_box": {"width": 0.6, "height": 1.95},
        "minecraft:movement": {"value": 0.22},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True},
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 14, "max": 14},
        "minecraft:follow_range": {"value": 26, "max": 26},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "cultista_iniciado"]},
    }
    write_bp("cultista_iniciado", comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 5], "default": 0, "client_sync": True}}})
    print(f"cultista_iniciado: {geo.cube_count} cubos")
    return geo.cube_count


# ============================================================ 5) FANATICO ADAGA
def build_fanatico_adaga():
    geo = Geo("geometry.fendas.fanatico_adaga", 3, 3, (0, 1.4, 0))
    atlas = Atlas(with_glow=True)

    skin_fn = cel_v([FANATIC_SKIN, shade(FANATIC_SKIN, 0.85)])
    scar_fn = scar_marks(FANATIC_SKIN, FANATIC_SCAR, 3)
    pants_fn = cel_v([FANATIC_PANTS, shade(FANATIC_PANTS, 0.7)])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 12, 0))
    geo.cube(body, atlas, (-3.2, 12, -2.3), (6.4, 9, 4.6), {"north": scar_fn, "all": skin_fn})
    geo.cube(body, atlas, (-3.4, 17.5, -2.6), (0.8, 6, 5.2), {"all": cel_v([FANATIC_PANTS, shade(FANATIC_PANTS, 0.6)])})  # tira de couro cruzando o peito
    geo.cube(body, atlas, (-0.9, 12.5, -2.6), (1.8, 2, 0.4), {"all": cel_v([FANATIC_PANTS, shade(FANATIC_PANTS, 0.6)])})  # fivela do cinto

    head = geo.bone("head", "body", pivot=(0, 21, 0))
    geo.cube(head, atlas, (-2.9, 21, -2.9), (5.8, 5.8, 5.8), {"north": skin_fn, "all": skin_fn})
    geo.cube(head, atlas, (-2.2, 22.1, -3.1), (4.4, 1, 0.3), {"all": overlay(skin_fn, brow_bar(shade(FANATIC_SKIN, 0.55), y=0.5, thickness=0.3, gap=0.3, brow_w=0.2))})  # sobrancelha carrancuda
    geo.cube(head, atlas, (-2, 22.6, -3.1), (4, 1.2, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": two_eyes_glow(FANATIC_EYE, eye_y=0.5, eye_w=0.28, gap=0.3), "all": TRANSPARENT})
    geo.cube(head, atlas, (-1.6, 23.6, -3.1), (3.2, 0.9, 0.3), {"all": overlay(skin_fn, mouth_bar((70, 30, 30, 255), y=0.5, w_frac=0.7))})  # boca aberta em transe ritual

    arm_bone(geo, atlas, "body", "right", (-3.6, 20, 0), (1.7, 8, 1.9), (1.5, 3.8, 1.7), skin_fn, skin_fn)
    arm_bone(geo, atlas, "body", "left", (3.6, 20, 0), (1.7, 8, 1.9), (1.5, 3.8, 1.7), skin_fn, skin_fn)
    for side in ("right", "left"):
        dagger = geo.bone(f"dagger{side.capitalize()}", f"{side}Arm", pivot=(0, 8, 0))
        geo.cube(dagger, atlas, (-0.6, 2, -0.5), (1.2, 6, 1), {"all": cel_v([STEEL, STEEL_D])}, rotation=(0, 0, 14))

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-1.4, 12, 0), (1.8, 5, 1.9), (1.5, 4, 1.7), (2, 1.3, 3),
                     pants_fn, pants_fn, cel_v([FANATIC_PANTS, shade(FANATIC_PANTS, 0.6)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (1.4, 12, 0), (1.8, 5, 1.9), (1.5, 4, 1.7), (2, 1.3, 3),
                     pants_fn, pants_fn, cel_v([FANATIC_PANTS, shade(FANATIC_PANTS, 0.6)]))

    idle_move = make_idle_move(
        {"body": {"rotation": ["math.sin(query.life_time * 50) * 2.5", 0, 0]}},
        {"rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 24) * 26", 0, 0]},
         "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 24) * 26", 0, 0]}})

    actions = {
        "windup": make_action_anim("fanatico_adaga", "windup", {
            "body": {"rotation": (-26, 0, 0), "position": (0, -1.4, 0)}}, 0.35, 0.15, 0.0),
        "attack": make_action_anim("fanatico_adaga", "attack", {
            "body": {"rotation": (14, 0, 0), "position": (0, 0, 6)},
            "rightArm": {"rotation": (-80, 0, 40)}, "leftArm": {"rotation": (-80, 0, -40)}}, 0.06, 0.06, 0.08),
        "recovery": make_action_anim("fanatico_adaga", "recovery", {
            "body": {"rotation": (-6, 0, 0)}, "rightArm": {"rotation": (0, 0, 30)}, "leftArm": {"rotation": (0, 0, -30)}}, 0.1, 0.5, 0.2),
        "hit": make_action_anim("fanatico_adaga", "hit", {
            "body": {"rotation": (-12, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"body": {"rotation": (60, 0, 0)}, "root": {"position": (0, -6, 0)}}, 0.6),
    }
    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death"}
    write_entity_full("fanatico_adaga", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#c8b8b0", "#d83030"))

    comps = {
        **base_targeting(20, 20),
        "minecraft:attack": {"damage": 0},  # v0.11: dano real via script
        "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 1.3, "track_target": True},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:collision_box": {"width": 0.55, "height": 1.85},
        "minecraft:movement": {"value": 0.32},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True},
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 16, "max": 16},
        "minecraft:follow_range": {"value": 26, "max": 26},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "fanatico_adaga"]},
    }
    write_bp("fanatico_adaga", comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 5], "default": 0, "client_sync": True}}})
    print(f"fanatico_adaga: {geo.cube_count} cubos")
    return geo.cube_count


# ======================================================= 6) CLERIGA CORROMPIDA
def build_cleriga_corrompida():
    geo = Geo("geometry.fendas.cleriga_corrompida", 5, 5, (0, 2.2, 0))
    atlas = Atlas(with_glow=True)

    robe_a = cel_v([CLERIC_ROBE_A, CLERIC_ROBE_B])
    robe_b = cel_v([CLERIC_ROBE_B, CLERIC_ROBE_C])
    robe_c = cel_v([CLERIC_ROBE_C, shade(CLERIC_ROBE_C, 0.7)])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 15, 0))
    geo.cube(body, atlas, (-3.8, 15, -2.6), (7.6, 11, 5.2), {"all": outlined(robe_a, OUTLINE, 1, "t")})

    # v0.11 fix: cabeca flutuava 1 unidade acima do topo do corpo (y26) — encostada agora.
    head = geo.bone("head", "body", pivot=(0, 26, 0))
    geo.cube(head, atlas, (-3, 26, -3), (6, 6, 6), {"all": robe_a})
    geo.cube(head, atlas, (-3.5, 25, -3.5), (7, 10, 7), {"all": overlay(ragged_bottom(robe_b, 7, 10, 3), brow_bar(shade(CLERIC_ROBE_C, 0.7), y=0.42, thickness=0.1, gap=0.29, brow_w=0.16))}, inflate=0.4)  # véu comprido (camada externa)
    geo.cube(head, atlas, (-1.6, 28.6, -3.1), (3.2, 1, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": two_eyes_glow(CLERIC_CRYSTAL, eye_y=0.5, eye_w=0.26, gap=0.3), "all": TRANSPARENT})
    geo.cube(body, atlas, (-1.5, 24.6, -2.8), (3, 1, 0.5), {"all": cel_v([CLERIC_CRYSTAL, shade(CLERIC_CRYSTAL, 0.6)])})  # colar de contas no pescoco

    for i, (nm, fn, sz) in enumerate((("mantoA", robe_a, (8, 13, 1)), ("mantoB", robe_b, (7.2, 15, 1)), ("mantoC", robe_c, (6, 17, 1)))):
        manto = geo.bone(nm, "body", pivot=(0, 15, 2.6 + i * 1))
        geo.cube(manto, atlas, (-sz[0] / 2, 15 - sz[1], 2.6 + i * 1), sz, {"all": outlined(ragged_bottom(fn, sz[0], sz[1], 3), OUTLINE, 1, "t")})

    arm_bone(geo, atlas, "body", "right", (-4.2, 23, 0), (2, 9, 2.2), (1.7, 4.4, 1.9), robe_a, robe_a)
    staff_arm = arm_bone(geo, atlas, "body", "left", (4.2, 23, 0), (2, 9, 2.2), (1.7, 4.4, 1.9), robe_a, robe_a)
    staff = geo.bone("staff", "leftArm", pivot=(4.2, 9, 0))
    geo.cube(staff, atlas, (3.8, -14, -0.4), (0.8, 24, 0.8), {"all": cel_v([WOOD, shade(WOOD, 0.6)])})
    geo.cube(staff, atlas, (2.2, 9, -2), (4, 4, 4), {"all": TRANSPARENT},
             glow_faces={"all": lambda x, y, w_, h_: with_alpha(CLERIC_CRYSTAL, 230)})

    idle_move = make_idle_move(
        {"root": {"position": [0, "math.sin(query.life_time * 60) * 1.4 + 2", 0]},
         "mantoA": {"rotation": ["math.sin(query.life_time * 50) * 5", 0, 0]},
         "mantoB": {"rotation": ["math.sin(query.life_time * 50 + 40) * 6", 0, 0]},
         "mantoC": {"rotation": ["math.sin(query.life_time * 50 + 80) * 7", 0, 0]}},
        {"body": {"rotation": ["query.modified_move_speed * 10", 0, 0]}})

    actions = {
        "windup_spikes": make_action_anim("cleriga_corrompida", "windup_spikes", {
            "staff": {"rotation": (0, 0, 0)}, "leftArm": {"rotation": (-40, 0, -20)}}, 1.0, 0.2, 0.0),
        "attack_spikes": make_action_anim("cleriga_corrompida", "attack_spikes", {
            "body": {"rotation": (-6, 0, 0)}}, 0.1, 0.2, 0.1),
        "windup_summon": make_action_anim("cleriga_corrompida", "windup_summon", {
            "leftArm": {"rotation": (0, 0, -60)}, "body": {"rotation": (0, 360, 0)}}, 1.5, 0.0, 0.0),
        "cast_summon": make_action_anim("cleriga_corrompida", "cast_summon", {
            "staff": {"position": (0, 1.2, 0)}}, 0.1, 0.3, 0.2),
        "windup_lance": make_action_anim("cleriga_corrompida", "windup_lance", {
            "leftArm": {"rotation": (-100, 0, -10)}}, 0.5, 0.0, 0.0),
        "attack_lance": make_action_anim("cleriga_corrompida", "attack_lance", {
            "leftArm": {"rotation": (-20, 0, 0)}, "body": {"rotation": (0, 0, 0)}}, 0.05, 0.05, 0.1),
        "hit": make_action_anim("cleriga_corrompida", "hit", {"body": {"rotation": (-10, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"mantoA": {"rotation": (40, 0, 0)}, "mantoB": {"rotation": (50, 0, 0)},
                                   "mantoC": {"rotation": (60, 0, 0)}, "root": {"position": (0, -10, 0)}}, 1.5),
    }
    acao_map = {1: "windup_spikes", 2: "attack_spikes", 3: "windup_summon", 4: "cast_summon",
                5: "windup_lance", 6: "attack_lance", 7: "hit", 8: "death",
                # luta grande (clipes só no Blockbench): ritual, varrida, sumiço, chuva, correntes, grito e lanças
                9: "ritual", 10: "ritual_quebra", 11: "ofegante", 12: "windup_varre", 13: "varre", 14: "some", 15: "surge",
                16: "windup_chuva", 17: "chuva", 18: "windup_correntes", 19: "correntes", 20: "grito", 21: "lanca_dupla"}
    write_entity_full("cleriga_corrompida", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#2c2032", "#d850ff"))

    comps = {
        **base_targeting(24, 24),
        "minecraft:behavior.float": {"priority": 0},
        # v0.11: ataques a distancia (spikes/summon/lance) saem do script.
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:collision_box": {"width": 0.7, "height": 2.3},
        "minecraft:movement": {"value": 0.2},
        "minecraft:movement.hover": {},
        "minecraft:navigation.hover": {"can_path_over_water": True, "avoid_water": True},
        "minecraft:damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}]},  # quem voa não se fere ao pousar
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {"has_gravity": False},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 90, "max": 90},
        "minecraft:follow_range": {"value": 30, "max": 30},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "cleriga_corrompida", "fendas_miniboss"]},
        "minecraft:boss": {"should_darken_sky": False, "hud_range": 55},
    }
    write_bp("cleriga_corrompida", comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 21], "default": 0, "client_sync": True}}})
    print(f"cleriga_corrompida: {geo.cube_count} cubos")
    return geo.cube_count


# ======================================================== Selo do ritual da Clériga
def build_selo_ritual():
    """Pedra flutuante que sustenta o ritual. Modelo e clipes: art/blockbench/build_selo_ritual.py."""
    geo = Geo("geometry.fendas.selo_ritual", 2, 2, (0, 0.8, 0))
    write_entity_full("selo_ritual", geo, Atlas(with_glow=True), {"idle": {}}, {}, {1: "hit", 2: "quebra"},
                      spawn_egg=("#2c2548", "#b04cff"))
    # morrer também quebra, mesmo que o script não mude a ação
    ctrl = RP / "animation_controllers" / "selo_ritual.ac.json"
    doc = json.loads(ctrl.read_text())
    states = doc["animation_controllers"]["controller.animation.selo_ritual.acao"]["states"]
    for nome, estado in states.items():
        if nome != "ac_2":
            estado["transitions"].insert(0, {"ac_2": "!query.is_alive"})
    states["ac_2"]["transitions"] = [{"default": "query.is_alive && query.property('fendas:acao') == 0"},
                                     {"ac_1": "query.is_alive && query.property('fendas:acao') == 1"}]
    w(ctrl, doc)

    write_bp("selo_ritual", {
        "minecraft:health": {"value": 20, "max": 20},
        "minecraft:collision_box": {"width": 0.9, "height": 1.4},
        "minecraft:physics": {"has_gravity": False},
        "minecraft:movement": {"value": 0.0},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "fendas_selo"]},
    }, {"properties": {"fendas:acao": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True}}})
    print("selo_ritual: ok")
    return 26


# ======================================================== 7) ALCATEIA SOMBRA
def build_alcateia_sombra():
    geo = Geo("geometry.fendas.alcateia_sombra", 3, 2, (0, 0.8, 0))
    atlas = Atlas(with_glow=True)

    fur_fn = cel_v([WOLF_FUR, WOLF_FUR_D])
    rib_fn = cel_v([WOLF_RIB, shade(WOLF_RIB, 0.7)])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 8, 0))
    geo.cube(body, atlas, (-3.5, 5, -7), (7, 6, 14), {"north": rib_fn, "south": rib_fn, "all": outlined(fur_fn, OUTLINE, 1, "tb")})

    head = geo.bone("head", "body", pivot=(0, 9, -7))
    geo.cube(head, atlas, (-2, 7, -12), (4, 4, 5), {"all": fur_fn})
    geo.cube(head, atlas, (-1.8, 7.6, -13.2), (1.2, 1, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": eye_slit(None, WOLF_EYE, 1.2, 1), "all": TRANSPARENT})
    geo.cube(head, atlas, (0.6, 7.6, -13.2), (1.2, 1, 0.3), {"all": TRANSPARENT},
             glow_faces={"north": eye_slit(None, WOLF_EYE, 1.2, 1), "all": TRANSPARENT})

    tail1 = geo.bone("tail1", "body", pivot=(0, 7, 7))
    geo.cube(tail1, atlas, (-0.8, 6, 7), (1.6, 1.6, 4), {"all": fur_fn}, rotation=(12, 0, 0))
    tail2 = geo.bone("tail2", "tail1", pivot=(0, 6, 11))
    geo.cube(tail2, atlas, (-0.7, 5.3, 11), (1.4, 1.4, 3), {"all": fur_fn}, rotation=(30, 10, 0))  # quebrada/torta

    for sx, sz, nm in ((-1, -1, "frontRight"), (1, -1, "frontLeft"), (-1, 1, "backRight"), (1, 1, "backLeft")):
        leg_piv = (sx * 2.6, 5, sz * 5)
        leg = geo.bone(nm, "body", pivot=leg_piv)
        geo.cube(leg, atlas, (leg_piv[0] - 1, 0, leg_piv[2] - 1), (2, 5, 2), {"all": fur_fn})

    idle_move = make_idle_move(
        {"body": {"position": [0, "math.sin(query.life_time * 20) * 0.4", 0]}},
        {"frontRight": {"rotation": ["math.sin(query.modified_distance_moved * 30) * 22", 0, 0]},
         "backLeft": {"rotation": ["math.sin(query.modified_distance_moved * 30) * 22", 0, 0]},
         "frontLeft": {"rotation": ["-math.sin(query.modified_distance_moved * 30) * 22", 0, 0]},
         "backRight": {"rotation": ["-math.sin(query.modified_distance_moved * 30) * 22", 0, 0]}})

    actions = {
        "windup": make_action_anim("alcateia_sombra", "windup", {
            "body": {"rotation": (10, 0, 0), "position": (0, -1.2, 0)}, "head": {"rotation": (-6, 0, 0)}}, 0.35, 0.15, 0.0),
        "attack": make_action_anim("alcateia_sombra", "attack", {
            "body": {"position": (0, 1, 6), "rotation": (-14, 0, 0)}}, 0.07, 0.05, 0.13),
        "recovery": make_action_anim("alcateia_sombra", "recovery", {
            "body": {"rotation": (0, 0, 70), "position": (0, -1.5, 0)}}, 0.1, 0.3, 0.2),
        "hit": make_action_anim("alcateia_sombra", "hit", {"body": {"rotation": (0, 0, 16)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"body": {"rotation": (0, 0, 85)}, "root": {"position": (0, -3, 0)}}, 0.6),
    }
    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death"}
    write_entity_full("alcateia_sombra", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#302c30", "#8cffd8"))

    comps = {
        **base_targeting(20, 20),
        "minecraft:attack": {"damage": 0},  # v0.11: dano real via script
        "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 1.3, "track_target": True},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.8},
        "minecraft:collision_box": {"width": 0.9, "height": 1.3},
        "minecraft:movement": {"value": 0.3},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True},
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 14, "max": 14},
        "minecraft:follow_range": {"value": 28, "max": 28},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "alcateia_sombra"]},
    }
    write_bp("alcateia_sombra", comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 5], "default": 0, "client_sync": True}}})
    print(f"alcateia_sombra: {geo.cube_count} cubos")
    return geo.cube_count


# =========================================================== 8) VERME DUNAS
def build_verme_dunas():
    geo = Geo("geometry.fendas.verme_dunas", 3, 3, (0, 1.3, 0))
    atlas = Atlas(with_glow=True)

    body_fn = cel_v([WORM_BASE, WORM_MID, WORM_DARK])

    root = geo.bone("root", pivot=(0, 0, 0))
    seg_sizes = [10, 8, 6, 4]
    prev_z = 0
    body_bones = []
    for i, sz in enumerate(seg_sizes):
        piv = (0, sz / 2, -prev_z)
        seg = geo.bone(f"seg{i}", "root" if i == 0 else f"seg{i-1}", pivot=piv)
        geo.cube(seg, atlas, (-sz / 2, 0, -sz / 2 - prev_z), (sz, sz, sz), {"all": outlined(body_fn, OUTLINE, 1, "tb")})
        body_bones.append(f"seg{i}")
        prev_z += sz * 0.75

    mouth = geo.bone("mouth", "seg0", pivot=(0, 5, 0))
    for i in range(8):
        ang = 45 * i
        rad = math.radians(ang)
        px, pz = 4 * math.cos(rad), 4 * math.sin(rad)
        geo.cube(mouth, atlas, (px - 0.5, 4, pz - 0.5), (1, 2, 1), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(WORM_MOUTH, 200)}, rotation=(0, -ang, 0))

    idle_move = make_idle_move(
        {"seg0": {"position": [0, "math.sin(query.life_time * 20) * 0.6", 0]}},
        {"seg1": {"rotation": ["math.sin(query.modified_distance_moved * 20) * 6", 0, 0]},
         "seg2": {"rotation": ["-math.sin(query.modified_distance_moved * 20 + 30) * 6", 0, 0]},
         "seg3": {"rotation": ["math.sin(query.modified_distance_moved * 20 + 60) * 6", 0, 0]}})

    actions = {
        "windup": make_action_anim("verme_dunas", "windup", {
            "root": {"position": (0, -3, 0)}, "seg0": {"rotation": (0, 0, 0)}}, 0.6, 0.2, 0.0),
        "attack": make_action_anim("verme_dunas", "attack", {
            "root": {"position": (0, 2, 0)}, "mouth": {"rotation": (0, 180, 0)}}, 0.15, 0.15, 0.0),
        "recovery": make_action_anim("verme_dunas", "recovery", {
            "root": {"position": (0, -4, 0)}}, 0.1, 0.5, 0.4),
        "hit": make_action_anim("verme_dunas", "hit", {"seg0": {"rotation": (-10, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"root": {"position": (0, -14, 0)}, "seg0": {"rotation": (30, 0, 0)}}, 0.9),
    }
    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death", 6: "burrow", 7: "emerge"}
    write_entity_full("verme_dunas", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#c8a868", "#d83030"))

    comps = {
        **base_targeting(16, 16),
        "minecraft:attack": {"damage": 0},  # v0.11: dano real via script
        "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 1.0, "track_target": True},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.5},
        "minecraft:collision_box": {"width": 1.4, "height": 2.2},
        "minecraft:movement": {"value": 0.18},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": False, "can_sink": True, "can_pass_doors": False},
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 24, "max": 24},
        "minecraft:follow_range": {"value": 24, "max": 24},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "verme_dunas"]},
    }
    # o que os outros chefes de sala têm de nascença; o Verme só ganha quando guarda a sala (world/dungeons.ts)
    sala = {
        "component_groups": {"fendas:da_sala": {
            "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "verme_dunas", "fendas_miniboss"]},
            "minecraft:knockback_resistance": {"value": 0.6},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
        }},
        "events": {"fendas:sala": {"add": {"component_groups": ["fendas:da_sala"]}}},
    }
    write_bp("verme_dunas", comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 7], "default": 0, "client_sync": True}}}, sala)
    print(f"verme_dunas: {geo.cube_count} cubos")
    return geo.cube_count


# ============================================================= 9) URSO MUSGO
def build_urso_musgo():
    geo = Geo("geometry.fendas.urso_musgo", 4, 4, (0, 1.6, 0))
    atlas = Atlas()

    fur_fn = cel_v([BEAR_FUR, BEAR_FUR_D])
    moss_fn = cel_h([BEAR_MOSS, shade(BEAR_MOSS, 0.75)])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 10, 0))
    geo.cube(body, atlas, (-7, 6, -10), (14, 10, 20), {"all": outlined(fur_fn, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-7.2, 14, -10.2), (14.4, 3, 20.4), {"north": moss_fn, "all": moss_fn})  # musgo nas costas
    for dx, dz in ((-4, -4), (3, -1), (-2, 4), (4, 6), (0, 8)):
        geo.cube(body, atlas, (dx, 17, dz), (2, 2.4, 2), {"all": cel_v([BEAR_SHROOM, shade(BEAR_SHROOM, 0.7)])})

    head = geo.bone("head", "body", pivot=(0, 11, -10))
    geo.cube(head, atlas, (-4, 8, -16), (8, 7, 7), {"all": fur_fn})

    def leg(side, front):
        sx = -1 if side == "right" else 1
        zoff = -6 if front else 6
        piv = (sx * 5, 6, zoff)
        leg_b = geo.bone(f"{side}Leg{'F' if front else 'B'}", "body", pivot=piv)
        geo.cube(leg_b, atlas, (piv[0] - 2.5, 0, piv[2] - 3), (5, 6, 6), {"all": fur_fn})
        return leg_b
    leg("right", True); leg("left", True); leg("right", False); leg("left", False)

    idle_move = make_idle_move(
        {"body": {"position": [0, "math.sin(query.life_time * 16) * 0.5", 0]}},
        {"rightLegF": {"rotation": ["math.sin(query.modified_distance_moved * 14) * 18", 0, 0]},
         "leftLegB": {"rotation": ["math.sin(query.modified_distance_moved * 14) * 18", 0, 0]},
         "leftLegF": {"rotation": ["-math.sin(query.modified_distance_moved * 14) * 18", 0, 0]},
         "rightLegB": {"rotation": ["-math.sin(query.modified_distance_moved * 14) * 18", 0, 0]}})

    actions = {
        "windup": make_action_anim("urso_musgo", "windup", {
            "body": {"rotation": (-30, 0, 0), "position": (0, 4, 0)}}, 1.0, 0.0, 0.0),
        "attack": make_action_anim("urso_musgo", "attack", {
            "body": {"rotation": (20, 0, 0), "position": (0, -3, 4)}}, 0.2, 0.2, 0.0),
        "recovery": make_action_anim("urso_musgo", "recovery", {
            "body": {"rotation": (-10, 0, 0)}}, 0.1, 0.5, 0.2),
        "hit": make_action_anim("urso_musgo", "hit", {"body": {"rotation": (0, 0, 10)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"body": {"rotation": (0, 0, 80)}, "root": {"position": (0, -4, 0)}}, 1.0),
    }
    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death"}
    write_entity_full("urso_musgo", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#4c4034", "#5c8450"))

    comps = {
        **base_targeting(20, 20),
        "minecraft:attack": {"damage": 0},  # v0.11: dano real via script
        "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 0.9, "track_target": True},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.6},
        "minecraft:knockback_resistance": {"value": 0.5},
        "minecraft:collision_box": {"width": 1.6, "height": 2.0},
        "minecraft:movement": {"value": 0.22},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": False},
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 50, "max": 50},
        "minecraft:follow_range": {"value": 28, "max": 28},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "urso_musgo"]},
    }
    write_bp("urso_musgo", comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 5], "default": 0, "client_sync": True}}})
    print(f"urso_musgo: {geo.cube_count} cubos")
    return geo.cube_count


# ======================================================== 10) GUARDIAO GELO
def build_guardiao_gelo():
    geo = Geo("geometry.fendas.guardiao_gelo", 5, 5, (0, 2.3, 0))
    atlas = Atlas(with_glow=True)

    ice_fn = crack_pattern(ICE_SHELL, ICE_CRACK, 4)
    body_fn = cel_v([ICE_BODY, shade(ICE_BODY, 0.7)])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 18, 0))
    geo.cube(body, atlas, (-5, 14, -3.6), (10, 10, 7.2), {"all": outlined(body_fn, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-5.4, 14.3, -4), (10.8, 9.4, 8), {"all": ice_fn})  # armadura de gelo rachado
    geo.cube(body, atlas, (-1.6, 17, -4.3), (3.2, 3.2, 1), {"all": TRANSPARENT},
             glow_faces={"north": lambda x, y, w_, h_: with_alpha(ICE_CORE, 220), "all": TRANSPARENT})  # nucleo visivel

    # v0.11 fix: cabeca flutuava 1 unidade acima do topo do corpo (y24) — encostada agora.
    head = geo.bone("head", "body", pivot=(0, 24, 0))
    geo.cube(head, atlas, (-3, 24, -3), (6, 6, 6), {"all": body_fn})
    geo.cube(head, atlas, (-3.2, 24.2, -3.2), (6.4, 5.6, 6.4), {"all": ice_fn})

    arm_bone(geo, atlas, "body", "right", (-5.4, 22, 0), (2.4, 9, 2.6), (2.1, 4.6, 2.3), body_fn, body_fn)
    spear_arm = arm_bone(geo, atlas, "body", "left", (5.4, 22, 0), (2.4, 9, 2.6), (2.1, 4.6, 2.3), body_fn, body_fn)
    spear = geo.bone("spear", "leftArm", pivot=(5.4, 8, 0))
    geo.cube(spear, atlas, (5, -10, -0.5), (1, 24, 1), {"all": cel_v([ICE_SHELL, ICE_CRACK])})
    geo.cube(spear, atlas, (4.3, 10, -1.2), (2.4, 5, 2.4), {"all": cel_v([(220, 240, 250, 230), ICE_CRACK])})

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-2.6, 14, 0), (3, 7, 3.2), (2.6, 6, 2.8), (3.2, 1.8, 4.8),
                     body_fn, body_fn, cel_v([ICE_BODY, shade(ICE_BODY, 0.6)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (2.6, 14, 0), (3, 7, 3.2), (2.6, 6, 2.8), (3.2, 1.8, 4.8),
                     body_fn, body_fn, cel_v([ICE_BODY, shade(ICE_BODY, 0.6)]))

    idle_move = make_idle_move(
        {"body": {"rotation": ["math.sin(query.life_time * 20) * 1.2", 0, 0]}},
        {"rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 14) * 16", 0, 0]},
         "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 14) * 16", 0, 0]}})

    actions = {
        "windup_cone": make_action_anim("guardiao_gelo", "windup_cone", {
            "leftArm": {"rotation": (-40, 0, 0)}, "spear": {"position": (0, 0, 0)}}, 1.0, 0.0, 0.0),
        "attack_cone": make_action_anim("guardiao_gelo", "attack_cone", {
            "leftArm": {"rotation": (10, 0, 0), "position": (0, 0, 4)}, "body": {"rotation": (8, 0, 0)}}, 0.1, 0.1, 0.0),
        "hit": make_action_anim("guardiao_gelo", "hit", {"body": {"rotation": (-10, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"body": {"rotation": (0, 0, 0), "position": (0, -14, 0)}}, 1.3),
    }
    # 6 a 17: luta grande (clipes em art/blockbench/chefe_guardiao_golpes.py; só existem no Blockbench)
    acao_map = {1: "windup_cone", 2: "attack_cone", 3: "hit", 4: "death", 5: "recovery_cone",
                6: "windup_esmaga", 7: "esmaga", 8: "windup_varre", 9: "varre", 10: "windup_desliza",
                11: "desliza", 12: "pisao", 13: "congela", 14: "grito", 15: "ofegante",
                16: "windup_estilhaco", 17: "estilhaco"}
    write_entity_full("guardiao_gelo", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#b8e0f0", "#2cc8ff"))

    comps = {
        **base_targeting(22, 22),
        "minecraft:attack": {"damage": 0},  # v0.11: dano real via script (cone)
        "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 0.9, "track_target": True},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:knockback_resistance": {"value": 0.6},
        "minecraft:collision_box": {"width": 1.5, "height": 2.9},
        "minecraft:movement": {"value": 0.2},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True},
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 100, "max": 100},
        "minecraft:follow_range": {"value": 30, "max": 30},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "guardiao_gelo", "fendas_miniboss"]},
        "minecraft:boss": {"should_darken_sky": False, "hud_range": 55},
    }
    write_bp("guardiao_gelo", comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 17], "default": 0, "client_sync": True}}})
    print(f"guardiao_gelo: {geo.cube_count} cubos")
    return geo.cube_count


# ===================================================== 11) DEVORADOR SELVA
def build_devorador_selva():
    geo = Geo("geometry.fendas.devorador_selva", 5, 5, (0, 2.2, 0))
    atlas = Atlas(with_glow=True)

    base_fn = cel_v([JUNGLE_BASE, JUNGLE_DARK])
    vine_fn = cel_v([JUNGLE_VINE, shade(JUNGLE_VINE, 0.7)])

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 14, 0))
    geo.cube(body, atlas, (-5, 10, -4), (10, 10, 8), {"all": outlined(base_fn, OUTLINE, 1, "tb")})
    for dx, dy in ((-4, 12), (4, 10), (-2, 18), (3, 16)):
        geo.cube(body, atlas, (dx, dy, -4.4), (1.2, 4, 1.2), {"all": vine_fn})  # lianas quebrando silhueta

    mouth = geo.bone("mouth", "body", pivot=(0, 20, -4))
    geo.cube(mouth, atlas, (-4, 20, -8), (8, 6, 4), {"all": base_fn})
    for i in range(6):
        ang = 60 * i
        rad = math.radians(ang)
        px, py = 3 * math.cos(rad), 3 * math.sin(rad)
        geo.cube(mouth, atlas, (px - 0.5, 23 + py * 0.3, -8.4), (1, 1.4, 1), {"all": TRANSPARENT},
                 glow_faces={"all": lambda x, y, w_, h_: with_alpha(JUNGLE_MOUTH, 210)}, rotation=(0, 0, ang))

    arm_bone(geo, atlas, "body", "right", (-5.4, 18, -2), (2.2, 8, 2.4), (1.9, 6, 2), vine_fn, vine_fn)
    arm_bone(geo, atlas, "body", "left", (5.4, 18, -2), (2.2, 8, 2.4), (1.9, 6, 2), vine_fn, vine_fn)

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-2.4, 10, 0), (2.6, 6, 2.8), (2.2, 5, 2.4), (2.8, 1.6, 4.4),
                     base_fn, base_fn, cel_v([JUNGLE_DARK, shade(JUNGLE_DARK, 0.6)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (2.4, 10, 0), (2.6, 6, 2.8), (2.2, 5, 2.4), (2.8, 1.6, 4.4),
                     base_fn, base_fn, cel_v([JUNGLE_DARK, shade(JUNGLE_DARK, 0.6)]))

    idle_move = make_idle_move(
        {"body": {"rotation": ["math.sin(query.life_time * 18) * 1.4", 0, 0]},
         "rightArm": {"rotation": ["math.sin(query.life_time * 40) * 10", 0, 0]},
         "leftArm": {"rotation": ["-math.sin(query.life_time * 40) * 10", 0, 0]}},
        {"rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 14) * 18", 0, 0]},
         "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 14) * 18", 0, 0]}})

    actions = {
        "windup": make_action_anim("devorador_selva", "windup", {
            "rightArm": {"rotation": (-60, 0, 40)}, "leftArm": {"rotation": (-60, 0, -40)}}, 0.6, 0.3, 0.0),
        "attack": make_action_anim("devorador_selva", "attack", {
            "rightArm": {"rotation": (30, 0, -10)}, "leftArm": {"rotation": (30, 0, 10)},
            "mouth": {"rotation": (-40, 0, 0)}}, 0.12, 0.15, 0.1),
        "recovery": make_action_anim("devorador_selva", "recovery", {
            "mouth": {"rotation": (-55, 0, 0)}}, 0.1, 1.0, 0.3),
        "hit": make_action_anim("devorador_selva", "hit", {"body": {"rotation": (-10, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"body": {"rotation": (60, 0, 0)}, "root": {"position": (0, -10, 0)}}, 1.1),
    }
    acao_map = {1: "windup", 2: "attack", 3: "recovery", 4: "hit", 5: "death",
                6: "windup_morde", 7: "morde", 8: "windup_chicote", 9: "chicote", 10: "windup_bote", 11: "bote",
                12: "windup_engole", 13: "engole", 14: "digere", 15: "cospe", 16: "raizes", 17: "grito", 18: "ofegante"}
    write_entity_full("devorador_selva", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#2c5030", "#d83050"))

    comps = {
        **base_targeting(18, 18),
        "minecraft:attack": {"damage": 0},  # v0.11: dano real via script (puxao/mordida)
        "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 1.0, "track_target": True},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:knockback_resistance": {"value": 0.5},
        "minecraft:collision_box": {"width": 1.8, "height": 2.6},
        "minecraft:movement": {"value": 0.18},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True},
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
        "minecraft:health": {"value": 95, "max": 95},
        "minecraft:follow_range": {"value": 26, "max": 26},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "devorador_selva", "fendas_miniboss"]},
        "minecraft:boss": {"should_darken_sky": False, "hud_range": 55},
    }
    write_bp("devorador_selva", comps, {"properties": {"fendas:acao": {"type": "int", "range": [0, 18], "default": 0, "client_sync": True}}})
    print(f"devorador_selva: {geo.cube_count} cubos")
    return geo.cube_count


# ============================================================= 12) REI SITIADO
def build_rei_sitiado():
    geo = Geo("geometry.fendas.rei_sitiado", 5, 6, (0, 2.6, 0))
    atlas = Atlas(with_glow=True)

    robe_fn = cel_v([KING_ROBE, KING_ROBE_D, shade(KING_ROBE_D, 0.72)])
    gold_fn = cel_v([KING_GOLD, KING_GOLD_D])
    bone_fn = cel_v([KING_BONE, shade(KING_BONE, 0.88), KING_BONE_D])  # v0.11 fix: 3 tons (era quase flat com 2 tons proximos)

    root = geo.bone("root", pivot=(0, 0, 0))
    body = geo.bone("body", "root", pivot=(0, 15, 0))
    geo.cube(body, atlas, (-4.5, 15, -3.2), (9, 12, 6.4), {"all": outlined(bone_fn, OUTLINE, 1, "tb")})
    geo.cube(body, atlas, (-4.8, 24, -3.5), (9.6, 3, 7), {"all": gold_fn}, inflate=0.25)  # ombreira dourada desbotada (camada externa)
    for dx in (-3.6, -1.2, 1.2, 3.6):
        geo.cube(body, atlas, (dx - 0.4, 23.2, -3.6), (0.8, 0.9, 0.3), {"all": cel_v([KING_GOLD_D, shade(KING_GOLD_D, 0.6)])})  # rebites da ombreira
    geo.cube(body, atlas, (-0.8, 16.5, -3.6), (1.6, 2, 0.4), {"all": cel_v([KING_GOLD_D, shade(KING_GOLD_D, 0.6)])})  # fivela do cinto
    geo.cube(body, atlas, (-4.8, 18.5, -3.5), (0.5, 4.5, 7), {"all": gold_fn})  # tira do cinto ate o ombro (coeso com v0.11 fix de profundidade)

    # v0.11 fix: cabeca flutuava 2 unidades acima do topo do corpo (y27) — encostada agora
    # (coroa reposicionada junto para continuar presa na cabeca).
    # v0.11 fix: rei sem rosto nenhum -- caveira real com orbitas fundas, sombra de
    # mandibula e olhos vazios/brancos fracos (concept: "morto-vivo, sem cor viva").
    head = geo.bone("head", "body", pivot=(0, 27, 0))
    geo.cube(head, atlas, (-3.5, 27, -3.5), (7, 7, 7),
             {"north": overlay(bone_fn, brow_bar(KING_BONE_D, y=0.32, thickness=0.11, gap=0.28, brow_w=0.2), mouth_bar(shade(KING_BONE_D, 0.75), y=0.72, thickness=0.14, w_frac=0.55)), "all": bone_fn},
             glow_faces={"north": two_eyes_glow(KING_EYE, hi=KING_EYE, eye_y=0.46, eye_w=0.17, eye_h=0.16, gap=0.28), "all": TRANSPARENT})

    crown = geo.bone("crown", "head", pivot=(0, 34, -3.5))
    geo.cube(crown, atlas, (-3, 33, -3.5), (6, 2.5, 6), {"all": gold_fn}, rotation=(0, 0, -15), inflate=0.2)  # coroa torta (camada externa)
    for dx in (-2, 0, 2):
        geo.cube(crown, atlas, (dx - 0.4, 35, -3.3), (0.8, 2, 0.8), {"all": gold_fn}, rotation=(0, 0, -15))

    # v0.11 fix QA ("capa caida atras das pernas"): o manto tinha pivot/origem perto da
    # BASE do corpo (y15, igual ao pivot de "body"), entao pendurava quase todo abaixo
    # das pernas/chao em vez de cair a partir dos ombros. Agora o pivot fica perto do
    # ombro (topo do corpo = y27) e o pano desce a partir dali, como no Capitao Bandido.
    SHOULDER_Y = 25.5
    for i, (nm, fn, w_) in enumerate((("mantoA", robe_fn, 16), ("mantoB", robe_fn, 14), ("mantoC", robe_fn, 12), ("mantoD", robe_fn, 10))):
        piv_y = SHOULDER_Y - i * 0.4
        manto = geo.bone(nm, "body", pivot=(0, piv_y, 3.2 + i * 0.6))
        hh = 20 - i * 2
        geo.cube(manto, atlas, (-w_ / 2, piv_y - hh, 3.2 + i * 0.6), (w_, hh, 1), {"all": outlined(ragged_bottom(fn, w_, hh, 3), OUTLINE, 1, "t")})

    sword_arm = arm_bone(geo, atlas, "body", "right", (-5, 24, 0), (2.6, 10, 2.8), (2.3, 5, 2.5), bone_fn, bone_fn)
    sword = geo.bone("sword", "rightArm", pivot=(-5, 9, 0))
    geo.cube(sword, atlas, (-5.6, 3, -0.6), (1.2, 7, 1.2), {"all": cel_v([STEEL_D, shade(STEEL_D, 0.6)])})  # coto da lamina quebrada

    hook_arm = arm_bone(geo, atlas, "body", "left", (5, 24, 0), (2.4, 9, 2.6), (2.1, 4.6, 2.3), bone_fn, bone_fn)
    hook = geo.bone("hook", "leftArm", pivot=(5, 10, 0))
    geo.cube(hook, atlas, (4.6, 4, -0.4), (0.8, 6, 0.8), {"all": cel_v([STEEL_D, shade(STEEL_D, 0.5)])})
    geo.cube(hook, atlas, (4.3, 2, -0.6), (1.4, 2, 1.2), {"all": cel_v([STEEL_D, shade(STEEL_D, 0.5)])}, rotation=(0, 0, 30))

    build_biped_leg(geo, atlas, "rightLeg", "body", "r", (-2.2, 15, 0), (2.8, 7, 3), (2.4, 6, 2.6), (3, 1.7, 4.6),
                     bone_fn, bone_fn, cel_v([KING_BONE_D, shade(KING_BONE_D, 0.6)]))
    build_biped_leg(geo, atlas, "leftLeg", "body", "l", (2.2, 15, 0), (2.8, 7, 3), (2.4, 6, 2.6), (3, 1.7, 4.6),
                     bone_fn, bone_fn, cel_v([KING_BONE_D, shade(KING_BONE_D, 0.6)]))

    idle_move = make_idle_move(
        {"body": {"rotation": ["math.sin(query.life_time * 18) * 1.2", 0, 0]},
         "mantoA": {"rotation": ["math.sin(query.life_time * 40) * 4", 0, 0]},
         "mantoB": {"rotation": ["math.sin(query.life_time * 40 + 30) * 5", 0, 0]},
         "mantoC": {"rotation": ["math.sin(query.life_time * 40 + 60) * 6", 0, 0]},
         "mantoD": {"rotation": ["math.sin(query.life_time * 40 + 90) * 7", 0, 0]}},
        {"rightLeg": {"rotation": ["math.sin(query.modified_distance_moved * 12) * 14", 0, 0]},
         "leftLeg": {"rotation": ["-math.sin(query.modified_distance_moved * 12) * 14", 0, 0]}})

    actions = {
        "windup_slash": make_action_anim("rei_sitiado", "windup_slash", {
            "rightArm": {"rotation": (-120, 0, 0)}}, 0.6, 0.0, 0.0,
            secondary={"mantoD": ("rightArm", 0.1, 1.3)}),
        "attack_slash": make_action_anim("rei_sitiado", "attack_slash", {
            "rightArm": {"rotation": (60, 0, 0)}, "body": {"rotation": (10, 0, 0)}}, 0.08, 0.08, 0.14,
            secondary={"mantoD": ("body", 0.12, 1.4)}),
        "windup_summon": make_action_anim("rei_sitiado", "windup_summon", {
            "hook": {"rotation": (0, 0, 0)}, "leftArm": {"rotation": (-40, 0, -20)}}, 0.8, 0.2, 0.0),
        "cast_summon": make_action_anim("rei_sitiado", "cast_summon", {
            "body": {"rotation": (0, 0, 0), "position": (0, 1, 0)}}, 0.1, 0.3, 0.2),
        "windup_shout": make_action_anim("rei_sitiado", "windup_shout", {
            "head": {"rotation": (-25, 0, 0)}, "crown": {"position": (0, -1, 0)}}, 1.0, 0.0, 0.0),
        "attack_shout": make_action_anim("rei_sitiado", "attack_shout", {
            "head": {"rotation": (15, 0, 0)}, "body": {"rotation": (-8, 0, 0)}}, 0.1, 0.3, 1.0),
        "windup_charge": make_action_anim("rei_sitiado", "windup_charge", {
            "body": {"rotation": (-20, 0, 0), "position": (0, -2, 0)}}, 1.0, 0.0, 0.0),
        "attack_charge": make_action_anim("rei_sitiado", "attack_charge", {
            "body": {"rotation": (8, 0, 0), "position": (0, 0, 12)}}, 0.1, 0.2, 0.2),
        "enrage_phase2": make_action_anim("rei_sitiado", "enrage_phase2", {
            "crown": {"rotation": (0, 0, -30), "position": (0, -1.5, 0)}}, 0.3, 0.4, 0.3),
        "enrage_phase3": make_action_anim("rei_sitiado", "enrage_phase3", {
            "mantoD": {"rotation": (25, 0, 0)}, "body": {"rotation": (-10, 0, 0)}}, 0.3, 0.4, 0.3),
        "hit": make_action_anim("rei_sitiado", "hit", {"body": {"rotation": (-8, 0, 0)}}, 0.05, 0.05, 0.15),
        "death": make_death_anim({"body": {"rotation": (45, 0, 0), "position": (0, -6, 0)},
                                   "crown": {"position": (3, -2, 2), "rotation": (0, 60, 0)}}, 2.0),
    }
    acao_map = {1: "windup_slash", 2: "attack_slash", 3: "windup_summon", 4: "cast_summon",
                5: "windup_shout", 6: "attack_shout", 7: "windup_charge", 8: "attack_charge",
                9: "hit", 10: "recovery_slash", 11: "recovery_charge", 12: "recovery_shout", 13: "recovery_summon",
                14: "death", 15: "enrage_phase2", 16: "enrage_phase3"}
    write_entity_full("rei_sitiado", geo, atlas, idle_move, actions, acao_map,
                       spawn_egg=("#5c1c2c", "#d8d8e0"))

    comps = {
        **base_targeting(28, 28),
        "minecraft:attack": {"damage": 0},  # v0.11: dano real via script (fases/ataques)
        "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 1.0, "track_target": True},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:knockback_resistance": {"value": 0.8},
        "minecraft:collision_box": {"width": 1.5, "height": 3.1},
        "minecraft:movement": {"value": 0.2},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True},
        "minecraft:jump.static": {},
        "minecraft:nameable": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:health": {"value": 260, "max": 260},
        "minecraft:follow_range": {"value": 40, "max": 40},
        "minecraft:persistent": {},
        "minecraft:loot": {"table": LOOT_EMPTY_PATH},
        "minecraft:type_family": {"family": ["monster", "fendas_inimigo", "rei_sitiado", "fendas_boss"]},
        "minecraft:boss": {"should_darken_sky": True, "hud_range": 70},
        "minecraft:environment_sensor": {
            "triggers": [
                # actor_health usa valor ABSOLUTO de HP (nao percentual) -- com max=260,
                # "fase 2 com <=66% HP" e "fase 3 com <=33% HP" viram 171 e 86 pontos, nao
                # 66/33 (que disparariam so a 25%/13%, quase morto). Bug real encontrado no
                # QA de siminimigos: a fase nunca trocava a tempo do boss ficar perigoso.
                {"filters": {"test": "actor_health", "subject": "self", "operator": "<=", "value": 171},
                 "event": "fendas:fase2", "target": "self"},
                {"filters": {"test": "actor_health", "subject": "self", "operator": "<=", "value": 86},
                 "event": "fendas:fase3", "target": "self"},
            ],
        },
    }
    write_bp("rei_sitiado", comps, {
        "properties": {
            "fendas:acao": {"type": "int", "range": [0, 16], "default": 0, "client_sync": True},
            "fendas:fase": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True},
        },
        "events": {
            "fendas:fase2": {"set_property": {"fendas:fase": 1}},
            "fendas:fase3": {"set_property": {"fendas:fase": 2}},
        },
    })
    print(f"rei_sitiado: {geo.cube_count} cubos")
    return geo.cube_count


if __name__ == "__main__":
    write_loot_empty()
    counts = {}
    counts["bandido_raso"] = build_bandido_raso()
    counts["bandido_arqueiro"] = build_bandido_arqueiro()
    counts["capitao_bandido"] = build_capitao_bandido()
    counts["cultista_iniciado"] = build_cultista_iniciado()
    counts["fanatico_adaga"] = build_fanatico_adaga()
    counts["cleriga_corrompida"] = build_cleriga_corrompida()
    counts["selo_ritual"] = build_selo_ritual()
    counts["alcateia_sombra"] = build_alcateia_sombra()
    counts["verme_dunas"] = build_verme_dunas()
    counts["urso_musgo"] = build_urso_musgo()
    counts["guardiao_gelo"] = build_guardiao_gelo()
    counts["devorador_selva"] = build_devorador_selva()
    counts["rei_sitiado"] = build_rei_sitiado()
    print("OK", counts)
