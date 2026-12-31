import { marcasDe } from "../core/marcas";
import { armaGasta, avisaGasta } from "../core/desgaste";
import {
  EntityDamageCause,
  EntityHurtBeforeEvent,
  EquipmentSlot,
  InputButton,
  ButtonState,
  ItemStack,
  Player,
  Entity,
  system,
  world,
} from "@minecraft/server";
import { passaBarreiras } from "../magia/barreiras";
import { CONTRA, guardaGancho } from "./guarda_dados";
import { PVP, entraEmCombate, podeFerirNoGolpe } from "./pvp";
import { AttrKey, getData } from "../core/data";
import {
  COL,
  RGBA,
  alive,
  basisFromYaw,
  abreGolpe, fechaGolpe, semJanelaAlheia, danoDoMod, dealDamage,
  enemiesNear,
  fx,
  dot,
  inFendas,
  norm,
  now,
  particle,
  sound,
  sub,
  up,
  log,
  golpeAgora,
  vidaNoGolpe, vidaExtra } from "../core/util";
import { comboActId, finisherActId, heavyActId, playAct } from "./anim";
import { TIROS, danoFlecha, posturaFlecha } from "./tiro_dados";
import { TIPOS, agendaImpacto, danoBase, gastoDe, impactoDe, mao as maoDe, seguraDano, qualEspecial, startGolpes } from "./golpes";
import { dashFeel, dodgeFeel, hitFeel } from "./feel";
import { speedTrail, swingTrail } from "./trails";
import { react } from "./reactions";
import { somDoCorte } from "./peso";
import { avisaCouraca, couracaDe, faixaDe, passa } from "../realm/faixas";
import { APARA_CHEFE, FATOR_CHEFE, FATOR_GRUPO, QUEDA, RECUPERA, acumula, limite, multDaArma, pesado, quebra } from "./postura_regras";
import { Tipo, efeitoEm, sente, tiposDoGolpe } from "../realm/afinidades";
import { WEAPON_SCALING, bonusArma, weaponKind, weaponMult, weaponScaling } from "../build/scaling";
import { lockTarget, onSneakTap, toqueCancela, toqueComeca, toqueSolta } from "./lockon";
import { guinadaDaCamera, viraParaAlvo } from "./camera_acao";
import {
  applyVigor,
  exhausted,
  getRT,
  maxMp,
  maxSt,
  mpRegenPerSec,
  spendSt,
  stRegenPerSec,
  total, FOLEGO_DANO, semFolego, naVassoura, manaDoGolem } from "./state";
import { predatorMult } from "../oficios/oficios";
import { formaDe, golpeDeForma } from "../races/formas";
import { hud } from "../ui/hud";
import { fatorRegen } from "../magia/ajustes";
import { ORIGENS, armaSombra, auraDe, comTeto, fatorDistancia, gastaRevide, gastaSombra, golpeDeTecnica, revidePronto, sombraPronta, tiroEmCurso } from "./origens";


// ---------------- configuração ⚖ ----------------
export const COST = { light: 12, heavy: 28, dodge: 25 };
const HEAVY_MULT = 1.6;
const WEAK_MULT = 0.3;
const IFRAMES = 8;
const REGEN_DELAY = 16; // ticks sem gastar antes de regenerar stamina
/** sinal do eixo X do vetor de movimento (true = x positivo é "esquerda"). Ajustar no teste com cliente. */
export const STRAFE_X_IS_LEFT = true;

