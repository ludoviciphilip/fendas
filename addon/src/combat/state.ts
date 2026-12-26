import type { Golpe } from "./golpes";
import { EntityDamageCause, Player, world , system } from "@minecraft/server";
import { ATTR_KEYS, AttrKey, PlayerData, getData, markDirty, worldGet } from "../core/data";
import { CLASS_BY_ID } from "../classes/defs";
import { actNow, playAct, playHold } from "./anim";
import { COL, fx, msg, now, particle, sound, showTitle } from "../core/util";
import { RACE_BY_ID } from "../races/defs";

/** estado em tempo real (não persistido) */
export interface RT {
  st: number;
  mp: number;
  lastSpend: number;
  lastCombat: number;
  dodgeUntil: number;
  exhaustedUntil: number;
  /** tick em que começou a recuperar o fôlego (0 = não está): parado, sem defesa e levando mais dano */
  folegoEm: number;
  heavyUntil: number;
  weakUntil: number;
  lastSneak: number;
  freeDodgeAt: number;
  overcharge: number;
  overchargeDecay: number;
  cd: Map<string, number>;
  /** magia sustentada em curso (magia/conjuracao.ts): a mana não volta enquanto durar */
  sustenta?: string;
  /** montado numa vassoura (magia/vassouras.ts): a mana não volta e não se ataca */
  voando?: boolean;
  vigorApplied: number;
  lastY: number;
  beastUntil: number;
  // ---- v0.4: combo de golpes leves ----
  comboStep: number;
  comboFamily: string;
  comboDeadline: number;
  lastSwingTick: number;
  pendingStep: number;
  pendingFamily: string;
  pendingExpiry: number;
  // ---- v0.4: esquiva responsiva ----
  dodgeStartTick: number;
  perfectBonusUntil: number;
  // ---- v0.4: movimentação ----
  airDashUsed: boolean;
  lastJumpTapTick: number;
  dashCdUntil: number;
  slideUntil: number;
  mantleCdUntil: number;
  // ---- v0.13: golpes especiais (combat/golpes.ts) ----
  /** número do golpe atual; quando e em quem o clique acertou por último */
  golpe: number;
  /** tick em que o próximo golpe pode sair (peso da arma), e o clique que ficou esperando */
  livreEm: number;
  fila?: { ate: number; arma: string; nativo?: Golpe["nativo"] };
  engoliu: number;
  /** golpe cuja lâmina ainda está a caminho */
  atual?: Golpe;
  /** dano que o jogo já tinha calculado, com a armadura descontada: vale no lugar do novo cálculo */
  jaCalculado?: number;
  acertouEm: number;
  /** o dano em curso é do impacto agendado, não do clique */
  doMod?: boolean;
  acertouQuem: string;
  correuEm: number;
  carga: number;
  /** último clique já decidido, e se foi o dano que o decidiu (ele pode chegar antes do evento do clique) */
  cliqueEm: number;
  peloDano: boolean;
  contraAtaque: number;
  especial?: { mult: number; postura: number; ate: number };
}
const rts = new Map<string, RT>();

