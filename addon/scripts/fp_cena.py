#!/usr/bin/python3
"""Primeira pessoa em movimento, avaliando o PACOTE gerado: attachable (initialize/pre_animation/animações) e, por cima do braço,
o clipe de corpo que o jogo soma. Base para scripts/ver_primeira.py. Câmera e desvio são os mesmos de ver_primeira."""
import json, math, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

# ---------------------------------------------------------------- molang
TOK = re.compile(r"\s*(->|&&|\|\||==|!=|<=|>=|\?\?|[-+*/<>?:(),;=!]|\d+\.?\d*|\.\d+|'[^']*'|[A-Za-z_][A-Za-z0-9_.]*)")


def _toks(s):
    out, i = [], 0
    s = s.strip()
    while i < len(s):
        m = TOK.match(s, i)
        if not m: raise ValueError((s, i))
        out.append(m[1]); i = m.end()
    return out


class _P:
    def __init__(self, t): self.t, self.i = t, 0
    def ve(self): return self.t[self.i] if self.i < len(self.t) else None
    def come(self, x=None):
        v = self.ve()
        assert x is None or v == x, (x, v, self.t)
        self.i += 1
        return v

    def expr(self):
        c = self.coalesce()
        if self.ve() == "?":
            self.come()
            a = self.expr()
            b = (lambda e: 0.0)
            if self.ve() == ":":
                self.come(); b = self.expr()
            return lambda e, c=c, a=a, b=b: a(e) if c(e) else b(e)
        return c

    def coalesce(self):
        a = self.binario(0)
        if self.ve() == "??":
            self.come(); b = self.coalesce()
            def f(e, a=a, b=b):
                try: return a(e)
                except KeyError: return b(e)
            return f
        return a

    NIVEIS = [("||",), ("&&",), ("==", "!="), ("<", ">", "<=", ">="), ("+", "-"), ("*", "/")]
    OPS = {"||": lambda x, y: float(bool(x or y)), "&&": lambda x, y: float(bool(x and y)), "==": lambda x, y: float(x == y), "!=": lambda x, y: float(x != y),
           "<": lambda x, y: float(x < y), ">": lambda x, y: float(x > y), "<=": lambda x, y: float(x <= y), ">=": lambda x, y: float(x >= y),
           "+": lambda x, y: x + y, "-": lambda x, y: x - y, "*": lambda x, y: x * y, "/": lambda x, y: x / y if y else 0.0}

    def binario(self, n):
        if n == len(self.NIVEIS): return self.unario()
        a = self.binario(n + 1)
        while self.ve() in self.NIVEIS[n]:
            op = self.OPS[self.come()]; b = self.binario(n + 1)
            a = (lambda a, b, op: lambda e: op(a(e), b(e)))(a, b, op)
        return a

    def unario(self):
        t = self.come()
        if t == "-":
            a = self.unario(); return lambda e: -a(e)
        if t == "!":
            a = self.unario(); return lambda e: float(not a(e))
        if t == "(":
            a = self.expr(); self.come(")"); return a
        if t[0].isdigit() or t[0] == ".":
            v = float(t); return lambda e: v
        if t[0] == "'":
            return lambda e: t[1:-1]
        nome = t.replace("variable.", "v.").replace("query.", "q.").replace("context.", "c.").replace("Math.", "math.")
        if nome == "c.owning_entity":
            self.come("->"); return self.unario()
        args = []
        if self.ve() == "(":
            self.come()
            while self.ve() != ")":
                args.append(self.expr())
                if self.ve() == ",": self.come()
            self.come(")")
        if nome.startswith("math."):
            f = MATH[nome[5:]]
            return lambda e: f(*[a(e) for a in args])
        if nome == "q.property":
            return lambda e: e["p." + args[0](e)]
        return lambda e: e[nome]


MATH = {"sin": lambda x: math.sin(math.radians(x)), "cos": lambda x: math.cos(math.radians(x)), "abs": abs, "min": min, "max": max,
        "clamp": lambda v, a, b: max(a, min(b, v)), "mod": lambda a, b: math.fmod(a, b), "lerp": lambda a, b, t: a + (b - a) * t,
        "floor": math.floor, "round": lambda x: float(round(x)), "sqrt": math.sqrt, "pow": pow, "exp": math.exp}
_cache = {}


def molang(s, e):
    if isinstance(s, (int, float)): return float(s)
    f = _cache.get(s)
    if f is None:
        p = _P(_toks(s.strip().rstrip(";")))
        f = _cache[s] = p.expr()
    return f(e)


def roda(s, e):
    """uma instrução `alvo = expr;`"""
    alvo, ex = s.split("=", 1)
    e[alvo.strip().replace("variable.", "v.")] = molang(ex, e)


