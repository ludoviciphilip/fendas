import { AttrKey } from "../core/data";

export interface Shop {
  name: string;
  item: string;
  amount: number;
  price: number;
  rep?: number; // reputação mínima
}

export interface RaceDef {
  id: string;
  idx: number; // variante do NPC (query.variant)
  name: string;
  plural: string;
  color: string;
  tagline: string;
  lore: string;
  attrs: Partial<Record<AttrKey, number>>;
  traits: [string, string][];
  ability: string;
  /** v0.11: 2ª habilidade racial (skills_v2.md §5) — mesmo item Emblema, mesmo handSet; opcional até cada raça ganhar a sua. */
  ability2?: string;
  home: string;
  speech: string; // jeito de falar (para o Diário)
  names: string[];
  roles: string[];
  greet: [string[], string[], string[]]; // reputação baixa / média / alta
  talk: string[];
  shop: Shop[];
}

export const RACES: RaceDef[] = [
  {
    id: "herdeiro",
    idx: 0,
    name: "Herdeiro do Chão",
    plural: "Herdeiros do Chão",
    color: "§6",
    tagline: "Humanos do Overworld. Teimosia, ferramentas e um ao outro.",
    lore: "Os únicos que nunca cruzaram uma Fenda, até agora. Construíram cidades, esqueceram as lendas e chamam todos os outros povos de \"os de fora\". Não têm magia no sangue; têm teimosia.",
    attrs: { vig: 1, fol: 1 },
    traits: [
      ["Versáteis", "Você ganha 1 ponto de atributo extra a cada 5 níveis."],
      ["Teimosos", "Cair nas Fendas tira só 10% da experiência do nível."],
    ],
    ability: "segundo_folego",
    home: "Caravanas pelo Overworld",
    speech: "Direta, desconfiada, humor seco.",
    names: ["Tomé", "Rosa", "Bento", "Clara", "Joaquim", "Inês", "Martim", "Benedita", "Aurélio", "Leonor"],
    roles: ["caravaneira", "mascate", "cartógrafo", "caçadora", "ferreiro ambulante", "cozinheiro de estrada"],
    greet: [
      ["Hm. Mais um aventureiro. Só não mexe na carroça.", "Se veio pedir fiado, a resposta é não."],
      ["Ah, você de novo. Senta, tem café.", "Ouvi falar de você na estrada. Coisa boa, até."],
      ["Olha só quem chegou! Guardei o melhor pra você.", "Se todo mundo fosse como você, eu largava a estrada."],
    ],
    talk: [
      "Ilhas voando no céu. Meu avô dizia que isso era conversa de bêbado. Meu avô estava certo, só que errado.",
      "Os de fora acham a gente simples. Simples é quem sobrevive sem asa, sem sombra, sem magia.",
      "Sabe o que mata mais aventureiro que dragão? Fome. Leva pão.",
      "Vi um elfo cinza ontem. Olhou pra mim como quem olha pra um quadro velho.",
      "As caravanas se ajudam. Se achar uma carroça tombada, avisa.",
    ],
    shop: [
      { name: "6 Pães", item: "minecraft:bread", amount: 6, price: 2 },
      { name: "16 Tochas", item: "minecraft:torch", amount: 16, price: 2 },
      { name: "4 Lingotes de Ferro", item: "minecraft:iron_ingot", amount: 4, price: 6 },
      { name: "Fragmento de Fenda", item: "fendas:fragmento_fenda", amount: 1, price: 13 },
      { name: "Sela", item: "minecraft:saddle", amount: 1, price: 12, rep: 25 },
      { name: "Maçã Dourada", item: "minecraft:golden_apple", amount: 1, price: 9, rep: 50 },
      { name: "Capa de Caravaneiro §8(Honrado)", item: "minecraft:leather_horse_armor", amount: 1, price: 30, rep: 70 },
    ],
  },
  {
    id: "shadar",
    idx: 1,
    name: "Shadar-kai",
    plural: "Shadar-kai",
    color: "§5",
    tagline: "Elfos que a Sombra engoliu. Marcados com dor e beleza.",
    lore: "Entraram numa Fenda para a Sombra há mil anos, fugindo de uma guerra, e nunca saíram por inteiro. Lá, cores e emoções desbotam; para não sumir, se marcam com tatuagens de prata, correntes e cicatrizes rituais. Cada um carrega um Véu: um pedaço de sombra costurado à alma.",
    attrs: { des: 1, int: 1 },
    traits: [
      ["Visão do Véu", "Você enxerga no escuro."],
      ["Pacto Sombrio", "Sua esquiva protege por um instante a mais e deixa um rastro de sombra que causa 2 de dano."],
      ["Desbotar", "Sob o sol do Overworld, você causa 5% menos dano."],
    ],
    ability: "passo_veu",
    home: "Enclave do Véu",
    speech: "Pausada, poética, fatalista.",
    names: ["Vaelith", "Sereth", "Nyxara", "Kaelan", "Ithrae", "Moriel", "Zyrrin", "Thessaly", "Auren", "Valdris"],
    roles: ["tecelã de véus", "guardião do enclave", "tatuadora de prata", "caçador de ecos", "cantora do crepúsculo"],
    greet: [
      ["Você ainda tem cores demais. Isso passa.", "Fale baixo. A sombra escuta."],
      ["Andarilho. Sua presença desbota menos que a dos outros.", "Voltou. Interessante."],
      ["Para você, abro o Véu. Pouco. Mas abro.", "Há mil anos não digo isto: bem-vindo."],
    ],
    talk: [
      "Tudo desbota, andarilho. Até a tempestade. Só a dor fica nítida — por isso a guardamos na pele.",
      "Não confie em quem promete para sempre. Para sempre é o lugar de onde viemos.",
      "A prata nas nossas peles não é enfeite. É âncora. Sem ela, a Sombra nos leva de volta.",
      "Zéfira lembra-me de nós: presa por quem tinha medo dela.",
      "Os humanos riem alto. Às vezes, à noite, tento lembrar como se faz.",
    ],
    shop: [
      { name: "Pérola do Fim", item: "minecraft:ender_pearl", amount: 1, price: 4 },
      { name: "4 Fragmentos de Ametista", item: "minecraft:amethyst_shard", amount: 4, price: 3 },
      { name: "8 Pedras-negras Polidas", item: "minecraft:polished_blackstone", amount: 8, price: 2 },
      { name: "Lanterna de Alma ×4", item: "minecraft:soul_lantern", amount: 4, price: 4, rep: 25 },
      { name: "Fragmento de Eco", item: "minecraft:echo_shard", amount: 1, price: 18, rep: 50 },
      { name: "Fragmentos de Eco ×2 §8(Honrado)", item: "minecraft:echo_shard", amount: 2, price: 32, rep: 70 },
    ],
  },
  {
    id: "mudapele",
    idx: 2,
    name: "Mudapele",
    plural: "Mudapeles",
    color: "§2",
    tagline: "Metamorfos da Selva-Que-Muda. Nunca a mesma forma duas vezes.",
    lore: "Nascidos na Selva-Que-Muda, onde nada tem forma fixa por mais de uma estação. Todo Mudapele tem uma pele-mãe — o animal que o sonhou — e passa a vida tentando não perder a forma de gente. Vivem em bandos e acham os outros povos \"duros demais\".",
    attrs: { for: 1, fol: 1 },
    traits: [
      ["Instinto", "Com menos de 30% de vida, você corre mais e sua stamina volta 30% mais rápido."],
      ["Faro", "Você sente os Nomeados: a até 32 blocos, eles ficam marcados."],
    ],
    ability: "forma_bestial",
    home: "Bosque Mutante",
    speech: "Rápida, sensorial, cheia de cheiros.",
    names: ["Rauk", "Ysha", "Garrafunda", "Tsuli", "Mohr", "Kiva", "Brann-de-Lua", "Ossa", "Fen", "Uurak"],
    roles: ["farejadora", "contador de histórias", "caçadora do bando", "xamã de ossos", "rastreador"],
    greet: [
      ["*fareja* Ferro e medo. Você cheira a cidade.", "Pare. Deixa eu sentir seu cheiro primeiro."],
      ["Ahh, o cheiro conhecido! Venha, venha.", "O bando lembra de você. Bom cheiro."],
      ["Irmão-de-bando! Corre com a gente esta noite?", "Pra você, até a pele-mãe abre os olhos."],
    ],
    talk: [
      "Vocês ficam presos numa forma só a vida toda? Que coisa triste.",
      "Minha pele-mãe é uma raposa. Às vezes acordo com vontade de cavar. Normal.",
      "Os Nomeados têm cheiro de raiva velha. Dá pra sentir de longe.",
      "No Bosque, as árvores mudam de lugar quando ninguém olha. Aqui elas são… teimosas.",
      "Uma história não se conta, se dança. Mas você não ia aguentar a dança.",
    ],
    shop: [
      { name: "6 Bifes Assados", item: "minecraft:cooked_beef", amount: 6, price: 3 },
      { name: "8 Couros", item: "minecraft:leather", amount: 8, price: 3 },
      { name: "12 Ossos", item: "minecraft:bone", amount: 12, price: 2 },
      { name: "Pé de Coelho", item: "minecraft:rabbit_foot", amount: 1, price: 5, rep: 25 },
      { name: "Armadura de Lobo", item: "minecraft:wolf_armor", amount: 1, price: 16, rep: 50 },
      { name: "Garra Ritual da Pele-Mãe §8(Honrado)", item: "minecraft:bone_block", amount: 2, price: 22, rep: 70 },
    ],
  },
  {
    id: "feerico",
    idx: 3,
    name: "Feérico",
    plural: "Feéricos da Corte do Orvalho",
    color: "§d",
    tagline: "Fadas que vivem enquanto alguém lembrar seus nomes.",
    lore: "Vêm da Corte do Orvalho, onde o tempo é feito de promessas. Um feérico vive enquanto houver alguém que lembre o seu nome — por isso colecionam favores, histórias e dívidas. Ferro frio queima a pele deles. Nunca mentem; só escolhem muito bem as verdades.",
    attrs: { men: 1, fe: 1 },
    traits: [
      ["Asas de Orvalho", "Agache no ar para planar. Quedas ferem pela metade."],
      ["Glamour", "Cada golpe inimigo tem 8% de chance de errar você."],
      ["Ferro Frio", "Com uma arma de ferro na mão, você causa 15% menos dano."],
    ],
    ability: "encanto_feerico",
    ability2: "laco_espinhos",
    home: "Corte do Orvalho",
    speech: "Musical, enigmática, sempre falando de trocas.",
    names: ["Pervinca", "Orvalhina", "Lumbrel", "Cardo", "Sálvia-que-Ri", "Fiandeira", "Tremoço", "Brisélia", "Musgoso", "Nenúfar"],
    roles: ["guardiã de promessas", "colhedor de orvalho", "contadora de dívidas", "bardo da Corte", "jardineira de cogumelos"],
    greet: [
      ["Um nome novo! Diga-o devagar, quero guardá-lo.", "Cuidado com o ferro, querido. E com o que promete."],
      ["Você voltou — e eu me lembro de você. Isso nos torna próximos.", "Tem favor para trocar hoje?"],
      ["Seu nome está escrito no meu orvalho. Que honra mútua!", "Para você, uma verdade inteira. Raro, raro."],
    ],
    talk: [
      "Um favor por um favor. Justo, não é? Sempre é, até você descobrir o preço.",
      "Se esquecerem meu nome, eu viro névoa. Então, por favor: Pervinca. Repita.",
      "Ferro frio é a única coisa honesta neste mundo. Dói exatamente o quanto promete.",
      "Os Shadar-kai são lindos e tristes. Como orvalho às três da manhã.",
      "Nunca aceite comida da Corte sem perguntar quanto ela custa em lembranças.",
    ],
    shop: [
      { name: "8 Bagas Brilhantes", item: "minecraft:glow_berries", amount: 8, price: 3 },
      { name: "3 Garrafas de Mel", item: "minecraft:honey_bottle", amount: 3, price: 3 },
      { name: "4 Cenouras Douradas", item: "minecraft:golden_carrot", amount: 4, price: 5 },
      { name: "8 Frascos de Experiência", item: "minecraft:experience_bottle", amount: 8, price: 8, rep: 25 },
      { name: "Totem da Imortalidade", item: "minecraft:totem_of_undying", amount: 1, price: 40, rep: 50 },
      { name: "Fio de Orvalhim §8(Honrado)", item: "minecraft:string", amount: 1, price: 20, rep: 70 },
    ],
  },
  {
    id: "ventano",
    idx: 4,
    name: "Ventano",
    plural: "Ventanos",
    color: "§b",
    tagline: "Aeromantes do Arquipélago. Netos de quem acorrentou a tempestade.",
    lore: "Descendentes da civilização que prendeu a tempestade e construiu o Santuário. Quando Zéfira despertou, entenderam que seus avós não a derrotaram: a acorrentaram — e ela tinha motivos. Carregam culpa e penas nos cabelos.",
    attrs: { des: 1, men: 1 },
    traits: [
      ["Pés de Vento", "Você sempre pula mais alto e não se fere ao cair no Arquipélago."],
      ["Herdeiros da Corrente", "Zéfira e os Brisantes causam 15% menos dano em você."],
    ],
    ability: "lufada",
    home: "Santuário dos Ventos",
    speech: "Calma, ritualística; fala do vento como pessoa.",
    names: ["Aerin", "Soraya", "Tavi", "Nimbo", "Isaura", "Ventura", "Ciro", "Halina", "Zaqueu", "Oráculo Ventana"],
    roles: ["guardiã do Santuário", "leitor de correntes", "tecelã de penas", "sineiro", "piloto de rajadas"],
    greet: [
      ["O vento trouxe você. Ainda não sei se é boa notícia.", "Respire fundo. Aqui, o ar tem memória."],
      ["As correntes falam bem de você, andarilho.", "Seja bem-vindo de volta ao Santuário."],
      ["O vento canta seu nome. Isso não acontece com qualquer um.", "Você é da corrente agora. Família de ar."],
    ],
    talk: [
      "O vento lembra de tudo. Até do que fizemos com ela.",
      "Nossos avós chamaram de vitória. Eram correntes. Zéfira gritou por cem anos dentro do Trono.",
      "Os Forjados eram nossos guardas. Agora têm almas — e perguntas. Merecem respostas.",
      "Cada pena no cabelo é um nome de quem caiu no vazio. Eu tenho onze.",
      "Se um dia derrotarem Zéfira, perguntem a ela o que queria. Ninguém nunca perguntou.",
    ],
    shop: [
      { name: "12 Penas", item: "minecraft:feather", amount: 12, price: 2 },
      { name: "Cristal de Brisa", item: "fendas:cristal_brisa", amount: 1, price: 5 },
      { name: "4 Cargas de Vento", item: "minecraft:wind_charge", amount: 4, price: 4 },
      { name: "Chave de Expedição Nv 2", item: "chave:2", amount: 1, price: 12, rep: 25 },
      { name: "Selo do Vento", item: "fendas:selo_vento", amount: 1, price: 40, rep: 50 },
      { name: "Cristais de Brisa ×3 §8(Honrado)", item: "fendas:cristal_brisa", amount: 3, price: 28, rep: 70 },
    ],
  },
  {
    id: "forjado",
    idx: 5,
    name: "Forjado",
    plural: "Forjados",
    color: "§3",
    tagline: "Construtos de pedra e cobre que ganharam alma por acidente.",
    lore: "Corpos de pedra, cobre e cristal construídos pelos Ventanos para guardar a prisão de Zéfira. Quando ela acordou, o vento entrou neles também: cada Forjado tem um Coração de Brisa no peito e, com ele, uma alma que ninguém planejou. Ainda estão descobrindo o que é querer coisas.",
    attrs: { vig: 2, for: 1, des: -1 },
    traits: [
      ["Corpo de Pedra", "Você recebe 10% menos dano, mas tem 10 de stamina máxima a menos."],
      ["Ressonância", "Você regenera vida devagar sobre cobre, ferro ou pedra lapidada."],
    ],
    ability: "nucleo",
    home: "Forja Desperta (Mina Flutuante)",
    speech: "Literal, curiosa, solene.",
    names: ["Unidade Brosk", "Cobre-7", "Martelo", "Pedrina", "Guarda Orvan", "Ressoa", "Bigorna", "Vigília", "Crisol", "Tálus"],
    roles: ["ferreiro de cobre", "guarda desperto", "estudante de sentimentos", "minerador ressonante", "arquivista de runas"],
    greet: [
      ["Saudação. Classificação de você: desconhecida.", "Pergunta: você veio consertar ou quebrar?"],
      ["Reconhecimento: amigo provável. Núcleo aquecido 2%.", "Você retornou. Registro: isto é agradável."],
      ["Registro: você é 'amigo'. Definição atualizada.", "Núcleo aquecido. Hipótese: isto é felicidade."],
    ],
    talk: [
      "Pergunta: o que é 'saudade'? Resposta pendente. Suspeito que é o que sinto pela forja quando saio.",
      "Fomos feitos para guardar uma prisão. A prisão abriu. Propósito: indefinido. Isto é liberdade?",
      "Os Ventanos nos fizeram. Não sei se devo raiva ou gratidão. Calculando há 40 anos.",
      "Cobre fica verde com o tempo. Nós também. Chamamos de 'envelhecer com dignidade'.",
      "Observação: humanos dormem um terço da vida. Ineficiente. Invejável.",
    ],
    shop: [
      { name: "8 Lingotes de Cobre", item: "minecraft:copper_ingot", amount: 8, price: 2 },
      { name: "6 Lingotes de Ferro", item: "minecraft:iron_ingot", amount: 6, price: 8 },
      { name: "Bloco de Carvão ×2", item: "minecraft:coal_block", amount: 2, price: 3 },
      { name: "16 Balas de Chumbo", item: "fendas:bala_chumbo", amount: 16, price: 4 },
      { name: "8 Células de Raio", item: "fendas:celula_raio", amount: 8, price: 8 },
      { name: "Pistola de Pederneira", item: "fendas:pistola", amount: 1, price: 18 },
      { name: "Mosquete", item: "fendas:mosquete", amount: 1, price: 26 },
      { name: "Bacamarte", item: "fendas:bacamarte", amount: 1, price: 26 },
      { name: "Rifle de Bobina", item: "fendas:rifle_bobina", amount: 1, price: 60, rep: 50 },
      { name: "Repetidor a Vapor", item: "fendas:repetidor", amount: 1, price: 60, rep: 50 },
      { name: "Bigorna", item: "minecraft:anvil", amount: 1, price: 14, rep: 25 },
      { name: "Fragmento de Netherite", item: "minecraft:netherite_scrap", amount: 1, price: 45, rep: 50 },
      { name: "Placa de Cobre Viva ×4 §8(Honrado)", item: "minecraft:copper_block", amount: 4, price: 24, rep: 70 },
    ],
  },
];

export const RACE_BY_ID = new Map(RACES.map((r) => [r.id, r]));
