// ======================= ESTRUTURAS RARAS DO OVERWORLD (v0.11) =======================
// Grade determinística de regiões (~1500x1500 por padrão): cada região tem no máximo
// UM candidato de "sítio" para cada tipo de estrutura registrado, calculado por hash
// (sal aleatório gerado uma vez + coordenadas da região). O sítio só é de fato gerado
// quando um jogador chega perto (triggerRadius) e o chunk está carregado — nada é gerado
// de uma vez só para o mundo inteiro. Resultado fica registrado em world props
// ("fendas:struct_sites"), então é idempotente entre restarts.
//
// Outros módulos (ex.: world/villages.ts) chamam registerStructureType() com um
// gerador build() que constrói o que quiserem no centro escolhido; placement.ts só
// cuida de ONDE e QUANDO gerar (grade, distância do spawn, bioma, nivelamento do chão).
import { BiomeTypes, BlockVolume, Dimension, Vector3, system, world } from "@minecraft/server";
import { isOverworld, log, hashStr, rng, distXZ } from "../core/util";
import { mundoIlegivel, worldGet, worldSet } from "../core/data";
import { withArea, awaitJob } from "../realm/arquipelago";
import { erroDeCarga, legivel, testeArea } from "../core/area";
import { temConstrucao } from "../core/construcao";
import { apoiado } from "./estruturas";

export const DEFAULT_REGION_SIZE = 1500;
export const DEFAULT_TRIGGER_RADIUS = 160;
/** nunca gera estrutura a menos de X blocos do spawn do mundo */
export const SPAWN_PROTECT_DIST = 300;

export interface StructureTypeDef {
  id: string;
  /** quando definido, este tipo compartilha a grade de região com os demais do mesmo grupo:
   *  só UM tipo do grupo gera por região (o escolhido por bioma+hash — ver groupOwner em tick()),
   *  evitando que vários tipos "concorrentes" (ex.: as 6 vilas de raça) fiquem próximos demais. */
  group?: string;
  regionSize?: number;
  triggerRadius?: number;
  minDistFromSpawn?: number;
  /** raio aproximado do que será nivelado antes de construir */
  footprint?: number;
  /** raio de chunks carregados durante a obra, quando ela se espalha além do footprint (salas de dungeon) */
  loadRadius?: number;
  /** substrings do id do bioma (dimension.getBiome(loc).id) preferidas — se nenhuma bater,
   *  ainda tenta (último recurso aceita qualquer terreno seco) */
  biomePrefer?: string[];
  /** substrings do bioma a evitar sempre (além dos biomas aquáticos, já evitados por padrão) */
  biomeAvoid?: string[];
  /** gerador que constrói a estrutura; chamado DEPOIS do chão já estar nivelado */
  build: (dim: Dimension, center: Vector3, siteId: string) => Generator<void, void, void>;
  /** chamado uma vez, quando o sítio termina de gerar com sucesso */
  onDone?: (center: Vector3, siteId: string) => void;
  /** o desenho se encaixa no terreno sozinho: nada de aplainar */
  semNivelar?: boolean;
  /** só estes biomas, sem a última tentativa em qualquer terreno seco */
  biomeSomente?: string[];
  /** desnível máximo, valendo em todas as tentativas */
  desnivelMax?: number;
  /** pontos tentados na região e raio em volta do candidato */
  tentativas?: number;
  espalha?: number;
  /** distância mínima até qualquer outra estrutura, nos dois sentidos */
  afastamento?: number;
  /** altura acima do chão: recusa o ponto que passaria do teto do mundo */
  altura?: number;
  /** altura da camada do chão do desenho (padrão: a mediana da amostra) */
  base?: (dim: Dimension, x: number, z: number, mediana: number) => number;
  /** biomas da lista de água (pântano, rio...) que este tipo aceita */
  aceitaBiomas?: string[];
  /** maior desnível aceito sem contar os extremos do terreno: na primeira metade das tentativas e no resto */
  mioloMax?: [number, number];
  /** maior morro aceito acima da altura mediana */
  altoMax?: number;
  /** muda quando a regra do terreno muda: região recusada por uma regra antiga é tentada de novo */
  regra?: number;
  /** fração de água aceita no terreno (o desenho traz o próprio lago) */
  aguaMax?: number;
  /** motivo para não construir neste ponto, visto só na hora da obra natural */
  recusa?: (dim: Dimension, x: number, y: number, z: number) => string | undefined;
  /** o comando de teste pode erguer fora do bioma (nunca a geração natural) */
  testeForaDoBioma?: boolean;
  /** mede o terreno sempre com área própria: a obra é maior do que o que o jogador costuma ter carregado */
  sondaComArea?: boolean;
  /** onde o /fendas:irpara deixa o jogador */
  chegada?: (center: Vector3) => Vector3;
}

export interface SiteRecord {
  type: string;
  rx: number;
  rz: number;
  status: "pending" | "generating" | "done" | "skipped";
  /** regra do terreno que valia na última tentativa */
  regra?: number;
  /** versão da busca que fez a recusa (ver BUSCA) */
  busca?: number;
  /** ponto do bioma exigido, achado pela semente antes de carregar terreno */
  alvo?: { x: number; z: number };
  cx: number;
  cz: number;
  center?: Vector3;
  /** ponto já escolhido de uma obra em andamento: a retomada constrói no mesmo lugar (reamostrar mediria a própria obra) */
  obra?: Vector3;
}

const TYPES = new Map<string, StructureTypeDef>();
export function registerStructureType(def: StructureTypeDef) {
  TYPES.set(def.id, def);
}
/** só para os sims: tira o tipo de mentira e os registros dele depois do teste */
export function esqueceTipoDeTeste(id: string) {
  TYPES.delete(id);
  const all = loadSites();
  for (const k of Object.keys(all)) if (all[k].type === id) delete all[k];
  saveSites(all);
}
/** só para os sims: finge a resposta da semente sobre onde fica um bioma */
export const testeBusca: { biomas?: string[]; localizar?: (de: Vector3, bioma: string) => Vector3 | undefined } = {};

function overworld(): Dimension {
  return world.getDimension("overworld");
}

function getSalt(): number {
  let s = worldGet<number>("struct_salt", 0);
  if (!s) {
    s = (Math.floor(Math.random() * 0xffffffff) ^ (Date.now() & 0xffffffff)) >>> 0;
    worldSet("struct_salt", s);
  }
  return s;
}

function loadSites(): Record<string, SiteRecord> {
  return worldGet<Record<string, SiteRecord>>("struct_sites", {});
}
function saveSites(sites: Record<string, SiteRecord>) {
  worldSet("struct_sites", sites);
}
/** grava UM registro relendo o mapa atual (gerações demoram; salvar o mapa antigo apagava os vizinhos) */
function putSite(id: string, rec: SiteRecord) {
  const all = loadSites();
  all[id] = rec;
  saveSites(all);
}
function key(type: string, rx: number, rz: number) {
  return `${type}:${rx},${rz}`;
}
function regionOf(v: number, size: number) {
  return Math.floor(v / size);
}

function candidateFor(type: string, rx: number, rz: number, size: number, posSeed?: string): SiteRecord {
  // posSeed (= def.group quando houver) faz os tipos de um mesmo grupo mirarem a MESMA posição
  // candidata na região — essencial para "só um vence" fazer sentido (ver groupOwner).
  const r = rng(hashStr(`${getSalt()}:${posSeed ?? type}:${rx},${rz}`));
  const margin = Math.round(size * 0.1);
  const cx = rx * size + margin + Math.floor(r.next() * (size - margin * 2));
  const cz = rz * size + margin + Math.floor(r.next() * (size - margin * 2));
  return { type, rx, rz, status: "pending", cx, cz };
}

