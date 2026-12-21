// ======================= SIDE-QUESTS DAS VILAS (v0.11) =======================
// Cadeias de missões de pt-BR para as 6 vilas de raça, baseadas em docs/concept/side-quests.md.
// Cada raça tem 1 cadeia "exemplo" já registrada em world/villages.ts (vila_<raca>:chain) +
// aqui, mais 3-4 cadeias de verdade (com diálogo). RACE_CHAIN_ORDER define a ORDEM em que o
// posto de Missões de cada vila oferece as cadeias (ver handleInteract em world/villages.ts):
// sempre a primeira ainda não concluída da lista.
import { ChainDef, CHAINS } from "./chains";

function reg(def: ChainDef) {
  CHAINS.set(def.id, def);
}

// =========================================================================================
// HERDEIROS — Vau de Pedra (4 cadeias completas, com diálogo)
// =========================================================================================
reg({
  id: "herdeiro:carroca",
  title: "A Carroça Tombada",
  raceId: "herdeiro",
  dialogue: {
    start: 'Joaquim, o Postigo, no portão:\n"Ei, andarilho. Vi fumaça estranha na estrada do norte ontem à noite. Carroça de caravana, acho. Ninguém foi ver. Vai lá?"',
    end: 'Joaquim: "Um mapa... Então não eram só uns perdidos. Tem um ninho maior. Isso é trabalho pra levar um grupo, não pra ir sozinho se exibir."',
  },
  steps: [
    { type: "talk", text: "Fale com Joaquim sobre a fumaça na estrada do norte.", npcTag: "*" },
    { type: "kill", text: "Elimine 6 Bandidos Rasos perto da estrada do norte.", mobMatch: "bandido_raso", need: 6, spawn: { kind: "bandido_raso" } },
    { type: "reach_site", text: "Encontre o acampamento de bandidos (siga a direção na tela).", siteType: "acampamento_bandidos", siteRadius: 20 },
  ],
  rewardXp: 140,
  rewardItems: [["fendas:pena_celeste", 40]],
  rewardRep: { race: "herdeiro", amount: 15 },
});

reg({
  id: "herdeiro:fome",
  title: "Fome Não Espera",
  raceId: "herdeiro",
  dialogue: {
    start: 'Rosa, a Padeira: "O moinho não tá moendo direito, o grão tá empedrando. Se não resolver isso, a vila come pão duro o inverno inteiro. E pão duro deixa todo mundo mal-humorado, inclusive eu."',
    end: 'Rosa, satisfeita: "Moendo que é uma beleza! Toma, provador oficial. Se passar mal, finge que gostou."',
  },
  steps: [
    { type: "collect", text: "Traga 10 Trigos para o conserto da engrenagem do moinho.", item: "minecraft:wheat", need: 10 },
    { type: "collect", text: "Traga 4 Lingotes de Ferro para a engrenagem nova.", item: "minecraft:iron_ingot", need: 4 },
    { type: "talk", text: "Leve a Engrenagem Nova até o Bento e entregue no topo do Moinho.", npcTag: "*" },
  ],
  rewardXp: 90,
  rewardItems: [["minecraft:golden_apple", 1]],
  rewardRep: { race: "herdeiro", amount: 10 },
});

reg({
  id: "herdeiro:elfo",
  title: "O Elfo que Olhou Demais",
  raceId: "herdeiro",
  dialogue: {
    start: 'Joaquim: "Um Shadar-kai passou pela vila ontem. Não comprou nada, não falou nada, só olhou pra forja um tempão e foi embora. Isso me incomoda mais do que devia."',
    end: 'Joaquim: "Tá certo. Talvez nem todo olhar estranho seja ameaça. Mas fico de olho mesmo assim."',
  },
  steps: [
    { type: "talk", text: "Siga os rastros do Shadar-kai até onde ele parou.", npcTag: "*" },
    { type: "kill", text: "Afaste os lobos-sombra que seguiram o rastro até a vila (3).", mobMatch: "alcateia_sombra", need: 3, spawn: { kind: "alcateia_sombra" } },
    { type: "talk", text: "Volte e conte a Joaquim o que encontrou.", npcTag: "*" },
  ],
  rewardXp: 110,
  rewardItems: [["fendas:pena_celeste", 30]],
  rewardRep: [
    { race: "herdeiro", amount: 10 },
    { race: "shadar", amount: 5 },
  ],
});

