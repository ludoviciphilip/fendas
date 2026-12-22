// ======================= NÔMADES: AS HISTÓRIAS (v0.11.30) =======================
// Peças escritas à mão; quests/nomades.ts sorteia quem conta (povo, nome, motivo da viagem), quem levou e onde.
// {quem} = o bando que levou · {rumo} = direção. Falas sem marcar o gênero de quem conta nem do jogador.
// "nota" vai para o Diário na voz do personagem. "depois" é o que a pessoa diz no reencontro.

export interface Escolha {
  botao: string;
  fala: string;
  depois: string;
  /** rep = laço com o povo; bolsa = pagamento */
  peso: "rep" | "bolsa";
}
export interface Historia {
  id: string;
  /** como o Diário chama o que se perdeu */
  coisa: string;
  tipo: "caca" | "procura";
  abre: string;
  nota: string;
  acha: string;
  volta: string;
  escolhas: [Escolha, Escolha];
}

/** por que esta pessoa está na estrada */
export const MOTIVO: Record<string, string[]> = {
  herdeiro: [
    "Vendi a casa pra comprar a carroça. Depois vendi a carroça. Agora vendo conselho.",
    "Meu avô fez esta estrada a pé. Eu queria saber por que ele nunca falava do fim dela.",
    "Dizem que quem viaja foge de alguma coisa. Eu fujo do meu cunhado.",
  ],
  shadar: [
    "Ando para não desbotar. Quem para tempo demais começa a esquecer a própria cor.",
    "Procuro uma palavra que minha mãe usava para o azul. Ninguém mais se lembra dela.",
    "Cada estrada nova dói um pouco. É assim que sei que ainda estou aqui.",
  ],
  mudapele: [
    "O bando foi pro sul. Meu nariz disse norte. Nariz não erra, bando erra.",
    "Mudei de forma três vezes nesta lua. Ando até lembrar qual era a primeira.",
    "Esta terra cheira diferente à noite. Vim descobrir a quê.",
  ],
  feerico: [
    "Devo um favor em cada cidade. Viajar é só um jeito educado de adiar.",
    "Coleciono nomes. Os vivos são mais difíceis: se mexem.",
    "Perguntei à Corte quem foi nosso primeiro rei. Desde então, acharam melhor que eu viajasse.",
  ],
  ventano: [
    "O vento mudou de direção há um mês e não voltou. Vim perguntar por quê.",
    "Levo penas de quem caiu. As famílias moram longe umas das outras.",
    "Passei a vida no alto. Queria saber como é olhar para o céu de baixo.",
  ],
  forjado: [
    "Destino: indefinido. Motivo da viagem: verificar se é possível ter um.",
    "Contagem de passos: 4.112.906. Ainda não encontrei o que faz humanos suspirarem no fim do dia.",
    "Fui feito para ficar parado. Andar é a primeira decisão que tomei.",
  ],
};

/** boatos: prólogo do que vem por aí. Só sinais, nunca explicação */
export const BOATOS = [
  "Dormi ao relento e uma estrela piscou. Estrela faz isso, eu sei. Mas não desse jeito. Não devagar.",
  "Conheci alguém com rachaduras douradas na pele. Perguntei se doía. Disse que só quando alguém chama lá de cima.",
  "Tinha uma vila depois daquele morro. Eu juro que tinha. Perguntei a quem mora perto, e ninguém lembra de vila nenhuma.",
  "Em noite de tempestade, preste atenção no intervalo entre os trovões. Às vezes parece alguém tomando fôlego.",
  "Uma criança desenhou o céu pra mim. Fez todas as estrelas e, no meio, uma linha curva. Perguntei o que era. Ela disse: \"tá fechado\".",
  "Encontrei três viajantes que sonharam a mesma coisa na mesma noite. Nenhum quis me contar. Todos olhavam pra cima.",
  "O mapa que comprei tem uma cidade a mais. O cartógrafo diz que não desenhou aquilo. A letra é dele.",
  "Os pássaros não voam mais por cima do Trono. Dão a volta. Todos, na mesma distância.",
  "Passei por uma vila que assa um pão a mais do que tem de casas. Perguntei para quem era. Riram. Mas ninguém encostou no pão que sobrou.",
];

