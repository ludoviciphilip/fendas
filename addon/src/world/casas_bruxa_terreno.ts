// Terreno das casas de bruxa: a peça traz o próprio chão; aqui se abre o lugar e se desliza o entorno até ele.
import { BlockTypes, BlockVolume, Dimension, Vector3 } from "@minecraft/server";
import { SOLTO, bloco } from "./abadia_terreno";

/** raio do chão da peça e o anel em volta que se mistura ao terreno */
export const RAIO_CASA = 15;
const ANEL = 9;
export const ALCANCE_CASA = RAIO_CASA + ANEL + 1;

const CHAO = /^minecraft:(grass_block|podzol|mud|coarse_dirt|moss_block|dirt|dirt_with_roots|mycelium|muddy_mangrove_roots)$/;
const ARVORE = ["minecraft:vine", "minecraft:azalea_leaves", "minecraft:azalea_leaves_flowered", "minecraft:brown_mushroom_block", "minecraft:red_mushroom_block", "minecraft:mushroom_stem", "minecraft:bee_nest", "minecraft:cocoa",
  ...["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak"].flatMap((m) => [`minecraft:${m}_leaves`, `minecraft:${m}_log`])];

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
  for (let i = 0; i < 40; i++, y--) {
    const b = bloco(dim, { x, y, z });
    if (!b || !SOLTO.test(b.typeId)) break;
  }
  return { topo, chao: y };
}

/** `c` = canto do meio (x, z do centro) e `g` = altura do chão da peça; `na` = camadas da peça abaixo do chão */
export function* terrenoDaCasa(dim: Dimension, c: { x: number; z: number }, g: number, na: number): Generator<void, void, void> {
  // árvore cortada pela metade deixava copa e cipó no ar: aqui dentro ela sai inteira
  const arvore = ARVORE.filter((id) => !!BlockTypes.get(id));
  for (let dx = -ALCANCE_CASA; dx <= ALCANCE_CASA; dx += 16)
    for (let dz = -ALCANCE_CASA; dz <= ALCANCE_CASA; dz += 16) {
      try {
        const v = new BlockVolume({ x: c.x + dx, y: g + 1, z: c.z + dz }, { x: c.x + Math.min(ALCANCE_CASA, dx + 15), y: g + 34, z: c.z + Math.min(ALCANCE_CASA, dz + 15) });
        dim.fillBlocks(v, "minecraft:air", { blockFilter: { includeTypes: arvore }, ignoreChunkBoundErrors: true });
      } catch {}
      yield;
    }
  let n = 0;
  for (let dx = -ALCANCE_CASA; dx <= ALCANCE_CASA; dx++)
    for (let dz = -ALCANCE_CASA; dz <= ALCANCE_CASA; dz++) {
      const r = Math.hypot(dx, dz);
      const x = c.x + dx, z = c.z + dz;
      if (r > RAIO_CASA + ANEL) continue;
      const q = coluna(dim, x, z, g);
      if (r <= RAIO_CASA) {
        // a água velha sai antes da peça entrar, para nenhum bloco nascer encharcado
        enche(dim, x, g - na, z, Math.max(q.topo, g) + 1, "minecraft:air");
        for (let y = g - na - 1; y > g - 14; y--) {
          const b = bloco(dim, { x, y, z });
          if (!b || !SOLTO.test(b.typeId)) break;
          b.setType("minecraft:dirt");
        }
      } else {
        const t = (r - RAIO_CASA) / ANEL;
        const alvo = Math.round(g + (Math.max(q.chao, g - 8) - g) * t * t * (3 - 2 * t));
        if (alvo !== q.chao) {
          const antes = bloco(dim, { x, y: q.chao, z })?.typeId ?? "";
          if (q.chao > alvo) enche(dim, x, alvo + 1, z, q.topo + 1, "minecraft:air");
          else enche(dim, x, q.chao + 1, z, alvo - 1, "minecraft:dirt");
          try {
            dim.getBlock({ x, y: alvo, z })?.setType(CHAO.test(antes) ? antes : "minecraft:grass_block");
          } catch {}
        }
      }
      if (++n % 60 === 0) yield;
    }
}
export type { Vector3 };
