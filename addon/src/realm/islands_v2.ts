/**
 * v0.10 — redesenho das ilhas de recurso: maiores (r~30-36), com silhueta e
 * estrutura próprias, ruínas, santuários pequenos, pontos altos e baús
 * escondidos. Mantém o formato geral do Island (arquipelago.ts) mas com
 * geração de terreno e decoração totalmente customizadas por ilha.
 *
 * Tudo aqui é determinístico (rng(hashStr(...))) e escrito como geradores que
 * cedem (yield) com frequência para não disparar o watchdog.
 */
import { BlockVolume, Dimension, ItemStack, Vector3 } from "@minecraft/server";
import { hashStr, log, rng } from "../core/util";
import type { Island } from "./arquipelago";

// ---------------- definições das ilhas (substituem as antigas em ISLANDS) ----------------
export const NINHO: Island = {
  id: "ninho", name: "Ninho Partido", c: { x: 112, y: 128, z: -42 }, r: 34, depth: 30, kind: "recurso",
  // v0.11: bestiário próprio do Arquipélago substitui o reskin vanilla (gaivoto) — ver
  // docs/concept/bestiario_arquipelago.md. espectro_vento é roaming raro, entra com peso baixo
  // em todas as ilhas de recurso (não tem ilha fixa).
  mobs: [["gralha_tempestade", 3], ["harpia_penhasco", 1], ["brisante", 2], ["espectro_vento", 1]],
  trees: ["minecraft:birch_tree_feature"], ores: 0,
};
export const MINA: Island = {
  id: "mina", name: "Mina Flutuante", c: { x: -112, y: 118, z: -52 }, r: 36, depth: 42, kind: "recurso",
  mobs: [["sentinela_marmore", 2], ["atirador_quartzo", 2], ["escavador_automato", 1], ["espectro_vento", 1]], ores: 0,
};
export const COLMEIAS: Island = {
  id: "colmeias", name: "Ilha das Colmeias", c: { x: -22, y: 140, z: 122 }, r: 32, depth: 26, kind: "recurso",
  mobs: [["zangao_celestial", 3], ["guardia_favo", 1], ["brisante", 1], ["espectro_vento", 1]],
  trees: ["minecraft:oak_tree_with_beehive_feature", "minecraft:oak_tree_feature"], ores: 0,
};

/** duas ilhotas novas, ligadas por pontes de pedra flutuante às ilhotas vizinhas existentes */
export const RUINA1: Island = { id: "d7", name: "Ruína Suspensa", c: { x: 45, y: 112, z: 45 }, r: 8, depth: 9, kind: "decor" };
export const RUINA2: Island = { id: "d8", name: "Mirante Partido", c: { x: -55, y: 107, z: 65 }, r: 7, depth: 8, kind: "decor" };
export const NEW_ISLANDS: Island[] = [RUINA1, RUINA2];
/** pares [ilhota A, ilhota B] a ligar por ponte de pedra flutuante (só entre ilhotas pequenas, já existentes) */
export const BRIDGE_PAIRS: [string, Vector3, string, Vector3][] = [
  ["d1", { x: 30, y: 110, z: 40 }, "d7", RUINA1.c],
  ["d4", { x: -45, y: 105, z: 70 }, "d8", RUINA2.c],
];

// ---------------- utilitários compartilhados ----------------
function edgeFactor(a: number, ph: number, jag: number, jag2: number, jag3: number) {
  return 1 + jag * Math.sin(a * 3 + ph) + jag2 * Math.sin(a * 7 + ph * 2) + jag3 * Math.sin(a * 11 - ph);
}

function placeChest(dim: Dimension, pos: Vector3, items: [string, number][], r: ReturnType<typeof rng>) {
  try {
    dim.setBlockType(pos, "minecraft:chest");
    const b = dim.getBlock(pos);
    const inv = b?.getComponent("minecraft:inventory")?.container;
    if (!inv) return;
    const slots = [...items];
    for (let i = slots.length - 1; i > 0; i--) {
      const j = r.int(0, i);
      [slots[i], slots[j]] = [slots[j], slots[i]];
    }
    let slot = 0;
    for (const [id, amt] of slots) {
      try {
        inv.setItem(slot++, new ItemStack(id, amt));
      } catch {}
    }
  } catch (e) {
    log("baú falhou", String(e));
  }
}

