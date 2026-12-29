#!/usr/bin/python3
"""v0.6 — gera src/combat/blade_paths.ts: posição do cabo e da ponta da arma a cada tick (20/s) de cada golpe
e de cada postura, em (direita, cima, frente) blocos relativos aos pés do jogador. O rastro e a aura de
encantamento usam isso para seguir a lâmina de verdade. Rodar depois de gen_player_anims.py."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim_eval as ae
from lamina import CABO, FIO, PONTA, lamina_e_braco, pose_jogo
from gen_armas import ARMAS, SOBE
from gen_impacto import PARADA

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, "..", "RP/animations/fendas_player_acts.animation.json")))["animations"]


def terceira(o):
    """canais que mudam em 1ª pessoa vêm como 'v.is_first_person ? 0.0 : (x)': o caminho da arma é o da 3ª"""
    if isinstance(o, dict):
        return {k: terceira(v) for k, v in o.items()}
    if isinstance(o, list):
        return [terceira(v) for v in o]
    m = re.fullmatch(r"v\.is_first_person \? [-\d.]+ : \(?(-?[\d.]+)\)?", o) if isinstance(o, str) else None
    return float(m[1]) if m else o


A = {k: terceira(v) for k, v in A.items()}
# foice: a ponta não está no alto do cabo. Px a partir do punho (ao longo do cabo, para o lado do fio)
PONTAS_FOICE = {"colheita_estrelas": (10.6, 17.3), "ultimo_sineiro": (12.8, 14.8), "ceifa_inverno": (5.3, 12.7)}
PONTA_COMUM = (15.8, 14.8)


def medida(nome, a):
    cima, frente = PONTAS_FOICE.get(nome, PONTA_COMUM if nome.startswith("foice_") else (a["ponta"], 0))
    return {"k": round((cima - CABO) / (PONTA - CABO), 3), "sobe": SOBE, **({"frente": frente} if frente else {})}


def fio(name, anim, t, golpe):
    """nos clipes da foice, mais 3 números por quadro: 1 px para o lado do fio"""
    if not name.startswith(("fc_", "hold_fc_", "h_nevasca")):
        return []
    M, T = ae.world_tf("rightItem", pose_jogo(anim, t, golpe), {})
    f = M @ ae.FIST + T
    return [float(y - x) for x, y in zip(ae.to_rel(f), ae.to_rel(f + M @ FIO))]
out = {}
for full, anim in A.items():
    if full.startswith("animation.fendas.voo_"):
        continue  # postura de voo não é golpe: sem rastro de lâmina
    name = full.split(".")[-1]
    if name.startswith("react_") or name in ("clear", "folego"):
        continue
    L = float(anim.get("animation_length", 0.5))
    n = 1 if anim.get("loop") else int(round(L * 20)) + 1
    samples = []
    for i in range(n):
        samples.append([round(float(x), 3) for x in sum(map(list, lamina_e_braco(anim, min(L, i / 20), not anim.get("loop"))), []) + fio(name, anim, min(L, i / 20), not anim.get("loop"))])
    out[name] = samples
# v0.11.4: clipes do Blockbench (catmullrom) têm antecipação/overshoot/assentamento — amostrados a 20 Hz a fita
# virava zigue-zague (desenhava o recuo e a volta pra guarda). Para eles: só o corte principal, a 60 Hz.
import math
cut = {}
for full, anim in A.items():
    if full.startswith("animation.fendas.voo_"):
        continue  # postura de voo não é golpe: sem rastro de lâmina
    name = full.split(".")[-1]
    if name == "folego" or anim.get("loop") or '"lerp_mode"' not in json.dumps(anim.get("bones", {})):
        continue
    L = float(anim.get("animation_length", 0.5))
    n = int(round(L * 60)) + 1
    pts = [sum(map(list, lamina_e_braco(anim, min(L, i / 60))), []) + fio(name, anim, min(L, i / 60), True) for i in range(n)]
    tip = [q[3:6] for q in pts]
    vel = [[tip[i + 1][j] - tip[i][j] for j in range(3)] for i in range(n - 1)]
    sp = [math.sqrt(sum(c * c for c in v)) for v in vel]
    if not sp or max(sp) < 0.05:
        continue
    skip = min(len(sp) - 1, 6)  # 1º 0,1 s = sair da pose anterior, não é corte
    pk = max(range(skip, len(sp)), key=lambda i: sp[i])
    def ok(i, j):
        a, b = vel[i], vel[j]
        d = sum(x * y for x, y in zip(a, b)) / (sp[i] * sp[j] + 1e-9)
        return d > math.cos(math.radians(75))
    lo = pk
    while lo > skip and sp[lo - 1] >= 0.3 * sp[pk] and ok(lo - 1, lo):
        lo -= 1
    hi = pk
    while hi < len(sp) - 1 and sp[hi + 1] >= 0.3 * sp[pk] and ok(hi, hi + 1):
        hi += 1
    lo = max(0, lo - 1); hi = min(n - 1, hi + 2)
    cut[name] = {"t0": lo, "pts": [[round(x, 3) for x in pts[i]] for i in range(lo, hi + 1)]}
lens = {}
for f in ("fendas_player_acts.animation.json", "fendas_player.animation.json"):
    for full, anim in json.load(open(os.path.join(HERE, "..", "RP/animations", f)))["animations"].items():
        if not anim.get("loop"):
            lens[full.split(".")[-1]] = int(round(float(anim.get("animation_length", 0.5)) * 20))
src = "// GERADO por scripts/gen_blade_paths.py — não editar à mão\n"
src += "// [cabo(direita,cima,frente), ponta(direita,cima,frente), 1 px subindo pelo braço] por tick\n"
src += "export const BLADE: Record<string, number[][]> = " + json.dumps(out, separators=(",", ":")) + ";\n"
src += "export const ANIM_TICKS: Record<string, number> = " + json.dumps(lens, separators=(",", ":")) + ";\n"
src += "// ticks parado no impacto (gen_impacto.py)\nexport const PARADA: Record<string, number> = " + json.dumps(PARADA, separators=(",", ":")) + ";\n"
src += "// armas com modelo próprio: k = comprimento da lâmina em relação à padrão, sobe = px do fim do braço ao meio da mão,\n// frente = quanto a ponta curva sai para o lado do fio (foices)\nexport const MEDIDA: Record<string, { k: number; sobe: number; frente?: number }> = " + json.dumps({a["item"]: medida(n, a) for n, a in ARMAS.items() if not a.get("foco")}) + ";\n"
src += "// corte principal dos clipes do Blockbench: t0 em 1/60 s, pts a 60 Hz\n"
src += "export const CUT: Record<string, { t0: number; pts: number[][] }> = " + json.dumps(cut, separators=(",", ":")) + ";\n"
open(os.path.join(HERE, "..", "src/combat/blade_paths.ts"), "w").write(src)
print("blade paths:", len(out), "cortes:", {k: (v["t0"], len(v["pts"])) for k, v in cut.items()})
