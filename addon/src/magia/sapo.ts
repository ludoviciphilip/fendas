/**
 * Sapo do Brejo: um sapo enorme que puxa um inimigo com a língua, engole e cospe em cima dos outros (docs/MAGIA.md).
 *
 * O engolido é sempre a MESMA entidade: fica invisível e sem agir junto da boca. `soltaPreso` é a única porta de saída,
 * pode ser chamada quantas vezes for, e a marca gravada nele deixa a varredura devolvê-lo depois de queda do servidor.
 */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, afterSpell, overchargeMult, potencia } from "../classes/abilities";
import { hurtHooks } from "../combat/combat";
import { lockTarget } from "../combat/lockon";
import { efeitoHostil, podeFerir } from "../combat/pvp";
import { getData } from "../core/data";
import { RGBA, add, alive, dealDamage, enemiesNear, fx, isEnemy, line, living, log, msg, mul, norm, sound, sub, up, vidaNoGolpe } from "../core/util";
import { faixaDe } from "../realm/faixas";
import { defineConjuracao } from "./conjuracao";
import { forte } from "./estados";
import { alcanca, pulso, toca } from "./formas";
import { freios } from "./freios";
import "./ilusao"; // ele escreve freios.distraido por cima; o daqui soma ao dele
import { MARCA, chaoEm, nasce, some, vazio } from "./seguidores";
import { nivelDe } from "./maestria";

export const SAPO_ID = "sapo_brejo";
export const TIPO_SAPO = "fendas:sapo_brejo";
const PRESO = "fendas_engolido";
const PROP = "fendas:sapo";
const LODO: RGBA = [0.42, 0.62, 0.16, 0.95];
const LINGUA: RGBA = [1, 0.45, 0.55, 1];

/** ⚖ tempos em ticks; dano como fração da potência da magia */
export const SAPO = {
  ciclos: 2,
  /** maestria a partir da qual ganha uma abocanhada */
  nivelMais: 3,
  /** não começa outra abocanhada depois disto; o `teto` corta de vez */
  novo: 250,
  teto: 340,
  busca: 14,
  longeDoDono: 24,
  lingua: 8,
  salto: 4,
  surge: 16, olha: 10, pulo: 12, puxa: 14, toca: 6, engole: 12, cheio: 16, cospe: 14, solta: 5, voo: 9, pausa: 8, some: 16,
  /** sem ninguém para pegar por este tempo, mergulha */
  espera: 20,
  area: 3,
  parteArea: 0.6,
  lambida: 0.5,
  /** lentidão da lambida */
  lento: 60,
  /** lodo: fração da potência por segundo, e por quanto tempo */
  lodo: 0.2, lodoDura: 100, respingo: 0.1, respingoDura: 60,
  gula: 0.7,
  lodoForte: 1.6, lodoMais: 40, poca: 100, pocaRaio: 2,
};

const EFEITOS = ["invisibility", "slowness", "weakness"];
/** quem nunca cabe na boca (ou explodiria lá dentro) */
const GRANDES = new Set(
  "ravager ghast happy_ghast iron_golem hoglin zoglin warden wither ender_dragon elder_guardian polar_bear camel sniffer creeper".split(" ").map((t) => "minecraft:" + t),
);

type Fase = "surge" | "olha" | "pulo" | "lingua" | "engole" | "cheio" | "cospe" | "pausa" | "some";
/** fendas:estado de cada fase (contrato com o modelo) */
const ESTADO: Record<Fase, number> = { surge: 1, olha: 0, pulo: 2, lingua: 3, engole: 4, cheio: 5, cospe: 6, pausa: 0, some: 7 };

export interface Preso {
  e: Entity;
  dono: string;
  origem: Vector3;
}
export interface Sapo {
  p: Player;
  e: Entity;
  dim: Dimension;
  dano: number;
  gula: boolean;
  lodo: boolean;
  fase: Fase;
  t: number;
  idade: number;
  feitos: number;
  max: number;
  semAlvo: number;
  alvo?: Entity;
  /** último atingido: não repete se houver outro */
  ultimo?: string;
  preso?: string;
  de?: Vector3;
  para?: Vector3;
  fim?: () => void;
}
const sapos = new Map<string, Sapo>();
const presos = new Map<string, Preso>();
/** quem acabou de sair não toma a queda do voo */
const soltos = new Map<string, number>();

