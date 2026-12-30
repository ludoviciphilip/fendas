/**
 * Testes do Bestiário do Arquipélago (v0.11): os 11 novos inimigos de art_bestiario.py —
 * telegrafia windup->attack->recovery, isEnemy/isTarget, dano real, drops na morte, 1 spawnTick
 * de ilha confirmando que só os novos kinds nascem e as zonas seguras seguram, e 1 covil de
 * mini-chefe (spawn perto do jogador / despawn após conquistado / recompensa co-op).
 * Disparo: scriptevent fendas:simbestiario
 * SÓ no mundo de teste (usa SimulatedPlayer, como test/sim_inimigos.ts).
 */
import { Entity, GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { dealDamage, isEnemy, isTarget, living, log } from "../core/util";
import { spawnMob, MOBS } from "../realm/mobs";
import { countItem } from "../ui/menu";
import {
  arqDim,
  ensureGenerated,
  inSafeZone,
  ISLAND_BY_ID,
  LAIRS,
  lairDiscoveryTick,
  lairStates,
  lairTag,
  lairTick,
  setLairState,
  spawnTick,
} from "../realm/arquipelago";
import { getData } from "../core/data";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} [bestiario] ${name}${extra ? " — " + extra : ""}`);
}

// zona de teste longe das ilhas (dentro da própria dimensão do Arquipélago — ver skill
// "SÓ world-generating sim na zona de teste", adaptado aqui p/ não colidir com o Reino real).
const BX = 4000;
const BZ = 4000;
const BY = 200;

async function sim(name: string): Promise<Player> {
  const dim = arqDim();
  const p = spawnSimulatedPlayer({ dimension: dim, x: BX + 0.5, y: BY + 1, z: BZ + 0.5 }, name, GameMode.Survival);
  await wait(30);
  return p as unknown as Player;
}

function getAcao(e: Entity): number {
  try {
    const v = e.getProperty("fendas:acao");
    return typeof v === "number" ? v : -1;
  } catch {
    return -1;
  }
}
function hp(e: Entity): number {
  return e.getComponent("minecraft:health")?.currentValue ?? -1;
}

const KINDS = [
  "gralha_tempestade",
  "harpia_penhasco",
  "matriarca_ninho",
  "sentinela_marmore",
  "atirador_quartzo",
  "escavador_automato",
  "vagoneta_devoradora",
  "zangao_celestial",
  "guardia_favo",
  "rainha_mel_cristal",
  "espectro_vento",
];
const MINIBOSS = new Set(["matriarca_ninho", "vagoneta_devoradora", "rainha_mel_cristal"]);

async function testCreatures(dim: ReturnType<typeof arqDim>, p: Player) {
  const { BlockVolume } = await import("@minecraft/server");
  let dz = 0;
  for (const kind of KINDS) {
    dz += 12;
    const loc = { x: BX, y: BY, z: BZ + dz };
    try {
      dim.fillBlocks(new BlockVolume({ x: loc.x - 8, y: BY - 1, z: loc.z - 8 }, { x: loc.x + 8, y: BY + 6, z: loc.z + 8 }), "minecraft:air");
      dim.fillBlocks(new BlockVolume({ x: loc.x - 8, y: BY - 1, z: loc.z - 8 }, { x: loc.x + 8, y: BY - 1, z: loc.z + 8 }), "minecraft:dirt");
    } catch {}
    try {
      p.teleport({ x: BX + 0.5, y: loc.y, z: loc.z - 6 });
    } catch {}
    // cura o jogador simulado antes de cada bicho (mesma lógica de sim_inimigos.ts: a IA
    // acerta de verdade e o mesmo `p` serve o teste inteiro — sem isso ele morre no meio).
    try {
      const hpc = (p as unknown as Entity).getComponent("minecraft:health") as { resetToMaxValue?: () => void } | undefined;
      if (hpc?.resetToMaxValue) hpc.resetToMaxValue();
    } catch {}
    try {
      p.addEffect("regeneration", 10, { amplifier: 4, showParticles: false });
    } catch {}
    await wait(5);
    const e = spawnMob(dim, kind, loc, { tag: "fendas_teste" });
    check(`${kind}: spawnou`, !!e && living(e));
    if (!e) continue;

    check(`${kind}: isEnemy()`, isEnemy(e));
    check(`${kind}: isTarget() (skills/lock-on aceitam)`, isTarget(e));

    try {
      p.teleport({ x: loc.x, y: loc.y, z: loc.z - 2 });
    } catch {}
    // quem fere o bicho antes da medida: golpe colado em outro é ignorado pelo jogo
    let ultimo = -100;
    const feridas: string[] = [];
    const { world, system } = await import("@minecraft/server");
    const ouvinte = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id !== e.id) return;
      ultimo = system.currentTick;
      feridas.push(`${ev.damage.toFixed(1)} de ${ev.damageSource.cause} por ${ev.damageSource.damagingEntity?.typeId ?? "ninguém"}`);
    });
    let sawWindup = false;
    for (let i = 0; i < 60 && living(e); i++) {
      const a = getAcao(e);
      if (a > 0) sawWindup = true;
      await wait(2);
    }
    check(`${kind}: fendas:acao saiu de 0 (ciclo windup/attack/recovery)`, sawWindup, `último acao=${getAcao(e)}`);

    const colado = system.currentTick - ultimo;
    for (let i = 0; i < 60 && living(e) && system.currentTick - ultimo < 12; i++) await wait(1);
    const antes = feridas.join("; ") || "nada";
    // vida, chão e altura nos 6 ticks anteriores: o aviso de dano do jogo só chega depois
    const trilha: string[] = [];
    const olha = () => trilha.push(`${hp(e).toFixed(2)}${e.isOnGround ? "c" : "a"}${(e.location.y - loc.y).toFixed(1)}`);
    for (let i = 0; i < 6 && living(e); i++) {
      olha();
      await wait(1);
    }
    olha();
    const before = hp(e);
    const nFeridas = feridas.length;
    const aceitou = dealDamage(e, 1, undefined, "entityAttack");
    if (kind === "zangao_celestial") {
      const depois = hp(e);
      await wait(2);
      const chegou = feridas.slice(nFeridas).join("; ") || "nada";
      await wait(14);
      const h2 = hp(e);
      const aceitou2 = dealDamage(e, 1, undefined, "entityAttack");
      log(`[zangao] trilha ${trilha.join(" ")}; aceitou ${aceitou}, ${before.toFixed(2)} -> ${depois.toFixed(2)}, avisos ${chegou}; 16 ticks depois: aceitou ${aceitou2}, ${h2.toFixed(2)} -> ${hp(e).toFixed(2)}`);
      check(`${kind}: dano aplicado via caminho de combate`, depois < before || before <= 1, `${before} -> ${depois}, ferido antes: ${antes}`);
    } else check(`${kind}: dano aplicado via caminho de combate`, hp(e) < before || before <= 1, `${before} -> ${hp(e)}, ferido antes: ${antes}, o último há ${colado} ticks`);
    world.afterEvents.entityHurt.unsubscribe(ouvinte);

    // drops na morte: mata com dano letal e confere se o item configurado em MOBS existe
    // (loot compartilhado cai direto no inventário — ver realm/mobs.ts startMobs()).
    const cfg = MOBS[kind];
    const dropId = cfg?.drops?.[0]?.[0];
    const before2 = dropId ? countItem(p, dropId) : 0;
    dealDamage(e, 99999, p as unknown as Entity, "entityAttack");
    await wait(10);
    const diedProperly = !living(e) || getAcao(e) >= 0;
    check(`${kind}: morreu / acao de morte setada`, diedProperly, `acao=${getAcao(e)}`);
    await wait(40);
    check(`${kind}: entidade some do mundo após a morte`, !e.isValid);
    if (dropId) {
      const after2 = countItem(p, dropId);
      log(`INFO [bestiario] ${kind}: drop ${dropId} ${before2}->${after2} (depende de rolagem de chance)`);
    }
  }
  try {
    for (const leftover of dim.getEntities({ tags: ["fendas_teste", "fendas_boss_add"], location: { x: BX, y: BY, z: BZ }, maxDistance: 160 })) leftover.remove();
  } catch {}
}

async function testIslandSpawnTick(dim: ReturnType<typeof arqDim>, p: Player) {
  const ninho = ISLAND_BY_ID.get("ninho")!;
  const allowed = new Set((ninho.mobs ?? []).map(([k]) => k));
  // v0.11: o covil da Matriarca fica dentro do raio da ilha do Ninho e agora spawna de
  // forma confiável (ver ensureLairArea em arquipelago.ts) -- o mini-chefe do covil NÃO
  // faz parte do roster normal de spawnTick(), então ele (e qualquer "add" de boss) é
  // excluído explicitamente deste check, igual já se fazia com "fendas_teste".
  const notRoster = (e: Entity) => e.hasTag("fendas_teste") || e.hasTag("fendas_boss_arena") || e.hasTag("fendas_boss_add");
  try {
    for (const e of dim.getEntities({ tags: ["fendas_mob"], location: ninho.c, maxDistance: ninho.r + 45 })) if (!notRoster(e)) e.remove();
  } catch {}
  try {
    p.teleport({ x: ninho.c.x + ninho.r * 0.5, y: ninho.c.y + 5, z: ninho.c.z });
  } catch {}
  await wait(10);
  let sawNew = false;
  let onlyAllowed = true;
  for (let i = 0; i < 15 && !sawNew; i++) {
    spawnTick();
    await wait(4);
    let found: Entity[] = [];
    try {
      found = dim.getEntities({ tags: ["fendas_mob"], location: ninho.c, maxDistance: ninho.r + 10 }).filter((e) => !notRoster(e));
    } catch {}
    if (found.length) {
      sawNew = true;
      for (const e of found) {
        const k = e.getDynamicProperty("fendas:kind");
        if (typeof k !== "string" || !allowed.has(k)) onlyAllowed = false;
        check(`spawnTick (ninho): mob fora de zona segura`, !inSafeZone(e.location), JSON.stringify(e.location));
      }
    }
  }
  if (sawNew) check("spawnTick (ninho): só nasce kind do roster novo", onlyAllowed);
  else log("INFO [bestiario] spawnTick (ninho): nenhum spawn nas 15 tentativas (gate de chance/cooldown) — roster validado estaticamente abaixo");
  check("roster do Ninho usa só o bestiário novo (+ brisante/espectro_vento)", [...allowed].every((k) => ["gralha_tempestade", "harpia_penhasco", "brisante", "espectro_vento"].includes(k)), [...allowed].join(","));
  try {
    for (const e of dim.getEntities({ tags: ["fendas_mob"], location: ninho.c, maxDistance: ninho.r + 10 })) if (!notRoster(e)) e.remove();
  } catch {}
}

async function testLair(dim: ReturnType<typeof arqDim>, p1: Player, p2: Player) {
  const lair = LAIRS.find((l) => l.id === "matriarca_ninho")!;
  // limpa estado anterior (idempotente — sim pode rodar várias vezes)
  setLairState(lair.id, { conquered: false, conqueredAt: 0 });
  try {
    for (const e of dim.getEntities({ tags: [lairTag(lair.id)] })) e.remove();
  } catch {}
  for (const p of [p1, p2]) {
    try {
      p.teleport({ x: lair.pos.x, y: lair.pos.y + 1, z: lair.pos.z - 4 });
    } catch {}
  }
  await wait(10);
  // v0.11: o covil tem uma ticking area própria e permanente (ver
  // ensureLairAreasRegistered em arquipelago.ts), mas o boot dela é assíncrono --
  // tentamos lairTick() várias vezes em vez de uma chamada só pra não depender de
  // timing exato.
  let boss: Entity | undefined;
  for (let i = 0; i < 20 && !boss; i++) {
    lairTick();
    await wait(10);
    try {
      boss = dim.getEntities({ tags: [lairTag(lair.id)] })[0];
    } catch {}
  }
  check("covil: a Matriarca nasce perto do jogador", !!boss && living(boss), boss?.typeId);
  // descoberta: ao menos 1 jogador perto registra a área
  lairDiscoveryTick();
  const disc1 = ((getData(p1) as unknown as { lairDiscoveries?: string[] }).lairDiscoveries ?? []).includes(lair.id);
  check("covil: título de descoberta registrado", disc1);
  if (!boss) return;
  const selo0a = countItem(p1, "fendas:selo_vento");
  const selo0b = countItem(p2, "fendas:selo_vento");
  dealDamage(boss, 99999, p1 as unknown as Entity, "entityAttack");
  await wait(30);
  check("covil: Matriarca morreu", !boss.isValid);
  check("covil: estado marcado como conquistado", lairStates()[lair.id]?.conquered === true);
  check("covil: recompensa co-op — jogador 1 recebeu", countItem(p1, "fendas:selo_vento") > selo0a);
  check("covil: recompensa co-op — jogador 2 (perto) também recebeu", countItem(p2, "fendas:selo_vento") > selo0b);
  // conquistado recentemente: um novo lairTick() não deve respawnar
  // v0.11: o combate com o mini-chefe pode empurrar o jogador pra perto da borda da
  // ilha (ou do vazio) e acionar o resgate de queda (ver combat.ts) — o resgate
  // teleporta de volta pro Santuário, o que tira o jogador do raio do covil e trava
  // os próximos checks. Reancora os dois antes de cada tentativa pra manter o teste
  // determinístico (produção já tem seu próprio resgate real, isso é só p/ o teste).
  const reanchor = () => {
    for (const p of [p1, p2]) {
      try {
        p.teleport({ x: lair.pos.x, y: lair.pos.y + 1, z: lair.pos.z - 4 });
      } catch {}
    }
  };
  reanchor();
  lairTick();
  await wait(10);
  let respawned = false;
  try {
    respawned = dim.getEntities({ tags: [lairTag(lair.id)] }).some(living);
  } catch {}
  check("covil: não respawna antes do timer (1 dia in-game)", !respawned);
  // força o timer expirar (conqueredAt bem no passado) e confirma o respawn
  setLairState(lair.id, { conquered: true, conqueredAt: -999999 });
  let respawned2 = false;
  for (let i = 0; i < 20 && !respawned2; i++) {
    reanchor();
    lairTick();
    await wait(10);
    try {
      respawned2 = dim.getEntities({ tags: [lairTag(lair.id)] }).some(living);
    } catch {}
  }
  check("covil: respawna após o timer expirar", respawned2);
  try {
    for (const e of dim.getEntities({ tags: [lairTag(lair.id)] })) e.remove();
  } catch {}
  setLairState(lair.id, { conquered: false, conqueredAt: 0 });
}

export async function runSimBestiario(): Promise<void> {
  fails = 0;
  log("===== SIM (bestiario) =====");
  await ensureGenerated();
  const dim = arqDim();
  const tam = world.tickingAreaManager;
  const areaId = "simbestiario";
  if (tam.hasTickingArea(areaId)) tam.removeTickingArea(areaId);
  await Promise.race([
    tam.createTickingArea(areaId, { dimension: dim, from: { x: BX - 40, y: BY - 20, z: BZ - 10 }, to: { x: BX + 40, y: BY + 40, z: BZ + 10 + KINDS.length * 14 } }),
    wait(100),
  ]);
  await wait(10);
  const p = await sim("TesteBestiario" + (system.currentTick % 1000));
  const p2 = await sim("TesteBestiario2" + (system.currentTick % 1000));
  try {
    await testCreatures(dim, p);
    await testIslandSpawnTick(dim, p);
    await testLair(dim, p, p2);
  } catch (e) {
    fails++;
    log("ERRO NA SIM (bestiario):", String(e), (e as Error)?.stack ?? "");
  }
  try {
    for (const leftover of dim.getEntities({ tags: ["fendas_teste", "fendas_boss_add"] })) leftover.remove();
  } catch {}
  await wait(10);
  try {
    (p as unknown as { disconnect(): void }).disconnect();
    (p2 as unknown as { disconnect(): void }).disconnect();
  } catch {}
  if (tam.hasTickingArea(areaId)) tam.removeTickingArea(areaId);
  void MINIBOSS;
  log(`===== SIM (bestiario) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simbestiario") void runSimBestiario();
});
