/**
 * Combate à distância (0.13.30).
 * Arcos: a flecha é a do jogo; com a mira presa ela parte para o alvo e corrige de leve no ar (inclusive a do arco comum).
 * Armas de fogo: acertam na hora, gastam munição e recarregam; trocar de arma ou esquivar interrompe a recarga.
 */
import { Entity, EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { enemiesAlong, rayReach } from "../classes/abilities";
import { weaponMult } from "../build/scaling";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { RGBA, add, dealDamage, enemiesNear, fx, line, living, log, mul, norm, now, sound, sub, up } from "../core/util";
import { vfx, voa } from "../core/vfx";
import { playAct } from "./anim";
import { addPostureExt, hurtHooks } from "./combat";
import { mao } from "./golpes";
import { aimDir, lockTarget } from "./lockon";
import { exhausted, getRT, spendSt, naVassoura } from "./state";
import { TIROS, Tiro, danoFlecha, maoQuente, mirando } from "./tiro_dados";

const FOGO: RGBA = [1, 0.72, 0.3, 1];
const FUMO: RGBA = [0.72, 0.7, 0.66, 0.7];
const RAIO: RGBA = [1, 0.92, 0.45, 1];
const LUZ: RGBA = [1, 0.86, 0.5, 1];
const corDe = (T: Tiro) => (T.tipo === "sagrado" ? LUZ : T.tipo ? RAIO : FOGO);
const PENA: RGBA = [0.86, 0.95, 1, 1];

const nivel = (it: ItemStack | undefined, id: string) => {
  try {
    return it?.getComponent("minecraft:enchantable")?.getEnchantment(id)?.level ?? 0;
  } catch {
    return 0;
  }
};
const criativo = (p: Player) => p.getGameMode() === GameMode.Creative;
const aviso = (p: Player, t: string) => {
  try {
    p.onScreenDisplay.setActionBar(t);
  } catch {}
};
const meio = (e: Entity): Vector3 => {
  try {
    return { ...e.location, y: (e.location.y + e.getHeadLocation().y) / 2 + 0.3 };
  } catch {
    return up(e.location, 1);
  }
};

/** tira até `n` itens do inventário; devolve quantos saíram */
function tira(p: Player, id: string, n: number): number {
  const inv = p.getComponent("minecraft:inventory")?.container;
  let falta = n;
  for (let i = 0; inv && i < inv.size && falta > 0; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== id) continue;
    const k = Math.min(falta, it.amount);
    falta -= k;
    if (it.amount > k) {
      it.amount -= k;
      inv.setItem(i, it);
    } else inv.setItem(i, undefined);
  }
  return n - falta;
}
function tem(p: Player, id: string): boolean {
  const inv = p.getComponent("minecraft:inventory")?.container;
  for (let i = 0; inv && i < inv.size; i++) if (inv.getItem(i)?.typeId === id) return true;
  return false;
}
function gastaUso(p: Player) {
  const it = mao(p);
  const dur = it?.getComponent("minecraft:durability");
  if (!it || !dur || criativo(p) || Math.random() >= 1 / (1 + nivel(it, "unbreaking"))) return;
  const quebrou = dur.damage + 1 >= dur.maxDurability;
  if (!quebrou) dur.damage += 1;
  p.getComponent("minecraft:equippable")?.setEquipment(EquipmentSlot.Mainhand, quebrou ? undefined : it);
  if (quebrou) sound(p.dimension, "random.break", p.location, 1, 1);
}

// ======================= flechas guiadas =======================
const guiadas = new Map<string, { e: Entity; alvo: Entity; ate: number; v: number }>();
/** a flecha parte para onde o alvo vai estar */
export function guia(e: Entity, alvo: Entity, v: number) {
  const pr = e.getComponent("minecraft:projectile");
  if (!pr) return;
  const m = meio(alvo);
  const t = Math.min(15, Math.hypot(m.x - e.location.x, m.y - e.location.y, m.z - e.location.z) / v);
  let q = m;
  try {
    const w = alvo.getVelocity();
    q = { x: m.x + w.x * t, y: m.y, z: m.z + w.z * t };
  } catch {}
  pr.gravity = 0;
  pr.shoot(mul(norm(sub(q, e.location)), v), { uncertainty: 0 });
  guiadas.set(e.id, { e, alvo, ate: now() + 40, v });
}
function voo() {
  for (const [id, g] of guiadas) {
    try {
      if (!g.e.isValid || !living(g.alvo) || now() > g.ate) {
        if (g.e.isValid) g.e.getComponent("minecraft:projectile")!.gravity = 0.05;
        guiadas.delete(id);
        continue;
      }
      const v = g.e.getVelocity();
      if (Math.hypot(v.x, v.y, v.z) < 0.3) {
        guiadas.delete(id); // cravou
        continue;
      }
      const d = norm(add(mul(norm(v), 0.65), mul(norm(sub(meio(g.alvo), g.e.location)), 0.35)));
      g.e.clearVelocity();
      g.e.applyImpulse(mul(d, g.v));
      fx(g.e.dimension, "fendas:mote", g.e.location, { color: PENA, size: 0.07, life: 0.3, speed: 0 });
    } catch {
      guiadas.delete(id);
    }
  }
}