// ---------------- arbitragem de grupo (ex.: "vila" — as 6 vilas de raça na mesma grade) ----------------
function groupOwnerMap(): Record<string, string> {
  return worldGet<Record<string, string>>("village_owners", {});
}
function groupOwner(group: string, rx: number, rz: number): string | undefined {
  return groupOwnerMap()[`${group}:${rx},${rz}`];
}
function setGroupOwner(group: string, rx: number, rz: number, typeId: string) {
  const map = groupOwnerMap();
  map[`${group}:${rx},${rz}`] = typeId;
  worldSet("village_owners", map);
}

function worldSpawnXZ(): { x: number; z: number } {
  const sp = world.getDefaultSpawnLocation();
  return { x: sp.x, z: sp.z };
}

const BAD_BIOME = ["ocean", "river", "beach", "swamp", "frozen", "deep_dark", "mushroom_fields"];
/** fração máxima de colunas-amostra com água na superfície dentro do footprint+anel antes
 *  de rejeitar o sítio (pede outra tentativa) — pego do playtest: vilas nasciam em
 *  litoral/lago e o flatten() virava uma coluna de terra saindo do oceano. */
const MAX_WATER_FRACTION = 0.12;
/** diferença máxima entre o maior e o menor "chão sólido" amostrado no footprint+anel
 *  antes de rejeitar o sítio por terreno íngreme demais. */
const MAX_HEIGHT_SPREAD = 16;

function wait(t: number): Promise<void> {
  return new Promise((r) => system.runTimeout(() => r(), t));
}

/** bioma na superfície (em y 64 fixo saíam biomas de caverna debaixo do pântano) */
export function biomaDaSuperficie(dim: Dimension, x: number, z: number): string {
  const top = dim.getTopmostBlock({ x, z });
  return dim.getBiome({ x, y: Math.max(63, Math.min(top?.y ?? 63, 318)), z }).id;
}

/** chunks recém-carregados às vezes ainda não terminaram de gerar terreno e devolvem o
 *  teto do mundo como "topo"; tenta de novo algumas vezes antes de aceitar esse valor. */
async function stableTopmost(dim: Dimension, x: number, z: number) {
  for (let i = 0; i < 4; i++) {
    let top;
    try {
      top = dim.getTopmostBlock({ x, z });
    } catch {
      top = undefined;
    }
    if (top && top.y < 310) return top;
    await wait(10);
  }
  try {
    return dim.getTopmostBlock({ x, z });
  } catch {
    return undefined;
  }
}

// ---------------- chão "de verdade": ignora água/folhagem/troncos/plantas/camada de neve ----------------
const IGNORE_SURFACE_SUBSTR = [
  "water", "leaves", "log", "sapling", "snow_layer", "vine", "lily_pad", "kelp", "seagrass",
  "bamboo", "sugar_cane", "flower", "tall_grass", "short_grass", "fern", "deadbush", "dry_grass", "mushroom",
  "crop", "wheat", "carrots", "potatoes", "beetroots", "torch", "campfire", "fire", "web", "scaffolding",
  "coral", "sea_pickle", "ice", // gelo flutuante de rio/oceano não conta como "chão"
];
function isGroundBlock(id: string): boolean {
  if (!id || id === "minecraft:air") return false;
  return !IGNORE_SURFACE_SUBSTR.some((s) => id.includes(s));
}
/** desce a partir de `fromY` (inclusive) até achar o primeiro bloco "de chão de verdade"
 *  (ver isGroundBlock) — usado em vez do topo bruto pra não contar água/árvore/planta. */
function groundHeightSync(dim: Dimension, x: number, z: number, fromY: number): number | undefined {
  let y = Math.min(Math.floor(fromY), 319);
  for (let i = 0; i < 80 && y > -64; i++) {
    let id: string | undefined;
    try {
      id = dim.getBlock({ x, y, z })?.typeId;
    } catch {
      return undefined;
    }
    if (isGroundBlock(id ?? "")) return y;
    y--;
  }
  return undefined;
}

interface TerrainSample {
  medianY: number;
  waterFraction: number;
  spread: number;
  centerIsWater: boolean;
  /** desnível sem os 5% mais altos e os 5% mais baixos: um buraco ou pedra solta não reprova o lugar */
  miolo: number;
  /** quanto o ponto mais alto passa da mediana */
  alto: number;
}
/** amostra o footprint+anel (grade esparsa) para decidir se o sítio serve: rejeita água
 *  demais (litoral/lago) ou terreno íngreme demais, e devolve a altura mediana do chão
 *  (ignorando água/árvore/planta) pra usar como base do nivelamento. */
export function sampleTerrain(dim: Dimension, cx: number, cz: number, r: number, stride = 4): TerrainSample | undefined {
  const heights: number[] = [];
  let waterSamples = 0;
  let total = 0;
  let centerIsWater = false;
  for (let dx = -r; dx <= r; dx += stride) {
    for (let dz = -r; dz <= r; dz += stride) {
      if (Math.hypot(dx, dz) > r) continue;
      const x = cx + dx;
      const z = cz + dz;
      let top;
      try {
        top = dim.getTopmostBlock({ x, z });
      } catch {
        return undefined;
      }
      if (!top) return undefined;
      total++;
      const isWater = top.typeId.includes("water");
      if (isWater) waterSamples++;
      if (dx === 0 && dz === 0 && isWater) centerIsWater = true;
      const g = groundHeightSync(dim, x, z, top.y);
      if (g === undefined) return undefined;
      heights.push(g);
    }
  }
  if (!heights.length) return undefined;
  heights.sort((a, b) => a - b);
  const medianY = heights[Math.floor(heights.length / 2)];
  const spread = heights[heights.length - 1] - heights[0];
  const em = (f: number) => heights[Math.min(heights.length - 1, Math.floor(heights.length * f))];
  return { medianY, waterFraction: total ? waterSamples / total : 0, spread, centerIsWater, miolo: em(0.95) - em(0.05), alto: heights[heights.length - 1] - medianY };
}

/** achata o terreno com footprint circular + anel de transição suave (sem paredes/pilares):
 *  núcleo (raio r) fica plano em base.y; do raio r até r+RING a altura desliza em smoothstep
 *  até o chão natural da coluna, e o topo/subsolo são recompostos com a paleta local da
 *  superfície (grama+terra, ou areia no deserto) — nunca deixa coluna "pelada" de pedra crua. */
