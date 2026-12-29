"""Foice Lançada (0.16.2): a foice que voa girando, uma por aparência de arma (src/classes/foice.ts, `aparencia`).
Usa o desenho da própria arma em art/armas/<nome>_frente.png quando ele existe; enquanto não existe, um desenho provisório
simples (cabo, colar e lâmina de lado) na cor do material. Nada a ligar no código: basta o desenho com o nome certo e gerar."""
from pathlib import Path
from PIL import Image, ImageDraw

ARMAS = Path(__file__).resolve().parents[1] / "armas"
# nome da aparência -> (desenho da arma, fio, corpo da lâmina, sombra) do provisório
CORES = {
    "madeira": ("foice_madeira", "e0bd82", "b08a52", "6e5232"), "pedra": ("foice_pedra", "c9c9c9", "8f8f8f", "565656"),
    "cobre": ("foice_cobre", "ffb98a", "d97d4c", "87462a"), "ferro": ("foice_ferro", "f4f7f8", "b4bfc4", "66757c"),
    "ouro": ("foice_ouro", "fff6a8", "f2c230", "9a6e14"), "diamante": ("foice_diamante", "d8fffa", "4fdccb", "1f8478"),
    "netherite": ("foice_netherite", "a89aa0", "5a4c52", "2c2428"), "ceifa": ("ceifa_inverno", "ffffff", "a8e6f6", "3f7f9e"),
    "estrelas": ("colheita_estrelas", "fffbe0", "f0d878", "7a6a3c"), "sineiro": ("ultimo_sineiro", "f6d49a", "c08840", "6a4520"),
}
CABO, CABO_LUZ, CONTORNO = "4a3222", "6e4c30", "1a1210"


def provisorio(fio, corpo, sombra, L=48):
    im = Image.new("RGBA", (L, L))
    d = ImageDraw.Draw(im)
    c = lambda s: "#" + s
    d.rectangle((27, 6, 30, 45), fill=c(CABO), outline=c(CONTORNO))
    d.line((28, 9, 28, 43), fill=c(CABO_LUZ))
    # a lâmina sai do alto do cabo para a esquerda e cai em gancho
    lamina = [(30, 5), (20, 3), (11, 6), (5, 12), (2, 22), (8, 15), (15, 11), (22, 11), (27, 12)]
    d.polygon(lamina, fill=c(corpo), outline=c(CONTORNO))
    d.line([(26, 11), (21, 10), (14, 10), (8, 14), (4, 20)], fill=c(fio))
    d.line([(27, 6), (19, 5), (12, 8)], fill=c(sombra))
    d.polygon([(31, 6), (37, 8), (31, 11)], fill=c(sombra), outline=c(CONTORNO))
    d.rectangle((26, 5, 31, 12), fill=c(sombra), outline=c(CONTORNO))
    return im


def desenho(nome, cores):
    f = ARMAS / f"{nome}_frente.png"
    if not f.exists():
        return provisorio(*cores)
    im = Image.open(f).convert("RGBA")
    L = max(im.size)
    q = Image.new("RGBA", (L, L))
    q.paste(im, ((L - im.width) // 2, (L - im.height) // 2))
    return q


def efeitos(V):
    E = {}
    for chave, (nome, *cores) in CORES.items():
        q = desenho(nome, cores)
        L = q.width
        # bem tombada: deitada, ela sumia de quina na altura dos olhos de quem arremessa. Gira quatro voltas por segundo
        E[f"foice_voa_{chave}"] = dict(quadros=[q, q.copy()], laco=8, tam=(L, L), dura=110,
            bones=[V.RAIZ, {"name": "tomba", "parent": "raiz", "pivot": [0, 0, 0], "rotation": [-52, 0, 0]}, V.plano("gira", 30, L, pai="tomba")],
            anim={"gira": {"rotation": [0, "query.life_time * -1440.0", 0]}})
    return E