// ======================= arcos do mod =======================
const puxando = new Map<string, { t0: number; id: string; cheio?: boolean }>();
function comecaPuxar(p: Player, id: string) {
  if (p.isSneaking) return; // agachado, o clique é da técnica
  if (!criativo(p) && !nivel(mao(p), "infinity") && !tem(p, "minecraft:arrow")) return aviso(p, "§cSem flechas.");
  if (exhausted(p) || now() < getRT(p).livreEm) return;
  puxando.set(p.id, { t0: now(), id });
  playAct(p, "ar_puxa");
  sound(p.dimension, "crossbow.loading.start", p.location, 0.5, 1.3);
}
/** `forca` de 0 a 1: quanto a corda foi puxada */
export function soltaFlecha(p: Player, id: string, forca: number): Entity | undefined {
  const T = TIROS[id];
  const it = mao(p);
  if (!T?.puxa || it?.typeId !== id || forca < 0.25) return undefined;
  if (!criativo(p) && !nivel(it, "infinity") && !tira(p, "minecraft:arrow", 1)) return undefined;
  spendSt(p, T.st * forca);
  const dim = p.dimension;
  const dir = aimDir(p);
  const o = add(p.getHeadLocation(), add(mul(dir, 0.9), { x: 0, y: -0.1, z: 0 }));
  const e = dim.spawnEntity("minecraft:arrow", o);
  const pr = e.getComponent("minecraft:projectile")!;
  pr.owner = p;
  const v = T.vel! * (0.45 + 0.55 * forca);
  if (danoFlecha.size > 300) danoFlecha.clear();
  danoFlecha.set(e.id, T.dano * forca ** 1.4 * (1 + 0.15 * nivel(it, "power")));
  if (nivel(it, "flame")) e.setOnFire(20, false);
  const alvo = lockTarget(p);
  if (alvo && living(alvo)) guia(e, alvo, v);
  else pr.shoot(mul(dir, v), { uncertainty: 0 });
  playAct(p, "ar_solta");
  sound(dim, "random.bow", o, 1, T.puxa > 20 ? 0.75 : 1.25);
  if (forca >= 1) {
    fx(dim, "fendas:streak", add(o, mul(dir, 1.2)), { color: PENA, dir, radius: 1.8, size: 0.1, life: 0.18 });
    if (T.puxa > 20) vfx(dim, "onda_aco", o, dir, { tam: 0.35 });
  }
  gastaUso(p);
  return e;
}
function acabaPuxar(p: Player) {
  const x = puxando.get(p.id);
  if (!x) return;
  puxando.delete(p.id);
  soltaFlecha(p, x.id, Math.min(1, (now() - x.t0) / TIROS[x.id].puxa!));
}

// ======================= armas de fogo =======================
const carga = new Map<string, number>(); // jogador|arma -> tiros prontos
const recarga = new Map<string, { id: string; fim: number }>();
const proximo = new Map<string, number>();
const gatilho = new Map<string, string>(); // segurando uma arma automática
const seguidos = new Map<string, { t: number; soma: number }>();
const k = (p: Player, id: string) => p.id + "|" + id;
export const tiroTeste = { carga, recarga, k };

