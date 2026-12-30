// ======================= ANFITEATRO EM RUÍNAS =======================
// Desenho em art/vilas/anfiteatro.py (peças de até 32³ + anfiteatro_dados.ts). Aqui fica o lugar no mundo: nascimento
// raro na floresta, as três máscaras de pedra que acendem e o baú escondido no fundo do palco. A luta é de outro módulo,
// que usa anfiteatros(), pontoNoMundo() e acendeMascara().
import { ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import type { Dimension } from "@minecraft/server";
import { temConstrucao } from "../core/construcao";
import { worldGet, worldSet } from "../core/data";
import { hashStr, isOverworld, log, msg, rng, zonasSemSpawn } from "../core/util";
import { ANFITEATRO, type Local } from "./anfiteatro_dados";
import { ALCANCE, terreno } from "./anfiteatro_terreno";
import { pergaminhos } from "./castles";
import { clearStaleSitesNear, registerDiscoverySite, registerRestoreHandler } from "./dungeons";
import { placeBuilding } from "./estruturas";
import { nearbySites, registerStructureType, structureSites } from "./placement";

export const ANFITEATRO_ID = "anfiteatro";
export const NOME_ANFITEATRO = "Teatro em ruínas";
export type Mascara = "riso" | "choro" | "furia";
export const MASCARAS: Mascara[] = ["riso", "choro", "furia"];
export const APAGADA = "minecraft:polished_blackstone";
export const ACESA: Record<Mascara, string> = { riso: "fendas:mascara_riso", choro: "fendas:mascara_choro", furia: "fendas:mascara_furia" };
const DA_MASCARA = new Set(["minecraft:air", APAGADA, ...Object.values(ACESA)]);
const COR_LUZ = ["fendas:luz_fria", "fendas:luz_ambar"];
/** bloco de cima da água do mar e dos rios: o chão nunca fica abaixo dele */
const NIVEL_DO_MAR = 62;
/** distância mínima de uma vila, construída ou só prevista */
export const LONGE_DE_VILA = 250;

export interface Sitio {
  key: string;
  /** onde se fica de pé no meio da arena */
  center: Vector3;
}

export function pontoNoMundo(sitio: Sitio, local: Local): Vector3 {
  return { x: sitio.center.x + local.dx, y: sitio.center.y + local.dy, z: sitio.center.z + local.dz };
}
export const sitioDe = (center: Vector3): Sitio => ({ key: `${Math.round(center.x)}_${Math.round(center.z)}`, center });

let cache: { t: number; v: Sitio[] } = { t: -9999, v: [] };
/** anfiteatros prontos (também os de teste); relê o registro a cada 5 s */
export function anfiteatros(): Sitio[] {
  if (system.currentTick - cache.t > 100)
    cache = { t: system.currentTick, v: structureSites({ includeForce: true }).filter((q) => q.type === ANFITEATRO_ID && q.status === "done" && q.center).map((q) => sitioDe(q.center!)) };
  return cache.v;
}
export const noAnfiteatro = (loc: Vector3) => anfiteatros().some((s) => Math.hypot(loc.x - s.center.x, loc.z - s.center.z) < ANFITEATRO.plano + 4 && Math.abs(loc.y - s.center.y) < 30);

// ---------------- as três máscaras ----------------
/** o que cada parede deve mostrar; fica no mundo, para uma queda do servidor não deixar máscara acesa */
interface Parede {
  c: Vector3;
  f: Mascara | "";
}
const CHAVE = "anf_mascaras";
const paredes = () => worldGet<Record<string, Parede>>(CHAVE, {});
/** paredes que ainda não mostram o que foi pedido (terreno descarregado) */
const pendentes = new Set<string>();

/** troca só as células que acendem; false se alguma não está carregada */
function pinta(dim: Dimension, s: Sitio, qual: Mascara | undefined): boolean {
  let tudo = true;
  for (const nome of MASCARAS) {
    const quer = nome === qual ? ACESA[nome] : APAGADA;
    for (const p of ANFITEATRO.mascaras[nome]) {
      try {
        const b = dim.getBlock(pontoNoMundo(s, p));
        if (!b) tudo = false;
        else if (b.typeId !== quer && DA_MASCARA.has(b.typeId)) b.setType(quer);
      } catch {
        tudo = false;
      }
    }
  }
  return tudo;
}

function aplica(key: string) {
  const todas = paredes();
  const q = todas[key];
  if (!q) return void pendentes.delete(key);
  if (!pinta(world.getDimension("overworld"), { key, center: q.c }, q.f || undefined)) return void pendentes.add(key);
  pendentes.delete(key);
  if (!q.f) {
    delete todas[key];
    worldSet(CHAVE, todas);
  }
}

/** acende uma máscara e apaga as outras; undefined apaga todas */
export function acendeMascara(sitio: Sitio, qual: Mascara | undefined): void {
  const todas = paredes();
  todas[sitio.key] = { c: sitio.center, f: qual ?? "" };
  worldSet(CHAVE, todas);
  aplica(sitio.key);
}

/** depois de uma queda, a luta não existe mais: tudo o que ficou aceso se apaga assim que o terreno carregar */
export function apagaTudo() {
  const todas = paredes();
  for (const [key, q] of Object.entries(todas)) {
    q.f = "";
    pendentes.add(key);
  }
  worldSet(CHAVE, todas);
}
export function tentaPendentes() {
  for (const key of [...pendentes]) aplica(key);
}

// ---------------- obra ----------------
export function* construir(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const t0 = system.currentTick;
  const cx = Math.floor(center.x), cz = Math.floor(center.z), y0 = Math.round(center.y);
  const s = sitioDe({ x: cx + 0.5, y: y0, z: cz + 0.5 });
  clearStaleSitesNear(center, 60);
  yield* terreno(dim, { x: cx, y: 0, z: cz }, y0 - 1);
  let pecas = 0;
  for (const p of ANFITEATRO.pecas) {
    try {
      placeBuilding(dim, p.id, { x: cx + p.dx, y: y0 + p.dy, z: cz + p.dz }, 0);
      pecas++;
    } catch (err) {
      log("anfiteatro: peça falhou", p.id, String(err));
    }
    yield;
  }
  let luzes = 0;
  for (const [dx, dy, dz, cor] of ANFITEATRO.luzes) {
    try {
      const b = dim.getBlock(pontoNoMundo(s, { dx, dy, dz }));
      if (b?.isAir) b.setType(COR_LUZ[cor]), luzes++;
    } catch {}
    if (luzes % 20 === 0) yield;
  }
  registrar(center, siteId);
  // capim arrancado solta itens alguns instantes depois; só os de planta, para não levar nada de jogador
  for (const espera of [10, 40, 80]) {
    system.runTimeout(() => {
      try {
        for (const e of dim.getEntities({ type: "minecraft:item", location: center, maxDistance: 80 })) {
          const it = (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId ?? "";
          if (/wheat_seeds|sapling|short_grass|fern|flower|poppy|dandelion|orchid|sugar_cane|reeds|waterlily|lily_pad|vine|mushroom|dry_grass|bush|stick|apple|kelp|seagrass|leaf_litter/.test(it)) e.remove();
        }
      } catch {}
    }, espera);
  }
  log(`${ANFITEATRO_ID} (${siteId}) montado @ ${cx},${y0 - 1},${cz}: ${pecas}/${ANFITEATRO.pecas.length} peças, ${luzes} luzes, ${system.currentTick - t0} ticks`);
}

function registrar(center: Vector3, siteId: string) {
  registerDiscoverySite(siteId, NOME_ANFITEATRO, pontoNoMundo(sitioDe(center), ANFITEATRO.chegada));
  cache.t = -9999;
}

// ---------------- baú do fundo do palco ----------------
export const bauDe = (s: Sitio) => pontoNoMundo(s, ANFITEATRO.bau);
/** quem pode abrir o baú: a luta troca `podeAbrir` para reconhecer quem já venceu o ator (sem ela, ninguém) */
export const gancho: { podeAbrir: (p: Player) => boolean } = { podeAbrir: () => false };
const chaveBau = (s: Sitio) => `anf_bau_${s.key}`;
export function saqueDoAnfiteatro(semente: string, p?: Player): ItemStack[] {
  const r = rng(hashStr(semente));
  const item = (id: string, n: number) => new ItemStack(id, n);
  return [...pergaminhos(r, 1, false, p), item("minecraft:emerald", r.int(6, 12)), item("minecraft:gold_ingot", r.int(3, 6)), item("minecraft:golden_apple", 1), item("fendas:pocao_cura_2", 1)];
}
/** cada jogador leva a sua parte uma vez; true se entregou */
export function abreBau(p: Player, s: Sitio): boolean {
  if (!gancho.podeAbrir(p)) {
    msg(p, "§7A tampa não cede. A peça ainda não acabou.");
    return false;
  }
  const ja = worldGet<string[]>(chaveBau(s), []);
  if (ja.includes(p.id)) {
    msg(p, "§7Não há mais nada seu aqui.");
    return false;
  }
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return false;
  for (const it of saqueDoAnfiteatro(`${s.key}:${p.id}`, p)) {
    const sobra = inv.addItem(it);
    if (sobra) p.dimension.spawnItem(sobra, p.location);
  }
  worldSet(chaveBau(s), [...ja, p.id]);
  msg(p, "§6Atrás da cena, alguém guardou uma parte para você.");
  p.playSound("random.chestopen");
  return true;
}

const mesma = (a: Vector3, b: Vector3) => Math.floor(a.x) === Math.floor(b.x) && Math.floor(a.y) === Math.floor(b.y) && Math.floor(a.z) === Math.floor(b.z);
const sitioDoBau = (q: Vector3) => anfiteatros().find((s) => mesma(q, bauDe(s)));
/** o baú e as células das máscaras não se quebram */
export const protegido = (q: Vector3) =>
  anfiteatros().some((s) => mesma(q, bauDe(s)) || (Math.hypot(q.x - s.center.x, q.z - s.center.z) < 30 && MASCARAS.some((m) => ANFITEATRO.mascaras[m].some((p) => mesma(q, pontoNoMundo(s, p))))));

zonasSemSpawn.push(noAnfiteatro);

registerStructureType({
  id: ANFITEATRO_ID,
  regionSize: 2200,
  triggerRadius: 200,
  minDistFromSpawn: 700,
  footprint: ANFITEATRO.plano,
  loadRadius: ALCANCE + 2,
  semNivelar: true,
  sondaComArea: true,
  testeForaDoBioma: true,
  // floresta, bétulas, floresta escura e taiga (conferido contra mojang-biomes.json)
  biomeSomente: ["forest", "taiga"],
  biomeAvoid: ["cold", "frozen", "ice", "snow", "crimson", "warped", "flower", "dappled"],
  aguaMax: 0.12,
  // mesma lição da Abadia: exigir terreno quase plano não acha lugar (medir com fendas:simanfiteatrolugar)
  mioloMax: [10, 16],
  altoMax: 18,
  tentativas: 28,
  espalha: 700,
  regra: 1,
  afastamento: 260,
  altura: ANFITEATRO.altura + 2,
  base: (_dim, _x, _z, mediana) => Math.max(NIVEL_DO_MAR, mediana),
  recusa: (dim, x, y, z) =>
    temConstrucao(dim, x, y, z, ANFITEATRO.plano + 6)
      ? "há construção no terreno"
      : nearbySites({ x, y, z }, { group: "vila", regions: 1 }).some((v) => v.dist < LONGE_DE_VILA)
        ? "perto de uma vila"
        : undefined,
  chegada: (center) => {
    const p = pontoNoMundo(sitioDe(center), ANFITEATRO.chegada);
    return { ...p, y: p.y + 0.1 };
  },
  build: construir,
});
registerRestoreHandler(ANFITEATRO_ID, registrar);

export function startAnfiteatro() {
  system.run(apagaTudo);
  system.runInterval(() => {
    try {
      tentaPendentes();
    } catch (e) {
      log("anfiteatro:", String(e));
    }
  }, 40);
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    const b = ev.block;
    if (b.typeId !== "minecraft:chest" || !isOverworld(b.dimension)) return;
    const s = sitioDoBau(b.location);
    if (!s) return;
    ev.cancel = true;
    const p = ev.player;
    if (ev.isFirstEvent) system.run(() => void (p.isValid && abreBau(p, s)));
  });
  world.beforeEvents.playerBreakBlock.subscribe((ev) => {
    const t = ev.block.typeId;
    if ((t === "minecraft:chest" || DA_MASCARA.has(t)) && isOverworld(ev.block.dimension) && protegido(ev.block.location)) ev.cancel = true;
  });
  world.beforeEvents.explosion.subscribe((ev) => {
    if (!isOverworld(ev.dimension) || !anfiteatros().length) return;
    const todos = ev.getImpactedBlocks();
    const fica = todos.filter((b) => !((b.typeId === "minecraft:chest" || DA_MASCARA.has(b.typeId)) && protegido(b.location)));
    if (fica.length !== todos.length) ev.setImpactedBlocks(fica);
  });
}
