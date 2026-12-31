/** Marca dos itens lendários do jogo base: hoje numa propriedade do item; os antigos traziam uma linha na descrição. */
import { ItemStack } from "@minecraft/server";

export const PROP_LENDA = "fendas:lenda";
/** a descrição e a marca, num texto só, para quem procura "fendas:..." */
export function marcasDe(it: ItemStack | undefined): string {
  if (!it) return "";
  try {
    const p = it.getDynamicProperty?.(PROP_LENDA);
    const d = it.getLore().join("|");
    return typeof p === "string" ? `${d}|${p}` : d;
  } catch {
    return "";
  }
}