// ---------------- v0.4: combo de golpes leves ⚖ ----------------
/** cada família de arma tem seu próprio ritmo/sensação; índice 0 = 1º golpe, último = finalizador */
interface WeaponFamily {
  id: string;
  steps: number; // golpes até o finalizador (inclusive)
  window: number; // ticks para acertar o próximo golpe e manter a sequência
  minGap: number; // ticks mínimos entre golpes; mais rápido que isso é "spam" (não avança, custa mais)
  dmgMult: number[];
  postureAdd: number[];
  animSteps: string[]; // animation.fendas.<nome>
  color: RGBA;
  lungeSpeed: number; // impulso do finalizador em direção ao alvo
  sweepRadius: number; // alcance do golpe em área do finalizador (0 = sem área)
  /** dano e stamina em relação à espada: arma pesada bate mais e cansa mais */
  forca?: number;
  folego?: number;
}
const FAM: Record<string, WeaponFamily> = {
  sword: { id: "sword", steps: 4, window: 16, minGap: 4, dmgMult: [1, 1.1, 1.22, 1.5], postureAdd: [8, 9, 10, 22], animSteps: ["combo1", "combo2", "combo3", "finisher"], color: COL.branco, lungeSpeed: 0.55, sweepRadius: 2.2 },
  axe: { id: "axe", forca: 1.25, folego: 1.3, steps: 3, window: 26, minGap: 5, dmgMult: [1.15, 1.3, 1.7], postureAdd: [12, 14, 30], animSteps: ["combo1", "combo2", "finisher"], color: COL.sangue, lungeSpeed: 0.4, sweepRadius: 1.8 },
  dagger: { id: "dagger", folego: 0.6, steps: 4, window: 16, minGap: 3, dmgMult: [1, 1.05, 1.2, 1.5], postureAdd: [5, 5, 7, 14], animSteps: [], color: COL.branco, lungeSpeed: 0.5, sweepRadius: 0 },
  halberd: { id: "halberd", forca: 0.95, folego: 1.25, steps: 3, window: 30, minGap: 6, dmgMult: [1.05, 1.15, 1.6], postureAdd: [13, 14, 32], animSteps: [], color: COL.branco, lungeSpeed: 0.3, sweepRadius: 2 },
  // foice (0.16.2): o alvo sozinho leva um pouco menos que da espadona; a vantagem é o arco pegar vários (golpes.ts). Sem
  // investida no final, para nunca pôr o jogador dentro de quem acabou de puxar
  scythe: { id: "scythe", forca: 1.15, folego: 2.1, steps: 3, window: 38, minGap: 7, dmgMult: [1.1, 1.2, 1.7], postureAdd: [16, 18, 40], animSteps: [], color: COL.branco, lungeSpeed: 0, sweepRadius: 0 },
  mace: { id: "mace", forca: 1, folego: 1.4, steps: 3, window: 32, minGap: 6, dmgMult: [1.1, 1.25, 1.75], postureAdd: [20, 22, 46], animSteps: [], color: COL.branco, lungeSpeed: 0.3, sweepRadius: 1.8 },
  greatsword: { id: "greatsword", forca: 1.35, folego: 1.9, steps: 3, window: 44, minGap: 8, dmgMult: [1.15, 1.25, 1.8], postureAdd: [22, 24, 52], animSteps: [], color: COL.branco, lungeSpeed: 0.3, sweepRadius: 0 },
  katana: { id: "katana", forca: 0.95, folego: 0.95, steps: 4, window: 22, minGap: 3, dmgMult: [1, 1.08, 1.2, 1.65], postureAdd: [6, 6, 8, 18], animSteps: [], color: COL.branco, lungeSpeed: 0.6, sweepRadius: 1.8 },
  spear: { id: "spear", forca: 0.95, folego: 0.95, steps: 4, window: 22, minGap: 3, dmgMult: [1, 1.05, 1.15, 1.5], postureAdd: [7, 8, 9, 20], animSteps: [], color: COL.branco, lungeSpeed: 0.55, sweepRadius: 0 },
  trident: { id: "trident", forca: 0.98, folego: 1.1, steps: 4, window: 26, minGap: 4, dmgMult: [1, 1.08, 1.18, 1.55], postureAdd: [10, 12, 13, 30], animSteps: [], color: COL.raio, lungeSpeed: 0.4, sweepRadius: 1.8 },
  shortsword: { id: "shortsword", forca: 1, folego: 0.75, steps: 4, window: 18, minGap: 3, dmgMult: [1, 1.06, 1.2, 1.5], postureAdd: [6, 6, 8, 17], animSteps: [], color: COL.branco, lungeSpeed: 0.5, sweepRadius: 0 },
  hatchet: { id: "hatchet", forca: 0.95, folego: 0.95, steps: 4, window: 20, minGap: 4, dmgMult: [1, 1.08, 1.18, 1.55], postureAdd: [9, 9, 11, 24], animSteps: [], color: COL.branco, lungeSpeed: 0.45, sweepRadius: 0 },
  gauntlet: { id: "gauntlet", forca: 1, folego: 0.7, steps: 4, window: 18, minGap: 3, dmgMult: [0.9, 1.05, 1.15, 1.6], postureAdd: [10, 12, 15, 36], animSteps: [], color: COL.branco, lungeSpeed: 0.5, sweepRadius: 0 },
  fists: { id: "fists", steps: 4, window: 12, minGap: 3, dmgMult: [1, 1.1, 1.2, 1.4], postureAdd: [6, 7, 8, 16], animSteps: ["combo1", "combo2", "combo3", "finisher"], color: COL.esmeralda, lungeSpeed: 0.45, sweepRadius: 1.4 },
};
/** dano do golpe leve com os atributos do jogador, antes da armadura do alvo; `mais` = como ficaria com 1 ponto a mais ali */
/** parte do golpe final que chega a quem está em volta */
export const VARREDURA = 0.4;
export function danoReal(p: Player, item: ItemStack | undefined, mais?: AttrKey): number | undefined {
  const k = weaponKind(item);
  const tiro = item && TIROS[item.typeId];
  if (!item || !k || (k === "bow" && !tiro)) return undefined; // no arco comum, o dano depende de quanto a corda foi puxada
  const d = getData(p);
  if (mais) d.bonus[mais]++;
  try {
    return (tiro ? tiro.dano : danoBase(item) * (weaponFamily(item).forca ?? 1)) * weaponMult(p, item);
  } finally {
    if (mais) d.bonus[mais]--;
  }
}
export function weaponFamily(item: ItemStack | undefined): WeaponFamily {
  const k = weaponKind(item);
  return FAM[k] ?? FAM.fists; // arco, ferramentas etc.: punhos
}
/** leque de partículas na frente do jogador, no plano do golpe (fendas:slash) */
function slashArc(p: Player, color: RGBA, big: boolean) {
  try {
    const { fwd, right } = basisFromYaw(p.getRotation().y);
    const eye = p.getHeadLocation();
    const n = big ? 7 : 5;
    const spread = ((big ? 75 : 55) * Math.PI) / 180;
    const reach = big ? 1.7 : 1.3;
    for (let i = 0; i <= n; i++) {
      const a = (i / n - 0.5) * spread;
      const dx = fwd.x * Math.cos(a) - right.x * Math.sin(a);
      const dz = fwd.z * Math.cos(a) - right.z * Math.sin(a);
      fx(p.dimension, "fendas:slash", { x: eye.x + dx * reach, y: eye.y - 0.25, z: eye.z + dz * reach }, { color, size: big ? 0.55 : 0.38, life: 0.16 });
    }
  } catch {}
}
/** estado do combo para exibição externa (HUD fica em src/ui/hud.ts) */
export function comboState(p: Player): { step: number; max: number; family: string } {
  const r = getRT(p);
  const fam = FAM[r.comboFamily];
  const active = now() <= r.comboDeadline && r.comboStep > 0;
  return { step: active ? r.comboStep : 0, max: fam?.steps ?? 0, family: active ? r.comboFamily : "" };
}

// ---------------- v0.4: esquiva perfeita ⚖ ----------------
const PERFECT_WINDOW = 4; // ticks iniciais da esquiva que concedem bônus se anularem um golpe
const PERFECT_REFUND = 14; // stamina devolvida numa esquiva perfeita
const PERFECT_DMG_MULT = 1.2; // bônus de dano no golpe seguinte

// ---------------- v0.4: movimentação ⚖ ----------------
const DOUBLE_TAP_WINDOW = 6; // ticks entre dois toques de Pular para virar investida
const DASH_COST = 20;
const DASH_CD = 20;
const DASH_SPEED = 1.05;
const AIRDASH_COST = 22;
const AIRDASH_SPEED = 0.85;
const SLIDE_COST = 18;
const SLIDE_CD = 16;
const SLIDE_SPEED = 0.95;
const MANTLE_COST = 10;
const MANTLE_CD = 16;
/** golpes/movimentos extras não devem brigar com montaria, elytra ou voo criativo */
function canAct(p: Player): boolean {
  if (formaDe(p)?.def.semAcrobacia) return false;
  try {
    if (p.isGliding) return false;
    if (p.isFlying) return false;
    if (p.getComponent("minecraft:riding")) return false;
  } catch {}
  return true;
}
function afterimage(p: Player, color: RGBA) {
  try {
    const l = up(p.location, 0.9);
    fx(p.dimension, "fendas:mote", l, { color, count: 5, speed: 0.4, size: 0.1 });
    fx(p.dimension, "fendas:smoke", l, { color: [color[0], color[1], color[2], 0.4], count: 5, radius: 0.3, size: 0.3 });
  } catch {}
}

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
  /** couraça aberta pelo Racha-Couraça */
  rachadaAte?: number;
  /** resistência das quebras seguidas (postura_regras.ts); some com a marca, nada fica no mundo */
  degraus?: number;
  quebrouEm?: number;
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

/** mini-chefes das expedições, que não estão nas faixas */
const MINICHEFES: Record<string, "elite" | "lendario"> = { guardiao: "elite", colosso: "lendario" };
/** quanto a barra deste inimigo cresce por ser chefe ou mini-chefe; 0 = comum */
function fatorChefe(e: Entity): number {
  try {
    const kind = e.getDynamicProperty("fendas:kind");
    const mini = typeof kind === "string" ? MINICHEFES[kind] : undefined;
    const faixa = mini ?? faixaDe(e);
    if (faixa === "lendario") return FATOR_CHEFE.lendario;
    if (faixa === "elite" || e.hasTag("fendas_nomeado") || ["boss", "fendas_boss", "fendas_miniboss"].some((f) => e.matches({ families: [f] }))) return FATOR_CHEFE.elite;
  } catch {}
  return 0;
}
export const ehChefePostura = (e: Entity) => fatorChefe(e) > 0;
/** a barra deste inimigo sem a resistência das quebras seguidas */
export function posturaBase(e: Entity) {
  const v = e.getDynamicProperty("fendas:postmax");
  return (typeof v === "number" ? v : 100) * (fatorChefe(e) || 1);
}
/** quanto falta juntar, do zero, para quebrar agora */
export const posturaCheia = (e: Entity) => limite(posturaBase(e), getMarks(e), now());

