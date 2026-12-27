/**
 * O que os moldes dividem: achar lugar livre sem tocar em construção, montar cenário temporário, bonecos que nunca ferem
 * nem fogem, golpes recebidos por eles e a mira de quem lança. Contrato dos moldes em docs/MISSOES.md.
 */
import { Block, BlockPermutation, Dimension, Entity, EntityDamageCause, Player, Vector3, system } from "@minecraft/server";
import { MoldeId } from "../../build/fontes";
import { hurtHooks } from "../../combat/combat";
import { fxFor, sound } from "../../core/util";
import { emCenario, poeCenario, temporario, tiraCenario } from "../../magia/temporarios";
import { Molde, Participante, Sinais, Tentativa, diz, marca, missaoDe } from "../etapas";

export interface Quadro {
  /** bloco do começo, na altura de quem está de pé */
  base: Vector3;
  f: { x: number; z: number };
  s: { x: number; z: number };
}
/** ponto do cenário: d à frente, w à direita, y acima do chão */
export interface P3 {
  d: number;
  w: number;
  y?: number;
}

export const bloco = (dim: Dimension, q: Vector3): Block | undefined => {
  try {
    return dim.getBlock(q);
  } catch {
    return undefined; // fora do mundo carregado
  }
};
const solido = (b: Block | undefined) => !!b && !b.isAir && !b.isLiquid;
const livre = (b: Block | undefined) => !!b && (b.isAir || b.typeId.startsWith("minecraft:light_block") || b.typeId.startsWith("fendas:luz_"));

export const quadro = (t: Tentativa): Quadro => t.m.q;
export const ponto = (q: Quadro, p: P3): Vector3 => ({ x: q.base.x + q.f.x * p.d + q.s.x * p.w, y: q.base.y + (p.y ?? 0), z: q.base.z + q.f.z * p.d + q.s.z * p.w });
export const meio = (v: Vector3): Vector3 => ({ x: v.x + 0.5, y: v.y, z: v.z + 0.5 });
/** posição do mundo dentro do cenário (d, w contados do meio do bloco do começo) */
export function relativo(q: Quadro, v: Vector3) {
  const dx = v.x - (q.base.x + 0.5),
    dz = v.z - (q.base.z + 0.5);
  return { d: dx * q.f.x + dz * q.f.z, w: dx * q.s.x + dz * q.s.z, y: v.y - q.base.y };
}
export const dist = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
export const plano = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.z - b.z);

export interface Espaco {
  /** precisam de chão e de dois blocos de ar em cima */
  chao?: P3[];
  /** precisam só estar no ar */
  ar?: P3[];
  /** o quadro segue os pontos cardeais (frente = leste), para o que depende do sol */
  leste?: boolean;
}
export function area(d0: number, d1: number, w0: number, w1: number): P3[] {
  const out: P3[] = [];
  for (let d = d0; d <= d1; d++) for (let w = w0; w <= w1; w++) out.push({ d, w });
  return out;
}

