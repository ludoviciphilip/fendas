// Construções desenhadas em art/vilas/*.py (addon/scripts/vila_kit.py) e exportadas como .mcstructure.
import { BlockPermutation, BlockVolume, Dimension, StructureRotation, Vector3, world } from "@minecraft/server";
import { log } from "../core/util";

type Facing = 0 | 1 | 2 | 3;
/** facing das vilas: lado para onde a porta aponta (0 norte/-z, 1 oeste/-x, 2 sul/+z, 3 leste/+x) */
const ROT = [StructureRotation.None, StructureRotation.Rotate270, StructureRotation.Rotate180, StructureRotation.Rotate90];

export interface VilaPlace {
  id: string;
  /** w, h, d sem rotação */
  size: number[];
  /** célula central em relação ao centro da vila (canto = dx - floor(largura girada / 2)) */
  dx: number;
  dz: number;
  dy?: number;
  facing: number;
  chest?: number[];
  role?: string;
}
export interface VilaLayout {
  footprint: number;
  places: VilaPlace[];
  ground: (string | number)[][];
  /** x0, z0, x1, z1, bloco */
  paths: (string | number)[][];
}

/** coloca BP/structures/fendas/<name>.mcstructure com o canto MÍNIMO em `origin`; y = 0 do arquivo substitui o chão */
export function placeBuilding(dim: Dimension, name: string, origin: Vector3, facing: Facing) {
  world.structureManager.place("fendas:" + name, dim, origin, { rotation: ROT[facing], includeEntities: false });
}

/** célula local (porta em z = 0) -> deslocamento em relação ao centro da vila */
export function localToVila(p: VilaPlace, lx: number, lz: number): { dx: number; dz: number } {
  const [w, , d] = p.size;
  const f = p.facing;
  const q = f === 0 ? [lx, lz] : f === 1 ? [lz, w - 1 - lx] : f === 2 ? [w - 1 - lx, d - 1 - lz] : [d - 1 - lz, lx];
  const rw = f % 2 ? d : w;
  const rd = f % 2 ? w : d;
  return { dx: p.dx - Math.floor(rw / 2) + q[0], dz: p.dz - Math.floor(rd / 2) + q[1] };
}

const CHAIN = "minecraft:iron_chain";
/** troca correntes deitadas por fendas:corrente onde há algo pendurado embaixo ou um poste ao lado.
 *  Roda depois de colocar as peças (lê o eixo já girado), então vale em qualquer rotação. */
export function connectChains(dim: Dimension, from: Vector3, to: Vector3): number {
  let n = 0;
  const found = dim.getBlocks(new BlockVolume(from, to), { includeTypes: [CHAIN] }, true);
  for (const pos of [...found.getBlockLocationIterator()]) {
    const b = dim.getBlock(pos);
    const axis = b?.permutation.getState("pillar_axis");
    if (!b || (axis !== "x" && axis !== "z")) continue;
    const under = b.below(1);
    const hangs =
      (under?.typeId.endsWith("chain") && under.permutation.getState("pillar_axis") === "y") ||
      (under?.typeId === "minecraft:end_rod") ||
      (/lantern$/.test(under?.typeId ?? "") && under?.permutation.getState("hanging") === true);
    const sides = axis === "x" ? [b.west(1), b.east(1)] : [b.north(1), b.south(1)];
    const post = sides.some((q) => /(_fence|_wall)$/.test(q?.typeId ?? ""));
    if (!hangs && !post) continue;
    b.setPermutation(BlockPermutation.resolve("fendas:corrente", { "fendas:eixo": axis, "fendas:queda": !!hangs, "fendas:ponta": post } as any));
    n++;
  }
  return n;
}

