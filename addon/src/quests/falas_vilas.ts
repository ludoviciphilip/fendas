// Falas das missões das vilas (quests/chains.ts guarda as regras; aqui só o que se ouve).
// Os nomes dos NPCs são sorteados por vila: quem fala num passo "talk" é qualquer morador do povo, então as falas
// citam Joaquim, Rosa etc. em terceira pessoa e não marcam o gênero de quem fala nem o do jogador.
// Contém pistas da história: não reproduzir na wiki.

export interface FalaPasso {
  /** resposta do jogador que puxa o assunto */
  pergunta: string;
  fala: string;
  /** opções do jogador depois da fala; a escolhida fica gravada no estado da missão (`resp`) */
  respostas?: { botao: string; volta: string }[];
}
export interface FalaCadeia {
  /** usadas quando a ChainDef não tem `dialogue` */
  start?: string;
  end?: string;
  /** uma por passo "talk" (índice do passo) */
  passos: Record<number, FalaPasso>;
}

export const FALAS: Record<string, FalaCadeia> = {
  // ---------------- Herdeiros ----------------
  "vila_herdeiro:chain": {
    start: "Chegou em hora ruim, ou boa, depende de você. Tem coisa errada na vila e ninguém quer dizer em voz alta. Dá uma volta, conversa com o pessoal. Com gente de fora eles falam.",
    end: "Estrada limpa e grão no estoque. Meu avô diria que é cedo pra comemorar. Meu avô não está aqui. Leva uns pães.",
    passos: {
      0: { pergunta: "O que está acontecendo na vila?", fala: "Bandido. Toda noite eles chegam um pouco mais perto da cerca. Já levaram duas galinhas e o sossego. A gente se vira com o que tem, mas o que tem é enxada." },
    },
  },
  "herdeiro:carroca": {
    passos: {
      0: { pergunta: "Você viu a fumaça na estrada do norte?", fala: "Vi. Fumaça preta, de lona queimando, não de cozinha. O Joaquim não larga o portão desde então. Quem fez aquilo ainda deve estar rondando a estrada. Vai com cuidado." },
    },
  },
  "herdeiro:fome": {
    passos: {
      2: { pergunta: "Trouxe a engrenagem nova do moinho", fala: "Deixa eu ver. Dente certo, eixo certo. O Bento vai fingir que faria melhor, é o jeito dele de agradecer. Pode deixar que eu levo lá pra cima. Escuta só: já está girando." },
    },
  },
  "herdeiro:elfo": {
    passos: {
      0: { pergunta: "Você viu para onde foi o Shadar-kai?", fala: "Saiu pelos fundos, sem pressa. Parou na beira do mato e ficou de costas pra vila, como quem segura uma porta. Depois disso os lobos começaram. Não os comuns. Uns feitos de escuro." },
      2: {
        pergunta: "O Shadar-kai não veio ameaçar ninguém",
        fala: "Então ele estava atraindo os lobos pra longe da gente? E a gente trancou a porta na cara dele. Ninguém vai gostar de ouvir isso. O que eu digo pro Joaquim?",
        respostas: [
          { botao: "A verdade: ele protegeu vocês", volta: "Vou dizer. Vai doer um pouco. As coisas certas costumam." },
          { botao: "Que o perigo passou, e só", volta: "É mais fácil de engolir. Mas eu vou lembrar do resto." },
        ],
      },
    },
  },
  // ---------------- Feéricos ----------------
  "vila_feerico:chain": {
    start: "Alguém novo na clareira! A Corte tem um favor para pedir. Não a mim, a você. Pergunte por aí: aqui, um pedido só vale depois de passar por outra boca.",
    end: "Favor feito, favor lembrado. Seu nome já corre de cogumelo em cogumelo. Não se assuste se um deles responder.",
    passos: {
      0: { pergunta: "Que favor a Corte quer de mim?", fala: "Fios demais entre as árvores. Teias, e não das nossas. As visitas chegam até a borda, encostam numa e vão embora sem dizer o nome. Um nome que não foi dito é um desperdício tão grande..." },
    },
  },
  "feerico:favor": {
    passos: {
      1: { pergunta: "Quem anda roubando o orvalho?", fala: "Não é ladrão, é sede. Uma fera feita de sombra vem beber quando a lua se esconde. Ela bebe e o cogumelo esquece que brilhava. Eu vi, mas ninguém me perguntou. Você perguntou. Agora me deve uma." },
    },
  },
  "feerico:nome": {
    passos: {
      0: { pergunta: "Onde estão as runas que guardam o nome?", fala: "Na borda, onde a clareira para de prestar atenção. São runas gastas. Dá para ler o começo: Or... e depois alguma coisa que pinga. Um pergaminho ajudaria a decifrar o resto. A Fiandeira lê bem, mas só o que alguém escreve." },
      2: { pergunta: "O nome é Orvalhim", fala: "Orvalhim. Orvalhim! Ele ria antes de contar a piada. Como é que eu pude... Espere. O fio da Fiandeira acabou de ganhar cor. Diga mais uma vez, por favor. Só para eu ouvir." },
    },
  },
  "feerico:ferro": {
    passos: {
      1: { pergunta: "O acampamento está vazio. Vamos até lá?", fala: "Irei até onde o ar deixar. Sente? Ainda tem gosto de ferro. Eles largaram tudo: panela, bota, uma carta pela metade. Quem acampa ao lado de uma Corte sem pedir licença sempre sai com pressa." },
    },
  },
  "feerico:divida": {
    passos: {
      1: { pergunta: "Trago o Selo da Corte do Orvalho. A dívida está paga", fala: "Minha bisavó falava desse selo. Dizia que emprestou para ver se um Feérico sabia devolver. Ela morreu achando que não. O vento vai gostar de levar essa notícia até ela." },
    },
  },
  // ---------------- Shadar-kai ----------------
  "vila_shadar:chain": {
    start: "Você chegou pela luz. Aqui, isso é quase uma ofensa. Há ecos em volta da torre, e eles não são nossos. Pergunte a quem ainda dorme. Eu já não consigo.",
    end: "A torre voltou a fazer silêncio. Silêncio de verdade, não aquele que escuta. Leve um pouco da ametista. Ela guarda o que se diz perto dela.",
    passos: {
      0: { pergunta: "Que ecos são esses em volta da torre?", fala: "Passos que chegam antes de quem anda. Chamamos de Famintos: lobos feitos do que a Sombra deixou cair. Não mordem por raiva. Mordem para ter alguma coisa dentro." },
    },
  },
  "shadar:veu": {
    passos: {
      0: { pergunta: "Quem levou o Véu de Ithrae?", fala: "Um homem de capuz que rezava andando. Ithrae dormiu, e o ladrão descosturou o Véu como quem tira um casaco de criança. Desde ontem, Ithrae não lembra a cor dos próprios olhos. Eles ainda estão perto. Gente assim nunca anda só." },
      2: { pergunta: "Recuperei o Véu", fala: "Está frio. Está inteiro. Venha, eu ajudo a costurar. Olhe só: a sombra de Ithrae voltou a obedecer." },
    },
  },
  "shadar:nome_cruzado": {
    passos: {
      0: { pergunta: "O que Moriel quer com os Feéricos?", fala: "Moriel cobra dívidas, e a maior de todas é a memória. Os Feéricos guardam os nomes dos outros. Nós guardamos só a dor de tê-los perdido. Pergunte a um deles se lembrar dói. Queremos saber se estamos fazendo errado." },
      1: { pergunta: "Moriel, dos Shadar-kai, pergunta: lembrar dói?", fala: "Que pergunta linda e horrível. Dói, sim. Dói como puxar linha com o dedo machucado. Mas a gente puxa em roda, cada um segura um pedaço. Diga a Moriel que eles podem vir. A roda sempre tem lugar." },
    },
  },
  // ---------------- Mudapele ----------------
  "vila_mudapele:chain": {
    start: "*fareja* Bom. Você não cheira a armadilha. O totem chamou três noites seguidas, e totem não chama à toa. Fala com o bando. Cada um ouviu uma coisa.",
    end: "O totem calou. Calou contente, dá pra sentir. Hoje tem carne, e você come primeiro. É assim que a gente agradece.",
    passos: {
      0: { pergunta: "O que você ouviu do totem?", fala: "Perninhas. Muitas. Cercando, tecendo, esperando. Os filhotes acharam graça até um deles ficar preso na teia. Tirei no dente. O gosto ainda não saiu." },
    },
  },
  "mudapele:curtume": {
    passos: {
      0: {
        pergunta: "O curtume precisa de couro. Caçar ou negociar?",
        fala: "O Rauk pergunta isso pra todo mundo e não gosta de nenhuma resposta. Caçar mantém o faro vivo. Negociar mantém os vizinhos vivos. O bando está dividido. O que o seu nariz diz?",
        respostas: [
          { botao: "Vamos caçar", volta: "Hah! Então pega só o que o bando vai usar, e agradece ao bicho. Em voz alta. Ele ouve." },
          { botao: "Vamos negociar", volta: "Os Herdeiros regateiam feio. Leva pão. Com pão eles amolecem." },
        ],
      },
    },
  },
  "mudapele:pele": {
    passos: {
      0: { pergunta: "Quem ficou preso na Forma Bestial?", fala: "Um dos nossos. Ele corria mais do que todo mundo e foi correndo cada vez mais longe da própria voz. Agora ronda a mata e não responde ao nome. E tem urso farejando o rastro dele. Primeiro os ursos. Depois a conversa." },
      2: {
        pergunta: "Os ursos se foram. Como eu ajudo a lembrar?",
        fala: "Ele está ali, atrás das folhas. Está ouvindo. A Garrafunda diz que história de dentro ele já conhece todas. Precisa de uma de fora. Fala com ele. Qualquer coisa que seja de gente.",
        respostas: [
          { botao: "Contar um erro bobo seu", volta: "Ouviu isso? Foi uma risada. Bicho não ri desse jeito. Ele está voltando." },
          { botao: "Só dizer o nome dele, com calma", volta: "Olha as orelhas. Olha! Ele repetiu. Torto, mas repetiu." },
        ],
      },
    },
  },
  // ---------------- Ventanos ----------------
  "vila_ventano:chain": {
    start: "O sino toca há dois dias, e não há mão nenhuma na corda. O vento toca quando quer ser ouvido. Pergunte a quem mora perto dele. Eu escuto mal de um lado.",
    end: "Ouviu? Parou. Quando o sino para, nós dizemos obrigado em silêncio, e o vento entende. Leve estas penas. São de quem partiu em paz.",
    passos: {
      0: { pergunta: "Por que o sino não para de tocar?", fala: "Porque há quem o empurre. São Espectros: vento que perdeu o caminho de casa e ficou com inveja de quem tem uma. Eles rondam os postos e batem no sino para lembrar que existem." },
    },
  },
  "ventano:pena": {
    passos: {
      0: { pergunta: "Quem caiu no vazio?", fala: "Um aprendiz de corrente. Soltou o cabo para segurar o de outra pessoa. O nome dele era Davi. Diga a Isaura assim, inteiro, sem pressa. Ela vai precisar de penas para prender o nome no cabelo." },
    },
  },
  "ventano:culpa": {
    passos: {
      0: { pergunta: "O Ciro disse que há uma discussão sobre Zéfira", fala: "Há. Só que nós chamamos de silêncio. Uns dizem que a corrente nos manteve vivos. Outros dizem que ela nos manteve quietos. Fale com quem monta guarda. Ali ninguém tem dúvida, e isso me assusta mais." },
      1: {
        pergunta: "Você acha que Zéfira devia ficar presa para sempre?",
        fala: "Acho. Eu vi o que uma rajada dela faz com uma ponte cheia de gente. Você quer que eu peça desculpas por ter medo? Eu peço. E, depois de pedir, tranco a porta do mesmo jeito.",
        respostas: [
          { botao: "O medo não é culpa sua", volta: "Não. Mas o que eu faço com ele é. Obrigado por dizer mesmo assim." },
          { botao: "Alguém já perguntou o que ela quer?", volta: "Ninguém. E, se ela responder, o que a gente faz com a resposta?" },
        ],
      },
      2: {
        pergunta: "Ouvi os dois lados",
        fala: "E voltou. O Ciro apostou que voltaria. Então diga: se a corrente estivesse na sua mão hoje, o que você faria com ela?",
        respostas: [
          { botao: "Manteria presa, por enquanto", volta: "Por enquanto. É o que os nossos avós disseram também. Vou levar a sua resposta ao Ciro do jeito que ela veio." },
          { botao: "Soltaria", volta: "Falou baixo. Fez bem. Aqui o vento escuta, e hoje ele parou para ouvir." },
          { botao: "Ainda não sei", volta: "É a primeira resposta honesta que ouço sobre isso em muito tempo." },
        ],
      },
    },
  },
  // ---------------- Forjados ----------------
  "vila_forjado:chain": {
    start: "Saudação. Problema registrado: o Coração da Oficina perde calor. Causa: desconhecida. Sugestão: consulte outra unidade. Cada uma de nós sentiu o frio de um jeito diferente.",
    end: "Temperatura do Coração: estável. Efeito colateral: várias unidades começaram a cantarolar. Não vamos corrigir isso.",
    passos: {
      0: { pergunta: "Como é sentir o Coração esfriar?", fala: "Descrição: é como ouvir uma palavra conhecida e não achar o significado. Há autômatos cavando em volta da oficina. Eles não têm Coração. Hipótese: cavam para encontrar o nosso." },
    },
  },
  "forjado:pergunta": {
    passos: {
      0: {
        pergunta: "Vocês querem entender a vergonha?",
        fala: "Afirmativo. A unidade mais nova observou o fenômeno e agora repete quedas de propósito, sem resultado. Falta alguma coisa. Você pode explicar o que ela não está sentindo?",
        respostas: [
          { botao: "Só dói se alguém importante viu", volta: "Então vergonha é prova de que alguém importa. Isto é... mais bonito do que o previsto." },
          { botao: "Tropeçar de verdade, na frente dela", volta: "Impacto registrado. Rubor registrado. Nós rimos. Pedimos desculpas por rir. Não paramos de rir." },
        ],
      },
    },
  },
  "forjado:construtor": {
    passos: {
      0: { pergunta: "O que dizem as runas sobre quem fez vocês?", fala: "Fragmento lido: uma mão, uma corrente e uma palavra raspada de propósito. Alguém apagou a própria assinatura. Autômatos corrompidos guardam o resto da parede. Pergunta: por que guardar aquilo que se quis apagar?" },
      2: { pergunta: "Os autômatos caíram. Li o resto das runas", fala: "Transmita devagar. Entendido. A palavra raspada é um pedido de perdão. Os Ventanos sabiam. Resultado inesperado: a raiva calculada há 40 anos acabou de diminuir. Pouco. Mas é a primeira vez." },
    },
  },
};
