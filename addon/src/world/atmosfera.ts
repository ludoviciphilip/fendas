// ======================= ATMOSFERA DAS VILAS (v0.11.14) =======================
// Neblina por jogador (/fog push com RP/fogs/vila_*.json), luz colorida (blocos fendas:luz_*, cor no Vibrant
// Visuals) e partículas enviadas só a quem está na vila. Dados gerados por scripts/gen_atmos.py.
import { Block, BlockPermutation, BlockVolume, Dimension, Player, Vector3, system, world } from "@minecraft/server";
import { COL, RGBA, distXZ, fxFor, isOverworld, log, rand } from "../core/util";
import { localToVila, type VilaLayout } from "./estruturas";
import { VILA_LAYOUTS } from "./vila_layouts";

interface Halo {
  /** trecho do id das construções que ganham este brilho */
  em: string;
  /** altura acima do chão */
  y: number;
  cor: RGBA;
  /** luz real: bloco e pontos em volta (raio 0 = no centro) */
  luz?: string;
  raio?: number;
  n?: number;
  tam?: number;
}
interface Atmos {
  nevoa?: { cor: RGBA; tam: number; n: number; soNoite?: boolean };
  motes?: { id: string; cor: RGBA; alto: number; chance: number; vida: number; soNoite?: boolean }[];
  halos: Halo[];
}
const TEAL: RGBA = [0.12, 0.85, 0.82, 0.5];
const VIOLETA: RGBA = [0.6, 0.3, 1, 0.5];
const AMBAR: RGBA = [1, 0.7, 0.3, 0.4];
const TURQUESA: RGBA = [0.25, 0.95, 0.72, 0.45];
const FRIA: RGBA = [0.66, 0.85, 1, 0.4];

export const ATMOS: Record<string, Atmos> = {
  shadar: {
    nevoa: { cor: [0.4, 0.26, 0.66, 0.2], tam: 2.2, n: 3 },
    motes: [
      { id: "fendas:twinkle", cor: [0.7, 0.45, 1, 1], alto: 5, chance: 0.7, vida: 2.5 },
      { id: "fendas:mote", cor: [0.2, 0.9, 0.88, 0.8], alto: 9, chance: 0.6, vida: 5 },
    ],
    halos: [
      { em: "torre_veu", y: 3, cor: TEAL, luz: "fendas:luz_teal", raio: 10, n: 8, tam: 3 },
      { em: "torre_veu", y: 10, cor: TEAL, luz: "fendas:luz_teal", raio: 9, n: 4, tam: 3.5 },
      { em: "mercado", y: 6, cor: VIOLETA, luz: "fendas:luz_violeta", raio: 5, n: 4, tam: 2 },
      { em: "ametista", y: 4, cor: VIOLETA, luz: "fendas:luz_violeta", raio: 3, n: 2, tam: 1.8 },
      { em: "poste", y: 6, cor: TEAL, tam: 1.6 },
    ],
  },
  feerico: {
    nevoa: { cor: [0.62, 0.85, 0.8, 0.12], tam: 2, n: 2 },
    motes: [
      { id: "fendas:mote", cor: [1, 0.85, 0.4, 1], alto: 6, chance: 1, vida: 6 },
      { id: "fendas:mote", cor: [0.4, 1, 0.8, 0.9], alto: 10, chance: 0.7, vida: 6 },
    ],
    halos: [
      { em: "trono", y: 3, cor: TURQUESA, luz: "fendas:luz_turquesa", raio: 12, n: 8, tam: 2.6 },
      { em: "jardim", y: 3, cor: TURQUESA, luz: "fendas:luz_turquesa", tam: 1.8 },
      { em: "cogumelo", y: 4, cor: TURQUESA, luz: "fendas:luz_turquesa", raio: 4, n: 1, tam: 1.6 },
    ],
  },
  mudapele: {
    nevoa: { cor: [0.6, 0.62, 0.5, 0.1], tam: 2, n: 1, soNoite: true },
    motes: [{ id: "fendas:leaves", cor: COL.natureza, alto: 7, chance: 0.5, vida: 5 }],
    halos: [
      { em: "fogueira", y: 2, cor: AMBAR, tam: 2.4 },
      { em: "totem", y: 3, cor: AMBAR, luz: "fendas:luz_ambar", raio: 8, n: 4, tam: 1.8 },
    ],
  },
  herdeiro: {
    motes: [{ id: "fendas:mote", cor: [1, 0.85, 0.55, 0.7], alto: 4, chance: 0.4, vida: 5, soNoite: true }],
    halos: [
      { em: "fogueira", y: 2, cor: AMBAR, tam: 2.6 },
      { em: "poste", y: 5, cor: AMBAR, tam: 1.6 },
      { em: "forja_moinho", y: 4, cor: AMBAR, luz: "fendas:luz_ambar", raio: 10, n: 3, tam: 1.8 },
    ],
  },
  ventano: {
    motes: [{ id: "fendas:feathers", cor: COL.vento, alto: 12, chance: 0.6, vida: 6 }],
    halos: [{ em: "observatorio", y: 4, cor: FRIA, luz: "fendas:luz_fria", raio: 11, n: 6, tam: 2.2 }],
  },
  forjado: {
    nevoa: { cor: [0.75, 0.68, 0.6, 0.12], tam: 1.8, n: 1 },
    motes: [{ id: "fendas:embers", cor: COL.cobre, alto: 4, chance: 0.7, vida: 2 }],
    halos: [{ em: "coracao", y: 4, cor: AMBAR, luz: "fendas:luz_ambar", raio: 12, n: 6, tam: 2.4 }],
  },
};

