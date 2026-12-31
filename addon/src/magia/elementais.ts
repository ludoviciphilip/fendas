/**
 * Elementais com ideia própria (0.15.52). Cada magia faz uma coisa sozinha depois de lançada e conversa com as outras pelos
 * estados (estados.ts). Todos os números delas moram em `EL`; o golpe de partida continua em SKILLS.
 * Nada aqui põe bloco no mundo nem quebra construção.
 */
import { Entity, EntityDamageCause, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { flash, lightAt } from "../core/light";
import type { Vfx } from "../core/vfx";
import { danoDe, causaDe, add, alive, dealDamage, dist, enemiesNear, fx, isEnemy, living, log, mul, norm, now, playersNear, sound, sub, up, vidaExtra } from "../core/util";
import { escalaArea } from "./ajustes";
import { aponta, move, solto, tira } from "./efeitos";
import { forte, retira, tem } from "./estados";
import { alcanca, pulso, toca } from "./formas";
import { guardaCarga } from "./passivas";
import { raioBloco } from "../core/raio";

/** dano em vezes o golpe de partida da magia; tempos em ticks; distâncias em blocos */
export const EL = {
  /** quem perde menos que isto (em vezes o golpe da magia) não "bateu de verdade": fogo, veneno e chuva não contam */
  brasa: { chao: 400, presa: 120, pulo: 3.5, voo: 8, estouro: [3, 5, 7.5, 10], minimo: 0.6 },
  labareda: { perto: 3, mult: 2, empurra: 1.1 },
  muralha: { empurra: 1.1 },
  rajada: { aquece: 60, cresce: 3, mult: 2 },
  lanca: { dura: 160, estilhaco: 1.2, roda: 0.4, minimo: 0.3, porJogador: 3 },
  prisao: { dura: 80, forte: 0.7, racha: 0.35, quebrada: 2.6 },
  jato: { estouro: 5 },
  corrente: { max: 10, porCarga: 1 },
  mare: { minimo: 20, cheia: 80, de: 2, ate: 6, longe: 12, vel: 0.7 },
  jatoDagua: { baque: 1.4, parede: 3, paredeForte: 1.5 },
  meteoro: { queda: 30, guia: 0.45, cheio: 1.6, mult: 3 },
  raio: { conduz: 1.5, desvio: 0.75, extras: 2 },
  tempestade: { grande: 3.5 },
  trilha: { raio: 3.5 },
};
/** o jogo descarta um golpe menor dentro de meio segundo do anterior: o segundo golpe espera */
const DEPOIS = 11;
const vale = (p: Player, e: Entity) => p.isValid && alive(e) && living(e);
const peito = (e: Entity) => up(e.location, 1);

// ---------------- "bateram nele" ----------------
type Ouvinte = (dano: number) => void;
const ouvintes = new Map<string, Set<Ouvinte>>();
const PARADOS = new Set<string>([EntityDamageCause.fire, EntityDamageCause.fireTick, EntityDamageCause.lava, EntityDamageCause.wither, EntityDamageCause.drowning]);
/** chama `f` a cada golpe de jogador em `e`, com o dano já na escala da vida que se vê; devolve quem desliga */
function aoApanhar(e: Entity, f: Ouvinte): () => void {
  const id = e.id;
  let s = ouvintes.get(id);
  if (!s) ouvintes.set(id, (s = new Set()));
  s.add(f);
  return () => {
    s!.delete(f);
    if (!s!.size && ouvintes.get(id) === s) ouvintes.delete(id);
  };
}
world.afterEvents.entityHurt.subscribe((ev) => {
  const s = ouvintes.get(ev.hurtEntity.id);
  if (!s || ev.damageSource.damagingEntity?.typeId !== "minecraft:player" || PARADOS.has(causaDe(ev))) return;
  const dano = danoDe(ev) * vidaExtra(ev.hurtEntity);
  for (const f of [...s])
    try {
      f(dano);
    } catch (x) {
      log("elemental: reação ao golpe falhou", String(x));
    }
});

/** um desenho preso no corpo de alguém: `vai` leva a cada passo, `fim` tira */
function preso(qual: Vfx, e: Entity, alto: number, tam = 1) {
  const jogador = e.typeId === "minecraft:player";
  if (jogador) [alto, tam] = [0.2, tam * 0.6];
  let d = solto(e.dimension, qual, up(e.location, alto), tam);
  return {
    vai: () => {
      if (alive(e)) move(d, up(e.location, alto));
    },
    troca: (q: Vfx, t = tam) => {
      tira(d);
      if (alive(e)) d = solto(e.dimension, q, up(e.location, alto), jogador ? t * 0.6 : t);
    },
    fim: () => tira(d),
  };
}
/** passo a cada 2 ticks sem gastar lugar de efeito (são marcas presas em alguém) */
function marcado(passo: (t: number) => boolean, fim: () => void) {
  let t = 0;
  const id = system.runInterval(() => {
    t += 2;
    let segue = false;
    try {
      segue = passo(t);
    } catch (x) {
      log("elemental: marca falhou", String(x));
    }
    if (segue) return;
    system.clearRun(id);
    fim();
  }, 2);
}

// ======================= BRASA QUE GRUDA =======================
export interface Brasa {
  preso?: Entity;
  nivel: number;
}
export const brasas = new Set<Brasa>();
/**
 * A brasa cai em `c`. Em cima de um inimigo, gruda na hora; no chão, fica de tocaia e pula no primeiro que passar.
 * Grudada, cada golpe de verdade a alimenta; no terceiro, ou ao fim do tempo, estoura. Água a apaga.
 */
export function brasa(p: Player, c: Vector3, alvo: Entity | undefined, o: { dano: number; raio: number; tocaia: number }): boolean {
  const dim = p.dimension;
  const B: Brasa = { nivel: 0 };
  const carga = guardaCarga(p);
  let chao: Entity | undefined;
  let corpo: ReturnType<typeof preso> | undefined;
  let desliga: (() => void) | undefined;
  let voo: { e: Entity; d?: Entity; t: number } | undefined;
  let t0 = 0;
  let estoura = 0;
  const para = pulso(
    p,
    o.tocaia + EL.brasa.presa + 40,
    2,
    (t) => {
      const e = B.preso;
      if (e) {
        if (!alive(e) || !living(e)) return false;
        corpo!.vai();
        if (tem(e, "molhado")) {
          solto(dim, "mg_vapor", e.location);
          sound(dim, "random.fizz", e.location, 0.8, 1.2);
          return false;
        }
        if (t % 8 === 0) lightAt(dim, up(e.location, 1), 12, 9);
        if (now() - t0 < EL.brasa.presa && !(estoura && now() >= estoura)) return true;
        desliga!();
        desliga = undefined;
        const mult = EL.brasa.estouro[B.nivel];
        solto(dim, "el_estouro_brasa", peito(e), 0.9 + 0.3 * B.nivel);
        fx(dim, "fendas:embers", peito(e), { count: 8 + 4 * B.nivel, radius: 0.8 });
        flash(dim, peito(e), 15, 4);
        sound(dim, "random.explode", e.location, 0.6 + 0.1 * B.nivel, 1.3 - 0.1 * B.nivel);
        dealDamage(e, o.dano * mult * carga(e), p, "magic", "fogo");
        return false;
      }
      if (voo) {
        const { e: q, d } = voo;
        if (!alive(q) || !living(q)) return false;
        const k = (t - voo.t) / EL.brasa.voo;
        const de = up(c, 0.4);
        const ate = peito(q);
        move(d, { x: de.x + (ate.x - de.x) * k, y: de.y + (ate.y - de.y) * k + Math.sin(Math.PI * Math.min(1, k)) * 1.2, z: de.z + (ate.z - de.z) * k }, sub(ate, de));
        if (k >= 1) {
          tira(d);
          voo = undefined;
          gruda(q);
        }
        return true;
      }
      if (t >= o.tocaia) return false;
      if (t % 20 === 0) {
        fx(dim, "fendas:embers", up(c, 0.6), { count: 3, radius: 0.4 });
        lightAt(dim, up(c, 0.7), 15, 25);
      }
      const perto = enemiesNear(dim, c, o.raio, p)
        .filter((q) => isEnemy(q) && living(q) && alcanca(dim, up(c, 0.5), q))
        .sort((a, b) => dist(a.location, c) - dist(b.location, c))[0];
      if (perto) {
        tira(chao);
        voo = { e: perto, d: aponta(dim, "el_salto", up(c, 0.4), sub(peito(perto), c)), t };
        sound(dim, "mob.blaze.shoot", c, 0.6, 1.6);
      }
      return true;
    },
    () => {
      brasas.delete(B);
      desliga?.();
      corpo?.fim();
      tira(chao);
      tira(voo?.d);
    }
  );
  if (!para) return false;
  brasas.add(B);
  function gruda(q: Entity) {
    if (!vale(p, q)) return;
    const jaQueima = tem(q, "chamas");
    toca(p, q, { dominio: "fogo", dano: o.dano });
    if (!vale(p, q)) return;
    B.preso = q;
    B.nivel = jaQueima ? 1 : 0;
    t0 = now();
    corpo = preso("el_brasa_presa", q, 0.9, 0.8 + 0.35 * B.nivel);
    desliga = aoApanhar(q, (dano) => {
      if (now() <= t0 + 2 || dano < o.dano * EL.brasa.minimo || B.nivel >= 3) return;
      B.nivel++;
      corpo!.troca("el_brasa_presa", 0.8 + 0.35 * B.nivel);
      sound(dim, "fire.ignite", q.location, 1, 0.8 + 0.25 * B.nivel);
      if (B.nivel >= 3) estoura = now() + DEPOIS;
    });
  }
  if (alvo) gruda(alvo);
  else chao = aponta(dim, "mg_brasa", c, { x: 0, y: 0, z: 1 });
  return true;
}

// ======================= LANÇA CRAVADA =======================
/** tick em que o alvo levou estilhaço: esse golpe não conta para a lança que tomou o lugar */
const estilhacado = new Map<string, number>();
const cravadas = new Map<string, { dono: string; parte: () => void }>();
export const estaCravada = (p: Player, e: Entity) => cravadas.has(`${p.id}|${e.id}`);
/** quantas lanças estão cravadas agora (teste) */
export const cravadas_ = () => cravadas.size;
/** a lança fica no alvo; o próximo golpe de verdade a parte em estilhaços. Sem golpe, o gelo derrete e some */
export function crava(p: Player, e: Entity, dano: number) {
  if (!vale(p, e)) return;
  const k = `${p.id}|${e.id}`;
  cravadas.get(k)?.parte(); // a segunda lança parte a primeira e toma o lugar
  if ([...cravadas.values()].filter((x) => x.dono === p.id).length >= EL.lanca.porJogador) return;
  const dim = e.dimension;
  const corpo = preso("el_cravada", e, 1.1);
  const t0 = now();
  let partida = false;
  const desliga = aoApanhar(e, (d) => {
    if (now() > t0 + 2 && estilhacado.get(e.id) !== now() && d >= dano * EL.lanca.minimo) eu.parte();
  });
  const eu = {
    dono: p.id,
    parte: () => {
      if (partida) return;
      partida = true;
      desliga();
      if (cravadas.get(k) === eu) cravadas.delete(k);
      // o golpe empurra o alvo antes de o gelo estourar: quem estava ao lado dele na hora também leva
      const raio = 3 * escalaArea(p);
      const aoLado = e.isValid && p.isValid ? enemiesNear(dim, e.location, raio, p) : [];
      system.runTimeout(() => {
        corpo.fim();
        if (!p.isValid || !e.isValid) return;
        const c = e.location;
        solto(dim, "el_estilhaco", up(c, 1), 1.2);
        sound(dim, "random.glass", c, 1, 0.8);
        flash(dim, up(c, 1), 12, 3);
        const outros = new Map([...aoLado, ...enemiesNear(dim, c, raio, p)].filter((x) => x.id !== e.id && alive(x) && living(x)).map((x) => [x.id, x]));
        estilhacado.set(e.id, now());
        system.runTimeout(() => estilhacado.delete(e.id), 2);
        if (living(e)) dealDamage(e, dano * EL.lanca.estilhaco, p, "magic", "gelo");
        for (const x of outros.values()) {
          if (dist(x.location, c) > raio) solto(dim, "el_estilhaco", up(x.location, 1), 0.8); // longe do estouro, o gelo dele também se vê
          dealDamage(x, dano * EL.lanca.roda, p, "magic", "gelo");
        }
      }, DEPOIS);
    },
  };
  cravadas.set(k, eu);
  marcado(
    (t) => {
      if (partida) return false;
      corpo.vai();
      return t < EL.lanca.dura && p.isValid && alive(e) && living(e);
    },
    () => {
      if (partida) return;
      desliga();
      corpo.fim();
      if (cravadas.get(k) === eu) cravadas.delete(k);
    }
  );
}

// ======================= PRISÃO QUE RACHA =======================
export const prisoes = new Map<string, { rachas: number }>();
/** golpes fracos racham o gelo (e somam no estouro do fim); um golpe forte o quebra na hora e dobra */
export function racha(p: Player, e: Entity, estouro: number, dura: number) {
  if (!vale(p, e)) return;
  const dim = e.dimension;
  const id = e.id;
  const t0 = now();
  const P = { rachas: 0 };
  const carga = guardaCarga(p);
  let corpo: ReturnType<typeof preso> | undefined;
  let quebrado = 0;
  const desliga = aoApanhar(e, (d) => {
    if (now() <= t0 + 2 || quebrado || d < estouro * 0.2) return;
    if (d >= estouro * EL.prisao.forte) quebrado = now() + DEPOIS;
    else if (P.rachas < 3) P.rachas++;
    else return;
    const qual = `el_racha${quebrado ? 3 : P.rachas}` as Vfx;
    if (corpo) corpo.troca(qual);
    else corpo = preso(qual, e, 1);
    sound(dim, "random.glass", e.location, 0.7, quebrado ? 0.6 : 1.1 + 0.2 * P.rachas);
  });
  prisoes.set(id, P);
  const fim = () => {
    desliga();
    corpo?.fim();
    if (prisoes.get(id) === P) prisoes.delete(id);
  };
  marcado(
    (t) => {
      if (!p.isValid || !alive(e) || !living(e)) return false;
      corpo?.vai();
      if (quebrado ? now() < quebrado : t < dura) return true;
      const c = up(e.location, 1);
      // o gelo se vai antes do golpe: quem estava parado volta a andar
      retira(e, "congelado");
      for (const efeito of ["slowness", "weakness"]) if (e.getEffect(efeito)?.amplifier === 250) e.removeEffect(efeito);
      solto(dim, "mg_estilhaca", c, quebrado ? 2.6 : 2.2);
      if (quebrado) solto(dim, "el_estilhaco", c, 1.6);
      flash(dim, c, 13, 4);
      sound(dim, "random.glass", e.location, 1, 0.7);
      dealDamage(e, estouro * (quebrado ? EL.prisao.quebrada : 1 + EL.prisao.racha * P.rachas) * carga(e), p, "magic", "gelo");
      return false;
    },
    fim
  );
}

// ======================= JATO D'ÁGUA: O BAQUE =======================
/** jogado contra uma parede, o alvo leva um segundo golpe */
export function baque(p: Player, e: Entity, dano: number, de: Vector3) {
  if (!vale(p, e)) return;
  const dim = e.dimension;
  const q = sub(e.location, de);
  const dir = norm({ x: q.x, y: 0, z: q.z });
  let parede: Vector3 | undefined;
  try {
    const b = raioBloco(dim, up(e.location, 0.9), dir, forte(e) ? EL.jatoDagua.paredeForte : EL.jatoDagua.parede, { includePassableBlocks: false, includeLiquidBlocks: false });
    if (b) parede = add(up(e.location, 0.9), mul(dir, Math.max(0.3, Math.hypot(b.block.x + 0.5 - e.location.x, b.block.z + 0.5 - e.location.z) - 0.5)));
  } catch {
    return; // fora do mundo carregado
  }
  if (!parede) return;
  const onde = parede;
  system.runTimeout(() => {
    if (!vale(p, e)) return;
    solto(dim, "el_baque", onde, 1.2);
    solto(dim, "mg_jato_bate", onde, 2);
    sound(dim, "mob.irongolem.hit", onde, 0.8, 1.2);
    sound(dim, "random.splash", onde, 1, 0.7);
    dealDamage(e, dano * EL.jatoDagua.baque, p, "magic", "arcano");
  }, DEPOIS);
}

// ======================= MARÉ: A ONDA QUE CORRE =======================
/** ao soltar a Maré, o que sobrou vira uma onda rasteira que segue sozinha; `calor` 0 a 1 = quanto foi segurada */
export function onda(p: Player, dir: Vector3, dano: number, calor: number, longe: number = EL.mare.longe) {
  const dim = p.dimension;
  const rumo = norm({ x: dir.x, y: 0, z: dir.z });
  let q = add(p.location, mul(rumo, 1.6));
  const d = solto(dim, "el_onda", q, 1 + 0.6 * calor, rumo);
  const pegos = new Set<string>();
  let andou = 0;
  pulso(
    p,
    Math.ceil(longe / EL.mare.vel) + 2,
    1,
    () => {
      const prox = add(q, mul(rumo, EL.mare.vel));
      const b = dim.getBlock(up(prox, 0.6));
      // para na parede; passa por cima de água, planta e luz
      if (!b || andou >= longe || (!b.isAir && !b.isLiquid && !b.typeId.includes("light") && !b.typeId.includes("grass"))) return false;
      q = prox;
      andou += EL.mare.vel;
      move(d, q, rumo);
      if (andou % 2 < EL.mare.vel) sound(dim, "random.splash", q, 0.7, 0.9);
      for (const a of playersNear(dim, q, 2)) retira(a, "chamas");
      for (const e of enemiesNear(dim, q, 2, p)) {
        if (pegos.has(e.id) || !living(e)) continue;
        pegos.add(e.id);
        solto(dim, "el_baque", up(e.location, 0.7), 0.8);
        toca(p, e, { dominio: "agua", dano: dano * (EL.mare.de + (EL.mare.ate - EL.mare.de) * calor), empurra: 1.4 }, sub(e.location, rumo));
      }
    },
    () => tira(d)
  );
}

// ======================= METEORO GUIADO =======================
/** a pedra cai em `queda` ticks e persegue o ponto para onde se olha; `cai` recebe onde ela bateu */
export function meteoroGuiado(p: Player, c: Vector3, mira: () => Vector3 | undefined, cai: (alvo: Vector3) => void) {
  const dim = p.dimension;
  const inicio = { x: c.x - 7, y: c.y + 20, z: c.z - 7 };
  let alvo = { ...c };
  const pedra = aponta(dim, "el_meteoro", inicio, sub(c, inicio));
  let aviso = solto(dim, "gd_aviso_fogo", up(c, 0.05), 4.5);
  let k = 0;
  const id = system.runInterval(() => {
    k++;
    let q: Vector3 | undefined;
    try {
      q = p.isValid && p.dimension.id === dim.id ? mira() : undefined;
    } catch {
      q = undefined;
    }
    if (q) {
      const dd = sub(q, alvo);
      const l = Math.hypot(dd.x, dd.y, dd.z);
      if (l > 0.05) alvo = l <= EL.meteoro.guia ? { ...q } : add(alvo, mul(dd, EL.meteoro.guia / l));
    }
    move(aviso, up(alvo, 0.05));
    const f = k / EL.meteoro.queda;
    const pos = add(inicio, mul(sub(up(alvo, 0.5), inicio), Math.min(1, f)));
    move(pedra, pos, sub(alvo, inicio));
    if (k % 3 === 0) {
      fx(dim, "fendas:smoke", up(pos, 1), { color: [0.2, 0.15, 0.12, 0.7], count: 1, size: 0.6, radius: 0.3 });
      lightAt(dim, pos, 14, 4);
    }
    if (k < EL.meteoro.queda) return;
    system.clearRun(id);
    tira(pedra);
    tira(aviso);
    cai(alvo);
  }, 1);
}

// ======================= RAIO QUE PROCURA ÁGUA E METAL =======================
const METAL = new Set(["minecraft:iron_golem", "minecraft:copper_golem"]);
const AUTOMATO = /automato|vagoneta|colosso|forjad|engrenagem/;
const PECA = /iron_|chainmail_|golden_|netherite_|copper_/;
/** molhado, de metal ou vestido de metal: é para onde o raio prefere ir */
export function condutor(e: Entity): boolean {
  if (tem(e, "molhado")) return true;
  try {
    if (METAL.has(e.typeId) || AUTOMATO.test(String(e.getDynamicProperty("fendas:kind") ?? e.typeId))) return true;
    const q = e.getComponent("minecraft:equippable");
    return !!q && [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet].some((s) => PECA.test(q.getEquipment(s)?.typeId ?? ""));
  } catch {
    return false;
  }
}
