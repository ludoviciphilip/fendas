// ======================= CASA ALQUÍMICA E CÍRCULO DRUIDA =======================
// Desenho em art/vilas/casa_alquimica.py e circulo_druida.py (peças + alq_dados.ts). Aqui fica o jogo: colocação no
// terreno, morador, lugar pacífico por dentro, baú por jogador, luz e ar. Falas, loja e pedido em quests/alquimia.ts.
import { entregaDoLugar } from "../magia/artefatos_dados";
import { Dimension, Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { CONQUISTA, Destino, FONTE, porDestino } from "../build/fontes";
import { worldGet, worldSet } from "../core/data";
import { hashStr, isOverworld, log, msg, rng, zonasSemSpawn } from "../core/util";
import { escolhe } from "../magia/supremas";
import { conquista } from "../quests/concede";
import { temConstrucao } from "./abadia";
import { reforcarLuzes } from "./atmosfera";
import { CASA_ALQ, CIRCULO } from "./alq_dados";
import { Cena, efeitos } from "./alq_luz";
import { ANEL, Planta, terreno } from "./alq_terreno";
import { intruso } from "./casas_bruxa";
import { pergaminhos } from "./castles";
import { clearStaleSitesNear, registerDiscoverySite, registerRestoreHandler } from "./dungeons";
import { placeBuilding } from "./estruturas";
import { registerStructureType, structureSites } from "./placement";
import { VILA_LAYOUTS } from "./vila_layouts";

export interface Ponto {
  dx: number;
  dy: number;
  dz: number;
}
export type IdLugar = "alquimista" | "circulo_druida";
export interface Lugar {
  id: IdLugar & Destino;
  /** tipo da estrutura e nome da arte (vila_layouts) */
  tipo: string;
  nome: string;
  morador: string;
  entidade: string;
  planta: Planta;
  entrada: Ponto;
  porta: Ponto;
  posto: Ponto;
  /** para onde o morador se vira quando está sozinho */
  trabalho: Ponto;
  baus: Ponto[];
  /** o que é "dentro": nada de monstro nasce nem fica */
  dentro: { x0: number; x1: number; y0: number; y1: number; z0: number; z1: number };
  luzes: (Ponto & { cor: string })[];
}
export const LUGARES_DE_ENSINO: Record<IdLugar, Lugar> = {
  alquimista: {
    id: "alquimista",
    tipo: "casa_alquimica",
    nome: "Casa alquímica",
    morador: "Silvério",
    entidade: "fendas:npc_alquimista",
    planta: CASA_ALQ,
    entrada: CASA_ALQ.entrance,
    porta: CASA_ALQ.porta,
    posto: CASA_ALQ.morador,
    trabalho: CASA_ALQ.caldeirao,
    baus: CASA_ALQ.chests,
    // a casa, a ala e a estufa, do porão ao quarto
    dentro: { x0: -10, x1: 15, y0: 1, y1: 13, z0: -5, z1: 7 },
    luzes: CASA_ALQ.luzes,
  },
  circulo_druida: {
    id: "circulo_druida",
    tipo: "circulo_druida",
    nome: "Círculo druida",
    morador: "Aroeira",
    entidade: "fendas:npc_guardiao_druida",
    planta: CIRCULO,
    entrada: CIRCULO.entrance,
    porta: CIRCULO.porta,
    posto: CIRCULO.guardiao,
    trabalho: CIRCULO.licao.centro,
    baus: CIRCULO.chests,
    // a clareira e a sala dentro do tronco
    dentro: { x0: -11, x1: 11, y0: 7, y1: 16, z0: -16, z1: 10 },
    luzes: CIRCULO.luzes,
  },
};
export const lugares = () => Object.values(LUGARES_DE_ENSINO);
// marcas próprias: outra limpeza do mod com a mesma marca apagaria estas criaturas
export const TAG_MORADOR = "fendas_ensina";
export const TAG_LUGAR = "ensina:";

export interface Sitio {
  lugar: Lugar;
  key: string;
  center: Vector3;
}

/** posição no mundo: dy 0 é a camada do chão da obra */
export function pontoNoMundo(center: Vector3, p: Ponto): Vector3 {
  return { x: Math.round(center.x - 0.5) + p.dx, y: Math.round(center.y) - 1 + p.dy, z: Math.round(center.z - 0.5) + p.dz };
}
export const meio = (p: Vector3): Vector3 => ({ x: p.x + 0.5, y: p.y, z: p.z + 0.5 });
export const sitioEm = (lugar: Lugar, center: Vector3): Sitio => ({ lugar, key: `${Math.round(center.x)}_${Math.round(center.z)}`, center });

let cache: { t: number; v: Sitio[] } = { t: -9999, v: [] };
/** lugares prontos (também os de teste); relê o registro a cada 5 s */
export function prontos(agora = false): Sitio[] {
  if (agora || system.currentTick - cache.t > 100)
    cache = {
      t: system.currentTick,
      v: structureSites({ includeForce: true }).flatMap((q) => {
        const l = lugares().find((x) => x.tipo === q.type);
        return l && q.status === "done" && q.center ? [sitioEm(l, q.center)] : [];
      }),
    };
  return cache.v;
}
export function dentroDe(s: Sitio, loc: Vector3): boolean {
  const o = pontoNoMundo(s.center, { dx: 0, dy: 0, dz: 0 });
  const x = loc.x - o.x,
    y = loc.y - o.y,
    z = loc.z - o.z;
  const d = s.lugar.dentro;
  return x >= d.x0 && x < d.x1 + 1 && y >= d.y0 && y < d.y1 + 1 && z >= d.z0 && z < d.z1 + 1;
}
export const dentroDeEnsino = (loc: Vector3) => prontos().some((s) => dentroDe(s, loc));

// ---------------- luzes ----------------
const BLOCO_DA_COR: Record<string, string> = {
  violeta: "fendas:luz_violeta", rosa: "fendas:luz_violeta", verde: "fendas:luz_turquesa", verde_agua: "fendas:luz_turquesa", ambar: "fendas:luz_ambar", gelo: "fendas:luz_fria", espuma: "fendas:luz_fria",
};
/** bloco de luz forte derrete neve fina até 3 passos dele */
function derrete(dim: Dimension, q: Vector3): boolean {
  for (let a = -3; a <= 3; a++)
    for (let b = -3; b <= 3; b++)
      for (let c = -3; c <= 3; c++)
        if (Math.abs(a) + Math.abs(b) + Math.abs(c) <= 3 && dim.getBlock({ x: q.x + a, y: q.y + b, z: q.z + c })?.typeId === "minecraft:snow_layer") return true;
  return false;
}
/** um bloco de luz invisível em cada marco (ou no ar ao lado) */
function* acende(dim: Dimension, center: Vector3, lugar: Lugar): Generator<void, number, void> {
  let n = 0;
  for (const l of lugar.luzes) {
    const q = pontoNoMundo(center, l);
    for (const [a, b, c] of [[0, 0, 0], [0, 1, 0], [0, -1, 0], [1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, -2, 0]]) {
      try {
        const em = { x: q.x + a, y: q.y + b, z: q.z + c };
        const bl = dim.getBlock(em);
        if (!bl?.isAir || derrete(dim, em)) continue;
        bl.setType(BLOCO_DA_COR[l.cor] ?? "fendas:luz_ambar");
        n++;
      } catch {}
      break;
    }
    yield;
  }
  return n;
}

// ---------------- obra ----------------
/** bloco de cima da água do mar e dos rios: o chão nunca fica abaixo dele */
const NIVEL_DO_MAR = 62;
/** o chão da obra fica na altura mais baixa das comuns dali: o resto se corta pouco */
function altura(dim: Dimension, x: number, z: number, mediana: number, raio: number): number {
  const ys: number[] = [];
  for (let dx = -raio; dx <= raio; dx += 6)
    for (let dz = -raio; dz <= raio; dz += 6) {
      try {
        let b = dim.getTopmostBlock({ x: x + dx, z: z + dz });
        while (b && /leaves|_log$|_wood$|mushroom|short_grass|tall_grass|fern|vine|lily|bush|flower|snow_layer|seagrass|bamboo/.test(b.typeId)) b = b.below();
        if (b) ys.push(b.y);
      } catch {}
    }
  ys.sort((a, b) => a - b);
  return Math.max(NIVEL_DO_MAR, ys.length ? ys[Math.floor(ys.length * 0.4)] : mediana);
}

/** capim arrancado solta itens alguns instantes depois; só os de planta, para não levar nada de jogador */
function varreItens(dim: Dimension, center: Vector3) {
  for (const espera of [10, 40, 80]) {
    system.runTimeout(() => {
      try {
        for (const e of dim.getEntities({ type: "minecraft:item", location: center, maxDistance: 60 })) {
          const it = (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId ?? "";
          if (/wheat_seeds|sapling|short_grass|fern|flower|poppy|dandelion|orchid|sugar_cane|reeds|waterlily|lily_pad|vine|mushroom|dry_grass|bush|stick|apple|seagrass|kelp/.test(it)) e.remove();
        }
      } catch {}
    }, espera);
  }
}

function* construir(lugar: Lugar, dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const t0 = system.currentTick;
  const o = pontoNoMundo(center, { dx: 0, dy: 0, dz: 0 });
  const L = VILA_LAYOUTS[lugar.tipo];
  clearStaleSitesNear(center, 45);
  yield* terreno(dim, o, o.y, lugar.planta);
  let pecas = 0;
  for (const p of L.places) {
    const de = { x: o.x + p.dx - Math.floor(p.size[0] / 2), y: o.y + (p.dy ?? 0), z: o.z + p.dz - Math.floor(p.size[2] / 2) };
    try {
      placeBuilding(dim, p.id, de, 0);
      pecas++;
    } catch (err) {
      log(lugar.tipo, "peça falhou", p.id, String(err));
    }
    yield;
  }
  let luzes = yield* acende(dim, center, lugar);
  // as velas e lanternas do desenho são fracas: ganham reforço (no círculo não, para a neve do inverno não derreter)
  if (lugar.id === "alquimista") luzes += yield* reforcarLuzes(dim, center, L);
  registrar(lugar, center, siteId);
  varreItens(dim, center);
  log(`${lugar.tipo} (${siteId}) montado @ ${o.x},${o.y},${o.z}: ${pecas}/${L.places.length} peças, ${luzes} luzes, ${system.currentTick - t0} ticks`);
}

function registrar(lugar: Lugar, center: Vector3, siteId: string) {
  registerDiscoverySite(siteId, lugar.nome, { ...pontoNoMundo(center, lugar.entrada) });
  cache.t = -9999;
}

// ---------------- morador ----------------
export const EST = { parado: 0, falar: 1, trabalhar: 2 };
/** quem está em conversa, por lugar: até quando o morador fica na pose de falar */
const falando = new Map<string, number>();
export const poeFalando = (key: string, ticks = 120) => falando.set(key, system.currentTick + ticks);

/** recoloca o morador se sumiu, mantém no posto e escolhe a pose; só onde o lugar está carregado */
export function cuidaMorador(dim: Dimension, s: Sitio, jogadores: Player[] = []): Entity | undefined {
  const pos = meio(pontoNoMundo(s.center, s.lugar.posto));
  try {
    if (!dim.isChunkLoaded(pos) || !dim.getBlock(pos)) return;
    const tag = TAG_LUGAR + s.key;
    const found = dim.getEntities({ tags: [tag] });
    if (found.length > 1) found.slice(1).forEach((e) => e.remove());
    let e: Entity | undefined = found[0];
    if (!e) {
      e = dim.spawnEntity(s.lugar.entidade as never, pos);
      e.addTag(tag);
      e.addTag(TAG_MORADOR);
    }
    e.nameTag = `§a${s.lugar.morador}`;
    const perto = jogadores.filter((p) => Math.hypot(p.location.x - pos.x, p.location.y - pos.y, p.location.z - pos.z) < 6);
    const estado = (falando.get(s.key) ?? 0) > system.currentTick ? EST.falar : perto.length ? EST.parado : EST.trabalhar;
    if (e.getProperty("fendas:estado") !== estado) e.setProperty("fendas:estado", estado);
    const olha = perto[0]?.location ?? meio(pontoNoMundo(s.center, s.lugar.trabalho));
    e.teleport(pos, { facingLocation: { x: olha.x, y: pos.y, z: olha.z } });
    return e;
  } catch (err) {
    log(s.lugar.tipo, "morador falhou", String(err));
  }
}

// ---------------- lugar pacífico ----------------
/** quem entrou andando volta para a chegada, sem morrer */
export function expulsa(dim: Dimension, s: Sitio): number {
  let n = 0;
  const fora = meio(pontoNoMundo(s.center, s.lugar.entrada));
  for (const e of dim.getEntities({ location: meio(pontoNoMundo(s.center, s.lugar.posto)), maxDistance: 30 })) {
    try {
      if (intruso(e) && dentroDe(s, e.location)) e.teleport(fora), n++;
    } catch {}
  }
  return n;
}

// ---------------- baús: cada jogador leva a sua parte ----------------
export const bausDe = (s: Sitio) => s.lugar.baus.map((b) => pontoNoMundo(s.center, b));
const chaveBau = (s: Sitio, i: number) => `ensina_bau_${s.key}_${i}`;
export function saqueDe(s: Sitio, i: number, p: Player): ItemStack[] {
  const r = rng(hashStr(`${s.key}:${i}:${p.id}`));
  const item = (id: string, n: number) => new ItemStack(id, n);
  const penas = item("fendas:pena_celeste", r.int(5, 9));
  if (s.lugar.id === "circulo_druida") return [...pergaminhos(r, 1, false, p), penas, item("minecraft:golden_apple", 1), item("minecraft:bone_meal", r.int(6, 12)), item("minecraft:sweet_berries", r.int(4, 8))];
  // o quarto guarda o que se lê; o porão, o que se mistura
  return i === 0
    ? [...pergaminhos(r, 1, false, p), penas, item("fendas:pocao_mana", 2), item("minecraft:emerald", r.int(2, 5))]
    : [penas, item("fendas:pocao_cura_2", 1), item("minecraft:glowstone_dust", r.int(3, 6)), item("minecraft:nether_wart", r.int(3, 6)), item("minecraft:glass_bottle", 3)];
}
/** o que o registro dá neste lugar sem pedir missão (hoje pode não haver nada) */
function premio(p: Player, s: Sitio): boolean {
  if (!CONQUISTA.ligada) return false;
  const id = escolhe(p, porDestino(s.lugar.id).filter((i) => FONTE[i].molde === "nenhum"));
  return !!id && conquista(p, id);
}
export function abreBau(p: Player, s: Sitio, i: number): boolean {
  const ja = worldGet<string[]>(chaveBau(s, i), []);
  // uma vez por pessoa, mesmo para quem já tinha levado o saque
  const artefato = entregaDoLugar(p, s.lugar.id);
  if (ja.includes(p.id)) {
    if (artefato) return true;
    if (premio(p, s)) return true;
    msg(p, "§7Não há mais nada seu aqui.");
    return false;
  }
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return false;
  for (const it of saqueDe(s, i, p)) {
    const sobra = inv.addItem(it);
    if (sobra) p.dimension.spawnItem(sobra, p.location);
  }
  worldSet(chaveBau(s, i), [...ja, p.id]);
  msg(p, "§6O baú guardava uma parte para você.");
  premio(p, s);
  p.playSound("random.chestopen");
  return true;
}
function ehBau(q: Vector3): { s: Sitio; i: number } | undefined {
  for (const s of prontos()) {
    const i = bausDe(s).findIndex((b) => b.x === q.x && b.y === q.y && b.z === q.z);
    if (i >= 0) return { s, i };
  }
  return undefined;
}

// ---------------- luz e ar ----------------
type RGB = [number, number, number];
const FUMACA: Record<string, RGB> = { rosa: [1, 0.55, 0.78], verde: [0.55, 0.95, 0.55], cinza: [0.72, 0.72, 0.74] };
const VIOLETA: RGB = [0.62, 0.36, 1], VERDE_AGUA: RGB = [0.25, 0.95, 0.75], AMBAR: RGB = [1, 0.68, 0.3], ROSA: RGB = [1, 0.55, 0.8], GELO: RGB = [0.66, 0.85, 1];

const cenas = new Map<string, Cena>();
/** o que se desenha em volta deste lugar */
export function cenaDe(s: Sitio): Cena {
  let c = cenas.get(s.lugar.id + s.key);
  if (c) return c;
  const no = (q: Ponto, dy = 0, dz = 0) => meio(pontoNoMundo(s.center, { dx: q.dx, dy: q.dy + dy, dz: q.dz + dz }));
  if (s.lugar.id === "alquimista") {
    c = {
      fumaca: CASA_ALQ.fumaca.map((q, i) => ({ em: no(q), cor: FUMACA[CASA_ALQ.fumaca_cor[i]] ?? FUMACA.cinza })),
      espuma: CASA_ALQ.espuma.map((q) => no(q, 0.3)),
      luzes: [
        // os dois pontos fortes: a estufa e o janelão; o caldeirão apoia
        { em: no(CASA_ALQ.estufa, 3, 1), cor: VIOLETA, raio: 4.5, alfa: 0.26 },
        { em: no({ dx: 0, dy: 11, dz: -6 }), cor: AMBAR, raio: 3, alfa: 0.22 },
        { em: no(CASA_ALQ.estufa, 1, -2), cor: VERDE_AGUA, raio: 2.5, alfa: 0.18 },
        { em: no(CASA_ALQ.caldeirao, 0.6), cor: VERDE_AGUA, raio: 1.2, alfa: 0.28 },
      ],
    };
  } else {
    const E = CIRCULO.estacoes;
    c = {
      fumaca: [],
      espuma: [],
      estacoes: { primavera: no(E.primavera, -6), verao: no(E.verao, -6), outono: no(E.outono, -6), inverno: no(E.inverno, -4) },
      luzes: [
        // os dois pontos fortes: a porta do tronco e a clareira; as copas só se insinuam
        { em: no(CIRCULO.porta, 1.5, -1), cor: AMBAR, raio: 2.6, alfa: 0.34 },
        { em: no(CIRCULO.licao.centro, 0.1), cor: VERDE_AGUA, raio: 6, alfa: 0.2, chao: true },
        { em: no(E.primavera, -5), cor: ROSA, raio: 5, alfa: 0.13 },
        { em: no(E.inverno, -2), cor: GELO, raio: 5, alfa: 0.13 },
      ],
    };
  }
  cenas.set(s.lugar.id + s.key, c);
  return c;
}

for (const lugar of lugares()) {
  const casa = lugar.id === "alquimista";
  const footprint = casa ? 20 : 27;
  registerStructureType({
    id: lugar.tipo,
    // o alquimista é raro como uma casa de bruxa; o círculo, como o coven
    regionSize: casa ? 1100 : 1800,
    triggerRadius: casa ? 140 : 200,
    ...(casa ? {} : { minDistFromSpawn: 500 }),
    footprint,
    loadRadius: footprint + ANEL + 1,
    semNivelar: true,
    // só matas temperadas: onde gela a água vira gelo, e onde neva o que é verão some debaixo da neve
    biomeSomente: casa ? ["forest", "birch", "roofed", "taiga", "swamp", "meadow"] : ["forest", "birch", "roofed", "taiga", "meadow", "plains"],
    biomeAvoid: ["ice", "snow", "cold", "frozen", "mountain", "peak", "grove_"],
    aceitaBiomas: casa ? ["swamp"] : [],
    aguaMax: 0.35,
    mioloMax: casa ? [5, 8] : [8, 12],
    altoMax: casa ? 10 : 15,
    tentativas: casa ? 24 : 28,
    espalha: casa ? 420 : 700,
    regra: 1,
    afastamento: casa ? 110 : 200,
    altura: lugar.planta.tamanho[1] + 2,
    sondaComArea: true,
    base: (dim, x, z, mediana) => altura(dim, x, z, mediana, casa ? 18 : 24),
    recusa: (dim, x, y, z) => (y > 130 ? "alto demais: ali neva" : temConstrucao(dim, x, y, z, footprint) ? "há construção no terreno" : undefined),
    chegada: (center) => {
      const p = meio(pontoNoMundo(center, lugar.entrada));
      return { ...p, y: p.y + 0.1 };
    },
    build: (dim, center, siteId) => construir(lugar, dim, center, siteId),
  });
  registerRestoreHandler(lugar.tipo, (center, siteId) => registrar(lugar, center, siteId));
}
zonasSemSpawn.push(dentroDeEnsino);

let volta = 0;
export function startLugaresDeEnsino() {
  world.afterEvents.entitySpawn.subscribe((ev) => {
    const e = ev.entity;
    let onde: Vector3;
    try {
      // lido já: se a volta de expulsa vier antes, ele não escapa como quem entrou andando
      onde = { ...e.location };
    } catch {
      return;
    }
    system.run(() => {
      try {
        // quem NASCE dentro some; quem entra andando é posto para fora (expulsa)
        if (e.isValid && isOverworld(e.dimension) && intruso(e) && !e.hasTag("fendas_nomeado") && dentroDeEnsino(onde)) e.remove();
      } catch {}
    });
  });
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    const b = ev.block;
    if (b.typeId !== "minecraft:chest" || !isOverworld(b.dimension)) return;
    const q = ehBau(b.location);
    if (!q) return;
    ev.cancel = true;
    const p = ev.player;
    if (ev.isFirstEvent) system.run(() => void (p.isValid && abreBau(p, q.s, q.i)));
  });
  world.beforeEvents.playerBreakBlock.subscribe((ev) => {
    if (ev.block.typeId === "minecraft:chest" && isOverworld(ev.block.dimension) && ehBau(ev.block.location)) ev.cancel = true;
  });
  world.beforeEvents.explosion.subscribe((ev) => {
    if (!isOverworld(ev.dimension) || !prontos().length) return;
    const todos = ev.getImpactedBlocks();
    const fica = todos.filter((b) => !(b.typeId === "minecraft:chest" && ehBau(b.location)));
    if (fica.length !== todos.length) ev.setImpactedBlocks(fica);
  });
  system.runInterval(() => {
    const dim = world.getDimension("overworld");
    const jogadores = world.getAllPlayers().filter((p) => isOverworld(p.dimension));
    if (!jogadores.length) return;
    volta++;
    for (const s of prontos()) {
      try {
        const perto = jogadores.filter((p) => Math.hypot(p.location.x - s.center.x, p.location.z - s.center.z) < 72);
        if (!perto.length || !dim.isChunkLoaded(s.center)) continue;
        cuidaMorador(dim, s, perto);
        expulsa(dim, s);
        for (const p of perto) efeitos(p, s.center, cenaDe(s), volta);
      } catch (e) {
        log("ensino:", String(e));
      }
    }
  }, 10);
}