// estruturas (v0.11.18): mesma receita, com a chave = nome da arte
ATMOS.castelo = {
  nevoa: { cor: [0.5, 0.58, 0.72, 0.16], tam: 2.2, n: 2 },
  motes: [{ id: "fendas:mote", cor: [0.6, 0.75, 1, 0.7], alto: 9, chance: 0.5, vida: 6, soNoite: true }],
  halos: [],
};
ATMOS.torre_mago = {
  nevoa: { cor: [0.5, 0.34, 0.75, 0.16], tam: 2, n: 2 },
  motes: [
    { id: "fendas:twinkle", cor: [0.75, 0.5, 1, 1], alto: 28, chance: 1, vida: 3 },
    { id: "fendas:mote", cor: [0.6, 0.4, 1, 0.9], alto: 20, chance: 0.7, vida: 6 },
  ],
  halos: [{ em: "torre_mago_torre", y: 8, cor: VIOLETA, luz: "fendas:luz_violeta", raio: 9, n: 4, tam: 2.4 }],
};
ATMOS.forte = { motes: [{ id: "fendas:embers", cor: [1, 0.6, 0.25, 1], alto: 4, chance: 0.6, vida: 2, soNoite: true }], halos: [] };
ATMOS.cripta_neve = {
  nevoa: { cor: [0.75, 0.88, 1, 0.14], tam: 2.2, n: 2 },
  motes: [{ id: "fendas:twinkle", cor: [0.6, 0.95, 1, 1], alto: 9, chance: 0.8, vida: 3 }],
  halos: [{ em: "cripta_neve_portal", y: 4, cor: TEAL, luz: "fendas:luz_teal", raio: 11, n: 6, tam: 2.4 }],
};
ATMOS.templo_selva = {
  nevoa: { cor: [0.5, 0.72, 0.52, 0.14], tam: 2.2, n: 2 },
  motes: [
    { id: "fendas:leaves", cor: COL.natureza, alto: 12, chance: 0.6, vida: 6 },
    { id: "fendas:mote", cor: [0.2, 0.9, 0.85, 0.9], alto: 5, chance: 0.6, vida: 5 },
  ],
  halos: [{ em: "templo_selva_piramide", y: 3, cor: TURQUESA, luz: "fendas:luz_turquesa", raio: 12, n: 4, tam: 1.8 }],
};
ATMOS.mina_deserto = { motes: [{ id: "fendas:mote", cor: [1, 0.78, 0.45, 0.7], alto: 6, chance: 0.9, vida: 5 }], halos: [{ em: "mina_deserto_escavacao", y: 3, cor: AMBAR, luz: "fendas:luz_ambar", raio: 11, n: 4, tam: 2 }] };
ATMOS.cripta_afundada = {
  nevoa: { cor: [0.3, 0.62, 0.58, 0.2], tam: 2.4, n: 3 },
  motes: [{ id: "fendas:mote", cor: [0.2, 0.95, 0.88, 0.9], alto: 4, chance: 0.8, vida: 6 }],
  halos: [{ em: "cripta_afundada_mausoleu", y: 3, cor: TEAL, luz: "fendas:luz_teal", raio: 12, n: 5, tam: 2.2 }],
};
ATMOS.acampamento = { nevoa: { cor: [0.6, 0.58, 0.52, 0.1], tam: 1.8, n: 1, soNoite: true }, motes: [{ id: "fendas:embers", cor: [1, 0.6, 0.25, 1], alto: 3, chance: 0.6, vida: 2 }], halos: [] };

