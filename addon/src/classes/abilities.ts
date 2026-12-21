import { Dimension, Entity, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import {
  add,
  alive,
  basisFromYaw,
  dealDamage,
  enemiesNear,
  isEnemy,
  msg,
  mul,
  norm,
  now,
  particle,
  playersNear,
  ring,
  sound,
  sub,
} from "../core/util";
import { getRT, spendMp, spendSt, total } from "../combat/state";
import { addPostureExt, getMarks } from "../combat/combat";
import { launch } from "../combat/projectiles";
import { CLASS_BY_ID, UNLOCK_LEVELS } from "./defs";

export interface Ability {
  id: string;
  name: string;
  desc: string;
  mp?: number;
  st?: number;
  cd: number; // ticks
  cast: (p: Player) => boolean; // false = não gastou (sem alvo etc.)
}

const A = new Map<string, Ability>();
const def = (a: Ability) => A.set(a.id, a);
export const ABILITIES = A;

// ---------- utilidades ----------
function eyeRay(p: Player, maxDistance: number): Entity | undefined {
  try {
    const hits = p.getEntitiesFromViewDirection({ maxDistance });
    for (const h of hits) if (isEnemy(h.entity)) return h.entity;
  } catch {}
  return undefined;
}
function heal(e: Entity, amt: number) {
  const h = e.getComponent("minecraft:health");
  if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + amt));
}
function overchargeMult(p: Player) {
  const d = getData(p);
  if (d.cls !== "feiticeiro") return { mult: 1, crit: false };
  const r = getRT(p);
  const crit = r.overcharge >= 5;
  return { mult: (1 + 0.12 * r.overcharge) * (crit ? 1.5 : 1), crit };
}
function afterSpell(p: Player) {
  const d = getData(p);
  if (d.cls !== "feiticeiro") return;
  const r = getRT(p);
  if (r.overcharge >= 5) {
    r.overcharge = 0;
    try {
      p.setOnFire(2, true);
    } catch {}
    msg(p, "§dSobrecarga liberada!");
  } else r.overcharge++;
  r.overchargeDecay = now() + 80;
}

// ---------- zonas (Bosque Vivo) ----------
interface Zone {
  dim: Dimension;
  c: Vector3;
  r: number;
  until: number;
  owner: string;
}
const zones: Zone[] = [];

// ======================= HABILIDADES (nível 1) =======================
def({
  id: "brado",
  name: "Brado de Guerra",
  desc: "Resistência I para você, Força I para aliados e Fraqueza para inimigos em 8 blocos (6 s).",
  st: 40,
  cd: 400,
  cast: (p) => {
    p.addEffect("resistance", 120, { amplifier: 0 });
    for (const a of playersNear(p.dimension, p.location, 8)) if (a.id !== p.id) a.addEffect("strength", 120, { amplifier: 0 });
    for (const e of enemiesNear(p.dimension, p.location, 8)) {
      e.addEffect("weakness", 120, { amplifier: 0 });
      e.addEffect("slowness", 40, { amplifier: 0 });
    }
    ring(p.dimension, "minecraft:critical_hit_emitter", { ...p.location, y: p.location.y + 0.3 }, 3, 20);
    sound(p.dimension, "mob.ravager.roar", p.location, 0.8, 1.3);
    return true;
  },
});

def({
  id: "orbe",
  name: "Orbe Arcana",
  desc: "Projétil teleguiado que explode (3 blocos). Dano 4 + 0,5×INT.",
  mp: 20,
  cd: 30,
  cast: (p) => {
    const d = getData(p);
    const head = p.getHeadLocation();
    const dir = p.getViewDirection();
    const { mult } = overchargeMult(p);
    const dmg = (4 + 0.5 * total(d, "int")) * mult;
    launch({
      dim: p.dimension,
      pos: add(head, mul(dir, 0.8)),
      vel: mul(dir, 0.9),
      owner: p,
      ttl: 60,
      radius: 0.6,
      particle: "minecraft:endrod",
      hits: "inimigos",
      homing: 0.12,
      onHit: (pos) => {
        particle(p.dimension, "minecraft:large_explosion", pos);
        sound(p.dimension, "random.explode", pos, 0.4, 1.6);
        let n = 0;
        for (const e of enemiesNear(p.dimension, pos, 3)) if (dealDamage(e, dmg, p)) n++;
        if (n >= 3 && d.cls === "mago") getRT(p).mp += 2;
      },
    });
    sound(p.dimension, "mob.evocation_illager.cast_spell", p.location, 0.5, 1.5);
    afterSpell(p);
    return true;
  },
});

