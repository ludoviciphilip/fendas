// ======================= VILAS DE RAÇA (v0.11 — "O Mundo Vivo") =======================
// Framework de vila: layout procedural (prédios pluggáveis + caminhos + marco central),
// postos de NPC com papel (mercador/mestre/missoes/morador/guarda), ligado às lojas de
// raça (RACES[].shop, em Penas Celestes) e à reputação (PlayerData.rep). NPCs são mantidos
// por script como em realm/santuario_npcs.ts: recriados se sumirem, fixados com
// `fendas:fixar`, marcados com tags "fendas_vila" + "vila:<id>" + "vila_role:<role>".
//
// ---------------------------------------------------------------------------------------
// INTERFACE DO PRÉDIO (para o arquiteto de estruturas) — registerBuilding():
//   build(dim, origin, facing): Generator<void, void, void>
//     - origin: canto "SO" (corner mínimo em X/Z) do footprint JÁ ROTACIONADO (ver rotDims),
//       ao nível do chão (já nivelado por world/placement.ts antes de build() rodar).
//     - facing: 0..3, rotação em passos de 90°. A convenção interna (ver rotXZ/fillLocal/
//       setLocal abaixo) é: toda construção pluggável usa coordenadas LOCAIS (lx em
//       [0,w-1], lz em [0,d-1], (0,0) = canto mínimo pré-rotação) e a "porta" fica sempre na
//       aresta local lz=0. `fillLocal`/`setLocal` giram essas coordenadas conforme `facing`
//       e já somam `origin`, então o corpo de build() nunca precisa pensar em rotação —
//       só usar fillLocal/setLocal em vez de fillBox/setBlockType com coordenadas cruas.
//     - w/d/h no registro: footprint NOMINAL (pré-rotação) em X/Z e altura; villages.ts usa
//       rotDims(w,d,facing) para saber o tamanho real já rotacionado ao calcular o origin.
//   Troque só o campo `build` dos registros abaixo; o resto de villages.ts não precisa mudar.
//
// ---------------------------------------------------------------------------------------
// INTERFACE PARA MODELADORES / entidade NPC:
//   Todo NPC de vila é `fendas:npc` com o evento de variante `fendas:set_raca_<idx>` da raça
//   dona da vila (idx em races/defs.ts) e o evento `fendas:fixar` (parado no posto). Tags:
//     fendas_vila                — todo NPC de vila
//     vila:<siteId>              — qual vila (siteId vem de world/placement.ts)
//     vila_role:<role>           — mercador | mestre | missoes | morador | guarda
//     vila_post:<siteId>:<i>     — tag única do posto (para achar o NPC específico)
//   Nenhum modelo/variante novo é necessário agora; quando houver modelos dedicados por
//   papel (ex.: guarda com armadura), basta trocar o entity id/variant no spawn abaixo.
import { BlockVolume, Dimension, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { getData, markDirty, worldGet, worldSet } from "../core/data";
import { COL, fx, hashStr, log, msg, rand, rng } from "../core/util";
import { RACE_BY_ID, RACES } from "../races/defs";
import { School, SCHOOL_NAME } from "../build/scaling";
import { SKILLS, makeScroll } from "../build/memory";
import { ABILITIES } from "../classes/abilities";
import { countItem, takeItem } from "../ui/menu";
import { registerStructureType, StructureTypeDef, structureSites } from "./placement";
import { VilaLayout, buildLayout, localToVila } from "./estruturas";
import { VILA_LAYOUTS } from "./vila_layouts";
import { awaitJob, withArea } from "../realm/arquipelago";
import { CHAINS, chainState, startChain, tryCollectTurnIn, tryTalkAdvance } from "../quests/chains";
import { RACE_CHAIN_ORDER } from "../quests/side_quests";
import { repBar, repTierName } from "../races/reputation";

// ---------------- prédios pluggáveis ----------------
export interface BuildingDef {
  id: string;
  w: number;
  d: number;
  h: number;
  build: (dim: Dimension, origin: Vector3, facing: 0 | 1 | 2 | 3) => Generator<void, void, void>;
}
export const BUILDINGS = new Map<string, BuildingDef>();
export function registerBuilding(def: BuildingDef) {
  BUILDINGS.set(def.id, def);
}

function fillBox(dim: Dimension, from: Vector3, to: Vector3, id: string) {
  try {
    dim.fillBlocks(new BlockVolume(from, to), id);
  } catch (e) {
    log("villages: fillBlocks falhou", id, String(e));
  }
}

// ---------------- rotação (facing) — ver nota no topo do arquivo ----------------
/** gira coordenadas locais (lx,lz) de uma caixa w×d em passos de 90°. A aresta local lz=0
 *  (onde os prédios abaixo sempre colocam a porta) acaba, após a rotação, apontando para:
 *  facing 0 → -Z · facing 1 → -X · facing 2 → +Z · facing 3 → +X (a partir do origin). */
function rotXZ(lx: number, lz: number, w: number, d: number, facing: 0 | 1 | 2 | 3): { x: number; z: number } {
  switch (facing) {
    case 0:
      return { x: lx, z: lz };
    case 1:
      return { x: lz, z: w - 1 - lx };
    case 2:
      return { x: w - 1 - lx, z: d - 1 - lz };
    default:
      return { x: d - 1 - lz, z: lx };
  }
}
/** dimensões já rotacionadas (trocam w/d em facing ímpar) — usar para centralizar o origin */
function rotDims(w: number, d: number, facing: 0 | 1 | 2 | 3): { w: number; d: number } {
  return facing % 2 === 0 ? { w, d } : { w: d, d: w };
}
function fillLocal(dim: Dimension, origin: Vector3, w: number, d: number, facing: 0 | 1 | 2 | 3, lx0: number, lz0: number, lx1: number, lz1: number, y0: number, y1: number, id: string) {
  const a = rotXZ(lx0, lz0, w, d, facing);
  const b = rotXZ(lx1, lz1, w, d, facing);
  fillBox(
    dim,
    { x: origin.x + Math.min(a.x, b.x), y: y0, z: origin.z + Math.min(a.z, b.z) },
    { x: origin.x + Math.max(a.x, b.x), y: y1, z: origin.z + Math.max(a.z, b.z) },
    id
  );
}
function setLocal(dim: Dimension, origin: Vector3, w: number, d: number, facing: 0 | 1 | 2 | 3, lx: number, lz: number, y: number, id: string) {
  const p = rotXZ(lx, lz, w, d, facing);
  try {
    dim.setBlockType({ x: origin.x + p.x, y, z: origin.z + p.z }, id);
  } catch {}
}
/** escolhe o facing (porta na aresta lz=0) para a porta apontar para o centro da vila */
function facingTowardCenter(dx: number, dz: number): 0 | 1 | 2 | 3 {
  if (Math.abs(dz) >= Math.abs(dx)) return dz < 0 ? 2 : 0;
  return dx > 0 ? 1 : 3;
}

function placeChest(dim: Dimension, pos: Vector3, items: [string, number][], r: ReturnType<typeof rng>) {
  try {
    dim.setBlockType(pos, "minecraft:chest");
    const inv = dim.getBlock(pos)?.getComponent("minecraft:inventory")?.container;
    if (!inv) return;
    const slots = [...items];
    for (let i = slots.length - 1; i > 0; i--) {
      const j = r.int(0, i);
      [slots[i], slots[j]] = [slots[j], slots[i]];
    }
    let slot = 0;
    for (const [id, amt] of slots) {
      try {
        inv.setItem(slot++, new ItemStack(id, amt));
      } catch {}
    }
  } catch {}
}
function trySet(dim: Dimension, pos: Vector3, id: string) {
  try {
    dim.setBlockType(pos, id);
  } catch {}
}
function trySpawn(dim: Dimension, id: string, pos: Vector3) {
  try {
    dim.spawnEntity(id, pos);
  } catch {}
}

/** caminho de terra batida em linha reta entre dois pontos, na altura y */
function* path(dim: Dimension, a: Vector3, b: Vector3, y: number, surface = "minecraft:dirt_path"): Generator<void, void, void> {
  const steps = Math.max(1, Math.round(Math.hypot(b.x - a.x, b.z - a.z)));
  for (let i = 0; i <= steps; i++) {
    const x = Math.round(a.x + ((b.x - a.x) * i) / steps);
    const z = Math.round(a.z + ((b.z - a.z) * i) / steps);
    trySet(dim, { x, y, z }, surface);
    if (i % 6 === 0) yield;
  }
}

// =========================================================================================
// HERDEIROS — "Vau de Pedra": pedra+madeira, forja-moinho, celeiro, estábulo, portão/torre.
// =========================================================================================
const HERD_WALL = "minecraft:oak_planks";
const HERD_FLOOR = "minecraft:stone_bricks";
const HERD_ROOF = "minecraft:spruce_slab";
const HERD_WINDOW = "minecraft:iron_bars";

function* herdeiroInteriorBase(dim: Dimension, origin: Vector3, w: number, d: number, facing: 0 | 1 | 2 | 3, h: number, r: ReturnType<typeof rng>) {
  // casco: fundação, paredes ocas, telhado, porta, janelas, 1 ponto de luz interno (sem mobs)
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y, origin.y, "minecraft:cobblestone");
  yield;
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + 1, origin.y + h, HERD_WALL);
  fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, origin.y + 1, origin.y + h - 1, "minecraft:air");
  yield;
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + h + 1, origin.y + h + 1, HERD_ROOF);
  yield;
  const midX = Math.floor(w / 2);
  setLocal(dim, origin, w, d, facing, midX, 0, origin.y + 1, "minecraft:air");
  setLocal(dim, origin, w, d, facing, midX, 0, origin.y + 2, "minecraft:air");
  setLocal(dim, origin, w, d, facing, midX, 0, origin.y + 3, "minecraft:lantern");
  setLocal(dim, origin, w, d, facing, 1, Math.floor(d / 2), origin.y + 2, HERD_WINDOW);
  setLocal(dim, origin, w, d, facing, w - 2, Math.floor(d / 2), origin.y + 2, HERD_WINDOW);
  setLocal(dim, origin, w, d, facing, midX, d - 2, origin.y + 2, "minecraft:lantern");
  yield;
}

function registerHerdeiroCasa(id: string, variant: "mestre" | "guarda" | "morador") {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 4,
    build: function* (dim, origin, facing) {
      const w = 7,
        d = 7,
        h = 4;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* herdeiroInteriorBase(dim, origin, w, d, facing, h, r);
      const bedId = variant === "guarda" ? "minecraft:red_bed" : variant === "mestre" ? "minecraft:blue_bed" : "minecraft:white_bed";
      setLocal(dim, origin, w, d, facing, 2, 4, origin.y + 1, bedId);
      setLocal(dim, origin, w, d, facing, 2, 5, origin.y + 1, bedId);
      if (variant === "mestre") {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:cartography_table");
        setLocal(dim, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim, origin, w, d, facing, 5, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:paper", 6],
          ["minecraft:compass", 1],
          ["fendas:pergaminho", 1],
        ], r);
      } else if (variant === "guarda") {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:crafting_table");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:arrow", 12],
          ["minecraft:bread", 4],
          ["minecraft:iron_ingot", 2],
        ], r);
      } else {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:furnace");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:barrel");
        setLocal(dim, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(4, 5, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(4, 5, w, d, facing).z }, [
          ["minecraft:bread", 6],
          ["minecraft:wheat", 4],
          ["minecraft:wheat_seeds", 6],
        ], r);
      }
      yield;
    },
  });
}
registerHerdeiroCasa("herdeiro_casa_mestre", "mestre");
registerHerdeiroCasa("herdeiro_casa_guarda", "guarda");
registerHerdeiroCasa("herdeiro_casa_morador", "morador");

/** landmark: Forja-Moinho, 2 andares (térreo = ferraria, 1º andar = moinho) */
registerBuilding({
  id: "herdeiro_forja_moinho",
  w: 7,
  d: 7,
  h: 9,
  build: function* (dim, origin, facing) {
    const w = 7,
      d = 7;
    const y0 = origin.y;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:stone_bricks");
    yield;
    // térreo (ferraria): paredes de cobblestone/cracked stone bricks
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + 4, "minecraft:cobblestone");
    fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + 3, "minecraft:air");
    yield;
    // piso do 1º andar com buraco de escada
    fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 4, y0 + 4, "minecraft:oak_planks");
    setLocal(dim, origin, w, d, facing, 1, 1, y0 + 4, "minecraft:air");
    for (let i = 1; i <= 3; i++) setLocal(dim, origin, w, d, facing, 1, 1, y0 + i, "minecraft:ladder");
    yield;
    // 1º andar (moinho): paredes de madeira
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 5, y0 + 8, "minecraft:oak_planks");
    fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 5, y0 + 7, "minecraft:air");
    yield;
    // telhado
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 9, y0 + 9, "minecraft:cobblestone_wall");
    yield;
    // porta térreo + lanternas externas
    const midX = Math.floor(w / 2);
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:air");
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 3, "minecraft:lantern");
    setLocal(dim, origin, w, d, facing, 1, 3, y0 + 2, HERD_WINDOW);
    setLocal(dim, origin, w, d, facing, w - 2, 3, y0 + 2, HERD_WINDOW);
    // interior ferraria (longe da porta, lz=4)
    setLocal(dim, origin, w, d, facing, 2, 4, y0 + 1, "minecraft:furnace");
    setLocal(dim, origin, w, d, facing, 3, 4, y0 + 1, "minecraft:anvil");
    setLocal(dim, origin, w, d, facing, 1, 4, y0 + 1, "minecraft:smoker");
    setLocal(dim, origin, w, d, facing, 4, 4, y0 + 1, "minecraft:lantern");
    setLocal(dim, origin, w, d, facing, 5, 1, y0 + 1, "minecraft:chest");
    const r = rng(hashStr(`${origin.x},${origin.z}:forja`));
    placeChest(dim, { x: origin.x + rotXZ(5, 1, w, d, facing).x, y: y0 + 1, z: origin.z + rotXZ(5, 1, w, d, facing).z }, [
      ["minecraft:iron_ingot", 4],
      ["minecraft:coal", 6],
      ["minecraft:iron_sword", 1],
    ], r);
    // chaminé
    for (let dy = 5; dy <= 10; dy++) setLocal(dim, origin, w, d, facing, w - 2, d - 2, y0 + dy, "minecraft:cobblestone");
    yield;
    // interior moinho (1º andar): mesa de trabalho + janela
    setLocal(dim, origin, w, d, facing, 3, 3, y0 + 5, "minecraft:crafting_table");
    setLocal(dim, origin, w, d, facing, 2, 3, y0 + 6, "minecraft:lantern");
    // pás do moinho no telhado (4 lados, fence+trapdoor = pás decorativas)
    for (const [lx, lz] of [
      [midX, -1],
      [midX, d],
      [-1, midX],
      [w, midX],
    ] as const) {
      setLocal(dim, origin, w, d, facing, lx, lz, y0 + 9, "minecraft:oak_fence");
      setLocal(dim, origin, w, d, facing, lx, lz, y0 + 10, "minecraft:oak_trapdoor");
    }
    yield;
  },
});

