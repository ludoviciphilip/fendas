/**
 * Prêmio de chefe é de todos que estão no mundo quando ele cai (Luis, 31/12): quem morreu na luta e renasceu longe, ou ficou
 * em outra dimensão, recebe igual. A experiência continua só de quem lutou (combat/xp.ts).
 * Teste: fendas:simpremiados
 */
import { Player, world } from "@minecraft/server";
import { msg } from "../core/util";

export const premiados = (): Player[] => world.getAllPlayers().filter((p) => p.isValid);

/** a linha para quem não estava na sala e recebe o prêmio do nada */
export function avisaAusentes(presentes: Player[], chefe: string): void {
  const la = new Set(presentes.map((p) => p.id));
  for (const p of premiados()) if (!la.has(p.id)) msg(p, `§7Seu grupo venceu: §f${chefe}§7. A sua parte do prêmio veio até você.`);
}
