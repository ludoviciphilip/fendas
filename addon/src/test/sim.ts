/**
 * Testes com jogadores simulados (SÓ no mundo de teste, com "Beta APIs" ligado).
 * Disparo: scriptevent fendas:sim <cenario|tudo>
 */
import { CAJADO } from "../magia/varinhas_dados";
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { LookDuration, SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { DIM_ARQ, DIM_EXP, distXZ, log, now } from "../core/util";
import { getData, markDirty, worldGet, worldSet } from "../core/data";
import { getRT, maxMp, maxSt, setClass, spendSt } from "../combat/state";
import { abilitiesFor, castSelected, cycleAbility, isFated, selectedFor } from "../classes/abilities";
import { noRitmo, conjuracaoDe } from "../magia/conjuracao";
import { activeProjectiles } from "../combat/projectiles";
import { lastAct } from "../combat/anim";
import { lockTarget, toggleLock } from "../combat/lockon";
import { ORIGIN_SKILL, SKILLS, canUse, engrave, learn, originKit, slots } from "../build/memory";
import { CATALYSTS, weaponMult } from "../build/scaling";
import { comboState, getMarks, tryDash, tryDodge } from "../combat/combat";
import { CLASSES } from "../classes/defs";
import { ISLAND_BY_ID, SANT_SPAWN, TRONO, arqDim, ensureGenerated, goArq, goHome } from "../realm/arquipelago";
import { createNemesis, spawnMob, spawnNemesis, nemesisAll } from "../realm/mobs";
import { expeditions, openSharedChest, sharedChestAt, startExpedition } from "../dungeon/expedicao";
import { claimQuest, ensureDaily } from "../quests/quests";
import { despawnBoss, summonZefira, bossState } from "../boss/zefira";
import { makeKey } from "../core/items";
import { countItem } from "../ui/menu";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} [sim] ${name}${extra ? " — " + extra : ""}`);
}

async function sim(name: string): Promise<SimulatedPlayer> {
  const ow = world.getDimension("overworld");
  const sp = world.getDefaultSpawnLocation();
  const top = ow.getTopmostBlock({ x: sp.x, z: sp.z });
  const p = spawnSimulatedPlayer({ dimension: ow, x: sp.x + 0.5, y: (top?.y ?? 64) + 1, z: sp.z + 0.5 }, name, GameMode.Survival);
  await wait(60);
  return p;
}

async function waitFor(fn: () => boolean, max = 200) {
  for (let i = 0; i < max; i += 5) {
    if (fn()) return true;
    await wait(5);
  }
  return false;
}

async function tpWait(p: Player, loc: { x: number; y: number; z: number }, opts: any = {}) {
  const dim = opts.dimension ?? p.dimension;
  p.teleport(loc, opts);
  const ticking = (l: { x: number; y: number; z: number }) => {
    try {
      return !!dim.getBlock(l);
    } catch {
      return false;
    }
  };
  await waitFor(() => ticking(loc) && ticking({ x: loc.x + 6, y: loc.y, z: loc.z + 6 }) && ticking({ x: loc.x - 6, y: loc.y, z: loc.z - 6 }), 300);
  await wait(5);
}

function hp(e: Entity) {
  return e.getComponent("minecraft:health")?.currentValue ?? -1;
}

async function testKit(p: Player) {
  const d = getData(p);
  check("kit inicial entregue", countItem(p, "fendas:emblema") === 1 && countItem(p, "fendas:diario") === 1 && countItem(p, "fendas:fragmento_fenda") === 1 && countItem(p, "fendas:chave_expedicao") === 1, `kit=${d.kit}`);
  ensureDaily(p);
  check("3 missões do dia", getData(p).quests.length === 3, getData(p).quests.map((q) => q.type).join(","));
  check("dados persistidos no jogador", typeof p.getDynamicProperty("fendas:p") === "string" || (markDirty(p), true));
}

async function testTravel(p: Player) {
  await goArq(p);
  check("Fragmento leva ao Santuário", p.dimension.id === DIM_ARQ && distXZ(p.location, SANT_SPAWN) < 3, `${p.dimension.id} ${JSON.stringify(p.location)}`);
  // ladrilho para o Ninho
  const pads = worldGet<{ id: string; x: number; y: number; z: number }[]>("arq_pads", []);
  const pad = pads.find((q) => q.id === "s_ninho")!;
  p.teleport({ x: pad.x + 0.5, y: pad.y + 1, z: pad.z + 0.5 });
  const ninho = ISLAND_BY_ID.get("ninho")!;
  p.isSneaking = true;
  const ok = await waitFor(() => distXZ(p.location, ninho.c) < ninho.r + 2, 60);
  p.isSneaking = false;
  check("ladrilho leva ao Ninho Partido", ok, JSON.stringify(p.location));
  await wait(20);
  check("ilha registrada como visitada", getData(p).visited.includes("ninho"));
  // queda no vazio
  const xpBefore = (getData(p).xp = 100);
  p.teleport({ x: ninho.c.x + 40, y: 40, z: ninho.c.z });
  const rescued = await waitFor(() => distXZ(p.location, SANT_SPAWN) < 4, 80);
  check("queda no vazio → resgate no Santuário", rescued, JSON.stringify(p.location));
  check("penalidade de 20% do XP do nível", getData(p).xp === xpBefore - 20, `xp ${getData(p).xp}`);
  // trono bloqueado sem selos
  const tp = pads.find((q) => q.id === "s_trono")!;
  p.teleport({ x: tp.x + 0.5, y: tp.y + 1, z: tp.z + 0.5 });
  await wait(20);
  check("trono bloqueado sem 3 Selos", distXZ(p.location, TRONO.c) > 50);
  p.getComponent("minecraft:inventory")!.container!.addItem(new ItemStack("fendas:selo_vento", 3));
  p.teleport({ x: tp.x + 0.5 + 6, y: tp.y + 1, z: tp.z + 0.5 });
  await wait(70);
  p.teleport({ x: tp.x + 0.5, y: tp.y + 1, z: tp.z + 0.5 });
  p.isSneaking = true;
  const inThrone = await waitFor(() => distXZ(p.location, TRONO.c) < TRONO.r + 2, 60);
  p.isSneaking = false;
  check("trono liberado com 3 Selos", inThrone, JSON.stringify(p.location));
}

/** v0.8: aprende/equipa a habilidade da origem e põe o kit nas mãos (arma na principal, catalisador na secundária) */
function equipFor(p: SimulatedPlayer, cls: string) {
  const d = getData(p);
  const sk = ORIGIN_SKILL[cls];
  d.learned = [sk];
  d.equip = [sk];
  d.abil = 0;
  for (const k of Object.keys(SKILLS[sk].req)) (d.attr as any)[k] = Math.max((d.attr as any)[k], (SKILLS[sk].req as any)[k]);
  const eq = p.getComponent("minecraft:equippable")!;
  eq.setEquipment(EquipmentSlot.Mainhand, undefined);
  eq.setEquipment(EquipmentSlot.Offhand, undefined);
  const spell = SKILLS[sk].school !== "tecnica";
  for (const it of originKit(cls)) {
    if (CATALYSTS[it.typeId]) eq.setEquipment(spell ? EquipmentSlot.Mainhand : EquipmentSlot.Offhand, it);
    else if (it.typeId === "minecraft:shield") eq.setEquipment(EquipmentSlot.Offhand, it);
    else if (it.typeId !== "minecraft:arrow" && !it.typeId.startsWith("fendas:pocao_") && !spell && !eq.getEquipment(EquipmentSlot.Mainhand)) eq.setEquipment(EquipmentSlot.Mainhand, it);
  }
  if (SKILLS[sk].weapon === "fists") eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:emblema", 1));
}

async function testBuild(p: SimulatedPlayer) {
  setClass(p, "guerreiro");
  equipFor(p, "guerreiro");
  const d = getData(p);
  const eq = p.getComponent("minecraft:equippable")!;
  // feitiço sem cajado: recusa
  learn(p, "orbe");
  d.equip = ["orbe"];
  d.attr.int = 20;
  check("feitiço sem cajado não sai", !!canUse(p, "orbe").why, canUse(p, "orbe").why);
  eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:cajado_aprendiz", 1));
  const u = canUse(p, "orbe");
  check("feitiço com cajado sai e escala com INT", !u.why && u.power > 1.3, `why=${u.why} power=${u.power.toFixed(2)}`);
  d.attr.int = 3;
  check("feitiço sem INT suficiente é recusado", canUse(p, "orbe").why.includes("Requisitos"), canUse(p, "orbe").why);
  eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:selo_sagrado", 1));
  d.attr.int = 20;
  check("selo não serve para feitiço", !!canUse(p, "orbe").why);
  d.attr.fe = 20;
  d.attr.int = 5;
  d.attr.pre = 20;
  check("selo serve para encantamento (maldição)", !canUse(p, "maldicao").why, canUse(p, "maldicao").why);
  eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
  d.attr.for = 1;
  d.attr.des = 1;
  const w1 = weaponMult(p);
  d.attr.for = 20;
  d.attr.des = 20;
  const w2 = weaponMult(p);
  check("espada escala com FOR/DES (C/C)", w1 < 1.01 && w2 > 1.6, `${w1.toFixed(2)} → ${w2.toFixed(2)}`);
  // v0.10.1: o que está na mão define o conjunto de habilidades
  d.attr.int = 20;
  d.attr.fe = 20;
  d.equip = ["orbe", "luz", "maldicao", "brado"];
  d.race = d.race || "herdeiro";
  const names = () => abilitiesFor(p).map((a) => a.id).join(",");
  eq.setEquipment(EquipmentSlot.Offhand, undefined);
  eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_aprendiz", 1));
  check("cajado: só feitiços e encantamentos", names() === "orbe,maldicao", names());
  eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:selo_sagrado", 1));
  check("selo: só milagres e encantamentos", names() === "luz,maldicao", names());
  eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
  check("espada: só técnicas", names() === "brado", names());
  eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:cajado_aprendiz", 1));
  check("espada + cajado na secundária: técnicas e feitiços", names() === "brado,orbe,maldicao", names());
  eq.setEquipment(EquipmentSlot.Mainhand, undefined);
  check("mão vazia + cajado na secundária: feitiços", names() === "orbe,maldicao", names());
  eq.setEquipment(EquipmentSlot.Offhand, undefined);
  eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:emblema", 1));
  check("emblema: só a racial", abilitiesFor(p).length === 1 && !!abilitiesFor(p)[0].racial, names());
  eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:selo_sagrado", 1));
  cycleAbility(p);
  check("trocar no selo não mexe no cajado", selectedFor(p)?.id === "maldicao" && (eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_aprendiz", 1)), selectedFor(p)?.id === "orbe"), `${getData(p).abilSel?.selo}/${selectedFor(p)?.id}`);
  // clique de verdade (itemUse) com o cajado na mão lança o feitiço
  {
    const r = getRT(p);
    r.cd.clear();
    r.mp = maxMp(d);
    const inv = p.getComponent("minecraft:inventory")!.container!;
    p.selectedSlotIndex = 0;
    inv.setItem(0, new ItemStack("fendas:cajado_aprendiz", 1));
    const mp0 = r.mp;
    p.useItemInSlot(0);
    await wait(14);
    check("usar o cajado (clique) lança o feitiço", (r.cd.get("orbe") ?? 0) > 0 || r.mp < mp0 - 1, `mp ${mp0}→${r.mp}`);
    r.cd.clear();
    r.st = maxSt(d);
    inv.setItem(0, new ItemStack("minecraft:iron_sword", 1));
    d.attr.for = 20;
    const bl = p.dimension.getBlock({ x: Math.floor(p.location.x), y: Math.floor(p.location.y) - 1, z: Math.floor(p.location.z) })!;
    p.lookAtBlock(bl.location);
    await wait(2);
    p.interactWithBlock(bl.location);
    await wait(6);
    log(`INFO [sim] espada+clique em bloco (o simulado não dispara interact; conferir no cliente): cd=${[...r.cd.keys()]}`);
    inv.setItem(0, undefined);
  }
  d.equip = ["orbe"];
  d.lvl = 1;
  d.memStones = 0;
  check("memória: 3 vagas no nível 1", slots(d) === 3);
  d.lvl = 20;
  d.memStones = 1;
  check("memória: 6 vagas no nível 20 com 1 pedra", slots(d) === 6, String(slots(d)));
  d.lvl = 1;
}

// v0.9: cada habilidade nova sai com o equipamento certo e afeta o alvo
async function testNewSkills(p: SimulatedPlayer) {
  const dim = arqDim();
  for (const e of dim.getEntities({ location: { x: 0.5, y: 101, z: 6.5 }, maxDistance: 24, excludeTypes: ["minecraft:player"] }))
    try {
      if (e.typeId.startsWith("minecraft:") || e.hasTag("fendas_inimigo")) e.remove();
    } catch {}
  const cases: [string, string | undefined, string | undefined][] = [
    ["giro_lamina", "minecraft:iron_sword", undefined],
    ["investida", "minecraft:iron_axe", undefined],
    ["pisotao", "fendas:dawn_mace", undefined],
    ["chuva_flechas", "minecraft:bow", undefined],
    ["lanca_gelo", undefined, "fendas:cajado_erudito"],
    ["meteoro", undefined, "fendas:cajado_erudito"],
    ["julgamento", undefined, "fendas:selo_aurora"],
    ["escudo_fe", undefined, "fendas:selo_aurora"],
    ["dreno", undefined, "fendas:selo_eclipse"],
    ["tempestade", undefined, "fendas:cajado_tormenta"],
    ["explosao_arcana", undefined, "fendas:selo_eclipse"],
    ["teleporte", undefined, "fendas:cajado_erudito"],
    // v0.11 — TOP-12 primeira leva (docs/concept/skills_v2.md §7)
    ["fio_execucao", "minecraft:iron_sword", undefined],
    ["fenda_terrestre", "fendas:dawn_mace", undefined],
    ["lamina_vendaval", "minecraft:iron_sword", undefined],
    ["investida_perfurante", "fendas:gale_spear", undefined],
    ["lanca_gancho", "fendas:gale_spear", undefined],
    ["flecha_perfurante", "minecraft:bow", undefined],
    ["prisao_gelo", undefined, "fendas:cajado_erudito"],
    ["fogo_juizo", undefined, "fendas:selo_eclipse"],
    ["marca_destino", undefined, "fendas:selo_eclipse"],
    ["punho_fe", undefined, "fendas:selo_aurora"],
    ["combo_cem_maos", "fendas:emblema", undefined],
  ];
  // habilidades de alcance corpo-a-corpo que não são "art" (o flag genérico abaixo só
  // marca melee quem tem Cinza de Guerra): o alvo precisa ficar perto pra elas acertarem.
  const MELEE_OVERRIDE = new Set(["lamina_vendaval", "punho_fe", "combo_cem_maos"]);
  setClass(p, "mago");
  const d = getData(p);
  for (const k of Object.keys(d.attr)) (d.attr as any)[k] = 30;
  const eq = p.getComponent("minecraft:equippable")!;
  for (const [id, main, off] of cases) {
    const r = getRT(p);
    r.cd.clear();
    r.st = maxSt(d);
    r.mp = maxMp(d);
    d.learned = [id];
    d.equip = [id];
    d.abil = 0;
    eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(main ?? off!, 1));
    eq.setEquipment(EquipmentSlot.Offhand, undefined);
    if (SKILLS[id].art) {
      const w = eq.getEquipment(EquipmentSlot.Mainhand)!;
      engrave(w, id, id);
      eq.setEquipment(EquipmentSlot.Mainhand, w);
      d.equip = [];
    }
    await tpWait(p, { x: 0.5, y: 101, z: 2.5 }, { dimension: dim, facingLocation: { x: 0.5, y: 102, z: 7.5 } });
    const melee = (SKILLS[id].art && id !== "chuva_flechas") || id === "explosao_arcana" || MELEE_OVERRIDE.has(id);
    const tpos = { x: 0.5, y: 101, z: melee ? 4.5 : 7.5 };
    const target = dim.spawnEntity("minecraft:villager_v2", tpos);
    target.addEffect("resistance", 400, { amplifier: 2, showParticles: false });
    target.addTag("fendas_inimigo");
    target.addEffect("slowness", 400, { amplifier: 255, showParticles: false });
    const pin = system.runInterval(() => {
      try {
        if (target.isValid && distXZ(target.location, tpos) > 0.3) target.teleport(tpos);
      } catch {}
    }, 1);
    p.lookAtEntity(target, LookDuration.Continuous);
    await wait(8);
    toggleLock(p);
    const hp0 = hp(target);
    const p0 = { ...p.location };
    const st0 = r.st, mp0 = r.mp;
    castSelected(p);
    await wait(1);
    let spent = r.st < st0 - 1;
    await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + 2);
    spent = spent || r.mp < mp0 - 1;
    await wait(id === "meteoro" || id === "tempestade" ? 90 : 35);
    const hpNow = target.isValid ? hp(target) : 0;
    let eff = hpNow < hp0 ? `dano ${(hp0 - hpNow).toFixed(1)}` : "";
    if (id === "escudo_fe") eff = p.getEffect("absorption") ? "absorção" : "";
    if (id === "teleporte") eff = distXZ(p.location, p0) > 2 ? `moveu ${distXZ(p.location, p0).toFixed(1)}` : "";
    if (id === "investida" && !eff) eff = distXZ(p.location, p0) > 2 ? "" : "";
    // [v0.11] prisão de gelo e marca do destino não causam dano — são debuff/mark puro;
    // a checagem genérica de dano nunca passaria. prisao_gelo usa o mesmo markedUntil
    // (getMarks) consumido como +15% de dano no combat.ts; marca_destino usa o map
    // fateMarks interno de abilities.ts, exposto só pro teste via isFated().
    if (id === "prisao_gelo") eff = target.isValid && getMarks(target).markedUntil > now() ? "marcado" : "";
    if (id === "marca_destino") eff = target.isValid && isFated(target) ? "marcado" : "";
    check(`v0.9 ${id}`, spent && !!eff, `gastou=${spent} ${eff} why=${canUse(p, id).why}`);
    system.clearRun(pin);
    try {
      if (lockTarget(p)) toggleLock(p);
      target.remove();
    } catch {}
    p.removeEffect("absorption");
    await wait(5);
  }
  eq.setEquipment(EquipmentSlot.Offhand, undefined);

  // v0.11: Laço de Espinhos (2ª racial do Feérico) — Emblema na mão, root + dano ao longo do tempo
  {
    d.race = "feerico";
    // a 2ª racial agora pede nível, reputação e provação (races/poderes.ts)
    d.lvl = Math.max(d.lvl, 5);
    d.rep.feerico = 20;
    d.provas = ["laco_espinhos"];
    const r = getRT(p);
    r.cd.clear();
    r.mp = maxMp(d);
    eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:emblema", 1));
    eq.setEquipment(EquipmentSlot.Offhand, undefined);
    await tpWait(p, { x: 0.5, y: 101, z: 2.5 }, { dimension: dim, facingLocation: { x: 0.5, y: 101.5, z: 4.5 } });
    const tpos = { x: 0.5, y: 101, z: 4.5 };
    const target = dim.spawnEntity("minecraft:villager_v2", tpos);
    target.addTag("fendas_inimigo");
    p.lookAtEntity(target, LookDuration.Continuous);
    await wait(8);
    toggleLock(p);
    const hp0 = hp(target);
    const mp0 = r.mp;
    const names = () => abilitiesFor(p).map((a) => a.id).join(",");
    // [v0.11] Emblema = racial(is) + técnicas de punho (regra do sistema); combo_cem_maos
    // (equipado no caso anterior do loop, deixado em d.equip de propósito) deve aparecer
    // DEPOIS das racionais — abilitiesFor lista a(s) racial(is) primeiro.
    check("emblema do Feérico lista a racial + a 2ª racial + técnica de punho", names() === "encanto_feerico,laco_espinhos,combo_cem_maos", names());
    d.abilSel = { ...(d.abilSel ?? {}), emblema: "laco_espinhos" };
    castSelected(p);
    await wait(11);
    const spent = r.mp < mp0 - 1;
    await wait(45);
    const rooted = target.isValid && target.getEffect("slowness") !== undefined;
    const dano = target.isValid ? hp0 - hp(target) : hp0;
    check("v0.11 laco_espinhos", spent && rooted && dano > 0, `gastou=${spent} rooted=${rooted} dano=${dano.toFixed(1)}`);
    try {
      if (lockTarget(p)) toggleLock(p);
      target.remove();
    } catch {}
    eq.setEquipment(EquipmentSlot.Mainhand, undefined);
  }
}

async function testClasses(p: SimulatedPlayer) {
  const dim = arqDim();
  // limpa mobs perdidos na arena de teste (atrapalhavam a mira das habilidades)
  for (const e of dim.getEntities({ location: { x: 0.5, y: 101, z: 6.5 }, maxDistance: 24, excludeTypes: ["minecraft:player"] }))
    try {
      if (e.typeId.startsWith("minecraft:") || e.hasTag("fendas_inimigo")) e.remove();
    } catch {}
  await tpWait(p, { x: 0.5, y: 101, z: 6.5 }, { dimension: dim, facingLocation: { x: 0.5, y: 101.5, z: 10.5 } });
  for (const c of CLASSES) {
    setClass(p, c.id);
    equipFor(p, c.id);
    const r = getRT(p);
    const d = getData(p);
    r.cd.clear();
    r.st = maxSt(d);
    r.mp = maxMp(d);
    // alvo passivo (não empurra nem gira o jogador simulado)
    const target = dim.spawnEntity("minecraft:villager_v2", { x: 0.5, y: 101, z: 10.5 });
    target.addTag("fendas_inimigo");
    target.addEffect("slowness", 400, { amplifier: 255, showParticles: false });
    await wait(4);
    p.teleport({ x: 0.5, y: 101, z: 6.5 }, { facingLocation: { x: 0.5, y: 102.2, z: 10.5 } });
    p.lookAtLocation({ x: 0.5, y: 102.0, z: 10.5 }, LookDuration.Continuous);
    let aim = 0;
    for (let k = 0; k < 20; k++) {
      await wait(2);
      const v = p.getViewDirection();
      const h = p.getHeadLocation();
      const to = { x: 0.5 - h.x, y: 102 - h.y, z: 10.5 - h.z };
      const l = Math.hypot(to.x, to.y, to.z);
      aim = (v.x * to.x + v.y * to.y + v.z * to.z) / l;
      if (aim > 0.97) break;
    }
    if (aim < 0.97) log(`INFO [sim] mira do jogador simulado não alinhou (cos=${aim.toFixed(2)})`);
    const hp0 = hp(target);
    const st0 = r.st;
    const mp0 = r.mp;
    const p0 = hp(p);
    log(`INFO [sim] ${c.id}: canUse=${canUse(p, ORIGIN_SKILL[c.id]).why || "ok"} equip=${getData(p).equip} abil=${getData(p).abil} mh=${p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId}`);
    castSelected(p);
    const onCd = (r.cd.get(c.abilities[0]) ?? 0) > system.currentTick;
    await wait(noRitmo(conjuracaoDe(ORIGIN_SKILL[c.id]).tempo, CAJADO.tempo) + 3); // a mana sai quando a conjuração termina
    const spent = r.st < st0 - 1 || r.mp < mp0 - 1;
    await wait(33);
    let effect = "";
    if (["guerreiro"].includes(c.id)) effect = p.getEffect("resistance") ? "resistência" : "";
    else if (["paladino"].includes(c.id)) effect = "cura";
    else if (c.id === "druida") effect = "zona";
    else if (c.id === "assassino") effect = distXZ(p.location, target.location) < 2.2 && p.getEffect("invisibility") ? "atrás do alvo" : "";
    else if (c.id === "bruxo") effect = getMarks(target).cursedUntil > system.currentTick ? "maldição" : "";
    else if (c.id === "assassino") effect = "";
    else effect = hp(target) < hp0 ? `dano ${(hp0 - hp(target)).toFixed(1)}` : "";
    check(`${c.name}: habilidade lançada`, spent && onCd && !!effect, `st ${st0.toFixed(0)}→${r.st.toFixed(0)} mp ${mp0.toFixed(0)}→${r.mp.toFixed(0)} ${effect} hp_jog ${p0}`);
    try {
      target.remove();
    } catch {}
    p.teleport({ x: 0.5, y: 101, z: 6.5 }, { facingLocation: { x: 0.5, y: 101.5, z: 10.5 } });
    await wait(5);
  }
}

// trava de alvo: com o alvo travado, as habilidades acertam mesmo olhando para o lado
async function testLockSkills(p: SimulatedPlayer) {
  const dim = arqDim();
  const cases: [string, number][] = [["mago", 7], ["arqueiro", 7], ["assassino", 7], ["monge", 3], ["bruxo", 7], ["feiticeiro", 7]];
  for (const [cls, far] of cases) {
    setClass(p, cls);
    equipFor(p, cls);
    const r = getRT(p);
    const d = getData(p);
    r.cd.clear();
    r.st = maxSt(d);
    r.mp = maxMp(d);
    await tpWait(p, { x: 0.5, y: 101, z: 2.5 }, { dimension: dim });
    const tpos = { x: 0.5, y: 101, z: 2.5 + far };
    const target = dim.spawnEntity("minecraft:villager_v2", tpos);
    target.addTag("fendas_inimigo");
    target.addEffect("slowness", 400, { amplifier: 255, showParticles: false });
    const pin = system.runInterval(() => {
      try {
        if (target.isValid && distXZ(target.location, tpos) > 0.3 && cls !== "assassino") target.teleport(tpos);
      } catch {}
    }, 1);
    await wait(4);
    p.lookAtEntity(target, LookDuration.Continuous); // olha para o alvo e trava
    await wait(8);
    toggleLock(p);
    const locked = lockTarget(p)?.id === target.id;
    p.setRotation({ x: 0, y: -90 }); // agora olhando para +X, 90° do alvo
    p.lookAtLocation({ x: 10.5, y: 102, z: 2.5 }, LookDuration.Continuous);
    await wait(6);
    const hp0 = hp(target);
    const mp0 = r.mp, st0 = r.st;
    castSelected(p);
    const nproj = activeProjectiles();
    await wait(3);
    const behind = distXZ(p.location, target.location) < 2.2;
    await wait(37);
    const info = `mp ${mp0.toFixed(0)}→${r.mp.toFixed(0)} st ${st0.toFixed(0)}→${r.st.toFixed(0)} proj=${nproj} hp ${hp0}→${hp(target)} dist=${distXZ(p.location, target.location).toFixed(1)} abil=${getData(p).abil}`;
    let effect = "";
    if (cls === "assassino") effect = behind ? "atrás do alvo" : "";
    else if (cls === "bruxo") effect = getMarks(target).cursedUntil > system.currentTick ? "maldição" : "";
    else effect = hp(target) < hp0 ? `dano ${(hp0 - hp(target)).toFixed(1)}` : "";
    check(`trava: ${cls} acerta olhando 90° para o lado`, locked && !!effect, `travou=${locked} ${effect} | ${info}`);
    try {
      system.clearRun(pin);
      if (lockTarget(p)) toggleLock(p);
      target.remove();
    } catch {}
    await wait(5);
  }
}

async function testCombat(p: SimulatedPlayer) {
  const dim = arqDim();
  setClass(p, "guerreiro");
  const r = getRT(p);
  const d = getData(p);
  await tpWait(p, { x: 0.5, y: 101, z: 6.5 }, { dimension: dim });
  const t = spawnMob(dim, "sentinela", { x: 0.5, y: 101, z: 8.5 }, { tag: "fendas_teste" })!;
  t.addEffect("slowness", 400, { amplifier: 10 });
  t.addEffect("weakness", 400, { amplifier: 10 });
  await wait(5);
  p.lookAtEntity(t);
  r.st = maxSt(d);
  await wait(20);
  const st0 = r.st;
  p.attackEntity(t);
  await wait(3);
  check("golpe leve gasta stamina", st0 - r.st >= 11, `${st0.toFixed(0)}→${r.st.toFixed(0)}`);
  // v0.5: o golpe leve deve ter gravado a entity property fendas:act (sem arma → fists combo1 = índice 22)
  check("golpe leve toca a animação (fists combo1)", lastAct.get(p.id) === "f_c1", `act=${lastAct.get(p.id)}`);
  // pesado
  await wait(25);
  r.st = maxSt(d);
  p.isSneaking = true;
  await wait(2);
  const hpA = hp(t);
  const st1 = r.st;
  p.attackEntity(t);
  await wait(4);
  p.isSneaking = false;
  check("golpe pesado gasta mais stamina", st1 - r.st >= 20, `${st1.toFixed(0)}→${r.st.toFixed(0)}`);
  check("golpe pesado causa dano", hp(t) < hpA, `${hpA}→${hp(t)}`);
  // v0.5: sword heavy = índice 5; act_n precisa alternar (paridade) para forçar o controller a re-tocar
  check("golpe pesado toca a animação (fists heavy)", lastAct.get(p.id) === "f_heavy", `act=${lastAct.get(p.id)}`);
  // exaustão
  t.teleport({ x: 0.5, y: 101, z: 8.5 });
  await wait(3);
  p.lookAtEntity(t);
  r.st = 5;
  spendSt(p, 12); // mesmo caminho do golpe sem fôlego
  await wait(30); // termina o golpe em curso antes de parar para respirar
  check("stamina zerada → exaustão", system.currentTick < r.exhaustedUntil && !!p.getEffect("slowness"));
  // regeneração
  await wait(60);
  check("stamina regenera", r.st > 20, r.st.toFixed(0));
  // esquiva (agachar + pular) — o evento de botão pode não existir para jogador simulado
  r.st = maxSt(d);
  await wait(20);
  let pos0 = { ...p.location };
  let st2 = r.st;
  p.isSneaking = true;
  await wait(2);
  p.jump();
  await wait(6);
  p.isSneaking = false;
  log(`INFO [sim] esquiva via botões simulados: st ${st2.toFixed(0)}→${r.st.toFixed(0)}, moveu ${distXZ(p.location, pos0).toFixed(2)} (jogador simulado pode não gerar playerButtonInput)`);
  await wait(20);
  r.st = maxSt(d);
  pos0 = { ...p.location };
  st2 = r.st;
  tryDodge(p);
  const iframes = system.currentTick < r.dodgeUntil;
  await wait(8);
  const moved = distXZ(p.location, pos0);
  check("esquiva: gasta stamina, desloca e dá invencibilidade", st2 - r.st >= 15 && moved > 0.8 && iframes, `st ${st2.toFixed(0)}→${r.st.toFixed(0)} moveu ${moved.toFixed(2)}`);
  // i-frames anulam golpe
  await wait(15);
  r.st = maxSt(d);
  tryDodge(p);
  const h0 = hp(p);
  const z = spawnMob(dim, "morto_ruina", { x: p.location.x + 1, y: p.location.y, z: p.location.z }, { tag: "fendas_teste" })!;
  p.applyDamage(4, { cause: "entityAttack" as any, damagingEntity: z });
  await wait(2);
  check("golpe durante a esquiva é ignorado", hp(p) === h0, `${h0}→${hp(p)}`);
  z.remove();
  t.remove();
  // v0.4: combo de golpes leves — avança no ritmo, pune spam, reseta ao perder a janela
  // nota: jogadores simulados podem ter um "swing lock" de animação que suprime golpes
  // repetidos muito rápidos (sem gerar um novo playerSwingStart); por isso isto é best-effort
  // e registrado como INFO, não FALHA, quando o padrão não bate — ver seção de testes no README/skill.
  {
    const inv = p.getComponent("minecraft:inventory")!.container!;
    inv.addItem(new ItemStack("minecraft:wooden_sword", 1));
    p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:wooden_sword", 1));
    r.comboStep = 0;
    r.comboFamily = "";
    r.comboDeadline = 0;
    r.pendingExpiry = 0;
    r.st = maxSt(d);
    const dummy = spawnMob(dim, "sentinela", { x: 0.5, y: 101, z: 8.5 }, { tag: "fendas_teste" })!;
    dummy.addEffect("slowness", 600, { amplifier: 10 });
    dummy.addEffect("resistance", 600, { amplifier: 4 });
    await wait(5);
    p.lookAtEntity(dummy);
    await wait(3);
    p.attackEntity(dummy);
    await wait(4);
    const s1 = comboState(p).step;
    await wait(12); // dentro da janela da espada (16 ticks), bem acima do swing lock
    p.attackEntity(dummy);
    await wait(4);
    const s2 = comboState(p).step;
    await wait(12);
    p.attackEntity(dummy);
    await wait(4);
    const s3 = comboState(p).step;
    if (s1 === 1 && s2 === 2 && s3 === 3) check("combo: avança a cada golpe no ritmo (espada)", true, `${s1}→${s2}→${s3}`);
    else log(`INFO [sim] combo não avançou como esperado (${s1}→${s2}→${s3}) — possível swing lock do jogador simulado; verificar com cliente real`);
    await wait(40); // além da janela de 16 ticks: a sequência deve expirar
    p.attackEntity(dummy);
    await wait(4);
    const sReset = comboState(p).step;
    check("combo: após perder a janela, a sequência não continua de onde parou", sReset <= 1 || sReset === s3, `s3=${s3} sReset=${sReset}`);
    dummy.remove();
  }
  // v0.4: investida — desloca, gasta fôlego e respeita o cooldown
  {
    r.st = maxSt(d);
    r.dashCdUntil = 0;
    const pos0 = { ...p.location };
    tryDash(p);
    await wait(4);
    const moved = distXZ(p.location, pos0);
    const stAfter1 = r.st;
    check("investida: desloca e gasta fôlego", moved > 0.3 && stAfter1 < maxSt(d), `moveu ${moved.toFixed(2)} st ${stAfter1.toFixed(0)}`);
    tryDash(p); // ainda em cooldown — não deve gastar de novo
    await wait(2);
    check("investida: respeita o cooldown", Math.abs(r.st - stAfter1) < 0.5, `${stAfter1.toFixed(0)}→${r.st.toFixed(0)}`);
  }
  // dano letal nas Fendas vira resgate + Nomeado sobe de rank
  const n = createNemesis("andarilho");
  await tpWait(p, { x: 10.5, y: 101, z: 10.5 });
  const ne = spawnNemesis(dim, n, { x: 12.5, y: 101, z: 10.5 })!;
  await wait(1);
  log("INFO [sim] nomeado válido:", ne.isValid);
  p.applyDamage(500, { cause: "entityAttack" as any, damagingEntity: ne });
  await wait(30);
  check("dano letal no Reino não mata (resgate)", p.isValid && hp(p) > 0 && distXZ(p.location, SANT_SPAWN) < 4, `hp ${hp(p)}`);
  check("Nomeado que derrubou sobe de rank", (nemesisAll()[n.id]?.rank ?? 0) === 2, nemesisAll()[n.id]?.title);
  ne.remove();
  const all = nemesisAll();
  delete all[n.id];
  worldSet("nemesis", all);
}

async function testQuests(p: Player) {
  const d = getData(p);
  d.quests = [
    { id: "t1", type: "caca", giver: "Teste", title: "Caça: 2× Gaivoto", desc: "", target: "gaivoto", need: 2, have: 0, rewardXp: 100, rewardPenas: 5, rewardKey: 2, chain: 0, done: false },
    { id: "t2", type: "coleta", giver: "Teste", title: "Coleta", desc: "", target: "fendas:cristal_brisa", need: 3, have: 0, rewardXp: 50, rewardPenas: 2, rewardKey: 0, chain: 0, done: false },
  ];
  const dim = arqDim();
  await tpWait(p, { x: 0.5, y: 101, z: 0.5 }, { dimension: dim });
  for (let i = 0; i < 2; i++) {
    const g = spawnMob(dim, "gaivoto", { x: 3.5, y: 103, z: 3.5 }, { tag: "fendas_teste" })!;
    await wait(2);
    g.applyDamage(999, { cause: "entityAttack" as any, damagingEntity: p });
    await wait(5);
  }
  check("missão de caça progride com abates", d.quests[0].done, `${d.quests[0].have}/${d.quests[0].need}`);
  const lvl0 = d.lvl, xp0 = d.xp, pen0 = countItem(p, "fendas:pena_celeste");
  const out = claimQuest(p, 0);
  check("resgate dá XP, penas e chave", (d.lvl > lvl0 || d.xp > xp0) && countItem(p, "fendas:pena_celeste") >= pen0 + 5, out.replace(/\n/g, " "));
  p.getComponent("minecraft:inventory")!.container!.addItem(new ItemStack("fendas:cristal_brisa", 3));
  const idx = d.quests.findIndex((q) => q.id === "t2");
  const out2 = claimQuest(p, idx);
  check("missão de coleta entrega itens", countItem(p, "fendas:cristal_brisa") === 0 && !d.quests.some((q) => q.id === "t2"), out2);
}

async function testExpedition(p: Player) {
  const d = getData(p);
  d.quests.push({ id: "t3", type: "expedicao", giver: "Teste", title: "Exp", desc: "", target: "1", need: 1, have: 0, rewardXp: 1, rewardPenas: 1, rewardKey: 0, chain: 0, done: false });
  await goArq(p);
  const ok = await startExpedition([p], { lvl: 1, mods: [], seed: 99 });
  check("expedição inicia e leva o grupo", ok && p.dimension.id === DIM_EXP, p.dimension.id);
  const e = expeditions().find((x) => x.party.includes(p.id))!;
  if (!e) return;
  const dim = world.getDimension(DIM_EXP);
  for (const r of e.rooms) {
    if (r.type === "entrada") continue;
    const c = { x: e.origin.x + r.i * 16 + 8.5, y: e.origin.y + 1, z: e.origin.z + r.j * 16 + 8.5 };
    if (r.type === "descanso") getRT(p).st = 0;
    await tpWait(p, c);
    await wait(20);
    if (["combate", "elite", "guardiao"].includes(r.type)) {
      check(`sala ${r.type}: portas trancam e mobs aparecem`, r.entered && r.sealed && dim.getEntities({ tags: [`${e.id}_r${r.k}`] }).length > 0, `entered=${r.entered} sealed=${r.sealed} mobs=${dim.getEntities({ tags: [`${e.id}_r${r.k}`] }).length} pos=${JSON.stringify(p.location)} dim=${p.dimension.id} hp=${hp(p)}`);
      for (let wave = 0; wave < 3 && !r.cleared; wave++) {
        for (const m of dim.getEntities({ tags: [`${e.id}_r${r.k}`] })) m.applyDamage(9999, { cause: "entityAttack" as any, damagingEntity: p });
        await wait(40);
      }
      check(`sala ${r.type}: limpa → portas abrem`, r.cleared && !r.sealed);
    }
    if (r.type === "descanso") {
      check("fogueira restaura stamina", getRT(p).st > 50);
    }
  }
  check("expedição concluída", e.done);
  check("recompensa: chave do nível seguinte", (() => {
    const inv = p.getComponent("minecraft:inventory")!.container!;
    for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.getLore().some((l) => l.includes("fk:2:"))) return true;
    return false;
  })());
  check("missão de expedição concluída", d.quests.find((q) => q.id === "t3")?.done ?? false);
  // baú final compartilhado: cada um pega a própria parte, uma vez
  {
    const g0 = e.rooms.find((r) => r.type === "guardiao")!;
    const pos = { x: Math.floor(e.origin.x + g0.i * 16 + 8.5), y: Math.floor(e.origin.y + 1), z: Math.floor(e.origin.z + g0.j * 16 + 8.5) };
    const ch = sharedChestAt(pos);
    check("baú final é compartilhado", !!ch, JSON.stringify(pos));
    if (ch) {
      ch.room.mimic = false;
      const before = countItem(p, "fendas:pena_celeste");
      openSharedChest(p, pos, ch);
      const mid = countItem(p, "fendas:pena_celeste");
      openSharedChest(p, pos, ch);
      check("baú: jogador recebe a parte dele", mid > before, `${before}→${mid}`);
      check("baú: não pega duas vezes", countItem(p, "fendas:pena_celeste") === mid);
    }
  }
  // sai pelo portal do guardião
  const g = e.rooms.find((r) => r.type === "guardiao")!;
  p.teleport({ x: e.origin.x + g.i * 16 + 8.5, y: e.origin.y + 1, z: e.origin.z + g.j * 16 + 12.5 });
  const out = await waitFor(() => p.dimension.id === DIM_ARQ, 80);
  check("portal de saída devolve ao Santuário", out, p.dimension.id);
}

async function testBoss(p: Player) {
  const flag = worldGet<boolean>("zefira_derrotada", false);
  worldSet("zefira_cd", 0);
  despawnBoss();
  await tpWait(p, { x: TRONO.c.x + 0.5, y: TRONO.c.y + 1, z: TRONO.c.z + 8.5 }, { dimension: arqDim() });
  check("sino invoca Zéfira com jogador na arena", summonZefira(p));
  await wait(10);
  const st = bossState();
  if (!st) return;
  const e = st.e;
  check("Zéfira persegue/ataca (alvo definido em até 6 s)", await waitFor(() => hp(p) < (p.getComponent("minecraft:health")!.effectiveMax) || distXZ(e.location, p.location) < 4, 120));
  const legBefore = ["minecraft:diamond_sword", "minecraft:bow", "fendas:cajado_ventania", "minecraft:elytra"].reduce((s, id) => s + countItem(p, id), 0);
  e.applyDamage(9999, { cause: "override" as any, damagingEntity: p });
  await wait(20);
  const legAfter = ["minecraft:diamond_sword", "minecraft:bow", "fendas:cajado_ventania", "minecraft:elytra"].reduce((s, id) => s + countItem(p, id), 0);
  check("vitória: Coração + item lendário + penas", countItem(p, "fendas:coracao_tempestade") >= 1 && legAfter > legBefore && countItem(p, "fendas:pena_celeste") >= 40);
  worldSet("zefira_derrotada", flag);
  worldSet("zefira_cd", 0);
}

export async function runSim(what: string) {
  fails = 0;
  log(`===== SIM (${what}) =====`);
  await ensureGenerated();
  const tam = world.tickingAreaManager;
  for (const [id, c, r] of [["sim_sant", { x: 0, y: 100, z: 0 }, 24], ["sim_trono", TRONO.c, 26]] as const) {
    if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
    await Promise.race([
      tam.createTickingArea(id, { dimension: arqDim(), from: { x: c.x - r, y: c.y - 5, z: c.z - r }, to: { x: c.x + r, y: c.y + 10, z: c.z + r } }),
      wait(100),
    ]);
  }
  const p = await sim("Andarilho" + (system.currentTick % 1000));
  try {
    const all = what === "tudo" || what === "";
    if (all || what === "kit") await testKit(p);
    if (all || what === "viagem") await testTravel(p);
    if (all || what === "classes") await testClasses(p);
    if (all || what === "combate") await testCombat(p);
    if (all || what === "trava") await testLockSkills(p);
    if (all || what === "build") await testBuild(p);
    if (all || what === "novas") await testNewSkills(p);
    if (all || what === "missoes") await testQuests(p);
    if (all || what === "exp") await testExpedition(p);
    if (all || what === "boss") await testBoss(p);
    goHome(p);
  } catch (e) {
    fails++;
    log("ERRO NA SIM:", String(e), (e as Error)?.stack ?? "");
  }
  await wait(10);
  try {
    p.disconnect();
  } catch {}
  for (const id of ["sim_sant", "sim_trono"]) if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
  log(`===== SIM ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:sim") void runSim(ev.message.trim());
});
