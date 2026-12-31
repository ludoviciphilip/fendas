/**
 * Controle de grupo do Bardo: atordoar, adormecer, atrair e ligar. Chefe e inimigo forte só perdem postura;
 * em jogador (PvP) vale o limite de combat/pvp.ts. Nada é gravado no mundo: os efeitos expiram sozinhos.
 * ⚖ os tempos estão no topo.
 */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { addPostureExt } from "../combat/combat";
import { efeitoHostil, podeFerir } from "../combat/pvp";
import { react } from "../combat/reactions";
import { danoDe, COL, alive, dealDamage, distXZ, enemiesNear, fx, isEnemy, living, log, morador, norm, now, sub, up, semEmpurrao } from "../core/util";
import { alcanca } from "./formas";
import { forte } from "./estados";
import { freios } from "./freios";
import "./ilusao"; // escreve freios.distraido; o daqui soma ao dela
import "./selos";
import { corda } from "./bardo_efeitos";

/** depois de atordoado ou adormecido, o mesmo efeito não pega de novo por isto */
export const IMUNE = { atordoa: 80, sono: 200, atrai: 200 };
export const ELO = { dura: 100, parte: 0.3, cada: 12 };

type Tipo = "atordoa" | "sono" | "atrai";
interface Preso {
  e: Entity;
  tipo: Tipo;
  desde: number;
  ate: number;
  ponto?: Vector3;
}
const presos = new Map<string, Preso>();
const imunes = new Map<string, number>();
const antes = freios.distraido;
freios.distraido = (e) => !!antes?.(e) || presos.has(e.id);

/** quem os instrumentos e as canções alcançam: nunca aldeão, comerciante ou golem */
export const alvos = (p: Player, centro: Vector3, r: number): Entity[] =>
  enemiesNear(p.dimension, centro, r, p).filter((e) => living(e) && (!morador(e) || e.hasTag("fendas_inimigo")) && alcanca(p.dimension, p.getHeadLocation(), e));

/** dano de Tempestade do Bardo; a postura só entra se o golpe entrou */
export function fereSom(p: Player, e: Entity, dano: number, postura: number): boolean {
  if (!alive(e) || !living(e) || !dealDamage(e, dano, p, "magic", "tempestade")) return false;
  if (postura) addPostureExt(e, postura);
  return true;
}

export const dormindo = (e: Entity) => presos.get(e.id)?.tipo === "sono";
/** comum (nunca chefe nem forte) e sem imunidade a este efeito */
const comum = (e: Entity, tipo: Tipo) => alive(e) && living(e) && isEnemy(e) && !forte(e) && now() >= (imunes.get(`${e.id}|${tipo}`) ?? 0);

function prende(e: Entity, tipo: Tipo, ticks: number, ponto?: Vector3) {
  presos.set(e.id, { e, tipo, desde: now(), ate: now() + ticks, ponto });
  imunes.set(`${e.id}|${tipo}`, now() + ticks + IMUNE[tipo]);
}

/** derruba ou atordoa; em chefe e forte vira postura */
export function atordoa(p: Player, e: Entity, ticks: number, postura = 0): boolean {
  if (!alive(e) || !living(e)) return false;
  if (e.typeId === "minecraft:player") {
    if (podeFerir(p, e)) efeitoHostil(e, "slowness", ticks, { amplifier: 6, showParticles: false });
    return false;
  }
  if (!comum(e, "atordoa")) {
    if (forte(e) && postura) addPostureExt(e, postura);
    return false;
  }
  e.addEffect("slowness", ticks, { amplifier: 6, showParticles: false });
  e.addEffect("weakness", ticks, { amplifier: 4, showParticles: false });
  react(e, "stagger");
  prende(e, "atordoa", ticks);
  return true;
}

/** sono: acorda ao levar dano */
export function adormece(p: Player, e: Entity, ticks: number, postura = 0): boolean {
  if (!alive(e) || !living(e)) return false;
  if (e.typeId === "minecraft:player") {
    if (podeFerir(p, e)) efeitoHostil(e, "slowness", ticks, { amplifier: 9, showParticles: false });
    return false;
  }
  if (!comum(e, "sono")) {
    if (forte(e) && postura) addPostureExt(e, postura);
    return false;
  }
  e.addEffect("slowness", ticks, { amplifier: 9, showParticles: false });
  e.addEffect("weakness", ticks, { amplifier: 9, showParticles: false });
  prende(e, "sono", ticks);
  return true;
}

