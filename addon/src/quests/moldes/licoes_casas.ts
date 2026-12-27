/**
 * As lições das casas de bruxa, do coven, dos Mestres de vila e dos guardas: molde, configuração e falas.
 * Quem as oferece está em quests/ensino.ts. O que cada habilidade pede é o do registro (build/fontes.ts).
 */
import { Molde, registraMissao } from "../etapas";
import { colher } from "./colher";
import { mestres, mentiroso, ninhos } from "./decifrar";
import { elo } from "./duelo";
import { cozinha, ferido, guardar } from "./guardar";
import { Gesto, imitar } from "./imitar";
import { mudar } from "./mudar";
import { preco } from "./preco";
import { resistir } from "./resistir";
import { ninar, regencia, resposta } from "./ritmo";
import { seguir } from "./seguir";
import { boias, vigia } from "./travessia";
import { sementesFujonas, sombraTeimosa } from "./licoes_travessas";

/** `tablado`: sem chão livre (brejo, mata fechada), a lição monta um assoalho por cima */
function licao(id: string, nome: string, pede: string, fim: string, molde: Molde, emprestada = true) {
  registraMissao({ id, nome, pede, fim, molde, config: { tablado: true }, magia: emprestada ? id : undefined });
}

// ---------------- Casa Torta (Zulmira) ----------------
licao("fio_destino", "O corvo e o dedal", "O ladrão tem penas e não tem vergonha. Puxe o fio e vá atrás.", "Meu dedal! Babado de corvo, mas meu.",
  seguir({ texto: "Solte o Fio do Destino: ele aponta o corvo. Vá até ele, ponto por ponto.", nome: "§8Corvo da Zulmira", figura: "minecraft:parrot", fio: true, comMagia: true, lembra: true, chegada: 2.5,
    recusa: "§7O corvo faz que não é com ele. Puxe o fio antes de chegar.", marcos: [{ d: 7, w: 0 }, { d: 9, w: 7 }, { d: 2, w: 8 }, { d: 0, w: -7 }] }));
licao("olho_distante", "Os três ninhos", "Quero saber o que há lá em cima, e não vou levantar da cadeira. Nem você precisa de escada.", "Viu? Escada é para quem não tem olho.",
  ninhos({ texto: "Lance o Olho Distante olhando cada ninho, depois abaixe debaixo do que ela pedir.", vezes: 3, coisas: ["um dedal de prata", "três botões", "um dente de leite", "uma colher torta", "um olho de vidro", "uma meia só"] }));
licao("ler_inimigo", "Três à porta", "Bateram três. Um deles quer meu bule. Leia antes de abrir a boca.", "Esse eu nem deixava limpar os pés.",
  mentiroso({ texto: "Leia os visitantes com a magia e acerte quem mente.", vezes: 3, falas: [
    ["Só vim pedir açúcar.", "a sacola está vazia e ele está com fome de doce", "a sacola está cheia de talheres alheios"],
    ["Sou o primo da senhora.", "tem o mesmo nariz torto da família", "o nariz é de cera e está derretendo"],
    ["O telhado está pegando fogo!", "cheira a fumaça de verdade", "o que cheira a fumaça é o cachimbo dele"],
    ["Trago uma carta.", "a carta está selada e molhada de chuva", "a carta é um guardanapo dobrado"],
    ["Perdi meu gato.", "há pelos de gato até na sobrancelha", "nunca teve um gato na vida, e espirra só de falar"],
  ] }));

// ---------------- Casa do Toco (Vó Candeia) ----------------
licao("dreno", "A vela da Vó", "Dê um tiquinho de você para a chama. Depois a sombra foge com ela, e você toma de volta.", "Acesa. E você inteiro, como prometi.",
  preco({ texto: "Abaixe junto da vela para dar um coração; tome de volta acertando a sombra com o Dreno.", passos: 3, custo: 2 }));
licao("farol", "A luzinha fujona", "Aquela ali só conversa com quem leva a própria luz. Vá, e não assopre.", "Voltou para o toco. Gostou de você.",
  seguir({ texto: "Acenda o Farol e vá atrás do fogo-fátuo, ponto por ponto.", nome: "§eFogo-fátuo", figura: "minecraft:allay", comMagia: true, lembra: true, chegada: 2.5,
    recusa: "§7Ele apaga e finge que é vaga-lume. Acenda a sua luz.", marcos: [{ d: 6, w: 0 }, { d: 10, w: -5 }, { d: 4, w: -8 }, { d: 9, w: 5 }, { d: 2, w: 7 }] }));
