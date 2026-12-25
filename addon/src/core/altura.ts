/** Altura real dos blocos, para o que pisa ou é desenhado no chão. */
import { Block } from "@minecraft/server";

/** quem não segura ninguém nem prende o corpo: plantas, luzes invisíveis, enfeites finos */
const VAZADO = /(^|:)air$|light_block|^fendas:luz_|structure_void|short_grass|tall_grass|fern|flower|dandelion|poppy|tulip|orchid|allium|bluet|daisy|lily_of|azure|bush|vine|mushroom$|sapling|torch|rail$|button|pressure_plate|redstone_wire|lever|sign|banner|carpet|hanging_roots|seagrass|kelp|sugar_cane|wheat|carrots|potatoes|beetroot|(pumpkin|melon)_stem|pink_petals|wildflowers|leaf_litter|firefly|cobweb/;
/** quanto do bloco o corpo pisa, de 0 (atravessa) a 1,5 (cerca e muro) */
export function altura(b: Block): number {
  if (b.isAir || b.isLiquid) return 0;
  const id = b.typeId;
  if (id === "minecraft:snow_layer") {
    const h = Number(b.permutation.getState("height" as never) ?? 0);
    return h ? (h + 1) / 8 : 0;
  }
  if (VAZADO.test(id)) return 0;
  if (id.endsWith("_slab") && !id.includes("double")) return b.permutation.getState("minecraft:vertical_half" as never) === "top" ? 1 : 0.5;
  return /fence|_wall$/.test(id) ? 1.5 : 1;
}

/** onde o chão se vê: como `altura`, mas a neve de uma camada só (que o corpo atravessa) também cobre 1/8 */
export const alturaVista = (b: Block): number => Math.max(b.typeId === "minecraft:snow_layer" ? 0.125 : 0, Math.min(1, altura(b)));
