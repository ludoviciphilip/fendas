/**
 * O domínio Realidade fala com a magia sustentada de magia/conjuracao.ts por aqui. Diferença dele: ponte, mão e voo continuam
 * quando a pessoa troca o cajado pela espada (lutar voando é o que as torna úteis), e passo a passo, sem saltos.
 */
import { InputPermissionCategory, Player } from "@minecraft/server";
import { type Motivo, conjuracaoTeste, encerraSustentada, sustenta as comeca, sustentando } from "./conjuracao";

export { sustentando };
export type Fim = "vontade" | "mana" | "morte" | "saiu" | "dimensao" | "transformacao" | "preso" | "erro" | "troca" | "alvo";
const DE: Record<Motivo, Fim> = { vontade: "vontade", mana: "mana", morte: "morte", dimensao: "dimensao", saida: "saiu", item: "vontade", forma: "transformacao", erro: "erro", troca: "troca", golpe: "vontade", esquiva: "vontade" };
const PARA: Record<Fim, Motivo> = { vontade: "vontade", mana: "mana", morte: "morte", dimensao: "dimensao", saiu: "saida", transformacao: "forma", preso: "vontade", erro: "erro", troca: "troca", alvo: "vontade" };

export interface Sustentada {
  id: string;
  nome: string;
  /** mana por segundo agora */
  custo: (p: Player) => number;
  tick: (p: Player, passou: number) => void;
  /** chamada uma vez; `p` pode já não valer (saiu do jogo) */
  fim: (p: Player, motivo: Fim) => void;
}
/** o motivo exato, quando o de conjuracao.ts é mais geral */
const exato = new Map<string, Fim>();

export function sustenta(p: Player, s: Sustentada) {
  comeca(p, s.id, {
    nome: s.nome,
    mana: s.custo,
    cada: 1,
    itemLivre: true,
    passo: (q, t) => {
      if (!q.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Movement)) return void encerra(q.id, "preso");
      s.tick(q, t);
    },
    aoTerminar: (q, motivo) => {
      const m = exato.get(q.id) ?? DE[motivo];
      exato.delete(q.id);
      s.fim(q, m);
    },
  });
}
export function encerra(id: string, motivo: Fim) {
  const v = conjuracaoTeste.vivas.get(id);
  if (!v) return;
  exato.set(id, motivo);
  encerraSustentada(v.p, PARA[motivo]);
  exato.delete(id);
}
/** teste: esquece tudo sem desfazer nada, como um reinício do servidor */
export const sustentaTeste = { ativas: conjuracaoTeste.vivas, esquece: () => conjuracaoTeste.vivas.clear() };