const FLATTEN_RING = 10;
/** motivo para o terreno não servir a esta estrutura; a mesma regra vale no jogo e nos testes */
export function terrenoRuim(def: Pick<StructureTypeDef, "aguaMax" | "desnivelMax" | "mioloMax" | "altoMax">, t: TerrainSample, ultimas = false, exigente = false): string | undefined {
  if ((def.aguaMax === undefined && t.centerIsWater) || t.waterFraction > (def.aguaMax ?? MAX_WATER_FRACTION)) return `água ${Math.round(t.waterFraction * 100)}%`;
  if (def.altoMax !== undefined && t.alto > def.altoMax) return `morro de ${t.alto}`;
  // quem mede o miolo não reprova por um buraco solto: a obra tampa
  if (def.mioloMax) return t.miolo > def.mioloMax[exigente ? 0 : 1] ? `desnível geral ${t.miolo}` : undefined;
  if (def.desnivelMax !== undefined ? t.spread > def.desnivelMax : t.spread > MAX_HEIGHT_SPREAD && !ultimas) return `desnível ${t.spread}`;
  return undefined;
}
export const tipoDeEstrutura = (id: string) => TYPES.get(id);
function* flatten(dim: Dimension, base: Vector3, r: number, desert = false): Generator<void, void, void> {
  const yFlat = Math.round(base.y);
  const top = desert ? "minecraft:sand" : "minecraft:grass_block";
  const sub = desert ? "minecraft:sand" : "minecraft:dirt";
  const R = r;
  const RMAX = r + FLATTEN_RING;
  let n = 0;
  for (let dx = -RMAX; dx <= RMAX; dx++) {
    for (let dz = -RMAX; dz <= RMAX; dz++) {
      const dRad = Math.hypot(dx, dz);
      if (dRad > RMAX) continue; // footprint circular, não quadrado (sem cantos retos)
      const x = base.x + dx;
      const z = base.z + dz;
      let topNat;
      try {
        topNat = dim.getTopmostBlock({ x, z });
      } catch {
        continue;
      }
      if (!topNat) continue;
      const natY = groundHeightSync(dim, x, z, topNat.y) ?? topNat.y;
      let targetY: number;
      if (dRad <= R) targetY = yFlat;
      else {
        const t = Math.min(1, (dRad - R) / FLATTEN_RING);
        const smooth = t * t * (3 - 2 * t); // smoothstep: transição suave, nunca degrau
        targetY = Math.round(yFlat + (natY - yFlat) * smooth);
      }
      try {
        // limpa qualquer coisa acima do alvo (árvores, pilares, folhagem) até acima do topo natural
        // v0.11.16: altura fixa. Só "topo + 6" deixava copas altas flutuando dentro das vilas
        const clearTop = Math.max(topNat.y + 6, targetY + 34);
        if (clearTop > targetY) dim.fillBlocks(new BlockVolume({ x, y: targetY + 1, z }, { x, y: clearTop, z }), "minecraft:air");
        // preenche o vão abaixo quando está ERGUENDO o terreno (ex.: sobre água/vale) com
        // sub-camada até perto da superfície, pra nunca deixar bloco flutuando sobre ar/água
        if (natY + 1 <= targetY - 4) dim.fillBlocks(new BlockVolume({ x, y: natY + 1, z }, { x, y: targetY - 4, z }), sub);
        const subFrom = Math.max(natY + 1, targetY - 3);
        if (subFrom <= targetY - 1) dim.fillBlocks(new BlockVolume({ x, y: subFrom, z }, { x, y: targetY - 1, z }), sub);
        dim.setBlockType({ x, y: targetY, z }, apoiado(dim, x, targetY, z, top));
      } catch {}
      if (++n % 40 === 0) yield;
    }
  }
}

// ---------------- busca do lugar ----------------
/** muda quando o modo de procurar muda: toda região recusada pelo modo antigo é examinada de novo */
const BUSCA = 2;
/** quantas vezes por sessão uma região pode falhar por carregamento, e o intervalo entre elas */
const MAX_FALHAS = 3;
const ESPERA_FALHA = 1200;
/** espera de cada tentativa de carregar um terreno na busca (ticks) */
const CARGA = 160;

const falhas = new Map<string, { n: number; ate: number }>();
/** pontos já recusados pelo terreno: a busca interrompida continua de onde parou */
const vistos = new Map<string, Set<string>>();
/** recusados só pela regra exigente de relevo: voltam com a folgada no fim */
const reservas = new Map<string, { x: number; z: number }[]>();
/** pontos que a busca de um jogador mede numa região antes de passar à próxima */
const PONTOS_POR_VEZ = 6;
export const podeTentar = (id: string) => {
  const f = falhas.get(id);
  return !f || (f.n < MAX_FALHAS && system.currentTick >= f.ate);
};

export interface Prazo {
  /** tick e relógio em que a busca tem de parar */
  tick: number;
  ms: number;
}
export const prazoDe = (ticks: number): Prazo => ({ tick: system.currentTick + ticks, ms: Date.now() + ticks * 53 });
const venceu = (p?: Prazo) => !!p && (system.currentTick >= p.tick || Date.now() >= p.ms);

export type Motivo = "sem_bioma" | "sem_terreno" | "carga" | "tempo";
/** um pedido do jogador faz a geração natural em curso largar a vez */
let pedidoUrgente = 0;

/** biomas do jogo que servem a um tipo (biomeSomente usa pedaços de nome) */
function biomasDe(def: StructureTypeDef): string[] {
  if (testeBusca.biomas) return testeBusca.biomas;
  try {
    return BiomeTypes.getAll()
      .map((b) => b.id)
      .filter((b) => biomaServe(def, b) && !def.biomeAvoid?.some((x) => b.includes(x)) && !/crimson|warped|the_end|hell|_caves|soulsand|basalt/.test(b))
      .sort();
  } catch {
    return [];
  }
}
/** a semente diz onde fica o bioma, sem carregar nada (API estável desde @minecraft/server 2.9.0) */
export const sabeLocalizar = (def: StructureTypeDef) =>
  !!def.biomeSomente && typeof (overworld() as Partial<Dimension>).calculateClosestBiomeFromSeed === "function" && biomasDe(def).length > 0;

type Ponto = { x: number; z: number };
/** o servidor recusa caixa com menos de 128 de altura ("Invalid bounding box y size", medido no simbioma) */
export const caixaDeBioma = (lado: number): Vector3 => ({ x: lado, y: 256, z: lado });
/** em volta do achado (que costuma ser a beirada do bioma) */
const EM_VOLTA = [[0, 0], [32, 32], [-32, -32], [32, -32], [-32, 32], [80, 0], [-80, 0], [0, 80], [0, -80]] as const;

/**
 * Os pontos a examinar numa região, sempre na mesma ordem para a mesma semente. Com bioma exigido,
 * parte de onde a semente diz que ele está; sem a API (ou se ela falhar), o sorteio antigo.
 * Devolve `true` no fim quando o bioma não existe na região.
 */