reg({
  id: "herdeiro:folego",
  title: "Segundo Fôlego",
  raceId: "herdeiro",
  dialogue: {
    start: 'Capitã Aurélio: "Testando sua resistência, forasteiro. Topa um desafio de verdade, sem magia, só fôlego?"',
    end: 'Capitã Aurélio: "Teimoso que só. Gostei. Isso aqui é meu, mas acho que serve mais pra você."',
  },
  steps: [{ type: "kill", text: "Sobreviva 3 ondas: elimine 9 Bandidos Rasos na arena de treino.", mobMatch: "bandido_raso", need: 9, spawn: { kind: "bandido_raso" } }],
  rewardXp: 150,
  rewardItems: [
    ["minecraft:leather_horse_armor", 1],
    ["fendas:pena_celeste", 50],
  ],
  rewardRep: { race: "herdeiro", amount: 20 },
});

// =========================================================================================
// FEÉRICOS — Clareira do Orvalho Eterno (4 cadeias completas, com diálogo)
// =========================================================================================
reg({
  id: "feerico:favor",
  title: "Um Favor por um Favor",
  raceId: "feerico",
  dialogue: {
    start: 'Pervinca: "Ora, ora. Um nome novo na Clareira! Vou te fazer um favor — e você vai me fazer um, depois. É justo, não é? Sempre é, até você descobrir o preço."',
    end: 'Pervinca, ao fim: "Interessante. Você escolheu bem a verdade. Isso te faz... memorável."',
  },
  steps: [
    { type: "collect", text: "Traga 8 Bagas Brilhantes para o chá de boas-vindas da Corte.", item: "minecraft:glow_berries", need: 8 },
    { type: "talk", text: "Alguém andou roubando orvalho dos cogumelos à noite. Descubra quem.", npcTag: "*" },
    { type: "kill", text: "Afaste a fera da sombra que roubava o orvalho.", mobMatch: "alcateia_sombra", need: 1, spawn: { kind: "alcateia_sombra" } },
  ],
  rewardXp: 120,
  rewardItems: [["fendas:pena_celeste", 35]],
  rewardRep: [
    { race: "feerico", amount: 15 },
    { race: "mudapele", amount: 5 },
  ],
});

reg({
  id: "feerico:nome",
  title: "O Nome Esquecido",
  raceId: "feerico",
  dialogue: {
    start: 'Fiandeira: "Há um fio no meu fuso que não tem cor. Pertencia a um Feérico cujo nome ninguém mais lembra. Ele está prestes a virar névoa. Você se importaria... de aprender o nome dele de volta?"',
    end: 'Fiandeira, tecendo o fio de volta ao tear: "Orvalhim. Eu disse seu nome. Você existe de novo, ainda que só na minha memória. É pouco. Mas é alguma coisa."',
  },
  steps: [
    { type: "talk", text: "Procure runas antigas na borda da Clareira que guardam o nome perdido.", npcTag: "*" },
    { type: "collect", text: "Decifre os símbolos: traga 1 Pergaminho como prova do estudo.", item: "fendas:pergaminho", need: 1 },
    { type: "talk", text: "Volte à Fiandeira com o nome decifrado: Orvalhim.", npcTag: "*" },
  ],
  rewardXp: 130,
  rewardItems: [["minecraft:string", 1]],
  rewardRep: { race: "feerico", amount: 20 },
});

