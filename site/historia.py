"""Índice "História das versões": uma porta para cada página comemorativa."""
from pathlib import Path

from versoes_comum import CSS, VERSOES  # noqa: F401  (o CSS é usado pela montagem)

SITE = Path(__file__).resolve().parent
SLUG = "historia"
TITULO = "História das versões"


def pagina(out: Path, arte, paginas: dict) -> tuple[str, str]:
    """paginas = {slug: (título, corpo)}: só entra no índice o que foi montado"""
    cartoes = []
    for slug, titulo, frase in VERSOES:
        if slug not in paginas:
            continue
        banner = f"assets/banners/{slug}.jpg"
        capa = f'<a href="{slug}.html"><img src="{banner}" alt="" loading="lazy" width="1584" height="672" style="width:100%;height:auto;border-radius:6px"></a>' \
            if (SITE / banner).exists() else ""
        cartoes.append(f'<article class="card">{capa}<h2><a href="{slug}.html">{titulo}</a></h2><p>{frase}</p></article>')
    return TITULO, f"""<h1>{TITULO}</h1>
<p>Cada versão grande tem uma página que conta como o mod era quando ela fechou. Os números e as imagens ficaram parados
naquele dia: o que mudou depois está nas outras páginas da wiki e em <a href="novidades.html">Novidades</a>.</p>
{"".join(cartoes)}"""
