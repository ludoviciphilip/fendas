import {
  EntityDamageCause,
  EntityHurtBeforeEvent,
  EquipmentSlot,
  InputButton,
  ButtonState,
  Player,
  Entity,
  system,
  world,
} from "@minecraft/server";
import { getData } from "../core/data";
import {
  COL,
  alive,
  anim,
  basisFromYaw,
  fx,
  bar,
  dot,
  inFendas,
  norm,
  now,
  particle,
  sound,
  sub,
} from "../core/util";
import {
  applyVigor,
  exhausted,
  getRT,
  maxMp,
  maxSt,
  mpRegenPerSec,
  spendSt,
  stRegenPerSec,
  total,
  xpToNext,
} from "./state";
import { CLASS_BY_ID } from "../classes/defs";
import { unlockedAbilities } from "../classes/abilities";

// ---------------- configuração ⚖ ----------------
export const COST = { light: 12, heavy: 28, dodge: 25 };
const HEAVY_MULT = 1.6;
const WEAK_MULT = 0.3;
const IFRAMES = 8;
const REGEN_DELAY = 16; // ticks sem gastar antes de regenerar stamina
/** sinal do eixo X do vetor de movimento (true = x positivo é "esquerda"). Ajustar no teste com cliente. */
export const STRAFE_X_IS_LEFT = true;

const DODGEABLE = new Set<string>([
  EntityDamageCause.entityAttack,
  EntityDamageCause.projectile,
  EntityDamageCause.entityExplosion,
  EntityDamageCause.blockExplosion,
  EntityDamageCause.magic,
  EntityDamageCause.sonicBoom,
  EntityDamageCause.ramAttack,
  EntityDamageCause.maceSmash,
  EntityDamageCause.lightning,
  EntityDamageCause.fireworks,
]);

// --------------- marcas / postura (estado de inimigos) ---------------
interface Marks {
  cursedUntil: number;
  cursedBy?: string;
  markedUntil: number;
  post: number;
  postT: number;
  stunUntil: number;
}
const marks = new Map<string, Marks>();
export function getMarks(e: Entity): Marks {
  let m = marks.get(e.id);
  if (!m) {
    m = { cursedUntil: 0, markedUntil: 0, post: 0, postT: now(), stunUntil: 0 };
    marks.set(e.id, m);
  }
  return m;
}
export function forgetMarks(id: string) {
  marks.delete(id);
}

function postureMax(e: Entity) {
  const v = e.getDynamicProperty("fendas:postmax");
  return typeof v === "number" ? v : 100;
}

function addPosture(e: Entity, amount: number) {
  const m = getMarks(e);
  const t = now();
  m.post = Math.max(0, m.post - ((t - m.postT) / 20) * 10);
  m.postT = t;
  if (t < m.stunUntil) return;
  m.post += amount;
  if (m.post >= postureMax(e)) {
    m.post = 0;
    m.stunUntil = t + 40;
    system.run(() => {
      if (!alive(e)) return;
      try {
        e.addEffect("slowness", 40, { amplifier: 6, showParticles: false });
        e.addEffect("weakness", 40, { amplifier: 2, showParticles: false });
        const c = { ...e.location, y: e.location.y + 1.2 };
        fx(e.dimension, "fendas:shards", c, { color: COL.sagrado, count: 24, speed: 5, radius: 0.4 });
        fx(e.dimension, "fendas:ring", c, { color: COL.branco, radius: 2.5, count: 32 });
        fx(e.dimension, "fendas:orb", c, { color: COL.sagrado, size: 1.5, life: 0.12 });
        particle(e.dimension, "minecraft:critical_hit_emitter", c);
        sound(e.dimension, "random.anvil_land", e.location, 0.5, 1.6);
      } catch {}
    });
  }
}

export function addPostureExt(e: Entity, amount: number) {
  addPosture(e, amount);
}

// --------------- ganchos para outros módulos ---------------
/** chamados dentro do beforeEvent de dano (só ler/alterar o evento, nada de mexer no mundo) */
export const hurtHooks: ((ev: EntityHurtBeforeEvent) => void)[] = [];
/** "queda" nas Fendas: dano letal é cancelado e o jogador é resgatado */
export let fallHandler: (p: Player, killer?: Entity) => void = () => {};
export function setFallHandler(f: (p: Player, killer?: Entity) => void) {
  fallHandler = f;
}
const falling = new Set<string>();