/** celeiro: hay_block + oak_log, chest de grãos */
registerBuilding({
  id: "herdeiro_celeiro",
  w: 6,
  d: 5,
  h: 5,
  build: function* (dim, origin, facing) {
    const w = 6,
      d = 5,
      h = 5;
    const y0 = origin.y;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:oak_planks");
    yield;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + h, "minecraft:hay_block");
    fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + h - 1, "minecraft:air");
    // vigas de canto
    for (const [lx, lz] of [
      [0, 0],
      [w - 1, 0],
      [0, d - 1],
      [w - 1, d - 1],
    ] as const)
      fillLocal(dim, origin, w, d, facing, lx, lz, lx, lz, y0 + 1, y0 + h, "minecraft:oak_log");
    yield;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + h + 1, y0 + h + 1, "minecraft:spruce_slab");
    yield;
    const midX = Math.floor(w / 2);
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:air");
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 3, "minecraft:lantern");
    setLocal(dim, origin, w, d, facing, 1, d - 2, y0 + 1, "minecraft:hay_block");
    setLocal(dim, origin, w, d, facing, w - 2, d - 2, y0 + 1, "minecraft:lantern");
    setLocal(dim, origin, w, d, facing, 1, d - 2, y0 + 2, "minecraft:chest");
    const r = rng(hashStr(`${origin.x},${origin.z}:celeiro`));
    placeChest(dim, { x: origin.x + rotXZ(1, d - 2, w, d, facing).x, y: y0 + 2, z: origin.z + rotXZ(1, d - 2, w, d, facing).z }, [
      ["minecraft:wheat", 10],
      ["minecraft:hay_block", 2],
    ], r);
    yield;
  },
});

/** estábulo: cercado aberto com 1-2 cavalos e cocheira coberta */
registerBuilding({
  id: "herdeiro_estabulo",
  w: 7,
  d: 5,
  h: 3,
  build: function* (dim, origin, facing) {
    const w = 7,
      d = 5,
      h = 3;
    const y0 = origin.y;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:coarse_dirt");
    yield;
    // cerca ao redor, com portão na aresta da porta
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, 0, y0 + 1, y0 + 1, "minecraft:oak_fence");
    fillLocal(dim, origin, w, d, facing, 0, d - 1, w - 1, d - 1, y0 + 1, y0 + 1, "minecraft:oak_fence");
    fillLocal(dim, origin, w, d, facing, 0, 0, 0, d - 1, y0 + 1, y0 + 1, "minecraft:oak_fence");
    fillLocal(dim, origin, w, d, facing, w - 1, 0, w - 1, d - 1, y0 + 1, y0 + 1, "minecraft:oak_fence");
    const midX = Math.floor(w / 2);
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:oak_fence_gate");
    yield;
    // cocheira coberta no fundo
    fillLocal(dim, origin, w, d, facing, 1, d - 2, w - 2, d - 2, y0 + h, y0 + h, HERD_ROOF);
    setLocal(dim, origin, w, d, facing, 1, d - 2, y0 + 1, "minecraft:hay_block");
    setLocal(dim, origin, w, d, facing, w - 2, d - 2, y0 + 1, "minecraft:hay_block");
    setLocal(dim, origin, w, d, facing, midX, d - 2, y0 + 1, "minecraft:lantern");
    yield;
    const r = rng(hashStr(`${origin.x},${origin.z}:estabulo`));
    const horses = r.int(1, 2);
    for (let i = 0; i < horses; i++) {
      const p = rotXZ(2 + i * 2, 2, w, d, facing);
      trySpawn(dim, "minecraft:horse", { x: origin.x + p.x + 0.5, y: y0 + 1, z: origin.z + p.z + 0.5 });
    }
    yield;
  },
});

/** poço central: decoração, não landmark */
registerBuilding({
  id: "herdeiro_poco",
  w: 5,
  d: 5,
  h: 1,
  build: function* (dim, origin, facing) {
    const w = 5,
      d = 5;
    const { x: x0, y: y0, z: z0 } = origin;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:cobblestone");
    yield;
    fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0, y0 - 2, "minecraft:water");
    yield;
    fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + 1, "minecraft:cobblestone_wall");
    setLocal(dim, origin, w, d, facing, 2, 2, y0 + 1, "minecraft:cobblestone_wall");
    setLocal(dim, origin, w, d, facing, 2, 2, y0 + 2, "minecraft:lantern");
    void x0;
    void z0;
    yield;
  },
});

/** portão norte com torre de vigia e quadro de missões */
registerBuilding({
  id: "herdeiro_portao",
  w: 7,
  d: 3,
  h: 7,
  build: function* (dim, origin, facing) {
    const w = 7,
      d = 3,
      h = 7;
    const y0 = origin.y;
    // muretas dos dois lados do caminho (deixa um vão de 3 no meio para o caminho passar)
    fillLocal(dim, origin, w, d, facing, 0, 0, 1, d - 1, y0 + 1, y0 + 3, "minecraft:cobblestone_wall");
    fillLocal(dim, origin, w, d, facing, w - 2, 0, w - 1, d - 1, y0 + 1, y0 + 3, "minecraft:cobblestone_wall");
    setLocal(dim, origin, w, d, facing, 0, Math.floor(d / 2), y0 + 4, "minecraft:lantern");
    setLocal(dim, origin, w, d, facing, w - 1, Math.floor(d / 2), y0 + 4, "minecraft:lantern");
    yield;
    // torre de vigia (lado oeste do portão)
    fillLocal(dim, origin, w, d, facing, 0, 0, 2, 2, y0 + 1, y0 + h, "minecraft:cobblestone");
    fillLocal(dim, origin, w, d, facing, 1, 1, 1, 1, y0 + 1, y0 + h - 1, "minecraft:air");
    for (let i = 1; i < h - 1; i++) setLocal(dim, origin, w, d, facing, 1, 1, y0 + i, "minecraft:ladder");
    fillLocal(dim, origin, w, d, facing, 0, 0, 2, 2, y0 + h + 1, y0 + h + 1, "minecraft:cobblestone_wall");
    setLocal(dim, origin, w, d, facing, 1, 1, y0 + h + 2, "minecraft:lantern");
    yield;
    // quadro de avisos junto ao portão (placa + moldura)
    setLocal(dim, origin, w, d, facing, 3, 0, y0 + 1, "minecraft:oak_planks");
    setLocal(dim, origin, w, d, facing, 3, 0, y0 + 2, "minecraft:oak_sign");
    yield;
  },
});

/** barraca de mercado junto à praça */
registerBuilding({
  id: "herdeiro_mercado",
  w: 5,
  d: 3,
  h: 3,
  build: function* (dim, origin, facing) {
    const w = 5,
      d = 3;
    const y0 = origin.y;
    for (const [lx, lz] of [
      [0, 0],
      [w - 1, 0],
      [0, d - 1],
      [w - 1, d - 1],
    ] as const)
      fillLocal(dim, origin, w, d, facing, lx, lz, lx, lz, y0 + 1, y0 + 3, "minecraft:oak_fence");
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 4, y0 + 4, "minecraft:spruce_stairs");
    setLocal(dim, origin, w, d, facing, 1, 1, y0 + 1, "minecraft:barrel");
    setLocal(dim, origin, w, d, facing, 3, 1, y0 + 1, "minecraft:barrel");
    setLocal(dim, origin, w, d, facing, 2, 1, y0 + 1, "minecraft:crafting_table");
    setLocal(dim, origin, w, d, facing, 2, 1, y0 + 3, "minecraft:lantern");
    yield;
  },
});

// =========================================================================================
// FEÉRICOS — "Clareira do Orvalho Eterno": cogumelos gigantes ocos, luz fria orgânica.
// =========================================================================================
function* feericoCogumeloShell(dim: Dimension, origin: Vector3, w: number, d: number, facing: 0 | 1 | 2 | 3, capH: number, r: ReturnType<typeof rng>) {
  const y0 = origin.y;
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:mycelium");
  yield;
  const cap = r.chance(0.5) ? "minecraft:red_mushroom_block" : "minecraft:brown_mushroom_block";
  fillLocal(dim, origin, w, d, facing, 2, 2, w - 3, d - 3, y0 + 1, y0 + capH - 2, "minecraft:mushroom_stem");
  fillLocal(dim, origin, w, d, facing, 3, 3, w - 4, d - 4, y0 + 1, y0 + capH - 2, "minecraft:air");
  yield;
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + capH - 1, y0 + capH + 1, cap);
  fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + capH - 1, y0 + capH, "minecraft:air");
  yield;
  // porta baixa (1 bloco só — reforça a escala pequena, jogador precisa agachar)
  const midX = Math.floor(w / 2);
  setLocal(dim, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
  setLocal(dim, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:shroomlight");
  fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0, y0, "minecraft:moss_carpet");
  yield;
}

function registerFeericoCabana(id: string, role: "mestre" | "missoes" | "morador" | "guarda") {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 6,
    build: function* (dim, origin, facing) {
      const w = 7,
        d = 7;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* feericoCogumeloShell(dim, origin, w, d, facing, 5, r);
      setLocal(dim, origin, w, d, facing, 2, 4, origin.y + 1, "minecraft:shroomlight");
      if (role === "mestre") {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:lectern");
        setLocal(dim, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim, origin, w, d, facing, 2, 5, origin.y + 1, "minecraft:white_bed");
        setLocal(dim, origin, w, d, facing, 2, 4, origin.y + 1, "minecraft:white_bed");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:glow_berries", 6],
          ["fendas:pergaminho", 1],
        ], r);
      } else if (role === "missoes") {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:loom");
        setLocal(dim, origin, w, d, facing, 2, 5, origin.y + 1, "minecraft:pink_bed");
        setLocal(dim, origin, w, d, facing, 2, 4, origin.y + 1, "minecraft:pink_bed");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:string", 6],
          ["fendas:pena_celeste", 3],
        ], r);
      } else if (role === "guarda") {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:lime_bed");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:arrow", 8],
          ["minecraft:sweet_berries", 4],
        ], r);
      } else {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:green_bed");
        setLocal(dim, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:green_bed");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:glow_berries", 4],
          ["minecraft:moss_block", 4],
        ], r);
      }
      yield;
    },
  });
}
registerFeericoCabana("feerico_cabana_mestre", "mestre");
registerFeericoCabana("feerico_cabana_missoes", "missoes");
registerFeericoCabana("feerico_cabana_morador", "morador");
registerFeericoCabana("feerico_cabana_guarda", "guarda");

/** landmark: Cogumelo-Trono — maior cogumelo da vila, mesa de favores + anel de luz no topo */
registerBuilding({
  id: "feerico_trono",
  w: 11,
  d: 11,
  h: 8,
  build: function* (dim, origin, facing) {
    const w = 11,
      d = 11;
    const r = rng(hashStr(`${origin.x},${origin.z}:trono`));
    yield* feericoCogumeloShell(dim, origin, w, d, facing, 7, r);
    // mesa de negociação no centro
    const cx = Math.floor(w / 2),
      cz = Math.floor(d / 2);
    setLocal(dim, origin, w, d, facing, cx, cz, origin.y + 1, "minecraft:barrel");
    setLocal(dim, origin, w, d, facing, cx - 1, cz, origin.y + 1, "minecraft:moss_carpet");
    setLocal(dim, origin, w, d, facing, cx + 1, cz, origin.y + 1, "minecraft:moss_carpet");
    setLocal(dim, origin, w, d, facing, cx, cz, origin.y + 2, "minecraft:lectern");
    setLocal(dim, origin, w, d, facing, cx + 2, cz, origin.y + 1, "minecraft:chest");
    placeChest(dim, { x: origin.x + rotXZ(cx + 2, cz, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(cx + 2, cz, w, d, facing).z }, [
      ["fendas:pena_celeste", 6],
      ["minecraft:glow_berries", 8],
      ["minecraft:emerald", 2],
    ], r);
    yield;
    // anel de luz no topo (shroomlight + sea_pickle alternados)
    const topY = origin.y + 8;
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * Math.PI * 2;
      const lx = Math.round(cx + Math.cos(a) * (w / 2 - 1));
      const lz = Math.round(cz + Math.sin(a) * (d / 2 - 1));
      setLocal(dim, origin, w, d, facing, lx, lz, topY, i % 2 === 0 ? "minecraft:shroomlight" : "minecraft:sea_pickle");
      if (i % 6 === 0) yield;
    }
    yield;
  },
});

