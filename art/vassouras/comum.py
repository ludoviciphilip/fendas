"""Ajudantes das vassouras voadoras (art/vassouras/<id>.py: `modelo()` e `rastro()`).

Entidade montaria: 16 px = 1 bloco, frente = -Z, chão = 0. O assento vai de z=-4 a 4, com o topo em y=8 (ASSENTO).
`modelo()` devolve {"ossos", "caixas", "clipes"} no formato dos artefatos (art/artefatos/comum.py, de onde vêm o atlas,
a geometria, a animação e o rasterizador). Ossos: raiz > inclina > corpo > peças. `inclina` é do código (curva) e
nenhum clipe o usa; os clipes mexem em `corpo` e nas peças. Rotações dos clipes: convenção do arquivo do Bedrock
(x+ abaixa o nariz; y+ leva a cauda para +x; z+ abaixa o lado +x).

Uso: /usr/bin/python3 comum.py <id> <sufixo>        folha, tira do voo e checagem
     /usr/bin/python3 comum.py montado <sufixo>     as quatro com o jogador sentado
     /usr/bin/python3 comum.py geo <id> <pasta>     grava .geo.json, textura, brilho e animações
"""
import importlib.util, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
TMP = Path("/mnt/jogos/fendas-trabalho/tmp_vas")

_s = importlib.util.spec_from_file_location("artefatos_comum", AQUI.parent / "artefatos" / "comum.py")
base = importlib.util.module_from_spec(_s); _s.loader.exec_module(base)
kit, hexc, liso, r2, _rot = base.kit, base.hexc, base.liso, base.r2, base._rot
tom, acaso = kit.tom, kit.acaso

ASSENTO = (0.0, 8.0, 0.0)          # ponto do assento, em px do modelo
IDS = ("bruxa", "lua", "vento", "viva")


# ---------------------------------------------------------------- tintas
def _sombra(c, f):
    return tom(c, .14) if f == "up" else tom(c, -.34) if f == "down" else c


def _borda(c, u, v, W, H, f):
    """linha escura embaixo e nas pontas; fio claro em cima"""
    if H >= 3 and v == H - 1: return tom(c, -.42)
    if W >= 5 and u in (0, W - 1): return tom(c, -.30)
    if H >= 4 and v == 0 and f not in ("up", "down"): return tom(c, .16)
    return c


