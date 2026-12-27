/**
 * Sementes Travessas: sementinhas que saem quicando atrás dos inimigos e prendem os pés deles; as que não acham
 * ninguém viram flores que curam um pouco quem passa por cima (docs/MAGIA.md). Nada vai ao mundo como bloco.
 */
import { Dimension, Entity, Player, Vector3, system } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, afterSpell, overchargeMult, potencia } from "../classes/abilities";
import { lockTarget } from "../combat/lockon";
import { getData } from "../core/data";
import { RGBA, add, alive, enemiesNear, fx, health, living, norm, sound, up } from "../core/util";
import { defineConjuracao } from "./conjuracao";
import { forte } from "./estados";
import { alcanca, pulso, toca } from "./formas";
import { nivelDe } from "./maestria";
import { chaoEm, nasce, some } from "./seguidores";
import { aoPerderDono, firma, inimigoDe, plano, poeProp, vira, vivoPerto } from "./travessas";
import { enraiza } from "./vida";

export const SEMENTES_ID = "sementes_travessas";
export const TIPO_SEMENTE = "fendas:semente_travessa";
const VERDE: RGBA = [0.5, 0.9, 0.35, 0.9];
const PETALA: RGBA = [1, 0.62, 0.85, 1];

/** ⚖ tempos em ticks; dano como fração da potência da magia */
export const SEMENTES = {
  quantas: 5,
  canteiro: 7,
  vel: 0.3,
  busca: 14,
  longeDoDono: 28,
  /** sem ninguém por este tempo, vira flor */
  desiste: 120,
  raiz: 50,
  cadaDano: 14,
  dano: 0.35,
  flor: 200,
  florCanteiro: 280,
  cura: 0.06,
  curaCanteiro: 0.08,
  /** teto por pessoa em cada lançamento, em fração da vida */
  teto: 0.18,
  tetoCanteiro: 0.24,
  queda: 3,
  degrau: 1.1,
};

interface Semente {
  e: Entity;
  /** 0 correndo, 1 presa num pé, 2 flor */
  fase: 0 | 1 | 2;
  t: number;
  alvo?: Entity;
  /** para onde passeia sem ninguém */
  rumo: number;
  chao: number;
  filha?: boolean;
  visitas: Set<string>;
}
export interface Plantio {
  p: Player;
  dim: Dimension;
  dano: number;
  praga: boolean;
  canteiro: boolean;
  sementes: Semente[];
  curado: Map<string, number>;
  /** quem já foi preso neste plantio: uma vez cada */
  pegos: Set<string>;
  fim?: () => void;
}
const plantios = new Map<string, Plantio>();

export function encerraSementes(dono: string) {
  const s = plantios.get(dono);
  if (!s) return;
  plantios.delete(dono);
  for (const x of s.sementes) some(x.e);
  s.sementes.length = 0;
  s.fim?.();
}

/** cada semente num inimigo diferente; o travado primeiro, depois o mais perto */
function procura(s: Plantio, x: Semente): Entity | undefined {
  const travado = lockTarget(s.p)?.id;
  const ocupados = new Set(s.sementes.filter((o) => o !== x && o.fase < 2 && o.alvo).map((o) => o.alvo!.id));
  const de = x.e.location;
  return enemiesNear(s.dim, de, SEMENTES.busca, s.p)
    .filter((e) => (inimigoDe(s.p, e) || e.id === travado) && !ocupados.has(e.id) && !s.pegos.has(e.id) && vivoPerto(s.p, e, SEMENTES.busca + 4) && alcanca(s.dim, up(de, 0.4), e))
    .sort((a, b) => Number(b.id === travado) - Number(a.id === travado) || plano(a.location, de) - plano(b.location, de))[0];
}

