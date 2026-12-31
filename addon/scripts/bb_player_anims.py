#!/usr/bin/env python3
"""v0.11.3: clipes do jogador autorados no Blockbench (art/blockbench/player_anims_<familia>.bbmodel)
substituem os mesmos clipes gerados por gen_player_anims.py em RP/animations/fendas_player_acts.animation.json.

Os clipes do jogador foram autorados direto na convenção do arquivo Bedrock (a mesma do gerador antigo,
calibrada no jogo: rightItem x=+90, braço erguido = X negativo). O exportador do Blockbench espelha
rotação X/Y e posição X; aqui desfazemos esse espelho para manter a convenção que já funciona no cliente.
Rodar DEPOIS de gen_player_anims.py e ANTES de gen_blade_paths.py (o rastro da lâmina lê este arquivo)."""
import json, os, re, subprocess, sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
ADDON = Path(os.environ["FENDAS_ADDON_ROOT"]) if os.environ.get("FENDAS_ADDON_ROOT") else HERE.parent
ACTS = ADDON / "RP" / "animations" / "fendas_player_acts.animation.json"
# v0.11.x: algumas acts (conjuração: cast_forward/cast_raise/channel/roar/slam/
# palm/volley) vivem no arquivo de mão fendas_player.animation.json, não no
# gerado fendas_player_acts.animation.json -- tentamos os dois, na ordem.
PLAYER = ADDON / "RP" / "animations" / "fendas_player.animation.json"
BB = Path.home() / "Projects" / "tools" / "blockbench-mcp-plugin"


def export(rel):
    cmd = [str(BB / "node_modules/.bin/bun"), "run", "headless/call.ts", "--root", str(REPO / "art"),
           "bbmodel_export_bedrock_animation", json.dumps({"file": rel})]
    # em arquivo, não em pipe: o bun sai antes de esvaziar o pipe e corta a resposta em 64 KB
    with tempfile.TemporaryFile("w+", encoding="utf-8") as saida:
        r = subprocess.run(cmd, cwd=str(BB), stdout=saida, stderr=subprocess.PIPE, text=True, timeout=120)
        saida.seek(0); r.stdout = saida.read()
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    d = json.loads(r.stdout)
    return d.get("animations", d)


def neg(v):
    if isinstance(v, (int, float)):
        return -v
    s = str(v).strip()
    try:
        return -float(s)
    except ValueError:
        return f"-({s})"


def unmirror_vec(vec, axes):
    return [neg(x) if i in axes else x for i, x in enumerate(vec)]


def unmirror_track(tr, axes):
    if isinstance(tr, list):
        return unmirror_vec(tr, axes)
    out = {}
    for t, v in tr.items():
        if isinstance(v, dict):
            v = dict(v)
            for k in ("pre", "post"):
                if k in v:
                    v[k] = unmirror_vec(v[k], axes)
            out[t] = v
        else:
            out[t] = unmirror_vec(v, axes)
    return out


def _unmirror_clip(clip):
    bones = {}
    for b, ch in clip.get("bones", {}).items():
        nb = {}
        if "rotation" in ch:
            nb["rotation"] = unmirror_track(ch["rotation"], (0, 1))
        if "position" in ch:
            nb["position"] = unmirror_track(ch["position"], (0,))
        if "scale" in ch:
            nb["scale"] = ch["scale"]
        bones[b] = nb
    return bones


# v0.11.6: "calma" — o jogador achou os clipes do Blockbench frenéticos (braço a ~180°, pulso girando 140°,
# cabeça/pernas sacudindo). Encolhe o desvio de cada osso em relação à pose inicial do clipe (mantém a
# emenda com a guarda e os tempos). 1.0 = como autorado.
CALM = {"rightArm": 0.72, "leftArm": 0.55, "rightItem": 0.55, "leftItem": 0.55, "body": 0.75,
        "head": 0.45, "rightLeg": 0.6, "leftLeg": 0.6}