ATMOS.academia = {
  nevoa: { cor: [0.45, 0.55, 0.85, 0.12], tam: 2.2, n: 1, soNoite: true },
  motes: [{ id: "fendas:twinkle", cor: [0.55, 0.7, 1, 1], alto: 30, chance: 0.6, vida: 3, soNoite: true }],
  halos: [],
};
ATMOS.abadia = {
  nevoa: { cor: [0.55, 0.66, 0.82, 0.14], tam: 2.2, n: 2 },
  motes: [{ id: "fendas:twinkle", cor: [0.7, 0.85, 1, 1], alto: 24, chance: 0.35, vida: 3, soNoite: true }],
  halos: [],
};
// o coven só usa a neblina: luz, brasas e baforadas são dele (world/coven.ts), dentro do teto de partículas
ATMOS.coven = { halos: [] };
// o mesmo na casa alquímica e no círculo druida (world/alq_luz.ts)
ATMOS.casa_alquimica = { halos: [] };
ATMOS.circulo_druida = { halos: [] };
// o laboratório tem a fumaça e as bolhas dele (world/laboratorio.ts): aqui só a neblina
ATMOS.laboratorio = { halos: [] };
// o anfiteatro: só a neblina baixa e vaga-lumes; o brilho é das máscaras
ATMOS.anfiteatro = { motes: [{ id: "fendas:mote", cor: [1, 0.82, 0.42, 0.9], alto: 5, chance: 0.45, vida: 5, soNoite: true }], halos: [] };
/** trecho de um sítio com neblina própria: devolve o nome dela, ou undefined fora do trecho */
export const SUBZONA: Record<string, (loc: Vector3, center: Vector3) => string | undefined> = {};

/** pontos (relativos ao centro) de cada brilho de uma vila */
function pontos(race: string, L: VilaLayout): { dx: number; y: number; dz: number; h: Halo }[] {
  const out: { dx: number; y: number; dz: number; h: Halo }[] = [];
  for (const h of ATMOS[race]?.halos ?? [])
    for (const p of L.places) {
      if (!p.id.includes(h.em) || Math.hypot(p.dx, p.dz) > L.footprint) continue;
      const n = h.raio ? (h.n ?? 1) : 1;
      for (let i = 0; i < n; i++) {
        const a = ((i + 0.5) / n) * Math.PI * 2;
        out.push({ dx: Math.round(p.dx + Math.cos(a) * (h.raio ?? 0)), y: h.y, dz: Math.round(p.dz + Math.sin(a) * (h.raio ?? 0)), h });
      }
    }
  return out;
}
const cache = new Map<string, ReturnType<typeof pontos>>();
function pontosDe(race: string) {
  let c = cache.get(race);
  if (!c && VILA_LAYOUTS[race]) cache.set(race, (c = pontos(race, VILA_LAYOUTS[race])));
  return c ?? [];
}

/** células onde acenderVila pode ter posto luz desenhada (não é reforço) */
export function halosDe(center: Vector3, race: string): Set<string> {
  const cx = Math.round(center.x - 0.5), cz = Math.round(center.z - 0.5), gy = Math.round(center.y) - 1;
  const out = new Set<string>();
  for (const p of pontosDe(race)) if (p.h.luz) for (let k = 0; k < 6; k++) out.add(`${cx + p.dx},${gy + p.y + k},${cz + p.dz}`);
  return out;
}