/** jardim de orvalho: poças de dripstone + lily pad + flores */
registerBuilding({
  id: "feerico_jardim",
  w: 7,
  d: 7,
  h: 1,
  build: function* (dim, origin, facing) {
    const w = 7,
      d = 7;
    const y0 = origin.y;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:moss_block");
    yield;
    fillLocal(dim, origin, w, d, facing, 2, 2, w - 3, d - 3, y0, y0, "minecraft:water");
    setLocal(dim, origin, w, d, facing, 3, 3, y0 + 1, "minecraft:lily_pad");
    setLocal(dim, origin, w, d, facing, 2, 3, y0 + 1, "minecraft:pointed_dripstone");
    setLocal(dim, origin, w, d, facing, 4, 2, y0 + 1, "minecraft:pointed_dripstone");
    const r = rng(hashStr(`${origin.x},${origin.z}:jardim`));
    const flowers = ["minecraft:allium", "minecraft:cornflower", "minecraft:pink_petals", "minecraft:azure_bluet"];
    for (let i = 0; i < 10; i++) {
      setLocal(dim, origin, w, d, facing, r.int(0, w - 1), r.int(0, d - 1), y0 + 1, r.pick(flowers));
      if (i % 4 === 0) yield;
    }
    setLocal(dim, origin, w, d, facing, 0, 0, y0 + 1, "minecraft:flowering_azalea_leaves");
    setLocal(dim, origin, w, d, facing, w - 1, d - 1, y0 + 1, "minecraft:flowering_azalea_leaves");
    yield;
  },
});

/** posto da entrada (guarda) */
registerBuilding({
  id: "feerico_guardposto",
  w: 5,
  d: 5,
  h: 4,
  build: function* (dim, origin, facing) {
    const w = 5,
      d = 5;
    const r = rng(hashStr(`${origin.x},${origin.z}:guardposto`));
    yield* feericoCogumeloShell(dim, origin, w, d, facing, 4, r);
    setLocal(dim, origin, w, d, facing, 2, 3, origin.y + 1, "minecraft:shroomlight");
    yield;
  },
});

// =========================================================================================
// SHADAR — "Enclave das Torres Baixas": blackstone/deepslate, luz fria escassa (soul_lantern),
// mercado noturno = único cluster de luz, ametistas na gruta junto à torre.
// =========================================================================================
const SHA_WALL = "minecraft:polished_blackstone";
const SHA_WALL2 = "minecraft:blackstone";
const SHA_FLOOR = "minecraft:cracked_deepslate_bricks";
const SHA_ROOF = "minecraft:polished_blackstone_brick_slab";
const SHA_WINDOW = "minecraft:tinted_glass";
const SHA_LIGHT = "minecraft:soul_lantern";

function* shadarShell(dim: Dimension, origin: Vector3, w: number, d: number, facing: 0 | 1 | 2 | 3, h: number): Generator<void, void, void> {
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y, origin.y, SHA_FLOOR);
  yield;
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + 1, origin.y + h, SHA_WALL);
  fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, origin.y + 1, origin.y + h - 1, "minecraft:air");
  yield;
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + h + 1, origin.y + h + 1, SHA_ROOF);
  yield;
  const midX = Math.floor(w / 2);
  setLocal(dim, origin, w, d, facing, midX, 0, origin.y + 1, "minecraft:air");
  setLocal(dim, origin, w, d, facing, midX, 0, origin.y + 2, "minecraft:air");
  // luz deliberadamente escassa: só a porta e o fundo, nunca as paredes externas (soul = frio)
  setLocal(dim, origin, w, d, facing, midX, d - 2, origin.y + 2, SHA_LIGHT);
  setLocal(dim, origin, w, d, facing, 1, Math.floor(d / 2), origin.y + 2, SHA_WINDOW);
  setLocal(dim, origin, w, d, facing, w - 2, Math.floor(d / 2), origin.y + 2, SHA_WINDOW);
  yield;
}

function registerShadarCasa(id: string, variant: "mestre" | "guarda" | "morador1" | "morador2") {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 4,
    build: function* (dim, origin, facing) {
      const w = 7,
        d = 7,
        h = 4;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* shadarShell(dim, origin, w, d, facing, h);
      setLocal(dim, origin, w, d, facing, 2, 4, origin.y + 1, "minecraft:black_bed");
      setLocal(dim, origin, w, d, facing, 2, 5, origin.y + 1, "minecraft:black_bed");
      if (variant === "mestre") {
        // Ithrae, Caçador de Ecos: capa fechada, adagas — mesa de mapas sombrios
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:cartography_table");
        setLocal(dim, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:chain");
        setLocal(dim, origin, w, d, facing, 5, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:amethyst_shard", 4],
          ["fendas:pergaminho", 1],
        ], r);
      } else if (variant === "guarda") {
        // Kaelan, Guardião do Enclave
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:cobbled_deepslate_wall");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:arrow", 10],
          ["minecraft:iron_ingot", 3],
        ], r);
      } else {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, variant === "morador1" ? "minecraft:cauldron" : "minecraft:loom");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:string", 4],
          ["minecraft:chain", 3],
        ], r);
      }
      yield;
    },
  });
}
registerShadarCasa("shadar_casa_mestre", "mestre");
registerShadarCasa("shadar_casa_guarda", "guarda");
registerShadarCasa("shadar_casa_morador1", "morador1");
registerShadarCasa("shadar_casa_morador2", "morador2");

/** landmark: Torre do Véu — a mais alta do enclave, farol de soul_lantern visível à noite */
registerBuilding({
  id: "shadar_torre_veu",
  w: 7,
  d: 7,
  h: 13,
  build: function* (dim, origin, facing) {
    const w = 7,
      d = 7,
      h = 13;
    const y0 = origin.y;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, SHA_FLOOR);
    yield;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + h, SHA_WALL2);
    fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + h - 1, "minecraft:air");
    yield;
    const midX = Math.floor(w / 2);
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:air");
    for (let i = 1; i <= h - 2; i++) setLocal(dim, origin, w, d, facing, 1, 1, y0 + i, "minecraft:ladder");
    setLocal(dim, origin, w, d, facing, midX, d - 2, y0 + 2, SHA_LIGHT);
    setLocal(dim, origin, w, d, facing, 1, 3, y0 + 3, SHA_WINDOW);
    setLocal(dim, origin, w, d, facing, w - 2, 3, y0 + 3, SHA_WINDOW);
    yield;
    // correntes decorativas descendo pelas faces externas
    for (const [lx, lz] of [[0, 3], [w - 1, 3], [3, 0], [3, d - 1]] as const) {
      for (let dy = 2; dy <= h - 2; dy += 3) setLocal(dim, origin, w, d, facing, lx, lz, y0 + dy, "minecraft:chain");
    }
    yield;
    // teto + farol da torre (único ponto de luz visível de longe)
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + h + 1, y0 + h + 1, "minecraft:polished_blackstone_bricks");
    setLocal(dim, origin, w, d, facing, midX, Math.floor(d / 2), y0 + h + 2, "minecraft:crying_obsidian");
    setLocal(dim, origin, w, d, facing, midX, Math.floor(d / 2), y0 + h + 3, SHA_LIGHT);
    setLocal(dim, origin, w, d, facing, midX, Math.floor(d / 2), y0 + h + 4, SHA_LIGHT);
    const r = rng(hashStr(`${origin.x},${origin.z}:torre_veu`));
    setLocal(dim, origin, w, d, facing, midX, 4, y0 + 1, "minecraft:lectern");
    setLocal(dim, origin, w, d, facing, midX - 1, 4, y0 + 1, "minecraft:chest");
    placeChest(dim, { x: origin.x + rotXZ(midX - 1, 4, w, d, facing).x, y: y0 + 1, z: origin.z + rotXZ(midX - 1, 4, w, d, facing).z }, [
      ["minecraft:ender_pearl", 2],
      ["minecraft:echo_shard", 1],
      ["fendas:pergaminho", 1],
    ], r);
    yield;
  },
});

/** mercado noturno — único cluster de luz simultânea da vila, barracas + ametista */
registerBuilding({
  id: "shadar_mercado",
  w: 7,
  d: 5,
  h: 4,
  build: function* (dim, origin, facing) {
    const w = 7,
      d = 5;
    const y0 = origin.y;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, SHA_FLOOR);
    yield;
    for (const [lx, lz] of [[0, 0], [w - 1, 0], [0, d - 1], [w - 1, d - 1]] as const)
      fillLocal(dim, origin, w, d, facing, lx, lz, lx, lz, y0 + 1, y0 + 3, "minecraft:polished_blackstone_bricks");
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 4, y0 + 4, SHA_ROOF);
    setLocal(dim, origin, w, d, facing, 1, 1, y0 + 1, "minecraft:barrel");
    setLocal(dim, origin, w, d, facing, 5, 1, y0 + 1, "minecraft:barrel");
    setLocal(dim, origin, w, d, facing, 3, 1, y0 + 1, "minecraft:budding_amethyst");
    setLocal(dim, origin, w, d, facing, 3, 2, y0 + 1, "minecraft:amethyst_cluster");
    setLocal(dim, origin, w, d, facing, 2, 2, y0 + 2, SHA_LIGHT);
    setLocal(dim, origin, w, d, facing, 4, 2, y0 + 2, SHA_LIGHT);
    setLocal(dim, origin, w, d, facing, 3, 3, y0 + 2, "minecraft:amethyst_block");
    yield;
  },
});

/** posto de missões (Moriel, Arauto de Dívidas) junto a um sino-corrente */
registerBuilding({
  id: "shadar_posto_missoes",
  w: 5,
  d: 3,
  h: 4,
  build: function* (dim, origin, facing) {
    const w = 5,
      d = 3;
    const y0 = origin.y;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, SHA_FLOOR);
    for (const [lx, lz] of [[0, 0], [w - 1, 0]] as const) fillLocal(dim, origin, w, d, facing, lx, lz, lx, lz, y0 + 1, y0 + 3, SHA_WALL2);
    setLocal(dim, origin, w, d, facing, 2, 0, y0 + 1, "minecraft:oak_sign");
    setLocal(dim, origin, w, d, facing, 2, 1, y0 + 3, "minecraft:chain");
    setLocal(dim, origin, w, d, facing, 2, 1, y0 + 2, "minecraft:chain");
    setLocal(dim, origin, w, d, facing, 2, 1, y0 + 1, SHA_LIGHT);
    yield;
  },
});

/** gruta de ametista — decorativa, junto à torre, reforça "procurar o enclave pela luz" */
registerBuilding({
  id: "shadar_gruta",
  w: 7,
  d: 5,
  h: 4,
  build: function* (dim, origin, facing) {
    const w = 7,
      d = 5;
    const y0 = origin.y;
    const r = rng(hashStr(`${origin.x},${origin.z}:gruta`));
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:deepslate");
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + 3, "minecraft:deepslate_bricks");
    fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + 3, "minecraft:air");
    for (let i = 0; i < 8; i++) {
      setLocal(dim, origin, w, d, facing, r.int(1, w - 2), r.int(1, d - 2), y0 + r.int(1, 2), r.chance(0.5) ? "minecraft:amethyst_cluster" : "minecraft:budding_amethyst");
    }
    setLocal(dim, origin, w, d, facing, Math.floor(w / 2), 0, y0 + 1, "minecraft:air");
    yield;
  },
});

function* shadarDecorate(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const groundY = Math.round(center.y) - 1;
  const r = rng(hashStr(siteId + ":decor"));
  // muralha baixa de blackstone, sem vão simétrico — a vila deve ser "procurada"
  yield* ring(dim, center, groundY + 1, 32, 2, SHA_WALL2, 0, 0);
  yield;
  // correntes entre postes do perímetro (sem luz nenhuma aqui — propositalmente escuro)
  for (let a = 0; a < 360; a += 60) {
    const rad = (a * Math.PI) / 180;
    const x = Math.round(center.x + Math.cos(rad) * 32);
    const z = Math.round(center.z + Math.sin(rad) * 32);
    trySet(dim, { x, y: groundY + 2, z }, "minecraft:chain");
  }
  yield;
  // altar de crying_obsidian perto da torre
  trySet(dim, { x: Math.round(center.x) + 4, y: groundY + 1, z: Math.round(center.z) + 2 }, "minecraft:crying_obsidian");
  for (let i = 0; i < 5; i++) {
    const x = Math.round(center.x) + r.int(-25, 25);
    const z = Math.round(center.z) + r.int(-25, 25);
    trySet(dim, { x, y: groundY + 1, z }, "minecraft:polished_blackstone_wall");
  }
  yield;
}

// =========================================================================================
// MUDAPELE — "Acampamento da Pele-Mãe": orgânico, sem muros/cercas retas, tendas espalhadas,
// fogueiras baixas (nunca luz em postes altos), totem de osso/jungle_log central.
// =========================================================================================
const MUD_WALL = "minecraft:bamboo_planks";
const MUD_POST = "minecraft:mangrove_roots";
const MUD_ROOF = "minecraft:brown_wool";
const MUD_FLOOR = "minecraft:mud";

