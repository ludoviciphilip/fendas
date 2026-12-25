/** Supremas que são conquista: cada jogador recebe o pergaminho uma vez (fica em `ensino.supremas`). */
import { ItemStack, Player } from "@minecraft/server";
import { makeScroll } from "../build/memory";
import { ABILITIES } from "../classes/abilities";
import { getData, markDirty, saveData } from "../core/data";

/** primeira vitória contra o chefe */
export const SUPREMA_DO_CHEFE: Record<string, string> = { devorador_selva: "florescer", cleriga_corrompida: "bencao_vigilia", rei_sitiado: "ultimo_canto" };

/** o pergaminho, ou undefined se já recebeu ou já sabe (quem já sabe continua podendo receber depois de recomeçar) */
export function daSuprema(p: Player, id: string): ItemStack | undefined {
  const d = getData(p);
  if (d.learned?.includes(id) || d.ensino?.supremas?.includes(id)) return undefined;
  ((d.ensino ??= {}).supremas ??= []).push(id);
  markDirty(p);
  saveData(p);
  return makeScroll(id, ABILITIES.get(id)?.name ?? id);
}
export const premioSupremo = (p: Player, chefe: string) => (SUPREMA_DO_CHEFE[chefe] ? daSuprema(p, SUPREMA_DO_CHEFE[chefe]) : undefined);
