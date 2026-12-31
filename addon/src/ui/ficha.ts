// Ficha do que se compra: lore curta, o que faz e o que exige. Números e textos de efeito vêm do código, nunca repetidos aqui.
import { TIROS } from "../combat/tiro_dados";
import { PISTA_TECNICA, sabeTecnica, tecnicaDaArma } from "../build/tecnicas_tiro";
import { ItemStack, Player } from "@minecraft/server";
import { ATTR_NAMES, AttrKey, getData } from "../core/data";
import { total } from "../combat/state";
import { ABILITIES } from "../classes/abilities";
import { SKILLS, WEAPON_NAMES, propriaDe, reqDe } from "../build/memory";
import { MAX_NIVEL, ehMagia, nivelDe, textoFoco, textoProximo } from "../magia/maestria";
import { VEU, seguraTexto } from "../magia/veu_dados";
import { ajusteDe } from "../magia/ajustes";
import { VARINHAS, varinhaDe } from "../magia/varinhas_dados";
import { CATALYSTS, CUSTOM_WEAPONS, SCHOOL_NAME, bonusArma, fmtScaling, potenciaDe } from "../build/scaling";
import { Janela } from "./janela";
import { comChave, deOnde } from "./conquistas";
import { FONTE } from "../build/fontes";
import { pedidosDaAula } from "../quests/requisitos";
import { custoMana } from "../classes/abilities";

