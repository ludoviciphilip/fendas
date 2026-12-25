/** Necromancia (Intelecto + Fé, cajado ou selo): servos de ossos, osso que protege e último suspiro. */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, Ability, afterSpell, overchargeMult, potencia } from "../classes/abilities";
import { hurtHooks } from "../combat/combat";
import { total } from "../combat/state";
import { getData } from "../core/data";
import { RGBA, add, alive, basisFromYaw, dealDamage, distXZ, fx, health, living, log, msg, mul, now, sound, up } from "../core/util";
import { defineConjuracao } from "./conjuracao";
import { usouNecromancia } from "./reacao_mortos";
import { MARCA, TIPO_SERVO, chaoEm, estado, golpesEm, inimigoDeCompanheiro, nasce, passo, startSeguidores, tomba } from "./seguidores";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const OSSO: RGBA = [0.82, 0.9, 0.78, 0.9];
const ALMA: RGBA = [0.55, 0.4, 0.95, 0.85];

export const SERVO = { porJogador: 2, noServidor: 6, dura: 600, vel: 0.45, cadencia: 24, alcance: 12, doisCom: 36 };
export const GUARDA = { dura: 300, golpes: 5, corta: 0.3 };
export const SUSPIRO = { dura: 400, usos: 4, raio: 10, vida: 0.06, mana: 6 };

export interface Servo {
  e: Entity;
  dono: Player;
  dim: string;
  ate: number;
  golpe: number;
  dano: number;
}
const servos: Servo[] = [];
const servosDe = (id: string) => servos.filter((s) => s.dono.id === id);

function poeira(dim: Dimension, c: Vector3) {
  fx(dim, "fendas:smoke", up(c, 0.6), { color: [0.5, 0.45, 0.6, 0.5], count: 6, radius: 0.4, size: 0.45, speed: 0.4 });
  fx(dim, "fendas:shards", up(c, 0.8), { color: OSSO, count: 8, speed: 1.2, radius: 0.3 });
  sound(dim, "mob.skeleton.death", c, 0.5, 1.3);
}
function desfaz(s: Servo) {
  const i = servos.indexOf(s);
  if (i >= 0) servos.splice(i, 1);
  if (alive(s.e)) poeira(s.e.dimension, s.e.location);
  tomba(s.e);
}
export function desfazServos(dono: string) {
  for (const s of servosDe(dono)) desfaz(s);
}

/** quantos servos cabem agora para este jogador (os antigos dele dão lugar aos novos) */
export const vagasDeServo = (id: string) => Math.max(0, Math.min(SERVO.porJogador, SERVO.noServidor - (servos.length - servosDe(id).length)));

export function ergue(p: Player, dano: number, quantos: number): number {
  const vagas = Math.min(quantos, vagasDeServo(p.id));
  if (!vagas) return 0;
  desfazServos(p.id);
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  let n = 0;
  for (let i = 0; i < vagas; i++) {
    const q = add(p.location, add(mul(fwd, 1.2), mul(right, i ? -1.3 : 1.3)));
    q.y = chaoEm(p.dimension, q.x, p.location.y, q.z) ?? p.location.y;
    const e = nasce(p.dimension, TIPO_SERVO, q);
    if (!e) continue;
    e.nameTag = "§7Servo de ossos";
    servos.push({ e, dono: p, dim: p.dimension.id, ate: now() + SERVO.dura, golpe: now() + 16, dano });
    estado(e, 2);
    poeira(p.dimension, q);
    n++;
  }
  return n;
}

/** o inimigo mais perto do servo entre os que estão perto do dono */
function presa(s: Servo): Entity | undefined {
  return s.dono.dimension
    .getEntities({ location: s.dono.location, maxDistance: SERVO.alcance })
    .filter((e) => inimigoDeCompanheiro(e) && living(e))
    .sort((a, b) => distXZ(a.location, s.e.location) - distXZ(b.location, s.e.location))[0];
}