async function* pontos(def: StructureTypeDef, rec: SiteRecord, id: string, tries: number, spread: number, prazo?: Prazo): AsyncGenerator<Ponto, boolean, void> {
  if (sabeLocalizar(def)) {
    const dim = overworld();
    const size = def.regionSize ?? DEFAULT_REGION_SIZE;
    const sp = worldSpawnXZ();
    const x0 = rec.rx * size, z0 = rec.rz * size, m = Math.round(size * 0.05);
    const dentro = (p: Ponto) => p.x >= x0 + m && p.x < x0 + size - m && p.z >= z0 + m && p.z < z0 + size - m && Math.hypot(p.x - sp.x, p.z - sp.z) >= (def.minDistFromSpawn ?? SPAWN_PROTECT_DIST);
    const dados = new Set<string>();
    const novo = (p: Ponto) => {
      const k = `${Math.floor(p.x / 24)},${Math.floor(p.z / 24)}`;
      if (!dentro(p) || dados.has(k)) return false;
      dados.add(k);
      return true;
    };
    let n = 0, achou = false, erros = 0;
    if (rec.alvo && novo(rec.alvo)) {
      achou = true;
      n++;
      yield rec.alvo;
    }
    // o meio da região (cobre tudo) e depois o meio de cada quarto, para achar outras manchas
    const origens = [[0.5, 0.5], [0.25, 0.25], [0.75, 0.75], [0.25, 0.75], [0.75, 0.25]];
    const biomas = biomasDe(def);
    for (let o = 0; o < origens.length && n < tries; o++) {
      const de = { x: Math.floor(x0 + size * origens[o][0]), y: 64, z: Math.floor(z0 + size * origens[o][1]) };
      const lado = o ? size / 2 : size;
      const achados: Ponto[] = [];
      for (const b of biomas) {
        if (venceu(prazo)) return false;
        try {
          const h = testeBusca.localizar ? testeBusca.localizar(de, b) : dim.calculateClosestBiomeFromSeed(de, b, { boundingSize: caixaDeBioma(lado) });
          if (h) achados.push({ x: Math.floor(h.x), z: Math.floor(h.z) });
        } catch (e) {
          if (!erros++) log("placement: busca de bioma falhou", b, String(e));
        }
        await wait(1); // a conta é cara: uma por tick
      }
      if (!o && erros >= biomas.length) break;
      achados.sort((a, b) => Math.hypot(a.x - rec.cx, a.z - rec.cz) - Math.hypot(b.x - rec.cx, b.z - rec.cz));
      for (const [dx, dz] of EM_VOLTA)
        for (const h of achados) {
          const p = { x: h.x + dx, z: h.z + dz };
          if (n >= tries || !novo(p)) continue;
          achou = true;
          n++;
          yield p;
        }
    }
    if (erros < biomas.length) return !achou;
  }
  for (let i = 0; i < tries; i++) yield pontoDaTentativa(id, rec.cx, rec.cz, i, spread);
  return false;
}

/** raio carregado para medir um ponto: tem de cobrir o que as recusas leem */
const raioDeSonda = (def: StructureTypeDef) => Math.max((def.footprint ?? 24) + FLATTEN_RING + 3, 26);

async function tryGenerate(def: StructureTypeDef, rec: SiteRecord, id = key(def.id, rec.rx, rec.rz), prazo?: Prazo, porVez = Infinity): Promise<Motivo | "ok" | "adiada"> {
  const urgencia = pedidoUrgente;
  const parar = () => venceu(prazo) || (!prazo && pedidoUrgente !== urgencia);
  rec.status = "generating";
  rec.regra = def.regra;
  putSite(id, rec);
  const dim = overworld();
  const footprint = def.footprint ?? 24;
  const motivos: string[] = [];
  let motivo: Motivo | "ok" | "adiada" = "sem_terreno";
  try {
    const sp = worldSpawnXZ();
    if (!rec.obra && Math.hypot(rec.cx - sp.x, rec.cz - sp.z) < (def.minDistFromSpawn ?? SPAWN_PROTECT_DIST)) {
      rec.status = "skipped";
      rec.busca = BUSCA;
      putSite(id, rec);
      log(`placement: ${id} -> skipped (perto do spawn)`);
      return motivo;
    }
    let placed = false;
    // erro de carregamento e jogador no caminho são passageiros: a região continua valendo
    let cargas = 0, ocupado = 0, interrompida = false, adiada = false, sondados = 0;
    // vilas são raras (1 por região): procuram mais longe antes de desistir da região
    const tries = def.tentativas ?? (def.group === "vila" ? 14 : 6);
    const spread = def.espalha ?? (def.group === "vila" ? 200 : footprint * 2);
    const R = Math.max(footprint + 11, def.loadRadius ?? 0); // árvores e rochedos da borda passam do terreno nivelado
    const sufixo = id.replace(/[^a-z0-9]/gi, "_");
    const obra = async (center: Vector3) => {
      const chao = { x: Math.floor(center.x), y: Math.round(center.y) - 1, z: Math.floor(center.z) };
      await withArea(dim, "fendas_struct_" + sufixo, { x: chao.x - R, y: chao.y - 10, z: chao.z - R }, { x: chao.x + R, y: chao.y + 24, z: chao.z + R }, async () => {
        if (def.semNivelar) {
          rec.obra = center;
          putSite(id, rec);
        } else await awaitJob(flatten(dim, chao, footprint, dim.getBiome(center).id.includes("desert")));
        await awaitJob(def.build(dim, center, id));
      }, { exige: true, limite: CARGA });
    };
    /** mede um ponto; devolve o centro se construiu, ou o motivo da recusa */
    const sonda = async (p: Ponto, i: number): Promise<Vector3 | string> => {
      let got: Vector3 | string = "sem amostra de terreno";
      const pr = raioDeSonda(def);
      const de = { x: p.x - pr, y: 0, z: p.z - pr }, ate = { x: p.x + pr, y: 100, z: p.z + pr };
      const mede = async () => {
        const r = await avaliaPonto(def, dim, p.x, p.z, i, tries);
        if (typeof r === "string") return void (got = r);
        const center = { x: p.x + 0.5, y: r + 1, z: p.z + 0.5 };
        await obra(center);
        got = center;
      };
      // o que o jogador já carregou se mede na hora: pedir a área de novo dobrava o tempo de uma vila nascer
      if (!def.sondaComArea && !testeArea.falha && !testeArea.atraso && legivel(dim, de, ate)) await mede();
      else await withArea(dim, "fendas_probe_" + sufixo, de, ate, mede, { exige: true, limite: CARGA });
      return got;
    };
    if (rec.obra) {
      await obra(rec.obra);
      rec.center = rec.obra;
      placed = true;
    }
    let semBioma = false;
    if (!placed) {
      const ja = vistos.get(id) ?? new Set<string>();
      vistos.set(id, ja);
      const fonte = pontos(def, rec, id, tries, spread, prazo);
      const reserva = reservas.get(id) ?? [];
      reservas.set(id, reserva);
      let fim = false;
      for (let i = 0; !placed; i++) {
        if (parar()) {
          interrompida = true;
          break;
        }
        if (!def.biomeSomente && i >= 5 && motivos.length >= 5 && motivos.every((m) => m.includes("ocean"))) break; // região é mar aberto
        let p: Ponto | undefined;
        if (!fim) {
          const q = await fonte.next();
          if (q.done) (fim = true), (semBioma = q.value);
          else p = q.value;
        }
        const folga = !p;
        p ??= reserva.shift();
        if (!p) break;
        const k = `${p.x},${p.z}`;
        if (!folga && ja.has(k)) continue;
        if (sondados++ >= porVez) {
          if (folga) reserva.unshift(p);
          adiada = true;
          break;
        }
        const n = folga ? Math.max(i, tries - 1) : i;
        let r: Vector3 | string | undefined;
        for (let v = 0; v < 2 && r === undefined; v++) {
          try {
            r = await sonda(p, n);
          } catch (e) {
            if (!erroDeCarga(e)) r = String(e).slice(0, 60);
            else if (v || rec.obra || parar()) break;
          }
        }
        if (r === undefined || r === "sem topo" || r === "sem amostra de terreno") {
          cargas++;
          if (rec.obra) break; // a obra já começou ali: retoma no mesmo lugar, nunca em outro
          continue;
        }
        if (typeof r !== "string") {
          rec.center = r;
          placed = true;
          break;
        }
        motivos.push(r);
        if (r === "jogador no terreno") ocupado++;
        else {
          if (!folga && n < tries / 2 && (r.startsWith("desnível") || r.startsWith("bioma não preferido"))) reserva.push(p);
          ja.add(k);
        }
      }
      await fonte.return(false);
    }
    if (placed) (rec.status = "done"), (motivo = "ok");
    else if (interrompida || cargas || ocupado || adiada) {
      rec.status = "pending";
      motivo = interrompida ? "tempo" : cargas || ocupado ? "carga" : "adiada";
    } else {
      rec.status = "skipped";
      motivo = semBioma ? "sem_bioma" : "sem_terreno";
      if (semBioma) motivos.push("o bioma não existe nesta região");
    }
    if (cargas) motivos.push(`${cargas} ponto(s) sem carregar`);
  } catch (e) {
    log("placement: falha ao gerar", id, String(e));
    rec.status = erroDeCarga(e) ? "pending" : "skipped";
    motivo = erroDeCarga(e) ? "carga" : "sem_terreno";
  }
  if (rec.status === "skipped") rec.busca = BUSCA;
  if (motivo === "carga") {
    const f = falhas.get(id);
    falhas.set(id, { n: (f?.n ?? 0) + 1, ate: system.currentTick + ESPERA_FALHA });
  } else if (rec.status !== "pending") {
    falhas.delete(id);
    vistos.delete(id);
    reservas.delete(id);
  }
  putSite(id, rec);
  if (rec.status === "done" && rec.center) {
    try {
      def.onDone?.(rec.center, id);
    } catch (e) {
      log("placement: onDone falhou", id, String(e));
    }
  }
  log(`placement: ${id} -> ${rec.status}${motivos.length && rec.status !== "done" ? " [" + [...new Set(motivos)].join("; ") + "]" : ""}${rec.center ? ` @ ${Math.round(rec.center.x)},${Math.round(rec.center.y)},${Math.round(rec.center.z)}` : ""}`);
  return motivo;
}