/** procura perto da origem um lugar em que tudo caiba só em ar: nada do que alguém construiu é trocado */
export function acha(t: Tentativa, e: Espaco): boolean {
  // num lugar de verdade o quadro é dado: quem confere o espaço é o cenário ao ser posto (só entra em ar)
  if (t.m.fixo) return !!(t.m.q = t.m.fixo);
  return procura(t, e) || (!!(t.missao.config as { tablado?: boolean })?.tablado && tablado(t, e));
}
/** sem chão livre (brejo, casa apertada): um tablado de tábuas por cima, que sai junto com a cena */
function tablado(t: Tentativa, e: Espaco): boolean {
  if (!e.chao?.length) return false;
  const todos = [...e.chao, ...(e.ar ?? [])];
  const ds = todos.map((p) => p.d),
    ws = todos.map((p) => p.w);
  const piso = area(Math.min(...ds) - 1, Math.max(...ds) + 1, Math.min(...ws) - 1, Math.max(...ws) + 1);
  const v = t.frente;
  const f = Math.abs(v.x) > Math.abs(v.z) ? { x: Math.sign(v.x), z: 0 } : { x: 0, z: Math.sign(v.z) || 1 };
  const s = { x: -f.z, z: f.x };
  const o = { x: Math.floor(t.origem.x), y: Math.floor(t.origem.y + 0.1), z: Math.floor(t.origem.z) };
  const vago = (p: Vector3) => livre(bloco(t.dim, p)) && !emCenario(t.dim, p) && !temporario(t.dim, p);
  for (const dy of [1, 2, 3, 4, 6, 8]) {
    const q: Quadro = { base: { x: o.x, y: o.y + dy, z: o.z }, f, s };
    const cabe = piso.every((p) => [-1, 0, 1].every((y) => vago(ponto(q, { ...p, y })))) && todos.every((p) => vago(ponto(q, p)));
    if (!cabe) continue;
    t.m.q = q;
    return poe(t, piso.map((p) => ponto(q, { ...p, y: -1 })), "minecraft:spruce_planks");
  }
  return false;
}
function procura(t: Tentativa, e: Espaco): boolean {
  const v = t.frente;
  const f0 = e.leste ? { x: 1, z: 0 } : Math.abs(v.x) > Math.abs(v.z) ? { x: Math.sign(v.x), z: 0 } : { x: 0, z: Math.sign(v.z) || 1 };
  const frentes = e.leste ? [f0] : [f0, { x: -f0.z, z: f0.x }, { x: f0.z, z: -f0.x }, { x: -f0.x, z: -f0.z }];
  const o = { x: Math.floor(t.origem.x), y: Math.floor(t.origem.y + 0.1), z: Math.floor(t.origem.z) };
  const vago = (p: Vector3) => livre(bloco(t.dim, p)) && !emCenario(t.dim, p) && !temporario(t.dim, p);
  for (const dy of [0, 1, -1, 2, -2])
    for (const d0 of [0, 3, -3, 6, -6, 10, -10])
      for (const lado of [0, -4, 4, -8, 8])
        for (const f of frentes) {
          const s = { x: -f.z, z: f.x };
          const q: Quadro = { base: { x: o.x + f.x * d0 + s.x * lado, y: o.y + dy, z: o.z + f.z * d0 + s.z * lado }, f, s };
          const cabeChao = (e.chao ?? []).every((p) => {
            const a = ponto(q, p);
            return solido(bloco(t.dim, { x: a.x, y: a.y - 1, z: a.z })) && vago(a) && vago({ x: a.x, y: a.y + 1, z: a.z });
          });
          if (cabeChao && (e.ar ?? []).every((p) => vago(ponto(q, p)))) {
            t.m.q = q;
            return true;
          }
        }
  return false;
}

/** põe blocos de cenário (só onde há ar); `estados` ajusta o bloco posto. false = não coube */
export function poe(t: Tentativa, onde: Vector3[], tipo: string, estados?: Record<string, boolean | number | string>): boolean {
  const blocos = onde.map((q) => bloco(t.dim, q));
  if (blocos.some((b) => !livre(b))) return false;
  if (!poeCenario(blocos as Block[], tipo, t.missao.molde.dura + 100)) return false;
  (t.m.blocos ??= []).push(...onde.map((q) => ({ ...q })));
  if (estados) estado(t, onde, tipo, estados);
  return true;
}
export function estado(t: Tentativa, onde: Vector3[], tipo: string, estados: Record<string, boolean | number | string>) {
  for (const q of onde) bloco(t.dim, q)?.setPermutation(BlockPermutation.resolve(tipo, estados));
}
/** troca um bloco que já é do cenário (acender, abrir); continua voltando ao que era antes */
export function troca(t: Tentativa, q: Vector3, tipo: string, estados?: Record<string, boolean | number | string>) {
  tiraCenario(t.dim, [q]);
  t.m.blocos = (t.m.blocos ?? []).filter((v: Vector3) => v.x !== q.x || v.y !== q.y || v.z !== q.z);
  poe(t, [q], tipo, estados);
}
export function tira(t: Tentativa, q: Vector3) {
  tiraCenario(t.dim, [q]);
  t.m.blocos = (t.m.blocos ?? []).filter((v: Vector3) => v.x !== q.x || v.y !== q.y || v.z !== q.z);
}
export function limpaCenario(t: Tentativa) {
  if (t.m.blocos?.length) tiraCenario(t.dim, t.m.blocos);
  t.m.blocos = [];
}