/** ruído 0..1 para o chão formar manchas de contorno irregular (nunca retângulos nem xadrez) */
function noise(x: number, z: number, seed: number): number {
  const h = (a: number, b: number, k: number) => {
    const s = Math.sin(a * 127.1 + b * 311.7 + (seed % 9973) * 0.013 + k * 74.7) * 43758.5453;
    return s - Math.floor(s);
  };
  const base = (px: number, pz: number, S: number, k: number) => {
    const gx = Math.floor(px / S), gz = Math.floor(pz / S);
    const sm = (t: number) => t * t * (3 - 2 * t);
    const fx = sm(px / S - gx), fz = sm(pz / S - gz);
    return (h(gx, gz, k) * (1 - fx) + h(gx + 1, gz, k) * fx) * (1 - fz) + (h(gx, gz + 1, k) * (1 - fx) + h(gx + 1, gz + 1, k) * fx) * fz;
  };
  const wx = x + (base(x, z, 3.7, 1) - 0.5) * 7;
  const wz = z + (base(x, z, 3.7, 2) - 0.5) * 7;
  const v = base(wx, wz, 6.3, 3) * 0.65 + base(wx, wz, 2.6, 4) * 0.35;
  const t = Math.min(1, Math.max(0, (v - 0.2) / 0.6));
  return Math.min(0.999, Math.max(0, t * 0.76 + h(x, z, 5) * 0.24));
}

/** blocos que caem, e o vizinho de tom que os substitui onde não há apoio */
const CAI = /^minecraft:(sand|red_sand|gravel|suspicious_sand|suspicious_gravel|\w+_concrete_powder)$/;
const firme = (id: string) => (id.includes("red_sand") ? "minecraft:red_sandstone" : id.includes("gravel") ? "minecraft:andesite" : "minecraft:sandstone");
/** só o que com certeza é cubo inteiro: na dúvida o bloco de cima vira pedra, que não cai */
const SEGURA = /(?<!pointed_drip)(stone|sandstone|deepslate|granite|diorite|andesite|tuff|calcite|basalt|dirt|grass_block|podzol|mycelium|moss_block|terracotta|hardened_clay|clay|mud|bricks|planks|concrete|obsidian|_ore|packed_ice|blue_ice|:snow)$/;

/** o que pôr em (x,y,z) sem virar item solto: areia sobre caverna ou planta cai, e a peça colocada ticks depois
 *  esmaga o bloco no ar. Coluna natural de areia solta embaixo ganha um pé de pedra antes de ser mexida. */
export function apoiado(dim: Dimension, x: number, y: number, z: number, id: string): string {
  if (!CAI.test(id)) return id;
  try {
    let k = y - 1;
    let sob = dim.getBlock({ x, y: k, z })?.typeId ?? "";
    let pe = "";
    while (CAI.test(sob)) {
      pe = sob;
      sob = dim.getBlock({ x, y: --k, z })?.typeId ?? "";
    }
    if (SEGURA.test(sob)) return id;
    if (!pe) return firme(id);
    dim.setBlockType({ x, y: k + 1, z }, firme(pe));
    return id;
  } catch {
    return firme(id);
  }
}

