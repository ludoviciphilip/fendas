"""Rastro largo (0.16.1, peça D): o desenho da faixa em degraus. Pixels cheios, 5 tons, sem sorteio nem meia transparência.

A faixa é um arco visto de cima, com o alto da imagem no meio do arco: a cauda à esquerda, a frente (branca) à direita.
A borda de fora fica sempre no mesmo raio, que é o caminho da ponta; o que muda em degraus é a largura, para dentro.
Cada quadro sai em duas metades, `fora` (a fita da ponta) e `dentro` (os degraus do meio), para a câmera clássica poder
usar só a de fora, fina. O valor de cada pixel é o tom: 0 = vazio, 1 = branco ... 5 = o mais escuro."""
import numpy as np

T = 48          # lado da célula, em px
R0 = 23.0       # raio da borda de fora (o caminho da ponta), em px
ARCOS = (70, 110, 150, 210, 270, 330)
CORTE = .78     # raio que separa as duas metades
# quadros: 0 chegando, 1-4 parada no ar (0,2 s), 5-8 se desfaz de trás para a frente; o gen_vfx soma o vazio
N = 9
SOLTA = (.16, .38, .62, .86)


def _malha():
    y, x = np.mgrid[0:T, 0:T] + .5
    return x - T / 2, T / 2 - y