function quebrou(e: Entity) {
  system.run(() => {
    if (!alive(e)) return;
    try {
      e.addEffect("slowness", QUEDA.dura, { amplifier: 6, showParticles: false });
      e.addEffect("weakness", QUEDA.dura, { amplifier: 2, showParticles: false });
      react(e, "stagger");
      const c = { ...e.location, y: e.location.y + 1.2 };
      fx(e.dimension, "fendas:shards", c, { color: COL.sagrado, count: 24, speed: 5, radius: 0.4 });
      fx(e.dimension, "fendas:ring", c, { color: COL.branco, radius: 2.5, count: 32 });
      fx(e.dimension, "fendas:orb", c, { color: COL.sagrado, size: 1.5, life: 0.12 });
      particle(e.dimension, "minecraft:critical_hit_emitter", c);
      sound(e.dimension, "random.anvil_land", e.location, 0.5, 1.6);
    } catch {}
  });
}

function addPosture(e: Entity, amount: number) {
  if (e.typeId === "minecraft:player") return; // jogador não tem postura: a quebra o deixaria atordoado
  // chefe em grupo se refaz na proporção da barra (boss/coop.ts); sozinho o fator é 1
  const recupera = ehChefePostura(e) ? RECUPERA.chefe * Number(e.getDynamicProperty(FATOR_GRUPO) ?? 1) : RECUPERA.comum;
  if (acumula(getMarks(e), now(), amount, posturaBase(e), recupera)) quebrou(e);
}

export function addPostureExt(e: Entity, amount: number) {
  addPosture(e, amount);
}

/** gancho do parry (escudos, ainda sem uso): o comum quebra na hora; o chefe perde cerca de um terço da barra */
export function aparar(e: Entity) {
  if (e.typeId === "minecraft:player") return;
  if (ehChefePostura(e)) return addPosture(e, posturaBase(e) * APARA_CHEFE);
  const m = getMarks(e);
  if (now() < m.stunUntil) return;
  quebra(m, now());
  quebrou(e);
}

// --------------- ganchos para outros módulos ---------------
/** chamados dentro do beforeEvent de dano (só ler/alterar o evento, nada de mexer no mundo) */
export const hurtHooks: ((ev: EntityHurtBeforeEvent) => void)[] = [];
/** depois das barreiras: só o que precisa do dano que sobrou de verdade (salvar da morte) */
export const depoisDasBarreiras: ((ev: EntityHurtBeforeEvent) => void)[] = [];
/** quem devolve true fica com o clique de ataque (magia/realidade.ts: arremessar o que a mão segura) */
export const cliqueHooks: ((p: Player) => boolean)[] = [];
/** tipo de dano que a arma empunhada ganhou por algum tempo (magia/transmutacao.ts) */
export const tipoDaMao: { f?: (p: Player) => Tipo | undefined } = {};
/** "queda" nas Fendas: dano letal é cancelado e o jogador é resgatado */
export let fallHandler: (p: Player, killer?: Entity) => void = () => {};
export function setFallHandler(f: (p: Player, killer?: Entity) => void) {
  fallHandler = f;
}
const falling = new Set<string>();

/** esquiva: multiplicadores do custo, ao esquivar, e ao esquivar na hora certa (este roda dentro do evento de dano) */
export const custoDaEsquiva: ((p: Player) => number)[] = [];
/** quanto investida, investida no ar e deslize custam para quem usa (realm/trajes.ts) */
export const custoDeCorrida: ((p: Player) => number)[] = [];
export const deCorrida = (p: Player, custo: number) => custoDeCorrida.reduce((a, f) => a * f(p), custo);
export const aoEsquivar: ((p: Player) => void)[] = [];
/** combat/vulto.ts marca true quando a esquiva deixou vulto: aí a fumaça e as motas saem de cena */
export const visualEsquiva = { vulto: false };
export const aoEsquivarBem: ((p: Player) => void)[] = [];
/** ao investir, no chão ou no ar (combat/vulto.ts) */
export const aoInvestir: ((p: Player) => void)[] = [];

// --------------- helpers ---------------
function attackerPlayer(ev: EntityHurtBeforeEvent): Player | undefined {
  const d = ev.damageSource.damagingEntity;
  if (d && d.typeId === "minecraft:player") return d as Player;
  return undefined;
}

export { vidaExtra };
export function isBehind(attacker: Entity, target: Entity) {
  try {
    const tv = target.getViewDirection();
    const toA = norm(sub(attacker.location, target.location));
    return dot({ x: tv.x, y: 0, z: tv.z }, { x: toA.x, y: 0, z: toA.z }) < -0.5;
  } catch {
    return false;
  }
}

/** a melhor Aura Sagrada ao alcance (dois paladinos não somam) */
function auraSagrada(p: Player) {
  let a = 0;
  try {
    for (const o of p.dimension.getPlayers({ location: p.location, maxDistance: ORIGENS.paladino.raio }))
      if (getData(o).cls === "paladino") a = Math.max(a, auraDe(o, p));
  } catch {}
  return a;
}
/** golpe de perto: o clique, ou técnica com arma de corpo a corpo na mão (nunca tiro, pulso ou magia com elemento) */
function deCorpo(p: Player, alvo: Entity, causa: EntityDamageCause, tiro: boolean): boolean {
  if (tiro || danoDoMod.miudo) return false;
  if (causa === EntityDamageCause.entityAttack) return true;
  if (!danoDoMod.agora || (!golpeDeTecnica.n && danoDoMod.tipo && danoDoMod.tipo !== "fisico")) return false;
  const k = weaponKind(maoDe(p));
  return !!FAM[k] && k !== "fists" && Math.hypot(alvo.location.x - p.location.x, alvo.location.z - p.location.z) <= ORIGENS.assassino.alcanceTecnica;
}

const lore = (item: ItemStack | undefined): string => marcasDe(item);