function* mudapeleTenda(dim: Dimension, origin: Vector3, w: number, d: number, facing: 0 | 1 | 2 | 3, h: number, r: ReturnType<typeof rng>): Generator<void, void, void> {
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y, origin.y, r.chance(0.5) ? MUD_FLOOR : "minecraft:coarse_dirt");
  yield;
  for (const [lx, lz] of [[0, 0], [w - 1, 0], [0, d - 1], [w - 1, d - 1]] as const) fillLocal(dim, origin, w, d, facing, lx, lz, lx, lz, origin.y + 1, origin.y + h, MUD_POST);
  fillLocal(dim, origin, w, d, facing, 1, 0, w - 2, d - 1, origin.y + 1, origin.y + h - 1, MUD_WALL);
  fillLocal(dim, origin, w, d, facing, 0, 1, w - 1, d - 2, origin.y + 1, origin.y + h - 1, MUD_WALL);
  fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, origin.y + 1, origin.y + h - 1, "minecraft:air");
  yield;
  // teto irregular de peles — nunca plano/simétrico
  for (let lx = 0; lx < w; lx++)
    for (let lz = 0; lz < d; lz++) {
      const edge = lx === 0 || lx === w - 1 || lz === 0 || lz === d - 1;
      setLocal(dim, origin, w, d, facing, lx, lz, origin.y + h + (edge ? 0 : (r.chance(0.5) ? 1 : 0)), MUD_ROOF);
    }
  yield;
  const midX = Math.floor(w / 2);
  setLocal(dim, origin, w, d, facing, midX, 0, origin.y + 1, "minecraft:air");
  setLocal(dim, origin, w, d, facing, midX, 0, origin.y + 2, "minecraft:air");
  // luz rasteira — nunca em poste, sempre perto do chão (campfire fora e AO LADO da porta, lantern baixa dentro)
  trySet(dim, { x: origin.x + rotXZ(midX + 2, -2, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(midX + 2, -2, w, d, facing).z }, "minecraft:campfire");
  setLocal(dim, origin, w, d, facing, 1, d - 2, origin.y + 1, "minecraft:lantern");
  yield;
}

function registerMudapeleTenda(id: string, variant: "mercador" | "mestre" | "missoes" | "guarda" | "morador1" | "morador2") {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 4,
    build: function* (dim, origin, facing) {
      const w = 7,
        d = 7,
        h = 4;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* mudapeleTenda(dim, origin, w, d, facing, h, r);
      if (variant === "mercador") {
        // Rauk, Farejador-Chefe
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:barrel");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:leather", 6],
          ["minecraft:bone", 8],
        ], r);
      } else if (variant === "mestre") {
        // Kiva, Xamã de Ossos — cajado, pintura ritual
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:bone_block");
        setLocal(dim, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:lectern");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:bone_meal", 6],
          ["fendas:pergaminho", 1],
        ], r);
      } else if (variant === "missoes") {
        // Garrafunda, Contadora de Histórias
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:composter");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:feather", 6],
          ["minecraft:nautilus_shell", 1],
        ], r);
      } else if (variant === "guarda") {
        // Ossa, Guardiã da Garra
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:bone_block");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:bone", 10],
          ["minecraft:arrow", 8],
        ], r);
      } else {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, variant === "morador1" ? "minecraft:cauldron" : "minecraft:composter");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:leather", 4],
          ["minecraft:sweet_berries", 6],
        ], r);
      }
      yield;
    },
  });
}
registerMudapeleTenda("mudapele_tenda_mercador", "mercador");
registerMudapeleTenda("mudapele_tenda_mestre", "mestre");
registerMudapeleTenda("mudapele_tenda_missoes", "missoes");
registerMudapeleTenda("mudapele_tenda_guarda", "guarda");
registerMudapeleTenda("mudapele_tenda_morador1", "morador1");
registerMudapeleTenda("mudapele_tenda_morador2", "morador2");

/** landmark: Totem da Pele-Mãe — coluna de bone_block + jungle_log, topo varia por seed */
registerBuilding({
  id: "mudapele_totem",
  w: 5,
  d: 5,
  h: 10,
  build: function* (dim, origin, facing) {
    const w = 5,
      d = 5,
      h = 10;
    const r = rng(hashStr(`${origin.x},${origin.z}:totem`));
    const cx = 2,
      cz = 2;
    fillLocal(dim, origin, w, d, facing, cx, cz, cx, cz, origin.y, origin.y + h, r.chance(0.5) ? "minecraft:bone_block" : "minecraft:jungle_log");
    yield;
    // topo sorteado: raposa/lobo (orelhas), urso (garras largas), corvo (penas)
    const theme = r.pick(["raposa", "lobo", "urso", "corvo"] as const);
    if (theme === "corvo") {
      for (const [dx, dz] of [[-1, 0], [1, 0], [0, -1], [0, 1]] as const) setLocal(dim, origin, w, d, facing, cx + dx, cz + dz, origin.y + h, "minecraft:feather");
      setLocal(dim, origin, w, d, facing, cx, cz, origin.y + h + 1, "minecraft:bone_block");
    } else if (theme === "urso") {
      for (const [dx, dz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]] as const) setLocal(dim, origin, w, d, facing, cx + dx, cz + dz, origin.y + h, "minecraft:bone_block");
    } else {
      // raposa/lobo: "chifres/orelhas" de osso nos cantos superiores
      setLocal(dim, origin, w, d, facing, cx - 1, cz, origin.y + h, "minecraft:bone_block");
      setLocal(dim, origin, w, d, facing, cx + 1, cz, origin.y + h, "minecraft:bone_block");
    }
    yield;
    // peles penduradas secando ao redor, chifres/presas decorativos
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      const x = cx + Math.round(Math.cos(a) * 2);
      const z = cz + Math.round(Math.sin(a) * 2);
      if (x >= 0 && x < w && z >= 0 && z < d) setLocal(dim, origin, w, d, facing, x, z, origin.y + 3, r.chance(0.5) ? "minecraft:white_wool" : "minecraft:brown_wool");
    }
    trySet(dim, { x: origin.x + rotXZ(cx, -1, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(cx, -1, w, d, facing).z }, "minecraft:campfire");
    yield;
  },
});

/** curtume: composter + cauldron, sem posto de NPC — decorativo (luz baixa) */
registerBuilding({
  id: "mudapele_curtume",
  w: 5,
  d: 5,
  h: 3,
  build: function* (dim, origin, facing) {
    const w = 5,
      d = 5;
    const y0 = origin.y;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, MUD_FLOOR);
    setLocal(dim, origin, w, d, facing, 1, 1, y0 + 1, "minecraft:composter");
    setLocal(dim, origin, w, d, facing, 3, 1, y0 + 1, "minecraft:cauldron");
    setLocal(dim, origin, w, d, facing, 2, 2, y0 + 1, "minecraft:cauldron");
    trySet(dim, { x: origin.x + rotXZ(2, -1, w, d, facing).x, y: y0 + 1, z: origin.z + rotXZ(2, -1, w, d, facing).z }, "minecraft:campfire");
    yield;
  },
});

// =========================================================================================
// VENTANO — "Postos do Alto Vento": calcite/tuff claro, vertical, pontes de scaffolding/chain
// ligando postos em níveis de altura distintos (vista de baixo para cima).
// =========================================================================================
const VEN_WALL = "minecraft:calcite";
const VEN_WALL2 = "minecraft:tuff_bricks";
const VEN_FLOOR = "minecraft:quartz_bricks";
const VEN_WINDOW = "minecraft:glass";
const VEN_LIGHT = "minecraft:sea_lantern";

function* ventanoShell(dim: Dimension, origin: Vector3, w: number, d: number, facing: 0 | 1 | 2 | 3, h: number): Generator<void, void, void> {
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y, origin.y, VEN_FLOOR);
  yield;
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + 1, origin.y + h, VEN_WALL);
  fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, origin.y + 1, origin.y + h - 1, "minecraft:air");
  yield;
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + h + 1, origin.y + h + 1, "minecraft:tuff_slab");
  yield;
  const midX = Math.floor(w / 2);
  setLocal(dim, origin, w, d, facing, midX, 0, origin.y + 1, "minecraft:air");
  setLocal(dim, origin, w, d, facing, midX, 0, origin.y + 2, "minecraft:air");
  setLocal(dim, origin, w, d, facing, midX, d - 2, origin.y + 2, VEN_LIGHT);
  setLocal(dim, origin, w, d, facing, 1, Math.floor(d / 2), origin.y + 2, VEN_WINDOW);
  setLocal(dim, origin, w, d, facing, w - 2, Math.floor(d / 2), origin.y + 2, VEN_WINDOW);
  yield;
}

function registerVentanoPosto(id: string, variant: "mercador" | "mestre" | "missoes" | "guarda" | "morador1" | "morador2") {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 4,
    build: function* (dim, origin, facing) {
      const w = 7,
        d = 7,
        h = 4;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* ventanoShell(dim, origin, w, d, facing, h);
      setLocal(dim, origin, w, d, facing, 2, 4, origin.y + 1, "minecraft:white_bed");
      setLocal(dim, origin, w, d, facing, 2, 5, origin.y + 1, "minecraft:white_bed");
      if (variant === "mercador") {
        // Aerin, Leitor de Correntes
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:copper_block");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:feather", 8],
          ["minecraft:wind_charge", 2],
        ], r);
      } else if (variant === "mestre") {
        // Ciro, Piloto de Rajadas
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:lectern");
        setLocal(dim, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:wind_charge", 4],
          ["fendas:pergaminho", 1],
        ], r);
      } else if (variant === "missoes") {
        // Halina, Sineira
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:bell");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:copper_ingot", 4],
          ["minecraft:feather", 4],
        ], r);
      } else if (variant === "guarda") {
        // Isaura, Vigia do Alto
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:lightning_rod");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:arrow", 10],
          ["minecraft:wind_charge", 2],
        ], r);
      } else {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:loom");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:feather", 10],
        ], r);
      }
      yield;
    },
  });
}
registerVentanoPosto("ventano_posto_mercador", "mercador");
registerVentanoPosto("ventano_posto_mestre", "mestre");
registerVentanoPosto("ventano_posto_missoes", "missoes");
registerVentanoPosto("ventano_posto_guarda", "guarda");
registerVentanoPosto("ventano_posto_morador1", "morador1");
registerVentanoPosto("ventano_posto_morador2", "morador2");

/** landmark: Observatório de Correntes — torre mais alta, anel de lightning_rod+copper no topo */
registerBuilding({
  id: "ventano_observatorio",
  w: 7,
  d: 7,
  h: 14,
  build: function* (dim, origin, facing) {
    const w = 7,
      d = 7,
      h = 14;
    const y0 = origin.y;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, VEN_FLOOR);
    yield;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + h, VEN_WALL2);
    fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + h - 1, "minecraft:air");
    yield;
    const midX = Math.floor(w / 2);
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:air");
    for (let i = 1; i <= h - 2; i++) setLocal(dim, origin, w, d, facing, 1, 1, y0 + i, "minecraft:ladder");
    setLocal(dim, origin, w, d, facing, midX, d - 2, y0 + 2, VEN_LIGHT);
    setLocal(dim, origin, w, d, facing, 1, 3, y0 + 4, VEN_WINDOW);
    setLocal(dim, origin, w, d, facing, w - 2, 3, y0 + 4, VEN_WINDOW);
    yield;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + h + 1, y0 + h + 1, "minecraft:white_concrete");
    // anel giratório cerimonial: lightning_rod + copper alternados
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      const lx = Math.round(midX + Math.cos(a) * 2.5);
      const lz = Math.round(midX + Math.sin(a) * 2.5);
      if (lx >= 0 && lx < w && lz >= 0 && lz < d) setLocal(dim, origin, w, d, facing, lx, lz, y0 + h + 2, i % 2 === 0 ? "minecraft:lightning_rod" : "minecraft:copper_block");
    }
    setLocal(dim, origin, w, d, facing, midX, midX, y0 + h + 2, "minecraft:lightning_rod");
    setLocal(dim, origin, w, d, facing, midX, midX, y0 + h + 3, "minecraft:end_rod");
    const r = rng(hashStr(`${origin.x},${origin.z}:observatorio`));
    setLocal(dim, origin, w, d, facing, midX, 4, y0 + 1, "minecraft:lectern");
    setLocal(dim, origin, w, d, facing, midX - 1, 4, y0 + 1, "minecraft:chest");
    placeChest(dim, { x: origin.x + rotXZ(midX - 1, 4, w, d, facing).x, y: y0 + 1, z: origin.z + rotXZ(midX - 1, 4, w, d, facing).z }, [
      ["minecraft:wind_charge", 4],
      ["fendas:cristal_brisa", 2],
      ["fendas:pergaminho", 1],
    ], r);
    yield;
  },
});

function* ventanoDecorate(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const groundY = Math.round(center.y) - 1;
  const r = rng(hashStr(siteId + ":decor"));
  // sineiros e bandeirolas no perímetro — vista de baixo para cima
  for (let a = 0; a < 360; a += 40) {
    const rad = (a * Math.PI) / 180;
    const x = Math.round(center.x + Math.cos(rad) * 34);
    const z = Math.round(center.z + Math.sin(rad) * 34);
    trySet(dim, { x, y: groundY + 1, z }, "minecraft:white_concrete");
    trySet(dim, { x, y: groundY + 2, z }, "minecraft:bell");
  }
  yield;
  // pontes de scaffolding/chain ligando os postos elevados ao observatório (visual, em arco)
  for (let i = 0; i < 4; i++) {
    const a = r.next() * Math.PI * 2;
    const rad1 = 12,
      rad2 = 26;
    const steps = 10;
    for (let s = 0; s <= steps; s++) {
      const rr = rad1 + ((rad2 - rad1) * s) / steps;
      const x = Math.round(center.x + Math.cos(a) * rr);
      const z = Math.round(center.z + Math.sin(a) * rr);
      const y = groundY + 5 + Math.round(2 * Math.sin((s / steps) * Math.PI));
      trySet(dim, { x, y, z }, "minecraft:scaffolding");
      if (s % 2 === 0) trySet(dim, { x, y: y + 1, z }, "minecraft:chain");
    }
  }
  yield;
}