reg({
  id: "feerico:ferro",
  title: "Ferro Frio",
  raceId: "feerico",
  dialogue: {
    start: 'Tremoço, o Guarda: "Um bando de bandidos acampou perto demais da Clareira. Eles usam ferro. Nós... não podemos chegar perto sem sofrer. Precisamos de alguém que não se importe com ferro frio."',
    end: 'Tremoço: "Você não hesitou com o ferro deles. Isso... diz algo sobre você. Bom, eu acho."',
  },
  steps: [
    { type: "kill", text: "Afaste os Bandidos Rasos acampados na borda da floresta (4).", mobMatch: "bandido_raso", need: 4, spawn: { kind: "bandido_raso" } },
    { type: "talk", text: "Acompanhe Tremoço até o acampamento abandonado.", npcTag: "*" },
  ],
  rewardXp: 110,
  rewardItems: [["minecraft:moss_block", 4]],
  rewardRep: { race: "feerico", amount: 15 },
});

reg({
  id: "feerico:divida",
  title: "A Dívida da Corte",
  raceId: "feerico",
  dialogue: {
    start: 'Pervinca (requer reputação 50+): "Chegou a hora de uma verdade cara. A Corte deve um favor a um Ventano de muito tempo atrás — um Selo do Vento emprestado que nunca foi devolvido. Leve isso a ele. Diga que a dívida está paga."',
    end: '"Uma dívida da Corte do Orvalho, paga depois de gerações. Isso é... raro. Avise a Pervinca que o vento lembra dela com carinho."',
  },
  steps: [
    { type: "collect", text: "Consiga 1 Selo do Vento (os Nomeados do Arquipélago carregam) e mostre no posto de Missões.", item: "fendas:selo_vento", need: 1 },
    { type: "talk", text: "Diga a um Ventano que a dívida está paga (Diário → Povos mostra as vilas mais próximas).", npcTag: "*", npcRace: "ventano" },
  ],
  rewardXp: 160,
  rewardItems: [["minecraft:totem_of_undying", 1]],
  rewardRep: [
    { race: "feerico", amount: 25 },
    { race: "ventano", amount: 10 },
  ],
});

// =========================================================================================
// SHADAR-KAI — Enclave das Torres Baixas (3 cadeias, expandidas do outline)
// =========================================================================================
reg({
  id: "shadar:veu",
  title: "O Véu Rasgado",
  raceId: "shadar",
  dialogue: {
    start: 'Ithrae, Caçador de Ecos: "Meu Véu foi roubado por um Cultista que rondava o enclave. Sem ele, começo a desbotar de verdade. Encontre-o antes que a Sombra decida que já esperou demais."',
    end: 'Ithrae: "Trouxe de volta o que era meu. A Sombra vai ter que esperar mais um pouco. Obrigado — sinceramente, o que é raro em nós."',
  },
  steps: [
    { type: "talk", text: "Converse com Ithrae sobre o Véu roubado.", npcTag: "*" },
    { type: "kill", text: "Encontre e elimine o Cultista que levou o Véu (e os que o acompanham).", mobMatch: "cultista_iniciado", need: 3, spawn: { kind: "cultista_iniciado" } },
    { type: "talk", text: "Devolva o Véu a Ithrae.", npcTag: "*" },
  ],
  rewardXp: 130,
  rewardItems: [["minecraft:amethyst_shard", 4]],
  rewardRep: { race: "shadar", amount: 15 },
});

reg({
  id: "shadar:tatuagem",
  title: "Tatuagem de Prata",
  raceId: "shadar",
  dialogue: {
    start: 'A tatuadora de prata: "Um Shadar-kai mais velho precisa renovar uma âncora de memória. Sem fragmentos de ametista frescos, a tatuagem desbota — e com ela, a lembrança de quem ele foi."',
    end: 'A tatuadora: "Pronto. A memória dele fica um pouco mais nítida, mais um tempo. É tudo que conseguimos aqui: tempo emprestado."',
  },
  steps: [{ type: "collect", text: "Reúna 6 Fragmentos de Ametista para renovar a âncora de memória.", item: "minecraft:amethyst_shard", need: 6 }],
  rewardXp: 90,
  rewardItems: [["minecraft:soul_lantern", 2]],
  rewardRep: { race: "shadar", amount: 10 },
});

