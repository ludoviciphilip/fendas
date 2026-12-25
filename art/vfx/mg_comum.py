"""Traço comum dos efeitos mg_ (não começa com magia_ para o carregador do gen_vfx não o tratar como módulo de efeitos)."""
import math
import numpy as np
from PIL import Image

TAU = math.tau


class Kit:
    def __init__(self, V):
        self.V = V
        h = V.h
        self.ALVORADA = h("fffbe8 ffe29a ffab5e e8604c a12f45 3d1430")
        self.AMPARO = h("ffffff f4f8ff cfe0f5 d8c894 8f7f5e 3b3444")
        self.OSSO = h("fffef2 ece6c8 c8bf98 8f8668 5a5443 2a2822")
        self.ELO = h("fff0f4 ff9ab8 e0406e 9a1a4c 560d34 240418")
        self.MUDEZ = h("ffffff ded4f2 a994cc 74609c 463866 1e1630")
        self.PEDRA = h("f4f2ea c9c4b6 9e998c 767268 524f49 2c2a28")
        self.BRONZE = h("fffdf0 ffe9ac ffc35c c98a2e 7a4e20 2e1c10")
        self.ECO = h("ffffff e2f0ff a9cbff 6a92e8 3f5ab0 1c2456")
        self.CASCA = h("f0d9a8 c79a63 946a3e 6b4826 472d18 25160c")
        self.SEIVA = h("ffffff eaffc0 b4f48c 63d45a 2f8a3c 14401f")
        self.LILAS = h("ffffff efe4ff cbb0ff 9a7ae0 6449ac 2a1c50")

    # ---------------- desenho ----------------
    def tela(self, w, h_):
        return self.V.Tela(w, h_)

    def pinta(self, t, pal, some=0.0, seed=1, borda=True, bloco=2, rim=0.0, clara=None):
        """heat -> pixels. `rim` acende o contorno (borda clara num miolo escuro); `some` esfarela em blocos"""
        c = np.asarray(t.im).astype(float) / 255 if hasattr(t, "im") else np.array(t, float)
        m = c > 0
        if rim:
            dentro = m.copy()
            dentro[1:] &= m[:-1]; dentro[:-1] &= m[1:]; dentro[:, 1:] &= m[:, :-1]; dentro[:, :-1] &= m[:, 1:]
            c = np.where(m & ~dentro, np.maximum(c, rim), c)
        if borda:
            viz = np.zeros_like(m)
            viz[1:] |= m[:-1]; viz[:-1] |= m[1:]; viz[:, 1:] |= m[:, :-1]; viz[:, :-1] |= m[:, 1:]
            c = np.where(viz & ~m, .08, c)
        if some > 0:
            H, W = c.shape
            r = np.random.default_rng(seed).random((H // bloco + 1, W // bloco + 1)).repeat(bloco, 0).repeat(bloco, 1)[:H, :W]
            c = np.where(r < some, 0, c)
        return self.V.pinta(np.clip(c, 0, 1), pal)

    def junta(self, base, *camadas):
        out = base.copy()
        for q in camadas:
            out.alpha_composite(q)
        return out

    def vazio(self, w, h_):
        return Image.new("RGBA", (w, h_))

    def fim(self, quadros):
        return quadros + [Image.new("RGBA", quadros[0].size)]

    def linha(self, t, pts, larg, v=None, miolo=True):
        """traço de três tons que afina até a ponta: borda, corpo e fio quente"""
        n = len(pts) - 1
        for i in range(n):
            g = larg * (1 - .75 * i / max(1, n))
            a, b = pts[i], pts[i + 1]
            for k, val in ((1, .45), (.62, .7), (.26, 1.0)):
                if k < .5 and not miolo:
                    continue
                t.linha([a, b], val if v is None else v * val, max(1, round(g * k)))
                if g * k > 2:
                    t.disco(b[0], b[1], g * k / 2 - .5, val if v is None else v * val)

    def giro_pts(self, cx, cy, pts, ang):
        c, s = math.cos(ang), math.sin(ang)
        return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]

    def caco(self, t, x, y, r, ang, v=.7, brilho=True):
        p = self.giro_pts(x, y, [(0, -r * 1.6), (r * .7, r * .3), (-r * .55, r * .8)], ang)
        t.poli(p, v)
        if brilho:
            t.linha([p[0], p[1]], 1.0)

    def vulto(self, t, v=.55):
        """silhueta de jogador 32x64 (proporções do Minecraft)"""
        t.poli([(10, 2), (21, 2), (21, 15), (10, 15)], v)
        t.poli([(10, 16), (21, 16), (21, 39), (10, 39)], v)
        t.poli([(4, 16), (8, 16), (8, 38), (4, 38)], v)
        t.poli([(23, 16), (27, 16), (27, 38), (23, 38)], v)
        t.poli([(10, 40), (15, 40), (15, 62), (10, 62)], v)
        t.poli([(17, 40), (21, 40), (21, 62), (17, 62)], v)

    # ---------------- peças do modelo ----------------
    def placa(self, nome, larg, alt, uv, tam, pos=(0, 0, 0), giro=0, pai="raiz", inclina=0, espelha=False, rola=0):
        """placa em pé com um recorte da folha: uv = canto, tam = (w, h) no atlas; pos = base no meio"""
        x, y, z = pos
        face = {"uv": [uv[0] + tam[0], uv[1]], "uv_size": [-tam[0], tam[1]]} if espelha else {"uv": list(uv), "uv_size": list(tam)}
        return {"name": nome, "parent": pai, "pivot": list(pos), "rotation": [inclina, giro, rola],
                "cubes": [{"origin": [x - larg / 2, y, z], "size": [larg, alt, 0], "uv": {"north": face}}]}

    def osso(self, nome, pai="raiz", pivot=(0, 0, 0), giro=(0, 0, 0)):
        return {"name": nome, "parent": pai, "pivot": list(pivot), "rotation": list(giro)}

    def cruz(self, larg, alt, W, H, y=0, n=2, pai="raiz", prefixo="p"):
        return [self.placa(f"{prefixo}{i}", larg, alt, (0, 0), (W, H), (0, y, 0), i * 180 / n, pai) for i in range(n)]

    def nasce_morre(self, dura, ent=.22, sai=.3):
        """escala de quem fica em laço: cresce ao nascer e encolhe antes de sumir"""
        s = dura / 20
        return f"math.min(1.0, query.life_time / {ent}) * math.clamp(({s} - query.life_time) / {sai}, 0.0, 1.0)"

    def voa(self, quadros, larg, alt, W, H, dura, ponta=.5, laco=14, n=3):
        """o script leva pelo ar: o alto da textura aponta para onde vai; `ponta` = fração do comprimento à frente da entidade"""
        RAIZ = self.V.RAIZ
        return dict(quadros=quadros, laco=laco, tam=(W, H), dura=dura, longo=True, bones=[
            RAIZ, self.osso("deita", giro=(90, 0, 0))]
            + [self.placa(f"p{i}", larg, alt, (0, 0), (W, H), (0, -alt * (1 - ponta), 0), i * 180 / n, "deita") for i in range(n)],
            anim={"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0]}})

    def liame(self, quadros, larg, W, H, dura, n=12):
        """fio entre dois pontos: n elos de 1 bloco; `fendas:longe` diz a distância e a sobra de cada um some"""
        ossos = [self.V.RAIZ, self.osso("deita", giro=(90, 0, 0))]
        anim = {"deita": {"rotation": ["query.property('fendas:inclina')", 0, 0],
                          "scale": [1.0, "query.property('fendas:longe') / math.max(1.0, math.round(query.property('fendas:longe')))", 1.0]}}
        for i in range(n):
            ossos.append(self.osso(f"e{i}", "deita", (0, i * 16, 0)))
            ossos += [self.placa(f"e{i}_{k}", larg, 16, (0, 0), (W, H), (0, i * 16, 0), k * 90, f"e{i}") for k in range(2)]
            anim[f"e{i}"] = {"scale": f"(query.property('fendas:longe') > {i + .5}) ? 1.0 : 0.0"}
        return dict(quadros=quadros, laco=12, tam=(W, H), dura=dura, longo=True, bones=ossos, anim=anim)


def carrega(V):
    return Kit(V)