// =========================================================================================
// FORJADO — "Oficina de Cobre Viva": gradiente real dos 4 estágios de oxidação do cobre lado
// a lado (identidade da vila), blast_furnace + anel de copper_bulb no landmark.
// =========================================================================================
const FORJ_COPPER_STAGES = ["minecraft:copper_block", "minecraft:exposed_copper", "minecraft:weathered_copper", "minecraft:oxidized_copper"];
const FORJ_FLOOR = "minecraft:cobbled_deepslate";
const FORJ_WINDOW = "minecraft:iron_bars";
const FORJ_LIGHT = "minecraft:lantern";

function* forjadoShell(dim: Dimension, origin: Vector3, w: number, d: number, facing: 0 | 1 | 2 | 3, h: number, stage: number): Generator<void, void, void> {
  const wallId = FORJ_COPPER_STAGES[stage % FORJ_COPPER_STAGES.length];
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y, origin.y, FORJ_FLOOR);
  yield;
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + 1, origin.y + h, wallId);
  fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, origin.y + 1, origin.y + h - 1, "minecraft:air");
  yield;
  fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + h + 1, origin.y + h + 1, "minecraft:cobbled_deepslate_slab");
  yield;
  const midX = Math.floor(w / 2);
  setLocal(dim, origin, w, d, facing, midX, 0, origin.y + 1, "minecraft:air");
  setLocal(dim, origin, w, d, facing, midX, 0, origin.y + 2, "minecraft:air");
  setLocal(dim, origin, w, d, facing, midX, d - 2, origin.y + 2, FORJ_LIGHT);
  setLocal(dim, origin, w, d, facing, 1, Math.floor(d / 2), origin.y + 2, FORJ_WINDOW);
  setLocal(dim, origin, w, d, facing, w - 2, Math.floor(d / 2), origin.y + 2, FORJ_WINDOW);
  // listel de cobre do estágio seguinte na base da porta — o gradiente aparece até nos detalhes
  setLocal(dim, origin, w, d, facing, midX - 1, 0, origin.y + 1, FORJ_COPPER_STAGES[(stage + 1) % 4]);
  setLocal(dim, origin, w, d, facing, midX + 1, 0, origin.y + 1, FORJ_COPPER_STAGES[(stage + 1) % 4]);
  yield;
}

function registerForjadoOficina(id: string, variant: "mercador" | "mestre" | "missoes" | "guarda" | "morador1" | "morador2", stage: number) {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 4,
    build: function* (dim, origin, facing) {
      const w = 7,
        d = 7,
        h = 4;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* forjadoShell(dim, origin, w, d, facing, h, stage);
      if (variant === "mercador") {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:smithing_table");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:copper_ingot", 8],
          ["minecraft:iron_ingot", 4],
        ], r);
      } else if (variant === "mestre") {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:lectern");
        setLocal(dim, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:coal_block", 2],
          ["fendas:pergaminho", 1],
        ], r);
      } else if (variant === "missoes") {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:cartography_table");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:copper_ingot", 6],
          ["minecraft:raw_copper", 6],
        ], r);
      } else if (variant === "guarda") {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:anvil");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:arrow", 10],
          ["minecraft:iron_ingot", 4],
        ], r);
      } else {
        setLocal(dim, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:furnace");
        setLocal(dim, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest(dim, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:raw_copper", 8],
          ["minecraft:coal", 4],
        ], r);
      }
      yield;
    },
  });
}
registerForjadoOficina("forjado_oficina_mercador", "mercador", 0);
registerForjadoOficina("forjado_oficina_mestre", "mestre", 1);
registerForjadoOficina("forjado_oficina_missoes", "missoes", 2);
registerForjadoOficina("forjado_oficina_guarda", "guarda", 3);
registerForjadoOficina("forjado_oficina_morador1", "morador1", 1);
registerForjadoOficina("forjado_oficina_morador2", "morador2", 2);

/** landmark: Coração da Oficina — blast_furnace central + anel de copper_bulb */
registerBuilding({
  id: "forjado_coracao",
  w: 9,
  d: 9,
  h: 6,
  build: function* (dim, origin, facing) {
    const w = 9,
      d = 9,
      h = 6;
    const y0 = origin.y;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, FORJ_FLOOR);
    yield;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + h, "minecraft:copper_block");
    fillLocal(dim, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + h - 1, "minecraft:air");
    yield;
    fillLocal(dim, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + h + 1, y0 + h + 1, "minecraft:oxidized_cut_copper_slab");
    yield;
    const midX = Math.floor(w / 2);
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
    setLocal(dim, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:air");
    setLocal(dim, origin, w, d, facing, midX, midX, y0 + 1, "minecraft:blast_furnace");
    setLocal(dim, origin, w, d, facing, midX, midX, y0 + 2, FORJ_LIGHT);
    setLocal(dim, origin, w, d, facing, 1, midX, y0 + 2, FORJ_WINDOW);
    setLocal(dim, origin, w, d, facing, w - 2, midX, y0 + 2, FORJ_WINDOW);
    yield;
    // anel de copper_bulb ao redor do forno — identidade visual, não precisa estar aceso
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      const lx = Math.round(midX + Math.cos(a) * 3);
      const lz = Math.round(midX + Math.sin(a) * 3);
      if (lx >= 1 && lx < w - 1 && lz >= 1 && lz < d - 1) setLocal(dim, origin, w, d, facing, lx, lz, y0 + 1, "minecraft:copper_bulb");
    }
    const r = rng(hashStr(`${origin.x},${origin.z}:coracao`));
    setLocal(dim, origin, w, d, facing, midX + 2, midX, y0 + 1, "minecraft:chest");
    placeChest(dim, { x: origin.x + rotXZ(midX + 2, midX, w, d, facing).x, y: y0 + 1, z: origin.z + rotXZ(midX + 2, midX, w, d, facing).z }, [
      ["minecraft:copper_ingot", 10],
      ["minecraft:netherite_scrap", 1],
      ["fendas:pergaminho", 1],
    ], r);
    yield;
  },
});

function* forjadoDecorate(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const groundY = Math.round(center.y) - 1;
  const r = rng(hashStr(siteId + ":decor"));
  // gradiente de cobre no chão também — anel com os 4 estágios lado a lado, visível de cima
  for (let ring4 = 0; ring4 < 4; ring4++) {
    yield* ring(dim, center, groundY + 1, 14 + ring4 * 6, 2, FORJ_COPPER_STAGES[ring4], -1, 0);
  }
  yield;
  // minério espalhado perto das cavernas/montanha
  for (let i = 0; i < 8; i++) {
    const a = r.next() * Math.PI * 2;
    const rad = 10 + r.next() * 20;
    const x = Math.round(center.x + Math.cos(a) * rad);
    const z = Math.round(center.z + Math.sin(a) * rad);
    trySet(dim, { x, y: groundY + 1, z }, r.pick(["minecraft:raw_copper_block", "minecraft:copper_ore", "minecraft:deepslate_copper_ore"]));
    if (i % 4 === 0) yield;
  }
  yield;
}

// ---------------- escola favorita de cada raça (para o Mestre vender pergaminhos) ----------------
export const RACE_SCHOOL: Record<string, School> = {
  herdeiro: "tecnica",
  shadar: "encantamento",
  mudapele: "tecnica",
  feerico: "milagre",
  ventano: "feitico",
  forjado: "encantamento",
};

// ---------------- layout da vila ----------------
export type NpcRole = "mercador" | "mestre" | "missoes" | "morador" | "guarda";
interface BuildingPlacement {
  /** id único ou lista de variantes (escolhida por rng determinístico no siteId) */
  buildingId: string | string[];
  dx: number;
  dz: number;
  /** 0..3 fixo, "center" (porta aponta pro centro, default) ou "random" */
  facing?: 0 | 1 | 2 | 3 | "random";
  /** elevação acima do chão nivelado (Ventanos: níveis ligados por pontes/andaimes).
   *  Quando >0, villages.ts ergue pernas de scaffolding sob o prédio até o chão. */
  dy?: number;
}
interface PostDef {
  role: NpcRole;
  dx: number;
  dz: number;
  chainId?: string;
}
export interface VillagePlan {
  raceId: string;
  landmarkBuilding: string;
  buildings: BuildingPlacement[];
  posts: PostDef[];
  footprint?: number;
  biomePrefer?: string[];
  /** vila desenhada inteira em art/vilas (substitui landmark, buildings e decorate) */
  layout?: VilaLayout;
  /** decoração extra (muros, cercas, campos, anel de pedras, árvore ancestral, luzes penduradas...) */
  decorate?: (dim: Dimension, center: Vector3, siteId: string) => Generator<void, void, void>;
  /** partículas ambiente da vila (ver startVillageAmbience) — chamada a cada poucos segundos
   *  quando há jogador a ~64 blocos, 1x por vila viva (não por posto) */
  ambient?: (dim: Dimension, center: Vector3) => void;
}

interface VillagePost {
  tag: string;
  role: NpcRole;
  pos: Vector3;
  name: string;
  chainId?: string;
}
interface VillageRecord {
  id: string;
  raceId: string;
  center: Vector3;
  posts: VillagePost[];
}

function villages(): VillageRecord[] {
  return worldGet<VillageRecord[]>("villages", []);
}
function saveVillages(v: VillageRecord[]) {
  worldSet("villages", v);
}

/** piso livre mais próximo do posto: bloco firme embaixo e 2 de ar, no nível do chão (até +2). Se o posto cai
 *  num móvel ou parede, tenta em volta (até 4 blocos) antes de aceitar algo mais alto. */
function floorAt(dim: Dimension, x: number, z: number, y0: number): Vector3 | undefined {
  const free = (px: number, y: number, pz: number) => {
    const under = dim.getBlock({ x: px, y: y - 1, z: pz });
    return !!under && !under.isAir && !under.isLiquid && !!dim.getBlock({ x: px, y, z: pz })?.isAir && !!dim.getBlock({ x: px, y: y + 1, z: pz })?.isAir;
  };
  const around: [number, number][] = [];
  for (let dx = -4; dx <= 4; dx++) for (let dz = -4; dz <= 4; dz++) around.push([dx, dz]);
  around.sort((m, n) => Math.hypot(...m) - Math.hypot(...n));
  try {
    for (const [dx, dz] of around) for (const y of [y0, y0 + 1, y0 - 1, y0 + 2]) if (free(x + dx, y, z + dz)) return { x: x + dx, y, z: z + dz };
    for (let y = y0 + 3; y <= y0 + 14; y++) if (free(x, y, z)) return { x, y, z };
  } catch {}
  return undefined;
}
/** vilas Mudapele de antes da v0.11.12 têm a fogueira tampando a porta: passa para o lado */
const doorFixed = new Set<string>();
function clearDoorFire(dim: Dimension, pos: Vector3) {
  const x = Math.floor(pos.x), y = Math.floor(pos.y), z = Math.floor(pos.z);
  for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    const b = dim.getBlock({ x: x + dx, y, z: z + dz });
    if (b?.typeId !== "minecraft:campfire") continue;
    b.setType("minecraft:air");
    const to = dim.getBlock({ x: x + dx * 2 - dz * 2, y, z: z + dz * 2 + dx * 2 });
    const under = to?.below(1);
    if (to?.isAir && under && !under.isAir && !under.isLiquid) to.setType("minecraft:campfire");
  }
}
const npcErr = new Set<string>(); // loga cada posto com erro uma vez só
function registerVillageRecord(plan: VillagePlan, center: Vector3, siteId: string) {
  const dim = world.getDimension("overworld");
  const race = RACE_BY_ID.get(plan.raceId)!;
  const r = rng(hashStr(siteId + ":posts"));
  const posts: VillagePost[] = plan.posts.map((p, i) => {
    const x = plan.layout ? Math.floor(center.x + p.dx) : Math.round(center.x + p.dx);
    const z = plan.layout ? Math.floor(center.z + p.dz) : Math.round(center.z + p.dz);
    // v0.11.10: o PISO, não o topo (getTopmostBlock punha mestre/moradores/guarda em cima do telhado).
    // Prédio erguido (postos Ventanos, dy > 0) começa a procurar na altura da plataforma.
    const b = plan.buildings.find((q) => {
      const def = BUILDINGS.get(Array.isArray(q.buildingId) ? q.buildingId[0] : q.buildingId);
      const half = def ? Math.max(def.w, def.d) / 2 + 1 : 4;
      return (q.dy ?? 0) > 0 && Math.abs(q.dx - p.dx) <= half && Math.abs(q.dz - p.dz) <= half;
    });
    const at = floorAt(dim, x, z, Math.round(center.y) + (b?.dy ?? 0)) ?? { x, y: Math.round(center.y), z };
    return { tag: `vila_post:${siteId}:${i}`, role: p.role, pos: { x: at.x + 0.5, y: at.y, z: at.z + 0.5 }, name: r.pick(race.names), chainId: p.chainId };
  });
  const list = villages();
  list.push({ id: siteId, raceId: plan.raceId, center, posts });
  saveVillages(list);
  log(`vila gerada: ${siteId} (${race.name}) @ ${Math.round(center.x)},${Math.round(center.y)},${Math.round(center.z)} — ${posts.length} postos`);
}