const antes = freios.distraido;
freios.distraido = (e) => !!antes?.(e) || presos.has(e.id);

function tentar(oque: string, f: () => void) {
  try {
    f();
  } catch (x) {
    log("sapo: " + oque + " falhou", String(x));
  }
}
const yawPara = (de: Vector3, q: Vector3) => (Math.atan2(-(q.x - de.x), q.z - de.z) * 180) / Math.PI;
const plano = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.z - b.z);
const lerp = (a: Vector3, b: Vector3, k: number) => add(a, mul(sub(b, a), k));
function livre(dim: Dimension, de: Vector3, ate: Vector3): boolean {
  const d = sub(ate, de);
  const l = Math.hypot(d.x, d.y, d.z);
  if (l < 0.3) return true;
  try {
    return !dim.getBlockFromRay(de, norm(d), { maxDistance: l, includePassableBlocks: false, includeLiquidBlocks: false });
  } catch {
    return false;
  }
}
/** chão firme, perto da altura de `ref` e à vista dele */
function lugar(dim: Dimension, ref: Vector3, q: Vector3, desnivel = 2): Vector3 | undefined {
  const y = chaoEm(dim, q.x, ref.y, q.z);
  if (y === undefined || Math.abs(y - ref.y) > desnivel) return undefined;
  const r = { x: q.x, y, z: q.z };
  return livre(dim, up(ref, 0.8), up(r, 0.8)) ? r : undefined;
}

// ---------------- prender e soltar ----------------
export function engolivel(e: Entity): boolean {
  try {
    if (e.typeId === "minecraft:player" || !isEnemy(e) || forte(e) || faixaDe(e) !== "comum" || GRANDES.has(e.typeId)) return false;
    if (e.typeId.startsWith("fendas:selo") || [PRESO, MARCA, "fendas_boss_add", "fendas_selo_cle"].some((t) => e.hasTag(t))) return false;
    if (e.getHeadLocation().y - e.location.y > 2.4) return false;
    if (e.getComponent("minecraft:riding") || (e.getComponent("minecraft:rideable") as any)?.getRiders?.().length) return false;
    return !presos.has(e.id);
  } catch {
    return false; // na dúvida, só lambe
  }
}

function prende(s: Sapo, e: Entity) {
  const origem = { ...e.location };
  // o que ele já sentia volta na saída (há criaturas que nascem lentas de propósito)
  const ef: Record<string, [number, number]> = {};
  for (const id of EFEITOS) {
    const q = e.getEffect(id);
    if (q) ef[id] = [q.duration, q.amplifier];
  }
  // a marca vem antes de tudo: se o mundo cair daqui em diante, a varredura devolve
  e.setDynamicProperty(PROP, JSON.stringify({ ...origem, ef }));
  e.addTag(PRESO);
  presos.set(e.id, { e, dono: s.p.id, origem });
  s.preso = e.id;
  tentar("calar", () => {
    e.addEffect("slowness", SAPO.teto, { amplifier: 255, showParticles: false });
    e.addEffect("weakness", SAPO.teto, { amplifier: 255, showParticles: false });
  });
}

/** tira a marca e os efeitos e põe em `onde` (sem `onde`, o chão de onde foi tirado) */
function devolve(e: Entity, onde?: Vector3) {
  if (!e.isValid) return; // descarregou: a marca fica nele e a volta o devolve
  let marca: (Vector3 & { ef?: Record<string, [number, number]> }) | undefined;
  tentar("ler a marca", () => {
    const cru = e.getDynamicProperty(PROP);
    if (typeof cru === "string") marca = JSON.parse(cru);
  });
  const q = onde ?? (marca && { x: marca.x, y: marca.y, z: marca.z });
  for (const id of EFEITOS)
    tentar("devolver " + id, () => {
      e.removeEffect(id);
      const antes = marca?.ef?.[id];
      // -1 = sem fim
      if (antes) e.addEffect(id, antes[0] < 0 ? 20000000 : Math.max(1, antes[0]), { amplifier: antes[1], showParticles: false });
    });
  if (q) tentar("repor", () => void (e.clearVelocity(), e.teleport(q)));
  soltos.set(e.id, system.currentTick + 60);
  tentar("apagar a marca", () => void (e.removeTag(PRESO), e.setDynamicProperty(PROP, undefined)));
}

