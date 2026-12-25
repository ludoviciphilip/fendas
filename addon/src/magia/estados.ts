/**
 * Estados por criatura que reagem entre si (docs/MAGIA.md). O estado mora no alvo, não em quem lançou: a água de um
 * jogador e o raio de outro combinam sozinhos.
 *
 * Estado novo: `registraEstado(id, def)`. Reação nova: `registraReacao({ nome, elemento, sobre, roda })`.
 */
import { esticaRuim } from "./ajustes";
import { Entity, system, world } from "@minecraft/server";
import { ehForte } from "../realm/faixas";
import { COL, RGBA, alive, dealDamage, enemiesNear, fx, isTarget, living, log, now, playersNear, sound, up } from "../core/util";
import { liga, solto, tira } from "./efeitos";
import { podeFerir } from "../combat/pvp";

export type Estado = "molhado" | "chamas" | "gelado" | "congelado" | "eletrizado" | "oleo" | "bolha" | (string & {});
export type Elemento = "fogo" | "agua" | "gelo" | "raio" | "oleo";

export interface DefEstado {
  nome: string;
  dura: number; // ticks
  cor: RGBA;
  benefico?: boolean; // único tipo que pega em aliado
}
export const ESTADOS: Record<string, DefEstado> = {
  molhado: { nome: "Molhado", dura: 160, cor: [0.3, 0.6, 1, 0.9] },
  chamas: { nome: "Em chamas", dura: 60, cor: COL.fogo },
  gelado: { nome: "Gelado", dura: 60, cor: COL.gelo },
  congelado: { nome: "Congelado", dura: 50, cor: [0.85, 0.97, 1, 1] },
  eletrizado: { nome: "Eletrizado", dura: 40, cor: COL.raio },
  oleo: { nome: "Coberto de óleo", dura: 200, cor: [0.32, 0.25, 0.1, 1] },
  bolha: { nome: "Na bolha", dura: 200, cor: [0.55, 0.85, 1, 0.8], benefico: true },
};
export const registraEstado = (id: string, d: DefEstado) => void (ESTADOS[id] = d);
const DEIXA: Record<Elemento, Estado> = { fogo: "chamas", agua: "molhado", gelo: "gelado", raio: "eletrizado", oleo: "oleo" };

interface Marca {
  ate: number;
  fonte?: string;
}
interface Alvo {
  e: Entity;
  m: Map<Estado, Marca>;
}
const alvos = new Map<string, Alvo>();
/** o gelo desenhado em volta de quem está congelado */
const gelos = new Map<string, { e?: Entity; quebra: () => void; fim: number }>();
function desfazGelo(id: string, estilhaca: boolean) {
  const g = gelos.get(id);
  if (!g) return;
  gelos.delete(id);
  system.clearRun(g.fim);
  tira(g.e);
  if (estilhaca) g.quebra();
}
/** último choque desenhado em cada alvo */
const choques = new Map<string, number>();
function mostraChoque(e: Entity) {
  if (now() < (choques.get(e.id) ?? 0)) return;
  choques.set(e.id, now() + 12);
  solto(e.dimension, "mg_choque", e.location);
}
/** `${id}|${reação}` → tick em que pode de novo */
const recarga = new Map<string, number>();
/** quem acabou de descongelar não congela de novo logo em seguida */
const imune = new Map<string, number>();

/** ticks entre duas reações iguais no mesmo alvo */
export const INTERVALO = 40;
export const INTERVALO_FORTE = 120;
const DEGELO_IMUNE = 100;
/** o jogo descarta um golpe menor dentro de meio segundo do anterior: a reação precisa vir depois */
export const ATRASO_REACAO = 11;

const GRANDES = new Set(["minecraft:warden", "minecraft:wither", "minecraft:ender_dragon", "minecraft:elder_guardian"]);
/** chefes, elites fortes, Nomeados e jogadores: reagem mais fraco e nunca ficam parados */
export function forte(e: Entity): boolean {
  try {
    if (e.typeId === "minecraft:player" || GRANDES.has(e.typeId) || ehForte(e)) return true;
    return ["boss", "fendas_boss", "fendas_miniboss"].some((f) => e.matches({ families: [f] }));
  } catch {
    return false; // saiu do mundo no meio da conta
  }
}

