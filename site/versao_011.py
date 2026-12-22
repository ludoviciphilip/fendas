"""Página comemorativa da versão 0.11, "O Mundo Vivo". Conta como era na época: números e imagens são fixos
(site/assets/historia/v011/, gerados por congela_v011.py) e não acompanham mudanças futuras do mod."""
import shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent
ORIGEM = SITE / "assets/historia/v011"
REL = "assets/historia/v011"
SLUG = "versao-0-11"
TITULO = "0.11 — O Mundo Vivo"

CSS = """
.page-banner{height:auto;aspect-ratio:1584/672;max-height:560px}
.page-banner img{object-position:center 60%}
.page-banner .overlay{background:linear-gradient(180deg,transparent 55%,rgba(11,11,13,.55) 82%,var(--bg) 100%)}
@media (max-width:900px){.page-banner{height:auto}}
.v11-abre{font-size:1.2rem;line-height:1.75}
.v11-abre::first-letter{font-family:var(--serif);font-size:3.4rem;float:left;line-height:.9;padding:.25rem .6rem 0 0;color:var(--gold)}
.v11-num{display:grid;grid-template-columns:repeat(4,1fr);gap:.8rem;margin:2rem 0;font-family:var(--sans);padding:0;list-style:none}
.v11-num li{border:1px solid var(--border);border-radius:8px;padding:.9rem .6rem;text-align:center;background:var(--panel);font-size:.82rem;color:var(--ink-dim);line-height:1.35}
.v11-num b{display:block;font-family:var(--serif);font-size:1.9rem;color:var(--gold);font-weight:600;line-height:1.2}
.v11-larga{margin:1.4rem 0}
.v11-larga img{aspect-ratio:auto!important}
.v11-duo{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin:1.4rem 0;align-items:start}
.v11-duo .shot img{aspect-ratio:16/9;object-fit:cover}
.v11-duo.hud .shot img{aspect-ratio:auto}
.v11-evo{border:1px solid var(--border);border-radius:9px;background:var(--panel);padding:.9rem 1rem 1rem;margin:1rem 0}
.v11-evo h3{margin:.1rem 0 .2rem}
.v11-evo p{margin:.1rem 0 .7rem;color:var(--ink-dim);font-size:.98rem}
.v11-evo>div{display:grid;grid-template-columns:repeat(4,1fr);gap:.6rem}
.v11-evo .shot img{aspect-ratio:12/11;object-fit:cover}
.v11-gente{display:grid;grid-template-columns:repeat(6,1fr);gap:.5rem;margin:1.2rem 0}
.v11-gente img{width:100%;height:auto;display:block;border-radius:6px;border:1px solid var(--border)}
.v11-gente figure{margin:0}
.v11-gente figcaption{font-family:var(--sans);font-size:.72rem;color:var(--ink-dim);text-align:center;margin-top:.2rem}
.v11-linha{list-style:none;padding:0 0 0 1.3rem;margin:1.4rem 0;border-left:2px solid var(--gold-dim)}
.v11-linha li{position:relative;margin:0 0 1.1rem}
.v11-linha li::before{content:"";position:absolute;left:-1.68rem;top:.55rem;width:.65rem;height:.65rem;border-radius:50%;background:var(--gold)}
.v11-linha time{display:block;font-family:var(--sans);font-size:.78rem;color:var(--gold)}
@media (max-width:760px){.v11-num,.v11-evo>div{grid-template-columns:1fr 1fr}.v11-duo{grid-template-columns:minmax(0,1fr)}.v11-gente{grid-template-columns:repeat(3,1fr)}}
"""