def veio(*cores, semente=0, passo=5):
    """madeira: veios ao longo do comprimento, em trechos (3 ou 4 tons, do escuro ao claro)"""
    C = [hexc(h) for h in cores]

    def p(f, u, v, W, H):
        ao_longo, cruzado, L = (u, v, W) if W >= H else (v, u, H)
        r = acaso("v", semente, f, W, H, cruzado, (ao_longo + 2 * cruzado) // passo)
        c = C[min(len(C) - 1, int(r * len(C)))]
        return _borda(_sombra(c, f), u, v, W, H, f)
    return p


def bloco(h, borda=True):
    c = hexc(h)

    def p(f, u, v, W, H):
        col = _sombra(c, f)
        return _borda(col, u, v, W, H, f) if borda else col
    return p


def luzente(escuro, meio, claro):
    """peça que brilha, com moldura escura sem brilho"""
    a, b, c = hexc(escuro), hexc(meio), hexc(claro)

    def p(f, u, v, W, H):
        if W > 2 and H > 2 and (u in (0, W - 1) or v in (0, H - 1)): return a
        return ((c if (u + .5) / W + (v + .5) / H < .9 else b), True)
    return p


def cordas(claro, escuro):
    a, b = hexc(claro), hexc(escuro)
    def p(f, u, v, W, H):
        fino, k = (v, H) if W >= H else (u, W)                      # voltas de corda ao longo da peça
        return _sombra(b if fino % 3 == 2 or (k > 1 and fino == k - 1) else a, f)
    return p


def na_caixa(c, fn):
    """tinta pela posição do texel dentro da caixa (antes do giro dela): fn(face, (x,y,z), u, v, W, H)"""
    def p(f, u, v, W, H):
        (x0, y0, z0), (x1, y1, z1) = c["de"], c["ate"]
        s, t = (u + .5) / W, (v + .5) / H
        if f in ("north", "south"):
            q = (x1 - s * (x1 - x0) if f == "north" else x0 + s * (x1 - x0), y1 - t * (y1 - y0), z0 if f == "north" else z1)
        elif f in ("east", "west"):
            q = (x1 if f == "east" else x0, y1 - t * (y1 - y0), z1 - s * (z1 - z0) if f == "east" else z0 + s * (z1 - z0))
        else:
            q = (x0 + s * (x1 - x0), y1 if f == "up" else y0, z1 - t * (z1 - z0) if f == "up" else z0 + t * (z1 - z0))
        return fn(f, q, u, v, W, H)
    return p


# ---------------------------------------------------------------- construção
class Vassoura(base.Modelo):
    def __init__(self):
        self.ossos = [{"name": "raiz", "parent": None, "pivot": [0, 0, 0]},
                      {"name": "inclina", "parent": "raiz", "pivot": [0, 7, 0]},
                      {"name": "corpo", "parent": "inclina", "pivot": [0, 7, 0]}]
        self.caixas = []

    def osso(self, nome, pai="corpo", pivo=(0, 0, 0), giro=None):
        return super().osso(nome, pai, pivo, giro)

    def lim(self, osso, de, ate, tinta, giro=None, pivo=None):
        """caixa pelos cantos"""
        self.cx(osso, [(a + b) / 2 for a, b in zip(de, ate)], [b - a for a, b in zip(de, ate)], tinta, giro, pivo)

    def pintar(self, fn):
        """repinta a última caixa pela posição local do texel"""
        c = self.caixas[-1]; c["tinta"] = na_caixa(c, fn)

    def cadeia(self, osso, pontos, grossuras, tinta, sobra=.8):
        """galho: caixas ligando os pontos"""
        for i, (a, b) in enumerate(zip(pontos, pontos[1:])):
            g = grossuras[i] if isinstance(grossuras, (list, tuple)) else grossuras
            self.barra(osso, a, b, g, g - .12 * (i % 2), tinta, sobra)

    def lamina(self, osso, eixo, angulo, raio, comp, larg, esp, abre, fn, desvio=0.0):
        """placa que sai para trás (+z) de `eixo` = (x, y, z), no `angulo` em volta do cabo (0 = em cima, 90 = lado -x), a `raio`
        do centro, abrindo `abre` graus. fn(face, t (0 na raiz, 1 na ponta), s (-1..1 na largura), u, v, W, H)."""
        x, y, z = eixo
        self.cx(osso, (x + desvio, y + raio, z + comp / 2), (larg, esp, comp), liso("888888"), (abre, 0, angulo), (x, y, z))
        c = self.caixas[-1]

        def p(f, q, u, v, W, H):
            return fn(f, (q[2] - z) / comp, (q[0] - x - desvio) / (larg / 2), u, v, W, H)
        c["tinta"] = na_caixa(c, p)

    def pronto(self, clipes):
        return self.forma(clipes)


# ---------------------------------------------------------------- clipes
def molang(amp, freq, fase=0, base_=0):
    s = f"math.sin(query.anim_time*{freq}+{fase})*{amp}"
    return f"{base_}+{s}" if base_ else s


def laco(comp, ossos): return {"loop": True, "animation_length": comp, "bones": ossos}


def derrubada(extra=None):
    """0,6 s, uma vez: guina e gira de lado, volta com um rebote"""
    q = lambda *v: {str(t): list(x) for t, x in v}
    B = {"corpo": {"rotation": q((0.0, (0, 0, 0)), (.1, (-9, 30, 38)), (.22, (7, -14, -52)), (.34, (-3, 10, 30)), (.46, (1, -5, -12)), (.6, (0, 0, 0))),
                   "position": q((0.0, (0, 0, 0)), (.1, (1.6, .8, 1.2)), (.22, (-1.8, -1.0, .4)), (.34, (1.0, .2, 0)), (.6, (0, 0, 0)))}}
    B.update(extra or {})
    return {"loop": False, "animation_length": .6, "bones": B}


def chicote(nomes, grau=16):
    """mechas e peças soltas que atrasam no golpe"""
    return {n: {"rotation": {"0.0": [0, 0, 0], "0.14": [grau * .5, -grau, 0], "0.3": [-grau * .4, grau * (1 if i % 2 else .7), 0],
                             "0.45": [0, -grau * .35, 0], "0.6": [0, 0, 0]}} for i, n in enumerate(nomes)}


def mechas_parada(nomes, amp=2.2):
    return {n: {"rotation": [molang(amp, 90, i * 67), molang(amp * .6, 180, i * 41), 0]} for i, n in enumerate(nomes)}


def mechas_voo(nomes, angulos, fecha=5, amp=4.0, estica=1.14):
    """estica para trás, fecha o leque e treme"""
    B = {}
    for i, (n, a) in enumerate(zip(nomes, angulos)):
        cx, cy = math.cos(math.radians(a)), -math.sin(math.radians(a))      # cx: quanto a mecha está em cima; cy: quanto está em +x
        B[n] = {"rotation": [molang(amp, 1080, i * 97, r2(-fecha * cx)), molang(amp * .7, 720, i * 131, r2(-fecha * cy)), 0],
                "scale": [.93, .93, molang(.04, 1440, i * 53, estica)]}
    return B


# ---------------------------------------------------------------- exportação
def carrega(ident):
    s = importlib.util.spec_from_file_location("vas_" + ident, AQUI / (ident + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def atlas(d): return base.atlas(d, 128)


def geometria(d, uv, lado, ident):
    g = base.geometria(d, uv, lado, ident)
    g["minecraft:geometry"][0]["description"].update(identifier=f"geometry.fendas.vassoura_{ident}", visible_bounds_width=5,
                                                     visible_bounds_height=3, visible_bounds_offset=[0, .75, 0])
    return g


def animacoes(d, ident):
    return {"format_version": "1.8.0", "animations": {f"animation.fendas.vassoura_{ident}.{n}": c for n, c in d["clipes"].items()}}


# ---------------------------------------------------------------- jogador sentado (só na prévia)
def jogador():
    """caixas do jogador com o quadril 2 px acima do assento e a pose de montaria do jogo (player.animation.json)"""
    pele, cabelo, camisa, calca, bota = "c99a78", "4a3020", "3f9a9a", "3b3a86", "55504c"
    o = [{"name": "jog", "parent": None, "pivot": [0, 0, 0]}]
    for n, p in (("cabeca", [0, 22, 0]), ("tronco", [0, 22, 0]), ("braco_d", [-5, 20, 0]), ("braco_e", [5, 20, 0]),
                 ("perna_d", [-1.9, 10, 0]), ("perna_e", [1.9, 10, 0])):
        o.append({"name": n, "parent": "jog", "pivot": p})
    cabeca = lambda f, u, v, W, H: hexc(cabelo if f in ("up", "south") or v < H * .3 else pele)
    lim = lambda osso, de, ate, t: dict(osso=osso, de=de, ate=ate, tinta=t, giro=None, pivo=None)
    perna = lambda f, u, v, W, H: hexc(bota) if v > H * .8 and f not in ("up", "down") else _borda(_sombra(hexc(calca), f), u, v, W, H, f)
    c = [lim("cabeca", [-4, 22, -4], [4, 30, 4], cabeca), lim("tronco", [-4, 10, -2], [4, 22, 2], bloco(camisa)),
         lim("braco_d", [-8, 10, -2], [-4.02, 22, 2], bloco(pele)), lim("braco_e", [4.02, 10, -2], [8, 22, 2], bloco(pele)),
         lim("perna_d", [-3.9, -2, -2], [.1, 10, 2], perna), lim("perna_e", [-.1, -2, -2.01], [3.9, 10, 2.01], perna)]
    pose = {n: ((r, y, 0), (0, 0, 0), (1, 1, 1)) for n, r, y in (("braco_d", -36, 0), ("braco_e", -36, 0), ("perna_d", -81, 18), ("perna_e", -81, -18))}
    return o, c, pose


def atravessa(d, pose=None, limite=.18):
    """peças da vassoura com boa parte do volume dentro das pernas ou do tronco do jogador"""
    jo, jc, jp = jogador(); por = base._ossos(jo); vo = base._ossos(d["ossos"]); mv, mj = {}, {}
    alvo = []
    for c in jc:
        if c["osso"] in ("perna_d", "perna_e", "tronco"):
            M, t = base._mundo(por, c["osso"], jp, mj); alvo.append((c["osso"], np.linalg.inv(M), t, np.array(c["de"]), np.array(c["ate"])))
    ruins = []
    k = (np.arange(5) + .5) / 5
    for i, c in enumerate(d["caixas"]):
        M, t = base._mundo(vo, c["osso"], pose or {}, mv); R, pv = base._local(c)
        P = np.array([[c["de"][e] + (c["ate"][e] - c["de"][e]) * q[e] for e in range(3)] for q in ((a, b, g) for a in k for b in k for g in k)])
        W = ((P - pv) @ R.T + pv) @ M.T + t
        for n, Mi, tj, de, ate in alvo:
            Q = (W - tj) @ Mi.T; frac = float(np.mean(np.all((Q > de + .3) & (Q < ate - .3), axis=1)))
            if frac > limite: ruins.append((c["osso"], i, n, round(frac, 2)))
    return ruins


# ---------------------------------------------------------------- prévia
def _tex(d, lado_max=512):
    cor, luz, uv, lado, ppu = base.atlas(d, lado_max)
    return cor, luz, uv


def rotulo(img, xy, texto): ImageDraw.Draw(img).text(xy, texto, fill=(0, 0, 0))


def checa(ident, d):
    nomes = [o["name"] for o in d["ossos"]]; erros = []
    if len(set(nomes)) != len(nomes): erros.append("osso repetido")
    for o in d["ossos"]:
        if o["parent"] is not None and o["parent"] not in nomes[:nomes.index(o["name"])]: erros.append(f"pai de {o['name']}")
    erros += [f"caixa em osso inexistente {c['osso']}" for c in d["caixas"] if c["osso"] not in nomes]
    for n, clipe in d["clipes"].items():
        erros += [f"{n} cita osso inexistente {o}" for o in clipe["bones"] if o not in nomes]
        if "inclina" in clipe["bones"]: erros.append(f"{n} usa o osso inclina")
        for t in (0, .1, .22, .5, 1.3): base.pose_em(clipe, t)
    if set(d["clipes"]) != {"parada", "voa", "derruba"}: erros.append("clipes")
    cop = base.coplanares(d["ossos"], d["caixas"])
    if cop: erros.append(f"{len(cop)} faces no mesmo plano")
    n = len(d["caixas"])
    if not 45 <= n <= 85: erros.append(f"{n} caixas fora de 45-85")
    cor, luz, uv, lado, ppu = atlas(d)
    json.dumps(geometria(d, uv, lado, ident)); json.dumps(animacoes(d, ident))
    P = base._pontos(d, {})
    # assento: o ponto mais alto das peças do osso `assento` no meio (x=0, z=0)
    print(f"{ident}: {n} caixas, {len(nomes)} ossos, atlas {lado} ({ppu} texel/px), x {P[:, 0].min():.1f}..{P[:, 0].max():.1f}, "
          f"y {P[:, 1].min():.1f}..{P[:, 1].max():.1f}, z {P[:, 2].min():.1f}..{P[:, 2].max():.1f} (comprimento {np.ptp(P[:, 2]):.1f}); "
          f"erros: {erros or 'nenhum'}")
    print("  atravessa o jogador:", atravessa(d) or "nada")


VISTAS = (("3/4", 122, -32), ("lado", 90, -4), ("frente", 0, -10), ("costas", 180, -16))


def folha(ident, sufixo=""):
    m = carrega(ident); d = m.modelo(); checa(ident, d)
    cor, luz, uv, lado, _ = atlas(d)
    pose = base.pose_em(d["clipes"]["parada"], 0)
    S = Image.new("RGB", (1560, 780), (176, 176, 178))
    conc = Image.open(TMP / f"{ident}_concept.png").convert("RGB")
    k = min(520 / conc.width, 640 / conc.height); conc = conc.resize((int(conc.width * k), int(conc.height * k)), Image.LANCZOS)
    S.paste(conc, (0, (780 - conc.height) // 2))
    for n, (nome, yaw, inc) in enumerate(VISTAS):
        x, y = 520 + (n % 2) * 520, (n // 2) * 390
        centro, esc = base.quadro(d, [pose], [(yaw, inc)], 516, 386)
        if nome in ("frente", "costas"): esc *= .92
        S.paste(base.pinta(d, cor, luz, uv, pose, yaw, inc, centro, esc, 516, 386, (176, 176, 178)), (x, y))
        rotulo(S, (x + 6, y + 4), nome)
    S.save(TMP / f"{ident}{sufixo}.png")
    tira(ident, d, sufixo)


def tira(ident, d, sufixo=""):
    cor, luz, uv, lado, _ = atlas(d)
    tempos = (0, .21, .47, .83, 1.3)
    poses = [base.pose_em(d["clipes"]["voa"], t) for t in tempos]
    S = Image.new("RGB", (1550, 640), (176, 176, 178))
    for linha, (yaw, inc) in enumerate(((90, -6), (145, -26))):
        centro, esc = base.quadro(d, poses, [(yaw, inc)], 310, 320)
        for n, (t, p) in enumerate(zip(tempos, poses)):
            S.paste(base.pinta(d, cor, luz, uv, p, yaw, inc, centro, esc, 310, 320, (176, 176, 178)), (n * 310, linha * 320))
            rotulo(S, (n * 310 + 6, linha * 320 + 4), f"voa {t:.2f} s")
            ImageDraw.Draw(S).line((n * 310, 0, n * 310, 640), fill=(100, 100, 100))
    S.save(TMP / f"{ident}_tira{sufixo}.png")


def tira_derruba(sufixo=""):
    tempos = (0, .1, .22, .34, .46)
    S = Image.new("RGB", (1550, 4 * 260), (176, 176, 178))
    for i, ident in enumerate(IDS):
        d = carrega(ident).modelo(); cor, luz, uv, lado, _ = atlas(d)
        poses = [base.pose_em(d["clipes"]["derruba"], t) for t in tempos]
        centro, esc = base.quadro(d, poses, [(150, -30)], 310, 260)
        for n, (t, p) in enumerate(zip(tempos, poses)):
            S.paste(base.pinta(d, cor, luz, uv, p, 150, -30, centro, esc, 310, 260, (176, 176, 178)), (n * 310, i * 260))
            rotulo(S, (n * 310 + 6, i * 260 + 4), f"{ident} derruba {t:.2f}")
    S.save(TMP / f"derruba{sufixo}.png")


def montado(sufixo=""):
    S = Image.new("RGB", (1560, 1040), (176, 176, 178))
    for i, ident in enumerate(IDS):
        d = carrega(ident).modelo(); jo, jc, jp = jogador()
        junto = {"ossos": d["ossos"] + jo, "caixas": d["caixas"] + jc}
        cor, luz, uv = _tex(junto)
        pose = {**base.pose_em(d["clipes"]["parada"], 0), **jp}
        x0, y0 = (i % 2) * 780, (i // 2) * 520
        for n, (nome, yaw, inc) in enumerate((("lado", 90, -4), ("costas (câmera do jogo)", 180, -22))):
            centro, esc = base.quadro(junto, [pose], [(yaw, inc)], 390, 516)
            S.paste(base.pinta(junto, cor, luz, uv, pose, yaw, inc, centro, esc, 390, 516, (176, 176, 178)), (x0 + n * 390, y0))
            rotulo(S, (x0 + n * 390 + 6, y0 + 4), f"{ident} {nome}")
        ImageDraw.Draw(S).rectangle((x0, y0, x0 + 779, y0 + 519), outline=(90, 90, 90))
    S.save(TMP / f"montado{sufixo}.png")


def grava(ident, pasta):
    pasta = Path(pasta); pasta.mkdir(parents=True, exist_ok=True)
    d = carrega(ident).modelo(); cor, luz, uv, lado, _ = atlas(d)
    (pasta / f"vassoura_{ident}.geo.json").write_text(json.dumps(geometria(d, uv, lado, ident)))
    (pasta / f"vassoura_{ident}.animation.json").write_text(json.dumps(animacoes(d, ident)))
    cor.save(pasta / f"vassoura_{ident}.png"); luz.save(pasta / f"vassoura_{ident}_glow.png")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "montado": montado(a[1] if len(a) > 1 else "")
    elif a[0] == "derruba": tira_derruba(a[1] if len(a) > 1 else "")
    elif a[0] == "geo": grava(a[1], a[2])
    else: folha(a[0], a[1] if len(a) > 1 else "")
