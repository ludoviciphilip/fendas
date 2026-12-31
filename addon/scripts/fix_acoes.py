#!/usr/bin/python3
"""Roda depois do bb_import.py. 1) golpes seguram a última pose (o controlador troca pelo valor de fendas:acao);
2) FALHA o build se um controlador usa animação que a entidade não declara (o jogo só ignora, sem erro no log)."""
import json, sys
from pathlib import Path

RP = Path(__file__).resolve().parent.parent / "RP"
load = lambda f: json.loads(f.read_text())
ctr, arq = {}, {}
for f in (RP / "animation_controllers").glob("*.json"):
    ctr.update(load(f)["animation_controllers"])
clipes = {}
for f in (RP / "animations").glob("*.json"):
    for k in load(f)["animations"]: clipes[k] = f
erros, segura = [], {}
for f in sorted((RP / "entity").glob("*.json")):
    d = load(f)["minecraft:client_entity"]["description"]; an = d.get("animations", {})
    for a in d.get("scripts", {}).get("animate", []):
        for k in a if isinstance(a, dict) else [a]:
            if k not in an: erros.append(f"{f.name}: animate usa {k}, não declarado")
    for apelido, c in an.items():
        if c.endswith(".recovery_curta"): continue  # feito mais abaixo, a partir do recovery
        if c not in ctr: 
            if d["identifier"].startswith("fendas:") and c.startswith("animation.fendas.") and c not in clipes: erros.append(f"{f.name}: clipe {c} não existe")
            continue
        for st in ctr[c]["states"].values():
            for q in st.get("animations", []):
                k = q if isinstance(q, str) else next(iter(q))
                if k not in an: erros.append(f"{f.name}: {c} usa {k}, não declarado")
                elif c.endswith(".acao") and an[k] in clipes: segura.setdefault(clipes[an[k]], set()).add(an[k])
def vet(k):
    """ângulos de uma chave: [x,y,z] ou {"post": [...], "lerp_mode": ...}; None se for molang ou outra forma"""
    v = k.get("post") if isinstance(k, dict) and "pre" not in k else k
    try: return [float(q) for q in v] if isinstance(v, list) else None
    except (TypeError, ValueError): return None


def poe(rot, t, v):
    v = [round(q, 3) for q in v]
    if isinstance(rot[t], dict): rot[t]["post"] = v
    else: rot[t] = v


def encadeia(anims):
    """preparo -> golpe -> volta: reescreve os ângulos de cada clipe na forma mais próxima da última pose do anterior.
    O jogo mistura Euler número a número; duas formas da mesma pose nas pontas fazem o membro piscar na troca."""
    por = {k.rsplit(".", 1)[-1]: v for k, v in anims.items()}
    mud = 0
    for nome in [n for n in por if n.startswith(("attack", "cast"))]:
        suf = nome.split("_", 1)[1] if "_" in nome else ""
        fila = [por.get("windup" + ("_" + suf if suf else "")), por[nome], por.get("recovery" + ("_" + suf if suf else ""))]
        ult = {}
        for clip in filter(None, fila):
            for osso, ch in clip.get("bones", {}).items():
                rot = ch.get("rotation")
                if not isinstance(rot, dict): continue
                for t in sorted(rot, key=float):
                    v = vet(rot[t])
                    if v is None: break
                    if osso in ult:
                        a = ult[osso]
                        op = [[b + 360 * round((r - b) / 360) for b, r in zip(c, a)] for c in (v, [v[0] + 180, 180 - v[1], v[2] + 180])]
                        n = min(op, key=lambda c: (round(sum(abs(p - q) for p, q in zip(c, a)), 2), c is not op[0]))
                        if max(abs(p - q) for p, q in zip(n, v)) > .01:
                            poe(rot, t, n); mud += 1
                        v = n
                    ult[osso] = v
        # a volta tem de terminar perto de zero, a forma da pose parada: troca de forma num quadro só (pre/post), sem interpolar
        for osso, ch in (fila[2] or {}).get("bones", {}).items():
            rot = ch.get("rotation")
            if not isinstance(rot, dict) or any(vet(v) is None for v in rot.values()): continue
            ts = sorted(rot, key=float); alvo, novo = [0, 0, 0], {}
            for t in reversed(ts):
                v = vet(rot[t])
                op = [[b + 360 * round((r - b) / 360) for b, r in zip(c, alvo)] for c in (v, [v[0] + 180, 180 - v[1], v[2] + 180])]
                alvo = novo[t] = min(op, key=lambda c: sum(abs(p - q) for p, q in zip(c, alvo)))
            if max(abs(p - float(q)) for p, q in zip(novo[ts[-1]], vet(rot[ts[-1]]))) < 1: continue
            corte = next((t for t in ts if float(t) >= .12), ts[-1])
            for t in ts:
                rot[t] = [round(q, 3) for q in (novo[t] if float(t) > float(corte) else vet(rot[t]))]  # linear: curva não pode cruzar a troca
            rot[corte] = {"pre": rot[corte], "post": [round(q, 3) for q in novo[corte]]}; mud += 1
    return mud


