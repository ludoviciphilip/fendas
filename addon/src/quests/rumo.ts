// Para que lado fica um lugar raro, a partir de quem pergunta. Se ainda não existe por perto, aponta onde ele nascerá.
import { Player } from "@minecraft/server";
import { isOverworld } from "../core/util";
import { nearbySites } from "../world/placement";

const RUMOS = ["norte", "nordeste", "leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste"];
/** "a uns 600 blocos ao nordeste"; "" fora do mundo normal ou sem candidato */
export function rumoDe(p: Player, tipo: string): string {
  if (!isOverworld(p.dimension)) return "";
  const s = nearbySites(p.location, { type: tipo, regions: 2 }).sort((a, b) => a.dist - b.dist)[0];
  if (!s) return "";
  if (s.dist < 120) return "É aqui perto";
  const a = (Math.atan2(s.cx - p.location.x, -(s.cz - p.location.z)) * 180) / Math.PI;
  return `A uns ${Math.round(s.dist / 100) * 100} blocos ao ${RUMOS[Math.round(((a + 360) % 360) / 45) % 8]}`;
}
