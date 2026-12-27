// Luz do castelo, do forte, das criptas, do acampamento, das vilas e dos salões das criptas: um ou dois pontos fortes
// por lugar, o resto na penumbra. Feito para o Vibrant Visuals: o trabalho é de blocos de luz pontual colorida
// (fendas:luz_foco_*), postos uma vez e só em ar; a partícula só completa com o feixe e o halo, por jogador (luz.ts).
// Dados em lugares_luz_dados.ts (art/vilas/lugares_luz.py). Vale em tudo o que já está construído.
import { Dimension, Player, Vector3, system, world } from "@minecraft/server";
import { isOverworld, log } from "../core/util";
import { worldGet, worldSet } from "../core/data";
import { lutaPerto } from "../boss/nevoa";
import { AO_ACENDER } from "./atmosfera";
import { ILUMINA, type PecaDeLuz, forcaDaLuz, iluminaPara, pecasEmUso } from "./luz";
import { LUGARES, SALOES, SALOES_BLOCOS } from "./lugares_luz_dados";

/** peças ao mesmo tempo por jogador, contando as das outras construções por perto; cada uma tem duas partículas vivas */
export const TETO_PECAS = 12;
/** força, durante a luta, das peças dentro da arena: não cobrem aviso de golpe nem escondem inimigo */
export const NA_LUTA = 0.4;
/** distância no plano em que os blocos de luz são postos */
const PERTO_BLOCOS = 96;
const FONTE = "lugar";

export interface SitioDeLuz {
  raceId: string;
  center: Vector3;
}
export interface SalaoDeLuz {
  tema: string;
  salao: { cx: number; cz: number; y: number; dx: number; dz: number };
}
export interface Vista {
  nome: string;
  peca: PecaDeLuz;
  longe: number;
}

export const baseDoLugar = (c: Vector3) => ({ x: Math.round(c.x - 0.5), y: Math.round(c.y) - 1, z: Math.round(c.z - 0.5) });
const luta = (p: Vector3, r: number) => lutaPerto(p, r);

/** peças de um lugar que um olho em `olho` enxerga */
export function pecasDoLugar(s: SitioDeLuz, olho: Vector3, emLuta = luta): Vista[] {
  const L = LUGARES[s.raceId];
  if (!L) return [];
  const b = baseDoLugar(s.center);
  // quem está nas salas subterrâneas não vê a superfície
  if (olho.y < b.y - 4) return [];
  const out: Vista[] = [];
  for (const q of L.pecas) {
    const em = { x: b.x + q.x, y: b.y + q.y, z: b.z + q.z };
    const longe = Math.hypot(olho.x - em.x, olho.z - em.z);
    if (longe > q.alcance) continue;
    if (q.dentro) {
      const [x, z, raio, alto] = q.dentro;
      if (Math.hypot(olho.x - b.x - x - 0.5, olho.z - b.z - z - 0.5) > raio || olho.y - b.y > alto) continue;
    }
    const alfa = q.alfa * (q.arena && emLuta(em, 30) ? NA_LUTA : 1);
    out.push({ nome: `${s.raceId}:${q.nome}`, longe, peca: { id: q.id, em, alcance: q.alcance, alfa, vars: q.vars, longe: q.longe, frente: q.frente, linha: q.linha } });
  }
  return out;
}

/** peças do salão do chefe de uma cripta */
export function pecasDoSalao(s: SalaoDeLuz, olho: Vector3, emLuta = luta): Vista[] {
  const { cx, cz, y, dx, dz } = s.salao;
  if (!SALOES[s.tema] || Math.abs(olho.y - y - 5) > 9) return [];
  const forca = emLuta({ x: cx + 0.5, y: y + 1, z: cz + 0.5 }, 20) ? NA_LUTA : 1;
  const out: Vista[] = [];
  for (const q of SALOES[s.tema]) {
    const em = { x: cx + 0.5 - q.u * dz + q.v * dx, y: y + q.h, z: cz + 0.5 + q.u * dx + q.v * dz };
    const longe = Math.hypot(olho.x - em.x, olho.z - em.z);
    if (longe > q.alcance) continue;
    out.push({ nome: `salao_${s.tema}:${q.nome}`, longe, peca: { id: q.id, em, alcance: q.alcance, alfa: q.alfa * forca, vars: q.vars, longe: q.longe, frente: q.frente, linha: q.linha } });
  }
  return out;
}

/** o que se desenha para um olho: as peças mais perto, até `vagas` */
export function escolhePecas(olho: Vector3, sitios: SitioDeLuz[], saloes: SalaoDeLuz[], vagas = TETO_PECAS, emLuta = luta): Vista[] {
  const out = [...sitios.flatMap((s) => pecasDoLugar(s, olho, emLuta)), ...saloes.flatMap((s) => pecasDoSalao(s, olho, emLuta))];
  return out.sort((a, b) => a.longe - b.longe).slice(0, Math.max(0, vagas));
}

