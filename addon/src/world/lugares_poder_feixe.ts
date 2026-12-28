/**
 * O feixe dos lugares de poder ativos (0.15.50; refeito na 0.15.55). A coluna é de blocos sem colisão (fendas:feixe_lp_*, de
 * scripts/gen_feixe.py), como nas outras construções: presa ao lugar, aparece até onde o cliente desenha o mundo. A partícula
 * de antes era posta a 48 blocos de cada jogador e ficava para trás quando ele andava: viam-se dois feixes.
 * Só ocupa ar. O que foi erguido fica anotado ANTES de pôr o primeiro bloco, e sai quando o lugar deixa de valer, mesmo que
 * o servidor tenha caído no meio. No pé, uma entidade por lugar (anel e coroa), que não vai para o disco.
 * Teste: fendas:simlugarespoder
 */
import { BlockPermutation, Dimension, Entity, Player, Vector3, world } from "@minecraft/server";
import { worldGet, worldSet } from "../core/data";
import { distXZ, log } from "../core/util";
import { ABRE } from "./atmosfera";
import { LUGARES_PODER } from "./lugares_poder_dados";
import { lugaresAtivos } from "./lugares_poder";

export const FEIXE = {
  /** a entidade nasce com alguém a até isto */
  cria: 96,
  topo: 319,
  /** blocos de cada degrau do esmaecer, no alto */
  degrau: 9,
};
/** de onde o feixe sai, a partir do centro: a fenda da pedra, a crista da onda, o alto do tronco e a lagoa */
export const FEIXE_EM: Record<string, Vector3> = {
  lugar_fogo: { x: 0, y: 20, z: 11 },
  lugar_gelo: { x: -4, y: 24, z: 10 },
  lugar_raio: { x: 0, y: 21, z: 11 },
  lugar_sombra: { x: 0, y: 0, z: 0 },
};
const CHAVE = "fendas:lp_chave";

export function origemDoFeixe(tipo: string, c: Vector3): Vector3 {
  const d = FEIXE_EM[tipo] ?? { x: 0, y: 0, z: 0 };
  return { x: c.x + d.x, y: c.y + d.y, z: c.z + d.z };
}

const chaveDe = (e: Entity) => {
  try {
    return e.getDynamicProperty(CHAVE) as string | undefined;
  } catch {
    return undefined;
  }
};

type Coluna = { x: number; y: number; z: number; bloco: string };
let erguidos: Record<string, Coluna> | undefined;
const CHAVE_MUNDO = "lugares_feixe";
export const colunas = () => (erguidos ??= worldGet<Record<string, Coluna>>(CHAVE_MUNDO, {}));
/** para o teste: relê do mundo, como num reinício */
export const releColunas = () => void (erguidos = undefined);

function ergue(dim: Dimension, c: Coluna): number {
  let n = 0;
  for (let y = c.y; y <= FEIXE.topo; y++) {
    const b = dim.getBlock({ x: c.x, y, z: c.z });
    if (!b?.isAir) continue;
    const abre = y - c.y;
    b.setPermutation(
      abre < ABRE
        ? BlockPermutation.resolve(`${c.bloco}_base`, { "fendas:fase": y & 3, "fendas:abre": abre })
        : BlockPermutation.resolve(c.bloco, { "fendas:fase": y & 3, "fendas:fraco": Math.max(0, 6 - Math.floor((FEIXE.topo - y) / FEIXE.degrau)) })
    );
    n++;
  }
  return n;
}

function desce(dim: Dimension, c: Coluna) {
  for (let y = c.y; y <= FEIXE.topo; y++) {
    const b = dim.getBlock({ x: c.x, y, z: c.z });
    if (b && (b.typeId === c.bloco || b.typeId === `${c.bloco}_base`)) b.setType("minecraft:air");
  }
}

/** ergue as colunas que faltam e desce as que sobram, só onde o mundo está carregado */
export function passoDasColunas() {
  const dim = world.getDimension("overworld");
  const ativos = lugaresAtivos();
  const c = colunas();
  for (const [chave, q] of Object.entries(c)) {
    if (ativos.some((a) => a.chave === chave) || !dim.isChunkLoaded(q)) continue;
    try {
      desce(dim, q);
      delete c[chave];
      worldSet(CHAVE_MUNDO, c);
    } catch (e) {
      log("feixe do lugar: não desceu", chave, String(e));
    }
  }
  for (const a of ativos) {
    if (c[a.chave]) continue;
    const q = colunaDe(a.tipo, a.centro);
    if (!dim.isChunkLoaded(q)) continue;
    poeColuna(dim, a.chave, q);
  }
}
/** anota e ergue; o modo cinema também usa, com passoDosLugares parado, e a coluna sai no passo seguinte ou num reinício */
export function poeColuna(dim: Dimension, chave: string, q: Coluna) {
  const c = colunas();
  c[chave] = q;
  worldSet(CHAVE_MUNDO, c);
  try {
    log("feixe do lugar erguido:", chave, ergue(dim, q), "blocos");
  } catch (e) {
    log("feixe do lugar: não subiu inteiro", chave, String(e));
  }
}
export const colunaDe = (tipo: string, centro: Vector3): Coluna => {
  const o = origemDoFeixe(tipo, centro);
  return { x: Math.floor(o.x), y: Math.floor(o.y), z: Math.floor(o.z), bloco: `fendas:feixe_lp_${LUGARES_PODER[tipo].dominio}` };
};

/** cria o que falta, tira o que sobra (repetido, ou de lugar cujo guardião voltou) */
export function passoDosFeixes(ps: Player[]) {
  passoDasColunas();
  const dim = world.getDimension("overworld");
  const ativos = lugaresAtivos();
  const tem = new Set<string>();
  for (const e of dim.getEntities({ families: ["fendas_lp"] })) {
    const k = chaveDe(e);
    if (k && !tem.has(k) && ativos.some((a) => a.chave === k)) tem.add(k);
    else e.remove();
  }
  for (const a of ativos) {
    if (tem.has(a.chave)) continue;
    const o = origemDoFeixe(a.tipo, a.centro);
    if (!ps.some((p) => distXZ(p.location, o) <= FEIXE.cria)) continue;
    try {
      if (!dim.getBlock(o)) continue;
      const e = dim.spawnEntity(`fendas:lp_feixe_${LUGARES_PODER[a.tipo].dominio}` as any, o, { initialPersistence: false });
      e.setDynamicProperty(CHAVE, a.chave);
    } catch (e) {
      if (!String(e).includes("nload")) log("feixe do lugar falhou", a.chave, String(e));
    }
  }
}

