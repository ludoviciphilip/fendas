// ======================= COVEN DAS TRÊS PEDRAS =======================
// Desenho em art/vilas/coven.py (peças de até 32³ + coven_dados.ts). Aqui fica o jogo: clareira encaixada no
// terreno, cultistas de guarda (não voltam depois de mortos), baú por jogador e a noite de ritual (só visual e som).
import { BlockPermutation, Dimension, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { worldGet, worldSet } from "../core/data";
import { CONQUISTA, FONTE, porDestino } from "../build/fontes";
import { escolhe } from "../magia/supremas";
import { conquista } from "../quests/concede";
import { fxFor, hashStr, isOverworld, log, msg, rng, zonasSemSpawn } from "../core/util";
import { spawnMob } from "../realm/mobs";
import { temConstrucao } from "./abadia";
import { SUBZONA, reforcarLuzes } from "./atmosfera";
import { pergaminhos } from "./castles";
import { ILUMINA, PecaDeLuz, forcaDaLuz, iluminaPara } from "./luz";
import { COVEN, type Ponto } from "./coven_dados";
import { NOITE, NOME_COVEN, noiteDeRitual } from "./coven_ritual";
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
export function saqueDoCoven(semente: string, p?: Player): ItemStack[] {
  const r = rng(hashStr(semente));
  const item = (id: string, n: number) => new ItemStack(id, n);
  return [...pergaminhos(r, 2, false, p), item("minecraft:diamond", r.int(2, 4)), item("fendas:pena_celeste", r.int(12, 20)), item("minecraft:golden_apple", 1), item("fendas:pocao_cura_2", 1), item("minecraft:emerald", r.int(4, 8))];
}
/** guardas de pé; mortos não voltam, então uma vez limpo o coven fica limpo */
export const guardasDePe = (dim: Dimension, s: Sitio) =>
  dim.getEntities({ tags: [tagDe(s.key), TAG_GUARDA_COVEN] }).filter((e) => ((e.getComponent("minecraft:health") as { currentValue: number } | undefined)?.currentValue ?? 0) > 0).length;
/** o prêmio certo do baú: o que o registro dá no coven sem pedir missão. Vale para quem já tinha levado o saque */
function premioDoCoven(p: Player): boolean {
  if (!CONQUISTA.ligada) return false;
  const id = escolhe(p, porDestino("coven").filter((i) => FONTE[i].molde === "nenhum"));
  return !!id && conquista(p, id);
}
/** cada jogador leva a sua parte uma vez, com o coven limpo; true se entregou */
export function abreBau(p: Player, s: Sitio): boolean {
  const ja = worldGet<string[]>(chaveBau(s), []);
  if (ja.includes(p.id)) {
    if (premioDoCoven(p)) return true;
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
  for (const it of saqueDoCoven(`${s.key}:${p.id}`, p)) {
    const sobra = inv.addItem(it);
    if (sobra) p.dimension.spawnItem(sobra, p.location);
  }
  worldSet(chaveBau(s), [...ja, p.id]);
  msg(p, "§6O baú guardava uma parte para você.");
  premioDoCoven(p);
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
  for (const [dx, dy, dz, tam, comum, noRitual] of COVEN.fogo) {
    const quer = ritual ? noRitual : comum;
    for (let parte = 0; parte < Math.max(comum, noRitual); parte++) {
      const b = dim.getBlock(no(s.center, [dx, dy + parte, dz]));
      // bloco de outra coisa (obra de alguém) fica como está
      if (!b || !(b.isAir || b.typeId === FOGO)) continue;
      if (parte >= quer) {
        if (b.typeId === FOGO) b.setType("minecraft:air"), n++;
        continue;
      }
      if (b.typeId === FOGO && b.permutation.getState("fendas:ritual" as any) === ritual && b.permutation.getState("fendas:parte" as any) === parte) continue;
      b.setPermutation(BlockPermutation.resolve(FOGO, { "fendas:tam": tam, "fendas:parte": parte, "fendas:ritual": ritual } as any));
      n++;
    }
  }
  return n;
}

/** distâncias, em blocos no plano: além delas nada é desenhado nem tocado */
export const PERTO = { halo: 96, luz: 64, brasas: 48, som: 40 };
const VERDE: [number, number, number, number] = [0.55, 1, 0.6, 0.9];
const NEVOA_ROXA: [number, number, number, number] = [0.46, 0.28, 0.7, 0.08];
/** quanto a noite de ritual aumenta a luz */
const NO_RITUAL = 1.4;
const LUAR_ALFA = 0.16;

/** peças de luz para quem está em `de`: o fogo, o chão, as três pedras e duas fontes âmbar (no ritual, as velas) */
export function luzesDo(s: Sitio, de: Vector3, ritual: boolean): PecaDeLuz[] {
  const fogo = meio(pontoNoMundo(s.center, COVEN.centro));
  const g = ritual ? 1.3 : 1;
  const out: PecaDeLuz[] = [
    { id: "fendas:coven_brilho", em: { x: fogo.x, y: fogo.y + (ritual ? 3 : 2), z: fogo.z }, alcance: PERTO.halo, alfa: 0.34, vars: { rx: 4 * g, rz: 4 * g } },
    { id: "fendas:coven_poca", em: { x: fogo.x, y: fogo.y + 0.08, z: fogo.z }, alcance: PERTO.luz, alfa: 0.2, vars: { rx: 11 * g, rz: 11 * g } },
  ];
  for (const [dx, dy, dz, nx, nz] of COVEN.faces)
    out.push({ id: "fendas:coven_parede", em: meio(pontoNoMundo(s.center, { dx, dy, dz })), alcance: PERTO.halo, alfa: 0.3, vars: { rx: 3.5, rz: 6 * g, dx: nx, dz: nz } });
  const fontes = ritual ? COVEN.monolitos.map((m) => meio(pontoNoMundo(s.center, { dx: m.dx, dy: COVEN.na + 6, dz: m.dz }))) : COVEN.lanternas.map((v) => meio(no(s.center, v)));
  const perto = fontes.sort((a, b) => Math.hypot(a.x - de.x, a.z - de.z) - Math.hypot(b.x - de.x, b.z - de.z)).slice(0, ritual ? 3 : 2);
  // o luar: só em noite comum (no ritual as fontes das velas já enchem o teto de partículas)
  const hora = world.getTimeOfDay();
  if (!ritual && hora >= NOITE[0] && hora < NOITE[1]) {
    const L = COVEN.luar;
    out.push({ id: "fendas:abadia_feixe", em: meio(pontoNoMundo(s.center, L)), alcance: PERTO.halo, alfa: LUAR_ALFA, vars: { dx: L.rx, dy: L.ry, dz: L.rz, meio: L.meio, larg: L.larg } });
  }
  // o brilho das velas vem um pouco para a frente, senão a pedra o esconde
  for (const em of perto)
    out.push({ id: "fendas:coven_ambar", em: { x: em.x, y: em.y + 0.3, z: em.z }, alcance: PERTO.luz, alfa: ritual ? 0.22 : 0.3, frente: ritual ? 4 : 0, vars: { rx: ritual ? 3 : 1.4, rz: ritual ? 3 : 1.4 } });
  return out;
}

/** partículas e sons de um jogador; chamado a cada 10 ticks (`volta` conta as chamadas).
 *  Devolve quantas partículas pediu. Vivas ao mesmo tempo: no máximo 20 (cada peça de luz tem duas). */
export function efeitos(p: Player, s: Sitio, ritual: boolean, volta: number): number {
  const fogo = meio(pontoNoMundo(s.center, COVEN.centro));
  const longe = Math.hypot(p.location.x - fogo.x, p.location.z - fogo.z);
  if (longe > PERTO.halo) return 0;
  let n = 0;
  if (volta % (ILUMINA.passo / 10) === 0) {
    const forca = forcaDaLuz(world.getTimeOfDay(), world.getDynamicProperty("fendas:clima") === true, system.currentTick) * (ritual ? NO_RITUAL : 1);
    n += iluminaPara(p, luzesDo(s, p.location, ritual), forca);
  }
  if (longe > PERTO.brasas) return n;
  const em = (r: number, y: number): Vector3 => ({ x: fogo.x + (Math.random() - 0.5) * r, y: fogo.y + y, z: fogo.z + (Math.random() - 0.5) * r });
  // brasas do fogo: 2 vivas (no ritual sobem mais alto)
  if (volta % 2 === 0) fxFor([p], "fendas:mote", em(3, ritual ? 2 + Math.random() * 5 : 1 + Math.random()), { color: VERDE, count: 1, speed: ritual ? 0.4 : 0.25, life: 2 }), n++;
  // névoa rasteira: larga, baixa e quase transparente, sempre além da arena (2 vivas)
  if (volta % 8 === 0) {
    const a = Math.random() * Math.PI * 2;
    fxFor([p], "fendas:nevoa", { x: fogo.x + Math.cos(a) * 22, y: fogo.y + 0.6, z: fogo.z + Math.sin(a) * 22 }, { color: NEVOA_ROXA, count: 1, size: 3.2, radius: 5, life: 6, speed: 0.08 });
    n++;
  }
  if (longe > PERTO.som) return n;
  if (volta % 6 === 0) p.playSound("block.campfire.crackle", { location: fogo, volume: ritual ? 2.5 : 1.2, pitch: 0.7 });
  if (ritual && volta % 12 === 0) p.playSound("block.beacon.ambient", { location: fogo, volume: 2.5, pitch: 0.55 });
  if (ritual && volta % 30 === 15) p.playSound("mob.witch.ambient", { location: pontoNoMundo(s.center, COVEN.monolitos[((volta - 15) / 30) % 3]), volume: 3, pitch: 0.55 });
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
  testeForaDoBioma: true,
  biomeSomente: ["roofed_forest", "swamp", "forest", "taiga", "pale_garden", "jungle"],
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
