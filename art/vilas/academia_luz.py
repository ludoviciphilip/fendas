"""Iluminação da Academia (0.15.32): fonte única das peças de luz (partículas) e dos blocos de luz novos, em
coordenadas do desenho (u, y, v), conferidas contra a grade de academia.py. Não mexe nas peças da construção.

Gera addon/src/world/academia_luz_dados.ts (o jogo, a sim e as prévias usam os mesmos números).
    /usr/bin/python3 art/vilas/academia_luz.py
"""
import json, math, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import academia as A
from estr_comum import AIR, ROOT

m = A.mundo()
P, TU, TV, TOPO = A.P, A.TU, A.TV, A.TOPO
ERROS = []

LUAR = (0.62, 0.76, 1.0)
PRATA = (0.82, 0.90, 1.0)
OURO = (1.0, 0.74, 0.32)
ROXO = (0.62, 0.34, 1.0)
PLANTA = ("fern", "short_grass", "carpet", "allium", "orchid", "azalea", "poppy", "bluet", "cornflower", "snow_layer", "pressure")
NAO_PISO = ("fence", "_wall", "slab", "stairs", "lantern", "chain", "candle", "campfire", "trapdoor", "water", "bed", "cluster") + PLANTA

# blocos de luz que o desenho antigo já põe por script: os novos não podem cair em cima
JA = {(x, y, z) for x, y, z in m.luzes} | {(A.U0 - u, y, v) for u, y, v in A.LUZ_ROXA}


def nome(u, y, v):
    n = m.get(u, y, v)
    return None if n in (None, "air") else n


def mundo_xz(u, v):
    """centro da célula (u, v) do desenho, relativo ao canto do bloco central"""
    return round(A.U0 - u + .5 - A.CX, 2), round(v + .5 - A.CZ, 2)


PECAS = []


def peca(nome_, grupo, ident, u, y, v, alcance, alfa, vars_, **extra):
    x, z = mundo_xz(u, v)
    q = {"nome": nome_, "grupo": grupo, "id": "fendas:" + ident, "x": x, "y": round(y, 2), "z": z,
         "alcance": alcance, "alfa": alfa, "vars": {k: round(val, 3) for k, val in vars_.items()}, **extra}
    PECAS.append(q)
    return q


def cor(c):
    return {"cr": c[0], "cg": c[1], "cb": c[2]}


def brilho(nome_, grupo, u, y, v, raio, c, alfa, alcance, **extra):
    peca(nome_, grupo, "acad_brilho", u, y, v, alcance, alfa, {"rx": raio, "rz": raio, **cor(c)}, longe=True, **extra)


def feixe(nome_, grupo, de, ate, larg, alfa, alcance, **extra):
    meio = [(a + b) / 2 for a, b in zip(de, ate)]
    d = [b - a for a, b in zip(de, ate)]
    L = math.sqrt(sum(k * k for k in d))
    peca(nome_, grupo, "acad_feixe", *meio, alcance, alfa,
         {"dx": -d[0] / L, "dy": d[1] / L, "dz": d[2] / L, "meio": L / 2, "larg": larg}, longe=True, **extra)


# ---------------- manchas no chão: só onde há piso inteiro e plano debaixo de todo o retângulo ----------------
def piso_em(u, v, alto):
    u, v = math.floor(u + .5), math.floor(v + .5)
    for y in range(alto, -1, -1):
        n = nome(u, y, v)
        if n and not any(k in n for k in PLANTA):
            return y
    return None


def plano(u, v, rx, rz, y):
    for a in range(math.floor(u - rx + .5), math.ceil(u + rx - .5) + 1):
        for b in range(math.floor(v - rz + .5), math.ceil(v + rz - .5) + 1):
            n, cima = nome(a, y, b), nome(a, y + 1, b)
            if not n or any(k in n for k in NAO_PISO):
                return False
            if cima and not any(k in cima for k in PLANTA):
                return False
    return True


