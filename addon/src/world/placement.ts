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
import { BlockVolume, Dimension, Vector3, system, world } from "@minecraft/server";
import { log, hashStr, rng, distXZ } from "../core/util";
import { worldGet, worldSet } from "../core/data";
import { withArea, awaitJob } from "../realm/arquipelago";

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
  /** substrings do id do bioma (dimension.getBiome(loc).id) preferidas — se nenhuma bater,
   *  ainda tenta (último recurso aceita qualquer terreno seco) */
  biomePrefer?: string[];
  /** substrings do bioma a evitar sempre (além dos biomas aquáticos, já evitados por padrão) */
  biomeAvoid?: string[];
  /** gerador que constrói a estrutura; chamado DEPOIS do chão já estar nivelado */
  build: (dim: Dimension, center: Vector3, siteId: string) => Generator<void, void, void>;
  /** chamado uma vez, quando o sítio termina de gerar com sucesso */
  onDone?: (center: Vector3, siteId: string) => void;
}

export interface SiteRecord {
  type: string;
  rx: number;
  rz: number;
  status: "pending" | "generating" | "done" | "skipped";
  cx: number;
  cz: number;
  center?: Vector3;
}

const TYPES = new Map<string, StructureTypeDef>();
export function registerStructureType(def: StructureTypeDef) {
  TYPES.set(def.id, def);
}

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

function wait(t: number): Promise<void> {
  return new Promise((r) => system.runTimeout(() => r(), t));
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

/** achata o terreno num raio r ao redor de base, na altura base.y */
function* flatten(dim: Dimension, base: Vector3, r: number): Generator<void, void, void> {
  const y = base.y;
  let n = 0;
  for (let dx = -r; dx <= r; dx++) {
    for (let dz = -r; dz <= r; dz++) {
      const x = base.x + dx;
      const z = base.z + dz;
      let top;
      try {
        top = dim.getTopmostBlock({ x, z });
      } catch {
        continue;
      }
      if (!top) continue;
      try {
        if (top.y > y) dim.fillBlocks(new BlockVolume({ x, y: y + 1, z }, { x, y: top.y + 3, z }), "minecraft:air");
        else if (top.y < y) {
          const surf = dim.getBlock({ x, y: top.y, z })?.typeId ?? "minecraft:dirt";
          const fillId = surf.includes("grass") || surf.includes("dirt") || surf.includes("sand") ? "minecraft:dirt" : surf;
          dim.fillBlocks(new BlockVolume({ x, y: top.y + 1, z }, { x, y, z }), fillId);
        }
      } catch {}
      if (++n % 30 === 0) yield;
    }
  }
}

async function tryGenerate(def: StructureTypeDef, rec: SiteRecord, sites: Record<string, SiteRecord>) {
  const id = key(def.id, rec.rx, rec.rz);
  rec.status = "generating";
  sites[id] = rec;
  saveSites(sites);
  const dim = overworld();
  const footprint = def.footprint ?? 24;
  try {
    const sp = worldSpawnXZ();
    if (Math.hypot(rec.cx - sp.x, rec.cz - sp.z) < (def.minDistFromSpawn ?? SPAWN_PROTECT_DIST)) {
      rec.status = "skipped";
      sites[id] = rec;
      saveSites(sites);
      log(`placement: ${id} -> skipped (perto do spawn)`);
      return;
    }
    let placed = false;
    const tries = 6;
    for (let i = 0; i < tries && !placed; i++) {
      const jr = i ? rng(hashStr(id + ":try" + i)) : undefined;
      const ox = rec.cx + (jr ? jr.int(-footprint * 2, footprint * 2) : 0);
      const oz = rec.cz + (jr ? jr.int(-footprint * 2, footprint * 2) : 0);
      if (!dim.isChunkLoaded({ x: ox, y: 64, z: oz })) continue;
      const top = await stableTopmost(dim, ox, oz);
      if (!top) continue;
      let biome = "";
      try {
        biome = dim.getBiome({ x: ox, y: top.y, z: oz }).id;
      } catch {}
      if (BAD_BIOME.some((b) => biome.includes(b))) continue;
      if (def.biomeAvoid?.some((b) => biome.includes(b))) continue;
      const prefers = def.biomePrefer?.length ? def.biomePrefer.some((b) => biome.includes(b)) : true;
      if (!prefers && i < tries - 1) continue; // última tentativa aceita qualquer terreno seco
      const center = { x: ox + 0.5, y: top.y + 1, z: oz + 0.5 };
      const R = footprint + 8;
      const areaId = "fendas_struct_" + id.replace(/[^a-z0-9]/gi, "_");
      await withArea(dim, areaId, { x: ox - R, y: top.y - 10, z: oz - R }, { x: ox + R, y: top.y + 24, z: oz + R }, async () => {
        if (!dim.isChunkLoaded(center)) throw new Error("área de geração não carregou");
        await awaitJob(flatten(dim, { x: ox, y: top!.y, z: oz }, footprint));
        await awaitJob(def.build(dim, center, id));
      });
      rec.center = center;
      placed = true;
    }
    rec.status = placed ? "done" : "skipped";
  } catch (e) {
    log("placement: falha ao gerar", id, String(e));
    rec.status = "skipped";
  }
  sites[id] = rec;
  saveSites(sites);
  if (rec.status === "done" && rec.center) {
    try {
      def.onDone?.(rec.center, id);
    } catch (e) {
      log("placement: onDone falhou", id, String(e));
    }
  }
  log(`placement: ${id} -> ${rec.status}${rec.center ? ` @ ${Math.round(rec.center.x)},${Math.round(rec.center.y)},${Math.round(rec.center.z)}` : ""}`);
}

const generatingNow = new Set<string>();

function tick() {
  const sites = loadSites();
  const dim = overworld();
  let dirty = false;
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== "overworld") continue;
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
          if (rec.status !== "pending") continue;
          if (distXZ(loc, { x: rec.cx, y: 0, z: rec.cz }) > trig) continue;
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
                if (dim.isChunkLoaded({ x: rec.cx, y: 64, z: rec.cz })) biome = dim.getBiome({ x: rec.cx, y: 64, z: rec.cz }).id;
              } catch {}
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
          if (generatingNow.has(id)) continue;
          generatingNow.add(id);
          void tryGenerate(def, rec, sites).finally(() => generatingNow.delete(id));
        }
      }
    }
  }
  if (dirty) saveSites(sites);
}

