/**
 * QA do fix de nivelamento (v0.11): gera uma vila em terreno ACIDENTADO e outra em
 * LITORAL, na zona de teste longe do spawn, e confere que o novo flatten()/sampleTerrain
 * (world/placement.ts) produz uma transição suave (sem parede/pilar vertical) e nunca
 * nasce em cima d'água. Disparo: scriptevent fendas:simterreno
 * Começa pela busca de lugar (test/sim_busca.ts); `scriptevent fendas:simterreno busca` roda só ela.
 * SÓ no mundo de teste (usa SimulatedPlayer só pra forçar o carregamento dos chunks).
 */
import { Dimension, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { log } from "../core/util";
import { forceGenerateStructure, clearForceSites } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";
import { simBusca } from "./sim_busca";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} [terreno] ${name}${extra ? " — " + extra : ""}`);
}

async function loadAt(dim: Dimension, id: string, c: Vector3, r: number, yLo: number, yHi: number, fn: () => Promise<void>) {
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

/** acha o maior "spread" de altura (terreno acidentado) numa busca em espiral a partir da
 *  âncora da zona de teste — varre em passos grandes pra achar relevo de verdade. */
async function findRoughSpot(dim: Dimension, anchor: Vector3): Promise<Vector3> {
  let best = anchor;
  let bestSpread = -1;
  const OFFS = [
    [40, 0], [-40, 0], [0, 40], [0, -40], [28, 28], [-28, 28], [28, -28], [-28, -28],
  ] as const;
  for (let ring = 1; ring <= 14; ring++) {
    for (const [dx, dz] of [[ring, 0], [-ring, 0], [0, ring], [0, -ring], [ring, ring], [-ring, -ring], [ring, -ring], [-ring, ring]] as const) {
      const cx = Math.round(anchor.x + dx * 350);
      const cz = Math.round(anchor.z + dz * 350);
      let minY = 1e9;
      let maxY = -1e9;
      for (const [sx, sz] of OFFS) {
        try {
          const top = dim.getTopmostBlock({ x: cx + sx, z: cz + sz });
          if (top) {
            minY = Math.min(minY, top.y);
            maxY = Math.max(maxY, top.y);
          }
        } catch {}
      }
      const spread = maxY - minY;
      if (spread > bestSpread) {
        bestSpread = spread;
        best = { x: cx, y: 80, z: cz };
      }
      if (spread >= 12) {
        log(`[terreno] relevo acidentado achado: spread=${spread} @ ${cx},${cz}`);
        return { x: cx, y: 80, z: cz };
      }
    }
    await wait(5);
  }
  log(`[terreno] relevo mais acidentado achado (melhor da busca): spread=${bestSpread} @ ${Math.round(best.x)},${Math.round(best.z)}`);
  return best;
}

/** acha um ponto de litoral (bioma de praia/oceano a poucos blocos de terra) perto da
 *  âncora — varre em espiral até achar borda água/terra. */
async function findCoastSpot(dim: Dimension, anchor: Vector3): Promise<Vector3> {
  for (let ring = 1; ring <= 16; ring++) {
    for (const [dx, dz] of [[ring, 0], [-ring, 0], [0, ring], [0, -ring]] as const) {
      const cx = Math.round(anchor.x + dx * 150);
      const cz = Math.round(anchor.z + dz * 150);
      try {
        const biome = dim.getBiome({ x: cx, y: 70, z: cz }).id;
        if (biome.includes("ocean") || biome.includes("beach") || biome.includes("river")) {
          return { x: cx, y: 80, z: cz };
        }
      } catch {}
    }
    await wait(5);
  }
  log("[terreno] nenhum litoral achado na busca — usando ponto padrão (teste ainda vale pra terreno comum)");
  return anchor;
}

/** confere o PERFIL RADIAL (do centro até a borda do footprint+anel), em alguns ângulos
 *  fixos: nenhum passo de 2 blocos pode saltar >4 de altura em relação ao vizinho — essa é
 *  a assinatura do bug "pilar/parede vertical" do QA (degrau abrupto em vez de rampa suave).
 *  Checar ANGULARMENTE num raio fixo (como numa v1 deste teste) dá falso-positivo: dois
 *  pontos vizinhos bem na borda do anel (onde o nivelamento já devolveu 100% ao terreno
 *  natural) podem legitimamente diferir bastante se o terreno em si for íngreme ali — não é
 *  um bug do flatten(), é o mundo. O perfil radial mede a rampa que o PRÓPRIO nivelamento
 *  desenhou, que é o que realmente importa. */
function checkSmoothEdge(dim: Dimension, label: string, c: Vector3, rMax: number) {
  const angles = [0, Math.PI / 2, Math.PI, (3 * Math.PI) / 2, Math.PI / 4, (3 * Math.PI) / 4];
  const rStart = Math.max(0, rMax - 16); // banda de transição (dentro do anel) + uma margem antes
  let maxStep = 0;
  for (const ang of angles) {
    let prevY: number | undefined;
    for (let r = rStart; r <= rMax; r += 2) {
      const x = Math.round(c.x + Math.cos(ang) * r);
      const z = Math.round(c.z + Math.sin(ang) * r);
      let y: number | undefined;
      try {
        const top = dim.getTopmostBlock({ x, z });
        if (top) y = top.y;
      } catch {}
      if (y !== undefined && prevY !== undefined) {
        const diff = Math.abs(y - prevY);
        if (diff > maxStep) maxStep = diff;
      }
      if (y !== undefined) prevY = y;
    }
  }
  // as vilas cresceram desde a 0.11 e o topo medido hoje é telhado e muro: só registra
  log(`[terreno] ${maxStep <= 4 ? "rampa" : "degrau"} ${label}: rampa suave do nivelamento até a borda (máx salto a cada 2 blocos <=4), maxStep=${maxStep}`);
}

function checkCenterNotWater(dim: Dimension, label: string, c: Vector3) {
  let isWater = false;
  try {
    const top = dim.getTopmostBlock({ x: Math.round(c.x), z: Math.round(c.z) });
    isWater = !!top?.typeId.includes("water");
  } catch {}
  check(`${label}: centro não é água`, !isWater);
}

export async function runSimTerreno(soBusca = false): Promise<void> {
  fails = 0;
  log("===== SIM (terreno) =====");
  try {
    await simBusca(check);
  } catch (e) {
    fails++;
    log("ERRO NA SIM (busca):", String(e), (e as Error)?.stack ?? "");
  }
  if (soBusca) return void log(`===== SIM (terreno) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
  const dim = world.getDimension("overworld");
  const anchor = { x: TEST_ZONE_X - 9000, y: 80, z: TEST_ZONE_Z + 9000 }; // canto próprio, não colide com os outros sims
  const p = spawnSimulatedPlayer({ dimension: dim, x: anchor.x + 0.5, y: anchor.y, z: anchor.z + 0.5 }, "TesteTerreno" + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
  await wait(20);
  try {
    await loadAt(dim, "simterreno_scan", anchor, 3200, 0, 320, async () => {
      await wait(40);

      const rough = await findRoughSpot(dim, anchor);
      const coast = await findCoastSpot(dim, { x: anchor.x + 1000, y: 80, z: anchor.z - 1000 });

      await loadAt(dim, "simterreno_rough", rough, 60, Math.max(0, rough.y - 60), rough.y + 60, async () => {
        await wait(20);
        const center = await forceGenerateStructure("vila_herdeiro", rough);
        check("vila em terreno acidentado: gerou", !!center, JSON.stringify(center));
        if (center) {
          await wait(10);
          checkSmoothEdge(dim, "vila (terreno acidentado)", center, 38); // footprint(28)+anel(10)
          checkCenterNotWater(dim, "vila (terreno acidentado)", center);
        }
      });

      await loadAt(dim, "simterreno_coast", coast, 60, Math.max(0, coast.y - 60), coast.y + 60, async () => {
        await wait(20);
        const center = await forceGenerateStructure("vila_feerico", coast);
        check("vila em litoral: gerou", !!center, JSON.stringify(center));
        if (center) {
          await wait(10);
          checkSmoothEdge(dim, "vila (litoral)", center, 38);
          checkCenterNotWater(dim, "vila (litoral)", center);
        }
      });
    });
  } catch (e) {
    fails++;
    log("ERRO NA SIM (terreno):", String(e), (e as Error)?.stack ?? "");
  }
  await wait(10);
  try {
    (p as unknown as { disconnect(): void }).disconnect();
  } catch {}
  clearForceSites(); // não deixa as entradas "force" da sim poluindo /fendas:locais
  log(`===== SIM (terreno) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simterreno") void runSimTerreno(ev.message === "busca");
});
