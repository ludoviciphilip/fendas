// ======================= ABADIA ALAGADA =======================
// Desenho em art/vilas/abadia.py (peças de até 32³ + abadia_dados.ts). Aqui fica o jogo:
// lago encaixado no terreno sem vazar, luzes, Mestre, guardas presos à capela, baú por jogador,
// zona sem inimigos (tudo, menos a capela afundada), sino e vaga-lumes.
import { BlockTypes, BlockVolume, Dimension, Entity, ItemStack, MolangVariableMap, Player, Vector3, system, world } from "@minecraft/server";
import { worldGet, worldSet } from "../core/data";
import { fxFor, hashStr, isOverworld, log, msg, rng, zonasSemSpawn } from "../core/util";
import { MARCA } from "../magia/seguidores";
import { TAG_ALVO, TAG_PROVA } from "../magia/aula";
import { nomePara } from "../races/nomes";
import { RACE_BY_ID } from "../races/defs";
import { spawnMob } from "../realm/mobs";
import { SUBZONA, acenderVila, reforcarLuzes } from "./atmosfera";
import { pergaminhos } from "./castles";
import { clearStaleSitesNear, registerDiscoverySite, registerRestoreHandler } from "./dungeons";
import { ALCANCE, SOLTO, bloco, forma, terreno } from "./abadia_terreno";
import { connectChains, localToVila, placeBuilding } from "./estruturas";
import { registerStructureType, structureSites } from "./placement";
import { VILA_LAYOUTS } from "./vila_layouts";
import { ABADIA, type Caixa, type Ponto } from "./abadia_dados";
import { NOME_ABADIA } from "./abadia_nome";

export { NOME_ABADIA };
export const ABADIA_ID = "abadia_alagada";
const ARTE = "abadia";
// marcas próprias: outra limpeza do mod com a mesma marca apagaria estas criaturas
export const TAG_ABADIA = "fendas_abadia";
export const TAG_GUARDA_ABADIA = "fendas_abad_guarda";
export const TAG_MESTRE = "abad_mestre:";
const tagDe = (key: string) => `abad:${key}`;

export interface Sitio {
  key: string;
  center: Vector3;
}

const RAIO = ABADIA.raio;

/** canto do bloco da camada 0 do desenho; a água de cima (ABADIA.na) fica na altura do chão natural */
const base = (c: Vector3) => ({ x: Math.round(c.x - 0.5), y: Math.round(c.y) - 1 - ABADIA.na, z: Math.round(c.z - 0.5) });
export function pontoNoMundo(center: Vector3, p: Ponto): Vector3 {
  const b = base(center);
  return { x: b.x + p.dx, y: b.y + p.dy, z: b.z + p.dz };
}
export const meio = (p: Vector3): Vector3 => ({ x: p.x + 0.5, y: p.y, z: p.z + 0.5 });
export function naCaixa(center: Vector3, c: Caixa, loc: Vector3, folga = 0): boolean {
  const b = base(center);
  const x = loc.x - b.x, y = loc.y - b.y, z = loc.z - b.z;
  return x >= c.x0 - folga && x < c.x1 + 1 + folga && y >= c.y0 - folga && y < c.y1 + 1 + folga && z >= c.z0 - folga && z < c.z1 + 1 + folga;
}
/** na abadia e fora da capela afundada */
export function pacificaEm(center: Vector3, loc: Vector3): boolean {
  const b = base(center);
  const y = loc.y - b.y;
  return y >= -4 && y <= ABADIA.tamanho[1] + 8 && forma(loc.x - b.x - 0.5, loc.z - b.z - 0.5) <= 1.02 && !naCaixa(center, ABADIA.capela, loc, 0.6);
}

let cache: { t: number; v: Sitio[] } = { t: -9999, v: [] };
/** abadias prontas (também as de teste); relê o registro a cada 5 s */
export function abadias(agora = false): Sitio[] {
  if (agora || system.currentTick - cache.t > 100)
    cache = {
      t: system.currentTick,
      v: structureSites({ includeForce: true })
        .filter((q) => q.type === ABADIA_ID && q.status === "done" && q.center)
        .map((q) => ({ key: `${Math.round(q.center!.x)}_${Math.round(q.center!.z)}`, center: q.center! })),
    };
  return cache.v;
}
export const areaPacifica = (loc: Vector3) => abadias().some((s) => pacificaEm(s.center, loc));

