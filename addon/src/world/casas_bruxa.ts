// ======================= CASAS DE BRUXA =======================
// Desenho em art/vilas/casas_bruxa.py (uma peça por casa + casas_bruxa_dados.ts). Aqui fica o jogo:
// colocação, moradora, casa segura por dentro, fumaça e névoa baixa, e a luz por partícula.
// Falas, loja e pedido em quests/bruxas.ts.
import { BlockVolume, Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { fxFor, isOverworld, log, rand, zonasSemSpawn } from "../core/util";
import { MARCA } from "../magia/seguidores";
import { TAG_ALVO, TAG_PROVA } from "../magia/aula";
import { temConstrucao } from "./abadia";
import { ALCANCE_CASA, terrenoDaCasa } from "./casas_bruxa_terreno";
import { CENTRO, NA, PLANTAS, type Caixa, type Ponto } from "./casas_bruxa_dados";
import { clearStaleSitesNear, registerDiscoverySite, registerRestoreHandler } from "./dungeons";
import { connectChains, placeBuilding } from "./estruturas";
import { ILUMINA, forcaDaLuz, iluminaPara, type PecaDeLuz } from "./luz";
import { registerStructureType, structureSites } from "./placement";

export type IdCasa = keyof typeof PLANTAS;
export interface Casa {
  id: IdCasa;
  tipo: string;
  nome: string;
  moradora: string;
  entidade: string;
}
export const CASAS: Casa[] = [
  { id: "torta", tipo: "casa_bruxa_torta", nome: "Casa Torta", moradora: "Zulmira", entidade: "fendas:npc_bruxa_zulmira" },
  { id: "toco", tipo: "casa_bruxa_toco", nome: "Casa do Toco", moradora: "Vó Candeia", entidade: "fendas:npc_bruxa_candeia" },
  { id: "palafita", tipo: "casa_bruxa_palafita", nome: "Palafita da Taboa", moradora: "Taboa", entidade: "fendas:npc_bruxa_taboa" },
];
export const casaDe = (id: IdCasa) => CASAS.find((c) => c.id === id)!;
// marcas próprias: outra limpeza do mod com a mesma marca apagaria estas criaturas
export const TAG_MORADORA = "fendas_casabruxa";
export const TAG_CASA = "casabruxa:";

export interface Sitio {
  casa: Casa;
  key: string;
  center: Vector3;
}

/** canto da peça; a camada NA fica na altura do chão natural (e da água) */
const base = (c: Vector3) => ({ x: Math.round(c.x - 0.5) - CENTRO, y: Math.round(c.y) - 1 - NA, z: Math.round(c.z - 0.5) - CENTRO });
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
export const dentroDe = (s: Sitio, loc: Vector3) => naCaixa(s.center, PLANTAS[s.casa.id].dentro, loc, 0.6);

let cache: { t: number; v: Sitio[] } = { t: -9999, v: [] };
/** casas prontas (também as de teste); relê o registro a cada 5 s */
export function casasProntas(agora = false): Sitio[] {
  if (agora || system.currentTick - cache.t > 100)
    cache = {
      t: system.currentTick,
      v: structureSites({ includeForce: true }).flatMap((q) => {
        const casa = CASAS.find((c) => c.tipo === q.type);
        return casa && q.status === "done" && q.center ? [{ casa, key: `${Math.round(q.center.x)}_${Math.round(q.center.z)}`, center: q.center }] : [];
      }),
    };
  return cache.v;
}
export const dentroDeCasa = (loc: Vector3) => casasProntas().some((s) => dentroDe(s, loc));

// ---------------- onde pode nascer ----------------
/** bloco de cima da água do mar e dos rios */
const NIVEL_DO_MAR = 62;
/** o chão da peça fica na altura do terreno mais baixo dali (no pântano, o nível da água de lá) */
function altura(dim: Dimension, x: number, z: number, mediana: number): number {
  const ys: number[] = [];
  for (let dx = -18; dx <= 18; dx += 6)
    for (let dz = -18; dz <= 18; dz += 6) {
      try {
        let b = dim.getTopmostBlock({ x: x + dx, z: z + dz });
        while (b && /leaves|_log$|_wood$|mushroom|short_grass|tall_grass|fern|vine|lily|bush|flower|snow_layer|seagrass|bamboo/.test(b.typeId)) b = b.below();
        if (b) ys.push(b.y);
      } catch {}
    }
  ys.sort((a, b) => a - b);
  return Math.max(NIVEL_DO_MAR, ys.length ? ys[Math.floor(ys.length * 0.35)] : mediana);
}

// ---------------- obra ----------------
function* construir(casa: Casa, dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const t0 = system.currentTick;
  const c = base(center);
  const meioDaPeca = { x: c.x + CENTRO, z: c.z + CENTRO };
  clearStaleSitesNear(center, 40);
  yield* terrenoDaCasa(dim, meioDaPeca, c.y + NA, NA);
  const [w, h, d] = PLANTAS[casa.id].tamanho;
  placeBuilding(dim, `casa_bruxa_${casa.id}`, c, 0);
  yield;
  try {
    connectChains(dim, c, { x: c.x + w - 1, y: c.y + h - 1, z: c.z + d - 1 });
  } catch (err) {
    log("casa de bruxa: correntes falharam", String(err));
  }
  registrar(casa, center, siteId);
  // capim arrancado solta itens alguns ticks depois; só os de planta, para não levar nada de jogador
  for (const espera of [10, 40]) {
    system.runTimeout(() => {
      try {
        for (const e of dim.getEntities({ type: "minecraft:item", location: center, maxDistance: 40 })) {
          const it = (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId ?? "";
          if (/wheat_seeds|sapling|short_grass|fern|flower|poppy|dandelion|orchid|sugar_cane|reeds|waterlily|lily_pad|vine|mushroom|dry_grass|bush|stick|apple|seagrass/.test(it)) e.remove();
        }
      } catch {}
    }, espera);
  }
  log(`${casa.tipo} (${siteId}) montada @ ${c.x},${c.y + NA},${c.z}, ${system.currentTick - t0} ticks`);
}

function registrar(casa: Casa, center: Vector3, siteId: string) {
  registerDiscoverySite(siteId, casa.nome, { ...pontoNoMundo(center, PLANTAS[casa.id].entrada) });
  cache.t = -9999;
}

// ---------------- moradora ----------------
const EST = { parado: 0, falar: 1, mexer: 2 };
/** quem está em conversa, por casa: até quando a moradora fica na pose de falar */
const falando = new Map<string, number>();
export const poeFalando = (key: string, ticks = 120) => falando.set(key, system.currentTick + ticks);

/** recoloca a moradora se sumiu, a mantém no posto e escolhe a pose; só onde o chunk está carregado */
export function cuidaMoradora(dim: Dimension, s: Sitio, jogadores: Player[] = []): Entity | undefined {
  const P = PLANTAS[s.casa.id];
  const pos = meio(pontoNoMundo(s.center, P.moradora));
  try {
    if (!dim.isChunkLoaded(pos) || !dim.getBlock(pos)) return;
    const tag = TAG_CASA + s.key;
    const found = dim.getEntities({ tags: [tag] });
    if (found.length > 1) found.slice(1).forEach((e) => e.remove());
    let e: Entity | undefined = found[0];
    if (!e) {
      e = dim.spawnEntity(s.casa.entidade as never, pos);
      e.addTag(tag);
      e.addTag(TAG_MORADORA);
    }
    e.nameTag = `§d${s.casa.moradora}`;
    const perto = jogadores.filter((p) => dentroDe(s, p.location) || Math.hypot(p.location.x - pos.x, p.location.y - pos.y, p.location.z - pos.z) < 5);
    const estado = (falando.get(s.key) ?? 0) > system.currentTick ? EST.falar : perto.length ? EST.parado : EST.mexer;
    if (e.getProperty("fendas:estado") !== estado) e.setProperty("fendas:estado", estado);
    const olha = perto[0]?.location ?? meio(pontoNoMundo(s.center, P.caldeirao));
    e.teleport(pos, { facingLocation: { x: olha.x, y: pos.y, z: olha.z } });
    return e;
  } catch (err) {
    log("casa de bruxa: moradora falhou", s.casa.moradora, String(err));
  }
}

// ---------------- casa segura ----------------
/** o que não fica dentro de casa; companheiros, alvos de aula e testes ficam */
export function intruso(e: Entity): boolean {
  if (e.typeId === "minecraft:player" || e.typeId.startsWith("fendas:npc")) return false;
  if ([TAG_ALVO, TAG_PROVA, MARCA, "fendas_missao", "fendas_teste"].some((t) => e.hasTag(t))) return false;
  return e.hasTag("fendas_mob") || (e.typeId.startsWith("minecraft:") && e.matches({ families: ["monster"] }));
}
/** quem entrou andando volta para fora, sem morrer: chefe ou alvo de missão não some */
export function expulsa(dim: Dimension, s: Sitio): number {
  let n = 0;
  const fora = meio(pontoNoMundo(s.center, PLANTAS[s.casa.id].entrada));
  for (const e of dim.getEntities({ location: meio(pontoNoMundo(s.center, PLANTAS[s.casa.id].moradora)), maxDistance: 14 })) {
    try {
      if (intruso(e) && dentroDe(s, e.location)) e.teleport(fora), n++;
    } catch {}
  }
  return n;
}

/** a neve do jogo às vezes assenta debaixo do telhado: dentro de casa (e na soleira) ela sai */
export function varreNeve(dim: Dimension, s: Sitio): void {
  const { dentro: d, porta } = PLANTAS[s.casa.id];
  const de = pontoNoMundo(s.center, { dx: d.x0, dy: d.y0, dz: Math.min(d.z0, porta.dz - 1) });
  const ate = pontoNoMundo(s.center, { dx: d.x1, dy: d.y1, dz: d.z1 });
  try {
    dim.fillBlocks(new BlockVolume(de, ate), "minecraft:air", { blockFilter: { includeTypes: ["minecraft:snow_layer"] }, ignoreChunkBoundErrors: true });
  } catch {}
}

// ---------------- luz e ar ----------------
const PARTICULA = ["fendas:casa_janela", "fendas:casa_brasa", "fendas:casa_reflexo"];
/** até onde a luz de uma casa se desenha, no plano */
export const ALCANCE_LUZ = 48;
export function pecasDaCasa(s: Sitio): PecaDeLuz[] {
  const b = base(s.center);
  return PLANTAS[s.casa.id].luzes.map(([tipo, x, y, z, rx, rz, alfa]) => ({ id: PARTICULA[tipo], em: { x: b.x + x, y: b.y + y, z: b.z + z }, alcance: ALCANCE_LUZ, alfa, vars: { rx, rz } }));
}
/** névoa do brejo: baforadas largas, baixas e quase transparentes (uma só, forte, parecia uma bola) */
function nevoa(p: Player, s: Sitio) {
  const q = pontoNoMundo(s.center, PLANTAS[s.casa.id].nevoa);
  const a = rand.next() * Math.PI * 2, r = 7 + rand.next() * 9;
  fxFor([p], "fendas:nevoa", { x: s.center.x + Math.cos(a) * r, y: q.y - 0.4, z: s.center.z + Math.sin(a) * r }, { color: [0.6, 0.7, 0.66, 0.07], count: 3, size: 3.4, radius: 7, life: 9, speed: 0.08 });
}

for (const casa of CASAS) {
  registerStructureType({
    id: casa.tipo,
    regionSize: 1100,
    triggerRadius: 130,
    footprint: 15,
    loadRadius: ALCANCE_CASA + 2,
    semNivelar: true,
    testeForaDoBioma: true,
    biomeSomente: ["swamp", "roofed", "forest", "taiga", "pale_garden", "jungle"],
    biomeAvoid: ["ice", "snow", "cold", "frozen"],
    aceitaBiomas: ["swamp"],
    aguaMax: 0.6,
    mioloMax: [5, 8],
    altoMax: 10,
    tentativas: 24,
    espalha: 420,
    regra: 1,
    afastamento: 110,
    altura: PLANTAS[casa.id].tamanho[1] + 2,
    base: altura,
    recusa: (dim, x, y, z) => (temConstrucao(dim, x, y, z, 24) ? "há construção no terreno" : undefined),
    chegada: (center) => {
      const p = meio(pontoNoMundo(center, PLANTAS[casa.id].entrada));
      return { ...p, y: p.y + 0.1 };
    },
    build: (dim, center, siteId) => construir(casa, dim, center, siteId),
  });
  registerRestoreHandler(casa.tipo, (center, siteId) => registrar(casa, center, siteId));
}
zonasSemSpawn.push(dentroDeCasa);

let volta = 0;
export function startCasasBruxa() {
  world.afterEvents.entitySpawn.subscribe((ev) => {
    const e = ev.entity;
    system.run(() => {
      try {
        // quem NASCE dentro de casa some; quem entra andando é posto para fora (expulsa)
        if (e.isValid && isOverworld(e.dimension) && intruso(e) && !e.hasTag("fendas_nomeado") && dentroDeCasa(e.location)) e.remove();
      } catch {}
    });
  });
  system.runInterval(() => {
    const dim = world.getDimension("overworld");
    const jogadores = world.getAllPlayers().filter((p) => isOverworld(p.dimension));
    if (!jogadores.length) return;
    const desenha = volta % (ILUMINA.passo / 10) === 0;
    const sopra = volta++ % 6 === 0;
    for (const s of casasProntas()) {
      try {
        const perto = jogadores.filter((p) => Math.hypot(p.location.x - s.center.x, p.location.z - s.center.z) < 64);
        if (!perto.length || !dim.isChunkLoaded(s.center)) continue;
        cuidaMoradora(dim, s, perto);
        expulsa(dim, s);
        if (desenha) {
          // o clima guardado por magia/lua_ceu.ts (o jogo não deixa ler o tempo)
          const forca = forcaDaLuz(world.getTimeOfDay(), world.getDynamicProperty("fendas:clima") === true, system.currentTick);
          const pecas = pecasDaCasa(s);
          for (const p of perto) iluminaPara(p, pecas, forca);
        }
        if (sopra) {
          varreNeve(dim, s);
          for (const p of perto) nevoa(p, s);
        }
      } catch (e) {
        log("casa de bruxa:", String(e));
      }
    }
  }, 10);
}
