/**
 * Testes das dungeons procedurais do Overworld e das grandes estruturas raras (v0.11):
 * world/dungeons.ts (4 temas + sala de chefe/respawn/descoberta) e world/castles.ts
 * (Castelo em Ruínas, Forte de Bandidos, Torre do Mago). Disparo: scriptevent fendas:simdungeon
 * SÓ no mundo de teste (usa SimulatedPlayer, como test/sim.ts / sim_mundo_vivo.ts).
 */
import { materialDoChefe } from "../realm/armaduras";
import { BlockVolume, Dimension, Entity, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { living, log } from "../core/util";
import { forceGenerateStructure, clearForceSites } from "../world/placement";
import { LAR_ESPECIAIS, bossSiteIdForTag, bossSiteOf, bossSiteNearXZ, chestCountNear, isBossConquered } from "../world/dungeons";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} [dungeon] ${name}${extra ? " — " + extra : ""}`);
}

async function sim(name: string, x: number, z: number): Promise<Player> {
  const ow = world.getDimension("overworld");
  const top = ow.getTopmostBlock({ x, z });
  const p = spawnSimulatedPlayer({ dimension: ow, x: x + 0.5, y: (top?.y ?? 80) + 2, z: z + 0.5 }, name, GameMode.Survival);
  await wait(30);
  return p as unknown as Player;
}

// ---------------- contagem de blocos (proxy de "sala"/"baú" sem depender do estado interno) ----------------
function countBlocks(dim: Dimension, c: Vector3, rXZ: number, yFrom: number, yTo: number, matches: (id: string) => boolean, stepXZ = 2, stepY = 1): number {
  let n = 0;
  const cx = Math.floor(c.x);
  const cz = Math.floor(c.z);
  for (let x = cx - rXZ; x <= cx + rXZ; x += stepXZ) {
    for (let z = cz - rXZ; z <= cz + rXZ; z += stepXZ) {
      for (let y = yFrom; y <= yTo; y += stepY) {
        try {
          const id = dim.getBlock({ x, y, z })?.typeId;
          if (id && matches(id)) n++;
        } catch {}
      }
    }
  }
  return n;
}
function countEntitiesTag(dim: Dimension, c: Vector3, r: number, tagPrefix: string): number {
  try {
    return dim.getEntities({ location: c, maxDistance: r }).filter((e) => e.getTags().some((t) => t.startsWith(tagPrefix))).length;
  } catch {
    return 0;
  }
}

// ---------------- dump visual (ASCII top-down + cortes verticais) para PIL fora do jogo ----------------
function charFor(id: string): string {
  if (id === "minecraft:air") return ".";
  if (id.includes("chest") || id.includes("dispenser") || id.includes("lectern") || id.includes("barrel")) return "C";
  if (id.includes("lava") || id.includes("magma")) return "!";
  if (id.includes("ladder")) return "d";
  if (id.includes("water")) return "~";
  if (id.includes("lantern") || id.includes("shroomlight") || id.includes("glowstone") || id.includes("end_rod") || id.includes("torch")) return "*";
  if (id.includes("ice") || id.includes("snow")) return "n";
  if (id.includes("sand") || id.includes("terracotta")) return "s";
  if (id.includes("mud") || id.includes("mossy") || id.includes("vine")) return "m";
  if (id.includes("purpur") || id.includes("quartz") || id.includes("amethyst")) return "A";
  if (id.includes("wool") || id.includes("log") || id.includes("planks")) return "w";
  if (id.includes("fence") || id.includes("bars") || id.includes("wall")) return "|";
  if (id.includes("dirt") || id.includes("grass_block") || id.includes("podzol") || id.includes("mycelium") || id.includes("coarse_dirt")) return "g";
  if (id.includes("gravel") || id.includes("clay")) return "a";
  if (id.includes("_ore")) return "o";
  if (id.includes("granite") || id.includes("diorite") || id.includes("andesite") || id.includes("calcite") || id.includes("tuff") || id.includes("dripstone") || id.includes("raw_")) return "r";
  if (id.includes("stone") || id.includes("deepslate") || id.includes("cobble")) return "#";
  return "?";
}
function dumpSlice(label: string, dim: Dimension, c: Vector3, rXZ: number, y: number, horiz: boolean, axis: "X" | "Z") {
  let row = "";
  const cx = Math.floor(c.x);
  const cz = Math.floor(c.z);
  if (horiz) {
    for (let dz = -rXZ; dz <= rXZ; dz++) {
      row = "";
      for (let dx = -rXZ; dx <= rXZ; dx++) {
        let id = "minecraft:air";
        try {
          id = dim.getBlock({ x: cx + dx, y, z: cz + dz })?.typeId ?? "minecraft:air";
        } catch {}
        row += charFor(id);
      }
      log(`DDUMP plan ${label}_y${y} ${dz} ${row}`);
    }
  } else {
    for (let dy = 20; dy >= -34; dy--) {
      row = "";
      for (let d = -rXZ; d <= rXZ; d++) {
        let id = "minecraft:air";
        try {
          id = dim.getBlock(axis === "X" ? { x: cx + d, y: c.y + dy, z: cz } : { x: cx, y: c.y + dy, z: cz + d })?.typeId ?? "minecraft:air";
        } catch {}
        row += charFor(id);
      }
      log(`DDUMP slice${axis} ${label} ${dy} ${row}`);
    }
  }
}
function dumpStructure(label: string, dim: Dimension, c: Vector3, rXZ: number) {
  log(`DDUMP meta ${label} cx=${Math.round(c.x)} cz=${Math.round(c.z)} cy=${Math.round(c.y)} r=${rXZ}`);
  dumpSlice(label, dim, c, rXZ, 0, false, "X");
  dumpSlice(label, dim, c, rXZ, 0, false, "Z");
  for (const dy of [-1, -8, -16, -24]) dumpSlice(label, dim, c, rXZ, c.y + dy, true, "X");
  log(`DDUMP done ${label}`);
}

async function withTickingArea(dim: Dimension, id: string, c: Vector3, r: number, yLo: number, yHi: number, fn: () => Promise<void>) {
  const tam = world.tickingAreaManager;
  try {
    if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
    await Promise.race([tam.createTickingArea(id, { dimension: dim, from: { x: c.x - r, y: yLo, z: c.z - r }, to: { x: c.x + r, y: yHi, z: c.z + r } }), wait(100)]);
  } catch {}
  await fn();
  try {
    if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
  } catch {}
}

const DUNGEON_THEMES = ["dungeon_cripta_neve", "dungeon_templo_selva", "dungeon_mina_deserto", "dungeon_cripta_afundada"];
const CASTLE_TYPES = ["castelo_ruinas", "forte_bandidos", "torre_mago"];

export async function runSimDungeon(): Promise<void> {
  fails = 0;
  log("===== SIM (dungeon/castelo) =====");
  const dim = world.getDimension("overworld");
  const baseX = TEST_ZONE_X + 6000;
  const baseZ = TEST_ZONE_Z - 6000;
  const spacing = 400;
  let idx = 0;

  for (const type of [...DUNGEON_THEMES, ...CASTLE_TYPES]) {
    const isCastle = CASTLE_TYPES.includes(type);
    const x = baseX + idx * spacing;
    const z = baseZ;
    idx++;
    const t0 = Date.now();
    const center = await forceGenerateStructure(type, { x, y: 80, z });
    const genMs = Date.now() - t0;
    check(`${type}: gerou (centro definido)`, !!center, JSON.stringify(center));
    if (!center) continue;
    // sozinho o castelo leva 9 a 10 s; com seis servidores juntos já foi a 21
    check(`${type}: tempo de geração aceitável (<30s)`, genMs < 30000, `${genMs}ms`);

    const areaId = "simd_" + type;
    const r = isCastle ? 48 : 75;
    await withTickingArea(dim, areaId, center, r + 6, Math.round(center.y) - 50, Math.round(center.y) + 24, async () => {
      await wait(20);

      // ---------------- chests (loot) ----------------
      const chestN = chestCountNear(center);
      check(`${type}: pelo menos 1 baú de loot existe`, chestN >= 1, `encontrados ${chestN}`);

      // ---------------- inimigos spawnados ----------------
      const mobTagPrefix = isCastle ? (type === "castelo_ruinas" ? "fendas_castle_mob" : type === "forte_bandidos" ? "fendas_fort_mob" : "fendas_tower_mob") : "fendas_dungeon_mob";
      const mobN = countEntitiesTag(dim, center, r + 10, mobTagPrefix);
      if (type !== "torre_mago" || true) check(`${type}: inimigos comuns spawnados`, mobN >= 1, `encontrados ${mobN}`);

      // ---------------- dump visual (para revisão em PNG) ----------------
      dumpStructure(type, dim, center, r > 30 ? 30 : r);

      // ---------------- sala de chefe (dungeons + castelo/forte; torre não tem) ----------------
      if (type !== "torre_mago") {
        const site = bossSiteNearXZ(center.x, center.z);
        check(`${type}: sala de chefe registrada (arena + descoberta)`, !!site, site ? `${site.kind} @ ${Math.round(site.arena.x)},${Math.round(site.arena.y)},${Math.round(site.arena.z)}` : "nenhum");
        const p = await sim("DTeste" + (system.currentTick % 1000), Math.round(center.x), Math.round(center.z));
        await withTickingArea(dim, areaId + "_p", site?.arena ?? center, 20, Math.round(center.y) - 60, Math.round(center.y) + 24, async () => {
          await wait(10);
          let bossNow: Entity | undefined;
          if (site) {
            for (let tries = 0; tries < 8 && !bossNow; tries++) {
              try {
                p.teleport(site.arena, { dimension: dim });
              } catch {}
              await wait(45);
              const cand = dim.getEntities({ location: site.arena, maxDistance: site.radius + 6 }).filter((e) => living(e) && e.getTags().some((t) => t.startsWith("bossof_")));
              bossNow = cand[0];
            }
          }
          check(`${type}: chefe/mini-chefe apareceu ao entrar na arena`, !!bossNow, bossNow ? bossNow.typeId : "nenhum");
          if (bossNow && site && type === "castelo_ruinas") {
            // como nos Souls: ninguém de pé -> o chefe some; voltar à arena -> outro, inteiro
            const daSala = () => dim.getEntities({ location: site.arena, maxDistance: 40 }).filter((e) => living(e) && e.getTags().some((t) => t.startsWith("bossof_")));
            const velho = bossNow.id, vida = bossNow.getComponent("minecraft:health")!;
            vida.setCurrentValue(vida.effectiveMax * 0.5);
            p.addEffect("resistance", 1200, { amplifier: 5, showParticles: false }); // o Rei mata o boneco, e morto não traz ninguém de volta
            await wait(80);
            check("com gente por perto, o chefe ferido continua na luta", daSala().some((e) => e.id === velho));
            p.addEffect("slow_falling", 600, { showParticles: false });
            p.setGameMode(GameMode.Creative); // a porta de névoa devolve quem sai; o criativo passa
            await wait(12);
            p.teleport({ x: site.arena.x + 70, y: site.arena.y + 60, z: site.arena.z }, { dimension: dim });
            await wait(300);
            p.setGameMode(GameMode.Survival);
            check("sem ninguém de pé, o chefe some", daSala().length === 0, String(daSala().length));
            for (let k = 0; k < 6 && !daSala().length; k++) {
              p.teleport(site.arena, { dimension: dim });
              await wait(45);
            }
            bossNow = daSala()[0];
            const v2 = bossNow?.getComponent("minecraft:health");
            check("ao voltar, um chefe novo com a vida cheia", !!bossNow && bossNow.id !== velho && v2!.currentValue === v2!.effectiveMax, `${v2?.currentValue} de ${v2?.effectiveMax}, boneco vivo: ${living(p)}, a ${Math.round(Math.hypot(p.location.x - site.arena.x, p.location.z - site.arena.z))} da arena, y ${Math.round(p.location.y)}`);
          }
          if (bossNow) {
            const bossTag = bossNow.getTags().find((t) => t.startsWith("bossof_"))!;
            const siteId = bossSiteIdForTag(bossTag) ?? bossTag;
            // mata o chefe de verdade (dano repetido) para testar morte -> recompensa -> conquistado.
            // Proteger o jogador simulado: agora que a telegrafia da IA foi corrigida (ver QA
            // de siminimigos), o chefe acerta de VERDADE durante os ~60 ticks de combate -- se
            // o jogador morrer, a morte derruba o inventário (vanilla) e a recompensa some
            // junto, dando falso-negativo no assert de "recompensa entregue". Resistência alta +
            // cura full evita a morte sem desligar o dano real que o chefe aplica.
            try {
              p.addEffect("resistance", 200, { amplifier: 5, showParticles: false });
              const hpc = p.getComponent("minecraft:health") as { resetToMaxValue?: () => void } | undefined;
              hpc?.resetToMaxValue?.();
            } catch {}
            const invBefore = p.getComponent("minecraft:inventory")?.container;
            const snapshot = (c: typeof invBefore) => {
              const out: string[] = [];
              if (c) for (let i = 0; i < c.size; i++) {
                const it = c.getItem(i);
                if (it) out.push(`${i}:${it.typeId}x${it.amount}`);
              }
              return out;
            };
            const before = snapshot(invBefore);
            const itemsBefore = before.length;
            for (let hit = 0; hit < 60 && living(bossNow); hit++) {
              try {
                bossNow.applyDamage(9999, { cause: "entityAttack" as any, damagingEntity: p as unknown as Entity });
              } catch {}
              await wait(2);
            }
            await wait(10);
            check(`${type}: chefe morreu`, !living(bossNow));
            const invAfter = p.getComponent("minecraft:inventory")?.container;
            const after = snapshot(invAfter);
            const itemsAfter = after.length;
            log(`[dungeon] ${type} inventário antes=[${before.join(",")}] depois=[${after.join(",")}]`);
            check(`${type}: recompensa entregue ao matar o chefe`, itemsAfter > itemsBefore, `${itemsBefore} -> ${itemsAfter}`);
            const lar = LAR_ESPECIAIS[bossSiteOf(siteId)?.kind ?? ""] ?? [];
            const matC = materialDoChefe(bossSiteOf(siteId)?.kind ?? "");
            const invM = p.getComponent("minecraft:inventory")!.container!;
            const qtd = matC ? Array.from({ length: invM.size }, (_, i) => invM.getItem(i)).reduce((n, it) => n + (it?.typeId === matC ? it.amount : 0), 0) : -1;
            check(`${siteId}: chefe entrega o material da armadura`, qtd >= 3, `${matC} x${qtd}`);
            check(`${type}: primeira vitória entrega uma arma especial do lugar`, after.some((s) => lar.some((id) => s.includes(id))), lar.join(" "));
            await wait(5);
            check(`${type}: estado "conquistado" marcado para a área`, isBossConquered(siteId), siteId);
          }
        });
        try {
          (p as unknown as { disconnect(): void }).disconnect();
        } catch {}
      }
    });
    log(`${type}: gerado em ${genMs}ms @ ${Math.round(center.x)},${Math.round(center.y)},${Math.round(center.z)}`);
  }

  log(`===== SIM (dungeon/castelo) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
  clearForceSites(); // não deixa as entradas "force" da sim poluindo /fendas:locais
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simdungeon") void runSimDungeon();
});
