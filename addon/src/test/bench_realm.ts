/**
 * Protótipo de benchmark do Motor de Reino (0.12, docs/concept/motor_de_reino.md).
 * Gera N "ilhas de ruído" numa área bem longe de qualquer ilha real do Arquipélago
 * (ver BENCH_X/BENCH_Z — não é a mesma zona de testzone.ts, pra não disputar ticking
 * area com outros sims), usando EXATAMENTE o padrão já validado em produção:
 * system.runJob + yield periódico (ver buildIsland em realm/arquipelago.ts) dentro de
 * UMA ticking area cobrindo todo o lote.
 *
 * Mede, por fatia de job (cada retomada do generator pelo scheduler):
 *  - blocos colocados desde a fatia anterior
 *  - ticks do servidor decorridos desde a fatia anterior
 *  - ms de relógio (Date.now()) desde a fatia anterior
 * e agrega em blocos/tick e ms/fatia no fim, por forma de geração (fillBlocks em
 * colunas vs. setBlock por voxel) — ver seção "Plano de benchmark" no doc.
 *
 * Só teste: nunca chamado fora de scriptevent. Disparo:
 *   scriptevent fendas:benchrealm [N] [modo]
 *   N    = número de ilhas (padrão 12)
 *   modo = "fill" (colunas com fillBlocks, como o gerador real) ou
 *          "voxel" (setBlock por bloco, pra comparar custo) — padrão "fill"
 */
import { BlockVolume, Dimension, Vector3, system, world } from "@minecraft/server";
import { DIM_ARQ, hashStr, log, rng } from "../core/util";

// Bem longe de qualquer ilha real (c.x/c.z das ilhas ficam todas em ±150) e da
// zona de teste do overworld (testzone.ts usa x/z=60000, mas noutra dimensão) —
// usamos uma esquina só do benchmark pra nunca colidir com sims paralelos.
const BENCH_X = 300000;
const BENCH_Z = -300000;
const BENCH_Y = 120;

interface Sample {
  tick: number;
  t: number; // Date.now()
  blocks: number; // total acumulado até esta fatia
}

/** forma da ilha de teste: SDF de disco com ruído 2D barato (senoides), igual em
 *  espírito ao column() de realm/arquipelago.ts — não precisa ser bonito, só
 *  representativo do custo de avaliar a forma por coluna. */
function islandColumn(seed: number, dx: number, dz: number, r: number, depth: number) {
  const ph = (seed % 1000) / 159;
  const d = Math.hypot(dx, dz) / r;
  const a = Math.atan2(dz, dx);
  const edge = 1 + 0.15 * Math.sin(a * 3 + ph) + 0.07 * Math.sin(a * 7 + ph * 2);
  if (d > edge) return undefined;
  const bump = Math.round(1.6 * Math.sin(dx * 0.3 + ph) * Math.cos(dz * 0.26 - ph));
  const top = BENCH_Y + bump;
  const k = 1 - d / edge;
  const noise = ((Math.sin(dx * 1.6 + ph) + Math.cos(dz * 1.2 - ph)) * 0.5 + 1) * 1.4;
  const dep = Math.max(1, Math.round(depth * Math.pow(k, 0.65) + noise));
  return { top, bottom: top - dep };
}

/** gera uma ilha com fillBlocks por coluna (o padrão de produção: 1 fill para o
 *  corpo + 1 fill para a camada superficial por coluna, igual buildIsland()). */
function* genIslandFill(dim: Dimension, cx: number, cz: number, r: number, depth: number, seed: number, onBlocks: (n: number) => void): Generator<void, void, void> {
  const R = Math.ceil(r * 1.2);
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const col = islandColumn(seed, dx, dz, r, depth);
      if (!col) continue;
      const x = cx + dx;
      const z = cz + dz;
      const { top, bottom } = col;
      if (bottom <= top - 2) {
        dim.fillBlocks(new BlockVolume({ x, y: bottom, z }, { x, y: top - 2, z }), "fendas:cloudstone");
        onBlocks(top - 2 - bottom + 1);
      }
      dim.fillBlocks(new BlockVolume({ x, y: Math.max(bottom, top - 1), z }, { x, y: top - 1, z }), "fendas:cloudstone_bricks");
      onBlocks(1);
      dim.setBlockType({ x, y: top, z }, "fendas:celestial_turf");
      onBlocks(1);
      if (++n % 40 === 0) yield;
    }
  }
}