interface Peak {
  dx: number;
  dz: number;
  h: number;
  rad: number;
}

function makePeaks(is: Island, tag: string, n: number, hLo: number, hHi: number, radLo: number, radHi: number, spread = 0.6): Peak[] {
  const r = rng(hashStr(is.id + ":" + tag));
  const m = Math.round(is.r * spread);
  return Array.from({ length: n }, () => ({
    dx: r.int(-m, m),
    dz: r.int(-m, m),
    h: r.int(hLo, hHi),
    rad: r.int(radLo, radHi),
  }));
}

function peakBump(dx: number, dz: number, peaks: Peak[]) {
  let s = 0;
  for (const pk of peaks) {
    const dd = Math.hypot(dx - pk.dx, dz - pk.dz);
    if (dd < pk.rad * 2.4) s += pk.h * Math.exp(-(dd * dd) / (2 * pk.rad * pk.rad));
  }
  return s;
}

// ======================================================================
// NINHO PARTIDO — falésias altas, picos quebrados, ninhos gigantes
// ======================================================================
function* ninhoTerrain(dim: Dimension, is: Island, peaks: Peak[]): Generator<void, void, void> {
  const seed = hashStr(is.id);
  const ph = (seed % 1000) / 159;
  const R = Math.ceil(is.r * 1.25);
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const a = Math.atan2(dz, dx);
      const edge = edgeFactor(a, ph, 0.22, 0.12, 0.06);
      const d = Math.hypot(dx, dz) / is.r;
      if (d > edge) continue;
      const base = 1.6 * Math.sin(dx * 0.22 + ph) * Math.cos(dz * 0.19 - ph);
      const bump = base + peakBump(dx, dz, peaks);
      const top = is.c.y + Math.round(bump);
      const k = 1 - d / edge;
      const noise = ((Math.sin(dx * 1.7 + ph) + Math.cos(dz * 1.3 - ph)) * 0.5 + 1) * 2;
      const depth = Math.max(1, Math.round(is.depth * Math.pow(k, 0.6) + noise));
      const bottom = top - depth;
      const x = is.c.x + dx, z = is.c.z + dz;
      const cliffy = bump > 7;
      const under = cliffy ? "minecraft:cobblestone" : "fendas:cloudstone";
      const topBlk = cliffy ? (Math.floor(Math.abs(dx * 3 + dz)) % 4 === 0 ? "minecraft:mossy_cobblestone" : "minecraft:stone") : "fendas:celestial_turf";
      if (bottom <= top - 4) dim.fillBlocks(new BlockVolume({ x, y: bottom, z }, { x, y: top - 4, z }), "fendas:cloudstone");
      dim.fillBlocks(new BlockVolume({ x, y: Math.max(bottom, top - 3), z }, { x, y: top - 1, z }), under);
      dim.setBlockType({ x, y: top, z }, topBlk);
      if (++n % 30 === 0) yield;
    }
  }
}

function topYAt(dim: Dimension, x: number, z: number, fallback: number) {
  try {
    const b = dim.getTopmostBlock({ x, z });
    if (b) return b.y;
  } catch {}
  return fallback;
}

