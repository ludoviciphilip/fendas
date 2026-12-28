"""Página comemorativa da versão 0.13, "Combate e chefes". Conta como era na época (ver versoes_comum.py)."""
from pathlib import Path

import versoes_comum as vc

SLUG = "versao-0-13"
TITULO = "0.13 — Combate e chefes"


def pagina(c: dict, out: Path, arte) -> tuple[str, str]:
    p = vc.criar(c, out, arte, "v013")
    numeros = p.numeros([
        ("38h", "da 0.13.0 à 0.13.51"), ("20,8 mil", "linhas de código novas no mod*"),
        ("5", "chefes com luta nova e própria"), ("17", "conjuntos de armadura modelados"),
    ])
    linha = p.linha([
        ("22/12, 14h26", "0.13.0: a espada longa", "Golpes especiais e alcance por tipo de arma, começando por ela."),
        ("22/12, 22h00", "0.13.11: peso nos golpes", "Parada no impacto, som e tremor só quando acerta, um ritmo para cada arma."),
        ("22/12, 22h53", "0.13.12: armas em 3D", "Espada de ferro e Espada Celeste são as primeiras."),
        ("23/12, 3h17", "0.13.24: Cinzas de Guerra com animação", "Cada técnica com o corpo inteiro e efeito desenhado."),
        ("23/12, 6h24", "0.13.30: arcos e armas de fogo", "Os arcos passam a mirar no alvo preso."),
        ("23/12, 6h47", "0.13.31: o Rei Sitiado", "A primeira luta em três fases."),
        ("23/12, 13h41", "0.13.36: as armaduras", "Dezesseis conjuntos entram de uma vez; o de cobre vem depois."),
        ("23/12, 18h21", "0.13.43: cabelos em 3D", "Oito cortes e dez cores."),
        ("23/12, 21h38", "0.13.48: as quatro armas que faltavam", "Espada curta, machadinha, luvas e os golpes próprios do tridente."),
        ("24/12, 0h11", "0.13.49: chefes em grupo", "Vida e postura crescem com a companhia; sozinho, nada muda. Chega o novo Capitão Bandido."),
        ("24/12, 4h49", "0.13.51: fim", "Guardião de Gelo e Devorador da Selva fecham a fila dos chefes."),
    ])
    chefes = "".join(f'<article class="card"><h3>{n}</h3>{p.img("chefe_" + i, n + " (render do modelo)")}<p>{t}</p></article>' for i, n, t in [
        ("rei_sitiado", "Rei Sitiado", "Três fases, e cada uma faz uma pergunta diferente a quem está lutando."),
        ("capitao_bandido", "Capitão Bandido", "Duelista: finta, joga areia nos olhos e chama um arqueiro."),
        ("cleriga_corrompida", "Clériga Corrompida", "Luta em três fases, com um ritual no meio."),
        ("guardiao_gelo", "Guardião de Gelo", "Lento, enorme e com o chão a favor dele."),
        ("devorador_selva", "Devorador da Selva", "Puxa, morde, chicoteia. E engole."),
    ])
    return TITULO, f"""<h1>{TITULO}</h1>
<p class="v11-abre">O mundo já tinha gente e história. Só que brigar ainda era, no fundo, clicar. A 0.13 pegou cada arma,
cada chefe e cada peça de roupa e perguntou como aquilo deveria parecer e pesar na mão. A resposta levou um dia e meio, e a
espada nunca mais balançou só o braço.</p>
{numeros}
<p class="v-nota">* Linhas de TypeScript acrescentadas em addon/src entre o fechamento da 0.12 e o da 0.13, contadas pelo Git, sem os arquivos gerados.</p>
{p.indice([("armas", "Armas"), ("cinzas", "Técnicas"), ("chefes", "Chefes"), ("armaduras", "Armaduras"), ("cabelos", "Vestidos e cabelos"), ("bastidores", "Bastidores"), ("linha", "Linha do tempo")])}

<h2 id="armas">Cada arma, um jeito de lutar</h2>
{p.muda("Seis famílias de golpe, e as armas eram ícones pequenos esticados pelo jogo.",
        "Espada longa e curta, adaga, katana, machado, machadinha, alabarda, lança, maça, tridente, luvas e espadona, cada tipo com golpes e modelos próprios.")}
<p>O golpe passou a ferir quando a lâmina passa, e não quando o botão é apertado. A câmera ganhou uma trava no alvo, a barra de
chefe virou desenho nosso, e apareceram faixas de dificuldade, forças e fraquezas que se descobrem lutando.</p>
{p.larga("armas_familia", "Desenho de conceito: a família de armas de ferro e a mesma espada em sete materiais")}
{p.duo(("espadas_materiais", "Os modelos da espada longa nos sete materiais"), ("lanca_maca", "Lanças e maças, em prévia dos modelos"))}

<h2 id="cinzas">Cinzas, técnicas e armas com nome</h2>
<p>As Cinzas de Guerra ganharam movimento próprio e efeito desenhado. Vieram dezenas de novas, até toda arma ter pelo menos cinco
técnicas suas. As armas especiais ganharam uma que só elas têm, e um arsenal de dez armas marcantes deu a cada uma um lugar no
mundo para ser encontrada.</p>
{p.larga("arsenal", "Desenho de conceito: o arsenal das armas marcantes")}

<h2 id="chefes">Chefes que mudam o que você faz</h2>
{p.muda("Os chefes anunciavam os golpes e se enfureciam, em arenas abertas.",
        "Cada fase muda o que se precisa fazer, todo golpe tem uma saída, e a arena se fecha numa porta de névoa.")}
<p>A porta de névoa veio de uma ideia à moda dos jogos Souls: quem entrou só sai vencendo ou caindo, e os amigos podem chegar a
qualquer momento. As masmorras ganharam salões grandes o bastante para a briga.</p>
<div class="grid">{chefes}</div>
<p>Fichas e saques em <a href="inimigos.html">Inimigos</a>.</p>

<h2 id="armaduras">A armadura aparece</h2>
<p>Malha, couro, ouro e o resto trocaram o desenho do jogo por modelo próprio, e dez conjuntos especiais entraram com
habilidade para quem veste as quatro peças. Dá para usar a proteção de um e a aparência de outro.</p>
{p.duo(("armaduras_1", "Conjuntos comuns e especiais, nos modelos do jogo"), ("armaduras_2", "Mais conjuntos especiais, nos modelos do jogo"))}

<h2 id="cabelos">Vestidos, escolha de corpo e cabelo</h2>
<p>Os conjuntos especiais ganharam um segundo corte, com vestidos cujas saias deram mais trabalho que muito chefe: perna que
atravessa o pano, mão que atravessa a capa, bota que fura a barra. Cada coisa virou uma subversão.</p>
{p.larga("vestidos", "Seis dos vestidos, nos modelos da época")}
<p>Junto vieram os cabelos em 3D, com mechas que balançam. Eles aparecem na <a href="versao-0-14.html">página da 0.14</a>, já
sobre os corpos novos.</p>

<h2 id="bastidores">Bastidores</h2>
<ul>
<li><strong>Segurar o botão.</strong> Queríamos um golpe forte para quem segurasse o ataque. Medimos: segurar manda um aviso só,
igual a um clique, e nada quando solta. Não dá. O golpe forte ficou no agachar.</li>
<li><strong>O punho furado.</strong> O desenho do Punho do Colosso saiu cheio de buracos porque o recorte confundia pedra cinza com
o fundo cinza.</li>
<li><strong>Vencido é vencido.</strong> Depois da primeira vitória sobre o Rei, a fase 3 voltou aos golpes originais. Quando a luta é
justa, conserta-se a câmera e a mira, não o chefe.</li>
<li><strong>O golpe que chegava antes.</strong> Os bônus não entravam no corpo a corpo porque o jogo entrega o dano antes de avisar
que houve um clique.</li>
</ul>

<h2 id="linha">Um dia e meio</h2>
{linha}
<p>Hoje: <a href="combate.html">Combate</a>, <a href="armas.html">Armas</a>, <a href="tecnicas.html">Técnicas e Cinzas</a> e
<a href="armaduras.html">Armaduras</a>.</p>
{p.idas(SLUG)}"""