/** mesma forma, mas voxel a voxel com setBlockType — pra medir o custo de NÃO
 *  usar fillBlocks (comparação pedida no plano de benchmark do doc). */
function* genIslandVoxel(dim: Dimension, cx: number, cz: number, r: number, depth: number, seed: number, onBlocks: (n: number) => void): Generator<void, void, void> {
  const R = Math.ceil(r * 1.2);
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const col = islandColumn(seed, dx, dz, r, depth);
      if (!col) continue;
      const x = cx + dx;
      const z = cz + dz;
      const { top, bottom } = col;
      for (let y = bottom; y <= top; y++) {
        const id = y >= top ? "fendas:celestial_turf" : y >= top - 1 ? "fendas:cloudstone_bricks" : "fendas:cloudstone";
        dim.setBlockType({ x, y, z }, id);
        onBlocks(1);
        if (++n % 40 === 0) yield;
      }
    }
  }
}

function* genLot(dim: Dimension, count: number, mode: "fill" | "voxel", samples: Sample[]): Generator<void, void, void> {
  let total = 0;
  const onBlocks = (n: number) => (total += n);
  const r0 = rng(hashStr("benchrealm:" + count + ":" + mode));
  const spacing = 40;
  const perRow = Math.max(1, Math.ceil(Math.sqrt(count)));
  for (let i = 0; i < count; i++) {
    const gx = i % perRow;
    const gz = Math.floor(i / perRow);
    const cx = BENCH_X + gx * spacing;
    const cz = BENCH_Z + gz * spacing;
    const seed = hashStr("benchrealm_island:" + i);
    const r = 10 + (r0.int(0, 6) % 7); // 10..16, representativo das ilhotas "decor"
    const depth = 14;
    const gen = mode === "fill" ? genIslandFill(dim, cx, cz, r, depth, seed, onBlocks) : genIslandVoxel(dim, cx, cz, r, depth, seed, onBlocks);
    for (const _ of gen) {
      samples.push({ tick: system.currentTick, t: Date.now(), blocks: total });
      yield;
    }
    samples.push({ tick: system.currentTick, t: Date.now(), blocks: total });
    yield;
  }
}

function summarize(samples: Sample[], count: number, mode: string) {
  if (samples.length < 2) {
    log(`[benchrealm] sem amostras suficientes (modo=${mode})`);
    return;
  }
  const t0 = samples[0].t;
  const tEnd = samples[samples.length - 1].t;
  const totalBlocks = samples[samples.length - 1].blocks;
  const tick0 = samples[0].tick;
  const tickEnd = samples[samples.length - 1].tick;
  const wallMs = tEnd - t0;
  const ticksUsed = Math.max(1, tickEnd - tick0);

  // agrega por fatia de job: cada amostra é uma retomada do generator (1 yield).
  // ms/fatia = tempo de relógio entre uma retomada e a anterior (inclui o tempo que
  // o scheduler deixou a fatia rodar MAIS o tempo até a próxima tick ser processada,
  // então é um limite superior do custo real da fatia, não um valor exato — ver
  // ressalva no doc).
  let maxSliceMs = 0;
  let sumSliceMs = 0;
  let maxBlocksPerTick = 0;
  const perTickBlocks = new Map<number, number>();
  let prevBlocks = 0;
  for (let i = 1; i < samples.length; i++) {
    const dt = samples[i].t - samples[i - 1].t;
    sumSliceMs += dt;
    if (dt > maxSliceMs) maxSliceMs = dt;
    const dBlocks = samples[i].blocks - prevBlocks;
    prevBlocks = samples[i].blocks;
    const tk = samples[i].tick;
    perTickBlocks.set(tk, (perTickBlocks.get(tk) ?? 0) + dBlocks);
  }
  for (const v of perTickBlocks.values()) if (v > maxBlocksPerTick) maxBlocksPerTick = v;
  const avgSliceMs = sumSliceMs / (samples.length - 1);
  const avgBlocksPerTick = totalBlocks / ticksUsed;
  const blocksPerSec = wallMs > 0 ? (totalBlocks / wallMs) * 1000 : 0;

  log(`[benchrealm] modo=${mode} ilhas=${count}`);
  log(`[benchrealm]   blocos totais=${totalBlocks} fatias(yields)=${samples.length} ticks=${ticksUsed} parede=${wallMs}ms`);
  log(`[benchrealm]   blocos/s=${blocksPerSec.toFixed(0)} blocos/tick(média)=${avgBlocksPerTick.toFixed(1)} blocos/tick(pico)=${maxBlocksPerTick}`);
  log(`[benchrealm]   ms/fatia(média)=${avgSliceMs.toFixed(2)} ms/fatia(pico)=${maxSliceMs.toFixed(2)}`);
}

