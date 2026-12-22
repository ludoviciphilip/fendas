#!/usr/bin/python3
"""Desenha um formulário a partir do server_form.json de verdade (aproximação do cliente: serve para achar sobreposição, corte e regra errada).
Uso: ver_tela.py saida.png form.json LARGURAxALTURA [LxA ...]     form.json = {"title","body","buttons":[[texto, icone|null],...]}
"""
import copy, glob, json, re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

RP = Path(__file__).resolve().parents[1] / "RP"
UI = json.loads((RP / "ui/server_form.json").read_text())
K = 3
FONTE = (glob.glob("/usr/share/fonts/**/DejaVuSans.ttf", recursive=True) + glob.glob("/usr/share/fonts/**/*Sans-Regular.ttf", recursive=True))[0]
LARG = {**{c: 2 for c in "i!.,:;|'"}, "l": 3, " ": 4, "t": 4, "I": 4, '"': 4, "(": 5, ")": 5, "f": 5, "k": 5, "[": 4, "]": 4, "í": 3}
CORES = {"7": (170, 170, 170), "8": (110, 110, 110), "a": (85, 255, 85), "c": (255, 85, 85), "e": (255, 255, 85), "b": (85, 255, 255), "6": (255, 170, 0), "f": (255, 255, 255), "d": (255, 85, 255), "9": (85, 85, 255)}
ANC = {"top_left": (0, 0), "top_middle": (.5, 0), "top_right": (1, 0), "left_middle": (0, .5), "center": (.5, .5), "right_middle": (1, .5), "bottom_left": (0, 1), "bottom_middle": (.5, 1), "bottom_right": (1, 1)}
avisos = []


def larg(t):
    return sum(LARG.get(c, 6) for c in re.sub("§.", "", t))


def quebra(t, w):
    out = []
    for par in t.split("\n"):
        l = None
        for p in par.split(" "):
            n = p if l is None else l + " " + p
            if larg(n) > w and l is not None:
                out.append(l)
                l = p
            else:
                l = n
        out.append(l or "")
    return out


# ---------- expressões ----------
def avalia(e, v):
    tok = re.findall(r"'[^']*'|[()=+*-]|#\w+|and\b|or\b|not\b|\d+", e)
    i = 0

    def prim():
        nonlocal i
        t = tok[i]
        i += 1
        if t == "(":
            r = exp()
            i += 1
            return r
        if t == "not":
            return not prim()
        if t[0] == "'":
            return t[1:-1]
        return v.get(t, "") if t[0] == "#" else int(t)

    def exp():
        nonlocal i
        a = prim()
        while i < len(tok) and tok[i] != ")":
            o = tok[i]
            i += 1
            b = prim()
            if o == "=": a = a == b
            elif o == "+": a = str(a) + str(b)
            elif o == "-": a = str(a).replace(b, "") if b else a
            elif o == "*": a = str(b)[: int(re.match(r"%\.(\d+)s", a)[1])]
            elif o == "and": a = bool(a) and bool(b)
            elif o == "or": a = bool(a) or bool(b)
        return a

    return exp()


# ---------- árvore ----------
def resolve(nome, d):
    if "@" in nome:
        curto, ref = nome.split("@")
        ns, _, k = ref.rpartition(".")
        if ns == "server_form" and k in UI:
            return curto, {**resolve(k, UI[k])[1], **d}
        if k == "scrolling_panel":
            return curto, {"type": "rolagem", "size": d["size"], "anchor_from": "top_left", "anchor_to": "top_left", "conteudo": d["$scrolling_content"].split(".")[1]}
        if k == "button":
            return curto, {**d, "type": "button"}
        return curto, {"type": "vazio", "size": [0, 0]}
    return nome, d


