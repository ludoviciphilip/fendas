"""Peças comuns das páginas de "História das versões". Cada página conta como era na época: textos, números e imagens
são fixos (site/assets/historia/vNNN/, gerados por congela_versoes.py) e não acompanham mudanças futuras do mod."""
import shutil
from pathlib import Path

import versao_011

SITE = Path(__file__).resolve().parent

CSS = versao_011.CSS + """
.v11-larga .shot img,.v11-duo.inteira .shot img{aspect-ratio:auto}
.v-muda{display:grid;grid-template-columns:1fr 1fr;gap:1px;background:var(--border);border:1px solid var(--border);border-radius:9px;overflow:hidden;margin:1rem 0}
.v-muda>div{background:var(--panel);padding:.7rem .9rem}
.v-muda b{display:block;font-family:var(--sans);font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-dim)}
.v-muda>div+div b{color:var(--gold)}
.v-muda p{margin:.3rem 0 0}
.v-idas{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.6rem;margin:2.5rem 0 0;font-family:var(--sans);font-size:.9rem}
.v-idas a{border:1px solid var(--border);border-radius:8px;padding:.6rem 1rem;background:var(--panel)}
.v-nota{font-family:var(--sans);font-size:.8rem;color:var(--ink-dim)}
@media (max-width:760px){.v-muda{grid-template-columns:minmax(0,1fr)}}
"""

# (página, título curto, frase para o índice)
VERSOES = [
    ("versao-0-11", "0.11 — O Mundo Vivo", "O mundo comum ganha povos, vilas, inimigos e gente na estrada."),
    ("versao-0-12", "0.12 — Narrativa", "O Diário vira um céu, os sonhos chegam e o grupo passa a votar."),
    ("versao-0-13", "0.13 — Combate e chefes", "Cada arma com seus golpes, chefes com luta própria e roupas que aparecem no corpo."),
    ("versao-0-14", "0.14 — Personagem", "Corpo, rosto e trinta poderes de povo."),
    ("versao-0-15", "0.15 — Magia", "A maior de todas até então: a magia inteira, do primeiro véu ao caldeirão."),
]


def criar(c: dict, out: Path, arte, pasta: str):
    """copia as imagens da versão e devolve as funções que montam figura, par de antes e depois, números, linha e rodapé"""
    origem = SITE / "assets/historia" / pasta
    rel = f"assets/historia/{pasta}"
    dst = out / rel
    dst.mkdir(parents=True, exist_ok=True)
    for f in origem.iterdir():
        shutil.copy(f, dst / f.name)

    def img(nome, legenda):
        if not (origem / f"{nome}.webp").exists():
            raise SystemExit(f"wiki: imagem ausente em {rel}: {nome}")
        return arte.zoom_jogo(f"{rel}/{nome}.webp", legenda)

    return P(img)


class P:
    def __init__(self, img):
        self.img = img

    def larga(self, nome, legenda):
        return f'<div class="v11-larga">{self.img(nome, legenda)}</div>'

    def duo(self, a, b):
        return f'<div class="v11-duo inteira">{self.img(*a)}{self.img(*b)}</div>'

    def numeros(self, pares):
        return '<ul class="v11-num">' + "".join(f"<li><b>{n}</b>{t}</li>" for n, t in pares) + "</ul>"

    def muda(self, antes, depois):
        return f'<div class="v-muda"><div><b>Antes</b><p>{antes}</p></div><div><b>Depois</b><p>{depois}</p></div></div>'

    def linha(self, itens):
        return '<ol class="v11-linha">' + "".join(f"<li><time>{q}</time><strong>{t}.</strong> {d}</li>" for q, t, d in itens) + "</ol>"

    def indice(self, pares):
        return '<nav class="chips" aria-label="Seções">' + "".join(f'<a href="#{i}">{t}</a>' for i, t in pares) + "</nav>"

    def idas(self, slug):
        i = [s for s, _, _ in VERSOES].index(slug)
        antes = f'<a href="{VERSOES[i - 1][0]}.html">← {VERSOES[i - 1][1]}</a>' if i else "<span></span>"
        depois = f'<a href="{VERSOES[i + 1][0]}.html">{VERSOES[i + 1][1]} →</a>' if i + 1 < len(VERSOES) else '<a href="novidades.html">O que há de novo →</a>'
        return f'<nav class="v-idas" aria-label="Outras versões">{antes}<a href="historia.html">História das versões</a>{depois}</nav>'
