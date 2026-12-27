"""Câmera em perspectiva para as folhas da casa alquímica e do círculo druida (texturas do jogo, luz aproximada).
Posições em coordenadas do desenho: (u, y, v), contínuas (a célula u vai de u a u+1)."""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import vila_kit
import alq_comum as A
from estr_comum import AIR, Build

vila_kit.CROSS = vila_kit.CROSS + ("fungus",)
FUNDO_DIA, FUNDO_NOITE = (146, 156, 170), (52, 62, 76)
BRILHA = ("lantern", "froglight", "shroomlight", "campfire", "amethyst_cluster", "sea_lantern")


class Cena:
    def __init__(self, c, filtro=None):
        self.c = c
        b = Build("cena", *c.g.size)
        W = c.g.size[0]
        for (x, y, z), v in c.g.b.items():
            if v[0] != AIR and (filtro is None or filtro(W - 1 - x, y, z)):
                b.b[x, y, z] = v
        self.quads = list(vila_kit.quads(b))
        w, h, d = c.g.size
        self.luz = np.zeros((w, h, d), np.float32)
        for (u, y, v), e in A.mapa_luz(c).items():
            self.luz[W - 1 - u, y, v] = e

    def quadro(self, olho, alvo, fov=45, larg=900, alt=600, noite=False, fundo=None):
        W = self.c.g.size[0]
        o = np.array([W - olho[0], olho[1], olho[2]], float)
        a = np.array([W - alvo[0], alvo[1], alvo[2]], float)
        f = a - o
        f /= np.linalg.norm(f)
        r = np.cross(f, [0, 1, 0]) if abs(f[1]) < .999 else np.array([-1.0, 0, 0])
        r /= np.linalg.norm(r)
        cima = np.cross(r, f)
        foco = (larg / 2) / math.tan(math.radians(fov) / 2)
        px = (np.arange(larg) + .5 - larg / 2) / foco
        py = (alt / 2 - np.arange(alt) - .5) / foco
        raios = f[None, None] + r[None, None] * px[None, :, None] + cima[None, None] * py[:, None, None]
        img = np.tile(np.array(fundo or (FUNDO_NOITE if noite else FUNDO_DIA), np.float32), (alt, larg, 1))
        zb = np.full((alt, larg), 1e9)
        # o vidro colorido é translúcido: desenha por último, do fundo para a frente, sem tampar o que há atrás
        def longe(q):
            return -np.linalg.norm(np.array(q[2], float) + (np.array(q[3]) + np.array(q[4])) / 2 - o)
        ordem = [q for q in self.quads if "stained_glass" not in q[0]] + sorted((q for q in self.quads if "stained_glass" in q[0]), key=longe)
        for n, face, qo, qu, qv, sh, uv in ordem:
            qo, qu, qv = np.array(qo, float), np.array(qu, float), np.array(qv, float)
            cantos = np.array([qo, qo + qu, qo + qv, qo + qu + qv]) - o
            z = cantos @ f
            if (z < .05).all():
                continue
            if (z < .05).any():
                x0, x1, y0, y1 = 0, larg, 0, alt
            else:
                sx = cantos @ r / z * foco + larg / 2
                sy = alt / 2 - cantos @ cima / z * foco
                x0, x1 = max(0, int(sx.min())), min(larg, int(sx.max()) + 2)
                y0, y1 = max(0, int(sy.min())), min(alt, int(sy.max()) + 2)
            if x0 >= x1 or y0 >= y1:
                continue
            nrm = np.cross(qu, qv)
            lu, lv = qu @ qu, qv @ qv
            if lu < 1e-9 or lv < 1e-9:
                continue
            d = raios[y0:y1, x0:x1]
            den = d @ nrm
            den = np.where(np.abs(den) < 1e-9, 1e-9, den)
            t = ((qo - o) @ nrm) / den
            P = d * t[..., None] + (o - qo)
            s = P @ qu / lu
            q = P @ qv / lv
            m = (t > .05) & (s >= -1e-4) & (s <= 1.0001) & (q >= -1e-4) & (q <= 1.0001) & (t < zb[y0:y1, x0:x1] - 1e-5)
            if not m.any():
                continue
            rot = face.endswith("*")
            T = vila_kit.tex(n, face.rstrip("*"))
            th, tw = T.shape[:2]
            a1 = uv[0] + s * (uv[2] - uv[0])
            a2 = uv[1] + q * (uv[3] - uv[1])
            if rot:
                a1, a2 = a2, a1
            cor = T[(a2 * th).astype(int).clip(0, th - 1), (a1 * tw).astype(int).clip(0, tw - 1)]
            vidro = "glass" in n
            translucido = "stained_glass" in n
            m &= cor[..., 3] > (100 if not vidro else 60)
            if not m.any():
                continue
            rgb = cor[..., :3][m]
            brilha = any(k in n for k in BRILHA)
            if "water" in n:
                rgb = rgb * .45 + np.array([20, 34, 46]) * .55
            if brilha:
                rgb = rgb * 1.15
            else:
                # luz da célula do lado de onde se olha
                nn = nrm / np.linalg.norm(nrm)
                if nn @ (o - qo) < 0:
                    nn = -nn
                pm = (d * t[..., None] + o)[m] + nn * .08
                ci = np.floor(pm).astype(int)
                for k in range(3):
                    ci[:, k] = ci[:, k].clip(0, self.luz.shape[k] - 1)
                l = (self.luz[ci[:, 0], ci[:, 1], ci[:, 2]] / 15)[:, None]
                if noite:
                    rgb = rgb * sh * (np.array([.40, .46, .58]) + l ** 1.6 * np.array([.85, .62, .38]))
                else:
                    rgb = rgb * sh * (.82 + .3 * l)
            parte = img[y0:y1, x0:x1]
            if translucido:
                alfa = np.clip(cor[..., 3][m] / 255 * .72, 0, .9)[:, None]
                parte[m] = parte[m] * (1 - alfa) + rgb * alfa
            else:
                parte[m] = rgb
                zb[y0:y1, x0:x1][m] = t[m]
        return Image.fromarray(img.clip(0, 255).astype(np.uint8))


