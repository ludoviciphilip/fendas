/**
 * Testes das side-quests de vila (v0.11): avança programaticamente UMA cadeia nova de
 * cada raça (quests/side_quests.ts) até a conclusão e confere recompensas + tier de
 * reputação. Disparo: scriptevent fendas:simquests
 * SÓ no mundo de teste (usa SimulatedPlayer, como test/sim.ts e test/sim_mundo_vivo.ts).
 */
import { Entity, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { log } from "../core/util";
import { getData, markDirty } from "../core/data";
import { killHooks } from "../realm/mobs";
import { CHAINS, chainSpawnTag, chainState, startChain, tryCollectTurnIn, tryTalkAdvance } from "../quests/chains";
import "../quests/side_quests"; // garante que as cadeias (herdeiro:carroca etc.) estão registradas
import { repTierIndex, repTierName } from "../races/reputation";
import { ensureNearest } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} [simquests] ${name}${extra ? " — " + extra : ""}`);
}

async function sim(name: string, x: number, z: number): Promise<Player> {
  const ow = world.getDimension("overworld");
  const top = ow.getTopmostBlock({ x, z });
  const p = spawnSimulatedPlayer({ dimension: ow, x: x + 0.5, y: (top?.y ?? 80) + 2, z: z + 0.5 }, name, GameMode.Survival);
  await wait(30);
  // este sim testa a LÓGICA das cadeias, não combate: protege o boneco contra os inimigos reais
  // do Overworld (v0.11) que podem ter nascido perto das coordenadas de teste e matá-lo, o que
  // derrubaria itens não-soulbound (ex. pena_celeste) do inventário e quebraria os checks de
  // recompensa sem relação nenhuma com bug de cadeia (flakiness observada: FormRejectError à parte).
  try {
    (p as unknown as Entity).addEffect("resistance", 1200, { amplifier: 255, showParticles: false });
    (p as unknown as Entity).addEffect("regeneration", 1200, { amplifier: 255, showParticles: false });
  } catch {}
  return p as unknown as Player;
}

function countItemLocal(p: Player, id: string) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  let n = 0;
  if (inv) for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === id) n += inv.getItem(i)!.amount;
  return n;
}

/** avança uma cadeia inteira, passo a passo, resolvendo cada tipo programaticamente
 *  (sem depender de NPCs/estruturas reais na vila — mesma técnica de sim_mundo_vivo.ts). */
async function driveChain(p: Player, chainId: string, anchor: { x: number; y: number; z: number }) {
  const started = startChain(p, chainId, anchor);
  check(`"${chainId}" iniciada`, started && !!chainState(p, chainId));
  const inv = p.getComponent("minecraft:inventory")!.container!;
  for (let guard = 0; guard < 12; guard++) {
    const s = chainState(p, chainId);
    if (!s || s.done) break;
    const def = CHAINS.get(chainId);
    if (!def) break;
    const step = def.steps[s.step];
    if (!step) break;
    switch (step.type) {
      case "talk":
        tryTalkAdvance(p, step.npcTag ?? "*");
        break;
      case "kill": {
        if (step.spawn) {
          // espera o runInterval (30 ticks) spawnar o alvo exclusivo da cadeia, então "mata" o alvo real
          let target: Entity | undefined;
          for (let tries = 0; tries < 10 && !target; tries++) {
            await wait(10);
            target = p.dimension.getEntities({ tags: [chainSpawnTag(chainId)] })[0];
          }
          if (target) for (const h of killHooks) h(p, target, step.spawn.kind);
        } else {
          const need = step.need ?? 1;
          for (let i = 0; i < need; i++) for (const h of killHooks) h(p, p as unknown as Entity, step.mobMatch!);
        }
        break;
      }
      case "collect": {
        inv.addItem(new ItemStack(step.item!, step.need ?? 1));
        tryCollectTurnIn(p, chainId);
        break;
      }
      case "reach_site": {
        const at = await ensureNearest(step.siteType!, p.location);
        if (at) p.teleport({ x: at.x, y: at.y + 1, z: at.z });
        await wait(100);
        break;
      }
      case "reach":
        await wait(45); // deixa o runInterval de 30 ticks (startChains) rodar e degradar/avançar
        break;
      case "boss":
        for (const h of killHooks) h(p, p as unknown as Entity, step.mobMatch ?? "");
        break;
    }
    await wait(5);
  }
}

export async function runSimQuests(): Promise<void> {
  fails = 0;
  log("===== SIM (side-quests) =====");
  const baseX = TEST_ZONE_X - 2200;
  const baseZ = TEST_ZONE_Z + 1800;
  const p = await sim("Questeiro" + (system.currentTick % 1000), baseX, baseZ);
  const anchor = { x: baseX, y: 80, z: baseZ };
  try {
    const d = getData(p);
    d.rep = {};
    markDirty(p);

    // uma cadeia nova por raça (as 20 cadeias completas de quests/side_quests.ts)
    const cases: [string, string][] = [
      ["herdeiro", "herdeiro:carroca"],
      ["feerico", "feerico:favor"],
      ["shadar", "shadar:veu"],
      ["mudapele", "mudapele:faro"],
      ["ventano", "ventano:pena"],
      ["forjado", "forjado:pergunta"],
    ];
    for (const [race, chainId] of cases) {
      const def = CHAINS.get(chainId);
      check(`cadeia "${chainId}" registrada (${def?.steps.length ?? 0} passos)`, !!def);
      if (!def) continue;
      const repBefore = getData(p).rep[race] ?? 0;
      // o passo reach_site leva o boneco para longe, e a caçada só acontece perto de onde a missão foi aceita
      const top = p.dimension.id.endsWith("overworld") ? world.getDimension("overworld").getTopmostBlock({ x: baseX, z: baseZ }) : undefined;
      p.teleport({ x: baseX + 0.5, y: (top?.y ?? 80) + 2, z: baseZ + 0.5 });
      await wait(40);
      await driveChain(p, chainId, anchor);
      const st = chainState(p, chainId);
      check(`cadeia "${chainId}" concluída`, !!st?.done, JSON.stringify(st));
      const reps = Array.isArray(def.rewardRep) ? def.rewardRep : def.rewardRep ? [def.rewardRep] : [];
      const thisRaceRep = reps.find((r) => r.race === race);
      if (thisRaceRep) {
        const repAfter = getData(p).rep[race] ?? 0;
        check(`"${chainId}" deu reputação de ${race}`, repAfter >= repBefore + thisRaceRep.amount, `${repBefore} -> ${repAfter}`);
      }
      for (const [item, n] of def.rewardItems ?? []) {
        check(`"${chainId}" entregou recompensa ${item} x${n}`, countItemLocal(p, item) >= n, String(countItemLocal(p, item)));
      }
    }

    // tiers de reputação (Desconhecido/Conhecido/Amigo/Honrado/Exaltado em 0/20/40/70/100)
    const tierCases: [number, string][] = [
      [0, "Desconhecido"],
      [20, "Conhecido"],
      [40, "Amigo"],
      [70, "Honrado"],
      [100, "Exaltado"],
    ];
    for (const [rep, name] of tierCases) check(`tier de reputação ${rep} = ${name}`, repTierName(rep) === name, repTierName(rep));
    check("repTierIndex monotônico", repTierIndex(0) === 0 && repTierIndex(99) === 3 && repTierIndex(100) === 4);

    // loja: item exclusivo "Honrado" (rep 70) existe em todas as 6 raças
    const { RACES } = await import("../races/defs");
    for (const r of RACES) {
      const honrado = r.shop.find((s) => s.rep === 70);
      check(`raça ${r.id} tem item exclusivo de Honrado (rep 70)`, !!honrado, JSON.stringify(honrado));
    }
  } catch (e) {
    fails++;
    log("ERRO NA SIM (side-quests):", String(e), (e as Error)?.stack ?? "");
  }
  await wait(10);
  try {
    (p as unknown as { disconnect(): void }).disconnect();
  } catch {}
  log(`===== SIM (side-quests) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simquests") void runSimQuests();
});