// --------------- dano ---------------
function onHurtBefore(ev: EntityHurtBeforeEvent) {
  golpeAgora.em = ev.hurtEntity.id;
  golpeAgora.bruto = ev.damage;
  tiroEmCurso.aplicado = 1;
  // golpe que veio pela porta (core/util.ts): daqui para baixo o mod vê a causa verdadeira
  const g = abreGolpe(ev);
  try {
    // o meu golpe anterior já cobre este: como no golpe que o jogo engole, os ganchos nem rodam
    if (g.k?.nada) ev.cancel = true;
    else resolveGolpe(g.ev);
  } finally {
    golpeAgora.em = undefined;
  }
  if (!ev.cancel) fechaGolpe(ev, g.k);
}
function resolveGolpe(ev: EntityHurtBeforeEvent) {
  // arma especial gasta não fere (e o jogo não tira dela o último ponto)
  const comArma = ev.damageSource.damagingEntity, porArma = ev.damageSource.cause === "entityAttack" || ev.damageSource.cause === "projectile";
  if (porArma && comArma?.typeId === "minecraft:player" && armaGasta(comArma as Player)) {
    ev.cancel = true;
    avisaGasta(comArma as Player);
    return;
  }
  // o ataque nativo dos inimigos das Fendas só serve para eles andarem até a pessoa: dá zero de dano, mas ainda empurrava
  if (ev.damage <= 0 && ev.damageSource.cause === "entityAttack" && (ev.damageSource.damagingEntity?.typeId ?? "").startsWith("fendas:")) {
    ev.cancel = true;
    return;
  }
  const target = ev.hurtEntity;
  const cause = ev.damageSource.cause;
  const t = now();

  // jogador contra jogador (combat/pvp.ts): vale para magia, técnica, flecha e golpe comum
  const fonte = ev.damageSource.damagingEntity;
  let entre = false;
  if (fonte?.typeId === "minecraft:player" && target.typeId === "minecraft:player" && cause !== EntityDamageCause.selfDestruct && cause !== EntityDamageCause.void && cause !== EntityDamageCause.override) {
    // o que o mod aplica nunca fere quem lançou
    if (fonte.id === target.id ? danoDoMod.agora : !podeFerirNoGolpe(fonte, target)) {
      ev.cancel = true;
      return;
    }
    entre = fonte.id !== target.id;
  }
  /** só o dano do mod entre jogadores; o golpe comum de arma fica como o jogo dá */
  const doMod = entre && danoDoMod.agora;
  const teto = () => {
    const h = doMod ? target.getComponent("minecraft:health") : undefined;
    if (h) ev.damage = Math.min(ev.damage, h.effectiveMax * PVP.teto);
  };

  // jogador recebendo dano
  if (target.typeId === "minecraft:player") {
    // /kill e vazio matam: Vigor e armadura não podem reduzir (o /kill deixava 20% da vida)
    if (cause === EntityDamageCause.selfDestruct || cause === EntityDamageCause.void || cause === EntityDamageCause.override) return;
    const p = target as Player;
    const r = getRT(p);
    if (t < r.dodgeUntil && DODGEABLE.has(cause)) {
      ev.cancel = true;
      const perfect = t - r.dodgeStartTick <= PERFECT_WINDOW;
      if (perfect) {
        const dmax = maxSt(getData(p));
        r.st = Math.min(dmax, r.st + PERFECT_REFUND);
        r.perfectBonusUntil = t + 60;
        armaSombra(p);
        for (const f of aoEsquivarBem) f(p);
      }
      system.run(() => {
        // esquiva perfeita: lampejo prateado (mais intenso se "perfeita", nos primeiros frames)
        fx(p.dimension, "fendas:burst", { ...p.location, y: p.location.y + 1 }, { color: COL.branco, count: perfect ? 22 : 14, speed: perfect ? 4.5 : 3, size: 0.1 });
        fx(p.dimension, "fendas:ring", { ...p.location, y: p.location.y + 0.2 }, { color: COL.vento, radius: perfect ? 2 : 1.5, count: 20 });
        sound(p.dimension, "random.orb", p.location, 0.5, perfect ? 2.2 : 2);
        if (perfect) hitFeel(p, "perfectDodge");
      });
      return;
    }
    const d = getData(p);
    let red = Math.min(0.25, 0.01 * (total(d, "vig") - 1));
    if (d.cls === "guerreiro") red += ORIGENS.guerreiro.reducao;
    red += auraSagrada(p);
    let dmg = ev.damage * (1 - Math.min(0.5, red));
    if (semFolego(p)) dmg *= FOLEGO_DANO;
    const src = ev.damageSource.damagingEntity;
    if (src) {
      const dm = src.getDynamicProperty("fendas:dmgmul");
      if (typeof dm === "number") dmg *= dm;
    }
    ev.damage = doMod ? dmg * PVP.fator : dmg;
    teto(); // antes dos ganchos: quem salva da morte precisa ver o dano de verdade
    if (src || cause === EntityDamageCause.projectile) r.lastCombat = t;
  }

  // jogador causando dano
  const ap = attackerPlayer(ev);
  if (ap && target.typeId !== "minecraft:player") {
    const d = getData(ap);
    const r = getRT(ap);
    r.lastCombat = t;
    let mult = 1;
    // bala, virote, flecha ou técnica de tiro; e golpe de perto (a sombra do Assassino vale um só)
    const tiro = cause === EntityDamageCause.projectile || (danoDoMod.agora && (!!danoDoMod.tiro || danoDoMod.tipo === "distancia" || tiroEmCurso.n > 0));
    let sombra = r.varredura === undefined && sombraPronta(ap) && deCorpo(ap, target, cause, tiro);
    if (cause === EntityDamageCause.entityAttack && danoDoMod.agora && r.varredura !== undefined) {
      ev.damage = r.varredura;
      addPosture(target, 8 * multDaArma(weaponKind(ap.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand))));
    } else if (cause === EntityDamageCause.entityAttack) {
      const mainhand = ap.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
      if (danoDoMod.agora && r.jaCalculado !== undefined) ev.damage = r.jaCalculado; // senão a armadura descontaria duas vezes
      let base = ev.damage;
      // acima de 40 cresce um quarto: multiplica o bônus de arma, que também cresce
      if (d.cls === "monge" && !mainhand) base = Math.max(base, ORIGENS.monge.socoBase) * (1 + 0.02 * Math.min(total(d, "des") - 1, 39) + 0.005 * Math.max(0, total(d, "des") - 40));
      ev.damage = base;
      // de perto, o dano chega antes do evento do clique: sem isto, pesado, sequência e contra-ataque saíam sem bônus
      if (!danoDoMod.agora && t - r.cliqueEm > 1) clique(ap, mainhand, true);
      if (!danoDoMod.agora && t - r.engoliu <= 1) {
        if (r.fila && ev.damage > 0) r.fila.nativo = { id: target.id, alvo: target, dano: semJanelaAlheia(target, ap, ev.damage), gasto: gastoDe(mainhand) };
        ev.cancel = true;
        return;
      }
      // o golpe de queda da maça precisa do dano na hora, ou o jogador se machuca ao cair
      if (!danoDoMod.agora && !(!ap.isOnGround && ap.getVelocity().y < -0.4 && mainhand?.typeId === "minecraft:mace") && seguraDano(ap, target, semJanelaAlheia(target, ap, ev.damage))) {
        ev.cancel = true;
        return;
      }
      mult *= weaponFamily(mainhand).forca ?? 1;
      mult *= weaponMult(ap, mainhand); // v0.8: escalonamento da arma (letras E..S)
      // a luva já tem dano e escala próprios: a passiva do Monge soma só isto
      if (d.cls === "monge" && weaponKind(mainhand) === "gauntlet") mult *= ORIGENS.monge.luvas;
      if (!r.doMod) {
        r.acertouEm = t; // vale mesmo se o dano chegar um instante antes do evento do clique
        r.acertouQuem = target.id;
      }
      const esp = r.especial && t <= r.especial.ate ? r.especial : undefined;
      // contra-ataque do parry: só o golpe da própria arma, no inimigo aparado
      const contra = (!danoDoMod.agora || !!r.doMod) && !r.deLado && !!guardaGancho.contra?.(ap, target);
      // duas mãos (espadona, foice, alabarda): os golpes da própria arma abalam mais, mas só o alvo principal: a foice já domina grupos
      const duas = r.deLado ? 1 : multDaArma(weaponKind(mainhand));
      if (esp) {
        addPosture(target, esp.postura * duas);
      }
      const heavy = !esp && t < r.heavyUntil;
      if (t < r.weakUntil) mult *= WEAK_MULT;
      const atras = isBehind(ap, target) || sombra;
      const costas = atras ? (d.cls === "assassino" ? ORIGENS.assassino.costas : 1.5) : 1;
      if (sombra) gastaSombra(ap, target);
      sombra = false;
      const acao = esp ? esp.mult : heavy ? HEAVY_MULT : 1;
      // o contra-ataque não soma com o pesado, e com as costas vai só até o teto
      mult *= contra ? Math.max(acao, Math.min(CONTRA.teto, Math.max(acao, CONTRA.mult) * costas)) : acao * costas;
      if (contra) r.contraEm = t;
      if (esp?.resposta) mult *= guardaGancho.soltou?.(ap, target) ?? 1;
      if (atras) {
        system.run(() => {
          if (!target.isValid) return; // o alvo pode sumir no mesmo instante (velas do ritual)
          const c = { ...target.location, y: target.location.y + 1.2 };
          particle(target.dimension, "minecraft:critical_hit_emitter", c);
          fx(target.dimension, "fendas:burst", c, { color: COL.sangue, count: 16, speed: 4, size: 0.1 });
        });
      }
      if (d.cls === "paladino") {
        try {
          if (target.matches({ families: ["undead"] })) mult *= ORIGENS.paladino.mortosVivos;
        } catch {}
      }
      mult *= predatorMult(ap, target);
      // v0.4: combo de golpes leves (janela de ritmo lida no playerSwingStart)
      let comboFam: WeaponFamily | undefined;
      let comboStepUsed = 0;
      if (!esp && !heavy && t <= r.pendingExpiry && r.pendingFamily) {
        comboFam = FAM[r.pendingFamily];
        comboStepUsed = r.pendingStep;
        if (comboFam) {
          const idx = Math.min(comboStepUsed, comboFam.dmgMult.length) - 1;
          mult *= comboFam.dmgMult[idx];
          addPosture(target, comboFam.postureAdd[idx] * duas);
          if (comboStepUsed === comboFam.steps) r.finalAte = t + 1;
        }
      } else if (!heavy && !esp) {
        addPosture(target, 8 * duas);
      }
      if (heavy) addPosture(target, pesado(total(d, "for")) * duas * (t < (r.revideAte ?? 0) ? ORIGENS.guerreiro.revide.postura : 1));
      // bônus de esquiva perfeita: o golpe seguinte sai mais forte
      if (t < r.perfectBonusUntil) {
        mult *= PERFECT_DMG_MULT;
        r.perfectBonusUntil = 0; // consome o bônus
      }
      const comPeso = !!r.doMod; // empurrão, som e faíscas saem em peso.ts, depois da parada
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
            if (!comPeso) target.applyKnockback({ x: dir.x * 0.9, z: dir.z * 0.9 }, 0.25);
          } catch {}
          // brasas de Aspecto Flamejante
          try {
            const ench = mainhand?.getComponent("minecraft:enchantable");
            if (ench?.hasEnchantment("fire_aspect"))
              fx(target.dimension, "fendas:embers", { ...target.location, y: target.location.y + 1 }, { count: 18, radius: 0.5 });
          } catch {}
        });
      }
      // v0.4: finalizador do combo — investida curta + golpe em área
      if (comboFam && comboStepUsed === comboFam.steps) {
        const dmgSnapshot = ev.damage * mult;
        system.run(() => {
          if (!alive(target) || !alive(ap)) return;
          const dir = norm(sub(target.location, ap.location));
          try {
            ap.clearVelocity();
            ap.applyImpulse({ x: dir.x * comboFam!.lungeSpeed, y: 0.05, z: dir.z * comboFam!.lungeSpeed });
          } catch {}
          try {
            if (!comPeso) target.applyKnockback({ x: dir.x * 0.5, z: dir.z * 0.5 }, 0.15);
          } catch {}
          if (comboFam!.sweepRadius > 0) {
            for (const e of enemiesNear(target.dimension, target.location, comboFam!.sweepRadius)) {
              if (e.id === target.id) continue;
              r.varredura = Math.max(1, dmgSnapshot * VARREDURA);
              try {
                dealDamage(e, r.varredura, ap, "entityAttack");
              } finally {
                r.varredura = undefined;
              }
            }
          }
        });
        if (r.comboStep === comboFam.steps) r.comboStep = 0; // a sequência termina; o próximo golpe começa uma nova
      }
    } else if (cause === EntityDamageCause.projectile) {
      const mh = ap.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
      const flecha = ev.damageSource.damagingProjectile;
      const meu = flecha && danoFlecha.get(flecha.id);
      if (meu) {
        ev.damage = meu;
        danoFlecha.delete(flecha.id);
        const post = TIROS[mh?.typeId ?? ""]?.postura ?? 6;
        system.run(() => {
          if (alive(target)) addPostureExt(target, posturaFlecha.get(flecha.id) ?? post);
          posturaFlecha.delete(flecha.id);
        });
      }
      const ws = weaponKind(mh) === "bow" ? weaponScaling(mh) : WEAPON_SCALING.bow;
      mult *= 1 + bonusArma(ap, ws?.sc ?? {}); // v0.8: escalonamento do arco
    }
    // Olho de Falcão: um lugar só para todo tiro, dentro do teto dos bônus
    if (tiro && d.cls === "arqueiro") {
      try {
        const f = comTeto(fatorDistancia(Math.hypot(ap.location.x - target.location.x, ap.location.z - target.location.z)), tiroEmCurso.bonus);
        mult *= f;
        tiroEmCurso.aplicado = f;
      } catch {}
    }
    // técnica de perto depois do Passo Sombrio (o clique já gastou ali em cima)
    if (sombra) {
      mult *= ORIGENS.assassino.costas;
      gastaSombra(ap, target);
    }
    const m = getMarks(target);
    if (t < m.cursedUntil) mult *= 1.15;
    if (t < m.markedUntil) mult *= 1.15;
    if (t < m.stunUntil && r.contraEm !== t) mult *= 1.3; // o contra-ataque já é o prêmio de quem aparou
    ev.damage *= mult;
    // forças e fraquezas (realm/afinidades.ts)
    const ef = efeitoEm(target, tiposDoGolpe(maoDe(ap), cause, (danoDoMod.agora ? (danoDoMod.tipo as Tipo | undefined) : undefined) ?? tipoDaMao.f?.(ap)));
    ev.damage *= ef.mult;
    sente(ap, target, ef);
    // couraça dos fortes (realm/faixas.ts): some com a postura quebrada; técnicas, magias e efeitos furam metade
    const K = t < m.stunUntil || t < (m.rachadaAte ?? 0) ? 0 : couracaDe(target);
    if (K > 0 && cause !== EntityDamageCause.override && cause !== EntityDamageCause.void) {
      const antes = ev.damage;
      const corpo = cause === EntityDamageCause.entityAttack || cause === EntityDamageCause.projectile;
      ev.damage = passa(antes, (corpo ? K : K / 2) * (ef.mult > 1 ? 0.5 : 1) * (danoDoMod.agora && danoDoMod.miudo ? 0.4 : 1));
      if (corpo && ev.damage < antes * 0.55) avisaCouraca(ap, target);
    }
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

  // escudo erguido (combat/guarda.ts): depois dos ganchos, para o reflexo do mago vir antes, e antes das barreiras
  if (target.typeId === "minecraft:player") {
    guardaGancho.defende?.(ev);
    if (ev.cancel) return;
  }

  teto(); // algum gancho pode ter aumentado
  if (entre) entraEmCombate(fonte!, target);

  // barreiras por último: comem o dano já reduzido
  if (target.typeId === "minecraft:player" && ev.damage > 0) {
    const sobra = passaBarreiras(target as Player, ev.damage, { causa: cause, autor: (fonte ?? ev.damageSource.damagingProjectile)?.id });
    if (sobra <= 0) {
      ev.cancel = true;
      return;
    }
    ev.damage = sobra;
  }
  for (const h of depoisDasBarreiras) {
    try {
      h(ev);
    } catch {}
    if (ev.cancel) return;
  }

  // queda nas Fendas (dano letal → resgate)
  if (target.typeId === "minecraft:player" && inFendas(target)) {
    const hp = target.getComponent("minecraft:health");
    if (hp && ev.damage >= vidaNoGolpe(target)) {
      ev.cancel = true;
      const p = target as Player;
      if (!falling.has(p.id)) {
        falling.add(p.id);
        const killer = ev.damageSource.damagingEntity;
        system.run(() => {
          falling.delete(p.id);
          // v0.11: o killer capturado no momento do dano pode morrer/sumir antes deste
          // callback rodar (ex.: o próprio golpe que empurrou o jogador pro vazio também
          // matou o atacante) -- "killer" continua um objeto truthy mas inválido, e
          // qualquer chamada nele (hasTag/getDynamicProperty/...) joga InvalidEntityError.
          // alive() checa isValid com try/catch antes de repassar adiante.
          if (alive(p)) fallHandler(p, alive(killer) ? killer : undefined);
        });
      }
    }
  }
}

