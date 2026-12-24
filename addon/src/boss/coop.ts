/**
 * Chefes em grupo (0.13.49). O dano de um grupo cresce uns 100% por pessoa; com +50% de vida, quatro jogadores acabavam em 60% do tempo,
 * com o chefe sempre abalado e preso a quem estivesse mais perto. Aqui: mais vida, mais postura e alvos que mudam. O dano dele não muda,
 * e para quem joga sozinho tudo fica igual.
 */
import { Entity, Player } from "@minecraft/server";
import { hurtHooks } from "../combat/combat";
import { distXZ, log, now, rand } from "../core/util";

export const COOP = { vida: 0.85, postura: 0.6 };
export const vidaDoGrupo = (n: number) => 1 + COOP.vida * (Math.max(1, n) - 1);
const posturaDoGrupo = (n: number) => 1 + COOP.postura * (Math.max(1, n) - 1);

/**
 * Ajusta o chefe ao grupo. Pode ser chamado no meio da luta: `fendas:hpmul` divide o dano recebido, então a fração da barra não pula.
 * Só cresce: quem morre ou foge não enfraquece o chefe para os outros. A luta que recomeça nasce com a conta nova.
 */
export function ajustaGrupo(e: Entity, n: number) {
  const antes = Number(e.getDynamicProperty("fendas:grupo") ?? 1);
  if (n <= antes) return;
  const hp = Number(e.getDynamicProperty("fendas:hpmul") ?? 1);
  const post = Number(e.getDynamicProperty("fendas:postmax") ?? 100);
  e.setDynamicProperty("fendas:hpmul", (hp * vidaDoGrupo(n)) / vidaDoGrupo(antes));
  e.setDynamicProperty("fendas:postmax", (post * posturaDoGrupo(n)) / posturaDoGrupo(antes));
  e.setDynamicProperty("fendas:grupo", n);
  log("chefe em grupo:", e.typeId, `${antes} > ${n}`);
}

// quem mais feriu cada chefe há pouco: chefe -> jogador -> [dano, quando]
const feriu = new Map<string, Map<string, [number, number]>>();
const MEIA = 100; // a cada 5 s, metade é esquecida
const lembrado = (v: [number, number] | undefined) => (v ? v[0] * 0.5 ** ((now() - v[1]) / MEIA) : 0);
hurtHooks.push((ev) => {
  const p = ev.damageSource.damagingEntity;
  if (!p || p.typeId !== "minecraft:player" || ev.hurtEntity.getDynamicProperty("fendas:grupo") === undefined) return;
  const m = feriu.get(ev.hurtEntity.id) ?? new Map<string, [number, number]>();
  m.set(p.id, [lembrado(m.get(p.id)) + ev.damage, now()]);
  feriu.set(ev.hurtEntity.id, m);
});
export const esqueceChefe = (id: string) => void feriu.delete(id);

/** de quem é a vez: sozinho, sempre o mais perto; em grupo, sorteio que pesa quem está perto, quem mais fere e quem não foi o último */
export function alvoDaVez(e: Entity, perto: Player[], ultimo?: string): Player | undefined {
  if (perto.length < 2) return perto[0];
  const m = feriu.get(e.id);
  const danos = perto.map((p) => lembrado(m?.get(p.id)));
  const soma = danos.reduce((a, b) => a + b, 0) || 1;
  const menor = Math.min(...perto.map((p) => distXZ(p.location, e.location)));
  const pesos = perto.map((p, i) => 1 + (distXZ(p.location, e.location) <= menor + 0.1 ? 1 : 0) + (1.5 * danos[i]) / soma + (p.id === ultimo ? 0 : 0.8));
  let r = rand.next() * pesos.reduce((a, b) => a + b, 0);
  for (let i = 0; i < perto.length; i++) if ((r -= pesos[i]) <= 0) return perto[i];
  return perto[0];
}