def arco(A, ate=1.0, solta=0.0):
    """tons de um quadro. `ate`: até onde a frente chegou (0 a 1); `solta`: quanto já se desfez, de trás para a frente"""
    dx, dy = _malha()
    rho = np.hypot(dx, dy) / R0
    phi = np.degrees(np.arctan2(dx, dy))                 # 0 no alto da imagem, positivo para a direita
    u = (phi + A / 2) / A                                # 0 na cauda, 1 na frente
    S = max(4, round(A / 24))                            # degraus largos
    s = np.clip(np.floor(u / ate * S), 0, S - 1)
    us = (s + 1) / S                                     # o degrau: 1/S ... 1
    meio = (s + .5) / S

    # a frente avança em escada na borda de fora e recua por dentro (ponta de lâmina, não um corte reto)
    recuo = np.clip(np.floor((1.0 - rho) / .12), 0, 4) * min(.06, 9 / A)
    dentro_do_arco = (u >= 0) & (u <= ate - recuo) & (rho <= 1.035)

    # idade: 0 na frente, 1 na cauda; os tons mudam de degrau em degrau
    idade = 1 - us
    tom = np.select([idade < .5 / S, idade < .2, idade < .42, idade < .68], [1, 2, 3, 4], 5)

    k = np.zeros((T, T), np.uint8)
    # fita da ponta: da cauda à frente, afinando em degraus
    largo = np.select([meio < .2, meio < .45], [.09, .14], .19)
    fita = dentro_do_arco & (rho >= 1.0 - largo)
    k[fita] = tom[fita]
    k[fita & (rho >= .93) & (tom > 2)] -= 1              # o gume é um tom mais claro
    k[fita & (rho >= .93) & (idade < .3)] = 1

    # degrau do meio: começa depois, separado da fita por um vão
    m = dentro_do_arco & (meio > .28) & (rho < .73) & (rho >= np.where(meio < .55, .63, .56))
    k[m] = np.clip(tom[m] + 1, 2, 5)
    # degrau de dentro: só perto da frente
    d = dentro_do_arco & (meio > .6) & (rho < .50) & (rho >= np.where(meio < .8, .42, .36))
    k[d] = np.clip(tom[d] + 2, 3, 5)
    # a frente junta tudo numa cunha cheia e clara, do cabo à ponta
    cunha = dentro_do_arco & (u >= ate - max(.1, 16 / A) * np.clip((rho - .3) / .7, .25, 1)) & (rho >= .40)
    k[cunha] = np.where(rho[cunha] > .78, 1, np.where(rho[cunha] > .58, 2, 3))

    # vãos de través: cada degrau do meio e de dentro termina num talho vazio
    frac = (u / ate * S) % 1.0
    talho = 1.7 / (np.maximum(rho, .2) * R0 * np.radians(A / S) * ate)
    k[(~cunha) & (rho < CORTE) & (frac > 1 - talho)] = 0

    if solta:
        # pedaços: fatias de meio degrau, cada fileira num momento, sempre a cauda primeiro
        meia = np.floor(u * S * 2)
        fila = np.select([rho >= CORTE, rho >= .53], [0, 1], 2)
        ordem = (meia + .5) / (S * 2) + np.array([0.0, -.12, -.24])[fila] + ((meia.astype(int) * 7 + fila * 3) % 5) * .045
        k[ordem < solta] = 0
        # o que sobra perde os cantos e esfria
        quase = (ordem >= solta) & (ordem < solta + .16) & (k > 0)
        k[quase] = np.clip(k[quase] + 1, 1, 5)
        if solta > .5:
            yy, xx = np.mgrid[0:T, 0:T]
            k[quase & (((xx // 2) + (yy // 2)) % 2 == 0)] = 0
    fora = np.where(rho >= CORTE, k, 0)
    den = np.where(rho < CORTE, k, 0)
    return fora.astype(np.uint8), den.astype(np.uint8)


def estocada(ate=1.0, solta=0.0):
    """o traço da estocada: um fio branco comprido, degraus de cor dos dois lados e a ponta em seta. Frente = alto"""
    y, x = np.mgrid[0:T, 0:T]
    d = np.abs(x + .5 - T / 2)
    u = (T - 1 - y) / (T - 2)                            # 0 na cauda, 1 na ponta
    S = 7
    s = np.clip(np.floor(u / ate * S), 0, S - 1)
    meio = (s + .5) / S
    idade = 1 - (s + 1) / S
    tom = np.select([idade < .1, idade < .25, idade < .48, idade < .72], [1, 2, 3, 4], 5)
    vivo = (u <= ate) & (u >= 0)
    seta = np.floor((ate - u) * T / 3)                   # degraus da ponta, de 3 em 3 px
    k = np.zeros((T, T), np.uint8)
    nucleo = vivo & (d < np.minimum(np.where(meio < .3, 1, 2), seta + 1))
    k[nucleo] = np.clip(tom[nucleo] - 1, 1, 5)
    lado = vivo & (meio > .3) & (d >= 3) & (d < np.minimum(np.where(meio < .6, 5, 6), seta * 2 + 2))
    k[lado] = np.clip(tom[lado] + (d[lado] >= 5), 2, 5)
    fora_ = vivo & (meio > .55) & (d >= 7) & (d < np.minimum(9, seta * 2 - 2))
    k[fora_] = np.clip(tom[fora_] + 1, 3, 5)
    cabeca = vivo & (ate - u < .22) & (d < np.minimum(6, seta * 2 + 1))
    k[cabeca] = np.where(d[cabeca] < 2.5, 1, np.where(d[cabeca] < 4.5, 2, 3))
    frac = (u / ate * S) % 1.0
    k[(~cabeca) & (d >= 3) & (frac > .72)] = 0           # vãos entre os degraus
    k[(~cabeca) & (d < 3) & (meio < .3) & (frac > .6)] = 0
    if solta:
        meia = np.floor(u * S * 2)
        fila = (d >= 3).astype(int)
        ordem = (meia + .5) / (S * 2) - .14 * fila + ((meia.astype(int) * 7 + fila * 3) % 5) * .045
        k[ordem < solta] = 0
        quase = (ordem >= solta) & (ordem < solta + .16) & (k > 0)
        k[quase] = np.clip(k[quase] + 1, 1, 5)
    fora = np.where(d < 3, k, 0)
    den = np.where(d >= 3, k, 0)
    return fora.astype(np.uint8), den.astype(np.uint8)


def quadros(desenha):
    """os N quadros (fora, dentro) de um desenho (ate, solta)"""
    return [desenha(.72, 0)] + [desenha(1.0, 0)] * 4 + [desenha(1.0, p) for p in SOLTA]