reg({
  id: "shadar:nome_cruzado",
  title: "O Nome Que Não Pode Esquecer",
  raceId: "shadar",
  dialogue: {
    start: 'Moriel, Arauto de Dívidas: "Os Feéricos têm um costume estranho: tecem o nome de quem está sendo esquecido de volta a um fio. Nós, Shadar-kai, esquecemos por dentro — eles esquecem por fora. Talvez aprendamos algo um com o outro. Leve isto à Fiandeira da Clareira."',
    end: 'Moriel, ao ouvir a resposta: "Interessante. Eles lembram tecendo. Nós lembramos doendo. Nenhum dos dois é melhor. Só diferente."',
  },
  steps: [
    { type: "talk", text: "Converse com Moriel sobre o costume Feérico de lembrar nomes.", npcTag: "*" },
    { type: "talk", text: "Leve a pergunta de Moriel a um Feérico (Diário → Povos mostra as vilas mais próximas).", npcTag: "*", npcRace: "feerico" },
  ],
  rewardXp: 100,
  rewardItems: [["fendas:pena_celeste", 25]],
  rewardRep: [
    { race: "shadar", amount: 10 },
    { race: "feerico", amount: 10 },
  ],
});

// =========================================================================================
// MUDAPELE — Acampamento da Pele-Mãe (3 cadeias, expandidas do outline)
// =========================================================================================
reg({
  id: "mudapele:faro",
  title: "Faro de Sangue Velho",
  raceId: "mudapele",
  dialogue: {
    start: 'Kiva, Xamã de Ossos: "*fareja* Um Nomeado cheira a raiva antiga, dessas que não passam. O bando quer ele abatido antes que ataque os filhotes. Você tem estômago pra isso?"',
    end: 'Kiva: "O cheiro sumiu. O bando dorme tranquilo esta noite. Isso vale mais que qualquer moeda, forasteiro."',
  },
  // mudapele:faro v0.11.1: Nomeados de verdade só existem no Arquipélago — este passo spawna um
  // alvo exclusivo do jogador no Overworld (perto de onde aceitou a missão) em vez de depender de
  // encontrar um Nomeado "de verdade" que nunca vai aparecer ali.
  steps: [{ type: "kill", text: "Encontre e elimine o Nomeado que ronda o acampamento.", need: 1, spawn: { kind: "andarilho", name: "§6Faro de Sangue Velho§r, o Nomeado", elite: true } }],
  rewardXp: 140,
  rewardItems: [["minecraft:rabbit_foot", 1]],
  rewardRep: { race: "mudapele", amount: 15 },
});

reg({
  id: "mudapele:curtume",
  title: "Curtume Justo",
  raceId: "mudapele",
  dialogue: {
    start: 'Rauk, Farejador-Chefe: "O curtume precisa de mais couro. Podemos caçar mais na selva, ou negociar peles com os Herdeiros do Chão. Caçar é rápido. Negociar é... mais nosso jeito, ultimamente."',
    end: 'Rauk: "Boa escolha, seja qual foi. O bando sente o cheiro da sua decisão — e gosta dele."',
  },
  steps: [
    { type: "talk", text: "Escolha: caçar mais couro ou negociar com os Herdeiros (fale com Rauk).", npcTag: "*" },
    { type: "collect", text: "Traga 8 Couros para o curtume do bando.", item: "minecraft:leather", need: 8 },
  ],
  rewardXp: 100,
  rewardItems: [["minecraft:cooked_beef", 8]],
  rewardRep: [
    { race: "mudapele", amount: 10 },
    { race: "herdeiro", amount: 5 },
  ],
});

reg({
  id: "mudapele:pele",
  title: "A Pele que Não Volta",
  raceId: "mudapele",
  dialogue: {
    start: 'Garrafunda, Contadora de Histórias: "Um dos nossos ficou preso na Forma Bestial tempo demais. Ele esqueceu como voltar a ser gente. Precisamos de alguém de fora para trazê-lo de volta — nós, de dentro, não conseguimos ver o problema."',
    end: 'Garrafunda: "Ele lembrou. Devagar, mas lembrou. Obrigada por enxergar o que a gente, por dentro, não conseguia."',
  },
  steps: [
    { type: "talk", text: "Converse com Garrafunda sobre o Mudapele preso na Forma Bestial.", npcTag: "*" },
    { type: "kill", text: "Afaste os predadores que rondam o Mudapele perdido na floresta (2 Ursos-de-Musgo).", mobMatch: "urso_musgo", need: 2, spawn: { kind: "urso_musgo" } },
    { type: "talk", text: "Ajude-o a lembrar como voltar a ser gente.", npcTag: "*" },
  ],
  rewardXp: 150,
  rewardItems: [["minecraft:bone_block", 2]],
  rewardRep: { race: "mudapele", amount: 20 },
});