// ---------------- onde pode nascer ----------------
/** bloco de cima da água do mar e dos rios */
const NIVEL_DO_MAR = 62;
/** a água do desenho fica na altura do quarto mais baixo do terreno (no pântano, o nível da água de lá) */
function altura(dim: Dimension, x: number, z: number, mediana: number): number {
  const ys: number[] = [];
  for (let dx = -40; dx <= 40; dx += 10)
    for (let dz = -40; dz <= 40; dz += 10) {
      try {
        let b = dim.getTopmostBlock({ x: x + dx, z: z + dz });
        while (b && /leaves|_log$|_wood$|short_grass|tall_grass|fern|vine|lily|bush|flower|mushroom|snow_layer|seagrass|bamboo/.test(b.typeId)) b = b.below();
        if (b) ys.push(b.y);
      } catch {}
    }
  if (!ys.length) return mediana;
  ys.sort((a, b) => a - b);
  return Math.max(NIVEL_DO_MAR, ys[Math.floor(ys.length * 0.3)]);
}
const DE_JOGADOR = [
  ...["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak", "bamboo"].flatMap((m) => [`minecraft:${m}_planks`, `minecraft:${m}_fence`, `minecraft:${m}_door`, `minecraft:${m}_stairs`, `minecraft:${m}_slab`]),
  ...["crafting_table", "chest", "trapped_chest", "barrel", "furnace", "lit_furnace", "blast_furnace", "smoker", "bed", "torch", "ladder", "glass", "glass_pane", "farmland", "rail", "hopper", "wooden_door", "fence_gate", "cobblestone_wall", "stone_bricks", "enchanting_table", "anvil"].map((m) => "minecraft:" + m),
];
/** há construção (de jogador ou do jogo) no terreno da obra? */
export function temConstrucao(dim: Dimension, x: number, y: number, z: number): boolean {
  const r = RAIO + 8;
  // um id que o jogo não tem faria a busca inteira falhar
  const procurados = DE_JOGADOR.filter((id) => !!BlockTypes.get(id));
  for (let ax = x - r; ax <= x + r; ax += 29)
    for (let az = z - r; az <= z + r; az += 29) {
      try {
        const v = new BlockVolume({ x: ax, y: y - 4, z: az }, { x: Math.min(x + r, ax + 28), y: y + 20, z: Math.min(z + r, az + 28) });
        if (dim.getBlocks(v, { includeTypes: procurados }, true).getCapacity() > 0) return true;
      } catch {}
    }
  return false;
}

// ---------------- obra ----------------
const COR_LUZ = ["fendas:luz_ambar", "fendas:luz_teal", "fendas:luz_fria", "fendas:luz_sino"];
function* luzes(dim: Dimension, c: Vector3): Generator<void, number, void> {
  let n = 0, i = 0;
  for (const [dx, dy, dz, cor] of ABADIA.luzes) {
    const b = bloco(dim, { x: c.x + dx, y: c.y + dy, z: c.z + dz });
    if (b?.isAir) {
      try {
        b.setType(COR_LUZ[cor]);
        n++;
      } catch {}
    }
    if (++i % 40 === 0) yield;
  }
  return n;
}

function limpaGente(dim: Dimension, center: Vector3) {
  try {
    for (const e of dim.getEntities({ tags: [TAG_ABADIA], location: center, maxDistance: 90 })) e.remove();
  } catch {}
}