export function getRT(p: Player): RT {
  let r = rts.get(p.id);
  if (!r) {
    r = {
      st: 100,
      mp: 50,
      lastSpend: 0,
      lastCombat: -9999,
      dodgeUntil: 0,
      exhaustedUntil: 0,
      folegoEm: 0,
      heavyUntil: 0,
      weakUntil: 0,
      lastSneak: -100,
      freeDodgeAt: 0,
      overcharge: 0,
      overchargeDecay: 0,
      cd: new Map(),
      vigorApplied: -1,
      lastY: 0,
      beastUntil: 0,
      comboStep: 0,
      comboFamily: "",
      comboDeadline: 0,
      lastSwingTick: -9999,
      pendingStep: 0,
      pendingFamily: "",
      pendingExpiry: 0,
      dodgeStartTick: -9999,
      perfectBonusUntil: 0,
      airDashUsed: false,
      lastJumpTapTick: -9999,
      dashCdUntil: 0,
      slideUntil: 0,
      mantleCdUntil: 0,
      golpe: 0,
      livreEm: 0,
      engoliu: -9,
      acertouEm: -9999,
      acertouQuem: "",
      correuEm: -9999,
      carga: 0,
      cliqueEm: -9999,
      peloDano: false,
      contraAtaque: -1,
    };
    rts.set(p.id, r);
  }
  return r;
}
/** montado não conjura nem ataca: avisa e devolve true */
export function naVassoura(p: Player): boolean {
  if (!getRT(p).voando) return false;
  try {
    p.onScreenDisplay.setActionBar("§7Desça da vassoura primeiro.");
  } catch {}
  return true;
}
export function dropRT(id: string) {
  rts.delete(id);
}

export const total = (d: PlayerData, k: AttrKey) => d.attr[k] + d.bonus[k] + (RACE_BY_ID.get(d.race)?.attrs[k] ?? 0);
export const isMagic = (d: PlayerData) => !!CLASS_BY_ID.get(d.cls)?.magic;

export const maxSt = (d: PlayerData) => 100 + 8 * (total(d, "fol") - 1) - (d.race === "forjado" ? 10 : 0);
/** fração da mana máxima presa por um golem vivo (magia/rainha_lua.ts); some com o reinício, como o golem */
export const manaDoGolem = new WeakMap<PlayerData, number>();
/** quem chamou de volta um familiar caído fica com parte da mana presa até descansar */
export const maxMp = (d: PlayerData) => Math.round((50 + 10 * (total(d, "men") - 1) + (isMagic(d) ? 50 : 0)) * (1 - (d.familiares?.presa ?? 0)) * (1 - (manaDoGolem.get(d) ?? 0)));
export const stRegenPerSec = (d: PlayerData) => 22 * (1 + 0.03 * (total(d, "fol") - 1));
export function mpRegenPerSec(d: PlayerData, inCombat: boolean) {
  let r = (inCombat ? 1.5 : 3) * (1 + 0.04 * (total(d, "men") - 1));
  if (d.cls === "mago") r *= 1.25;
  return r;
}

/** Gasta stamina. Quem ainda tem um resto consegue a última ação, mesmo cara; se zerar, perde o fôlego logo depois.
 *  Retorna false só para quem já estava sem nada. */
export function spendSt(p: Player, amount: number): boolean {
  const r = getRT(p);
  r.lastSpend = now();
  const tinha = r.st > 0.01;
  r.st = Math.max(0, r.st - amount);
  if (r.st <= 0.01) exhaust(p);
  return tinha;
}
/** ticks recuperando o fôlego: a duração do clipe `folego` (scripts/gen_folego.py) */
export const FOLEGO = 32;
/** quanto a mais dói apanhar sem fôlego, e com quanta stamina ele volta */
export const FOLEGO_DANO = 1.3;
const FOLEGO_VOLTA = 0.35;
export const semFolego = (p: Player) => getRT(p).folegoEm > 0;
/** Zerou a stamina: termina o que está fazendo e então para, curvado, para respirar. */
export function exhaust(p: Player) {
  const r = getRT(p);
  if (exhausted(p)) return;
  r.st = 0;
  r.fila = undefined;
  r.exhaustedUntil = now() + 80; // teto; o fim certo é marcado quando o clipe começa
  const limite = now() + 40;
  const passo = () => {
    if (!p.isValid) return;
    const t = now();
    if (!exhausted(p)) return fim(false); // curado por Segundo Fôlego ou comando
    if (!r.folegoEm) {
      // o golpe ou a esquiva acaba primeiro
      if (t < limite && (t < (actNow.get(p.id)?.until ?? 0) || !p.isOnGround)) return void system.runTimeout(passo, 1);
      r.folegoEm = t;
      r.exhaustedUntil = t + FOLEGO;
      try {
        p.addEffect("slowness", FOLEGO, { amplifier: 4, showParticles: false });
        p.playSound("random.breath", { volume: 0.8, pitch: 0.7 });
      } catch {}
      playAct(p, "folego");
    }
    if (t >= r.folegoEm + FOLEGO - 1) return fim(true);
    if (t === r.folegoEm + 16)
      try {
        p.playSound("random.breath", { volume: 0.6, pitch: 0.8 });
      } catch {}
    system.runTimeout(passo, 1);
  };
  const fim = (inteiro: boolean) => {
    const parou = r.folegoEm > 0;
    r.folegoEm = 0;
    if (inteiro) {
      r.exhaustedUntil = 0;
      r.st = Math.max(r.st, maxSt(getData(p)) * FOLEGO_VOLTA);
    } else if (parou) {
      playHold(p, "none");
      try {
        p.removeEffect("slowness");
      } catch {}
    }
  };
  system.runTimeout(passo, 2); // a ação que zerou começa a tocar depois deste ponto
}
export const exhausted = (p: Player) => now() < getRT(p).exhaustedUntil;

