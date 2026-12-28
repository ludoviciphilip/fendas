"""Página comemorativa da versão 0.14, "Personagem". Conta como era na época (ver versoes_comum.py)."""
from pathlib import Path

import versoes_comum as vc

SLUG = "versao-0-14"
TITULO = "0.14 — Personagem"

PODERES = [
    ("Mudapeles", "Viram fera, ganham asas, encolhem até virar raposa, cobrem-se de couraça e, no auge, tomam a forma da Pele-mãe."),
    ("Shadar-kai", "Somem num passo, deixam um duplo, costuram o inimigo na própria sombra e viram sombra."),
    ("Feéricos", "Encantam, trocam de lugar com os outros, plantam rodas de cogumelos e fazem uma promessa que segura a morte."),
    ("Ventanos", "Erguem o grupo numa coluna de ar, devolvem flechas e fazem o vento girar em volta de si, arrastando quem chegar perto."),
    ("Forjados", "O braço vira martelo ou canhão, o corpo vira fortaleza e, ao cair, se remonta."),
    ("Herdeiros", "Armadilhas, estandarte, o golpe aprendido de olhar e a teimosia de quem não cai."),
]


def pagina(c: dict, out: Path, arte) -> tuple[str, str]:
    p = vc.criar(c, out, arte, "v014")
    numeros = p.numeros([
        ("30", "poderes de povo, cinco para cada um"), ("24", "provações dadas nas vilas"),
        ("36", "corpos de base: seis por povo"), ("7,5 mil", "linhas de código novas no mod*"),
    ])
    poderes = "".join(f'<article class="card"><h3>{n}</h3><p>{t}</p></article>' for n, t in PODERES)
    linha = p.linha([
        ("24/12, 4h49", "O plano", "Cinco poderes para cada povo, liberados por nível, respeito e provação."),
        ("24/12, 5h17", "O corpo piloto", "Primeiro corpo do Fendas e os poderes de quatro povos."),
        ("24/12, 5h29", "As formas", "A fera, as asas e companhia passam a ser desenhadas sobre o jogador."),
        ("24/12, 5h54", "O criador de personagem", "Caminho, corpo, rosto e cabelo, numa janela estreita com a câmera de frente."),
        ("24/12, 6h17", "0.14.0", "Os seis povos, as provações e os cortes das armaduras comuns para cada corpo."),
        ("24/12, 12h26", "0.14.1: o primeiro retorno", "Olhos e marcas por cima da pele, e trocar de povo passa a ser começar do zero."),
        ("24/12, 15h37", "0.14.2: fim", "As animações das formas passam a tocar."),
    ])
    return TITULO, f"""<h1>{TITULO}</h1>
<p class="v11-abre">Até aqui, um Shadar-kai e um Herdeiro eram a mesma skin com enfeites diferentes. A 0.14 deu a cada povo um
corpo, um rosto e um tamanho, e depois poderes que só fazem sentido nesse corpo. Saiu num dia, a véspera de Natal, e veio antes
da magia de propósito: as animações dela já precisavam nascer no corpo novo.</p>
{numeros}
<p class="v-nota">* Linhas de TypeScript acrescentadas em addon/src entre o fechamento da 0.13 e o da 0.14, contadas pelo Git, sem os arquivos gerados.</p>
{p.indice([("corpos", "Corpos"), ("criador", "Criador"), ("poderes", "Poderes"), ("formas", "Formas"), ("bastidores", "Bastidores"), ("linha", "Linha do tempo")])}

<h2 id="corpos">Seis povos, seis silhuetas</h2>
{p.muda("Orelhas, chifres e asas postos por cima da skin de cada um.",
        "Um corpo do Fendas para cada povo, com rosto, pele, olhos e marcas à escolha, ou a sua skin, se preferir.")}
{p.larga("corpos", "Os seis povos nos corpos masculino e feminino, um rosto e um tom de cada, nos modelos do jogo")}

<h2 id="criador">Criar em vez de vestir</h2>
<p>São três portes em cada corpo, masculino e feminino, e três alturas. A altura é só visual: alcance e acerto não mudam. Quem já
tinha personagem pode mudar a aparência no Ferreiro, e as armaduras comuns ganharam corte para cada corpo.</p>
{p.larga("cabelos", "Os oito cortes de cabelo, que vieram na 0.13, nos corpos novos (frente e costas)")}

<h2 id="poderes">Trinta poderes</h2>
{p.muda("Cada povo tinha um poder, dois no caso dos Feéricos.",
        "Cada povo tem cinco. O primeiro vem de berço; os outros pedem nível, o respeito do próprio povo e uma provação dada na vila.")}
<div class="grid">{poderes}</div>
<p>As provações pedem que você use o que o seu povo é, e não que mate tantos bichos. Os chefes aprenderam a responder a quem voa.
Como estão hoje: <a href="racas.html">Povos</a>.</p>

<h2 id="formas">Quando o corpo muda</h2>
{p.larga("formas", "As formas, em render dos modelos: as quatro do Mudapele que trocam ou cobrem o corpo e as quatro do Forjado")}
<p>Na forma de fera as armas ficam para trás: são garras e golpes próprios. Toda transformação desfaz limpa se você cair, sair do
jogo ou mudar de dimensão, e nenhum item se perde no caminho.</p>
{p.larga("mudapele_voltas", "Desenho de conceito: o Mudapele de frente, de lado e de costas em várias peles")}

<h2 id="bastidores">Bastidores</h2>
<ul>
<li><strong>Olhos invisíveis.</strong> Desenhados no mesmo plano da pele, os olhos e as marcas simplesmente não apareciam: o jogo
mostrava só a pele. Hoje eles ficam um fio para a frente.</li>
<li><strong>Uma asa derrubou tudo.</strong> Um único canal inválido na animação das asas fazia o jogo recusar o arquivo inteiro, e
nenhuma forma se mexia. Desde então há uma trava na montagem.</li>
<li><strong>Nomes repetidos.</strong> Dois poderes novos dos Herdeiros tinham o mesmo nome de duas armas. O estandarte da alabarda e
a teimosia da espadona pararam de funcionar até alguém notar, já na 0.15.</li>
</ul>

<h2 id="linha">Um dia de véspera</h2>
{linha}
<p>Hoje: <a href="racas.html">Povos</a> e <a href="origens.html">Origens</a>.</p>
{p.idas(SLUG)}"""