// =========================================================================================
// VENTANO — Postos do Alto Vento (3 cadeias, expandidas do outline)
// =========================================================================================
reg({
  id: "ventano:pena",
  title: "Pena Número Doze",
  raceId: "ventano",
  dialogue: {
    start: 'Isaura, Vigia do Alto: "Alguém caiu no vazio recentemente perto dos postos. Preciso saber o nome, para adicionar mais uma pena de luto ao meu cabelo. Já são onze. Essa seria a décima segunda."',
    end: 'Isaura, prendendo a pena nova no cabelo: "Décima segunda. O vento vai lembrar dele agora, nem que seja só através de mim."',
  },
  steps: [
    { type: "talk", text: "Converse com Isaura sobre quem caiu no vazio recentemente.", npcTag: "*" },
    { type: "collect", text: "Traga 4 Penas para a trança de luto de Isaura.", item: "minecraft:feather", need: 4 },
  ],
  rewardXp: 90,
  rewardItems: [["fendas:cristal_brisa", 1]],
  rewardRep: { race: "ventano", amount: 10 },
});

reg({
  id: "ventano:corrente",
  title: "Reparo de Corrente",
  raceId: "ventano",
  dialogue: {
    start: 'Aerin, Leitor de Correntes: "Uma ponte suspensa foi danificada por Brisantes selvagens. Sem ela, dois postos ficam isolados até a próxima tempestade passar — e não vai passar tão cedo."',
    end: 'Aerin: "Pronta. A corrente aguenta mais uma geração de passos. Obrigado por não ter medo de altura."',
  },
  steps: [
    { type: "kill", text: "Afaste os Brisantes selvagens que danificaram a ponte (3).", mobMatch: "brisante", need: 3, spawn: { kind: "brisante" } },
    { type: "collect", text: "Traga 6 Lingotes de Cobre para o reparo da corrente.", item: "minecraft:copper_ingot", need: 6 },
  ],
  rewardXp: 110,
  rewardItems: [["minecraft:wind_charge", 4]],
  rewardRep: { race: "ventano", amount: 15 },
});

reg({
  id: "ventano:culpa",
  title: "Culpa Compartilhada",
  raceId: "ventano",
  dialogue: {
    start: 'Ciro, Piloto de Rajadas: "Preciso te mostrar uma coisa que a maioria dos Ventanos prefere não discutir: ainda há quem defenda manter Zéfira presa \'para sempre, por segurança\'. Eu não sei mais se concordo. Converse com eles."',
    end: 'Ciro: "Você ouviu os dois lados e não escolheu fácil. Isso é mais do que a maioria de nós faz. Obrigado por não fugir da pergunta difícil."',
  },
  steps: [
    { type: "talk", text: "Converse com Ciro sobre a culpa dos Ventanos em relação a Zéfira.", npcTag: "*" },
    { type: "talk", text: "Confronte o guarda que defende manter Zéfira presa para sempre.", npcTag: "*" },
    { type: "talk", text: "Volte a Ciro com o que decidiu pensar sobre o assunto.", npcTag: "*" },
  ],
  rewardXp: 160,
  rewardItems: [["fendas:cristal_brisa", 3]],
  rewardRep: { race: "ventano", amount: 20 },
});