/** NPC ao lado da entrada (1 bloco para fora, 1 para o lado), sem tampar a passagem */
function layoutPosts(L: VilaLayout, chainId: string): PostDef[] {
  return L.places
    .filter((p) => p.role)
    .map((p) => ({ role: p.role as NpcRole, ...localToVila(p, Math.floor(p.size[0] / 2) + 1, -1), ...(p.role === "missoes" ? { chainId } : {}) }));
}
function fillChest(dim: Dimension, pos: Vector3, items: [string, number][], r: ReturnType<typeof rng>) {
  try {
    const inv = dim.getBlock(pos)?.getComponent("minecraft:inventory")?.container;
    if (!inv) return log("vila: baú não encontrado", JSON.stringify(pos));
    for (const [id, n] of items) inv.setItem(r.int(0, inv.size - 1), new ItemStack(id, Math.max(1, r.int(Math.ceil(n / 2), n))));
  } catch (e) {
    log("vila: baú falhou", String(e));
  }
}
const VILA_PLANTS: Record<string, [string, number][]> = {
  padrao: [["minecraft:short_grass", 8], ["minecraft:fern", 2]],
  mudapele: [["minecraft:short_grass", 6], ["minecraft:fern", 6], ["minecraft:firefly_bush", 2], ["minecraft:brown_mushroom", 1]],
};
const VILA_LOOT: Record<string, Record<string, [string, number][]>> = {
  mudapele: {
    mercador: [["minecraft:leather", 6], ["minecraft:bone", 8]],
    mestre: [["minecraft:bone_meal", 6], ["fendas:pergaminho", 1]],
    missoes: [["minecraft:feather", 6], ["minecraft:nautilus_shell", 1]],
    guarda: [["minecraft:bone", 10], ["minecraft:arrow", 8]],
    morador: [["minecraft:leather", 4], ["minecraft:sweet_berries", 6]],
  },
};
const VILLAGE_BUILD = new Map<string, { plan: VillagePlan; build: StructureTypeDef["build"] }>();

/** v0.11.13: refaz uma vila já gerada no mesmo lugar com o construtor atual. APAGA tudo dentro do terreno dela
 *  (inclusive o que jogadores construíram ou guardaram): só por comando de admin. */
export async function rebuildVillage(id: string): Promise<boolean> {
  const rec = villages().find((x) => x.id === id);
  const reg = rec && VILLAGE_BUILD.get(rec.raceId);
  if (!rec || !reg) return false;
  const dim = world.getDimension("overworld");
  const c = { x: Math.round(rec.center.x), y: Math.round(rec.center.y), z: Math.round(rec.center.z) };
  const R = reg.plan.footprint ?? 28;
  const ground = c.y - 1;
  const areaId = "fendas_refaz_" + id.replace(/[^a-z0-9]/gi, "_");
  let ok = false;
  await withArea(dim, areaId, { x: c.x - R - 9, y: ground, z: c.z - R - 9 }, { x: c.x + R + 9, y: ground + 40, z: c.z + R + 9 }, async () => {
    for (const p of rec.posts) for (const e of dim.getEntities({ tags: [p.tag] })) e.remove();
    await awaitJob(
      (function* () {
        for (let dx = -R; dx <= R; dx++) {
          const h = Math.floor(Math.sqrt(R * R - dx * dx));
          fillBox(dim, { x: c.x + dx, y: ground + 1, z: c.z - h }, { x: c.x + dx, y: ground + 40, z: c.z + h }, "minecraft:air");
          fillBox(dim, { x: c.x + dx, y: ground, z: c.z - h }, { x: c.x + dx, y: ground, z: c.z + h }, "minecraft:grass_block");
          yield;
        }
        yield* reg.build(dim, rec.center, id);
      })()
    );
    // itens que caem dos baús e plantas removidos aparecem alguns ticks depois da obra
    for (let i = 0; i < 3; i++) {
      await new Promise<void>((r) => system.runTimeout(() => r(), 20));
      for (const e of dim.getEntities({ type: "minecraft:item", location: c, maxDistance: R + 12 })) e.remove();
    }
    saveVillages(villages().filter((x) => x.id !== id));
    registerVillageRecord(reg.plan, rec.center, id);
    ok = true;
  });
  return ok;
}

export function registerVillage(plan: VillagePlan) {
  const def: StructureTypeDef = {
    id: "vila_" + plan.raceId,
    footprint: plan.footprint ?? 28,
    biomePrefer: plan.biomePrefer,
    build: function* (dim, center, siteId) {
      if (plan.layout) {
        const lr = rng(hashStr(siteId + ":layout"));
        yield* buildLayout(dim, center, plan.layout, { seed: hashStr(siteId), rnd: () => lr.next(), plants: VILA_PLANTS[plan.raceId] ?? VILA_PLANTS.padrao, loot: VILA_LOOT[plan.raceId] ?? {}, fillChest: (pos, items) => fillChest(dim, pos, items, lr) });
        return;
      }
      const groundY = Math.round(center.y) - 1;
      const cx = Math.round(center.x);
      const cz = Math.round(center.z);
      const rPick = rng(hashStr(siteId + ":layout"));
      const lm = BUILDINGS.get(plan.landmarkBuilding);
      if (lm) {
        const { w: lw, d: ld } = rotDims(lm.w, lm.d, 0);
        const origin = { x: cx - Math.floor(lw / 2), y: groundY, z: cz - Math.floor(ld / 2) };
        yield* lm.build(dim, origin, 0);
      }
      for (const bp of plan.buildings) {
        const bid = Array.isArray(bp.buildingId) ? rPick.pick(bp.buildingId) : bp.buildingId;
        const b = BUILDINGS.get(bid);
        if (!b) continue;
        const facing: 0 | 1 | 2 | 3 = bp.facing === "random" ? (rPick.int(0, 3) as 0 | 1 | 2 | 3) : bp.facing !== undefined ? bp.facing : facingTowardCenter(bp.dx, bp.dz);
        const { w: bw, d: bd } = rotDims(b.w, b.d, facing);
        const by = groundY + (bp.dy ?? 0);
        const origin = { x: Math.round(cx + bp.dx - bw / 2), y: by, z: Math.round(cz + bp.dz - bd / 2) };
        if (bp.dy && bp.dy > 0) {
          // Ventanos: posto erguido — pernas de scaffolding nos 4 cantos até o chão nivelado
          for (const [cxo, czo] of [[0, 0], [bw - 1, 0], [0, bd - 1], [bw - 1, bd - 1]] as const) {
            fillBox(dim, { x: origin.x + cxo, y: groundY, z: origin.z + czo }, { x: origin.x + cxo, y: by - 1, z: origin.z + czo }, "minecraft:scaffolding");
          }
          yield;
        }
        yield* b.build(dim, origin, facing);
        // caminho/ponte até a porta (porta fica a ~1 bloco fora da aresta local lz=0, já rotacionada)
        const doorLocal = rotXZ(Math.floor(b.w / 2), -1, b.w, b.d, facing);
        const door = { x: origin.x + doorLocal.x, y: by, z: origin.z + doorLocal.z };
        if (bp.dy && bp.dy > 0) {
          yield* path(dim, { x: cx, y: by, z: cz }, door, by, "minecraft:scaffolding");
        } else {
          yield* path(dim, { x: cx, y: groundY, z: cz }, door, groundY);
        }
      }
      if (plan.decorate) yield* plan.decorate(dim, center, siteId);
    },
    onDone: (center, siteId) => registerVillageRecord(plan, center, siteId),
  };
  VILLAGE_BUILD.set(plan.raceId, { plan, build: def.build });
  registerStructureType({ ...def, group: "vila", triggerRadius: Math.max(def.triggerRadius ?? 0, 320) }); // v0.11.8: gatilho maior (sonda com área temporária)
  if (plan.ambient) VILLAGE_AMBIENT.set(plan.raceId, plan.ambient);
}

// ---------------- decoração extra: muros/cercas, campos, anel de pedras, árvore, luzes ----------------
function* ring(dim: Dimension, center: Vector3, y: number, radius: number, step: number, id: string, gapCenterDeg: number, gapWidthDeg: number): Generator<void, void, void> {
  const n = Math.max(8, Math.round((2 * Math.PI * radius) / step));
  let i = 0;
  for (let k = 0; k < n; k++) {
    const a = (k / n) * 360;
    let diff = Math.abs(((a - gapCenterDeg + 540) % 360) - 180);
    if (diff < gapWidthDeg / 2) continue;
    const rad = (a * Math.PI) / 180;
    const x = Math.round(center.x + Math.cos(rad) * radius);
    const z = Math.round(center.z + Math.sin(rad) * radius);
    trySet(dim, { x, y, z }, id);
    if (++i % 10 === 0) yield;
  }
}

function* herdeiroDecorate(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const groundY = Math.round(center.y) - 1;
  const r = rng(hashStr(siteId + ":decor"));
  // cerca perimetral com vão aberto na direção do portão (norte, -Z local da praça)
  yield* ring(dim, center, groundY + 1, 36, 2, "minecraft:oak_fence", 90, 40);
  // lanternas penduradas em alguns postes do perímetro (luz suficiente p/ não spawnar mobs)
  for (let a = 0; a < 360; a += 45) {
    const rad = (a * Math.PI) / 180;
    const x = Math.round(center.x + Math.cos(rad) * 36);
    const z = Math.round(center.z + Math.sin(rad) * 36);
    trySet(dim, { x, y: groundY + 2, z }, "minecraft:lantern");
  }
  yield;
  // campos de trigo perto do celeiro
  const fx0 = Math.round(center.x) - 28;
  const fz0 = Math.round(center.z) + 10;
  fillBox(dim, { x: fx0, y: groundY, z: fz0 }, { x: fx0 + 6, y: groundY, z: fz0 + 4 }, "minecraft:farmland");
  yield;
  for (let x = fx0; x <= fx0 + 6; x++)
    for (let z = fz0; z <= fz0 + 4; z++) trySet(dim, { x, y: groundY + 1, z }, "minecraft:wheat");
  yield;
  fillBox(dim, { x: fx0 - 1, y: groundY - 1, z: fz0 - 1 }, { x: fx0 - 1, y: groundY, z: fz0 + 5 }, "minecraft:water");
  yield;
  // fogueira de encontro na praça (ponto central, ao lado do poço)
  trySet(dim, { x: Math.round(center.x) + 3, y: groundY + 1, z: Math.round(center.z) + 3 }, "minecraft:campfire");
  // lenha + barris espalhados perto da forja
  for (let i = 0; i < 4; i++) {
    const a = r.next() * Math.PI * 2;
    const rad2 = 10 + r.next() * 4;
    const x = Math.round(center.x + Math.cos(a) * rad2);
    const z = Math.round(center.z + 14 + Math.sin(a) * rad2);
    trySet(dim, { x, y: groundY + 1, z }, r.chance(0.5) ? "minecraft:barrel" : "minecraft:hay_block");
  }
  yield;
}

function* feericoDecorate(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const groundY = Math.round(center.y) - 1;
  const r = rng(hashStr(siteId + ":decor"));
  // anel de pedras musgosas ao redor do Cogumelo-Trono
  yield* ring(dim, center, groundY + 1, 15, 2, "minecraft:mossy_cobblestone", 0, 0);
  yield;
  // árvore ancestral (landmark secundário) a um lado da clareira
  const tx = Math.round(center.x) + 22;
  const tz = Math.round(center.z) - 6;
  fillBox(dim, { x: tx, y: groundY + 1, z: tz }, { x: tx, y: groundY + 10, z: tz }, "minecraft:dark_oak_log");
  fillBox(dim, { x: tx - 3, y: groundY + 8, z: tz - 3 }, { x: tx + 3, y: groundY + 11, z: tz + 3 }, "minecraft:azalea_leaves");
  yield;
  for (const [dx, dz] of [
    [-2, 0],
    [2, 0],
    [0, -2],
    [0, 2],
  ] as const) {
    trySet(dim, { x: tx + dx, y: groundY + 7, z: tz + dz }, "minecraft:pale_hanging_moss");
    trySet(dim, { x: tx + dx, y: groundY + 7, z: tz + dz }, "minecraft:chain");
    trySet(dim, { x: tx + dx, y: groundY + 6, z: tz + dz }, "minecraft:lantern");
  }
  yield;
  // trilha de cogumelos pequenos + luz crescente guiando a entrada (sul da clareira)
  for (let i = 0; i < 10; i++) {
    const x = Math.round(center.x) + r.int(-2, 2);
    const z = Math.round(center.z) + 18 + i * 2;
    trySet(dim, { x, y: groundY, z }, r.chance(0.5) ? "minecraft:red_mushroom" : "minecraft:brown_mushroom");
    if (i % 3 === 0) trySet(dim, { x: x + 2, y: groundY + 1, z }, "minecraft:shroomlight");
    if (i % 4 === 0) yield;
  }
  // neblina/orvalho ambiente: glow_lichen em troncos próximos
  for (let i = 0; i < 6; i++) {
    const a = r.next() * Math.PI * 2;
    const x = Math.round(center.x + Math.cos(a) * 20);
    const z = Math.round(center.z + Math.sin(a) * 20);
    trySet(dim, { x, y: groundY + 2, z }, "minecraft:glow_lichen");
  }
  yield;
}

