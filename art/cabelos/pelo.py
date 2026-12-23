"""Base dos cabelos 3D. Cada corte é um arquivo art/cabelos/<id>.py com `def monta(A)`; usa o kit das armaduras.
A cor NÃO é do corte: pinta-se com os seis tons de TONS (0 = brilho, 5 = fundo) e o gerador troca os tons por cada cor do jogo.
Enfeite que não muda de cor (fita, grampo, argola) usa cor fora de TONS.
Coordenadas: frente = -Z, direita do personagem = -X, topo da cabeça = 32, cabeça x/z -4..4 e y 24..32.
`cabeca(...)` é o que fica parado na cabeça; `solto(...)` balança (rabo, mechas longas atrás), preso no osso `cabelo`."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "armaduras"))
import kit
from kit import acaso, hexc
from PIL import Image

kit.OSSOS.setdefault("cabelo", ("head", [0, 30, 4]))
TONS = ["f0f0f0", "c8c8c8", "a0a0a0", "787878", "505050", "303030"]
T = [hexc(t) for t in TONS]
CORES = {  # seis tons, do brilho ao fundo
    "preto": "5a5a6a 3a3a48 2a2a35 1f1f28 16161d 0d0d12", "castanho": "b07a4a 8a5a34 6e4527 55341d 3e2514 28170c", "loiro": "fff0b0 f0d27a d9b25a b98f42 8f6a2e 62461d",
    "ruivo": "ffb070 e8823e c8612a a0481f 763216 4c1f0e", "prata": "ffffff e6eaf0 c9cfda a7aebd 7f879a 565d70", "vinho": "d0506a a02a46 7f1c35 611327 450c1b 2c0711",
    "noite": "5470b4 32488a 24356a 1a2750 121b3a 0a1024", "rosa": "ffd0e4 f7a0c4 e07aa6 bf5a88 96426a 672b48", "lilas": "ecd8ff cbaaf0 a984d8 8864b8 684a92 453064",
    "verde": "b8f0c0 78cc8c 52a86c 3a8554 28623e 184028"}


def mecha(sem=0, larg=4, claro=0, deitado=False):
    """fios em mechas de largura irregular (em média `larg` pixels), pouco contraste entre vizinhas e pontas desencontradas; `claro` soma tons (positivo escurece)"""
    def t(f, u, v, W, H):
        if deitado: u, v, W, H = v, u, H, W
        x, i = 0, 0
        while True:                                            # acha a mecha deste pixel
            w = max(2, larg - 1 + int(acaso("w", sem, i, f) * 3))
            if u < x + w: break
            x += w; i += 1
        a = v / max(1, H - 1); r = acaso("m", sem, i, f)
        n = 2 if r < .55 else 3
        if u == x and acaso("s", sem, i, v // 5, f) > .35: n += 1        # sombra entre mechas, interrompida
        if f == "up": n = max(1, n - 1)
        elif f == "down": n = 5
        else:
            alto = .14 + .12 * acaso("b", sem, i, f)
            if alto < a < alto + .14 and u != x: n -= 1                  # brilho em altura diferente por mecha
            if a > .72 + .2 * r: n += 1
        return T[max(0, min(5, n + claro))]
    return t


class Cabelo(kit.Armadura):
    def cabeca(self, de, ate, tinta, giro=None, pivo=None): self.caixa("elmo", "head", de, ate, tinta, giro, pivo)
    def dobra_na_nuca(self):
        """mecha inteira do alto até as costas vira duas na altura da nuca: girando desde o topo, ela atravessava a cabeça ao olhar para baixo.
        O desenho continua de uma para a outra, sem linha na emenda"""
        novas = []
        for i, c in enumerate(self.cubos):
            de, ate = c["de"], c["ate"]
            if not (c["osso"] == "cabelo" and de[2] > 0 and de[1] < 22 and 28 < ate[1] < 33.5): novas.append(c); continue
            corte = round(24.6 + acaso("nuca", i) * 1.2, 2); H = ate[1] - de[1]; pv = c["pivo"] or [(a + b) / 2 for a, b in zip(de, ate)]
            def parte(desce, tinta=c["tinta"], H=H):
                def t(f, u, v, W, h):
                    if f in ("up", "down"): return tinta(f, u, v, W, h)
                    T_ = round(H * kit.PPU); return tinta(f, u, min(T_ - 1, v + round(desce * kit.PPU)), W, T_)
                return t
            novas.append({**c, "de": [de[0], corte, de[2]], "ate": list(ate), "pivo": pv, "tinta": parte(0), "fixo": True})
            novas.append({**c, "de": list(de), "ate": [ate[0], corte + .3, ate[2] - .04], "pivo": pv, "tinta": parte(ate[1] - corte - .3)})
        self.cubos = novas

    def atlas(self, *a, **k):
        self.faixas(); return super().atlas(*a, **k)

    def faixas(self):
        """toda mecha que passa do queixo vira uma corrente de até três ossos (`mt_c_1` > `mt_c_2` > `mt_c_3`: trás, centro, partes), presa em
        `cab_gira`, que desfaz parte do giro da cabeça: o cabelo comprido acompanha o corpo, e não o rosto. Balanço em gen_cabelos.balanco"""
        if hasattr(self, "_faixas"): return self._faixas
        self.dobra_na_nuca()
        G, dono, F = {}, {}, {"cab_gira": dict(pai="head", pivo=[0, 24, 0])}
        for i, c in enumerate(self.cubos):
            if c.get("fixo") or (c["osso"] != "cabelo" and c["de"][1] >= 22.6): continue
            x, z = (c["de"][0] + c["ate"][0]) / 2, (c["de"][2] + c["ate"][2]) / 2
            onde = "f" if z < -1 else "t"; col = ("r" if x < 0 else "l") if onde == "f" else "c" if abs(x) < 1.8 or c["ate"][0] - c["de"][0] > 6 else "r" if x < 0 else "l"
            G.setdefault(f"m{onde}_{col}", []).append((i, c))
        for g, L in G.items():
            topo, base = max(c["ate"][1] for _, c in L), min(c["de"][1] for _, c in L); alt = topo - base; partes = {}
            for i, c in L:
                h = c["ate"][1] - c["de"][1]
                partes.setdefault(1 if h > .42 * alt else min(3, 1 + int((topo - (c["de"][1] + c["ate"][1]) / 2) / alt * 3)), []).append((i, c))
            pai = "cab_gira"
            for n in sorted(partes):
                P = partes[n]; alto = max(c["ate"][1] for _, c in P); z = [c["de"][2] if g[1] == "t" else c["ate"][2] for _, c in P if c["ate"][1] > alto - 2]
                nome = f"{g}_{n}"; F[nome] = dict(pai=pai, pivo=[round(sum((c["de"][0] + c["ate"][0]) / 2 for _, c in P) / len(P), 2), round(alto - .4, 2), round(sum(z) / len(z), 2)]); pai = nome
                for i, _ in P: dono[i] = nome
        self._faixas = dono, F
        return self._faixas

    def solto(self, de, ate, tinta, giro=None, pivo=None): self.caixa("elmo", "cabelo", de, ate, tinta, giro, pivo)


def carrega(nome):
    import importlib.util
    s = importlib.util.spec_from_file_location("cab_" + nome, Path(__file__).with_name(nome + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    A = Cabelo("cab_" + nome); m.monta(A); return A


def tinge(im, cor):
    pal = dict(zip(T, map(hexc, CORES[cor].split()))); im = im.copy(); px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            q = px[x, y]
            if q[3] and q[:3] in pal: px[x, y] = pal[q[:3]] + (255,)
    return im


def folha(nome, destino, cor, pose=None):
    A = carrega(nome); im, _, uv, lado = A.atlas(); geo = A.geometria(None, uv, lado)
    corpo = json.loads((kit.RAIZ / "ref/vanilla_rp/models/entity/humanoid.custom.geo.json").read_text()); g = corpo["minecraft:geometry"][0]
    g["bones"] = [b for b in g["bones"] if b["name"] not in ("hat", "jacket", "leftSleeve", "rightSleeve", "leftPants", "rightPants")]
    P = kit.previa([(corpo, Image.open(kit.RAIZ / "ref/vanilla_rp/steve.png")), (geo, tinge(im, cor))], pose=pose, vistas=(0, 90, 180, 28, 208), centro=26, vao=24, alto=420)
    a = Image.open(kit.RAIZ / f"docs/concept/cabelos/{nome}_1.webp").convert("RGB"); a = a.resize((round(a.width * 420 / a.height), 420))
    S = Image.new("RGB", (max(a.width, P.width), 844), (140, 140, 140)); S.paste(a, (0, 0)); S.paste(P, (0, 424)); S.save(destino)
    print(nome, len(A.cubos), "caixas, atlas", lado)


if __name__ == "__main__":
    folha(sys.argv[1], sys.argv[2], sys.argv[3], json.loads(sys.argv[4]) if len(sys.argv) > 4 else None)
