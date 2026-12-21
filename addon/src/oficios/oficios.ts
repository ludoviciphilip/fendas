import { Block, BlockPermutation, Dimension, EquipmentSlot, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { COL, fx, msg, sound, up } from "../core/util";

// ======================= OFÍCIOS (v0.4) =======================
// Todo mundo evolui todos os ofícios fazendo a atividade. Cada jogador escolhe UM ofício de Mestre:
// os outros param no nível 10; o de Mestre vai até 20 e libera as duas últimas técnicas.
// ⚖ números calibráveis em CFG.

export type OficioId = "lenhador" | "minerador" | "agricultor" | "cacador";
export interface Perk {
  lvl: number;
  name: string;
  desc: string;
}
export interface OficioDef {
  id: OficioId;
  name: string;
  color: string;
  icon: string;
  how: string;
  perks: Perk[];
}

export const CFG = {
  capNormal: 10,
  capMestre: 20,
  xpTo: (l: number) => 30 + 20 * l, // ⚖ nv1→2 = 50 xp
  maxTree: 96,
  maxVein: 32,
  mestreChangeCost: "fendas:cristal_brisa",
};

export const OFICIOS: OficioDef[] = [
  {
    id: "lenhador",
    name: "Lenhador",
    color: "§6",
    icon: "textures/items/iron_axe",
    how: "Corte troncos de árvores naturais.",
    perks: [
      { lvl: 3, name: "Derrubada", desc: "Cortar um tronco com machado derruba a árvore inteira (até 96 troncos). Não afeta construções." },
      { lvl: 7, name: "Replantio", desc: "Depois da derrubada, uma muda é replantada sozinha na base." },
      { lvl: 12, name: "Braço de Lenhador", desc: "Derrubar dá Pressa II por 8 s. §8(Mestre)" },
      { lvl: 20, name: "Floresta Generosa", desc: "25% de chance de tora extra por tronco. §8(Mestre)" },
    ],
  },
  {
    id: "minerador",
    name: "Minerador",
    color: "§7",
    icon: "textures/items/iron_pickaxe",
    how: "Quebre minérios com picareta.",
    perks: [
      { lvl: 3, name: "Veio", desc: "Quebrar um minério com picareta extrai o veio inteiro (até 32 blocos). Fortuna e Toque Suave valem." },
      { lvl: 7, name: "Olho de Garimpeiro", desc: "15% de chance de drop dobrado nos minérios do veio." },
      { lvl: 12, name: "Fôlego de Mina", desc: "Abaixo da altura 40 com picareta na mão: Pressa I. §8(Mestre)" },
      { lvl: 20, name: "Fundição", desc: "Ferro, ouro e cobre brutos saem já em lingote. §8(Mestre)" },
    ],
  },
  {
    id: "agricultor",
    name: "Agricultor",
    color: "§a",
    icon: "textures/items/wheat",
    how: "Colha plantações maduras.",
    perks: [
      { lvl: 3, name: "Replantio Automático", desc: "Colher uma planta madura replanta a semente sozinho." },
      { lvl: 7, name: "Colheita em Área", desc: "Colher com uma enxada na mão colhe 3×3 (e replanta)." },
      { lvl: 12, name: "Mão Verde", desc: "30% de chance de colheita extra. §8(Mestre)" },
      { lvl: 20, name: "Bênção da Terra", desc: "A cada 10 s, plantações a até 6 blocos crescem um estágio. §8(Mestre)" },
    ],
  },
  {
    id: "cacador",
    name: "Caçador",
    color: "§c",
    icon: "textures/items/bow_standby",
    how: "Abata animais e monstros do Overworld.",
    perks: [
      { lvl: 3, name: "Esfolar", desc: "50% de chance de drop extra (carne, couro, penas, lã…)." },
      { lvl: 7, name: "Fogueira de Campo", desc: "Carnes caem já assadas." },
      { lvl: 12, name: "Predador", desc: "+15% de dano em criaturas do Overworld. §8(Mestre)" },
      { lvl: 20, name: "Troféu", desc: "5% de chance de dropar a cabeça do monstro (zumbi, esqueleto, creeper…). §8(Mestre)" },
    ],
  },
];
export const OFICIO_BY_ID = new Map(OFICIOS.map((o) => [o.id, o]));

// ---------------- dados ----------------
export function ofLvl(p: Player, id: OficioId) {
  return getData(p).ofi[id]?.lvl ?? 1;
}
export function ofCap(p: Player, id: OficioId) {
  return getData(p).mestre === id ? CFG.capMestre : CFG.capNormal;
}
/** técnica liberada e ligada? */
export function hasPerk(p: Player, id: OficioId, lvl: number) {
  const d = getData(p);
  if (d.ofOff.includes(`${id}:${lvl}`)) return false;
  return ofLvl(p, id) >= lvl && (lvl <= CFG.capNormal || d.mestre === id);
}

export function addOfXp(p: Player, id: OficioId, amount: number) {
  const d = getData(p);
  const o = (d.ofi[id] ??= { lvl: 1, xp: 0 });
  const cap = ofCap(p, id);
  if (o.lvl >= cap) {
    o.xp = Math.min(o.xp + amount, CFG.xpTo(o.lvl));
    markDirty(p);
    return;
  }
  o.xp += amount;
  const def = OFICIO_BY_ID.get(id)!;
  while (o.lvl < cap && o.xp >= CFG.xpTo(o.lvl)) {
    o.xp -= CFG.xpTo(o.lvl);
    o.lvl++;
    const perk = def.perks.find((k) => k.lvl === o.lvl && (k.lvl <= CFG.capNormal || d.mestre === id));
    msg(p, `${def.color}§l${def.name} ${o.lvl}§r${perk ? ` §7— técnica nova: §f${perk.name}§7 (${perk.desc})` : ""}`);
    fx(p.dimension, "fendas:column", p.location, { color: COL.sagrado, radius: 0.5, count: 24, speed: 2.5 });
    sound(p.dimension, "random.levelup", p.location, 0.6, 1.5);
  }
  markDirty(p);
  try {
    p.onScreenDisplay.setActionBar(`${def.color}${def.name} ${o.lvl} §7+${amount} §8(${Math.floor(o.xp)}/${CFG.xpTo(o.lvl)})`);
  } catch {}
}

// ---------------- tabelas ----------------
const ORE_XP: Record<string, number> = {
  coal_ore: 4, deepslate_coal_ore: 4,
  copper_ore: 4, deepslate_copper_ore: 4,
  iron_ore: 8, deepslate_iron_ore: 8,
  gold_ore: 10, deepslate_gold_ore: 10, nether_gold_ore: 5,
  redstone_ore: 6, deepslate_redstone_ore: 6, lit_redstone_ore: 6, lit_deepslate_redstone_ore: 6,
  lapis_ore: 7, deepslate_lapis_ore: 7,
  diamond_ore: 30, deepslate_diamond_ore: 30,
  emerald_ore: 30, deepslate_emerald_ore: 30,
  quartz_ore: 4, ancient_debris: 50,
};
const ORE_ORBS: Record<string, [number, number]> = {
  coal: [0, 2], diamond: [3, 7], emerald: [3, 7], lapis: [2, 5], redstone: [1, 5], quartz: [2, 5], nether_gold: [0, 1],
};
const SMELT: Record<string, string> = {
  "minecraft:raw_iron": "minecraft:iron_ingot",
  "minecraft:raw_gold": "minecraft:gold_ingot",
  "minecraft:raw_copper": "minecraft:copper_ingot",
};
// planta → [estado de idade, idade madura, item da semente]
const CROPS: Record<string, [string, number, string]> = {
  "minecraft:wheat": ["growth", 7, "minecraft:wheat_seeds"],
  "minecraft:carrots": ["growth", 7, "minecraft:carrot"],
  "minecraft:potatoes": ["growth", 7, "minecraft:potato"],
  "minecraft:beetroot": ["growth", 7, "minecraft:beetroot_seeds"],
  "minecraft:nether_wart": ["age", 3, "minecraft:nether_wart"],
};
const SAPLING: Record<string, string> = {
  oak: "minecraft:oak_sapling", spruce: "minecraft:spruce_sapling", birch: "minecraft:birch_sapling",
  jungle: "minecraft:jungle_sapling", acacia: "minecraft:acacia_sapling", dark_oak: "minecraft:dark_oak_sapling",
  cherry: "minecraft:cherry_sapling", mangrove: "minecraft:mangrove_propagule", pale_oak: "minecraft:pale_oak_sapling",
};
const COOK: Record<string, string> = {
  "minecraft:beef": "minecraft:cooked_beef", "minecraft:porkchop": "minecraft:cooked_porkchop",
  "minecraft:chicken": "minecraft:cooked_chicken", "minecraft:mutton": "minecraft:cooked_mutton",
  "minecraft:rabbit": "minecraft:cooked_rabbit", "minecraft:cod": "minecraft:cooked_cod", "minecraft:salmon": "minecraft:cooked_salmon",
};
const HEADS: Record<string, string> = {
  "minecraft:zombie": "minecraft:zombie_head", "minecraft:skeleton": "minecraft:skeleton_skull",
  "minecraft:creeper": "minecraft:creeper_head", "minecraft:wither_skeleton": "minecraft:wither_skeleton_skull", "minecraft:piglin": "minecraft:piglin_head",
};

const short = (t: string) => t.replace("minecraft:", "");
const isLog = (t: string) => /_(log|stem)$/.test(t) && !t.includes("stripped");
const isLeaves = (t: string) => t.endsWith("_leaves") || t.endsWith("wart_block") || t === "minecraft:shroomlight";
const isOre = (t: string) => short(t) in ORE_XP;
const woodOf = (t: string) => short(t).replace(/_(log|stem)$/, "");

function heldTool(p: Player) {
  return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
}
function toolKind(it?: ItemStack) {
  const t = it?.typeId ?? "";
  if (t.endsWith("_axe")) return "axe";
  if (t.endsWith("_pickaxe")) return "pickaxe";
  if (t.endsWith("_hoe")) return "hoe";
  return "";
}

/** gasta durabilidade (respeita Inquebrável). Retorna false se a ferramenta quebraria. */
function wearTool(p: Player, n: number): boolean {
  const eq = p.getComponent("minecraft:equippable");
  const it = eq?.getEquipment(EquipmentSlot.Mainhand);
  if (!it) return false;
  const dur = it.getComponent("minecraft:durability");
  if (!dur) return true;
  let unb = 0;
  try {
    unb = it.getComponent("minecraft:enchantable")?.getEnchantment("unbreaking")?.level ?? 0;
  } catch {}
  let dmg = 0;
  const chance = dur.getDamageChance(unb) / 100;
  for (let i = 0; i < n; i++) if (Math.random() < chance) dmg++;
  if (dur.damage + dmg >= dur.maxDurability) return false;
  dur.damage += dmg;
  eq!.setEquipment(EquipmentSlot.Mainhand, it);
  return true;
}

const NEIGH: Vector3[] = [];
for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (let dz = -1; dz <= 1; dz++) if (dx || dy || dz) NEIGH.push({ x: dx, y: dy, z: dz });

function flood(dim: Dimension, start: Vector3, match: (t: string) => boolean, max: number, upOnly = false): Block[] {
  const seen = new Set<string>([`${start.x},${start.y},${start.z}`]);
  const out: Block[] = [];
  const q: Vector3[] = [start];
  while (q.length && out.length < max) {
    const c = q.shift()!;
    for (const n of NEIGH) {
      if (upOnly && n.y < 0) continue;
      const v = { x: c.x + n.x, y: c.y + n.y, z: c.z + n.z };
      const k = `${v.x},${v.y},${v.z}`;
      if (seen.has(k)) continue;
      seen.add(k);
      let b: Block | undefined;
      try {
        b = dim.getBlock(v);
      } catch {}
      if (!b || !match(b.typeId)) continue;
      out.push(b);
      q.push(v);
      if (out.length >= max) break;
    }
  }
  return out;
}

/** árvore natural = troncos com folhas NÃO persistentes perto do topo */
function isNaturalTree(dim: Dimension, logs: Block[], start: Vector3) {
  const top = [start, ...logs.map((l) => l.location)].reduce((a, b) => (b.y > a.y ? b : a));
  for (let dx = -2; dx <= 2; dx++)
    for (let dy = -1; dy <= 2; dy++)
      for (let dz = -2; dz <= 2; dz++) {
        try {
          const b = dim.getBlock({ x: top.x + dx, y: top.y + dy, z: top.z + dz });
          if (!b || !isLeaves(b.typeId)) continue;
          const persistent = b.permutation.getState("persistent_bit" as any);
          if (persistent !== true) return true;
        } catch {}
      }
  return false;
}

function breakWithLoot(p: Player, b: Block, tool: ItemStack | undefined, mod?: (items: ItemStack[]) => ItemStack[]) {
  const dim = b.dimension;
  let items: ItemStack[] = [];
  try {
    items = world.getLootTableManager().generateLootFromBlock(b, tool) ?? [];
  } catch {}
  const at = { x: b.location.x + 0.5, y: b.location.y + 0.5, z: b.location.z + 0.5 };
  b.setType("minecraft:air");
  if (mod) items = mod(items);
  for (const it of items) dim.spawnItem(it, at);
  return at;
}

function orbs(dim: Dimension, at: Vector3, ore: string) {
  const key = Object.keys(ORE_ORBS).find((k) => ore.includes(k));
  if (!key) return;
  const [lo, hi] = ORE_ORBS[key];
  const n = lo + Math.floor(Math.random() * (hi - lo + 1));
  for (let i = 0; i < n; i++)
    try {
      dim.spawnEntity("minecraft:xp_orb", at);
    } catch {}
}

// ---------------- eventos ----------------
const busy = new Set<string>(); // evita reentrada durante quebra em massa

function onBreak(p: Player, b: Block, broken: BlockPermutation) {
  const t = broken.type.id;
  const dim = b.dimension;
  const loc = b.location;
  // ---- Lenhador ----
  if (isLog(t)) {
    const logs = flood(dim, loc, isLog, CFG.maxTree, true);
    const natural = isNaturalTree(dim, logs, loc);
    if (!natural) return;
    addOfXp(p, "lenhador", 4);
    if (!hasPerk(p, "lenhador", 3) || toolKind(heldTool(p)) !== "axe" || p.isSneaking || !logs.length) return;
    const tool = heldTool(p);
    let n = 0;
    const extra = hasPerk(p, "lenhador", 20);
    for (const lb of logs.sort((a, c) => a.location.y - c.location.y)) {
      if (!wearTool(p, 1)) {
        msg(p, "§7Seu machado está quase quebrando — derrubada interrompida.");
        break;
      }
      breakWithLoot(p, lb, tool, (it) => (extra && Math.random() < 0.25 ? [...it, new ItemStack(lb.typeId, 1)] : it));
      n++;
    }
    if (n) {
      addOfXp(p, "lenhador", Math.min(60, n * 2));
      fx(dim, "fendas:leaves", up(loc, 2), { color: COL.natureza, count: 20, radius: 1.5, speed: 2 });
      sound(dim, "dig.wood", loc, 1, 0.7);
    }
    if (hasPerk(p, "lenhador", 7)) {
      const sap = SAPLING[woodOf(t)];
      const below = dim.getBlock({ x: loc.x, y: loc.y - 1, z: loc.z })?.typeId ?? "";
      if (sap && /dirt|grass_block|podzol|moss_block|mud|rooted_dirt/.test(below))
        system.runTimeout(() => {
          try {
            const here = dim.getBlock(loc);
            if (here?.isAir) here.setType(sap);
          } catch {}
        }, 5);
    }
    if (hasPerk(p, "lenhador", 12)) p.addEffect("haste", 160, { amplifier: 1, showParticles: false });
    return;
  }
  // ---- Minerador ----
  if (isOre(t)) {
    addOfXp(p, "minerador", ORE_XP[short(t)]);
    if (!hasPerk(p, "minerador", 3) || toolKind(heldTool(p)) !== "pickaxe" || p.isSneaking) return;
    const base = short(t).replace(/^(deepslate_|lit_)+/, "").replace(/^lit_/, "");
    const vein = flood(dim, loc, (x) => isOre(x) && short(x).replace(/^(deepslate_|lit_)+/, "") === base, CFG.maxVein - 1);
    const tool = heldTool(p);
    const dbl = hasPerk(p, "minerador", 7);
    const smelt = hasPerk(p, "minerador", 20);
    let n = 0;
    for (const ob of vein) {
      if (!wearTool(p, 1)) {
        msg(p, "§7Sua picareta está quase quebrando — veio interrompido.");
        break;
      }
      const ot = ob.typeId;
      const at = breakWithLoot(p, ob, tool, (items) => {
        let out = items;
        if (dbl && Math.random() < 0.15) out = [...out, ...out.map((i) => i.clone())];
        if (smelt) out = out.map((i) => (SMELT[i.typeId] ? new ItemStack(SMELT[i.typeId], i.amount) : i));
        return out;
      });
      orbs(dim, at, short(ot));
      addOfXp(p, "minerador", Math.ceil(ORE_XP[short(ot)] / 2));
      n++;
    }
    if (n) {
      fx(dim, "fendas:shards", up(loc, 0.5), { color: COL.branco, count: 16, speed: 3 });
      sound(dim, "random.orb", loc, 0.5, 0.8);
    }
    return;
  }
  // ---- Agricultor ----
  const crop = CROPS[t];
  if (crop) {
    const [state, mature, seed] = crop;
    if ((broken.getState(state as any) as number) !== mature) return;
    addOfXp(p, "agricultor", 3);
    const replant = (blk: Block, perm: BlockPermutation) => {
      system.runTimeout(() => {
        try {
          const below = blk.dimension.getBlock({ x: blk.location.x, y: blk.location.y - 1, z: blk.location.z });
          const okSoil = t === "minecraft:nether_wart" ? below?.typeId === "minecraft:soul_sand" : below?.typeId === "minecraft:farmland";
          if (blk.isAir && okSoil) blk.setPermutation(perm.withState(state as any, 0));
        } catch {}
      }, 2);
    };
    const takeSeed = () => {
      // replantar "gasta" uma semente do drop que caiu no chão (sem custo se não achar)
      try {
        for (const e of dim.getEntities({ type: "minecraft:item", location: { x: loc.x + 0.5, y: loc.y + 0.5, z: loc.z + 0.5 }, maxDistance: 1.5 })) {
          const it = e.getComponent("minecraft:item")?.itemStack;
          if (it?.typeId !== seed) continue;
          if (it.amount <= 1) e.remove();
          else {
            const nit = it.clone();
            nit.amount--;
            dim.spawnItem(nit, e.location);
            e.remove();
          }
          return;
        }
      } catch {}
    };
    if (hasPerk(p, "agricultor", 3)) {
      replant(b, broken);
      system.runTimeout(takeSeed, 1);
    }
    if (hasPerk(p, "agricultor", 12) && Math.random() < 0.3)
      try {
        dim.spawnItem(new ItemStack(t === "minecraft:wheat" ? "minecraft:wheat" : seed, 1), { x: loc.x + 0.5, y: loc.y + 0.5, z: loc.z + 0.5 });
      } catch {}
    if (hasPerk(p, "agricultor", 7) && toolKind(heldTool(p)) === "hoe" && !busy.has(p.id)) {
      busy.add(p.id);
      try {
        for (let dx = -1; dx <= 1; dx++)
          for (let dz = -1; dz <= 1; dz++) {
            if (!dx && !dz) continue;
            const nb = dim.getBlock({ x: loc.x + dx, y: loc.y, z: loc.z + dz });
            const c2 = nb && CROPS[nb.typeId];
            if (!nb || !c2 || (nb.permutation.getState(c2[0] as any) as number) !== c2[1]) continue;
            const perm = nb.permutation;
            breakWithLoot(p, nb, heldTool(p));
            addOfXp(p, "agricultor", 3);
            if (hasPerk(p, "agricultor", 3)) replant(nb, perm);
          }
      } finally {
        busy.delete(p.id);
      }
      fx(dim, "fendas:leaves", up(loc, 0.8), { color: COL.natureza, count: 12, radius: 1.5, speed: 1 });
    }
  }
}

/** para testes: simula a quebra de um bloco pelo jogador */
export function testBreak(p: Player, b: Block) {
  const perm = b.permutation;
  b.setType("minecraft:air");
  onBreak(p, b, perm);
}

export function startOficios() {
  world.afterEvents.playerBreakBlock.subscribe((ev) => {
    const p = ev.player;
    if (busy.has(p.id)) return;
    busy.add(p.id);
    try {
      onBreak(p, ev.block, ev.brokenBlockPermutation);
    } catch (e) {
      console.warn("[Fendas] ofício", String(e));
    } finally {
      busy.delete(p.id);
    }
  });

  // Caçador
  world.afterEvents.entityDie.subscribe((ev) => {
    const k = ev.damageSource.damagingEntity;
    if (k?.typeId !== "minecraft:player") return;
    const p = k as Player;
    const dead = ev.deadEntity;
    let t: string, dim: Dimension, loc: Vector3, fam = false;
    try {
      t = dead.typeId;
      if (!t.startsWith("minecraft:") || t === "minecraft:player") return;
      if (dead.getDynamicProperty("fendas:kind")) return; // mobs do Fendas não contam
      dim = dead.dimension;
      loc = dead.location;
      fam = dead.matches({ families: ["monster"] });
    } catch {
      return;
    }
    addOfXp(p, "cacador", fam ? 4 : 5);
    const cook = hasPerk(p, "cacador", 7);
    const skin = hasPerk(p, "cacador", 3) && Math.random() < 0.5;
    if (cook || skin)
      system.run(() => {
        try {
          for (const e of dim.getEntities({ type: "minecraft:item", location: loc, maxDistance: 2.5 })) {
            const comp = e.getComponent("minecraft:item");
            const it = comp?.itemStack;
            if (!it) continue;
            let out = it;
            if (cook && COOK[it.typeId]) out = new ItemStack(COOK[it.typeId], it.amount);
            if (skin && it.maxAmount > 1) out = new ItemStack(out.typeId, Math.min(out.maxAmount, out.amount + 1));
            if (out !== it) {
              dim.spawnItem(out, e.location);
              e.remove();
            }
          }
        } catch {}
      });
    if (hasPerk(p, "cacador", 20) && HEADS[t] && Math.random() < 0.05)
      try {
        dim.spawnItem(new ItemStack(HEADS[t], 1), loc);
      } catch {}
  });

  // Fôlego de Mina (12) e Bênção da Terra (20)
  let tick = 0;
  system.runInterval(() => {
    tick++;
    for (const p of world.getAllPlayers()) {
      try {
        if (hasPerk(p, "minerador", 12) && p.location.y < 40 && toolKind(heldTool(p)) === "pickaxe" && p.dimension.id === "minecraft:overworld")
          p.addEffect("haste", 60, { amplifier: 0, showParticles: false });
        if (tick % 5 === 0 && hasPerk(p, "agricultor", 20)) blessCrops(p);
      } catch {}
    }
  }, 40);
}

function blessCrops(p: Player) {
  const dim = p.dimension;
  const c = p.location;
  let n = 0;
  for (let dx = -6; dx <= 6; dx++)
    for (let dz = -6; dz <= 6; dz++)
      for (let dy = -2; dy <= 1; dy++) {
        const b = dim.getBlock({ x: Math.floor(c.x) + dx, y: Math.floor(c.y) + dy, z: Math.floor(c.z) + dz });
        const crop = b && CROPS[b.typeId];
        if (!b || !crop) continue;
        const age = b.permutation.getState(crop[0] as any) as number;
        if (age >= crop[1]) continue;
        b.setPermutation(b.permutation.withState(crop[0] as any, age + 1));
        if (n++ < 6) fx(dim, "fendas:mote", { x: b.location.x + 0.5, y: b.location.y + 0.6, z: b.location.z + 0.5 }, { color: COL.natureza, count: 3, speed: 0.4 });
      }
}

/** dano extra do Caçador Mestre (chamado pelo combate) */
export function predatorMult(p: Player, target: { typeId: string; getDynamicProperty(k: string): unknown }) {
  if (!hasPerk(p, "cacador", 12)) return 1;
  try {
    if (target.getDynamicProperty("fendas:kind")) return 1;
  } catch {}
  return target.typeId.startsWith("minecraft:") ? 1.15 : 1;
}
