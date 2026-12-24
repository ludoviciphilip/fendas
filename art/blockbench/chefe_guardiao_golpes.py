"""Golpes da luta grande do Guardião de Gelo (fendas:acao 6 a 17). Só clipes: geometria e textura são
as de chefe_guardiao.py. Mãos, eixo da lâmina (sa) e fio (sb) são dados no MUNDO (frente = -Z, direita
do chefe = +X) e convertidos para o espaço do tronco quadro a quadro."""
import math

import bandidos_kit as K
import chefes_kit as C
from bandidos_kit import add, sub, track, unit
from build_dis_desbotados import mt, mv

TAU = math.tau
# instantes do contrato fora da grade de 1/24 ganham chave própria
INSTANTES = (.15, .2, .4, .55)


def clips(m, pf, base):
    piv = m.bones["body"]["pivot"]

    def to_world(q):
        R, p = K.rot(*q["body_r"]), q["body_p"]
        out = dict(q)
        for k in ("rh", "lh"):
            out[k] = add(add(piv, mv(R, sub(q[k], piv))), p)
        for k in ("sa", "sb"):
            out[k] = mv(R, q[k])
        return out

    def to_body(q):
        R, p = mt(K.rot(*q["body_r"])), q["body_p"]
        out = dict(q)
        for k in ("rh", "lh"):
            out[k] = add(piv, mv(R, sub(sub(q[k], p), piv)))
        for k in ("sa", "sb"):
            out[k] = mv(R, unit(list(q[k])))
        return out

    def posefn(q, prev):
        q = to_body(q)
        pose = pf(q, prev)
        # ombreiras: além de girar, saltam do ombro (gelo estalando)
        for side, k, s in (("r", "jr", 1), ("l", "jl", -1)):
            if q[k]:
                pose[f"pauldron_{side}"]["p"] = [s * q[k], q[k] * .6, 0]
        return pose

    G = to_world(dict(base, sink=0.0, jr=0.0, jl=0.0))

    def P(y=0.0, z=0.0, x=0.0, br=(-5, 0, 0), **kw):
        return dict(body_r=list(br), body_p=[x, y, z], **kw)

    def seq(keys, lift=0.0):
        """cada chave herda a anterior; a primeira herda a guarda."""
        full, cur = [], {}
        for k in keys:
            cur = {**cur, **k[1]}
            full.append((k[0], dict(cur), *k[2:]))
        return lambda t: track(G, full, t, step_lift=lift)

    def shake(q, t, k, amp=1.0, f=12.0):
        """tremor de esforço: alterna a cada dois quadros."""
        if k <= 0:
            return q
        a = amp * k * math.sin(TAU * f * t + .7)
        b = amp * k * math.sin(TAU * f * .73 * t + 2.0)
        q["rh"] = add(q["rh"], [.35 * a, .25 * b, 0])
        q["lh"] = add(q["lh"], [-.35 * a, .25 * b, 0])
        q["body_r"] = add(q["body_r"], [.8 * b, .6 * a, 0])
        q["head_r"] = add(q["head_r"], [1.6 * a, 1.2 * b, 0])
        q["pr"] = add(q["pr"], [0, 0, 2.0 * a])
        q["pl"] = add(q["pl"], [0, 0, -2.0 * b])
        return q

    def ramp(t, a, b):
        return min(1.0, max(0.0, (t - a) / (b - a)))

    g = {}
    ABERTO = dict(rf=[4.0, 0, -4.0], lf=[-4.0, 0, 4.0])

    # ---------- 6/7. esmaga: os braços sobem abertos em Y e os dois descem juntos (marreta dupla)
    agacha = P(-3.6, 0, br=(-19, 0, 0), head_r=[13, 0, 0], rh=[18, 17, -13], lh=[-18, 17, -13], sa=[.25, -.45, -.86],
               plant=0, core=.85, **ABERTO)
    sobe = P(-1.6, .8, br=(-2, 0, 0), head_r=[0, 0, 0], rh=[23, 40, -10], lh=[-23, 40, -10], sa=[.55, .5, -.65],
             rp=[1, -.6, .2], lp=[-1, -.6, .2], core=1.2, pr=[0, 0, 14], pl=[0, 0, -14])
    alto = P(.3, 1.6, br=(11, 0, 0), head_r=[-12, 0, 0], rh=[24, 51, -3], lh=[-23.5, 51, -4], sa=[.36, .9, .24],
             sb=[1, -.4, 0], rp=[1, -.3, .1], lp=[-1, -.3, .1], core=1.55, pr=[0, 0, 26], pl=[0, 0, -26])
    alto2 = dict(alto, **P(.8, 2.4, br=(16, 0, 0), head_r=[-16, 0, 0], rh=[24, 52, -1], lh=[-23.5, 52, -2], core=1.7))
    sm_k = seq([(0, g), (7 / 24, agacha), (13 / 24, sobe, "in"), (17 / 24, alto, "out"), (.9, alto2, "out")])

    def windup_esmaga(t):
        return shake(sm_k(t), t, ramp(t, .68, .76) * (1 - ramp(t, .82, .9)), .9)

    meio = P(-1.5, -1.0, br=(-10, 0, 0), head_r=[2, 0, 0], rh=[17, 42, -21], lh=[-16, 40, -20], sa=[.3, .45, -.84],
             sb=[1, 0, 0], rp=[1, -.5, .3], lp=[-1, -.5, .3], core=1.6, pr=[0, 0, 10], pl=[0, 0, -10])
    bate = P(-7.8, -4.2, br=(-40, 0, 0), head_r=[30, 0, 0], rh=[14.5, 9.5, -25], lh=[-15, 7.0, -22], sa=[.08, -.22, -.97],
             plant=1, rp=[1, .2, .5], lp=[-1, .2, .5], core=1.35, pr=[-10, 0, 6], pl=[-10, 0, -6])
    fundo = dict(bate, **P(-9.0, -4.6, br=(-44, 0, 0), head_r=[33, 0, 0], rh=[15, 9, -25], lh=[-15.5, 6.8, -22],
                           core=1.1, pr=[-16, 0, 2], pl=[-16, 0, -2]))
    volta = dict(bate, **P(-7.4, -3.8, br=(-36, 0, 0), head_r=[18, 0, 0], rh=[15, 10, -24], lh=[-15, 7.8, -21], core=.9,
                           pr=[-6, 0, 0], pl=[-6, 0, 0]))
    ca = dict(volta, **P(-8.0, -3.8, br=(-38, 0, 0), head_r=[22, 0, 0], core=.75))
    esmaga = seq([(0, sm_k(.9)), (2 / 24, meio, "in"), (.15, bate, "lin"), (5 / 24, fundo, "out"), (9 / 24, volta),
                  (.6, ca)])

    # ---------- 8/9. varrida rasteira da direita para a esquerda (à frente em 0,15)
    larga = dict(rf=[4.0, 0, 5.0], lf=[-4.0, 0, -5.0])
    junta = P(-2.4, 0, br=(-12, -18, 0), head_r=[6, 14, 0], rh=[20, 18, -8], lh=[-14, 23.5, -15], sa=[.75, -.45, -.48],
              sb=[0, 1, 0], plant=0, core=1.15, **larga)
    armada = P(-5.6, 1.2, br=(-17, -50, -4), head_r=[10, 42, 0], rh=[19, 15, 10], lh=[-9, 23.5, -20], sa=[.55, -.28, .79],
               rp=[1, -.2, .7], lp=[-1, -.6, 0], core=1.4, pr=[0, 0, 8])
    armada2 = dict(armada, **P(-6.6, 1.8, br=(-20, -56, -5), head_r=[12, 48, 0], rh=[18, 15, 12.5], lh=[-8, 23.5, -20],
                               sa=[.45, -.27, .85], core=1.6))
    wv_k = seq([(0, g), (7 / 24, junta), (13 / 24, armada, "out"), (.7, armada2, "out")], lift=2.0)

    def windup_varre(t):
        return shake(wv_k(t), t, ramp(t, .5, .58) * (1 - ramp(t, .62, .7)), .7)

    lado = P(-6.6, -1.0, br=(-22, -20, -3), head_r=[14, 18, 0], rh=[24, 13, -8], lh=[-16, 22, -12], sa=[.98, -.2, -.05],
             sb=[0, 1, 0], rp=[1, -.4, .5], core=1.7)
    frente = P(-7.0, -3.0, br=(-27, 10, 0), head_r=[18, -8, 0], rh=[9, 13, -22], lh=[-19, 22, -2], sa=[-.12, -.24, -.96],
               rp=[1, -.3, .3], core=1.8, pr=[-6, 0, 0])
    cruza = P(-7.0, -3.0, br=(-26, 34, 3), head_r=[16, -27, 0], rh=[-3, 16, -22], lh=[-21, 23, 5], sa=[-.9, -.22, -.38],
              rp=[1, -.5, 0], lp=[-1, -.3, .7], pl=[0, 0, -8])
    fim_v = P(-6.0, -2.4, br=(-22, 50, 5), head_r=[10, -40, 0], rh=[-10, 18, -17], lh=[-18, 24, 12], sa=[-.86, -.16, .48],
              core=1.2)
    repousa = dict(fim_v, **P(-6.8, -2.6, br=(-27, 46, 5), head_r=[20, -34, 0], rh=[-9, 15, -18], lh=[-19, 20, 10],
                              sa=[-.88, -.42, .22], core=.8, pr=[-8, 0, 0], pl=[-8, 0, 0]))
    varre = seq([(0, wv_k(.7)), (2 / 24, lado, "in"), (.15, frente, "lin"), (5 / 24, cruza, "lin"),
                 (8 / 24, fim_v, "out"), (.6, repousa, "io")])

    # ---------- 10/11. aríete: ombro esquerdo à frente, desliza sobre o gelo
    ariete = P(-8.0, -5.0, br=(-37, -46, 19), head_r=[28, 40, -14], rh=[21, 21, 11], lh=[-1, 15, -25], sa=[.34, -.3, .89],
               sb=[0, 1, 0], plant=0, rf=[3.0, 0, 8.0], lf=[-2.0, 0, -9.0], lfy=4, rfy=-34, rp=[1, -.2, .7],
               lp=[-1, -.5, -.2], core=1.5, pl=[0, 0, 12], pr=[0, 0, 6], rknee=[.25, 0, -1], lknee=[-.25, 0, -1])
    recuo = P(-4.0, 2.6, br=(3, -18, -3), head_r=[2, 16, 0], rh=[19, 24, 2], lh=[-15, 27, -10], sa=[.5, -.5, -.3],
              rf=[2.4, 0, 6.0], lf=[-2.0, 0, -4.0], rfy=-20, core=1.0, pl=[0, 0, -6])
    wd_k = seq([(0, g), (8 / 24, recuo), (15 / 24, ariete, "in"), (.8, ariete)], lift=2.0)

    def windup_desliza(t):
        return shake(wd_k(t), t, ramp(t, .62, .68) * (1 - ramp(t, .72, .8)), .9)

    def desliza(t):
        q = dict(wd_k(.8))
        a = TAU * t / .8
        s1, s2, s4 = math.sin(a), math.sin(2 * a), math.sin(4 * a)
        q["body_p"] = add(q["body_p"], [.5 * s1, .55 * s2, .6 * s4 * .5])
        q["body_r"] = add(q["body_r"], [1.8 * s2, 1.5 * s1, 1.2 * s1])
        q["head_r"] = add(q["head_r"], [-1.6 * s2, -1.2 * s1, 0])
        q["rh"] = add(q["rh"], [.3 * s1, .9 * math.sin(2 * a - .9) + .9 * math.sin(.9), .4 * s4])
        q["lh"] = add(q["lh"], [0, .5 * s2, .5 * s1])
        q["pl"] = add(q["pl"], [0, 0, 4.0 * s4])
        q["pr"] = add(q["pr"], [0, 0, 3.0 * s2])
        return q

    # ---------- 12. pisão: joelho direito ao peito e pisa em 0,55
    pesa = P(-2.0, .4, -3.2, br=(-9, 6, -6), head_r=[8, -4, 4], rh=[21, 23, -7], lh=[-21, 26, -6], sa=[.6, -.5, -.62],
             plant=0, core=1.15)
    ergue = P(-.6, 1.2, -4.0, br=(5, 8, -9), head_r=[2, -6, 6], rh=[24, 31, -5], lh=[-24, 34, -4], sa=[.82, .1, -.56],
              rp=[1, -.8, .3], lp=[-1, -.8, .3], rf=[3.4, 16.0, -9.0], rfp=14, rknee=[.45, 0, -1], core=1.45,
              pr=[0, 0, 14], pl=[0, 0, -14])
    topo = dict(ergue, **P(.2, 2.4, -4.4, br=(15, 10, -11), head_r=[-8, -8, 8], rf=[3.8, 19.0, -10.0], rfp=20,
                           rh=[24, 33, -4], lh=[-24, 36, -3], core=1.6))
    pisa = P(-7.6, -3.4, .6, br=(-28, -5, 3), head_r=[20, 4, -2], rh=[23, 17, -10], lh=[-22, 17, -10], sa=[.6, -.5, -.62],
             rf=[3.0, 0, -8.0], rfp=0, core=1.9, pr=[-16, 0, -4], pl=[-16, 0, 4])
    afunda = dict(pisa, **P(-9.0, -3.6, .8, br=(-34, -6, 4), head_r=[25, 5, -3], rh=[23, 15, -10], lh=[-22, 14.5, -10],
                            core=1.4))
    fica = dict(pisa, **P(-5.4, -3.0, .6, br=(-21, -4, 2), head_r=[12, 3, 0], rh=[22, 18, -10], lh=[-21, 18, -10],
                          core=.9, pr=[-4, 0, 0], pl=[-4, 0, 0]))
    pis_k = seq([(0, g), (5 / 24, pesa), (10 / 24, ergue, "out"), (11 / 24, topo, "out"), (.55, pisa, "in"),
                 (16 / 24, afunda, "out"), (1.0, fica)])

    def pisao(t):
        return shake(pis_k(t), t, ramp(t, .38, .42) * (1 - ramp(t, .46, .5)), .8)

    # ---------- 13. congela: finca o espadão em pé no chão (contato 0,40) e força
    PERNAS = dict(rf=[4.4, 0, 2.0], lf=[-4.4, 0, -2.0])
    FINCA = [0, -.86, -.51]
    vira = P(-1.0, .4, br=(3, 0, 0), head_r=[-6, 0, 0], rh=[6.5, 36, -26], lh=[-6.5, 40, -23], sa=FINCA,
             sb=[1, 0, 0], plant=0, rp=[1, -.2, 0], lp=[-1, -.2, 0], core=1.3, pr=[0, 0, 18], pl=[0, 0, -18], **PERNAS)
    alto_c = dict(vira, **P(.2, .9, br=(8, 0, 0), head_r=[-10, 0, 0], rh=[6.5, 38, -25.5], lh=[-6.5, 42, -22.5], core=1.45))
    finca = P(-6.0, -.6, br=(-11, 0, 0), head_r=[6, 0, 0], rh=[6.6, 29.3, -25.5], lh=[-6.6, 32.5, -23.5], sa=FINCA,
              rp=[1, -.1, -.05], lp=[-1, -.1, -.05], core=1.7, pr=[-8, 0, 8], pl=[-8, 0, -8])
    crava = dict(finca, **P(-8.6, -.8, br=(-17, 0, 0), head_r=[12, 0, 0], rh=[6.6, 24.5, -26.5], lh=[-6.6, 27.5, -24.5],
                            sink=5.0, core=1.9, pr=[-14, 0, 4], pl=[-14, 0, -4]))
    forca = dict(crava, **P(-9.2, -.9, br=(-20, 0, 0), head_r=[17, 0, 0], rh=[6.6, 23.7, -26.5], lh=[-6.6, 26.7, -24.5],
                            sink=5.8, core=1.6))
    con_k = seq([(0, g), (5 / 24, vira), (7 / 24, alto_c, "out"), (.4, finca, "in"), (13 / 24, crava, "out"),
                 (30 / 24, forca), (44 / 24, crava), (2.4, forca)])

    def congela(t):
        k = ramp(t, .55, .8) * (1 - ramp(t, 2.28, 2.4))
        q = shake(con_k(t), t, k, 1.15 + .5 * ramp(t, 1.2, 2.1), 9.0)
        q["core"] += .28 * k * math.sin(TAU * 2.5 * t)
        return q

    # ---------- 14. grito: fecha-se sobre o núcleo e estoura o gelo
    fecha = P(-5.0, -.6, br=(-27, 0, 0), head_r=[24, 0, 0], rh=[12, 21, -22], lh=[-11, 23, -21], sa=[.45, -.55, -.7],
              plant=0, rp=[1, -.5, .2], lp=[-1, -.5, .2], core=.6, pr=[-6, 0, -8], pl=[-6, 0, 8], **ABERTO)
    estoura = P(-1.2, 1.8, br=(16, 0, 0), head_r=[-26, 0, 0], rh=[29, 33, -3], lh=[-29, 33, -3], sa=[.75, .5, -.43],
                rp=[.2, -1, .4], lp=[-.2, -1, .4], core=1.9, pr=[0, 0, 22], pl=[0, 0, -22], jr=2.4, jl=2.4)
    urra = dict(estoura, **P(-2.0, 2.2, br=(19, 0, 0), head_r=[-28, 0, 0], rh=[29, 30, -2], lh=[-29, 30, -2], core=1.7,
                             jr=1.4, jl=1.8))
    assenta = P(-3.0, -.4, br=(-15, 0, 0), head_r=[12, 0, 0], rh=[21, 21, -9], lh=[-21, 21, -9], sa=[.4, -.55, -.73],
                rp=[1, 0, .7], lp=[-1, 0, .7], core=1.3, pr=[0, 0, 4], pl=[0, 0, -4], jr=0.0, jl=0.0)
    gr_k = seq([(0, g), (8 / 24, fecha), (12 / 24, estoura, "in"), (25 / 24, urra), (1.4, assenta)], lift=2.0)

    def grito(t):
        q = gr_k(t)
        k = ramp(t, .48, .54) * (1 - ramp(t, .95, 1.15))
        q = shake(q, t, k, 1.8, 11.0)
        if k > 0:
            q["head_r"] = add(q["head_r"], [0, 7.0 * k * math.sin(TAU * 3.5 * t), 0])
            # estalos secos: o gelo salta em degraus
            q["jr"] += 1.1 * k * (int(t * 12) % 2)
            q["jl"] += 1.1 * k * (int(t * 12 + 1) % 2)
        if t < .34:
            q = shake(q, t, ramp(t, .12, .3), .6, 10.0)
        return q

    # ---------- 15. ofegante: apoiado no espadão e na perna, a brecha
    def ofegante(t):
        a = TAU * t  # duas respirações em 2 s
        br = (1 - math.cos(a)) / 2
        s, meio_t = math.sin(a), math.sin(a / 2)
        q = dict(G)
        q.update(P(-8.6 + 2.6 * br, -1.6 + .9 * br, .9 * meio_t, br=(-41 + 16 * br, 5 + 2 * meio_t, 2),
                   head_r=[-4 + 30 * (1 - br), -9 * meio_t, 6], rh=[14, 21.5 + 1.0 * br, -21],
                   lh=[-15.5, 15.6 + 1.4 * br, -14.5], sa=[.02, -1, -.16], sb=[1, 0, 0], plant=1,
                   rf=[3.6, 0, 4.0], lf=[-3.6, 0, -5.0], rp=[1, -.2, .5], lp=[-1, -.1, .2], core=.55 + .35 * br,
                   pr=[-9 + 11 * br, 0, -5 + 10 * br], pl=[-9 + 11 * br, 0, 5 - 10 * br]))
        return q

    # ---------- 16/17. arranca um bloco do chão com a mão esquerda e arremessa (solta em 0,20)
    DIR = dict(rh=[21, 19, 1], sa=[.55, -.62, .56], sb=[1, 0, 0], plant=0, rp=[1, 0, .7])
    cava = P(-8.2, -3.0, br=(-37, 20, -7), head_r=[24, -14, 0], lh=[-13, 6.5, -20], lp=[-1, .2, .5], core=1.1,
             pl=[-12, 0, 0], **DIR, **{"rf": [3.6, 0, -5.0], "lf": [-3.6, 0, 5.0]})
    puxa = dict(cava, **P(-8.8, -3.2, br=(-40, 18, -8), head_r=[28, -12, 0], lh=[-12.5, 5.6, -20], core=1.4))
    arranca = P(-3.0, .2, br=(-4, 24, 0), head_r=[2, -20, 0], lh=[-25, 30, -11], lp=[-1, -.5, .2], core=1.6,
                pl=[0, 0, -14])
    atras = P(-2.2, 2.0, br=(12, 40, 4), head_r=[-6, -35, 0], lh=[-25, 48, 8], lp=[-1, -.3, -.2], core=1.7,
              pl=[0, 0, -24], rh=[20, 23, -6])
    atras2 = dict(atras, **P(-2.4, 2.4, br=(14, 45, 5), head_r=[-7, -40, 0], lh=[-24, 49, 10], core=1.85))
    we_k = seq([(0, g), (6 / 24, cava), (9 / 24, puxa, "out"), (13 / 24, arranca, "in"), (16 / 24, atras, "out"),
                (.7, atras2, "out")], lift=2.0)

    def windup_estilhaco(t):
        return shake(we_k(t), t, ramp(t, .25, .3) * (1 - ramp(t, .4, .46)), 1.3, 11.0)

    por_cima = P(-2.6, -.4, br=(-2, 6, 0), head_r=[2, -5, 0], lh=[-23, 52, -8], lp=[-1, -.2, -.2], core=1.9,
                 pl=[0, 0, -20], rh=[21, 22, 2])
    solta = P(-5.4, -4.4, br=(-25, -37, -3), head_r=[20, 33, 0], lh=[-8, 36, -34], lp=[-1, -.3, .3], core=1.6,
              pl=[0, 0, -8], rh=[22, 21, 8])
    segue = P(-6.6, -3.6, br=(-32, -40, -4), head_r=[22, 36, 0], lh=[2, 16, -23], lp=[-1, .1, .3], core=1.0,
              pl=[-6, 0, 0], rh=[22, 20, 9])
    pende = dict(segue, **P(-6.0, -3.0, br=(-28, -34, -3), head_r=[14, 30, 0], lh=[1, 14, -21], core=.8))
    estilhaco = seq([(0, we_k(.7)), (2 / 24, por_cima, "in"), (.2, solta, "lin"), (8 / 24, segue, "out"),
                     (.6, pende)])

    lista = {
        "windup_esmaga": (.9, "hold", windup_esmaga, None), "esmaga": (.6, "hold", esmaga, "windup_esmaga"),
        "windup_varre": (.7, "hold", windup_varre, None), "varre": (.6, "hold", varre, "windup_varre"),
        "windup_desliza": (.8, "hold", windup_desliza, None), "desliza": (.8, "loop", desliza, "windup_desliza"),
        "pisao": (1.0, "hold", pisao, None), "congela": (2.4, "hold", congela, None),
        "grito": (1.4, "hold", grito, None), "ofegante": (2.0, "loop", ofegante, None),
        "windup_estilhaco": (.7, "hold", windup_estilhaco, None),
        "estilhaco": (.6, "hold", estilhaco, "windup_estilhaco"),
    }
    grade = C.times
    C.times = lambda L: sorted(set(grade(L)) | {t for t in INSTANTES if t < L})
    try:
        for nome, (L, loop, fn, antes) in lista.items():
            C.bake(m, nome, L, loop, fn, posefn, after=antes)
    finally:
        C.times = grade
    return tuple(lista)