function pensa(s: Servo) {
  const p = s.dono;
  if (!alive(s.e) || !p.isValid || !living(p) || p.dimension.id !== s.dim || now() >= s.ate) return desfaz(s);
  const alvo = presa(s);
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  if (alvo) {
    const dx = alvo.location.x - s.e.location.x,
      dz = alvo.location.z - s.e.location.z;
    if (Math.hypot(dx, dz) <= 1.8 && Math.abs(alvo.location.y - s.e.location.y) < 2.2) {
      if (now() >= s.golpe) {
        s.golpe = now() + SERVO.cadencia;
        estado(s.e, 2);
        s.e.tryTeleport(s.e.location, { rotation: { x: 0, y: (Math.atan2(-dx, dz) * 180) / Math.PI } });
        dealDamage(alvo, s.dano, p, "magic", "arcano");
        sound(p.dimension, "mob.skeleton.hurt", s.e.location, 0.3, 1.6);
      } else if (now() > s.golpe - SERVO.cadencia + 10) estado(s.e, 0);
      return;
    }
    if (passo(s.e, alvo.location, SERVO.vel, false, 1.2)) return;
  }
  const lado = servos.indexOf(s) % 2 ? -1.4 : 1.4;
  const casa = add(p.location, add(mul(fwd, -1.6), mul(right, lado)));
  if (distXZ(s.e.location, p.location) > 16 || !passo(s.e, casa, SERVO.vel, false, 0.6)) s.e.tryTeleport(casa);
}

/** inimigos encostados desgastam os ossos */
function desgasta(s: Servo) {
  if (!alive(s.e)) return;
  const h = health(s.e);
  if (!h) return;
  const d = golpesEm(s.e, h.effectiveMax);
  if (d <= 0) return;
  if (h.currentValue - d <= 0) desfaz(s);
  else h.setCurrentValue(h.currentValue - d);
}

// ---------------- osso que protege ----------------
const guardas = new Map<string, { p: Player; ate: number; golpes: number }>();
export function protege(quem: Player) {
  guardas.set(quem.id, { p: quem, ate: now() + GUARDA.dura, golpes: GUARDA.golpes });
}
function desenhaGuarda(g: { p: Player; golpes: number }) {
  const c = g.p.location;
  for (let k = 0; k < g.golpes; k++) {
    const a = (k / GUARDA.golpes) * Math.PI * 2 + now() * 0.09;
    fx(g.p.dimension, "fendas:mote", { x: c.x + Math.cos(a) * 1, y: c.y + 0.9 + Math.sin(a * 2) * 0.25, z: c.z + Math.sin(a) * 1 }, { color: OSSO, count: 2, speed: 0.1, size: 0.14 });
  }
}

// ---------------- último suspiro ----------------
const suspiros = new Map<string, { p: Player; ate: number; usos: number }>();
export function abreSuspiro(p: Player) {
  suspiros.set(p.id, { p, ate: now() + SUSPIRO.dura, usos: SUSPIRO.usos });
}
/** um inimigo morreu em `onde`: alimenta quem está esperando ali perto (só um) */
export function colhe(onde: Vector3, dim: string): Player | undefined {
  const perto = [...suspiros.values()]
    .filter((s) => s.usos > 0 && now() < s.ate && s.p.isValid && living(s.p) && s.p.dimension.id === dim && distXZ(s.p.location, onde) <= SUSPIRO.raio)
    .sort((a, b) => distXZ(a.p.location, onde) - distXZ(b.p.location, onde))[0];
  if (!perto) return undefined;
  perto.usos--;
  const p = perto.p;
  const h = health(p);
  h?.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * SUSPIRO.vida));
  suspiroMana.f?.(p, SUSPIRO.mana);
  const meio = up(p.location, 1.2);
  const d = { x: meio.x - onde.x, y: meio.y - onde.y - 1, z: meio.z - onde.z };
  const l = Math.hypot(d.x, d.y, d.z) || 1;
  fx(p.dimension, "fendas:streak", { x: onde.x + d.x / 2, y: onde.y + 1 + d.y / 2, z: onde.z + d.z / 2 }, { color: ALMA, dir: { x: d.x / l, y: d.y / l, z: d.z / l }, radius: l, size: 0.08, life: 0.35 });
  sound(p.dimension, "mob.vex.ambient", p.location, 0.3, 0.8);
  return p;
}
const suspiroMana: { f?: (p: Player, n: number) => void } = {};

// ---------------- magias ----------------
defineConjuracao("erguer_ossos", { tempo: 18, gesto: "slam", cor: ALMA, som: "mob.evocation_illager.prepare_summon", tom: 0.8, interrompe: true });
def({
  id: "erguer_ossos",
  name: "Erguer Ossos",
  desc: "Chama um servo de ossos, ou dois se Intelecto e Fé somarem 36, para lutar ao seu lado por 30 segundos. Eles só atacam monstros. Alguns povos detestam isso.",
  mp: 45,
  cd: 900,
  cast: (p) => {
    const d = getData(p);
    const quantos = total(d, "int") + total(d, "fe") >= SERVO.doisCom ? 2 : 1;
    if (!ergue(p, SKILLS.erguer_ossos.base * potencia() * overchargeMult(p).mult, quantos)) {
      msg(p, "§7A terra não responde: já há ossos demais de pé.");
      return false;
    }
    usouNecromancia(p);
    afterSpell(p);
    return true;
  },
});