def chao(nome_, grupo, ident, u, v, rx, rz, alto, c, alfa, alcance, folga=3, vars_=None, **extra):
    """acha o lugar plano mais perto de (u, v) para o retângulo de meias medidas rx, rz"""
    perto = sorted(((du, dv) for du in range(-folga, folga + 1) for dv in range(-folga, folga + 1)), key=lambda q: (abs(q[0]) + abs(q[1]), q))
    for du, dv in perto:
        y = piso_em(u + du, v + dv, alto)
        if y is not None and plano(u + du, v + dv, rx, rz, y):
            peca(nome_, grupo, ident, u + du, y + 1.06, v + dv, alcance, alfa, {"rx": rx, "rz": rz, **cor(c), **(vars_ or {})}, chao=True, **extra)
            return
    ERROS.append(f"sem piso plano para {nome_} em ({u}, {v})")


# ---------------- 1. cúpula do observatório (a luz principal) ----------------
BASE = TOPO + 6                                                  # onde o vidro começa
brilho("cupula_halo", 0, TU, BASE + 5.5, TV, 11.5, LUAR, .56, 230, frente=12, de=30)
feixe("cupula_coluna", 0, (TU, BASE + 11.5, TV), (TU, BASE + 33, TV), 4.4, .34, 230)
brilho("cupula_miolo", 0, TU, BASE + 4, TV, 6.0, PRATA, .26, 90)
for k, graus in enumerate((35, 160, 280)):                        # três feixes descendo para o salão
    a = math.radians(graus)
    feixe(f"salao_feixe{k}", 0, (TU + math.cos(a) * 1.6, BASE + 7.5, TV + math.sin(a) * 1.6),
          (TU + math.cos(a) * 5.6, TOPO + 1.1, TV + math.sin(a) * 5.6), 1.25, .26, 24, dentro=True)
chao("salao_luar", 0, "acad_chao", TU, TV, 2.5, 2.5, TOPO, LUAR, .20, 24, folga=1)

# ---------------- 2. anel flutuante ----------------
ACU, ACY, ACV, AR = 61, P + 37, 42, 13.0
ANEL_MEIO = 19                                                    # meia largura da textura, em blocos (aro + halo)
# (a, b) = bloco do anel visto de frente, em blocos a partir do centro, no sentido de u e de y
ANEL_CELULAS = sorted({(u - ACU, y - ACY) for u, y, v in m.soltos
                       if abs(v - ACV) <= 3 and AR - 2.9 <= math.hypot(u - ACU, y - ACY) <= AR + 2.4 and nome(u, y, v)})
peca("anel_aro", 1, "acad_aro", ACU, ACY + .5, ACV, 230, .12, {"rx": ANEL_MEIO, "rz": ANEL_MEIO, **cor(LUAR)}, longe=True, aro=2.6)
chao("anel_reflexo", 5, "acad_reflexo_aro", 42, 42, 3.0, 3.0, P + 2, LUAR, .17, 48, folga=6)

# ---------------- 3. estufa ----------------
# dois tubos de luz deitados no eixo da abóbada (um baixo e largo, um alto junto do telhado): giram para quem olha em torno do eixo e
# acendem frente, meio e fundo por igual, sem se somar num miolo. `linha`: vêm à frente pela linha de visão, encolhendo na mesma medida
# (luz.ts). De ponta o tubo some de comprido: ele enfraquece (`fila`) e dois redondos entram no lugar (`ponta`)
for nome_, y, larg, alfa in (("estufa_tubo", P + 5.6, 6.0, .18), ("estufa_tubo_alto", P + 8.6, 4.2, .17)):
    peca(nome_, 3, "acad_tubo", 52, y, 26, 190, alfa, {"dx": 0, "dy": 0, "dz": 1, "meio": 12.0, "larg": larg, **cor(OURO)},
         longe=True, frente=20, linha=True, fila=True, **({} if nome_.endswith("alto") else {"de": 18}))   # o alto também se vê de dentro
for k, (v, y, r) in enumerate(((21.0, P + 5.8, 6.4), (31.0, P + 7.6, 5.6))):        # um baixo, um alto
    peca(f"estufa_ponta{k}", 4, "acad_lume", 52, y, v, 190, .14, {"rx": r, "rz": r, **cor(OURO)},
         longe=True, frente=20, de=18, linha=True, ponta=True)
for nome_, u, v, rz in (("estufa_dir", 60.5, 22, 6), ("estufa_esq0", 43, 20, 4), ("estufa_esq1", 43, 32, 4)):
    chao(nome_, 2, "acad_vidraca_z", u, v, 1.0, rz, P + 2, OURO, .62, 56, vars_={"corte": 25.6 * rz / 2})
