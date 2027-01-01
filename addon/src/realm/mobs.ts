import { Dimension, Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { getData, worldGet, worldSet } from "../core/data";
import { aoLevantar, caido, noChaoOuGuarda } from "../core/entregas";
import { COL, alive, broadcast, fx, dealDamage, distXZ, log, msg, now, particle, playersNear, rand, sound } from "../core/util";
import { chanceRara } from "../combat/pressagio";
import { xpDaMorte } from "../combat/xp";
import { hurtHooks } from "../combat/combat";
import { DISSIDENTES } from "../world/dissidentes_dados";
import { premiados } from "../boss/premiados";
import { FAIXAS, faixaDoTipo, vesteFaixa } from "./faixas";

export interface MobKind {
  name: string;
  type: string;
  hpmul: number;
  dmgmul: number;
  postmax: number;
  xp: number;
  effects?: [string, number][]; // efeito, amplificador (permanente)
  drops?: [string, number, number, number][]; // item, chance, min, max
}

export const MOBS: Record<string, MobKind> = {
  gaivoto: {
    name: "Gaivoto",
    type: "minecraft:phantom",
    hpmul: 1,
    dmgmul: 1,
    postmax: 60,
    xp: 10,
    effects: [["fire_resistance", 0]],
    drops: [["fendas:pena_celeste", 0.45, 1, 2]],
  },
  brisante: {
    name: "Brisante",
    type: "minecraft:breeze",
    hpmul: 1.2,
    dmgmul: 1,
    postmax: 80,
    xp: 14,
    drops: [["fendas:cristal_brisa", 0.55, 1, 2], ["fendas:pena_celeste", 0.2, 1, 1]],
  },
  sentinela: {
    name: "Sentinela de Pedra",
    type: "minecraft:husk",
    hpmul: 2.5,
    dmgmul: 1.5,
    postmax: 220,
    xp: 18,
    effects: [["slowness", 0], ["fire_resistance", 0]],
    drops: [["fendas:pena_celeste", 0.35, 1, 2], ["minecraft:iron_ingot", 0.3, 1, 2]],
  },
  andarilho: {
    name: "Andarilho Partido",
    type: "minecraft:vindicator",
    hpmul: 1.5,
    dmgmul: 1,
    postmax: 140,
    xp: 20,
    drops: [["fendas:pena_celeste", 0.5, 1, 3]],
  },
  arqueiro_partido: {
    name: "Arqueiro Partido",
    type: "minecraft:stray",
    hpmul: 1.2,
    dmgmul: 1,
    postmax: 80,
    xp: 12,
    effects: [["fire_resistance", 0]],
    drops: [["fendas:pena_celeste", 0.3, 1, 1]],
  },
  enxame: {
    name: "Enxame",
    type: "minecraft:cave_spider",
    hpmul: 1,
    dmgmul: 0.8,
    postmax: 30,
    xp: 6,
    drops: [["minecraft:honeycomb", 0.25, 1, 1]],
  },
  aranha_mata: { name: "Aranha da Mata", type: "minecraft:spider", hpmul: 1, dmgmul: 1, postmax: 50, xp: 8 },
  // mobs de expedição
  guardiao: { name: "Guardião das Ruínas", type: "minecraft:vindicator", hpmul: 6, dmgmul: 1.3, postmax: 300, xp: 60 },
  colosso: { name: "Colosso das Ruínas", type: "minecraft:ravager", hpmul: 2.5, dmgmul: 1.2, postmax: 500, xp: 90 },
  morto_ruina: { name: "Morto das Ruínas", type: "minecraft:zombie", hpmul: 1, dmgmul: 1, postmax: 80, xp: 8, effects: [["fire_resistance", 0]] },
  esqueleto_ruina: { name: "Atirador das Ruínas", type: "minecraft:skeleton", hpmul: 1, dmgmul: 1, postmax: 60, xp: 8, effects: [["fire_resistance", 0]] },
  // ---------- v0.11 "O Mundo Vivo": roster de inimigos do Overworld (art_enemies.py) ----------
  // hpmul/dmgmul ficam em 1: HP/dano real já vêm do BP; dano melee real é aplicado pelo
  // script (world/enemies.ts), não pelo minecraft:attack vanilla (zerado no BP de propósito).
  bandido_raso: { name: "Bandido Raso", type: "fendas:bandido_raso", hpmul: 1, dmgmul: 1, postmax: 60, xp: 8 },
  bandido_arqueiro: { name: "Bandido Arqueiro", type: "fendas:bandido_arqueiro", hpmul: 1, dmgmul: 0.9, postmax: 50, xp: 8 },
  capitao_bandido: { name: "Capitão Bandido", type: "fendas:capitao_bandido", hpmul: 1, dmgmul: 1.3, postmax: 300, xp: 60 },
  cultista_iniciado: { name: "Cultista Iniciado", type: "fendas:cultista_iniciado", hpmul: 1, dmgmul: 0.8, postmax: 50, xp: 8 },
  fanatico_adaga: { name: "Fanático Ritual", type: "fendas:fanatico_adaga", hpmul: 1, dmgmul: 1.1, postmax: 60, xp: 10 },
  cleriga_corrompida: { name: "Clériga Corrompida", type: "fendas:cleriga_corrompida", hpmul: 1, dmgmul: 1.2, postmax: 320, xp: 70 },
  alcateia_sombra: { name: "Alcateia de Sombra", type: "fendas:alcateia_sombra", hpmul: 1, dmgmul: 1, postmax: 50, xp: 9 },
  verme_dunas: { name: "Verme das Dunas", type: "fendas:verme_dunas", hpmul: 1, dmgmul: 1.1, postmax: 70, xp: 12 },
  urso_musgo: { name: "Urso-Musgo", type: "fendas:urso_musgo", hpmul: 1, dmgmul: 1.2, postmax: 160, xp: 20 },
  guardiao_gelo: { name: "Guardião de Gelo", type: "fendas:guardiao_gelo", hpmul: 1, dmgmul: 1.3, postmax: 340, xp: 75 },
  devorador_selva: { name: "Devorador da Selva", type: "fendas:devorador_selva", hpmul: 1, dmgmul: 1.3, postmax: 320, xp: 75 },
  rei_sitiado: { name: "O Rei Sitiado", type: "fendas:rei_sitiado", hpmul: 1, dmgmul: 1.4, postmax: 600, xp: 200 },
  // magos soltos do mundo (world/magos.ts); o saque deles é dado lá, só a quem lutou
  mago_brasa: { name: "Mago da Brasa", type: "fendas:mago_brasa", hpmul: 1, dmgmul: 1, postmax: 260, xp: 45 },
  mago_geada: { name: "Mago da Geada", type: "fendas:mago_geada", hpmul: 1, dmgmul: 1, postmax: 280, xp: 45 },
  // as Três Irmãs, chefes do coven (boss/irmas.ts): quem as cria, derruba e premia é a própria luta
  irma_hag: { name: "Carminda", type: "fendas:irma_hag", hpmul: 1, dmgmul: 1, postmax: 260, xp: 0 },
  irma_hag_brejo: { name: "Carminda do Brejo", type: "fendas:irma_hag_brejo", hpmul: 1, dmgmul: 1, postmax: 300, xp: 0 },
  irma_triste: { name: "Dalvina", type: "fendas:irma_triste", hpmul: 1, dmgmul: 1, postmax: 200, xp: 0 },
  irma_majestosa: { name: "Belmira", type: "fendas:irma_majestosa", hpmul: 1, dmgmul: 1, postmax: 280, xp: 0 },
  // chefe que muda de elemento (boss/experimento.ts): quem o cria, derruba e premia é a própria luta
  // chefe da ala em ruínas (boss/reitor.ts): quem o cria, derruba e premia é a própria luta
  reitor: { name: "O Reitor", type: "fendas:reitor", hpmul: 1, dmgmul: 1, postmax: 340, xp: 0 },
  // chefe do anfiteatro (boss/ator.ts): quem o cria, derruba e premia é a própria luta
  ator: { name: "O Último Ator", type: "fendas:ator", hpmul: 1, dmgmul: 1, postmax: 340, xp: 0 },
  experimento: { name: "O Experimento", type: "fendas:experimento", hpmul: 1, dmgmul: 1, postmax: 320, xp: 0 },
  // ---------- v0.11: Bestiário próprio do Arquipélago (art_bestiario.py) — substitui os ----------
  // reskins vanilla (gaivoto/sentinela/andarilho/arqueiro_partido/enxame) nos rosters das ilhas.
  // hpmul/dmgmul ficam em 1 pelo mesmo motivo do roster do Overworld: HP/dano reais já vêm do BP
  // (art_bestiario.py), a IA/dano de verdade é scriptada em world/enemies.ts.
  gralha_tempestade: { name: "Gralha-Tempestade", type: "fendas:gralha_tempestade", hpmul: 1, dmgmul: 1, postmax: 50, xp: 10, drops: [["fendas:pena_celeste", 0.45, 1, 2]] },
  harpia_penhasco: { name: "Harpia do Penhasco", type: "fendas:harpia_penhasco", hpmul: 1, dmgmul: 1, postmax: 140, xp: 22, drops: [["fendas:pena_celeste", 0.5, 1, 3], ["fendas:cristal_brisa", 0.15, 1, 1]] },
  matriarca_ninho: { name: "Matriarca do Ninho", type: "fendas:matriarca_ninho", hpmul: 1, dmgmul: 1, postmax: 400, xp: 90, drops: [["fendas:pena_celeste", 1, 3, 5], ["fendas:cristal_brisa", 1, 1, 2], ["fendas:selo_vento", 1, 1, 1]] },
  sentinela_marmore: { name: "Sentinela de Mármore", type: "fendas:sentinela_marmore", hpmul: 1, dmgmul: 1, postmax: 200, xp: 16, drops: [["fendas:pena_celeste", 0.35, 1, 2], ["minecraft:iron_ingot", 0.3, 1, 2]] },
  atirador_quartzo: { name: "Atirador de Quartzo", type: "fendas:atirador_quartzo", hpmul: 1, dmgmul: 1, postmax: 60, xp: 12, drops: [["fendas:pena_celeste", 0.3, 1, 1], ["fendas:cristal_brisa", 0.1, 1, 1]] },
  escavador_automato: { name: "Escavador Autômato", type: "fendas:escavador_automato", hpmul: 1, dmgmul: 1, postmax: 180, xp: 22, drops: [["fendas:pena_celeste", 0.5, 1, 3]] },
  vagoneta_devoradora: { name: "Vagoneta Devoradora", type: "fendas:vagoneta_devoradora", hpmul: 1, dmgmul: 1, postmax: 350, xp: 85, drops: [["minecraft:iron_ingot", 0.6, 1, 2], ["minecraft:gold_ingot", 0.3, 1, 1], ["fendas:cristal_brisa", 1, 1, 2], ["fendas:selo_vento", 1, 1, 1]] },
  zangao_celestial: { name: "Zangão Celestial", type: "fendas:zangao_celestial", hpmul: 1, dmgmul: 1, postmax: 30, xp: 6, drops: [["minecraft:honeycomb", 0.25, 1, 1]] },
  guardia_favo: { name: "Guardiã do Favo", type: "fendas:guardia_favo", hpmul: 1, dmgmul: 1, postmax: 150, xp: 20, drops: [["minecraft:honeycomb", 0.4, 1, 2], ["fendas:pena_celeste", 0.25, 1, 1]] },
  rainha_mel_cristal: { name: "Rainha de Mel-Cristal", type: "fendas:rainha_mel_cristal", hpmul: 1, dmgmul: 1, postmax: 450, xp: 100, drops: [["fendas:pena_celeste", 1, 4, 6], ["fendas:cristal_brisa", 1, 2, 3], ["fendas:selo_vento", 1, 1, 1]] },
  espectro_vento: { name: "Espectro do Vento", type: "fendas:espectro_vento", hpmul: 1, dmgmul: 1, postmax: 120, xp: 18, drops: [["fendas:cristal_brisa", 0.35, 1, 1], ["fendas:pena_celeste", 0.25, 1, 1]] },
};

// v0.11.20: dissidentes hostis de cada povo (números em scripts/gen_dissidentes.py)
for (const [id, d] of Object.entries(DISSIDENTES))
  MOBS[id] = { name: d.name, type: d.type, hpmul: 1, dmgmul: 1, postmax: Math.round(30 + d.vida * 2), xp: d.xp, drops: [["fendas:pena_celeste", d.vida >= 50 ? 0.8 : 0.25, 1, d.vida >= 50 ? 3 : 1]] };

/** ⚖ Penas Celestes no mundo comum (0.15.20): sem isto, só os dissidentes soltavam e a loja ficava travada até o Arquipélago */
const PENAS_DO_MUNDO: Record<string, [number, number, number]> = {
  bandido_raso: [0.35, 1, 1], bandido_arqueiro: [0.35, 1, 1], cultista_iniciado: [0.35, 1, 1], fanatico_adaga: [0.4, 1, 1],
  alcateia_sombra: [0.3, 1, 1], verme_dunas: [0.5, 1, 2], urso_musgo: [0.8, 1, 3], aranha_mata: [0.2, 1, 1],
  capitao_bandido: [1, 8, 12], cleriga_corrompida: [1, 8, 12], guardiao_gelo: [1, 10, 14], devorador_selva: [1, 10, 14], rei_sitiado: [1, 16, 22],
};
for (const [id, [ch, de, ate]] of Object.entries(PENAS_DO_MUNDO)) (MOBS[id].drops ??= []).push(["fendas:pena_celeste", ch, de, ate]);

export const XP_DEFAULT_MONSTER = 8;

// --------------- Nomeados (Nemesis) ---------------
export interface Nemesis {
  id: string;
  name: string;
  title: string;
  kind: string;
  rank: number;
  affixes: string[];
  kills: string[];
  defeated: boolean;
}

const NAMES = ["Krag", "Velha Ossa", "Murmúrio", "Tarrasco", "Brenna", "Vulto", "Gorvak", "Sibila", "Dente-Torto", "Askel", "Moira", "Rasgo", "Ferrugem", "Halda", "Cinzento"];
const TITLES = ["o Asa-Quebrada", "a Faminta", "o Sem-Rosto", "Quebra-Pontes", "a Tempestuosa", "o Eco do Vazio", "Mão-de-Ferro", "o Último Vigia", "a Que Não Cai"];
export const AFFIXES: Record<string, string> = {
  veloz: "§bVeloz",
  blindado: "§7Blindado",
  vampirico: "§4Vampírico",
  explosivo: "§cExplosivo",
  invocador: "§5Invocador",
};

export function nemesisAll(): Record<string, Nemesis> {
  return worldGet<Record<string, Nemesis>>("nemesis", {});
}
function nemesisSave(all: Record<string, Nemesis>) {
  worldSet("nemesis", all);
}

export function createNemesis(kind?: string): Nemesis {
  const all = nemesisAll();
  // v0.11: Nomeados do Arquipélago agora nascem do bestiário próprio (não mais dos reskins
  // vanilla) — gaivoto/sentinela/andarilho/arqueiro_partido continuam definidos acima só para
  // Nomeados antigos já salvos em mundos existentes continuarem funcionando.
  const k = kind ?? rand.pick(["harpia_penhasco", "sentinela_marmore", "escavador_automato", "atirador_quartzo", "guardia_favo", "espectro_vento", "brisante"]);
  const affs = Object.keys(AFFIXES);
  const a1 = rand.pick(affs);
  const list = [a1];
  if (rand.chance(0.4)) {
    const a2 = rand.pick(affs.filter((x) => x !== a1));
    list.push(a2);
  }
  const n: Nemesis = {
    id: "n" + Date.now().toString(36) + rand.int(0, 999),
    name: rand.pick(NAMES),
    title: rand.pick(TITLES),
    kind: k,
    rank: 1,
    affixes: list,
    kills: [],
    defeated: false,
  };
  all[n.id] = n;
  nemesisSave(all);
  return n;
}

export function nemesisLabel(n: Nemesis) {
  return `§6${n.name}, ${n.title}${n.rank > 1 ? ` §e[Rank ${n.rank}]` : ""}`;
}

/** nomeado matou (derrubou) um jogador: sobe de rank e ganha título */
export function nemesisVictory(killer: Entity, victim: Player) {
  if (!alive(killer)) return;
  const id = killer.getDynamicProperty("fendas:nemesis");
  if (typeof id !== "string") return;
  const all = nemesisAll();
  const n = all[id];
  if (!n) return;
  n.rank++;
  n.kills.push(victim.name);
  n.title = `Matador de ${victim.name}`;
  nemesisSave(all);
  try {
    killer.nameTag = nemesisLabel(n);
    killer.setDynamicProperty("fendas:hpmul", 4 + n.rank);
    killer.setDynamicProperty("fendas:dmgmul", 1.4 + 0.15 * n.rank);
  } catch {}
  broadcast(`§4☠ ${n.name} derrubou ${victim.name} e agora é conhecido como §6${n.name}, ${n.title}§4.`);
}

// --------------- spawn ---------------
export function spawnMob(dim: Dimension, kind: string, loc: Vector3, extra?: { hpmul?: number; dmgmul?: number; tag?: string; name?: string; couraca?: number; evento?: string }): Entity | undefined {
  const k = MOBS[kind];
  if (!k) return undefined;
  let e: Entity;
  try {
    e = extra?.evento ? dim.spawnEntity(k.type, loc, { spawnEvent: extra.evento }) : dim.spawnEntity(k.type, loc);
    // zumbi e husk nascem filhotes em 1 de cada 20: um Sentinela bebê é cômico, e a mira passa por cima dele
    for (let i = 0; i < 8 && e.getComponent("minecraft:is_baby"); i++) {
      e.remove();
      e = dim.spawnEntity(k.type, loc);
    }
  } catch (err) {
    log("falha ao spawnar", kind, String(err));
    return undefined;
  }
  e.addTag("fendas_mob");
  if (extra?.tag) e.addTag(extra.tag);
  e.setDynamicProperty("fendas:kind", kind);
  vesteFaixa(e, kind, k.hpmul * (extra?.hpmul ?? 1), k.dmgmul * (extra?.dmgmul ?? 1), extra?.couraca);
  e.setDynamicProperty("fendas:postmax", k.postmax);
  try {
    e.nameTag = extra?.name ?? FAIXAS[faixaDoTipo(kind)].cor + k.name;
  } catch {}
  for (const [eff, amp] of k.effects ?? []) {
    try {
      e.addEffect(eff, 20000000, { amplifier: amp, showParticles: false });
    } catch {}
  }
  return e;
}

export function spawnNemesis(dim: Dimension, n: Nemesis, loc: Vector3): Entity | undefined {
  const e = spawnMob(dim, n.kind, loc, { hpmul: 4 + n.rank, dmgmul: 1.4 + 0.15 * n.rank, tag: "fendas_nomeado", name: nemesisLabel(n), couraca: 3 });
  if (!e) return undefined;
  e.setDynamicProperty("fendas:nemesis", n.id);
  e.setDynamicProperty("fendas:postmax", 300);
  for (const a of n.affixes) {
    try {
      if (a === "veloz") e.addEffect("speed", 20000000, { amplifier: 1, showParticles: false });
      if (a === "blindado") e.addEffect("resistance", 20000000, { amplifier: 0, showParticles: false });
    } catch {}
  }
  sound(dim, "mob.wither.spawn", loc, 0.4, 1.4);
  for (const p of playersNear(dim, loc, 48)) msg(p, `§6Um Nomeado surgiu: ${nemesisLabel(n)} §7(${n.affixes.map((a) => AFFIXES[a]).join("§7, ")}§7)`);
  return e;
}

export function livingNemesisEntities(dim: Dimension): Entity[] {
  try {
    return dim.getEntities({ tags: ["fendas_nomeado"] });
  } catch {
    return [];
  }
}

// --------------- morte / XP / loot ---------------
export const killHooks: ((killer: Player, dead: Entity, kind: string) => void)[] = [];

function killerOf(src: { damagingEntity?: Entity; damagingProjectile?: Entity }): Player | undefined {
  const d = src.damagingEntity;
  if (d && d.typeId === "minecraft:player") return d as Player;
  return undefined;
}

export function startMobs() {
  world.afterEvents.entityDie.subscribe((ev) => {
    const dead = ev.deadEntity;
    if (dead.isValid && dead.typeId === "minecraft:player") return; // PvP não dá XP, material nem conta missão
    const killer = killerOf(ev.damageSource);
    let kind = "";
    let loc: Vector3;
    let dim: Dimension;
    let isNemesis: string | undefined;
    let isMonster = false;
    let deArena = false;
    try {
      deArena = dead.hasTag("fendas_boss_arena");
      const k = dead.getDynamicProperty("fendas:kind");
      kind = typeof k === "string" ? k : "";
      const n = dead.getDynamicProperty("fendas:nemesis");
      isNemesis = typeof n === "string" ? n : undefined;
      loc = dead.location;
      dim = dead.dimension;
      isMonster = dead.matches({ families: ["monster"] });
    } catch {
      return;
    }
    const custom = MOBS[kind];
    // XP: só para quem lutou (combat/xp.ts); vale mesmo se o golpe final não foi de ninguém
    let xp = 0;
    if (custom) xp = Math.round(custom.xp * FAIXAS[faixaDoTipo(kind)].xp);
    else if (isMonster) xp = XP_DEFAULT_MONSTER;
    if (isNemesis) xp = 150;
    if (dead.typeId === "fendas:zefira") xp = 0; // o boss distribui XP próprio
    try {
      xpDaMorte(dead, killer, kind || dead.typeId, xp);
    } catch (e) {
      log("xp", String(e));
    }
    if (!killer) {
      if (isNemesis) markNemesisLoose(isNemesis);
      return;
    }
    // loot compartilhado: cada jogador por perto (32 blocos) rola o próprio drop, direto no inventário
    // chefe de arena ou de covil: todos que estão no mundo, como no prêmio do lugar
    const looters = deArena ? premiados() : sharedLooters(killer, dim, loc);
    for (const pl of looters) {
      const got: ItemStack[] = [];
      for (const [item, ch, lo, hi] of custom?.drops ?? [])
        if (Math.random() < chanceRara(pl, ch)) got.push(new ItemStack(item, lo + Math.floor(Math.random() * (hi - lo + 1))));
      if (got.length) lootFx(pl, got);
    }
    if (isNemesis) {
      const all = nemesisAll();
      const n = all[isNemesis];
      if (n) {
        n.defeated = true;
        nemesisSave(all);
        broadcast(`§6★ ${killer.name} derrotou ${nemesisLabel(n)}§6!`);
      }
      for (const pl of looters) lootFx(pl, [new ItemStack("fendas:selo_vento", 1), new ItemStack("fendas:pena_celeste", 5 + 2 * (n?.rank ?? 1))]);
    }
    for (const h of killHooks) {
      try {
        h(killer, dead, isNemesis ? "nomeado:" + isNemesis : kind || dead.typeId);
      } catch (e) {
        log("killHook", String(e));
      }
    }
  });

  // afixos de nomeados que reagem a dano
  hurtHooks.push((ev) => {
    const src = ev.damageSource.damagingEntity;
    if (!src || ev.hurtEntity.typeId !== "minecraft:player") return;
    if (!src.hasTag("fendas_nomeado")) return;
    const id = src.getDynamicProperty("fendas:nemesis");
    if (typeof id !== "string") return;
    const n = nemesisAll()[id];
    if (n?.affixes.includes("vampirico")) {
      const amt = ev.damage * 0.5;
      system.run(() => {
        if (!alive(src)) return;
        const h = src.getComponent("minecraft:health");
        if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + amt));
        particle(src.dimension, "minecraft:heart_particle", { ...src.location, y: src.location.y + 2 });
      });
    }
  });

  // afixos ativos (Invocador) + brilho dos nomeados; Explosivo ao morrer
  system.runInterval(() => {
    for (const dimId of ["fendas:arquipelago", "fendas:expedicoes", "overworld"]) {
      let dim: Dimension;
      try {
        dim = world.getDimension(dimId);
      } catch {
        continue;
      }
      for (const e of livingNemesisEntities(dim)) {
        try {
          particle(dim, "minecraft:villager_angry", { ...e.location, y: e.location.y + 2.3 });
          const id = e.getDynamicProperty("fendas:nemesis");
          const n = typeof id === "string" ? nemesisAll()[id] : undefined;
          if (n?.affixes.includes("invocador") && now() % 200 < 20 && playersNear(dim, e.location, 16).length) {
            for (let i = 0; i < 2; i++) spawnMob(dim, "enxame", { x: e.location.x + rand.int(-2, 2), y: e.location.y, z: e.location.z + rand.int(-2, 2) });
          }
        } catch {}
      }
    }
  }, 20);

  world.afterEvents.entityDie.subscribe((ev) => {
    const e = ev.deadEntity;
    let id: unknown, loc: Vector3, dim: Dimension;
    try {
      id = e.getDynamicProperty("fendas:nemesis");
      loc = e.location;
      dim = e.dimension;
    } catch {
      return;
    }
    if (typeof id !== "string") return;
    const n = nemesisAll()[id];
    if (n?.affixes.includes("explosivo")) {
      system.runTimeout(() => {
        try {
          dim.createExplosion(loc, 3, { breaksBlocks: false });
        } catch {}
      }, 10);
    }
  });
}