const LORE_SKILL: Record<string, string> = {
  revoo_curto: "Quem recua sabendo para onde ainda está caçando.",
  prego_longo: "Os velhos arqueiros diziam que uma boa flecha também serve de fechadura.",
  quatro_voltas: "Cada roldana guarda uma volta, e a flecha leva as quatro consigo.",
  sentinela_manivela: "Um vigia que não dorme, enquanto a corda durar.",
  baioneta: "Quando a pólvora não basta, o mosquete ainda tem uma ponta.",
  coice_chao: "O coice que derruba o ombro também levanta o homem.",
  tiro_quebra: "Há conversas que terminam antes da resposta.",
  seis_nomes: "Diz o nome de cada um antes, para não errar a conta.",
  bobina_presa: "O raio não escolhe caminho. A bobina escolhe por ele.",
  caldeira: "O ponteiro passou do vermelho e ninguém largou o gatilho.",
  arrastao: "Na costa, rede boa não pergunta o que trouxe.",
  tres_passos: "Um, dois, três: e o chão responde a cada um.",
  brado: "Antes da primeira espada, houve o primeiro grito.",
  estrondo: "Toda ópera começa pedindo silêncio. Esta pede do jeito dela.",
  marcha_trovao: "Ninguém se cansa enquanto o compasso não deixa.",
  canto_abrigo: "Havia uma casa nesta cantiga. Ainda dá para se esconder nela.",
  coro_hipnotico: "Vieram ouvir de perto. Ninguém lembra por que estava bravo.",
  acalanto: "Cantado baixo, para quem já esqueceu que um dia foi criança.",
  grande_final: "Aplausos são opcionais. Sobreviver a eles, nem sempre.",
  orbe: "O primeiro feitiço que se aprende, e o último que se esquece.",
  luz: "Quem ensina este milagre sempre pergunta por quem você vai acendê-lo.",
  saraivada: "Uma flecha é uma pergunta. Cinco são uma resposta.",
  passo_sombrio: "A sua sombra chega primeiro. Você só a acompanha.",
  bosque: "A floresta não toma partido. Mas, se pedirem com educação, ela se inclina.",
  palma: "Os monges treinam batendo em sinos. O sino não quebra. O silêncio, sim.",
  fogo_fatuo: "Não siga as luzes do brejo. Mande-as.",
  sarca: "Cresce onde ninguém plantou, e não deixa passar quem vem com pressa.",
  sapo_brejo: "Ele jura que foi sem querer. Todas as vezes.",
  nuvem_estimacao: "Não obedece. Só concorda, depois de um tempo.",
  constelacao: "Quem desenha no céu devagar costuma ser lido por ele.",
  sombra_desobediente: "Ela obedece na maior parte das vezes. A parte menor é a que preocupa.",
  sementes_travessas: "Plante com carinho. Elas não vão ficar onde você plantou.",
  livro_faminto: "Não o deixe na mesma estante dos livros de receitas.",
  maldicao: "Não é ódio. É um nome dito devagar demais.",
  lanca_raios: "O trovão vem depois, para contar aos outros.",
  giro_lamina: "Cercado é só um nome para quem tem inimigos em todas as direções certas.",
  investida: "A coragem e a pressa deixam as mesmas pegadas.",
  pisotao: "O chão guarda memória de quem o fez tremer.",
  chuva_flechas: "Atire no céu com cuidado: ele costuma devolver.",
  lanca_gelo: "Gelo tirado de um inverno que ainda não aconteceu.",
  teleporte: "Por um instante você não está em lugar nenhum. Não repare na vista.",
  meteoro: "Uma estrela a menos. Ninguém conta, até alguém contar.",
  julgamento: "A luz desce igual para todos. O peso é que muda.",
  escudo_fe: "Feito de uma promessa, e resiste enquanto alguém acreditar nela.",
  dreno: "Toda vida quer continuar. Esta só troca de dono.",
  tempestade: "Dez raios, e nenhum pede licença.",
  explosao_arcana: "Conter é a parte difícil. Soltar, qualquer um solta.",
  fio_execucao: "O carrasco afiava a lâmina todas as noites, para que ninguém precisasse de dois golpes.",
  fenda_terrestre: "A terra já estava rachada. A maça só mostra onde.",
  passo_fantasma: "Dizem que a sombra dele chegava depois. Com medo, talvez.",
  grito_guerra: "A primeira palavra de toda língua foi um grito. Esta ainda se lembra.",
  contra_golpe: "Quem ensinava esta guarda nunca atacou ninguém. Enterrou muitos.",
  machado_giratorio: "Ele sempre volta. É a parte difícil de explicar às visitas.",
  furia_lenhador: "A primeira árvore cai por precisão. A décima, por raiva.",
  danca_sombras: "Um só dançarino, cinco sombras, e nenhuma delas era a dele.",
  marca_carrasco: "Não dói. É só um nome escrito onde você não consegue ler.",
  lua_cheia: "Nas noites sem lua, os alabardeiros faziam a sua.",
  salto_dragao: "O último dragão ensinou a subir. Descer, cada um aprendeu sozinho.",
  corte_lunar: "A lâmina para. O corte, não.",
  sino_quebrado: "Rachou no dia em que tocou para ninguém. Desde então, toca melhor.",
  mil_estocadas: "Ninguém contou até mil. Ninguém ficou para contar.",
  mare_alta: "O mar esqueceu alguma coisa aqui, e às vezes volta para procurar.",
  jardim_laminas: "Plantou uma espada por amigo perdido. Nenhum inverno as derrubou.",
  valsa_aco: "Ela contava os passos em voz alta. O par nunca chegava ao quarto.",
  racha_couraca: "Toda armadura é uma porta. Este é o jeito mal-educado de bater.",
  ciclone_rubro: "Parou de girar quando o último caiu. O mundo continuou.",
  colheita_vermelha: "Todo campo devolve o que se planta. Quase todo.",
  ultima_colheita: "Chamou todas de volta para casa. Nenhuma sabia mais onde era o céu.",
  tres_badaladas: "Tocou três vezes para chamar os seus. Na terceira, já falava sozinho.",
  leque_punhais: "Cinco avisos. Ninguém reclamou do sexto, porque nunca precisou.",
  veu_fumaca: "Quando a fumaça baixou, só faltava uma coisa: ele.",
  veneno_antigo: "A receita pede paciência. É o único ingrediente que não se compra.",
  moinho_aco: "O moleiro foi à guerra e levou o ofício.",
  estandarte: "O pano é velho. Quem fica embaixo dele não recua.",
  ceifa_reunida: "Primeiro o convite. Depois, a resposta.",
  foice_lancada: "Solte. Ela já sabe de quem é a mão.",
  lua_minguante: "Cada noite ela volta menor. Um dia não volta.",
  hora_marcada: "Ninguém se atrasa para a própria.",
  espantalho: "Vestiram-no com a roupa de quem não voltou da lavoura.",
  sulco: "Abriu a terra como quem vai plantar. Não plantou nada.",
  ultima_safra: "Naquele ano só o que morria alimentava alguém.",
  martelo_juizo: "Não pergunta quem começou.",
  pele_ferro: "Bateram nele até a arma cansar.",
  abalo: "O chão tem opinião. Só precisa que alguém insista três vezes.",
  lanca_relampago: "Pediu ao céu uma lança emprestada. Ainda não devolveu.",
  voo_andorinha: "A andorinha não luta. Ela só passa, e do outro lado já acabou.",
  olho_mar: "O mar olha de volta. Quem viu diz que ele pisca devagar.",
  arpao: "Pescador bom não puxa o peixe. Vai até ele.",
  chamado_tormenta: "Chamou uma vez, e veio. Agora vem antes de ser chamada.",
  abraco_mare: "A água lembra a forma de todos que já segurou.",
  tiro_certeiro: "Entre uma batida do coração e outra cabe exatamente uma bala.",
  bala_explosiva: "Os Forjados chamam de 'ponto final com ênfase'.",
  mao_ligeira: "Os dedos sabem o caminho. A cabeça só atrapalha.",
  coronhada: "A outra ponta também funciona.",
  chuva_chumbo: "Mirou em todos. Acertou a maioria.",
  muralha: "Uma parede com cabo. Os amigos agradecem.",
  rebatida: "Era para ser uma espada. Ninguém avisou ao inimigo voador.",
  enterro: "Alguns inimigos merecem cova. Outros só precisam de meia.",
  teimosia: "Já caiu várias vezes. Nunca achou que fosse o caso de ficar lá.",
  horizonte: "Por um instante, tudo o que era mais alto que a cintura deixou de ser.",
  ariete: "Portas, muros, promessas. Tudo cede com o peso certo atrás.",
  quebra_guarda: "A lâmina é para o inimigo. O pomo é para a opinião dele.",
  vaivem: "Foi, voltou, e só então perceberam que tinha ido.",
  duelo: "Uma saudação educada. A última cortesia da noite.",
  tesoura: "Dois traços que se cruzam. O problema é estar no meio.",
  ultima_legua: "O fim do caminho é sempre o trecho mais curto.",
  arremesso_volta: "Volta sempre. Já é mais do que se pode dizer de muita gente.",
  lenha_seca: "Três batidas no mesmo lugar. Árvore nenhuma discute.",
  rasteira: "Ninguém é imponente deitado.",
  ricochete: "Não foi sorte. Foi geometria e um pouco de sorte.",
  cravada: "Deixe onde está. O pior é tirar.",
  rajada: "Seis perguntas rápidas e uma resposta.",
  gancho_ceu: "Lá de cima, a vista é ótima. A descida, nem tanto.",
  tremor: "O chão também apanha, e passa adiante.",
  agarrao: "Um abraço, seguido de uma viagem.",
  ossos_ferro: "Dói na primeira vez. Depois dói nos outros.",
  saque_relampago: "Quem viu a lâmina sair jura que ela nunca saiu.",
  flores_aco: "Dez cortes, uma primavera.",
  agua_corrente: "A água não tem pressa. Por isso ninguém a alcança.",
  pacto_rubro: "A lâmina cobra adiantado. Em compensação, nunca esquece quem pagou.",
  ultimo_clique: "A luta acabou faz tempo. Só faltava avisar.",
  corta_flechas: "O arqueiro errou nove vezes. Na décima, entendeu que não estava errando.",
  flecha_estelar: "Miraram numa estrela uma vez. Ela atirou de volta, e ensinou.",
  leque_flechas: "Quem não sabe de onde vem o perigo responde a todos os lados.",
  flecha_ancora: "O chão também sabe segurar a mão de alguém.",
  salto_falcao: "Recuar é só mirar com os pés.",
  olho_falcao: "Fecha-se um olho para ver melhor. Poucos perguntam quem abre o outro.",
  cao_caca: "Provou sangue uma vez e nunca mais aceitou errar.",
  flecha_partida: "Uma espada que concordou em ser flecha, só desta vez.",
  lamina_vendaval: "Três cortes e um só som.",
  investida_perfurante: "Aponte para onde quer estar. O resto está no caminho.",
  lanca_gancho: "Pescadores do alto usavam isto para trazer de volta quem caía.",
  flecha_perfurante: "Ela não para no primeiro. Nunca aprendeu.",
  prisao_gelo: "Quem sai jura que ficou lá dentro por anos.",
  fogo_juizo: "Fique parado. A chama precisa ver que você não hesita.",
  marca_destino: "O golpe já aconteceu. Falta só alguém executá-lo.",
  punho_fe: "Rezar com os punhos fechados também conta.",
  combo_cem_maos: "Só seis se veem. As outras noventa e quatro são a lenda.",
  brasa: "Os pastores do norte carregavam uma no bolso. Nunca disseram como.",
  jato_dagua: "A primeira coisa que o aprendiz molha é o próprio mestre.",
  labareda: "Um fôlego só. O difícil é não tossir depois.",
  trilha_gelo: "Atravesse sem olhar para baixo. O lago também não gosta de ser lembrado.",
  bolha: "Frágil por fora, teimosa por dentro.",
  raio_saltador: "Ele sempre pergunta quem é o próximo.",
  rajada_fogo: "O dragão não para para respirar. Você vai precisar.",
  jato_glacial: "Segure firme. O inverno puxa de volta.",
  corrente_raios: "Ela só solta quando o braço cansa. O dela nunca cansou.",
  mare: "Ninguém discute com a maré. Sai da frente ou vai junto.",
  lanca_solar: "Um pedaço do meio-dia, emprestado. O céu não pede de volta, mas lembra.",
  espelho_luz: "O que vem com ódio volta para casa.",
  farol: "Alguém a acendeu para esperar quem nunca chegou. Ela continua procurando.",
  garra_sombra: "A sua sombra tem mãos. As dos outros também.",
  manto_sombra: "Debaixo dele ninguém o vê. Há dias em que nem você.",
  poco_sombra: "Não tem fundo. Os que perguntaram ainda estão descendo.",
  veu_aprendiz: "Remendado, torto e transparente. Foi o primeiro que deu certo, e ninguém joga fora o primeiro.",
  barreira_arcana: "Vidro não era. O primeiro mago a chamar aquilo de vidro aprendeu na segunda pancada.",
  juramento_luz: "Quem jura fica na frente. O juramento não diz por quanto tempo.",
  coluna_aurora: "Por onde os anjos subiram, a luz ainda lembra o caminho de volta.",
  sudario_sombra: "Cobriram com ele alguém que ainda enxergava. Desde então, ele cobra a vista.",
  hino_guerra: "A primeira voz treme. A segunda já não deixa.",
  sentenca: "O céu não julga depressa. Só não esquece.",
  lamento: "Ela chorava por alguém. Esqueceu o nome, mas não o choro.",
  ultimo_canto: "Restava uma canção. Ela escolheu gastá-la com vocês.",
  bencao_forca: "Que o braço de um seja o de todos.",
  bencao_amparo: "Os anjos guardavam assim, quando ainda guardavam.",
  bencao_vigilia: "Alguém fica acordado por você. Só uma vez, porque custa caro ficar.",
  maldicao_peso: "Lembre-o de tudo o que ele carrega.",
  maldicao_silencio: "A última palavra é sua. Ele fica sem a dele.",
  maldicao_elo: "Quem sangra junto descobre tarde que era um só.",
  muralha_chamas: "Do lado de cá, um abrigo. Do lado de lá, uma opinião.",
  flutuar: "O chão continua lá. Só parou de insistir.",
  ponte_mana: "Ela existe enquanto você acredita nela. Acredite até o outro lado.",
  mao_mana: "Pegue com cuidado. O que não pesa também quebra.",
  voar: "O céu nunca proibiu ninguém. Só não avisava da volta.",
  tempo_lento: "A ampulheta não parou. Só ficou com preguiça.",
  retroceder: "Cinco segundos não consertam uma vida. Consertam um passo errado.",
  apressar: "O relógio do grupo anda um pouco adiantado. Ninguém reclama.",
  raizes_vivas: "A terra também sabe segurar quem ela não quer ver partir.",
  dom_vida: "Os curandeiros antigos viviam pouco. Ninguém os ouviu reclamar.",
  florescer: "Um ano de sol pedido de uma vez. Quem pede fica com sede.",
  miragens: "Três de você, e nenhum sabe qual volta para casa.",
  veu_esquecido: "Não é que não o vejam. É que não se lembram de ter visto.",
  pavor: "Cada um vê uma coisa diferente. Nenhum quer contar qual.",
  trocar_material: "Nada se perde, diz o ditado. Quem inventou o ditado nunca transmutou.",
  pele_pedra: "As estátuas não reclamam de dor. Também não correm.",
  arma_mudada: "O aço concorda em ser outra coisa, desde que seja só por um tempo.",
  fio_destino: "Ele sabe mais do que mostra. Ainda bem.",
  olho_distante: "Emprestar o olhar é fácil. Lembrar de buscá-lo é que importa.",
  ler_inimigo: "Todo golpe é dito antes de ser dado, para quem sabe escutar.",
  chuva_mansa: "Os antigos pediam com educação. Ainda funciona.",
  osso_guardiao: "Quem caiu protegendo alguém às vezes não sabe parar.",
  erguer_ossos: "Eles não perguntam quem chama. É isso que entristece quem chama.",
  ultimo_suspiro: "Todo fôlego que acaba vai para algum lugar. Este fica por perto.",
};
/** [lore, para que serve] */
const LORE_ITEM: Record<string, [string, string?]> = {
  "fendas:item_vassoura_bruxa": ["Três remendos, três donos, nenhuma queda que ela admita.", "Montaria voadora. Use para montar e use de novo, ou desça, para guardar. Voar gasta mana; um golpe forte derruba. Não entra em arena de chefe nem em masmorra. É a mais lenta, mas gasta bem menos mana que as outras, até para subir. Dá para fazer na bancada."],
  "fendas:item_vassoura_lua": ["Varre o céu nas noites em que as seis luas olham.", "Montaria voadora. Use para montar e use de novo, ou desça, para guardar. Voar gasta mana; um golpe forte derruba. Não entra em arena de chefe nem em masmorra. É a segunda mais rápida, e de noite gasta bem menos mana."],
  "fendas:item_vassoura_vento": ["Feita para quem não sabe voar devagar.", "Montaria voadora. Use para montar e use de novo, ou desça, para guardar. Voar gasta mana; um golpe forte derruba. Não entra em arena de chefe nem em masmorra. É a mais rápida, e gasta um pouco mais."],
  "fendas:item_vassoura_viva": ["Ainda solta folhas. Ainda não decidiu morrer.", "Montaria voadora. Use para montar e use de novo, ou desça, para guardar. Voar gasta mana; um golpe forte derruba. Não entra em arena de chefe nem em masmorra. Mais rápida que a Remendada, e aguenta um golpe forte sem derrubar, uma vez por voo."],
  "fendas:pocao_cura_1": ["Tem gosto de maçã. Quase só de maçã.", "Devolve um quarto da vida máxima. Segure para beber. Espere 20 segundos entre dois goles do mesmo tipo."],
  "fendas:pocao_cura_2": ["O cogumelo é o segredo. O gosto também.", "Devolve metade da vida máxima. Segure para beber. Espere 20 segundos entre dois goles do mesmo tipo."],
  "fendas:pocao_mana": ["Quem bebe demais sonha em azul.", "Devolve metade da mana máxima. Segure para beber. Espere 20 segundos entre dois goles do mesmo tipo."],
  "fendas:pocao_folego": ["Doce no começo. Depois, as pernas mandam em você.", "Devolve 70% da stamina máxima e tira o cansaço. Segure para beber. Espere 20 segundos entre dois goles do mesmo tipo."],
  "fendas:artefato_arcano": ["Todo mestre guarda a sua numa gaveta.", "Flutua ao seu lado. Vai na mão secundária e aceita cajado, varinha ou selo na mão principal. O golpe de longe dispara uma faísca arcana; de perto, um pulso fere e afasta quem estiver em volta. É mais fraca que os artefatos de elemento e não tem ataque forte. Cada golpe gasta 2 de mana; sem mana ele sai fraco. Dá para fazer na bancada."],
  "fendas:artefato_fogo": ["A brasa nunca apagou. A serpente nunca dormiu.", "Flutua ao seu lado. Vai na mão secundária e precisa de um cajado ou varinha na mão principal. O golpe de longe dispara fogo; de perto, uma serpente dá o bote para a frente e queima quem estiver na linha. Agachar e golpear prepara o ataque forte: maior, a qualquer distância, por 35 de mana, com 5 segundos de descanso. O golpe comum gasta um pouco de mana; sem mana ele sai fraco. O Verme das Dunas entrega um na primeira vitória."],
  "fendas:artefato_gelo": ["A lua perdeu um pedaço, e ele ainda chora frio.", "Flutua ao seu lado. Vai na mão secundária e precisa de um cajado ou varinha na mão principal. O golpe de longe dispara gelo; de perto, uma lua de gelo corta na horizontal todos à sua frente. Agachar e golpear prepara o ataque forte: maior, a qualquer distância, por 35 de mana, com 5 segundos de descanso. O golpe comum gasta um pouco de mana; sem mana ele sai fraco. O Guardião de Gelo entrega um na primeira vitória."],
  "fendas:artefato_raio": ["Bate fora do peito, no compasso dos trovões.", "Flutua ao seu lado. Vai na mão secundária e precisa de um cajado ou varinha na mão principal. O golpe de longe dispara raio; de perto, um chicote de raio acerta um inimigo e salta para outro. Agachar e golpear prepara o ataque forte: maior, a qualquer distância, por 35 de mana, com 5 segundos de descanso. O golpe comum gasta um pouco de mana; sem mana ele sai fraco. Zéfira entrega um na primeira vitória."],
  "fendas:artefato_sombra": ["Ele pisca quando você não está olhando.", "Flutua ao seu lado. Vai na mão secundária e precisa de um cajado ou varinha na mão principal. O golpe de longe dispara sombra; de perto, uma mão agarra um inimigo e o segura por um instante (chefes e grandalhões não ficam presos). Agachar e golpear prepara o ataque forte: maior, a qualquer distância, por 35 de mana, com 5 segundos de descanso. O golpe comum gasta um pouco de mana; sem mana ele sai fraco. A Clériga Corrompida entrega um na primeira vitória."],
  ...Object.fromEntries(VARINHAS.map((v): [string, [string]] => [v.id, [v.lore]])),
  "fendas:violino_tempestade": ["As cordas foram trocadas por fios de chuva.", "Golpe: um acorde em cone, rápido. O terceiro no ritmo salta para quem está perto. Agachar e golpear prepara o acorde forte. Dá para fazer na bancada."],
  "fendas:tambores_tempestade": ["Couro esticado numa noite sem vento. O vento foi parar dentro.", "Golpe: uma onda em volta que empurra; no ritmo, derruba os comuns. Agachar e golpear prepara a onda maior. Dá para fazer na bancada."],
  "fendas:sinos_carrilhao": ["Da torre que caiu, só a voz ficou de pé.", "Golpe: uma badalada à frente que abala muito a postura e atordoa os comuns. Agachar e golpear prepara a badalada forte."],
  "fendas:harpa_fiandeira": ["Cada corda está amarrada a alguém que ela já conheceu.", "Golpe: fios que ligam inimigos, deixam lentos e dividem o dano entre eles; no ritmo, um comum adormece. Agachar e golpear liga e adormece mais."],
  "fendas:cajado_aprendiz": ["As marcas no cabo são de dentes. Todo aprendiz fica nervoso."],
  "fendas:selo_sagrado": ["Gasto no centro, onde gerações apoiaram o polegar para pedir a mesma coisa."],
  "fendas:cajado_erudito": ["O dono anterior anotou tudo o que sabia. A última página diz apenas \"não é só isso\"."],
  "fendas:cajado_tormenta": ["Vibra antes da chuva. Às vezes vibra sem chuva nenhuma."],
  "fendas:cajado_ossos": ["A mão nunca soltou a lua. Ninguém teve coragem de pedir."],
  "fendas:cajado_familiares": ["Três vigias num só tronco. Eles se revezam para dormir."],
  "fendas:selo_aurora": ["Cunhado na primeira manhã depois de uma noite que durou demais."],
  "fendas:selo_eclipse": ["Duas faces. Quem o usa jura que já viu uma terceira."],
  "fendas:celeste_sword": ["Forjada com metal que caiu do céu e ainda parece querer voltar."],
  "fendas:runic_axe": ["As runas dizem o nome de uma árvore. Ele nunca a cortou."],
  "fendas:gale_spear": ["Leve demais para o tamanho. O vento carrega metade."],
  "fendas:epitafio": ["O nome gasto na pedra era de quem a carregava. Ela trocou de dono, e o nome mudou junto."],
  "fendas:rei_partido": ["Quebrou junto com o reino. A metade que falta ainda obedece."],
  "fendas:asa_corvo": ["Atire longe o quanto quiser. Ela conhece o caminho, e fala mal de você na volta."],
  "fendas:luvas_pistao": ["Construída para abrir portas de caldeira. Ninguém perguntou se a porta concordava."],
  "fendas:sol_morto": ["Meio-dia, num lugar que esqueceu o que era sombra. Ainda queima onde devia estar escuro."],
  "fendas:noctambula": ["Só acorda de noite, e sempre diz que é a última vez."],
  "fendas:rosa_negra": ["Foi plantada num túmulo sem nome. Cresceu em volta da espada, e nunca mais a soltou."],
  "fendas:goela_fornalha": ["O ferreiro jurou que a fornalha pediu para sair. Ninguém voltou para discutir."],
  "fendas:estilhaco": ["Cada caco ainda mostra quem estava diante dele naquela hora. Nenhum deles está sorrindo."],
  "fendas:colheita_estrelas": ["Ceifou a noite inteira procurando uma luz. Guardou só a última, e ela já quase não acende."],
  "fendas:ultimo_sineiro": ["O sino rachou no último toque. Ele juntou o maior pedaço e nunca mais ouviu resposta."],
  "fendas:ceifa_inverno": ["Colheu o último verão de um vale. Desde então, ninguém mais plantou ali."],
  "fendas:punho_colosso": ["Ainda está fechado. Ninguém sabe o que ele segura, e ninguém quis perguntar."],
  "fendas:espinha_dragao": ["Vinte e três vértebras e um rancor."],
  "fendas:coral_abissal": ["Cresceu onde a luz desiste. As pérolas são olhos, dizem, mas só os pescadores bêbados dizem."],
  "fendas:asa_osso": ["Uma asa ainda acredita no voo. A outra se lembra da queda.", "Puxa rápido e fere bem. Com a mira presa, a flecha vai no alvo."],
  "fendas:orgao": ["Tocava aos domingos. A última missa foi muito ouvida.", "Cinco tiros de luz sagrada que atravessam os inimigos. Ocupa as duas mãos. Usa Balas de Chumbo."],
  "fendas:dawn_mace": ["Pesa mais no escuro."],
  "fendas:arco_curto": ["Feito para quem atira correndo, e corre de quem errou.", "Puxa rápido e fere pouco. Solte assim que a corda chegar ao fim para um tiro mais forte."],
  "fendas:arco_longo": ["Mais alto que o arqueiro. Já sobreviveu a vários.", "Puxa devagar e fere muito. Solte assim que a corda chegar ao fim para um tiro mais forte."],
  "fendas:mosquete": ["Um trovão que cabe no ombro e pede paciência.", "Um tiro forte e longo, depois a recarga. Ocupa as duas mãos. Usa Balas de Chumbo."],
  "fendas:bacamarte": ["Não mira. Sugere.", "Acerta todos à frente, muito mais forte de perto. Ocupa as duas mãos. Usa Balas de Chumbo."],
  "fendas:pistola": ["A última palavra de muita conversa.", "Tiro médio com recarga curta. De uma mão: combina com escudo. Usa Balas de Chumbo."],
  "fendas:rifle_bobina": ["Os Forjados o chamam de 'argumento contínuo'.", "Três disparos de raio que atravessam os inimigos. Ocupa as duas mãos. Usa Células de Raio."],
  "fendas:repetidor": ["Conta até vinte e quatro mais rápido que qualquer professor.", "Segure para atirar sem parar. Ocupa as duas mãos. Usa Balas de Chumbo."],
  "fendas:arco_roldanas": ["As roldanas seguram o que o braço não aguentaria.", "Puxa devagar; cheio, segura a mira sem cansar. Ocupa as duas mãos."],
  "fendas:besta_manivela": ["Uma volta de manivela, um virote. O dono perde a conta antes dela.", "Segure para soltar seis virotes seguidos. Ocupa as duas mãos. Usa flechas comuns."],
  "fendas:revolver_engrenagens": ["Seis câmaras e nenhuma paciência.", "Seis tiros, de uma mão. Agachado, atacar descarrega o tambor inteiro, com menos precisão. Usa Balas de Chumbo."],
  "fendas:arpao_vapor": ["O que ele segura, vem. O que não vem, recebe visita.", "Puxa inimigos leves até você; nos pesados, puxa você até eles. Ocupa as duas mãos."],
  "fendas:morteiro_mao": ["Para quem não tem pressa de ver o resultado.", "Granada em arco que explode depois de cair. Boa contra grupos, não fere aliados nem blocos. Ocupa as duas mãos. Usa duas Balas de Chumbo por tiro."],
  "fendas:flecha_fogo": ["Morna até sair da corda.", "Queima o alvo. O arco usa a primeira flecha da barra."],
  "fendas:flecha_gelo": ["A ponta nunca seca.", "Deixa o alvo lento. O arco usa a primeira flecha da barra."],
  "fendas:flecha_fumaca": ["Feita para sair de uma conversa.", "Uma nuvem em que os inimigos comuns perdem você de vista. O arco usa a primeira flecha da barra."],
  "fendas:bala_chumbo": ["Pequena, cinza e muito decidida.", "Munição das armas de fogo (menos o Rifle de Bobina e o arpão)."],
  "fendas:celula_raio": ["Se zumbir, está cheia. Se não zumbir, não chegue perto para conferir.", "Munição do Rifle de Bobina."],
  "fendas:escudo_madeira": ["Foi porta de curral antes de ser escudo. Ainda range do mesmo jeito.", "Escudo leve e fraco. Agache com ele na mão esquerda para se defender."],
  "fendas:escudo_ferrado": ["Uma tampa de barril que alguém levou a sério.", "Escudo redondo. Agache com ele na mão esquerda para se defender."],
  "fendas:escudo_ferro": ["Cada amassado é um dia em que o dono voltou para casa.", "O mais firme dos escudos simples. Agache com ele na mão esquerda para se defender."],
  "fendas:pergaminho": ["Papel que se desfaz depois de lido."],
  "fendas:fragmento_fenda": ["Um caco de lugar nenhum. É morno, como algo que acabou de ser solto.", "Abre a passagem para o Arquipélago Celeste e de volta."],
  "fendas:cristal_brisa": ["Encoste no ouvido: tem alguém assobiando lá dentro.", "Paga a troca de Origem no Santuário e a troca de ofício de Mestre."],
  "fendas:selo_vento": ["Os Nomeados o carregam sem lembrar quem os nomeou.", "Reúna 3 para enfrentar quem espera na Ilha do Trono."],
  chave: ["Cada chave abre uma ruína que não existia antes de você girá-la.", "Use no Altar de Expedição. Todos por perto entram juntos, e a chave é consumida."],
  "minecraft:golden_apple": ["Presente de rei, comida de quem sobreviveu a um.", "Come-se para ganhar regeneração e vida extra por um tempo."],
  "minecraft:ender_pearl": ["Olhe bem para ela. Agora pare.", "Arremesse para se teleportar até onde ela cair."],
  "minecraft:bread": ["O que mais salva aventureiros, e o que menos rende canção.", "Comida."],
  "minecraft:torch": ["Ninguém escreve histórias sobre quem levou tochas suficientes.", "Ilumina."],
  "minecraft:iron_ingot": ["Honesto, pesado e sem segredos.", "Material para ferramentas e armaduras."],
  "minecraft:saddle": ["O couro ainda guarda o jeito de outra pessoa sentar.", "Para montar cavalos e outros animais."],
  "minecraft:leather_horse_armor": ["Costurada por quem prefere perder a carga a perder o cavalo.", "Armadura de couro para cavalo."],
  "minecraft:amethyst_shard": ["Canta baixinho quando ninguém fala.", "Material de criação e decoração."],
  "minecraft:polished_blackstone": ["Os Shadar a polem até se verem nela.", "Bloco de construção."],
  "minecraft:soul_lantern": ["A chama é fria e nunca se inclina com o vento.", "Ilumina com luz azul."],
  "minecraft:echo_shard": ["Repete, bem baixo, a última coisa que ouviu.", "Material raro, usado na Bússola de Recuperação."],
  "minecraft:cooked_beef": ["Assado por quem já foi lobo. Sabe do que fala.", "Comida que sustenta bastante."],
  "minecraft:leather": ["Curtido ao ar livre, na lua certa.", "Material para armaduras, livros e molduras."],
  "minecraft:bone": ["O bando não joga nada fora.", "Vira farinha de osso e doma lobos."],
  "minecraft:rabbit_foot": ["Não deu sorte ao coelho.", "Ingrediente da Poção de Salto."],
  "minecraft:wolf_armor": ["Feita para família, não para bicho.", "Armadura para um lobo domado."],
  "minecraft:bone_block": ["Lascado de algo que o bando ainda chama de Mãe.", "Bloco de osso para rituais e construção."],
  "minecraft:glow_berries": ["Acendem mais quando alguém mente por perto. Dizem.", "Comida. Plantadas no teto, iluminam."],
  "minecraft:honey_bottle": ["As abelhas foram pagas. Não pergunte com o quê.", "Comida que cura veneno."],
  "minecraft:golden_carrot": ["Doce como um favor que ainda não foi cobrado.", "Uma das melhores comidas que existem."],
  "minecraft:experience_bottle": ["Lembranças de outra pessoa, bem agitadas.", "Arremesse para ganhar experiência do Minecraft."],
  "minecraft:totem_of_undying": ["Tem olhos abertos. Quem o segura pode fechar os seus.", "Na mão, salva você de um golpe fatal uma vez."],
  "minecraft:string": ["Puxe devagar. Do outro lado, alguém também segura.", "Fio para arcos, lã e armadilhas."],
  "minecraft:feather": ["Caiu de alguém que preferiu não voltar para buscar.", "Material para flechas."],
  "minecraft:wind_charge": ["Um suspiro do Arquipélago, bem amarrado.", "Arremesse: a rajada empurra e lança para o alto."],
  "minecraft:copper_ingot": ["Para um Forjado, isto é quase um parente.", "Material de criação e construção."],
  "minecraft:coal_block": ["Prensado até desistir de ser vários.", "Combustível que dura muito."],
  "minecraft:anvil": ["Já ouviu mais segredos que um padre, e todos aos gritos.", "Conserta e renomeia itens."],
  "minecraft:netherite_scrap": ["Sobrou de algo que não queria sobrar.", "Quatro destes e quatro lingotes de ouro fazem um de Netherite."],
  "minecraft:copper_block": ["Ponha a mão. Agora espere. Sentiu?", "Bloco de cobre para construção."],
};