/** recusada por uma regra ou por um modo de procurar antigos: volta a valer. Obra começada nunca se refaz. */
function reabre(def: StructureTypeDef, rec: SiteRecord): boolean {
  if (rec.status !== "skipped" || rec.obra || (rec.regra === def.regra && rec.busca === BUSCA)) return false;
  // no grupo (vilas), só o povo dono da região: os outros ficaram de fora por sorteio, não por terreno
  if (def.group && groupOwner(def.group, rec.rx, rec.rz) !== def.id) return false;
  rec.status = "pending";
  return true;
}

let mirando = false;
/** jogador na região: a semente já diz onde está o bioma, e é perto dali que a obra nasce */
async function mira(def: StructureTypeDef, rec: SiteRecord) {
  const id = key(def.id, rec.rx, rec.rz);
  const fonte = pontos(def, { ...rec, alvo: undefined }, id, 1, 0);
  const q = await fonte.next();
  await fonte.return(false);
  const atual = loadSites()[id];
  if (!atual || atual.status !== "pending") return;
  if (!q.done) atual.alvo = q.value;
  else if (q.value) Object.assign(atual, { status: "skipped", regra: def.regra, busca: BUSCA });
  else return;
  putSite(id, atual);
}

const generatingNow = new Set<string>();
let building: string | undefined;

function tick() {
  // sem saber o que já foi construído, não se constrói nada por cima
  if (mundoIlegivel("struct_sites") || mundoIlegivel("villages")) return;
  const sites = loadSites();
  const dim = overworld();
  let dirty = false;
  for (const p of world.getAllPlayers()) {
    if (!isOverworld(p.dimension)) continue;
    const loc = p.location;
    for (const def of TYPES.values()) {
      const size = def.regionSize ?? DEFAULT_REGION_SIZE;
      const trig = def.triggerRadius ?? DEFAULT_TRIGGER_RADIUS;
      const prx = regionOf(loc.x, size);
      const prz = regionOf(loc.z, size);
      for (let drx = -1; drx <= 1; drx++) {
        for (let drz = -1; drz <= 1; drz++) {
          const rx = prx + drx;
          const rz = prz + drz;
          const id = key(def.id, rx, rz);
          let rec = sites[id];
          if (!rec) {
            rec = candidateFor(def.id, rx, rz, size, def.group);
            sites[id] = rec;
            dirty = true;
          }
          if (reabre(def, rec)) dirty = true;
          if (rec.status !== "pending" || !podeTentar(id)) continue;
          if (def.biomeSomente && !rec.alvo && !rec.obra && !mirando && distXZ(loc, { x: rec.cx, y: 0, z: rec.cz }) <= Math.max(trig, size * 0.6) && sabeLocalizar(def)) {
            mirando = true;
            void mira(def, rec)
              .catch((e) => log("placement: mira falhou", id, String(e)))
              .finally(() => (mirando = false));
            continue;
          }
          const em = rec.obra ?? rec.alvo ?? { x: rec.cx, z: rec.cz };
          if (distXZ(loc, { x: em.x, y: 0, z: em.z }) > trig) continue;
          if (def.group) {
            const owner = groupOwner(def.group, rx, rz);
            if (owner && owner !== def.id) {
              rec.status = "skipped";
              sites[id] = rec;
              dirty = true;
              continue;
            }
            if (!owner) {
              let biome = "";
              try {
                if (dim.isChunkLoaded({ x: rec.cx, y: 64, z: rec.cz })) biome = biomaDaSuperficie(dim, rec.cx, rec.cz);
              } catch {}
              if (!biome) {
                // v0.11.8: candidato fora dos chunks carregados — espia o bioma com uma área temporária
                const gk = `peek:${def.group}:${rx},${rz}`;
                if (!generatingNow.has(gk)) {
                  generatingNow.add(gk);
                  const c = { x: rec.cx, z: rec.cz };
                  void withArea(dim, "fendas_peek_" + `${def.group}_${rx}_${rz}`.replace(/[^a-z0-9_]/gi, "_"), { x: c.x - 4, y: 60, z: c.z - 4 }, { x: c.x + 4, y: 70, z: c.z + 4 }, async () => {
                    const b = biomaDaSuperficie(dim, c.x, c.z); // sem carregar, não sorteia povo nenhum
                    const siblings = [...TYPES.values()].filter((d) => d.group === def.group);
                    const matches = b ? siblings.filter((d) => d.biomePrefer?.some((x) => b.includes(x))) : [];
                    const pool = matches.length ? matches : siblings;
                    if (!groupOwner(def.group!, rx, rz)) setGroupOwner(def.group!, rx, rz, rng(hashStr(`${getSalt()}:groupowner:${def.group}:${rx},${rz}`)).pick(pool).id);
                  }, { exige: true })
                    .catch(() => {})
                    .finally(() => generatingNow.delete(gk));
                }
                continue;
              }
              if (biome) {
                const siblings = [...TYPES.values()].filter((d) => d.group === def.group);
                const matches = siblings.filter((d) => d.biomePrefer?.some((b) => biome.includes(b)));
                const pool = matches.length ? matches : siblings;
                const winner = rng(hashStr(`${getSalt()}:groupowner:${def.group}:${rx},${rz}`)).pick(pool);
                setGroupOwner(def.group, rx, rz, winner.id);
                if (winner.id !== def.id) {
                  rec.status = "skipped";
                  sites[id] = rec;
                  dirty = true;
                  continue;
                }
              }
            }
          }
          // uma construção por vez: várias juntas estouravam o limite de áreas e podiam se sobrepor
          if (building) continue;
          building = id;
          rec.status = "generating";
          sites[id] = rec;
          dirty = true;
          void tryGenerate(def, rec).finally(() => (building = undefined));
        }
      }
    }
  }
  if (dirty) saveSites(sites);
}

