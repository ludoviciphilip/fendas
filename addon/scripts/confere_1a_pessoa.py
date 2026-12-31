#!/usr/bin/python3
"""Prova, sem o jogo, que toda arma, catalisador e luva tem parte visível em 1ª pessoa.
confere_1a_pessoa.py [RP] [--folha saida.png nomes,...]

Monta a cena como o jogo: braço direito na pose de animation.player.first_person.empty_hand, câmera em +z (a mesma de
ver_primeira.py), giros do arquivo em rm(-x, y, -z). Osso do attachable com o MESMO nome de um osso do jogador não usa o pai nem a
animação do attachable: segue o do jogador (por isso o prefixo `luva1` nas luvas). Sai com código 1 se algo falhar."""
import json, math, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_geo import rot_matrix as rm

CAM, FOCO = np.array([-1.054, 22.617, -2.584]), .803
BRACO_ROT, BRACO_POS = (95, -45, 115), (13.5, -10, 12)
W, H = 480, 270
MINIMO = .004          # fração da tela que precisa ter pixel do item
# esqueleto do humanoid.custom do jogo (o resto vem das geometrias do player.entity.json)
VANILLA = {"root": (None, [0, 0, 0]), "waist": ("root", [0, 12, 0]), "body": ("waist", [0, 24, 0]), "head": ("body", [0, 24, 0]),
           "rightarm": ("body", [-5, 22, 0]), "leftarm": ("body", [5, 22, 0]), "rightitem": ("rightarm", [-6, 15, 1]),
           "leftitem": ("leftarm", [6, 15, 1]), "rightleg": ("root", [-1.9, 12, 0]), "leftleg": ("root", [1.9, 12, 0])}
R = lambda r: rm(-r[0], r[1], -r[2])


def ternario(s):
    """`a ? b : c` do Molang -> expressão do Python, inclusive aninhado e dentro de parênteses"""
    r, i = "", 0
    while i < len(s):                      # primeiro o que está entre parênteses
        if s[i] == "(":
            n, j = 1, i + 1
            while n: n += {"(": 1, ")": -1}.get(s[j], 0); j += 1
            r += "(" + ", ".join(ternario(x) for x in separa(s[i + 1:j - 1], ",")) + ")"; i = j
        else: r += s[i]; i += 1
    corte = separa(r, "?", 1)
    if len(corte) == 1: return r
    resto, n, f = corte[1], 0, 0
    for k, ch in enumerate(resto):
        if ch in "()": f += 1 if ch == "(" else -1
        elif f == 0 and ch == "?": n += 1
        elif f == 0 and ch == ":":
            if n == 0: return f"(({ternario(resto[:k])}) if ({corte[0]}) else ({ternario(resto[k + 1:])}))"
            n -= 1
    raise ValueError(s)


def separa(s, sinal, vezes=99):
    """corta em `sinal` só fora de parênteses"""
    out, f, a = [], 0, 0
    for k, ch in enumerate(s):
        if ch in "()": f += 1 if ch == "(" else -1
        elif ch == sinal and f == 0 and len(out) < vezes: out.append(s[a:k]); a = k + 1
    return out + [s[a:]]


def molang(e, v):
    """valor de um canal; só o que os attachables e os clipes do projeto usam. O que não se conhece vale 0"""
    if isinstance(e, (int, float)): return float(e)
    s = str(e).strip().rstrip(";")
    s = re.sub(r"(\w+\.\w+) \?\? ([-\d.]+)", lambda m: str(v.get(m[1], float(m[2]))), s)
    s = ternario(s).strip()
    s = s.replace("&&", " and ").replace("||", " or ")
    s = re.sub(r"!(?!=)", " not ", s)
    s = re.sub(r"(?<![\w.])(v|c|q)\.", lambda m: {"v": "variable.", "c": "context.", "q": "query."}[m[1]], s)
    s = re.sub(r"\b(variable|context|query)\.(\w+)", lambda m: repr(v.get(f"{m[1]}.{m[2]}", 0.0)), s)
    try: return float(eval(s, {"math": type("M", (), {"sin": staticmethod(lambda x: math.sin(math.radians(x))), "cos": staticmethod(lambda x: math.cos(math.radians(x))),
                                                     "abs": abs, "min": min, "max": max, "clamp": staticmethod(lambda x, a, b: max(a, min(b, x))),
                                                     "pow": staticmethod(math.pow), "floor": staticmethod(math.floor), "ceil": staticmethod(math.ceil),
                                                     "sqrt": staticmethod(math.sqrt), "mod": staticmethod(math.fmod)})}))
    except Exception: return 0.0