function pontos(p: Player, id: string, T: Tiro) {
  const n = carga.get(k(p, id)) ?? 0;
  aviso(p, T.pente! > 6 ? `§e${n}§7/${T.pente}` : "§e" + "●".repeat(n) + "§8" + "○".repeat(T.pente! - n));
}
/** multiplicadores do tempo de recarga (armaduras) */
export const ritmoDaRecarga: ((p: Player) => number)[] = [];
/** chamado a cada tiro das armas de fogo */
export const aoAtirar: ((p: Player) => void)[] = [];
/** põe uma bala na arma que está na mão, sem gastar munição */
export function ganhaBala(p: Player) {
  const id = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? "";
  const T = TIROS[id];
  if (!T?.pente) return;
  const n = carga.get(k(p, id)) ?? 0;
  if (n >= T.pente) return;
  carga.set(k(p, id), n + 1);
  pontos(p, id, T);
}
function recarrega(p: Player, id: string) {
  const T = TIROS[id];
  if (recarga.has(p.id) || (carga.get(k(p, id)) ?? 0) >= T.pente!) return;
  if (!criativo(p) && !tem(p, T.municao!)) return aviso(p, T.municao!.includes("celula") ? "§cSem Células de Raio." : "§cSem Balas de Chumbo.");
  // os Forjados conhecem o mecanismo por dentro
  const t = Math.round(T.recarga! * (getData(p).race === "forjado" ? 0.75 : 1) * ritmoDaRecarga.reduce((a, f) => a * f(p), 1));
  recarga.set(p.id, { id, fim: now() + t });
  playAct(p, T.pf === "p" ? "p_recarga" : "g_recarga");
  sound(p.dimension, "crossbow.loading.start", p.location, 0.8, 0.8);
  aviso(p, "§7Recarregando...");
}
function acabaRecarga(p: Player, id: string) {
  const T = TIROS[id];
  const falta = T.pente! - (carga.get(k(p, id)) ?? 0);
  const quer = Math.ceil(falta / T.rende!);
  const veio = criativo(p) ? quer : tira(p, T.municao!, quer);
  if (!veio) return;
  carga.set(k(p, id), Math.min(T.pente!, (carga.get(k(p, id)) ?? 0) + Math.max(1, Math.floor(veio * T.rende!))));
  sound(p.dimension, "crossbow.loading.end", p.location, 0.9, 1);
  if (T.tipo === "tempestade") fx(p.dimension, "fendas:converge", up(p.location, 1.3), { color: RAIO, radius: 1, life: 0.2, count: 14 });
  pontos(p, id, T);
}
function acerta(p: Player, e: Entity, d: number, T: Tiro, dir: Vector3, empurrao: number) {
  let total = d;
  if (T.auto) {
    // por meio segundo o jogo só deixa passar o que exceder o último dano: cada bala manda a soma até ali
    const s = seguidos.get(e.id);
    const q = s && now() - s.t < 10 ? s : { t: now(), soma: 0 };
    q.soma += d;
    total = q.soma;
    if (seguidos.size > 200) seguidos.clear();
    seguidos.set(e.id, q);
  }
  if (!dealDamage(e, total, p, "magic", T.tipo ?? "distancia")) return;
  if (!living(e)) return;
  addPostureExt(e, T.postura);
  try {
    if (empurrao) e.applyKnockback({ x: dir.x * empurrao, z: dir.z * empurrao }, 0.15 * empurrao);
    else e.clearVelocity();
  } catch {}
}
const quando = (t: number, f: () => void) => void (t > 0 ? system.runTimeout(f, t) : f());
/** puxa o gatilho; devolve true se saiu tiro */
export function dispara(p: Player, id: string): boolean {
  const T = TIROS[id];
  if (!T?.municao || naVassoura(p) || now() < (proximo.get(p.id) ?? 0) || now() < getRT(p).livreEm) return false;
  if (exhausted(p)) {
    aviso(p, "§cSem fôlego!");
    return false;
  }
  if (recarga.get(p.id)?.id === id) return false;
  const n = carga.get(k(p, id)) ?? 0;
  if (n <= 0) {
    recarrega(p, id);
    return false;
  }
  carga.set(k(p, id), n - 1);
  for (const f of aoAtirar) f(p);
  proximo.set(p.id, now() + T.ritmo!);
  mirando.set(p.id, now() + 50);
  getRT(p).lastCombat = now();
  spendSt(p, T.st);
  const it = mao(p);
  const dim = p.dimension;
  const dir = aimDir(p);
  const olho = p.getHeadLocation();
  const d = T.dano * weaponMult(p, it) * (1 + 0.1 * nivel(it, "power")) * (now() < (maoQuente.get(p.id) ?? 0) ? 1.3 : 1);
  const L = rayReach(p, olho, dir, T.alcance!);
  // a boca do cano fica à direita e abaixo do olho
  const boca = add(olho, { x: dir.x * 1.3 - dir.z * 0.25, y: dir.y * 1.3 - 0.22, z: dir.z * 1.3 + dir.x * 0.25 });
  let fim = L;
  if (T.cone) {
    for (const e of enemiesNear(dim, p.location, T.alcance!, p)) {
      const v = sub(meio(e), olho);
      const l = Math.hypot(v.x, v.y, v.z) || 1;
      if (l > 1.5 && (v.x * dir.x + v.y * dir.y + v.z * dir.z) / l < T.cone) continue;
      if (rayReach(p, olho, mul(v, 1 / l), l) < l - 1) continue; // atrás da parede
      acerta(p, e, d * (1 - 0.7 * Math.min(1, l / T.alcance!)), T, dir, 1.6 * (1 - l / T.alcance!) + 0.3);
      fx(dim, "fendas:burst", meio(e), { color: FOGO, count: 14, speed: 6, size: 0.08 });
    }
    for (let i = 0; i < 9; i++) {
      const r = () => (Math.random() - 0.5) * 0.75;
      const q = norm({ x: dir.x + r(), y: dir.y + r() * 0.6, z: dir.z + r() });
      voa(dim, "estilha", boca, add(boca, mul(q, rayReach(p, olho, q, T.alcance!))));
    }
    vfx(dim, "onda_aco", boca, dir, { tam: 0.55 });
  } else {
    const dist = (e: Entity) => Math.hypot(e.location.x - olho.x, e.location.z - olho.z);
    let alvos = enemiesAlong(dim, olho, dir, L, 0.55, p).sort((a, b) => dist(a) - dist(b));
    if (!T.atravessa) alvos = alvos.slice(0, 1);
    if (alvos.length && !T.atravessa) fim = Math.min(L, dist(alvos[0]));
    const ponta = add(olho, mul(dir, fim));
    const tipo = T.tipo === "sagrado" ? "virote" : T.tipo ? "raio" : "bala";
    const chega = voa(dim, tipo, boca, ponta, T.auto ? 0.8 : 1);
    // o dano sai quando o projétil passa pelo inimigo; o virote do Órgão é o único lento o bastante para se notar
    for (const e of alvos)
      quando(Math.round(chega * Math.min(1, dist(e) / Math.max(1, fim))), () => {
        if (!p.isValid || !living(e)) return;
        acerta(p, e, d, T, dir, T.auto ? 0 : 0.5);
        fx(dim, "fendas:burst", meio(e), { color: corDe(T), count: T.auto ? 5 : 16, speed: 6, size: 0.08 });
        if (T.tipo === "sagrado") vfx(dim, "onda_ouro", meio(e), dir, { tam: 0.45 });
      });
    if (tipo === "virote") {
      // rastro que acende conforme ele passa
      for (let t = 1; t <= chega; t++) quando(t, () => fx(dim, "fendas:mote", add(boca, mul(sub(ponta, boca), t / chega)), { color: LUZ, count: 3, size: 0.1, life: 0.6, speed: 0.4 }));
      vfx(dim, "onda_ouro", boca, dir, { tam: 0.4 });
    }
    if (!alvos.length && fim < T.alcance! - 0.5) quando(chega, () => fx(dim, "fendas:burst", ponta, { color: T.tipo ? corDe(T) : FUMO, count: T.tipo ? 14 : 7, speed: 3, size: 0.07 }));
  }
  // clarão, fumaça, estampido
  fx(dim, "fendas:burst", boca, { color: corDe(T), count: T.auto ? 4 : 14, speed: 5, size: 0.09 });
  if (!T.tipo && (!T.auto || n % 3 === 0)) fx(dim, "fendas:smoke", add(boca, mul(dir, 0.4)), { color: FUMO, count: T.auto ? 2 : 9, radius: 0.25, size: 0.4, speed: 0.6 });
  if (!T.auto || n % 3 === 0) flash(dim, boca, 13, 2);
  if (T.tipo === "sagrado") {
    // cada tubo tem a sua nota: a carga inteira sobe a escala
    const nota = [1, 1.26, 1.5, 1.68, 2][(T.pente! - n) % 5];
    for (const [s, v] of [["note.flute", 1], ["note.harp", 0.8], ["note.didgeridoo", 0.8]] as [string, number][]) sound(dim, s, boca, v, nota);
  } else if (T.tipo) sound(dim, "ambient.weather.lightning.impact", boca, 0.35, 1.9);
  sound(dim, T.auto ? "random.explode" : "firework.large_blast", boca, T.auto ? 0.22 : 1, T.auto ? 2 : T.cone ? 0.6 : T.pf === "p" ? 1.3 : 0.85);
  if (!T.auto) sound(dim, "random.explode", boca, 0.45, T.cone ? 1.1 : 1.6);
  if (!T.auto || n % 3 === 0) playAct(p, T.pf === "p" ? "p_tiro" : T.cone ? "b_tiro" : T.tipo === "sagrado" ? "o_tiro" : "g_tiro");
  if (T.cone)
    try {
      p.applyKnockback({ x: -dir.x * 0.6, z: -dir.z * 0.6 }, 0.1); // coice
    } catch {}
  gastaUso(p);
  pontos(p, id, T);
  return true;
}

