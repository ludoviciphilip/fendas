"""Quais inimigos têm clipe de ação com a pose inteira, somada pelo jogo por cima do idle (dobra)? Lê o pacote pronto."""
import glob, json, re, sys
from pathlib import Path
RP = Path(sys.argv[1]); A = {}
for f in RP.glob("animations/**/*.json"):
    try: A.update(json.loads(re.sub(r"^\s*//.*$", "", f.read_text(), flags=re.M)).get("animations", {}))
    except Exception as e: print("não li", f.name, e)
def num(v):
    try: return float(v)
    except Exception: return None
def primeiro(c, fim=False):
    """rotação do 1º (ou último) quadro de um canal, ou None se for fórmula"""
    if c is None: return (0, 0, 0)
    if isinstance(c, dict):
        ks = [k for k in c if num(k) is not None]
        if not ks: return None
        c = c[(max if fim else min)(ks, key=float)]
        if isinstance(c, dict): c = c.get("post", c.get("pre"))
    if not isinstance(c, list): c = [c] * 3
    if any(isinstance(x, dict) for x in c): c = c[0].get("vector") if isinstance(c[0], dict) else None
    v = [num(x) for x in c] if c else None
    return None if not v or None in v else tuple(v)
def dif(a, b): return max(abs((x - y + 180) % 360 - 180) for x, y in zip(a, b))
R = []
for f in sorted(glob.glob(str(RP / "entity/*.json"))):
    try: d = json.loads(Path(f).read_text())["minecraft:client_entity"]["description"]
    except Exception: continue
    an, sc = d.get("animations", {}), json.dumps(d.get("scripts", {}).get("animate", []))
    if "idle" not in an or "acao" not in sc or an["idle"] not in A: continue
    if re.search(r'"idle":\s*"[^"]*acao', sc): continue  # o idle já sai de cena na ação
    idle = {b: primeiro(c.get("rotation")) for b, c in A[an["idle"]].get("bones", {}).items()}
    pior = (0, "", "")
    for n, i in an.items():
        if not re.search(r"windup|attack|guard|special|recovery|hit|death", n) or i not in A: continue
        for b, c in A[i].get("bones", {}).items():
            base, v = idle.get(b), primeiro(c.get("rotation"))
            if not base or not v: continue
            g = dif(base, (0, 0, 0))
            # começa o preparo já com o ângulo do idle: a pose parada entra duas vezes
            if g >= 6 and dif(base, v) < 1.5 and re.search(r"windup|guard_in|hit|death", n) and g > pior[0]: pior = (round(g), n, b)
    R.append((pior[0], Path(f).name.split(".")[0], pior[1], pior[2]))
R.sort(reverse=True)
print(len(R), "inimigos com idle somado à ação"); print("dobram a pose parada:")
for g, n, c, b in R:
    if g: print(f"  {n}: até {g} graus a mais em {b} ({c})")
print("sem dobra:", ", ".join(n for g, n, *_ in R if not g))