/** estado ruim nunca pega em aliado: jogador só de inimigo ou de quem pode feri-lo (PvP); bicho de estimação e morador nunca de jogador */
export function podeAfetar(alvo: Entity, fonte: Entity | undefined, estado?: Estado): boolean {
  if (!alive(alvo)) return false;
  if (estado && ESTADOS[estado]?.benefico) return true;
  const deJogador = !fonte || fonte.typeId === "minecraft:player";
  if (alvo.typeId === "minecraft:player") return !deJogador || (!!fonte && podeFerir(fonte, alvo));
  return !deJogador || isTarget(alvo, fonte);
}

export function tem(e: Entity, estado: Estado): boolean {
  if (!alive(e)) return false;
  const m = alvos.get(e.id)?.m.get(estado);
  if (m && now() < m.ate) return true;
  // água e fogo do próprio jogo também contam
  try {
    if (estado === "molhado") return e.isInWater;
    if (estado === "chamas") return !!e.getComponent("minecraft:onfire");
  } catch {
    return false;
  }
  return false;
}
export const quemAplicou = (e: Entity, estado: Estado) => alvos.get(e.id)?.m.get(estado)?.fonte;

export function aplica(alvo: Entity, estado: Estado, fonte?: Entity, dura?: number): boolean {
  const base = dura ?? ESTADOS[estado]?.dura ?? 0;
  return poe(alvo, estado, fonte, ESTADOS[estado]?.benefico ? base : esticaRuim(fonte, base));
}
/** aplica com a duração já fechada (quem chama já contou o que estica) */
function poe(alvo: Entity, estado: Estado, fonte: Entity | undefined, ticks: number): boolean {
  const def = ESTADOS[estado];
  if (!def) {
    log("estado desconhecido", estado);
    return false;
  }
  if (!living(alvo) || !podeAfetar(alvo, fonte, estado)) return false;
  let a = alvos.get(alvo.id);
  if (!a) alvos.set(alvo.id, (a = { e: alvo, m: new Map() }));
  a.m.set(estado, { ate: now() + ticks, fonte: fonte?.id });
  try {
    if (estado === "chamas") alvo.setOnFire(Math.ceil(ticks / 20), true);
    else if (estado === "gelado" && !alvo.getEffect("slowness")) alvo.addEffect("slowness", ticks, { amplifier: 0, showParticles: false });
  } catch (e) {
    log("efeito do estado falhou", estado, String(e));
  }
  if (estado === "eletrizado") mostraChoque(alvo);
  pinta(alvo, def, 2);
  return true;
}

export function retira(e: Entity, estado: Estado) {
  alvos.get(e.id)?.m.delete(estado);
  if (estado === "congelado") desfazGelo(e.id, false);
  if (estado === "chamas" && alive(e))
    try {
      e.extinguishFire(false);
    } catch (x) {
      log("apagar fogo falhou", String(x));
    }
}

/** esquece tudo da criatura (morte, saída, descarregamento) */
export function limpaEstados(id: string) {
  desfazGelo(id, true);
  choques.delete(id);
  alvos.delete(id);
  imune.delete(id);
  for (const k of recarga.keys()) if (k.startsWith(id + "|")) recarga.delete(k);
}

/** para quem não é forte, para de verdade; chefe e elite só ficam lentos por um instante */
export function congela(alvo: Entity, fonte?: Entity, dura = ESTADOS.congelado.dura): boolean {
  if (!living(alvo) || !podeAfetar(alvo, fonte, "congelado")) return false;
  dura = esticaRuim(fonte, dura);
  if (forte(alvo) || now() < (imune.get(alvo.id) ?? 0)) {
    alvo.addEffect("slowness", dura, { amplifier: 2, showParticles: false });
    poe(alvo, "gelado", fonte, dura);
    solto(alvo.dimension, "mg_cristais", alvo.location);
    return false;
  }
  poe(alvo, "congelado", fonte, dura);
  alvo.addEffect("slowness", dura, { amplifier: 250, showParticles: false });
  alvo.addEffect("weakness", dura, { amplifier: 250, showParticles: false });
  imune.set(alvo.id, now() + dura + DEGELO_IMUNE);
  desfazGelo(alvo.id, false);
  const dim = alvo.dimension;
  const onde = { ...alvo.location };
  const id = alvo.id;
  gelos.set(id, {
    e: solto(dim, "mg_gelo_prende", onde),
    quebra: () => {
      solto(dim, "mg_estilhaca", up(onde, 1));
      sound(dim, "random.glass", onde, 0.6, 1.2);
    },
    fim: system.runTimeout(() => desfazGelo(id, true), dura),
  });
  return true;
}

