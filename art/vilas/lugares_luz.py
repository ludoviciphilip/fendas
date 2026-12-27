"""Luz do castelo, do forte, das criptas, do acampamento e das vilas: fonte única dos blocos de luz e das peças
(partículas). Um ou dois pontos fortes por lugar, cada um saindo de algo que se vê; o resto fica na penumbra.
As vilas são as mais discretas.

Feito para o Vibrant Visuals: quem trabalha é a luz PONTUAL colorida de um bloco invisível (fendas:luz_foco_*,
addon/scripts/gen_focos.py), posto junto da fonte que se vê, que ilumina e projeta sombra; a partícula só completa com
o feixe e o halo, fraca, para o bloom não estourar. Não há poça de partícula no chão: apagaria a sombra.

Coordenadas: blocos a partir do bloco central (x, z) e da camada do chão (y = 0; quem está de pé tem y = 1), como nos
marcos. Conferidas contra as peças montadas como o jogo monta.

Gera addon/src/world/lugares_luz_dados.ts (o jogo, a sim e as prévias usam os mesmos números).
    /usr/bin/python3 art/vilas/lugares_luz.py
"""
import functools, importlib, json, math, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import estr_comum as E

ROOT = E.ROOT
AIR = E.AIR

# luar, brasa, alma (azul-esverdeado), brejo, turquesa da corte, violeta do véu, frio do vento, cobre do coração
LUAR = (0.55, 0.72, 1.0)
BRASA = (1.0, 0.58, 0.22)
ALMA = (0.30, 0.92, 0.95)
BREJO = (0.35, 1.0, 0.68)
CORTE = (0.30, 1.0, 0.80)
VEU = (0.66, 0.34, 1.0)
VENTO = (0.70, 0.86, 1.0)
COBRE = (1.0, 0.50, 0.16)

# o que não serve de piso para uma poça de luz
def estado(v, x, y, z):
    c = v.get((x, y, z))
    return None if c is None or c[0] == AIR else c[0][10:]


@functools.lru_cache(None)
def montado(nome):
    """{(x, y, z): (bloco, estados)} como o jogo monta, e o raio do lugar"""
    mods = [importlib.import_module(nome)]
    if (E.VIL / f"{nome}_mata.py").exists():
        mods.append(importlib.import_module(nome + "_mata"))
    if nome == "castelo":
        mods[0].cena = functools.lru_cache(None)(mods[0].cena)     # cada peça redesenhava o castelo inteiro
    L, M, B = E.carregar(nome, mods)
    for b in B.values():
        if not hasattr(b, "marcos"):
            b.marcos, b.soltos = [], set()
    v = E.montar(L, M, B)[0]
    return v, M.get("footprint", L["footprint"])


ERROS = []


class Lugar:
    def __init__(self, nome, vila=False):
        self.nome, self.vila, self.pecas, self.blocos = nome, vila, [], []
        self.v, self.raio = montado(nome)

    def peca(self, nome, ident, x, y, z, alcance, alfa, vars_, **extra):
        self.pecas.append({"nome": nome, "id": "fendas:" + ident, "x": round(x, 2), "y": round(y, 2), "z": round(z, 2),
                           "alcance": alcance, "alfa": alfa, "vars": {k: round(q, 3) for k, q in vars_.items()}, **extra})

    def halo(self, nome, x, y, z, raio, cor, alfa, alcance, frente=2.0, **extra):
        """brilho redondo em volta do que emite; vem um pouco para quem olha pela própria linha de visão (não sai do lugar na tela)"""
        self.peca(nome, "acad_brilho", x, y, z, alcance, alfa, {"rx": raio, "rz": raio, "cr": cor[0], "cg": cor[1], "cb": cor[2]},
                  longe=True, frente=frente, linha=True, **extra)

    def feixe(self, nome, de, ate, larg, alfa, alcance, **extra):
        meio = [(a + b) / 2 for a, b in zip(de, ate)]
        d = [b - a for a, b in zip(de, ate)]
        L = math.sqrt(sum(k * k for k in d))
        self.peca(nome, "acad_feixe", *meio, alcance, alfa, {"dx": d[0] / L, "dy": d[1] / L, "dz": d[2] / L, "meio": L / 2, "larg": larg},
                  longe=True, **extra)

    def bloco(self, x, y, z, luz):
        """luz pontual nova: só numa célula vazia do desenho, no lugar pedido ou logo à frente dele (-z é o lado da porta).
        Vila usa a fraca"""
        if self.vila:
            luz += "_fraco"
        for dx, dy, dz in ((0, 0, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1), (1, 0, 0), (-1, 0, 0), *((0, 0, -k) for k in range(2, 10))):
            p = (x + dx, y + dy, z + dz)
            if p[1] >= 1 and estado(self.v, *p) is None:
                self.blocos.append([*p, "fendas:luz_foco_" + luz])
                return
        ERROS.append(f"{self.nome}: sem ar para a luz em {(x, y, z)}")


