/**
 * Blocos mudados por magia, sempre devolvidos. A anotação é gravada no mundo ANTES de mexer: se o servidor cair,
 * tudo é desfeito na volta. Só se devolve o que ainda está como a magia deixou, então o que um jogador puser ali fica.
 *
 * O cenário das missões (quests/etapas.ts) usa uma anotação à parte, sem gastar o limite das magias: assim a magia que
 * age sobre ele (o gelo sobre a água) anota por cima, como faria num lago de verdade.
 */
import { Block, BlockPermutation, Dimension, Vector3, system, world } from "@minecraft/server";
import { worldGet, worldSet } from "../core/data";
import { log } from "../core/util";

interface Anotado {
  d: string;
  x: number;
  y: number;
  z: number;
  de: string;
  s: Record<string, string | number | boolean>;
  p: string; // o que a magia pôs
}
const CHAVE = "magia_blocos";
const MAX = 240;
const lista = new Map<string, Anotado & { ate: number }>();
const chave = (d: string, x: number, y: number, z: number) => `${d}|${x}|${y}|${z}`;
const CHAVE_CENARIO = "cenario_blocos";
const MAX_CENARIO = 600;
const cenario = new Map<string, Anotado & { ate: number }>();
const grava = () => worldSet(CHAVE, [...lista.values()].map(({ ate, ...a }) => a));
const gravaCenario = () => worldSet(CHAVE_CENARIO, [...cenario.values()].map(({ ate, ...a }) => a));
const agua = (id: string) => id === "minecraft:water" || id === "minecraft:flowing_water";
const vazio = (id: string) => id === "minecraft:air" || id.startsWith("minecraft:light_block") || id.startsWith("fendas:luz_");

/** troca o bloco por `para` durante `ticks`; quem chama decide o que pode ser trocado */
export function mudaBloco(b: Block, para: string, ticks: number): boolean {
  const k = chave(b.dimension.id, b.x, b.y, b.z);
  const ja = lista.get(k);
  const ate = system.currentTick + ticks;
  if (ja) {
    // voltou sozinho ao que era (o gelo fino derrete): pode pôr de novo
    if (b.typeId !== ja.p && b.typeId !== ja.de) return false;
    if (b.typeId !== ja.p) b.setType(para);
    ja.ate = Math.max(ja.ate, ate);
    return true;
  }
  if (lista.size >= MAX) return false;
  lista.set(k, { d: b.dimension.id, x: b.x, y: b.y, z: b.z, de: b.typeId, s: b.permutation.getAllStates(), p: para, ate });
  try {
    grava();
    b.setType(para);
    return true;
  } catch (e) {
    log("bloco temporário falhou", para, String(e));
    lista.delete(k);
    grava();
    return false;
  }
}

/** devolve um bloco; false = o pedaço do mundo não está carregado, tentar depois */
function devolve(a: Anotado): boolean {
  let b: Block | undefined;
  try {
    b = world.getDimension(a.d).getBlock({ x: a.x, y: a.y, z: a.z });
  } catch {
    return false;
  }
  if (!b) return false;
  const agora = b.typeId;
  // o gelo da Trilha por cima de água que a magia pôs ainda é dela
  const meu = agora === a.p || (agua(a.p) && (agua(agora) || agora === "minecraft:frosted_ice")) || (vazio(a.p) && vazio(agora));
  if (!meu) return true; // derreteu sozinho ou alguém construiu: fica como está
  try {
    b.setPermutation(BlockPermutation.resolve(a.de, a.s));
  } catch (e) {
    log("devolver bloco falhou", a.de, String(e));
    return false;
  }
  return true;
}

function vencidos(onde: typeof lista, tudo: boolean): boolean {
  let mudou = false;
  for (const [k, a] of onde) {
    if (!tudo && system.currentTick < a.ate) continue;
    if (!devolve(a)) continue;
    onde.delete(k);
    mudou = true;
  }
  return mudou;
}
/** devolve o que já venceu; `tudo` ignora o prazo. As magias primeiro, o cenário por baixo delas depois */
export function devolveBlocos(tudo = false) {
  if (vencidos(lista, tudo)) grava();
  if (vencidos(cenario, tudo)) gravaCenario();
}

/** monta um pedaço de cenário, tudo ou nada; a anotação vai para o mundo antes de qualquer bloco mudar */
export function poeCenario(blocos: Block[], para: string, ticks: number): boolean {
  if (cenario.size + blocos.length > MAX_CENARIO) return false;
  const ate = system.currentTick + ticks;
  const chaves = blocos.map((b) => chave(b.dimension.id, b.x, b.y, b.z));
  if (chaves.some((k) => cenario.has(k) || lista.has(k))) return false;
  blocos.forEach((b, i) => cenario.set(chaves[i], { d: b.dimension.id, x: b.x, y: b.y, z: b.z, de: b.typeId, s: b.permutation.getAllStates(), p: para, ate }));
  try {
    gravaCenario();
    for (const b of blocos) b.setType(para);
    return true;
  } catch (e) {
    log("cenário falhou", para, String(e));
    for (const k of chaves) {
      const a = cenario.get(k);
      if (a) a.ate = 0;
    }
    devolveBlocos();
    return false;
  }
}
/** devolve já o cenário nestes pontos, e antes dele o que a magia tiver posto por cima (o que não estiver carregado volta depois) */
export function tiraCenario(dim: Dimension, onde: Vector3[]) {
  for (const q of onde) {
    const k = chave(dim.id, q.x, q.y, q.z);
    for (const a of [lista.get(k), cenario.get(k)]) if (a) a.ate = 0;
  }
  devolveBlocos();
}

export const temporario = (dim: Dimension, q: Vector3) => lista.has(chave(dim.id, Math.floor(q.x), Math.floor(q.y), Math.floor(q.z)));
export const emCenario = (dim: Dimension, q: Vector3) => cenario.has(chave(dim.id, Math.floor(q.x), Math.floor(q.y), Math.floor(q.z)));

let ligado = false;
export function startTemporarios() {
  if (ligado) return;
  ligado = true;
  // o que ficou anotado de antes da queda vence já
  for (const a of worldGet<Anotado[]>(CHAVE, [])) lista.set(chave(a.d, a.x, a.y, a.z), { ...a, ate: 0 });
  for (const a of worldGet<Anotado[]>(CHAVE_CENARIO, [])) cenario.set(chave(a.d, a.x, a.y, a.z), { ...a, ate: 0 });
  system.runInterval(() => devolveBlocos(), 10);
}

export const temporariosTeste = { lista, cenario };