/** a única saída da boca. Idempotente */
export function soltaPreso(id: string, onde?: Vector3) {
  const x = presos.get(id);
  if (!x) return;
  presos.delete(id);
  devolve(x.e, onde);
}

/** sobrou marcado sem ninguém segurando (queda do servidor, área descarregada) */
export function restaura(e: Entity) {
  if (e.isValid && e.hasTag(PRESO) && !presos.has(e.id)) devolve(e);
}
function varre() {
  for (const d of ["overworld", "nether", "the_end", "fendas:arquipelago", "fendas:expedicoes"])
    tentar("varrer " + d, () => {
      for (const e of world.getDimension(d).getEntities({ tags: [PRESO] })) restaura(e);
    });
}

/** some sem aviso: solta o engolido e tira o sapo */
export function encerraSapo(dono: string) {
  const s = sapos.get(dono);
  if (!s) return;
  sapos.delete(dono);
  if (s.preso) soltaPreso(s.preso);
  some(s.e);
  s.fim?.();
}

// ---------------- alvo ----------------
function candidatos(s: Sapo): Entity[] {
  const de = s.e.location, olho = up(de, 0.8);
  const vale = (e: Entity) =>
    alive(e) && living(e) && !presos.has(e.id) && e.dimension.id === s.dim.id && plano(e.location, s.p.location) <= SAPO.longeDoDono && alcanca(s.dim, olho, e);
  const dist = (e: Entity) => plano(e.location, de) + Math.abs(e.location.y - de.y);
  // sozinho ele só escolhe monstro; amigo, bicho ou morador só quando o dono trava a mira nele
  const L = enemiesNear(s.dim, de, SAPO.busca).filter((e) => isEnemy(e) && vale(e)).sort((a, b) => dist(a) - dist(b));
  const t = lockTarget(s.p);
  if (t && podeFerir(s.p, t) && vale(t) && dist(t) <= SAPO.busca + 2) return [t, ...L.filter((e) => e.id !== t.id)];
  return L;
}
export function escolhe(s: Sapo): Entity | undefined {
  const L = candidatos(s);
  return L.find((e) => e.id !== s.ultimo) ?? L[0];
}

// ---------------- lodo ----------------
interface Lodo {
  e: Entity;
  p: Player;
  dano: number;
  ate: number;
  prox: number;
}
const lodos = new Map<string, Lodo>();
const pocas: { dim: Dimension; c: Vector3; p: Player; dano: number; ate: number; prox: number }[] = [];
/** dano por segundo; sujar de novo renova, não soma */
function suja(p: Player, e: Entity, dano: number, dura: number) {
  if (!alive(e) || !living(e)) return;
  const t = system.currentTick;
  const x = lodos.get(e.id);
  if (x) Object.assign(x, { p, dano: Math.max(dano, x.ate > t ? x.dano : 0), ate: Math.max(x.ate, t + dura) });
  else lodos.set(e.id, { e, p, dano, ate: t + dura, prox: t + 20 });
}
function passoLodo() {
  const t = system.currentTick;
  for (const [id, x] of lodos) {
    if (!alive(x.e) || !living(x.e) || !x.p.isValid) {
      lodos.delete(id);
      continue;
    }
    if (t >= x.prox && !presos.has(id)) {
      x.prox = t + 20;
      tentar("lodo", () => {
        dealDamage(x.e, x.dano, x.p, "magic", "arcano", true);
        fx(x.e.dimension, "fendas:mote", up(x.e.location, 1), { color: LODO, count: 6, speed: 0.6, size: 0.12 });
      });
    }
    if (t >= x.ate) lodos.delete(id);
  }
  for (let i = pocas.length - 1; i >= 0; i--) {
    const q = pocas[i];
    if (t >= q.ate || !q.p.isValid) {
      pocas.splice(i, 1);
      continue;
    }
    if (t < q.prox) continue;
    q.prox = t + 10;
    tentar("poça", () => {
      for (let k = 0; k < 8; k++) {
        const a = (k / 8) * Math.PI * 2 + t * 0.07, r = SAPO.pocaRaio * (0.35 + 0.65 * ((k % 3) / 2));
        fx(q.dim, "fendas:mote", { x: q.c.x + Math.cos(a) * r, y: q.c.y + 0.15, z: q.c.z + Math.sin(a) * r }, { color: LODO, count: 2, speed: 0.2, size: 0.14 });
      }
      for (const e of enemiesNear(q.dim, q.c, SAPO.pocaRaio, q.p)) {
        if (presos.has(e.id)) continue;
        suja(q.p, e, q.dano, 40);
        efeitoHostil(e, "slowness", 20, { amplifier: 1, showParticles: false });
      }
    });
  }
}