function* ninhoFeatures(dim: Dimension, is: Island, peaks: Peak[]): Generator<void, void, void> {
  const r = rng(hashStr(is.id + ":feat"));
  let n = 0;
  // ninhos gigantes + ovos no topo dos 3 maiores picos
  const top3 = [...peaks].sort((p, q) => q.h - p.h).slice(0, 3);
  for (const pk of top3) {
    const cx = is.c.x + pk.dx, cz = is.c.z + pk.dz;
    const cy = topYAt(dim, cx, cz, is.c.y);
    const rad = Math.min(5, Math.max(3, Math.round(pk.rad * 0.6)));
    for (let dx = -rad; dx <= rad; dx++) {
      for (let dz = -rad; dz <= rad; dz++) {
        const dd = Math.hypot(dx, dz);
        if (dd > rad) continue;
        const x = cx + dx, z = cz + dz;
        const y = topYAt(dim, x, z, cy);
        if (dd > rad - 1.3) dim.setBlockType({ x, y, z }, "minecraft:hay_block");
        else if (y === cy || Math.abs(y - cy) <= 2) dim.setBlockType({ x, y, z }, "minecraft:dirt");
        if (++n % 25 === 0) yield;
      }
    }
    // ovos + penas no fundo do ninho
    for (let i = 0; i < 3; i++) {
      const a = r.next() * Math.PI * 2;
      const rr = r.next() * (rad - 1.5);
      const x = cx + Math.round(Math.cos(a) * rr), z = cz + Math.round(Math.sin(a) * rr);
      try {
        dim.setBlockType({ x, y: cy + 1, z }, "minecraft:turtle_egg");
      } catch {}
    }
    for (let i = 0; i < 4; i++) {
      const a = r.next() * Math.PI * 2;
      const rr = r.next() * rad;
      const x = cx + Math.round(Math.cos(a) * rr), z = cz + Math.round(Math.sin(a) * rr);
      try {
        dim.setBlockType({ x, y: cy + 1, z }, "minecraft:white_carpet");
      } catch {}
    }
    yield;
  }
  // arcos de pedra quebrados espalhados pela borda
  const archCount = 4;
  for (let i = 0; i < archCount; i++) {
    const a = (i / archCount) * Math.PI * 2 + r.next();
    const rr = is.r * (0.55 + r.next() * 0.3);
    const cx = is.c.x + Math.round(Math.cos(a) * rr), cz = is.c.z + Math.round(Math.sin(a) * rr);
    const cy = topYAt(dim, cx, cz, is.c.y) + 1;
    const dirX = -Math.sin(a), dirZ = Math.cos(a); // perpendicular — vão do arco
    const w = 3;
    const broken = r.chance(0.6);
    for (let h = 0; h < 5; h++) {
      for (const s of [-1, 1]) {
        const x = Math.round(cx + dirX * w * s), z = Math.round(cz + dirZ * w * s);
        dim.setBlockType({ x, y: cy + h, z }, "minecraft:cobblestone_wall");
      }
    }
    if (!broken) {
      for (let s = -1; s <= 1; s++) {
        const x = Math.round(cx + dirX * w * s * 0.6), z = Math.round(cz + dirZ * w * s * 0.6);
        dim.setBlockType({ x, y: cy + 5, z }, "minecraft:mossy_cobblestone");
      }
    } else {
      // só meio arco — a outra metade caiu
      const x = Math.round(cx + dirX * w * -0.4), z = Math.round(cz + dirZ * w * -0.4);
      dim.setBlockType({ x, y: cy + 5, z }, "minecraft:mossy_cobblestone");
    }
    yield;
  }
  // montes de penas pelo chão (visual + marcador de exploração)
  for (let i = 0; i < 10; i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.85;
    const x = is.c.x + Math.round(Math.cos(a) * rr), z = is.c.z + Math.round(Math.sin(a) * rr);
    const y = topYAt(dim, x, z, is.c.y);
    try {
      dim.setBlockType({ x, y: y + 1, z }, r.chance(0.5) ? "minecraft:white_carpet" : "fendas:feather_grass");
    } catch {}
    if (++n % 20 === 0) yield;
  }
  // baú escondido numa fenda sob o pico mais alto
  const summit = top3[0];
  if (summit) {
    const cx = is.c.x + summit.dx, cz = is.c.z + summit.dz;
    const cy = topYAt(dim, cx, cz, is.c.y);
    const chestPos = { x: cx + 2, y: cy - 3, z: cz + 1 };
    try {
      dim.fillBlocks(new BlockVolume({ x: chestPos.x - 1, y: chestPos.y, z: chestPos.z - 1 }, { x: chestPos.x + 1, y: chestPos.y + 2, z: chestPos.z + 1 }), "minecraft:air");
    } catch {}
    placeChest(dim, chestPos, [
      ["minecraft:feather", 12], ["minecraft:string", 6], ["minecraft:arrow", 16],
      ["minecraft:emerald", 3], ["minecraft:bone", 4],
    ], r);
  }
  yield;
}

export function* buildNinho(dim: Dimension, is: Island): Generator<void, void, void> {
  const peaks = makePeaks(is, "peaks", 6, 14, 26, 5, 9, 0.55);
  yield* ninhoTerrain(dim, is, peaks);
  yield* ninhoFeatures(dim, is, peaks);
  yield* flourish(dim, is);
}

// ======================================================================
// MINA FLUTUANTE — ilha rochosa com entrada de mina, túneis, trilhos e minérios
// ======================================================================
const MINA_ORES = [
  "minecraft:coal_ore", "minecraft:coal_ore", "minecraft:iron_ore", "minecraft:iron_ore",
  "minecraft:copper_ore", "minecraft:gold_ore", "minecraft:lapis_ore", "minecraft:redstone_ore", "minecraft:diamond_ore",
];