def({
  id: "luz",
  name: "Luz Restauradora",
  desc: "Cura 4 + 0,4×FÉ de você e aliados em 6 blocos e remove Veneno/Wither.",
  mp: 30,
  cd: 300,
  cast: (p) => {
    const d = getData(p);
    const amt = 4 + 0.4 * total(d, "fe");
    for (const a of playersNear(p.dimension, p.location, 6)) {
      heal(a, amt);
      a.removeEffect("poison");
      a.removeEffect("wither");
      for (let i = 0; i < 5; i++) particle(a.dimension, "minecraft:heart_particle", { ...a.location, y: a.location.y + 1 + i * 0.2 });
    }
    ring(p.dimension, "minecraft:totem_particle", { ...p.location, y: p.location.y + 0.2 }, 6, 28);
    sound(p.dimension, "beacon.power", p.location, 0.6, 1.4);
    return true;
  },
});

def({
  id: "saraivada",
  name: "Saraivada",
  desc: "5 flechas em leque. Dano por flecha 3 + 0,3×DES.",
  st: 35,
  cd: 200,
  cast: (p) => {
    const d = getData(p);
    const dmg = 3 + 0.3 * total(d, "des");
    const head = p.getHeadLocation();
    const rot = p.getRotation();
    for (const off of [-20, -10, 0, 10, 20]) {
      const yaw = ((rot.y + off) * Math.PI) / 180;
      const pitch = (rot.x * Math.PI) / 180;
      const dir = { x: -Math.sin(yaw) * Math.cos(pitch), y: -Math.sin(pitch), z: Math.cos(yaw) * Math.cos(pitch) };
      launch({
        dim: p.dimension,
        pos: add(head, mul(dir, 0.8)),
        vel: mul(dir, 2.2),
        owner: p,
        ttl: 25,
        radius: 0.5,
        particle: "minecraft:basic_crit_particle",
        hits: "inimigos",
        onHit: (_pos, t) => {
          if (t) dealDamage(t, dmg, p);
        },
      });
    }
    sound(p.dimension, "random.bow", p.location, 1, 1.2);
    return true;
  },
});

def({
  id: "passo_sombrio",
  name: "Passo Sombrio",
  desc: "Teleporta para as costas do alvo (até 12 blocos) e fica invisível por 2 s.",
  st: 30,
  cd: 240,
  cast: (p) => {
    const t = eyeRay(p, 12);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    const tv = t.getViewDirection();
    const back = norm({ x: tv.x, y: 0, z: tv.z });
    const dest = { x: t.location.x - back.x * 1.4, y: t.location.y, z: t.location.z - back.z * 1.4 };
    for (let i = 0; i < 6; i++) particle(p.dimension, "minecraft:large_smoke_particle", { ...p.location, y: p.location.y + i * 0.3 });
    p.teleport(dest, { facingLocation: { ...t.location, y: t.location.y + 1 } });
    p.addEffect("invisibility", 40, { amplifier: 0, showParticles: false });
    sound(p.dimension, "mob.endermen.portal", dest, 0.6, 1.4);
    return true;
  },
});

def({
  id: "bosque",
  name: "Bosque Vivo",
  desc: "Círculo de 5 blocos por 8 s: Regeneração II para aliados, Lentidão II para inimigos.",
  mp: 35,
  cd: 360,
  cast: (p) => {
    zones.push({ dim: p.dimension, c: { ...p.location }, r: 5, until: now() + 160, owner: p.id });
    sound(p.dimension, "block.azalea_leaves.place", p.location, 1, 0.8);
    return true;
  },
});