// ---------------- o ciclo ----------------
function vai(s: Sapo, fase: Fase) {
  s.fase = fase;
  s.t = 0;
  tentar("pose", () => {
    s.e.setProperty("fendas:estado", ESTADO[fase]);
    if (fase !== "lingua") s.e.setProperty("fendas:lingua", 0);
  });
}
const vira = (s: Sapo, q: Vector3) => tentar("virar", () => s.e.setRotation({ x: 0, y: yawPara(s.e.location, q) }));
function frente(s: Sapo): Vector3 {
  const a = (s.e.getRotation().y * Math.PI) / 180;
  return { x: -Math.sin(a), y: 0, z: Math.cos(a) };
}
export function boca(s: Sapo): Vector3 {
  const q = add(add(s.e.location, mul(frente(s), 0.55)), { x: 0, y: 0.35, z: 0 });
  return vazio(s.dim, q) ? q : up(s.e.location, 0.35);
}
const croac = (s: Sapo, som: string, tom: number, vol = 1) => sound(s.dim, som, s.e.location, vol, tom);

/** o engolido segue na boca; false = saiu de lá por fora (morreu, descarregou) */
function carrega(s: Sapo, onde = boca(s)): boolean {
  const x = s.preso ? presos.get(s.preso) : undefined;
  if (!x) return false;
  if (!alive(x.e) || !living(x.e)) {
    soltaPreso(s.preso!);
    return false;
  }
  x.e.clearVelocity();
  x.e.teleport(onde);
  return true;
}

function lambe(s: Sapo, e: Entity) {
  toca(s.p, e, { dominio: "agua", dano: s.dano * SAPO.lambida }, s.e.location);
  if (alive(e) && living(e)) efeitoHostil(e, "slowness", SAPO.lento, { amplifier: 1, showParticles: false });
  fx(s.dim, "fendas:burst", up(e.location, 1.2), { color: LINGUA, count: 10, speed: 2, size: 0.1 });
  sound(s.dim, "mob.slime.attack", e.location, 0.9, 1.4);
}

/** para onde cuspir: o inimigo mais perto, ou para longe do dono. Sempre em chão firme e sem parede no caminho */
export function destino(s: Sapo, quem: Entity): Vector3 {
  const de = s.e.location;
  const outros = enemiesNear(s.dim, de, 9).filter((e) => e.id !== quem.id && isEnemy(e) && living(e) && !presos.has(e.id));
  outros.sort((a, b) => plano(a.location, de) - plano(b.location, de));
  const rumos = outros.map((e) => e.location);
  const fora = norm({ x: de.x - s.p.location.x, y: 0, z: de.z - s.p.location.z });
  rumos.push(add(de, mul(fora.x || fora.z ? fora : frente(s), 5)));
  for (const r of rumos)
    for (const k of [1, 0.75, 0.5]) {
      const q = lugar(s.dim, de, { x: de.x + (r.x - de.x) * k, y: de.y, z: de.z + (r.z - de.z) * k }, 3);
      if (q) return q;
    }
  return presos.get(quem.id)?.origem ?? { ...de };
}

/** o cuspido bate no chão: fere ele e quem estiver perto, e deixa todos sujos */
function cai(s: Sapo, quem: Entity, onde: Vector3) {
  soltaPreso(quem.id, onde);
  const lodo = s.dano * (s.lodo ? SAPO.lodoForte : 1), mais = s.lodo ? SAPO.lodoMais : 0;
  const perto = enemiesNear(s.dim, onde, SAPO.area, s.p).filter((e) => e.id !== quem.id && !presos.has(e.id));
  toca(s.p, quem, { dominio: "agua", dano: s.dano, postura: 10 }, onde);
  suja(s.p, quem, lodo * SAPO.lodo, SAPO.lodoDura + mais);
  for (const e of perto) {
    toca(s.p, e, { dominio: "agua", dano: s.dano * SAPO.parteArea, postura: 6 }, onde);
    suja(s.p, e, lodo * SAPO.respingo, SAPO.respingoDura + mais);
  }
  if (s.lodo) pocas.push({ dim: s.dim, c: { ...onde }, p: s.p, dano: lodo * SAPO.respingo, ate: system.currentTick + SAPO.poca, prox: 0 });
  fx(s.dim, "fendas:burst", up(onde, 0.5), { color: LODO, count: 26, speed: 5, size: 0.16 });
  sound(s.dim, "mob.slime.big", onde, 1, 0.8);
}

