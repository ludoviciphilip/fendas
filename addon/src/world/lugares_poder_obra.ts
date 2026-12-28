// ======================= lugares_poder_obra.ts: LUGARES DE PODER (fogo, gelo, raio, sombra) =======================
// Desenho em art/vilas/lugares_poder.py (peças de até 32³ + lugares_poder_obra_dados.ts). Aqui fica o jogo: onde
// nascem, a obra no terreno, a luz e o movimento. Guardião, mana e Diário são das regras (lugares_poder_dados.ts).
import { Dimension, MolangVariableMap, Player, Vector3, system, world } from "@minecraft/server";
import { hashStr, isOverworld, log } from "../core/util";
import { temConstrucao } from "./abadia";
import { clearStaleSitesNear, registerDiscoverySite, registerRestoreHandler } from "./dungeons";
import { placeBuilding } from "./estruturas";
import { PecaDeLuz, ILUMINA, forcaDaLuz, iluminaPara } from "./luz";
import { OBRAS } from "./lugares_poder_obra_dados";
import { ALCANCE, PLANO, terrenoDePoder } from "./lugares_poder_terreno";
import { StructureTypeDef, registerStructureType, structureSites } from "./placement";

export interface TipoDeLugar {
  nome: string;
  biomas: string[];
  evita: string[];
  aceita?: string[];
  /** superfície do miolo quando a do terreno não serve */
  chao: string;
}
export const TIPOS_DE_LUGAR: Record<string, TipoDeLugar> = {
  lugar_fogo: { nome: "Pedra Partida", biomas: ["desert", "savanna", "mesa", "stony_peaks"], evita: ["ice", "snow", "cold", "frozen"], chao: "minecraft:coarse_dirt" },
  lugar_gelo: { nome: "Queda que Sobe", biomas: ["ice_plains", "ice_mountains", "cold_taiga", "frozen_peaks", "jagged_peaks", "snowy_slopes", "grove", "ice_spikes"], evita: ["ocean", "river", "beach", "cherry"], aceita: ["frozen"], chao: "minecraft:snow" },
  lugar_raio: { nome: "Árvore do Raio", biomas: ["plains", "extreme_hills", "forest", "meadow"], evita: ["crimson", "warped", "ice", "snow", "cold", "frozen", "roofed", "mega", "bamboo", "mangrove", "beach"], chao: "minecraft:grass_block" },
  lugar_sombra: { nome: "Lagoa sem Luar", biomas: ["roofed_forest", "pale_garden", "swamp", "taiga"], evita: ["ice", "snow", "cold", "frozen"], aceita: ["swamp"], chao: "minecraft:podzol" },
};
export const IDS_DE_LUGAR = Object.keys(TIPOS_DE_LUGAR);

/** distâncias no plano: além delas nada é desenhado */
export const PERTO = { luz: 96, ar: 48, som: 32 };
/** partículas vivas por jogador, no máximo */
export const TETO = 14;
/** bloco de cima da água do mar e dos rios: o chão nunca fica abaixo dele */
const NIVEL_DO_MAR = 62;
/** longe do ponto inicial, também nos pontos sorteados em volta do candidato */
const LONGE_DO_INICIO = 450;

export interface SitioDePoder {
  tipo: string;
  center: Vector3;
}
let cache: { t: number; v: SitioDePoder[] } = { t: -9999, v: [] };
/** lugares prontos (também os de teste); relê o registro a cada 5 s */
export function lugaresDePoder(agora = false): SitioDePoder[] {
  if (agora || system.currentTick - cache.t > 100)
    cache = {
      t: system.currentTick,
      v: structureSites({ includeForce: true })
        .filter((q) => q.type in TIPOS_DE_LUGAR && q.status === "done" && q.center)
        .map((q) => ({ tipo: q.type, center: q.center! })),
    };
  return cache.v;
}
/** ponto do desenho no mundo: (0,0,0) = o centro, onde se fica de pé */
export const pontoDoLugar = (center: Vector3, dx: number, dy: number, dz: number): Vector3 => ({ x: Math.floor(center.x) + dx, y: Math.round(center.y) + dy, z: Math.floor(center.z) + dz });
const noMeio = (p: Vector3): Vector3 => ({ x: p.x + 0.5, y: p.y, z: p.z + 0.5 });
export const chegadaDoLugar = (tipo: string, center: Vector3): Vector3 => {
  const c = OBRAS[tipo].chegada;
  const p = noMeio(pontoDoLugar(center, c.dx, c.dy, c.dz));
  return { ...p, y: p.y + 0.1 };
};