CALM_DEFAULT = 0.7
NO_CALM = {"ss_c1", "ss_c2", "ss_c3", "ss_fin", "ss_heavy", "ss_run", "ss_dodge", "ss_charge", "ss_charged", "hx_c1", "hx_c2", "hx_c3", "hx_fin", "hx_heavy", "hx_run", "hx_dodge", "hx_charge", "hx_charged", "arte_pomo", "arte_vaivem", "arte_duelo", "arte_tesoura", "arte_legua", "arte_arremesso", "arte_lenha", "arte_rasteira", "arte_ricochete", "arte_crava", "gl_c1", "gl_c2", "gl_c3", "gl_fin", "gl_heavy", "gl_run", "gl_dodge", "gl_charge", "gl_charged", "hold_gl_guard", "hold_gl_descanso", "arte_rajada", "arte_uppercut", "arte_tremor", "arte_agarra", "arte_ossos", "gl_pistao", "hold_tr_guard", "hold_tr_descanso", "tr_c1", "tr_c2", "tr_c3", "tr_fin", "tr_heavy", "tr_run", "tr_dodge", "tr_charge", "tr_charged", "ss_partido", "hx_revoada",
           "s_c1", "s_c2", "s_c3", "s_fin", "s_heavy", "s_run", "s_dodge", "s_charge", "s_charged",
           "a_c1", "a_c2", "a_fin", "a_heavy", "a_run", "a_dodge", "a_charge", "a_charged",
           "d_c1", "d_c2", "d_c3", "d_fin", "d_heavy", "d_run", "d_dodge", "d_charge", "d_charged",
           "h_c1", "h_c2", "h_fin", "h_heavy", "h_run", "h_dodge", "h_charge", "h_charged",
           "s_arte", "s_arte2", "a_arte", "sp_arte", "m_arte",
           "sp_run", "sp_dodge", "sp_charge", "sp_charged", "m_c2", "m_run", "m_dodge", "m_charge", "m_charged",
           "arte_giro", "arte_investida", "arte_pisao", "arte_execucao", "arte_vendaval", "arte_fenda", "arte_gancho", "arte_perfura", "arte_chuva",
           "arte_passo", "arte_grito", "arte_contra", "arte_revide", "arte_lunar", "arte_disco", "arte_furia", "arte_sombras", "arte_marca", "arte_lua", "arte_dragao", "arte_sino", "arte_mil", "arte_mare",
           "arte_jardim", "arte_valsa", "arte_racha", "arte_ciclone", "arte_colheita", "arte_punhais", "arte_veu", "arte_veneno", "arte_moinho", "arte_estande", "arte_ceifa", "arte_juizo", "arte_pele", "arte_abalo", "arte_relampago", "arte_andorinha", "arte_olhomar", "arte_arpao", "arte_tormenta", "arte_abraco", "arte_certeiro", "arte_ligeira", "arte_coronha", "arte_chumbo",
           "k_c1", "k_c2", "k_c3", "k_fin", "k_heavy", "k_run", "k_dodge", "k_charge", "k_charged",
           "arte_saque", "arte_flores", "arte_fluxo", "arte_rubra", "arte_embainha", "arte_desvia", "k_arte", "gs_c1", "gs_c2", "gs_fin", "gs_heavy", "gs_run", "gs_dodge", "gs_charge", "gs_charged", "arte_muralha", "arte_rebatida", "arte_enterro", "arte_teimosia", "arte_horizonte", "arte_ariete", "gs_tumulo", "gs_eclipse", "s_rosa", "a_bafo", "d_reflexo", "h_nevasca", "m_gigante", "sp_dragao", "t_abismo", "g_tocata",
           "ar_solta", "arte_estelar", "arte_recuo", "arte_olho", "g_tiro", "g_recarga", "p_tiro", "p_recarga", "ar_puxa", "b_tiro", "o_tiro",
           "sp_c1", "sp_c2", "sp_c3", "sp_fin", "sp_heavy", "m_c1", "m_fin", "m_heavy",
           "fc_c1", "fc_c2", "fc_fin", "fc_heavy", "fc_run", "fc_dodge", "fc_charge", "fc_charged", "fc_lanca", "fc_pega",
           "fc_colheita", "fc_badaladas",
           "fc_hora", "fc_finca", "fc_sulco", "fc_safra",
           "esc_ergue", "esc_segura", "esc_parry", "esc_quebra",
           "vd_bs_tiro", "vd_bs_recarga", "vd_rv_tiro", "vd_rv_descarga", "vd_rv_recarga", "vd_ar_tiro", "vd_ar_recarga", "vd_mo_tiro", "vd_mo_recarga"}