export interface Busca {
  center?: Vector3;
  motivo: "ok" | Motivo | "ocupado";
  /** regiões examinadas até o fim e, dessas, quantas não tinham o bioma */
  regioes: number;
  semBioma: number;
  /** alcance aproximado do que foi examinado, em blocos */
  alcance: number;
}
/** um pedido de jogador não passa disto (ticks: 70 s) */
export const LIMITE_BUSCA = 1400;

/** v0.11.10 (/fendas:irpara): acha o sítio mais próximo do tipo; se nenhum foi construído ainda, constrói o
 *  candidato NATURAL mais próximo (mesma grade), pra não nascer outra estrutura por cima depois. */
export async function procuraSitio(typeId: string, loc: { x: number; z: number }, prazo: Prazo = prazoDe(LIMITE_BUSCA), andamento?: (regioes: number) => void): Promise<Busca> {
  const res: Busca = { motivo: "sem_terreno", regioes: 0, semBioma: 0, alcance: 0 };
  const def = TYPES.get(typeId);
  if (!def) return res;
  const size = def.regionSize ?? DEFAULT_REGION_SIZE;
  const sp = worldSpawnXZ();
  const sibs = def.group ? [...TYPES.values()].filter((d) => d.group === def.group) : [def];
  const prx = regionOf(loc.x, size);
  const prz = regionOf(loc.z, size);
  const list: { rec: SiteRecord; d: number }[] = [];
  const feitos: { center: Vector3; d: number }[] = [];
  const sites = loadSites();
  // os construídos, inclusive os de teste, que não ocupam a vaga da região
  for (const [id, r] of Object.entries(sites))
    if (r.type === typeId && r.status === "done" && r.center && !id.includes(":force:")) feitos.push({ center: r.center, d: Math.hypot(r.center.x - loc.x, r.center.z - loc.z) });
  feitos.sort((a, b) => a.d - b.d);
  if (feitos.length) return { ...res, center: feitos[0].center, motivo: "ok" };
  for (let rx = prx - 3; rx <= prx + 3; rx++) {
    for (let rz = prz - 3; rz <= prz + 3; rz++) {
      const rec = sites[key(typeId, rx, rz)] ?? candidateFor(typeId, rx, rz, size, def.group);
      reabre(def, rec);
      if (rec.status !== "pending") continue;
      const owner = def.group ? groupOwner(def.group, rx, rz) : typeId;
      if (owner && owner !== typeId) continue;
      if (Math.hypot(rec.cx - sp.x, rec.cz - sp.z) < (def.minDistFromSpawn ?? SPAWN_PROTECT_DIST)) continue;
      list.push({ rec, d: Math.hypot(rec.cx - loc.x, rec.cz - loc.z) });
    }
  }
  list.sort((a, b) => a.d - b.d);
  // sem a semente para dizer onde há bioma, cada região é cara: só as mais próximas
  const fila = list.slice(0, sabeLocalizar(def) ? list.length : def.biomeSomente ? 16 : 5);
  pedidoUrgente++;
  let carga = false;
  const vistas = new Set<string>();
  // região com muito terreno ruim volta para o fim da fila, para não gastar o prazo sozinha
  for (let n = 0; n < fila.length; n++) {
    const { rec, d } = fila[n];
    for (let i = 0; building && !venceu(prazo); i++) await wait(10);
    if (venceu(prazo)) return { ...res, motivo: building ? "ocupado" : "tempo", regioes: vistas.size };
    building = key(typeId, rec.rx, rec.rz);
    vistas.add(building);
    andamento?.(vistas.size);
    let m: Motivo | "ok" | "adiada";
    try {
      if (def.group) {
        setGroupOwner(def.group, rec.rx, rec.rz, typeId);
        for (const o of sibs) if (o.id !== typeId) putSite(key(o.id, rec.rx, rec.rz), { ...rec, type: o.id, status: "skipped" });
      }
      // a geração natural pode ter chegado antes enquanto esperávamos a vez
      const atual = loadSites()[building];
      if (atual?.status === "done" && atual.center) return { ...res, center: atual.center, motivo: "ok" };
      m = await tryGenerate(def, rec, building, prazo, PONTOS_POR_VEZ);
    } finally {
      building = undefined;
    }
    if (rec.center) return { ...res, center: rec.center, motivo: "ok" };
    res.alcance = Math.max(res.alcance, Math.round(d));
    if (m === "tempo") return { ...res, motivo: "tempo", regioes: vistas.size };
    if (m === "adiada") {
      fila.push({ rec, d });
      continue;
    }
    res.regioes++;
    if (m === "sem_bioma") res.semBioma++;
    if (m === "carga") carga = true;
  }
  res.motivo = carga ? "carga" : res.regioes && res.semBioma === res.regioes ? "sem_bioma" : "sem_terreno";
  return res;
}
export async function ensureNearest(typeId: string, loc: { x: number; z: number }, prazo?: Prazo): Promise<Vector3 | undefined> {
  return (await procuraSitio(typeId, loc, prazo)).center;
}

export const podeForcar = (typeId: string) => !!TYPES.get(typeId)?.testeForaDoBioma;

/** SÓ para teste (/fendas:irpara <tipo> forcar e /fendas:teste): ergue no terreno próximo que passa nas
 *  regras de água, relevo e construção, em qualquer bioma seco ou pântano. A geração natural não usa isto. */
export async function constroiParaTeste(typeId: string, loc: { x: number; z: number }, prazo: Prazo = prazoDe(LIMITE_BUSCA)): Promise<Vector3 | undefined> {
  const real = TYPES.get(typeId);
  if (!real || !podeForcar(typeId)) return undefined;
  const def: StructureTypeDef = { ...real, biomeSomente: undefined, biomePrefer: undefined };
  const dim = overworld();
  const tries = def.tentativas ?? 14;
  const pr = raioDeSonda(def);
  pedidoUrgente++;
  while (building && !venceu(prazo)) await wait(10);
  if (building) return undefined;
  building = typeId + ":teste";
  try {
    // primeiro a regra de relevo do tipo; se nada servir, o dobro da folga
    for (const folga of [1, 2]) {
      const d: StructureTypeDef = { ...def, mioloMax: def.mioloMax && [def.mioloMax[0] * folga, def.mioloMax[1] * folga], altoMax: def.altoMax && def.altoMax * folga };
      for (let raio = 150; raio <= 900; raio += 150) {
        for (let a = 0; a < 8; a++) {
          if (venceu(prazo) && folga > 1) return undefined;
          if (venceu({ tick: prazo.tick - LIMITE_BUSCA / 3, ms: Infinity }) && folga === 1) break;
          const x = Math.floor(loc.x + Math.cos((a * Math.PI) / 4) * raio);
          const z = Math.floor(loc.z + Math.sin((a * Math.PI) / 4) * raio);
          let center: Vector3 | undefined;
          const id = `${typeId}:teste:${x},${z}`;
          try {
            await withArea(dim, "fendas_probe_teste", { x: x - pr, y: 0, z: z - pr }, { x: x + pr, y: 100, z: z + pr }, async () => {
              const r = await avaliaPonto(d, dim, x, z, tries - 1, tries);
              if (typeof r === "string") return;
              const c = { x: x + 0.5, y: r + 1, z: z + 0.5 };
              await awaitJob(d.build(dim, c, id));
              center = c;
            }, { exige: true, limite: CARGA });
          } catch (e) {
            log("teste: ponto não serviu", id, String(e));
          }
          if (!center) continue;
          putSite(id, { type: typeId, rx: 0, rz: 0, status: "done", cx: x, cz: z, center });
          try {
            def.onDone?.(center, id);
          } catch (e) {
            log("placement: onDone falhou", id, String(e));
          }
          log(`placement: ${id} -> done (teste, fora do bioma) @ ${x},${Math.round(center.y)},${z}`);
          return center;
        }
      }
    }
    return undefined;
  } finally {
    building = undefined;
  }
}

