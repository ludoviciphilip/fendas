"""Página comemorativa da versão 0.15, "Magia". Conta como era na época (ver versoes_comum.py)."""
from pathlib import Path

import versoes_comum as vc

SLUG = "versao-0-15"
TITULO = "0.15 — Magia"

DESENHO = "Desenho de conceito: "


def pagina(c: dict, out: Path, arte) -> tuple[str, str]:
    p = vc.criar(c, out, arte, "v015")
    numeros = p.numeros([
        ("55", "subversões, da 0.15.0 à 0.15.54"), ("3d 16h", "do plano ao caldeirão"),
        ("60,9 mil", "linhas de código novas no mod*"), ("7", "conjuntos de mago, com 20 visuais"),
        ("12", "artefatos flutuantes"), ("3", "chefes novos de magia"), ("4", "lugares de poder"), ("8º", "atributo: o Presságio"),
    ])
    linha = p.linha([
        ("24/12, 16h12", "O plano", "Magia, e só magia. A tecnologia fica de fora."),
        ("25/12, 0h52", "0.15.0: a base", "Elementos que reagem entre si, e logo luz, sombra, bênçãos, maldições, necromancia, tempo, vida e ilusão."),
        ("25/12, 3h42", "0.15.5: conjurar pesa", "Cada magia tem tempo e aura, e levar um golpe desfaz."),
        ("25/12, 7h45", "0.15.7 a 0.15.9", "Armaduras de mago, duelo de feixes e os primeiros artefatos flutuantes."),
        ("25/12, 20h24", "0.15.21: a Academia", "Aulas, biblioteca, prova final e uma ala em ruínas."),
        ("26/12, 5h49", "0.15.25: o Bardo", "Violino, tambores, carrilhão e harpa que flutuam e tocam no ritmo."),
        ("26/12, 21h44", "0.15.30 e 0.15.31", "Três casas de bruxa, três moradoras e um coven em volta do fogo verde."),
        ("27/12, 1h28", "0.15.34: o Véu de Aprendiz", "As origens mágicas começam com uma barreira."),
        ("27/12, 5h19", "0.15.37: conquistar em vez de comprar", "As habilidades passam a vir de missões, aulas, masmorras e chefes."),
        ("27/12", "0.15.42 a 0.15.44: os chefes", "As Três Irmãs, o Experimento e o Reitor."),
        ("27/12, 22h14", "0.15.47: Grimório, lua e lugares de poder", "Um livro que abre no ar e quatro lugares com guardião."),
        ("28/12, 5h52", "0.15.51: nível sem limite", "Atributos até 99 e o Presságio."),
        ("28/12, 7h49", "0.15.53", "Sete artefatos de história, três trajes de mago e um pássaro no ombro."),
        ("28/12, 8h03", "0.15.54: a Alquimia", "O caldeirão fecha a versão."),
    ])
    return TITULO, f"""<h1>{TITULO}</h1>
<p class="v11-abre">A magia do Fendas era um punhado de feitiços e um círculo branco no chão. Menos de quatro dias depois havia escola,
bruxas, um reitor, três irmãs, pássaro de estimação e um caldeirão. Quando o Mundo Vivo saiu, ele era o maior update que o
mod já tinha visto. Mal sabíamos que ele só estava abrindo a porteira: a boiada inteira veio atrás, e a maior parte dela mora aqui.</p>
{numeros}
<p class="v-nota">* Linhas de TypeScript acrescentadas em addon/src entre o fechamento da 0.14 e o da 0.15, contadas pelo Git, sem os
arquivos gerados. É mais que a 0.11, a 0.12, a 0.13 e a 0.14 somadas (40 mil pela mesma conta).</p>
{p.indice([("conjurar", "Conjurar"), ("aprender", "Onde se aprende"), ("papeis", "Origens"), ("coisas", "Artefatos e companhia"), ("roupas", "Roupas"),
           ("mundo", "Magia no mundo"), ("chefes", "Chefes"), ("alquimia", "Alquimia"), ("bastidores", "Bastidores"), ("linha", "Linha do tempo")])}

<h2 id="conjurar">Magia com corpo, tempo e risco</h2>
{p.muda("Apertava, saía. Um círculo branco e uns riscos de partícula diziam que algo tinha acontecido.",
        "Cada magia tem gesto, aura e tempo. Um golpe desfaz a conjuração, então existe barreira, parry de mago e amigo na frente.")}
<p>Os efeitos passaram a ser desenhados quadro a quadro. Fogo, água, gelo e raio deixam estados que reagem, inclusive entre
amigos; dois feixes que se encaram travam no ar; e há magias que só saem com duas pessoas. Cada magia sobe cinco níveis de
<strong>maestria</strong>, e no último você escolhe entre dois caminhos. Várias têm vontade própria: um sapo que engole, uma nuvem
emburrada, um livro faminto, uma sombra que às vezes debocha.</p>
{p.duo(("sapo", "O Sapo do Brejo, em prévia do modelo"), ("nuvem", "A Nuvem de Estimação e os humores dela"))}

<h2 id="aprender">Aprender virou aventura</h2>
{p.muda("Quase tudo se comprava no Mercador.",
        "O Mercador vende o começo de cada caminho. O resto vem de aulas, missões, masmorras, chefes, bruxas e vilas, com atributos e respeito exigidos.")}
{p.larga("academia", DESENHO + "a Academia de Magia, com o anel partido")}
<p>A Academia tem Mestre, biblioteca e prova final. A <strong>Abadia do Sino Baixo</strong> ensina milagres numa nave alagada, e há
ainda uma casa alquímica e um círculo druida em volta da árvore das quatro estações.</p>
{p.duo(("casa_alquimica", DESENHO + "a casa alquímica"), ("circulo_druida", DESENHO + "o círculo druida"))}
<p>O <strong>Grimório</strong> abre no ar e guarda o que você sabe e o que ainda é só boato. A fase da lua passou a dar um empurrão
pequeno a alguns tipos de magia.</p>
{p.larga("grimorio", "O Grimório, em prévia do modelo")}

<h2 id="papeis">Cada origem, um papel</h2>
<p>Mago, Feiticeiro, Bruxo e Druida ganharam passivas próprias, e chegou o <strong>Bardo</strong>. A passiva dá afinidade, não
exclusividade: qualquer um aprende qualquer coisa. As classes mágicas começam com o <strong>Véu de Aprendiz</strong>, a mana
inicial passou a vir em três faixas e a varinha ficou bem diferente do cajado: uma rápida, o outro pesado.</p>
<p>No fim da versão veio o <strong>Presságio</strong>, o oitavo atributo, que cuida de maldições, venenos, invocações e um pouco de
sorte. O nível deixou de ter teto, cada atributo vai até 99 e a experiência passou a ir só para quem lutou.</p>

<h2 id="coisas">Coisas que flutuam, voam e piam</h2>
<p>Os <strong>artefatos</strong> vão na mão secundária, flutuam ao seu lado e atacam. São quatro de elemento, a Centelha do Aprendiz
e sete com história própria, que nunca se vendem: cada pessoa ganha o seu uma vez.</p>
{p.larga("artefatos", DESENHO + "os quatro primeiros artefatos")}
<p>Há quatro varinhas, quatro vassouras para montar e voar, familiares que se conquistam no mundo e o <strong>Trinco</strong>, um
pássaro de ombro que só vem a quem atende o pedido de certa bruxa.</p>
{p.larga("trinco", DESENHO + "o Trinco, pousado e voando")}

<h2 id="roupas">Guarda-roupa de mago</h2>
<p>A 0.13 vestiu quem bate de perto. Esta vestiu quem fica atrás: sete conjuntos com habilidade, três trajes clássicos de chapéu
pontudo e três mundos de bardo.</p>
{p.larga("armaduras_mago", "Os sete conjuntos de mago, corte feminino em cima e masculino embaixo, nos modelos da época")}
{p.larga("trajes", "Os três trajes de mago, nos dois cortes")}
{p.larga("bardos", "Os três mundos de bardo, nos dois cortes")}

<h2 id="mundo">Magia no mundo</h2>
<p>A magia deixou de ser coisa só de jogador. Há magos andando por aí, uns de conversa e outros de briga, três casas de bruxa com
uma moradora diferente em cada, um coven e quatro <strong>lugares de poder</strong> (fogo, gelo, raio e sombra). Vencido o guardião,
o lugar solta um feixe para o céu e quem lutou leva a bênção consigo.</p>
{p.duo(("casa_bruxa", DESENHO + "as três casas de bruxa"), ("coven", DESENHO + "o coven"))}
{p.larga("magos", "O andarilho e os magos hostis, em prévia dos modelos, de dia e de noite")}
{p.larga("lugares_raio_sombra", DESENHO + "os lugares de poder do raio e da sombra")}

<h2 id="chefes">Três exames finais</h2>
<div class="grid"><article class="card"><h3>As Três Irmãs</h3><p>Chefes do coven: uma assustadora, uma triste e uma majestosa. Uma
ataca, outra apoia, a terceira observa do alto da pedra.</p></article>
<article class="card"><h3>O Experimento</h3><p>Muda de elemento no meio da luta, num laboratório em ruínas.</p></article>
<article class="card"><h3>O Reitor</h3><p>Três fases na Academia, velas e perguntas. Não é uma aula tranquila.</p></article></div>
{p.larga("irmas", "As Três Irmãs, em prévia dos modelos")}
{p.duo(("experimento", "O Experimento, em prévia do modelo"), ("reitor", "O Reitor nas três fases, em prévia do modelo"))}

<h2 id="alquimia">O caldeirão</h2>
{p.muda("O caldeirão guardava água e tingia couro.",
        "Três ingredientes, uma mistura, e você descobre no que dá. Saem elixires, óleos de arma, frascos de arremesso e poções de bruxa.")}
<p>Receita descoberta fica no Diário, há quem ensine em troca de favor, a prática vira maestria e mistura errada também dá
resultado. As receitas não estão aqui, e não vão estar.</p>

<h2 id="bastidores">Bastidores</h2>
<ul>
<li><strong>O Reitor apanhava de calouro.</strong> No primeiro teste, um Feiticeiro de nível 5, sem atributos, venceu sem levar um
golpe. O Reitor voltou perseguindo, fingindo golpes e com muito mais vida.</li>
<li><strong>Brilho ao contrário.</strong> No material usado, o pixel brilha quanto mais transparente. Havia 157 texturas de brilho e
1762 de 1987 quadros de efeito totalmente opacos, ou seja, apagados.</li>
<li><strong>Neve que derrete.</strong> A neve fina da Academia sumia em bioma onde não neva. Virou tapete branco.</li>
<li><strong>Imortais por engano.</strong> Houve um momento em que as Três Irmãs não morriam, porque a luta lia a vida delas no
instante errado.</li>
<li><strong>O sapo indiscreto.</strong> Um dos ajustes do Sapo do Brejo foi fazer o engolido parecer gente esmagada contra a pele
do papo.</li>
</ul>

<h2 id="linha">De 24 a 28 de dezembro</h2>
{linha}
<p>Hoje: <a href="magia.html">Magia</a>, <a href="magias.html">Todas as magias</a>,
<a href="catalisadores.html">Catalisadores e vassouras</a>, <a href="armaduras.html">Armaduras</a> e
<a href="estruturas.html">Estruturas</a>.</p>
{p.idas(SLUG)}"""