export function startPlacement() {
  system.runInterval(() => {
    try {
      tick();
    } catch (e) {
      log("placement: tick falhou", String(e));
    }
  }, 60);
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
  const R = footprint + 8;
  const id = `${typeId}:force:${Date.now().toString(36)}${Math.floor(Math.random() * 999)}`;
  const areaId = "fendas_struct_force_" + id.replace(/[^a-z0-9]/gi, "_");
  let center: Vector3 | undefined;
  // a área precisa existir ANTES de consultar o topo do terreno — senão o chunk pode não
  // estar carregado ainda e getTopmostBlock devolve um valor inútil (teto do mundo).
  await withArea(dim, areaId, { x: ox - R, y: -64, z: oz - R }, { x: ox + R, y: 320, z: oz + R }, async () => {
    const top = await stableTopmost(dim, ox, oz);
    const y = top?.y ?? Math.floor(loc.y);
    center = { x: ox + 0.5, y: y + 1, z: oz + 0.5 };
    await awaitJob(flatten(dim, { x: ox, y, z: oz }, footprint));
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

export function structureSites(): SiteRecord[] {
  return Object.values(loadSites());
}

/** Admin/teste: tipos de estrutura conhecidos (p/ `/fendas:locais` e `/fendas:irpara`). */
export function registeredTypeIds(): string[] {
  return [...TYPES.keys()];
}