# ---------------------------------------------------------------- pacote
class Pacote:
    def __init__(self, rp):
        self.rp = Path(rp)
        self.anims = {}
        for f in (self.rp / "animations").glob("*.json"):
            if f.name.startswith(("fendas_arma", "fendas_vapor", "fendas_player")):
                self.anims.update(json.loads(f.read_text())["animations"])

    def attachable(self, nome):
        return json.loads((self.rp / f"attachables/{nome}.json").read_text())["minecraft:attachable"]["description"]


def canal(c, t, e):
    """valor de um canal (lista, escalar, ou quadros-chave) no tempo t"""
    import anim_lib
    if isinstance(c, list): return [molang(x, e) for x in c]
    if not isinstance(c, dict): return [molang(c, e)] * 3
    num = {}
    for k, v in c.items():
        if isinstance(v, dict):
            num[k] = {kk: ([molang(x, e) for x in vv] if kk != "lerp_mode" else vv) for kk, vv in v.items()}
        else:
            num[k] = [molang(x, e) for x in v]
    return list(anim_lib.eval_keyframe_track(num, t))


from render_geo import rot_matrix as rm


def R(r): return rm(-r[0], r[1], -r[2])


def monta(pos=(0, 0, 0), rot=(0, 0, 0), esc=(1, 1, 1), piv=(0, 0, 0)):
    """matriz 4x4: piv + pos + R·S·(v - piv)"""
    A = np.eye(4)
    A[:3, :3] = R(rot) @ np.diag(esc)
    piv = np.array(piv, float)
    A[:3, 3] = piv + np.array(pos, float) - A[:3, :3] @ piv
    return A


CADEIA = (("root", (0, 0, 0)), ("waist", (0, 12, 0)), ("body", (0, 24, 0)), ("rightArm", (-5, 22, 0)), ("rightItem", (-6, 15, 1)))


def corpo(pac, clipe, t, peso, e):
    """do espaço do modelo ao da câmera: braço em 1ª pessoa (empty_hand) com o clipe de corpo somado por cima"""
    osso = pac.anims[f"animation.fendas.{clipe}"]["bones"] if clipe else {}
    A = np.eye(4)
    for nome, piv in CADEIA:
        ch = osso.get(nome, {})
        rot = np.array(canal(ch["rotation"], t, e)) * peso if "rotation" in ch else np.zeros(3)
        pos = np.array(canal(ch["position"], t, e)) * peso if "position" in ch else np.zeros(3)
        if nome == "rightArm":
            M = R(np.array((95, -45, 115)) + rot)
            B = np.eye(4); B[:3, :3] = M
            p = np.array(piv, float)
            B[:3, 3] = p - M @ p + np.array((13.5, -10, 12)) + M @ np.array((0, 0, -1.0)) + pos
            A = A @ B
        else:
            A = A @ monta(pos, rot, piv=piv)
    return A