/** os comuns largam o que faziam e andam até `ponto` */
export function atrai(p: Player, e: Entity, ponto: Vector3, ticks: number, postura = 0): boolean {
  if (!alive(e) || !living(e)) return false;
  if (e.typeId === "minecraft:player") {
    if (podeFerir(p, e)) efeitoHostil(e, "nausea", ticks, { showParticles: false });
    return false;
  }
  if (!comum(e, "atrai")) {
    if (forte(e) && postura) addPostureExt(e, postura);
    return false;
  }
  e.addEffect("slowness", ticks, { amplifier: 1, showParticles: false });
  e.addEffect("weakness", ticks, { amplifier: 4, showParticles: false });
  prende(e, "atrai", ticks, { ...ponto });
  return true;
}

function solta(id: string) {
  const x = presos.get(id);
  if (!x) return;
  presos.delete(id);
  try {
    if (x.tipo !== "sono" || !alive(x.e)) return;
    x.e.removeEffect("slowness");
    x.e.removeEffect("weakness");
  } catch {}
}

// ---------------- elos da Harpa ----------------
interface Elo {
  dono: Player;
  membros: Entity[];
  ate: number;
  pendente: Map<string, number>;
}
const elos = new Map<string, Elo>();
/** golpe repassado pelo elo não volta a ser repassado */
const eco = new Map<string, number>();

/** liga os inimigos: o que um sofre, parte vai dividida para os outros; um elo novo desfaz o anterior */
export function liga(dono: Player, membros: Entity[], dura = ELO.dura) {
  elos.set(dono.id, { dono, membros, ate: now() + dura, pendente: new Map() });
  for (let i = 1; i < membros.length; i++) corda(dono.dimension, up(membros[i - 1].location, 1), up(membros[i].location, 1));
}

function repassa(x: Elo) {
  for (const m of x.membros) {
    const d = x.pendente.get(m.id);
    if (!d || !alive(m) || !living(m) || !x.dono.isValid || dormindo(m) || !podeFerir(x.dono, m)) continue;
    eco.set(m.id, now());
    if (dealDamage(m, d, x.dono, "magic", "tempestade", true)) semEmpurrao(m);
    corda(m.dimension, up(x.dono.location, 1.2), up(m.location, 1));
  }
  x.pendente.clear();
}

function passo() {
  const t = now();
  for (const [id, x] of presos) {
    try {
      if (t >= x.ate || !alive(x.e) || !living(x.e)) {
        solta(id);
        continue;
      }
      if (x.tipo === "sono" && t % 20 < 2) fx(x.e.dimension, "fendas:twinkle", up(x.e.location, 2), { color: COL.arcano, count: 1, size: 0.3, life: 0.6 });
      if (x.tipo !== "atrai" || distXZ(x.e.location, x.ponto!) <= 1.5) continue;
      const d = norm({ ...sub(x.ponto!, x.e.location), y: 0 });
      x.e.lookAt?.(up(x.ponto!, 1));
      x.e.applyImpulse({ x: d.x * 0.09, y: 0, z: d.z * 0.09 });
    } catch (e) {
      log("bardo: controle", String(e));
      presos.delete(id);
    }
  }
  for (const [id, x] of elos) {
    if (!x.dono.isValid || t >= x.ate) {
      elos.delete(id);
      continue;
    }
    if (t % ELO.cada < 2) repassa(x);
  }
  if (t % 200 < 2) {
    for (const [k, ate] of imunes) if (t >= ate) imunes.delete(k);
    eco.clear();
  }
}

export function limpaControle(dono: string) {
  elos.delete(dono);
}

world.afterEvents.worldLoad.subscribe(() => {
  system.runInterval(passo, 2);
  world.afterEvents.entityHurt.subscribe((ev) => {
    const e = ev.hurtEntity;
    const x = presos.get(e.id);
    if (x?.tipo === "sono" && now() > x.desde + 3) solta(e.id);
    if (!elos.size || now() - (eco.get(e.id) ?? -9) <= 1) return;
    for (const elo of elos.values()) {
      if (!elo.membros.some((m) => m.id === e.id)) continue;
      const outros = elo.membros.filter((m) => m.id !== e.id && alive(m) && living(m));
      for (const m of outros) elo.pendente.set(m.id, (elo.pendente.get(m.id) ?? 0) + (danoDe(ev) * ELO.parte) / outros.length);
    }
  });
  world.afterEvents.playerLeave.subscribe((ev) => limpaControle(ev.playerId));
  world.afterEvents.entityDie.subscribe((ev) => ev.deadEntity.typeId === "minecraft:player" && limpaControle(ev.deadEntity.id));
  world.afterEvents.playerDimensionChange.subscribe((ev) => limpaControle(ev.player.id));
});

export const controleTeste = { presos, imunes, elos };