const chaveLore = (o: string) => (o.startsWith("chave:") || o === "fendas:chave_expedicao" ? "chave" : o);
const H = (t: string) => `§6${t}§r`;
const recarga = (cd: number) => `${Math.round(cd / 2) / 10}`.replace(".", ",") + " s";

/** o que o próximo nível de maestria melhora e o que muda entre varinha e cajado */
function fichaMaestria(id: string, n: number): string[] {
  const foco = textoFoco(id);
  // o Véu tem as linhas próprias dele, com os golpes de cada nível
  const prox = id === VEU.id ? "" : textoProximo(id, n);
  return [...(prox ? [`${H(`Na maestria ${n + 1}:`)} ${prox}.`] : []), ...(foco ? [foco] : [])];
}

/** o Véu cresce em golpes: a ficha mostra o nível de agora e o próximo que muda */
function veuNaFicha(n: number): string[] {
  const prox = VEU.golpes.findIndex((g, i) => i >= n && g > VEU.golpes[n - 1]) + 1;
  return [`${H(`Na maestria ${n}:`)} ${seguraTexto(n)}.`, ...(prox ? [`${H(`Na maestria ${prox}:`)} ${seguraTexto(prox)}.`] : [])];
}

function fichaSkill(p: Player, id: string): string {
  const a = ABILITIES.get(id);
  const m = SKILLS[id];
  if (!a || !m) return "";
  const d = getData(p);
  const req = reqDe(d, id).map(([k, v]) => `${total(d, k) >= v ? "§a" : "§c"}${ATTR_NAMES[k]} ${v} §7(você: ${total(d, k)})`);
  const usa = m.school === "tecnica" ? (WEAPON_NAMES[m.weapon ?? ""] ?? m.weapon ?? "qualquer arma") : m.school === "aprendiz" ? "cajado, varinha, selo ou instrumento na mão" : m.school === "cancao" ? "instrumento na mão principal" : m.school === "feitico" ? "cajado na mão" : m.school === "milagre" ? "selo na mão" : "cajado ou selo na mão";
  const origem = comChave(p) ? deOnde(p, id) : "";
  return [
    `§7§o${LORE_SKILL[id] ?? ""}§r`,
    "",
    a.desc,
    "",
    `${H("Tipo:")} ${SCHOOL_NAME[m.school]}§r, ${usa}`,
    `${H("Custo:")} ${a.mp ? String(Math.round(custoMana(p, a) * 10) / 10).replace(".", ",") + " de mana" : (a.st ?? 0) + " de stamina"}   ${H("Recarga:")} ${recarga(a.mp ? a.cd * ajusteDe(p, id).recarga : a.cd)}`,
    ...(a.mp && ehMagia(id) ? fichaMaestria(id, d.learned?.includes(id) ? nivelDe(d, id) : 1) : []),
    `${H("Exige:")} ${req.length ? req.join("§r, ") : "nenhum atributo"}`,
    ...(origem ? ["", `${H("De onde vem:")} ${origem}`] : []),
    // surpresa não diz o que pede, e o que o Mercador vende não tem aula
    ...(origem && !FONTE[id].surpresa && FONTE[id].destino !== "mercador" && pedidosDaAula(id).length ? [`${H("A aula pede:")} ${pedidosDaAula(id).join(", ")}`] : []),
    ...(id === VEU.id ? ["", ...veuNaFicha(d.learned?.includes(id) ? nivelDe(d, id) : 1)] : []),
    ...(m.art ? ["", "§7Grave numa arma compatível. Não ocupa vaga de habilidade."] : []),
    ...(!m.art && d.learned?.includes(id) ? ["", `§eVocê já conhece esta habilidade.${ehMagia(id) ? ` Maestria ${nivelDe(d, id)} de ${MAX_NIVEL}.` : ""}`] : []),
  ].join("\n");
}