/** monta a vila inteira: chão, trilhas, construções, objetos, árvores, baús e vegetação rasteira */
export function* buildLayout(
  dim: Dimension,
  center: Vector3,
  L: VilaLayout,
  opts: { seed: number; rnd: () => number; plants: [string, number][]; loot: Record<string, [string, number][]>; fillChest: (pos: Vector3, items: [string, number][]) => void }
): Generator<void, void, void> {
  const cx = Math.round(center.x - 0.5), cz = Math.round(center.z - 0.5), gy = Math.round(center.y) - 1;
  const set = (x: number, y: number, z: number, id: string) => {
    try {
      dim.setBlockType({ x, y, z }, apoiado(dim, x, y, z, id));
    } catch {}
  };
  const total = L.ground.reduce((a, g) => a + (g[1] as number), 0);
  const R = L.footprint;
  let n = 0;
  for (let dx = -R; dx <= R; dx++)
    for (let dz = -R; dz <= R; dz++) {
      const d = Math.hypot(dx, dz);
      if (d > R || (d > R - 6 && opts.rnd() < (d - R + 6) / 6)) continue; // borda se desfaz no terreno natural
      let k = noise(cx + dx, cz + dz, opts.seed) * total;
      const g = L.ground.find((q) => (k -= q[1] as number) < 0) ?? L.ground[0];
      set(cx + dx, gy, cz + dz, g[0] as string);
      if (++n % 80 === 0) yield;
    }
  const trail = new Set<string>();
  for (const [x0, z0, x1, z1, id] of L.paths as [number, number, number, number, string][]) {
    const len = Math.max(Math.abs(x1 - x0), Math.abs(z1 - z0), 1);
    for (let i = 0; i <= len; i++) {
      const x = Math.round(x0 + ((x1 - x0) * i) / len), z = Math.round(z0 + ((z1 - z0) * i) / len);
      for (const [a, b] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {
        trail.add(`${x + a},${z + b}`);
        if (opts.rnd() < 0.92) set(cx + x + a, gy, cz + z + b, id);
      }
      // beirada gasta: a trilha avança um bloco para fora aqui e ali
      if (opts.rnd() < 0.55) {
        const q = Math.floor(opts.rnd() * 4);
        const e = [[-1, opts.rnd() < 0.5 ? 0 : 1], [2, opts.rnd() < 0.5 ? 0 : 1], [opts.rnd() < 0.5 ? 0 : 1, -1], [opts.rnd() < 0.5 ? 0 : 1, 2]][q];
        set(cx + x + e[0], gy, cz + z + e[1], id);
      }
    }
    yield;
  }
  for (const p of L.places) {
    const c = localToVila(p, 0, 0);
    const e = localToVila(p, p.size[0] - 1, p.size[2] - 1);
    const o = { x: cx + Math.min(c.dx, e.dx), y: gy + (p.dy ?? 0), z: cz + Math.min(c.dz, e.dz) };
    try {
      placeBuilding(dim, p.id, o, p.facing as Facing);
    } catch (err) {
      log("vila: construção falhou", p.id, String(err));
    }
    if (p.chest) {
      const q = localToVila(p, p.chest[0], p.chest[2]);
      opts.fillChest({ x: cx + q.dx, y: gy + p.chest[1], z: cz + q.dz }, opts.loot[p.role ?? ""] ?? opts.loot.morador ?? []);
    }
    yield;
  }
  // depois de TODAS as peças: a corrente de uma pode encostar no poste da outra
  for (const p of L.places) {
    const c = localToVila(p, 0, 0);
    const e = localToVila(p, p.size[0] - 1, p.size[2] - 1);
    const y = gy + (p.dy ?? 0);
    try {
      connectChains(dim, { x: cx + Math.min(c.dx, e.dx), y, z: cz + Math.min(c.dz, e.dz) }, { x: cx + Math.max(c.dx, e.dx), y: y + p.size[1] - 1, z: cz + Math.max(c.dz, e.dz) });
    } catch (err) {
      log("vila: correntes falharam", p.id, String(err));
    }
    yield;
  }
  // vegetação rasteira só em solo vivo, fora das trilhas e das entradas
  const doors = L.places.filter((p) => p.role).map((p) => localToVila(p, Math.floor(p.size[0] / 2), -2));
  for (let dx = -R; dx <= R; dx++)
    for (let dz = -R; dz <= R; dz++) {
      if (Math.hypot(dx, dz) > R || opts.rnd() > 0.17 || trail.has(`${dx},${dz}`) || doors.some((q) => Math.hypot(q.dx - dx, q.dz - dz) < 3)) continue;
      try {
        const b = dim.getBlock({ x: cx + dx, y: gy, z: cz + dz });
        if (!b || !/grass_block|moss_block|podzol|dirt_with_roots/.test(b.typeId) || !b.above(1)?.isAir) continue;
        let k = opts.rnd() * opts.plants.reduce((a, q) => a + q[1], 0);
        b.above(1)?.setType((opts.plants.find((q) => (k -= q[1]) < 0) ?? opts.plants[0])[0]);
      } catch {}
      if (++n % 40 === 0) yield;
    }
}
