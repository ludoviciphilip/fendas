// Terreno em volta do coven: clareira plana na altura do chão, borda que desliza até o natural, buraco de caverna
// tampado e árvore cortada saindo inteira (copa e cipó juntos).
import { BlockTypes, BlockVolume, Dimension, Vector3 } from "@minecraft/server";
import { COVEN } from "./coven_dados";

const PLANO = COVEN.plano;
const ANEL = 14;
/** faixa além do plano onde se procura copa que ficou sem tronco */
const SOBRA = 12;
export const ALCANCE = PLANO + ANEL + 1;

const SOLTO = /:air$|water|lava|leaves|_log$|_wood$|sapling|snow_layer|short_grass|tall_grass|fern|flower|vine|mushroom|bush|kelp|seagrass|bamboo|lily|reeds|azalea|moss_carpet/;
const CHAO = /^minecraft:(grass_block|podzol|mud|coarse_dirt|moss_block|dirt|dirt_with_roots|mycelium|muddy_mangrove_roots|sand)$/;

const MADEIRAS = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak"];
const existem = (ids: string[]) => ids.map((i) => "minecraft:" + i).filter((id) => !!BlockTypes.get(id));
const troncos = () => existem([...MADEIRAS.map((m) => `${m}_log`), "mushroom_stem"]);
const copas = () => existem([...MADEIRAS.map((m) => `${m}_leaves`), "azalea_leaves", "azalea_leaves_flowered", "brown_mushroom_block", "red_mushroom_block"]);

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

/** `c` = centro (x, z); `g` = altura da camada do chão */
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
  yield* copasSoltas(dim, c, g);
}

/** folha natural a mais de 6 blocos de qualquer tronco, e cipó sem nada ao lado, saem */
export function* copasSoltas(dim: Dimension, c: Vector3, g: number): Generator<void, number, void> {
  const R = PLANO + SOBRA;
  const T = troncos(), F = copas();
  const chave = (p: Vector3) => `${p.x},${p.y},${p.z}`;
  const folhas = new Map<string, Vector3>();
  const vinhas: Vector3[] = [];
  let fila: Vector3[] = [];
  for (let x = c.x - R; x <= c.x + R; x += 16)
    for (let z = c.z - R; z <= c.z + R; z += 16) {
      try {
        const v = new BlockVolume({ x, y: g - 2, z }, { x: Math.min(c.x + R, x + 15), y: g + 45, z: Math.min(c.z + R, z + 15) });
        for (const p of dim.getBlocks(v, { includeTypes: T }, true).getBlockLocationIterator()) fila.push(p);
        for (const p of dim.getBlocks(v, { includeTypes: F }, true).getBlockLocationIterator()) folhas.set(chave(p), p);
        for (const p of dim.getBlocks(v, { includeTypes: ["minecraft:vine"] }, true).getBlockLocationIterator()) vinhas.push(p);
      } catch {}
      yield;
    }
  const viva = new Set<string>();
  let n = 0;
  for (let passo = 0; passo < 6 && fila.length; passo++) {
    const prox: Vector3[] = [];
    for (const p of fila) {
      for (const [a, b, d] of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) {
        const k = `${p.x + a},${p.y + b},${p.z + d}`;
        const f = folhas.get(k);
        if (f && !viva.has(k)) viva.add(k), prox.push(f);
      }
      if (++n % 300 === 0) yield;
    }
    fila = prox;
  }
  let tiradas = 0;
  for (const [k, p] of folhas) {
    if (viva.has(k)) continue;
    const b = bloco(dim, p);
    // folha posta à mão (ou desta obra) fica
    if (!b || b.permutation.getState("persistent_bit" as any) === true) continue;
    try {
      b.setType("minecraft:air");
      tiradas++;
    } catch {}
    if (tiradas % 200 === 0) yield;
  }
  // de cima para baixo: o cipó pendurado em outro cipó cai junto
  for (const p of vinhas.sort((a, b) => b.y - a.y)) {
    const b = bloco(dim, p);
    if (!b || b.typeId !== "minecraft:vine") continue;
    const apoio = [b.north(), b.south(), b.east(), b.west(), b.above()].some((q) => q && !q.isAir && !q.isLiquid);
    if (!apoio) b.setType("minecraft:air"), tiradas++;
  }
  return tiradas;
}