/** só para os sims: examina uma região como a geração natural faria; `antigo` grava antes uma recusa de versão anterior */
export async function testaRegiao(typeId: string, rx: number, rz: number): Promise<SiteRecord | undefined> {
  const def = TYPES.get(typeId);
  if (!def) return undefined;
  const id = key(typeId, rx, rz);
  const rec = loadSites()[id] ?? candidateFor(typeId, rx, rz, def.regionSize ?? DEFAULT_REGION_SIZE, def.group);
  reabre(def, rec);
  if (rec.status !== "pending") return rec;
  while (building) await wait(10);
  building = id;
  try {
    await tryGenerate(def, rec, id);
  } finally {
    building = undefined;
  }
  return loadSites()[id];
}
/** só para os sims: uma recusa gravada pela versão anterior (sem a marca da busca) */
export function testaRecusaAntiga(typeId: string, rx: number, rz: number) {
  const def = TYPES.get(typeId)!;
  putSite(key(typeId, rx, rz), { ...candidateFor(typeId, rx, rz, def.regionSize ?? DEFAULT_REGION_SIZE, def.group), status: "skipped", regra: def.regra });
}

export function structureGroup(typeId: string): string | undefined {
  return TYPES.get(typeId)?.group;
}

/** servidor desligado no meio de uma construção: volta a ser candidato em vez de travar pra sempre */
function retomaObras() {
  const all = loadSites();
  let n = 0;
  for (const r of Object.values(all)) if (r.status === "generating") (r.status = "pending"), n++;
  if (n) saveSites(all);
}

/** só para os sims: finge que o servidor caiu no meio da obra em `obra` e a retoma */
export async function testaRetomada(typeId: string, obra: Vector3): Promise<SiteRecord | undefined> {
  const def = TYPES.get(typeId);
  if (!def) return undefined;
  const id = `${typeId}:force:retomada`;
  putSite(id, { type: typeId, rx: 0, rz: 0, status: "generating", cx: Math.floor(obra.x), cz: Math.floor(obra.z), obra });
  retomaObras();
  const rec = loadSites()[id];
  if (rec.status !== "pending") return rec;
  for (let i = 0; building && i < 60; i++) await wait(20);
  building = id;
  try {
    // tryGenerate grava com a chave tipo:rx,rz; aqui o registro é o de teste
    await tryGenerate(def, rec, id);
  } finally {
    building = undefined;
  }
  return loadSites()[id];
}

export function chegadaDe(typeId: string, center: Vector3): Vector3 | undefined {
  return TYPES.get(typeId)?.chegada?.(center);
}

export function startPlacement() {
  system.run(retomaObras);
  system.runInterval(() => {
    try {
      tick();
    } catch (e) {
      log("placement: tick falhou", String(e));
    }
  }, 60);
}

/** onde cai a tentativa `i` de uma região */
export function pontoDaTentativa(id: string, cx: number, cz: number, i: number, espalha: number) {
  const jr = i ? rng(hashStr(id + ":try" + i)) : undefined;
  return { x: cx + (jr ? jr.int(-espalha, espalha) : 0), z: cz + (jr ? jr.int(-espalha, espalha) : 0) };
}
/** a espiada no bioma do centro, antes de carregar o terreno */
export const biomaServe = (def: StructureTypeDef, b: string) =>
  !!def.biomeSomente?.some((s) => b.includes(s)) && !BAD_BIOME.some((s) => b.includes(s) && !def.aceitaBiomas?.includes(s));
/** as regras de um ponto candidato (com a área já carregada): a altura do chão, ou o motivo da recusa */
export async function avaliaPonto(def: StructureTypeDef, dim: Dimension, ox: number, oz: number, i: number, tries: number): Promise<number | string> {
  const footprint = def.footprint ?? 24;
  const top = await stableTopmost(dim, ox, oz);
  if (!top) return "sem topo";
  // na superfície; se não der para ler, o erro sobe: não carregar nunca é recusa de terreno
  const biome = dim.getBiome({ x: ox, y: Math.max(63, Math.min(top.y, 318)), z: oz }).id;
  if (BAD_BIOME.some((b) => biome.includes(b) && !def.aceitaBiomas?.includes(b))) return "bioma " + biome;
  if (def.biomeAvoid?.some((b) => biome.includes(b))) return "bioma evitado " + biome;
  if (def.biomeSomente && !def.biomeSomente.some((b) => biome.includes(b))) return "fora dos biomas " + biome;
  const prefers = def.biomePrefer?.length ? def.biomePrefer.some((b) => biome.includes(b)) : true;
  if (!prefers && i < Math.ceil(tries / 2)) return "bioma não preferido " + biome; // última tentativa aceita qualquer terreno seco
  // amostra o footprint+anel ANTES de nivelar: rejeita litoral/lago (água demais) e
  // terreno íngreme demais (vira pilar/parede) — pede outra tentativa de posição em
  // vez de nivelar em cima de um sítio ruim (causa raiz do bug "vila-pilar" do QA).
  // v0.11.14: nada nasce colado em outra estrutura (um forte apareceu a 85 blocos de uma vila)
  const perto = Object.values(loadSites()).find((q) => q.status === "done" && q.center && Math.hypot(q.center.x - ox, q.center.z - oz) < Math.max(def.afastamento ?? 0, TYPES.get(q.type)?.afastamento ?? 0, footprint + (TYPES.get(q.type)?.footprint ?? 24) + (def.group === "vila" || TYPES.get(q.type)?.group === "vila" ? 90 : 40)));
  if (perto) return `perto demais de ${perto.type}`;
  const terrain = sampleTerrain(dim, ox, oz, footprint + 8);
  if (!terrain) return "sem amostra de terreno";
  const ruim = terrenoRuim(def, terrain, i >= tries - 2, i < tries / 2); // as últimas tentativas aceitam mais desnível, e o terreno é nivelado
  if (ruim) return `${ruim} ${biome}`;
  // obra grande sem aplainar não pode cair em cima de ninguém
  if (def.semNivelar && world.getAllPlayers().some((p) => isOverworld(p.dimension) && distXZ(p.location, { x: ox, y: 0, z: oz }) < footprint + 8)) return "jogador no terreno";
  const groundY = def.base?.(dim, ox, oz, terrain.medianY) ?? terrain.medianY;
  if (groundY + (def.altura ?? 40) > 318) return `alto demais ${groundY}`;
  // quem aplaina nunca passa por cima do que alguém ergueu
  if (!def.recusa && temConstrucao(dim, ox, groundY, oz, footprint + (def.semNivelar ? 0 : FLATTEN_RING))) return "há construção no terreno";
  return def.recusa?.(dim, ox, groundY, oz) || groundY;
}

