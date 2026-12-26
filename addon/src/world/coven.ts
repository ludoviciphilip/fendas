// ======================= COVEN DAS TRÊS PEDRAS =======================
// Desenho em art/vilas/coven.py (peças de até 32³ + coven_dados.ts). Aqui fica o jogo: clareira encaixada no
// terreno, cultistas de guarda (não voltam depois de mortos), baú por jogador e a noite de ritual (só visual e som).
import { BlockPermutation, Dimension, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { worldGet, worldSet } from "../core/data";
import { fxFor, hashStr, isOverworld, log, msg, rng, zonasSemSpawn } from "../core/util";
import { spawnMob } from "../realm/mobs";
import { temConstrucao } from "./abadia";
import { SUBZONA, reforcarLuzes } from "./atmosfera";
import { pergaminhos } from "./castles";
import { COVEN, type Ponto } from "./coven_dados";
import { NOME_COVEN, noiteDeRitual } from "./coven_ritual";
import { ALCANCE, terreno } from "./coven_terreno";
import { clearStaleSitesNear, registerDiscoverySite, registerRestoreHandler } from "./dungeons";
import { placeBuilding } from "./estruturas";
import { registerStructureType, structureSites } from "./placement";
import { VILA_LAYOUTS } from "./vila_layouts";

export { NOME_COVEN };
export const COVEN_ID = "coven";
const ARTE = "coven";
export const FOGO = "fendas:luz_fogo_coven";
// marcas próprias: outra limpeza do mod com a mesma marca apagaria estas criaturas
export const TAG_COVEN = "fendas_coven";
export const TAG_GUARDA_COVEN = "fendas_cov_guarda";
const tagDe = (key: string) => `cov:${key}`;
/** guarda além disto do fogo volta ao posto */
const CORDA = 33;

export interface Sitio {
  key: string;
  center: Vector3;
}

/** canto do bloco da camada 0 do desenho, no eixo do fogo; a camada COVEN.na é o chão natural */
const base = (c: Vector3) => ({ x: Math.round(c.x - 0.5), y: Math.round(c.y) - 1 - COVEN.na, z: Math.round(c.z - 0.5) });
export function pontoNoMundo(center: Vector3, p: Ponto): Vector3 {
  const b = base(center);
  return { x: b.x + p.dx, y: b.y + p.dy, z: b.z + p.dz };
}
const no = (center: Vector3, [dx, dy, dz]: number[]) => pontoNoMundo(center, { dx, dy, dz });
export const meio = (p: Vector3): Vector3 => ({ x: p.x + 0.5, y: p.y, z: p.z + 0.5 });

let cache: { t: number; v: Sitio[] } = { t: -9999, v: [] };
/** covens prontos (também os de teste); relê o registro a cada 5 s */
export function covens(agora = false): Sitio[] {
  if (agora || system.currentTick - cache.t > 100)
    cache = {
      t: system.currentTick,
      v: structureSites({ includeForce: true })
        .filter((q) => q.type === COVEN_ID && q.status === "done" && q.center)
        .map((q) => ({ key: `${Math.round(q.center!.x)}_${Math.round(q.center!.z)}`, center: q.center! })),
    };
  return cache.v;
}
/** dentro da mata do coven: patrulhas e bandos de fora não nascem ali */
export const noCoven = (loc: Vector3) => covens().some((s) => Math.hypot(loc.x - s.center.x, loc.z - s.center.z) < COVEN.plano + 4 && Math.abs(loc.y - s.center.y) < 30);

// ---------------- onde pode nascer ----------------
/** bloco de cima da água do mar e dos rios: o chão nunca fica abaixo dele */
const NIVEL_DO_MAR = 62;

// ---------------- obra ----------------
const COR_LUZ = ["fendas:luz_turquesa", "fendas:luz_violeta"];
function limpaGente(dim: Dimension, center: Vector3) {
  try {
    for (const e of dim.getEntities({ tags: [TAG_COVEN], location: center, maxDistance: 70 })) e.remove();
  } catch {}
}

function* construir(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const t0 = system.currentTick;
  const c = base(center);
  const g = c.y + COVEN.na;
  const L = VILA_LAYOUTS[ARTE];
  clearStaleSitesNear(center, 60);
  yield* terreno(dim, c, g);
  let pecas = 0;
  for (const p of L.places) {
    const de = { x: c.x + p.dx - Math.floor(p.size[0] / 2), y: g + (p.dy ?? 0), z: c.z + p.dz - Math.floor(p.size[2] / 2) };
    try {
      placeBuilding(dim, p.id, de, 0);
      pecas++;
    } catch (err) {
      log("coven: peça falhou", p.id, String(err));
    }
    yield;
  }
  let luzes = 0;
  for (const [dx, dy, dz, cor] of COVEN.luzes) {
    try {
      const b = dim.getBlock(no(center, [dx, dy, dz]));
      if (b?.isAir) b.setType(COR_LUZ[cor]), luzes++;
    } catch {}
  }
  luzes += yield* reforcarLuzes(dim, center, L);
  yield;
  // guardas só nascem na obra: não voltam depois de mortos
  limpaGente(dim, center);
  let guardas = 0;
  for (const m of COVEN.guardas) {
    const pos = meio(pontoNoMundo(center, m));
    const e = spawnMob(dim, m.tipo, pos, { tag: TAG_GUARDA_COVEN });
    if (!e) continue;
    e.addTag(TAG_COVEN);
    e.addTag(tagDe(`${Math.round(center.x)}_${Math.round(center.z)}`));
    e.setDynamicProperty("fendas:cov_posto", pos);
    guardas++;
  }
  registrar(center, siteId);
  // capim arrancado solta itens alguns instantes depois; só os de planta, para não levar nada de jogador
  for (const espera of [10, 40, 80]) {
    system.runTimeout(() => {
      try {
        for (const e of dim.getEntities({ type: "minecraft:item", location: center, maxDistance: 70 })) {
          const it = (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId ?? "";
          if (/wheat_seeds|sapling|short_grass|fern|flower|poppy|dandelion|orchid|sugar_cane|reeds|waterlily|lily_pad|vine|mushroom|dry_grass|bush|stick|apple|kelp|seagrass/.test(it)) e.remove();
        }
      } catch {}
    }, espera);
  }
  log(`${COVEN_ID} (${siteId}) montado @ ${c.x},${g},${c.z}: ${pecas}/${L.places.length} peças, ${guardas} guardas, ${luzes} luzes, ${system.currentTick - t0} ticks`);
}

function registrar(center: Vector3, siteId: string) {
  registerDiscoverySite(siteId, NOME_COVEN, { ...pontoNoMundo(center, COVEN.entrada) });
  cache.t = -9999;
}

// ---------------- baú da pedra do fundo ----------------
export const bauDe = (s: Sitio) => pontoNoMundo(s.center, COVEN.bau);
const chaveBau = (s: Sitio) => `coven_bau_${s.key}`;
export function saqueDoCoven(semente: string): ItemStack[] {
  const r = rng(hashStr(semente));
  const item = (id: string, n: number) => new ItemStack(id, n);
  return [...pergaminhos(r, 2), item("minecraft:diamond", r.int(2, 4)), item("fendas:pena_celeste", r.int(12, 20)), item("minecraft:golden_apple", 1), item("fendas:pocao_cura_2", 1), item("minecraft:emerald", r.int(4, 8))];
}
/** guardas de pé; mortos não voltam, então uma vez limpo o coven fica limpo */
export const guardasDePe = (dim: Dimension, s: Sitio) =>
  dim.getEntities({ tags: [tagDe(s.key), TAG_GUARDA_COVEN] }).filter((e) => ((e.getComponent("minecraft:health") as { currentValue: number } | undefined)?.currentValue ?? 0) > 0).length;
/** cada jogador leva a sua parte uma vez, com o coven limpo; true se entregou */
export function abreBau(p: Player, s: Sitio): boolean {
  const ja = worldGet<string[]>(chaveBau(s), []);
  if (ja.includes(p.id)) {
    msg(p, "§7Não há mais nada seu aqui.");
    return false;
  }
  const faltam = guardasDePe(p.dimension, s);
  if (faltam) {
    msg(p, faltam === 1 ? "§eO baú não cede: ainda resta um cultista no coven." : `§eO baú não cede: ainda restam ${faltam} cultistas no coven.`);
    p.playSound("random.chestclosed");
    return false;
  }
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return false;
  for (const it of saqueDoCoven(`${s.key}:${p.id}`)) {
    const sobra = inv.addItem(it);
    if (sobra) p.dimension.spawnItem(sobra, p.location);
  }
  worldSet(chaveBau(s), [...ja, p.id]);
  msg(p, "§6O baú guardava uma parte para você.");
  p.playSound("random.chestopen");
  return true;
}
const ehBau = (q: Vector3) => covens().find((s) => {
  const b = bauDe(s);
  return q.x === b.x && q.y === b.y && q.z === b.z;
});

// ---------------- guardas ----------------
/** guarda que se afasta da clareira volta ao posto */
export function prendeGuardas(dim: Dimension, s: Sitio): number {
  let n = 0;
  for (const e of dim.getEntities({ tags: [tagDe(s.key), TAG_GUARDA_COVEN] })) {
    try {
      if (Math.hypot(e.location.x - s.center.x, e.location.z - s.center.z) <= CORDA) continue;
      const posto = e.getDynamicProperty("fendas:cov_posto") as Vector3 | undefined;
      if (posto) e.teleport(posto), n++;
    } catch {}
  }
  return n;
}

// ---------------- noite de ritual ----------------
/** acende ou apaga as velas e faz o fogo crescer ou baixar; só mexe no que está diferente. Devolve quantos blocos mudou */
export function vesteNoite(dim: Dimension, s: Sitio, ritual: boolean): number {
  let n = 0;
  for (const v of COVEN.velas) {
    const b = dim.getBlock(no(s.center, v));
    if (!b?.typeId.endsWith("candle") || b.permutation.getState("lit") === ritual) continue;
    b.setPermutation(b.permutation.withState("lit", ritual));
    n++;
  }
  for (const [dx, dy, dz, grande] of COVEN.fogoRitual) {
    const b = dim.getBlock(no(s.center, [dx, dy, dz]));
    if (!b) continue;
    if (ritual && b.isAir) b.setPermutation(BlockPermutation.resolve(FOGO, { "fendas:alto": !!grande } as any)), n++;
    else if (!ritual && b.typeId === FOGO) b.setType("minecraft:air"), n++;
  }
  return n;
}

/** distâncias, em blocos no plano: além delas nada é desenhado nem tocado */
export const PERTO = { halo: 96, brasas: 48, som: 40 };
const VERDE: [number, number, number, number] = [0.55, 1, 0.6, 0.9];
/** partículas e sons de um jogador; chamado a cada 10 passos de relógio (`volta` conta as chamadas).
 *  Devolve quantas partículas pediu. Vivas ao mesmo tempo: 2 do halo e até 6 brasas; no ritual, até 24. */
export function efeitos(p: Player, s: Sitio, ritual: boolean, volta: number): number {
  const fogo = meio(pontoNoMundo(s.center, COVEN.centro));
  const longe = Math.hypot(p.location.x - fogo.x, p.location.z - fogo.z);
  if (longe > PERTO.halo) return 0;
  let n = 0;
  const hora = world.getTimeOfDay();
  const dia = !ritual && (hora < 12500 || hora > 23500);
  // halo parado: renovado na metade da vida, sem piscar
  if (volta % 4 === 0) fxFor([p], "fendas:coven_brilho", { x: fogo.x, y: fogo.y + 2, z: fogo.z }, { radius: 0, size: 1, life: 4, color: VERDE, ...{} }), n++;
  if (longe > PERTO.brasas) return n;
  const em = (r: number, y: number): Vector3 => ({ x: fogo.x + (Math.random() - 0.5) * r, y: fogo.y + y, z: fogo.z + (Math.random() - 0.5) * r });
  if (volta % 2 === 0 || ritual) fxFor([p], "fendas:mote", em(4, 1 + Math.random()), { color: VERDE, count: 1, speed: 0.25, life: dia ? 2 : 3 }), n++;
  if (ritual) {
    fxFor([p], "fendas:mote", em(3, 2 + Math.random() * 6), { color: VERDE, count: 2, speed: 0.4, life: 3 });
    n += 2;
  }
  if (longe > PERTO.som) return n;
  if (volta % 6 === 0) p.playSound("block.campfire.crackle", { location: fogo, volume: ritual ? 2.5 : 1.2, pitch: 0.7 });
  if (ritual && volta % 12 === 0) p.playSound("block.beacon.ambient", { location: fogo, volume: 2.5, pitch: 0.55 });
  if (ritual && volta % 30 === 15) p.playSound("mob.witch.ambient", { location: pontoNoMundo(s.center, COVEN.monolitos[(volta / 30) % 3 | 0]), volume: 3, pitch: 0.55 });
  return n;
}

SUBZONA[ARTE] = () => (noiteDeRitual() ? "coven_ritual" : undefined);
zonasSemSpawn.push(noCoven);

registerStructureType({
  id: COVEN_ID,
  // mais raro que uma casa, mais comum que a Academia (2500)
  regionSize: 1800,
  triggerRadius: 200,
  minDistFromSpawn: 500,
  // acima de 40 o posicionamento sempre carrega a área antes de medir o terreno
  footprint: 41,
  loadRadius: ALCANCE + 2,
  semNivelar: true,
  biomeSomente: ["roofed_forest", "swamp", "forest", "taiga"],
  biomeAvoid: ["ice", "snow", "cold", "frozen"],
  aceitaBiomas: ["swamp"],
  aguaMax: 0.4,
  // mesma lição da Abadia: exigir terreno quase plano não acha lugar (medir com fendas:simcovenlugar)
  mioloMax: [9, 14],
  altoMax: 18,
  tentativas: 28,
  espalha: 700,
  regra: 1,
  afastamento: 200,
  altura: COVEN.tamanho[1] + 2,
  base: (_dim, _x, _z, mediana) => Math.max(NIVEL_DO_MAR, mediana),
  recusa: (dim, x, y, z) => (temConstrucao(dim, x, y, z, COVEN.plano + 6) ? "há construção no terreno" : undefined),
  chegada: (center) => {
    const p = meio(pontoNoMundo(center, COVEN.entrada));
    return { ...p, y: p.y + 0.1 };
  },
  build: construir,
});
registerRestoreHandler(COVEN_ID, registrar);

let volta = 0;
export function startCoven() {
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
    if (!isOverworld(ev.dimension) || !covens().length) return;
    const todos = ev.getImpactedBlocks();
    const fica = todos.filter((b) => !(b.typeId === "minecraft:chest" && ehBau(b.location)));
    if (fica.length !== todos.length) ev.setImpactedBlocks(fica);
  });
  system.runInterval(() => {
    const dim = world.getDimension("overworld");
    const jogadores = world.getAllPlayers().filter((p) => isOverworld(p.dimension));
    if (!jogadores.length) return;
    volta++;
    const ritual = noiteDeRitual();
    for (const s of covens()) {
      try {
        const perto = jogadores.filter((p) => Math.hypot(p.location.x - s.center.x, p.location.z - s.center.z) < 128);
        if (!perto.length || !dim.isChunkLoaded(s.center)) continue;
        prendeGuardas(dim, s);
        if (volta % 4 === 0) vesteNoite(dim, s, ritual);
        for (const p of perto) efeitos(p, s, ritual, volta);
      } catch (e) {
        log("coven:", String(e));
      }
    }
  }, 10);
}
