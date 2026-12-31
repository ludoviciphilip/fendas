/**
 * Passivas das origens mágicas (0.15.52): o que cada uma faz a mais. Dão afinidade, não exclusividade: qualquer um aprende
 * qualquer magia. Nada rende sem inimigo ou aliado de verdade, e todo laço tem teto. ⚖ os números estão em PASSIVAS.
 * O Pacto do Bruxo (pagar com vida) fica em combat/state.ts.
 */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { hurtHooks } from "../combat/combat";
import { getRT, maxMp } from "../combat/state";
import { cura } from "../core/cura";
import { getData } from "../core/data";
import { semHabilidade, COL, alive, dealDamage, enemiesNear, fx, health, isEnemy, living, now, playersNear, sound, up } from "../core/util";
import { aoSoltar, esticaRuim } from "./ajustes";
import { sustentando } from "./conjuracao";
import { solto } from "./efeitos";
import { SINAL_DE } from "./sinais";
import { CONSTANTES } from "./varinhas_dados";
import { estadoHud } from "../ui/estado_hud";

const ESPERA = 160;
export const PASSIVAS = {
  /** Mago: anel a mais em volta do estouro (blocos), parte do dano nele, mana por alvo além do primeiro e teto sobre o que a magia custou */
  mago: { anel: 2, dano: 0.5, porAlvo: 4, teto: 0.5 },
  /** Bruxo: quanto as maldições duram a mais, quantos pulos, alcance, mana por morte e teto por maldição lançada */
  bruxo: { dura: 1.4, pulos: 2, alcance: 6, porMorte: 5, pote: 10 },
  /** Feiticeiro: multiplicador da magia carregada, espera que carrega sozinha e quanto tempo o golpe tem para chegar */
  feiticeiro: { mult: 1.6, espera: ESPERA, janela: 80 },
  /** Druida: parte da vida que sobra para o mais ferido, regeneração, descanso e alcance */
  druida: { parte: 0.08, regen: 120, cada: 200, alcance: 12 },
  /** Bardo: alcance e duração da desafinação, quanto o desafinado fere, ganho por amigo e máximo de amigos */
  bardo: { alcance: 8, dura: 100, dano: 0.85, porAmigo: 0.15, amigos: 3, perto: 12 },
};

const cls = (p: Entity | undefined) => (p?.typeId === "minecraft:player" ? getData(p as Player).cls : "");

// ======================= MAGO =======================
/** o estouro de mana ecoa num anel em volta (quem já levou não leva de novo) e, com dois ou mais, devolve mana */
export function ecoArcano(p: Player, dim: Dimension, centro: Vector3, raio: number, dano: number, pegos: Entity[], custo: number) {
  if (cls(p) !== "mago" || !pegos.length) return;
  const M = PASSIVAS.mago;
  system.runTimeout(() => {
    if (!p.isValid) return;
    const ja = new Set(pegos.map((e) => e.id));
    let n = pegos.length;
    const fora = (enemiesNear(dim, centro, raio + M.anel, p) as Entity[]).filter((e) => !ja.has(e.id) && living(e));
    for (const e of fora) if (semHabilidade(() => dealDamage(e, dano * M.dano, p, "magic", "arcano"))) n++;
    if (fora.length) {
      solto(dim, "mg_estouro_mana", centro, raio + M.anel);
      sound(dim, "random.orb", centro, 0.7, 0.7);
    }
    if (n < 2) return;
    const r = getRT(p);
    r.mp = Math.min(maxMp(getData(p)), r.mp + Math.min(M.porAlvo * (n - 1), custo * M.teto));
    fx(dim, "fendas:mote", up(p.location, 1.2), { color: COL.arcano, count: 8, speed: 0.6, size: 0.12 });
  }, 8);
}