const canteiro = (w: number) => ({ d: 9, w, nome: "Canteiro", bloco: "minecraft:coarse_dirt", depois: "minecraft:moss_block", apos: 3 });
const queimada = (w: number) => ({ d: 6, w, nome: "Fogo", bloco: "minecraft:campfire", depois: "minecraft:campfire", depoisEstados: { extinguished: true } });
const TRES = [{ d: 6, w: -4 }, { d: 8, w: 0 }, { d: 6, w: 4 }];
const AGUAS = [{ bloco: "minecraft:magma" }, { bloco: "minecraft:blue_ice" }, { bloco: "minecraft:lightning_rod" }];
licao("ultimo_suspiro", "O velório", "Ele não quer ir, e o galo demora. Cada vez que ele suspirar, segure o suspiro. Eu não velo sozinha.", "O galo cantou. Agora ele descansa, e eu também.",
  guardar({ modo: "sineiro", texto: "Quando o morto suspirar, solte o Último Suspiro perto dele.", vezes: 5, espera: 110, janela: 80, alcance: 6, quem: "§7Seu Lindolfo", peca: "minecraft:candle",
    falas: { aviso: "§eEle suspira fundo...", cedo: "§7Ele nem se mexeu. Espere o suspiro.", cedeu: "§7Ele sentou no caixão e pediu café. A Vó o deita de volta." } }));

// ---------------- Palafita (Taboa) ----------------
licao("sapo_brejo", "Geraldo está com fome", "A colher grande sumiu, o brejo arrotou, e o Geraldo jura que não foi ele. Vigie a minha cozinha.", "A colher voltou. Babada, inteira, e com um gosto novo. O Geraldo gostou de você: isso é o pior elogio que existe.",
  cozinha({ texto: "Defenda cada coisa do jeito que a Taboa mandar. O Geraldo não tem modos.", nome: "§aGeraldo", pratos: [
    { d: 4, w: -3, bloco: "minecraft:cake", como: "guarda", aviso: "§eGeraldo encara o bolo. §fFique de guarda, colado nele!", salvo: "§aA língua bateu na sua canela. Geraldo cospe a meia.", comeu: "§cGLUP. O bolo, a vela e o parabéns." },
    { d: 6, w: 3, bloco: "minecraft:cauldron", como: "abaixar", aviso: "§eGeraldo cobiça o caldeirão. §fAbaixe em cima da sopa e vire tampa!", salvo: "§aLambeu a sua orelha em vez da sopa. Fez cara feia.", comeu: "§cGLUP. A sopa de terça, com panela e tudo." },
    { d: 7, w: -3, bloco: "minecraft:composter", como: "pular", aviso: "§eGeraldo mira o balde das botas. §fPule do lado, faça barulho!", salvo: "§aEle levou um susto e engoliu a própria língua um instante.", comeu: "§cGLUP. A bota esquerda. Sempre a esquerda." },
    { d: 4, w: 3, bloco: "minecraft:lantern", como: "encarar", aviso: "§eGeraldo quer a lanterna. §fOlhe bem feio para ele, sem piscar!", salvo: "§aEle desvia o olho, ofendido. Ganhou no grito mudo.", comeu: "§cGLUP. Agora ele brilha por dentro." },
    { d: 6, w: 0, bloco: "minecraft:end_rod", como: "cocegas", aviso: "§eEngoliu a colher grande! §fAbaixe três vezes junto dele: cócegas!", salvo: "§a§lBLEEEERGH! §aA colher!", comeu: "§7Ele aguentou o riso e foi digerir. Devolve a colher na marra, e tudo de novo." },
  ] }), false);
licao("abraco_mare", "A lanterna do fundo", "Caiu uma lanterna do outro lado, e a maré puxa quem para. Não pare.", "Pegou. E nem molhou o pavio.",
  boias({ texto: "Atravesse pelas tábuas soltas até a lanterna. Quem demora em cima afunda.", peso: 40, volta: 60, pedras: [{ d: 3, w: 0 }, { d: 5, w: 2 }, { d: 7, w: 1 }, { d: 9, w: -1 }, { d: 11, w: 0 }] }), false);
