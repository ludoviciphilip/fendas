/** Iluminação da Academia (0.15.32): a cúpula do observatório é a luz principal; anel, estufa, janelas, pontes e
 * ruína apoiam. As peças vêm de art/vilas/academia_luz.py; o desenho por jogador é o de world/luz.ts.
 * Como são partículas, vale nas Academias já construídas. Os blocos de luz novos entram uma vez, só em ar. */
import { Dimension, Vector3 } from "@minecraft/server";
import { log } from "../core/util";
import { worldGet, worldSet } from "../core/data";
import { PecaDeLuz } from "./luz";
import { LUZ_BLOCOS, LUZ_PECAS, OBSERVATORIO, type PecaAcademia } from "./academia_luz_dados";

/** peças ao mesmo tempo por jogador; cada uma tem duas partículas vivas (teto do pedido: 24) */
export const MAX_PECAS = 12;
/** distância no plano além da qual nada é desenhado */
export const ALCANCE_LUZ = Math.max(...LUZ_PECAS.map((q) => q.alcance)) + 80;
/** durante a prova do observatório os feixes de dentro enfraquecem, para não cobrir os ecos */
const NA_PROVA = 0.4;

const base = (c: Vector3) => ({ x: Math.round(c.x - 0.5), y: Math.round(c.y) - 1, z: Math.round(c.z - 0.5) });
/** onde a peça fica no mundo (sem o empurrão na direção de quem olha) */
export const ondeFica = (center: Vector3, q: { x: number; y: number; z: number }): Vector3 => {
  const b = base(center);
  return { x: b.x + q.x, y: b.y + q.y, z: b.z + q.z };
};

/** dentro da torre do observatório, do salão para cima */
function noSalao(center: Vector3, loc: Vector3): boolean {
  const o = ondeFica(center, OBSERVATORIO);
  return Math.hypot(loc.x - o.x, loc.z - o.z) <= OBSERVATORIO.raio && loc.y >= o.y - 3 && loc.y <= o.y + 18;
}

/** as peças que um jogador em `loc` vê: a cúpula primeiro, o anel depois, e então as mais perto, até MAX_PECAS */
export function pecasDaAcademia(center: Vector3, loc: Vector3, emProva = false): { q: PecaAcademia; peca: PecaDeLuz }[] {
  const dentro = noSalao(center, loc);
  const vistas: { q: PecaAcademia; em: Vector3; longe: number; vez: number }[] = [];
  for (const q of LUZ_PECAS) {
    if (q.dentro && !dentro) continue;
    const em = ondeFica(center, q);
    const longe = Math.hypot(loc.x - em.x, loc.z - em.z);
    // `linha`: a distância mínima é a reta até os olhos, senão quem voa bem em cima perde a luz
    if (longe > q.alcance || (q.de && (q.linha ? Math.hypot(longe, loc.y + 1.62 - em.y) : longe) < q.de)) continue;
    // telhado: a água do outro lado fica escondida pela própria abóbada
    if (q.lado && (loc.x - em.x) * q.lado + q.eixo! < 0) continue;
    // a poça ao pé da lanterna, junto do jogador, passa à frente do enfeite distante
    vistas.push({ q, em, longe, vez: q.perto && longe < q.perto ? 1.5 : q.grupo });
  }
  vistas.sort((a, b) => a.vez - b.vez || a.longe - b.longe);
  return vistas.slice(0, MAX_PECAS).map(({ q, em }) => {
    const vars = { ...q.vars };
    // o aro é uma chapa em pé: vira a face para quem olha e sai um pouco à frente das pedras do anel
    if (q.aro) {
      const lado = loc.z >= em.z ? 1 : -1;
      vars.dz = lado;
      // encolhe em direção ao olho: sai à frente das pedras sem mudar de tamanho na vista
      const olho = { x: loc.x, y: loc.y + 1.62, z: loc.z };
      const k = Math.max(0.7, 1 - q.aro / Math.max(1, Math.abs(olho.z - em.z)));
      em = { x: olho.x + (em.x - olho.x) * k, y: olho.y + (em.y - olho.y) * k, z: olho.z + (em.z - olho.z) * k };
      vars.rx *= k;
      vars.rz *= k;
    }
    // estufa: quanto se olha de ponta (ao longo de z, o eixo dela). Os tubos enfraquecem e os redondos das pontas entram
    const c4 = q.fila || q.ponta ? ((loc.z - em.z) / Math.max(1, Math.hypot(loc.x - em.x, loc.y + 1.62 - em.y, loc.z - em.z))) ** 4 : 0;
    const alfa = q.alfa * (emProva && q.dentro ? NA_PROVA : 1) * (q.ponta ? c4 : 1 - 0.5 * c4);
    return { q, peca: { id: q.id, em, alcance: q.alcance + 4, alfa, vars, longe: q.longe, frente: q.frente, linha: q.linha } };
  });
}

/** [0 âmbar, 1 violeta, 2 fria] */
export const COR_BLOCO = ["fendas:luz_ambar", "fendas:luz_violeta", "fendas:luz_fria"];
export const blocosDeLuz = (center: Vector3) => {
  const b = base(center);
  return LUZ_BLOCOS.map(([dx, dy, dz, cor]) => ({ x: b.x + dx, y: b.y + dy, z: b.z + dz, id: COR_BLOCO[cor] }));
};
const chave = (key: string) => `acad_luz_${key}`;
/** pontos já tratados de cada Academia (só na memória; a marca no mundo entra quando todos foram) */
const tratados = new Map<string, Set<number>>();
/** põe os blocos de luz do anel, da cúpula, da estufa e da ruína: uma vez, só onde for ar, à medida que os
 *  pedaços do mundo carregam. Devolve quantos pôs nesta chamada. `obra`: a construção acabou de assentar tudo de novo */
export function acendeAcademia(dim: Dimension, s: { key: string; center: Vector3 }, obra = false): number {
  if (obra) {
    tratados.delete(s.key);
    worldSet(chave(s.key), false);
  } else if (worldGet<boolean>(chave(s.key), false)) return 0;
  let feitos = tratados.get(s.key);
  if (!feitos) tratados.set(s.key, (feitos = new Set()));
  const todos = blocosDeLuz(s.center);
  let n = 0;
  for (let i = 0; i < todos.length; i++) {
    if (feitos.has(i)) continue;
    try {
      const b = dim.getBlock(todos[i]);
      if (!b) continue;
      if (b.isAir) b.setType(todos[i].id), n++;
      feitos.add(i);
    } catch {
      // pedaço ainda não carregado: fica para a próxima volta
    }
  }
  if (feitos.size === todos.length) {
    worldSet(chave(s.key), true);
    log("academia: blocos de luz no lugar", s.key);
  }
  return n;
}