// =========================================================================================
// FORJADO — Oficina de Cobre Viva (3 cadeias, expandidas do outline)
// =========================================================================================
reg({
  id: "forjado:pergunta",
  title: "Pergunta Sem Resposta",
  raceId: "forjado",
  dialogue: {
    start: 'Um Forjado jovem: "Pergunta: o que é \'vergonha\'? Observei um jogador corar e desviar o olhar depois de errar um golpe em público. Resposta pendente. Poderia... demonstrar a emoção de novo, de perto?"',
    end: 'O Forjado jovem: "Registro atualizado: vergonha é calor no rosto mais vontade de desaparecer. Obrigado pela demonstração. Isto expande meu vocabulário de sentir."',
  },
  steps: [{ type: "talk", text: "Converse com o Forjado jovem sobre a emoção que ele está tentando entender.", npcTag: "*" }],
  rewardXp: 70,
  rewardItems: [["minecraft:copper_ingot", 6]],
  rewardRep: { race: "forjado", amount: 10 },
});

reg({
  id: "forjado:musgo",
  title: "Musgo na Junta",
  raceId: "forjado",
  dialogue: {
    start: 'Um Forjado veterano: "Minha placa do ombro está tão oxidada que perco 12% de mobilidade ao erguer o braço. Preciso de cobre puro, não desse já oxidado. Os túneis próximos devem ter mais."',
    end: 'O Forjado veterano: "Mobilidade restaurada: 100%. Classificação da sua ajuda: generosa. Obrigado, de verdade — aprendi essa palavra há pouco tempo."',
  },
  steps: [{ type: "collect", text: "Traga 8 Lingotes de Cobre puro para substituir a placa oxidada.", item: "minecraft:copper_ingot", need: 8 }],
  rewardXp: 90,
  rewardItems: [["minecraft:coal_block", 2]],
  rewardRep: { race: "forjado", amount: 10 },
});

reg({
  id: "forjado:construtor",
  title: "O Construtor Original",
  raceId: "forjado",
  dialogue: {
    start: 'Uma Forjada arquivista de runas: "Há um rastro de quem nos fabricou, gravado em runas antigas perto da Oficina. Os Ventanos dizem que não sabem mais quem foi. Acho que sabem. Acho que têm medo da resposta."',
    end: 'A arquivista: "O rastro aponta para cima — para o Santuário dos Ventos, não para baixo, como eu temia. Isso muda a pergunta que faço aos nossos criadores."',
  },
  steps: [
    { type: "talk", text: "Converse com a arquivista de runas sobre o rastro do Construtor Original.", npcTag: "*" },
    { type: "kill", text: "Afaste os autômatos corrompidos que guardam o rastro (3).", mobMatch: "escavador_automato", need: 3, spawn: { kind: "escavador_automato" } },
    { type: "talk", text: "Volte com o que descobriu sobre os Ventanos.", npcTag: "*" },
  ],
  rewardXp: 170,
  rewardItems: [["minecraft:netherite_scrap", 1]],
  rewardRep: [
    { race: "forjado", amount: 20 },
    { race: "ventano", amount: 5 },
  ],
});

// =========================================================================================
// ORDEM DE OFERTA por vila (ver handleInteract em world/villages.ts): sempre a primeira
// cadeia da lista que o jogador ainda não concluiu (a "vila_<raca>:chain" de villages.ts
// continua sendo a primeira, mantendo compatibilidade com o que já existia).
// =========================================================================================
export const RACE_CHAIN_ORDER: Record<string, string[]> = {
  herdeiro: ["vila_herdeiro:chain", "herdeiro:carroca", "herdeiro:fome", "herdeiro:elfo", "herdeiro:folego"],
  feerico: ["vila_feerico:chain", "feerico:favor", "feerico:nome", "feerico:ferro", "feerico:divida"],
  shadar: ["vila_shadar:chain", "shadar:veu", "shadar:tatuagem", "shadar:nome_cruzado"],
  mudapele: ["vila_mudapele:chain", "mudapele:faro", "mudapele:curtume", "mudapele:pele"],
  ventano: ["vila_ventano:chain", "ventano:pena", "ventano:corrente", "ventano:culpa"],
  forjado: ["vila_forjado:chain", "forjado:pergunta", "forjado:musgo", "forjado:construtor"],
};