/** Admin/teste: força a geração de um tipo de estrutura numa posição exata, ignorando
 *  grade/distância do spawn/bioma (usado por testes e por um futuro comando de admin). */
export async function forceGenerateStructure(typeId: string, loc: Vector3): Promise<Vector3 | undefined> {
  const def = TYPES.get(typeId);
  if (!def) {
    log("forceGenerateStructure: tipo desconhecido", typeId);
    return undefined;
  }
  const dim = overworld();
  const ox = Math.floor(loc.x);
  const oz = Math.floor(loc.z);
  const footprint = def.footprint ?? 24;
  const R = Math.max(footprint + 8, def.loadRadius ?? 0);
  const id = `${typeId}:force:${Date.now().toString(36)}${Math.floor(Math.random() * 999)}`;
  const areaId = "fendas_struct_force_" + id.replace(/[^a-z0-9]/gi, "_");
  let center: Vector3 | undefined;
  // a área precisa existir ANTES de consultar o topo do terreno — senão o chunk pode não
  // estar carregado ainda e getTopmostBlock devolve um valor inútil (teto do mundo).
  await withArea(dim, areaId, { x: ox - R, y: -64, z: oz - R }, { x: ox + R, y: 320, z: oz + R }, async () => {
    const top = await stableTopmost(dim, ox, oz);
    const y = top?.y ?? Math.floor(loc.y);
    let biome = "";
    try {
      biome = dim.getBiome({ x: ox, y, z: oz }).id;
    } catch {}
    // mesmo sendo um força bruta (admin/teste), usa a amostragem do footprint pra achar a
    // altura mediana do chão de verdade (ignora água/árvore) em vez de um único pixel central
    // — senão forceGenerateStructure nasce em pilar igual ao bug original quando o ponto
    // pedido cai bem em cima de água/árvore.
    const terrain = sampleTerrain(dim, ox, oz, footprint + 8);
    const mediana = terrain?.medianY ?? y;
    const groundY = def.base?.(dim, ox, oz, mediana) ?? mediana;
    center = { x: ox + 0.5, y: groundY + 1, z: oz + 0.5 };
    if (!def.semNivelar) await awaitJob(flatten(dim, { x: ox, y: groundY, z: oz }, footprint, biome.includes("desert")));
    await awaitJob(def.build(dim, center, id));
  });
  if (!center) {
    log("forceGenerateStructure: área não carregou", id);
    return undefined;
  }
  const sites = loadSites();
  sites[id] = { type: typeId, rx: 0, rz: 0, status: "done", cx: ox, cz: oz, center };
  saveSites(sites);
  try {
    def.onDone?.(center, id);
  } catch (e) {
    log("forceGenerateStructure: onDone falhou", id, String(e));
  }
  return center;
}

export function structureSites(opts?: { includeForce?: boolean }): SiteRecord[] {
  const all = loadSites();
  if (opts?.includeForce) return Object.values(all);
  return Object.entries(all)
    .filter(([id]) => !id.includes(":force:"))
    .map(([, r]) => r);
}

/** Admin/teste: remove do registro (world props) todos os sítios "force" (gerados por
 *  sim/irpara, não pela grade normal) — usado por sims pra não poluir /fendas:locais nem
 *  o save com entradas de teste. Não remove os blocos já construídos (seria destrutivo e
 *  as estruturas de teste ficam na zona de teste longe de onde Luis joga de qualquer forma). */
export function clearForceSites(): number {
  const all = loadSites();
  let n = 0;
  for (const id of Object.keys(all)) {
    if (id.includes(":force:")) {
      delete all[id];
      n++;
    }
  }
  if (n) saveSites(all);
  return n;
}

/** Admin/teste: acha um Y seguro pra ficar em pé em (x,z) — primeiro "chão de verdade"
 *  (ignora água/árvore/planta, ver isGroundBlock) com pelo menos 2 blocos de ar acima.
 *  Usado por /fendas:irpara pra nunca teleportar o jogador pro MEIO de uma estrutura
 *  (bug do QA: nivelamento antigo virava pilar e o centro registrado ficava enterrado). */
export function findSafeStandY(dim: Dimension, x: number, z: number, hintY?: number): number | undefined {
  let fromY = hintY ?? 319;
  try {
    const top = dim.getTopmostBlock({ x, z });
    if (top) fromY = Math.max(top.y, hintY ?? top.y);
  } catch {}
  let y = Math.min(Math.floor(fromY) + 6, 319); // começa um pouco acima pro caso de estar sob algo
  for (let i = 0; i < 160 && y > -64; i++) {
    let id: string | undefined;
    let id1: string | undefined;
    let id2: string | undefined;
    try {
      id = dim.getBlock({ x, y, z })?.typeId;
      id1 = dim.getBlock({ x, y: y + 1, z })?.typeId;
      id2 = dim.getBlock({ x, y: y + 2, z })?.typeId;
    } catch {
      y--;
      continue;
    }
    if (isGroundBlock(id ?? "") && (id1 ?? "minecraft:air") === "minecraft:air" && (id2 ?? "minecraft:air") === "minecraft:air") {
      return y + 1;
    }
    y--;
  }
  return undefined;
}

/** Admin/teste: tipos de estrutura conhecidos (p/ `/fendas:locais` e `/fendas:irpara`). */
export function registeredTypeIds(): string[] {
  return [...TYPES.keys()];
}


/** v0.11.8: rumores — sítios (gerados ou candidatos) de um grupo/tipo mais próximos do jogador,
 *  pra o Diário apontar direção e distância. Não gera nada; só lê a grade determinística. */
export function nearbySites(loc: Vector3, opts: { group?: string; type?: string; regions?: number }): { cx: number; cz: number; type?: string; status: string; dist: number }[] {
  const defs = [...TYPES.values()].filter((d) => (opts.group ? d.group === opts.group : d.id === opts.type));
  if (!defs.length) return [];
  const d0 = defs[0];
  const size = d0.regionSize ?? DEFAULT_REGION_SIZE;
  const sites = loadSites();
  const sp = worldSpawnXZ();
  const out: { cx: number; cz: number; type?: string; status: string; dist: number }[] = [];
  const R = opts.regions ?? 2;
  const prx = regionOf(loc.x, size);
  const prz = regionOf(loc.z, size);
  for (let rx = prx - R; rx <= prx + R; rx++) {
    for (let rz = prz - R; rz <= prz + R; rz++) {
      const cand = candidateFor(d0.id, rx, rz, size, d0.group);
      if (Math.hypot(cand.cx - sp.x, cand.cz - sp.z) < (d0.minDistFromSpawn ?? SPAWN_PROTECT_DIST)) continue;
      let type: string | undefined = d0.group ? groupOwner(d0.group, rx, rz) : d0.id;
      let status = "pending";
      let cx = sites[key(type ?? d0.id, rx, rz)]?.alvo?.x ?? cand.cx;
      let cz = sites[key(type ?? d0.id, rx, rz)]?.alvo?.z ?? cand.cz;
      for (const d of defs) {
        const r = sites[key(d.id, rx, rz)];
        if (r?.status === "done") {
          status = "done";
          type = d.id;
          cx = r.center?.x ?? r.cx;
          cz = r.center?.z ?? r.cz;
        }
      }
      if (type && sites[key(type, rx, rz)]?.status === "skipped") continue;
      out.push({ cx, cz, type, status, dist: Math.hypot(cx - loc.x, cz - loc.z) });
    }
  }
  return out.sort((a, b) => a.dist - b.dist);
}