const horta = (w: number) => ({ d: 8, w, nome: "Canteiro", bloco: "minecraft:coarse_dirt", depois: "minecraft:moss_block", apos: 1, vezes: 2 });
licao("maldicao_silencio", "A voz no mangue", "Tem alguma coisa aí falando com a minha voz. A minha! Ache pelo ouvido e cale.", "Silêncio. Agora só sobra uma de mim, e já é muito.",
  seguir({ texto: "Ache a voz pelo som e lance a Maldição do Silêncio olhando para ela.", nome: "§5A outra Taboa", figura: "minecraft:husk", voz: ["Cadê a minha colher?", "Cuidado com o terceiro degrau!", "Minhas botas primeiro.", "Acho que está firme. Acho."], chegada: 2,
    marcos: [{ d: 9, w: 3 }, { d: 4, w: -8 }, { d: 11, w: -2 }, { d: 2, w: 9 }] }));
licao("coro_hipnotico", "O coral do brejo", "Meus sapos cantam fora do tom e eu não durmo. Reja. Um, dois, três, e é sua vez.", "Afinados! Vão desafinar amanhã, mas hoje eu durmo.",
  regencia({ texto: "Espere os três coaxarem e solte o Coro Hipnótico no quarto tempo.", vezes: 4, batida: 20, janela: 34 }));

// ---------------- Casa alquímica (Silvério) ----------------
licao("bolha", "O ovo do outro lado", "A galinha leva o ovo. As árvores pingam. Ovo frio não nasce. Você segura o que cai.", "Inteiro. Vai nascer.",
  guardar({ modo: "peregrino", texto: "Quando o galho estalar, vá para aquele lado da galinha e solte a Bolha.", trechos: 4, espera: 90, janela: 90, alcance: 6, quem: "§eGalinha do Silvério", figura: "minecraft:chicken",
    falas: { aviso: "§eUm galho pinga pesado à", cedo: "§7A bolha estourou antes da goteira. Espere o galho estalar.", cedeu: "§7Pingou nela. Voltou um trecho, sem pressa de perdoar." } }));
licao("chuva_mansa", "O canteiro seco", "Fogo primeiro. Sede depois. Chuva que grita não rega.", "...Elas beberam.",
  mudar({ modo: "pecas", texto: "Com a Chuva Mansa, apague os três fogos; depois regue os três canteiros.", alcance: 12, graus: 10, itens: [queimada(-4), queimada(0), queimada(4), canteiro(-4), canteiro(0), canteiro(4)] }));
licao("trocar_material", "Três amostras", "Antes de mudar uma coisa, saiba de quem ela é parente. Três. Caldeirão.", "Pedra, barro, lenha. Agora você vê a família.",
  colher({ texto: "Abaixe junto da amostra certa para pegar, e junto do caldeirão para pôr.", como: "abaixar", lugares: TRES, caldeirao: { d: 3, w: 0 }, rodadas: [
    { pede: "Pedra que nunca viu sol.", opcoes: [{ bloco: "minecraft:cobblestone", coberta: true }, { bloco: "minecraft:cobblestone" }, { bloco: "minecraft:cobblestone" }] },
    { pede: "Terra que ainda guarda a água.", opcoes: [{ bloco: "minecraft:mud" }, { bloco: "minecraft:coarse_dirt" }, { bloco: "minecraft:sand" }] },
    { pede: "A lenha mais escura da mesa.", opcoes: [{ bloco: "minecraft:dark_oak_planks" }, { bloco: "minecraft:birch_planks" }, { bloco: "minecraft:oak_planks" }] },
  ] }), false);
licao("arma_mudada", "A têmpera", "Metal é semente dura. Pede calor, frio e susto. Nessa ordem.", "Ele lembrou. Não deixe esquecer.",
  colher({ texto: "Arma numa mão, cajado na outra: lance junto da água certa e depois no caldeirão.", como: "lancar", lugares: TRES, caldeirao: { d: 3, w: 0 }, rodadas: [
    { pede: "Primeiro o que queima.", opcoes: [AGUAS[0], AGUAS[1], AGUAS[2]] },
    { pede: "Agora o que endurece de frio.", opcoes: [AGUAS[1], AGUAS[0], AGUAS[2]] },
    { pede: "Por fim o que chama o trovão.", opcoes: [AGUAS[2], AGUAS[0], AGUAS[1]] },
  ] }));
licao("pele_pedra", "Vai doer menos", "Beba. Não pergunte. Era musgo, a maior parte. Braço do espantalho sobe, você vira pedra.", "Sem marca. O musgo era bom.",
  resistir({ texto: "Fique no círculo e solte a Pele de Pedra quando o golpe for avisado.", mestre: "§2Espantalho do Silvério", golpes: 5, aviso: 70, folga: 80, raio: 1.8,
    falas: { cedo: "§7Cedo: a pedra amolece antes do golpe.", vem: "§eO espantalho levanta o braço. Vire pedra.", passou: "§7Acertou o ar onde você devia estar. Dentro do círculo, de pedra, na hora." } }));