/** um saltinho na direção pedida; sobe degrau, contorna e não se joga em abismo */
function quica(s: Plantio, x: Semente, para: Vector3, vel: number): boolean {
  const q = x.e.location;
  const base = Math.atan2(para.z - q.z, para.x - q.x);
  for (const desvio of [0, 0.9, -0.9]) {
    const a = base + desvio;
    const nx = q.x + Math.cos(a) * vel,
      nz = q.z + Math.sin(a) * vel;
    const chao = chaoEm(s.dim, nx, x.chao, nz);
    if (chao === undefined || chao - x.chao > SEMENTES.degrau || x.chao - chao > SEMENTES.queda) continue;
    x.chao = chao;
    x.e.teleport({ x: nx, y: chao + Math.abs(Math.sin(x.t * 0.45)) * 0.45, z: nz });
    vira(x.e, { x: nx + Math.cos(a), y: chao, z: nz + Math.sin(a) });
    if (x.t % 7 === 0) sound(s.dim, "dig.grass", x.e.location, 0.3, 1.8);
    return true;
  }
  x.e.teleport({ x: q.x, y: x.chao, z: q.z });
  return false;
}

function prende(s: Plantio, x: Semente, alvo: Entity) {
  x.fase = 1;
  x.t = 0;
  s.pegos.add(alvo.id);
  poeProp(x.e, "fendas:estado", 1);
  sound(s.dim, "use.roots", alvo.location, 0.8, 1.2);
  fx(s.dim, "fendas:burst", up(alvo.location, 0.2), { color: VERDE, count: 8, speed: 1.6, size: 0.09 });
  // forte, elite e chefe só ficam lentos
  if (forte(alvo)) alvo.addEffect("slowness", SEMENTES.raiz, { amplifier: 1, showParticles: false });
  else enraiza(alvo, SEMENTES.raiz);
}

function viraFlor(s: Plantio, x: Semente) {
  x.fase = 2;
  x.t = 0;
  x.alvo = undefined;
  x.e.teleport({ x: x.e.location.x, y: x.chao, z: x.e.location.z });
  poeProp(x.e, "fendas:estado", 2);
  sound(s.dim, "block.sweet_berry_bush.place", x.e.location, 0.7, 1.4);
  fx(s.dim, "fendas:burst", up(x.e.location, 0.3), { color: PETALA, count: 6, speed: 1, size: 0.08 });
}

function cura(s: Plantio, x: Semente) {
  const max = s.canteiro ? SEMENTES.tetoCanteiro : SEMENTES.teto;
  for (const q of s.dim.getPlayers({ location: x.e.location, maxDistance: 1.3 })) {
    const h = health(q);
    if (x.visitas.has(q.id) || !living(q) || !h || h.currentValue >= h.effectiveMax || (s.curado.get(q.id) ?? 0) >= max - 0.001) continue;
    const parte = Math.min(s.canteiro ? SEMENTES.curaCanteiro : SEMENTES.cura, max - (s.curado.get(q.id) ?? 0));
    x.visitas.add(q.id);
    s.curado.set(q.id, (s.curado.get(q.id) ?? 0) + parte);
    h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * parte));
    fx(s.dim, "fendas:twinkle", up(q.location, 1), { color: PETALA, count: 3, size: 0.2, life: 0.6 });
    sound(s.dim, "random.orb", q.location, 0.4, 1.8);
  }
}

function semeia(s: Plantio, onde: Vector3, rumo: number, filha = false) {
  const chao = chaoEm(s.dim, onde.x, onde.y, onde.z) ?? Math.floor(onde.y);
  const e = nasce(s.dim, TIPO_SEMENTE, { x: onde.x, y: chao, z: onde.z });
  if (e) s.sementes.push({ e, fase: 0, t: 0, rumo, chao, filha, visitas: new Set() });
}