// ======================= BRUXO =======================
/** quanto duram as maldições de quem lança */
export const duraPraga = (dono: Entity | undefined, ticks: number) => Math.round(esticaRuim(dono, ticks) * (cls(dono) === "bruxo" ? PASSIVAS.bruxo.dura : 1));
/** mana que as mortes ainda podem devolver: enche a cada maldição lançada, nunca acumula */
const pote = new Map<string, number>();
export const novaPraga = (p: Player) => void pote.set(p.id, PASSIVAS.bruxo.pote);
export function morreuMaldito(dono: Player) {
  if (cls(dono) !== "bruxo") return;
  const v = Math.min(PASSIVAS.bruxo.porMorte, pote.get(dono.id) ?? 0);
  if (v <= 0) return;
  pote.set(dono.id, (pote.get(dono.id) ?? 0) - v);
  const r = getRT(dono);
  r.mp = Math.min(maxMp(getData(dono)), r.mp + v);
}
/** para quem a maldição de um morto pula: o inimigo livre mais perto. undefined se não for Bruxo ou se os pulos acabaram */
export function herdaPraga(dono: Player, morto: string, onde: Vector3, pulos: number, livre: (e: Entity) => boolean): Entity | undefined {
  const B = PASSIVAS.bruxo;
  if (cls(dono) !== "bruxo" || pulos >= B.pulos) return undefined;
  const d = (e: Entity) => Math.hypot(e.location.x - onde.x, e.location.y - onde.y, e.location.z - onde.z);
  const o = (enemiesNear(dono.dimension, onde, B.alcance, dono) as Entity[])
    .filter((e) => e.id !== morto && isEnemy(e) && living(e) && livre(e))
    .sort((a, b) => d(a) - d(b))[0];
  if (o) fx(o.dimension, "fendas:converge", up(o.location, 1), { color: COL.maldicao, radius: 1.2, life: 0.4, count: 16 });
  return o;
}

// ======================= FEITICEIRO =======================
const ELEMENTOS = new Set(["fogo", "agua", "gelo", "raio"]);
/** magia elemental de um golpe: as sustentadas, as canções e o que não fere ficam de fora */
export const elementoDe = (id: string) => {
  const m = SKILLS[id], s = SINAL_DE[id];
  return m && m.school !== "cancao" && m.base > 0 && !CONSTANTES.has(id) && s && ELEMENTOS.has(s) ? s : undefined;
};
interface Carga {
  elemento?: string;
  quando: number;
  /** golpe carregado em curso: até quando vale, e em quem caiu */
  foco?: { ate: number; alvo?: string };
}
const cargas = new Map<string, Carga>();
/** a próxima magia elemental já está carregada só de esperar */
export const cargaPronta = (p: Player) => now() - (cargas.get(p.id)?.quando ?? -ESPERA) >= ESPERA;
/** chamada antes de a magia sair (alguns golpes são na hora). Devolve quem desfaz, se ela não sair */
export function antesDaMagia(p: Player, id: string): () => void {
  const el = cls(p) === "feiticeiro" ? elementoDe(id) : undefined;
  if (!el) return () => {};
  const antes = cargas.get(p.id);
  const carregada = cargaPronta(p) || (!!antes?.elemento && antes.elemento !== el);
  cargas.set(p.id, { elemento: el, quando: now(), foco: carregada ? { ate: now() + PASSIVAS.feiticeiro.janela } : undefined });
  if (carregada) {
    try {
      p.onScreenDisplay.setActionBar("§d✦ Magia carregada!");
    } catch {}
    orbes(p, 6);
    sound(p.dimension, "beacon.power", p.location, 0.6, 1.8);
  }
  return () => void (antes ? cargas.set(p.id, antes) : cargas.delete(p.id));
}
function orbes(p: Player, n: number) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + now() * 0.1;
    fx(p.dimension, "fendas:orb", { x: p.location.x + Math.cos(a) * 0.8, y: p.location.y + 1.2, z: p.location.z + Math.sin(a) * 0.8 }, { color: COL.sobrecarga, size: 0.18, life: 0.5 });
  }
}
/** magia que fere mais tarde (brasa que gruda, lança cravada, prisão): guarda a carga da hora em que saiu. Devolve o multiplicador
 *  para o alvo do golpe tardio; se a carga já caiu em outro, vale 1 */