function markNemesisLoose(_id: string) {
  /* morreu sem jogador (queda etc.): continua "vivo" no registro, reaparece depois */
}

export function nearestPlayerDist(dim: Dimension, loc: Vector3) {
  let best = 1e9;
  for (const p of dim.getPlayers()) best = Math.min(best, distXZ(p.location, loc));
  return best;
}

function sharedLooters(killer: Player, dim: Dimension, loc: Vector3): Player[] {
  const out = [killer];
  try {
    for (const o of dim.getPlayers({ location: loc, maxDistance: 32 })) if (o.id !== killer.id) out.push(o);
  } catch {}
  return out;
}
function lootFx(p: Player, items: ItemStack[]) {
  rewardItems(p, items);
  try {
    fx(p.dimension, "fendas:mote", { ...p.location, y: p.location.y + 1.2 }, { color: COL.sagrado, count: 6, speed: 0.8, size: 0.08 });
    sound(p.dimension, "random.pop", p.location, 0.4, 1.4);
  } catch {}
}

export function rewardItems(p: Player, items: ItemStack[]) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  for (const it of items) {
    if (caido(p)) {
      aoLevantar(p, it);
      continue;
    }
    const left = inv ? inv.addItem(it) : it;
    if (left) noChaoOuGuarda(p, left);
  }
}

export { dealDamage, getData };
