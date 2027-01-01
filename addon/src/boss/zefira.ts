import { ajustaGrupo } from "./coop";
import { flash } from "../core/light";
import { SKILLS, makeAsh } from "../build/memory";
import { ABILITIES } from "../classes/abilities";
import { CONQUISTA } from "../build/fontes";
import { cinzasPara, premioDoChefe } from "../magia/supremas";
import { ensinaDoChefe } from "../build/tecnicas_tiro";
function randomAsh(p: Player) {
  const arts = CONQUISTA.ligada ? cinzasPara(p) : Object.keys(SKILLS).filter((k) => SKILLS[k].art);
  const id = arts[Math.floor(Math.random() * arts.length)];
  return makeAsh(id, ABILITIES.get(id)?.name ?? id);
}
import { Dimension, Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { showTitle } from "../core/util";
import { defendeu, golpe } from "../combat/guarda_dados";
import { worldGet, worldSet } from "../core/data";
import {
  COL,
  DIM_ARQ,
  RGBA,
  alive,
  fx,
  broadcast,
  dealDamage,
  distXZ,
  dot,
  living,
  log,
  msg,
  norm,
  now,
  particle,
  ring,
  sound,
  sub,
} from "../core/util";
import { BELL_POS, PILLARS, TRONO, arqDim } from "../realm/arquipelago";
import { hurtHooks } from "../combat/combat";
import { vesteFaixa } from "../realm/faixas";
import { launch } from "../combat/projectiles";
import { spawnMob, rewardItems } from "../realm/mobs";
import { avisaAusentes, premiados } from "./premiados";
import { quemLutou, xpDeChefe } from "../combat/xp";
import { makeKey, makeLegendary, Legendary } from "../core/items";
import { zefiraIntroCam } from "../core/camera";

const BOSS = "fendas:zefira";
const ARENA_R = 22;
/** quantos blocos um empurrão de força 1 leva alguém, por cima (contado com folga; não medido no servidor) */
export const ARRASTA = 8;
/** o empurrão que levaria para fora do disco perde força; já na beira, puxa para dentro */
export function noDisco(pos: Vector3, x: number, z: number): { x: number; z: number } {
  const px = pos.x - TRONO.c.x, pz = pos.z - TRONO.c.z, R = ARENA_R - 1;
  const vx = x * ARRASTA, vz = z * ARRASTA;
  if (Math.hypot(px + vx, pz + vz) <= R) return { x, z };
  // maior fração do empurrão que ainda termina dentro
  const a = vx * vx + vz * vz, b = 2 * (px * vx + pz * vz), c = px * px + pz * pz - R * R;
  const k = c < 0 ? (-b + Math.sqrt(b * b - 4 * a * c)) / (2 * a) : 0;
  if (k >= 0.35) return { x: x * k, z: z * k };
  const f = Math.hypot(x, z) * 0.35, l = Math.hypot(px, pz) || 1;
  return { x: (-px / l) * f, z: (-pz / l) * f };
}

interface State {
  e: Entity;
  phase: number;
  next: number;
  busyUntil: number;
  stunUntil: number;
  pillarCd: number;
  emptyTicks: number;
  addsAlive: boolean;
  shieldSince: number;
}
// ⚖ reset da luta
const WIPE_TICKS = 200; // 10 s sem ninguém VIVO na arena → a tempestade se acalma
const SHIELD_MAX = 1200; // 60 s de escudo no máximo: depois os Brisantes se desfazem
let S: State | undefined;
export const bossState = () => S;
export function despawnBoss() {
  try {
    for (const e of arqDim().getEntities({ type: BOSS })) e.remove();
    for (const e of arqDim().getEntities({ tags: ["zefira_add"] })) e.remove();
  } catch {}
  S = undefined;
}

export const bossHooks: ((players: Player[]) => void)[] = [];

function arenaPlayers(): Player[] {
  try {
    return arqDim()
      .getPlayers({ location: TRONO.c, maxDistance: 34 })
      .filter((p) => distXZ(p.location, TRONO.c) <= ARENA_R + 4 && living(p));
  } catch {
    return [];
  }
}

function hpFrac(e: Entity) {
  const h = e.getComponent("minecraft:health");
  return h ? h.currentValue / h.effectiveMax : 1;
}

export function summonZefira(p?: Player): boolean {
  if (S && alive(S.e)) {
    if (p) msg(p, "§7Zéfira já está aqui.");
    return false;
  }
  const cdUntil = worldGet<number>("zefira_cd", 0);
  if (Date.now() < cdUntil) {
    if (p) msg(p, `§7O sino está mudo. Tente em ${Math.ceil((cdUntil - Date.now()) / 60000)} min.`);
    return false;
  }
  const dim = arqDim();
  // restos de uma luta anterior não podem manter o escudo
  try {
    for (const a of dim.getEntities({ tags: ["zefira_add"] })) a.remove();
  } catch {}
  const players = arenaPlayers();
  const n = Math.max(1, players.length);
  let e: Entity;
  try {
    e = dim.spawnEntity(BOSS, { x: TRONO.c.x + 0.5, y: TRONO.c.y + 1, z: TRONO.c.z + 0.5 });
  } catch (err) {
    log("falha ao invocar Zéfira", String(err));
    return false;
  }
  vesteFaixa(e, "zefira", 1, 1);
  e.setDynamicProperty("fendas:postmax", 400);
  ajustaGrupo(e, n);
  e.addTag("fendas_inimigo");
  try {
    e.nameTag = "§bZéfira, a Rainha da Tempestade";
  } catch {}
  S = { e, phase: 1, next: now() + 60, busyUntil: 0, stunUntil: 0, pillarCd: 0, emptyTicks: 0, addsAlive: false, shieldSince: 0 };
  for (const pl of players)
    try {
      showTitle(pl, "§bZéfira", { subtitle: "§7a Rainha da Tempestade", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 20 });
    } catch {}
  sound(dim, "mob.wither.spawn", TRONO.c, 1, 1.3);
  try {
    zefiraIntroCam(players, e.location);
  } catch {}
  ring(dim, "minecraft:white_smoke_particle", { ...TRONO.c, y: TRONO.c.y + 1.2 }, 4, 30);
  fx(dim, "fendas:spiral", TRONO.c, { color: COL.raio, radius: 3, count: 80, speed: 6 });
  fx(dim, "fendas:feathers", { ...TRONO.c, y: TRONO.c.y + 3 }, { color: COL.branco, count: 30, radius: 2, speed: 3 });
  fx(dim, "fendas:ring", { ...TRONO.c, y: TRONO.c.y + 0.3 }, { color: COL.raio, radius: 14, count: 90, size: 0.3 });
  return true;
}

// ---------------- ataques ----------------
function nearestPlayer(e: Entity): Player | undefined {
  let best: Player | undefined;
  let bd = 1e9;
  for (const p of arenaPlayers()) {
    const d = distXZ(p.location, e.location);
    if (d < bd) {
      bd = d;
      best = p;
    }
  }
  return best;
}

/** telegrafia: disco de alerta (raio final) + anel que cresce até ele; quando fecha, o golpe sai */
function telegraph(dim: Dimension, c: Vector3, ticks: number, r: number, part: string, done: () => void, color: RGBA = COL.alerta) {
  let t = 0;
  const id = system.runInterval(() => {
    t += 4;
    fx(dim, "fendas:alert", { ...c, y: c.y + 0.1 }, { color, radius: r * 2, life: 0.22 });
    fx(dim, "fendas:circle", { ...c, y: c.y + 0.12 }, { color, radius: Math.max(0.3, r * 2 * (t / ticks)), life: 0.22 });
    if (t % 8 === 0) ring(dim, part, { ...c, y: c.y + 0.2 }, r * (t / ticks), 12);
    if (t >= ticks) {
      system.clearRun(id);
      done();
    }
  }, 4);
}

function rajada(st: State) {
  const e = st.e;
  const t = nearestPlayer(e);
  if (!t) return;
  const dim = e.dimension;
  const fwd = norm(sub(t.location, e.location));
  sound(dim, "mob.breeze.charge", e.location, 1, 0.8);
  st.busyUntil = now() + 26;
  fx(dim, "fendas:spiral", e.location, { color: COL.vento, radius: 1.5, count: 40, speed: 3 });
  telegraph(dim, e.location, 20, 3, "minecraft:white_smoke_particle", () => {
    if (!alive(e)) return;
    for (let i = 1; i < 9; i++) {
      const at = { x: e.location.x + fwd.x * i, y: e.location.y + 1, z: e.location.z + fwd.z * i };
      if (i % 2) particle(dim, "minecraft:wind_explosion_emitter", at);
      fx(dim, "fendas:burst", at, { color: COL.vento, count: 8 + i, speed: 2 + i * 0.4, size: 0.12 });
    }
    fx(dim, "fendas:feathers", { ...e.location, y: e.location.y + 1.5 }, { color: COL.branco, count: 14, speed: 4 });
    for (const p of arenaPlayers()) {
      const to = sub(p.location, e.location);
      const d = Math.hypot(to.x, to.z);
      if (d > 9) continue;
      const n = norm({ x: to.x, y: 0, z: to.z });
      if (dot(n, { x: fwd.x, y: 0, z: fwd.z }) < 0.5) continue;
      if (golpe("zefira:rajada", () => dealDamage(p, 4, e, "entityAttack")) && !defendeu(p)) {
        try {
          p.applyKnockback(noDisco(p.location, n.x * 1.6, n.z * 1.6), 0.35);
        } catch {}
      }
    }
    sound(dim, "mob.breeze.wind_burst", e.location, 1, 0.9);
  });
}

function plumas(st: State) {
  const e = st.e;
  const t = nearestPlayer(e);
  if (!t) return;
  const dim = e.dimension;
  st.busyUntil = now() + 16;
  sound(dim, "mob.breeze.shoot", e.location, 1, 1.2);
  fx(dim, "fendas:feathers", { ...e.location, y: e.location.y + 2.5 }, { color: COL.raio, count: 12, speed: 1.5, radius: 0.8 });
  fx(dim, "fendas:orb", { ...e.location, y: e.location.y + 2.2 }, { color: COL.raio, size: 1.2, life: 0.6 });
  system.runTimeout(() => {
    if (!alive(e) || !alive(t)) return;
    const origin = { ...e.location, y: e.location.y + 2 };
    const base = norm(sub({ ...t.location, y: t.location.y + 1 }, origin));
    const yaw = Math.atan2(base.z, base.x);
    for (const off of [-0.45, -0.27, -0.09, 0.09, 0.27, 0.45]) {
      const a = yaw + off;
      const dir = { x: Math.cos(a), y: base.y, z: Math.sin(a) };
      launch({
        dim,
        pos: origin,
        vel: { x: dir.x * 0.8, y: dir.y * 0.8, z: dir.z * 0.8 },
        owner: e,
        ttl: 45,
        radius: 0.6,
        particle: "",
        trail: (pos, age) => {
          fx(dim, "fendas:feathers", pos, { color: COL.vento, count: 1, speed: 0, size: 0.3, radius: 0.01 });
          if (age % 2 === 0) fx(dim, "fendas:mote", pos, { color: COL.raio, count: 2, speed: 0.2, size: 0.08 });
        },
        hits: "jogadores",
        onHit: (_pos, target) => {
          if (target) golpe("zefira:plumas", () => dealDamage(target, 3, e, "projectile"));
        },
      });
    }
  }, 12);
}

function olho(st: State) {
  const e = st.e;
  const dim = e.dimension;
  st.busyUntil = now() + 70;
  sound(dim, "mob.breeze.idle_ground", e.location, 1, 0.5);
  for (const p of arenaPlayers()) msg(p, "§c§lO OLHO DO FURACÃO! §r§7Afaste-se ou esquive na hora certa!");
  let t = 0;
  const id = system.runInterval(() => {
    t += 5;
    if (!alive(e)) {
      system.clearRun(id);
      return;
    }
    ring(dim, "minecraft:white_smoke_particle", { ...e.location, y: e.location.y + 0.5 }, 16 - (t / 50) * 11, 14);
    fx(dim, "fendas:alert", { ...e.location, y: e.location.y + 0.1 }, { color: COL.alerta, radius: 10, life: 0.28 });
    fx(dim, "fendas:spiral", e.location, { color: COL.vento, radius: 4 - (t / 50) * 3, count: 50, speed: 5 });
    for (const p of arenaPlayers()) {
      const to = sub(e.location, p.location);
      const n = norm({ x: to.x, y: 0, z: to.z });
      if (Math.hypot(to.x, to.z) > 2.5)
        try {
          p.applyKnockback(noDisco(p.location, n.x * 0.45, n.z * 0.45), 0);
        } catch {}
    }
    if (t >= 50) {
      system.clearRun(id);
      particle(dim, "minecraft:huge_explosion_emitter", e.location);
      fx(dim, "fendas:ring", { ...e.location, y: e.location.y + 0.4 }, { color: COL.raio, radius: 6, count: 80, size: 0.35 });
      fx(dim, "fendas:burst", { ...e.location, y: e.location.y + 1 }, { color: COL.branco, count: 60, speed: 8 });
      flash(dim, { ...e.location, y: e.location.y + 1.5 }, 15, 8);
      sound(dim, "random.explode", e.location, 1, 0.8);
      for (const p of arenaPlayers()) {
        const to = sub(p.location, e.location);
        if (Math.hypot(to.x, to.z) > 5) continue;
        if (golpe("zefira:olho", () => dealDamage(p, 8, e, "entityExplosion")) && !defendeu(p)) {
          const n = norm({ x: to.x, y: 0, z: to.z });
          try {
            p.applyKnockback(noDisco(p.location, n.x * 1.4, n.z * 1.4), 0.5);
          } catch {}
        }
      }
    }
  }, 5);
}

function raios(st: State) {
  const e = st.e;
  const dim = e.dimension;
  st.busyUntil = now() + 30;
  const targets = arenaPlayers().slice(0, 3);
  for (const p of targets) {
    const mark = { ...p.location };
    telegraph(
      dim,
      mark,
      24,
      2.2,
      "minecraft:electric_spark_particle",
      () => {
        try {
          dim.spawnEntity("minecraft:lightning_bolt", mark);
        } catch {}
        fx(dim, "fendas:bolt", { ...mark, y: mark.y + 1 }, { color: COL.raio, count: 6, size: 0.6 });
        fx(dim, "fendas:shards", { ...mark, y: mark.y + 0.5 }, { color: COL.raio, count: 16, speed: 5 });
      },
      COL.raio,
    );
  }
  sound(dim, "ambient.weather.thunder", e.location, 0.6, 1.2);
}

function phaseCheck(st: State) {
  const f = hpFrac(st.e);
  const dim = st.e.dimension;
  if (st.phase === 1 && f <= 0.66) {
    st.phase = 2;
    for (const p of arenaPlayers())
      try {
        showTitle(p, "§bO Vendaval", { subtitle: "§7O vento chora sem descanso.", fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
      } catch {}
    for (const dx of [-4, 4]) spawnMob(dim, "brisante", { x: st.e.location.x + dx, y: st.e.location.y + 1, z: st.e.location.z }, { tag: "zefira_add", hpmul: 1.5, name: "§bBrisante da Tempestade" });
    st.addsAlive = true;
  } else if (st.phase === 2 && f <= 0.33) {
    st.phase = 3;
    for (const p of arenaPlayers())
      try {
        showTitle(p, "§9A Tempestade", { subtitle: "§7Não resta abrigo no céu.", fadeInDuration: 5, stayDuration: 50, fadeOutDuration: 10 });
      } catch {}
    sound(dim, "ambient.weather.thunder", st.e.location, 1, 0.7);
  }
}

function pillarsTick(st: State) {
  const dim = st.e.dimension;
  const t = now();
  const ps = arenaPlayers();
  const on = PILLARS.map((pl) => ps.some((p) => Math.abs(p.location.x - (pl.x + 0.5)) <= 1.7 && Math.abs(p.location.z - (pl.z + 0.5)) <= 1.7 && p.location.y >= pl.y - 0.2 && p.location.y <= pl.y + 2));
  for (let i = 0; i < 4; i++) {
    const pl = PILLARS[i];
    if (tickN % 5 === 0) {
      const at = { x: pl.x + 0.5, y: pl.y + 0.1, z: pl.z + 0.5 };
      fx(dim, "fendas:circle", at, { color: on[i] ? COL.sagrado : COL.raio, radius: 3.4, life: 0.55 });
      if (on[i]) fx(dim, "fendas:column", at, { color: COL.sagrado, radius: 0.8, count: 8 });
      else fx(dim, "fendas:mote", { ...at, y: at.y + 1.3 }, { color: COL.raio, count: 3, speed: 0.6 });
      // a pista dos pilares: com um ocupado, o do lado oposto (0-1, 2-3) chama
      if (!on[i] && on[i ^ 1]) fx(dim, "fendas:column", at, { color: COL.sagrado, radius: 0.5, count: 4 });
    }
  }
  if (t < st.pillarCd) return;
  if ((on[0] && on[1]) || (on[2] && on[3])) {
    st.pillarCd = t + 400;
    st.stunUntil = t + 120;
    try {
      dim.spawnEntity("minecraft:lightning_bolt", st.e.location);
      st.e.addEffect("slowness", 120, { amplifier: 10, showParticles: false });
      st.e.addEffect("weakness", 120, { amplifier: 3, showParticles: false });
    } catch {}
    for (const p of ps)
      try {
        showTitle(p, "§eDERRUBADA!", { subtitle: "§7Dano em dobro por 6 s", fadeInDuration: 2, stayDuration: 30, fadeOutDuration: 6 });
      } catch {}
  }
}

let tickN = 0;
function tick() {
  tickN++;
  if (!S) {
    // adota uma Zéfira existente (ex.: depois de reiniciar o servidor)
    try {
      const found = arqDim().getEntities({ type: BOSS });
      if (found.length) {
        const e = found[0];
        const f = hpFrac(e);
        S = { e, phase: f <= 0.33 ? 3 : f <= 0.66 ? 2 : 1, next: now() + 40, busyUntil: 0, stunUntil: 0, pillarCd: 0, emptyTicks: 0, addsAlive: false, shieldSince: 0 };
        for (const extra of found.slice(1)) extra.remove();
      } else if (tickN % 50 === 0) {
        // Brisantes órfãos (boss já sumiu) não ficam no mundo
        for (const a of arqDim().getEntities({ tags: ["zefira_add"] })) a.remove();
      }
    } catch {}
    return;
  }
  const st = S;
  if (!alive(st.e)) {
    S = undefined;
    return;
  }
  const e = st.e;
  const t = now();
  // coleira
  if (distXZ(e.location, TRONO.c) > ARENA_R - 1 || e.location.y < TRONO.c.y - 2) {
    e.teleport({ x: TRONO.c.x + 0.5, y: TRONO.c.y + 1, z: TRONO.c.z + 0.5 });
  }
  // reset: ninguém vivo na arena (todos morreram ou fugiram) → despawn; precisa tocar o sino de novo
  const ps = arenaPlayers();
  if (!ps.length) {
    st.emptyTicks += 2;
    if (st.emptyTicks > WIPE_TICKS) {
      despawnBoss();
      broadcast("§7A tempestade se acalma… §fZéfira§7 voltou ao Trono. §8(toque o sino para tentar de novo)");
      return;
    }
  } else st.emptyTicks = 0;
  // escudo da fase 2
  if (st.addsAlive) {
    const adds = e.dimension.getEntities({ tags: ["zefira_add"] }).filter(living);
    // coleira dos Brisantes: não podem fugir da arena (senão o escudo nunca cai)
    for (const a of adds)
      if (distXZ(a.location, TRONO.c) > ARENA_R - 2 || a.location.y < TRONO.c.y - 2 || a.location.y > TRONO.c.y + 14)
        try {
          a.teleport({ x: TRONO.c.x + (Math.random() * 10 - 5), y: TRONO.c.y + 2, z: TRONO.c.z + (Math.random() * 10 - 5) });
        } catch {}
    if (!st.shieldSince) st.shieldSince = t;
    if (t - st.shieldSince > SHIELD_MAX) {
      for (const a of adds)
        try {
          fx(a.dimension, "fendas:burst", { ...a.location, y: a.location.y + 1 }, { color: COL.vento, count: 20, speed: 3 });
          a.remove();
        } catch {}
      for (const p of ps) msg(p, "§bOs Brisantes se desfazem no vento — o escudo caiu!");
      adds.length = 0;
    }
    st.addsAlive = adds.length > 0;
    if (!st.addsAlive) st.shieldSince = 0;
    // a pista do escudo: um fio de vento vai de cada Brisante até ela
    if (tickN % 3 === 0)
      for (const a of adds) {
        const de = { x: a.location.x, y: a.location.y + 1, z: a.location.z };
        const d = sub({ x: e.location.x, y: e.location.y + 1.4, z: e.location.z }, de);
        for (const k of [0.15, 0.4, 0.65, 0.9]) fx(e.dimension, "fendas:streak", { x: de.x + d.x * k, y: de.y + d.y * k, z: de.z + d.z * k }, { color: COL.raio, dir: norm(d), radius: 1, size: 0.08, life: 0.3 });
      }
    if (tickN % 3 === 0) {
      fx(e.dimension, "fendas:orb", { ...e.location, y: e.location.y + 1.4 }, { color: [0.4, 0.8, 1, 0.35], size: 4, life: 0.35 });
      fx(e.dimension, "fendas:runes", { ...e.location, y: e.location.y + 0.2 }, { color: COL.raio, radius: 1.6, count: 2 });
    }
  }
  phaseCheck(st);
  if (st.phase >= 3) pillarsTick(st);
  if (t < st.stunUntil) {
    if (tickN % 3 === 0) {
      particle(e.dimension, "minecraft:critical_hit_emitter", { ...e.location, y: e.location.y + 2.5 });
      fx(e.dimension, "fendas:bolt", { ...e.location, y: e.location.y + 1.2 }, { color: COL.sagrado, count: 2, size: 0.4 });
    }
    return;
  }
  if (t >= st.next && t >= st.busyUntil && ps.length) {
    const pool: [() => void, number][] = [
      [() => rajada(st), 3],
      [() => plumas(st), 3],
    ];
    if (st.phase >= 2) pool.push([() => olho(st), 2]);
    if (st.phase >= 3) pool.push([() => raios(st), 3]);
    const tot = pool.reduce((s, x) => s + x[1], 0);
    let r = Math.random() * tot;
    for (const [fn, w] of pool) {
      r -= w;
      if (r <= 0) {
        fn();
        break;
      }
    }
    st.next = t + (st.phase === 1 ? 80 : st.phase === 2 ? 65 : 50);
  }
}

/** exportada para o teste chamar o mesmo caminho da morte */
export function onDeath(dead: Entity) {
  let loc: Vector3;
  try {
    loc = dead.location;
  } catch {
    loc = TRONO.c;
  }
  S = undefined;
  const perto = arqDim().getPlayers({ location: TRONO.c, maxDistance: 40 });
  const players = premiados();
  const lutaram = quemLutou(dead.id);
  avisaAusentes(perto, "Zéfira");
  const first = !worldGet<boolean>("zefira_derrotada", false);
  worldSet("zefira_derrotada", true);
  worldSet("zefira_cd", Date.now() + 10 * 60 * 1000);
  const legs: Legendary[] = ["lamina", "arco", "cajado", "asa"];
  xpDeChefe(players.filter((p) => lutaram.has(p.id)), "zefira", 1500, "Zéfira");
  for (const p of players) {
    rewardItems(p, [new ItemStack("fendas:pena_celeste", 40), new ItemStack("fendas:coracao_tempestade", 1), new ItemStack("fendas:pedra_memoria", 1), randomAsh(p), makeLegendary(legs[Math.floor(Math.random() * legs.length)]), makeKey(3)]);
    const ganhou = CONQUISTA.ligada ? premioDoChefe(p, "zefira") : undefined;
    ensinaDoChefe(p, "zefira", 200); // depois do título da vitória e do da conquista
    // o título da vitória cobre o da conquista na hora; o nome volta quando ele sai
    if (ganhou) system.runTimeout(() => p.isValid && showTitle(p, SKILLS[ganhou].art ? "§6Cinza de Guerra" : "§bHabilidade conquistada", { subtitle: `§f${ABILITIES.get(ganhou)?.name ?? ganhou}`, fadeInDuration: 8, stayDuration: 50, fadeOutDuration: 12 }), 115);
    try {
      showTitle(p, "§6Tempestade Domada", { subtitle: first ? "§eA Era II começou" : "§7Zéfira voltará", fadeInDuration: 10, stayDuration: 80, fadeOutDuration: 20 });
    } catch {}
  }
  for (const h of bossHooks) h(players);
  broadcast(`§6★ Zéfira, a Rainha da Tempestade, foi derrotada por ${perto.map((p) => p.name).join(", ") || "alguém"}!`);
  if (first) broadcast("§e§lA ERA II COMEÇOU. §r§7O quinto poder do seu povo agora pode ser conquistado. O sino do Trono fica mudo por 10 minutos.");
  try {
    for (let i = 0; i < 20; i++) particle(arqDim(), "minecraft:totem_particle", { x: loc.x + Math.random() * 4 - 2, y: loc.y + Math.random() * 3, z: loc.z + Math.random() * 4 - 2 });
    fx(arqDim(), "fendas:column", loc, { color: COL.sagrado, radius: 2, count: 80, speed: 5 });
    fx(arqDim(), "fendas:feathers", { ...loc, y: loc.y + 2 }, { color: COL.branco, count: 50, radius: 2, speed: 4 });
    fx(arqDim(), "fendas:ring", { ...loc, y: loc.y + 0.4 }, { color: COL.raio, radius: 18, count: 120, size: 0.4 });
    for (let k = 0; k < 6; k++) system.runTimeout(() => flash(arqDim(), { ...loc, y: loc.y + 2 }, k % 2 ? 6 : 15, 2), k * 3);
  } catch {}
}

export function isBellAt(dimId: string, x: number, y: number, z: number) {
  return dimId === DIM_ARQ && x === BELL_POS.x && y === BELL_POS.y && z === BELL_POS.z;
}

export function startBoss() {
  hurtHooks.push((ev) => {
    if (ev.hurtEntity.typeId !== BOSS || !S) return;
    if (S.addsAlive) {
      ev.cancel = true;
      return;
    }
    if (now() < S.stunUntil) ev.damage *= 2;
    // não pode ser empurrada para fora / dano de queda/void ignorado
    const c = ev.damageSource.cause;
    if (c === "fall" || c === "void" || c === "lightning" || c === "suffocation") ev.cancel = true;
  });
  world.afterEvents.entityDie.subscribe((ev) => {
    if (ev.deadEntity.typeId === BOSS) onDeath(ev.deadEntity);
  });
  system.runInterval(() => {
    try {
      tick();
    } catch (e) {
      log("boss tick", String(e));
    }
  }, 2);
}