// ---------------- Círculo druida (Aroeira) ----------------
licao("mare", "O verão e o inverno", "O verão sobra, o inverno tem sede. Aqui ninguém carrega balde: leve a água de um ao outro.", "O inverno bebeu. A árvore sentiu dos dois lados.",
  mudar({ modo: "pecas", texto: "Solte a Maré no tanque do verão; depois corra a água nos canteiros secos.", alcance: 10, graus: 14, continua: true, itens: [
    { d: 4, w: -5, nome: "Tanque", bloco: "minecraft:cauldron", depois: "minecraft:barrel" }, horta(-3), horta(0), horta(3),
  ] }));
licao("raizes_vivas", "A muda sem casca", "Esta muda é filha da árvore velha e ainda não tem casca. Quem vier roer, segure pelo pé. Segure, não arranque.", "Criou casca. E ninguém precisou morrer por isso.",
  guardar({ modo: "porta", texto: "Não deixe os ecos chegarem à muda: acerte-os com as Raízes Vivas.", levas: [2, 3, 4], comprimento: 10, passo: 0.15, peca: "minecraft:azalea",
    falas: { vem: "§eVêm roer a muda.", chegou: "§7Roeram uma folha. Ela brota de novo, e eles voltam." } }));
licao("dom_vida", "O que chora na raiz", "Alguma coisa chora perto das raízes. Dê um pouco de si e traga para o círculo. O que der, volta: a árvore garante.", "Parou de chorar. Você sabe dar sem se perder.",
  ferido({ texto: "Cure a raposa com o Dom da Vida e leve-a até o círculo.", nome: "§6Raposa ferida", vezes: 3, alcance: 6 }));

licao("sementes_travessas", "As fujonas do canteiro", "Eu virei as costas um instante e o canteiro saiu andando. Traga as cinco, e sem pisar em nenhuma.", "Cinco. Plantadas outra vez, e já planejando a próxima fuga. Leve um punhado do temperamento delas.",
  sementesFujonas(), false);

// ---------------- Coven ----------------
licao("poco_sombra", "O centro do círculo", "Três puxam. Uma fica. Abra o seu próprio fundo e ele segura você.", "Ficou. Poucos ficam.",
  resistir({ texto: "Fique no centro e abra o Poço de Sombra quando puxarem.", mestre: "§5Sombra das Pedras", golpes: 5, aviso: 70, folga: 70, raio: 2.3, puxa: 0.3,
    falas: { cedo: "§7Cedo: o poço fecha antes do puxão.", vem: "§eAs três puxam. Abra o poço.", passou: "§7Levaram você. Volte ao centro, e com o poço aberto na hora." } }));
licao("maldicao_elo", "As pedras menores", "O que acontece com uma, a outra sente. A que está presa você não alcança. Precisa?", "Entendeu. Cuidado com o que você amarra em si.",
  elo({ texto: "Amarre os ecos com a Maldição do Elo e golpeie o que está solto.", rodadas: 3, ligado: 200 }));
licao("sudario_sombra", "As pedras olham", "Elas piscam devagar. Quem elas veem volta. Vista a noite antes de cada olhar.", "Passou. Elas vão fingir que nunca viram você.",
  vigia({ modo: "olhos", texto: "Cruze até o fim: lance o Sudário de Sombra quando as pedras forem abrir os olhos.", comprimento: 14, escondido: 110, cada: 110, aberto: 30 }));
licao("lamento", "Em três vozes", "Alguém chora em três vozes. Não interrompa. No silêncio, responda a quem falou por último.", "Ela parou de chorar. Por esta noite.",
  resposta({ texto: "Ouça as três pedras; no silêncio, lance o Lamento olhando a última que chorou.", vezes: 4, passo: 34, janela: 70 }));

// ---------------- Mestres de vila ----------------
licao("garra_sombra", "A mão que você não vê", "Olhe o chão, não as minhas mãos. A garra nasce onde você põe os olhos.", "Agora a sua sombra trabalha para você.",
  imitar({ texto: "Veja o Mestre das sombras e repita, soltando a Garra quando ele soltar.", mestre: "§8Boneco de sombra", rodadas: [["chao", "lancar"], ["abaixar", "chao", "lancar"], ["ceu", "chao", "abaixar", "lancar"]] }));