class No:
    def __init__(s, nome, d, form, idx=None, estado=None):
        s.nome, d = resolve(nome, d)
        s.d, s.form = d, form
        s.idx = d.get("collection_index", idx)
        s.tipo = d.get("type", "panel")
        v = {"#title_text": form["title"], "#form_text": form["body"]}
        if s.idx is not None:
            b = form["buttons"][s.idx] if s.idx < len(form["buttons"]) else ["", None]
            v.update({"#form_button_text": b[0], "#form_button_texture": b[1] or ""})
        s.vis = True
        for b in d.get("bindings", []):
            if b.get("binding_type") == "view":
                r = avalia(b["source_property_name"], v)
                if b["target_property_name"] == "#visible": s.vis = bool(r)
                v[b["target_property_name"]] = r
            elif b.get("binding_name_override"):
                v[b["binding_name_override"]] = v.get(b["binding_name"], "")
        s.v = v
        filhos = d.get("controls", [])
        if s.tipo == "button":
            filhos = [c for c in filhos if next(iter(c)) not in ("hover", "pressed")]
        s.f = [No(*next(iter(c.items())), form, s.idx) for c in filhos] if s.vis else []
        if s.tipo == "rolagem": s.f = [No(s.d["conteudo"], UI[s.d["conteudo"]], form)]
        if "factory" in d: s.f = [No("b@server_form." + d["factory"]["control_ids"]["button"].split(".")[1], {}, form, n) for n in range(len(form["buttons"]))]
        s.f = [c for c in s.f if c.vis]
        s.x = s.y = s.w = s.h = 0

    def texto(s):
        t = s.d["text"]
        return str(s.v.get(t, "")) if t[0] == "#" else t

    def eixo(s, e, a, pw, ph):
        """tamanho no eixo a (0 largura, 1 altura)"""
        if isinstance(e, (int, float)): return e
        if e == "default":
            if s.tipo == "label":
                esc = s.d.get("font_scale_factor", 1)
                ls = quebra(s.texto(), 1e9 if s.d["size"][0] == "default" else s.w)
                return max(map(larg, ls)) * esc if a == 0 else len(ls) * (10 + s.d.get("line_padding", 0)) * esc
            e = "100%"
        tot = 0
        for sinal, n, u in re.findall(r"([+-]?)\s*([\d.]+)(%cm|%c|%y|%x|%|px)", e):
            n = float(n)
            if u == "px": q = n
            elif u == "%": q = n / 100 * (pw, ph)[a]
            elif u == "%y": q = n / 100 * s.h
            elif u == "%x": q = n / 100 * s.w
            else:
                t = [c.w if a == 0 else c.h for c in s.f]
                empilha = s.tipo == "stack_panel" and (s.d.get("orientation", "vertical") == "vertical") == (a == 1)
                q = n / 100 * ((sum(t) if empilha else max(t)) if t else 0)
            tot += -q if sinal == "-" else q
        return tot

    def mede(s, pw, ph, w=None, h=None):
        sz = s.d.get("size", ["100%", "100%"])
        ordem = (1, 0) if isinstance(sz[0], str) and "%y" in sz[0] else (0, 1)
        for a in ordem:
            if a == 0: s.w = w if w is not None else (0 if isinstance(sz[0], str) and "%c" in sz[0] else s.eixo(sz[0], 0, pw, ph))
            else: s.h = h if h is not None else (0 if isinstance(sz[1], str) and "%c" in sz[1] else s.eixo(sz[1], 1, pw, ph))
            m = s.d.get("max_size")
            if m: s.w, s.h = min(s.w, s.eixo(m[0], 0, pw, ph)), min(s.h, s.eixo(m[1], 1, pw, ph)) if s.h else s.h
            m = s.d.get("min_size")
            if m: s.w, s.h = max(s.w, s.eixo(m[0], 0, pw, ph)), max(s.h, s.eixo(m[1], 1, pw, ph))
        vert = s.d.get("orientation", "vertical") == "vertical"
        fills = []
        for c in s.f:
            csz = c.d.get("size", ["100%", "100%"])
            if s.tipo == "stack_panel" and csz[1 if vert else 0] == "fill": fills.append(c)
            else: c.mede(s.w, s.h)
        for c in fills:
            resto = (s.h if vert else s.w) - sum(q.h if vert else q.w for q in s.f if q not in fills)
            c.mede(s.w, s.h, **({"h": resto} if vert else {"w": resto}))
        for a in (0, 1):
            if isinstance(sz[a], str) and "%c" in sz[a]:
                q = s.eixo(sz[a], a, pw, ph)
                if a == 0: s.w = q
                else: s.h = q
        if any(isinstance(z, str) and "%c" in z for z in sz):
            for c in s.f:
                if isinstance(c.d.get("size", ["100%"] * 2)[1], str) and re.fullmatch(r"100%( .*)?", str(c.d.get("size", ["100%"] * 2)[1])): c.mede(s.w, s.h)

    def poe(s, x, y):
        s.x, s.y = x, y
        cur = 0
        vert = s.d.get("orientation", "vertical") == "vertical"
        for c in s.f:
            af, at = ANC[c.d.get("anchor_from", "center")], ANC[c.d.get("anchor_to", "center")]
            o = [q if isinstance(q, (int, float)) else 0 for q in c.d.get("offset", [0, 0])]
            cx, cy = s.w * af[0] - c.w * at[0], s.h * af[1] - c.h * at[1]
            if s.tipo == "stack_panel":
                if vert: cx, cy, cur = 0, cur, cur + c.h
                else: cx, cy, cur = cur, 0, cur + c.w
            c.poe(x + cx + o[0], y + cy + o[1])

    def pinta(s, im, corte, camada=0, fila=None):
        raiz = fila is None
        if raiz: fila = []
        camada += s.d.get("layer", 0)
        fila.append((camada, len(fila), s, corte))
        if s.tipo == "rolagem":
            corte = (max(corte[0], s.x), max(corte[1], s.y), min(corte[2], s.x + s.w), min(corte[3], s.y + s.h))
            if s.f[0].h > s.h: avisos.append(f"rola: conteúdo {s.f[0].h:.0f} em {s.h:.0f}")
        for c in s.f: c.pinta(im, corte, camada, fila)
        if raiz:
            for _, _, n, c in sorted(fila, key=lambda t: t[:2]): n.desenha(im, c)

    def desenha(s, im, corte):
        if s.w <= 0 or s.h <= 0 or s.tipo not in ("image", "label"): return
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        if s.tipo == "label":
            d = ImageDraw.Draw(lay)
            e = s.d.get("font_scale_factor", 1)
            F = ImageFont.truetype(FONTE, int(8.3 * e * K))
            base = tuple(int(255 * q) for q in s.d.get("color", [1, 1, 1]))
            for n, l in enumerate(quebra(s.texto(), 1e9 if s.d["size"][0] == "default" else s.w)):
                X, cor = s.x, base
                for m in re.finditer(r"§(.)|([^§]+)", l):
                    if m[1]: cor = base if m[1] == "r" else CORES.get(m[1], cor); continue
                    for ch in m[2]:
                        d.text((X * K, (s.y + n * (10 + s.d.get("line_padding", 0)) * e) * K), ch, font=F, fill=cor)
                        X += LARG.get(ch, 6) * e
            if s.x < corte[0] - 1 or s.x + s.w > corte[2] + 1: avisos.append("texto fora: " + s.texto()[:40])
        else:
            t = s.d.get("texture", "#texture")
            t = s.v.get(t, "") if t[0] == "#" else t
            f = RP / f"{t}.png"
            if t == "textures/ui/Black": src = Image.new("RGBA", (2, 2), (0, 0, 0, int(255 * s.d.get("alpha", 1))))
            elif f.exists(): src = Image.open(f).convert("RGBA")
            elif t: src = Image.new("RGBA", (8, 8), (120, 120, 140, 255))
            else: return
            W, H = max(1, round(s.w * K)), max(1, round(s.h * K))
            j = RP / f"{t}.json"
            if j.exists():
                c = json.loads(j.read_text())["nineslice_size"]
                w, h = max(2 * c + 1, round(s.w)), max(2 * c + 1, round(s.h))
                o = Image.new("RGBA", (w, h))
                L, A = src.size
                for a, b, x, X in ((0, c, 0, c), (c, L - c, c, w - c), (L - c, L, w - c, w)):
                    for p, q, y, Y in ((0, c, 0, c), (c, A - c, c, h - c), (A - c, A, h - c, h)): o.paste(src.crop((a, p, b, q)).resize((X - x, Y - y), 0), (x, y))
                src = o.resize((W, H), 0)
                px, py = s.x * K, s.y * K
            elif s.d.get("keep_ratio", True) and t != "textures/ui/Black":
                k = min(W / src.width, H / src.height)
                src = src.resize((max(1, round(src.width * k)), max(1, round(src.height * k))), Image.Resampling.BOX if k < 1 else 0)
                px, py = s.x * K + (W - src.width) / 2, s.y * K + (H - src.height) / 2
            else:
                src = src.resize((W, H), 0)
                px, py = s.x * K, s.y * K
            lay.paste(src, (round(px), round(py)))
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).rectangle([q * K for q in corte], fill=255)
        z = Image.new("RGBA", im.size, (0, 0, 0, 0))
        z.paste(lay, (0, 0), m)
        im.alpha_composite(z)


def desenha(form, w, h):
    im = Image.new("RGBA", (w * K, h * K), (74, 92, 88, 255))
    r = No("fendas_long_form", copy.deepcopy(UI["fendas_long_form"]), form)
    def tem_form(n):
        return n.nome == "form" or any(map(tem_form, n.f))
    nomes = [c.nome for c in r.f if c.nome != "original" or tem_form(c)]
    assert len(nomes) == 1, f"deveria abrir uma janela só: {nomes}"
    r.mede(w, h)
    r.poe(0, 0)
    r.pinta(im, (0, 0, w, h))
    print(f"{w}x{h} abre: {nomes}", "|", "; ".join(dict.fromkeys(avisos)) or "sem avisos")
    avisos.clear()
    return im


if __name__ == "__main__":
    form = json.loads(Path(sys.argv[2]).read_text())
    ims = [desenha(form, *map(int, t.split("x"))) for t in sys.argv[3:]]
    S = Image.new("RGB", (max(i.width for i in ims), sum(i.height + 9 for i in ims)), (15, 15, 15))
    y = 0
    for i in ims:
        S.paste(i.convert("RGB"), (0, y))
        y += i.height + 9
    S.thumbnail((1800, 2400))
    S.save(sys.argv[1])