export interface Ctx {
  alvo: Entity;
  fonte?: Entity;
  /** dano do golpe que provocou a reação */
  dano: number;
  forte: boolean;
}
export interface Reacao {
  nome: string;
  elemento: Elemento;
  sobre: Estado;
  /** true = o golpe não deixa o estado dele depois */
  roda: (c: Ctx) => boolean | void;
}
const REACOES: Reacao[] = [];
export const registraReacao = (r: Reacao) => void REACOES.push(r);
/** para o teste e para quem quiser ouvir */
export const aoReagir: ((nome: string, c: Ctx) => void)[] = [];

/** quem a reação em área pode ferir, do ponto de vista de quem a provocou */
const inimigosDe = (fonte: Entity | undefined, em: Entity, r: number): Entity[] =>
  !fonte || fonte.typeId === "minecraft:player" ? enemiesNear(em.dimension, em.location, r, fonte) : playersNear(em.dimension, em.location, r);

function feridaDepois(e: Entity, dano: number, fonte: Entity | undefined, tipo: string) {
  system.runTimeout(() => {
    if (!alive(e) || !living(e)) return;
    dealDamage(e, dano, fonte && alive(fonte) ? fonte : undefined, "magic", tipo);
  }, ATRASO_REACAO);
}

const SALTOS = 3;
const ALCANCE_SALTO = 6;
registraReacao({
  nome: "salto",
  elemento: "raio",
  sobre: "molhado",
  roda: ({ alvo, fonte, dano }) => {
    const de = up(alvo.location, 1);
    const outros = inimigosDe(fonte, alvo, ALCANCE_SALTO)
      .filter((e) => e.id !== alvo.id && living(e) && tem(e, "molhado"))
      .slice(0, SALTOS);
    for (const e of outros) {
      arco(alvo, de, up(e.location, 1));
      aplica(e, "eletrizado", fonte);
      feridaDepois(e, Math.max(2, dano) * 0.6 * (forte(e) ? 0.5 : 1), fonte, "tempestade");
    }
    sound(alvo.dimension, "ambient.weather.lightning.impact", alvo.location, 0.25, 1.9);
  },
});
registraReacao({
  nome: "congela",
  elemento: "gelo",
  sobre: "molhado",
  roda: ({ alvo, fonte }) => {
    retira(alvo, "molhado");
    congela(alvo, fonte);
    sound(alvo.dimension, "random.glass", alvo.location, 0.7, 0.6);
    return true;
  },
});
registraReacao({
  nome: "explosao",
  elemento: "fogo",
  sobre: "oleo",
  roda: ({ alvo, fonte, dano }) => {
    retira(alvo, "oleo");
    const c = up(alvo.location, 1);
    const base = Math.max(5, dano);
    // sem explosão do jogo: ela quebraria blocos
    solto(alvo.dimension, "explosao", c, 1.3);
    fx(alvo.dimension, "fendas:embers", c, { count: 10, radius: 1 });
    sound(alvo.dimension, "random.explode", c, 0.6, 1.3);
    for (const e of inimigosDe(fonte, alvo, 3)) feridaDepois(e, base * (forte(e) ? 0.5 : 1), fonte, "fogo");
  },
});
registraReacao({
  nome: "apaga",
  elemento: "agua",
  sobre: "chamas",
  roda: ({ alvo }) => {
    retira(alvo, "chamas");
    solto(alvo.dimension, "mg_vapor", alvo.location);
    sound(alvo.dimension, "random.fizz", alvo.location, 0.6, 1.2);
  },
});
registraReacao({
  nome: "derrete",
  elemento: "fogo",
  sobre: "congelado",
  roda: ({ alvo, fonte }) => {
    retira(alvo, "congelado");
    retira(alvo, "gelado");
    alvo.removeEffect("slowness");
    alvo.removeEffect("weakness");
    aplica(alvo, "molhado", fonte);
    solto(alvo.dimension, "mg_vapor", alvo.location);
    sound(alvo.dimension, "random.fizz", alvo.location, 0.6, 1.5);
    return true;
  },
});

