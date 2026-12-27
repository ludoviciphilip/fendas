"""Caixas com textura pintada face a face (atlas próprio, alpha e brilho) para as criaturas leves das magias.

Coordenadas do modelo como se vê no mundo: frente = -Z, direita da criatura = +X, giro x+ levanta a frente e joga um
membro pendurado para a frente. A conversão para o formato do Bedrock (X e giros x/y trocam de sinal) é feita aqui.
"""
from PIL import Image

from ent_leve import RP, w

FACES = ("north", "south", "east", "west", "up", "down")


class Texel:
    __slots__ = ("f", "u", "v", "W", "H", "p", "lo", "hi", "ppu")

    def __init__(self, f, u, v, W, H, p, lo, hi, ppu):
        self.f, self.u, self.v, self.W, self.H, self.p, self.lo, self.hi, self.ppu = f, u, v, W, H, p, lo, hi, ppu


def _ponto(lo, hi, f, a, b):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    if f == "north":
        return (x1 - a * dx, y1 - b * dy, z0)
    if f == "south":
        return (x0 + a * dx, y1 - b * dy, z1)
    if f == "east":
        return (x1, y1 - b * dy, z1 - a * dz)
    if f == "west":
        return (x0, y1 - b * dy, z0 + a * dz)
    if f == "up":
        return (x0 + a * dx, y1, z0 + b * dz)
    return (x0 + a * dx, y0, z1 - b * dz)


class Modelo:
    def __init__(self):
        self.ossos = {}

    def osso(self, nome, pivo, pai=None, giro=(0, 0, 0)):
        self.ossos[nome] = dict(pivo=list(pivo), pai=pai, giro=list(giro), caixas=[])
        return nome

    def caixa(self, osso, x0, y0, z0, dx, dy, dz, tinta, ppu=1, faces=FACES):
        self.ossos[osso]["caixas"].append(((x0, y0, z0), (x0 + dx, y0 + dy, z0 + dz), tinta, ppu, faces))

    def grava(self, nome, largura, altura):
        """geometria, textura e textura de brilho; faces iguais dividem o mesmo lugar no atlas."""
        blocos, caixas = {}, []
        for osso in self.ossos.values():
            for lo, hi, tinta, ppu, faces in osso["caixas"]:
                d = [hi[i] - lo[i] for i in range(3)]
                chaves = {}
                for f in faces:
                    a, b = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}[f]
                    W, H = max(1, round(d[a] * ppu)), max(1, round(d[b] * ppu))
                    px = tuple(tinta(Texel(f, u, v, W, H, _ponto(lo, hi, f, (u + .5) / W, (v + .5) / H), lo, hi, ppu))
                               for v in range(H) for u in range(W))
                    if all(c is None for c in px):
                        continue
                    chaves[f] = (W, H, px)
                    blocos[(W, H, px)] = None
                caixas.append((osso, lo, d, chaves))
        for lado in (64, 128, 256, 512):
            if self._empacota(blocos, lado):
                break
        else:
            raise SystemExit(f"{nome}: não coube no atlas")
        cor, brilho = (Image.new("RGBA", (lado, lado), (0, 0, 0, 0)) for _ in range(2))
        for (W, H, px), (x, y) in blocos.items():
            for n, c in enumerate(px):
                if c is None:
                    continue
                aceso = len(c) == 2
                rgb = tuple(c[0] if aceso else c) + (255,)
                cor.putpixel((x + n % W, y + n // W), rgb)
                if aceso:
                    brilho.putpixel((x + n % W, y + n // W), rgb)
        pasta = RP / "textures" / "entity"
        pasta.mkdir(parents=True, exist_ok=True)
        cor.save(pasta / f"{nome}.png")
        brilho.save(pasta / f"{nome}_glow.png")

        num = lambda v: round(v, 3) + 0.0
        saida = {}
        for n, o in self.ossos.items():
            p, r = o["pivo"], o["giro"]
            b = {"name": n, "pivot": [num(-p[0]), num(p[1]), num(p[2])], "cubes": []}
            if o["pai"]:
                b["parent"] = o["pai"]
            if any(r):
                b["rotation"] = [num(-r[0]), num(-r[1]), num(r[2])]
            saida[n] = b
        nomes = {id(o): n for n, o in self.ossos.items()}
        for osso, lo, d, chaves in caixas:
            uv = {}
            for f, chave in chaves.items():
                x, y = blocos[chave]
                W, H = chave[0], chave[1]
                uv[f] = ({"uv": [x + W, y + H], "uv_size": [-W, -H]} if f in ("up", "down")
                         else {"uv": [x, y], "uv_size": [W, H]})
            saida[nomes[id(osso)]]["cubes"].append(
                {"origin": [num(-(lo[0] + d[0])), num(lo[1]), num(lo[2])], "size": [num(v) for v in d], "uv": uv})
        w(RP / "models" / "entity" / f"{nome}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.fendas.{nome}", "texture_width": lado, "texture_height": lado,
                            "visible_bounds_width": largura, "visible_bounds_height": altura,
                            "visible_bounds_offset": [0, altura / 2 - .5, 0]},
            "bones": list(saida.values())}]})

    @staticmethod
    def _empacota(blocos, lado):
        alt = [0] * lado
        for chave in sorted(blocos, key=lambda k: (-k[1], -k[0])):
            W, H = chave[0], chave[1]
            melhor = None
            for x in range(0, lado - W + 1):
                y = max(alt[x:x + W + 1])
                if melhor is None or y < melhor[0]:
                    melhor = (y, x)
            if melhor is None or melhor[0] + H > lado:
                return False
            y, x = melhor
            blocos[chave] = (x, y)
            for k in range(x, min(lado, x + W + 1)):
                alt[k] = y + H + 1
        return True


def clipe(dura, ossos, laco=False):
    """ossos: {nome: {"r"|"p"|"s": [x,y,z] ou {t: [x,y,z]}}} em coordenadas do mundo; sai no formato do Bedrock."""
    troca = {"r": ("rotation", (-1, -1, 1)), "p": ("position", (-1, 1, 1)), "s": ("scale", (1, 1, 1))}
    bones = {}
    for nome, canais in ossos.items():
        b = {}
        for c, v in canais.items():
            longo, sinal = troca[c]
            f = lambda q: [round(a * s, 3) + 0.0 for a, s in zip(q, sinal)]
            b[longo] = {str(float(t)): f(q) for t, q in sorted(v.items())} if isinstance(v, dict) else f(v)
        bones[nome] = b
    return {"loop": True if laco else "hold_on_last_frame", "animation_length": dura, "bones": bones}


def desenho(linhas, cores):
    """tinta de um mapa de caracteres esticado na face da frente; '.' é vazio. cores: {ch: cor ou (cor, True)}."""
    def p(t):
        ch = linhas[min(len(linhas) - 1, t.v * len(linhas) // t.H)][min(len(linhas[0]) - 1, t.u * len(linhas[0]) // t.W)]
        return cores.get(ch)
    return p
