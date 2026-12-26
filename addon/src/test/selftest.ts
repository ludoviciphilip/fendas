import { Entity, system, world } from "@minecraft/server";
import { DIM_ARQ, DIM_EXP, distXZ, log } from "../core/util";
import { worldGet, worldSet } from "../core/data";
import { ALTAR_POS, BELL_POS, BOARD_POS, ISLANDS, PILLARS, SANT, SHOP_POS, TRONO, arqDim, ensureGenerated, withArea } from "../realm/arquipelago";
import { bossState, despawnBoss, summonZefira } from "../boss/zefira";
import { expeditions, isSharedChest, planLayout, startExpedition } from "../dungeon/expedicao";
import { MOBS, createNemesis, nemesisAll, spawnMob, spawnNemesis } from "../realm/mobs";
import { ABILITIES } from "../classes/abilities";
import { CLASSES } from "../classes/defs";
import { makeKey, readKey } from "../core/items";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} ${name}${extra ? " — " + extra : ""}`);
}

async function testDefs() {
  check("10 classes definidas", CLASSES.length === 10);
  for (const c of CLASSES) check(`habilidade inicial de ${c.name}`, ABILITIES.has(c.abilities[0]), c.abilities[0]);
  const k = makeKey(4, ["ventos", "tempo"], 12345);
  const r = readKey(k);
  check("chave: grava e lê nível/modificadores/semente", !!r && r.lvl === 4 && r.mods.join() === "ventos,tempo" && r.seed === 12345, JSON.stringify(r));
  const a = planLayout(5, 777);
  const b = planLayout(5, 777);
  check("layout determinístico pela semente", a.rooms.map((x) => x.type + x.i + x.j).join() === b.rooms.map((x) => x.type + x.i + x.j).join());
  for (let lv = 1; lv <= 10; lv++) {
    const L = planLayout(lv, 1000 + lv);
    const main = L.rooms.filter((x) => !["tesouro", "puzzle"].includes(x.type));
    const ok = L.rooms[0].type === "entrada" && main[main.length - 1].type === "guardiao" && L.rooms.some((x) => x.type === "descanso") && L.rooms.every((x) => x.doors.size > 0);
    check(`layout Nv${lv}: ${L.rooms.length} salas`, ok, L.rooms.map((x) => x.type).join(","));
  }
}

async function testGen() {
  const t0 = Date.now();
  await ensureGenerated();
  check("Arquipélago gerado", worldGet<number>("arq_gen", 0) >= 1, `${((Date.now() - t0) / 1000).toFixed(1)} s`);
  const dim = arqDim();
  await withArea(dim, "teste_sant", { x: -12, y: 95, z: -12 }, { x: 12, y: 106, z: 12 }, async () => {
    check("piso do Santuário", dim.getBlock({ x: SANT.c.x, y: SANT.c.y, z: SANT.c.z })?.typeId.startsWith("fendas:") ?? false, dim.getBlock(SANT.c)?.typeId);
    check("Quadro (púlpito)", dim.getBlock(BOARD_POS)?.typeId === "minecraft:lectern");
    check("Altar (magnetita)", dim.getBlock(ALTAR_POS)?.typeId === "minecraft:lodestone");
    check("Mercador (barril)", dim.getBlock(SHOP_POS)?.typeId === "minecraft:barrel");
  });
  await withArea(dim, "teste_trono", { x: TRONO.c.x - 20, y: TRONO.c.y - 2, z: TRONO.c.z - 20 }, { x: TRONO.c.x + 20, y: TRONO.c.y + 4, z: TRONO.c.z + 20 }, async () => {
    check("sino do Trono", dim.getBlock(BELL_POS)?.typeId === "minecraft:bell", dim.getBlock(BELL_POS)?.typeId);
    const rods = PILLARS.map((p) => dim.getBlock({ x: p.x, y: p.y, z: p.z })?.typeId ?? "?");
    check("pilares do Trono", rods.every((t) => t.includes("lightning_rod")), rods.join(","));
  });
  const pads = worldGet<unknown[]>("arq_pads", []);
  check("8 ladrilhos de viagem", pads.length === 8, String(pads.length));
  // contagem de blocos sólidos por ilha (amostra de colunas)
  for (const is of ISLANDS.filter((i) => i.kind !== "decor")) {
    await withArea(dim, "teste_" + is.id, { x: is.c.x - 2, y: is.c.y - is.depth, z: is.c.z - 2 }, { x: is.c.x + 2, y: is.c.y + 2, z: is.c.z + 2 }, async () => {
      const b = dim.getTopmostBlock({ x: is.c.x, z: is.c.z });
      check(`ilha ${is.name} existe`, !!b && Math.abs(b.y - is.c.y) <= 6, `${b?.typeId} y=${b?.y}`);
    });
  }
}

async function testMobs() {
  const dim = arqDim();
  await withArea(dim, "teste_mobs", { x: -12, y: 95, z: -12 }, { x: 12, y: 110, z: 12 }, async () => {
    const spawned: Entity[] = [];
    for (const k of Object.keys(MOBS)) {
      const e = spawnMob(dim, k, { x: 8.5, y: 101, z: 8.5 });
      check(`spawn ${k} (${MOBS[k].type})`, !!e && e.getDynamicProperty("fendas:kind") === k);
      if (e) spawned.push(e);
    }
    // dano escalado: hpmul reduz o dano recebido
    const s = spawnMob(dim, "sentinela", { x: -8.5, y: 101, z: 8.5 });
    if (s) {
      const h = s.getComponent("minecraft:health")!;
      const before = h.currentValue;
      s.applyDamage(5, { cause: "entityAttack" as any });
      await wait(2);
      const lost = before - h.currentValue;
      check("Sentinela recebe dano / 2,5 (hpmul)", Math.abs(lost - 2) < 0.6, `perdeu ${lost.toFixed(2)} de 5`);
      spawned.push(s);
    }
    const n = createNemesis("andarilho");
    const ne = spawnNemesis(dim, n, { x: -8.5, y: 101, z: -8.5 });
    check("Nomeado spawna com nome e registro", !!ne && ne.nameTag.includes(n.name) && !!nemesisAll()[n.id], ne?.nameTag);
    if (ne) spawned.push(ne);
    await wait(5);
    for (const e of spawned)
      try {
        e.remove();
      } catch {}
    // limpa o nomeado de teste
    const all = nemesisAll();
    delete all[n.id];
    worldSet("nemesis", all);
  });
}

async function testExp(lvl: number) {
  const before = expeditions().length;
  const ok = await startExpedition([], { lvl, mods: ["ventos", "blindados"], seed: 4242 + lvl });
  check(`expedição Nv${lvl} montada`, ok && expeditions().length === before + 1);
  const e = expeditions()[expeditions().length - 1];
  if (!e) return;
  const dim = world.getDimension(DIM_EXP);
  await withArea(dim, "teste_exp", { x: e.origin.x, y: e.origin.y, z: e.origin.z }, { x: e.origin.x + 80, y: e.origin.y + 10, z: e.origin.z + 80 }, async () => {
    let roomsOk = 0;
    for (const r of e.rooms) {
      const o = { x: e.origin.x + r.i * 16, y: e.origin.y, z: e.origin.z + r.j * 16 };
      const wall = dim.getBlock({ x: o.x, y: o.y + 6, z: o.z + 3 });
      const inner = dim.getBlock({ x: o.x + 3, y: o.y + 5, z: o.z + 3 });
      if (wall && !wall.isAir && inner?.isAir) roomsOk++;
      if (r.type === "descanso") check("fogueira na sala de descanso", dim.getBlock({ x: o.x + 8, y: o.y + 1, z: o.z + 8 })?.typeId === "minecraft:campfire");
      if (r.type === "puzzle") check("3 alavancas no puzzle", (r.levers ?? []).every((l) => dim.getBlock(l)?.typeId === "minecraft:lever"));
      if (r.type === "tesouro") {
        check("baú na sala de tesouro", dim.getBlock({ x: o.x + 8, y: o.y + 1, z: o.z + 8 })?.typeId === "minecraft:chest");
        check("baú de tesouro é compartilhado", isSharedChest({ x: o.x + 8, y: o.y + 1, z: o.z + 8 }));
      }
    }
    check(`paredes e interior das ${e.rooms.length} salas`, roomsOk === e.rooms.length, `${roomsOk}/${e.rooms.length}`);
    // mapa ASCII
    const sym: Record<string, string> = { entrada: "E", combate: "C", elite: "X", plataformas: "P", armadilha: "A", puzzle: "?", tesouro: "$", descanso: "F", guardiao: "G" };
    for (let j = 0; j < 5; j++) {
      let line = "";
      for (let i = 0; i < 5; i++) line += e.grid.get(`${i},${j}`) ? sym[e.grid.get(`${i},${j}`)!.type] : ".";
      log("   mapa " + line);
    }
  });
}

async function testBoss() {
  const flagBefore = worldGet<boolean>("zefira_derrotada", false);
  const cdBefore = worldGet<number>("zefira_cd", 0);
  worldSet("zefira_cd", 0);
  const dim = arqDim();
  await withArea(dim, "teste_boss", { x: TRONO.c.x - 24, y: TRONO.c.y - 2, z: TRONO.c.z - 24 }, { x: TRONO.c.x + 24, y: TRONO.c.y + 10, z: TRONO.c.z + 24 }, async () => {
    despawnBoss();
    worldSet("zefira_derrotada", false);
    await wait(2);
    check("Zéfira invocada", summonZefira());
    await wait(4);
    const st = bossState();
    if (!st) return check("estado do boss", false);
    const e = st.e;
    const h = e.getComponent("minecraft:health")!;
    check("vida base 300", Math.round(h.effectiveMax) === 300, String(h.effectiveMax));
    const hit = async (frac: number) => {
      e.applyDamage(h.effectiveMax * frac, { cause: "override" as any });
      await wait(6);
    };
    await hit(0.36);
    check("fase 2 em <66%", st.phase === 2, `fase ${st.phase}, vida ${h.currentValue.toFixed(0)}`);
    const adds = dim.getEntities({ tags: ["zefira_add"] });
    check("2 Brisantes invocados na fase 2", adds.length === 2, String(adds.length));
    const hpShield = h.currentValue;
    await hit(0.2);
    check("escudo: imune com Brisantes vivos", Math.abs(h.currentValue - hpShield) < 0.01, `${hpShield.toFixed(0)} → ${h.currentValue.toFixed(0)}`);
    adds[0].teleport({ x: TRONO.c.x + 40, y: TRONO.c.y + 2, z: TRONO.c.z });
    await wait(6);
    check("Brisante que foge volta para a arena", distXZ(adds[0].location, TRONO.c) < 22, distXZ(adds[0].location, TRONO.c).toFixed(1));
    for (const a of adds) a.kill();
    await wait(6);
    check("escudo cai sem Brisantes", !st.addsAlive);
    await hit(0.35);
    check("fase 3 em <33%", st.phase === 3, `fase ${st.phase}`);
    let died = false;
    const sub = world.afterEvents.entityDie.subscribe((ev) => {
      if (ev.deadEntity.typeId === "fendas:zefira") died = true;
    });
    e.applyDamage(9999, { cause: "override" as any });
    await wait(10);
    world.afterEvents.entityDie.unsubscribe(sub);
    check("Zéfira morre e dispara recompensas", died && !bossState());
    check("bandeira de Era registrada na vitória", worldGet<boolean>("zefira_derrotada", false));
    // derrota do grupo: ninguém vivo na arena → Zéfira e Brisantes somem em ~10 s
    worldSet("zefira_cd", 0);
    check("reinvocação", summonZefira());
    await wait(4);
    const st2 = bossState();
    if (st2) {
      st2.e.applyDamage(st2.e.getComponent("minecraft:health")!.effectiveMax * 0.4, { cause: "override" as any });
      await wait(6);
    }
    await wait(230);
    check("sem ninguém vivo na arena: Zéfira some", !bossState() && dim.getEntities({ type: "fendas:zefira" }).length === 0);
    check("…e leva os Brisantes junto", dim.getEntities({ tags: ["zefira_add"] }).length === 0, String(dim.getEntities({ tags: ["zefira_add"] }).length));
  });
  // restaura o estado do mundo (teste não conta como vitória)
  worldSet("zefira_derrotada", flagBefore);
  worldSet("zefira_cd", cdBefore);
}

export async function runSelfTest(what: string) {
  fails = 0;
  const all = what === "" || what === "tudo";
  log(`===== AUTOTESTE (${what || "tudo"}) =====`);
  if (what === "debug") {
    const tam = world.tickingAreaManager;
    log("ticking:", tam.chunkCount, "/", tam.maxChunkCount, JSON.stringify(tam.getAllTickingAreas().map((t) => t.identifier)));
    log("arq_gen:", worldGet<number>("arq_gen", 0), "pads:", worldGet<unknown[]>("arq_pads", []).length);
    return;
  }
  if (what.startsWith("ta ")) {
    const [x, z, r, y0, y1] = what.split(" ").slice(1).map(Number);
    const tam = world.tickingAreaManager;
    const dim = arqDim();
    const id = "dbg_" + system.currentTick;
    const opts = { dimension: dim, from: { x: x - r, y: y0, z: z - r }, to: { x: x + r, y: y1, z: z + r } };
    log("dbg cap", tam.hasCapacity(opts));
    let done = false;
    tam.createTickingArea(id, opts).then(() => { done = true; log("dbg resolvido"); }, (e) => log("dbg rejeitado", String(e)));
    for (let i = 0; i < 12; i++) {
      await wait(20);
      const ta = tam.getTickingArea(id);
      const corners = [[x - r, z - r], [x + r, z - r], [x - r, z + r], [x + r, z + r], [x, z]].map(([a, b]) => (dim.isChunkLoaded({ x: a, y: 100, z: b }) ? 1 : 0)).join("");
      log("dbg t", i, "full", ta?.isFullyLoaded, "chunks", ta?.chunkCount, "cantos", corners, "done", done);
      if (done) break;
    }
    tam.removeTickingArea(id);
    return;
  }
  try {
    if (all || what === "defs") await testDefs();
    if (all || what === "gerar") await testGen();
    if (all || what === "mobs") await testMobs();
    if (all || what.startsWith("exp")) await testExp(parseInt(what.split(" ")[1] ?? "4") || 4);
    if (all || what === "boss") await testBoss();
  } catch (e) {
    fails++;
    log("ERRO NO TESTE:", String(e), (e as Error)?.stack ?? "");
  }
  log(`===== AUTOTESTE ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

void DIM_ARQ;