/** quem também quer saber que uma obra acabou de assentar (world/lugares_luz.ts) */
export const AO_ACENDER: ((center: Vector3, race: string) => void)[] = [];
/** acende as luzes coloridas depois da obra: só em ar, subindo até 5 blocos se o ponto estiver ocupado */
export function acenderVila(dim: Dimension, center: Vector3, race: string): number {
  for (const f of AO_ACENDER) f(center, race);
  const cx = Math.round(center.x - 0.5), cz = Math.round(center.z - 0.5), gy = Math.round(center.y) - 1;
  let n = 0;
  for (const p of pontosDe(race)) {
    if (!p.h.luz) continue;
    for (let k = 0; k < 6; k++) {
      try {
        const b = dim.getBlock({ x: cx + p.dx, y: gy + p.y + k, z: cz + p.dz });
        if (!b?.isAir) continue;
        b.setType(p.h.luz);
        n++;
      } catch (e) {
        log("atmosfera: luz falhou", p.h.luz, String(e));
      }
      break;
    }
  }
  return n;
}

// ---- reforço (v0.11.17): o motor não deixa mudar a força das luzes vanilla, então cada luz fraca ganha
// uma fendas:luz_* (força 15, invisível, mesma cor) no ar ao lado. A disposição das peças não muda. ----
const VELAS = ["", "white_", "orange_", "magenta_", "light_blue_", "yellow_", "lime_", "pink_", "gray_", "light_gray_", "cyan_", "purple_", "blue_", "brown_", "green_", "red_", "black_"].map((c) => `minecraft:${c}candle`);
const COBRE = ["", "exposed_", "weathered_", "oxidized_"].flatMap((c) => [c, "waxed_" + c]).flatMap((c) => [`minecraft:${c}copper_bulb`, `minecraft:${c}copper_lantern`]);
/** fonte fraca -> o reforço que ela ganha (world/lugares_luz.ts usa para reconhecer os reforços) */
export const FRACAS: Record<string, string> = {};
for (const [luz, ids] of [
  ["fendas:luz_teal", ["soul_lantern", "soul_torch", "soul_campfire"]],
  ["fendas:luz_violeta", ["amethyst_cluster", "large_amethyst_bud", "crying_obsidian"]],
  ["fendas:luz_turquesa", ["glow_lichen", "sea_pickle"]],
  ["fendas:luz_fria", ["end_rod"]],
  ["fendas:luz_ambar", ["lantern", "torch", "campfire", "magma"]],
] as [string, string[]][])
  for (const i of ids) FRACAS["minecraft:" + i] = luz;
for (const i of [...VELAS, ...COBRE]) FRACAS[i] = "fendas:luz_ambar";
const LUZES = ["teal", "violeta", "turquesa", "fria", "ambar"].map((c) => "fendas:luz_" + c);
/** distância mínima entre reforços: luz 15 alcança longe, então um por grupinho basta */
const REFORCO_DIST = 4;

/** a luz está acesa? (vela/lâmpada apagada, fogueira extinta e pepino morto não contam) */
export function acesa(b: Block): boolean {
  const st = b.permutation.getAllStates();
  return st.lit !== false && st.extinguished !== true && st.dead_bit !== true;
}