async function withBenchArea(dim: Dimension, count: number, fn: () => Promise<void>) {
  const tam = world.tickingAreaManager;
  const id = "fendas_benchrealm";
  const perRow = Math.max(1, Math.ceil(Math.sqrt(count)));
  const rows = Math.ceil(count / perRow);
  const R = 24;
  const from = { x: BENCH_X - R, y: BENCH_Y - 40, z: BENCH_Z - R };
  const to = { x: BENCH_X + perRow * 40 + R, y: BENCH_Y + 40, z: BENCH_Z + rows * 40 + R };
  try {
    if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
    if (!tam.hasCapacity({ dimension: dim, from, to })) {
      log("[benchrealm] ÁREA SEM CAPACIDADE — reduza N ou o espaçamento (ver maxChunkCount no doc)");
    }
    await Promise.race([tam.createTickingArea(id, { dimension: dim, from, to }), new Promise<void>((r) => system.runTimeout(() => r(), 400))]);
  } catch (e) {
    log("[benchrealm] ticking area falhou", String(e));
  }
  try {
    await fn();
  } finally {
    try {
      tam.removeTickingArea(id);
    } catch {}
  }
}

function awaitBenchJob(gen: Generator<void, void, void>): Promise<void> {
  return new Promise((resolve) => {
    function* wrap() {
      try {
        yield* gen;
      } catch (e) {
        log("[benchrealm] erro no job:", String(e));
      }
      resolve();
    }
    system.runJob(wrap());
  });
}

export async function runBenchRealm(count: number, mode: "fill" | "voxel"): Promise<void> {
  log(`===== BENCH (realm) modo=${mode} ilhas=${count} =====`);
  const dim = world.getDimension(DIM_ARQ);
  const samples: Sample[] = [];
  const t0 = Date.now();
  await withBenchArea(dim, count, async () => {
    if (!dim.isChunkLoaded({ x: BENCH_X, y: BENCH_Y, z: BENCH_Z })) {
      log("[benchrealm] área de benchmark não carregou (chunk não ticando) — abortando");
      return;
    }
    await awaitBenchJob(genLot(dim, count, mode, samples));
  });
  summarize(samples, count, mode);
  log(`===== BENCH (realm) concluído em ${((Date.now() - t0) / 1000).toFixed(1)}s =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id !== "fendas:benchrealm") return;
  const parts = (ev.message ?? "").trim().split(/\s+/).filter(Boolean);
  const count = parts[0] ? Math.max(1, Math.min(200, parseInt(parts[0], 10) || 12)) : 12;
  const mode = parts[1] === "voxel" ? "voxel" : "fill";
  void runBenchRealm(count, mode);
});