export const HISTORIAS: Historia[] = [
  {
    id: "flauta",
    coisa: "uma flauta de osso",
    tipo: "caca",
    abre: "Levaram minha flauta de osso. {quem}, para o {rumo}. Não vale nada, e é isso que me assusta: deixaram o dinheiro.",
    nota: "Alguém na estrada perdeu uma flauta para {quem}. Largaram as moedas e ficaram só com ela. Quem rouba uma flauta e deixa o ouro?",
    acha: "A flauta estava com quem caiu por último, segura contra o peito. Há marcas de dentes pequenos na ponta, de criança. São antigas.",
    volta: "É ela. ...Eu menti pra você. Nunca foi minha. Peguei numa casa vazia, anos atrás. Acho que eles só queriam de volta o que era de alguém deles.",
    escolhas: [
      { botao: "Devolva onde a encontrou", fala: "Vou voltar àquela casa. Não sei se ainda tem porta. Mas vou.", depois: "Achei a casa. Deixei a flauta na janela. De manhã, ela não estava mais lá, e eu dormi pela primeira vez em meses.", peso: "rep" },
      { botao: "Fique com ela. Já custou caro", fala: "É. Já custou. Tome, isto é pelo seu silêncio.", depois: "Ainda tenho a flauta. Não toco mais. Às vezes, à noite, ela toca um pouquinho sozinha.", peso: "bolsa" },
    ],
  },
  {
    id: "companheiro",
    coisa: "quem viajava junto",
    tipo: "procura",
    abre: "Éramos dois. Brigamos por causa de um mapa, veja só. Foi para o {rumo} sem olhar pra trás. Faz três dias que não vejo fumaça de fogueira daquele lado.",
    nota: "Dois viajantes brigaram por um mapa, e um seguiu sozinho. Não há fumaça de fogueira há três dias. Ninguém quis dizer em voz alta o que isso significa.",
    acha: "Uma fogueira apagada, uma manta dobrada com cuidado, duas canecas. No chão, riscado com um graveto: \"você tinha razão sobre o mapa\". As pegadas continuam, firmes, e somem na estrada.",
    volta: "Duas canecas... Então esperou. Esperou por mim. E eu aqui, com a minha razão.",
    escolhas: [
      { botao: "Ainda dá tempo. Vá atrás", fala: "Vou. Se demorar a achar, pelo menos desta vez vou estar indo na direção certa.", depois: "A gente se encontrou! Brigamos de novo no primeiro dia. Nunca fui tão feliz numa discussão.", peso: "rep" },
      { botao: "Quem parte também escolhe", fala: "Talvez. Valeu por não me contar uma história bonita.", depois: "Não fui atrás. Você tinha razão, foi escolha. Só não me acostumei ainda a fazer café pra uma caneca.", peso: "bolsa" },
    ],
  },
  {
    id: "caixa",
    coisa: "uma caixa que não abre",
    tipo: "caca",
    abre: "Eu só entrego coisas. Uma caixa, sem nome, sem chave. {quem} levou para o {rumo}. O combinado era simples: não abrir e não perguntar. Eu não perguntei.",
    nota: "Uma encomenda sem remetente foi levada por {quem}. Quem a carregava tinha ordem de não perguntar o que era, e fez questão de me contar que obedeceu.",
    acha: "A caixa está intacta. Ninguém conseguiu abrir. Ao erguê-la, algo lá dentro se ajeita, devagar, como quem muda de posição para dormir.",
    volta: "Você sentiu também, não sentiu? Achei que era cansaço meu. Me diga o que faço com isto.",
    escolhas: [
      { botao: "Entregue. É o combinado", fala: "Combinado é combinado. Metade do pagamento é sua. Não me pergunte quem paga.", depois: "Entreguei a caixa. Quem recebeu chorou e disse \"está respirando\". Voltei pela estrada mais comprida.", peso: "bolsa" },
      { botao: "Enterre fundo e esqueça", fala: "Vou enterrar. E vou dormir longe daqui. Valeu por decidir comigo.", depois: "Enterrei. Voltei lá uma semana depois. A terra estava mexida, mas de dentro pra fora.", peso: "rep" },
    ],
  },
  {
    id: "nome",
    coisa: "um nome esquecido",
    tipo: "procura",
    abre: "Vai achar que perdi o juízo. Existe um túmulo para o {rumo}. Eu que cavei. Só que não lembro para quem.",
    nota: "Alguém cavou um túmulo e não lembra de quem é. Não parecia mentira. Parecia medo.",
    acha: "Um monte de terra bem cuidado, com flores secas trocadas muitas vezes. A lápide está virada para baixo. O nome gravado nela é o de quem me pediu ajuda.",
    volta: "...O meu nome. Então ou alguém me enterrou por engano, ou alguém carregou o meu nome antes de mim. Não sei qual das duas me deixa dormir.",
    escolhas: [
      { botao: "O nome é seu. Está aqui de pé", fala: "De pé. É. Vou me agarrar a essa parte.", depois: "Continuo usando o nome. Mas agora deixo flores lá, por educação. Alguém começou a deixar flores pra mim também.", peso: "rep" },
      { botao: "Escolha outro e siga em frente", fala: "Um nome novo. Na minha idade. Fique com isto: era da pessoa antiga.", depois: "Estou testando nomes. Este é o quarto. Por enquanto pode me chamar como antes, que eu ainda atendo.", peso: "bolsa" },
    ],
  },
  {
    id: "sementes",
    coisa: "um saco de sementes",
    tipo: "caca",
    abre: "{quem}, para o {rumo}. Levaram minhas sementes. Pode rir. São de uma flor que só existia num vale, e o vale não existe mais.",
    nota: "Um saco de sementes foi roubado. São as últimas de uma flor cujo vale sumiu. Perguntei como um vale some. Recebi de volta um dar de ombros.",
    acha: "O saco foi aberto e metade se perdeu. No chão, onde as sementes caíram, já brotou alguma coisa. A flor vira para mim quando eu me mexo.",
    volta: "Brotou? Aqui? Então ela não precisa do vale. Passei anos guardando uma coisa que só queria chão.",
    escolhas: [
      { botao: "Plante todas por onde passar", fala: "Todas. A estrada inteira. Vai ser a caravana mais lenta do mundo.", depois: "Olhe para trás quando andar por aí. Se vir uma flor te acompanhando, fui eu.", peso: "rep" },
      { botao: "Guarde algumas. Lugares somem", fala: "Você entende de perder coisas. Leve umas moedas, e eu levo o seu conselho.", depois: "Guardei um punhado. Ontem mais um campo que eu conhecia não estava lá. Você fez bem em avisar.", peso: "bolsa" },
    ],
  },
  {
    id: "carta",
    coisa: "uma carta sem resposta",
    tipo: "procura",
    abre: "Escrevo para a mesma pessoa há doze anos. Combinamos um tronco oco, para o {rumo}. Faz tempo que não tenho coragem de ver se tem resposta.",
    nota: "Doze anos de cartas deixadas num tronco oco, e medo de olhar se houve resposta. Aceitei olhar.",
    acha: "O tronco está cheio. São dezenas de cartas, todas com a mesma letra de quem me pediu, todas fechadas. Só a mais antiga foi aberta e dobrada de novo, com muito cuidado.",
    volta: "Uma. Leu uma. ...Sabe que é mais do que eu esperava? Qual foi? Não. Não me conte qual.",
    escolhas: [
      { botao: "Escreva a última", fala: "A última. Vai ser curta. Acho que vai ser só \"obrigado\".", depois: "Escrevi a última e fui embora. Meio ano depois me alcançou um mensageiro com uma folha em branco, dobrada com muito cuidado. Entendi perfeitamente.", peso: "rep" },
      { botao: "Pare. Doze anos bastam", fala: "Bastam. Que silêncio esquisito. Leve isto, era o dinheiro do papel.", depois: "Parei de escrever. Agora falo com a estrada, que é mais barato.", peso: "bolsa" },
    ],
  },
  {
    id: "lamparina",
    coisa: "uma lamparina que não apaga",
    tipo: "caca",
    abre: "Tínhamos uma lamparina que nunca apagou. Minha família se revezava. {quem} a levou para o {rumo}, no meu turno. No meu, entre todos os turnos.",
    nota: "Uma família vigiou a mesma chama por gerações, e ela foi levada por {quem}. Perguntei para que servia. \"Para não estar escuro quando perguntarem se tem alguém\".",
    acha: "A lamparina ainda queima. À volta dela, o bando tinha se sentado em círculo, de costas para a luz, olhando para fora. Estavam montando guarda.",
    volta: "De costas para a luz? É assim que a gente faz. É assim que minha avó ensinou. Quem ensinou a eles?",
    escolhas: [
      { botao: "Continue o seu turno", fala: "Vou continuar. Se eles também vigiavam, talvez a noite precise de mais gente do que eu pensava.", depois: "A lamparina continua acesa. Outro dia vi, bem longe, uma segunda luz. Pisquei a minha. Ela piscou de volta.", peso: "rep" },
      { botao: "Descanse. Apague por uma noite", fala: "Uma noite. Só uma. Tome, compre um óleo melhor do que o meu.", depois: "Apaguei uma noite, como você disse. Dormi bem. Quando acordei, ela estava acesa, e a manta, dobrada.", peso: "bolsa" },
    ],
  },
  {
    id: "animal",
    coisa: "um burro teimoso",
    tipo: "procura",
    abre: "Meu burro empacou para o {rumo} e não houve quem tirasse. Larguei lá por raiva. Agora estou aqui com a consciência, que é pior de carregar que a carga.",
    nota: "Um burro empacou e foi abandonado. Quem o largou finge que está triste por causa da carga.",
    acha: "As pegadas do burro terminam na beira de um buraco enorme, coberto por mato, que ninguém veria à noite. Ele empacou exatamente ali. Um pouco adiante, pastando, um burro me olha com profundo desprezo.",
    volta: "Um buraco. O bicho me salvou a vida, e eu chamei ele de um nome que não repito. Está vivo, pelo menos? Está com aquela cara?",
    escolhas: [
      { botao: "Está. Peça desculpas a ele", fala: "Pedir desculpas a um burro. Bom, já pedi a gente que merecia menos.", depois: "Pedi desculpas. Ele me mordeu. Estamos nos entendendo. Agora, quando ele para, eu paro.", peso: "rep" },
      { botao: "Deixe-o livre. Ele já fez muito", fala: "Justo. Aposentadoria. Leve a carga que sobrou, então, que eu não aguento tudo.", depois: "Soltei o burro. Ele me segue a uns cem passos, pra deixar claro que é escolha dele.", peso: "bolsa" },
    ],
  },
  {
    id: "mascara",
    coisa: "uma máscara de festa",
    tipo: "caca",
    abre: "É só uma máscara de festa. {quem} arrancou de mim e correu para o {rumo}. Preciso dela antes de chegar em casa. Meus filhos nunca viram meu rosto sem ela.",
    nota: "Uma máscara de festa roubada. Os filhos nunca viram o rosto por trás dela. Não perguntei. O rosto que eu vi era um rosto comum.",
    acha: "A máscara está quebrada ao meio. Por dentro, há dezenas de nomes riscados com ponta de faca, um embaixo do outro, em letras diferentes. O último ainda está fresco.",
    volta: "Quebrou. Todos nós a usamos, de pai pra filho, cada um fingindo ser o primeiro. O bisavô prometeu que voltaria da guerra. Alguém tinha que voltar.",
    escolhas: [
      { botao: "Volte com o seu próprio rosto", fala: "Vão se assustar. ...Ou não. Criança percebe tudo, não percebe?", depois: "Cheguei sem máscara. A menor me olhou bem e disse: \"eu sabia que era você\". Nem sei há quanto tempo.", peso: "rep" },
      { botao: "Conserte. Algumas mentiras cuidam", fala: "Cuidam. Valeu por não rir. Isto é pelo trabalho.", depois: "Consertei com cobre. A rachadura aparece. As crianças acham que é uma cicatriz de batalha, e eu não desminto.", peso: "bolsa" },
    ],
  },
  {
    id: "sino",
    coisa: "um sino que ninguém tocou",
    tipo: "procura",
    abre: "Escuto um sino toda noite, vindo do {rumo}. Perguntei por aí. Ninguém ouve. Eu queria que alguém fosse lá e me dissesse que tem um sino.",
    nota: "Um sino que só uma pessoa escuta. Pediram que eu fosse até lá, e reparei no pedido: não era para fazê-lo parar, era para dizer que ele existe.",
    acha: "Há um sino, sim, meio enterrado e verde de velho. O badalo foi arrancado faz tempo. Não tem como ter tocado. Encosto a mão: está vibrando.",
    volta: "Tem um sino. TEM um sino! Ah, você não sabe o que... Sem badalo? Então o que é que eu escuto?",
    escolhas: [
      { botao: "Também senti. Não é só você", fala: "Não sou só eu. Era tudo o que eu precisava. Pode rir, mas agora ele até parece bonito.", depois: "Ainda escuto o sino. Contei as batidas: uma a menos por noite. Quando chegar a zero eu te procuro.", peso: "rep" },
      { botao: "Afaste-se dele. Bem longe", fala: "Longe. Vou andar até não ouvir. Fique com isto, vou precisar de menos peso.", depois: "Andei vinte dias e parei de ouvir. Aí dormi numa estalagem, e a dona me perguntou de manhã se eu também tinha escutado um sino.", peso: "bolsa" },
    ],
  },
  {
    id: "divida",
    coisa: "uma dívida antiga",
    tipo: "caca",
    abre: "Vou direto ao ponto, porque a sinceridade é a única coisa que me sobrou. {quem} está com um saco de moedas para o {rumo}. As moedas são minhas. O motivo de elas estarem com eles também é.",
    nota: "Moedas nas mãos de {quem}. Quem me pediu ajuda admitiu a própria culpa, com a cara de quem esperava que eu fosse embora. Não fui.",
    acha: "O saco tem moedas e um papel com uma conta: nomes, valores, datas. Quase todos riscados como \"pago\". Só falta um. O valor bate com o que há no saco.",
    volta: "Contratei aquele bando uma vez, para assustar um concorrente. Assustaram demais. Desde então pago a família dele, mês a mês. Este era o último mês.",
    escolhas: [
      { botao: "Então termine de pagar", fala: "Vou hoje. Sabe o que é pior? Eles sempre me oferecem café.", depois: "Paguei a última parte. A viúva me deu um recibo e um pote de geleia. Não sei qual dos dois pesa mais.", peso: "rep" },
      { botao: "Dinheiro não paga isso. Conte a eles", fala: "Contar. Doze meses pagando e nunca contei. Leve a sua parte. Vou precisar estar leve.", depois: "Contei tudo. Fecharam a porta na minha cara, e era o certo. Mês passado ela abriu uma fresta e perguntou se eu queria café.", peso: "bolsa" },
    ],
  },
  {
    id: "caminho",
    coisa: "uma estrada que mudou",
    tipo: "procura",
    abre: "Conheço esta estrada de olho fechado. E juro que o marco de pedra ficava aqui, não para o {rumo}. Vá ver. Se estiver lá, um de nós dois está errado, e pedra não costuma errar.",
    nota: "Alguém que faz a mesma estrada a vida inteira diz que um marco de pedra saiu do lugar. Fiquei com a impressão de que preferia estar errado.",
    acha: "O marco está lá, coberto de musgo, com raízes de árvore velha por cima. Está ali há uns cem anos. Gravado na pedra: a distância até um lugar que nenhum mapa tem.",
    volta: "Cem anos. Mas eu almocei encostado nele na primavera. ...Que nome estava gravado? Espere. Não diga. Se eu não conhecer, vou ficar triste, e se conhecer, vai ser pior.",
    escolhas: [
      { botao: "Siga o que a pedra diz", fala: "Seguir uma pedra. Já segui gente mais burra. Se eu achar, volto e te conto.", depois: "Andei o que a pedra mandou. Não tem nada lá. Mas é um nada muito bem varrido, entende? Como se tivessem acabado de tirar a mesa.", peso: "rep" },
      { botao: "Confie na sua memória", fala: "Na minha. Certo. Vou anotar tudo, então, antes que a estrada resolva discordar. Fique com isto.", depois: "Estou anotando tudo desde aquele dia. Ontem reli o caderno. Tem uma página com a minha letra que eu não escrevi.", peso: "bolsa" },
    ],
  },
];

