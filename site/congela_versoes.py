#!/usr/bin/python3
"""Congela as imagens das páginas das versões 0.12 a 0.15 (site/assets/historia/v012 a v015 e os banners).
Rodado uma vez: as páginas contam como era na época e não acompanham o mod. Precisa de Pillow e numpy (só aqui;
a montagem da wiki usa apenas os arquivos prontos). Tudo sai de desenhos, modelos e texturas do próprio projeto: nada
com a skin ou as texturas de bloco do jogo.
Uso: congela_versoes.py [012] [013] [014] [015]   (sem argumento: todas)
"""
import io, random, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parent.parent
HIST = REPO / "site/assets/historia"
BANNERS = REPO / "site/assets/banners"
C = "docs/concept/"
CINZA = (58, 60, 68)


def abre(rel: str, ref: str | None = None) -> Image.Image:
    if ref:
        b = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=REPO, capture_output=True, check=True).stdout
        return Image.open(io.BytesIO(b)).convert("RGBA")
    return Image.open(REPO / rel).convert("RGBA")


def salva(v: str, nome: str, im: Image.Image, lado: int = 1280, q: int = 82):
    d = HIST / f"v{v}"
    d.mkdir(parents=True, exist_ok=True)
    fundo = Image.new("RGB", im.size, CINZA)
    fundo.paste(im, (0, 0), im if im.mode == "RGBA" else None)
    fundo.thumbnail((lado, lado), Image.Resampling.LANCZOS)
    fundo.save(d / f"{nome}.webp", quality=q, method=6)


def banner(v: str, im: Image.Image):
    """recorte 1584x672, do centro"""
    im = im.convert("RGB")
    k = max(1584 / im.width, 672 / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.Resampling.LANCZOS)
    x, y = (im.width - 1584) // 2, (im.height - 672) // 2
    im.crop((x, y, x + 1584, y + 672)).save(BANNERS / f"versao-{v[0]}-{v[1:]}.jpg", quality=82, optimize=True, progressive=True)


def copia(v: str, pares, lado: int = 1280):
    for nome, rel, *corte in pares:
        im = abre(rel)
        if corte:
            im = im.crop(corte[0])
        salva(v, nome, im, lado)


def apara(im: Image.Image, folga: int = 8) -> Image.Image:
    """corta o fundo liso em volta de um render"""
    rgb = im.convert("RGB")
    fundo = Image.new("RGB", rgb.size, rgb.getpixel((0, 0)))
    from PIL import ImageChops
    caixa = ImageChops.difference(rgb, fundo).getbbox()
    if not caixa:
        return im
    return im.crop((max(0, caixa[0] - folga), max(0, caixa[1] - folga), min(im.width, caixa[2] + folga), min(im.height, caixa[3] + folga)))


