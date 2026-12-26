// ======================= ABADIA ALAGADA =======================
// Desenho em art/vilas/abadia.py (peças de até 32³ + abadia_dados.ts). Aqui fica o jogo:
// lago encaixado no terreno sem vazar, luzes, Mestre, guardas presos à capela, baú por jogador,
// zona sem inimigos (tudo, menos a capela afundada), sino e vaga-lumes.
import { BlockTypes, BlockVolume, Dimension, Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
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

/** meia largura da obra, e o anel em volta que se mistura ao terreno */
const RAIO = ABADIA.raio;
const ANEL = 12;
const ALCANCE = Math.ceil(RAIO * (1 + ANEL / RAIO)) + 1;

export interface Sitio {
  key: string;
  center: Vector3;
}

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
/** raio do "quadrado redondo" do lago: 1 = a beira da obra */
const forma = (dx: number, dz: number) => Math.cbrt(Math.abs(dx / RAIO) ** 3 + Math.abs(dz / RAIO) ** 3);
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
  return ys[Math.floor(ys.length * 0.3)];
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
const SOLTO = /:air$|water|lava|leaves|_log$|_wood$|sapling|snow_layer|short_grass|tall_grass|fern|flower|vine|mushroom|bush|kelp|seagrass|bamboo|lily|reeds/;
const CHAO = /^minecraft:(grass_block|podzol|mud|coarse_dirt|moss_block|dirt|dirt_with_roots|mycelium|muddy_mangrove_roots)$/;
const bloco = (dim: Dimension, p: Vector3) => {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
};
function enche(dim: Dimension, x: number, y0: number, z: number, y1: number, tipo: string) {
  if (y1 < y0) return;
  try {
    dim.fillBlocks(new BlockVolume({ x, y: y0, z }, { x, y: y1, z }), tipo);
  } catch {}
}
/** topo natural da coluna e o chão firme abaixo dele */
function coluna(dim: Dimension, x: number, z: number, de: number) {
  let topo = de;
  try {
    topo = dim.getTopmostBlock({ x, z })?.y ?? de;
  } catch {}
  let y = topo;
  for (let i = 0; i < 60; i++, y--) {
    const b = bloco(dim, { x, y, z });
    if (!b || !SOLTO.test(b.typeId)) break;
  }
  return { topo, chao: y };
}
/** `g` = altura do chão natural (e da água). Dentro da forma: limpa por cima e firma por baixo, as peças fazem o resto.
 *  No anel: o terreno desliza até a beira, sem parede nem buraco. */
function* terreno(dim: Dimension, c: Vector3, g: number): Generator<void, void, void> {
  let n = 0;
  for (let dx = -ALCANCE; dx <= ALCANCE; dx++)
    for (let dz = -ALCANCE; dz <= ALCANCE; dz++) {
      const s = forma(dx, dz);
      const x = c.x + dx, z = c.z + dz;
      // beira irregular, para o anel não desenhar o contorno
      const d = (s - 1) * RAIO + Math.sin(x * 0.37) * 1.4 + Math.cos(z * 0.29) * 1.4;
      if (s > 1 && d > ANEL) continue;
      const q = coluna(dim, x, z, g);
      if (s <= 1) {
        enche(dim, x, g + 1, z, Math.max(q.topo, g) + 1, "minecraft:air");
        for (let y = g - ABADIA.na - 1; y > g - 14; y--) {
          const b = bloco(dim, { x, y, z });
          if (!b || !SOLTO.test(b.typeId)) break;
          b.setType("minecraft:dirt");
        }
      } else {
        const t = Math.min(1, Math.max(0, d / ANEL));
        const alvo = Math.round(g + (q.chao - g) * t * t * (3 - 2 * t));
        if (alvo !== q.chao) {
          const antes = bloco(dim, { x, y: q.chao, z })?.typeId ?? "";
          if (q.chao > alvo) enche(dim, x, alvo + 1, z, q.topo + 1, "minecraft:air");
          else enche(dim, x, q.chao + 1, z, alvo - 1, "minecraft:dirt");
          try {
            dim.getBlock({ x, y: alvo, z })?.setType(CHAO.test(antes) ? antes : "minecraft:grass_block");
          } catch {}
        }
      }
      if (++n % 50 === 0) yield;
    }
}

const COR_LUZ = ["fendas:luz_ambar", "fendas:luz_teal", "fendas:luz_fria"];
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
/** cada jogador leva a sua parte uma vez; true se entregou */
export function abreBau(p: Player, s: Sitio): boolean {
  const ja = worldGet<string[]>(chaveBau(s), []);
  if (ja.includes(p.id)) {
    msg(p, "§7Não há mais nada seu aqui.");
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
  desnivelMax: 7,
  tentativas: 14,
  espalha: 500,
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