// ======================= Olho do Falcão (Cinza) =======================
export const olhoFalcao = new Map<string, { ate: number; n: number }>();
hurtHooks.push((ev) => {
  if (ev.damageSource.cause !== EntityDamageCause.projectile) return;
  const o = olhoFalcao.get(ev.damageSource.damagingEntity?.id ?? "");
  if (!o || now() > o.ate || o.n <= 0) return;
  o.n--;
  ev.damage *= 1.5;
  const alvo = ev.hurtEntity;
  system.run(() => {
    if (!alvo.isValid) return;
    vfx(alvo.dimension, "estrela", alvo.location, { x: 0, y: 0, z: 1 }, { tam: 0.8 });
    sound(alvo.dimension, "block.amethyst_block.chime", alvo.location, 1, 1.5);
  });
});

export function startDistancia() {
  world.afterEvents.itemStartUse.subscribe((ev) => {
    const T = TIROS[ev.itemStack?.typeId ?? ""];
    if (T?.puxa) comecaPuxar(ev.source, ev.itemStack.typeId);
    else if (T?.auto && !ev.source.isSneaking) gatilho.set(ev.source.id, ev.itemStack.typeId);
  });
  // soltar dispara os dois eventos: acabaPuxar só age na primeira vez
  const fim = (p: Player) => (acabaPuxar(p), void gatilho.delete(p.id));
  world.afterEvents.itemReleaseUse.subscribe((ev) => fim(ev.source));
  world.afterEvents.itemStopUse.subscribe((ev) => fim(ev.source));
  // arco comum e besta: com a mira presa, a flecha vai no alvo
  world.afterEvents.entitySpawn.subscribe((ev) => {
    const e = ev.entity;
    try {
      if (e.typeId !== "minecraft:arrow" || danoFlecha.has(e.id)) return;
      const dono = e.getComponent("minecraft:projectile")?.owner;
      if (dono?.typeId !== "minecraft:player") return;
      playAct(dono, "ar_solta");
      const alvo = lockTarget(dono as Player);
      if (!alvo || !living(alvo)) return;
      const v = e.getVelocity();
      const s = Math.hypot(v.x, v.y, v.z);
      if (s > 0.3) guia(e, alvo, s);
    } catch {}
  });
  world.afterEvents.playerLeave.subscribe((ev) => {
    for (const m of [puxando, recarga, proximo, gatilho, mirando, maoQuente, olhoFalcao]) m.delete(ev.playerId);
    for (const c of [...carga.keys()]) if (c.startsWith(ev.playerId + "|")) carga.delete(c);
  });
  system.runInterval(() => {
    const t = now();
    voo();
    for (const p of world.getAllPlayers()) {
      try {
        const id = mao(p)?.typeId ?? "";
        const T = TIROS[id];
        const x = puxando.get(p.id);
        if (x) {
          if (x.id !== id || getRT(p).folegoEm > 0) puxando.delete(p.id);
          else {
            mirando.set(p.id, t + 6);
            if (!x.cheio && t - x.t0 >= T.puxa!) {
              x.cheio = true;
              sound(p.dimension, "random.click", p.location, 0.4, 1.6);
              fx(p.dimension, "fendas:twinkle", add(p.getHeadLocation(), mul(aimDir(p), 1.1)), { color: PENA, count: 2, size: 0.12, life: 0.25 });
            }
          }
        }
        const r = recarga.get(p.id);
        if (r) {
          if (r.id !== id || t < getRT(p).dodgeUntil) recarga.delete(p.id);
          else if (t >= r.fim) {
            recarga.delete(p.id);
            acabaRecarga(p, id);
          }
        } else if (T?.municao && t === (proximo.get(p.id) ?? -1) && !(carga.get(k(p, id)) ?? 0) && (criativo(p) || tem(p, T.municao))) recarrega(p, id); // acabou: recarrega sozinho
        if (gatilho.get(p.id) && gatilho.get(p.id) === id) dispara(p, id);
      } catch (e) {
        log("combate à distância falhou", String(e));
      }
    }
  }, 1);
}