def({
  id: "palma",
  name: "Palma Trovejante",
  desc: "Soco que arremessa o alvo e quebra a postura dele. Dano 6 + 0,4×DES.",
  st: 30,
  cd: 160,
  cast: (p) => {
    const t = eyeRay(p, 4.5);
    if (!t) {
      msg(p, "§7Chegue mais perto do alvo.");
      return false;
    }
    const d = getData(p);
    dealDamage(t, 6 + 0.4 * total(d, "des"), p);
    const dir = norm(sub(t.location, p.location));
    try {
      t.applyKnockback({ x: dir.x * 2.2, z: dir.z * 2.2 }, 0.45);
    } catch {}
    addPostureExt(t, 9999);
    particle(p.dimension, "minecraft:huge_explosion_emitter", { ...t.location, y: t.location.y + 1 });
    sound(p.dimension, "random.explode", t.location, 0.4, 1.8);
    return true;
  },
});

def({
  id: "maldicao",
  name: "Maldição Definhante",
  desc: "Amaldiçoa o alvo por 8 s: Wither, +15% de dano recebido do grupo e explode em sombras ao morrer.",
  mp: 25,
  cd: 120,
  cast: (p) => {
    const t = eyeRay(p, 16);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    const m = getMarks(t);
    m.cursedUntil = now() + 160;
    m.cursedBy = p.id;
    t.addEffect("wither", 160, { amplifier: 0 });
    for (let i = 0; i < 8; i++) particle(t.dimension, "minecraft:soul_particle", { ...t.location, y: t.location.y + 0.3 * i });
    sound(p.dimension, "mob.wither.ambient", t.location, 0.4, 1.5);
    afterSpell(p);
    return true;
  },
});

def({
  id: "lanca_raios",
  name: "Lança de Raios",
  desc: "Raio instantâneo em linha (16 blocos) que atravessa alvos. Dano 5 + 0,6×INT.",
  mp: 25,
  cd: 40,
  cast: (p) => {
    const d = getData(p);
    const { mult, crit } = overchargeMult(p);
    const dmg = (5 + 0.6 * total(d, "int")) * mult;
    const head = p.getHeadLocation();
    const dir = p.getViewDirection();
    let reach = 16;
    try {
      const b = p.getBlockFromViewDirection({ maxDistance: 16 });
      if (b) reach = Math.min(16, Math.hypot(b.block.x - head.x, b.block.y - head.y, b.block.z - head.z));
    } catch {}
    try {
      for (const h of p.getEntitiesFromViewDirection({ maxDistance: reach }))
        if (isEnemy(h.entity)) dealDamage(h.entity, dmg, p);
    } catch {}
    for (let s = 1; s < reach; s += 0.6) particle(p.dimension, "minecraft:electric_spark_particle", add(head, mul(dir, s)));
    sound(p.dimension, "ambient.weather.lightning.impact", p.location, 0.3, crit ? 0.8 : 1.6);
    afterSpell(p);
    return true;
  },
});

// placeholders das habilidades de nível 5/10/15 (aparecem no Diário)
const FUTURE: [string, string][] = [
  ["investida", "Investida"],
  ["pisotao", "Pisotão"],
  ["trincheira", "Última Trincheira"],
  ["lanca_gelo", "Lança de Gelo"],
  ["teleporte", "Teleporte Curto"],
  ["meteoro", "Meteoro"],
  ["julgamento", "Julgamento"],
  ["escudo_fe", "Escudo de Fé"],
  ["ressurreicao", "Ressurreição"],
  ["flecha_marcadora", "Flecha Marcadora"],
  ["salto_tras", "Salto para Trás"],
  ["chuva_flechas", "Chuva de Flechas"],
  ["veneno", "Veneno na Lâmina"],
  ["fumaca", "Bomba de Fumaça"],
  ["execucao", "Execução"],
  ["matilha", "Chamado da Matilha"],
  ["espinhos", "Espinhos"],
  ["urso", "Forma de Urso"],
  ["rajada_golpes", "Rajada de Golpes"],
  ["passo_vento", "Passo do Vento"],
  ["iluminacao", "Iluminação"],
  ["dreno", "Dreno de Alma"],
  ["servo", "Servo Sombrio"],
  ["pacto_final", "Pacto Final"],
  ["explosao_arcana", "Explosão Arcana"],
  ["pele_mana", "Pele de Mana"],
  ["tempestade", "Tempestade"],
];
export const FUTURE_NAMES = new Map(FUTURE);