def _calm_track(tr, k):
    if k >= 0.999 or not isinstance(tr, dict) or not tr:
        return tr
    keys = sorted(tr, key=float)
    def vec(v):
        return v.get("post", v.get("pre")) if isinstance(v, dict) else v
    def num(v):
        try:
            return [float(x) for x in v] if isinstance(v, list) else None
        except (TypeError, ValueError):
            return None
    base = num(vec(tr[keys[0]]))
    if base is None:
        return tr
    def sc(v):
        f = num(v)
        if f is None:
            return v
        return [round(b + (x - b) * k, 3) for x, b in zip(f, base)]
    out = {}
    for t in keys:
        v = tr[t]
        if isinstance(v, dict):
            v = dict(v)
            for kk in ("pre", "post"):
                if kk in v:
                    v[kk] = sc(v[kk])
            out[t] = v
        else:
            out[t] = sc(v)
    return out


def _calm_clip(bones, short):
    # s_run/s_dodge/s_charge/s_charged começam fora da guarda e terminam nela: escalar em torno da 1ª pose
    # estragaria o fim; a amplitude deles já foi autorada calma.
    if short.startswith(("hold_", "tt_")) or short in NO_CALM:
        return bones
    for b, ch in bones.items():
        k = CALM.get(b, CALM_DEFAULT)
        for c in ("rotation", "position"):
            if c in ch:
                ch[c] = _calm_track(ch[c], k)
    return bones


def main():
    files = sorted((REPO / "art" / "blockbench").glob("player_anims_*.bbmodel"))
    if not files:
        return
    # cada arquivo de destino só é carregado/gravado se existir E tiver pelo
    # menos 1 clipe exportado batendo nele (evita reescrever arquivo intocado).
    docs = {}
    if ACTS.exists():
        docs[ACTS] = json.loads(ACTS.read_text())
    if PLAYER.exists():
        docs[PLAYER] = json.loads(PLAYER.read_text())
    dirty = set()
    n = 0
    for f in files:
        clips = export(f"blockbench/{f.name}")
        for name, clip in clips.items():
            short = name.split(".")[-1]
            key = f"animation.fendas.{short}"
            # procura a chave nos arquivos carregados, na ordem ACTS -> PLAYER
            target = next((doc for doc in (ACTS, PLAYER) if doc in docs and key in docs[doc]["animations"]), None)
            if target is None:
                print(f"  aviso: {short} não existe no gerador, ignorado", file=sys.stderr)
                continue
            acts = docs[target]
            old = acts["animations"][key]
            if abs(float(clip.get("animation_length", 0)) - float(old.get("animation_length", 0))) > 0.011:
                print(f"  aviso: {short} com duração diferente ({clip.get('animation_length')} vs {old.get('animation_length')}), ignorado", file=sys.stderr)
                continue
            new = {k: v for k, v in old.items() if k != "bones"}
            new["bones"] = _calm_clip(_unmirror_clip(clip), short)
            acts["animations"][key] = new
            dirty.add(target)
            n += 1
    for target in dirty:
        target.write_text(json.dumps(docs[target], indent=1))
    print(f"bb_player_anims: {n} clipes do Blockbench ({', '.join(p.name for p in dirty)})")


if __name__ == "__main__":
    main()
    import gen_posturas
    gen_posturas.main()  # v0.13.15: descanso e guarda da espada
    import gen_impacto
    gen_impacto.main()  # v0.13.11: clipes de acerto, feitos a partir dos finais
    import gen_folego
    gen_folego.main()  # v0.13.13: recuperar o fôlego
    # 0.16.2: os golpes da foice saem menores em 1ª pessoa, para os arcos não cobrirem a mira (por último: os outros leem números)
    import build_player_foice
    import build_player_foice_lendarias  # 0.16.4: põe os arcos de 1ª pessoa das lendárias na lista da foice
    doc = json.loads(ACTS.read_text())
    build_player_foice.primeira_pessoa(doc["animations"])
    import build_player_escudo  # 0.16.7: em 1ª pessoa o corpo não mexe; quem gesticula é o escudo na mão
    build_player_escudo.primeira_pessoa(doc["animations"])
    import build_player_vapor  # 0.16.9: idem para as armas a vapor (o modelo na mão faz o gesto)
    build_player_vapor.primeira_pessoa(doc["animations"])
    import build_player_distancia  # 0.16.11: idem para os arcos (o arco fica firme; puxa e solta pelo attachable)
    build_player_distancia.primeira_pessoa(doc["animations"])
    for equipe in ("cordas", "polvora", "vapor"):  # 0.16.13: técnicas de tiro, corpo parado em 1ª (gesto no attachable)
        __import__(f"build_player_tiro_{equipe}").primeira_pessoa(doc["animations"])
    ACTS.write_text(json.dumps(doc, indent=1))
