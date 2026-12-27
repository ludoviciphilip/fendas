/**
 * Testes de "O Mundo Vivo" (v0.11): estruturas raras do Overworld, vilas e cadeias.
 * Disparo: scriptevent fendas:simvila
 * SÓ no mundo de teste (usa SimulatedPlayer, como test/sim.ts).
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
  log(`${ok ? "OK  " : "FALHA"} [simvila] ${name}${extra ? " — " + extra : ""}`);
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

export async function runSimVila(): Promise<void> {
  fails = 0;
  log("===== SIM (vila) =====");
  // zona de teste bem longe de onde Luis joga (QA: sims perto do spawn poluíam a área de
  // jogo) + espaço suficiente entre as duas vilas para não se sobreporem.
  const baseX = TEST_ZONE_X + 2000;
  const baseZ = TEST_ZONE_Z - 1500;
  const p = await sim("Vilarejo" + (system.currentTick % 1000), baseX, baseZ);
  const tam = world.tickingAreaManager;
  const dim = world.getDimension("overworld");
  const areas: string[] = [];
  try {
    check("ponto de teste longe do spawn", Math.hypot(baseX, baseZ) > SPAWN_PROTECT_DIST);

    const centerH = await forceGenerateStructure("vila_herdeiro", { x: baseX, y: 80, z: baseZ });
    check("vila_herdeiro gerou (centro definido)", !!centerH, JSON.stringify(centerH));
    const centerF = await forceGenerateStructure("vila_feerico", { x: baseX, y: 80, z: baseZ + 300 });
    check("vila_feerico gerou (centro definido)", !!centerF, JSON.stringify(centerF));

    // mantém as duas áreas carregadas (sem depender só da posição do jogador simulado,
    // que nem sempre força o carregamento de chunks distantes a tempo) para a manutenção
    // de NPCs (startVillages() -> ensureNpcs) conseguir rodar nos dois sítios.
    for (const [label, c] of [["H", centerH], ["F", centerF]] as const) {
      if (!c) continue;
      const id = "simvila_" + label;
      areas.push(id);
      if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
      await Promise.race([tam.createTickingArea(id, { dimension: dim, from: { x: c.x - 40, y: c.y - 10, z: c.z - 40 }, to: { x: c.x + 40, y: c.y + 20, z: c.z + 40 } }), wait(100)]);
    }
    await wait(60); // dá tempo do loop de manutenção de NPCs (20 ticks) rodar

    const vs = allVillages();
    const vH = vs.find((v) => v.raceId === "herdeiro" && !!centerH && Math.hypot(v.center.x - centerH.x, v.center.z - centerH.z) < 5);
    const vF = vs.find((v) => v.raceId === "feerico" && !!centerF && Math.hypot(v.center.x - centerF.x, v.center.z - centerF.z) < 5);
    check("registro da vila Herdeiro criado", !!vH, `${vs.length} vilas registradas`);
    check("registro da vila Feérico criado", !!vF, `${vs.length} vilas registradas`);

    const expectRoles = ["mercador", "mestre", "missoes", "morador", "guarda"];
    for (const [label, v] of [["Herdeiro", vH], ["Feérico", vF]] as const) {
      if (!v) continue;
      const npcs = dim.getEntities({ tags: [`vila:${v.id}`] });
      check(`NPCs da vila ${label} existem (${v.posts.length} esperados)`, npcs.length === v.posts.length, `encontrados ${npcs.length}`);
      for (const role of expectRoles) {
        const has = npcs.some((e) => e.hasTag(`vila_role:${role}`));
        check(`vila ${label} tem NPC de papel "${role}"`, has);
      }
    }

    // ---------------- loja de raça (mercador): reputação + moeda, sem UI ----------------
    const race = RACE_BY_ID.get("herdeiro")!;
    const d = getData(p);
    d.rep.herdeiro = 0;
    markDirty(p);
    const inv = p.getComponent("minecraft:inventory")!.container!;
    inv.addItem(new ItemStack("fendas:pena_celeste", 50));
    const repIdx = race.shop.findIndex((s) => s.rep && s.rep > 0);
    if (repIdx >= 0) {
      const blocked = tryBuyRaceShopItem(p, "herdeiro", repIdx);
      check("compra bloqueada por reputação insuficiente", blocked !== "ok", blocked);
      d.rep.herdeiro = race.shop[repIdx].rep!;
      markDirty(p);
      const okRep = tryBuyRaceShopItem(p, "herdeiro", repIdx);
      check("compra liberada após reputação suficiente", okRep === "ok", okRep);
    }
    const cheapIdx = race.shop.findIndex((s) => !s.rep);
    const penasAntes = countItemLocal(p, "fendas:pena_celeste");
    const boughtItem = race.shop[cheapIdx];
    const bought = tryBuyRaceShopItem(p, "herdeiro", cheapIdx);
    check(
      "compra no mercador consome Penas Celestes e entrega item",
      bought === "ok" && countItemLocal(p, "fendas:pena_celeste") === penasAntes - boughtItem.price && countItemLocal(p, boughtItem.item) >= boughtItem.amount,
      bought
    );
    const semMoeda = (() => {
      const before = countItemLocal(p, "fendas:pena_celeste");
      for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === "fendas:pena_celeste") inv.setItem(i, undefined);
      const r = tryBuyRaceShopItem(p, "herdeiro", cheapIdx);
      inv.addItem(new ItemStack("fendas:pena_celeste", before));
      return r;
    })();
    check("compra bloqueada sem Penas Celestes suficientes", semMoeda !== "ok", semMoeda);

    // ---------------- mestre da vila: pergaminho ----------------
    inv.addItem(new ItemStack("fendas:pena_celeste", 100));
    const beforeScroll = countItemLocal(p, "fendas:pergaminho");
    const school = RACE_SCHOOL.herdeiro;
    const skillId = Object.keys(SKILLS).find((id) => SKILLS[id].school === school && !SKILLS[id].art);
    if (skillId) {
      // os dois estados da chave: vende pergaminho, ou só ensina
      const chave = CONQUISTA.ligada;
      CONQUISTA.ligada = false;
      const boughtScroll = tryBuyMestreSkill(p, "herdeiro", skillId);
      check("mestre vende pergaminho da escola da raça", boughtScroll === "ok" && countItemLocal(p, "fendas:pergaminho") > beforeScroll, boughtScroll);
      CONQUISTA.ligada = true;
      check("chave ligada: o mestre não vende mais pergaminho", !sellableSkills("herdeiro").length && tryBuyMestreSkill(p, "herdeiro", skillId) !== "ok");
      CONQUISTA.ligada = chave;
    }

    // ---------------- cadeia de missões de exemplo (programático) ----------------
    const chainId = "vila_herdeiro:chain";
    const started = startChain(p, chainId);
    check("cadeia da vila iniciada", started && !!chainState(p, chainId));
    // passo 1 (talk): qualquer interação avança (npcTag "*")
    tryTalkAdvance(p, "qualquer_npc");
    check("passo 1 (talk) avançou", chainState(p, chainId)?.step === 1, JSON.stringify(chainState(p, chainId)));
    // passo 2 (5 bandidos): dispara os ganchos de morte manualmente (programático, sem combate real)
    for (let i = 0; i < 5; i++) for (const h of killHooks) h(p, p as unknown as Entity, "bandido_raso");
    check("passo 2 (eliminar 5 bandidos) avançou", chainState(p, chainId)?.step === 2, JSON.stringify(chainState(p, chainId)));
    // passo 3 (coleta: 3 trigos) — sem itens ainda, deve recusar
    const semTrigo = tryCollectTurnIn(p, chainId);
    check("entrega recusada sem itens suficientes", !!semTrigo && !semTrigo.includes("Entregue"), semTrigo);
    inv.addItem(new ItemStack("minecraft:wheat", 3));
    const comTrigo = tryCollectTurnIn(p, chainId);
    check("entrega aceita com itens suficientes", comTrigo === "§aEntregue!", comTrigo);
    const stFinal = chainState(p, chainId);
    check("cadeia concluída (done=true)", !!stFinal?.done, JSON.stringify(stFinal));
    check("recompensa de reputação aplicada", getData(p).rep.herdeiro >= 10, String(getData(p).rep.herdeiro));
    check("recompensa de item aplicada (pão)", countItemLocal(p, "minecraft:bread") >= 6, String(countItemLocal(p, "minecraft:bread")));
  } catch (e) {
    fails++;
    log("ERRO NA SIM (vila):", String(e), (e as Error)?.stack ?? "");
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
  log(`===== SIM (vila) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simvila") void runSimVila();
});
