/**
 * O laboratório em ruínas, a obra do Experimento (desenho em art/vilas/laboratorio.py). Peças pré-desenhadas encaixadas
 * no terreno sem aplainar, com rocha descendo sob a base na encosta. Aqui ficam: nascimento no mundo, luzes, a alavanca
 * que começa a luta, baús por jogador e o ar do lugar (fumaça, bolhas e vapor). A luta é de boss/experimento.ts e os
 * pontos vêm de world/laboratorio_dados.ts. Sem a arte juntada (VILA_LAYOUTS.laboratorio) o tipo nem é registrado.
 */
import { BlockPermutation, BlockVolume, Dimension, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { Sitio, fontesDeSitios, puxaAlavanca } from "../boss/experimento";
import { worldGet, worldSet } from "../core/data";
import { RGBA, fxFor, hashStr, isOverworld, log, msg, rng, zonasSemSpawn } from "../core/util";
import { temConstrucao } from "./abadia";
import { pergaminhos } from "./castles";
import { copasSoltas } from "./coven_terreno";
import { clearStaleSitesNear, registerDiscoverySite, registerRestoreHandler } from "./dungeons";
import { connectChains, placeBuilding } from "./estruturas";
import { LABORATORIO, OBRA, Ponto } from "./laboratorio_dados";
import { registerStructureType, structureSites } from "./placement";
import { VILA_LAYOUTS } from "./vila_layouts";

export const LAB_ID = "laboratorio";
export const LAB_NOME = "Laboratório em ruínas";
export const temArte = () => !!VILA_LAYOUTS[LAB_ID];
/** bloco de cima da água do mar: o chão nunca fica abaixo dele */
const NIVEL_DO_MAR = 62;

/** posição no mundo: dy 0 é a camada do chão da obra */
export function pontoNoMundo(center: Vector3, p: Ponto): Vector3 {
  return { x: Math.round(center.x - 0.5) + p.dx, y: Math.round(center.y) - 1 + p.dy, z: Math.round(center.z - 0.5) + p.dz };
}
const meio = (p: Vector3): Vector3 => ({ x: p.x + 0.5, y: p.y, z: p.z + 0.5 });

/** a arena desta obra, como a luta a quer */
export function sitioDe(center: Vector3): Sitio {
  return {
    key: `lab_${Math.round(center.x)}_${Math.round(center.z)}`,
    center: meio(pontoNoMundo(center, OBRA.arena)),
    limites: LABORATORIO.limites,
    porta: { min: pontoNoMundo(center, OBRA.boca.de), max: pontoNoMundo(center, OBRA.boca.ate), eixo: "x" },
  };
}
let cache: { t: number; v: { center: Vector3 }[] } = { t: -9999, v: [] };
/** laboratórios prontos (também os de teste); relê o registro a cada 5 s */
export function prontos(agora = false): { center: Vector3 }[] {
  if (agora || system.currentTick - cache.t > 100)
    cache = { t: system.currentTick, v: structureSites({ includeForce: true }).flatMap((q) => (q.type === LAB_ID && q.status === "done" && q.center ? [{ center: q.center }] : [])) };
  return cache.v;
}
fontesDeSitios.push(() => prontos().map((s) => sitioDe(s.center)));

function registrar(center: Vector3, siteId: string) {
  registerDiscoverySite(siteId, LAB_NOME, { ...pontoNoMundo(center, OBRA.entrance) });
  cache.t = -9999;
}

// ------------------------------------------------------------------ obra
const OCO = /:air$|water|lava|leaves|sapling|snow_layer|short_grass|tall_grass|fern|flower|vine|mushroom|bush|kelp|seagrass|bamboo|lily|reeds|moss_carpet/;
const ROCHA = ["minecraft:deepslate", "minecraft:cobbled_deepslate", "minecraft:cobbled_deepslate", "minecraft:blackstone", "minecraft:tuff"];
const bloco = (dim: Dimension, p: Vector3) => {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
};

/** em encosta, a base do desenho ficaria no ar: cada coluna ganha rocha até achar o chão */
export function* calca(dim: Dimension, o: Vector3): Generator<void, number, void> {
  const R = OBRA.raio;
  const base = o.y + OBRA.fundo;
  let n = 0,
    colunas = 0;
  for (let x = o.x - R; x <= o.x + R; x++)
    for (let z = o.z - R; z <= o.z + R; z++) {
      const b = bloco(dim, { x, y: base, z });
      if (!b || OCO.test(b.typeId)) continue;
      let y = base - 1;
      while (y > base - 48 && OCO.test(bloco(dim, { x, y, z })?.typeId ?? "minecraft:stone")) y--;
      if (y < base - 1) {
        // faixas de tons, como rocha
        for (let a = y + 1; a < base; a += 4)
          try {
            dim.fillBlocks(new BlockVolume({ x, y: a, z }, { x, y: Math.min(base - 1, a + 3), z }), ROCHA[Math.abs(hashStr(`${x >> 2},${a},${z >> 2}`)) % ROCHA.length]);
          } catch {}
        n++;
      }
      if (++colunas % 80 === 0) yield;
    }
  return n;
}

/** faixa na frente da obra, por onde se chega */
export const RAMPA = 14;
const MADEIRA = /_log$|_wood$|mushroom_stem/;
/**
 * As duas escadas e a trilha de chão que as liga ficam na primeira fileira do desenho: a frente de fora é alisada para se
 * chegar a pé (nem paredão, nem degrau). Só mexe DIANTE da obra, nunca nela: a trilha não pode ser tapada.
 */
export function* rampa(dim: Dimension, o: Vector3): Generator<void, number, void> {
  const R = OBRA.raio;
  let n = 0,
    colunas = 0;
  for (let d = 1; d <= RAMPA; d++)
    for (let x = o.x - R; x <= o.x + R - 1; x++) {
      const z = o.z - R - d;
      let topo: number;
      try {
        topo = dim.getTopmostBlock({ x, z })?.y ?? o.y;
      } catch {
        continue;
      }
      let y = topo;
      for (let i = 0; i < 48; i++, y--) {
        const tipo = bloco(dim, { x, y, z })?.typeId ?? "minecraft:stone";
        if (!OCO.test(tipo) && !MADEIRA.test(tipo)) break;
      }
      const alvo = Math.min(o.y + d, Math.max(o.y - d, y));
      try {
        if (y > alvo) dim.fillBlocks(new BlockVolume({ x, y: alvo + 1, z }, { x, y: topo, z }), "minecraft:air");
        else if (y < alvo) dim.fillBlocks(new BlockVolume({ x, y: y + 1, z }, { x, y: alvo, z }), "minecraft:dirt");
        if (y !== alvo) (bloco(dim, { x, y: alvo, z })?.setType("minecraft:coarse_dirt"), n++);
      } catch {}
      if (++colunas % 60 === 0) yield;
    }
  return n;
}

const COR_LUZ: Record<string, string> = { verde: "fendas:luz_turquesa", laranja: "fendas:luz_ambar", ambar: "fendas:luz_ambar", gelo: "fendas:luz_fria", fogo: "fendas:luz_ambar", raio: "fendas:luz_ambar", arcano: "fendas:luz_violeta" };
/** um bloco de luz invisível em cada marco que esteja no ar */
function* acende(dim: Dimension, center: Vector3): Generator<void, number, void> {
  const pontos: [Ponto, string][] = [
    ...OBRA.luzes.map((l): [Ponto, string] => [l, COR_LUZ[l.cor] ?? "fendas:luz_ambar"]),
    ...OBRA.brilhos.map((l): [Ponto, string] => [l, COR_LUZ[l.cor] ?? "fendas:luz_violeta"]),
    ...OBRA.escuro.map((l, i): [Ponto, string] => [l, i % 3 ? "fendas:luz_ambar" : "fendas:luz_turquesa"]),
  ];
  let n = 0;
  for (const [p, cor] of pontos) {
    const b = bloco(dim, pontoNoMundo(center, p));
    if (b?.isAir) {
      try {
        b.setType(cor);
        n++;
      } catch {}
    }
    yield;
  }
  return n;
}

export function poeAlavanca(dim: Dimension, center: Vector3): boolean {
  const b = bloco(dim, pontoNoMundo(center, OBRA.alavanca));
  if (!b) return false;
  try {
    b.setPermutation(BlockPermutation.resolve("minecraft:lever", { lever_direction: "up_north_south", open_bit: false } as any));
    return true;
  } catch (e) {
    log("laboratorio: alavanca não assentou", String(e));
    return false;
  }
}

function varreItens(dim: Dimension, center: Vector3) {
  for (const espera of [10, 40, 80]) {
    system.runTimeout(() => {
      try {
        for (const e of dim.getEntities({ type: "minecraft:item", location: center, maxDistance: 80 })) {
          const it = (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId ?? "";
          if (/wheat_seeds|sapling|short_grass|fern|flower|poppy|dandelion|sugar_cane|vine|mushroom|dry_grass|bush|stick|apple|seagrass|kelp/.test(it)) e.remove();
        }
      } catch {}
    }, espera);
  }
}

function* construir(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const t0 = system.currentTick;
  const o = pontoNoMundo(center, { dx: 0, dy: 0, dz: 0 });
  const L = VILA_LAYOUTS[LAB_ID];
  clearStaleSitesNear(center, 60);
  let pecas = 0;
  for (const p of L.places) {
    const de = { x: o.x + p.dx - Math.floor(p.size[0] / 2), y: o.y + (p.dy ?? 0), z: o.z + p.dz - Math.floor(p.size[2] / 2) };
    try {
      placeBuilding(dim, p.id, de, 0);
      pecas++;
    } catch (err) {
      log("laboratorio: peça falhou", p.id, String(err));
    }
    yield;
  }
  const calcadas = yield* calca(dim, o);
  yield* rampa(dim, o);
  // árvore cortada pela obra sai inteira
  yield* copasSoltas(dim, o, o.y, OBRA.raio + 8);
  const R = OBRA.raio;
  try {
    connectChains(dim, { x: o.x - R, y: o.y + OBRA.fundo, z: o.z - R }, { x: o.x + R, y: o.y + 40, z: o.z + R });
  } catch (e) {
    log("laboratorio: correntes", String(e));
  }
  yield;
  const luzes = yield* acende(dim, center);
  const alavanca = poeAlavanca(dim, center);
  registrar(center, siteId);
  varreItens(dim, center);
  log(`${LAB_ID} (${siteId}) montado @ ${o.x},${o.y},${o.z}: ${pecas}/${L.places.length} peças, ${calcadas} colunas calçadas, ${luzes} luzes, alavanca ${alavanca}, ${system.currentTick - t0} ticks`);
}

// ------------------------------------------------------------------ baús: cada jogador leva a sua parte
export const bausDe = (center: Vector3) => OBRA.chests.map((b) => pontoNoMundo(center, b));
export function saqueDoLab(semente: string, p?: Player): ItemStack[] {
  const r = rng(hashStr(semente));
  const item = (id: string, n: number) => new ItemStack(id, n);
  return [...pergaminhos(r, 2, false, p), item("fendas:pena_celeste", r.int(10, 16)), item("minecraft:diamond", r.int(1, 3)), item("minecraft:golden_apple", 1), item("fendas:pocao_cura_2", 1), item("minecraft:emerald", r.int(3, 6))];
}
export function abreBau(p: Player, center: Vector3, i: number): boolean {
  const chave = `lab_bau_${Math.round(center.x)}_${Math.round(center.z)}_${i}`;
  const ja = worldGet<string[]>(chave, []);
  if (ja.includes(p.id)) {
    msg(p, "§7Não há mais nada seu aqui.");
    return false;
  }
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return false;
  for (const it of saqueDoLab(`${chave}:${p.id}`, p)) {
    const sobra = inv.addItem(it);
    if (sobra) p.dimension.spawnItem(sobra, p.location);
  }
  worldSet(chave, [...ja, p.id]);
  msg(p, "§6O baú guardava uma parte para você.");
  p.playSound("random.chestopen");
  return true;
}
const igual = (a: Vector3, b: Vector3) => a.x === b.x && a.y === b.y && a.z === b.z;
function ehBau(q: Vector3): { center: Vector3; i: number } | undefined {
  for (const s of prontos()) {
    const i = bausDe(s.center).findIndex((b) => igual(b, q));
    if (i >= 0) return { center: s.center, i };
  }
  return undefined;
}
const ehAlavanca = (q: Vector3) => prontos().some((s) => igual(pontoNoMundo(s.center, OBRA.alavanca), q));

// ------------------------------------------------------------------ o ar do lugar
export const PERTO = { fumaca: 96, pocas: 48 };
/** partículas pedidas por jogador a cada passada (meio segundo), no máximo */
export const TETO_AR = 10;
const COR_POCA: Record<string, RGBA> = { neutro: [0.55, 1, 0.55, 0.9], fogo: [1, 0.55, 0.2, 0.9], gelo: [0.65, 0.9, 1, 0.9], raio: [1, 0.9, 0.35, 0.9] };
export function ar(p: Player, center: Vector3, volta: number): number {
  const d = Math.hypot(p.location.x - center.x, p.location.z - center.z);
  if (d > PERTO.fumaca) return 0;
  let n = 0;
  // fumaça das chaminés
  OBRA.fumaca.forEach((q, i) => {
    if (n >= TETO_AR || (volta + i) % 2) return;
    fxFor([p], "fendas:smoke", meio(pontoNoMundo(center, q)), { color: [0.35, 0.36, 0.4, 0.55], count: 1, size: 1.4, radius: 0.4, speed: 0.5, life: 4 });
    n++;
  });
  if (d > PERTO.pocas) return n;
  for (let k = 0; k < 6 && n < TETO_AR; k++) {
    const c = OBRA.celulas[Math.floor(Math.random() * OBRA.celulas.length)];
    const q = meio(pontoNoMundo(center, c));
    fxFor([p], "fendas:mote", { x: q.x, y: q.y + 1.05, z: q.z }, { color: COR_POCA[c.el] ?? COR_POCA.neutro, count: 1, size: 0.12, speed: 0.4, life: 0.8 });
    n++;
  }
  // vapor sobre uma poça
  if (volta % 4 === 0 && n < TETO_AR) {
    const c = OBRA.celulas[Math.floor(Math.random() * OBRA.celulas.length)];
    const q = meio(pontoNoMundo(center, c));
    fxFor([p], "fendas:nevoa", { x: q.x, y: q.y + 1.4, z: q.z }, { color: [0.8, 0.85, 0.85, 0.08], count: 1, size: 1.8, radius: 2, speed: 0.1, life: 4 });
    n++;
  }
  return n;
}

export const noLaboratorio = (loc: Vector3) => prontos().some((s) => Math.hypot(loc.x - s.center.x, loc.z - s.center.z) < OBRA.raio + 6 && Math.abs(loc.y - s.center.y) < 40);

if (temArte()) {
  registerStructureType({
    id: LAB_ID,
    // raro como o coven
    regionSize: 1800,
    triggerRadius: 200,
    minDistFromSpawn: 500,
    footprint: OBRA.footprint,
    loadRadius: OBRA.footprint + 4,
    semNivelar: true,
    // morro, floresta escura, taiga e savana de altitude; nunca na neve
    biomeSomente: ["hills", "roofed_forest", "taiga", "savanna_plateau", "savanna_mutated"],
    biomeAvoid: ["ice", "snow", "cold", "frozen", "peak", "grove", "slopes"],
    aguaMax: 0.3,
    // encosta serve: o desenho se apoia em rocha
    mioloMax: [14, 24],
    altoMax: 20,
    tentativas: 28,
    espalha: 700,
    regra: 2,
    afastamento: 220,
    altura: 48,
    sondaComArea: true,
    base: (_dim, _x, _z, mediana) => Math.max(NIVEL_DO_MAR, mediana),
    recusa: (dim, x, y, z) => (y > 130 ? "alto demais: ali neva" : temConstrucao(dim, x, y, z, OBRA.footprint) ? "há construção no terreno" : undefined),
    chegada: (center) => {
      const p = meio(pontoNoMundo(center, OBRA.entrance));
      return { ...p, y: p.y + 0.1 };
    },
    build: construir,
  });
  registerRestoreHandler(LAB_ID, registrar);
  zonasSemSpawn.push(noLaboratorio);
}

let volta = 0;
let ligado = false;
export function startLaboratorio() {
  if (ligado) return;
  ligado = true;
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    const b = ev.block;
    const alavanca = b.typeId === "minecraft:lever";
    if ((!alavanca && b.typeId !== "minecraft:chest") || !isOverworld(b.dimension)) return;
    const bau = alavanca ? undefined : ehBau(b.location);
    if (alavanca ? !ehAlavanca(b.location) : !bau) return;
    // a alavanca não vira: nenhum bloco muda
    ev.cancel = true;
    if (!ev.isFirstEvent) return;
    const p = ev.player;
    const onde = { ...b.location };
    system.run(() => {
      if (!p.isValid) return;
      if (bau) abreBau(p, bau.center, bau.i);
      else puxaAlavanca(p, onde);
    });
  });
  const protegido = (tipo: string, q: Vector3) => (tipo === "minecraft:chest" ? !!ehBau(q) : tipo === "minecraft:lever" && ehAlavanca(q));
  world.beforeEvents.playerBreakBlock.subscribe((ev) => {
    if (isOverworld(ev.block.dimension) && protegido(ev.block.typeId, ev.block.location)) ev.cancel = true;
  });
  world.beforeEvents.explosion.subscribe((ev) => {
    if (!isOverworld(ev.dimension) || !prontos().length) return;
    const todos = ev.getImpactedBlocks();
    const fica = todos.filter((b) => !protegido(b.typeId, b.location));
    if (fica.length !== todos.length) ev.setImpactedBlocks(fica);
  });
  system.runInterval(() => {
    if (!prontos().length) return;
    volta++;
    for (const p of world.getAllPlayers())
      try {
        if (isOverworld(p.dimension)) for (const s of prontos()) ar(p, s.center, volta);
      } catch (e) {
        log("laboratorio:", String(e));
      }
  }, 10);
}
