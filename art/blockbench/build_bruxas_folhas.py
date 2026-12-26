#!/usr/bin/env python3
"""Folha de revisão das moradoras (renderizador de CPU, sem GPU): cada uma de frente, 3/4, lado e costas,
o rosto e quadros dos clipes; as três lado a lado na escala de um jogador (32 unidades).

Rodar: (ulimit -S -v 3000000; /usr/bin/python3 art/blockbench/build_bruxas_folhas.py)
"""
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw

import bandidos_kit as K
import build_bruxas as B
import build_dis_desbotados as D

HERE = Path(__file__).resolve().parent
PREV = HERE / "previews"
FUNDO = (132, 136, 142)
ALVO = HERE.parent.parent / "docs/concept/folha_irma_hag.jpg"


def atlas(m):
    """pinta o atlas como o write do kit, sem gravar o modelo"""
    rects, _ = D.pack(m)
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    aceso = set()
    for i, c in enumerate(m.cubes):
        for f in D.FACES:
            x, y, w, h = rects[(i, f)]
            for v in range(h):
                for u in range(w):
                    col = c["paint"](f, u, v, w, h)
                    if col is None:
                        continue
                    if len(col) == 2:
                        col = col[0]
                        aceso.add((x + u, y + v))
                    img.putpixel((x + u, y + v), tuple(col) + (255,))
    a = np.asarray(img).astype(np.float32)
    luz = np.zeros((256, 256), bool)
    for x, y in aceso:
        luz[y, x] = True
    return rects, a, luz


def pose_em(m, clip, k):
    frames = m.clips[clip][2]
    return frames[min(len(frames) - 1, int(k * (len(frames) - 1)))][1]


def render(m, dados, pose, yaw, pitch=6, escala=11, topo=46, meia=13):
    rects, tex, luz = dados
    w = m.world(pose)
    iw, ih = int(meia * 2 * escala), int((topo + 2) * escala)
    img = np.tile(np.array(FUNDO, np.float32), (ih, iw, 1))
    zb = np.full((ih, iw), -1e9)
    a, t = math.radians(yaw), math.radians(pitch)
    f = np.array([math.sin(a) * math.cos(t), math.sin(t), -math.cos(a) * math.cos(t)])   # para a câmera
    right = np.array([f[2], 0, -f[0]]) / math.hypot(f[0], f[2])
    up = np.cross(f, right)
    if up[1] < 0:
        up, right = -up, -right
    R = np.array([right, up, f])
    for i, c in enumerate(m.cubes):
        M, tr = w[c["bone"]]
        M, tr = np.array(M), np.array(tr)
        x0, y0, z0 = c["frm"]
        x1, y1, z1 = c["to"]
        sc = np.array(pose.get(c["bone"], {}).get("s", (1, 1, 1)), float)
        piv = np.array(m.bones[c["bone"]]["pivot"], float)
        rot = np.array(D.euler(c["rot"])) if c["rot"] else None
        o = np.array(c["pivot"] or (0, 0, 0), float)

        def mundo(q):
            q = np.array(q, float)
            if rot is not None:
                q = rot @ (q - o) + o
            q = piv + (q - piv) * sc
            return M @ q + tr
        # cantos (cima-esquerda, cima-direita, baixo-esquerda) vistos de fora; frente = -z
        faces = {"north": ((x1, y1, z0), (x0, y1, z0), (x1, y0, z0), .9), "south": ((x0, y1, z1), (x1, y1, z1), (x0, y0, z1), .8),
                 "east": ((x1, y1, z1), (x1, y1, z0), (x1, y0, z1), .7), "west": ((x0, y1, z0), (x0, y1, z1), (x0, y0, z0), .7),
                 "up": ((x1, y1, z1), (x0, y1, z1), (x1, y1, z0), 1.0), "down": ((x1, y0, z0), (x0, y0, z0), (x1, y0, z1), .55)}
        for nome, (p0, pu, pv, sombra) in faces.items():
            O, U, V = R @ mundo(p0), R @ mundo(pu), R @ mundo(pv)
            U, V = U - O, V - O
            px, py = (O[0] + meia) * escala, (topo - O[1]) * escala
            ux, uy, vx, vy = U[0] * escala, -U[1] * escala, V[0] * escala, -V[1] * escala
            det = ux * vy - uy * vx
            if abs(det) < 1e-6:
                continue
            X, Y = [px, px + ux, px + vx, px + ux + vx], [py, py + uy, py + vy, py + uy + vy]
            ax, bx, ay, by = max(0, int(min(X))), min(iw, int(max(X)) + 2), max(0, int(min(Y))), min(ih, int(max(Y)) + 2)
            if ax >= bx or ay >= by:
                continue
            gx, gy = np.meshgrid(np.arange(ax, bx) + .5 - px, np.arange(ay, by) + .5 - py)
            s = (gx * vy - gy * vx) / det
            r = (gy * ux - gx * uy) / det
            z = O[2] + s * U[2] + r * V[2]
            ok = (s >= -1e-6) & (s <= 1 + 1e-6) & (r >= -1e-6) & (r <= 1 + 1e-6) & (z > zb[ay:by, ax:bx] + 1e-6)
            if not ok.any():
                continue
            tx, ty, tw, th = rects[(i, nome)]
            iu = tx + (s * tw).astype(int).clip(0, tw - 1)
            iv = ty + (r * th).astype(int).clip(0, th - 1)
            cor = tex[iv, iu]
            ok &= cor[..., 3] > 100
            k = np.where(luz[iv, iu], 1.08, sombra)
            img[ay:by, ax:bx][ok] = (cor[..., :3] * k[..., None])[ok]
            zb[ay:by, ax:bx][ok] = z[ok]
    return Image.fromarray(img.clip(0, 255).astype(np.uint8))