function fichaItem(p: Player, id: string): string {
  const [lore, uso] = LORE_ITEM[chaveLore(id)] ?? [""];
  const out = lore ? [`§7§o${lore}§r`, ""] : [];
  if (uso) out.push(uso);
  const arma = CUSTOM_WEAPONS[id];
  const cat = CATALYSTS[id];
  if (arma) {
    const it = new ItemStack(id, 1);
    const dano = DANO[id];
    const bonus = bonusArma(p, arma.sc);
    const dur = it.getComponent("minecraft:durability")?.maxDurability;
    out.push(`${H("Dano:")} ${dano}   ${H("Com seus atributos:")} ${(dano * (1 + bonus)).toFixed(1).replace(".", ",")}`, `${H("Escala com:")} ${fmtScaling(arma.sc)}`);
    if (dur) out.push(`${H("Durabilidade:")} ${dur}`);
    const tec = ABILITIES.get(propriaDe(id) ?? "");
    if (tec) out.push("", `${H("Técnica própria:")} §e${tec.name}§r`, ...(LORE_SKILL[tec.id] ? [`§7§o${LORE_SKILL[tec.id]}§r`] : []), tec.desc, `${H("Custo:")} ${tec.st} de stamina   ${H("Recarga:")} ${recarga(tec.cd)}`);
    const tt = tecnicaDaArma(id);
    const hab = tt && ABILITIES.get(tt.id);
    if (hab && sabeTecnica(p, hab.id)) out.push("", `${H("Técnica própria:")} §e${hab.name}§r`, `§7§o${LORE_SKILL[hab.id]}§r`, hab.desc, `${H("Custo:")} ${hab.st} de stamina   ${H("Recarga:")} ${recarga(hab.cd)}`, "§7Agachar + usar.");
    else if (hab) out.push("", `${H("Técnica própria:")} §7ainda não aprendida§r`, `§7§o${PISTA_TECNICA[hab.id]}§r`);
  } else if (cat) {
    out.push(
      cat.kind === "instrumento" ? "Toca canções. Vai na mão principal; nas mãos de quem não é Bardo, soa mais fraco. Depois de cada acorde há um tique: golpear junto dele fortalece o próximo." : cat.kind === "selo" ? "Lança milagres e encantamentos." : "Lança feitiços e encantamentos.",
      `${H("Escala com:")} ${fmtScaling(cat.sc)}`,
      `${H("Potência nas suas mãos:")} ${potenciaDe(p, cat).toFixed(2).replace(".", ",")}x`
    );
    if (cat.kind === "cajado") out.push("Lento e pesado: demora mais para conjurar e recarregar, mas as magias médias e fortes saem bem mais fortes e alcançam mais longe.");
    const v = varinhaDe(id);
    if (v) {
      out.push("Uma mão. Conjura e recarrega bem mais depressa que um cajado e gasta menos mana, mas fere menos nas magias médias e fortes. Melhor nas magias leves e de movimento.");
      if (v.efeito) out.push(v.efeito);
      if (v.chefeNome) out.push(`Também é o prêmio da primeira vitória contra ${v.chefeNome}.`);
    }
    if (cat.costMult) out.push(`Magias custam ${Math.round((1 - cat.costMult) * 100)}% menos.`);
  }
  if (arma || cat) out.push("", "§7Letras de E a S: quanto melhor, mais o atributo aumenta a força.");
  return out.join("\n");
}
/** igual ao WEAPON() de scripts/gen_assets.py; o jogo não expõe este número ao script */
export const DANO: Record<string, number> = { "fendas:celeste_sword": 10, "fendas:runic_axe": 9, "fendas:gale_spear": 10, "fendas:dawn_mace": 10, "fendas:noctambula": 9, "fendas:epitafio": 13, "fendas:sol_morto": 12, "fendas:rosa_negra": 10, "fendas:rei_partido": 8, "fendas:asa_corvo": 8, "fendas:luvas_pistao": 8, "fendas:goela_fornalha": 9, "fendas:estilhaco": 7, "fendas:ceifa_inverno": 10, "fendas:colheita_estrelas": 10, "fendas:ultimo_sineiro": 10, "fendas:punho_colosso": 10, "fendas:espinha_dragao": 10, "fendas:coral_abissal": 9, ...Object.fromEntries(Object.entries(TIROS).map(([k, t]) => [k, t.dano])) };

/** `o` = id de item, "chave:<nível>" ou "skill:<id>" */
export const ficha = (p: Player, o: string) => (o.startsWith("skill:") ? fichaSkill(p, o.slice(6)) : fichaItem(p, o));
export const temLore = (o: string) => (o.startsWith("skill:") ? !!LORE_SKILL[o.slice(6)] : !!LORE_ITEM[chaveLore(o)]);

/** mostra a ficha e pergunta; true = comprar. Sem penas ou bloqueado, a ficha abre do mesmo jeito, só para ler */
export async function confirmaCompra(p: Player, nome: string, o: string, preco: number, penas: number, bloqueio = "", botoes?: [string, string]): Promise<boolean> {
  const pode = !bloqueio && penas >= preco;
  const j = new Janela().title(nome).body(ficha(p, o) + (pode ? "" : `\n\n§c${bloqueio || `Faltam ${preco - penas} Penas Celestes.`}`));
  if (pode) j.button(botoes?.[0] ?? `§aComprar por ${preco} penas\n§7Você tem ${penas}`);
  j.button(botoes?.[1] ?? "§7Voltar à loja");
  const r = await j.show(p);
  return pode && !r.canceled && r.selection === 0;
}