/** alvo ou figurante da missão: parado, sem força, nunca ferido; volta ao posto se o empurrarem */
export function boneco(t: Tentativa, onde: Vector3, nome: string, tipo = "minecraft:husk", preso = true): Entity {
  let e = t.dim.spawnEntity(tipo as any, onde);
  for (let i = 0; i < 8 && e.getComponent("minecraft:is_baby"); i++) {
    e.remove();
    e = t.dim.spawnEntity(tipo as any, onde);
  }
  marca(t, e);
  for (const [ef, amp] of [["slowness", 255], ["weakness", 255], ["fire_resistance", 0]] as const)
    try {
      e.addEffect(ef, t.missao.molde.dura + 200, { amplifier: amp, showParticles: false });
    } catch {}
  if (tipo === "fendas:npc") e.triggerEvent("fendas:fixar");
  e.nameTag = nome;
  if (preso) posto(t, e, onde);
  return e;
}
export const posto = (t: Tentativa, e: Entity, onde: Vector3) => (t.m.postos ??= new Map<string, { e: Entity; onde: Vector3 }>()).set(e.id, { e, onde: { ...onde } });
export function some(t: Tentativa, e: Entity | undefined) {
  if (!e) return;
  try {
    t.m.postos?.delete(e.id);
    if (e.isValid) e.remove();
  } catch {}
}
/** quem saiu do posto volta */
export function segura(t: Tentativa) {
  for (const { e, onde } of t.m.postos?.values() ?? []) if (e.isValid && dist(e.location, onde) > 0.25) e.teleport(onde);
}
export function move(t: Tentativa, e: Entity, onde: Vector3) {
  posto(t, e, onde);
  if (e.isValid) e.teleport(onde);
}

/** golpe que um alvo da missão recebeu de quem faz a missão */
export interface Golpe {
  quem: string;
  alvo: string;
  /** golpe de arma ou de mão; o resto é magia */
  fisico: boolean;
  /** flecha ou outro projétil */
  tiro: boolean;
  quando: number;
  /** quem golpeou estava fora do chão na hora */
  noAr?: boolean;
}
/** tira da fila os golpes desta pessoa */
export function golpes(t: Tentativa, q: Participante): Golpe[] {
  const fila: Golpe[] = t.m.golpes ?? [];
  t.m.golpes = fila.filter((g) => g.quem !== q.id);
  return fila.filter((g) => g.quem === q.id);
}

// os alvos nunca ferem ninguém, e ninguém de fora mexe neles
hurtHooks.push((ev) => {
  const alvo = ev.hurtEntity,
    de = ev.damageSource.damagingEntity;
  if (de && de.typeId !== "minecraft:player" && de.hasTag("fendas_missao")) ev.cancel = true;
  if (!alvo.hasTag("fendas_missao")) return;
  ev.cancel = true;
  if (de?.typeId !== "minecraft:player") return;
  const t = missaoDe(de as Player);
  if (!t || !alvo.hasTag(`fendas_missao:${t.num}`)) return;
  const fila: Golpe[] = (t.m.golpes ??= []);
  const c = ev.damageSource.cause;
  const g: Golpe = { quem: de.id, alvo: alvo.id, fisico: c === EntityDamageCause.entityAttack, tiro: c === EntityDamageCause.projectile, quando: system.currentTick, noAr: !(de as Player).isOnGround && !(de as Player).isInWater };
  if (!fila.some((x) => x.quem === g.quem && x.alvo === g.alvo && g.quando - x.quando < 6)) fila.push(g);
});

