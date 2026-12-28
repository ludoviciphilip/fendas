#!/usr/bin/python3
"""Retratos dos NPCs para a tela de diálogo, tirados dos .bbmodel atuais (uso manual: precisa do Blockbench headless).
Saída: RP/textures/ui/fendas/ret_r<raça>p<papel>.png e ret_<chave>.png de quem tem modelo próprio (EXTRAS)
Folha: --folha arquivo.png (só os povos)   Só alguns: r2p3 btab
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
BB = Path(os.environ.get("BLOCKBENCH_MCP_DIR", Path.home() / "Projects/tools/blockbench-mcp-plugin"))
OUT = REPO / "addon/RP/textures/ui/fendas"
TMP = REPO / "art/blockbench/_ret_tmp"
RACAS = ["herdeiro", "shadar", "mudapele", "feerico", "ventano", "forjado"]
TAM = 160
# quem ensina e tem modelo próprio: chave de 4 letras (src/ui/dialogo.ts) -> .bbmodel em art/blockbench
EXTRAS = {"bzul": "bruxa_zulmira", "bcan": "bruxa_candeia", "btab": "bruxa_taboa", "alqu": "alquimista", "drui": "guardiao_druida",
          "trin": "fam_passaro"}


def busto(src: Path, dst: Path):
    """copia o modelo só com a cabeça inteira e o que fica do peito para cima"""
    d = json.loads(src.read_text())
    els = {e["uuid"]: e for e in d["elements"]}
    nomes = {g["uuid"]: g["name"] for g in d.get("groups", [])}
    fica = set()

    def da_cabeca(no, dentro=False):
        if isinstance(no, str):
            return [no] if dentro and "from" in els.get(no, {}) else []
        d2 = dentro or (no.get("name") or nomes.get(no["uuid"], "")) == "head"
        return [u for c in no.get("children", []) for u in da_cabeca(c, d2)]

    ys = [(els[u]["from"][1] + els[u]["to"][1]) / 2 for n in d["outliner"] for u in da_cabeca(n)]
    teto = sum(ys) / len(ys)  # varas e ferramentas acima do meio do rosto roubam o enquadramento

    def anda(no, cab):
        if isinstance(no, str):
            e = els.get(no)
            if not e or "from" not in e:
                return
            y0, y1 = sorted((e["from"][1], e["to"][1]))
            cx = abs((e["from"][0] + e["to"][0]) / 2)
            if cab or ((y0 + y1) / 2 > 16.5 and y1 - y0 < 13 and cx < 9 and (y0 + y1) / 2 < teto):
                fica.add(no)
            return
        nome = no.get("name") or nomes.get(no["uuid"], "")
        for c in no.get("children", []):
            anda(c, cab or nome == "head")

    for n in d["outliner"]:
        anda(n, False)

    def poda(no):
        if isinstance(no, str):
            return no if no in fica else None
        no["children"] = [c for c in map(poda, no.get("children", [])) if c]
        return no

    d["outliner"] = [n for n in map(poda, d["outliner"]) if n]
    d["elements"] = [e for e in d["elements"] if e["uuid"] in fica]
    d["animations"] = []
    dst.write_text(json.dumps(d))


def render(rel: str, lado: int = 1000, **extra) -> Image.Image:
    a = {"file": f"blockbench/{rel}", "view": "three-quarter", "orthographic": True, "width": lado, "height": lado, **extra}
    r = subprocess.run([str(BB / "node_modules/.bin/bun"), "run", "headless/call.ts", "--root", str(REPO / "art"), "bbmodel_render", json.dumps(a)],
                       cwd=BB, capture_output=True, text=True, timeout=100, stdin=subprocess.DEVNULL)
    m = re.findall(r'(/[^"\s\\]+\.png)', r.stdout)
    if r.returncode or not m:
        raise RuntimeError(rel + r.stdout[:300] + r.stderr[:300])
    im = Image.open(m[-1]).convert("RGBA")
    bg = im.getpixel((0, 0))
    if bg[3]:
        im.putdata([(0, 0, 0, 0) if all(abs(p[i] - bg[i]) < 3 for i in range(3)) else p for p in im.getdata()])
    # sombra projetada no chão: cor única do renderizador
    im.putdata([(0, 0, 0, 0) if abs(p[0] - 20) < 2 and abs(p[1] - 22) < 2 and abs(p[2] - 27) < 2 or (p[3] < 255 and max(p[:3]) < 40) else p for p in im.getdata()])
    return im.crop(im.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())


def bicho(nome, modelo):
    """o Trinco vai inteiro, na pose de pousado: só a cabeça seria quase só chapéu"""
    tmp = TMP / f"{nome}.bbmodel"
    tmp.write_text((REPO / f"art/blockbench/{modelo}.bbmodel").read_text())
    im = render(f"_ret_tmp/{tmp.name}", clip="ombro", time=0, transparent=True, lighting="outdoor")
    im.thumbnail((TAM - 8, TAM - 8), Image.LANCZOS)
    s = Image.new("RGBA", (TAM, TAM), (0, 0, 0, 0))
    s.paste(im, ((TAM - im.width) // 2, TAM - im.height - 2))
    s.save(OUT / f"ret_{nome}.png", optimize=True)


def faz(t):
    nome, modelo = t
    if nome == "trin":
        return bicho(nome, modelo)
    tmp = TMP / f"{nome}.bbmodel"
    busto(REPO / f"art/blockbench/{modelo}.bbmodel", tmp)
    im = render(f"_ret_tmp/{tmp.name}")
    # quadrado com a largura do busto, alinhado ao topo; o que sobra embaixo sai
    # centraliza pela cabeça: ombro, asa ou mochila de um lado só entortavam o busto na moldura
    h = im.getchannel("A").crop((0, round(im.width * 0.1), im.width, round(im.width * 0.45))).point(lambda v: 255 if v > 20 else 0)
    b = h.getbbox() or (0, 0, im.width, 0)
    cx = (b[0] + b[2]) / 2
    meia = max(min(cx, im.width - cx), im.width * 0.4)
    im = im.crop((round(cx - meia), 0, round(cx + meia), im.height))
    lado = max(im.width, min(im.height, round(im.width * 1.05)))
    q = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    q.paste(im.crop((0, 0, im.width, min(im.height, lado))), ((lado - im.width) // 2, max(0, lado - im.height)))
    q = q.resize((TAM - 8, TAM - 8), Image.LANCZOS)
    s = Image.new("RGBA", (TAM, TAM), (0, 0, 0, 0))
    s.paste(q, (4, 8))
    s.save(OUT / f"ret_{nome}.png", optimize=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(exist_ok=True)
    todos = [(i, r, p) for i, r in enumerate(RACAS) for p in range(6)]
    nomes = [(f"r{i}p{p}", f"npc/npc_{r}_r{p}") for i, r, p in todos] + list(EXTRAS.items())
    quais = {a for a in sys.argv[1:] if re.fullmatch(r"r\dp\d", a) or a in EXTRAS}
    fila = [t for t in nomes if not quais or t[0] in quais]
    try:
        with ThreadPoolExecutor(1) as ex:  # um render por vez: a máquina é pequena
            list(ex.map(faz, fila))
    finally:
        for f in TMP.glob("*"):
            f.unlink()
        TMP.rmdir()
    if "--folha" in sys.argv:
        S = Image.new("RGB", (6 * TAM, 6 * TAM), (5, 9, 20))
        for i, _, p in todos:
            f = OUT / f"ret_r{i}p{p}.png"
            if f.exists():
                im = Image.open(f)
                S.paste(im, (p * TAM, i * TAM), im)
        S.save(sys.argv[sys.argv.index("--folha") + 1])
    print(len(fila), "retratos")
