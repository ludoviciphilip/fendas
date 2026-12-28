/** Quem ensina receita de caldeirão: um favor curto para cada um, nos moldes das cadeias (quests/chains.ts). Sem requisito nenhum. */
import { Player, Vector3 } from "@minecraft/server";
import { conhece, ensina, nomePreparo } from "../magia/caldeirao";
import { countItem } from "../ui/menu";
import { CHAINS, ChainStep, chainState, registerChain, startChain, tryCollectTurnIn } from "./chains";

export type Mestre = "torta" | "toco" | "palafita" | "alquimista" | "circulo_druida";
export interface Favor {
  id: string;
  preparo: string;
  titulo: string;
  lugar: string;
  passo: ChainStep;
  botao: string;
  pedido: string;
  aceitar: string;
  combinado: string;
  andando: string;
  ensino: string;
}
export const FAVORES: Record<Mestre, Favor> = {
  torta: {
    id: "receita_zulmira",
    preparo: "fendas:bruxa_mentira",
    titulo: "Tinta para o corvo",
    lugar: "à Casa Torta",
    passo: { type: "collect", text: "Leve quatro bolsas de tinta a Zulmira, na Casa Torta.", item: "minecraft:ink_sac", need: 4 },
    botao: "Tem receita de panela?",
    pedido: "\"Tenho uma, e das boas. Mas o corvo cismou de escrever as memórias e gastou a minha tinta. Quatro bolsas, e eu conto como se mente direito.\"",
    aceitar: "Eu trago a tinta",
    combinado: "\"Preta, sem cheiro de peixe. Se der.\"",
    andando: "\"O corvo está no capítulo da infância. Sem tinta, ele dita.\"",
    ensino: "\"Anote. E se alguém perguntar quem ensinou, foi a outra Zulmira.\"",
  },
  toco: {
    id: "receita_candeia",
    preparo: "fendas:bruxa_lua",
    titulo: "Quem apaga as velas",
    lugar: "à Casa do Toco",
    passo: { type: "kill", text: "Vença três mortos que rondam a Casa do Toco apagando velas.", need: 3, spawn: { kind: "morto_ruina", dist: [22, 32], name: "Apagador de Velas" } },
    botao: "A senhora tem receita de caldeirão?",
    pedido: "\"Tenho, filho do escuro. Mas anda gente morta soprando as minhas velas lá fora. Três deles. Deite-os de novo e eu lhe conto o que a lua chora.\"",
    aceitar: "Eu cuido deles",
    combinado: "\"Vá. Se uma vela apagar, eu acendo com a sua.\"",
    andando: "\"Ainda ouço sopro lá fora.\"",
    ensino: "\"Escuro quieto outra vez. Escreva devagar, que isto se diz uma vez só.\"",
  },
  palafita: {
    id: "receita_taboa",
    preparo: "fendas:bruxa_sapo",
    titulo: "Cama para o Geraldo",
    lugar: "à Palafita da Taboa",
    passo: { type: "collect", text: "Leve cinco vitórias-régias à Taboa, na palafita.", item: "minecraft:waterlily", need: 5 },
    botao: "Sabe alguma receita?",
    pedido: "\"Sei a do beijo! Mas o Geraldo está sem cama desde que engoliu a última. Cinco folhas de vitória-régia, das largas, e eu ensino. Ele que não me ouça.\"",
    aceitar: "Eu colho as folhas",
    combinado: "\"Do brejo mesmo, hein? Folha de fora ele estranha.\"",
    andando: "\"Ele está dormindo dentro do meu chapéu. Depressa!\"",
    ensino: "\"Cama nova! Toma a receita, e não beije de volta.\"",
  },
  alquimista: {
    id: "receita_silverio",
    preparo: "fendas:elixir_coruja",
    titulo: "Luz para a estufa",
    lugar: "à casa alquímica",
    passo: { type: "collect", text: "Leve seis tochas ao Silvério, na casa alquímica.", item: "minecraft:torch", need: 6 },
    botao: "Alguma receita de caldeirão?",
    pedido: "\"...A estufa escurece cedo. A samambaia reclama. Seis tochas. Depois eu mostro como se enxerga de noite.\"",
    aceitar: "Eu levo as tochas",
    combinado: "\"Seis. Não precisa conversar com elas.\"",
    andando: "\"Ainda escuro. Ela ainda reclama.\"",
    ensino: "\"Pronto. Ela se calou. Olhe: assim que se faz.\"",
  },
  circulo_druida: {
    id: "receita_aroeira",
    preparo: "fendas:elixir_prata",
    titulo: "Teia nas mudas",
    lugar: "ao círculo druida",
    passo: { type: "kill", text: "Vença três aranhas que tecem sobre as mudas perto do círculo druida.", need: 3, spawn: { kind: "aranha_mata", dist: [34, 44], name: "Tecelã das Mudas" } },
    botao: "A árvore guarda alguma receita?",
    pedido: "\"Guarda, e empresta. Três aranhas cobriram as mudas novas de teia. Tire-as de lá, e ela conta o que mantém alguém de pé sob a lua.\"",
    aceitar: "Eu vou até lá",
    combinado: "\"Elas ficam além das pedras. Vá sem pressa, mas vá.\"",
    andando: "\"As mudas ainda não conseguem respirar.\"",
    ensino: "\"Respiraram. Ouça com atenção: a árvore não repete.\"",
  },
};
for (const f of Object.values(FAVORES)) registerChain({ id: f.id, title: f.titulo, lugar: f.lugar, steps: [f.passo], rewardXp: 60 });

/** o assunto na conversa; some quando a pessoa já sabe a receita */
export const topicoReceita = (p: Player, quem: Mestre) => (conhece(p, FAVORES[quem].preparo) ? undefined : FAVORES[quem].botao);

/** devolve a próxima fala de quem ensina, ou undefined se a conversa acabou */
export async function conversaReceita(p: Player, quem: Mestre, m: (fala: string, respostas: string[]) => Promise<number>, ancora: Vector3): Promise<string | undefined> {
  const f = FAVORES[quem];
  const fim = () => {
    ensina(p, f.preparo);
    return f.ensino;
  };
  let st = chainState(p, f.id);
  if (!st) {
    if ((await m(f.pedido, [f.aceitar, "§7Agora não"])) !== 0 || !p.isValid) return p.isValid ? "\"Fica para depois.\"" : undefined;
    startChain(p, f.id, ancora);
    return f.combinado;
  }
  if (st.done) return fim();
  const step = CHAINS.get(f.id)!.steps[0];
  if (step.type !== "collect") return `§7Até agora: ${st.have} de ${step.need}.§r\n\n${f.andando}`;
  const tem = countItem(p, step.item!);
  if (tem < step.need!) return `§7Você tem ${tem} de ${step.need}.§r\n\n${f.andando}`;
  tryCollectTurnIn(p, f.id);
  st = chainState(p, f.id);
  return st?.done ? fim() : f.andando;
}
export const nomeDaReceita = (quem: Mestre) => nomePreparo(FAVORES[quem].preparo);