// --------------- esquiva ---------------
export function tryDodge(p: Player) {
  if (!canAct(p)) return;
  const d = getData(p);
  const r = getRT(p);
  const t = now();
  if (t < r.dodgeUntil + 4) return;
  if (exhausted(p)) {
    p.onScreenDisplay.setActionBar("§cSem fôlego!");
    return;
  }
  let cost = Math.max(15, COST.dodge * (1 - 0.02 * (total(d, "des") - 1)));
  if (d.cls === "arqueiro") cost *= ORIGENS.arqueiro.esquiva;
  for (const f of custoDaEsquiva) cost *= f(p);
  r.livreEm = 0; // esquivar solta a arma
  r.fila = undefined;
  const free = d.cls === "monge" && t >= r.freeDodgeAt;
  if (free) r.freeDodgeAt = t + ORIGENS.monge.esquivaCada;
  else if (!spendSt(p, cost)) return;

  const mv = p.inputInfo.getMovementVector();
  const { fwd, right } = basisFromYaw(guinadaDaCamera(p) ?? p.getRotation().y); // câmera presa: as direções são as da tela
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
    p.clearVelocity(); // zera o momentum atual: a esquiva fica consistente e imediata, sprint ou parado
    p.applyKnockback({ x: dx * 1.4, z: dz * 1.4 }, 0.2);
  } catch {}
  r.dodgeStartTick = t;
  r.dodgeUntil = t + (d.cls === "assassino" ? Math.round(IFRAMES * ORIGENS.assassino.esquiva) : IFRAMES);
  playAct(p, "dodge");
  visualEsquiva.vulto = false;
  for (const f of aoEsquivar) f(p);
  dodgeFeel(p);
  speedTrail(p, COL.branco, visualEsquiva.vulto ? 3 : 5, false);
  if (!visualEsquiva.vulto) {
    fx(p.dimension, "fendas:smoke", { ...p.location, y: p.location.y + 0.4 }, { color: [0.85, 0.88, 0.95, 0.6], count: 6, radius: 0.3, size: 0.35, speed: 0.4 });
    fx(p.dimension, "fendas:mote", { ...p.location, y: p.location.y + 1 }, { color: COL.vento, count: 6, speed: 0.8, size: 0.08 });
    // rastro de "pós-imagem" ao longo da trajetória
    fx(p.dimension, "fendas:mote", { x: p.location.x - dx * 0.5, y: p.location.y + 0.9, z: p.location.z - dz * 0.5 }, { color: COL.vento, count: 4, speed: 0.3, size: 0.07 });
  }
  sound(p.dimension, "mob.phantom.swoop", p.location, 0.5, 1.6);
}