def orbita(alvo, yaw, pitch, dist):
    """olho em volta do alvo; yaw 0 = de frente (v menor), positivo = câmera vai para a esquerda da imagem"""
    y, p = math.radians(yaw), math.radians(pitch)
    return (alvo[0] - math.sin(y) * math.cos(p) * dist, alvo[1] + math.sin(p) * dist, alvo[2] - math.cos(y) * math.cos(p) * dist)


def folha(path, linhas, larg=1560):
    """linhas = [(rótulo, [imagens])]; todas as imagens de uma linha com a mesma altura"""
    prontas = []
    for rot, ims in linhas:
        h = min(i.height for i in ims)
        ims = [i.resize((int(i.width * h / i.height), h), Image.LANCZOS) for i in ims]
        w = sum(i.width for i in ims) + 6 * (len(ims) - 1)
        s = Image.new("RGB", (w, h), (20, 22, 26))
        x = 0
        for i in ims:
            s.paste(i, (x, 0))
            x += i.width + 6
        if w != larg:
            s = s.resize((larg, int(h * larg / w)), Image.LANCZOS)
        t = Image.new("RGB", (larg, s.height + 16), (20, 22, 26))
        ImageDraw.Draw(t).text((4, 3), rot, fill=(255, 255, 255))
        t.paste(s, (0, 16))
        prontas.append(t)
    out = Image.new("RGB", (larg, sum(s.height + 4 for s in prontas)), (20, 22, 26))
    y = 0
    for s in prontas:
        out.paste(s, (0, y))
        y += s.height + 4
    if out.height > 1590:
        out = out.resize((int(out.width * 1590 / out.height), 1590), Image.LANCZOS)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out.save(path)
    print(path, out.size)
