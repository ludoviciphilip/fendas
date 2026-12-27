/**
 * Testes das 4 vilas de raça restantes (v0.11 — "O Mundo Vivo" parte 2): Shadar, Mudapele,
 * Ventano, Forjado. Disparo: scriptevent fendas:simvila2
 * SÓ no mundo de teste (usa SimulatedPlayer, como sim_mundo_vivo.ts).
 */
import { Entity, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { log } from "../core/util";
import { getData, markDirty } from "../core/data";
import { killHooks } from "../realm/mobs";
import { clearForceSites, forceGenerateStructure, SPAWN_PROTECT_DIST } from "../world/placement";
import { allVillages, RACE_SCHOOL, tryBuyMestreSkill, tryBuyRaceShopItem } from "../world/villages";
import { sellableSkills } from "../world/villages";
import { CONQUISTA } from "../build/fontes";
import { chainState, startChain, tryCollectTurnIn, tryTalkAdvance } from "../quests/chains";
import { RACE_BY_ID } from "../races/defs";
import { SKILLS } from "../build/memory";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} [simvila2] ${name}${extra ? " — " + extra : ""}`);
}

async function sim(name: string, x: number, z: number): Promise<Player> {
  const ow = world.getDimension("overworld");
  const top = ow.getTopmostBlock({ x, z });
  const p = spawnSimulatedPlayer({ dimension: ow, x: x + 0.5, y: (top?.y ?? 80) + 2, z: z + 0.5 }, name, GameMode.Survival);
  await wait(30);
  return p as unknown as Player;
}

function countItemLocal(p: Player, id: string) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  let n = 0;
  if (inv) for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === id) n += inv.getItem(i)!.amount;
  return n;
}

const RACES4 = ["shadar", "mudapele", "ventano", "forjado"] as const;
const EXPECT_ROLES = ["mercador", "mestre", "missoes", "morador", "guarda"];

export async function runSimVila2(): Promise<void> {
  fails = 0;
  log("===== SIM (vila2 — Shadar/Mudapele/Ventano/Forjado) =====");
  // zona de teste longe do spawn (QA: coordenadas antigas ficavam perto da área de jogo)
  const baseX = TEST_ZONE_X + 2600;
  const baseZ = TEST_ZONE_Z + 1800;
  const t0 = Date.now();
  const p = await sim("Vilarejo2" + (system.currentTick % 1000), baseX, baseZ);
  const tam = world.tickingAreaManager;
  const dim = world.getDimension("overworld");
  const areas: string[] = [];
  const centers: Record<string, { x: number; y: number; z: number } | undefined> = {};
  try {
    check("ponto de teste longe do spawn", Math.hypot(baseX, baseZ) > SPAWN_PROTECT_DIST);

    for (let i = 0; i < RACES4.length; i++) {
      const race = RACES4[i];
      const gx = baseX + (i % 2) * 300;
      const gz = baseZ + Math.floor(i / 2) * 300;
      const c = await forceGenerateStructure("vila_" + race, { x: gx, y: 80, z: gz });
      centers[race] = c;
      check(`vila_${race} gerou (centro definido)`, !!c, JSON.stringify(c));
    }
    const genMs = Date.now() - t0;
    check("geração das 4 vilas terminou em tempo razoável (<60s)", genMs < 60000, `${genMs}ms`);

    for (const race of RACES4) {
      const c = centers[race];
      if (!c) continue;
      const id = "simvila2_" + race;
      areas.push(id);
      if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
      await Promise.race([
        tam.createTickingArea(id, { dimension: dim, from: { x: c.x - 45, y: c.y - 10, z: c.z - 45 }, to: { x: c.x + 45, y: c.y + 20, z: c.z + 45 } }),
        wait(100),
      ]);
    }
    await wait(60); // dá tempo do loop de manutenção de NPCs (20 ticks) rodar

    const vs = allVillages();
    for (const race of RACES4) {
      const c = centers[race];
      const v = vs.find((x) => x.raceId === race && !!c && Math.hypot(x.center.x - c!.x, x.center.z - c!.z) < 5);
      check(`registro da vila ${race} criado`, !!v, `${vs.length} vilas registradas`);
      if (!v) continue;
      const npcs = dim.getEntities({ tags: [`vila:${v.id}`] });
      check(`NPCs da vila ${race} existem (${v.posts.length} esperados)`, npcs.length === v.posts.length, `encontrados ${npcs.length}`);
      for (const role of EXPECT_ROLES) {
        const has = npcs.some((e) => e.hasTag(`vila_role:${role}`));
        check(`vila ${race} tem NPC de papel "${role}"`, has);
      }
    }

    // ---------------- loja de raça (mercador) + mestre, para cada uma das 4 raças ----------------
    for (const race of RACES4) {
      const r = RACE_BY_ID.get(race)!;
      const d = getData(p);
      d.rep[race] = 0;
      markDirty(p);
      const inv = p.getComponent("minecraft:inventory")!.container!;
      inv.addItem(new ItemStack("fendas:pena_celeste", 100));
      const cheapIdx = r.shop.findIndex((s) => !s.rep);
      const before = countItemLocal(p, "fendas:pena_celeste");
      const boughtItem = r.shop[cheapIdx];
      const bought = tryBuyRaceShopItem(p, race, cheapIdx);
      check(
        `mercador ${race} vende item e consome Penas Celestes`,
        bought === "ok" && countItemLocal(p, "fendas:pena_celeste") === before - boughtItem.price && countItemLocal(p, boughtItem.item) >= boughtItem.amount,
        bought
      );
      const school = RACE_SCHOOL[race];
      const skillId = Object.keys(SKILLS).find((id) => SKILLS[id].school === school && !SKILLS[id].art);
      if (skillId) {
        const beforeScroll = countItemLocal(p, "fendas:pergaminho");
        const chave = CONQUISTA.ligada;
        CONQUISTA.ligada = false;
        const boughtScroll = tryBuyMestreSkill(p, race, skillId);
        check(`mestre ${race} vende pergaminho da escola (${school})`, boughtScroll === "ok" && countItemLocal(p, "fendas:pergaminho") > beforeScroll, boughtScroll);
        CONQUISTA.ligada = true;
        check(`chave ligada: mestre ${race} não vende`, !sellableSkills(race).length && tryBuyMestreSkill(p, race, skillId) !== "ok");
        CONQUISTA.ligada = chave;
      }

      // ---------------- cadeia de missões da vila ----------------
      const chainId = `vila_${race}:chain`;
      const started = startChain(p, chainId);
      check(`cadeia da vila ${race} iniciada`, started && !!chainState(p, chainId));
      tryTalkAdvance(p, "qualquer_npc");
      check(`vila ${race}: passo 1 (talk) avançou`, chainState(p, chainId)?.step === 1, JSON.stringify(chainState(p, chainId)));
      // passo 2 (kill): dispara ganchos de morte manualmente, usando o mob certo da cadeia
      const killMob = ({ shadar: "alcateia_sombra", mudapele: "minecraft:spider", ventano: "espectro_vento", forjado: "escavador_automato" } as Record<string, string>)[race];
      for (let i = 0; i < 5; i++) for (const h of killHooks) h(p, p as unknown as Entity, killMob);
      check(`vila ${race}: passo 2 (matar 5) avançou`, chainState(p, chainId)?.step === 2, JSON.stringify(chainState(p, chainId)));
    }
  } catch (e) {
    fails++;
    log("ERRO NA SIM (vila2):", String(e), (e as Error)?.stack ?? "");
  }
  await wait(10);
  try {
    (p as unknown as { disconnect(): void }).disconnect();
  } catch {}
  for (const id of areas) {
    try {
      if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
    } catch {}
  }
  clearForceSites(); // não deixa as entradas "force" da sim poluindo /fendas:locais
  log(`===== SIM (vila2) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simvila2") void runSimVila2();
});
