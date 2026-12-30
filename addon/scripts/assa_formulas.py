#!/usr/bin/env python3
"""Quadro-chave com fórmula (v.is_first_person ? a : (b)) só funciona no cliente como LISTA simples. Dentro de {post, lerp_mode}, com ou sem
curva, o osso vale zero naquele trecho: na 0.16.2 a foice piscava e na 0.16.5 o corte ficava parado, só com o braço certo.
Aqui cada canal assim vira lista densa, com as duas curvas (1ª e 3ª pessoa) avaliadas em separado. Roda por último, antes do confere_clipes.
Uso: assa_formulas.py [pasta RP]"""
import json, re, sys
from pathlib import Path
import anim_lib

RP = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "RP"
PASSO = 0.03
F = re.compile(r"\s*v(?:ariable)?\.is_first_person \? \(?(-?[\d.]+)\)? : \(?(-?[\d.]+)\)?\s*")


def lado(x, i):
    """o valor de um dos lados: 1 = 1ª pessoa, 2 = 3ª pessoa"""
    m = F.fullmatch(x) if isinstance(x, str) else None
    return float(m[i]) if m else float(x)


def quadro(q, i):
    # 1ª pessoa reta entre as poses: é assim que gen_luvas.py desenha e confere_1a_pessoa.py mede; a curva passa do ponto e tapa a mira
    if isinstance(q, dict): return {k: [lado(x, i) for x in v] for k, v in q.items() if k in ("pre", "post")} | ({"lerp_mode": q["lerp_mode"]} if i == 2 and "lerp_mode" in q else {})
    return [lado(x, i) for x in q]


def tem_formula(v):
    return any(isinstance(q, dict) and any(isinstance(x, str) and "is_first_person" in x for k in ("pre", "post") for x in q.get(k, [])) for q in v.values())


def assa(v):
    a, b = ({t: quadro(q, i) for t, q in v.items()} for i in (1, 2))
    fim = max(map(float, v)); ini = min(map(float, v))
    ts = sorted({round(float(t), 3) for t in v} | {round(ini + k * PASSO, 3) for k in range(int((fim - ini) / PASSO) + 1)})
    novo = {}
    for t in ts:
        um, tres = anim_lib.eval_keyframe_track(a, t), anim_lib.eval_keyframe_track(b, t)
        novo[str(float(t))] = [f"v.is_first_person ? {round(float(x), 2)} : ({round(float(y), 2)})" for x, y in zip(um, tres)]
    return novo


if __name__ == "__main__":
    total = 0
    for f in sorted((RP / "animations").glob("*.json")):
        bruto = f.read_text()
        if "is_first_person" not in bruto: continue
        doc = json.loads(bruto); n = 0
        for an in doc.get("animations", {}).values():
            for canais in an.get("bones", {}).values():
                for canal, v in list(canais.items()):
                    if canal in ("rotation", "position", "scale") and isinstance(v, dict) and "post" not in v and "pre" not in v and tem_formula(v):
                        canais[canal] = assa(v); n += 1
        if n:
            ind = re.match(r"\{\n( +)", bruto)
            f.write_text(json.dumps(doc, indent=len(ind[1])) if ind else json.dumps(doc)); total += n
    print("canais com fórmula assados:", total)