// ---------------- partículas ambiente (uma vila "viva" perto de jogadores) ----------------
const VILLAGE_AMBIENT = new Map<string, (dim: Dimension, center: Vector3) => void>();
function ambientTick() {
  const dim = world.getDimension("overworld");
  for (const v of villages()) {
    const fn = VILLAGE_AMBIENT.get(v.raceId);
    if (!fn) continue;
    try {
      if (!dim.isChunkLoaded(v.center)) continue;
      if (playersNearSimple(dim, v.center, 64).length === 0) continue;
      fn(dim, v.center);
    } catch {}
  }
}
function playersNearSimple(dim: Dimension, loc: Vector3, r: number) {
  return dim.getPlayers({ location: loc, maxDistance: r });
}


const ROLE_LABEL: Record<NpcRole, string> = {
  mercador: "Mercador",
  mestre: "Mestre",
  missoes: "Posto de Missões",
  morador: "Morador",
  guarda: "Guarda",
};

function npcLabel(raceId: string, post: VillagePost): string {
  const race = RACE_BY_ID.get(raceId)!;
  return `${race.color}${post.name}§r §7— ${ROLE_LABEL[post.role]}\n§8${race.plural}`;
}

function ensureNpcs() {
  const dim = world.getDimension("overworld");
  for (const v of villages()) {
    const race = RACE_BY_ID.get(v.raceId);
    if (!race) continue;
    for (const post of v.posts) {
      try {
        if (!dim.isChunkLoaded(post.pos)) continue;
        if (v.raceId === "mudapele" && !doorFixed.has(post.tag)) {
          clearDoorFire(dim, post.pos);
          doorFixed.add(post.tag);
        }
        const found = dim.getEntities({ tags: [post.tag] });
        if (found.length > 1) found.slice(1).forEach((e) => e.remove());
        let e = found[0];
        if (!e) {
          e = dim.spawnEntity("fendas:npc", post.pos);
          e.addTag(post.tag);
          e.addTag("fendas_vila");
          e.addTag(`vila:${v.id}`);
          e.addTag(`vila_role:${post.role}`);
          e.triggerEvent(`fendas:set_raca_${race.idx}`);
        }
        // v0.11: papel visual (mark_variant): 0 mercador, 1 mestre, 2 missões, 3/4 moradores, 5 guarda
        if (!e.hasTag("fendas_papel")) {
          const papel = post.role === "mercador" ? 0 : post.role === "mestre" ? 1 : post.role === "missoes" ? 2 : post.role === "guarda" ? 5 : 3 + (hashStr(post.tag) & 1);
          e.triggerEvent(`fendas:set_papel_${papel}`);
          e.addTag("fendas_papel");
        }
        if (!e.hasTag("fendas_fixo")) {
          e.triggerEvent("fendas:fixar");
          e.addTag("fendas_fixo");
          e.teleport(post.pos);
        }
        e.nameTag = npcLabel(v.raceId, post);
        const d = Math.hypot(e.location.x - post.pos.x, e.location.z - post.pos.z);
        if (d > 2.5) e.teleport(post.pos);
      } catch (err) {
        if (!npcErr.has(post.tag)) npcErr.add(post.tag), log("vila: NPC do posto falhou", post.tag, String(err));
      }
    }
  }
}

// ---------------- lojas e mestre ----------------
function give(p: Player, it: ItemStack) {
  const left = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (left) p.dimension.spawnItem(left, p.location);
}

/** compra sem UI (usado pela loja e por testes): confere reputação, preço e entrega o item */
export function tryBuyRaceShopItem(p: Player, raceId: string, itemIndex: number): string {
  const race = RACE_BY_ID.get(raceId);
  const s = race?.shop[itemIndex];
  if (!race || !s) return "§citem inexistente";
  const rep = getData(p).rep[raceId] ?? 0;
  if (s.rep && rep < s.rep) return "§creputação insuficiente";
  if (countItem(p, "fendas:pena_celeste") < s.price) return "§cpenas insuficientes";
  if (!takeItem(p, "fendas:pena_celeste", s.price)) return "§cpenas insuficientes";
  give(p, new ItemStack(s.item, s.amount));
  return "ok";
}

export async function raceShopMenu(p: Player, raceId: string): Promise<void> {
  const race = RACE_BY_ID.get(raceId)!;
  const d = getData(p);
  const rep = d.rep[raceId] ?? 0;
  const penas = countItem(p, "fendas:pena_celeste");
  const avail = race.shop.filter((s) => !s.rep || rep >= s.rep);
  const locked = race.shop.filter((s) => s.rep && rep > s.rep);
  const f = new ActionFormData().title(`Mercador — ${race.name}`).body(`§7Você tem §e${penas} Penas Celestes§7 · reputação §b${rep}/100§7.`);
  for (const s of avail) f.button(`${s.name}\n${penas >= s.price ? "§2" : "§4"}${s.price} penas`);
  for (const s of locked) f.button(`§8${s.name}\n§4requer reputação ${s.rep}`);
  f.button("§7Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  if (res.selection >= avail.length) {
    if (res.selection < avail.length + locked.length) msg(p, "§7Reputação insuficiente para esse item.");
    return;
  }
  const s = avail[res.selection];
  if (penas < s.price) {
    msg(p, "§cPenas insuficientes.");
    return raceShopMenu(p, raceId);
  }
  const conf = await new MessageFormData().title("Confirmar compra").body(`Comprar §e${s.name}§r por ${s.price} Penas Celestes?`).button1("§aComprar").button2("§7Cancelar").show(p);
  if (conf.canceled || conf.selection !== 0) return raceShopMenu(p, raceId);
  const bought = tryBuyRaceShopItem(p, raceId, race.shop.indexOf(s));
  if (bought !== "ok") {
    msg(p, "§cPenas insuficientes.");
    return raceShopMenu(p, raceId);
  }
  msg(p, `§aComprou: ${s.name}`);
  return raceShopMenu(p, raceId);
}

function sellableSkills(raceId: string) {
  const school = RACE_SCHOOL[raceId];
  return Object.entries(SKILLS)
    .filter(([, m]) => m.school === school && !m.art)
    .map(([id, m]) => {
      const name = ABILITIES.get(id)?.name ?? id;
      const top = Math.max(0, ...Object.values(m.req).map((v) => v ?? 0));
      const price = 15 + Math.max(0, top - 8) * 2;
      return { id, name, price };
    });
}

export async function mestreMenu(p: Player, raceId: string): Promise<void> {
  const penas = countItem(p, "fendas:pena_celeste");
  const items = sellableSkills(raceId);
  const f = new ActionFormData().title("Mestre da vila").body(`§7Pergaminhos de ${SCHOOL_NAME[RACE_SCHOOL[raceId]]}. Você tem §e${penas} Penas Celestes§7.`);
  for (const it of items) f.button(`Pergaminho: ${it.name}\n${penas >= it.price ? "§2" : "§4"}${it.price} penas`);
  f.button("§7Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined || res.selection >= items.length) return;
  const it = items[res.selection];
  const bought = tryBuyMestreSkill(p, raceId, it.id);
  if (bought !== "ok") {
    msg(p, "§cPenas insuficientes.");
    return mestreMenu(p, raceId);
  }
  msg(p, `§aComprou: Pergaminho de ${it.name}`);
  return mestreMenu(p, raceId);
}

/** compra sem UI (usado pelo Mestre e por testes): confere preço e entrega o pergaminho */
export function tryBuyMestreSkill(p: Player, raceId: string, skillId: string): string {
  const it = sellableSkills(raceId).find((x) => x.id === skillId);
  if (!it) return "§chabilidade não vendida por este mestre";
  if (countItem(p, "fendas:pena_celeste") < it.price) return "§cpenas insuficientes";
  if (!takeItem(p, "fendas:pena_celeste", it.price)) return "§cpenas insuficientes";
  give(p, makeScroll(it.id, it.name));
  return "ok";
}

// ---------------- interação ----------------
function greetLine(p: Player, raceId: string): string {
  const race = RACE_BY_ID.get(raceId)!;
  const rep = getData(p).rep[raceId] ?? 0;
  const tier = rep >= 67 ? 2 : rep >= 34 ? 1 : 0;
  return `${race.color}${rand.pick(race.greet[tier])}§r §8(${repTierName(rep)}: ${rep}/100)`;
}

/** rumor de morador: às vezes aponta para o sítio raro mais próximo já gerado (placement.ts),
 *  em vez da fala padrão — só se houver um a uma distância "contável" (até 400 blocos). */
function rumorLine(p: Player, race: ReturnType<typeof RACE_BY_ID.get>): string | undefined {
  if (!race || !rand.chance(0.35)) return undefined;
  const sites = structureSites().filter((s) => s.status === "done" && s.center && !s.type.startsWith("vila_"));
  if (!sites.length) return undefined;
  let best = sites[0];
  let bestD = Infinity;
  for (const s of sites) {
    const d = Math.hypot(s.center!.x - p.location.x, s.center!.z - p.location.z);
    if (d < bestD) {
      bestD = d;
      best = s;
    }
  }
  if (bestD > 400) return undefined;
  const dir = bestD < 1 ? "bem aqui perto" : `a uns ${Math.round(bestD / 10) * 10} blocos daqui`;
  return `${race.color}§o"Ouvi dizer que tem algo estranho ${dir}..."§r §8(rumor: ${best.type.replace(/_/g, " ")})`;
}

function handleInteract(p: Player, rec: VillageRecord, post: VillagePost) {
  const race = RACE_BY_ID.get(rec.raceId);
  if (!race) return;
  msg(p, greetLine(p, rec.raceId));
  switch (post.role) {
    case "mercador":
      raceShopMenu(p, rec.raceId).catch((e) => log("villages: form mercador falhou", String(e)));
      return;
    case "mestre":
      mestreMenu(p, rec.raceId).catch((e) => log("villages: form mestre falhou", String(e)));
      return;
    case "missoes": {
      tryTalkAdvance(p, post.tag, rec.raceId);
      const order = RACE_CHAIN_ORDER[rec.raceId] ?? (post.chainId ? [post.chainId] : []);
      let target: string | undefined;
      for (const cid of order) {
        const s = chainState(p, cid);
        if (!s || !s.done) {
          target = cid;
          break;
        }
      }
      if (!target) {
        msg(p, "§7Obrigado por tudo que fez pela vila. Por enquanto, não tenho mais nada pra pedir.");
        return;
      }
      if (!chainState(p, target)) {
        if (CHAINS.has(target)) startChain(p, target, rec.center);
        else msg(p, "§7Nada de novo por aqui, por enquanto.");
        return;
      }
      const res = tryCollectTurnIn(p, target);
      if (res) {
        msg(p, res);
        return;
      }
      const s = chainState(p, target)!;
      const def = CHAINS.get(target)!;
      msg(p, s.done ? "§7Obrigado por tudo que fez pela vila." : `§7${def.steps[s.step].text}`);
      return;
    }
    default:
      tryTalkAdvance(p, post.tag, rec.raceId);
      msg(p, post.role === "morador" ? rumorLine(p, race) ?? `${race.color}${rand.pick(race.talk)}` : `${race.color}${rand.pick(race.talk)}`);
  }
}

export function startVillages() {
  system.runInterval(ensureNpcs, 20);
  system.runInterval(ambientTick, 30);
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const tags = ev.target.getTags();
    const roleTag = tags.find((t) => t.startsWith("vila_role:"));
    const villageTag = tags.find((t) => t.startsWith("vila:"));
    const postTag = tags.find((t) => t.startsWith("vila_post:"));
    if (!roleTag || !villageTag || !postTag) return;
    ev.cancel = true;
    const p = ev.player;
    const villageId = villageTag.slice(5);
    const rec = villages().find((v) => v.id === villageId);
    if (!rec) return;
    const post = rec.posts.find((x) => x.tag === postTag);
    if (!post) return;
    system.run(() => handleInteract(p, rec, post));
  });
}

export function allVillages(): VillageRecord[] {
  return villages();
}

// ---------------- cadeias de missões de exemplo (1 por vila placeholder) ----------------
registerChain_herdeiro();
registerChain_feerico();
function registerChain_herdeiro() {
  CHAINS.set("vila_herdeiro:chain", {
    id: "vila_herdeiro:chain",
    title: "Problemas na vila",
    steps: [
      { type: "talk", text: "Converse com um morador para saber o que aflige a vila.", npcTag: "*" },
      { type: "kill", text: "Bandidos rondam a vila. Elimine 5.", mobMatch: "bandido_raso", need: 5, spawn: { kind: "bandido_raso" } },
      { type: "collect", text: "Leve 3 Trigos ao posto de Missões, para ajudar no estoque de inverno.", item: "minecraft:wheat", need: 3 },
    ],
    rewardXp: 150,
    rewardItems: [["minecraft:bread", 6]],
    rewardRep: { race: "herdeiro", amount: 10 },
  });
}
function registerChain_feerico() {
  CHAINS.set("vila_feerico:chain", {
    id: "vila_feerico:chain",
    title: "O favor da Corte",
    steps: [
      { type: "talk", text: "Converse com um feérico da clareira sobre o favor pedido.", npcTag: "*" },
      { type: "kill", text: "Aranhas da mata assustam os visitantes da clareira. Elimine 5.", mobMatch: "minecraft:spider", need: 5, spawn: { kind: "aranha_mata" } },
      { type: "collect", text: "Leve 3 Bagas Brilhantes ao posto de Missões, como prova de boa vontade.", item: "minecraft:glow_berries", need: 3 },
    ],
    rewardXp: 150,
    rewardItems: [["minecraft:glow_berries", 8]],
    rewardRep: { race: "feerico", amount: 10 },
  });
}