/** um tick. false = acabou */
function passo(s: Sapo): boolean {
  const e = s.e;
  if (!e.isValid || !living(s.p) || plano(e.location, s.p.location) > SAPO.longeDoDono + 8) return false;
  s.idade++;
  s.t++;
  if (s.idade > SAPO.teto) return false;
  const dur = (n: number) => Math.max(SAPO.toca + 2, Math.round(n * (s.gula ? SAPO.gula : 1)));
  const fimDoCiclo = () => {
    s.feitos++;
    s.ultimo = s.alvo?.id;
    s.alvo = undefined;
    s.preso = undefined;
    vai(s, "pausa");
  };
  switch (s.fase) {
    case "surge":
      if (s.t >= SAPO.surge) vai(s, "olha");
      break;
    case "olha": {
      if (s.t === 1 || !s.alvo || !alive(s.alvo) || !living(s.alvo)) s.alvo = escolhe(s);
      if (!s.alvo) {
        if (++s.semAlvo >= SAPO.espera) vai(s, "some");
        break;
      }
      s.semAlvo = 0;
      vira(s, s.alvo.location);
      if (s.t === 2) croac(s, "mob.frog.ambient", 0.7);
      if (s.t < SAPO.olha) break;
      const d = plano(e.location, s.alvo.location);
      if (d > SAPO.lingua - 2) {
        // salta até uns passos do alvo; se o caminho não deixa, tenta a língua de onde está
        const rumo = norm({ x: s.alvo.location.x - e.location.x, y: 0, z: s.alvo.location.z - e.location.z });
        const k = Math.min(SAPO.salto, d - 3);
        const q = lugar(s.dim, e.location, add(e.location, mul(rumo, k))) ?? lugar(s.dim, e.location, add(e.location, mul(rumo, k / 2)));
        if (q) {
          s.de = { ...e.location };
          s.para = q;
          vai(s, "pulo");
          croac(s, "mob.frog.jump_to_block", 0.7);
          break;
        }
        if (d > SAPO.lingua) {
          s.ultimo = s.alvo.id;
          s.alvo = undefined;
          if (++s.semAlvo >= 3) vai(s, "some");
          else s.t = 0;
          break;
        }
      }
      vai(s, "lingua");
      croac(s, "mob.frog.tongue", 0.6);
      break;
    }
    case "pulo": {
      const k = Math.min(1, s.t / SAPO.pulo);
      const q = lerp(s.de!, s.para!, k);
      const alto = up(q, Math.sin(k * Math.PI) * 1.4);
      e.teleport(vazio(s.dim, alto) ? alto : q);
      if (s.t >= SAPO.pulo) {
        fx(s.dim, "fendas:burst", up(s.para!, 0.2), { color: LODO, count: 10, speed: 2.5, size: 0.1 });
        vai(s, "olha");
        s.t = 1; // mantém o alvo e a pausa de olhar
      }
      break;
    }
    case "lingua": {
      const alvo = s.alvo!;
      if (s.t <= SAPO.toca) {
        if (!alive(alvo) || !living(alvo) || alvo.dimension.id !== s.dim.id) return (vai(s, "olha"), true);
        vira(s, alvo.location);
        const d = plano(e.location, alvo.location);
        e.setProperty("fendas:lingua", Math.min(9, (d * s.t) / SAPO.toca));
        line(s.dim, "fendas:mote", boca(s), lerp(boca(s), up(alvo.location, 0.9), s.t / SAPO.toca), 0.5, { color: LINGUA, size: 0.12, life: 0.1, speed: 0 });
        if (s.t === SAPO.toca) {
          if (d > SAPO.lingua + 1 || !alcanca(s.dim, up(e.location, 0.8), alvo)) return (vai(s, "olha"), true);
          if (engolivel(alvo)) prende(s, alvo);
          else lambe(s, alvo);
        }
        break;
      }
      const x = s.preso ? presos.get(s.preso) : undefined;
      if (x) {
        const k = Math.min(1, (s.t - SAPO.toca) / (dur(SAPO.puxa) - SAPO.toca));
        const q = lerp(x.origem, boca(s), k);
        if (!carrega(s, q)) return (fimDoCiclo(), true);
        e.setProperty("fendas:lingua", Math.min(9, plano(e.location, q)));
        line(s.dim, "fendas:mote", boca(s), up(q, 0.6), 0.5, { color: LINGUA, size: 0.12, life: 0.1, speed: 0 });
      } else e.setProperty("fendas:lingua", Math.max(0, Math.min(9, plano(e.location, alvo.isValid ? alvo.location : e.location) * (1 - (s.t - SAPO.toca) / (dur(SAPO.puxa) - SAPO.toca)))));
      if (s.t < dur(SAPO.puxa)) break;
      if (!s.preso) return (fimDoCiclo(), true);
      x!.e.addEffect("invisibility", SAPO.teto, { amplifier: 1, showParticles: false });
      vai(s, "engole");
      croac(s, "mob.frog.eat", 0.6);
      break;
    }
    case "engole":
      if (!carrega(s)) return (fimDoCiclo(), true);
      if (s.t >= dur(SAPO.engole)) {
        vai(s, "cheio");
        croac(s, "mob.slime.squish", 0.5, 0.8);
      }
      break;
    case "cheio":
      if (!carrega(s)) return (fimDoCiclo(), true);
      if (s.t === Math.floor(dur(SAPO.cheio) / 2)) croac(s, "mob.frog.ambient", 0.45);
      if (s.t >= dur(SAPO.cheio)) {
        const x = presos.get(s.preso!)!;
        s.para = destino(s, x.e);
        vira(s, s.para);
        vai(s, "cospe");
      }
      break;
    case "cospe": {
      const x = s.preso ? presos.get(s.preso) : undefined;
      if (x && s.t < SAPO.solta) carrega(s);
      else if (x) {
        if (s.t === SAPO.solta) {
          s.de = boca(s);
          x.e.removeEffect("invisibility");
          croac(s, "random.burp", 0.7);
          croac(s, "mob.frog.hurt", 1.3, 0.8);
        }
        const k = Math.min(1, (s.t - SAPO.solta) / SAPO.voo);
        const q = lerp(s.de!, s.para!, k);
        const alto = up(q, Math.sin(k * Math.PI) * 1.8);
        if (!carrega(s, vazio(s.dim, alto) && vazio(s.dim, up(alto, 1)) ? alto : q)) return (fimDoCiclo(), true);
        fx(s.dim, "fendas:mote", up(q, 1), { color: LODO, count: 4, speed: 0.5, size: 0.14 });
        if (k >= 1) cai(s, x.e, s.para!);
      }
      if (s.t >= SAPO.cospe) fimDoCiclo();
      break;
    }
    case "pausa":
      if (s.t >= SAPO.pausa) vai(s, s.feitos >= s.max || s.idade >= SAPO.novo ? "some" : "olha");
      break;
    case "some":
      if (s.t === 1) {
        croac(s, "mob.frog.jump_to_block", 0.5);
        fx(s.dim, "fendas:burst", up(e.location, 0.4), { color: LODO, count: 18, speed: 3, size: 0.14 });
      }
      return s.t < SAPO.some;
  }
  return true;
}