licao("manto_sombra", "As lanternas que falham", "A vila inteira acende quando um estranho passa. Seja ninguém.", "Nem a lanterna da minha porta. Muito bem.",
  vigia({ modo: "lanternas", texto: "Cruze o corredor sem acender nenhuma lanterna: vista o Manto de Sombra.", comprimento: 14, escondido: 100, cada: 100, aberto: 0 }));
licao("acalanto", "Quem não dorme", "Há muitas luas aquele ali não fecha o olho. Cante, mas só quando ele deixar a porta aberta.", "Dormiu. Fale baixo na saída.",
  ninar({ texto: "Toque o Acalanto quando a raposa bocejar; antes disso ela se assusta.", nome: "§6Raposa insone", vezes: 4, alerta: 90, bocejo: 60 }));
licao("miragens", "Três mestres", "Somos três e só um paga o almoço. Ache-me com os seus próprios truques.", "Sou eu mesmo. Acho.",
  mestres({ texto: "Solte as Miragens, repare em quem pisa o chão e abaixe ao lado dele.", nome: "§dMestre", raca: 4, vezes: 3 }));

licao("sombra_desobediente", "A sombra que diz não", "Sombra que obedece sempre não serve para lutar. A sua está se fazendo de difícil: ótimo. Convença-a.", "Ela aceitou. Por enquanto. Nunca peça duas vezes.",
  sombraTeimosa(), false);