EVO = [
    ("verme_dunas", "enemy_dune_worm_1", "Verme das Dunas", "Era uma pilha de placas amarelas. Virou uma boca com dentes que mergulha na areia e irrompe perto de você."),
    ("rei_sitiado", "enemy_sieged_king_1", "O Rei Sitiado", "O dono do castelo ganhou capa, corrente, uma animação de morte e duas fúrias."),
    ("urso_musgo", "enemy_moss_bear_1", "Urso-de-Musgo", "De mesa verde com pernas a um bicho que carrega um jardim nas costas."),
    ("devorador_selva", "enemy_jungle_devourer_1", "Devorador da Selva", "O campeão em detalhes da versão: 249 cubos, quatro patas e uma flor no lugar do rosto."),
    ("alcateia_sombra", "enemy_shadow_wolf_1", "Alcateia Sombria", "Na primeira versão nem dava para ver a cabeça."),
    ("guardiao_gelo", "enemy_ice_guardian_1", "Guardião de Gelo", "Trocou o graveto azul por um espadão de cristal."),
    ("capitao_bandido", "enemy_bandit_captain_1", "Capitão Bandido", "Chifres, armadura de verdade e um avanço que castiga quem foge em linha reta."),
    ("cleriga_corrompida", "enemy_cult_cleric_1", "Clériga Corrompida", "Uma silhueta escura que virou a chefe de um culto."),
    ("cultista_iniciado", "enemy_cult_initiate_1", "Cultista Iniciado", "O capuz agora tem fundo, e é de lá que ele olha."),
    ("fanatico_adaga", "enemy_dagger_fanatic_1", "Fanático da Adaga", "Costuras, máscara e duas lâminas curvas."),
    ("bandido_raso", "enemy_bandit_grunt_1", "Bandido Raso", "O primeiro inimigo que quase todo mundo encontra na estrada."),
    ("bandido_arqueiro", "enemy_bandit_archer_1", "Bandido Arqueiro", "A corda do arco dele se move quando ele puxa."),
]
VILAS = {
    "herdeiro": "Pedra, madeira, moinho e gente desconfiada que acaba guardando o melhor pão para você.",
    "feerico": "Uma clareira de cogumelos gigantes que brilha de longe à noite.",
    "shadar": "Torres baixas, ametista e uma neblina que parece prestar atenção.",
    "mudapele": "Totens, fogueiras e um bando que cumprimenta cheirando.",
    "ventano": "Postos altos presos por correntes, onde o vento é tratado como parente.",
    "forjado": "Uma oficina de cobre que ainda está aprendendo a ser uma casa.",
}
DISS = [
    ("hostil_desbotados_1", "Desbotados", "Shadar-kai que perderam o Véu, e a cor junto."),
    ("hostil_sem_volta_1", "Sem-Volta", "Mudapeles que não conseguem mais voltar a ser gente."),
    ("hostil_quebra_juras_1", "Quebra-Juras", "Feéricos que vivem de promessas rompidas."),
    ("hostil_carcereiros_1", "Carcereiros", "Ventanos que querem Zéfira acorrentada de novo."),
    ("hostil_ocos_1", "Ocos", "Forjados de núcleo apagado, ainda cumprindo ordens antigas."),
]
OBRAS = [
    ("castelo", "estr_castelo_ruinas_1", "Castelo em Ruínas"), ("forte", "estr_forte_bandidos_1", "Forte de Bandidos"),
    ("torre_mago", "estr_torre_mago_1", "Torre do Mago"), ("acampamento", "estr_acampamento_bandidos_1", "Acampamento de Bandidos"),
    ("cripta_neve", "estr_cripta_neve_1", "Cripta de Neve"), ("templo_selva", "estr_templo_selva_1", "Templo da Selva"),
    ("mina_deserto", "estr_mina_deserto_1", "Mina do Deserto"), ("cripta_afundada", "estr_cripta_afundada_1", "Cripta Afundada"),
]
LINHA = [
    ("21/12, 7h11", "A primeira peça", "Os primeiros documentos de arte e o sistema que espalha construções raras pelo mundo."),
    ("21/12, 9h08", "Um mundo no papel", "Seis vilas, quatro masmorras, castelo, forte, torre e mais de vinte missões já existiam. Feias, mas existiam."),
    ("21/12, 18h10", "0.11.10: o mundo nasce sozinho", "Um erro de nome impedia as vilas de surgirem naturalmente. Daqui em diante, dá para topar com elas andando."),
    ("21/12, 18h32", "0.11.11: 36 rostos", "Todos os moradores refeitos a partir da arte conceitual."),
    ("21/12, 19h52", "0.11.13: a primeira vila de verdade", "O acampamento Mudapele, refeito inteiro pelo concept. As outras cinco vieram em menos de uma hora."),
    ("21/12, 21h53", "0.11.18: castelo, forte, torre e acampamento", "Cada um com guardas, saque e luz própria. As quatro entradas de masmorra vieram logo depois."),
    ("21/12, 23h02", "0.11.21: os dissidentes", "Quinze inimigos, três para cada um dos cinco povos que têm um grupo hostil."),
    ("22/12, 1h21", "0.11.28: os últimos inimigos refeitos", "Os doze do Overworld terminam a terceira vida."),
    ("22/12, 2h02", "0.11.30: gente da estrada", "Os nômades chegam com doze histórias."),
    ("22/12, 2h47", "0.11.31: a primeira conversa com rosto", "O protótipo da tela de diálogo dá certo e puxa todas as outras interfaces."),
    ("22/12, 11h58", "0.11.41: fim", "As vilas aprendem a conversar, e a versão fecha."),
]