// --------------- helpers ---------------
function attackerPlayer(ev: EntityHurtBeforeEvent): Player | undefined {
  const d = ev.damageSource.damagingEntity;
  if (d && d.typeId === "minecraft:player") return d as Player;
  return undefined;
}

function isBehind(attacker: Entity, target: Entity) {
  try {
    const tv = target.getViewDirection();
    const toA = norm(sub(attacker.location, target.location));
    return dot({ x: tv.x, y: 0, z: tv.z }, { x: toA.x, y: 0, z: toA.z }) < -0.5;
  } catch {
    return false;
  }
}

function paladinNear(p: Player) {
  try {
    for (const o of p.dimension.getPlayers({ location: p.location, maxDistance: 6 }))
      if (getData(o).cls === "paladino") return true;
  } catch {}
  return false;
}

function lore(item: { getLore(): string[] } | undefined): string {
  try {
    return item ? item.getLore().join("|") : "";
  } catch {
    return "";
  }
}

// --------------- dano ---------------
function onHurtBefore(ev: EntityHurtBeforeEvent) {
  const target = ev.hurtEntity;
  const cause = ev.damageSource.cause;
  const t = now();

  // jogador recebendo dano
  if (target.typeId === "minecraft:player") {
    const p = target as Player;
    const r = getRT(p);
    if (t < r.dodgeUntil && DODGEABLE.has(cause)) {
      ev.cancel = true;
      system.run(() => {
        // esquiva perfeita: lampejo prateado
        fx(p.dimension, "fendas:burst", { ...p.location, y: p.location.y + 1 }, { color: COL.branco, count: 14, speed: 3, size: 0.1 });
        fx(p.dimension, "fendas:ring", { ...p.location, y: p.location.y + 0.2 }, { color: COL.vento, radius: 1.5, count: 20 });
        sound(p.dimension, "random.orb", p.location, 0.5, 2);
      });
      return;
    }
    const d = getData(p);
    let red = Math.min(0.25, 0.01 * (total(d, "vig") - 1));
    if (d.cls === "guerreiro") red += 0.1;
    if (paladinNear(p)) red += 0.08;
    let dmg = ev.damage * (1 - Math.min(0.5, red));
    const src = ev.damageSource.damagingEntity;
    if (src) {
      const dm = src.getDynamicProperty("fendas:dmgmul");
      if (typeof dm === "number") dmg *= dm;
    }
    ev.damage = dmg;
    if (src || cause === EntityDamageCause.projectile) r.lastCombat = t;
  }

  // jogador causando dano
  const ap = attackerPlayer(ev);
  if (ap && target.typeId !== "minecraft:player") {
    const d = getData(ap);
    const r = getRT(ap);
    r.lastCombat = t;
    let mult = 1;
    if (cause === EntityDamageCause.entityAttack) {
      const mainhand = ap.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
      let base = ev.damage;
      if (d.cls === "monge" && !mainhand) base = Math.max(base, 6) * (1 + 0.02 * (total(d, "des") - 1));
      ev.damage = base;
      mult *= 1 + 0.03 * (total(d, "for") - 1) + 0.02 * (total(d, "des") - 1);
      const heavy = t < r.heavyUntil;
      if (heavy) mult *= HEAVY_MULT;
      if (t < r.weakUntil || exhausted(ap)) mult *= WEAK_MULT;
      if (isBehind(ap, target)) {
        mult *= d.cls === "assassino" ? 2.2 : 1.5;
        system.run(() => {
          const c = { ...target.location, y: target.location.y + 1.2 };
          particle(target.dimension, "minecraft:critical_hit_emitter", c);
          fx(target.dimension, "fendas:burst", c, { color: COL.sangue, count: 16, speed: 4, size: 0.1 });
        });
      }
      if (d.cls === "paladino") {
        try {
          if (target.matches({ families: ["undead"] })) mult *= 1.5;
        } catch {}
      }
      addPosture(target, heavy ? 35 + 2 * total(d, "for") : 8);
      const L = lore(mainhand);
      if (heavy && L.includes("fendas:lamina") && Math.random() < 0.3) {
        system.run(() => {
          try {
            target.dimension.spawnEntity("minecraft:lightning_bolt", target.location);
          } catch {}
        });
      }
      if (heavy) {
        system.run(() => {
          if (!alive(target) || !alive(ap)) return;
          const dir = norm(sub(target.location, ap.location));
          try {
            target.applyKnockback({ x: dir.x * 0.9, z: dir.z * 0.9 }, 0.25);
          } catch {}
          sound(target.dimension, "random.anvil_land", target.location, 0.25, 1.8);
          fx(target.dimension, "fendas:burst", { ...target.location, y: target.location.y + 1 }, { color: COL.branco, count: 12, speed: 4, size: 0.09 });
          // brasas de Aspecto Flamejante
          try {
            const ench = mainhand?.getComponent("minecraft:enchantable");
            if (ench?.hasEnchantment("fire_aspect"))
              fx(target.dimension, "fendas:embers", { ...target.location, y: target.location.y + 1 }, { count: 18, radius: 0.5 });
          } catch {}
        });
      }
    } else if (cause === EntityDamageCause.projectile) {
      mult *= 1 + 0.04 * (total(d, "des") - 1);
      if (d.cls === "arqueiro") {
        try {
          const dx = ap.location.x - target.location.x;
          const dz = ap.location.z - target.location.z;
          if (Math.hypot(dx, dz) >= 20) mult *= 1.25;
        } catch {}
      }
    }
    const m = getMarks(target);
    if (t < m.cursedUntil) mult *= 1.15;
    if (t < m.markedUntil) mult *= 1.15;
    if (t < m.stunUntil) mult *= 1.3;
    ev.damage *= mult;
  } else if (target.typeId !== "minecraft:player") {
    // dano de outras fontes em inimigos marcados
    const m = marks.get(target.id);
    if (m && t < m.cursedUntil) ev.damage *= 1.15;
  }

  // vida extra de mobs escalados
  if (target.typeId !== "minecraft:player") {
    const hm = target.getDynamicProperty("fendas:hpmul");
    // /kill, void e dano "override" ignoram a vida extra
    if (typeof hm === "number" && hm > 0 && cause !== EntityDamageCause.override && cause !== EntityDamageCause.void && cause !== EntityDamageCause.selfDestruct) ev.damage /= hm;
  }

  for (const h of hurtHooks) {
    try {
      h(ev);
    } catch {}
    if (ev.cancel) return;
  }

  // queda nas Fendas (dano letal → resgate)
  if (target.typeId === "minecraft:player" && inFendas(target)) {
    const hp = target.getComponent("minecraft:health");
    if (hp && ev.damage >= hp.currentValue) {
      ev.cancel = true;
      const p = target as Player;
      if (!falling.has(p.id)) {
        falling.add(p.id);
        const killer = ev.damageSource.damagingEntity;
        system.run(() => {
          falling.delete(p.id);
          if (alive(p)) fallHandler(p, killer);
        });
      }
    }
  }
}

