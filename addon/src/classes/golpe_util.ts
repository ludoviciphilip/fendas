/** Ajudantes das técnicas de arma (proprias.ts e cinzas.ts) */
import { Block, Dimension, Entity, Player, Vector3, system } from "@minecraft/server";
import { addPostureExt } from "../combat/combat";
import { aimDir, lockTarget } from "../combat/lockon";
import { getRT } from "../combat/state";
import { podeMover } from "../combat/pvp";
import { altura, alturaVista } from "../core/altura";
import { RGBA, dealDamage, enemiesNear, living, log, norm, now, sub } from "../core/util";

export const TAU = Math.PI * 2;

export const em = (o: Vector3, x: number, y: number, z: number): Vector3 => ({ x: o.x + x, y: o.y + y, z: o.z + z });
export const roda = (o: Vector3, a: number, r: number, y = 0) => em(o, Math.cos(a) * r, y, Math.sin(a) * r);
export const clara = (c: RGBA, a: number): RGBA => [c[0], c[1], c[2], a];

/** agenda um passo; um erro num efeito não derruba o resto da técnica */
export const depois = (p: Player, t: number, f: () => void) =>
  void system.runTimeout(() => {
    if (!p.isValid) return;
    try {
      f();
    } catch (e) {
      log("técnica própria falhou", String(e));
    }
  }, t);

/** altura do chão perto de `q`: sobe degraus e desce encostas até `fundo` blocos; neve fina, laje e mato contam pelo que são */
export function chao(dim: Dimension, q: Vector3, fundo = 4): Vector3 {
  for (let y = 2; y >= -fundo; y--) {
    try {
      const b = dim.getBlock({ x: Math.floor(q.x), y: Math.floor(q.y) + y, z: Math.floor(q.z) });
      const h = b && !b.isLiquid ? alturaVista(b) : 0;
      const cima = b?.above();
      if (h > 0 && cima && !cima.isLiquid && altura(cima) === 0 && (h < 1 || alturaVista(cima) === 0)) return { x: q.x, y: b!.location.y + h + 0.05, z: q.z };
    } catch {
      break;
    }
  }
  return { ...q };
}
/** direção no plano: alvo travado primeiro; sem ele, o inimigo mais perto à frente da mira; por fim, a própria mira */
export function rumo(p: Player): { dir: Vector3; alvo?: Entity } {
  const t = lockTarget(p);
  if (t && living(t)) {
    const d = sub(t.location, p.location);
    if (Math.hypot(d.x, d.z) > 0.1) return { dir: norm({ x: d.x, y: 0, z: d.z }), alvo: t };
  }
  const a = aimDir(p);
  const mira = norm({ x: a.x, y: 0, z: a.z });
  let melhor: Entity | undefined;
  let perto = 10;
  // inimigo tem a vez; outro jogador só se não houver nenhum
  const perto2 = enemiesNear(p.dimension, p.location, 10, p);
  const bichos = perto2.filter((e) => e.typeId !== "minecraft:player");
  for (const e of bichos.length ? bichos : perto2) {
    const d = sub(e.location, p.location);
    const L = Math.hypot(d.x, d.z);
    if (!living(e) || L < 0.1 || L >= perto || Math.abs(d.y) > 4 || (d.x * mira.x + d.z * mira.z) / L < 0.8) continue;
    melhor = e;
    perto = L;
  }
  if (!melhor) return { dir: mira };
  const d = sub(melhor.location, p.location);
  return { dir: norm({ x: d.x, y: 0, z: d.z }), alvo: melhor };
}
export function empurra(e: Entity, dir: Vector3, forca: number, alto: number) {
  try {
    if (!podeMover(e)) return;
    e.applyKnockback({ x: dir.x * forca, z: dir.z * forca }, alto);
  } catch {}
}
export function fere(p: Player, e: Entity, dano: number, postura: number) {
  if (!dealDamage(e, dano, p)) return false;
  addPostureExt(e, postura);
  return true;
}
/** segura outros golpes até a técnica acabar */
export const ocupa = (p: Player, ticks: number) => void (getRT(p).livreEm = now() + ticks);