// --------------- movimentação v0.4 ---------------
/** investida para frente (chão); gatilho: duplo toque de Pular sem agachar */
export function tryDash(p: Player) {
  if (!canAct(p)) return;
  const r = getRT(p);
  const t = now();
  if (t < r.dashCdUntil || exhausted(p)) return;
  if (!spendSt(p, deCorrida(p, DASH_COST))) return;
  r.dashCdUntil = t + DASH_CD;
  let { fwd } = basisFromYaw(p.getRotation().y);
  const lt = lockTarget(p);
  if (lt) fwd = norm({ x: lt.location.x - p.location.x, y: 0, z: lt.location.z - p.location.z }); // dash vai até o alvo travado
  try {
    p.clearVelocity();
    p.applyImpulse({ x: fwd.x * DASH_SPEED, y: 0.08, z: fwd.z * DASH_SPEED });
  } catch {}
  playAct(p, "dash");
  for (const f of aoInvestir) f(p);
  dashFeel(p);
  speedTrail(p, COL.vento, 7, true);
  sound(p.dimension, "mob.phantom.swoop", p.location, 0.4, 1.3);
}
/** investida no ar; gatilho: Pular duas vezes sem estar no chão; 1 por salto */
export function tryAirDash(p: Player) {
  if (!canAct(p)) return;
  const r = getRT(p);
  if (r.airDashUsed || exhausted(p)) return;
  if (!spendSt(p, deCorrida(p, AIRDASH_COST))) return;
  r.airDashUsed = true;
  const { fwd } = basisFromYaw(p.getRotation().y);
  try {
    p.applyImpulse({ x: fwd.x * AIRDASH_SPEED, y: 0.12, z: fwd.z * AIRDASH_SPEED });
  } catch {}
  playAct(p, "dash");
  for (const f of aoInvestir) f(p);
  dashFeel(p);
  speedTrail(p, COL.gelo, 7, true);
}
/** deslize; gatilho: agachar enquanto correndo */
export function trySlide(p: Player) {
  if (!canAct(p)) return;
  const r = getRT(p);
  const t = now();
  if (t < r.slideUntil + SLIDE_CD || exhausted(p) || !p.isOnGround) return;
  if (!spendSt(p, deCorrida(p, SLIDE_COST))) return;
  r.slideUntil = t;
  const { fwd } = basisFromYaw(p.getRotation().y);
  try {
    p.applyImpulse({ x: fwd.x * SLIDE_SPEED, y: 0, z: fwd.z * SLIDE_SPEED });
  } catch {}
  playAct(p, "slide");
  fx(p.dimension, "fendas:smoke", p.location, { color: [0.6, 0.6, 0.6, 0.5], count: 8, radius: 0.4 });
  sound(p.dimension, "mob.rabbit.jump", p.location, 0.5, 0.7);
}
/** detecta uma borda de 1-2 blocos à frente enquanto pula contra uma parede e impulsiona para cima */
function tryMantle(p: Player) {
  const r = getRT(p);
  const t = now();
  if (t < r.mantleCdUntil || t < r.livreEm || !canAct(p)) return; // no meio de um golpe ou técnica, não escala
  if (p.isOnGround || p.isSwimming) return;
  let v: { x: number; y: number; z: number };
  try {
    v = p.getVelocity();
  } catch {
    return;
  }
  if (v.y <= 0 || v.y > 0.7) return; // só no início da subida do pulo
  const { fwd } = basisFromYaw(p.getRotation().y);
  const loc = p.location;
  const ax = Math.floor(loc.x + fwd.x * 0.65);
  const az = Math.floor(loc.z + fwd.z * 0.65);
  try {
    const feetY = Math.floor(loc.y);
    const wallFeet = p.dimension.getBlock({ x: ax, y: feetY, z: az });
    const wallHead = p.dimension.getBlock({ x: ax, y: feetY + 1, z: az });
    const clearAbove = p.dimension.getBlock({ x: ax, y: feetY + 2, z: az });
    const headroom = p.dimension.getBlock({ x: Math.floor(loc.x), y: feetY + 2, z: Math.floor(loc.z) });
    const solid = (b?: { isAir: boolean; isLiquid: boolean; typeId: string }) => !!b && !b.isAir && !b.isLiquid && !/^(fendas:luz_|minecraft:light_block)/.test(b.typeId); // clarões das técnicas são blocos de luz
    if (solid(wallFeet) && solid(wallHead) && !solid(clearAbove) && !solid(headroom)) {
      if (!spendSt(p, MANTLE_COST)) return;
      r.mantleCdUntil = t + MANTLE_CD;
      p.clearVelocity();
      p.applyImpulse({ x: fwd.x * 0.35, y: 0.55, z: fwd.z * 0.35 });
      playAct(p, "mantle");
      fx(p.dimension, "fendas:mote", up(loc, 1.2), { color: COL.vento, count: 8, speed: 0.6, size: 0.09 });
    }
  } catch {}
}