// --------------- esquiva ---------------
export function tryDodge(p: Player) {
  const d = getData(p);
  const r = getRT(p);
  const t = now();
  if (t < r.dodgeUntil + 4) return;
  if (exhausted(p)) {
    p.onScreenDisplay.setActionBar("§cSem fôlego!");
    return;
  }
  let cost = Math.max(15, COST.dodge * (1 - 0.02 * (total(d, "des") - 1)));
  if (d.cls === "arqueiro") cost *= 0.8;
  const free = d.cls === "monge" && t >= r.freeDodgeAt;
  if (free) r.freeDodgeAt = t + 80;
  else if (!spendSt(p, cost)) return;

  const mv = p.inputInfo.getMovementVector();
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  const sx = STRAFE_X_IS_LEFT ? -mv.x : mv.x;
  let dx = fwd.x * mv.y + right.x * sx;
  let dz = fwd.z * mv.y + right.z * sx;
  const l = Math.hypot(dx, dz);
  if (l < 0.1) {
    dx = -fwd.x;
    dz = -fwd.z; // parado = passo para trás
  } else {
    dx /= l;
    dz /= l;
  }
  try {
    p.applyKnockback({ x: dx * 1.15, z: dz * 1.15 }, 0.18);
  } catch {}
  r.dodgeUntil = t + (d.cls === "assassino" ? Math.round(IFRAMES * 1.5) : IFRAMES);
  anim(p, "dodge");
  fx(p.dimension, "fendas:smoke", { ...p.location, y: p.location.y + 0.4 }, { color: [0.85, 0.88, 0.95, 0.6], count: 6, radius: 0.3, size: 0.35, speed: 0.4 });
  fx(p.dimension, "fendas:mote", { ...p.location, y: p.location.y + 1 }, { color: COL.vento, count: 6, speed: 0.8, size: 0.08 });
  sound(p.dimension, "mob.phantom.swoop", p.location, 0.5, 1.6);
}