export function guardaCarga(p: Player): (alvo: Entity) => number {
  const f = cargas.get(p.id)?.foco;
  const vale = f && now() <= f.ate ? f : undefined;
  return (alvo) => {
    if (!vale || (vale.alvo && vale.alvo !== alvo.id)) return 1;
    vale.alvo = alvo.id;
    return PASSIVAS.feiticeiro.mult;
  };
}
/** por quanto o golpe de magia em `alvo` sai multiplicado: um alvo só por carga (magia/formas.ts chama em todo toque) */
export function focoNoAlvo(p: Player, alvo: Entity, dominio: string): number {
  const f = cargas.get(p.id)?.foco;
  if (!f || now() > f.ate || !ELEMENTOS.has(dominio) || (f.alvo && f.alvo !== alvo.id)) return 1;
  if (!f.alvo) {
    f.alvo = alvo.id;
    fx(alvo.dimension, "fendas:burst", up(alvo.location, 1), { color: COL.sobrecarga, count: 28, speed: 6, size: 0.14 });
    sound(alvo.dimension, "random.explode", alvo.location, 0.5, 1.7);
  }
  return PASSIVAS.feiticeiro.mult;
}
estadoHud.push((p) => (cls(p) === "feiticeiro" && cargaPronta(p) ? "§d✦ Carga " : ""));

// ======================= DRUIDA =======================
const descanso = new Map<string, number>();
/** magias de vida e de reforço: depois de uma delas, a seiva procura quem mais precisa */
export const daSeiva = (id: string) => SINAL_DE[id] === "vida" || SINAL_DE[id] === "bencao";
export function seiva(p: Player, id: string) {
  if (cls(p) !== "druida" || !daSeiva(id)) return;
  const D = PASSIVAS.druida;
  const frac = (a: Player) => {
    const h = health(a)!;
    return h.currentValue / h.effectiveMax;
  };
  const a = playersNear(p.dimension, p.location, D.alcance)
    .filter((x) => living(x) && frac(x) < 0.999 && now() >= (descanso.get(x.id) ?? 0))
    .sort((x, y) => frac(x) - frac(y))[0];
  if (!a) return;
  descanso.set(a.id, now() + D.cada);
  cura(a, health(a)!.effectiveMax * D.parte);
  a.addEffect("regeneration", D.regen, { amplifier: 0, showParticles: false });
  fx(a.dimension, "fendas:leaves", up(a.location, 1.6), { color: COL.natureza, count: 14, radius: 0.6, speed: 1 });
  sound(a.dimension, "random.orb", a.location, 0.6, 0.8);
}

// ======================= BARDO =======================
/** amigos de verdade por perto alongam o controle e barateiam as canções do Bardo: 1 = nada */
export function coroDe(p: Player): number {
  if (cls(p) !== "bardo") return 1;
  const B = PASSIVAS.bardo;
  const n = playersNear(p.dimension, p.location, B.perto).filter((x) => x.id !== p.id && living(x)).length;
  return 1 + B.porAmigo * Math.min(B.amigos, n);
}
/** inimigo desafinado e até quando: renova, não soma */
const desafinados = new Map<string, number>();
export const desafinado = (e: Entity) => now() < (desafinados.get(e.id) ?? 0);
export function desafina(p: Player) {
  if (cls(p) !== "bardo" || !living(p)) return;
  const B = PASSIVAS.bardo;
  for (const e of enemiesNear(p.dimension, p.location, B.alcance, p) as Entity[]) {
    if (!alive(e) || !isEnemy(e)) continue;
    desafinados.set(e.id, now() + B.dura);
    fx(e.dimension, "fendas:mote", up(e.location, 2.2), { color: COL.raio, count: 3, speed: 0.4, size: 0.1 });
  }
}
const eCancao = (id: string | undefined) => !!id && SKILLS[id]?.school === "cancao";

// ======================= GANCHOS =======================
aoSoltar.push((p, id) => {
  seiva(p, id);
  if (eCancao(id)) desafina(p);
});
// o dano dos inimigos é do script: o efeito de fraqueza do jogo não o diminui
hurtHooks.push((ev) => {
  const de = ev.damageSource.damagingEntity;
  if (de && ev.hurtEntity.typeId === "minecraft:player" && desafinado(de)) ev.damage *= PASSIVAS.bardo.dano;
});
world.afterEvents.worldLoad.subscribe(() => {
  system.runInterval(() => {
    if (desafinados.size > 300) desafinados.clear();
    for (const p of world.getAllPlayers())
      try {
        if (eCancao(sustentando(p))) desafina(p);
        else if (cls(p) === "feiticeiro" && cargaPronta(p) && now() - getRT(p).lastCombat < 200) orbes(p, 3);
      } catch {}
  }, 20);
  world.afterEvents.playerLeave.subscribe((ev) => [pote, cargas, descanso].forEach((m) => m.delete(ev.playerId)));
});

export const passivaTeste = { cargas, pote, descanso, desafinados };