// ---------------- guardas: copiar o golpe ----------------
export interface Golpe {
  nome: string;
  pede: string;
  fim: string;
  /** clipe que o guarda faz */
  clipe: string;
  /** três passos: o que se faz em cada um e o que o guarda diz */
  passos: [Gesto[], string][];
}
export const GOLPES_DE_GUARDA: Record<string, Golpe> = {
  lanca_gancho: { nome: "Lança-Gancho", pede: "Lança boa não vai embora: ela volta com o que pegou.", fim: "Puxou bem. O poço da vila agradece.", clipe: "arte_gancho",
    passos: [[["golpe_atras"], "Primeiro, por trás de quem foge."], [["golpe", "abaixar"], "Fisgue e abaixe o quadril."], [["golpe_atras", "abaixar", "golpe"], "Agora inteiro: fisga, firma, puxa."]] },
  contra_golpe: { nome: "Contra-Golpe", pede: "Quem bate primeiro abre a guarda. Espere abrir.", fim: "Ele bateu e apanhou. É assim.", clipe: "arte_contra",
    passos: [[["abaixar"], "Encolha. Deixe passar."], [["abaixar", "golpe_direita"], "Encolha e saia pela direita."], [["abaixar", "golpe_direita", "golpe_atras"], "E termine nas costas."]] },
  furia_lenhador: { nome: "Fúria do Lenhador", pede: "Árvore não revida. Pratique como se revidasse.", fim: "Lenha para o inverno inteiro.", clipe: "arte_furia",
    passos: [[["ceu"], "Olhe o alto, levante o peso."], [["ceu", "dois_golpes"], "Levante e desça duas vezes."], [["abaixar", "ceu", "tres_golpes"], "Plante os pés, levante, três machadadas."]] },
  marca_carrasco: { nome: "Marca do Carrasco", pede: "Primeiro se escolhe o lugar. Depois se cobra.", fim: "Marcado e cobrado. Guarde a faca.", clipe: "arte_marca",
    passos: [[["golpe_esquerda"], "Risque pela esquerda."], [["golpe_esquerda", "golpe_direita"], "Um risco de cada lado: a marca."], [["golpe_esquerda", "golpe_direita", "golpe_atras"], "Marque e feche por trás."]] },
  valsa_aco: { nome: "Valsa de Aço", pede: "É dança. Se pisar no meu pé, recomeça.", fim: "Dançou melhor que o padeiro.", clipe: "arte_valsa",
    passos: [[["golpe_esquerda"], "Um passo à esquerda."], [["golpe_esquerda", "golpe_atras"], "Gire por trás do par."], [["golpe_esquerda", "golpe_atras", "golpe_direita"], "Volta completa: esquerda, costas, direita."]] },
  abalo: { nome: "Abalo", pede: "Não bata no boneco: bata no chão debaixo dele.", fim: "Senti daqui. A louça também.", clipe: "arte_abalo",
    passos: [[["chao"], "Olhe onde vai cair."], [["saltar", "golpe_ar"], "Salte e leve o peso junto."], [["chao", "saltar", "golpe_ar"], "Mire o chão, salte, derrube."]] },
  rebatida: { nome: "Rebatida", pede: "Lâmina grande também é escudo, se você deixar.", fim: "Devolveu tudo, com juros.", clipe: "arte_rebatida",
    passos: [[["abaixar"], "Firme a lâmina."], [["abaixar", "golpe"], "Firme e devolva."], [["golpe_direita", "abaixar", "golpe_esquerda"], "Rebata de um lado, firme, rebata do outro."]] },
  vaivem: { nome: "Vaivém", pede: "Vai e volta antes de ele piscar.", fim: "Nem eu vi voltar.", clipe: "arte_vaivem",
    passos: [[["golpe_atras"], "Passe e acerte as costas."], [["golpe", "golpe_atras"], "Frente, costas."], [["golpe", "golpe_atras", "golpe"], "Vai, volta, e vai de novo."]] },
  duelo: { nome: "Duelo", pede: "Cumprimente antes. É o que separa isso de uma briga.", fim: "Com classe. Pena que ninguém viu.", clipe: "arte_duelo",
    passos: [[["abaixar"], "A reverência."], [["abaixar", "dois_golpes"], "Reverência, dois toques."], [["abaixar", "golpe_direita", "dois_golpes"], "Reverência, saia de lado, dois toques."]] },
  lenha_seca: { nome: "Lenha Seca", pede: "Machadinha curta, golpe curto. Sem teatro.", fim: "Rachou no meio, sem lasca.", clipe: "arte_lenha",
    passos: [[["dois_golpes"], "Dois secos, e pare."], [["golpe_direita", "dois_golpes"], "Um de lado, dois secos."], [["saltar", "golpe_ar", "dois_golpes"], "Caia rachando, e mais dois."]] },
  corta_flechas: { nome: "Corta-Flechas", pede: "Flecha não avisa. O seu pulso tem de avisar.", fim: "Duas metades. Guarde uma de lembrança.", clipe: "arte_desvia",
    passos: [[["golpe_esquerda"], "Corte o que vem da esquerda."], [["golpe_direita", "golpe_esquerda"], "Agora dos dois lados."], [["abaixar", "golpe_esquerda", "golpe_direita", "golpe"], "Baixo, e corte os três."]] },
  olho_falcao: { nome: "Olho do Falcão", pede: "Quem pisca erra. Quem respira errado também.", fim: "No meio. O falcão que se cuide.", clipe: "arte_olho",
    passos: [[["ceu"], "Meça o vento lá em cima."], [["abaixar", "tiro"], "Ajoelhe e solte."], [["ceu", "abaixar", "tiro"], "Vento, joelho, disparo."]] },
  tremor: { nome: "Tremor", pede: "O punho vai no boneco, a força vai no chão.", fim: "Balançou o posto inteiro.", clipe: "arte_tremor",
    passos: [[["dois_golpes"], "Aqueça: dois socos."], [["abaixar", "chao", "golpe"], "Desça o corpo e bata."], [["saltar", "golpe_ar", "tres_golpes"], "Do alto, e três no embalo."]] },
};
const ARMA_DO_GOLPE: Record<string, string> = { lanca_gancho: "spear", contra_golpe: "melee", furia_lenhador: "axe", marca_carrasco: "dagger", valsa_aco: "sword", abalo: "mace", rebatida: "greatsword", vaivem: "shortsword", duelo: "shortsword", lenha_seca: "hatchet", corta_flechas: "katana", olho_falcao: "bow", tremor: "gauntlet" };
/** o boneco apanha; quem mostra o movimento é uma cópia do guarda, do mesmo povo (índice da aparência) */
export function golpeDeGuarda(id: string, raca: number): Molde {
  const g = GOLPES_DE_GUARDA[id];
  return imitar({
    texto: "Repare no guarda e repita o golpe no boneco, passo a passo.",
    mestre: "§7Boneco de treino",
    guia: { raca, nome: "§6Guarda mostrando" },
    arma: ARMA_DO_GOLPE[id],
    clipes: g.passos.map(() => g.clipe),
    falas: g.passos.map((p, i) => `Passo ${i + 1}: ${p[1]}`),
    rodadas: g.passos.map((p) => p[0]),
  });
}
// registrados com a aparência de um Herdeiro; quem pede na vila troca pelo povo dela
for (const [id, g] of Object.entries(GOLPES_DE_GUARDA)) licao(id, g.nome, g.pede, g.fim, golpeDeGuarda(id, 0), false);
