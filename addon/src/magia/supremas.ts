/** Supremas que são conquista: cada jogador recebe o pergaminho uma vez (quests/concede.ts). */
import { ItemStack, Player } from "@minecraft/server";
import { premioEmPergaminho } from "../quests/concede";

/** primeira vitória contra o chefe */
export const SUPREMA_DO_CHEFE: Record<string, string> = { devorador_selva: "florescer", cleriga_corrompida: "bencao_vigilia", rei_sitiado: "ultimo_canto" };

/** o pergaminho, ou undefined se já recebeu ou já sabe (quem já sabe continua podendo receber depois de recomeçar) */
export const daSuprema = (p: Player, id: string): ItemStack | undefined => premioEmPergaminho(p, id);
export const premioSupremo = (p: Player, chefe: string) => (SUPREMA_DO_CHEFE[chefe] ? daSuprema(p, SUPREMA_DO_CHEFE[chefe]) : undefined);
