/**
 * O que uma aula ou missão pede antes de começar: os mesmos atributos da habilidade e, com quem é de um povo, reputação.
 * Quem ensina, a ficha e o Diário mostram daqui; o motor (etapas.ts) recusa por aqui.
 */
import { Player } from "@minecraft/server";
import { FONTE, POVO_QUE_ENSINA, reputacaoDaAula } from "../build/fontes";
import { SKILLS, missingReq, semRequisito } from "../build/memory";
import { ATTR_NAMES, getData } from "../core/data";
import { RACE_BY_ID } from "../races/defs";
import { repTierName } from "../races/reputation";

/** o que ainda falta, em texto de jogador; vazio = pode começar. `raca`: povo do guarda que ensina */
export function faltaParaAula(p: Player, id: string, raca?: string): string[] {
  if (semRequisito.has(p.id)) return [];
  const out = missingReq(p, id);
  const pede = reputacaoDaAula(id);
  const povo = POVO_QUE_ENSINA[FONTE[id]?.destino] ?? raca;
  const tem = povo ? (getData(p).rep[povo] ?? 0) : 0;
  if (pede && povo && tem < pede) out.push(`ser ${repTierName(pede)} dos ${RACE_BY_ID.get(povo)?.plural ?? povo} (reputação ${tem}/${pede})`);
  return out;
}

/** o que a aula pede, para mostrar antes de procurar quem ensina */
export function pedidosDaAula(id: string): string[] {
  const out = Object.entries(SKILLS[id]?.req ?? {}).map(([k, v]) => `${ATTR_NAMES[k as keyof typeof ATTR_NAMES]} ${v}`);
  const pede = reputacaoDaAula(id);
  const povo = POVO_QUE_ENSINA[FONTE[id]?.destino];
  if (pede) out.push(povo ? `ser ${repTierName(pede)} dos ${RACE_BY_ID.get(povo)?.plural ?? povo}` : `ser ${repTierName(pede)} do povo de quem ensina`);
  return out;
}
