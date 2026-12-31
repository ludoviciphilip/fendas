// ======================= GRANDES ESTRUTURAS DO OVERWORLD (v0.11.18) =======================
// Castelo em Ruínas (Rei Sitiado), Forte de Bandidos (Capitão Bandido), Torre do Mago (sem chefe) e
// Acampamento de Bandidos. Desenhadas a partir dos concepts em art/vilas/<nome>.py; aqui fica só o jogo:
// saque, guardas, chefe e descoberta, nos pontos de art/vilas/<nome>_marcos.json (MARCOS).
// Reaproveita a infra de sala-de-chefe/descoberta de world/dungeons.ts.
import { entregaDoLugar } from "../magia/artefatos_dados";
import { Dimension, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { hashStr, isOverworld, log, rng } from "../core/util";
import { CONQUISTA, type Destino } from "../build/fontes";
import { listaDoLugar, preferidas, premioDoBau } from "../magia/supremas";
import { registerStructureType, structureSites } from "./placement";
import { ensinaDoBau } from "../build/tecnicas_tiro";
import { spawnMob } from "../realm/mobs";
import { ABILITIES } from "../classes/abilities";
import { makeScroll, SKILLS } from "../build/memory";
import { saiEmPergaminho } from "../magia/onde_aprende";
import { registerBossSite, registerDiscoverySite, registerRestoreHandler, recordChest, clearStaleSitesNear, resetChestCount } from "./dungeons";
import { buildLayout } from "./estruturas";
import { registraForma, type Forma } from "../boss/nevoa";
import { acenderVila, reforcarLuzes } from "./atmosfera";
import { MARCOS, VILA_LAYOUTS, type Marco } from "./vila_layouts";

type R = ReturnType<typeof rng>;
interface Estrutura {
  /** nome dos arquivos em art/vilas */
  arte: string;
  label: string;
  /** marcação dos inimigos comuns */
  tag: string;
  plantas: [string, number][];
  /** nevoa = o espaço que a porta de névoa tranca (medido nas peças; ver docs/CHEFES.md) */
  boss?: { kind: string; label: string; radius: number; nevoa: (center: Vector3, arena: Vector3) => Forma };
  /** itens do baú i (0 = o melhor, primeiro da lista de marcos) */
  saque: (r: R, i: number) => ItemStack[];
  /** inimigo do posto i; alto = está em cima de torre ou muralha */
  guarda: (r: R, i: number, alto: boolean) => string | undefined;
  regionSize: number;
  triggerRadius: number;
  biomeAvoid: string[];
}

const item = (id: string, n: number) => new ItemStack(id, n);
const bandido = (r: R, _i: number, alto: boolean) => (alto || r.chance(0.3) ? "bandido_arqueiro" : "bandido_raso");

/** `comExclusivas`: só o baú da ala em ruínas da Academia. Supremas nunca saem.
 *  `p`: dono de um baú pessoal; com a chave ligada, vem primeiro o que ele ainda não tem */
export function pergaminhos(r: R, n: number, comExclusivas = false, p?: Player): ItemStack[] {
  let ids = Object.keys(SKILLS).filter((id) => (SKILLS[id].school === "feitico" || SKILLS[id].school === "encantamento") && saiEmPergaminho(id, comExclusivas));
  if (CONQUISTA.ligada && p) {
    const novas = preferidas(p, ids);
    if (novas.length >= n) ids = novas;
  }
  const out = new Set<string>();
  while (out.size < Math.min(n, ids.length)) out.add(r.pick(ids));
  return [...out].map((id) => makeScroll(id, ABILITIES.get(id)?.name ?? id));
}

export const ESTRUTURAS: Record<string, Estrutura> = {
  castelo_ruinas: {
    arte: "castelo",
    label: "Castelo em Ruínas",
    tag: "fendas_castle_mob",
    plantas: [["minecraft:short_grass", 5], ["minecraft:fern", 3], ["minecraft:deadbush", 1]],
    boss: {
      kind: "rei_sitiado",
      label: "O Rei Sitiado (Castelo em Ruínas)",
      radius: 11,
      // salão redondo em volta do posto do Rei: parede a 12~13,5 blocos, saída a leste logo depois
      nevoa: (_c, a) => ({ t: "circulo", x: a.x, z: a.z, r: 13, y0: a.y - 4, y1: a.y + 20, chao: a.y }),
    },
    saque: (r, i) =>
      i === 0
        ? [item("fendas:pena_celeste", 12 + r.int(0, 10)), item("minecraft:diamond", r.int(1, 3)), item("minecraft:gold_ingot", r.int(3, 7))]
        : [item("fendas:pena_celeste", 3 + r.int(0, 4)), item("minecraft:iron_ingot", r.int(2, 6)), item("minecraft:bread", r.int(2, 4))],
    guarda: bandido,
    regionSize: 3000,
    triggerRadius: 200,
    biomeAvoid: ["ocean", "river", "beach", "swamp", "jungle", "mushroom_fields"],
  },
  forte_bandidos: {
    arte: "forte",
    label: "Forte de Bandidos",
    tag: "fendas_fort_mob",
    plantas: [["minecraft:short_grass", 6], ["minecraft:deadbush", 1]],
    boss: {
      kind: "capitao_bandido",
      label: "Capitão Bandido (Forte de Bandidos)",
      radius: 7,
      // o pátio murado inteiro: blocos livres de -16 a +16 do centro; o portão (z = -17) fica de fora. As peças não giram por sítio.
      nevoa: (c, a) => {
        const x = Math.round(c.x - 0.5), z = Math.round(c.z - 0.5);
        return { t: "caixa", x0: x - 16, x1: x + 17, z0: z - 16, z1: z + 17, y0: a.y - 4, y1: a.y + 30, chao: a.y };
      },
    },
    saque: (r) => [item("fendas:pena_celeste", 3 + r.int(0, 4)), item("minecraft:arrow", 8 + r.int(0, 8)), item("minecraft:iron_ingot", r.int(1, 3))],
    guarda: bandido,
    regionSize: 1200,
    triggerRadius: 150,
    biomeAvoid: ["ocean", "river", "beach", "swamp", "jungle", "frozen", "snow", "ice"],
  },
  torre_mago: {
    arte: "torre_mago",
    label: "Torre do Mago Abandonada",
    tag: "fendas_tower_mob",
    plantas: [["minecraft:fern", 5], ["minecraft:short_grass", 4], ["minecraft:allium", 1]],
    saque: (r, i) => (i === 0 ? [...pergaminhos(r, 2), item("minecraft:amethyst_shard", 2 + r.int(0, 3))] : [item("minecraft:amethyst_shard", 1 + r.int(0, 2)), item("minecraft:book", r.int(1, 3)), item("minecraft:lapis_lazuli", r.int(2, 6))]),
    guarda: () => "cultista_iniciado",
    regionSize: 1500,
    triggerRadius: 150,
    biomeAvoid: ["ocean", "river", "beach"],
  },
  acampamento_bandidos: {
    arte: "acampamento",
    label: "Acampamento de Bandidos",
    tag: "fendas_camp",
    plantas: [["minecraft:short_grass", 7], ["minecraft:fern", 2]],
    saque: (r) => [item("minecraft:bread", 3 + r.int(0, 3)), item("minecraft:arrow", 8), item("minecraft:iron_ingot", r.int(1, 2))],
    guarda: bandido,
    regionSize: 700,
    triggerRadius: 140,
    biomeAvoid: ["ocean", "river", "beach", "swamp", "frozen", "jungle", "taiga", "snow", "ice"],
  },
};

/** marco (relativo ao centro; dy 1 = em pé no chão) -> posição no mundo, com a mesma conta de buildLayout */
export function marcoPos(center: Vector3, m: Marco): Vector3 {
  return { x: Math.round(center.x - 0.5) + m.dx, y: Math.round(center.y) - 1 + m.dy, z: Math.round(center.z - 0.5) + m.dz };
}
const meio = (p: Vector3): Vector3 => ({ x: p.x + 0.5, y: p.y, z: p.z + 0.5 });

function registrar(E: Estrutura, center: Vector3, siteId: string) {
  const boss = MARCOS[E.arte].boss;
  if (E.boss && boss) {
    const arena = meio(marcoPos(center, boss));
    registerBossSite({ siteId, kind: E.boss.kind, label: E.boss.label, arena, radius: E.boss.radius });
    registraForma(siteId, E.boss.nevoa(center, arena));
  }
  registerDiscoverySite(siteId, E.label, { ...center });
}

let locais: { t: number; v: { raceId: string; center: Vector3 }[] } = { t: -9999, v: [] };
/** estruturas já construídas, para a atmosfera; relê o registro só a cada 5 s (são milhares de sítios) */
export function estruturasProntas(): { raceId: string; center: Vector3 }[] {
  if (system.currentTick - locais.t > 100)
    locais = { t: system.currentTick, v: structureSites({ includeForce: true }).filter((q) => q.status === "done" && q.center && (q.type in ESTRUTURAS || q.type === "academia_magia" || q.type === "abadia_alagada" || q.type === "coven" || q.type === "casa_alquimica" || q.type === "circulo_druida" || q.type === "laboratorio" || q.type === "anfiteatro" || q.type.startsWith("dungeon_"))).map((q) => ({ raceId: ESTRUTURAS[q.type]?.arte ?? (q.type === "academia_magia" ? "academia" : q.type === "abadia_alagada" ? "abadia" : q.type === "coven" || q.type === "casa_alquimica" || q.type === "circulo_druida" || q.type === "laboratorio" || q.type === "anfiteatro" ? q.type : q.type.slice("dungeon_".length)), center: q.center! })) };
  return locais.v;
}

// ---------------- prêmio certo no baú (só com a chave ligada) ----------------
/** o saque comum continua de quem pegar; além dele, o 1º baú de cada lugar entrega a cada pessoa a sua habilidade */
const DESTINO_DO_BAU: Record<string, Destino> = { acampamento_bandidos: "acampamento", forte_bandidos: "forte", castelo_ruinas: "castelo", torre_mago: "torre" };
export interface BauDePremio {
  pos: Vector3;
  destino: Destino;
  /** marca curta do lugar, a mesma depois de reiniciar */
  lugar: string;
}
let baus: { t: number; v: BauDePremio[] } = { t: -9999, v: [] };
export function bausDePremio(agora = false): BauDePremio[] {
  if (agora || system.currentTick - baus.t > 100)
    baus = {
      t: system.currentTick,
      v: structureSites({ includeForce: true })
        .filter((q) => q.status === "done" && q.center && DESTINO_DO_BAU[q.type])
        .flatMap((q) => {
          const lugar = "b" + hashStr(`${q.type}:${Math.round(q.center!.x)},${Math.round(q.center!.z)}`).toString(36);
          return MARCOS[ESTRUTURAS[q.type].arte].chests.map((m) => ({ pos: marcoPos(q.center!, m), destino: DESTINO_DO_BAU[q.type], lugar }));
        }),
    };
  return baus.v;
}
/** vale com o baú já vazio: o prêmio não está dentro dele */
export const abreBauDePremio = (p: Player, b: BauDePremio) => {
  entregaDoLugar(p, b.destino);
  const r = premioDoBau(p, b.lugar, listaDoLugar(b.destino));
  ensinaDoBau(p, b.destino, r === "habilidade" ? 80 : 0);
  return r;
};

const bauEm = (b: { typeId: string; location: Vector3; dimension: Dimension }) =>
  CONQUISTA.ligada && b.typeId === "minecraft:chest" && isOverworld(b.dimension) ? bausDePremio().find((q) => q.pos.x === b.location.x && q.pos.y === b.location.y && q.pos.z === b.location.z) : undefined;
// sem cancelar: o baú abre como sempre
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (!ev.isFirstEvent) return;
  const q = bauEm(ev.block);
  if (!q) return;
  const p = ev.player;
  system.run(() => void (p.isValid && abreBauDePremio(p, q)));
});
// o baú do prêmio não se quebra, para ninguém ficar sem o seu
world.beforeEvents.playerBreakBlock.subscribe((ev) => {
  if (bauEm(ev.block)) ev.cancel = true;
});
world.beforeEvents.explosion.subscribe((ev) => {
  if (!CONQUISTA.ligada) return;
  const todos = ev.getImpactedBlocks();
  const fica = todos.filter((b) => !bauEm(b));
  if (fica.length !== todos.length) ev.setImpactedBlocks(fica);
});

