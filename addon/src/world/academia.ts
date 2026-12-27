// ======================= ACADEMIA DE MAGIA =======================
// Desenho em art/vilas/academia.py (peças de até 32³ + academia_dados.ts). Aqui fica o jogo:
// obra encaixada no terreno, luzes, baús, moradores, guardas presos à ala em ruínas e zona sem inimigos.
// Área pacífica em tudo, menos na ala em ruínas.
import { Dimension, Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { fxFor, hashStr, isOverworld, log, msg, rng, zonasSemSpawn } from "../core/util";
import { nomePara } from "../races/nomes";
import { RACE_BY_ID } from "../races/defs";
import { spawnMob } from "../realm/mobs";
import { MARCA } from "../magia/seguidores";
import { registerStructureType, structureSites } from "./placement";
import { registerDiscoverySite, registerRestoreHandler, recordChest, clearStaleSitesNear, resetChestCount } from "./dungeons";
import { connectChains, localToVila, placeBuilding } from "./estruturas";
import { acenderVila, reforcarLuzes, SUBZONA } from "./atmosfera";
import { pergaminhos } from "./castles";
import { TAG_ALVO, TAG_PROVA } from "../magia/aula";
import { ILUMINA, forcaDaLuz, iluminaPara } from "./luz";
import { ALCANCE_LUZ, acendeAcademia, ondeFica, pecasDaAcademia } from "./academia_luz";
import { OBSERVATORIO } from "./academia_luz_dados";
import { MARCOS, VILA_LAYOUTS } from "./vila_layouts";
import { ACADEMIA, type Caixa, type Ponto } from "./academia_dados";

export const ACADEMIA_ID = "academia_magia";
const ARTE = "academia";
export const TAG_ACADEMIA = "fendas_academia";
export const TAG_GUARDA = "fendas_acad_guard";
/** meia largura e meia profundidade do desenho */
const MEIO_X = ACADEMIA.tamanho[0] / 2;
const MEIO_Z = ACADEMIA.tamanho[2] / 2;
const ALTURA = ACADEMIA.tamanho[1];

const base = (c: Vector3) => ({ x: Math.round(c.x - 0.5), y: Math.round(c.y) - 1, z: Math.round(c.z - 0.5) });
/** ponto do desenho no mundo (canto do bloco) */
export function pontoNoMundo(center: Vector3, p: Ponto): Vector3 {
  const b = base(center);
  return { x: b.x + p.dx, y: b.y + p.dy, z: b.z + p.dz };
}
const meio = (p: Vector3): Vector3 => ({ x: p.x + 0.5, y: p.y, z: p.z + 0.5 });
export function naCaixa(center: Vector3, c: Caixa, loc: Vector3, folga = 0): boolean {
  const b = base(center);
  const x = loc.x - b.x, y = loc.y - b.y, z = loc.z - b.z;
  return x >= c.x0 - folga && x < c.x1 + 1 + folga && y >= c.y0 - folga && y < c.y1 + 1 + folga && z >= c.z0 - folga && z < c.z1 + 1 + folga;
}
/** dentro da academia e fora da ala em ruínas */
export function pacificaEm(center: Vector3, loc: Vector3): boolean {
  const b = base(center);
  const x = loc.x - b.x, y = loc.y - b.y, z = loc.z - b.z;
  return x >= -MEIO_X - 2 && x <= MEIO_X + 2 && z >= -MEIO_Z - 2 && z <= MEIO_Z + 2 && y >= -4 && y <= ALTURA + 8 && !naCaixa(center, ACADEMIA.ruina, loc);
}

export interface Sitio {
  key: string;
  center: Vector3;
}
let cache: { t: number; v: Sitio[] } = { t: -9999, v: [] };
/** academias prontas (também as de teste); relê o registro a cada 5 s */
export function academias(agora = false): Sitio[] {
  if (agora || system.currentTick - cache.t > 100)
    cache = {
      t: system.currentTick,
      v: structureSites({ includeForce: true })
        .filter((q) => q.type === ACADEMIA_ID && q.status === "done" && q.center)
        .map((q) => ({ key: `${Math.round(q.center!.x)}_${Math.round(q.center!.z)}`, center: q.center! })),
    };
  return cache.v;
}
export const areaPacifica = (loc: Vector3) => academias().some((s) => pacificaEm(s.center, loc));

// ---------------- obra ----------------
const ROCHA = new Set(["deepslate", "cobbled_deepslate", "blackstone", "tuff", "moss_block", "stone_bricks", "tuff_bricks", "deepslate_bricks", "cracked_stone_bricks", "stone", "andesite", "cobblestone", "mossy_cobblestone", "snow"].map((n) => "minecraft:" + n));
/** o que não serve de chão: a raiz do penhasco atravessa */
const MOLE = /:air$|water|lava|leaves|_log$|_wood$|sapling|snow_layer|short_grass|tall_grass|fern|flower|vine|mushroom|bush|kelp|seagrass|bamboo/;
const bloco = (dim: Dimension, p: Vector3) => {
  try {
    return dim.getBlock(p);
  } catch {
    return undefined;
  }
};
const firme = (dim: Dimension, p: Vector3) => {
  const b = bloco(dim, p);
  return !!b && !MOLE.test(b.typeId) && !b.typeId.includes("luz_");
};

/** onde o terreno é mais baixo que a camada 0 do desenho, o rochedo desce até ele */
function* raiz(dim: Dimension, c: Vector3): Generator<void, number, void> {
  let n = 0, col = 0;
  for (let dx = -MEIO_X; dx < MEIO_X; dx++)
    for (let dz = -MEIO_Z; dz < MEIO_Z; dz++) {
      const x = c.x + dx, z = c.z + dz;
      const topo = bloco(dim, { x, y: c.y, z });
      if (topo && ROCHA.has(topo.typeId))
        for (let y = c.y - 1; y > c.y - 48; y--) {
          const b = bloco(dim, { x, y, z });
          if (!b || !MOLE.test(b.typeId)) break;
          try {
            b.setType((x * 7 + z * 13) % 5 === 0 ? "minecraft:blackstone" : "minecraft:deepslate");
            n++;
          } catch {}
          if (n % 200 === 0) yield;
        }
      if (++col % 120 === 0) yield;
    }
  return n;
}

/** a escada começa no chão do desenho; se o terreno da frente for mais baixo, ela continua descendo */
function* escadaDeFora(dim: Dimension, center: Vector3): Generator<void, number, void> {
  const e = pontoNoMundo(center, ACADEMIA.entrada);
  const y0 = e.y - 1;
  let k = 1;
  for (; k <= 20; k++) {
    const z = e.z - k, y = y0 - k + 1;
    if (firme(dim, { x: e.x, y: y - 1, z })) break;
    for (let dx = -2; dx <= 2; dx++) {
      const x = e.x + dx;
      try {
        // degrau com o lado alto para o sul (de onde a escada vem)
        dim.getBlock({ x, y: y - 1, z })?.setType("minecraft:stone_brick_stairs");
        const s = dim.getBlock({ x, y: y - 1, z });
        if (s) s.setPermutation(s.permutation.withState("weirdo_direction", 2));
        for (let h = y; h < y + 4; h++) dim.getBlock({ x, y: h, z })?.setType("minecraft:air");
        for (let h = y - 2; h > y - 12; h--) {
          const b = dim.getBlock({ x, y: h, z });
          if (!b || !MOLE.test(b.typeId)) break;
          b.setType("minecraft:deepslate");
        }
      } catch {}
    }
    yield;
  }
  return k - 1;
}

const COR_LUZ = ["fendas:luz_ambar", "fendas:luz_violeta", "fendas:luz_fria"];
/** luzes invisíveis calculadas pelo desenho: nenhum chão pacífico fica no escuro */
function* luzes(dim: Dimension, c: Vector3): Generator<void, number, void> {
  let n = 0, i = 0;
  for (const [dx, dy, dz, cor] of ACADEMIA.luzes) {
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

type R = ReturnType<typeof rng>;
const item = (id: string, n: number) => new ItemStack(id, n);
/** baú i da lista de marcos; 0 = o do fundo da ruína */
export function saqueDaAcademia(r: R, i: number, naRuina: boolean): ItemStack[] {
  if (i === 0) return [...pergaminhos(r, 2, naRuina), item("minecraft:diamond", r.int(2, 4)), item("fendas:pena_celeste", 8 + r.int(0, 6)), item("minecraft:amethyst_shard", r.int(3, 6)), item("minecraft:book", r.int(1, 3))];
  if (naRuina) return [item("minecraft:amethyst_shard", r.int(2, 5)), item("minecraft:lapis_lazuli", r.int(3, 8)), item("fendas:pena_celeste", 2 + r.int(0, 3)), item("minecraft:iron_ingot", r.int(1, 4))];
  return [item("minecraft:book", r.int(1, 3)), item("minecraft:paper", r.int(2, 8)), item("minecraft:lapis_lazuli", r.int(1, 4)), item("minecraft:bread", r.int(1, 3))];
}

const GUARDA: Record<string, string> = { mago: "cultista_iniciado", espectro: "espectro_vento" };
const tagDe = (key: string) => `acad:${key}`;
const chave = (center: Vector3) => `${Math.round(center.x)}_${Math.round(center.z)}`;

/** tira moradores e guardas de uma obra anterior no mesmo lugar */
function limpaGente(dim: Dimension, center: Vector3) {
  try {
    for (const e of dim.getEntities({ tags: [TAG_ACADEMIA], location: center, maxDistance: 90 })) e.remove();
  } catch {}
}

function* construir(dim: Dimension, center: Vector3, siteId: string): Generator<void, void, void> {
  const t0 = system.currentTick;
  const c = base(center);
  const L = VILA_LAYOUTS[ARTE], M = MARCOS[ARTE];
  const r = rng(hashStr(siteId));
  clearStaleSitesNear(center, 70);
  resetChestCount(center);
  const volumes: [Vector3, Vector3][] = [];
  let pecas = 0;
  for (const p of L.places) {
    const a = localToVila(p, 0, 0), e = localToVila(p, p.size[0] - 1, p.size[2] - 1);
    const de = { x: c.x + a.dx, y: c.y + (p.dy ?? 0), z: c.z + a.dz };
    volumes.push([de, { x: c.x + e.dx, y: de.y + p.size[1] - 1, z: c.z + e.dz }]);
    try {
      placeBuilding(dim, p.id, de, 0);
      pecas++;
    } catch (err) {
      log("academia: peça falhou", p.id, String(err));
    }
    yield;
  }
  for (const [a, b] of volumes) {
    try {
      connectChains(dim, a, b);
    } catch (err) {
      log("academia: correntes falharam", String(err));
    }
    yield;
  }
  const fundo = yield* raiz(dim, c);
  const degraus = yield* escadaDeFora(dim, center);
  const n = (yield* luzes(dim, c)) + acenderVila(dim, center, ARTE) + (yield* reforcarLuzes(dim, center, L)) + acendeAcademia(dim, { key: chave(center), center }, true);
  let baus = 0;
  for (let i = 0; i < M.chests.length; i++) {
    const p = pontoNoMundo(center, M.chests[i]);
    try {
      const inv = bloco(dim, p)?.getComponent("minecraft:inventory")?.container;
      if (!inv) {
        log("academia: baú não encontrado", JSON.stringify(p));
        continue;
      }
      inv.clearAll();
      for (const it of saqueDaAcademia(r, i, naCaixa(center, ACADEMIA.ruina, p))) {
        let s = r.int(0, inv.size - 1);
        while (inv.getItem(s)) s = (s + 1) % inv.size;
        inv.setItem(s, it);
      }
      recordChest(center);
      baus++;
    } catch (e) {
      log("academia: baú falhou", String(e));
    }
  }
  yield;
  // só aqui: os bichos de uma obra interrompida demoram a carregar depois dos chunks
  limpaGente(dim, center);
  let guardas = 0;
  const key = chave(center);
  M.guards.forEach((_, i) => void (poeGuarda(dim, center, i) && guardas++));
  registrar(center, siteId);
  // o capim e as flores que a obra arrancou soltam itens alguns ticks depois; só os de planta, para não levar nada de jogador
  for (const espera of [10, 40, 80]) {
    system.runTimeout(() => {
      try {
        for (const e of dim.getEntities({ type: "minecraft:item", location: center, maxDistance: 80 })) {
          const it = (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId ?? "";
          if (/wheat_seeds|beetroot_seeds|sapling|short_grass|fern|flower|poppy|dandelion|cactus|sugar_cane|bamboo/.test(it)) e.remove();
        }
      } catch {}
    }, espera);
  }
  log(`${ACADEMIA_ID} (${siteId}) montada @ ${c.x},${c.y},${c.z}: ${pecas}/${L.places.length} peças, ${baus} baús, ${guardas} guardas, ${n} luzes, raiz ${fundo}, degraus ${degraus}, ${system.currentTick - t0} ticks`);
}

function registrar(center: Vector3, siteId: string) {
  registerDiscoverySite(siteId, "Academia de Magia", { ...pontoNoMundo(center, ACADEMIA.entrada) });
  cache.t = -9999;
}

// ---------------- guardas da ala ----------------
export const REGRAS_GUARDA = { volta: 6000, longe: 20 };
/** alas com o chefe acordado: nelas nenhum guarda volta */
export const alaEmLuta = new Set<string>();
/** desde quando cada posto está vazio (só memória) */
export const postosVazios = new Map<string, number>();
export const postoDe = (center: Vector3, i: number) => meio(pontoNoMundo(center, MARCOS[ARTE].guards[i]));
function poeGuarda(dim: Dimension, center: Vector3, i: number): boolean {
  const pos = postoDe(center, i);
  const e = spawnMob(dim, GUARDA[ACADEMIA.guardas[i]] ?? "cultista_iniciado", pos, { tag: TAG_GUARDA });
  if (!e) return false;
  e.addTag(TAG_ACADEMIA);
  e.addTag(tagDe(chave(center)));
  e.setDynamicProperty("fendas:acad_posto", pos);
  return true;
}
/** posto vazio há 5 minutos, sem luta no salão e sem ninguém por perto: o guarda volta */
export function renasceGuardas(dim: Dimension, s: Sitio): number {
  if (alaEmLuta.has(s.key)) return 0;
  const R = ACADEMIA.ruina, b = base(s.center);
  // com a ala meio descarregada um guarda pode só estar fora de vista
  for (const x of [R.x0, R.x1]) for (const z of [R.z0, R.z1]) if (!dim.isChunkLoaded({ x: b.x + x, y: b.y + ACADEMIA.piso, z: b.z + z })) return 0;
  const vivos = dim.getEntities({ tags: [tagDe(s.key), TAG_GUARDA] }).map((e) => e.getDynamicProperty("fendas:acad_posto") as Vector3 | undefined);
  let n = 0;
  MARCOS[ARTE].guards.forEach((_, i) => {
    const pos = postoDe(s.center, i), k = `${s.key}:${i}`;
    if (vivos.some((v) => v && Math.hypot(v.x - pos.x, v.y - pos.y, v.z - pos.z) < 0.5)) return void postosVazios.delete(k);
    const desde = postosVazios.get(k) ?? system.currentTick;
    postosVazios.set(k, desde);
    if (system.currentTick - desde < REGRAS_GUARDA.volta || dim.getPlayers({ location: pos, maxDistance: REGRAS_GUARDA.longe }).length) return;
    if (poeGuarda(dim, s.center, i)) postosVazios.delete(k), n++;
  });
  return n;
}

// ---------------- moradores (os do mod, por enquanto sem modelo próprio) ----------------
interface Morador {
  race: string;
  papel: number;
  titulo: string;
  fala: string;
}
export const MORADORES: Record<string, Morador> = {
  porteiro: { race: "herdeiro", papel: 5, titulo: "Porteiro", fala: "Bem-vindo à Academia." },
  bibliotecaria: { race: "herdeiro", papel: 1, titulo: "Bibliotecária", fala: "A biblioteca está aberta." },
  mercador: { race: "ventano", papel: 0, titulo: "Mercador de Magia", fala: "Catalisadores de boa feitura, se precisar." },
  mestre: { race: "shadar", papel: 1, titulo: "Mestre de Feitiços", fala: "A sala de aula está aberta." },
  jardineira: { race: "feerico", papel: 0, titulo: "Jardineira da Estufa", fala: "A estufa está florindo." },
  aluno1: { race: "herdeiro", papel: 3, titulo: "Aluna", fala: "Bons estudos." },
  aluno2: { race: "ventano", papel: 4, titulo: "Aluno", fala: "O observatório fica no alto da torre." },
  aluno3: { race: "shadar", papel: 3, titulo: "Aluna", fala: "Cuidado com a ponte quebrada." },
};
const nomeDe = (key: string, id: string) => {
  const m = MORADORES[id];
  return nomePara(m.race, m.papel, `${key}:${id}`, []);
};

/** recoloca quem sumiu; só onde o chunk está carregado */
export function cuidaMoradores(dim: Dimension, s: Sitio) {
  for (const [id, m] of Object.entries(MORADORES)) {
    const rel = ACADEMIA.npcs[id];
    if (!rel) continue;
    const pos = meio(pontoNoMundo(s.center, rel));
    try {
      if (!dim.isChunkLoaded(pos) || !bloco(dim, pos)) continue;
      const tag = `acad_post:${s.key}:${id}`;
      const found = dim.getEntities({ tags: [tag] });
      if (found.length > 1) found.slice(1).forEach((e) => e.remove());
      let e: Entity | undefined = found[0];
      if (!e) {
        e = dim.spawnEntity("fendas:npc", pos);
        e.addTag(tag);
        e.addTag(TAG_ACADEMIA);
        e.triggerEvent(`fendas:set_raca_${RACE_BY_ID.get(m.race)!.idx}`);
      }
      if (!e.hasTag("fendas_papel")) {
        e.triggerEvent(`fendas:set_papel_${m.papel}`);
        e.addTag("fendas_papel");
      }
      if (!e.hasTag("fendas_fixo")) {
        e.triggerEvent("fendas:fixar");
        e.addTag("fendas_fixo");
        e.teleport(pos);
      }
      e.nameTag = `§b${nomeDe(s.key, id)}§r §7— ${m.titulo}`;
      if (Math.hypot(e.location.x - pos.x, e.location.z - pos.z) > 2.5) e.teleport(pos);
    } catch (err) {
      log("academia: morador falhou", id, String(err));
    }
  }
}

/** quem tem janela própria se registra aqui (world/academia_ensino.ts); o resto só diz a fala */
export const ATENDE: Record<string, (p: Player, s: Sitio, nome: string) => void> = {};

// ---------------- zona pacífica e ala em ruínas ----------------
/** o que a zona pacífica apaga: inimigo do mod ou monstro do jogo; guardas, companheiros e testes ficam */
function intruso(e: Entity): boolean {
  if (e.typeId === "minecraft:player" || e.typeId === "fendas:npc") return false;
  if ([TAG_GUARDA, TAG_ALVO, TAG_PROVA, MARCA, "fendas_missao", "fendas_teste", "fendas_nomeado"].some((t) => e.hasTag(t))) return false;
  return e.hasTag("fendas_mob") || (e.typeId.startsWith("minecraft:") && e.matches({ families: ["monster"] }));
}

/** guarda fora da ruína volta ao posto */
export function prendeGuardas(dim: Dimension, s: Sitio): number {
  let n = 0;
  for (const e of dim.getEntities({ tags: [tagDe(s.key), TAG_GUARDA] })) {
    try {
      if (naCaixa(s.center, ACADEMIA.ruina, e.location)) continue;
      const posto = e.getDynamicProperty("fendas:acad_posto") as Vector3 | undefined;
      if (posto) e.teleport(posto), n++;
    } catch {}
  }
  return n;
}

SUBZONA[ARTE] = (loc, center) => (naCaixa(center, ACADEMIA.ruina, loc, 1) ? "academia_ruina" : undefined);
zonasSemSpawn.push(areaPacifica);

registerStructureType({
  id: ACADEMIA_ID,
  regionSize: 2500,
  triggerRadius: 220,
  footprint: VILA_LAYOUTS[ARTE].footprint,
  loadRadius: 80,
  semNivelar: true,
  // frio, montanha, taiga, floresta e planície: só no frio, mais de dez regiões seguidas ficavam sem lugar
  biomeSomente: ["taiga", "extreme_hills", "mountain", "peaks", "slopes", "grove", "meadow", "ice_plains", "snowy", "windswept", "stony", "plains", "forest"],
  mioloMax: [18, 30],
  altoMax: 26,
  tentativas: 28,
  espalha: 900,
  regra: 1,
  afastamento: 220,
  altura: ALTURA + 2,
  // camada 0 na altura do chão na porta da escada, sem fugir da mediana do terreno
  base: (dim, x, z, mediana) => {
    let y: number | undefined;
    try {
      y = dim.getTopmostBlock({ x: x + ACADEMIA.entrada.dx, z: z + ACADEMIA.entrada.dz })?.y;
    } catch {}
    return y === undefined ? mediana : Math.min(mediana + 4, Math.max(mediana - 3, y));
  },
  chegada: (center) => {
    const p = meio(pontoNoMundo(center, ACADEMIA.entrada));
    return { ...p, y: p.y + 0.1 };
  },
  build: construir,
});
registerRestoreHandler(ACADEMIA_ID, registrar);

/** desenha a luz para quem está ao alcance (também de longe); devolve quantas peças pediu */
export function ilumina(dim: Dimension, s: Sitio, jogadores: Player[]): number {
  const perto = jogadores.filter((p) => Math.hypot(p.location.x - s.center.x, p.location.z - s.center.z) < ALCANCE_LUZ);
  if (!perto.length) return 0;
  // o clima guardado por magia/lua_ceu.ts (o jogo não deixa ler o tempo)
  const forca = forcaDaLuz(world.getTimeOfDay(), world.getDynamicProperty("fendas:clima") === true, system.currentTick);
  let emProva = false;
  try {
    emProva = dim.getEntities({ tags: [TAG_PROVA], location: ondeFica(s.center, OBSERVATORIO), maxDistance: 16 }).length > 0;
  } catch {}
  let n = 0;
  for (const p of perto) n += iluminaPara(p, pecasDaAcademia(s.center, p.location, emProva).map((q) => q.peca), forca);
  return n;
}

export function startAcademia() {
  let volta = 0;
  world.afterEvents.entitySpawn.subscribe((ev) => {
    const e = ev.entity;
    // as marcas de quem nasce (guarda, companheiro, teste) chegam logo depois do evento
    system.run(() => {
      try {
        if (e.isValid && isOverworld(e.dimension) && areaPacifica(e.location) && intruso(e)) e.remove();
      } catch {}
    });
  });
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const tag = ev.target.getTags().find((t) => t.startsWith("acad_post:"));
    if (!tag) return;
    ev.cancel = true;
    const p = ev.player, nome = ev.target.nameTag, [, key, id] = tag.split(":");
    system.run(() => {
      const s = academias().find((q) => q.key === key);
      if (s && ATENDE[id]) ATENDE[id](p, s, nome);
      else msg(p, `${nome}§r: ${MORADORES[id]?.fala ?? "Olá."}`);
    });
  });
  system.runInterval(() => {
    const dim = world.getDimension("overworld");
    const jogadores = world.getAllPlayers().filter((p) => isOverworld(p.dimension));
    const desenha = volta++ % (ILUMINA.passo / 10) === 0;
    for (const s of academias()) {
      try {
        const perto = jogadores.filter((p) => Math.hypot(p.location.x - s.center.x, p.location.z - s.center.z) < 110);
        // a luz se vê de longe, com o miolo da Academia ainda descarregado
        if (desenha) ilumina(dim, s, jogadores);
        if (!dim.isChunkLoaded(s.center)) continue;
        if (perto.length) acendeAcademia(dim, s);
        prendeGuardas(dim, s);
        if (perto.length) renasceGuardas(dim, s);
        cuidaMoradores(dim, s);
        // roxo só na ruína: fagulhas que sobem dentro dela
        const c = ACADEMIA.ruina, b = base(s.center);
        for (const p of perto)
          for (let i = 0; i < 2; i++)
            fxFor([p], "fendas:mote", { x: b.x + c.x0 + Math.random() * (c.x1 - c.x0), y: b.y + ACADEMIA.piso + 1 + Math.random() * 10, z: b.z + c.z0 + Math.random() * (c.z1 - c.z0) }, { color: [0.65, 0.3, 1, 0.9], count: 1, speed: 0.15, life: 5 });
      } catch (e) {
        log("academia:", String(e));
      }
    }
  }, 10);
}