def grade(celulas, cols: int, fundo=(150, 152, 156)) -> Image.Image:
    """celulas = [(imagem, rótulo)]"""
    w, h = max(c.width for c, _ in celulas), max(c.height for c, _ in celulas) + 26
    s = Image.new("RGB", (w * cols, h * ((len(celulas) + cols - 1) // cols)), fundo)
    d = ImageDraw.Draw(s)
    from PIL import ImageFont
    fonte = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans.ttf", 17) if Path("/usr/share/fonts/TTF/DejaVuSans.ttf").exists() else ImageFont.load_default(18)
    for i, (c, r) in enumerate(celulas):
        x, y = i % cols * w, i // cols * h
        s.paste(c.convert("RGB"), (x + (w - c.width) // 2, y))
        d.text((x + w // 2, y + h - 14), r, fill=(18, 18, 24), font=fonte, anchor="mm")
    return s


# ---------------------------------------------------------------- 0.12: a arte das telas e três construções
def v012():
    ref, ui = "0e78d96e", "addon/RP/textures/ui/fendas/"
    t = lambda n: abre(f"{ui}{n}.png", ref)
    grande = lambda im, k: im.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)
    XS = [.16, .70, .52, .20, .08, .84, .44]   # as mesmas posições de scripts/ui_diario.py

    def constelacao() -> Image.Image:
        W, H, k = 96, 280, 3
        s = Image.new("RGBA", (W * k + 120, H * k), (0, 0, 0, 0))
        for i in range(6):
            s.alpha_composite(grande(t(f"dia_fio{i}{'b' if i < 4 else 'a'}"), k), (60, 0))
        for i, x in enumerate(XS):
            e = grande(t(f"dia_estrela_{'bbcbdaa'[i]}"), k * 2)
            s.alpha_composite(e, (60 + int(x * W * k) - e.width // 2, int((i + .5) * H * k / 7) - e.height // 2))
        return s

    def ceu(w, h, semente):
        s = Image.new("RGBA", (w, h), (15, 18, 31, 255))
        d, r = ImageDraw.Draw(s), random.Random(semente)
        for _ in range(w * h // 2600):
            x, y, c = r.randrange(w), r.randrange(h), r.randrange(70, 190)
            d.rectangle((x, y, x + 1, y + 1), fill=(c, c, c + 25, 255))
        return s

    q = ceu(1200, 900, 12)
    d = ImageDraw.Draw(q)
    for i in range(7):   # as sete abas do Diário
        q.alpha_composite(grande(t(f"dia_aba{i}{'b' if i == 2 else 'a'}"), 4), (50, 60 + i * 116))
    q.alpha_composite(constelacao(), (170, 30))
    d.rectangle((700, 40, 1150, 860), fill=(27, 31, 43, 255), outline=(52, 58, 76, 255), width=5)
    q.alpha_composite(grande(t("dia_noite"), 3), (745, 90))
    icone = grande(t("dia_aba4b"), 10)
    q.alpha_composite(icone, (845, 130))
    salva("012", "constelacao", q, 1200, 90)

    b = ceu(1584, 672, 3)
    cons = constelacao().rotate(90, expand=True)
    cons = cons.resize((1500, round(cons.height * 1500 / cons.width)), Image.Resampling.NEAREST)
    b.alpha_composite(cons, (42, 336 - cons.height // 2))
    banner("012", b)

    sys.path.insert(0, str(REPO / "art/armaduras"))
    import kit, json
    geo = json.loads(subprocess.run(["git", "show", f"{ref}:addon/RP/models/blocks/bilhete.geo.json"], cwd=REPO, capture_output=True, check=True).stdout)
    nota = kit.previa([(geo, abre("addon/RP/textures/blocks/fendas_bilhete.png", ref))], vistas=(20,), alto=600, inclina=55, fundo=(15, 18, 31), centro=0, vao=20)
    q = ceu(1200, 560, 7)
    q.paste(apara(nota, 2), (110, 280 - apara(nota, 2).height // 2))
    for i in range(4):   # quatro quadros da animação do feixe
        f = abre(f"addon/RP/textures/blocks/fendas_feixe_{i * 2}.png", ref)
        f = f.resize((max(1, round(f.width * 440 / f.height)), 440), Image.Resampling.NEAREST)
        q.alpha_composite(f, (640 + i * 135, 60))
    salva("012", "bilhete_feixe", q, 1200, 90)


# ---------------------------------------------------------------- 0.13: armas, armaduras, cabelos e chefes
def v013():
    copia("013", [("armas_familia", C + "folha_armas_familia.jpg"), ("espadas_materiais", C + "previa_espadas_materiais.png"),
                  ("lanca_maca", C + "previa_lanca_maca.png"), ("arsenal", C + "folha_arsenal.jpg"),
                  ("armaduras_1", C + "folha_armaduras_jogo_1.jpg"), ("armaduras_2", C + "folha_armaduras_jogo_2.jpg"),
                  ])
    for i in ("rei_sitiado", "capitao_bandido", "cleriga_corrompida", "guardiao_gelo", "devorador_selva"):
        salva("013", f"chefe_{i}", abre(f"site/assets/renders/boss_{i}.webp"), 720)
    ims = [apara(abre(f"site/assets/renders/boss_{i}.webp"), 0) for i in ("guardiao_gelo", "capitao_bandido", "rei_sitiado", "cleriga_corrompida", "devorador_selva")]
    ims = [i.resize((round(i.width * 440 / i.height), 440), Image.Resampling.LANCZOS) for i in ims]
    fundo = ims[0].getpixel((1, 1))[:3]
    largo = sum(i.width for i in ims) + 40 * 6
    tira = Image.new("RGB", (largo, max(560, round(largo * 672 / 1584))), fundo)
    x = 40
    for i in ims:
        tira.paste(i.convert("RGB"), (x, (tira.height - 440) // 2))
        x += i.width + 40
    banner("013", tira)

    sys.path.insert(0, str(REPO / "art/armaduras"))
    import kit
    salva("013", "vestidos", grade([conjunto(kit, f"{n}_f", r) for n, r in (("rosa_negra", "Rosa Negra"), ("samurai_lua", "Samurai da Lua"), ("sol_morto", "Sol Morto"),
          ("catedral", "Catedral"), ("inverno", "Inverno"), ("dragao", "Dragão"))], 6), 1500, 86)


def conjunto(kit, nome, rotulo):
    """um conjunto de armadura sozinho, sem corpo nem skin por baixo"""
    A = kit.carrega(nome)
    cor, _, uv, lado = A.atlas()
    im = apara(kit.previa([(A.geometria(None, uv, lado), cor)], vistas=(24,), alto=520, inclina=6, fundo=(150, 152, 156), centro=18, vao=50))
    im.thumbnail((330, 430), Image.Resampling.LANCZOS)
    return im, rotulo


# ---------------------------------------------------------------- 0.14: corpos dos seis povos e as formas
def v014():
    sys.path[:0] = [str(REPO / "art/corpo"), str(REPO / "art/armaduras")]
    import base, kit

    def pessoa(povo, m, k):
        g, pinta, _ = base.corpo(k, m)
        pele = m.PELES[1][1]
        pares = [(g, pinta(pele))]
        por_rosto = getattr(m, "EXTRAS_POR_ROSTO", None)
        cg, cpinta = base.cabeca(f"{povo}0" if por_rosto else povo, por_rosto[0] if por_rosto else m.EXTRAS, repete=bool(por_rosto))
        cab = cpinta(pele)
        rosto = Image.new("RGBA", base.LADO_CABECA)
        m.ROSTOS[0][1](rosto, pele)
        cab.alpha_composite(rosto)
        if hasattr(m, "CAMADA"):
            m.GEO = povo
            lg, lp = base.camada(k, m)
            return pares + [(cg, cab), (lg, lp(0, 0))]
        m.OLHOS[0][1](cab)
        return pares + [(cg, cab)]

    povos = base.povos()
    nomes = []
    for povo, m in povos:
        if any(hasattr(m, a) for a in ("PECAS", "EXTRAS_CORPO")):
            m.GEO = povo
        nomes.append((povo, m))
        print(povo, "peles", len(m.PELES), "rostos", len(m.ROSTOS), "olhos", len(m.OLHOS), "marcas", len(m.TATUAGENS))
    fundo = (150, 152, 156)
    cel = []
    for k in ("m1", "f1"):
        for povo, m in nomes:
            if povo not in ("mudapele", "forjado") or True:
                cel.append((kit.previa(pessoa(povo, m, k), vistas=(18,), alto=520, inclina=4, fundo=fundo, centro=17, vao=44).crop((70, 0, 377, 520)), m.NOME))
    seis = grade(cel, 6)
    salva("014", "corpos", seis, 1500, 86)
    linha = grade(cel[:6], 6)
    b = Image.new("RGB", (round(linha.height * 1584 / 672), linha.height), fundo)
    b = b if b.width > linha.width else Image.new("RGB", (linha.width + 40, round((linha.width + 40) * 672 / 1584)), fundo)
    b.paste(linha, ((b.width - linha.width) // 2, (b.height - linha.height) // 2))
    banner("014", b)

    import importlib.util as iu
    sp = iu.spec_from_file_location("pelo", REPO / "art/cabelos/pelo.py")
    sys.path.insert(0, str(REPO / "art/cabelos"))
    pelo = iu.module_from_spec(sp)
    sys.modules["pelo"] = pelo
    sp.loader.exec_module(pelo)
    herdeiro = dict(povos)["herdeiro"]
    cel = []
    for n, (corte, rotulo, cor) in enumerate((("longo_solto", "Longo solto", "preto"), ("tranca", "Trança", "ruivo"), ("rabo_alto", "Rabo alto", "loiro"),
            ("coque", "Coque", "castanho"), ("curto_baguncado", "Curto bagunçado", "preto"), ("chanel", "Chanel", "rosa"), ("raspado", "Raspado", "prata"),
            ("ondulado", "Ondulado", "vermelho"))):
        A = pelo.carrega(corte)
        im, _, uv, lado = A.atlas()
        cor = cor if cor in pelo.CORES else "castanho"
        pares = pessoa("herdeiro", herdeiro, "f1" if n % 2 == 0 else "m1") + [(A.geometria(None, uv, lado), pelo.tinge(im, cor))]
        cel.append((kit.previa(pares, vistas=(32, 180), alto=300, inclina=6, fundo=fundo, centro=25, vao=24), rotulo))
    salva("014", "cabelos", grade(cel, 4), 1500, 86)

    del sys.modules["base"]
    sys.path[0] = str(REPO / "art/formas")
    import importlib.util
    s = importlib.util.spec_from_file_location("base", REPO / "art/formas/base.py")
    fb = importlib.util.module_from_spec(s)
    sys.modules["base"] = fb
    s.loader.exec_module(fb)
    cel = []
    for nome, rotulo in (("fera", "Fera"), ("miuda", "Pele miúda"), ("mae", "Pele-mãe"), ("couraca", "Couraça"),
                         ("martelo", "Braço martelo"), ("canhao", "Braço canhão"), ("fortaleza", "Fortaleza"), ("desmontado", "Remontar")):
        A, m = fb.carrega(nome)
        cor, _, uv, lado, _ = A.textura()
        some = {o: [0] * 9 for o in ("fp_r", "fp_l")}
        im = fb.previa([(A.geo(uv, lado), cor)], vistas=(32,), alto=640, larg=900, vao=62, centro=19, pose=some)
        im = apara(im)
        im.thumbnail((380, 380), Image.Resampling.LANCZOS)
        cel.append((im, rotulo))
    salva("014", "formas", grade(cel, 4), 1520, 86)

    copia("014", [("mudapele_voltas", C + "turnaround/mudapele_folha.jpg")])


# ---------------------------------------------------------------- 0.15: magia
def v015():
    M = C + "magia_mundo/"
    copia("015", [("academia", M + "academia_1_1.webp"), ("casa_bruxa", M + "casa_bruxa_1_1.webp"), ("coven", M + "coven_1_1.webp"),
                  ("casa_alquimica", M + "casa_alquimica_1_1.webp"), ("circulo_druida", M + "circulo_druida_1_1.webp"),
                  ("lugares_raio_sombra", M + "lugar_raio_sombra.webp"),
                  ("reitor", C + "previa_reitor_fases.jpg"), ("experimento", C + "previa_experimento_folha.png"),
                  ("magos", C + "previa_magos_mundo.png"), ("sapo", C + "previa_sapo.jpg"), ("nuvem", C + "previa_nuvem.jpg"),
                  ("grimorio", M + "previa_grimorio.png")], 1200)
    ir = abre(C + "previa_tres_irmas.png")   # só as três, de dia: a quarta figura é surpresa da luta
    salva("015", "irmas", ir.crop((0, 0, round(ir.width * .372), ir.height)), 1000)
    tr = abre(C + "v1553/familiar_passaro_1.webp")   # o desenho traz três opções; o escolhido é o do meio
    a, h = tr.width // 3, tr.height // 2
    par = Image.new("RGBA", (a * 2, h))   # pousado e voando, lado a lado
    par.paste(tr.crop((a, 0, a * 2, h)), (0, 0))
    par.paste(tr.crop((a, h, a * 2, h * 2)), (a, 0))
    salva("015", "trinco", par, 900)

    # cada folha de desenho traz três opções lado a lado: fica só a escolhida
    cel = []
    for e, n, r in (("fogo", 0, "Fogo"), ("gelo", 0, "Gelo"), ("raio", 1, "Raio"), ("sombra", 0, "Sombra")):
        im = abre(C + f"artefatos/artefato_{e}_1.webp")
        im = im.crop((im.width * n // 3, 0, im.width * (n + 1) // 3, im.height))
        im.thumbnail((360, 520), Image.Resampling.LANCZOS)
        cel.append((im, r))
    salva("015", "artefatos", grade(cel, 4, (222, 222, 224)), 1400)
    banner("015", abre(M + "academia_1_1.webp"))

    sys.path[0] = str(REPO / "art/armaduras")
    import kit
    sete = [("viuva_lua", "Viúva da Lua"), ("rainha_lua", "Rainha da Lua"), ("astronomo", "Astrônomo Cego"), ("vidraca", "Vidraça Partida"),
            ("bruxa_pantano", "Bruxa do Pântano"), ("coracao_bosque", "Coração do Bosque"), ("pele_estacoes", "Pele das Estações")]
    salva("015", "armaduras_mago", grade([conjunto(kit, f"{n}_f", r) for n, r in sete] + [conjunto(kit, n, r) for n, r in sete], 7), 1600, 84)
    bardos = [("opera_tempestade", "Ópera da Tempestade"), ("carrilhao", "Carrilhão"), ("fiandeira", "Fiandeira de Cordas")]
    salva("015", "bardos", grade([conjunto(kit, f"{n}_f", r) for n, r in bardos] + [conjunto(kit, n, r) for n, r in bardos], 3), 1100, 86)
    trajes = [("mago_astronomo", "Astrônomo da Meia-Noite"), ("mago_viajante", "Mago Viajante"), ("mago_arquimago", "Arquimago da Corte")]
    salva("015", "trajes", grade([conjunto(kit, f"{n}_f", r) for n, r in trajes] + [conjunto(kit, n, r) for n, r in trajes], 3), 1100, 86)


if __name__ == "__main__":
    for v in sys.argv[1:] or ["012", "013", "014", "015"]:
        {"012": v012, "013": v013, "014": v014, "015": v015}[v]()
        fs = list((HIST / f"v{v}").iterdir()) + [BANNERS / f"versao-{v[0]}-{v[1:]}.jpg"]
        print(v, len(fs), "imagens,", sum(f.stat().st_size for f in fs) // 1024, "KB")