def canal(c, t, v, padrao):
    if c is None: return np.array(padrao, float)
    if isinstance(c, dict):
        ks = sorted((float(k), x) for k, x in c.items())
        val = lambda x, lado: canal(x.get(lado, x.get("post", x.get("pre"))) if isinstance(x, dict) else x, t, v, padrao)
        if t <= ks[0][0]: return val(ks[0][1], "pre")
        for (a, x), (b, y) in zip(ks, ks[1:]):
            if t <= b: f = (t - a) / (b - a); return val(x, "post") * (1 - f) + val(y, "pre") * f
        return val(ks[-1][1], "post")
    if not isinstance(c, list): c = [c] * 3
    return np.array([molang(x, v) for x in c])


class Jogo:
    def __init__(self, rp):
        self.rp = Path(rp)
        self.geos, self.anims = {}, {}
        for f in (self.rp / "models").rglob("*.json"):
            for g in json.loads(f.read_text()).get("minecraft:geometry", []): self.geos[g["description"]["identifier"]] = g
        for f in (self.rp / "animations").glob("*.json"): self.anims.update(json.loads(f.read_text()).get("animations", {}))
        d = json.loads((self.rp / "entity/player.entity.json").read_text())["minecraft:client_entity"]["description"]
        self.esqueleto = dict(VANILLA)
        for i in d["geometry"].values():
            for b in self.geos.get(i, {}).get("bones", []):
                self.esqueleto.setdefault(b["name"].lower(), ((b.get("parent") or "").lower() or None, b.get("pivot", [0, 0, 0])))

    def attachables(self):
        """armas, catalisadores, varinhas e luvas (o que se segura na mão); armadura fica de fora"""
        for f in sorted((self.rp / "attachables").rglob("*.json")):
            d = json.loads(f.read_text())["minecraft:attachable"]["description"]
            g = self.geos.get(d.get("geometry", {}).get("default"))
            if g and any(b["name"].lower() in ("rightitem", "leftitem") for b in g["bones"]): yield f.stem, d

    def cena(self, d, clipe=None, t=0.0, punho=0.0, so=None, extra=None, comeco="", escala=1.0):
        """polígonos (profundidade, pontos na tela, cor) do item na mão principal; `clipe` = golpe do jogador no instante t"""
        v = {"context.is_first_person": 1.0, "context.item_slot": "main_hand", "variable.is_first_person": 1.0,
             "variable.fendas_punho": punho, "variable.attack_time": 0.0, **(extra or {})}
        g = self.geos[d["geometry"]["default"]]
        tex = np.asarray(Image.open(self.rp / (d["textures"]["default"] + ".png")).convert("RGBA")).astype(float)
        esc = (tex.shape[1] / g["description"]["texture_width"], tex.shape[0] / g["description"]["texture_height"])
        acts = self.anims[f"animation.fendas.{clipe}"]["bones"] if clipe else {}
        acts = {k.lower(): x for k, x in acts.items()}
        meus = {}
        for a in d.get("scripts", {}).get("animate", []):
            nome, cond = (a, "1.0") if isinstance(a, str) else next(iter(a.items()))
            peso = molang(cond, v)
            if not peso: continue
            for k, x in self.anims.get(d["animations"][nome], {}).get("bones", {}).items(): meus.setdefault(k.lower(), []).append(x)
        ossos = {b["name"].lower(): b for b in g["bones"]}
        cache = {}

        def local(piv, rot, pos, esc_):
            M = R(rot) * esc_
            return M, piv - M @ piv + pos

        def junta(p, l): return p[0] @ l[0], p[0] @ l[1] + p[1]

        def do_jogador(n):
            pai, piv = self.esqueleto[n]
            base_r, base_p = {"rightarm": (BRACO_ROT, BRACO_POS), "rightitem": ((0, 0, 0), (0, 0, -1))}.get(n, ((0, 0, 0), (0, 0, 0)))
            c = acts.get(n, {})
            e = canal(c.get("scale"), t, v, (1, 1, 1))
            l = local(np.array(piv, float), np.array(base_r) + canal(c.get("rotation"), t, v, (0, 0, 0)),
                      np.array(base_p) + canal(c.get("position"), t, v, (0, 0, 0)), e)
            return junta(mundo(pai), l) if pai else l

        def mundo(n):
            if n in cache: return cache[n]
            if n in self.esqueleto: cache[n] = do_jogador(n); return cache[n]
            b = ossos[n]
            rot, pos, e = np.array(b.get("rotation", [0, 0, 0]), float), np.zeros(3), np.ones(3)
            for a in meus.get(n, []):
                rot = rot + canal(a.get("rotation"), t, v, (0, 0, 0)); pos = pos + canal(a.get("position"), t, v, (0, 0, 0)); e = e * canal(a.get("scale"), t, v, (1, 1, 1))
            l = local(np.array(b.get("pivot", [0, 0, 0]), float), rot, pos, e)
            cache[n] = junta(mundo(b["parent"].lower()), l) if b.get("parent") else l
            return cache[n]

        polys = []
        for n, b in ossos.items():
            if (so and not n.endswith(so)) or not n.startswith(comeco): continue
            for c in b.get("cubes", []):
                M, T = mundo(n)
                o, s, inf = np.array(c["origin"], float), np.array(c["size"], float), c.get("inflate", 0)
                o, s = o - inf, s + 2 * inf
                p = np.array([[o[0] + s[0] * i, o[1] + s[1] * j, o[2] + s[2] * k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
                if c.get("rotation"): p = (p - c["pivot"]) @ R(c["rotation"]).T + c["pivot"]
                w = (p @ M.T + T) * escala - CAM
                if w[:, 2].min() < 1: continue
                xy = np.column_stack([W / 2 + FOCO * H * w[:, 0] / w[:, 2], H / 2 - FOCO * H * w[:, 1] / w[:, 2]])
                uvs = c.get("uv", {})
                if not isinstance(uvs, dict):
                    x, y = uvs; uvs = {f: {"uv": [x, y], "uv_size": [2, 2]} for f in ("west", "east", "down", "up", "north", "south")}
                for f, q, luz in (("west", (0, 1, 3, 2), .9), ("east", (4, 5, 7, 6), .9), ("down", (0, 1, 5, 4), .6), ("up", (2, 3, 7, 6), 1.1),
                                  ("north", (0, 2, 6, 4), .75), ("south", (1, 3, 7, 5), .75)):
                    if f not in uvs: continue
                    u = uvs[f]; x0, y0 = u["uv"]; x1, y1 = x0 + u["uv_size"][0], y0 + u["uv_size"][1]
                    x0, x1, y0, y1 = x0 * esc[0], x1 * esc[0], y0 * esc[1], y1 * esc[1]
                    r = tex[int(min(y0, y1)):max(int(max(y0, y1)), int(min(y0, y1)) + 1), int(min(x0, x1)):max(int(max(x0, x1)), int(min(x0, x1)) + 1)].reshape(-1, 4)
                    r = r[r[:, 3] > 0]
                    if len(r): polys.append((w[list(q), 2].mean(), [tuple(xy[i]) for i in q], tuple(int(min(255, z * luz)) for z in r[:, :3].mean(0))))
        return sorted(polys, key=lambda p: -p[0])


def quadro(polys, titulo=""):
    im = Image.new("RGB", (W, H), (176, 190, 232)); d = ImageDraw.Draw(im)
    for _, p, c in polys: d.polygon(p, fill=c)
    d.line((W / 2 - 6, H / 2, W / 2 + 6, H / 2), fill=(120, 90, 0)); d.line((W / 2, H / 2 - 6, W / 2, H / 2 + 6), fill=(120, 90, 0))
    d.text((5, 4), titulo, fill=(0, 0, 0))
    return im


def cobertura(polys):
    """(fração da tela coberta, a mira está tapada?)"""
    m = Image.new("1", (W, H)); d = ImageDraw.Draw(m)
    for _, p, _ in polys: d.polygon(p, fill=1)
    a = np.asarray(m)
    return float(a.mean()), bool(a[H // 2 - 8:H // 2 + 9, W // 2 - 8:W // 2 + 9].any())


def confere(jogo):
    falhas, n = [], 0
    for nome, d in jogo.attachables():
        n += 1
        luva = nome.startswith("luvas_")
        presos = sorted({b["name"] for b in jogo.geos[d["geometry"]["default"]]["bones"] if b.get("cubes") and b["name"].lower() in jogo.esqueleto})
        if presos: falhas.append(f"{nome}: caixas em osso com nome de osso do jogador (segue o jogador e some em 1ª pessoa): {', '.join(presos)}")
        try:
            partes = [("direita", jogo.cena(d, so="_r")), ("esquerda", jogo.cena(d, so="_l"))] if luva else [("", jogo.cena(d))]
        except (KeyError, FileNotFoundError) as e:
            falhas.append(f"{nome}: não deu para montar ({e!r})"); continue
        for lado, p in partes:
            area, mira = cobertura(p)
            if area < MINIMO: falhas.append(f"{nome} {lado}: {100 * area:.2f}% da tela em 1ª pessoa")
            if luva and mira: falhas.append(f"{nome} {lado}: tapa a mira parada")
        if luva:  # o soco não pode tirar as mãos da tela nem tapar a mira
            for k, clipe in jogo.anims.items():
                m = re.fullmatch(r"animation\.fendas\.((?:hold_)?gl_\w+|arte_(?:rajada|uppercut|tremor|agarra|ossos))", k)
                if not m or nome != "luvas_ferro": continue
                L = float(clipe["animation_length"])
                for i in range(int(L * 20) + 1):
                    for lado, so in (("direita", "_r"), ("esquerda", "_l")):
                        area, mira = cobertura(jogo.cena(d, m[1], i / 20, 1.0, so))
                        if area < MINIMO or mira: falhas.append(f"{nome} {lado} em {m[1]} tick {i}: {'tapa a mira' if mira else f'{100 * area:.2f}% da tela'}")
    return n, falhas


if __name__ == "__main__":
    a = sys.argv[1:]
    jogo = Jogo(a[0] if a and not a[0].startswith("--") else Path(__file__).resolve().parent.parent / "RP")
    if "--folha" in a:
        i = a.index("--folha"); saida, nomes = a[i + 1], a[i + 2].split(",")
        D = dict(jogo.attachables()); S = Image.new("RGB", (3 * (W + 4), (len(nomes) + 2) // 3 * (H + 4)))
        for k, n in enumerate(nomes): S.paste(quadro(jogo.cena(D[n]), f"{n} {100 * cobertura(jogo.cena(D[n]))[0]:.1f}%"), (k % 3 * (W + 4), k // 3 * (H + 4)))
        S.save(saida); sys.exit()
    n, falhas = confere(jogo)
    for f in falhas: print("FALHA", f)
    print(f"1ª pessoa: {n} itens de mão, {len(falhas)} falhas")
    sys.exit(1 if falhas else 0)