/** despedida do terceiro encontro */
export const ADEUS: Record<string, string> = {
  herdeiro: "Vou parar um tempo. Comprei um pedaço de chão. Se passar por lá e a chaleira estiver no fogo, a caneca do lado é sua.",
  shadar: "Vou gravar uma linha de prata no braço esquerdo, onde ficam as pessoas que não quero perder. É você.",
  mudapele: "Seu cheiro agora faz parte do bando. Não precisa entender. Só precisa saber que, se uivar, alguém vem.",
  feerico: "Um favor por um favor, sempre foi assim. Mas este eu não vou anotar. Não conte a ninguém: é a primeira vez.",
  ventano: "Tenho uma pena reservada para cada pessoa que perdi. Esta aqui é para quem encontrei. Não sabia que dava.",
  forjado: "Registro permanente criado. Categoria: não havia. Criei uma. Chamei de \"gente minha\".",
};

/** Forjados não dormem, não comem e não têm filhos: duas histórias ganham versão própria e as outras trocam a frase que não cabe */
const DE_FORJADO: Record<string, Partial<Historia>> = {
  mascara: {
    coisa: "uma placa de rosto",
    abre: "Minha placa de rosto foi removida. {quem}, direção: {rumo}. Preciso dela antes de voltar à oficina. As unidades que montei só me reconhecem com ela.",
    nota: "Um Forjado perdeu a placa que usa como rosto. As unidades que ele montou nunca viram o que há por baixo. Eu vi. É só outro rosto.",
    acha: "A placa está partida ao meio. Por dentro há dezenas de números de série riscados, um embaixo do outro, em letras diferentes. O último ainda está fresco.",
    volta: "Partida. Todos nós a usamos, um depois do outro, cada um fingindo ser o primeiro. O primeiro prometeu que voltaria da guerra. Alguém tinha que voltar.",
    escolhas: [
      { botao: "Volte com o seu próprio rosto", fala: "Risco: não ser reconhecido. ...Risco aceito.", depois: "Voltei sem a placa. A menor das unidades me analisou e disse: \"eu sabia que era você\". Não soube informar desde quando.", peso: "rep" },
      { botao: "Conserte. Algumas mentiras cuidam", fala: "Mentira com função de cuidado. Vou registrar essa categoria. Isto é pelo trabalho.", depois: "Consertei com cobre. A emenda aparece. As unidades concluíram que é uma cicatriz de batalha, e eu não corrigi o registro.", peso: "bolsa" },
    ],
  },
  lamparina: {
    abre: "Nossa oficina mantinha uma lamparina que nunca apagou. Fazíamos turnos. {quem} a levou para o {rumo}, no meu turno. No meu, entre todos os turnos.",
    nota: "Uma oficina inteira de Forjados vigiou a mesma chama por gerações, e ela foi levada por {quem}. Perguntei para que servia. \"Para não estar escuro quando perguntarem se tem alguém\".",
    volta: "De costas para a luz? É assim que fazemos. É a primeira instrução que recebi. Quem a deu a eles?",
    escolhas: [
      { botao: "Continue o seu turno", fala: "Vou continuar. Se eles também vigiavam, talvez a noite precise de mais gente do que eu havia calculado.", depois: "A lamparina continua acesa. Outro dia vi, bem longe, uma segunda luz. Pisquei a minha. Ela piscou de volta.", peso: "rep" },
      { botao: "Descanse. Apague por uma noite", fala: "Uma noite. Só uma. Tome, compre um óleo melhor do que o meu.", depois: "Apaguei uma noite, como você disse. Desliguei também. Quando religuei, ela estava acesa, e alguém tinha limpado a poeira dos meus ombros.", peso: "bolsa" },
    ],
  },
};
export const TROCA_FORJADO: [string, string][] = [
  ["e eu dormi pela primeira vez em meses", "e o ruído no meu peito parou pela primeira vez em meses"],
  ["Achei que era cansaço meu.", "Achei que era defeito meu."],
  ["E vou dormir longe daqui.", "E vou me desligar longe daqui."],
  ["Não sei qual das duas me deixa dormir.", "Não sei qual das duas devo registrar."],
  ["Na minha idade.", "Com tantos anos de uso."],
  ["Aí dormi numa estalagem, e a dona", "Aí passei a noite de pé numa estalagem, e a dona"],
  ["Eles sempre me oferecem café.", "Eles sempre me oferecem café, e eu sempre aceito e seguro a caneca."],
  ["eu almocei encostado nele", "eu lubrifiquei os joelhos encostado nele"],
  ["Dormi ao relento e uma estrela", "Passei a noite parado ao relento e uma estrela"],
];
const troca = (t: string) => TROCA_FORJADO.reduce((q, [a, b]) => q.replace(a, b), t);
/** boato na voz de quem conta */
export const boatoDe = (i: number, raca: string) => (raca === "forjado" ? troca(BOATOS[i]) : BOATOS[i]);
/** história na voz de quem conta */
export function historiaDe(id: string, raca: string): Historia {
  const h = HISTORIAS.find((q) => q.id === id) ?? HISTORIAS[0];
  if (raca !== "forjado") return h;
  const f = { ...h, ...DE_FORJADO[h.id] };
  const e = (q: Escolha): Escolha => ({ ...q, fala: troca(q.fala), depois: troca(q.depois) });
  return { ...f, abre: troca(f.abre), volta: troca(f.volta), escolhas: [e(f.escolhas[0]), e(f.escolhas[1])] };
}