// --------------- HUD ---------------
// A HUD (barras estilo Souls no canto superior esquerdo) foi movida para
// ui/hud.ts (glifos customizados + RP/ui/hud_screen.json). Este laço de tick
// continua chamando hud(p) a cada tick par, só que agora é a função importada.

// --------------- clique ---------------
/** som e tremor da câmera junto com o impacto, e não com o clique */
/** o som da arma cortando o ar; o do acerto sai em peso.ts, só se acertar */
function noImpacto(p: Player, act: string) {
  if (TIPOS[weaponKind(maoDe(p))]) system.runTimeout(() => p.isValid && somDoCorte(p, act), Math.max(1, impactoDe(act) - 2));
}
/** Decide qual golpe saiu. Pode ser chamado de dentro do evento de dano, então o que mexe no mundo vai em system.run. */
function clique(p: Player, item: ItemStack | undefined, peloDano: boolean) {
  const d = getData(p);
  const r = getRT(p);
  const t = now();
  r.cliqueEm = t;
  r.peloDano = peloDano;
  toqueCancela(p); // antes de tudo: o clique que espera na fila também é ataque, não troca de alvo
  // sem fôlego: o clique não vira golpe, e o dano que o jogo daria é cancelado (r.engoliu)
  if (exhausted(p)) {
    r.fila = undefined;
    r.engoliu = t;
    return;
  }
  // montado numa vassoura: nem golpe nem artefato (magia/vassouras.ts)
  if (r.voando) {
    r.fila = undefined;
    r.engoliu = t;
    system.run(() => p.isValid && naVassoura(p));
    return;
  }
  // transformado (races/formas.ts): garras e afins no lugar da arma; o dano que o jogo daria com ela é engolido
  if (golpeDeForma(p, p.isSneaking)) {
    r.fila = undefined;
    r.engoliu = t;
    return;
  }
  if (cliqueHooks.some((h) => h(p))) {
    r.fila = undefined;
    r.engoliu = t;
    return;
  }
  // peso: a arma ainda está no golpe anterior. O clique espera a vez, em vez de cortar o golpe no meio
  if (t < r.livreEm && TIPOS[weaponKind(item)]) {
    r.fila = { ate: r.livreEm + 6, arma: item?.typeId ?? "", nativo: r.fila?.nativo };
    r.engoliu = t;
    return;
  }
  r.fila = undefined;
  const heavy = p.isSneaking;
  system.run(() => {
    try {
      if (p.isValid) viraParaAlvo(p);
    } catch (e) {
      log("virar para o alvo falhou", String(e));
    }
  });
  const tipo = weaponFamily(item);
  // agachado logo depois de defender: a resposta vem no lugar do pesado
  let esp = (heavy ? guardaGancho.resposta?.(p, tipo.id, Math.round(COST.heavy * (tipo.folego ?? 1) * (d.cls === "guerreiro" ? ORIGENS.guerreiro.pesado : 1)), HEAVY_MULT) : undefined) ?? qualEspecial(r, tipo.id, heavy, t);
  // Guerreiro que acabou de defender: este pesado (resposta, carregado ou simples) cansa menos e abala mais
  const revide = heavy && (!esp || !!esp.resposta || esp === TIPOS[tipo.id]?.especiais.carregado) && revidePronto(p);
  if (revide) gastaRevide(p);
  r.revideAte = 0;
  if (esp) {
    if (revide) esp = { ...esp, custo: esp.custo * ORIGENS.guerreiro.revide.custo, postura: esp.postura * ORIGENS.guerreiro.revide.postura };
    const e_ = esp;
    const fraco = exhausted(p) || !spendSt(p, e_.custo);
    Object.assign(r, { heavyUntil: 0, comboStep: 0, pendingExpiry: 0, lastSwingTick: t, carga: 0 });
    agendaImpacto(p, tipo.id, e_.act, e_, (q) => {
      q.especial = { mult: e_.mult, postura: e_.postura, ate: now() + 1, resposta: e_.resposta };
      q.weakUntil = fraco ? now() + 1 : 0;
    });
    system.run(() => {
      playAct(p, e_.act);
      swingTrail(p, e_.act as never, tipo.color, e_.mult > 2);
    });
    noImpacto(p, e_.act);
    return;
  }
  r.especial = undefined;
  let cost = Math.round((heavy ? COST.heavy : COST.light) * (tipo.folego ?? 1));
  if (heavy && d.cls === "guerreiro") cost *= ORIGENS.guerreiro.pesado;
  if (revide) cost *= ORIGENS.guerreiro.revide.custo;
  if (heavy) {
    const fraco = exhausted(p) || !spendSt(p, cost);
    if (fraco) r.weakUntil = now() + 8;
    r.heavyUntil = t + 8;
    if (revide) r.revideAte = t + 8;
    r.comboStep = 0; // golpe pesado quebra a sequência de golpes leves
    r.lastSwingTick = t;
    r.carga = 0;
    agendaImpacto(p, tipo.id, heavyActId(tipo.id), undefined, (q) => {
      Object.assign(q, { especial: undefined, pendingExpiry: 0, heavyUntil: now() + 1, weakUntil: fraco ? now() + 1 : 0, revideAte: revide ? now() + 1 : 0 });
    });
    const mainhandHeavy = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
    const heavyFam = weaponFamily(mainhandHeavy);
    system.run(() => {
      const act = heavyActId(heavyFam.id);
      playAct(p, act);
      swingTrail(p, act, heavyFam.color, true);
    });
    noImpacto(p, heavyActId(heavyFam.id));
  } else {
    r.heavyUntil = 0;
    // v0.4: combo — avança com ritmo, quebra se perder a janela, pune o spam
    const mainhand = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
    const fam = weaponFamily(mainhand);
    const gap = t - r.lastSwingTick;
    let step: number;
    let spam = false;
    if (r.comboStep > 0 && r.comboFamily === fam.id && t <= r.comboDeadline) {
      if (gap < fam.minGap) {
        step = r.comboStep; // golpe fora do ritmo: não avança a sequência
        spam = true;
      } else {
        step = r.comboStep >= fam.steps ? 1 : r.comboStep + 1;
      }
    } else {
      step = 1; // janela perdida ou troca de arma: nova sequência
    }
    r.comboStep = step;
    r.comboFamily = fam.id;
    r.lastSwingTick = t;
    r.comboDeadline = t + fam.window;
    r.pendingStep = step;
    r.pendingFamily = fam.id;
    r.pendingExpiry = t + 4;
    if (spam) cost *= 1.4; // custa mais e não progride: pune o botão-espeto
    const fraco = exhausted(p) || !spendSt(p, cost);
    if (fraco) r.weakUntil = now() + 8;
    const big = step === fam.steps;
    const actId = big ? finisherActId(fam.id) : comboActId(fam.id, step);
    // clique apressado com a lâmina ainda a caminho não gera outro dano
    if (!spam || !r.atual || t >= r.atual.fim)
      agendaImpacto(p, tipo.id, actId, undefined, (q) => {
        Object.assign(q, { especial: undefined, heavyUntil: 0, pendingStep: step, pendingFamily: fam.id, pendingExpiry: now() + 1, weakUntil: fraco ? now() + 1 : 0 });
      });
    system.run(() => {
      playAct(p, actId);
      swingTrail(p, actId, fam.color, big);
    });
    noImpacto(p, actId);
  }
}