function ondeNasce(p: Player): Vector3 | undefined {
  const a = (p.getRotation().y * Math.PI) / 180;
  const f = { x: -Math.sin(a), y: 0, z: Math.cos(a) }, l = { x: -f.z, y: 0, z: f.x };
  for (const d of [add(mul(l, 1.8), mul(f, 0.6)), add(mul(l, -1.8), mul(f, 0.6)), mul(l, 1.8), mul(f, -1.8), mul(f, 2.2), { x: 0, y: 0, z: 0 }]) {
    const q = lugar(p.dimension, p.location, add(p.location, d), 1.6);
    if (q) return q;
  }
  return undefined;
}

export function chamaSapo(p: Player, dano: number): boolean {
  encerraSapo(p.id); // um por jogador: lançar de novo troca
  const q = ondeNasce(p);
  if (!q) {
    msg(p, "§7Não há chão para o sapo saltar.");
    return false;
  }
  const dim = p.dimension;
  const e = nasce(dim, TIPO_SAPO, q);
  if (!e) return false;
  const m = getData(p).maestria?.[SAPO_ID];
  const nivel = nivelDe(getData(p), SAPO_ID);
  const via = nivel >= 5 ? m?.via : undefined;
  const s: Sapo = {
    p, e, dim, dano, gula: via === "a", lodo: via === "b", fase: "surge", t: 0, idade: 0, feitos: 0, semAlvo: 0,
    max: SAPO.ciclos + (nivel >= SAPO.nivelMais ? 1 : 0) + (via === "a" ? 1 : 0),
  };
  const fim = pulso(p, SAPO.teto + 2, 1, () => passo(s), () => encerraSapo(p.id));
  if (!fim) {
    some(e);
    return false;
  }
  s.fim = fim;
  sapos.set(p.id, s);
  e.setRotation({ x: 0, y: p.getRotation().y });
  vai(s, "surge");
  sound(dim, "mob.frog.jump_to_block", q, 1, 0.5);
  sound(dim, "mob.frog.ambient", q, 1, 0.6);
  fx(dim, "fendas:burst", up(q, 0.3), { color: LODO, count: 30, speed: 4, size: 0.16 });
  return true;
}

