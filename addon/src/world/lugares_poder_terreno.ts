// Terreno em volta de um lugar de poder: o miolo fica plano na altura do chão, com a superfície que o bioma já tinha;
// a borda desliza até o natural. Nada de ilha quadrada nem parede reta. Árvore cortada sai inteira.
import { BlockVolume, Dimension, Vector3 } from "@minecraft/server";
import { copasSoltas } from "./coven_terreno";

/** raio plano, em blocos; todo o desenho cabe nele */
export const PLANO = 23;
const ANEL = 12;
export const ALCANCE = PLANO + ANEL + 1;

const SOLTO = /:air$|water|lava|leaves|_log$|_wood$|sapling|snow_layer|short_grass|tall_grass|fern|flower|vine|mushroom|bush|kelp|seagrass|bamboo|lily|reeds|azalea|moss_carpet|cactus|^minecraft:ice$/;
const CHAO = /^minecraft:(grass_block|podzol|mud|coarse_dirt|moss_block|dirt|dirt_with_roots|mycelium|muddy_mangrove_roots|sand|red_sand|sandstone|red_sandstone|hardened_clay|\w+_terracotta|stone|andesite|gravel|snow|packed_ice|calcite)$/;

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

/** areia e cascalho no alto precisam de pedra embaixo */
const forra = (topo: string) => (topo.endsWith("sand") ? (topo === "minecraft:red_sand" ? "minecraft:red_sandstone" : "minecraft:sandstone") : "minecraft:dirt");

/** `c` = centro (x, z); `g` = altura da camada do chão; `padrao` = superfície quando a do lugar não serve */
export function* terrenoDePoder(dim: Dimension, c: Vector3, g: number, padrao: string): Generator<void, void, void> {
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
      const antes = bloco(dim, { x, y: q.chao, z })?.typeId ?? "";
      const natural = CHAO.test(antes) && !(antes === "minecraft:stone" && padrao !== "minecraft:stone") ? antes : padrao;
      if (plano) {
        enche(dim, x, g + 1, z, Math.max(q.topo, g) + 1, "minecraft:air");
        if (q.chao < g - 1) enche(dim, x, Math.max(q.chao + 1, g - 16), z, g - 1, forra(natural));
        const sob = bloco(dim, { x, y: g - 1, z });
        if (sob && SOLTO.test(sob.typeId)) enche(dim, x, g - 4, z, g - 1, forra(natural));
        try {
          dim.getBlock({ x, y: g, z })?.setType(natural);
        } catch {}
      } else {
        const t = Math.min(1, Math.max(0, d / ANEL));
        // buraco de caverna na borda é tampado na altura do chão em volta, em vez de virar cratera
        const chao = q.chao < g - 8 ? Math.max(q.chao, Math.min(g, Math.max(...[[10, 0], [-10, 0], [0, 10], [0, -10]].map(([a, b]) => coluna(dim, x + a, z + b, g).chao)))) : q.chao;
        const alvo = Math.round(g + (chao - g) * t * t * (3 - 2 * t));
        // água represada acima da clareira escorreria para dentro dela
        if (q.topo > g && bloco(dim, { x, y: q.topo, z })?.typeId.endsWith("water")) enche(dim, x, Math.max(g, alvo) + 1, z, q.topo, "minecraft:air");
        if (alvo !== q.chao) {
          if (q.chao > alvo) enche(dim, x, alvo + 1, z, q.topo + 1, "minecraft:air");
          else enche(dim, x, q.chao + 1, z, alvo - 1, forra(natural));
          try {
            dim.getBlock({ x, y: alvo, z })?.setType(natural);
          } catch {}
        }
      }
      if (++n % 50 === 0) yield;
    }
  yield* copasSoltas(dim, c, g, PLANO + 12);
}