defineConjuracao("osso_guardiao", { tempo: 9, gesto: "cast_raise", cor: OSSO, som: "mob.skeleton.ambient", tom: 0.7 });
def({
  id: "osso_guardiao",
  name: "Osso Guardião",
  desc: "Ossos giram em volta de você, ou do amigo na mira, por 15 segundos. Cada um dos próximos 5 golpes perde quase um terço da força.",
  mp: 25,
  cd: 400,
  cast: (p) => {
    let quem: Player = p;
    for (const h of p.getEntitiesFromViewDirection({ maxDistance: 12 }))
      if (h.entity.typeId === "minecraft:player" && living(h.entity)) {
        quem = h.entity as Player;
        break;
      }
    protege(quem);
    if (quem.id !== p.id) msg(quem, `§7${p.name} cercou você de ossos guardiões.`);
    sound(quem.dimension, "mob.skeleton.step", quem.location, 1, 0.6);
    usouNecromancia(p);
    afterSpell(p);
    return true;
  },
});

defineConjuracao("ultimo_suspiro", { tempo: 8, gesto: "cast_forward", cor: ALMA, som: "mob.vex.charge", tom: 0.7 });
def({
  id: "ultimo_suspiro",
  name: "Último Suspiro",
  desc: "Por 20 segundos, os próximos 4 inimigos que caírem perto de você devolvem um pouco de vida e de mana.",
  mp: 20,
  cd: 600,
  cast: (p) => {
    abreSuspiro(p);
    fx(p.dimension, "fendas:spiral", p.location, { color: ALMA, radius: 1, count: 18, speed: 1.6 });
    usouNecromancia(p);
    afterSpell(p);
    return true;
  },
});

function esquece(id: string) {
  desfazServos(id);
  guardas.delete(id);
  suspiros.delete(id);
}

let ligado = false;
export function startNecromancia(devolveMana: (p: Player, n: number) => void) {
  suspiroMana.f = devolveMana;
  if (ligado) return;
  ligado = true;
  startSeguidores();
  system.runInterval(() => {
    for (const s of [...servos])
      try {
        pensa(s);
      } catch (e) {
        log("servo de ossos falhou", String(e));
        desfaz(s);
      }
  }, 2);
  system.runInterval(() => {
    for (const s of [...servos])
      try {
        desgasta(s);
      } catch (e) {
        log("desgaste do servo falhou", String(e));
      }
    for (const [id, g] of guardas) {
      if (now() >= g.ate || g.golpes <= 0 || !g.p.isValid || !living(g.p)) guardas.delete(id);
      else if (now() % 40 < 20) desenhaGuarda(g);
    }
    for (const [id, s] of suspiros) if (now() >= s.ate || s.usos <= 0 || !s.p.isValid) suspiros.delete(id);
  }, 20);
  hurtHooks.push((ev) => {
    const e = ev.hurtEntity;
    try {
      const g = guardas.get(e.id);
      if (g && g.golpes > 0 && now() < g.ate && ev.damageSource.damagingEntity) {
        g.golpes--;
        ev.damage *= 1 - GUARDA.corta;
        return;
      }
      if (e.typeId !== TIPO_SERVO || !e.hasTag(MARCA)) return;
      const de = ev.damageSource.damagingEntity;
      // fogo amigo e tombo não contam; o que derruba é inimigo
      if (!de || de.typeId === "minecraft:player") ev.cancel = true;
      else if (ev.damage >= (health(e)?.currentValue ?? 0)) {
        ev.cancel = true;
        const s = servos.find((q) => q.e.id === e.id);
        if (s) system.run(() => desfaz(s));
      }
    } catch (x) {
      log("necromancia: golpe", String(x));
    }
  });
  world.afterEvents.entityDie.subscribe((ev) => {
    const m = ev.deadEntity;
    if (m.typeId === "minecraft:player") return void esquece(m.id);
    if (!suspiros.size) return;
    try {
      if (inimigoDeCompanheiro(m)) colhe(m.location, m.dimension.id);
    } catch (x) {
      log("último suspiro", String(x));
    }
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => esquece(ev.player.id));
  world.afterEvents.playerLeave.subscribe((ev) => esquece(ev.playerId));
}

export const necroTeste = { servos, guardas, suspiros, pensa, desfaz };
