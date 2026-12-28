/**
 * O feixe dos lugares de poder ativos (0.15.50; desenho em scripts/gen_vfx.py, prefixo lp_). Sem bloco nenhum.
 * De perto é uma entidade só por lugar, criada com jogador por perto, que não vai para o disco: some com o pedaço e é
 * refeita depois (também após reinício). O jogo não desenha entidade longe (depende da distância de simulação, em geral
 * uns 64 blocos), então de longe cada jogador recebe uma partícula só dele, posta a `proxy` blocos na direção do lugar e
 * encolhida na mesma proporção. Teste: fendas:simlugarespoder
 */
import { Entity, MolangVariableMap, Player, Vector3, world } from "@minecraft/server";
import { distXZ, isOverworld, log } from "../core/util";
import { LUGARES_PODER } from "./lugares_poder_dados";
import { lugaresAtivos } from "./lugares_poder";

export const FEIXE = {
  /** a entidade nasce com alguém a até isto */
  cria: 96,
  /** daqui para fora, a partícula */
  longe: 60,
  alcance: 1000,
  proxy: 48,
  /** altura e largura do feixe, em blocos, e o menor tamanho da partícula, para não virar um risco */
  alto: 96,
  largo: 4.5,
  altoMin: 26,
  largoMin: 0.8,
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

/** cria o que falta, tira o que sobra (repetido, ou de lugar cujo guardião voltou) */
export function passoDosFeixes(ps: Player[]) {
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

/** onde pôr a partícula de longe e de que tamanho; undefined = perto (a entidade basta) ou fora de alcance */
export function feixeDeLonge(olho: Vector3, origem: Vector3): { pos: Vector3; alto: number; largo: number } | undefined {
  const d = distXZ(olho, origem);
  if (!(d > FEIXE.longe && d <= FEIXE.alcance)) return undefined;
  const k = FEIXE.proxy / d;
  return {
    pos: { x: olho.x + (origem.x - olho.x) * k, y: olho.y + (origem.y - olho.y) * k, z: olho.z + (origem.z - olho.z) * k },
    alto: Math.max(FEIXE.altoMin, FEIXE.alto * k),
    largo: Math.max(FEIXE.largoMin, FEIXE.largo * k),
  };
}

/** chamado a cada segundo: a partícula dura um pouco mais que isso */
export function longeDosFeixes(ps: Player[]) {
  const ativos = lugaresAtivos();
  if (!ativos.length) return;
  for (const p of ps) {
    if (!isOverworld(p.dimension)) continue;
    for (const a of ativos) {
      const q = feixeDeLonge(p.getHeadLocation(), origemDoFeixe(a.tipo, a.centro));
      if (!q) continue;
      const m = new MolangVariableMap();
      m.setFloat("variable.meia_l", q.largo / 2);
      m.setFloat("variable.meia_a", q.alto / 2);
      try {
        p.spawnParticle(`fendas:lp_longe_${LUGARES_PODER[a.tipo].dominio}`, { x: q.pos.x, y: q.pos.y + q.alto / 2, z: q.pos.z }, m);
      } catch {} // fora do que está carregado: na próxima volta
    }
  }
}