/** gasta mana; Bruxo pode pagar com vida */
export function spendMp(p: Player, amount: number): boolean {
  const r = getRT(p);
  const d = getData(p);
  if (r.mp >= amount) {
    r.mp -= amount;
    return true;
  }
  if (d.cls === "bruxo") {
    const falta = amount - r.mp;
    const vida = Math.ceil((falta / 10) * 2);
    const h = p.getComponent("minecraft:health");
    if (h && h.currentValue > vida + 1) {
      r.mp = 0;
      p.applyDamage(vida, { cause: EntityDamageCause.magic });
      particle(p.dimension, "minecraft:soul_particle", { ...p.location, y: p.location.y + 1 });
      return true;
    }
  }
  msg(p, "§bMana insuficiente.");
  return false;
}

/** `cheia`: ao renascer, a vida volta completa. Fora disso, tirar e pôr o bônus não pode custar vida (o jogo corta em 20) */
export function applyVigor(p: Player, cheia = false) {
  const d = getData(p);
  const r = getRT(p);
  const extraHp = 2 * (total(d, "vig") - 1);
  const levels = Math.floor(extraHp / 4); // cada nível de Health Boost = +4 HP
  const has = p.getEffect("health_boost");
  if (r.vigorApplied === levels && (levels === 0 || (has && has.amplifier === levels - 1))) return;
  r.vigorApplied = levels;
  const antes = p.getComponent("minecraft:health")?.currentValue ?? 0;
  // trocar o bônus pode baixar a vida por um instante; o que um golpe tirar nesse meio-tempo não volta
  let levou = 0;
  const ouve = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === p.id && (levou += ev.damage)));
  system.runTimeout(() => {
    world.afterEvents.entityHurt.unsubscribe(ouve);
    try {
      const h = p.getComponent("minecraft:health");
      if (!h || h.currentValue <= 0) return;
      const quer = Math.min(h.effectiveMax, cheia ? h.effectiveMax : antes - levou);
      if (quer > h.currentValue) h.setCurrentValue(quer);
    } catch {}
  }, 2);
  try {
    // o bônus maior substitui o menor sem precisar tirá-lo: sem isto a vida caía a 20, e um golpe forte matava
    if (!levels || (has && has.amplifier > levels - 1)) p.removeEffect("health_boost");
    if (levels > 0) p.addEffect("health_boost", 20000000, { amplifier: levels - 1, showParticles: false });
  } catch {}
}

// ---------- XP / nível ----------
export const xpToNext = (n: number) => 60 + 40 * n + 6 * n * n;
export function levelCap(): number {
  return worldGet<boolean>("zefira_derrotada", false) ? 35 : 20;
}