def junta(ims, rotulo="", larg=1500):
    s = Image.new("RGB", (sum(i.width for i in ims) + 6 * (len(ims) - 1), max(i.height for i in ims) + 16), (28, 30, 34))
    x = 0
    for i in ims:
        s.paste(i, (x, 16))
        x += i.width + 6
    ImageDraw.Draw(s).text((4, 3), rotulo, fill=(255, 255, 255))
    if s.width > larg:
        s = s.resize((larg, int(s.height * larg / s.width)), Image.LANCZOS)
    return s


def empilha(linhas, path):
    W = max(i.width for i in linhas)
    s = Image.new("RGB", (W, sum(i.height for i in linhas) + 6 * len(linhas)), (28, 30, 34))
    y = 0
    for i in linhas:
        s.paste(i, ((W - i.width) // 2, y))
        y += i.height + 6
    if s.height > 1590:
        s = s.resize((int(s.width * 1590 / s.height), 1590), Image.LANCZOS)
    PREV.mkdir(exist_ok=True)
    s.save(path)
    print("folha", path, s.size)


def main():
    todas = []
    for fn in B.MODELOS:
        m = fn()
        dados = atlas(m)
        p0 = pose_em(m, "idle", 0)
        vistas = [render(m, dados, p0, y, escala=10) for y in (0, -35, -90, 180)]
        rosto = render(m, dados, p0, -12, 0, 26, topo=max(c["to"][1] for c in m.cubes if c["name"] == "cabeca") + 7, meia=9)
        rosto = rosto.crop((0, 0, rosto.width, 26 * 18))
        linha1 = vistas + ([Image.open(ALVO).convert("RGB").crop((920, 100, 1300, 800)).resize((252, 470))] if m.stem == "bruxa_candeia" else [])
        clips = [render(m, dados, pose_em(m, c, k), -55, 8, 7) for c, k in (("idle", .5), ("falar", .15), ("falar", .65), ("mexer", 0), ("mexer", .33), ("mexer", .66))]
        empilha([junta(linha1, m.stem + ": frente, 3/4, lado, costas"), junta([rosto] + clips, "rosto | idle, falar x2, mexer x3")], PREV / f"{m.stem}.png")
        todas.append(render(m, dados, p0, -20, 6, 10, topo=46, meia=12))
    empilha([junta(todas, "Zulmira | Vó Candeia | Taboa (mesma escala)")], PREV / "bruxas_juntas.png")


if __name__ == "__main__":
    main()
