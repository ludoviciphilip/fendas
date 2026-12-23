import { Dimension, Entity, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import {
  COL,
  RGBA,
  basisFromYaw,
  add,
  alive,
  dealDamage,
  distXZ,
  enemiesNear,
  fx,
  isEnemy,
  isTarget,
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
import { addPostureExt, getMarks, hurtHooks } from "../combat/combat";
import { playAct as anim } from "../combat/anim";
import { launch } from "../combat/projectiles";
import { speedTrail } from "../combat/trails";
import { CLASS_BY_ID, UNLOCK_LEVELS } from "./defs";
import { RACE_BY_ID } from "../races/defs";
import { aimDir, lockTarget } from "../combat/lockon";
import { flash, lightAt, lightNear } from "../core/light";
import { PROPRIAS, SKILLS, propriaDe, canUse, migrate, weaponArt, weaponOk } from "../build/memory";
import { CATALYSTS, catalystFor, mainhand, weaponKind, weaponMult } from "../build/scaling";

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
    for (const h of hits) if (isTarget(h.entity)) return h.entity;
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
/** gira um vetor no plano XZ (graus) — usado pra espalhar as 3 fissuras de Fenda Terrestre */
function rotateY(v: Vector3, deg: number): Vector3 {
  const r = (deg * Math.PI) / 180;
  const c = Math.cos(r), s = Math.sin(r);
  return { x: v.x * c + v.z * s, y: v.y, z: -v.x * s + v.z * c };
}
/** v0.11: Marca do Destino (encantamento) — próximo dano de habilidade no alvo marcado ganha +25% e consome a marca */
const fateMarks = new Map<string, number>();
/** hook de teste: alvo tem a Marca do Destino ativa agora? (fendas:sim novas) */
export function isFated(e: Entity): boolean {
  const until = fateMarks.get(e.id);
  return until !== undefined && now() < until;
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
  desc: "Por 6 segundos, você resiste mais, os aliados a até 8 blocos batem mais forte e os inimigos enfraquecem.",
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
  desc: "Uma esfera que persegue o alvo e explode em 3 blocos. Causa 4 de dano, mais 0,5 por ponto de Intelecto.",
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
    const dmg = SKILLS.orbe.base * P() * mult;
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
        fx(dim, "fendas:glow", pos, { color: [color[0], color[1], color[2], 0.55], size: 1.3 + 0.15 * Math.sin(age * 0.8), life: 0.1 });
        lightAt(dim, pos, 12, 3);
        fx(dim, "fendas:orb", pos, { color, size: 0.45 + 0.06 * Math.sin(age), life: 0.1 });
        const oa = age * 0.9;
        fx(dim, "fendas:twinkle", add(pos, { x: Math.cos(oa) * 0.45, y: Math.sin(oa * 1.3) * 0.3, z: Math.sin(oa) * 0.45 }), { color: COL.arcanoClaro, size: 0.16, life: 0.25 });
        fx(dim, "fendas:mote", pos, { color: COL.arcanoClaro, count: 2, speed: 0.4, size: 0.09 });
        if (age % 3 === 0) fx(dim, "fendas:runes", pos, { color, radius: 0.35, count: 1, size: 0.14 });
      },
      hits: "inimigos",
      homing: 0.12,
      onHit: (pos) => {
        fx(dim, "fendas:burst", pos, { color, count: 40, speed: 6 });
        fx(dim, "fendas:ring", pos, { color: COL.arcanoClaro, radius: 3, count: 36 });
        fx(dim, "fendas:orb", pos, { color: COL.branco, size: 1.6, life: 0.12 });
        flash(dim, pos, 15, 6);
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
  desc: "Cura você e os aliados a até 6 blocos e limpa Veneno e Decomposição. Cura 4 de vida, mais 0,4 por ponto de Fé.",
  mp: 30,
  cd: 300,
  cast: (p) => {
    anim(p, "cast_raise");
    const d = getData(p);
    const dim = p.dimension;
    const amt = SKILLS.luz.base * P();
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
  desc: "Dispara 5 flechas em leque. Cada uma causa 3 de dano, mais 0,3 por ponto de Destreza.",
  st: 35,
  cd: 200,
  cast: (p) => {
    anim(p, "volley");
    const d = getData(p);
    const dim = p.dimension;
    const dmg = SKILLS.saraivada.base * P();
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
  desc: "Você surge atrás de um alvo a até 12 blocos e fica invisível por 2 segundos.",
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
  desc: "Abre um círculo de 5 blocos por 8 segundos. Dentro dele, aliados regeneram vida e inimigos ficam lentos.",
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
  desc: "Um soco que arremessa o alvo e quebra a postura dele. Causa 6 de dano, mais 0,4 por ponto de Destreza.",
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
    dealDamage(t, SKILLS.palma.base * P(), p);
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
  desc: "Por 8 segundos, o alvo definha e recebe 15% mais dano do grupo. Se morrer assim, explode em sombras.",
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
  desc: "Um raio em linha reta, de 16 blocos, que atravessa os alvos. Causa 5 de dano, mais 0,6 por ponto de Intelecto.",
  mp: 25,
  cd: 40,
  cast: (p) => {
    anim(p, "cast_forward");
    const d = getData(p);
    const dim = p.dimension;
    const { mult, crit } = overchargeMult(p);
    const color = crit ? COL.sobrecarga : COL.raio;
    const dmg = SKILLS.lanca_raios.base * P() * mult;
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const reach = rayReach(p, head, dir, 16);
    for (const e of enemiesAlong(dim, head, dir, reach, 1.2)) {
      dealDamage(e, dmg, p);
      fx(dim, "fendas:burst", up(e.location, 1), { color, count: 18, speed: 4 });
    }
    // v0.6: raio em camadas — núcleo branco, halo saturado, zigue-zague elétrico e galhos
    const start = add(head, mul(dir, 0.8));
    const end = add(head, mul(dir, reach));
    for (let s = 0.8; s < reach; s += 0.9) {
      const at = add(head, mul(dir, s + 0.45));
      fx(dim, "fendas:streak", at, { color: [1, 1, 1, 1], dir, radius: 1.3, size: crit ? 0.16 : 0.11, life: 0.28 });
      fx(dim, "fendas:streak", at, { color: [color[0], color[1], color[2], 0.7], dir, radius: 1.4, size: crit ? 0.6 : 0.42, life: 0.36 });
    }
    let prev = start;
    for (let s = 1.5; s < reach; s += 1.1) {
      const jitter = { x: (Math.random() - 0.5) * 0.7, y: (Math.random() - 0.5) * 0.7, z: (Math.random() - 0.5) * 0.7 };
      const cur = add(add(head, mul(dir, s)), jitter);
      const seg = sub(cur, prev);
      const sl = Math.hypot(seg.x, seg.y, seg.z) || 1;
      fx(dim, "fendas:streak", add(prev, mul(seg, 0.5)), { color, dir: mul(seg, 1 / sl), radius: sl, size: 0.09, life: 0.2 });
      if (Math.random() < 0.35) {
        // galho
        const bd = norm(add(dir, { x: (Math.random() - 0.5) * 1.6, y: (Math.random() - 0.3) * 1.4, z: (Math.random() - 0.5) * 1.6 }));
        fx(dim, "fendas:streak", add(cur, mul(bd, 0.5)), { color, dir: bd, radius: 1, size: 0.06, life: 0.18 });
      }
      if (Math.random() < 0.5) fx(dim, "fendas:bolt", cur, { color, count: 1, size: 0.3 });
      prev = cur;
    }
    fx(dim, "fendas:glow", start, { color: [color[0], color[1], color[2], 0.8], size: 1.4, life: 0.18 });
    fx(dim, "fendas:glow", end, { color: [1, 1, 1, 0.9], size: 1.2, life: 0.1 });
    for (let s = 1.5; s < reach; s += 3) flash(dim, add(head, mul(dir, s)), 15, 4);
    flash(dim, end, 15, 6);
    fx(dim, "fendas:glow", end, { color: [color[0], color[1], color[2], 0.7], size: 2.4, life: 0.25 });
    fx(dim, "fendas:burst", end, { color, count: 26, speed: 6, size: 0.1 });
    fx(dim, "fendas:ring", end, { color, radius: 2, count: 24 });
    sound(dim, "ambient.weather.lightning.impact", p.location, 0.3, crit ? 0.8 : 1.6);
    afterSpell(p);
    return true;
  },
});

// ======================= HABILIDADES RACIAIS =======================
def({
  id: "segundo_folego",
  name: "Segundo Fôlego",
  desc: "Você recupera na hora 60% da stamina e 6 de vida.",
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
  desc: "Você atravessa até 8 blocos na direção do olhar e fere quem estiver no caminho. Causa 4 de dano, mais 0,3 por ponto de Destreza.",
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
  desc: "Por 12 segundos, você bate mais forte, corre e salta mais, e golpes leves gastam metade da stamina. As outras habilidades ficam bloqueadas.",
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
  desc: "Inimigos a até 6 blocos ficam lentos e fracos por 5 segundos, e os aliados regeneram vida.",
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
  desc: "O vento joga você para cima e para a frente e empurra os inimigos próximos. Também salva de uma queda no vazio.",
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
  desc: "Um pulso empurra e fere todos a até 4 blocos, e você resiste muito mais por 6 segundos. Causa 4 de dano, mais 0,3 por ponto de Força.",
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

// ======================= v0.9 — NOVAS HABILIDADES (por escola) =======================
/** ponto-alvo: alvo travado → inimigo na mira → bloco na mira → ponto no ar */
function targetPoint(p: Player, max: number): Vector3 {
  const t = eyeRay(p, max);
  if (t) return { ...t.location };
  const head = p.getHeadLocation();
  const dir = aimDir(p);
  try {
    const b = p.dimension.getBlockFromRay(head, dir, { maxDistance: max, includePassableBlocks: false });
    if (b) return { x: b.block.x + 0.5, y: b.block.y + 1, z: b.block.z + 0.5 };
  } catch {}
  return add(head, mul(dir, max));
}
function telegraph(dim: Dimension, c: Vector3, r: number, col: RGBA, ticks: number) {
  for (let k = 0; k < ticks; k += 4) system.runTimeout(() => fx(dim, "fendas:alert", { ...c, y: c.y + 0.05 }, { color: [col[0], col[1], col[2], 0.8], radius: r * 2, life: 0.25 }), k);
}

// ---------------- TÉCNICAS (Cinzas de Guerra) ----------------
def({
  id: "giro_lamina",
  name: "Giro da Lâmina",
  desc: "Gira a arma em volta de si: atinge todos a 3,5 blocos, empurra e abala a postura. Dano 6 × arma.",
  st: 30,
  cd: 160,
  cast: (p) => {
    anim(p, "s_heavy");
    const dim = p.dimension;
    const dmg = SKILLS.giro_lamina.base * P();
    system.runTimeout(() => {
      if (!p.isValid) return;
      const c = p.location;
      for (let k = 0; k < 28; k++) {
        const a = (k / 28) * Math.PI * 2;
        const pt = { x: c.x + Math.cos(a) * 2.3, y: c.y + 1.05, z: c.z + Math.sin(a) * 2.3 };
        system.runTimeout(() => {
          fx(dim, "fendas:streak", pt, { color: COL.branco, dir: { x: -Math.sin(a), y: 0, z: Math.cos(a) }, radius: 0.9, size: 0.2, life: 0.32 });
          fx(dim, "fendas:streak", pt, { color: [0.7, 0.85, 1, 0.6], dir: { x: -Math.sin(a), y: 0, z: Math.cos(a) }, radius: 1.1, size: 0.5, life: 0.25 });
        }, Math.floor(k / 7));
      }
      for (const e of enemiesNear(dim, c, 3.5)) {
        dealDamage(e, dmg, p);
        addPostureExt(e, 14);
        const dd = norm(sub(e.location, c));
        try {
          e.applyKnockback({ x: dd.x * 1.1, z: dd.z * 1.1 }, 0.3);
        } catch {}
        fx(dim, "fendas:burst", up(e.location, 1), { color: COL.branco, count: 10, speed: 4, size: 0.08 });
      }
      fx(dim, "fendas:ring", up(c, 0.2), { color: COL.vento, radius: 3.5, count: 40 });
      flash(dim, up(c, 1), 11, 3);
      sound(dim, "item.trident.throw", c, 1, 0.7);
      sound(dim, "mob.breeze.wind_burst", c, 0.6, 1.4);
    }, 5);
    return true;
  },
});

def({
  id: "investida",
  name: "Investida Brutal",
  desc: "Avança ~6 blocos (rumo ao alvo travado) atropelando inimigos no caminho. Dano 7 × arma e quebra de postura.",
  st: 28,
  cd: 140,
  cast: (p) => {
    const dim = p.dimension;
    const d = aimDir(p);
    const flat = norm({ x: d.x, y: 0, z: d.z });
    const dmg = SKILLS.investida.base * P();
    anim(p, "dash");
    try {
      p.clearVelocity();
      p.applyImpulse({ x: flat.x * 2.2, y: 0.1, z: flat.z * 2.2 });
    } catch {}
    speedTrail(p, COL.sangue, 8, true);
    const hit = new Set<string>();
    for (const k of [2, 4, 6, 8])
      system.runTimeout(() => {
        if (!p.isValid) return;
        for (const e of enemiesNear(dim, p.location, 2.2)) {
          if (hit.has(e.id)) continue;
          hit.add(e.id);
          dealDamage(e, dmg, p);
          addPostureExt(e, 22);
          try {
            e.applyKnockback({ x: flat.x * 1.6, z: flat.z * 1.6 }, 0.45);
          } catch {}
          fx(dim, "fendas:burst", up(e.location, 1), { color: COL.sangue, count: 16, speed: 5, size: 0.1 });
          flash(dim, up(e.location, 1), 12, 3);
          sound(dim, "random.anvil_land", e.location, 0.3, 1.6);
        }
      }, k);
    sound(dim, "mob.ravager.roar", p.location, 0.4, 1.4);
    return true;
  },
});

def({
  id: "pisotao",
  name: "Pisotão",
  desc: "Golpe no chão que gera uma onda de choque de 5 blocos: dano 8 × arma, lentidão e muita postura.",
  st: 38,
  cd: 260,
  cast: (p) => {
    anim(p, "slam");
    const dim = p.dimension;
    const dmg = SKILLS.pisotao.base * P();
    system.runTimeout(() => {
      if (!p.isValid) return;
      const c = p.location;
      for (const r of [1.5, 3, 4.5]) system.runTimeout(() => fx(dim, "fendas:ring", up(c, 0.15), { color: COL.cobre, radius: r, count: 30, size: 0.3 }), Math.round(r));
      fx(dim, "fendas:shards", up(c, 0.4), { color: [0.55, 0.45, 0.35, 1], count: 30, speed: 6, radius: 0.6 });
      fx(dim, "fendas:smoke", up(c, 0.3), { color: [0.55, 0.5, 0.45, 0.6], count: 14, radius: 1.2, size: 0.6, speed: 1.4 });
      flash(dim, up(c, 1), 13, 4);
      for (const e of enemiesNear(dim, c, 5)) {
        const f = 1 - Math.min(0.5, Math.hypot(e.location.x - c.x, e.location.z - c.z) / 10);
        dealDamage(e, dmg * f, p);
        addPostureExt(e, 30);
        e.addEffect("slowness", 60, { amplifier: 2, showParticles: false });
        try {
          e.applyKnockback({ x: 0, z: 0 }, 0.5);
        } catch {}
      }
      sound(dim, "mace.heavy_smash_ground", c, 1, 0.8);
      sound(dim, "random.explode", c, 0.4, 1.4);
    }, 7);
    return true;
  },
});

def({
  id: "chuva_flechas",
  name: "Chuva de Flechas",
  desc: "Dispara para o céu e faz chover flechas de luz numa área de 3 blocos por 1,5 s. Dano 3 × arco por flecha.",
  st: 40,
  cd: 360,
  cast: (p) => {
    anim(p, "volley");
    const dim = p.dimension;
    const c = targetPoint(p, 28);
    const dmg = SKILLS.chuva_flechas.base * P();
    telegraph(dim, c, 3, COL.vento, 12);
    line(dim, "fendas:mote", up(p.getHeadLocation(), 0.3), { ...p.location, y: p.location.y + 9 }, 0.6, { color: COL.vento, size: 0.08, life: 0.4, speed: 0 });
    sound(dim, "random.bow", p.location, 1, 0.6);
    for (let k = 0; k < 30; k += 2)
      system.runTimeout(() => {
        for (let j = 0; j < 2; j++) {
          const a = Math.random() * Math.PI * 2;
          const r = Math.sqrt(Math.random()) * 3;
          const start = { x: c.x + Math.cos(a) * r - 1, y: c.y + 11, z: c.z + Math.sin(a) * r - 1 };
          launch({
            dim,
            pos: start,
            vel: { x: 0.1, y: -1.1, z: 0.1 },
            owner: p,
            ttl: 20,
            radius: 0.6,
            particle: "",
            trail: (pos) => fx(dim, "fendas:streak", pos, { color: [0.85, 1, 0.9, 1], dir: { x: 0.09, y: -1, z: 0.09 }, radius: 0.9, size: 0.06, life: 0.12 }),
            hits: "inimigos",
            onHit: (pos, t) => {
              if (t) dealDamage(t, dmg, p);
              fx(dim, "fendas:burst", pos, { color: COL.vento, count: 4, speed: 2.5, size: 0.06 });
            },
          });
        }
      }, 12 + k);
    return true;
  },
});

// ---------------- FEITIÇOS (cajado · INT) ----------------
def({
  id: "lanca_gelo",
  name: "Lança de Gelo",
  desc: "Projétil rápido que atravessa inimigos e os deixa lentos. Dano 9 × potência.",
  mp: 22,
  cd: 50,
  cast: (p) => {
    anim(p, "cast_forward");
    const dim = p.dimension;
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const { mult } = overchargeMult(p);
    const dmg = SKILLS.lanca_gelo.base * P() * mult;
    launch({
      dim,
      pos: add(head, mul(dir, 0.9)),
      vel: mul(dir, 1.6),
      owner: p,
      ttl: 30,
      radius: 0.55,
      particle: "",
      pierce: true,
      trail: (pos, age) => {
        fx(dim, "fendas:streak", pos, { color: [0.85, 0.97, 1, 1], dir, radius: 1.4, size: 0.14, life: 0.18 });
        fx(dim, "fendas:streak", pos, { color: [0.5, 0.8, 1, 0.6], dir, radius: 1.6, size: 0.42, life: 0.22 });
        if (age % 2 === 0) fx(dim, "fendas:mist", pos, { color: [0.75, 0.92, 1, 0.35], size: 0.35, speed: 0.2, life: 0.7 });
        if (age % 3 === 0) fx(dim, "fendas:flakes", pos, { color: COL.gelo, count: 1, size: 0.1, speed: 0.3 });
        lightAt(dim, pos, 8, 2);
      },
      hits: "inimigos",
      onHit: (pos, t) => {
        fx(dim, "fendas:shards", pos, { color: COL.gelo, count: 14, speed: 4, radius: 0.3 });
        fx(dim, "fendas:mist", pos, { color: [0.75, 0.92, 1, 0.5], size: 0.7, speed: 0.5, life: 1 });
        if (t) {
          dealDamage(t, dmg, p);
          t.addEffect("slowness", 60, { amplifier: 1, showParticles: false });
        }
        sound(dim, "random.glass", pos, 0.5, 1.6);
      },
    });
    sound(dim, "mob.player.hurt_freeze", p.location, 0.6, 1.6);
    afterSpell(p);
    return true;
  },
});

def({
  id: "teleporte",
  name: "Passo Arcano",
  desc: "Teleporte curto de até 8 blocos (rumo ao alvo travado ou para onde olha).",
  mp: 18,
  cd: 120,
  cast: (p) => {
    const dim = p.dimension;
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const flat = norm({ x: dir.x, y: 0, z: dir.z });
    const dist = Math.max(0, rayReach(p, head, flat, 8) - 1);
    if (dist < 1) return false;
    const from = { ...p.location };
    const to = { x: from.x + flat.x * dist, y: from.y + 0.05, z: from.z + flat.z * dist };
    fx(dim, "fendas:converge", up(from, 1), { color: COL.arcano, radius: 1.2, life: 0.2, count: 50 });
    fx(dim, "fendas:sigil", up(from, 1), { color: COL.arcano, dir: flat, radius: 1.6, life: 0.4 });
    line(dim, "fendas:twinkle", up(from, 1), up(to, 1), 0.6, { color: COL.arcanoClaro, size: 0.15, life: 0.35 });
    p.teleport(to, { keepVelocity: false });
    fx(dim, "fendas:burst", up(to, 1), { color: COL.arcano, count: 20, speed: 3, size: 0.08 });
    fx(dim, "fendas:glow", up(to, 1), { color: [0.55, 0.45, 1, 0.6], size: 2, life: 0.2 });
    flash(dim, up(to, 1), 12, 3);
    sound(dim, "mob.endermen.portal", to, 0.6, 1.3);
    afterSpell(p);
    return true;
  },
});

def({
  id: "meteoro",
  name: "Meteoro",
  desc: "Invoca um meteoro sobre o alvo: 1,5 s de aviso e explosão de 4 blocos que incendeia. Dano 18 × potência.",
  mp: 60,
  cd: 600,
  cast: (p) => {
    anim(p, "cast_raise");
    const dim = p.dimension;
    const c = targetPoint(p, 30);
    const { mult } = overchargeMult(p);
    const dmg = SKILLS.meteoro.base * P() * mult;
    telegraph(dim, c, 4, COL.fogo, 30);
    const start = { x: c.x - 7, y: c.y + 20, z: c.z - 7 };
    const steps = 30;
    for (let k = 0; k <= steps; k++)
      system.runTimeout(() => {
        const f = k / steps;
        const pos = { x: start.x + (c.x - start.x) * f, y: start.y + (c.y + 0.5 - start.y) * f, z: start.z + (c.z - start.z) * f };
        const dv = norm(sub(c, start));
        fx(dim, "fendas:glow", pos, { color: [1, 0.55, 0.15, 0.8], size: 2.2, life: 0.1 });
        fx(dim, "fendas:orb", pos, { color: [1, 0.85, 0.5, 1], size: 1, life: 0.1 });
        fx(dim, "fendas:flame", pos, { color: [1, 0.45, 0.1, 1], size: 0.9, life: 0.5, speed: 0.6, radius: 0.4 });
        fx(dim, "fendas:streak", sub(pos, mul(dv, 1.2)), { color: [1, 0.5, 0.15, 0.8], dir: dv, radius: 3, size: 0.6, life: 0.2 });
        if (k % 2 === 0) fx(dim, "fendas:smoke", pos, { color: [0.2, 0.15, 0.12, 0.7], count: 2, size: 0.7, radius: 0.3 });
        lightAt(dim, pos, 14, 2);
      }, k);
    system.runTimeout(() => {
      fx(dim, "fendas:glow", up(c, 1), { color: [1, 1, 1, 1], size: 5, life: 0.12 });
      fx(dim, "fendas:glow", up(c, 1), { color: [1, 0.5, 0.1, 0.8], size: 9, life: 0.35 });
      fx(dim, "fendas:burst", up(c, 1), { color: COL.fogo, count: 60, speed: 9, size: 0.14 });
      fx(dim, "fendas:ring", up(c, 0.2), { color: COL.fogo, radius: 5, count: 70, size: 0.35 });
      fx(dim, "fendas:embers", up(c, 0.5), { count: 40, radius: 2 });
      for (let j = 0; j < 10; j++) fx(dim, "fendas:flame", { x: c.x + (Math.random() - 0.5) * 6, y: c.y + 0.2, z: c.z + (Math.random() - 0.5) * 6 }, { color: [1, 0.45, 0.1, 1], size: 0.8, life: 0.8, speed: 0.8 });
      fx(dim, "fendas:smoke", up(c, 1), { color: [0.25, 0.2, 0.18, 0.8], count: 20, radius: 2, size: 1.2, speed: 1.5 });
      for (let k = 0; k < 4; k++) system.runTimeout(() => flash(dim, up(c, 1.5), k % 2 ? 8 : 15, 3), k * 3);
      for (const e of enemiesNear(dim, c, 4.5)) {
        const f = 1 - Math.min(0.6, Math.hypot(e.location.x - c.x, e.location.z - c.z) / 8);
        dealDamage(e, dmg * f, p);
        try {
          e.setOnFire(4, true);
          const dd = norm(sub(e.location, c));
          e.applyKnockback({ x: dd.x * 1.4, z: dd.z * 1.4 }, 0.6);
        } catch {}
      }
      sound(dim, "random.explode", c, 1.2, 0.7);
      sound(dim, "mob.blaze.shoot", c, 1, 0.5);
    }, steps);
    sound(dim, "mob.ghast.fireball", p.location, 0.8, 0.6);
    afterSpell(p);
    return true;
  },
});

// ---------------- MILAGRES (selo · FÉ) ----------------
def({
  id: "julgamento",
  name: "Julgamento",
  desc: "Uma coluna de luz desce sobre o alvo após 0,6 s. Dano 11 × potência (+50% contra mortos-vivos).",
  mp: 30,
  cd: 160,
  cast: (p) => {
    anim(p, "cast_raise");
    const dim = p.dimension;
    const t = eyeRay(p, 22);
    const c = t ? { ...t.location } : targetPoint(p, 22);
    const dmg = SKILLS.julgamento.base * P();
    fx(dim, "fendas:circle", up(c, 0.06), { color: COL.sagrado, radius: 3.2, life: 0.9 });
    telegraph(dim, c, 1.5, COL.sagrado, 12);
    system.runTimeout(() => {
      for (let y = 0; y < 14; y += 0.8) {
        fx(dim, "fendas:streak", { x: c.x, y: c.y + y, z: c.z }, { color: [1, 1, 0.9, 1], dir: { x: 0, y: -1, z: 0 }, radius: 1.2, size: 0.35, life: 0.35 });
        fx(dim, "fendas:streak", { x: c.x, y: c.y + y, z: c.z }, { color: [1, 0.85, 0.35, 0.6], dir: { x: 0, y: -1, z: 0 }, radius: 1.4, size: 1.3, life: 0.45 });
      }
      fx(dim, "fendas:column", c, { color: COL.sagrado, radius: 1.2, count: 40, speed: 4 });
      fx(dim, "fendas:glow", up(c, 1), { color: [1, 1, 1, 1], size: 3, life: 0.12 });
      fx(dim, "fendas:ring", up(c, 0.2), { color: COL.sagrado, radius: 2.5, count: 36 });
      fx(dim, "fendas:twinkle", up(c, 1), { color: [1, 0.95, 0.7, 1], size: 0.3, life: 0.6, radius: 1.2 });
      flash(dim, up(c, 1), 15, 6);
      for (const e of enemiesNear(dim, c, 2)) {
        let dm = dmg;
        try {
          if (e.matches({ families: ["undead"] })) dm *= 1.5;
        } catch {}
        dealDamage(e, dm, p);
      }
      sound(dim, "ambient.weather.thunder", c, 0.4, 1.8);
      sound(dim, "random.orb", c, 1, 0.6);
    }, 12);
    return true;
  },
});

def({
  id: "escudo_fe",
  name: "Escudo de Fé",
  desc: "Você e aliados a 8 blocos ganham Absorção II (15 s) e Resistência I (6 s).",
  mp: 35,
  cd: 500,
  cast: (p) => {
    anim(p, "cast_raise");
    const dim = p.dimension;
    for (const a of playersNear(dim, p.location, 8)) {
      a.addEffect("absorption", 300, { amplifier: 1, showParticles: false });
      a.addEffect("resistance", 120, { amplifier: 0, showParticles: false });
      fx(dim, "fendas:column", a.location, { color: COL.sagrado, radius: 0.7, count: 20, speed: 2.5 });
      for (let k = 0; k < 16; k++) {
        const ang = (k / 16) * Math.PI * 2;
        fx(dim, "fendas:twinkle", { x: a.location.x + Math.cos(ang) * 0.9, y: a.location.y + 0.2 + (k % 4) * 0.5, z: a.location.z + Math.sin(ang) * 0.9 }, { color: [1, 0.9, 0.5, 1], size: 0.22, life: 0.8 });
      }
      fx(dim, "fendas:glow", up(a.location, 1), { color: [1, 0.85, 0.4, 0.5], size: 2.4, life: 0.4 });
    }
    fx(dim, "fendas:ring", up(p.location, 0.2), { color: COL.sagrado, radius: 8, count: 60 });
    flash(dim, up(p.location, 1.5), 13, 5);
    sound(dim, "beacon.power", p.location, 1, 1.4);
    return true;
  },
});

// ---------------- ENCANTAMENTOS (cajado ou selo · INT + FÉ) ----------------
def({
  id: "dreno",
  name: "Dreno de Alma",
  desc: "Feixe por 1 s que tira vida do alvo (até 12 blocos) e devolve metade para você. 5 × 2 × potência.",
  mp: 20,
  cd: 100,
  cast: (p) => {
    const t = eyeRay(p, 12);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    anim(p, "cast_forward");
    const dim = p.dimension;
    const dmg = SKILLS.dreno.base * P();
    for (let k = 0; k < 5; k++)
      system.runTimeout(() => {
        if (!p.isValid || !alive(t)) return;
        const from = up(t.location, 1);
        const to = add(p.getHeadLocation(), { x: 0, y: -0.4, z: 0 });
        const seg = sub(to, from);
        const L = Math.hypot(seg.x, seg.y, seg.z) || 1;
        const dv = mul(seg, 1 / L);
        for (let s = 0.5; s < L; s += 0.9) {
          const w = Math.sin(s * 2 + k) * 0.15;
          fx(dim, "fendas:streak", add(add(from, mul(dv, s)), { x: 0, y: w, z: 0 }), { color: [0.9, 0.15, 0.3, 1], dir: dv, radius: 1, size: 0.12, life: 0.22 });
        }
        fx(dim, "fendas:wisp", from, { color: [0.85, 0.2, 0.35, 1], count: 2, size: 0.2, radius: 0.3 });
        fx(dim, "fendas:glow", to, { color: [0.9, 0.2, 0.35, 0.6], size: 0.8, life: 0.15 });
        if (dealDamage(t, dmg, p)) heal(p, dmg * 0.5);
        sound(dim, "mob.vex.hurt", t.location, 0.3, 0.6);
      }, k * 4);
    afterSpell(p);
    return true;
  },
});

def({
  id: "tempestade",
  name: "Tempestade",
  desc: "Por 3 s, 10 raios caem numa área de 4 blocos em volta do alvo. Dano 5 × potência por raio.",
  mp: 55,
  cd: 500,
  cast: (p) => {
    anim(p, "cast_raise");
    const dim = p.dimension;
    const c = targetPoint(p, 26);
    const { mult } = overchargeMult(p);
    const dmg = SKILLS.tempestade.base * P() * mult;
    fx(dim, "fendas:circle", up(c, 0.06), { color: COL.raio, radius: 8, life: 3.2 });
    fx(dim, "fendas:smoke", { ...c, y: c.y + 12 }, { color: [0.2, 0.22, 0.3, 0.8], count: 30, radius: 4, size: 2, speed: 0.4 });
    for (let k = 0; k < 10; k++)
      system.runTimeout(() => {
        const a = Math.random() * Math.PI * 2;
        const r = Math.sqrt(Math.random()) * 4;
        const at = { x: c.x + Math.cos(a) * r, y: c.y, z: c.z + Math.sin(a) * r };
        let prev = { ...at, y: at.y + 13 };
        for (let y = 12; y >= 0; y -= 1.3) {
          const cur = { x: at.x + (Math.random() - 0.5) * 0.8, y: at.y + y, z: at.z + (Math.random() - 0.5) * 0.8 };
          const seg = sub(cur, prev);
          const sl = Math.hypot(seg.x, seg.y, seg.z) || 1;
          fx(dim, "fendas:streak", add(prev, mul(seg, 0.5)), { color: [0.9, 0.97, 1, 1], dir: mul(seg, 1 / sl), radius: sl, size: 0.12, life: 0.2 });
          fx(dim, "fendas:streak", add(prev, mul(seg, 0.5)), { color: [0.45, 0.8, 1, 0.6], dir: mul(seg, 1 / sl), radius: sl, size: 0.45, life: 0.25 });
          prev = cur;
        }
        fx(dim, "fendas:burst", up(at, 0.3), { color: COL.raio, count: 16, speed: 5, size: 0.08 });
        fx(dim, "fendas:ring", up(at, 0.1), { color: COL.raio, radius: 1.5, count: 16 });
        flash(dim, up(at, 1), 15, 3);
        for (const e of enemiesNear(dim, at, 1.6)) dealDamage(e, dmg, p);
        sound(dim, "ambient.weather.lightning.impact", at, 0.4, 1.3);
      }, 6 + k * 6);
    afterSpell(p);
    return true;
  },
});

def({
  id: "explosao_arcana",
  name: "Explosão Arcana",
  desc: "Concentra energia por 0,4 s e explode em volta de você (5 blocos), empurrando. Dano 10 × potência.",
  mp: 40,
  cd: 240,
  cast: (p) => {
    const dim = p.dimension;
    const { mult } = overchargeMult(p);
    const dmg = SKILLS.explosao_arcana.base * P() * mult;
    fx(dim, "fendas:converge", up(p.location, 1), { color: COL.arcano, radius: 4, life: 0.4, count: 90, size: 0.09 });
    fx(dim, "fendas:circle", up(p.location, 0.06), { color: COL.arcano, radius: 6, life: 0.8 });
    system.runTimeout(() => {
      if (!p.isValid) return;
      const c = p.location;
      anim(p, "roar");
      fx(dim, "fendas:glow", up(c, 1), { color: [1, 1, 1, 1], size: 4, life: 0.1 });
      fx(dim, "fendas:glow", up(c, 1), { color: [0.55, 0.45, 1, 0.7], size: 8, life: 0.3 });
      for (const r of [2, 3.5, 5]) system.runTimeout(() => fx(dim, "fendas:ring", up(c, 0.8), { color: r > 3 ? COL.arcanoClaro : COL.arcano, radius: r, count: 50, size: 0.3 }), Math.round(r / 2));
      fx(dim, "fendas:burst", up(c, 1), { color: COL.arcano, count: 50, speed: 8, size: 0.12 });
      fx(dim, "fendas:runes", up(c, 0.2), { color: COL.arcano, radius: 3, count: 14 });
      flash(dim, up(c, 1), 15, 5);
      for (const e of enemiesNear(dim, c, 5)) {
        dealDamage(e, dmg, p);
        const dd = norm(sub(e.location, c));
        try {
          e.applyKnockback({ x: dd.x * 2, z: dd.z * 2 }, 0.55);
        } catch {}
      }
      sound(dim, "random.explode", c, 0.7, 1.5);
      sound(dim, "mob.evocation_illager.cast_spell", c, 1, 0.8);
    }, 8);
    afterSpell(p);
    return true;
  },
});

// ---------------- v0.11 — TOP-12 primeira leva (docs/concept/skills_v2.md §7) ----------------
def({
  id: "fio_execucao",
  name: "Fio da Execução",
  desc: "Finalizador: consome a postura acumulada do alvo (dobra o dano com +50%) e executa quem estiver abaixo de 25% de vida (2,5× em elites/chefes).",
  st: 36,
  cd: 320,
  cast: (p) => {
    const t = eyeRay(p, 3.5);
    if (!t) {
      msg(p, "§7Chegue mais perto do alvo.");
      return false;
    }
    anim(p, "s_fin");
    const dim = p.dimension;
    const base = SKILLS.fio_execucao.base * P();
    const m = getMarks(t);
    const highPosture = m.post >= 50;
    m.post = 0; // consome a postura marcada
    let dmg = highPosture ? base * 2 : base;
    const h = t.getComponent("minecraft:health");
    const frac = h ? h.currentValue / h.effectiveMax : 1;
    const elite = typeof t.getDynamicProperty("fendas:hpmul") === "number";
    let executed = false;
    if (frac <= 0.25) {
      if (elite) dmg = base * 2.5;
      else {
        dmg = (h?.currentValue ?? dmg) + 999;
        executed = true;
      }
    }
    const hit = up(t.location, 1);
    dealDamage(t, dmg, p);
    fx(dim, "fendas:glow", hit, { color: COL.branco, size: 1.2, life: 0.12 });
    fx(dim, "fendas:burst", hit, { color: COL.sangue, count: executed ? 44 : 30, speed: 7 });
    fx(dim, "fendas:ring", hit, { color: COL.sangue, radius: 1.6, count: 30 });
    fx(dim, "fendas:ring", hit, { color: COL.branco, radius: 3.2, count: 36 });
    flash(dim, hit, 15, 4);
    sound(dim, "random.explode", hit, 0.3, 2.0);
    sound(dim, "mob.irongolem.hit", hit, 1, 0.8);
    return true;
  },
});

def({
  id: "fenda_terrestre",
  name: "Fenda Terrestre",
  desc: "Abre 3 fissuras retas (6 blocos) que causam dano e Lentidão II a quem pisar nelas por 1,5 s.",
  st: 40,
  cd: 360,
  cast: (p) => {
    anim(p, "slam");
    const dim = p.dimension;
    const dmg = SKILLS.fenda_terrestre.base * P();
    system.runTimeout(() => {
      if (!p.isValid) return;
      const c = { ...p.location };
      const lt = lockTarget(p);
      const baseDir = lt ? norm(sub(lt.location, c)) : norm({ x: aimDir(p).x, y: 0, z: aimDir(p).z });
      const dirs = [baseDir, rotateY(baseDir, 125), rotateY(baseDir, -125)];
      const lines: Vector3[][] = [];
      for (const d of dirs) {
        const pts: Vector3[] = [];
        for (let s = 0.3; s <= 6; s += 0.3) pts.push(add(c, mul(d, s)));
        lines.push(pts);
        for (const pt of pts) fx(dim, "fendas:crack", pt, { color: COL.cobre, radius: 0.55 });
        fx(dim, "fendas:burst", up(pts[pts.length - 1], 0.1), { color: COL.cobre, count: 16, speed: 4 });
      }
      for (const r of [1.4, 2.6, 4]) fx(dim, "fendas:ring", up(c, 0.15), { color: COL.cobre, radius: r, count: 30 });
      fx(dim, "fendas:shards", up(c, 0.3), { color: [0.5, 0.5, 0.5, 1], count: 24, speed: 5, radius: 0.5 });
      flash(dim, up(c, 1), 13, 4);
      sound(dim, "mace.heavy_smash_ground", c, 1, 0.8);
      sound(dim, "random.explode", c, 0.4, 0.6);
      const hitOnce = new Set<string>();
      const dmgAt = (pts: Vector3[]) => {
        for (const e of enemiesNear(dim, c, 7)) {
          if (hitOnce.has(e.id)) continue;
          for (const pt of pts)
            if (distXZ(e.location, pt) < 0.9) {
              dealDamage(e, dmg, p);
              addPostureExt(e, 10);
              e.addEffect("slowness", 30, { amplifier: 1 });
              hitOnce.add(e.id);
              break;
            }
        }
      };
      for (const pts of lines) dmgAt(pts);
      // fissura continua "queimando" o chão por 1,5 s: reaplica lentidão a quem pisar
      let k = 0;
      const iv = system.runInterval(() => {
        k += 4;
        if (k > 30 || !p.isValid) {
          system.clearRun(iv);
          return;
        }
        for (const pts of lines)
          for (const e of enemiesNear(dim, c, 7))
            for (const pt of pts)
              if (distXZ(e.location, pt) < 0.9) {
                e.addEffect("slowness", 10, { amplifier: 1, showParticles: false });
                fx(dim, "fendas:crack", pt, { color: COL.cobre, radius: 0.4 });
                break;
              }
      }, 4);
    }, 7);
    return true;
  },
});

def({
  id: "lamina_vendaval",
  name: "Lâmina do Vendaval",
  desc: "3 cortes rapidíssimos avançando, ignorando a janela do combo. Cada corte 0,6× dano da arma; o 3º quebra postura.",
  st: 32,
  cd: 280,
  cast: (p) => {
    const dim = p.dimension;
    const dmg = SKILLS.lamina_vendaval.base * P() * 0.6;
    const dir = norm({ x: aimDir(p).x, y: 0, z: aimDir(p).z });
    for (let i = 0; i < 3; i++)
      system.runTimeout(() => {
        if (!p.isValid) return;
        anim(p, i === 0 ? "s_c1" : i === 1 ? "s_c2" : "s_c3");
        try {
          p.applyImpulse({ x: dir.x * 0.3, y: 0, z: dir.z * 0.3 });
        } catch {}
        const c = p.location;
        for (const e of enemiesNear(dim, c, 2.4)) {
          dealDamage(e, dmg, p);
          if (i === 2) addPostureExt(e, 10);
          fx(dim, "fendas:burst", up(e.location, 1), { color: COL.vento, count: 10, speed: 4, size: 0.08 });
        }
        fx(dim, "fendas:streak", up(c, 1), { color: COL.vento, dir, radius: 1.3, size: 0.4, life: 0.3 });
        fx(dim, "fendas:streak", up(c, 1), { color: COL.branco, dir, radius: 1.1, size: 0.15, life: 0.22 });
        fx(dim, "fendas:drift", up(c, 0.8), { color: COL.vento, count: 6, speed: 0.4 });
        sound(dim, "mob.breeze.wind_burst", c, 0.4, 1.4);
        sound(dim, "item.trident.riptide_1", c, 0.6, 1.2);
        if (i === 2) fx(dim, "fendas:ring", up(c, 0.2), { color: COL.vento, radius: 1.6, count: 24 });
      }, i * 4);
    return true;
  },
});

def({
  id: "investida_perfurante",
  name: "Investida Perfurante",
  desc: "Avança 8 blocos perfurando tudo na linha (1,2 de largura). Aplica Sangramento leve.",
  st: 28,
  cd: 240,
  cast: (p) => {
    const dim = p.dimension;
    const d = aimDir(p);
    const flat = norm({ x: d.x, y: 0, z: d.z });
    const dmg = SKILLS.investida_perfurante.base * P();
    anim(p, "dash");
    try {
      p.clearVelocity();
      p.applyImpulse({ x: flat.x * 2.4, y: 0.08, z: flat.z * 2.4 });
    } catch {}
    speedTrail(p, COL.vento, 9, true);
    const head = p.getHeadLocation();
    // [v0.11] a linha de acerto usa a direção achatada (y=0): originar do olho do jogador
    // fazia a diferença normal de altura entre olho e centro do alvo "vazar" pro cálculo de
    // perpendicular (enemiesAlong só zera o eixo do avanço), errando alvos no chão. Origina
    // a partir da altura de centro-de-corpo (mesma referência usada pra medir o alvo).
    const hitOrigin = up(p.location, 0.9);
    for (const e of enemiesAlong(dim, hitOrigin, flat, 8, 0.6)) {
      dealDamage(e, dmg, p);
      fx(dim, "fendas:burst", up(e.location, 1), { color: COL.vento, count: 10, speed: 3, size: 0.08 });
      for (const k of [10, 20, 30]) system.runTimeout(() => alive(e) && dealDamage(e, dmg * 0.15, p), k);
    }
    line(dim, "fendas:streak", add(head, mul(flat, 0.3)), add(head, mul(flat, 8)), 0.5, { color: COL.vento, dir: flat, radius: 1, size: 0.16, life: 0.25 });
    line(dim, "fendas:mote", add(head, mul(flat, 1)), add(head, mul(flat, 8)), 0.4, { color: COL.vento, size: 0.08, life: 0.3, speed: 0 });
    fx(dim, "fendas:burst", add(head, mul(flat, 8)), { color: COL.branco, count: 16, speed: 3 });
    sound(dim, "item.trident.riptide_1", p.location, 1, 1.1);
    return true;
  },
});

def({
  id: "lanca_gancho",
  name: "Lança-Gancho",
  desc: "Arremessa a lança até o alvo (até 10 blocos): puxa inimigos até você, ou puxa você até um ponto sólido mirado.",
  st: 24,
  cd: 280,
  cast: (p) => {
    const dim = p.dimension;
    const t = eyeRay(p, 10);
    const head = p.getHeadLocation();
    anim(p, "sp_c1");
    if (t) {
      line(dim, "fendas:chain", head, up(t.location, 1), 0.5, { color: COL.cobre });
      fx(dim, "fendas:burst", up(t.location, 1), { color: COL.cobre, count: 14, speed: 3 });
      fx(dim, "fendas:glow", up(t.location, 1), { color: COL.branco, size: 0.8, life: 0.15 });
      sound(dim, "item.trident.throw", p.location, 1, 1.2);
      system.runTimeout(() => {
        if (!alive(t) || !p.isValid) return;
        const dir = norm(sub(p.location, t.location));
        try {
          t.applyKnockback({ x: dir.x * 2.2, z: dir.z * 2.2 }, 0.3);
        } catch {}
        dealDamage(t, SKILLS.lanca_gancho.base * P(), p);
        addPostureExt(t, 8);
        sound(dim, "item.trident.return", t.location, 1, 1);
        sound(dim, "random.anvil_land", t.location, 0.3, 1.6);
      }, 4);
      return true;
    }
    const dir = aimDir(p);
    const reach = rayReach(p, head, dir, 10);
    if (reach < 2) {
      msg(p, "§7Nenhum ponto sólido à vista.");
      return false;
    }
    const dest = add(head, mul(dir, reach - 1.2));
    line(dim, "fendas:chain", head, add(head, mul(dir, reach)), 0.5, { color: COL.cobre });
    fx(dim, "fendas:burst", add(head, mul(dir, reach)), { color: COL.cobre, count: 14, speed: 3 });
    sound(dim, "item.trident.throw", p.location, 1, 1.2);
    system.runTimeout(() => {
      if (!p.isValid) return;
      p.teleport(dest, { keepVelocity: false });
      fx(dim, "fendas:glow", up(dest, 1), { color: COL.branco, size: 1.5, life: 0.15 });
      fx(dim, "fendas:burst", up(dest, 1), { color: COL.cobre, count: 18, speed: 3 });
      sound(dim, "item.trident.return", dest, 1, 1);
      sound(dim, "random.anvil_land", dest, 0.4, 1.3);
      speedTrail(p, COL.cobre, 5, true);
    }, 5);
    return true;
  },
});

def({
  id: "flecha_perfurante",
  name: "Flecha Perfurante",
  desc: "Flecha que atravessa todos os inimigos em linha; cada alvo além do 1º recebe +20% de dano.",
  st: 24,
  cd: 200,
  cast: (p) => {
    anim(p, "volley");
    const dim = p.dimension;
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const dmg = SKILLS.flecha_perfurante.base * P();
    let n = 0;
    launch({
      dim,
      pos: add(head, mul(dir, 0.8)),
      vel: mul(dir, 2.6),
      owner: p,
      ttl: 30,
      radius: 0.4,
      particle: "",
      pierce: true,
      trail: (pos) => {
        fx(dim, "fendas:streak", pos, { color: COL.sagrado, dir, radius: 1.6, size: 0.1, life: 0.16 });
        fx(dim, "fendas:streak", pos, { color: COL.branco, dir, radius: 1.2, size: 0.05, life: 0.14 });
      },
      hits: "inimigos",
      onHit: (pos, t) => {
        fx(dim, "fendas:burst", pos, { color: COL.sagrado, count: 10, speed: 3, size: 0.07 });
        if (t) {
          dealDamage(t, dmg * (1 + 0.2 * n), p);
          fx(dim, "fendas:twinkle", up(t.location, 1.2), { color: COL.sagrado, size: 0.25, life: 0.5 });
          n++;
        }
      },
    });
    sound(dim, "random.bow", p.location, 1, 1.6);
    return true;
  },
});

def({
  id: "prisao_gelo",
  name: "Prisão de Gelo",
  desc: "Congela um alvo por 2,5 s (imóvel); em elites/chefes, Lentidão III e +dano recebido em vez de congelar.",
  mp: 30,
  cd: 320,
  cast: (p) => {
    const t = eyeRay(p, 16);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    anim(p, "cast_forward");
    const dim = p.dimension;
    const elite = typeof t.getDynamicProperty("fendas:hpmul") === "number";
    const m = getMarks(t);
    m.markedUntil = now() + 50;
    if (elite) t.addEffect("slowness", 50, { amplifier: 2 });
    else {
      t.addEffect("slowness", 50, { amplifier: 250, showParticles: false });
      t.addEffect("weakness", 50, { amplifier: 250, showParticles: false });
    }
    fx(dim, "fendas:mist", up(t.location, 1), { color: COL.gelo, size: 1.1, speed: 0.1, life: 1.2 });
    for (let k = 0; k < 10; k++) fx(dim, "fendas:shards", up(t.location, 0.4 + (k % 4) * 0.5), { color: COL.gelo, count: 2, speed: 0.05, radius: 0.5 });
    fx(dim, "fendas:glow", up(t.location, 1), { color: [0.7, 0.95, 1, 0.6], size: 1.8, life: 0.4 });
    sound(dim, "random.glass", t.location, 0.7, 0.6);
    afterSpell(p);
    return true;
  },
});

def({
  id: "fogo_juizo",
  name: "Fogo do Juízo",
  desc: "Feixe sustentado por 1,5 s na direção do alvo (cancela se você se mover). Dano por tick.",
  mp: 40,
  cd: 320,
  cast: (p) => {
    anim(p, "channel");
    const dim = p.dimension;
    const dmg = SKILLS.fogo_juizo.base * P();
    const startLoc = { ...p.location };
    sound(dim, "beacon.activate", p.location, 0.6, 1.2);
    let k = 0;
    const iv = system.runInterval(() => {
      k += 2;
      if (k > 30 || !p.isValid || distXZ(p.location, startLoc) > 0.7 || Math.abs(p.location.y - startLoc.y) > 0.7) {
        system.clearRun(iv);
        return;
      }
      const head = p.getHeadLocation();
      const dir = aimDir(p);
      const reach = rayReach(p, head, dir, 10);
      const end = add(head, mul(dir, reach));
      const mid = add(head, mul(dir, reach / 2));
      fx(dim, "fendas:beam", mid, { color: [1, 1, 0.9, 1], dir, radius: reach, size: 0.1, life: 0.14 });
      fx(dim, "fendas:beam", mid, { color: COL.sagrado, dir, radius: reach, size: 0.32, life: 0.16 });
      if (k % 4 === 0) fx(dim, "fendas:embers", add(head, mul(dir, reach * Math.random())), { count: 2, radius: 0.3 });
      lightAt(dim, end, 12, 2);
      if (k % 10 === 0)
        for (const e of enemiesAlong(dim, head, dir, reach, 0.9)) {
          dealDamage(e, dmg, p);
          fx(dim, "fendas:burst", up(e.location, 1), { color: COL.sagrado, count: 14, speed: 3 });
        }
      sound(dim, "ambient.weather.thunder", p.location, 0.15, 1.9);
    }, 2);
    return true;
  },
});

def({
  id: "marca_destino",
  name: "Marca do Destino",
  desc: "Marca um alvo por 10 s: a próxima habilidade que acertá-lo causa +25% de dano e consome a marca.",
  mp: 22,
  cd: 200,
  cast: (p) => {
    const t = eyeRay(p, 16);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    anim(p, "cast_forward");
    const dim = p.dimension;
    fateMarks.set(t.id, now() + 200);
    fx(dim, "fendas:runes", up(t.location, 2.1), { color: COL.arcano, radius: 0.4, count: 6 });
    fx(dim, "fendas:glow", up(t.location, 1.8), { color: COL.sagrado, size: 0.5, life: 0.3 });
    sound(dim, "random.orb", t.location, 0.6, 1.6);
    afterSpell(p);
    return true;
  },
});

def({
  id: "punho_fe",
  name: "Punho da Fé",
  desc: "Soco sagrado corpo a corpo que cura você em 30% do dano causado.",
  mp: 24,
  cd: 240,
  cast: (p) => {
    const t = eyeRay(p, 4.5);
    if (!t) {
      msg(p, "§7Chegue mais perto do alvo.");
      return false;
    }
    anim(p, "palm");
    const dim = p.dimension;
    const dmg = SKILLS.punho_fe.base * P();
    dealDamage(t, dmg, p);
    heal(p, dmg * 0.3);
    const hit = up(t.location, 1);
    fx(dim, "fendas:orb", hit, { color: COL.sagrado, size: 1.3, life: 0.1 });
    fx(dim, "fendas:ring", hit, { color: COL.sagrado, radius: 2, count: 28 });
    line(dim, "fendas:twinkle", hit, up(p.location, 1), 0.5, { color: COL.sagrado, size: 0.18, life: 0.4 });
    sound(dim, "random.orb", hit, 1, 1.1);
    sound(dim, "mob.irongolem.hit", hit, 1, 0.9);
    afterSpell(p);
    return true;
  },
});

def({
  id: "combo_cem_maos",
  name: "Combo das Cem Mãos",
  desc: "6 socos automáticos rápidos (0,15 s cada); o último quebra postura.",
  st: 60,
  cd: 200,
  cast: (p) => {
    const t = eyeRay(p, 3.5);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    const dim = p.dimension;
    const dmg = SKILLS.combo_cem_maos.base * P();
    for (let i = 0; i < 6; i++)
      system.runTimeout(() => {
        if (!p.isValid) return;
        anim(p, i % 2 === 0 ? "f_c1" : "f_c2");
        if (alive(t) && distXZ(p.location, t.location) < 4) {
          dealDamage(t, dmg, p);
          if (i === 5) addPostureExt(t, 16);
          fx(dim, "fendas:streak", up(t.location, 1), { color: COL.branco, dir: norm(sub(t.location, p.location)), radius: 0.8, size: 0.12, life: 0.14 });
          sound(dim, "mob.irongolem.hit", t.location, 0.8, i % 2 === 0 ? 1 : 1.3);
        }
        if (i === 5) fx(dim, "fendas:burst", up(p.location, 1.1), { color: COL.branco, count: 26, speed: 5 });
      }, i * 3);
    return true;
  },
});

// ---------------- v0.11 — racial extra do Feérico (skills_v2.md §5) ----------------
def({
  id: "laco_espinhos",
  name: "Laço de Espinhos",
  desc: "Prende um inimigo com espinhos vivos por 3 s (root + 2 de dano/s).",
  mp: 20,
  cd: 400,
  racial: true,
  cast: (p) => {
    const t = eyeRay(p, 10);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    anim(p, "cast_forward");
    const dim = p.dimension;
    // [v0.11] usa fendas:shards (provisório) no lugar da fendas:thorn do doc — a 2ª leva
    // de partículas (thorn/web) fica pra depois, igual o próprio doc sugere cortar escopo.
    for (let k = 0; k < 8; k++) {
      const a = (k / 8) * Math.PI * 2;
      fx(dim, "fendas:shards", { x: t.location.x + Math.cos(a) * 0.6, y: t.location.y + 0.1, z: t.location.z + Math.sin(a) * 0.6 }, { color: [0.55, 0.85, 0.35, 1], count: 2, speed: 1.2, radius: 0.2 });
    }
    fx(dim, "fendas:petals", up(t.location, 1), { color: COL.feerico, count: 10, speed: 1, radius: 0.5 });
    sound(dim, "block.azalea_leaves.place", t.location, 1, 1.3);
    let k = 0;
    const iv = system.runInterval(() => {
      k += 20;
      if (k > 60 || !alive(t)) {
        system.clearRun(iv);
        return;
      }
      t.addEffect("slowness", 25, { amplifier: 250, showParticles: false });
      dealDamage(t, 2, p);
      fx(dim, "fendas:shards", up(t.location, 0.3), { color: [0.55, 0.85, 0.35, 1], count: 2, speed: 0.6, radius: 0.3 });
    }, 20);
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
// v0.10.1: cada coisa na mão tem o seu conjunto — cajado: feitiços (+encantamentos), selo: milagres (+encantamentos),
// arma: técnicas daquela arma (Cinza de Guerra primeiro), Emblema: só a habilidade da raça (+ técnicas de punho).
export type HandSet = "emblema" | "cajado" | "selo" | "arma";
const NATIVE_USE = new Set(["bow", "spear", "trident"]);
export function handSet(p: Player): { set: HandSet; kind: string } | undefined {
  const it = mainhand(p);
  const id = it?.typeId ?? "";
  if (id === "fendas:emblema") return { set: "emblema", kind: "fists" };
  const c = CATALYSTS[id];
  if (c) return { set: c.kind as HandSet, kind: c.kind };
  const k = weaponKind(it);
  if (k && k !== "fists") return { set: "arma", kind: k };
  // mão principal vazia + catalisador na secundária: vale o catalisador (o clique usa a mão secundária)
  if (!it) {
    try {
      const off = CATALYSTS[p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand)?.typeId ?? ""];
      if (off) return { set: off.kind as HandSet, kind: off.kind };
    } catch {}
  }
  return undefined;
}
/** armas cujo clique direito já faz algo (arco, lança, tridente): a técnica sai com agachar + usar */
export const nativeUse = (p: Player, kind: string) => NATIVE_USE.has(kind) && !mainhand(p)?.typeId.startsWith("fendas:");
export function abilitiesFor(p: Player, hs = handSet(p)): Ability[] {
  if (!hs) return [];
  const d = getData(p);
  migrate(p);
  const out: Ability[] = [];
  const push = (id: string) => {
    const ab = A.get(id);
    if (ab && !out.includes(ab)) out.push(ab);
  };
  if (hs.set === "arma") {
    try {
      const propria = propriaDe(mainhand(p)?.typeId);
      if (propria) push(propria);
      const art = weaponArt(mainhand(p));
      if (art) push(art);
    } catch {}
  }
  // [v0.11] Emblema lista a(s) racial(is) primeiro, técnicas de punho depois (doc: "a
  // habilidade da raça (+ técnicas de punho)" — a raça é a identidade principal do set).
  if (hs.set === "emblema") {
    const race = RACE_BY_ID.get(d.race);
    if (race) {
      push(race.ability);
      if (race.ability2) push(race.ability2);
    }
  }
  for (const id of d.equip ?? []) {
    const m = SKILLS[id];
    if (!m) continue;
    if (hs.set === "cajado" && (m.school === "feitico" || m.school === "encantamento")) push(id);
    else if (hs.set === "selo" && (m.school === "milagre" || m.school === "encantamento")) push(id);
    else if (hs.set === "arma" && m.school === "tecnica" && m.weapon !== "fists" && weaponOk(m.weapon, hs.kind)) push(id);
    else if (hs.set === "emblema" && m.school === "tecnica" && m.weapon === "fists") push(id);
  }
  // v0.10.3: arma na principal + catalisador na secundária (estilo Elden Ring): as magias dele entram na lista da arma
  if (hs.set === "arma") {
    try {
      const off = CATALYSTS[p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand)?.typeId ?? ""];
      if (off)
        for (const id of d.equip ?? []) {
          const m = SKILLS[id];
          if (m && (m.school === "encantamento" || (off.kind === "cajado" ? m.school === "feitico" : m.school === "milagre"))) push(id);
        }
    } catch {}
  }
  return out;
}
/** habilidade selecionada no conjunto da mão atual */
export function selectedFor(p: Player, hs = handSet(p)): Ability | undefined {
  const list = abilitiesFor(p, hs);
  if (!list.length || !hs) return undefined;
  const d = getData(p);
  const want = d.abilSel?.[hs.set];
  return list.find((a) => a.id === want) ?? list[0];
}
const SET_EMPTY: Record<HandSet, string> = {
  cajado: "§7Nenhum §9feitiço§7 ativo. Equipe no §fDiário → Habilidades e Memória§7.",
  selo: "§7Nenhum §6milagre§7 ativo. Equipe no §fDiário → Habilidades e Memória§7.",
  arma: "§7Nenhuma §ftécnica§7 ativa para esta arma.",
  emblema: "§7Escolha seu povo primeiro.",
};
export function cycleAbility(p: Player) {
  const hs = handSet(p);
  if (!hs) return;
  const list = abilitiesFor(p, hs);
  if (!list.length) {
    p.onScreenDisplay.setActionBar(SET_EMPTY[hs.set]);
    return;
  }
  const d = getData(p);
  const cur = selectedFor(p, hs)!;
  const a = list[(list.indexOf(cur) + 1) % list.length];
  d.abilSel = { ...(d.abilSel ?? {}), [hs.set]: a.id };
  markDirty(p);
  try {
    p.onScreenDisplay.setActionBar(list.length > 1 ? `§eHabilidade: §f${a.name} §8(${list.indexOf(a) + 1}/${list.length})` : `§eHabilidade: §f${a.name} §7(só uma neste item)`);
  } catch {}
  fx(p.dimension, "fendas:mote", up(p.location, 1.2), { color: a.racial ? COL.sagrado : COL.arcanoClaro, count: 6, speed: 0.6 });
}
/** compat: lista de tudo (menus antigos) */
export function unlockedAbilities(p: Player): Ability[] {
  const hs = handSet(p);
  return hs ? abilitiesFor(p, hs) : [];
}

let curPower = 1;
/** potência da habilidade em curso (escalonamento) */
const P = () => curPower;
export const potencia = P;
const CHANNEL = 9; // ticks de ritual antes da magia sair
const channeling = new Set<string>();
const RITUAL_COL: Record<string, RGBA> = {
  orbe: COL.arcano,
  luz: COL.sagrado,
  bosque: COL.natureza,
  maldicao: COL.maldicao,
  lanca_raios: COL.raio,
  encanto_feerico: COL.feerico,
  lanca_gelo: COL.gelo,
  teleporte: COL.arcano,
  meteoro: COL.fogo,
  julgamento: COL.sagrado,
  escudo_fe: COL.sagrado,
  dreno: COL.sangue,
  tempestade: COL.raio,
  explosao_arcana: COL.arcano,
  prisao_gelo: COL.gelo,
  fogo_juizo: COL.sagrado,
  marca_destino: COL.arcano,
  punho_fe: COL.sagrado,
  laco_espinhos: COL.feerico,
};
function handPoint(p: Player) {
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  const l = p.location;
  return { x: l.x + right.x * 0.25 + fwd.x * 0.55, y: l.y + 1.25, z: l.z + right.z * 0.25 + fwd.z * 0.55 };
}
function ritualStart(p: Player, col: RGBA) {
  const dim = p.dimension;
  anim(p, "channel");
  fx(dim, "fendas:circle", up(p.location, 0.06), { color: col, radius: 3.2, life: 1.1 });
  fx(dim, "fendas:runes", up(p.location, 0.1), { color: col, radius: 1.3, count: 10 });
  fx(dim, "fendas:spiral", p.location, { color: col, radius: 0.9, count: 24, speed: 2.4 });
  const h = handPoint(p);
  fx(dim, "fendas:converge", h, { color: col, radius: 1.7, life: CHANNEL / 20, count: 70 });
  for (let k = 0; k < CHANNEL; k += 2)
    system.runTimeout(() => {
      if (!p.isValid) return;
      const hp = handPoint(p);
      fx(p.dimension, "fendas:glow", hp, { color: [col[0], col[1], col[2], 0.7], size: 0.4 + k * 0.09, life: 0.12 });
      fx(p.dimension, "fendas:glow", hp, { color: [1, 1, 1, 0.8], size: 0.15 + k * 0.03, life: 0.1 });
      lightNear(p.dimension, hp, 6 + k, 3);
    }, k);
  sound(dim, "mob.evocation_illager.prepare_attack", p.location, 0.5, 1.5);
}
function ritualRelease(p: Player, col: RGBA) {
  const dim = p.dimension;
  const dir = aimDir(p);
  const at = add(p.getHeadLocation(), add(mul(dir, 1.1), { x: 0, y: -0.25, z: 0 }));
  fx(dim, "fendas:sigil", at, { color: col, dir, radius: 1.5, life: 0.5 });
  fx(dim, "fendas:glow", at, { color: [1, 1, 1, 0.9], size: 1.2, life: 0.08 });
  fx(dim, "fendas:glow", at, { color: [col[0], col[1], col[2], 0.7], size: 2, life: 0.2 });
  fx(dim, "fendas:burst", at, { color: col, count: 16, speed: 4, size: 0.08 });
  flash(dim, at, 15, 4);
}

export function castSelected(p: Player) {
  const hs = handSet(p);
  if (!hs) return;
  const a = selectedFor(p, hs);
  if (!a) {
    p.onScreenDisplay.setActionBar(SET_EMPTY[hs.set]);
    return;
  }
  const d = getData(p);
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
  // v0.8: requisitos de atributo + catalisador; potência = escalonamento do catalisador (magias) ou da arma (técnicas)
  let power = 1;
  let costMult = 1;
  if (!a.racial) {
    const u = canUse(p, a.id);
    if (u.why) {
      p.onScreenDisplay.setActionBar(u.why);
      return;
    }
    const meta = SKILLS[a.id];
    if (PROPRIAS[a.id] || meta?.school === "tecnica") power = weaponMult(p);
    else if (meta) {
      power = u.power;
      costMult = catalystFor(p, meta.school)?.cat.costMult ?? 1;
    }
  }
  curPower = power;
  let mpCost = (a.mp ?? 0) * costMult;
  if (mpCost && r.mp < mpCost && d.cls !== "bruxo") {
    p.onScreenDisplay.setActionBar("§bMana insuficiente");
    return;
  }
  if (a.st && r.st < a.st) {
    p.onScreenDisplay.setActionBar("§eStamina insuficiente");
    return;
  }
  // v0.6: magias (custam mana) têm um ritual curto antes de sair: canaliza, junta energia e solta pelo selo
  if ((a.mp ?? 0) > 0 && !channeling.has(p.id)) {
    channeling.add(p.id);
    r.cd.set(a.id, t + CHANNEL + 2);
    const col = RITUAL_COL[a.id] ?? COL.arcano;
    ritualStart(p, col);
    system.runTimeout(() => {
      channeling.delete(p.id);
      if (!p.isValid) return;
      r.cd.delete(a.id);
      if (mpCost && r.mp < mpCost && d.cls !== "bruxo") {
        p.onScreenDisplay.setActionBar("§bMana insuficiente");
        return;
      }
      ritualRelease(p, col);
      curPower = power;
      let ok2 = false;
      try {
        ok2 = a.cast(p);
      } catch (e) {
        console.warn("[Fendas] erro na habilidade", a.id, String(e));
      }
      if (!ok2) return;
      if (mpCost) spendMp(p, mpCost);
      if (a.st) spendSt(p, a.st);
      r.cd.set(a.id, now() + a.cd);
      r.lastCombat = now();
    }, CHANNEL);
    return;
  }
  if (channeling.has(p.id)) return;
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
  // v0.11: Marca do Destino — a próxima habilidade que acertar o alvo marcado ganha +25% e consome a marca
  hurtHooks.push((ev) => {
    const id = ev.hurtEntity.id;
    const until = fateMarks.get(id);
    if (until === undefined) return;
    if (now() < until) ev.damage *= 1.25;
    fateMarks.delete(id);
  });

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
