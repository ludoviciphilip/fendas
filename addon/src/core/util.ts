import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";

export const DIM_ARQ = "fendas:arquipelago";
export const DIM_EXP = "fendas:expedicoes";
export const NS = "fendas";

export const now = () => system.currentTick;

export function log(...a: unknown[]) {
  console.warn("[Fendas] " + a.map((x) => (typeof x === "string" ? x : JSON.stringify(x))).join(" "));
}

// ---------- vetores ----------
export const v3 = (x: number, y: number, z: number): Vector3 => ({ x, y, z });
export const add = (a: Vector3, b: Vector3): Vector3 => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
export const sub = (a: Vector3, b: Vector3): Vector3 => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
export const mul = (a: Vector3, s: number): Vector3 => ({ x: a.x * s, y: a.y * s, z: a.z * s });
export const len = (a: Vector3) => Math.hypot(a.x, a.y, a.z);
export const dist = (a: Vector3, b: Vector3) => len(sub(a, b));
export const distXZ = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.z - b.z);
export const norm = (a: Vector3): Vector3 => {
  const l = len(a) || 1;
  return mul(a, 1 / l);
};
export const dot = (a: Vector3, b: Vector3) => a.x * b.x + a.y * b.y + a.z * b.z;
export const floorV = (a: Vector3): Vector3 => ({ x: Math.floor(a.x), y: Math.floor(a.y), z: Math.floor(a.z) });

/** frente/direita no plano XZ a partir do yaw (graus). Minecraft: yaw 0 = +Z. */
export function basisFromYaw(yawDeg: number) {
  const r = (yawDeg * Math.PI) / 180;
  const fwd = { x: -Math.sin(r), y: 0, z: Math.cos(r) };
  const right = { x: -Math.cos(r), y: 0, z: -Math.sin(r) };
  return { fwd, right };
}

// ---------- RNG determinístico ----------
export function hashStr(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}
export function rng(seed: number) {
  let a = seed >>> 0;
  const next = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return {
    next,
    int: (lo: number, hi: number) => lo + Math.floor(next() * (hi - lo + 1)),
    pick: <T>(arr: readonly T[]): T => arr[Math.floor(next() * arr.length)],
    chance: (p: number) => next() < p,
    weighted: <T>(items: readonly [T, number][]): T => {
      const tot = items.reduce((s, i) => s + i[1], 0);
      let r = next() * tot;
      for (const [it, w] of items) {
        r -= w;
        if (r <= 0) return it;
      }
      return items[items.length - 1][0];
    },
  };
}
export const rand = rng((Date.now() ^ 0x9e3779b9) >>> 0);

// ---------- texto ----------
export function bar(value: number, max: number, segs: number, full: string, empty = "§8") {
  const n = Math.max(0, Math.min(segs, Math.round((value / Math.max(1, max)) * segs)));
  return full + "|".repeat(n) + empty + "|".repeat(segs - n);
}

// ---------- seguro ----------
const badParticles = new Set<string>();
export function particle(dim: Dimension, id: string, loc: Vector3) {
  if (badParticles.has(id)) return;
  try {
    dim.spawnParticle(id, loc);
  } catch (e) {
    const m = String(e);
    if (m.includes("Unloaded") || m.includes("unloaded")) return; // chunk descarregado: não é culpa da partícula
    badParticles.add(id);
    log("partícula inválida:", id, m);
  }
}
export function sound(dim: Dimension, id: string, loc: Vector3, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, loc, { volume, pitch });
  } catch {
    /* som inexistente: ignora */
  }
}
export function ring(dim: Dimension, id: string, c: Vector3, r: number, n = 16) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    particle(dim, id, { x: c.x + Math.cos(a) * r, y: c.y, z: c.z + Math.sin(a) * r });
  }
}

export function alive(e: Entity | undefined): e is Entity {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
}

/** vivo de verdade (entidades morrendo continuam válidas por ~1 s) */
export function living(e: Entity) {
  try {
    const h = e.getComponent("minecraft:health");
    return e.isValid && (!h || h.currentValue > 0);
  } catch {
    return false;
  }
}

export function health(e: Entity) {
  return e.getComponent("minecraft:health");
}

export function isEnemy(e: Entity): boolean {
  if (!alive(e) || e.typeId === "minecraft:player") return false;
  if (e.hasTag("fendas_inimigo")) return true;
  try {
    return e.matches({ families: ["monster"] });
  } catch {
    return false;
  }
}

export function enemiesNear(dim: Dimension, loc: Vector3, r: number): Entity[] {
  return dim.getEntities({ location: loc, maxDistance: r }).filter(isEnemy);
}
export function playersNear(dim: Dimension, loc: Vector3, r: number): Player[] {
  return dim.getPlayers({ location: loc, maxDistance: r });
}

export function msg(p: Player, text: string) {
  try {
    p.sendMessage(text);
  } catch {
    /* ignora */
  }
}
export function broadcast(text: string) {
  world.sendMessage(text);
}

export function dimId(e: Entity) {
  try {
    return e.dimension.id;
  } catch {
    return "";
  }
}
export const inFendas = (e: Entity) => {
  const d = dimId(e);
  return d === DIM_ARQ || d === DIM_EXP;
};

export function todayKey() {
  const d = new Date();
  return `${d.getUTCFullYear()}-${d.getUTCMonth() + 1}-${d.getUTCDate()}`;
}

/** dano "de script" (habilidades): marca o atacante para o handler de dano não reaplicar multiplicadores */
export const scriptDamage = { active: 0 };
export function dealDamage(target: Entity, amount: number, source?: Entity, cause: string = "magic") {
  if (!alive(target)) return false;
  try {
    return target.applyDamage(amount, { cause: cause as any, damagingEntity: source });
  } catch {
    return false;
  }
}
