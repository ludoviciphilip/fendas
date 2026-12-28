"""Página comemorativa da versão 0.12, "Narrativa". Conta como era na época (ver versoes_comum.py)."""
from pathlib import Path

import versoes_comum as vc

SLUG = "versao-0-12"
TITULO = "0.12 — Narrativa"


def pagina(c: dict, out: Path, arte) -> tuple[str, str]:
    p = vc.criar(c, out, arte, "v012")
    numeros = p.numeros([
        ("14", "subversões, da 0.12.0 à 0.12.13"), ("5h25", "entre a primeira e o fechamento"),
        ("1,9 mil", "linhas de código novas no mod*"), ("7", "abas no Diário"),
    ])
    linha = p.linha([
        ("22/12, 12h41", "0.12.0: o Diário vira constelação", "Pistas em grupo e o primeiro ato guardado como anotações."),
        ("22/12, 13h34", "0.12.1: pistas nas construções", "Bilhetes e pedras marcadas, ligados à aba de lugares do Diário."),
        ("22/12, 13h42", "0.12.2: os sonhos", "Ao acordar, cada um pode ter o seu, e alguns são do grupo."),
        ("22/12, 13h53", "0.12.4: a votação", "Secreta, com segunda rodada em caso de empate e um registro do que foi decidido."),
        ("22/12, 14h04", "0.12.6: a primeira história completa", "Começa por descoberta, sem aviso, e termina em votação."),
        ("22/12, 15h11", "0.12.8: fim da janela cinza nas conversas", "As telas de povo e de origem também ganharam páginas."),
        ("22/12, 16h30", "0.12.9 a 0.12.12: os feixes de luz", "Na torre do mago, no castelo e no templo da selva."),
        ("22/12, 18h05", "0.12.13: ler com o controle", "O texto do Diário passa a rolar pelo analógico direito."),
    ])
    return TITULO, f"""<h1>{TITULO}</h1>
<p class="v11-abre">A 0.11 encheu o mundo de gente. Faltava o mundo ter o que contar sem mandar ninguém fazer lista de
compras: nada de "vá até lá e faça isso". A 0.12 é curta, de uma tarde só, e é a versão em que a história passa a chegar por
bilhetes, pedras marcadas, sonhos e discussões de fogueira que acabam em voto.</p>
{numeros}
<p class="v-nota">* Linhas de TypeScript acrescentadas em addon/src entre o fechamento da 0.11 e o da 0.12, contadas pelo Git, sem os arquivos gerados.</p>
{p.indice([("diario", "O Diário"), ("mundo", "Pistas e luz"), ("sonhos", "Sonhos"), ("voto", "Votação"), ("historia", "A primeira história"), ("bastidores", "Bastidores"), ("linha", "Linha do tempo")])}

<h2 id="diario">Um céu no lugar da lista</h2>
{p.muda("O que havia para fazer aparecia como uma trilha de tarefas, com o próximo passo marcado.",
        "O Diário é um céu escuro. Cada anotação é uma estrela, fios ligam umas às outras, e você lê o que juntou.")}
{p.larga("constelacao", "Montagem com a arte das telas do Diário da época: abas, estrelas e fios. Não é uma captura do jogo.")}

<h2 id="mundo">O que estava escrito nas paredes</h2>
<p>As construções que já existiam ganharam bilhetes e pedras marcadas. Quem repara guarda a pista no Diário, e o grupo junta os
pedaços. Três lugares passaram também a chamar de longe, com feixes de luz: a torre do mago, o castelo e o templo da selva.
O que as pistas dizem fica no jogo.</p>
{p.larga("bilhete_feixe", "O modelo do bilhete e quatro quadros da textura do feixe de luz, ampliados")}

<h2 id="sonhos">Dormir deixou de ser só pular a noite</h2>
<p>Ao acordar, às vezes fica um sonho. Pode ser só seu ou de várias pessoas ao mesmo tempo, e ele vai para uma aba própria do
Diário. Na mesma versão, agachar passou a acordar quem está sonhando e os sonhos antigos voltaram a aparecer.</p>

<h2 id="voto">O grupo decide</h2>
{p.muda("Cada um tocava o seu pedaço da aventura, e nada dependia de os amigos concordarem.",
        "Há decisões do grupo: vota quem está presente, com pelo menos três pessoas, em segredo. No fim aparece só o placar.")}
<p>Empate leva a uma segunda rodada. Se empatar de novo, nada muda e a votação fica aberta para outro dia. O que se decide é
definitivo, e quem faltou lê depois o que foi resolvido.</p>

<h2 id="historia">A primeira história</h2>
<p>Ela não avisa que começou. Alguém esbarra em alguma coisa, ou ouve um boato de quem anda pela estrada. Do resto não se fala
aqui. Na época, ela foi guardada para ser jogada em grupo: era o tipo de coisa que se estraga testando sozinho.</p>

<h2 id="bastidores">Bastidores</h2>
<ul>
<li><strong>A luz que deu trabalho.</strong> O feixe da torre do mago nasceu como partícula, virou blocos de luz, encostou na
ponta da torre e, por fim, passou a nascer fino e abrir. Foram quatro subversões para acertar um raio de luz.</li>
<li><strong>Dois times ao mesmo tempo.</strong> Antes de a 0.12 fechar, a 0.13 já tinha começado: a espada longa ganhava golpes
novos às 14h26, e a narrativa só terminou às 18h06.</li>
<li><strong>Esperar os bonecos pousarem.</strong> O teste da votação precisou aprender a esperar os jogadores de mentira
chegarem ao chão antes de começar.</li>
</ul>

<h2 id="linha">Uma tarde</h2>
{linha}
<p>Hoje: <a href="missoes.html">Missões</a>, <a href="estruturas.html">Estruturas</a> e <a href="primeiros-passos.html">Primeiros Passos</a>.</p>
{p.idas(SLUG)}"""