// ---------------- obra ----------------
function* construir(tipo: string, dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const t0 = system.currentTick;
  const obra = OBRAS[tipo];
  const c = pontoDoLugar(center, 0, 0, 0);
  clearStaleSitesNear(center, 50);
  yield* terrenoDePoder(dim, c, c.y - 1, TIPOS_DE_LUGAR[tipo].chao);
  let pecas = 0;
  for (const p of obra.pecas) {
    try {
      placeBuilding(dim, p.id, pontoDoLugar(center, p.dx, p.dy, p.dz), 0);
      pecas++;
    } catch (err) {
      log(tipo, "peça falhou", p.id, String(err));
    }
    yield;
  }
  registrar(tipo, center, siteId);
  // capim arrancado solta itens alguns instantes depois; só os de planta, para não levar nada de jogador
  for (const espera of [10, 40, 80]) {
    system.runTimeout(() => {
      try {
        for (const e of dim.getEntities({ type: "minecraft:item", location: center, maxDistance: 60 })) {
          const it = (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId ?? "";
          if (/wheat_seeds|sapling|short_grass|fern|flower|poppy|dandelion|orchid|sugar_cane|reeds|waterlily|lily_pad|vine|mushroom|dry_grass|bush|stick|apple|kelp|seagrass|cactus|snowball/.test(it)) e.remove();
        }
      } catch {}
    }, espera);
  }
  log(`${tipo} (${siteId}) montado @ ${c.x},${c.y},${c.z}: ${pecas}/${obra.pecas.length} peças, ${system.currentTick - t0} ticks`);
}

function registrar(tipo: string, center: Vector3, siteId: string) {
  registerDiscoverySite(siteId, TIPOS_DE_LUGAR[tipo].nome, chegadaDoLugar(tipo, center));
  cache.t = -9999;
}

/** a regra de cada lugar, para o jogo e para os testes */
export function defDoLugar(tipo: string): StructureTypeDef {
  const t = TIPOS_DE_LUGAR[tipo];
  return {
    id: tipo,
    // raro como o coven
    regionSize: 1800,
    triggerRadius: 200,
    minDistFromSpawn: 500,
    footprint: PLANO,
    loadRadius: ALCANCE + 2,
    semNivelar: true,
    sondaComArea: true,
    biomeSomente: t.biomas,
    biomeAvoid: t.evita,
    aceitaBiomas: t.aceita,
    aguaMax: 0.25,
    mioloMax: [8, 13],
    altoMax: 16,
    tentativas: 28,
    espalha: 700,
    regra: 1,
    afastamento: 220,
    altura: OBRAS[tipo].caixa.y1 + 2,
    base: (_dim, _x, _z, mediana) => Math.max(NIVEL_DO_MAR, mediana),
    recusa: (dim, x, y, z) => {
      const sp = world.getDefaultSpawnLocation();
      if (Math.hypot(x - sp.x, z - sp.z) < LONGE_DO_INICIO) return "perto do ponto inicial";
      return temConstrucao(dim, x, y, z, PLANO + 8) ? "há construção no terreno" : undefined;
    },
    chegada: (center) => chegadaDoLugar(tipo, center),
    build: (dim, center, id) => construir(tipo, dim, center, id),
  };
}

// ---------------- luz e movimento ----------------
/** halos e fachos do lugar para quem está com o olho em `olho`; o halo some de muito perto */
export function luzesDoLugar(s: SitioDePoder, olho: Vector3): PecaDeLuz[] {
  return OBRAS[s.tipo].pecasLuz.map((q) => {
    const p = noMeio(pontoDoLugar(s.center, 0, 0, 0));
    const em = { x: p.x + q.dx, y: p.y + q.dy, z: p.z + q.dz };
    let alfa = q.alfa;
    if (q.id === "fendas:poder_halo") {
      const some = q.vars.rx + 1;
      const d = Math.hypot(olho.x - em.x, olho.y - em.y, olho.z - em.z);
      alfa *= Math.max(0, Math.min(1, (d - some) / Math.max(1, q.vars.rx * 3 - some)));
    }
    return { id: q.id, em, alcance: q.alcance, alfa, vars: q.vars, frente: q.frente || undefined };
  });
}

/** partículas e sons de um jogador; chamado a cada 10 ticks (`volta` conta as chamadas). Devolve quantas pediu. */
export function efeitosDoLugar(p: Player, s: SitioDePoder, volta: number): number {
  const obra = OBRAS[s.tipo];
  const longe = Math.hypot(p.location.x - s.center.x, p.location.z - s.center.z);
  if (longe > PERTO.luz) return 0;
  let n = 0;
  if (volta % (ILUMINA.passo / 10) === 0) {
    const forca = forcaDaLuz(world.getTimeOfDay(), world.getDynamicProperty("fendas:clima") === true, system.currentTick);
    n += iluminaPara(p, luzesDoLugar(s, p.getHeadLocation()), forca, "poder");
  }
  if (longe > PERTO.ar) return n;
  const c = noMeio(pontoDoLugar(s.center, 0, 0, 0));
  for (const e of obra.efeitos) {
    if ((volta + e.fase) % e.cada) continue;
    const m = new MolangVariableMap();
    m.setFloat("variable.r", e.cor[0]);
    m.setFloat("variable.g", e.cor[1]);
    m.setFloat("variable.b", e.cor[2]);
    try {
      p.spawnParticle(e.id, { x: c.x + e.dx, y: c.y + e.dy + 0.5, z: c.z + e.dz }, m);
      n++;
    } catch {}
  }
  if (s.tipo === "lugar_fogo" && longe < PERTO.som && volta % 6 === 0) p.playSound("block.campfire.crackle", { location: c, volume: 1.4, pitch: 0.6 });
  return n;
}

for (const tipo of IDS_DE_LUGAR) {
  registerStructureType(defDoLugar(tipo));
  registerRestoreHandler(tipo, (center, id) => registrar(tipo, center, id));
}

let volta = 0;
export function startObraDePoder() {
  system.runInterval(() => {
    try {
      const jogadores = world.getAllPlayers().filter((p) => isOverworld(p.dimension));
      if (!jogadores.length) return;
      volta++;
      for (const p of jogadores) {
        // um lugar por vez: o mais perto
        const s = lugaresDePoder()
          .filter((q) => Math.hypot(p.location.x - q.center.x, p.location.z - q.center.z) < PERTO.luz && Math.abs(p.location.y - q.center.y) < 60)
          .sort((a, b) => Math.hypot(p.location.x - a.center.x, p.location.z - a.center.z) - Math.hypot(p.location.x - b.center.x, p.location.z - b.center.z))[0];
        if (s) efeitosDoLugar(p, s, volta + (hashStr(p.id) % 4) * 4);
      }
    } catch (e) {
      log("lugares de poder:", String(e));
    }
  }, 10);
}
