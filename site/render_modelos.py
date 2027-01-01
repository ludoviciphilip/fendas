#!/usr/bin/python3
"""Refaz os renders da wiki a partir dos .bbmodel ATUAIS (rodar no PC após mudar um modelo; o CI só usa os prontos).
Uso: render_modelos.py [npc] [mob] [boss]   (sem argumento: todos)
     render_modelos.py mob:<id> boss:<id>   (modelo que ainda não tem render)
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parent.parent
BB = Path(os.environ.get("BLOCKBENCH_MCP_DIR", Path.home() / "Projects/tools/blockbench-mcp-plugin"))
OUT = REPO / "site/assets/renders"
PAPEL = ["mercador", "mestre", "missoes", "morador_a", "morador_b", "guarda"]

# ossos que o jogo só mostra em parte da luta: fora do retrato (o Ator fica com a primeira máscara e o casaco fechado)
ESCONDE = {"ator": r"mascara_(choro|furia)|agua|casaco_asas"}


def sem_ossos(modelo: str, padrao: str) -> str:
    """Cópia temporária do modelo sem os ossos do padrão; devolve o nome dela."""
    m = json.loads((REPO / f"art/blockbench/{modelo}.bbmodel").read_text())
    nomes = {g["uuid"]: g["name"] for g in m.get("groups", [])}
    fora: set = set()

    def limpa(filhos, some=False):
        fica = []
        for n in filhos:
            if isinstance(n, str):
                fora.add(n) if some else fica.append(n)
                continue
            s = some or bool(re.match(padrao, nomes.get(n["uuid"], n.get("name", ""))))
            n["children"] = limpa(n["children"], s)
            if not s:
                fica.append(n)
        return fica

    m["outliner"] = limpa(m["outliner"])
    m["elements"] = [e for e in m["elements"] if e["uuid"] not in fora]
    novo = f"_retrato_{modelo}"
    (REPO / f"art/blockbench/{novo}.bbmodel").write_text(json.dumps(m))
    return novo


def render(modelo: str, destino: Path, tam: tuple[int, int], fundo=(38, 40, 48)):
    if modelo in ESCONDE:
        novo = sem_ossos(modelo, ESCONDE[modelo])
        try:
            return render(novo, destino, tam, fundo)
        finally:
            (REPO / f"art/blockbench/{novo}.bbmodel").unlink()
    args = {"file": f"blockbench/{modelo}.bbmodel", "view": "three-quarter", "orthographic": True, "width": 1000, "height": 1000}
    r = subprocess.run([str(BB / "node_modules/.bin/bun"), "run", "headless/call.ts", "--root", str(REPO / "art"), "bbmodel_render", json.dumps(args)],
                       cwd=BB, capture_output=True, text=True, timeout=150)
    m = re.findall(r'(/[^"\s\\\\]+\.png)', r.stdout)
    if r.returncode or not m:
        return f"FALHOU {modelo}: {r.stdout[:200]} {r.stderr[:200]}"
    im = Image.open(m[-1]).convert("RGBA")
    bg = im.getpixel((0, 0))
    if bg[3]:
        im.putdata([(0, 0, 0, 0) if all(abs(p[i] - bg[i]) < 3 for i in range(3)) else p for p in im.getdata()])
    c = im.crop(im.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())
    k = min(tam[0] * .92 / c.width, tam[1] * .94 / c.height)
    c = c.resize((round(c.width * k), round(c.height * k)), Image.LANCZOS)
    s = Image.new("RGB", tam, fundo)
    s.paste(c, ((tam[0] - c.width) // 2, (tam[1] - c.height) // 2), c)
    s.save(destino, quality=88)
    return None


alvos = set(sys.argv[1:]) or {"npc", "mob", "boss"}
fila = []
for a in sorted(x for x in alvos if ":" in x):
    tipo, i = a.split(":")
    fila.append((i, OUT / f"{tipo}_{i}.{'png' if tipo == 'mob' else 'webp'}", (640, 480)))
if "npc" in alvos:
    for f in sorted((REPO / "art/blockbench/npc").glob("npc_*_r?.bbmodel")):
        raca, r = re.match(r"npc_(\w+)_r(\d)", f.stem).groups()
        fila.append((f"npc/{f.stem}", OUT / f"npc_{raca}_{PAPEL[int(r)]}.webp", (420, 560)))
for tipo, ext in (("mob", "png"), ("boss", "webp")):
    if tipo in alvos:
        for f in sorted(OUT.glob(f"{tipo}_*.{ext}")):
            i = f.stem[len(tipo) + 1:]
            if (REPO / f"art/blockbench/{i}.bbmodel").exists(): fila.append((i, f, (640, 480)))
with ThreadPoolExecutor(3) as ex:
    erros = [e for e in ex.map(lambda a: render(*a), fila) if e]
print(len(fila) - len(erros), "renders ok"); print("\n".join(erros))
sys.exit(bool(erros))