export function iluminaLugares(p: Player, sitios: SitioDeLuz[], saloes: SalaoDeLuz[], forca: number): number {
  const vistas = escolhePecas(p.getHeadLocation(), sitios, saloes, TETO_PECAS - pecasEmUso(p.id, FONTE));
  return iluminaPara(p, vistas.map((v) => v.peca), forca, FONTE);
}

export interface BlocoDeLuz {
  x: number;
  y: number;
  z: number;
  id: string;
}
/** blocos de um lugar ou salão, com a marca que diz que já entraram */
export interface Acender {
  chave: string;
  blocos: BlocoDeLuz[];
}
export function blocosDoLugar(s: SitioDeLuz): Acender {
  const b = baseDoLugar(s.center);
  return { chave: `luz_lugar_${s.raceId}_${b.x}_${b.z}`, blocos: (LUGARES[s.raceId]?.blocos ?? []).map(([dx, dy, dz, id]) => ({ x: b.x + dx, y: b.y + dy, z: b.z + dz, id })) };
}
export function blocosDoSalao({ tema, salao: { cx, cz, y, dx, dz } }: SalaoDeLuz): Acender {
  return { chave: `luz_salao_${tema}_${cx}_${cz}`, blocos: (SALOES_BLOCOS[tema] ?? []).map(([u, h, v, id]) => ({ x: cx - u * dz + v * dx, y: y + h, z: cz + u * dx + v * dz, id })) };
}
/** lugares prontos e pontos já tratados (só na memória; a marca no mundo entra quando todos foram) */
const prontos = new Set<string>();
const tratados = new Map<string, Set<number>>();
/** a obra assentou tudo de novo (reconstrução): os blocos de luz entram outra vez */
export function esqueceLuzLugar(center: Vector3, raceId: string): void {
  if (!LUGARES[raceId]) return;
  const k = blocosDoLugar({ raceId, center }).chave;
  prontos.delete(k);
  tratados.delete(k);
  if (worldGet<boolean>(k, false)) worldSet(k, false);
}
/** como um reinício do servidor: esquece o que está só na memória */
export function reiniciaLuzLugares(): void {
  prontos.clear();
  tratados.clear();
}
AO_ACENDER.push(esqueceLuzLugar);

/** onde tentar quando a célula pedida já está ocupada (os reforços de atmosfera.ts e o jogador chegam antes em obra pronta) */
const VIZINHAS = [[0, 0, 0], [0, 1, 0], [0, 0, -1], [1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, -1, 0]];
/** põe os blocos de luz: uma vez, só onde for ar, à medida que os pedaços carregam. Devolve quantos pôs */
export function acende(dim: Dimension, { chave: k, blocos }: Acender): number {
  if (!blocos.length || prontos.has(k)) return 0;
  if (worldGet<boolean>(k, false)) {
    prontos.add(k);
    return 0;
  }
  let feitos = tratados.get(k);
  if (!feitos) tratados.set(k, (feitos = new Set()));
  let n = 0;
  for (let i = 0; i < blocos.length; i++) {
    if (feitos.has(i)) continue;
    try {
      const q = blocos[i];
      const perto = VIZINHAS.map(([x, y, z]) => dim.getBlock({ x: q.x + x, y: q.y + y, z: q.z + z }));
      if (perto.some((b) => !b)) continue;
      if (!perto.some((b) => b!.typeId === q.id)) {
        const ar = perto.find((b) => b!.isAir);
        if (ar) ar.setType(q.id), n++;
      }
      feitos.add(i);
    } catch {
      // pedaço ainda não carregado: fica para a próxima volta
    }
  }
  if (feitos.size === blocos.length) {
    worldSet(k, true);
    prontos.add(k);
    log("luz: blocos no lugar", k);
  }
  return n;
}

export function startLuzLugares(sitios: () => SitioDeLuz[], saloes: () => SalaoDeLuz[]) {
  system.runInterval(() => {
    try {
      const jogadores = world.getAllPlayers().filter((p) => isOverworld(p.dimension));
      if (!jogadores.length) return;
      const lugares = sitios().filter((s) => LUGARES[s.raceId]);
      const salas = saloes();
      const dim = world.getDimension("overworld");
      for (const s of lugares)
        if (jogadores.some((p) => Math.hypot(p.location.x - s.center.x, p.location.z - s.center.z) < PERTO_BLOCOS)) acende(dim, blocosDoLugar(s));
      for (const s of salas)
        if (jogadores.some((p) => Math.hypot(p.location.x - s.salao.cx, p.location.z - s.salao.cz) < PERTO_BLOCOS)) acende(dim, blocosDoSalao(s));
      // o clima guardado por magia/lua_ceu.ts (o jogo não deixa ler o tempo)
      const forca = forcaDaLuz(world.getTimeOfDay(), world.getDynamicProperty("fendas:clima") === true, system.currentTick);
      for (const p of jogadores) iluminaLugares(p, lugares, salas, forca);
    } catch (e) {
      log("luz dos lugares:", String(e));
    }
  }, ILUMINA.passo);
}