/** a pessoa olha para o ponto: dentro do alcance e do ângulo (graus) */
export function mira(p: Player, alvo: Vector3, alcance: number, graus: number): boolean {
  const o = p.getHeadLocation(),
    v = p.getViewDirection();
  const x = alvo.x - o.x,
    y = alvo.y - o.y,
    z = alvo.z - o.z;
  const n = Math.hypot(x, y, z);
  return n <= alcance && (n < 0.5 || (x * v.x + y * v.y + z * v.z) / (n * Math.hypot(v.x, v.y, v.z)) >= Math.cos((graus * Math.PI) / 180));
}

/** um brilho pequeno sobre uma peça, só para quem faz a missão */
export function brilho(t: Tentativa, v: Vector3, cor: [number, number, number, number] = [1, 0.85, 0.45, 0.8]) {
  fxFor([...t.gente.values()].map((q) => q.p).filter((p) => p.isValid), "fendas:mote", v, { color: cor, count: 2, speed: 0.15, life: 0.8 });
}
export const toca = (t: Tentativa, som: string, onde: Vector3, tom = 1, volume = 1) => sound(t.dim, som, onde, volume, tom);
export const lider = (t: Tentativa, q: Participante) => t.gente.keys().next().value === q.id;
/** falha leve: um passo para trás, nunca castigo */
export function volta(t: Tentativa, texto: string) {
  t.n = Math.max(0, t.n - 1);
  diz(t, texto);
  for (const q of t.gente.values()) if (q.p.isValid) toca(t, "note.bass", q.p.location, 0.6, 0.6);
}
export const acertou = (t: Tentativa, onde: Vector3, tom = 1.4) => toca(t, "random.orb", onde, tom, 0.8);

export interface Peca {
  id: MoldeId;
  texto: string;
  meta: number;
  /** minutos até o lugar se soltar */
  minutos?: number;
  /** monta a cena; devolve o motivo quando não cabe */
  monta: (t: Tentativa) => string | undefined;
  /** onde cada um começa (padrão: o começo do quadro), e para onde olha */
  comeco?: P3;
  olha?: P3;
  passo?: (t: Tentativa, q: Participante, s: Sinais) => void;
  /** a magia emprestada saiu */
  usou?: (t: Tentativa, q: Participante) => void;
  limpa?: (t: Tentativa) => void;
  /** uma pessoa saiu: devolver o que se tirou dela */
  sai?: (t: Tentativa, q: Participante) => void;
}
export const SEM_LUGAR = "Não há espaço livre aqui para montar a lição. Tente num lugar mais aberto.";

/** um molde de uma etapa só, com o que todos repetem: levar ao começo, segurar os bonecos e desfazer a cena */
export function molde(k: Peca): Molde {
  return {
    id: k.id,
    vagas: 6,
    dura: 20 * 60 * (k.minutos ?? 10),
    raio: 64,
    prepara: (t) => k.monta(t),
    sai: k.sai,
    chega(t, q) {
      const c = quadro(t);
      q.p.teleport(meio(ponto(c, k.comeco ?? { d: 0, w: 0 })), { facingLocation: meio(ponto(c, k.olha ?? { d: 6, w: 0, y: 1 })) });
      for (const e of [...t.gente.values()]) if (e.p.isValid) diz(t, `§7${k.texto}`, e);
    },
    etapas: [
      {
        texto: k.texto,
        meta: k.meta,
        passo(t, q, s) {
          if (lider(t, q)) segura(t);
          k.passo?.(t, q, s);
        },
        sinal(t, q, f) {
          if (f.t === "usou" && f.id === t.missao.magia) k.usou?.(t, q);
        },
      },
    ],
    limpa(t) {
      try {
        k.limpa?.(t);
      } finally {
        limpaCenario(t);
        t.m.postos?.clear();
      }
    },
  };
}