// ======================= uso =======================
export function unlockedAbilities(p: Player): Ability[] {
  const d = getData(p);
  const c = CLASS_BY_ID.get(d.cls);
  if (!c) return [];
  const out: Ability[] = [];
  c.abilities.forEach((id, i) => {
    const a = A.get(id);
    if (a && d.lvl >= UNLOCK_LEVELS[i]) out.push(a);
  });
  return out;
}

export function cycleAbility(p: Player) {
  const list = unlockedAbilities(p);
  const d = getData(p);
  if (list.length <= 1) {
    msg(p, "§7Só uma habilidade disponível por enquanto (novas nos níveis 5, 10 e 15).");
    return;
  }
  d.abil = (d.abil + 1) % list.length;
  markDirty(p);
  msg(p, `§eHabilidade: §f${list[d.abil].name}`);
}

export function castSelected(p: Player) {
  const list = unlockedAbilities(p);
  if (!list.length) return;
  const d = getData(p);
  const a = list[Math.min(d.abil, list.length - 1)];
  const r = getRT(p);
  const t = now();
  const ready = r.cd.get(a.id) ?? 0;
  if (t < ready) {
    p.onScreenDisplay.setActionBar(`§7${a.name}: §c${((ready - t) / 20).toFixed(1)} s`);
    return;
  }
  let mpCost = a.mp ?? 0;
  try {
    const off = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand);
    if (off?.getLore().some((l) => l.includes("fendas:cajado"))) mpCost *= 0.85;
  } catch {}
  if (mpCost && r.mp < mpCost && d.cls !== "bruxo") {
    p.onScreenDisplay.setActionBar("§bMana insuficiente");
    return;
  }
  if (a.st && r.st < a.st) {
    p.onScreenDisplay.setActionBar("§eStamina insuficiente");
    return;
  }
  let ok = false;
  try {
    ok = a.cast(p);
  } catch (e) {
    console.warn("[Fendas] erro na habilidade", a.id, String(e));
  }
  if (!ok) return;
  if (mpCost) spendMp(p, mpCost);
  if (a.st) spendSt(p, a.st);
  r.cd.set(a.id, t + a.cd);
  r.lastCombat = t;
}

export function startAbilities() {
  // zonas do druida
  system.runInterval(() => {
    const t = now();
    for (let i = zones.length - 1; i >= 0; i--) {
      const z = zones[i];
      if (t >= z.until) {
        zones.splice(i, 1);
        continue;
      }
      try {
        ring(z.dim, "minecraft:villager_happy", { ...z.c, y: z.c.y + 0.2 }, z.r, 18);
        for (const a of playersNear(z.dim, z.c, z.r)) a.addEffect("regeneration", 40, { amplifier: 1, showParticles: false });
        for (const e of enemiesNear(z.dim, z.c, z.r)) e.addEffect("slowness", 40, { amplifier: 1 });
      } catch {}
    }
  }, 20);

  // amaldiçoados explodem ao morrer
  world.afterEvents.entityDie.subscribe((ev) => {
    const e = ev.deadEntity;
    let m;
    try {
      m = getMarks(e);
    } catch {
      return;
    }
    if (now() >= m.cursedUntil || !m.cursedBy) return;
    const owner = world.getAllPlayers().find((pl) => pl.id === m!.cursedBy);
    let loc: Vector3, dim: Dimension;
    try {
      loc = e.location;
      dim = e.dimension;
    } catch {
      return;
    }
    particle(dim, "minecraft:soul_particle", loc);
    particle(dim, "minecraft:large_explosion", loc);
    for (const o of enemiesNear(dim, loc, 3)) if (alive(o)) dealDamage(o, 4, owner);
    if (owner) getRT(owner).mp += 5;
  });
}