/** um tick de uma semente. false = some */
function passoDe(s: Plantio, x: Semente): boolean {
  if (!x.e.isValid) return false;
  x.t++;
  if (x.fase === 2) {
    if (x.t % 4 === 0) cura(s, x);
    if (x.t % 30 === 0) fx(s.dim, "fendas:mote", up(x.e.location, 0.5), { color: PETALA, count: 1, speed: 0.2, size: 0.06 });
    return x.t < (s.canteiro ? SEMENTES.florCanteiro : SEMENTES.flor);
  }
  if (x.fase === 1) {
    const a = x.alvo!;
    if (!alive(a) || !living(a)) {
      // Praga: a raiz solta duas novas (que não soltam mais)
      if (s.praga && !x.filha) for (const d of [-1.6, 1.6]) semeia(s, x.e.location, x.rumo + d, true);
      return false;
    }
    const l = a.location;
    x.e.teleport({ x: l.x + Math.cos(x.rumo) * 0.35, y: l.y, z: l.z + Math.sin(x.rumo) * 0.35 });
    if ((x.t - 1) % SEMENTES.cadaDano === 0) {
      toca(s.p, a, { dominio: "luz", dano: s.dano * SEMENTES.dano, miudo: true }, x.e.location);
      firma(a);
      fx(s.dim, "fendas:mote", up(l, 0.3), { color: VERDE, count: 3, speed: 0.6, size: 0.09 });
    }
    return x.t < SEMENTES.raiz;
  }
  if (x.alvo && !vivoPerto(s.p, x.alvo, SEMENTES.busca + 4)) x.alvo = undefined;
  if (!x.alvo && x.t % 4 === 1) x.alvo = procura(s, x);
  const a = x.alvo;
  if (a) {
    if (plano(x.e.location, a.location) < 0.9 && Math.abs(a.location.y - x.chao) < 2) prende(s, x, a);
    else quica(s, x, a.location, SEMENTES.vel);
  } else if (x.t < 18) {
    // sem ninguém: espalha em volta e espera
    const q = x.e.location;
    quica(s, x, add(q, { x: Math.cos(x.rumo), y: 0, z: Math.sin(x.rumo) }), SEMENTES.vel * 0.7);
  } else if (x.t >= SEMENTES.desiste) viraFlor(s, x);
  if (x.fase === 0 && x.t >= SEMENTES.desiste * 2) viraFlor(s, x);
  return true;
}

function passo(s: Plantio): boolean {
  if (!living(s.p)) return false;
  // as filhas entram no fim da lista e só andam no próximo tick
  for (const x of [...s.sementes]) {
    if (passoDe(s, x)) continue;
    some(x.e);
    s.sementes.splice(s.sementes.indexOf(x), 1);
  }
  return s.sementes.length > 0;
}

export function solta(p: Player, dano: number): boolean {
  encerraSementes(p.id); // um plantio por jogador: lançar de novo troca
  const dim = p.dimension;
  const d = getData(p);
  const via = nivelDe(d, SEMENTES_ID) >= 5 ? d.maestria?.[SEMENTES_ID]?.via : undefined;
  const s: Plantio = { p, dim, dano, praga: via === "a", canteiro: via === "b", sementes: [], curado: new Map(), pegos: new Set() };
  const v = p.getViewDirection();
  const f = norm({ x: v.x || 0, y: 0, z: v.z || 0.01 });
  const frente = Math.atan2(f.z, f.x);
  const n = s.canteiro ? SEMENTES.canteiro : SEMENTES.quantas;
  for (let k = 0; k < n; k++) {
    const a = frente + (k / (n - 1) - 0.5) * 2.6;
    semeia(s, { x: p.location.x + Math.cos(a) * 0.9, y: p.location.y, z: p.location.z + Math.sin(a) * 0.9 }, a);
  }
  if (!s.sementes.length) return false;
  const fim = pulso(p, SEMENTES.desiste * 2 + SEMENTES.florCanteiro + 40, 1, () => passo(s), () => encerraSementes(p.id));
  if (!fim) {
    for (const x of s.sementes) some(x.e);
    return false;
  }
  s.fim = fim;
  plantios.set(p.id, s);
  sound(dim, "item.bone_meal.use", p.location, 1, 1.2);
  fx(dim, "fendas:burst", up(p.location, 0.6), { color: VERDE, count: 10, speed: 2, size: 0.08 });
  return true;
}

defineConjuracao(SEMENTES_ID, { tempo: 20, gesto: "slam", cor: VERDE, som: "dig.grass", tom: 1.3 });
ABILITIES.set(SEMENTES_ID, {
  id: SEMENTES_ID,
  name: "Sementes Travessas",
  desc: "Sementes saem pulando atrás dos inimigos e prendem os pés deles com raízes. As que não acham ninguém viram flores que curam um pouco quem passa por cima. Os fortes e os chefes só ficam lentos. Lançar de novo troca o plantio.",
  mp: 28,
  cd: 240,
  cast: (p) => {
    if (!solta(p, SKILLS[SEMENTES_ID].base * potencia() * overchargeMult(p).mult)) return false;
    afterSpell(p);
    return true;
  },
});
aoPerderDono(encerraSementes);

export const sementesTeste = { plantios };
