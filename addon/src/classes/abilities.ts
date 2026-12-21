import { Dimension, Entity, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import {
  COL,
  add,
  alive,
  dealDamage,
  enemiesNear,
  fx,
  isEnemy,
  living,
  line,
  msg,
  mul,
  norm,
  now,
  playersNear,
  sound,
  sub,
  up,
} from "../core/util";
import { getRT, maxMp, maxSt, spendMp, spendSt, total } from "../combat/state";
import { addPostureExt, getMarks } from "../combat/combat";
import { playAct as anim } from "../combat/anim";
import { launch } from "../combat/projectiles";
import { CLASS_BY_ID, UNLOCK_LEVELS } from "./defs";
import { RACE_BY_ID } from "../races/defs";
import { aimDir, lockTarget } from "../combat/lockon";

export interface Ability {
  id: string;
  name: string;
  desc: string;
  mp?: number;
  st?: number;
  cd: number; // ticks
  racial?: boolean;
  cast: (p: Player) => boolean; // false = não gastou (sem alvo etc.)
}

const A = new Map<string, Ability>();
const def = (a: Ability) => A.set(a.id, a);
export const ABILITIES = A;

// ---------- utilidades ----------
function eyeRay(p: Player, maxDistance: number): Entity | undefined {
  const lt = lockTarget(p);
  if (lt && living(lt)) {
    const d = Math.hypot(lt.location.x - p.location.x, lt.location.y - p.location.y, lt.location.z - p.location.z);
    if (d <= maxDistance + 1) return lt;
    msg(p, `§7Alvo travado longe demais (${d.toFixed(0)}/${maxDistance} blocos).`);
    return undefined;
  }
  try {
    const hits = p.getEntitiesFromViewDirection({ maxDistance });
    for (const h of hits) if (isEnemy(h.entity)) return h.entity;
  } catch {}
  return undefined;
}
/** distância livre de blocos sólidos ao longo de dir */
function rayReach(p: Player, from: Vector3, dir: Vector3, max: number) {
  try {
    const b = p.dimension.getBlockFromRay(from, dir, { maxDistance: max, includePassableBlocks: false });
    if (b) return Math.min(max, Math.hypot(b.block.x + 0.5 - from.x, b.block.y + 0.5 - from.y, b.block.z + 0.5 - from.z));
  } catch {}
  return max;
}
/** inimigos a até `w` blocos da linha from→from+dir*len */
function enemiesAlong(dim: Dimension, from: Vector3, dir: Vector3, len: number, w: number): Entity[] {
  const mid = add(from, mul(dir, len / 2));
  return enemiesNear(dim, mid, len / 2 + w + 1).filter((e) => {
    const c = up(e.location, 0.9);
    const rel = sub(c, from);
    const along = rel.x * dir.x + rel.y * dir.y + rel.z * dir.z;
    if (along < 0 || along > len + w) return false;
    const perp = sub(rel, mul(dir, along));
    return Math.hypot(perp.x, perp.y, perp.z) <= w;
  });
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
    fx(p.dimension, "fendas:burst", up(p.location, 1), { color: COL.sobrecarga, count: 40, speed: 6 });
    msg(p, "§dSobrecarga liberada!");
  } else r.overcharge++;
  r.overchargeDecay = now() + 80;
  // orbes de sobrecarga orbitando o feiticeiro
  for (let i = 0; i < r.overcharge; i++) {
    const a = (i / 5) * Math.PI * 2;
    fx(p.dimension, "fendas:orb", { x: p.location.x + Math.cos(a) * 0.8, y: p.location.y + 1.2, z: p.location.z + Math.sin(a) * 0.8 }, { color: COL.sobrecarga, size: 0.2, life: 0.5 });
  }
}
/** círculo mágico + runas aos pés (assinatura visual de conjuração) */
function castCircle(p: Player, color: [number, number, number, number?], radius = 1.6) {
  const dim = p.dimension;
  fx(dim, "fendas:circle", up(p.location, 0.05), { color, radius: radius * 2, life: 0.9 });
  fx(dim, "fendas:runes", up(p.location, 0.1), { color, radius, count: 8 });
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

// ======================= HABILIDADES DE CLASSE (nível 1) =======================
def({
  id: "brado",
  name: "Brado de Guerra",
  desc: "Resistência I para você, Força I para aliados e Fraqueza para inimigos em 8 blocos (6 s).",
  st: 40,
  cd: 400,
  cast: (p) => {
    anim(p, "roar");
    const dim = p.dimension;
    p.addEffect("resistance", 120, { amplifier: 0 });
    for (const a of playersNear(dim, p.location, 8))
      if (a.id !== p.id) {
        a.addEffect("strength", 120, { amplifier: 0 });
        fx(dim, "fendas:column", a.location, { color: COL.sangue, radius: 0.5, count: 14 });
      }
    for (const e of enemiesNear(dim, p.location, 8)) {
      e.addEffect("weakness", 120, { amplifier: 0 });
      e.addEffect("slowness", 40, { amplifier: 0 });
      fx(dim, "fendas:burst", up(e.location, 1), { color: COL.sangue, count: 10, speed: 2 });
    }
    fx(dim, "fendas:ring", up(p.location, 0.2), { color: COL.sangue, radius: 8, count: 60, size: 0.3 });
    const c = { ...p.location };
    system.runTimeout(() => fx(dim, "fendas:ring", up(c, 0.4), { color: COL.fogo, radius: 5, count: 40 }), 4);
    fx(dim, "fendas:embers", up(p.location, 1), { count: 30, radius: 0.8 });
    sound(dim, "mob.ravager.roar", p.location, 0.8, 1.3);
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
    anim(p, "cast_forward");
    castCircle(p, COL.arcano, 1.2);
    const d = getData(p);
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const { mult, crit } = overchargeMult(p);
    const color = crit ? COL.sobrecarga : COL.arcano;
    const dmg = (4 + 0.5 * total(d, "int")) * mult;
    const dim = p.dimension;
    launch({
      dim,
      pos: add(head, mul(dir, 0.9)),
      vel: mul(dir, 0.9),
      owner: p,
      ttl: 60,
      radius: 0.6,
      particle: "",
      trail: (pos, age) => {
        fx(dim, "fendas:orb", pos, { color, size: 0.45 + 0.06 * Math.sin(age), life: 0.1 });
        fx(dim, "fendas:mote", pos, { color: COL.arcanoClaro, count: 2, speed: 0.4, size: 0.09 });
        if (age % 3 === 0) fx(dim, "fendas:runes", pos, { color, radius: 0.35, count: 1, size: 0.14 });
      },
      hits: "inimigos",
      homing: 0.12,
      onHit: (pos) => {
        fx(dim, "fendas:burst", pos, { color, count: 40, speed: 6 });
        fx(dim, "fendas:ring", pos, { color: COL.arcanoClaro, radius: 3, count: 36 });
        fx(dim, "fendas:orb", pos, { color: COL.branco, size: 1.6, life: 0.12 });
        sound(dim, "random.explode", pos, 0.35, 1.7);
        sound(dim, "mob.allay.item_given", pos, 1, 0.6);
        let n = 0;
        for (const e of enemiesNear(dim, pos, 3)) if (dealDamage(e, dmg, p)) n++;
        if (n >= 3 && d.cls === "mago") getRT(p).mp += 2;
      },
    });
    sound(dim, "mob.evocation_illager.cast_spell", p.location, 0.5, 1.6);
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
    anim(p, "cast_raise");
    const d = getData(p);
    const dim = p.dimension;
    const amt = 4 + 0.4 * total(d, "fe");
    castCircle(p, COL.sagrado, 3);
    fx(dim, "fendas:ring", up(p.location, 0.2), { color: COL.sagrado, radius: 6, count: 70, size: 0.25 });
    for (const a of playersNear(dim, p.location, 6)) {
      heal(a, amt);
      a.removeEffect("poison");
      a.removeEffect("wither");
      fx(dim, "fendas:column", a.location, { color: COL.sagrado, radius: 0.6, count: 26, speed: 3 });
      const al = { ...a.location };
      system.runTimeout(() => fx(dim, "fendas:mote", up(al, 2.2), { color: COL.branco, count: 8, speed: 0.6, size: 0.15 }), 6);
    }
    sound(dim, "beacon.power", p.location, 0.7, 1.5);
    sound(dim, "random.orb", p.location, 1, 0.6);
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
    anim(p, "volley");
    const d = getData(p);
    const dim = p.dimension;
    const dmg = 3 + 0.3 * total(d, "des");
    const head = p.getHeadLocation();
    const ad = aimDir(p); // trava de alvo: o leque sai centrado no alvo
    const baseYaw = Math.atan2(-ad.x, ad.z);
    const basePitch = -Math.asin(Math.max(-1, Math.min(1, ad.y)));
    for (const off of [-20, -10, 0, 10, 20]) {
      const yaw = baseYaw + (off * Math.PI) / 180;
      const pitch = basePitch;
      const dir = { x: -Math.sin(yaw) * Math.cos(pitch), y: -Math.sin(pitch), z: Math.cos(yaw) * Math.cos(pitch) };
      launch({
        dim,
        pos: add(head, mul(dir, 0.8)),
        vel: mul(dir, 2.2),
        owner: p,
        ttl: 25,
        radius: 0.5,
        particle: "",
        trail: (pos) => {
          fx(dim, "fendas:mote", pos, { color: COL.vento, size: 0.1, life: 0.3, speed: 0 });
          fx(dim, "fendas:mote", add(pos, mul(dir, -0.6)), { color: COL.esmeralda, size: 0.06, life: 0.25, speed: 0 });
        },
        hits: "inimigos",
        onHit: (pos, t) => {
          fx(dim, "fendas:burst", pos, { color: COL.vento, count: 10, speed: 3, size: 0.1 });
          if (t) dealDamage(t, dmg, p);
        },
      });
    }
    fx(dim, "fendas:feathers", add(head, mul(p.getViewDirection(), 1)), { color: COL.branco, count: 6, speed: 2 });
    sound(dim, "random.bow", p.location, 1, 1.2);
    sound(dim, "crossbow.shoot", p.location, 0.8, 1.4);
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
    const dim = p.dimension;
    const tv = t.getViewDirection();
    const back = norm({ x: tv.x, y: 0, z: tv.z });
    const dest = { x: t.location.x - back.x * 1.4, y: t.location.y, z: t.location.z - back.z * 1.4 };
    fx(dim, "fendas:smoke", up(p.location, 1), { count: 18, radius: 0.6, size: 0.6 });
    fx(dim, "fendas:wisp", up(p.location, 0.5), { color: COL.sombra, count: 4 });
    line(dim, "fendas:mote", up(p.location, 1), up(dest, 1), 0.7, { color: COL.sombra, size: 0.14, life: 0.4, speed: 0 });
    p.teleport(dest, { facingLocation: { ...t.location, y: t.location.y + 1 } });
    p.addEffect("invisibility", 40, { amplifier: 0, showParticles: false });
    fx(dim, "fendas:smoke", up(dest, 1), { count: 14, radius: 0.4 });
    fx(dim, "fendas:burst", up(t.location, 1.2), { color: COL.sombra, count: 16, speed: 2 });
    sound(dim, "mob.endermen.portal", dest, 0.6, 1.4);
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
    anim(p, "slam");
    const dim = p.dimension;
    zones.push({ dim, c: { ...p.location }, r: 5, until: now() + 160, owner: p.id });
    fx(dim, "fendas:circle", up(p.location, 0.05), { color: COL.natureza, radius: 10, life: 1.4 });
    fx(dim, "fendas:leaves", up(p.location, 1), { color: COL.natureza, count: 30, radius: 2, speed: 2 });
    sound(dim, "block.azalea_leaves.place", p.location, 1, 0.8);
    sound(dim, "mob.allay.idle_holding", p.location, 1, 0.7);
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
    anim(p, "palm");
    const d = getData(p);
    const dim = p.dimension;
    dealDamage(t, 6 + 0.4 * total(d, "des"), p);
    const dir = norm(sub(t.location, p.location));
    try {
      t.applyKnockback({ x: dir.x * 2.2, z: dir.z * 2.2 }, 0.45);
    } catch {}
    addPostureExt(t, 9999);
    const hit = up(t.location, 1);
    fx(dim, "fendas:orb", hit, { color: COL.sagrado, size: 1.4, life: 0.1 });
    fx(dim, "fendas:ring", hit, { color: COL.vento, radius: 2.2, count: 30 });
    fx(dim, "fendas:burst", hit, { color: COL.sagrado, count: 24, speed: 5 });
    fx(dim, "fendas:bolt", hit, { color: COL.raio, count: 4 });
    sound(dim, "random.explode", t.location, 0.35, 1.9);
    sound(dim, "mob.irongolem.hit", t.location, 1, 0.8);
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
    anim(p, "cast_forward");
    const dim = p.dimension;
    const m = getMarks(t);
    m.cursedUntil = now() + 160;
    m.cursedBy = p.id;
    t.addEffect("wither", 160, { amplifier: 0 });
    line(dim, "fendas:mote", p.getHeadLocation(), up(t.location, 1), 0.6, { color: COL.maldicao, size: 0.1, life: 0.5, speed: 0.1 });
    fx(dim, "fendas:wisp", up(t.location, 1), { color: COL.maldicao, count: 6, radius: 0.6 });
    fx(dim, "fendas:runes", up(t.location, 0.2), { color: COL.sombra, radius: 1, count: 6 });
    sound(dim, "mob.wither.ambient", t.location, 0.4, 1.5);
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
    anim(p, "cast_forward");
    const d = getData(p);
    const dim = p.dimension;
    const { mult, crit } = overchargeMult(p);
    const color = crit ? COL.sobrecarga : COL.raio;
    const dmg = (5 + 0.6 * total(d, "int")) * mult;
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const reach = rayReach(p, head, dir, 16);
    for (const e of enemiesAlong(dim, head, dir, reach, 1.2)) {
      dealDamage(e, dmg, p);
      fx(dim, "fendas:burst", up(e.location, 1), { color, count: 18, speed: 4 });
    }
    // raio em zigue-zague
    let prev = add(head, mul(dir, 0.8));
    for (let s = 1.5; s < reach; s += 1.2) {
      const jitter = { x: (Math.random() - 0.5) * 0.5, y: (Math.random() - 0.5) * 0.5, z: (Math.random() - 0.5) * 0.5 };
      const cur = add(add(head, mul(dir, s)), jitter);
      line(dim, "fendas:mote", prev, cur, 0.3, { color, size: 0.11, life: 0.22, speed: 0 });
      if (Math.random() < 0.4) fx(dim, "fendas:bolt", cur, { color, count: 1, size: 0.3 });
      prev = cur;
    }
    fx(dim, "fendas:burst", add(head, mul(dir, reach)), { color, count: 20, speed: 4 });
    sound(dim, "ambient.weather.lightning.impact", p.location, 0.3, crit ? 0.8 : 1.6);
    afterSpell(p);
    return true;
  },
});

// ======================= HABILIDADES RACIAIS =======================
def({
  id: "segundo_folego",
  name: "Segundo Fôlego",
  desc: "Recupera 60% da stamina e 6 de vida na hora.",
  cd: 1800,
  racial: true,
  cast: (p) => {
    const r = getRT(p);
    const ms = maxSt(getData(p));
    r.st = Math.min(ms, r.st + ms * 0.6);
    r.exhaustedUntil = 0;
    heal(p, 6);
    fx(p.dimension, "fendas:column", p.location, { color: COL.sagrado, radius: 0.5, count: 18, speed: 2 });
    fx(p.dimension, "fendas:ring", up(p.location, 0.2), { color: COL.fogo, radius: 2, count: 24 });
    sound(p.dimension, "random.drink", p.location, 1, 0.8);
    return true;
  },
});

def({
  id: "passo_veu",
  name: "Passo do Véu",
  desc: "Teletransporte de até 8 blocos para onde olha, atravessando e ferindo inimigos no caminho (4 + 0,3×DES).",
  st: 20,
  cd: 360,
  racial: true,
  cast: (p) => {
    const dim = p.dimension;
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const flat = norm({ x: dir.x, y: 0, z: dir.z });
    let dist = 8;
    try {
      const b = dim.getBlockFromRay(head, flat, { maxDistance: 8, includePassableBlocks: false });
      if (b) dist = Math.max(0, Math.hypot(b.block.x + 0.5 - head.x, b.block.z + 0.5 - head.z) - 1.2);
    } catch {}
    const from = { ...p.location };
    const to = { x: from.x + flat.x * dist, y: from.y + 0.1, z: from.z + flat.z * dist };
    const dmg = 4 + 0.3 * total(getData(p), "des");
    for (const e of enemiesNear(dim, { x: (from.x + to.x) / 2, y: from.y, z: (from.z + to.z) / 2 }, dist / 2 + 1.5)) {
      const rel = sub(e.location, from);
      const along = rel.x * flat.x + rel.z * flat.z;
      const perp = Math.abs(rel.x * flat.z - rel.z * flat.x);
      if (along > 0 && along < dist + 1 && perp < 1.5) {
        dealDamage(e, dmg, p);
        fx(dim, "fendas:burst", up(e.location, 1), { color: COL.sombra, count: 14, speed: 3 });
      }
    }
    line(dim, "fendas:smoke", up(from, 1), up(to, 1), 1, { count: 3, radius: 0.2, size: 0.4 });
    line(dim, "fendas:mote", up(from, 1), up(to, 1), 0.4, { color: COL.sombra, size: 0.14, life: 0.5, speed: 0 });
    p.teleport(to, { keepVelocity: false });
    getRT(p).dodgeUntil = now() + 6;
    fx(dim, "fendas:wisp", up(to, 0.5), { color: COL.sombra, count: 5 });
    sound(dim, "mob.endermen.portal", to, 0.6, 0.7);
    return true;
  },
});

def({
  id: "forma_bestial",
  name: "Forma Bestial",
  desc: "12 s de Força I, Velocidade II e Salto II; golpes leves custam metade. Habilidades de classe bloqueadas durante a forma.",
  cd: 1200,
  racial: true,
  cast: (p) => {
    const r = getRT(p);
    r.beastUntil = now() + 240;
    p.addEffect("strength", 240, { amplifier: 0 });
    p.addEffect("speed", 240, { amplifier: 1 });
    p.addEffect("jump_boost", 240, { amplifier: 1 });
    anim(p, "roar");
    fx(p.dimension, "fendas:spiral", p.location, { color: COL.natureza, radius: 1.2, count: 50, speed: 2.5 });
    fx(p.dimension, "fendas:burst", up(p.location, 1), { color: COL.fogo, count: 30, speed: 3 });
    fx(p.dimension, "fendas:leaves", up(p.location, 1), { color: COL.natureza, count: 16, speed: 2 });
    sound(p.dimension, "mob.wolf.growl", p.location, 1, 0.6);
    sound(p.dimension, "mob.ravager.roar", p.location, 0.4, 1.6);
    return true;
  },
});

def({
  id: "encanto_feerico",
  name: "Encanto Feérico",
  desc: "Inimigos em 6 blocos ficam enfeitiçados (lentos e fracos, 5 s); aliados ganham Regeneração I.",
  mp: 25,
  cd: 800,
  racial: true,
  cast: (p) => {
    anim(p, "cast_raise");
    const dim = p.dimension;
    for (const e of enemiesNear(dim, p.location, 6)) {
      e.addEffect("slowness", 100, { amplifier: 2 });
      e.addEffect("weakness", 100, { amplifier: 1 });
      fx(dim, "fendas:petals", up(e.location, 2), { color: COL.feerico, count: 8, speed: 0.8, radius: 0.3 });
      fx(dim, "fendas:mote", up(e.location, 2.2), { color: COL.feerico, count: 6, speed: 0.5 });
    }
    for (const a of playersNear(dim, p.location, 6)) a.addEffect("regeneration", 100, { amplifier: 0 });
    fx(dim, "fendas:circle", up(p.location, 0.05), { color: COL.feerico, radius: 12, life: 1.2 });
    fx(dim, "fendas:petals", up(p.location, 1.5), { color: COL.feerico, count: 40, radius: 3, speed: 2 });
    fx(dim, "fendas:spiral", p.location, { color: COL.feerico, radius: 2, count: 40 });
    sound(dim, "mob.allay.item_thrown", p.location, 1, 1.3);
    sound(dim, "random.orb", p.location, 0.6, 1.8);
    return true;
  },
});

def({
  id: "lufada",
  name: "Lufada",
  desc: "Impulso para cima e para frente que empurra inimigos próximos — salva de quedas no vazio.",
  st: 20,
  cd: 280,
  racial: true,
  cast: (p) => {
    const dim = p.dimension;
    const dir = p.getViewDirection(); // movimento: segue a visão, não a trava
    const flat = norm({ x: dir.x, y: 0, z: dir.z });
    try {
      p.applyKnockback({ x: flat.x * 1.6, z: flat.z * 1.6 }, 1.0);
    } catch {}
    p.addEffect("slow_falling", 50, { amplifier: 0, showParticles: false });
    for (const e of enemiesNear(dim, p.location, 4)) {
      const dd = norm(sub(e.location, p.location));
      try {
        e.applyKnockback({ x: dd.x * 1.6, z: dd.z * 1.6 }, 0.5);
      } catch {}
    }
    fx(dim, "fendas:spiral", p.location, { color: COL.vento, radius: 1.5, count: 60, speed: 4 });
    fx(dim, "fendas:ring", up(p.location, 0.2), { color: COL.vento, radius: 4, count: 40 });
    fx(dim, "fendas:feathers", up(p.location, 1), { color: COL.branco, count: 12, speed: 2.5 });
    sound(dim, "mob.breeze.wind_burst", p.location, 1, 1.2);
    return true;
  },
});

def({
  id: "nucleo",
  name: "Núcleo Sobrecarregado",
  desc: "6 s de Resistência II e um pulso que empurra e fere todos ao redor (raio 4, dano 4 + 0,3×FOR).",
  st: 30,
  cd: 900,
  racial: true,
  cast: (p) => {
    anim(p, "slam");
    const dim = p.dimension;
    p.addEffect("resistance", 120, { amplifier: 1 });
    const dmg = 4 + 0.3 * total(getData(p), "for");
    for (const e of enemiesNear(dim, p.location, 4)) {
      dealDamage(e, dmg, p);
      const dd = norm(sub(e.location, p.location));
      try {
        e.applyKnockback({ x: dd.x * 1.8, z: dd.z * 1.8 }, 0.45);
      } catch {}
    }
    fx(dim, "fendas:orb", up(p.location, 1.1), { color: COL.cobre, size: 2.2, life: 0.15 });
    fx(dim, "fendas:shards", up(p.location, 1), { color: COL.cobre, count: 30, speed: 6, radius: 0.5 });
    fx(dim, "fendas:ring", up(p.location, 0.3), { color: COL.cobre, radius: 4, count: 50, size: 0.3 });
    sound(dim, "random.anvil_land", p.location, 0.6, 0.6);
    sound(dim, "mob.irongolem.repair", p.location, 1, 0.8);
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
  const out: Ability[] = [];
  const c = CLASS_BY_ID.get(d.cls);
  if (c)
    c.abilities.forEach((id, i) => {
      const a = A.get(id);
      if (a && d.lvl >= UNLOCK_LEVELS[i]) out.push(a);
    });
  const race = RACE_BY_ID.get(d.race);
  if (race) {
    const a = A.get(race.ability);
    if (a) out.push(a);
  }
  return out;
}

export function cycleAbility(p: Player) {
  const list = unlockedAbilities(p);
  const d = getData(p);
  if (list.length <= 1) {
    msg(p, "§7Só uma habilidade disponível por enquanto.");
    return;
  }
  d.abil = (d.abil + 1) % list.length;
  markDirty(p);
  const a = list[d.abil];
  try {
    p.onScreenDisplay.setActionBar(`§eHabilidade: §f${a.name}${a.racial ? " §7(racial)" : ""}`);
  } catch {}
  fx(p.dimension, "fendas:mote", up(p.location, 1.2), { color: a.racial ? COL.sagrado : COL.arcanoClaro, count: 6, speed: 0.6 });
}

export function castSelected(p: Player) {
  const list = unlockedAbilities(p);
  if (!list.length) return;
  const d = getData(p);
  const a = list[Math.min(d.abil, list.length - 1)];
  const r = getRT(p);
  const t = now();
  if (!a.racial && t < r.beastUntil) {
    p.onScreenDisplay.setActionBar("§2Em Forma Bestial: só instinto, sem técnicas.");
    return;
  }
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
        fx(z.dim, "fendas:circle", up(z.c, 0.05), { color: COL.natureza, radius: z.r * 2, life: 1.05 });
        fx(z.dim, "fendas:leaves", up(z.c, 2), { color: COL.natureza, count: 6, radius: z.r * 0.7, speed: 0.5 });
        fx(z.dim, "fendas:mote", up(z.c, 0.5), { color: COL.natureza, count: 10, speed: 1 });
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
    fx(dim, "fendas:wisp", up(loc, 1), { color: COL.maldicao, count: 10, radius: 0.8 });
    fx(dim, "fendas:burst", up(loc, 1), { color: COL.sombra, count: 30, speed: 5 });
    fx(dim, "fendas:ring", up(loc, 0.3), { color: COL.maldicao, radius: 3, count: 30 });
    for (const o of enemiesNear(dim, loc, 3)) if (alive(o)) dealDamage(o, 4, owner);
    if (owner) getRT(owner).mp = Math.min(maxMp(getData(owner)), getRT(owner).mp + 5);
  });
}