function* minaTerrain(dim: Dimension, is: Island, peaks: Peak[]): Generator<void, void, void> {
  const seed = hashStr(is.id);
  const ph = (seed % 1000) / 159;
  const R = Math.ceil(is.r * 1.25);
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const a = Math.atan2(dz, dx);
      const edge = edgeFactor(a, ph, 0.18, 0.1, 0.05);
      const d = Math.hypot(dx, dz) / is.r;
      if (d > edge) continue;
      const base = 1.1 * Math.sin(dx * 0.2 + ph) * Math.cos(dz * 0.24 - ph);
      const bump = base + peakBump(dx, dz, peaks);
      const top = is.c.y + Math.round(bump);
      const k = 1 - d / edge;
      const noise = ((Math.sin(dx * 1.5 + ph) + Math.cos(dz * 1.4 - ph)) * 0.5 + 1) * 2.5;
      const depth = Math.max(1, Math.round(is.depth * Math.pow(k, 0.55) + noise));
      const bottom = top - depth;
      const x = is.c.x + dx, z = is.c.z + dz;
      // corpo rochoso espesso para caber os túneis
      if (bottom <= top - 3) dim.fillBlocks(new BlockVolume({ x, y: bottom, z }, { x, y: top - 3, z }), "minecraft:tuff");
      dim.fillBlocks(new BlockVolume({ x, y: Math.max(bottom, top - 2), z }, { x, y: top - 1, z }), "minecraft:stone");
      const topBlk = bump > 6 ? "minecraft:andesite" : d > edge * 0.8 ? "fendas:celestial_turf" : "minecraft:stone";
      dim.setBlockType({ x, y: top, z }, topBlk);
      if (++n % 30 === 0) yield;
    }
  }
}

function* carveTunnel(dim: Dimension, pts: Vector3[], rad: number, lanternEvery: number): Generator<void, void, void> {
  let step = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1];
    const d = Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z);
    const steps = Math.max(1, Math.round(d));
    for (let s = 0; s <= steps; s++) {
      const t = s / steps;
      const px = a.x + (b.x - a.x) * t, py = a.y + (b.y - a.y) * t, pz = a.z + (b.z - a.z) * t;
      const cx = Math.round(px), cy = Math.round(py), cz = Math.round(pz);
      for (let ox = -rad; ox <= rad; ox++)
        for (let oy = -rad; oy <= rad + 1; oy++)
          for (let oz = -rad; oz <= rad; oz++) {
            if (ox * ox + oy * oy + oz * oz > rad * rad + 1) continue;
            try {
              dim.setBlockType({ x: cx + ox, y: cy + oy, z: cz + oz }, "minecraft:air");
            } catch {}
          }
      // piso de madeira/trilho
      try {
        dim.setBlockType({ x: cx, y: cy - rad, z: cz }, "minecraft:spruce_planks");
      } catch {}
      if (step % lanternEvery === 0) {
        try {
          dim.setBlockType({ x: cx + rad, y: cy, z: cz }, "minecraft:lantern");
        } catch {}
      }
      if (step % 3 === 0) {
        try {
          dim.setBlockType({ x: cx, y: cy - rad + 1, z: cz }, "minecraft:rail");
        } catch {}
      }
      step++;
      if (step % 14 === 0) yield;
    }
  }
}

