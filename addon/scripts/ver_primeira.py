#!/usr/bin/python3
"""Prévia das armas em 1ª pessoa, com a câmera calibrada por prints do Luis (0.13.39, erro de uns 3% da tela).
ver_primeira.py saida.png nome[,nome...]        desenha cada arma de ARMAS no quadro 16:9, com a cruz da mira.
ver_primeira.py --tira saida.png arcos|vapor|antigas   tira do gesto inteiro, em movimento, a partir do pacote gerado (fp_cena.py),
                                                       já com o desvio de 0,21 do cliente. Gere antes os pacotes (FENDAS_ADDON_ROOT)."""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw
import gen_armas as g
from render_geo import rot_matrix as rm
CAM, FOCO = np.array([-1.054, 22.617, -2.584]), .803


def desenha(nome, W=480, H=270):
    A = g.ARMAS[nome]
    alvo, cima, face, vira = g.pose1(A)
    e = g.escala1(A)
    geo = json.load(open(g.RP / f"models/entity/fendas_arma_{nome}.geo.json"))["minecraft:geometry"][0]
    tex = np.asarray(Image.open(g.RP / f"textures/entity/armas/{nome}.png").convert("RGBA")).astype(float)
    R = lambda r: rm(-r[0], r[1], -r[2])
    cima = np.array(cima, float); cima /= np.linalg.norm(cima)
    face = np.array(face, float) * vira; face -= cima * (face @ cima); face /= np.linalg.norm(face)
    B = np.column_stack([face, cima, np.cross(face, cima)]); P = np.array(g.PUNHO)
    im = Image.new("RGB", (W, H), (176, 190, 232)); d = ImageDraw.Draw(im); polys = []
    ossos = {b["name"]: b for b in geo["bones"]}
    for b in geo["bones"]:
        for c in b.get("cubes", []) if b["name"] not in ("flecha", "laco") and not b["name"].endswith("_l") else []:
            o, s = np.array(c["origin"], float), np.array(c["size"], float)
            v = np.array([[o[0] + s[0] * i, o[1] + s[1] * j, o[2] + s[2] * k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
            if c.get("rotation"): v = (v - c["pivot"]) @ R(c["rotation"]).T + c["pivot"]
            no = b
            while no["name"] not in ("arma", "mao"):  # peças soltas inclinadas (a inclinação do próprio `arma` já está em B)
                if no.get("rotation"): v = (v - no["pivot"]) @ R(no["rotation"]).T + no["pivot"]
                no = ossos[no["parent"]]
            w = np.array(alvo) + e * (v - P) @ B.T - CAM
            if w[:, 2].min() < 1: continue
            xy = np.column_stack([W / 2 + FOCO * H * w[:, 0] / w[:, 2], H / 2 - FOCO * H * w[:, 1] / w[:, 2]])
            for f, q, l in (("west", (0, 1, 3, 2), .9), ("east", (4, 5, 7, 6), .9), ("down", (0, 1, 5, 4), .6), ("up", (2, 3, 7, 6), 1.1), ("north", (0, 2, 6, 4), .75), ("south", (1, 3, 7, 5), .75)):
                if f not in c["uv"]: continue
                u = c["uv"][f]; x0, y0 = u["uv"]; x1, y1 = x0 + u["uv_size"][0], y0 + u["uv_size"][1]
                t = tex[int(min(y0, y1)):max(int(max(y0, y1)), int(min(y0, y1)) + 1), int(min(x0, x1)):max(int(max(x0, x1)), int(min(x0, x1)) + 1)].reshape(-1, 4)
                t = t[t[:, 3] > 0]
                if len(t): polys.append((w[list(q), 2].mean(), [tuple(xy[i]) for i in q], tuple(int(min(255, z * l)) for z in t[:, :3].mean(0))))
    for _, p, c in sorted(polys, key=lambda t: -t[0]): d.polygon(p, fill=c)
    d.line((W / 2 - 6, H / 2, W / 2 + 6, H / 2), fill=(120, 90, 0)); d.line((W / 2, H / 2 - 6, W / 2, H / 2 + 6), fill=(120, 90, 0)); d.text((5, 4), f"{nome} x{e}", fill=(0, 0, 0))
    return im


# ------------------------------------------------------------------ tiras em movimento
ARCOS = [("arco_comum", 20), ("arco_curto", 10), ("arco_longo", 30), ("asa_osso", 18), ("arco_roldanas", 36)]
_TIRO = (0, .03, .06, .1, .16, .24, .34, .5)


def _rec(d): return (0, .15, .4, d * .35, d * .55, d * .75, d - .15, d + .05)


VAPOR = [("revolver_engrenagens", "vd_rv_tiro", _TIRO), ("revolver_engrenagens", "vd_rv_descarga", (0, .04, .15, .3, .5, .7, .75, 1.05)), ("revolver_engrenagens", "vd_rv_recarga", _rec(3.0)),
         ("besta_manivela", "vd_bs_tiro", _TIRO), ("besta_manivela", "vd_bs_recarga", _rec(2.5)), ("arpao_vapor", "vd_ar_tiro", _TIRO), ("arpao_vapor", "vd_ar_recarga", _rec(6.0)),
         ("morteiro_mao", "vd_mo_tiro", _TIRO), ("morteiro_mao", "vd_mo_recarga", _rec(3.5))]
ANTIGAS = [("mosquete", "g_tiro", _TIRO), ("mosquete", "g_recarga", _rec(2.2)), ("rifle_bobina", "g_tiro", _TIRO), ("repetidor", "g_tiro", _TIRO),
           ("bacamarte", "b_tiro", _TIRO), ("orgao", "o_tiro", _TIRO), ("pistola", "p_tiro", _TIRO), ("pistola", "p_recarga", _rec(1.2))]
TW, TH = 195, 110


def tira(saida, qual):
    import fp_cena as F
    pac = F.Pacote(g.RP)
    linhas = []
    if qual == "arcos":
        for nome, ticks in ARCOS:
            c = F.Cena(pac, nome)
            uso, quadros = [0.0], []

            def anda(seg, puxando):
                for _ in range(max(1, round(seg * 60))):
                    uso[0] = uso[0] + 20 / 60 if puxando else 0.0
                    c.passo(1 / 60, uso=uso[0] if puxando else None)

            def foto(rotulo, clipe=None, tc=0.0):
                quadros.append(F.desenha(c.faces(F.corpo(pac, clipe, tc, 1 if clipe else 0, c.e)), TW, TH, f"{nome} {rotulo}"))

            anda(.2, False); foto("parado")
            anda(.15, True); foto("puxa .15s", "ar_puxa", .15)
            anda(.2, True); foto("puxa .35s", "ar_puxa", .35)
            anda(ticks / 20, True); foto("cheio", "ar_puxa", .5)
            anda(.03, True); foto("cheio +2q")
            anda(.04, False); foto("solta .04s", "ar_solta", .04)
            anda(.08, False); foto("solta .12s", "ar_solta", .12)
            anda(.4, False); foto("depois", "ar_solta", .5)
            linhas.append(quadros)
    else:
        import vapor_jogo
        ACT = vapor_jogo.atos()
        vapor = qual == "vapor"
        for nome, clipe, ts in VAPOR if vapor else ANTIGAS:
            c = F.Cena(pac, nome)
            for _ in range(3): c.passo(1 / 60)
            agora, quadros = 0.0, []
            dur = pac.anims["animation.fendas." + clipe]["animation_length"]
            for i, t in enumerate(ts):
                while agora < t - 1e-6:
                    c.passo(1 / 60, ACT[clipe] if vapor else 0, 1 if vapor else 0)
                    agora += 1 / 60
                # as armas a vapor têm o corpo parado em 1ª pessoa; nas antigas o gesto é o do corpo
                corpo = clipe if not vapor and i and t <= dur else None
                quadros.append(F.desenha(c.faces(F.corpo(pac, corpo, t, min(1, t / .12), c.e)), TW, TH, f"{nome[:9]} {clipe.split('_', 1)[1][:8]} {t:.2f}"))
            linhas.append(quadros)
    S = Image.new("RGB", (8 * (TW + 3), len(linhas) * (TH + 4)))
    for j, quadros in enumerate(linhas):
        for i, q in enumerate(quadros): S.paste(q, (i * (TW + 3), j * (TH + 4)))
    S.save(saida)


if __name__ == "__main__":
    if sys.argv[1] == "--tira":
        tira(sys.argv[2], sys.argv[3])
        sys.exit()
    N = sys.argv[2].split(","); S = Image.new("RGB", (4 * 484, (len(N) + 3) // 4 * 274))
    for i, n in enumerate(N): S.paste(desenha(n), (i % 4 * 484, i // 4 * 274))
    S.save(sys.argv[1])