// --------------- laço ---------------
export function startCombat() {
  startGolpes();
  // cliques que esperavam a arma ficar livre
  system.runInterval(() => {
    const t = now();
    for (const p of world.getAllPlayers()) {
      const r = getRT(p);
      const f = r.fila;
      if (!f || t < r.livreEm) continue;
      r.fila = undefined;
      const item = maoDe(p);
      if (t > f.ate + 6 || (item?.typeId ?? "") !== f.arma) continue;
      try {
        r.engoliu = -9;
        clique(p, item, false);
        if (r.atual && r.atual.t0 === t) r.atual.nativo ??= f.nativo;
      } catch (e) {
        log("golpe da fila falhou", String(e));
      }
    }
  }, 1);
  world.beforeEvents.entityHurt.subscribe(onHurtBefore);

  world.afterEvents.entityDie.subscribe((ev) => {
    const id = ev.deadEntity.id;
    system.runTimeout(() => forgetMarks(id), 5);
  });

  world.afterEvents.playerSwingStart.subscribe((ev) => {
    if (ev.swingSource !== "Attack") return;
    const r = getRT(ev.player);
    // o dano deste mesmo clique chegou antes e já decidiu o golpe
    if (r.peloDano && now() - r.cliqueEm <= 1) return void (r.peloDano = false);
    clique(ev.player, ev.heldItemStack, false);
  });

  world.afterEvents.playerButtonInput.subscribe((ev) => {
    const p = ev.player;
    if (ev.newButtonState !== ButtonState.Pressed) {
      if (ev.button === InputButton.Sneak) toqueSolta(p);
      return;
    }
    const d = getData(p);
    const r = getRT(p);
    const t = now();
    if (ev.button === InputButton.Jump) {
      toqueCancela(p);
      if (d.dodge === "sj" && p.isSneaking) {
        tryDodge(p);
        return;
      }
      // v0.4: duplo toque de Pular (sem agachar) = investida — no chão ou no ar
      const doubleTap = t - r.lastJumpTapTick <= DOUBLE_TAP_WINDOW;
      r.lastJumpTapTick = t;
      if (doubleTap && !p.isSneaking) {
        if (p.isOnGround) tryDash(p);
        else tryAirDash(p);
      }
    }
    if (ev.button === InputButton.Sneak) {
      // v0.4: agachar correndo = deslize (não conflita com a esquiva de duplo-agachar: só dispara se já estiver em sprint)
      if (p.isSprinting) {
        trySlide(p);
        return;
      }
      toqueComeca(p);
      if (onSneakTap(p)) return; // trava de mira (2 toques; 3 no modo "agachar duas vezes")
      if (d.dodge === "dd") {
        if (now() - r.lastSneak <= 7) {
          r.lastSneak = -100;
          tryDodge(p);
        } else r.lastSneak = now();
      }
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
        if (!r.sustenta && !r.voando && !manaDoGolem.has(d)) r.mp = Math.min(mm, r.mp + (mpRegenPerSec(d, t - r.lastCombat < 120) * fatorRegen(p)) / 10);
        if (r.st > ms) r.st = ms;
        if (p.isOnGround) r.airDashUsed = false; // libera outra investida aérea ao pisar no chão
        else tryMantle(p); // detecta borda à frente enquanto sobe de um pulo
        if (k % 2 === 0) hud(p);
        if (k % 50 === 0) applyVigor(p);
      } catch {}
    }
  }, 2);
}