// --------------- HUD ---------------
function hud(p: Player) {
  const d = getData(p);
  if (!d.hud) return;
  const r = getRT(p);
  const t = now();
  const hp = p.getComponent("minecraft:health");
  const hpTxt = hp ? `§c${Math.ceil(hp.currentValue)}/${Math.round(hp.effectiveMax)}` : "";
  const st = bar(r.st, maxSt(d), 14, exhausted(p) ? "§4" : "§e");
  const mp = bar(r.mp, maxMp(d), 10, "§b");
  const pct = Math.floor((d.xp / xpToNext(d.lvl)) * 100);
  const cls = CLASS_BY_ID.get(d.cls);
  let extra = "";
  if (d.cls === "feiticeiro" && r.overcharge > 0) extra += ` §d✦${r.overcharge}`;
  if (t < r.beastUntil) extra += " §2[Fera]";
  // habilidade selecionada (classe ou racial) + recarga
  const list = unlockedAbilities(p);
  if (list.length) {
    const a = list[Math.min(d.abil, list.length - 1)];
    const ready = r.cd.get(a.id) ?? 0;
    const mark = a.racial ? "★" : "›";
    extra += t < ready ? ` §7${mark}§c${Math.ceil((ready - t) / 20)}s` : ` §7${mark}§a●`;
  }
  const tag = cls ? `${cls.color}${cls.name.slice(0, 3).toUpperCase()}` : "§7---";
  p.onScreenDisplay.setActionBar(`${hpTxt}  §lST§r ${st}  §lMP§r ${mp}${extra}  ${tag} §7Nv${d.lvl} ${pct}%`);
}

// --------------- laço ---------------
export function startCombat() {
  world.beforeEvents.entityHurt.subscribe(onHurtBefore);

  world.afterEvents.entityDie.subscribe((ev) => {
    const id = ev.deadEntity.id;
    system.runTimeout(() => forgetMarks(id), 5);
  });

  world.afterEvents.playerSwingStart.subscribe((ev) => {
    if (ev.swingSource !== "Attack") return;
    const p = ev.player;
    const d = getData(p);
    const r = getRT(p);
    const heavy = p.isSneaking;
    let cost = heavy ? COST.heavy : COST.light;
    if (heavy && d.cls === "guerreiro") cost *= 0.8;
    if (!heavy && now() < r.beastUntil) cost *= 0.5;
    if (heavy) {
      r.heavyUntil = now() + 8;
      system.run(() => anim(p, "heavy"));
    } else r.heavyUntil = 0;
    if (exhausted(p) || !spendSt(p, cost)) r.weakUntil = now() + 8;
  });

  world.afterEvents.playerButtonInput.subscribe((ev) => {
    const p = ev.player;
    if (ev.newButtonState !== ButtonState.Pressed) return;
    const d = getData(p);
    if (ev.button === InputButton.Jump && d.dodge === "sj" && p.isSneaking) tryDodge(p);
    if (ev.button === InputButton.Sneak && d.dodge === "dd") {
      const r = getRT(p);
      if (now() - r.lastSneak <= 7) {
        r.lastSneak = -100;
        tryDodge(p);
      } else r.lastSneak = now();
    }
  });

  // regen + HUD (a cada 2 ticks)
  let k = 0;
  system.runInterval(() => {
    const t = now();
    k++;
    for (const p of world.getAllPlayers()) {
      try {
        const d = getData(p);
        const r = getRT(p);
        const ms = maxSt(d);
        const mm = maxMp(d);
        if (t - r.lastSpend >= REGEN_DELAY && !exhausted(p)) {
          let rate = stRegenPerSec(d) / 10;
          if (p.hasTag("fendas_sem_folego")) rate *= 0.7;
          r.st = Math.min(ms, r.st + rate);
        }
        r.mp = Math.min(mm, r.mp + mpRegenPerSec(d, t - r.lastCombat < 120) / 10);
        if (r.st > ms) r.st = ms;
        if (d.cls === "feiticeiro" && r.overcharge > 0 && t >= r.overchargeDecay) {
          r.overcharge--;
          r.overchargeDecay = t + 80;
        }
        if (k % 2 === 0) hud(p);
        if (k % 50 === 0) applyVigor(p);
        if (d.cls === "druida" && k % 20 === 0) {
          const b = p.dimension.getBlock({ x: p.location.x, y: p.location.y - 1, z: p.location.z });
          if (b && (b.typeId.includes("grass") || b.typeId.includes("leaves") || b.typeId.includes("moss"))) {
            const h = p.getComponent("minecraft:health");
            if (h && h.currentValue < h.effectiveMax) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 1));
          }
        }
      } catch {}
    }
  }, 2);
}