def lugares():
    out = []

    # castelo: o luar que entra pelo rombo da cúpula e cai no trono do Rei; ao longe, a lanterna de alma da torre mestra
    # (a lanterna já é luz pontual do jogo: não leva bloco novo)
    c = Lugar("castelo")
    c.bloco(-28, 5, -3, "fria")
    c.feixe("trono_luar", (-18.5, 21.0, -10.0), (-30.0, 3.0, -2.6), 2.8, .24, 40, arena=True, dentro=[-20, -3, 13, 16])
    c.halo("trono_halo", -30.6, 4.4, -2.5, 3.6, LUAR, .26, 64, frente=1.8, arena=True)
    c.halo("torre_halo", 9.5, 30.5, 34.5, 5.0, ALMA, .40, 190, frente=10)
    out.append(c)

    # forte: a boca acesa da tenda do Capitão (o trono dele) e o braseiro do pátio
    f = Lugar("forte")
    f.bloco(-9, 3, 4, "ambar")
    f.halo("tenda_boca", -8.5, 2.8, 4.6, 3.2, BRASA, .28, 80, frente=2.6, arena=True)
    f.halo("braseiro", 0.5, 2.9, -5.5, 2.2, BRASA, .18, 64, frente=1.2, arena=True)
    out.append(f)

    # acampamento: só a fogueira, onde os bandidos se juntam
    a = Lugar("acampamento")
    a.bloco(0, 3, -1, "ambar")
    a.halo("fogueira", 0.5, 2.1, -0.5, 3.0, BRASA, .24, 72, frente=1.2)
    out.append(a)

    # cripta da neve: o frio que sai da boca do portal, entre os dois guardiões
    n = Lugar("cripta_neve")
    n.bloco(0, 5, -8, "fria")
    n.halo("portal_boca", 0.5, 4.4, -7.0, 4.0, ALMA, .28, 96, frente=3.5)
    out.append(n)

    # cripta afundada: o verde do brejo na porta do mausoléu
    s = Lugar("cripta_afundada")
    s.bloco(0, 4, -8, "turquesa")
    s.halo("porta", 0.5, 3.4, -7.0, 3.4, BREJO, .26, 80, frente=2.8)
    out.append(s)

    # ---- vilas: um ponto só, com o jeito do povo, e fraco ----
    h = Lugar("herdeiro", vila=True)                                # a forja do moinho
    h.bloco(-4, 3, 9, "ambar")
    h.halo("forja", -4.3, 2.4, 9.8, 2.6, BRASA, .20, 56, frente=2.0)
    out.append(h)

    fe = Lugar("feerico", vila=True)                                # o trono da Corte
    fe.bloco(0, 8, -8, "turquesa")
    fe.halo("trono", 0.5, 7.5, -6.5, 3.6, CORTE, .16, 72, frente=3.0)
    out.append(fe)

    sh = Lugar("shadar", vila=True)                                 # o vitral violeta da Torre do Véu
    sh.bloco(-7, 11, 0, "violeta")
    sh.halo("vitral", -6.5, 12.0, 1.0, 3.6, VEU, .20, 96, frente=3.0)
    out.append(sh)

    mu = Lugar("mudapele", vila=True)                               # a fogueira de reunião, à frente do totem
    mu.bloco(6, 3, -11, "ambar")
    mu.halo("fogueira", 6.5, 2.0, -10.5, 2.4, BRASA, .20, 56, frente=1.2)
    out.append(mu)

    ve = Lugar("ventano", vila=True)                                # a lanterna fria do alto do observatório
    ve.bloco(0, 22, 4, "fria")
    ve.halo("cupula", 0.5, 22.0, 8.5, 5.0, VENTO, .18, 128, frente=8.0)
    out.append(ve)

    fo = Lugar("forjado", vila=True)                                # o Coração da Oficina
    fo.bloco(0, 5, -2, "ambar")
    fo.halo("coracao", 0.5, 4.0, 2.0, 4.0, COBRE, .20, 72, frente=3.0)
    out.append(fo)
    return out