chao("estufa_tras", 2, "acad_vidraca_x", 52, 38.5, 6, .9, P + 2, OURO, .62, 56, vars_={"corte": 25.6 * 3})

# ---------------- 4. janelas e pontes: âmbar só por onde o jogador passa ----------------
AMBAR = (1.0, 0.69, 0.33)
for nome_, u, v, rx, rz, alto in (
        ("escada_pe", 48, 2, 1.5, 1.5, 3), ("escada_alto", 13, 17, 1.5, 1.5, P + 1), ("portao", 13, 20, 1.8, 1.6, P + 1),
        ("porta_salao", 22, 41, 1.8, 1.8, P + 2),
        ("porta_observatorio", 28, 56, 1.5, 1.5, P + 2), ("porta_biblioteca", 38, 63, 1.8, 1.3, P + 2),
        ("porta_aula", 55, 63, 1.8, 1.0, P + 2), ("porta_dormitorio", 48, 50, 1.4, 1.8, P + 2)):
    chao(nome_, 5, "casa_janela", u, v, rx, rz, alto, AMBAR, .40, 40)

for k, u in enumerate((-9, -4, 1)):                              # as lanternas da mureta ficam em v = 16 e 20
    chao(f"ponte_pe{k}", 5, "acad_pes", u, 18, .9, 1.5, P, AMBAR, .27, 40, folga=0, perto=18)

# ---------------- 5. ala em ruínas: reforço leve ----------------
brilho("ruina_halo", 5, 81, P + 6, 29, 7.0, ROXO, .24, 170, frente=9, de=22)
chao("ruina_chao", 5, "acad_chao", 81, 34, 3.0, 2.0, P + 2, ROXO, .24, 40)

# ---------------- blocos de luz novos (postos pelo script, só em ar) ----------------
BLOCOS = []                                                       # (u, y, v, cor: 0 âmbar, 1 violeta, 2 fria)
usados = set()


def bloco(u, y, v, c, recuo=()):
    for u_, y_, v_ in ((u, y, v), *recuo):
        q = (A.U0 - u_, y_, v_)
        if nome(u_, y_, v_) is None and q not in JA and q not in usados and m.ok(u_, y_, v_):
            usados.add(q)
            BLOCOS.append((u_, y_, v_, c))
            return True
    return False


def polar(r, graus):
    a = math.radians(graus)
    return round(TU + math.cos(a) * r), round(TV + math.sin(a) * r)


# cúpula: por fora nas três alturas (acende as nervuras) e por dentro (acende o vidro por trás)
for r, y, passo, ini in ((10.3, BASE, 45, 7), (9.0, BASE + 6, 45, 30), (6.2, BASE + 10, 90, 45), (6.0, BASE + 2, 90, 0)):
    for graus in range(ini, ini + 360, passo):
        u, v = polar(r, graus)
        u2, v2 = polar(r + .8 if r > 6.1 else r - .8, graus)
        bloco(u, y, v, 2, ((u2, y, v2), (u, y + 1, v)))
if not bloco(TU, BASE + 12, TV, 2):
    bloco(TU + 1, BASE + 11, TV, 2)

# anel: coladas na face da frente (a cada 15 graus) e na de trás (a cada 30)
for graus in range(0, 360, 15):
    a = math.radians(graus)
    for lado, quando in ((-1, True), (1, graus % 30 == 0)):
        if not quando:
            continue
        for r in (AR, AR - 1, AR + 1):
            u, y = round(ACU + math.cos(a) * r), round(ACY + math.sin(a) * r)
            cheios = [v for v in range(ACV - 4, ACV + 5) if nome(u, y, v)]
            if cheios and bloco(u, y, (min(cheios) if lado < 0 else max(cheios)) + lado, 2):
                break

for u, v in ((50, 19), (54, 19), (50, 23), (54, 23), (50, 28), (54, 28), (50, 32), (54, 32)):             # estufa: dourado junto da abóbada
    bloco(u, P + 8, v, 0, ((u, P + 7, v), (u + 1, P + 7, v)))
for u, y, v in [(52 + k, P + 10, v) for k in (-7, 7) for v in (18, 24, 30, 35)] + [(52, P + 13, v) for v in (21, 33)]:
    bloco(u, y, v, 0, ((u, y + 1, v),))