function* minaFeatures(dim: Dimension, is: Island, peaks: Peak[]): Generator<void, void, void> {
  const r = rng(hashStr(is.id + ":feat"));
  // entrada na borda, voltada para o Santuário (direção -x,-z aproximada do layout)
  const entAngle = Math.atan2(is.c.z - 0, is.c.x - 0) + Math.PI; // aponta pra dentro, de volta ao centro
  const ex = is.c.x + Math.round(Math.cos(entAngle) * is.r * 0.82);
  const ez = is.c.z + Math.round(Math.sin(entAngle) * is.r * 0.82);
  const ey = topYAt(dim, ex, ez, is.c.y) - 2;
  // andaime na entrada
  for (let h = 0; h < 4; h++) {
    try {
      dim.setBlockType({ x: ex, y: ey + h, z: ez + 2 }, "minecraft:scaffolding");
      dim.setBlockType({ x: ex, y: ey + h, z: ez - 2 }, "minecraft:scaffolding");
    } catch {}
  }
  yield;
  // caminho em zigue-zague descendo até uma caverna perto do centro/fundo
  const waypoints: Vector3[] = [{ x: ex, y: ey, z: ez }];
  const legs = 5;
  for (let i = 1; i <= legs; i++) {
    const t = i / legs;
    const wx = ex + (is.c.x - ex) * t * 0.9 + r.int(-4, 4);
    const wz = ez + (is.c.z - ez) * t * 0.9 + r.int(-4, 4);
    const wy = ey - Math.round(is.depth * 0.6 * t);
    waypoints.push({ x: wx, y: wy, z: wz });
  }
  yield* carveTunnel(dim, waypoints, 2, 6);
  // câmara final (caverna de minério)
  const end = waypoints[waypoints.length - 1];
  const camR = 7;
  let n = 0;
  for (let ox = -camR; ox <= camR; ox++)
    for (let oy = -camR + 1; oy <= camR - 2; oy++)
      for (let oz = -camR; oz <= camR; oz++) {
        if (ox * ox + oy * oy + oz * oz > camR * camR) continue;
        try {
          dim.setBlockType({ x: end.x + ox, y: end.y + oy, z: end.z + oz }, "minecraft:air");
        } catch {}
        if (++n % 200 === 0) yield;
      }
  // veios de minério cravados nas paredes da câmara e do túnel
  for (let i = 0; i < 24; i++) {
    const a = r.next() * Math.PI * 2;
    const el = r.next() * Math.PI - Math.PI / 2;
    const rr = camR - r.int(0, 1);
    const x = Math.round(end.x + Math.cos(a) * Math.cos(el) * rr);
    const y = Math.round(end.y + Math.sin(el) * rr);
    const z = Math.round(end.z + Math.sin(a) * Math.cos(el) * rr);
    const ore = r.pick(MINA_ORES);
    try {
      const b = dim.getBlock({ x, y, z });
      if (b && (b.typeId === "minecraft:tuff" || b.typeId === "minecraft:stone")) b.setType(ore);
    } catch {}
    if (i % 8 === 0) yield;
  }
  // iluminação + baú de tesouro no fundo
  try {
    dim.setBlockType({ x: end.x, y: end.y + camR - 3, z: end.z }, "minecraft:lantern");
  } catch {}
  placeChest(dim, { x: end.x + 1, y: end.y - camR + 3, z: end.z }, [
    ["minecraft:raw_iron", 6], ["minecraft:raw_copper", 6], ["minecraft:raw_gold", 3],
    ["minecraft:lapis_lazuli", 8], ["minecraft:diamond", 1], ["minecraft:redstone", 6],
  ], r);
  yield;
  // veios extras espalhados pela superfície/corpo da ilha (fora do túnel)
  for (let i = 0; i < 45; i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.9;
    const dx = Math.round(Math.cos(a) * rr), dz = Math.round(Math.sin(a) * rr);
    const topY = topYAt(dim, is.c.x + dx, is.c.z + dz, is.c.y);
    const y = topY - r.int(3, Math.min(20, is.depth - 3));
    const ore = r.pick(MINA_ORES);
    for (let j = 0; j < r.int(2, 4); j++) {
      const p = { x: is.c.x + dx + r.int(-1, 1), y: y + r.int(-1, 1), z: is.c.z + dz + r.int(-1, 1) };
      try {
        const b = dim.getBlock(p);
        if (b && (b.typeId === "minecraft:tuff" || b.typeId === "minecraft:stone")) b.setType(ore);
      } catch {}
    }
    if (i % 10 === 0) yield;
  }
  // torre de vigia no pico mais alto
  const top = [...peaks].sort((p, q) => q.h - p.h)[0];
  if (top) {
    const cx = is.c.x + top.dx, cz = is.c.z + top.dz;
    const cy = topYAt(dim, cx, cz, is.c.y);
    for (let h = 1; h <= 4; h++) dim.setBlockType({ x: cx, y: cy + h, z: cz }, "minecraft:cobblestone_wall");
    dim.setBlockType({ x: cx, y: cy + 5, z: cz }, "minecraft:lantern");
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) dim.setBlockType({ x: cx + dx, y: cy + 1, z: cz + dz }, "minecraft:spruce_fence");
  }
  yield;
}