/** XP que entrou há pouco, para a HUD mostrar; ganhos seguidos somam */
export const ganhoXp = new Map<string, { soma: number; ate: number }>();
export function addXp(p: Player, amount: number, reason = "") {
  const d = getData(p);
  let amt = Math.round(amount);
  if (d.rest > 0) {
    const bonus = Math.min(d.rest, amt);
    d.rest -= bonus;
    amt += bonus;
  }
  const cap = levelCap();
  if (d.lvl >= cap) {
    d.xp = Math.min(d.xp + amt, xpToNext(d.lvl));
    markDirty(p);
    return;
  }
  d.xp += amt;
  const g = ganhoXp.get(p.id);
  ganhoXp.set(p.id, { soma: amt + (g && now() < g.ate ? g.soma : 0), ate: now() + 60 });
  let up = 0;
  while (d.lvl < cap && d.xp >= xpToNext(d.lvl)) {
    d.xp -= xpToNext(d.lvl);
    d.lvl++;
    d.pts += 2;
    up++;
  }
  markDirty(p);
  if (reason) {
    try {
      p.onScreenDisplay.updateSubtitle(`§a+${amt} XP §7${reason}`);
    } catch {}
  }
  if (up > 0) {
    sound(p.dimension, "random.levelup", p.location);
    for (let i = 0; i < 6; i++)
      particle(p.dimension, "minecraft:totem_particle", {
        x: p.location.x + Math.cos(i) * 0.8,
        y: p.location.y + 1 + (i % 3) * 0.3,
        z: p.location.z + Math.sin(i) * 0.8,
      });
    fx(p.dimension, "fendas:circle", { ...p.location, y: p.location.y + 0.05 }, { color: COL.sagrado, radius: 4, life: 1.6 });
    fx(p.dimension, "fendas:column", p.location, { color: COL.sagrado, radius: 0.7, count: 50, speed: 4 });
    fx(p.dimension, "fendas:spiral", p.location, { color: COL.branco, radius: 1, count: 40, speed: 3 });
    try {
      showTitle(p, `§6Nível ${d.lvl}`, {
        subtitle: `§e+${2 * up} pontos de atributo §7(Diário → Atributos)`,
        fadeInDuration: 5,
        stayDuration: 50,
        fadeOutDuration: 10,
      });
    } catch {}
    const cls = CLASS_BY_ID.get(d.cls);
    if (cls) {
      for (const lv of [5, 10, 15]) {
        if (d.lvl >= lv && d.lvl - up < lv)
          msg(p, `§6Novo marco de habilidade (nível ${lv}) — chega numa próxima versão do Fendas.`);
      }
    }
  }
}

/** penalidade de "queda": perde 20% do progresso do nível atual (nunca o nível) */
export function xpPenalty(p: Player) {
  const d = getData(p);
  const loss = Math.floor(d.xp * 0.2);
  d.xp -= loss;
  markDirty(p);
  return loss;
}

/** zera os pontos distribuídos e devolve todos os do nível atual */
export function devolveTudo(p: Player): number {
  const d = getData(p);
  for (const k of ATTR_KEYS) d.bonus[k] = 0;
  d.pts = 2 * (d.lvl - 1);
  markDirty(p);
  const r = getRT(p);
  r.vigorApplied = -1;
  applyVigor(p);
  r.st = Math.min(r.st, maxSt(d));
  r.mp = Math.min(r.mp, maxMp(d));
  return d.pts;
}
export function setClass(p: Player, id: string) {
  const d = getData(p);
  const c = CLASS_BY_ID.get(id);
  if (!c) return;
  d.cls = id;
  for (const k of ATTR_KEYS) d.attr[k] = 1 + (c.attrs[k] ?? 0);
  d.abil = 0;
  markDirty(p);
  const r = getRT(p);
  r.st = maxSt(d);
  r.mp = maxMp(d);
  r.vigorApplied = -1;
  applyVigor(p);
}

export function allPlayers() {
  return world.getAllPlayers();
}
