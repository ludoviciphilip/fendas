#!/usr/bin/python3
"""Gera src/world/laminas.ts: caminho da lâmina dos inimigos (art/blockbench/<id>.lamina.json, escrito pelo builder do modelo).
Cada ponto: [tick, meio(direita, cima, frente), ponta(direita, cima, frente)], já em arco (não em corda) entre os quadros."""
import json, math
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent.parent
PLANO = {("capitao_bandido", "2"): (0, 2, 0.0), ("capitao_bandido", "4"): (1, 2, 1.5)}  # eixos do arco e altura do centro
N = 4


def arco(a, b, k, i, j, c):
    """interpola em volta do centro no plano (i, j) e em linha no eixo que sobra"""
    p = [a[q] + (b[q] - a[q]) * k for q in range(3)]
    ci = c if i == 1 else 0.0
    ra, rb = math.hypot(a[i] - ci, a[j]), math.hypot(b[i] - ci, b[j])
    ta, tb = math.atan2(a[j], a[i] - ci), math.atan2(b[j], b[i] - ci)
    d = (tb - ta + math.pi) % (2 * math.pi) - math.pi
    r, t = ra + (rb - ra) * k, ta + d * k
    p[i], p[j] = ci + r * math.cos(t), r * math.sin(t)
    return p


out = {}
for f in sorted((REPO / "art/blockbench").glob("*.lamina.json")):
    nome = f.name.split(".")[0]
    out[nome] = {}
    for acao, fr in json.loads(f.read_text()).items():
        i, j, c = PLANO[(nome, acao)]
        pts = []
        for A, B in zip(fr, fr[1:]):
            if math.dist(A[4:7], B[4:7]) < .25: continue  # lâmina parada não risca
            for q in range(1, N + 1):
                k = q / N
                pts.append([int((A[0] + (B[0] - A[0]) * k) * 20)] + [round(v, 3) for s in (1, 4) for v in arco(A[s:s + 3], B[s:s + 3], k, i, j, c)])
        out[nome][acao] = pts
(REPO / "addon/src/world/laminas.ts").write_text("// GERADO por scripts/gen_laminas.py: não editar à mão\n/** inimigo -> ação do golpe -> [tick, meio xyz, ponta xyz] (x direita, y cima, z frente; blocos) */\n"
    "export const LAMINAS: Record<string, Record<number, number[][]>> = " + json.dumps(out) + ";\n")
print({k: {a: len(p) for a, p in v.items()} for k, v in out.items()})