for (const [id, E] of Object.entries(ESTRUTURAS)) {
  const L = VILA_LAYOUTS[E.arte];
  const M = MARCOS[E.arte];
  registerStructureType({
    id,
    regionSize: E.regionSize,
    triggerRadius: E.triggerRadius,
    footprint: L.footprint,
    biomeAvoid: E.biomeAvoid,
    build: function* (dim: Dimension, center: Vector3, siteId: string) {
      const r = rng(hashStr(siteId));
      clearStaleSitesNear(center, L.footprint * 2);
      resetChestCount(center);
      yield* buildLayout(dim, center, L, { seed: hashStr(siteId), rnd: () => r.next(), plants: E.plantas, loot: {}, fillChest: () => {} });
      const reforco = acenderVila(dim, center, E.arte) + (yield* reforcarLuzes(dim, center, L));
      let baus = 0;
      M.chests.forEach((m, i) => {
        const p = marcoPos(center, m);
        try {
          const inv = dim.getBlock(p)?.getComponent("minecraft:inventory")?.container;
          if (!inv) return log(`${id}: baú não encontrado`, JSON.stringify(p));
          E.saque(r, i).forEach((it) => {
            let s = r.int(0, inv.size - 1);
            while (inv.getItem(s)) s = (s + 1) % inv.size;
            inv.setItem(s, it);
          });
          recordChest(center);
          baus++;
        } catch (e) {
          log(`${id}: baú falhou`, String(e));
        }
      });
      yield;
      let guardas = 0;
      M.guards.forEach((m, i) => {
        const kind = E.guarda(r, i, m.dy > 4);
        if (kind && spawnMob(dim, kind, meio(marcoPos(center, m)), { tag: E.tag === "fendas_camp" ? E.tag : `${E.tag}:${siteId}` })) guardas++;
      });
      registrar(E, center, siteId);
      log(`${id} (${siteId}) montado @ ${Math.round(center.x)},${Math.round(center.z)}: ${baus} baús, ${guardas} guardas, ${reforco} luzes`);
    },
  });
  registerRestoreHandler(id, (center, siteId) => registrar(E, center, siteId));
}
