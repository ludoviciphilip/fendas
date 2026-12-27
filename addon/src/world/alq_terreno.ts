// Terreno da casa alquímica e do círculo druida: a obra traz o próprio chão. Aqui só se mexe no que ela precisa:
// sai o que está onde ela vai ficar, enche-se por baixo até firmar, e o entorno só é cortado ou erguido onde passaria de um
// degrau por bloco. Morro e riacho que já respeitam isso ficam como estão.
import { BlockTypes, BlockVolume, Dimension, Vector3 } from "@minecraft/server";
import { bloco } from "./abadia_terreno";

/** até onde, para fora da obra, o terreno pode ser ajeitado */
export const ANEL = 8;
/** fundo do preenchimento por baixo (encosta, buraco de caverna) */
const FUNDO = 22;

const SOLTO = /:air$|water|lava|leaves|_log$|_wood$|sapling|snow_layer|short_grass|tall_grass|fern|flower|vine|mushroom|bush|kelp|seagrass|bamboo|lily|reeds|azalea|moss_carpet/;
const CHAO = /^minecraft:(grass_block|podzol|mud|coarse_dirt|moss_block|dirt|dirt_with_roots|mycelium|muddy_mangrove_roots|sand)$/;
const MADEIRAS = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak", "poplar", "orange_poplar", "red_poplar", "yellow_poplar"];
const arvores = () =>
  ["vine", "azalea_leaves", "azalea_leaves_flowered", "brown_mushroom_block", "red_mushroom_block", "mushroom_stem", "bee_nest", ...MADEIRAS.flatMap((m) => [`${m}_leaves`, `${m}_log`])]
    .map((i) => "minecraft:" + i)
    .filter((id) => !!BlockTypes.get(id));

export interface Planta {
  tamanho: number[];
  x0: number;
  z0: number;
  /** camadas da obra abaixo do chão */
  fundo: number;
  /** colunas ocupadas no chão ou abaixo dele ('#'), linha por z */
  base: string[];
}

/** distância (em passos) de cada coluna até a obra: 0 = dentro */
export function distancias(P: Planta): Map<string, number> {
  const d = new Map<string, number>();
  let borda: [number, number][] = [];
  P.base.forEach((linha, k) => {
    for (let i = 0; i < linha.length; i++)
      if (linha[i] === "#") {
        d.set(`${P.x0 + i},${P.z0 + k}`, 0);
        borda.push([P.x0 + i, P.z0 + k]);
      }
  });
  for (let n = 1; n <= ANEL; n++) {
    const prox: [number, number][] = [];
    for (const [x, z] of borda)
      for (let a = -1; a <= 1; a++)
        for (let b = -1; b <= 1; b++) {
          const k = `${x + a},${z + b}`;
          if (d.has(k)) continue;
          d.set(k, n);
          prox.push([x + a, z + b]);
        }
    borda = prox;
  }
  return d;
}

function enche(dim: Dimension, x: number, y0: number, z: number, y1: number, tipo: string) {
  if (y1 < y0) return;
  try {
    dim.fillBlocks(new BlockVolume({ x, y: y0, z }, { x, y: y1, z }), tipo);
  } catch {}
}
/** topo da coluna e o chão firme abaixo dele */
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

/** `c` = centro (x, z); `g` = altura da camada do chão */
export function* terreno(dim: Dimension, c: { x: number; z: number }, g: number, P: Planta): Generator<void, void, void> {
  const D = distancias(P);
  const altura = P.tamanho[1];
  // árvore cortada pela metade deixaria copa no ar, e a de fora entraria pelos vãos da obra
  const tipos = arvores();
  const xs = [P.x0, P.x0 + P.tamanho[0] - 1],
    zs = [P.z0, P.z0 + P.tamanho[2] - 1];
  for (let x = xs[0] - 3; x <= xs[1] + 3; x += 16)
    for (let z = zs[0] - 3; z <= zs[1] + 3; z += 16) {
      try {
        const v = new BlockVolume({ x: c.x + x, y: g + 1, z: c.z + z }, { x: c.x + Math.min(xs[1] + 3, x + 15), y: g + altura, z: c.z + Math.min(zs[1] + 3, z + 15) });
        dim.fillBlocks(v, "minecraft:air", { blockFilter: { includeTypes: tipos }, ignoreChunkBoundErrors: true });
      } catch {}
      yield;
    }
  let n = 0;
  for (const [k, d] of D) {
    const [dx, dz] = k.split(",").map(Number);
    const x = c.x + dx,
      z = c.z + dz;
    const q = coluna(dim, x, z, g);
    if (d === 0) {
      enche(dim, x, g + 1, z, Math.max(q.topo, g) + 1, "minecraft:air");
      // por baixo: do chão da obra até firmar, para nada ficar no ar nem sobre água
      for (let y = g; y > g - FUNDO; y--) {
        const b = bloco(dim, { x, y, z });
        if (!b) break;
        // a saia da obra é substituída pela peça: só se para no firme abaixo dela
        if (!SOLTO.test(b.typeId)) {
          if (y < g - P.fundo) break;
          continue;
        }
        b.setType(y > g - 4 ? "minecraft:dirt" : "minecraft:stone");
      }
    } else {
      // água acima do chão da obra escorreria para dentro dela
      const molhado = !!bloco(dim, { x, y: q.topo, z })?.typeId.endsWith("water");
      const alvo = q.chao > g + d ? g + d : !molhado && q.chao < g - d ? g - d : q.chao;
      if (molhado && q.topo > g && d <= 3) enche(dim, x, g + 1, z, q.topo, "minecraft:air");
      if (alvo !== q.chao) {
        const antes = bloco(dim, { x, y: q.chao, z })?.typeId ?? "";
        if (q.chao > alvo) enche(dim, x, alvo + 1, z, q.topo + 1, "minecraft:air");
        else enche(dim, x, Math.max(q.chao + 1, g - FUNDO), z, alvo - 1, "minecraft:dirt");
        try {
          dim.getBlock({ x, y: alvo, z })?.setType(CHAO.test(antes) ? antes : "minecraft:grass_block");
        } catch {}
      }
    }
    if (++n % 50 === 0) yield;
  }
}
export type { Vector3 };