export function* buildMina(dim: Dimension, is: Island): Generator<void, void, void> {
  const peaks = makePeaks(is, "peaks", 3, 10, 18, 7, 11, 0.45);
  yield* minaTerrain(dim, is, peaks);
  yield* minaFeatures(dim, is, peaks);
  yield* flourish(dim, is);
}

// ======================================================================
// ILHA DAS COLMEIAS — campina florida, colmeias gigantes, caverna de cristal
// ======================================================================
function* colmeiasTerrain(dim: Dimension, is: Island, peaks: Peak[]): Generator<void, void, void> {
  const seed = hashStr(is.id);
  const ph = (seed % 1000) / 159;
  const R = Math.ceil(is.r * 1.25);
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const a = Math.atan2(dz, dx);
      const edge = edgeFactor(a, ph, 0.16, 0.08, 0.04);
      const d = Math.hypot(dx, dz) / is.r;
      if (d > edge) continue;
      const base = 0.9 * Math.sin(dx * 0.18 + ph) * Math.cos(dz * 0.21 - ph);
      const bump = base + peakBump(dx, dz, peaks) * 0.6; // colinas suaves, picos mais baixos
      const top = is.c.y + Math.round(bump);
      const k = 1 - d / edge;
      const noise = ((Math.sin(dx * 1.6 + ph) + Math.cos(dz * 1.2 - ph)) * 0.5 + 1) * 1.5;
      const depth = Math.max(1, Math.round(is.depth * Math.pow(k, 0.65) + noise));
      const bottom = top - depth;
      const x = is.c.x + dx, z = is.c.z + dz;
      if (bottom <= top - 4) dim.fillBlocks(new BlockVolume({ x, y: bottom, z }, { x, y: top - 4, z }), "fendas:cloudstone");
      dim.fillBlocks(new BlockVolume({ x, y: Math.max(bottom, top - 3), z }, { x, y: top - 1, z }), "fendas:cloudstone");
      dim.setBlockType({ x, y: top, z }, "fendas:celestial_turf");
      if (++n % 30 === 0) yield;
    }
  }
}

function* hiveDome(dim: Dimension, cx: number, cy: number, cz: number, rad: number): Generator<void, void, void> {
  let n = 0;
  for (let dx = -rad; dx <= rad; dx++)
    for (let dy = 0; dy <= rad; dy++)
      for (let dz = -rad; dz <= rad; dz++) {
        const dd = Math.sqrt(dx * dx + dy * dy * 1.3 + dz * dz);
        if (dd > rad || dd < rad - 1.6) continue;
        try {
          dim.setBlockType({ x: cx + dx, y: cy + dy, z: cz + dz }, "minecraft:honeycomb_block");
        } catch {}
        if (++n % 60 === 0) yield;
      }
  // "colmeias" reais embutidas na casca, com mel escorrendo
  for (const [dx, dz] of [[rad - 1, 0], [-(rad - 1), 0], [0, rad - 1], [0, -(rad - 1)]]) {
    try {
      dim.setBlockType({ x: cx + dx, y: cy + Math.round(rad * 0.5), z: cz + dz }, "minecraft:beehive");
      dim.setBlockType({ x: cx + dx, y: cy + Math.round(rad * 0.5) - 1, z: cz + dz }, "minecraft:honey_block");
    } catch {}
  }
  yield;
}