// ---------------- vilas: Vau de Pedra (Herdeiros) e Clareira do Orvalho Eterno (Feéricos) ----------------
registerVillage({
  raceId: "herdeiro",
  landmarkBuilding: "herdeiro_forja_moinho",
  footprint: 42,
  biomePrefer: ["plains", "meadow", "savanna"],
  buildings: [
    { buildingId: "herdeiro_casa_mestre", dx: 16, dz: 0 },
    { buildingId: "herdeiro_casa_guarda", dx: -16, dz: 0 },
    { buildingId: "herdeiro_casa_morador", dx: 0, dz: 16 },
    { buildingId: "herdeiro_celeiro", dx: -22, dz: 14 },
    { buildingId: "herdeiro_estabulo", dx: -22, dz: 20, facing: "random" },
    { buildingId: "herdeiro_poco", dx: 5, dz: 5, facing: 0 },
    { buildingId: "herdeiro_mercado", dx: -6, dz: -8 },
    { buildingId: "herdeiro_portao", dx: 0, dz: -30 },
  ],
  posts: [
    { role: "mercador", dx: -6, dz: -11 }, // barraca de mercado junto à praça
    { role: "mestre", dx: 16, dz: -3 }, // porta da casa-mestre (mapas à mostra)
    { role: "missoes", dx: 0, dz: -27, chainId: "vila_herdeiro:chain" }, // portão norte, quadro ao lado
    { role: "morador", dx: 0, dz: 13 },
    { role: "morador", dx: -16, dz: -3 },
    { role: "guarda", dx: 0, dz: -4 }, // patrulha entre portão e praça
  ],
  decorate: herdeiroDecorate,
  ambient: (dim, center) => {
    // fumaça da forja subindo da chaminé do landmark + faíscas ocasionais
    const top = { x: center.x + 1, y: center.y + 11, z: center.z - 1 };
    fx(dim, "fendas:smoke", top, { color: COL.branco, radius: 0.3, count: 2, speed: 0.4, life: 40 });
    if (rand.chance(0.3)) fx(dim, "fendas:embers", { x: center.x, y: center.y + 2, z: center.z }, { color: COL.fogo, count: 2 });
  },
});

registerVillage({
  raceId: "feerico",
  landmarkBuilding: "feerico_trono",
  footprint: 33,
  biomePrefer: ["forest", "flower", "dark_forest", "cherry"],
  buildings: [
    { buildingId: "feerico_cabana_mestre", dx: 14, dz: -8 },
    { buildingId: "feerico_cabana_missoes", dx: -14, dz: -8 },
    { buildingId: "feerico_jardim", dx: 14, dz: 8 },
    { buildingId: "feerico_guardposto", dx: 0, dz: 18 },
    { buildingId: "feerico_cabana_morador", dx: -14, dz: 8 },
  ],
  posts: [
    { role: "mercador", dx: 0, dz: 7 }, // porta do Cogumelo-Trono
    { role: "mestre", dx: 14, dz: -11 },
    { role: "missoes", dx: -14, dz: -11 }, // registra os favores perto do Trono
    { role: "morador", dx: -14, dz: 5 },
    { role: "guarda", dx: 0, dz: 15 }, // entrada da trilha
  ],
  decorate: feericoDecorate,
  ambient: (dim, center) => {
    // vagalumes/motes dourados subindo ao redor do Cogumelo-Trono
    for (let i = 0; i < 3; i++) {
      const a = rand.next() * Math.PI * 2;
      const rad = rand.next() * 14;
      fx(dim, "fendas:mote", { x: center.x + Math.cos(a) * rad, y: center.y + 1 + rand.next() * 3, z: center.z + Math.sin(a) * rad }, { color: COL.sagrado, count: 1, speed: 0.1, life: 60 });
    }
  },
});

// ---------------- vilas: Shadar, Mudapele, Ventano, Forjado ----------------
CHAINS.set("vila_shadar:chain", {
  id: "vila_shadar:chain",
  title: "Ecos do Véu",
  steps: [
    { type: "talk", text: "Converse com um Shadar-kai do enclave sobre os ecos que rondam a torre.", npcTag: "*" },
    { type: "kill", text: "Famintos da Sombra, lobos feitos de escuridão, rondam a borda do enclave. Elimine 5.", mobMatch: "alcateia_sombra", need: 5, spawn: { kind: "alcateia_sombra", name: "Faminto da Sombra" } },
    { type: "collect", text: "Leve 3 Fragmentos de Ametista ao posto de Missões, para selar a Torre do Véu.", item: "minecraft:amethyst_shard", need: 3 },
  ],
  rewardXp: 150,
  rewardItems: [["minecraft:amethyst_shard", 4]],
  rewardRep: { race: "shadar", amount: 10 },
});
CHAINS.set("vila_mudapele:chain", {
  id: "vila_mudapele:chain",
  title: "O chamado da Pele-Mãe",
  steps: [
    { type: "talk", text: "Converse com um Mudapele do acampamento sobre o chamado do totem.", npcTag: "*" },
    { type: "kill", text: "Aranhas da mata cercam o acampamento. Elimine 5.", mobMatch: "minecraft:spider", need: 5, spawn: { kind: "aranha_mata" } },
    { type: "collect", text: "Leve 3 Couros ao posto de Missões, para o curtume do bando.", item: "minecraft:leather", need: 3 },
  ],
  rewardXp: 150,
  rewardItems: [["minecraft:cooked_beef", 6]],
  rewardRep: { race: "mudapele", amount: 10 },
});
CHAINS.set("vila_ventano:chain", {
  id: "vila_ventano:chain",
  title: "O sino do Alto Vento",
  steps: [
    { type: "talk", text: "Converse com um Ventano dos postos sobre o sino que não para de tocar.", npcTag: "*" },
    { type: "kill", text: "Espectros do Vento rondam os postos. Elimine 3.", mobMatch: "espectro_vento", need: 3, spawn: { kind: "espectro_vento" } },
    { type: "collect", text: "Leve 3 Cargas de Vento ao posto de Missões, para acalmar as correntes.", item: "minecraft:wind_charge", need: 3 },
  ],
  rewardXp: 150,
  rewardItems: [["minecraft:feather", 8]],
  rewardRep: { race: "ventano", amount: 10 },
});
CHAINS.set("vila_forjado:chain", {
  id: "vila_forjado:chain",
  title: "O núcleo que esfria",
  steps: [
    { type: "talk", text: "Converse com um Forjado da oficina sobre o núcleo que esfria.", npcTag: "*" },
    { type: "kill", text: "Autômatos corrompidos cavam em volta da oficina. Elimine 3.", mobMatch: "escavador_automato", need: 3, spawn: { kind: "escavador_automato", name: "Autômato Corrompido" } },
    { type: "collect", text: "Leve 3 Lingotes de Cobre ao posto de Missões, para reacender o Coração da Oficina.", item: "minecraft:copper_ingot", need: 3 },
  ],
  rewardXp: 150,
  rewardItems: [["minecraft:copper_ingot", 6]],
  rewardRep: { race: "forjado", amount: 10 },
});

registerVillage({
  raceId: "shadar",
  landmarkBuilding: "shadar_torre_veu",
  footprint: 40,
  biomePrefer: ["dark_forest", "swamp", "taiga", "old_growth"],
  buildings: [
    { buildingId: "shadar_casa_mestre", dx: 16, dz: 6 },
    { buildingId: "shadar_casa_guarda", dx: -16, dz: 6 },
    { buildingId: "shadar_casa_morador1", dx: 14, dz: -14 },
    { buildingId: "shadar_casa_morador2", dx: -14, dz: -14 },
    { buildingId: "shadar_mercado", dx: 0, dz: 14 },
    { buildingId: "shadar_posto_missoes", dx: 0, dz: 24, facing: 2 },
    { buildingId: "shadar_gruta", dx: -8, dz: -2, facing: "random" },
  ],
  posts: [
    { role: "mercador", dx: 0, dz: 11 }, // mercado noturno — único cluster de luz
    { role: "mestre", dx: 16, dz: 3 },
    { role: "missoes", dx: 0, dz: 21, chainId: "vila_shadar:chain" },
    { role: "morador", dx: 14, dz: -11 },
    { role: "morador", dx: -14, dz: -11 },
    { role: "guarda", dx: -16, dz: 3 },
  ],
  decorate: shadarDecorate,
  ambient: (dim, center) => {
    // névoa rasteira roxo-acinzentada + faíscas de ametista — nunca partícula quente aqui
    for (let i = 0; i < 2; i++) {
      const a = rand.next() * Math.PI * 2;
      const rad = rand.next() * 20;
      fx(dim, "fendas:mist", { x: center.x + Math.cos(a) * rad, y: center.y, z: center.z + Math.sin(a) * rad }, { color: COL.sombra, count: 1, speed: 0.05, life: 80 });
    }
    if (rand.chance(0.4)) fx(dim, "fendas:twinkle", { x: center.x - 8, y: center.y + 3, z: center.z + 14 }, { color: COL.arcano, count: 1 });
  },
});

registerVillage({
  raceId: "mudapele",
  // v0.11.13: vila inteira a partir do concept (art/vilas/mudapele*.py e mudapele_layout.json)
  landmarkBuilding: "",
  layout: VILA_LAYOUTS.mudapele,
  footprint: VILA_LAYOUTS.mudapele.footprint,
  biomePrefer: ["jungle", "forest", "taiga", "bamboo"],
  buildings: [],
  posts: layoutPosts(VILA_LAYOUTS.mudapele, "vila_mudapele:chain"),
  ambient: (dim, center) => {
    // fumaça do curtume + penas/pelos soltos ao vento + vagalumes à noite
    fx(dim, "fendas:smoke", { x: center.x - 8, y: center.y + 2, z: center.z + 14 }, { color: COL.natureza, radius: 0.3, count: 1, speed: 0.2, life: 40 });
    for (let i = 0; i < 2; i++) {
      const a = rand.next() * Math.PI * 2;
      const rad = rand.next() * 18;
      fx(dim, rand.chance(0.5) ? "fendas:leaves" : "fendas:feathers", { x: center.x + Math.cos(a) * rad, y: center.y + 2, z: center.z + Math.sin(a) * rad }, { color: COL.natureza, count: 1 });
    }
  },
});

registerVillage({
  raceId: "ventano",
  landmarkBuilding: "ventano_observatorio",
  footprint: 42,
  biomePrefer: ["mountain", "peak", "windswept", "stony_peaks", "cliff", "extreme"],
  buildings: [
    { buildingId: "ventano_posto_mercador", dx: 14, dz: 6, dy: 4 },
    { buildingId: "ventano_posto_mestre", dx: -14, dz: 6, dy: 6 },
    { buildingId: "ventano_posto_missoes", dx: 14, dz: -12, dy: 2 },
    { buildingId: "ventano_posto_guarda", dx: -14, dz: -12, dy: 8 },
    { buildingId: "ventano_posto_morador1", dx: 0, dz: 18, dy: 3 },
    { buildingId: "ventano_posto_morador2", dx: 0, dz: -20, dy: 5 },
  ],
  posts: [
    { role: "mercador", dx: 14, dz: 9 },
    { role: "mestre", dx: -14, dz: 9 },
    { role: "missoes", dx: 14, dz: -9, chainId: "vila_ventano:chain" },
    { role: "guarda", dx: -14, dz: -9 },
    { role: "morador", dx: 0, dz: 21 },
    { role: "morador", dx: 0, dz: -17 },
  ],
  decorate: ventanoDecorate,
  ambient: (dim, center) => {
    // penas caindo lentamente + rajadas visíveis (linhas de vento) + sinos
    for (let i = 0; i < 2; i++) {
      const a = rand.next() * Math.PI * 2;
      const rad = rand.next() * 22;
      fx(dim, "fendas:feathers", { x: center.x + Math.cos(a) * rad, y: center.y + 6 + rand.next() * 4, z: center.z + Math.sin(a) * rad }, { color: COL.vento, count: 1 });
    }
    if (rand.chance(0.35)) fx(dim, "fendas:streak", { x: center.x, y: center.y + 4, z: center.z }, { color: COL.vento, dir: { x: 1, y: 0, z: 0.3 }, speed: 1.2 });
  },
});

registerVillage({
  raceId: "forjado",
  landmarkBuilding: "forjado_coracao",
  footprint: 36,
  biomePrefer: ["badlands", "stony", "mountain", "cave", "mesa"],
  buildings: [
    { buildingId: "forjado_oficina_mercador", dx: 15, dz: 7 },
    { buildingId: "forjado_oficina_mestre", dx: -15, dz: 7 },
    { buildingId: "forjado_oficina_missoes", dx: 15, dz: -11 },
    { buildingId: "forjado_oficina_guarda", dx: -15, dz: -11 },
    { buildingId: "forjado_oficina_morador1", dx: 0, dz: 17 },
    { buildingId: "forjado_oficina_morador2", dx: 0, dz: -19 },
  ],
  posts: [
    { role: "mercador", dx: 15, dz: 10 },
    { role: "mestre", dx: -15, dz: 10 },
    { role: "missoes", dx: 15, dz: -8, chainId: "vila_forjado:chain" },
    { role: "guarda", dx: -15, dz: -8 },
    { role: "morador", dx: 0, dz: 20 },
    { role: "morador", dx: 0, dz: -16 },
  ],
  decorate: forjadoDecorate,
  ambient: (dim, center) => {
    // fumaça da forja viva + faíscas de cobre junto ao Coração da Oficina
    fx(dim, "fendas:smoke", { x: center.x, y: center.y + 7, z: center.z }, { color: COL.cobre, radius: 0.3, count: 2, speed: 0.3, life: 40 });
    if (rand.chance(0.4)) fx(dim, "fendas:embers", { x: center.x, y: center.y + 2, z: center.z }, { color: COL.cobre, count: 2 });
  },
});
