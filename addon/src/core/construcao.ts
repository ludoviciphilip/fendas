// Há algo construído (por jogador ou pelo jogo) num terreno? Nada se ergue por cima.
import { BlockTypes, BlockVolume, Dimension } from "@minecraft/server";

const DE_JOGADOR = [
  ...["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak", "bamboo"].flatMap((m) => [`minecraft:${m}_planks`, `minecraft:${m}_fence`, `minecraft:${m}_door`, `minecraft:${m}_stairs`, `minecraft:${m}_slab`]),
  ...["crafting_table", "chest", "trapped_chest", "barrel", "furnace", "lit_furnace", "blast_furnace", "smoker", "bed", "torch", "ladder", "glass", "glass_pane", "farmland", "rail", "hopper", "wooden_door", "fence_gate", "cobblestone_wall", "stone_bricks", "enchanting_table", "anvil"].map((m) => "minecraft:" + m),
];
/** há construção (de jogador ou do jogo) no terreno da obra? */
export function temConstrucao(dim: Dimension, x: number, y: number, z: number, r: number): boolean {
  // um id que o jogo não tem faria a busca inteira falhar
  const procurados = DE_JOGADOR.filter((id) => !!BlockTypes.get(id));
  for (let ax = x - r; ax <= x + r; ax += 29)
    for (let az = z - r; az <= z + r; az += 29) {
      try {
        const v = new BlockVolume({ x: ax, y: y - 4, z: az }, { x: Math.min(x + r, ax + 28), y: y + 20, z: Math.min(z + r, az + 28) });
        if (dim.getBlocks(v, { includeTypes: procurados }, true).getCapacity() > 0) return true;
      } catch {}
    }
  return false;
}