function* colmeiasFeatures(dim: Dimension, is: Island, peaks: Peak[]): Generator<void, void, void> {
  const r = rng(hashStr(is.id + ":feat"));
  const flowers = ["minecraft:poppy", "minecraft:dandelion", "minecraft:cornflower", "minecraft:oxeye_daisy", "minecraft:azure_bluet", "fendas:starflower"];
  let n = 0;
  // campina florida por toda a ilha
  for (let i = 0; i < Math.round(is.r * is.r * 0.28); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.92;
    const x = is.c.x + Math.round(Math.cos(a) * rr), z = is.c.z + Math.round(Math.sin(a) * rr);
    const y = topYAt(dim, x, z, is.c.y);
    try {
      const b = dim.getBlock({ x, y: y + 1, z });
      if (b && b.typeId === "minecraft:air") b.setType(r.chance(0.35) ? r.pick(flowers) : "fendas:feather_grass");
    } catch {}
    if (++n % 30 === 0) yield;
  }
  // colmeias gigantes nos 2 montes mais altos
  const top2 = [...peaks].sort((p, q) => q.h - p.h).slice(0, 2);
  for (const pk of top2) {
    const cx = is.c.x + pk.dx, cz = is.c.z + pk.dz;
    const cy = topYAt(dim, cx, cz, is.c.y);
    yield* hiveDome(dim, cx, cy + 1, cz, Math.max(4, Math.min(7, Math.round(pk.rad * 0.7))));
  }
  // lago de mel pequeno perto de uma colmeia
  if (top2[0]) {
    const cx = is.c.x + top2[0].dx + 6, cz = is.c.z + top2[0].dz + 6;
    const cy = topYAt(dim, cx, cz, is.c.y);
    try {
      dim.fillBlocks(new BlockVolume({ x: cx - 1, y: cy, z: cz - 1 }, { x: cx + 1, y: cy, z: cz + 1 }), "minecraft:honey_block");
    } catch {}
  }
  yield;
  // caverna de cristal num flanco da ilha
  const ca = r.next() * Math.PI * 2;
  const crx = is.c.x + Math.round(Math.cos(ca) * is.r * 0.55);
  const crz = is.c.z + Math.round(Math.sin(ca) * is.r * 0.55);
  const topCr = topYAt(dim, crx, crz, is.c.y);
  const cry = topCr - r.int(5, 8);
  const camR = 6;
  n = 0;
  for (let ox = -camR; ox <= camR; ox++)
    for (let oy = -camR; oy <= camR; oy++)
      for (let oz = -camR; oz <= camR; oz++) {
        const dd = Math.hypot(ox, oy, oz);
        if (dd > camR) continue;
        const p = { x: crx + ox, y: cry + oy, z: crz + oz };
        try {
          if (dd > camR - 1.4) dim.setBlockType(p, r.chance(0.3) ? "minecraft:amethyst_block" : "minecraft:calcite");
          else dim.setBlockType(p, "minecraft:air");
        } catch {}
        if (++n % 150 === 0) yield;
      }
  for (let i = 0; i < 10; i++) {
    const a = r.next() * Math.PI * 2;
    const el = r.next() * Math.PI - Math.PI / 2;
    const rr = camR - 2;
    const p = {
      x: Math.round(crx + Math.cos(a) * Math.cos(el) * rr),
      y: Math.round(cry + Math.sin(el) * rr),
      z: Math.round(crz + Math.sin(a) * Math.cos(el) * rr),
    };
    try {
      dim.setBlockType(p, r.chance(0.4) ? "minecraft:large_amethyst_bud" : "minecraft:medium_amethyst_bud");
    } catch {}
  }
  // entrada iluminada + baú de mel/cristal
  try {
    dim.setBlockType({ x: crx, y: cry + camR - 2, z: crz }, "minecraft:glowstone");
  } catch {}
  placeChest(dim, { x: crx, y: cry - 1, z: crz }, [
    ["minecraft:honeycomb", 6], ["minecraft:honey_bottle", 4], ["minecraft:amethyst_shard", 6],
    ["minecraft:glow_berries", 8],
  ], r);
  yield;
}

export function* buildColmeias(dim: Dimension, is: Island): Generator<void, void, void> {
  const peaks = makePeaks(is, "peaks", 3, 8, 13, 6, 10, 0.45);
  yield* colmeiasTerrain(dim, is, peaks);
  yield* colmeiasFeatures(dim, is, peaks);
  yield* flourish(dim, is);
}

// ======================================================================
// decoração compartilhada (grama-de-pena / flor-estelar / cristais soltos)
// — mesma lógica de decorateFlourish() de arquipelago.ts, duplicada aqui
// para não criar dependência circular em tempo de execução.
// ======================================================================
function* flourish(dim: Dimension, is: Island): Generator<void, void, void> {
  const r = rng(hashStr(is.id + ":flourish2"));
  let n = 0;
  for (let i = 0; i < Math.round(is.r * 0.6); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.85;
    const dx = Math.round(Math.cos(a) * rr), dz = Math.round(Math.sin(a) * rr);
    const x = is.c.x + dx, z = is.c.z + dz;
    const y = topYAt(dim, x, z, is.c.y);
    try {
      const b = dim.getBlock({ x, y: y + 1, z });
      if (b && b.typeId === "minecraft:air") b.setType(r.chance(0.3) ? "fendas:starflower" : "fendas:feather_grass");
    } catch {}
    if (++n % 20 === 0) yield;
  }
  for (let i = 0; i < Math.max(2, Math.round(is.r / 5)); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.9;
    const dx = Math.round(Math.cos(a) * rr), dz = Math.round(Math.sin(a) * rr);
    const x = is.c.x + dx, z = is.c.z + dz;
    const topY = topYAt(dim, x, z, is.c.y);
    const y = topY - is.depth - 2 - Math.floor(r.next() * 4);
    try {
      dim.setBlockType({ x, y, z }, "fendas:cloud_block");
    } catch {}
    if (++n % 10 === 0) yield;
  }
}