function reage(r: Reacao, c: Ctx): boolean | undefined {
  const k = `${c.alvo.id}|${r.nome}`;
  if (now() < (recarga.get(k) ?? 0)) return undefined;
  recarga.set(k, now() + (c.forte ? INTERVALO_FORTE : INTERVALO));
  let semEstado = false;
  try {
    semEstado = !!r.roda(c);
    for (const f of aoReagir) f(r.nome, c);
  } catch (e) {
    log("reação falhou", r.nome, String(e));
  }
  return semEstado;
}

/**
 * Um golpe de um elemento encostou em `alvo`: reage com o que ele já carrega e deixa o estado do elemento.
 * `semReacao` é para golpes secundários (saltos), que só deixam o estado.
 * Devolve o nome da reação que aconteceu.
 */
export function atinge(alvo: Entity, elemento: Elemento, fonte: Entity | undefined, dano = 0, o: { semReacao?: boolean; dura?: number } = {}): string | undefined {
  if (!living(alvo) || !podeAfetar(alvo, fonte, DEIXA[elemento])) return undefined;
  let feita: string | undefined;
  let semEstado = false;
  if (!o.semReacao)
    for (const r of REACOES) {
      if (r.elemento !== elemento || !tem(alvo, r.sobre)) continue;
      const res = reage(r, { alvo, fonte, dano, forte: forte(alvo) });
      if (res === undefined) continue;
      feita = r.nome;
      semEstado = res;
      break;
    }
  // secar e apagar valem sempre, mesmo no intervalo da reação
  if (elemento === "fogo") retira(alvo, "molhado");
  if (elemento === "agua") retira(alvo, "chamas");
  if (!semEstado) aplica(alvo, DEIXA[elemento], fonte, o.dura);
  return feita;
}

function arco(alvo: Entity, de: { x: number; y: number; z: number }, ate: { x: number; y: number; z: number }) {
  liga(alvo.dimension, "mg_raio_liga", de, ate);
}

/** poucas partículas pequenas aos lados do corpo: o estado aparece sem esconder a criatura */
function pinta(e: Entity, d: DefEstado, n: number) {
  try {
    fx(e.dimension, "fendas:mote", up(e.location, 1), { color: d.cor, count: n, speed: 0.5, size: 0.08 });
  } catch {}
}

let ligado = false;
export function startEstados() {
  if (ligado) return;
  ligado = true;
  system.runInterval(() => {
    const t = now();
    let desenhos = 24; // teto de criaturas desenhadas por volta (Switch 2)
    for (const [id, a] of alvos) {
      if (!alive(a.e) || !living(a.e)) {
        limpaEstados(id);
        continue;
      }
      for (const [estado, m] of a.m) {
        if (t >= m.ate) a.m.delete(estado);
        else if (desenhos > 0) {
          pinta(a.e, ESTADOS[estado], 2);
          desenhos--;
        }
      }
      // fogo de fora das magias (Aspecto Flamejante, lava) também acende o óleo
      if (a.m.has("oleo") && tem(a.e, "chamas")) {
        const dono = a.m.get("oleo")!.fonte;
        atinge(a.e, "fogo", dono ? world.getEntity(dono) : undefined, 0);
      }
      if (!a.m.size) alvos.delete(id);
    }
    for (const [k, ate] of recarga) if (t >= ate) recarga.delete(k);
  }, 10);
  world.afterEvents.entityDie.subscribe((ev) => limpaEstados(ev.deadEntity.id));
  world.afterEvents.entityRemove.subscribe((ev) => limpaEstados(ev.removedEntityId));
  world.beforeEvents.playerLeave.subscribe((ev) => {
    const id = ev.player.id;
    system.run(() => limpaEstados(id));
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => limpaEstados(ev.player.id));
}

export const estadosTeste = { alvos, recarga, imune };