# 0.16.11: nestes, o clipe de ação é só a DIFERENÇA para o idle (que o jogo soma por baixo). Trocar a forma do Euler
# de uma diferença muda a pose; quem encadeia é o construtor (sobre_parado em build_dis_familias_a.py; nos quatro da
# 0.16.12, em build_dis_desbotados.py, onde a pose inteira já sai encadeada).
ADITIVOS = {"desbotado_manto", "carcereiro_besteiro",
            "desbotado_lanceiro", "oco_rastejante", "carcereiro_diretor", "carcereiro_escudo"}
for f, ids in segura.items():
    d = load(f)
    n = 0 if f.name.split(".")[0] in ADITIVOS else encadeia(d["animations"])
    if n: print("ângulos encadeados:", f.stem, n)
    for i in ids:
        # a corrida no jogo é mais rápida que a passada do clipe (~9,5 blocos/s): acelera o galope para as patas não deslizarem
        if i.endswith(".charge"): d["animations"][i]["anim_time_update"] = "query.anim_time + query.delta_time * 1.15"
        if i.endswith(".guard"): d["animations"][i]["loop"] = True  # a guarda é laço: não segura a última pose
        if d["animations"][i].get("loop") is not True: d["animations"][i]["loop"] = "hold_on_last_frame"
    f.write_text(json.dumps(d, indent=1))
# golem da Rainha: o script o leva a 3 blocos/s (0,3 a cada 2 ticks) e a passada desenhada anda 1,46; o passo toca mais
# depressa para o pé não deslizar (a velocidade no jogo não muda)
golem = RP / "animations" / "golem_lua.animation.json"
if golem.exists():
    d = load(golem)
    d["animations"]["animation.fendas.golem_lua.move"]["anim_time_update"] = "query.anim_time + query.delta_time * 2.05"
    golem.write_text(json.dumps(d, indent=2))
# famílias (0.16.10): o passo acompanha a velocidade real do corpo, para o pé não deslizar.
# Valor: velocidade natural do clipe `move` de cada modelo, em blocos/s. Falta medir a maré.
PASSO = {
    "desbotado_manto": 1.25,
    "quebra_jura_casulo": 1.13,
    "carcereiro_besteiro": 1.31,
    "sem_volta_abutre": 1.27,
    "oco_catapulta": 0.93,
    "procissao_andarilho": 2.43,
    "procissao_lanterneiro": 1.13,
    "procissao_carregador": 0.86,
    "procissao_guia": 1.20,
    "mare_marujo": 2.53,
    "mare_arpoador": 1.25,
    "mare_casco": 0.95,
    "mare_capitao": 1.13,
    # 0.16.15: os que deslizavam (medidos pela sola; pernas e ciclo ajustados em art/blockbench/passos_1615.py)
    "alcateia_sombra": 2.31, "bandido_arqueiro": 1.69, "bandido_raso": 1.63, "capitao_bandido": 1.94, "cultista_iniciado": 1.16,
    "fanatico_adaga": 1.98, "oco_colosso": 1.01, "carcereiro_corrente": 2.07, "carcereiro_diretor": 1.89, "carcereiro_escudo": 1.55,
    "desbotado_lamina": 2.6, "desbotado_lanceiro": 1.93, "oco_sentinela": 1.37, "quebra_jura_trapaceiro": 3.06,
    "sem_volta_chifrudo": 1.39, "sem_volta_espreitador": 2.65, "sem_volta_fera": 2.02,
    "atirador_quartzo": 1.36, "escavador_automato": 1.26, "guardia_favo": 0.77, "sentinela_marmore": 1.08, "matriarca_ninho": 1.54,
}
PASSO_MAX = 2.2  # vezes o passo desenhado: acima disso a perna gira depressa demais (o pé desliza um pouco)
for i, natural in PASSO.items():
    f = RP / "animations" / f"{i}.animation.json"
    if not f.exists(): continue  # modelo ainda não importado
    d = load(f)
    d["animations"][f"animation.fendas.{i}.move"]["anim_time_update"] = f"query.anim_time + query.delta_time * math.min(query.ground_speed / {natural}, {PASSO_MAX})"
    f.write_text(json.dumps(d, indent=1))