// ======================================================================
// ilhotas de ruína novas + pontes de pedra flutuante entre ilhotas
// ======================================================================
export function* buildRuinIslet(dim: Dimension, is: Island): Generator<void, void, void> {
  const seed = hashStr(is.id);
  const ph = (seed % 1000) / 159;
  const r = rng(hashStr(is.id + ":feat"));
  const R = Math.ceil(is.r * 1.25);
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const a = Math.atan2(dz, dx);
      const edge = edgeFactor(a, ph, 0.18, 0.1, 0);
      const d = Math.hypot(dx, dz) / is.r;
      if (d > edge) continue;
      const top = is.c.y + Math.round(0.8 * Math.sin(dx * 0.4 + ph));
      const k = 1 - d / edge;
      const depth = Math.max(1, Math.round(is.depth * Math.pow(k, 0.7)));
      const bottom = top - depth;
      const x = is.c.x + dx, z = is.c.z + dz;
      if (bottom <= top - 3) dim.fillBlocks(new BlockVolume({ x, y: bottom, z }, { x, y: top - 3, z }), "fendas:cloudstone");
      dim.fillBlocks(new BlockVolume({ x, y: Math.max(bottom, top - 2), z }, { x, y: top - 1, z }), "minecraft:mossy_stone_bricks");
      dim.setBlockType({ x, y: top, z }, "fendas:celestial_turf");
      if (++n % 30 === 0) yield;
    }
  }
  // ruína: 3 colunas quebradas + um baú escondido sob os destroços
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * Math.PI * 2;
    const cx = is.c.x + Math.round(Math.cos(a) * is.r * 0.45);
    const cz = is.c.z + Math.round(Math.sin(a) * is.r * 0.45);
    const cy = topYAt(dim, cx, cz, is.c.y);
    const h = r.int(1, 4);
    for (let y = 1; y <= h; y++) {
      try {
        dim.setBlockType({ x: cx, y: cy + y, z: cz }, "minecraft:mossy_stone_bricks");
      } catch {}
    }
    try {
      dim.setBlockType({ x: cx, y: cy + h + 1, z: cz }, "minecraft:stone_brick_slab");
    } catch {}
  }
  const chestPos = { x: is.c.x, y: topYAt(dim, is.c.x, is.c.z, is.c.y) + 1, z: is.c.z };
  placeChest(dim, chestPos, [["minecraft:emerald", 4], ["minecraft:iron_ingot", 5], ["minecraft:experience_bottle", 3]], r);
  yield;
}

/** ponte de pedras flutuantes entre duas ilhotas próximas (puramente visual/exploração) */
export function* buildBridge(dim: Dimension, a: Vector3, b: Vector3): Generator<void, void, void> {
  const d = Math.hypot(b.x - a.x, b.z - a.z);
  const steps = Math.max(2, Math.round(d / 2.5));
  let n = 0;
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const x = Math.round(a.x + (b.x - a.x) * t);
    const z = Math.round(a.z + (b.z - a.z) * t);
    const y = Math.round(a.y + (b.y - a.y) * t - Math.sin(t * Math.PI) * 3); // leve arco pra baixo no meio
    try {
      dim.setBlockType({ x, y, z }, "fendas:cloudstone_bricks");
      if (i % 2 === 0) dim.setBlockType({ x, y: y + 1, z }, "minecraft:chain");
    } catch {}
    if (++n % 8 === 0) yield;
  }
}

export const ISLAND_BUILDERS: Record<string, (dim: Dimension, is: Island) => Generator<void, void, void>> = {
  ninho: buildNinho,
  mina: buildMina,
  colmeias: buildColmeias,
  d7: buildRuinIslet,
  d8: buildRuinIslet,
};