# ---------------- salões dos chefes (world/arenas.ts): u = para o lado, v = para o fundo, h = acima do piso ----------------
MEIO = 12


def _s(nome, ident, u, h, v, alfa, vars_, **extra):
    return {"nome": nome, "id": "fendas:" + ident, "u": u, "h": h, "v": v, "alcance": 34, "alfa": alfa, "vars": vars_, **extra}


def _cor(c, r, rz=None):
    return {"rx": r, "rz": rz or r, "cr": c[0], "cg": c[1], "cb": c[2]}


SALOES = {
    # os dois nichos de gelo do fundo, um de cada lado do baú; o altar da capela afogada, que já tem velas (luz pontual)
    "cripta_neve": [_s(f"nicho{k}", "acad_brilho", u, 2.5, MEIO + .1, .26, _cor(ALMA, 2.4), longe=True, frente=1.2, linha=True) for k, u in enumerate((-5, 5))],
    "cripta_afundada": [_s("altar", "acad_brilho", 0, 5.0, MEIO - .2, .24, _cor(BREJO, 5.0), longe=True, frente=1.5, linha=True)],
}
# luz pontual do salão, junto do que já brilha: (u, h, v, bloco)
SALOES_BLOCOS = {
    "cripta_neve": [[u, 2, MEIO, "fendas:luz_foco_fria_fraco"] for u in (-5, 5)],
    "cripta_afundada": [[0, 4, MEIO, "fendas:luz_foco_turquesa"]],
}


def conferir(todos):
    for L in todos:
        topo = max(y for _, y, _ in L.v) + 1
        for q in L.pecas + [{"nome": "bloco", "x": x + .5, "y": y, "z": z + .5} for x, y, z, _ in L.blocos]:
            if math.hypot(q["x"], q["z"]) > L.raio or not 0 < q["y"] <= topo + 1:
                ERROS.append(f"{L.nome}: {q['nome']} fora da estrutura ({q['x']}, {q['y']}, {q['z']})")
        for x, y, z, _ in L.blocos:
            if estado(L.v, x, y, z) is not None:
                ERROS.append(f"{L.nome}: bloco de luz em cima de {estado(L.v, x, y, z)}")


def gravar(todos):
    j = lambda o: json.dumps(o, separators=(",", ":"))
    dados = {L.nome: {"raio": L.raio, "alto": max(y for _, y, _ in L.v) + 2, "vila": L.vila, "pecas": L.pecas, "blocos": L.blocos} for L in todos}
    (ROOT / "addon/src/world/lugares_luz_dados.ts").write_text(
        "// GERADO por art/vilas/lugares_luz.py: não editar à mão.\n"
        "/** x, z = blocos a partir do bloco central; y = a partir da camada do chão; arena = enfraquece na luta */\n"
        "export interface PecaLugar {\n"
        "  nome: string; id: string; x: number; y: number; z: number; alcance: number; alfa: number; vars: Record<string, number>;\n"
        "  longe?: boolean; frente?: number; linha?: boolean; arena?: boolean;\n"
        "  /** só se desenha para quem está neste cilindro: x, z, raio, altura acima do chão */\n"
        "  dentro?: number[];\n"
        "}\n"
        "export interface LuzDoLugar { raio: number; alto: number; vila: boolean; pecas: PecaLugar[]; blocos: [number, number, number, string][] }\n"
        "/** salão do chefe: u para o lado, v para o fundo (a partir do centro), h acima do piso */\n"
        "export interface PecaSalao { nome: string; id: string; u: number; h: number; v: number; alcance: number; alfa: number; vars: Record<string, number>; longe?: boolean; frente?: number; linha?: boolean }\n"
        f"export const LUGARES: Record<string, LuzDoLugar> = {j(dados)} as unknown as Record<string, LuzDoLugar>;\n"
        f"export const SALOES: Record<string, PecaSalao[]> = {j(SALOES)};\n"
        f"export const SALOES_BLOCOS: Record<string, [number, number, number, string][]> = {j(SALOES_BLOCOS)} as unknown as Record<string, [number, number, number, string][]>;\n")


if __name__ == "__main__":
    todos = lugares()
    conferir(todos)
    gravar(todos)
    for L in todos:
        print(f"{L.nome}: {len(L.pecas)} peças, {len(L.blocos)} blocos de luz")
        for q in L.pecas:
            print("   ", q["nome"], q["x"], q["y"], q["z"])
        for b in L.blocos:
            print("    luz", b)
    for e in ERROS:
        print("ERRO", e)
    print("RESULTADO:", "OK" if not ERROS else "FALHOU")
