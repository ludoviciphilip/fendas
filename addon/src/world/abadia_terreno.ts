// Terreno em volta da Abadia Alagada: só o BlockVolume do jogo, para o teste fora do servidor
// (art/vilas/abadia_terreno_teste.mjs) rodar esta mesma função num mundo de mentira.
import { BlockVolume, Dimension, Vector3 } from "@minecraft/server";
import { ABADIA } from "./abadia_dados";

/** meia largura da obra, e o anel em volta que se mistura ao terreno */
const RAIO = ABADIA.raio;
const ANEL = 22;
export const ALCANCE = Math.ceil(RAIO + ANEL) + 1;

export const SOLTO = /:air$|water|lava|leaves|_log$|_wood$|sapling|snow_layer|short_grass|tall_grass|fern|flower|vine|mushroom|bush|kelp|seagrass|bamboo|lily|reeds/;
const CHAO = /^minecraft:(grass_block|podzol|mud|coarse_dirt|moss_block|dirt|dirt_with_roots|mycelium|muddy_mangrove_roots)$/;
export const bloco = (dim: Dimension, p: Vector3) => {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
};
/** raio do "quadrado redondo" do lago: 1 = a beira da obra */
export const forma = (dx: number, dz: number) => Math.cbrt(Math.abs(dx / RAIO) ** 3 + Math.abs(dz / RAIO) ** 3);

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
/** `g` = altura do chão natural (e da água). Dentro da forma: limpa por cima e firma por baixo, as peças fazem o resto.
 *  No anel: o terreno desliza até a beira, sem parede nem buraco. */
export function* terreno(dim: Dimension, c: Vector3, g: number): Generator<void, void, void> {
  let n = 0;
  for (let dx = -ALCANCE; dx <= ALCANCE; dx++)
    for (let dz = -ALCANCE; dz <= ALCANCE; dz++) {
      const s = forma(dx, dz);
      const x = c.x + dx, z = c.z + dz;
      // beira irregular, para o anel não desenhar o contorno
      const d = (s - 1) * RAIO + Math.sin(x * 0.37) * 1.4 + Math.cos(z * 0.29) * 1.4;
      if (s > 1 && d > ANEL) continue;
      const q = coluna(dim, x, z, g);
      if (s <= 1) {
        enche(dim, x, g + 1, z, Math.max(q.topo, g) + 1, "minecraft:air");
        for (let y = g - ABADIA.na - 1; y > g - 14; y--) {
          const b = bloco(dim, { x, y, z });
          if (!b || !SOLTO.test(b.typeId)) break;
          b.setType("minecraft:dirt");
        }
      } else {
        const t = Math.min(1, Math.max(0, d / ANEL));
        // buraco de caverna na margem é tampado na altura do chão em volta, em vez de virar cratera
        const natural = q.chao < g - 8 ? Math.max(q.chao, Math.min(g, Math.max(...[[10, 0], [-10, 0], [0, 10], [0, -10]].map(([a, b]) => coluna(dim, x + a, z + b, g).chao)))) : q.chao;
        const alvo = Math.round(g + (natural - g) * t * t * (3 - 2 * t));
        // água represada acima do nível do lago escorreria para dentro dele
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
}