defineConjuracao(SAPO_ID, { tempo: 20, gesto: "cast_raise", cor: LODO, som: "mob.frog.ambient", tom: 0.8 });
ABILITIES.set(SAPO_ID, {
  id: SAPO_ID,
  name: "Sapo do Brejo",
  desc: "Um sapo enorme salta ao seu lado, puxa um inimigo com a língua, engole e cospe em cima dos outros. Quem sai da boca vem coberto de lodo, que continua ferindo. Os grandes demais ele só lambe, e ficam lentos. Lançar de novo troca o sapo.",
  mp: 35,
  cd: 280,
  cast: (p) => {
    if (!chamaSapo(p, SKILLS[SAPO_ID].base * potencia() * overchargeMult(p).mult)) return false;
    afterSpell(p);
    return true;
  },
});

// ---------------- o engolido e a limpeza ----------------
hurtHooks.push((ev) => {
  const alvo = ev.hurtEntity, de = ev.damageSource.damagingEntity, causa = ev.damageSource.cause as string;
  // quem está na boca não fere ninguém
  if (de && presos.has(de.id)) return void (ev.cancel = true);
  if (causa === "fall" && system.currentTick < (soltos.get(alvo.id) ?? 0)) return void (ev.cancel = true);
  const x = presos.get(alvo.id);
  if (!x || causa === "selfDestruct" || causa === "override") return;
  // o cenário não machuca quem está lá dentro
  if (causa === "suffocation" || causa === "fall" || causa === "contact" || causa === "flyIntoWall") return void (ev.cancel = true);
  if (ev.damage < vidaNoGolpe(alvo)) return;
  // morreria na boca: sai primeiro e morre fora, por conta do dono do sapo
  ev.cancel = true;
  presos.delete(alvo.id);
  system.run(() => {
    devolve(x.e);
    const dono = world.getAllPlayers().find((p) => p.id === x.dono);
    if (alive(x.e)) dealDamage(x.e, 100000, dono ?? de, "magic", "arcano");
  });
});

world.afterEvents.worldLoad.subscribe(() =>
  system.run(() => {
    system.runInterval(passoLodo, 2);
    system.runInterval(varre, 100);
    varre();
    world.afterEvents.entityLoad.subscribe((ev) => system.run(() => tentar("devolver carregado", () => restaura(ev.entity))));
    world.afterEvents.entityDie.subscribe((ev) => {
      lodos.delete(ev.deadEntity.id);
      if (ev.deadEntity.typeId === "minecraft:player") encerraSapo(ev.deadEntity.id);
    });
    world.afterEvents.playerDimensionChange.subscribe((ev) => encerraSapo(ev.player.id));
    world.afterEvents.playerLeave.subscribe((ev) => encerraSapo(ev.playerId));
  }),
);

export const sapoTeste = { sapos, presos, lodos, pocas, soltos, varre };