class Cena:
    """um attachable vivo: chame passo() a cada quadro e desenha()"""

    def __init__(self, pac, nome, uso_max=72000):
        self.pac, self.nome = pac, nome
        self.d = pac.attachable(nome)
        geo = self.d["geometry"]["default"].split(".", 1)[1]
        g = json.load(open(pac.rp / f"models/entity/{geo}.geo.json"))["minecraft:geometry"][0]
        self.ossos = {b["name"]: b for b in g["bones"]}
        self.tex = np.asarray(Image.open(pac.rp / (self.d["textures"]["default"] + ".png")).convert("RGBA")).astype(float)
        self.uso_max = uso_max
        self.e = {"c.is_first_person": 1.0, "v.is_first_person": 1.0, "c.item_slot": "main_hand", "q.frame_alpha": 0.0, "p.fendas:act": 0.0, "p.fendas:act_n": 0.0,
                  "q.main_hand_item_use_duration": 0.0, "q.main_hand_item_max_duration": float(uso_max), "q.delta_time": 1 / 60, "q.life_time": 0.0, "q.anim_time": 0.0}
        for s in self.d["scripts"].get("initialize", []):
            roda(s, self.e)

    def passo(self, dt, act=0, act_n=0, uso=None):
        """`uso` = ticks com o botão segurado (None = solto)"""
        e = self.e
        e["q.delta_time"] = dt
        e["q.life_time"] += dt
        e["q.anim_time"] += dt
        e["p.fendas:act"], e["p.fendas:act_n"] = float(act), float(act_n)
        e["q.main_hand_item_use_duration"] = 0.0 if uso is None else max(0.001, self.uso_max - uso)
        for s in self.d["scripts"].get("pre_animation", []):
            roda(s, e)

    def animacoes(self):
        """{osso: (pos, rot, escala)} somadas de tudo que o attachable anima neste quadro"""
        out = {}
        for item in self.d["scripts"]["animate"]:
            apelido, peso = (item, 1.0) if isinstance(item, str) else (next(iter(item)), molang(next(iter(item.values())), self.e))
            if not peso: continue
            a = self.pac.anims[self.d["animations"][apelido]]
            for osso, ch in a.get("bones", {}).items():
                p, r, s = out.get(osso, (np.zeros(3), np.zeros(3), np.ones(3)))
                if "position" in ch: p = p + np.array(canal(ch["position"], self.e["q.anim_time"], self.e))
                if "rotation" in ch: r = r + np.array(canal(ch["rotation"], self.e["q.anim_time"], self.e))
                if "scale" in ch: s = s * np.array(canal(ch["scale"], self.e["q.anim_time"], self.e))
                out[osso] = (p, r, s)
        return out

    def matriz(self, nome, anim, raiz, cache):
        if nome in cache: return cache[nome]
        if nome == "rightItem": return raiz
        b = self.ossos[nome]
        p, r, s = anim.get(nome, (np.zeros(3), np.zeros(3), np.ones(3)))
        M = monta(p, r + np.array(b.get("rotation", (0, 0, 0))), s, b.get("pivot", (0, 0, 0)))
        cache[nome] = self.matriz(b["parent"], anim, raiz, cache) @ M
        return cache[nome]

    def faces(self, raiz):
        """lista (profundidade, osso, 4 pontos na câmera, cor) do que está à vista"""
        anim, cache, out = self.animacoes(), {}, []
        for nome, b in self.ossos.items():
            if nome in ("root", "waist", "body", "rightArm", "rightItem", "leftArm", "leftItem") or nome.endswith("_l"): continue
            if not b.get("cubes"): continue
            M = self.matriz(nome, anim, raiz, cache)
            if abs(np.linalg.det(M[:3, :3])) < 1e-6: continue
            for c in b["cubes"]:
                o, s = np.array(c["origin"], float), np.array(c["size"], float)
                inf = c.get("inflate", 0)
                o, s = o - inf, s + 2 * inf
                v = np.array([[o[0] + s[0] * i, o[1] + s[1] * j, o[2] + s[2] * k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
                if c.get("rotation"): v = (v - c["pivot"]) @ R(c["rotation"]).T + c["pivot"]
                w = v @ M[:3, :3].T + M[:3, 3] - CAM
                for f, q, l in (("west", (0, 1, 3, 2), .9), ("east", (4, 5, 7, 6), .9), ("down", (0, 1, 5, 4), .6), ("up", (2, 3, 7, 6), 1.1), ("north", (0, 2, 6, 4), .75), ("south", (1, 3, 7, 5), .75)):
                    if f not in c["uv"]: continue
                    u = c["uv"][f]; x0, y0 = u["uv"]; x1, y1 = x0 + u["uv_size"][0], y0 + u["uv_size"][1]
                    t = self.tex[int(min(y0, y1)):max(int(math.ceil(max(y0, y1))), int(min(y0, y1)) + 1), int(min(x0, x1)):max(int(math.ceil(max(x0, x1))), int(min(x0, x1)) + 1)].reshape(-1, 4)
                    t = t[t[:, 3] > 0]
                    if not len(t): continue
                    face = corta(w[list(q)])
                    if len(face): out.append((face[:, 2].mean(), nome, face, tuple(int(min(255, z * l)) for z in t[:, :3].mean(0))))
        return out


CAM, FOCO = np.array([-1.054, 22.617, -2.584]), .803
DESVIO = .21  # o cliente desenha o que se segura este tanto da altura da tela abaixo da conta


PERTO = .8


def corta(p):
    """o pedaço do polígono à frente da câmera: a coronha que passa por ela continua desenhada até a borda"""
    out = []
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        if a[2] >= PERTO: out.append(a)
        if (a[2] >= PERTO) != (b[2] >= PERTO): out.append(a + (b - a) * (PERTO - a[2]) / (b[2] - a[2]))
    return np.array(out)


def na_tela(w, W, H):
    return np.column_stack([W / 2 + FOCO * H * w[:, 0] / w[:, 2], H / 2 - FOCO * H * w[:, 1] / w[:, 2] + DESVIO * H])


def desenha(faces, W, H, rotulo="", fundo=(176, 190, 232), mais=None):
    im = Image.new("RGB", (W, H), fundo); d = ImageDraw.Draw(im)
    d.rectangle((0, int(H * .62), W, H), fill=(120, 140, 80))
    if mais: mais(d, W, H)
    for _, _, w, c in sorted(faces, key=lambda t: -t[0]):
        d.polygon([tuple(p) for p in na_tela(w, W, H)], fill=c)
    x, y = W / 2, H / 2
    for cor, larg in (((0, 0, 0), 3), ((255, 255, 255), 1)):
        d.line((x - 7, y, x + 7, y), fill=cor, width=larg); d.line((x, y - 7, x, y + 7), fill=cor, width=larg)
    d.text((5, 4), rotulo, fill=(0, 0, 0))
    return im


def pontos(faces, so=None, W=1.7778, H=1.0):
    """todos os vértices visíveis em fração da tela (x, y em 0..1)"""
    P = [na_tela(w, W, H) for _, n, w, _ in faces if so is None or n in so]
    if not P: return np.zeros((0, 2))
    return np.vstack(P) / (W, H)
