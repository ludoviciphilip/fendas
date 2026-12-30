// Terreno em volta do anfiteatro: clareira plana na altura do chão até o raio do desenho, borda que desliza até o
// natural (sem parede reta), buraco de caverna tampado e árvore cortada saindo inteira (mesma receita do coven).
import { BlockVolume, Dimension, Vector3 } from "@minecraft/server";
import { ANFITEATRO } from "./anfiteatro_dados";
import { copasSoltas } from "./coven_terreno";

const PLANO = ANFITEATRO.plano;
export const ANEL = 16;
/** faixa além do plano onde se procura copa que ficou sem tronco */
const SOBRA = 12;
export const ALCANCE = PLANO + ANEL + 1;

const SOLTO = /:air$|water|lava|leaves|_log$|_wood$|sapling|snow_layer|short_grass|tall_grass|fern|flower|vine|mushroom|bush|kelp|seagrass|bamboo|lily|reeds|azalea|moss_carpet|leaf_litter/;
const CHAO = /^minecraft:(grass_block|podzol|mud|coarse_dirt|moss_block|dirt|dirt_with_roots|mycelium|muddy_mangrove_roots|sand)$/;

const bloco = (dim: Dimension, p: Vector3) => {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
};
function enche(dim: Dimension, x: number, y0: number, z: number, y1: number, tipo: string) {
  if (y1 < y0) return;
  try {
    dim.fillBlocks(new BlockVolume({ x, y: y0, z }, { x, y: y1, z }), tipo);
  } catch {}
}
/** topo natural da coluna e o chão firme abaixo dele */
function coluna(dim: Dimension, x: number, z: number, de: number) {
  let topo = de;
  try {
    topo = dim.getTopmostBlock({ x, z })?.y ?? de;
  } catch {}
  let y = topo;
  for (let i = 0; i < 60; i++, y--) {
    const b = bloco(dim, { x, y, z });
    if (!b || !SOLTO.test(b.typeId)) break;
  }
  return { topo, chao: y };
}

/** `c` = centro (x, z inteiros); `g` = altura da camada do chão */
export function* terreno(dim: Dimension, c: Vector3, g: number): Generator<void, void, void> {
  let n = 0;
  for (let dx = -ALCANCE; dx <= ALCANCE; dx++)
    for (let dz = -ALCANCE; dz <= ALCANCE; dz++) {
      const x = c.x + dx, z = c.z + dz;
      const r = Math.hypot(dx, dz);
      // beira irregular, para o anel não desenhar o contorno
      const d = r - PLANO + Math.sin(x * 0.37) * 1.4 + Math.cos(z * 0.29) * 1.4;
      const plano = r <= PLANO;
      if (!plano && d > ANEL) continue;
      const q = coluna(dim, x, z, g);
      if (plano) {
        enche(dim, x, g + 1, z, Math.max(q.topo, g) + 1, "minecraft:air");
        for (let y = g; y > g - 14; y--) {
          const b = bloco(dim, { x, y, z });
          if (!b || !SOLTO.test(b.typeId)) break;
          b.setType(y === g ? "minecraft:podzol" : "minecraft:dirt");
        }
        // chão natural mais alto já saiu no ar acima; a camada de cima vira chão de mata
        if (q.chao > g) bloco(dim, { x, y: g, z })?.setType("minecraft:grass_block");
      } else {
        const t = Math.min(1, Math.max(0, d / ANEL));
        // buraco de caverna na borda é tampado na altura do chão em volta, em vez de virar cratera
        const natural = q.chao < g - 8 ? Math.max(q.chao, Math.min(g, Math.max(...[[10, 0], [-10, 0], [0, 10], [0, -10]].map(([a, b]) => coluna(dim, x + a, z + b, g).chao)))) : q.chao;
        const alvo = Math.round(g + (natural - g) * t * t * (3 - 2 * t));
        // água represada acima da clareira escorreria para dentro dela
        if (q.topo > g && bloco(dim, { x, y: q.topo, z })?.typeId.endsWith("water")) enche(dim, x, Math.max(g, alvo) + 1, z, q.topo, "minecraft:air");
        if (alvo !== q.chao) {
          const antes = bloco(dim, { x, y: q.chao, z })?.typeId ?? "";
          if (q.chao > alvo) enche(dim, x, alvo + 1, z, q.topo + 1, "minecraft:air");
          else enche(dim, x, q.chao + 1, z, alvo - 1, "minecraft:dirt");
          try {
            dim.getBlock({ x, y: alvo, z })?.setType(CHAO.test(antes) ? antes : "minecraft:grass_block");
          } catch {}
        }
      }
      if (++n % 50 === 0) yield;
    }
  yield* copasSoltas(dim, c, g, PLANO + SOBRA);
}