/** procura as luzes fracas de todas as peças da vila e reforça cada uma; devolve quantas acendeu */
export function* reforcarLuzes(dim: Dimension, center: Vector3, L: VilaLayout): Generator<void, number, void> {
  const cx = Math.round(center.x - 0.5), cz = Math.round(center.z - 0.5), gy = Math.round(center.y) - 1;
  const postas: Vector3[] = [];
  const longe = (q: Vector3) => postas.every((o) => Math.hypot(o.x - q.x, o.y - q.y, o.z - q.z) >= REFORCO_DIST);
  const vols = L.places.map((p) => {
    const a = localToVila(p, 0, 0), e = localToVila(p, p.size[0] - 1, p.size[2] - 1);
    const y = gy + (p.dy ?? 0);
    return new BlockVolume({ x: cx + Math.min(a.dx, e.dx), y, z: cz + Math.min(a.dz, e.dz) }, { x: cx + Math.max(a.dx, e.dx), y: y + p.size[1] - 1, z: cz + Math.max(a.dz, e.dz) });
  });
  const acha = (v: BlockVolume, ids: string[]) => [...dim.getBlocks(v, { includeTypes: ids }, true).getBlockLocationIterator()];
  let n = 0;
  for (const v of vols) {
    try {
      postas.push(...acha(v, LUZES)); // as de acenderVila e as de uma obra anterior
    } catch {}
    yield;
  }
  for (const v of vols) {
    try {
      for (const pos of acha(v, Object.keys(FRACAS))) {
        const b = dim.getBlock(pos);
        if (!b || !longe(pos) || !acesa(b)) continue;
        const ar = [b.above(1), b.north(1), b.south(1), b.east(1), b.west(1), b.below(1)].find((q) => q?.isAir);
        if (!ar) continue;
        ar.setType(FRACAS[b.typeId]);
        postas.push({ x: ar.x, y: ar.y, z: ar.z });
        n++;
      }
    } catch (e) {
      log("atmosfera: reforço falhou", String(e));
    }
    yield;
  }
  return n;
}

function noite(): boolean {
  const t = world.getTimeOfDay();
  return t > 12500 && t < 23500;
}

/** partículas de UM jogador dentro da vila; chamado a cada 10 ticks */
function particulas(p: Player, center: Vector3, race: string) {
  const A = ATMOS[race];
  const only = [p];
  const at = (r: number, y: number, perto = 3): Vector3 => {
    const a = rand.next() * Math.PI * 2;
    const d = perto + rand.next() * r;
    return { x: p.location.x + Math.cos(a) * d, y, z: p.location.z + Math.sin(a) * d };
  };
  const escuro = noite();
  if (A.nevoa && (escuro || !A.nevoa.soNoite) && rand.chance(0.5)) fxFor(only, "fendas:nevoa", at(14, center.y + A.nevoa.tam * 0.6, 9), { color: A.nevoa.cor, count: A.nevoa.n, size: A.nevoa.tam * 0.8, radius: 4, life: 7 });
  for (const m of A.motes ?? []) if ((escuro || !m.soNoite) && rand.chance(m.chance)) fxFor(only, m.id, at(16, center.y + rand.next() * m.alto), { color: m.cor, count: 1, speed: 0.15, life: m.vida });
  // brilho em volta das luzes: some com a distância e fica fraco de dia
  const P = pontosDe(race);
  for (let i = 0; i < Math.min(6, P.length); i++) {
    const q = P[Math.floor(rand.next() * P.length)];
    const loc = { x: center.x + q.dx, y: center.y - 1 + q.y + 0.5, z: center.z + q.dz };
    if (distXZ(loc, p.location) > 44) continue;
    const c = q.h.cor;
    fxFor(only, "fendas:glow", loc, { color: [c[0], c[1], c[2], (c[3] ?? 0.4) * (escuro ? 0.7 : 0.25)], size: q.h.tam ?? 2, life: 2.5 });
  }
}