function* construir(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const t0 = system.currentTick;
  const c = base(center);
  const g = c.y + ABADIA.na;
  const L = VILA_LAYOUTS[ARTE];
  clearStaleSitesNear(center, 80);
  yield* terreno(dim, c, g);
  // árvore cortada pela metade deixava copa e cipó no ar: aqui dentro ela sai inteira
  const MADEIRAS = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak"];
  const arvore = ["minecraft:vine", "minecraft:azalea_leaves", "minecraft:azalea_leaves_flowered", ...MADEIRAS.flatMap((m) => [`minecraft:${m}_leaves`, `minecraft:${m}_log`])].filter((id) => !!BlockTypes.get(id));
  for (let dx = -ALCANCE; dx <= ALCANCE; dx += 16)
    for (let dz = -ALCANCE; dz <= ALCANCE; dz += 16) {
      try {
        const v = new BlockVolume({ x: c.x + dx, y: g + 1, z: c.z + dz }, { x: c.x + Math.min(ALCANCE, dx + 15), y: g + 50, z: c.z + Math.min(ALCANCE, dz + 15) });
        dim.fillBlocks(v, "minecraft:air", { blockFilter: { includeTypes: arvore }, ignoreChunkBoundErrors: true });
      } catch {}
      yield;
    }
  const volumes: [Vector3, Vector3][] = [];
  let pecas = 0;
  for (const p of L.places) {
    const a = localToVila(p, 0, 0), e = localToVila(p, p.size[0] - 1, p.size[2] - 1);
    const de = { x: c.x + a.dx, y: g + (p.dy ?? 0), z: c.z + a.dz };
    volumes.push([de, { x: c.x + e.dx, y: de.y + p.size[1] - 1, z: c.z + e.dz }]);
    try {
      placeBuilding(dim, p.id, de, 0);
      pecas++;
    } catch (err) {
      log("abadia: peça falhou", p.id, String(err));
    }
    yield;
  }
  for (const [a, b] of volumes) {
    try {
      connectChains(dim, a, b);
    } catch (err) {
      log("abadia: correntes falharam", String(err));
    }
    yield;
  }
  const n = (yield* luzes(dim, c)) + acenderVila(dim, center, ARTE) + (yield* reforcarLuzes(dim, center, L));
  yield;
  // guardas só nascem na obra: não voltam depois de mortos
  limpaGente(dim, center);
  let guardas = 0;
  for (const m of ABADIA.guardas) {
    const pos = meio(pontoNoMundo(center, m));
    const e = spawnMob(dim, m.tipo, pos, { tag: TAG_GUARDA_ABADIA });
    if (!e) continue;
    e.addTag(TAG_ABADIA);
    e.addTag(tagDe(`${Math.round(center.x)}_${Math.round(center.z)}`));
    e.setDynamicProperty("fendas:abad_posto", pos);
    guardas++;
  }
  registrar(center, siteId);
  // capim arrancado solta itens alguns ticks depois; só os de planta, para não levar nada de jogador
  for (const espera of [10, 40, 80]) {
    system.runTimeout(() => {
      try {
        for (const e of dim.getEntities({ type: "minecraft:item", location: center, maxDistance: 90 })) {
          const it = (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId ?? "";
          if (/wheat_seeds|sapling|short_grass|fern|flower|poppy|dandelion|orchid|sugar_cane|reeds|waterlily|lily_pad|vine|mushroom|dry_grass|bush|stick|apple|kelp|seagrass/.test(it)) e.remove();
        }
      } catch {}
    }, espera);
  }
  log(`${ABADIA_ID} (${siteId}) montada @ ${c.x},${g},${c.z}: ${pecas}/${L.places.length} peças, ${guardas} guardas, ${n} luzes, ${system.currentTick - t0} ticks`);
}

function registrar(center: Vector3, siteId: string) {
  registerDiscoverySite(siteId, NOME_ABADIA, { ...pontoNoMundo(center, ABADIA.entrada) });
  cache.t = -9999;
}

// ---------------- iluminação ----------------
/** feixes e reflexo da rosácea e o brilho do sino: partículas só de quem está perto (scripts/gen_abadia_luz.py).
 * Cada peça tem duas partículas vivas, que se cruzam: a soma das duas não muda, então não pisca. */
export const ILUMINA = {
  /** ticks entre renovações (múltiplo de 10) e vida em segundos: o dobro */
  passo: 40,
  vida: 4,
  /** distância no plano até a peça, em blocos */
  nave: 64,
  ponte: 80,
  sino: 190,
  dia: 0.35,
  chuva: 1.25,
  /** respiração lenta: quanto e em quantos ticks */
  onda: 0.08,
  periodo: 900,
};
/** força da luz agora: cheia à noite, discreta de dia, um pouco mais na chuva */
export function forcaDaLuz(hora: number, chuva: boolean, tick: number): number {
  const entre = (a: number, b: number) => Math.max(0, Math.min(1, (hora - a) / (b - a)));
  // 0 = nascer do sol; a noite entra no poente e sai antes do sol nascer
  const noite = entre(12000, 13500) * (1 - entre(23000, 24000));
  const base = ILUMINA.dia + (1 - ILUMINA.dia) * noite;
  return Math.min(1.2, base * (chuva ? ILUMINA.chuva : 1)) * (1 + ILUMINA.onda * Math.sin((tick / ILUMINA.periodo) * Math.PI * 2));
}
export interface PecaDeLuz {
  id: string;
  /** onde a peça está no mundo */
  em: Vector3;
  alcance: number;
  alfa: number;
  vars: Record<string, number>;
  /** halo: quanto vem na direção de quem olha, e a partir de que distância aparece */
  frente?: number;
  de?: number;
}
export function pecasDeLuz(center: Vector3): PecaDeLuz[] {
  const b = base(center);
  const no = (q: { x: number; y: number; z: number }) => ({ x: b.x + q.x, y: b.y + q.y, z: b.z + q.z });
  const s = ABADIA.brilhoSino, h = ABADIA.haloSino;
  return [
    ...ABADIA.feixes.map((f) => ({ id: "fendas:abadia_feixe", em: no(f), alcance: ILUMINA.nave, alfa: f.alfa, vars: { dx: f.dx, dy: f.dy, dz: f.dz, meio: f.meio, larg: f.larg } })),
    ...ABADIA.reflexos.map((r, i) => ({ id: "fendas:abadia_reflexo", em: no(r), alcance: i ? ILUMINA.ponte : ILUMINA.nave, alfa: r.alfa, vars: { rx: r.rx, rz: r.rz } })),
    { id: "fendas:abadia_sino", em: no(s), alcance: ILUMINA.sino, alfa: s.alfa, vars: { raio: s.raio } },
    { id: "fendas:abadia_sino", em: no(s), alcance: ILUMINA.sino, alfa: h.alfa, vars: { raio: h.raio }, frente: h.frente, de: h.de },
  ];
}
/** desenha para um jogador o que está ao alcance dele; devolve quantas partículas pediu */
export function iluminaPara(p: Player, pecas: PecaDeLuz[], forca: number): number {
  let n = 0;
  const olho = p.getHeadLocation();
  for (const q of pecas) {
    const longe = Math.hypot(olho.x - q.em.x, olho.z - q.em.z);
    if (longe > q.alcance || (q.de && longe < q.de)) continue;
    const vem = q.frente ? q.frente / longe : 0;
    const em = { x: q.em.x + (olho.x - q.em.x) * vem, y: q.em.y, z: q.em.z + (olho.z - q.em.z) * vem };
    const m = new MolangVariableMap();
    for (const [k, v] of Object.entries(q.vars)) m.setFloat(`variable.${k}`, v);
    m.setFloat("variable.alfa", q.alfa * forca);
    m.setFloat("variable.vida", ILUMINA.vida);
    // o sino se vê de longe: o emissor fica nos olhos (sempre carregado) e o deslocamento leva a luz até a torre
    const sino = q.id === "fendas:abadia_sino";
    if (sino) {
      m.setFloat("variable.ox", em.x - olho.x);
      m.setFloat("variable.oy", em.y - olho.y);
      m.setFloat("variable.oz", em.z - olho.z);
    }
    try {
      p.spawnParticle(q.id, sino ? olho : em, m);
      n++;
    } catch {}
  }
  return n;
}
const chaveSino = (s: Sitio) => `abadia_luz_${s.key}`;
const sinoVisto = new Set<string>();
/** abadias já construídas ganham a luz do sino uma vez, e só se o lugar for ar */
export function acendeSino(dim: Dimension, s: Sitio): void {
  if (sinoVisto.has(s.key)) return;
  if (worldGet<boolean>(chaveSino(s), false)) return void sinoVisto.add(s.key);
  const b = bloco(dim, pontoNoMundo(s.center, ABADIA.luzSino));
  if (!b) return;
  try {
    if (b.isAir) b.setType("fendas:luz_sino");
    worldSet(chaveSino(s), true);
    sinoVisto.add(s.key);
  } catch (e) {
    log("abadia: luz do sino falhou", String(e));
  }
}

const chavePetalas = (s: Sitio) => `abadia_petalas_${s.key}`;
const petalasVistas = new Set<string>();
/** abadias antigas tinham as pétalas de baixo apagadas: acende uma vez, só onde for ar atrás do vidro da rosácea */
export function acendePetalas(dim: Dimension, s: Sitio): void {
  if (petalasVistas.has(s.key)) return;
  if (worldGet<boolean>(chavePetalas(s), false)) return void petalasVistas.add(s.key);
  const pares = ABADIA.petalas.map(([dx, dy, dz]) => [bloco(dim, pontoNoMundo(s.center, { dx, dy, dz })), bloco(dim, pontoNoMundo(s.center, { dx, dy, dz: dz - 1 }))]);
  if (pares.some(([b, v]) => !b || !v)) return;
  try {
    for (const [b, v] of pares) if (b!.isAir && v!.typeId === "minecraft:white_stained_glass") b!.setType("minecraft:sea_lantern");
    worldSet(chavePetalas(s), true);
    petalasVistas.add(s.key);
  } catch (e) {
    log("abadia: pétalas da rosácea falharam", String(e));
  }
}

// ---------------- Mestre ----------------
/** recoloca o Mestre se sumiu; só onde o chunk está carregado */
export function cuidaMestre(dim: Dimension, s: Sitio) {
  const pos = meio(pontoNoMundo(s.center, ABADIA.mestre));
  try {
    if (!dim.isChunkLoaded(pos) || !bloco(dim, pos)) return;
    const tag = TAG_MESTRE + s.key;
    const found = dim.getEntities({ tags: [tag] });
    if (found.length > 1) found.slice(1).forEach((e) => e.remove());
    let e: Entity | undefined = found[0];
    if (!e) {
      e = dim.spawnEntity("fendas:npc", pos);
      e.addTag(tag);
      e.addTag(TAG_ABADIA);
      e.triggerEvent(`fendas:set_raca_${RACE_BY_ID.get("feerico")!.idx}`);
    }
    if (!e.hasTag("fendas_papel")) {
      e.triggerEvent("fendas:set_papel_1");
      e.addTag("fendas_papel");
    }
    if (!e.hasTag("fendas_fixo")) {
      e.triggerEvent("fendas:fixar");
      e.addTag("fendas_fixo");
      e.teleport(pos);
    }
    e.nameTag = `§b${nomePara("feerico", 1, `${s.key}:abadia`, [])}§r §7— Mestre da Abadia`;
    if (Math.hypot(e.location.x - pos.x, e.location.z - pos.z) > 2.5) e.teleport(pos);
  } catch (err) {
    log("abadia: Mestre falhou", String(err));
  }
}
/** a janela do Mestre se registra aqui (world/abadia_ensino.ts) */
export const atende: { mestre?: (p: Player, s: Sitio, nome: string) => void } = {};

// ---------------- baú do fundo ----------------
export const bauDe = (s: Sitio) => pontoNoMundo(s.center, ABADIA.bau);
const chaveBau = (s: Sitio) => `abadia_bau_${s.key}`;
export function saqueDaAbadia(semente: string): ItemStack[] {
  const r = rng(hashStr(semente));
  const item = (id: string, n: number) => new ItemStack(id, n);
  return [...pergaminhos(r, 2), item("minecraft:diamond", r.int(3, 5)), item("fendas:pena_celeste", r.int(14, 22)), item("minecraft:golden_apple", r.int(1, 2)), item("fendas:pocao_cura_2", 1), item("fendas:pocao_cura_2", 1), item("minecraft:emerald", r.int(4, 8))];
}
/** guardas de pé na capela; mortos não voltam, então uma vez limpa ela fica limpa */
export const guardasDePe = (dim: Dimension, s: Sitio) =>
  dim.getEntities({ tags: [tagDe(s.key), TAG_GUARDA_ABADIA] }).filter((e) => ((e.getComponent("minecraft:health") as { currentValue: number } | undefined)?.currentValue ?? 0) > 0).length;
/** cada jogador leva a sua parte uma vez, com a capela limpa; true se entregou */
export function abreBau(p: Player, s: Sitio): boolean {
  const ja = worldGet<string[]>(chaveBau(s), []);
  if (ja.includes(p.id)) {
    msg(p, "§7Não há mais nada seu aqui.");
    return false;
  }
  const faltam = guardasDePe(p.dimension, s);
  if (faltam) {
    msg(p, faltam === 1 ? "§eO baú não cede: ainda resta um guarda na capela." : `§eO baú não cede: ainda restam ${faltam} guardas na capela.`);
    p.playSound("random.chestclosed");
    return false;
  }
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return false;
  for (const it of saqueDaAbadia(`${s.key}:${p.id}`)) {
    const sobra = inv.addItem(it);
    if (sobra) p.dimension.spawnItem(sobra, p.location);
  }
  worldSet(chaveBau(s), [...ja, p.id]);
  msg(p, "§6O baú guardava uma parte para você.");
  p.playSound("random.chestopen");
  return true;
}
const ehBau = (q: Vector3) => abadias().find((s) => {
  const b = bauDe(s);
  return q.x === b.x && q.y === b.y && q.z === b.z;
});

// ---------------- guardas ----------------
/** guarda fora da capela volta ao posto */
export function prendeGuardas(dim: Dimension, s: Sitio): number {
  let n = 0;
  for (const e of dim.getEntities({ tags: [tagDe(s.key), TAG_GUARDA_ABADIA] })) {
    try {
      if (naCaixa(s.center, ABADIA.capela, e.location, 0.5)) continue;
      const posto = e.getDynamicProperty("fendas:abad_posto") as Vector3 | undefined;
      if (posto) e.teleport(posto), n++;
    } catch {}
  }
  return n;
}

/** o que a zona de paz apaga; guardas, companheiros, alvos de aula e testes ficam */
function intruso(e: Entity): boolean {
  if (e.typeId === "minecraft:player" || e.typeId === "fendas:npc") return false;
  if ([TAG_GUARDA_ABADIA, TAG_ALVO, TAG_PROVA, MARCA, "fendas_teste", "fendas_nomeado"].some((t) => e.hasTag(t))) return false;
  return e.hasTag("fendas_mob") || (e.typeId.startsWith("minecraft:") && e.matches({ families: ["monster"] }));
}

SUBZONA[ARTE] = (loc, center) => (naCaixa(center, ABADIA.capela, loc, 1) ? "abadia_capela" : undefined);
zonasSemSpawn.push(areaPacifica);

registerStructureType({
  id: ABADIA_ID,
  regionSize: 2500,
  triggerRadius: 220,
  minDistFromSpawn: 500,
  footprint: VILA_LAYOUTS[ARTE].footprint,
  loadRadius: ALCANCE + 4,
  semNivelar: true,
  // terreno baixo: pântano, planície e floresta
  biomeSomente: ["swamp", "plains", "forest"],
  biomeAvoid: ["ice", "snow", "cold", "frozen"],
  aceitaBiomas: ["swamp"],
  aguaMax: 0.7,
  // medido em 12 regiões: exigir terreno quase plano não achava lugar em nenhuma
  mioloMax: [9, 14],
  altoMax: 18,
  tentativas: 28,
  espalha: 900,
  regra: 1,
  afastamento: 240,
  altura: ABADIA.tamanho[1] + 2,
  base: altura,
  recusa: (dim, x, y, z) => (temConstrucao(dim, x, y, z) ? "há construção no terreno" : undefined),
  chegada: (center) => {
    const p = meio(pontoNoMundo(center, ABADIA.entrada));
    return { ...p, y: p.y + 0.1 };
  },
  build: construir,
});
registerRestoreHandler(ABADIA_ID, registrar);

let proximoSino = 0;
let volta = 0;
export function startAbadia() {
  world.afterEvents.entitySpawn.subscribe((ev) => {
    const e = ev.entity;
    system.run(() => {
      try {
        if (e.isValid && isOverworld(e.dimension) && areaPacifica(e.location) && intruso(e)) e.remove();
      } catch {}
    });
  });
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const tag = ev.target.getTags().find((t) => t.startsWith(TAG_MESTRE));
    if (!tag) return;
    ev.cancel = true;
    const p = ev.player, nome = ev.target.nameTag, key = tag.slice(TAG_MESTRE.length);
    system.run(() => {
      const s = abadias().find((q) => q.key === key);
      if (s && atende.mestre) atende.mestre(p, s, nome);
    });
  });
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    const b = ev.block;
    if (b.typeId !== "minecraft:chest" || !isOverworld(b.dimension)) return;
    const s = ehBau(b.location);
    if (!s) return;
    ev.cancel = true;
    const p = ev.player;
    if (ev.isFirstEvent) system.run(() => void (p.isValid && abreBau(p, s)));
  });
  world.beforeEvents.playerBreakBlock.subscribe((ev) => {
    if (ev.block.typeId === "minecraft:chest" && isOverworld(ev.block.dimension) && ehBau(ev.block.location)) ev.cancel = true;
  });
  world.beforeEvents.explosion.subscribe((ev) => {
    if (!isOverworld(ev.dimension) || !abadias().length) return;
    const todos = ev.getImpactedBlocks();
    const fica = todos.filter((b) => !(b.typeId === "minecraft:chest" && ehBau(b.location)));
    if (fica.length !== todos.length) ev.setImpactedBlocks(fica);
  });
  system.runInterval(() => {
    const dim = world.getDimension("overworld");
    const jogadores = world.getAllPlayers().filter((p) => isOverworld(p.dimension));
    if (!jogadores.length) return;
    let toca = false;
    const desenha = volta++ % (ILUMINA.passo / 10) === 0;
    if (system.currentTick >= proximoSino) {
      toca = true;
      proximoSino = system.currentTick + 900 + Math.floor(Math.random() * 600);
    }
    for (const s of abadias()) {
      try {
        const perto = jogadores.filter((p) => Math.hypot(p.location.x - s.center.x, p.location.z - s.center.z) < 130);
        if (!perto.length || !dim.isChunkLoaded(s.center)) continue;
        prendeGuardas(dim, s);
        cuidaMestre(dim, s);
        acendeSino(dim, s);
        acendePetalas(dim, s);
        if (desenha) {
          // o clima guardado por magia/lua_ceu.ts (o jogo não deixa ler o tempo)
          const forca = forcaDaLuz(world.getTimeOfDay(), world.getDynamicProperty("fendas:clima") === true, system.currentTick);
          const pecas = pecasDeLuz(s.center);
          for (const p of perto) iluminaPara(p, pecas, forca);
        }
        if (toca) {
          const sino = pontoNoMundo(s.center, ABADIA.sino);
          for (const p of perto) p.playSound("block.bell.hit", { location: sino, volume: 6, pitch: 0.55 });
        }
        // vaga-lumes rentes à água em volta de cada jogador, poeira de luz diante da rosácea
        const g = base(s.center).y + ABADIA.na;
        const r = pontoNoMundo(s.center, ABADIA.rosacea);
        for (const p of perto) {
          const q = { x: p.location.x + (Math.random() - 0.5) * 24, y: g + 1.4 + Math.random() * 2, z: p.location.z + (Math.random() - 0.5) * 24 };
          if (forma(q.x - s.center.x, q.z - s.center.z) < 1.05) fxFor([p], "fendas:mote", q, { color: [0.75, 0.95, 0.55, 0.9], count: 1, speed: 0.15, life: 4 });
          fxFor([p], "fendas:twinkle", { x: r.x + (Math.random() - 0.5) * 14, y: r.y - 8 + Math.random() * 12, z: r.z - Math.random() * 4 }, { color: [0.75, 0.88, 1, 0.8], count: 1, speed: 0.1, life: 3 });
        }
      } catch (e) {
        log("abadia:", String(e));
      }
    }
  }, 10);
}