# 0.16.15: o segundo golpe dos dissidentes segura a volta por 70% do tempo (world/enemies.ts) e o clipe inteiro era
# cortado no meio do gesto. Quem não cabe ganha uma volta própria, o mesmo desenho comprimido no tempo do estado, tocada
# só quando a volta vem do segundo golpe (ac_10). O tempo do estado não muda.
import re
dados = (RP.parent / "src" / "world" / "dissidentes_dados.ts").read_text()
for i in sorted(p_.name.split(".")[0] for p_ in (RP / "animation_controllers").glob("*.ac.json")):
    m_ = re.search(r'"?\b%s"?\s*:\s*\{' % i, dados)
    if not m_: continue
    bloco = dados[m_.end():]
    fim, n = 0, 1
    while n and fim < len(bloco):
        n += {"{": 1, "}": -1}.get(bloco[fim], 0); fim += 1
    bloco = bloco[:fim]
    if not re.search(r'"?segundo"?\s*:\s*\{', bloco): continue
    plano = bloco
    while True:  # só o "recovery" do nível de cima
        menor = re.sub(r"\{[^{}]*\}", "null", plano[:-1]) + plano[-1]
        if menor == plano: break
        plano = menor
    estado = round(float(re.search(r'"?recovery"?\s*:\s*([\d.]+)', plano)[1]) * 0.7 * 20) / 20
    f, fc, fe = RP / "animations" / f"{i}.animation.json", RP / "animation_controllers" / f"{i}.ac.json", RP / "entity" / f"{i}.entity.json"
    if not f.exists(): continue
    d = load(f); clipe = d["animations"].get(f"animation.fendas.{i}.recovery")
    if not clipe or clipe.get("animation_length", 0) <= estado + .026: continue
    k = estado / clipe["animation_length"]
    curta = json.loads(json.dumps(clipe)); curta["animation_length"] = round(estado, 4)
    for chs in curta["bones"].values():
        for ch, tr in chs.items():
            if isinstance(tr, dict) and not {"pre", "post"} & set(tr):
                chs[ch] = {str(round(float(t) * k, 4)): v for t, v in tr.items()}
    d["animations"][f"animation.fendas.{i}.recovery_curta"] = curta
    f.write_text(json.dumps(d, indent=1))
    e = load(fe); e["minecraft:client_entity"]["description"]["animations"]["recovery_curta"] = f"animation.fendas.{i}.recovery_curta"
    fe.write_text(json.dumps(e, indent=2))
    c = load(fc); sts = next(iter(c["animation_controllers"].values()))["states"]
    if "ac_10" in sts and "ac_3" in sts:
        sts["ac_3_curta"] = dict(json.loads(json.dumps(sts["ac_3"])), animations=["recovery_curta"])
        sts["ac_10"]["transitions"] = [{"ac_3_curta" if d_ == "ac_3" else d_: q for d_, q in t.items()} for t in sts["ac_10"]["transitions"]]
        fc.write_text(json.dumps(c, indent=2))
        print("volta curta:", i, round(estado * 20), "ticks")
if erros: sys.exit("ANIMAÇÕES QUEBRADAS:\n" + "\n".join(erros))
print("ações ok:", sum(map(len, segura.values())), "clipes")