def pagina(c: dict, built: dict, vilas: dict, races: list, out: Path, arte) -> tuple[str, str]:
    dst = out / REL
    dst.mkdir(parents=True, exist_ok=True)
    for f in ORIGEM.iterdir():
        shutil.copy(f, dst / f.name)
    esc = arte.esc

    def img(nome, cap):
        if not (ORIGEM / nome).exists():
            arte._warn(f"0.11: imagem ausente {nome}")
            return ""
        return arte.zoom_jogo(f"{REL}/{nome}", cap)

    larga = lambda nome, cap: f'<div class="v11-larga">{img(nome, cap)}</div>'
    duo = lambda a, b: f'<div class="v11-duo">{a}{b}</div>'
    evo = "".join(
        f'<article class="v11-evo"><h3>{esc(nome)}</h3><p>{esc(txt)}</p><div>{img(f"{i}_1.webp", "1ª versão")}{img(f"{i}_2.webp", "2ª versão")}'
        f'{arte.zoom(c, k, "Conceito")}{img(f"{i}_3.webp", "Como ficou")}</div></article>' for i, k, nome, txt in EVO)
    plural = {r["id"]: r["plural"] for r in races}
    vcards = "".join(f'<article class="card"><h3>{esc(vilas.get(r, r))} <span class="badge">{esc(plural.get(r, r))}</span></h3><p>{esc(t)}</p>'
                     f'{arte.pair(c, f"{r}_village_1", built.get(r), vilas.get(r, r))}</article>' for r, t in VILAS.items())
    papeis = [("mercador", "Mercador"), ("mestre", "Mestre"), ("missoes", "Missões"), ("morador_a", "Morador"), ("morador_b", "Morador"), ("guarda", "Guarda")]
    gente = "".join(f'<figure><img src="assets/renders/npc_{r}_{p}.webp" alt="{esc(n)} dos {esc(plural.get(r, r))}" loading="lazy" width="420" height="560"><figcaption>{esc(n)}</figcaption></figure>'
                    for r in VILAS for p, n in papeis)
    diss = "".join(arte.zoom(c, k, f"{n}: {t}") for k, n, t in DISS)
    obras = "".join(f'<article class="card"><h3>{esc(n)}</h3>{arte.pair(c, k, built.get(b), n)}</article>' for b, k, n in OBRAS)
    linha = "".join(f"<li><time>{q}</time><strong>{esc(t)}.</strong> {esc(d)}</li>" for q, t, d in LINHA)
    numeros = "".join(f"<li><b>{n}</b>{t}</li>" for n, t in [
        ("6", "vilas, uma para cada povo"), ("36", "moradores com rosto, ofício e retrato"), ("27", "inimigos novos no Overworld"), ("8", "construções e masmorras"),
        ("26", "missões de vila"), ("12", "histórias de nômades"), ("6.556", "cubos nos modelos de moradores e inimigos"), ("29", "horas entre a primeira peça e a última")])

    return TITULO, f"""<h1>{TITULO}</h1>
<p class="v11-abre">Antes da 0.11, o Overworld era o lugar onde a gente guardava os baús. A aventura morava no céu, do outro lado
da Fenda, e aqui embaixo só havia o Minecraft de sempre. Esta é a versão em que alguém acendeu uma luz na estrada. Agora há
gente morando no mundo: gente que vende, que briga, que perdeu alguma coisa, e que lembra de você.</p>
<ul class="v11-num">{numeros}</ul>
<nav class="chips" aria-label="Seções"><a href="#antes">Antes e depois</a><a href="#vilas">Seis vilas</a><a href="#gente">Moradores</a><a href="#inimigos">Inimigos</a><a href="#dissidentes">Dissidentes</a><a href="#construcoes">Construções</a><a href="#estrada">Estrada e missões</a><a href="#telas">Interfaces</a><a href="#bastidores">Bastidores</a><a href="#linha">Linha do tempo</a><a href="#depois">O que vem depois</a></nav>

<h2 id="antes">Era uma vez um bloco de terra</h2>
<p>A primeira vila que apareceu no jogo foi esta. O código procurava um terreno plano e, sem achar, resolveu fabricar um:
um bolo de terra no meio do mar, com veios de magenta e uma cachoeira por dentro.</p>
{larga("vila_pilar.jpg", "A primeira vila, vista de longe. Ninguém quis morar.")}
<p>Depois vieram as casas. Tecnicamente, eram casas.</p>
{duo(img("vila_caixa.jpg", "Antes: uma caixa de bambu com a fogueira na porta"), img("vila_mudapele.jpg", "Depois: o Acampamento da Pele-Mãe, feito a partir do conceito"))}
<p>A virada foi uma regra simples: <strong>o conceito é o alvo</strong>. Se o texto diz uma coisa e a imagem mostra outra, vale a
imagem. Tudo o que você vê abaixo foi refeito assim.</p>

<h2 id="vilas">Seis povos, seis vilas</h2>
<p>Elas são raras: no máximo uma por região de 1500 por 1500 blocos. Achar uma é para ser um acontecimento. Cada vila tem chão,
árvores, neblina, luz e partículas próprias. As três primeiras imagens são prints do jogo. Nos
quadros, "no jogo" é um render da construção.</p>
{larga("vila_feerico_noite.jpg", "A Clareira do Orvalho Eterno, vista da outra margem, à noite")}
{duo(img("vila_shadar.jpg", "O enclave dos Shadar-kai ao entardecer"), img("vila_feerico.jpg", "A clareira dos Feéricos de dia"))}
{vcards}

<h2 id="gente">Trinta e seis moradores</h2>
<p>São seis por povo: mercador, mestre, responsável pelas missões, dois moradores e um guarda. Nenhum é uma troca de cor do outro.</p>
<div class="v11-gente">{gente}</div>
<p>Conheça a história de cada povo em <a href="racas.html">Povos</a>.</p>

<h2 id="inimigos">Doze inimigos que viveram três vezes</h2>
<p>Os inimigos do Overworld foram feitos, refeitos e feitos de novo. A primeira versão só servia para apanhar. A segunda já tinha
cara. A terceira nasceu do conceito, com o golpe anunciado pela postura do corpo: quem presta atenção esquiva.</p>
{evo}
<p>Atributos e saques em <a href="inimigos.html">Inimigos e Criaturas</a>.</p>

<h2 id="dissidentes">Ninguém é "a raça má"</h2>
<p>Quinze inimigos vêm dos próprios povos. São grupos que levaram longe demais uma dor que todos ali conhecem. Cada um tem sua
região, seu horário e um motivo.</p>
<div class="gallery">{diss}</div>
<p>O maior deles, o Chifrudo Sem-Volta, virou o padrão de qualidade da versão. Ele ganhou uma investida de quatro patas mais rápida
que a sua corrida. Correr não adianta: saia da frente. Todos estão em <a href="dissidentes.html">Dissidentes</a>.</p>

<h2 id="construcoes">Lugares que valem o desvio</h2>
{larga("forte_noite.jpg", "Um Forte de Bandidos aceso no deserto")}
{obras}
<p>O que se encontra lá dentro está em <a href="estruturas.html">Estruturas</a>, escondido para quem prefere descobrir.</p>

<h2 id="estrada">Gente da estrada, gente da vila</h2>
<p>Longe das vilas andam os <strong>nômades</strong>, sozinhos ou em caravana. Quase todos perderam alguma coisa. Se você ajudar, eles
voltam outro dia e lembram do que você escolheu. As doze histórias não estão nesta wiki, e isso é de propósito.</p>
{larga("dialogo.jpg", "Sálvia-que-Ri, artista de estrada, na primeira noite da tela de diálogo")}
{larga("caravana.jpg", "Uma caravana de Forjados com a vigia Pedrina, perto de um forte")}
<p>Nas vilas, são <strong>26 missões</strong>. Nenhuma começa sozinha: alguém pede, e você pode dizer não. Os moradores comentam o
assunto, algumas conversas pedem a sua opinião, e o fim da história é contado no posto, com calma, quando você volta.</p>

<h2 id="telas">As telas também mudaram de mundo</h2>
<p>No meio do caminho, o jogo já tinha rostos, vilas e histórias, mas as conversas ainda abriam na janela cinza do Minecraft. A
solução foi redesenhar as telas em azul-noite e ouro velho, com rachaduras nos cantos, como um céu que trincou.</p>
{duo(img("hud_antiga.jpg", "Antes: barras coladas no canto"), img("hud_nova.jpg", "Depois: medalhão de nível e barras finas")).replace("v11-duo", "v11-duo hud")}
{duo(img("loja.jpg", "A loja, com o retrato de quem vende"), img("origem.jpg", "A escolha de origem, na primeira versão jogável"))}
{larga("povo.jpg", "A escolha de povo, na primeira versão jogável. O personagem ainda estava torto; foi endireitado no mesmo dia.")}
<p>Vida, diálogo, Diário, lojas, atributos, povo e origem têm tela própria, pensada também para o controle. Antes de comprar, cada arma e
habilidade agora conta o que faz e um pedacinho da sua lenda.</p>

<h2 id="bastidores">Bastidores (ou: coisas que deram errado)</h2>
<ul>
<li><strong>O golpe invisível.</strong> Durante muitas versões, os inimigos batiam sem mexer um braço. As animações existiam, mas o jogo
não encontrava o nome delas.</li>
<li><strong>As flechas de mentira.</strong> Tiros de inimigos acertavam e não doíam. O motor recusava aquele tipo de dano em silêncio. Quando
foi corrigido, até a Zéfira ficou mais perigosa.</li>
<li><strong>O mundo vazio.</strong> Tudo passava nos testes, e ninguém achava uma vila sequer. O código comparava o nome do Overworld com
um nome que o jogo nunca usa.</li>
<li><strong>O robô e o filho.</strong> Um Forjado nômade pediu ajuda para achar a máscara do filho. Forjados são construtos de pedra e cobre.
A história dele foi reescrita.</li>
<li><strong>O sinal que sumia.</strong> O Minecraft apagava o símbolo de porcentagem das telas. Uma passiva que prometia "10% menos dano"
aparecia como "-10 de dano".</li>
<li><strong>Duas janelas pelo preço de uma.</strong> Uma regra com três condições fez a tela nova abrir por cima da antiga.</li>
</ul>
{duo(img("bug_magenta.jpg", "Quando a textura aponta para a pasta errada"), img("bug_janelas.jpg", "Duas janelas pelo preço de uma"))}

<h2 id="linha">Vinte e nove horas</h2>
<p>Horários tirados do histórico do projeto. Entre a primeira peça e o fechamento foram 271 registros de mudança.</p>
<ol class="v11-linha">{linha}</ol>

<h2 id="depois">O que vem depois</h2>
<p>O mundo agora tem gente. O próximo passo é ele ter memória. A próxima atualização é a da <strong>narrativa</strong>: pistas em vez de
listas de tarefas, sonhos e decisões tomadas pelo grupo. Depois vêm novos povos jogáveis e a volta ao céu, com o Arquipélago refeito.
A arte do que ainda está por vir já aparece na <a href="galeria.html">Galeria</a>.</p>
<blockquote>Se encontrar alguém na estrada, pergunte que notícias traz. Nem tudo o que se ouve por aí é conversa fiada.</blockquote>"""