for u, y, v in ((77, P + 8, 29), (85, P + 8, 29), (81, P + 11, 30)):   # ruína: três pontos, leve
    bloco(u, y, v, 1, ((u, y + 1, v), (u, y, v + 1)))


# ---------------- conferência ----------------
def conferir():
    for q in PECAS:
        x, z = A.CX + q["x"], A.CZ + q["z"]                      # x do arquivo e v, contínuos
        y = math.floor(q["y"])
        if q.get("chao"):
            rx, rz = q["vars"]["rx"], q["vars"]["rz"]
            for i in range(math.floor(x - rx + .01), math.floor(x + rx - .01) + 1):
                for k in range(math.floor(z - rz + .01), math.floor(z + rz - .01) + 1):
                    u = A.U0 - i
                    chao_, cima = nome(u, y - 1, k), nome(u, y, k)
                    if not chao_ or any(t in chao_ for t in NAO_PISO) or (cima and not any(t in cima for t in PLANTA)):
                        ERROS.append(f"{q['nome']} fora do piso ({u},{y},{k}: {chao_}/{cima})")
        elif not q.get("aro"):
            u, v = A.U0 - math.floor(x), math.floor(z)
            if nome(u, y, v):
                ERROS.append(f"{q['nome']} dentro de um bloco ({u},{y},{v}: {nome(u, y, v)})")
    for u, y, v, _ in BLOCOS:
        if nome(u, y, v):
            ERROS.append(f"bloco de luz fora do ar ({u},{y},{v})")
    cont = [sum(1 for b in BLOCOS if b[3] == c) for c in range(3)]
    print(f"peças: {len(PECAS)} | blocos de luz novos: {len(BLOCOS)} (âmbar {cont[0]}, violeta {cont[1]}, fria {cont[2]})")
    for q in PECAS:
        if q.get("chao"):
            print("  ", q["nome"], "u", A.U0 + .5 - (q["x"] + A.CX), "y", q["y"], "v", q["z"] + A.CZ - .5)
    for e in ERROS:
        print("ERRO:", e)
    print("RESULTADO:", "OK" if not ERROS else f"{len(ERROS)} ERRO(S)")
    return len(ERROS)


def exportar():
    (Path(__file__).resolve().parent / "academia_anel.json").write_text(json.dumps({"meio": ANEL_MEIO, "celulas": ANEL_CELULAS}, separators=(",", ":")) + "\n")
    blocos = [[A.U0 - u - A.CX, y, v - A.CZ, c] for u, y, v, c in BLOCOS]
    (ROOT / "addon/src/world/academia_luz_dados.ts").write_text(
        "// GERADO por art/vilas/academia_luz.py: não editar à mão.\n"
        "/** peça de luz da Academia: ponto relativo ao centro (contínuo); grupo = prioridade: 0 cúpula, 1 anel, 2 vidraças no chão, 3 telhado, 4 miolo da estufa, 5 o resto */\n"
        "export interface PecaAcademia {\n"
        "  nome: string; grupo: number; id: string; x: number; y: number; z: number; alcance: number; alfa: number;\n"
        "  vars: Record<string, number>; longe?: boolean; frente?: number; de?: number; linha?: boolean; fila?: boolean; ponta?: boolean; dentro?: boolean; chao?: boolean; aro?: number;\n"
        "  /** telhado da estufa: só o lado de quem olha (x), a `eixo` blocos do eixo; `perto`: passa na frente quando o jogador está junto */\n"
        "  lado?: number; eixo?: number; perto?: number;\n"
        "}\n"
        f"export const OBSERVATORIO = {json.dumps(dict(zip(('x', 'z'), mundo_xz(TU, TV)), y=TOPO + 1, raio=A.TR + 1))};\n"
        f"export const LUZ_PECAS: PecaAcademia[] = {json.dumps(PECAS, ensure_ascii=False, separators=(',', ':'))};\n"
        "/** blocos de luz novos: dx, dy, dz, cor (0 âmbar, 1 violeta, 2 fria) */\n"
        f"export const LUZ_BLOCOS: number[][] = {json.dumps(blocos, separators=(',', ':'))};\n")


if __name__ == "__main__":
    e = conferir()
    exportar()
    sys.exit(1 if e else 0)