// ---- feixe de luz (v0.12.10): coluna de blocos fendas:feixe (scripts/gen_feixe.py) da ponta da construção ao limite do céu.
// Partícula não serve: cada pedaço girava para um lado e a cor somava até ficar branca. ----
/** primeiro bloco: altura acima do chão e desvio em relação ao centro da construção; `cor` = sufixo do bloco em gen_feixe.py */
export const FEIXES: Record<string, { alt: number; dz?: number; cor?: string }> = { torre_mago: { alt: 54 }, cripta_neve: { alt: 22, dz: -8, cor: "_mar" } };
export const feixeEm = (arte: string, c: Vector3): Vector3 => ({ x: Math.round(c.x - 0.5), y: Math.round(c.y) - 1 + FEIXES[arte].alt, z: Math.round(c.z - 0.5) + (FEIXES[arte].dz ?? 0) });
const FEIXE_TOPO = 319;
/** blocos de cada degrau do esmaecer, no alto */
const DEGRAU = 9;
/** blocos em que o feixe abre, da haste até a largura cheia; igual ao de scripts/gen_feixe.py */
export const ABRE = 12;
const feitos = new Set<string>();
/** ergue o feixe onde houver ar; devolve quantos blocos pôs, ou undefined se o lugar não está carregado */
export function ergueFeixe(dim: Dimension, arte: string, center: Vector3): number | undefined {
  const { x, y: y0, z } = feixeEm(arte, center);
  const bloco = `fendas:feixe${FEIXES[arte].cor ?? ""}`;
  if (!dim.isChunkLoaded({ x, y: y0, z })) return undefined;
  let n = 0;
  for (let y = y0; y <= FEIXE_TOPO; y++) {
    const b = dim.getBlock({ x, y, z });
    const abre = y - y0;
    // o reforço de luz da ponta ocupa o primeiro bloco; feixes antigos trocam a base reta pela que abre
    if (!b || !(b.isAir || LUZES.includes(b.typeId) || (abre < ABRE && b.typeId === bloco))) continue;
    if (abre < ABRE) {
      b.setPermutation(BlockPermutation.resolve(`${bloco}_base`, { "fendas:fase": y & 3, "fendas:abre": abre }));
      n++;
      continue;
    }
    b.setPermutation(BlockPermutation.resolve(bloco, { "fendas:fase": y & 3, "fendas:fraco": Math.max(0, 6 - Math.floor((FEIXE_TOPO - y) / DEGRAU)) }));
    n++;
  }
  return n;
}
function feixes(p: Player, todas: { raceId: string; center: Vector3 }[]) {
  for (const e of todas) {
    if (!(e.raceId in FEIXES) || distXZ(e.center, p.location) > 200) continue;
    const k = `${Math.round(e.center.x)},${Math.round(e.center.z)}`;
    if (feitos.has(k)) continue;
    const n = ergueFeixe(p.dimension, e.raceId, e.center);
    if (n === undefined) continue;
    feitos.add(k);
    if (n) log("feixe erguido:", e.raceId, k, n, "blocos");
  }
}

const naVila = new Map<string, string>(); // jogador -> povo da vila em que está
function neblina(p: Player, race: string | undefined) {
  const cur = naVila.get(p.id);
  if (cur === (race ?? "")) return;
  try {
    p.runCommand("fog @s remove fendas_vila"); // fica salva no jogador entre sessões: sempre limpa antes
  } catch {} // o comando falha quando não havia nenhuma
  try {
    if (race) p.runCommand(`fog @s push fendas:vila_${race} fendas_vila`);
  } catch (e) {
    log("atmosfera: neblina falhou", race, String(e));
  }
  naVila.set(p.id, race ?? "");
}
/** povo da vila cuja neblina está ativa no jogador ("" = nenhuma); para os testes */
export const neblinaDe = (p: Player) => naVila.get(p.id);

export function startAtmosfera(vilas: () => { raceId: string; center: Vector3 }[]) {
  world.afterEvents.playerLeave.subscribe((ev) => naVila.delete(ev.playerId));
  system.runInterval(() => {
    const all = vilas();
    for (const p of world.getAllPlayers()) {
      try {
        const dentro = naVila.get(p.id);
        // entra a 6 blocos da borda e só sai a 18: sem piscar
        const v = isOverworld(p.dimension)
          ? all.find((q) => q.raceId in ATMOS && distXZ(q.center, p.location) < (VILA_LAYOUTS[q.raceId]?.footprint ?? 40) + (dentro === q.raceId ? 18 : 6) && Math.abs(q.center.y - p.location.y) < 70)
          : undefined;
        neblina(p, v && (SUBZONA[v.raceId]?.(p.location, v.center) ?? v.raceId));
        if (v) particulas(p, v.center, v.raceId);
        if (isOverworld(p.dimension)) feixes(p, all);
      } catch (e) {
        log("atmosfera:", String(e));
      }
    }
  }, 10);
}
