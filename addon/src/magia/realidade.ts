/**
 * Domínio Realidade (docs/MAGIA.md): ponte de mana, mão de mana, flutuar e voar. Teste: scriptevent fendas:simrealidade
 *
 * O que altera o mundo é anotado no mundo ANTES de ser feito (blocos da ponte e bloco carregado). Depois de uma queda do
 * servidor a anotação é órfã e a varredura desfaz quando o chunk carregar, sem área de carga permanente.
 */
import { BlockPermutation, Dimension, Entity, EntityDamageCause, InputButton, ButtonState, Player, Vector3, system, world } from "@minecraft/server";
import { arTeste } from "../boss/antiaereo";
import { Forma, contem, nevoaTeste } from "../boss/nevoa";
import { SKILLS } from "../build/memory";
import { catalystFor } from "../build/scaling";
import { ABILITIES, Ability, potencia } from "../classes/abilities";
import { playAct, playHold, actNow, noAr as noCeu } from "../combat/anim";
import { VOO as VOO_CAMADA, camada } from "../core/camadas";
import { cliqueHooks, hurtHooks } from "../combat/combat";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getRT, maxSt, spendSt } from "../combat/state";
import { getData, worldGet, worldSet } from "../core/data";
import { RGBA, add, dealDamage, enemiesNear, fx, isEnemy, living, log, msg, mul, norm, now, sound, sub, up, naMira } from "../core/util";
import { formaDe } from "../races/formas";
import { chefe, cruzaNevoa } from "../races/poderes_shadar";
import { ehForte } from "../realm/faixas";
import { Fim, encerra, sustenta, sustentaTeste, sustentando } from "./sustenta";
import { aponta, maoDe, move, solto, tira } from "./efeitos";
import { sinalDe, soltaSinal } from "./sinais";
import { raioBloco } from "../core/raio";

const MANA: RGBA = [0.45, 0.85, 1, 1];
const CLARO: RGBA = [0.85, 0.97, 1, 1];

/** mana por segundo; `inicio` é o que se paga ao começar */
export const CUSTO = {
  ponte: { inicio: 10, base: 1.5, bloco: 0.15 },
  mao: { inicio: 10, bicho: 5, jogador: 4, bloco: 2 },
  flutuar: { inicio: 5, base: 2 },
  voar: { inicio: 20, base: 7, rapido: 3 },
};
export const PONTE = { max: 64, aviso: 60, passo: 3 };
export const MAO = { alcance: 12, perto: 3, longe: 6, solta: 20, forte: 40, voo: 40 };
export const VOO = { normal: 0.45, rapido: 0.75, acelera: 0.02, freia: 0.035, cansaco: 300 };

const tenta = (oque: string, f: () => void) => {
  try {
    f();
  } catch (e) {
    log("realidade: " + oque + " falhou", String(e));
  }
};
/** o preço de começar e de sustentar acompanha o catalisador (o Cajado da Ventania cobra menos) */
const desconto = (p: Player) => catalystFor(p, "feitico")?.cat.costMult ?? 1;
function paga(p: Player, quanto: number): boolean {
  const r = getRT(p), custo = quanto * desconto(p);
  if (r.mp < custo) {
    p.onScreenDisplay.setActionBar("§bMana insuficiente");
    return false;
  }
  r.mp -= custo;
  return true;
}
const centro = (b: Vector3): Vector3 => ({ x: b.x + 0.5, y: b.y + 0.5, z: b.z + 0.5 });
const acha = (dim: Dimension, q: Vector3) => {
  try {
    return dim.getBlock(q);
  } catch {
    return undefined; // chunk descarregado ou fora da altura do mundo
  }
};
/** arena trancada que segura esta pessoa */
function arenaDe(p: Player): Forma | undefined {
  for (const A of nevoaTeste.arenas.values()) if (A.fechada && A.dentro.has(p.id)) return A.forma;
  return undefined;
}

// ============================================================ pouso suave ============================================================
const POUSO = "fendas:pouso_magia";
interface Pouso {
  e: Entity;
  chao: number;
  ate: number;
  /** a mana acabou no ar: o preço é pago ao tocar o chão */
  cobra?: boolean;
  /** veio do voo mágico: solta poeira de estrelas ao tocar o chão */
  brilha?: boolean;
}
const pousos = new Map<string, Pouso>();
/** desce devagar e sem dano de queda até pousar */
export function pousa(e: Entity, cobra = false) {
  if (!e.isValid) return;
  if (e instanceof Player) e.setDynamicProperty(POUSO, true);
  e.addEffect("slow_falling", 40, { amplifier: 0, showParticles: false });
  pousos.set(e.id, { e, chao: 0, ate: now() + 6000, cobra: cobra || pousos.get(e.id)?.cobra });
}
system.runInterval(() => {
  for (const [id, q] of pousos) {
    const e = q.e;
    try {
      if (!e.isValid) {
        pousos.delete(id);
        continue;
      }
      q.chao = e.isOnGround || e.isInWater ? q.chao + 1 : 0;
      if (q.chao < 4 && now() < q.ate) {
        const lenta = e.getEffect("slow_falling");
        if (!lenta || lenta.duration < 12) e.addEffect("slow_falling", 30, { amplifier: 0, showParticles: false });
        continue;
      }
      pousos.delete(id);
      if (!(e instanceof Player)) continue;
      e.setDynamicProperty(POUSO, undefined);
      if (q.brilha && q.chao >= 4) poeiraDePouso(e);
      if (q.cobra) {
        spendSt(e, maxSt(getData(e)) * 0.5);
        e.addEffect("slowness", 100, { amplifier: 1, showParticles: false });
        msg(e, "§7O pouso sem mana deixa as pernas pesadas.");
      }
    } catch (x) {
      log("realidade: pouso falhou", id, String(x));
      pousos.delete(id);
    }
  }
}, 2);

// ============================================================ ponte de mana ============================================================
const PLACA = "fendas:ponte_mana";
const REG_PONTE = "ponte";
interface Cel {
  k: string;
  x: number;
  y: number;
  z: number;
  alto: number;
}
interface Ponte {
  dono: string;
  dim: Dimension;
  nivel: number;
  /** da ponta mais antiga para a mais nova */
  cels: Cel[];
  /** quando começa a se desfazer (só depois de solta) */
  some?: number;
  /** quando outra placa nova pode brilhar (poucos efeitos ao mesmo tempo) */
  brilha?: number;
  /** blocos já desfeitos */
  quebrados?: number;
}
const pontes = new Map<string, Ponte>();
const desfazendo: Ponte[] = [];
/** blocos com dono nesta sessão; tudo o que está anotado e não está aqui é sobra */
const vivos = new Set<string>();
let anotados: Set<string> | undefined;
const registro = () => (anotados ??= new Set(worldGet<string[]>(REG_PONTE, [])));
const grava = () => worldSet(REG_PONTE, [...registro()]);
const chave = (dim: string, x: number, y: number, z: number) => `${dim}|${x}|${y}|${z}`;

/** topo da placa = o piso pedido (múltiplo de meio bloco) */
const celula = (piso: number) => {
  const y = Math.ceil(piso - 0.01) - 1;
  return { y, alto: piso - y > 0.75 ? 1 : 0 };
};
const piso = (c: Cel) => c.y + (c.alto ? 1 : 0.5);
const noCorpo = (c: Cel, gente: Player[]) =>
  gente.some((q) => {
    const l = q.location;
    return Math.abs(l.x - c.x - 0.5) < 0.8 && Math.abs(l.z - c.z - 0.5) < 0.8 && l.y < piso(c) - 0.05 && l.y + 1.8 > piso(c) - 0.25;
  });
const emCima = (c: Cel, q: Player) => {
  const l = q.location;
  return Math.abs(l.x - c.x - 0.5) < 0.8 && Math.abs(l.z - c.z - 0.5) < 0.8 && l.y >= piso(c) - 0.3 && l.y < piso(c) + 2;
};

/** true se o bloco saiu (ou já não era nosso); false = chunk fora, tentar depois */
function tiraPlaca(k: string): boolean {
  const [d, x, y, z] = k.split("|");
  try {
    const b = world.getDimension(d).getBlock({ x: +x, y: +y, z: +z });
    if (!b) return false;
    if (b.typeId === PLACA) b.setType("minecraft:air");
  } catch (e) {
    if (!String(e).includes("nloaded")) log("ponte: não removi o bloco", k, String(e));
    return false;
  }
  vivos.delete(k);
  registro().delete(k);
  return true;
}
function remove(P: Ponte, i: number) {
  const [c] = P.cels.splice(i, 1);
  vivos.delete(c.k); // se o chunk estiver fora, vira sobra e a varredura pega
  tiraPlaca(c.k);
}

function poeBlocos(P: Ponte, novos: { x: number; y: number; z: number; alto: number }[]) {
  if (!novos.length) return;
  const cels = novos.map((c) => ({ ...c, k: chave(P.dim.id, c.x, c.y, c.z) }));
  for (const c of cels) registro().add(c.k);
  grava(); // antes de pôr
  for (const c of cels) {
    const b = acha(P.dim, c);
    if (!b?.isAir) {
      registro().delete(c.k);
      continue;
    }
    try {
      vivos.add(c.k);
      b.setPermutation(BlockPermutation.resolve(PLACA, { "fendas:alto": c.alto }));
      P.cels.push(c);
      if (now() >= (P.brilha ?? 0)) {
        P.brilha = now() + 6;
        solto(P.dim, "mg_placa", { x: c.x + 0.5, y: piso(c), z: c.z + 0.5 });
      }
    } catch (e) {
      vivos.delete(c.k);
      registro().delete(c.k);
      log("ponte: não coloquei o bloco", c.k, String(e));
    }
  }
}

function andaPonte(p: Player, P: Ponte, passou: number) {
  const l = p.location, v = p.getVelocity(), rot = p.getRotation();
  if (p.isOnGround) P.nivel = Math.round(l.y * 2) / 2;
  else if (l.y < P.nivel - 0.6) P.nivel = Math.floor((l.y + Math.min(0, v.y) * 3) * 2) / 2; // caiu da beirada: apanha embaixo
  const andando = Math.hypot(v.x, v.z);
  const yaw = (rot.y * Math.PI) / 180;
  const dir = andando > 0.05 ? { x: v.x / andando, z: v.z / andando } : { x: -Math.sin(yaw), z: Math.cos(yaw) };
  const rampa = rot.x < -20 ? 0.5 : rot.x > 40 ? -0.5 : 0;
  const gente = P.dim.getPlayers({ location: l, maxDistance: 10 });
  const novos: { x: number; y: number; z: number; alto: number }[] = [];
  const pes = new Set<string>();
  const [min, max] = [P.dim.heightRange.min + 1, P.dim.heightRange.max - 3];
  const quer = (px: number, pz: number, alvo: number, frente: boolean) => {
    const x = Math.floor(px), z = Math.floor(pz), col = `${x},${z}`;
    if (frente ? pes.has(col) : false) return;
    const c = { x, z, ...celula(alvo) };
    if (c.y < min || c.y > max || novos.some((n) => n.x === x && n.z === z)) return;
    const meio = { x: x + 0.5, y: alvo, z: z + 0.5 };
    if (cruzaNevoa(P.dim, l, meio)) return; // a ponte não atravessa nem sobe acima de arena trancada
    const i = P.cels.findIndex((o) => o.x === x && o.z === z && Math.abs(o.y - c.y) <= 1);
    if (i >= 0) {
      const o = P.cels[i];
      // à frente, o olhar mudou: troca a altura da placa que ninguém está usando
      if (!frente || (o.y === c.y && o.alto === c.alto) || gente.some((q) => emCima(o, q))) return;
      remove(P, i);
    }
    const nova = { ...c, k: "" };
    if (noCorpo(nova, gente)) return;
    if (!acha(P.dim, c)?.isAir) return;
    novos.push(c);
  };
  // debaixo dos pés (a pessoa ocupa até quatro colunas)
  for (const dx of [-0.3, 0.3])
    for (const dz of [-0.3, 0.3]) {
      quer(l.x + dx, l.z + dz, P.nivel, false);
      pes.add(`${Math.floor(l.x + dx)},${Math.floor(l.z + dz)}`);
    }
  // à frente: o servidor vê a pessoa um pouco atrás de onde ela está, então sobra folga
  const longe = andando > 0.25 ? PONTE.passo + 1 : andando > 0.03 ? PONTE.passo : 1;
  for (let k = 1; k <= longe; k++)
    for (const s of [-0.3, 0.3]) quer(l.x + dir.x * k - dir.z * s, l.z + dir.z * k + dir.x * s, P.nivel + rampa * k, true);
  poeBlocos(P, novos);
  for (let i = 0; P.cels.length > PONTE.max && i < P.cels.length; ) {
    if (gente.some((q) => emCima(P.cels[i], q))) i++;
    else remove(P, i);
  }
  if (novos.length) grava();
  if (passou % 8 === 0) {
    fx(P.dim, "fendas:mote", up(l, 0.1), { color: MANA, count: 4, radius: 0.6, speed: 0.4 });
    if (passou % 40 === 0) sound(P.dim, "block.amethyst_block.chime", l, 0.5, 1.2);
  }
}

/** solta a ponte: avisa, fica pálida e some da ponta mais antiga para a mais nova */
function soltaPonte(id: string) {
  const P = pontes.get(id);
  if (!P) return;
  pontes.delete(id);
  if (!P.cels.length) return;
  P.some = now() + PONTE.aviso;
  desfazendo.push(P);
  for (const c of P.cels)
    tenta("marcar a ponte", () => {
      const b = acha(P.dim, c);
      if (b?.typeId === PLACA) b.setPermutation(b.permutation.withState("fendas:fraco" as never, true as never));
    });
  for (const q of P.dim.getPlayers())
    if (P.cels.some((c) => emCima(c, q) || Math.hypot(q.location.x - c.x, q.location.y - c.y, q.location.z - c.z) < 3)) {
      q.onScreenDisplay.setActionBar("§eA ponte vai se desfazer: saia de cima!");
      tenta("som de aviso", () => q.playSound("block.amethyst_block.resonate", { volume: 1, pitch: 0.7 }));
    }
}
system.runInterval(() => {
  if (!desfazendo.length) return;
  let mudou = false;
  for (let i = desfazendo.length - 1; i >= 0; i--) {
    const P = desfazendo[i];
    if (now() < P.some!) continue;
    const c = P.cels[0];
    if ((P.quebrados = (P.quebrados ?? 0) + 1) % 2) solto(P.dim, "mg_placa_quebra", { x: c.x + 0.5, y: piso(c), z: c.z + 0.5 });
    remove(P, 0);
    mudou = true;
    if (!P.cels.length) desfazendo.splice(i, 1);
  }
  if (mudou) tenta("gravar a ponte", grava);
}, 3);

/** sobras (reinício, chunk que estava fora): desfaz quando o lugar carregar */
let cursor = 0;
function varrePontes() {
  const sobras = [...registro()].filter((k) => !vivos.has(k));
  if (!sobras.length) return;
  if (cursor >= sobras.length) cursor = 0;
  let saiu = 0;
  for (const k of sobras.slice(cursor, cursor + 64)) if (tiraPlaca(k)) saiu++;
  cursor += 64 - saiu;
  if (saiu) grava();
}

// segunda rede: se a anotação se perder numa queda, o próprio bloco sem dono se apaga
system.beforeEvents.startup.subscribe((ev) => {
  ev.blockComponentRegistry.registerCustomComponent("fendas:ponte", {
    onTick: ({ block, dimension }) => {
      const k = chave(dimension.id, block.x, block.y, block.z);
      if (vivos.has(k)) return;
      tenta("apagar placa sem dono", () => {
        block.setType("minecraft:air");
        if (registro().delete(k)) grava();
      });
    },
  });
});

function ponte(p: Player): boolean {
  if (!paga(p, CUSTO.ponte.inicio)) return false;
  const P: Ponte = { dono: p.id, dim: p.dimension, nivel: Math.round(p.location.y * 2) / 2, cels: [] };
  sustenta(p, {
    id: "ponte_mana",
    nome: "a ponte",
    custo: () => (CUSTO.ponte.base + CUSTO.ponte.bloco * P.cels.length) * desconto(p),
    tick: (q, passou) => andaPonte(q, P, passou),
    fim: () => soltaPonte(P.dono),
  });
  pontes.set(p.id, P);
  playAct(p, "cast_raise");
  soltaSinal(p.dimension, maoDe(p), p.getViewDirection(), sinalDe("ponte_mana"));
  sound(p.dimension, "block.amethyst_block.chime", p.location, 1, 0.8);
  p.onScreenDisplay.setActionBar("§bPonte: ande; o olhar sobe e desce. §7Quanto maior, mais mana. Use de novo para soltar.");
  return true;
}

// ============================================================ mão de mana ============================================================
const BLOCO = "fendas:bloco_mana";
const REG_BLOCO = "bloco_mao";
interface Guardado {
  id: string;
  d: string;
  x: number;
  y: number;
  z: number;
  t: string;
  s: Record<string, boolean | number | string>;
  /** onde estava sendo posto quando foi anotado: se já está lá, não volta à origem (não duplica) */
  para?: [number, number, number];
}
const lerGuardados = () => worldGet<Guardado[]>(REG_BLOCO, []);
const poeGuardado = (g: Guardado) => worldSet(REG_BLOCO, [...lerGuardados().filter((o) => o.id !== g.id), g]);
const tiraGuardado = (id: string) => worldSet(REG_BLOCO, lerGuardados().filter((o) => o.id !== id));

interface Mao {
  tipo: "bicho" | "jogador" | "bloco";
  e: Entity;
  dist: number;
  g?: Guardado;
  /** quando o forte se solta */
  ate?: number;
  /** as mãos de mana desenhadas em volta */
  halo?: Entity;
  poder: number;
}
const maos = new Map<string, Mao>();
interface Voo {
  m: Mao;
  dono: string;
  t: number;
  v: number;
  pegos: Set<string>;
  ultimo: Vector3;
}
const lancados = new Map<string, Voo>();

/**
 * Só blocos cheios e sem dados: lista do que PODE, porque o que falta na lista apenas não se move, e um esquecimento numa
 * lista de proibidos apagaria o conteúdo de um bloco.
 */
const PODE = new RegExp(
  "^minecraft:(([a-z_]+_)?(stone|cobblestone|sandstone|deepslate|tuff|andesite|granite|diorite|terracotta|concrete|concrete_powder|wool|planks|log|wood|stem|hyphae|bricks|ore|glass|ice|copper|basalt|blackstone|prismarine|quartz_block|purpur_block|copper_block)" +
    "|dirt|coarse_dirt|rooted_dirt|grass_block|podzol|mycelium|mud|packed_mud|clay|sand|red_sand|gravel|snow|moss_block|netherrack|obsidian|crying_obsidian|brick_block|stonebrick|hay_block|melon_block|pumpkin|amethyst_block|calcite|dripstone_block|magma|shroomlight|glowstone|sponge|bone_block|mossy_cobblestone|sea_lantern|honeycomb_block|soul_soil)$",
);
const NUNCA = /infested|reinforced|frosted|command|structure|sculk|piston/;
/** o que se apoia num vizinho e cairia junto */
const PENDURADO = /torch|ladder|sign|button|lever|banner|vine|frame|bell|lantern|rail|door|bed|coral_fan|amethyst_cluster|_bud|bulb|hook|portal/;
/** texturas do visual, na mesma ordem de BLOCOS_MAO em scripts/gen_blocks.py */
const VISUAIS: [RegExp, number][] = [
  [/grass_block|podzol|mycelium|moss/, 3], [/cobble|gravel/, 2], [/deepslate|tuff/, 16], [/sandstone/, 17], [/brick/, 15], [/andesite/, 26], [/granite/, 27], [/diorite/, 28],
  [/blackstone/, 23], [/basalt/, 24], [/netherrack/, 20], [/end_stone/, 21], [/obsidian/, 19], [/glass/, 18], [/ice/, 22], [/snow|calcite|quartz/, 25], [/copper/, 29],
  [/spruce_(log|wood)/, 10], [/birch_(log|wood)/, 11], [/_(log|wood|stem|hyphae)$/, 9], [/spruce_planks/, 7], [/birch_planks/, 8], [/planks/, 6], [/wool|concrete/, 13],
  [/terracotta|clay/, 14], [/sand/, 5], [/dirt|mud|soul/, 4], [/stone|ore/, 1],
];
const visualDe = (t: string) => VISUAIS.find(([r]) => r.test(t.slice(10)))?.[1] ?? 0;

/** por que este bloco não se move ("" = move) */
export function naoMove(dim: Dimension, b: { x: number; y: number; z: number }): string {
  const q = acha(dim, b);
  if (!q || q.isAir || q.isLiquid) return "Não há bloco aí.";
  if (q.typeId.startsWith("fendas:")) return "A mana escorrega neste bloco.";
  if (!PODE.test(q.typeId) || NUNCA.test(q.typeId) || q.getComponent("minecraft:inventory") || q.isWaterlogged) return "Este bloco não se deixa mover.";
  const acima = acha(dim, up(q.location, 1));
  if (acima && !acima.isAir && !acima.isLiquid && (!PODE.test(acima.typeId) || /sand$|gravel|powder/.test(acima.typeId))) return "Há algo apoiado neste bloco.";
  for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (PENDURADO.test(acha(dim, { x: q.x + dx, y: q.y, z: q.z + dz })?.typeId.replace("sea_lantern", "") ?? "")) return "Há algo preso neste bloco.";
  for (const A of nevoaTeste.arenas.values()) if (A.fechada && contem(A.forma, centro(q.location), 2)) return "A névoa prende os blocos desta arena.";
  return "";
}

/** ar mais perto de q, sem passar para o outro lado de uma névoa */
function vaga(dim: Dimension, q: Vector3): Vector3 | undefined {
  const o = { x: Math.floor(q.x), y: Math.floor(q.y), z: Math.floor(q.z) };
  for (let r = 0; r <= 3; r++)
    for (let dy = 0; dy <= r; dy++)
      for (const y of dy ? [dy, -dy] : [0])
        for (let dx = -r; dx <= r; dx++)
          for (let dz = -r; dz <= r; dz++) {
            if (Math.max(Math.abs(dx), Math.abs(dz), Math.abs(y)) !== r) continue;
            const c = { x: o.x + dx, y: o.y + y, z: o.z + dz };
            if (acha(dim, c)?.isAir && !cruzaNevoa(dim, q, centro(c)) && !dim.getPlayers({ location: centro(c), maxDistance: 1.2 }).length) return c;
          }
  return undefined;
}
const ehBloco = (dim: Dimension, q: Vector3, g: Guardado) => {
  const b = acha(dim, q);
  if (b?.typeId !== g.t) return false;
  const s = b.permutation.getAllStates();
  return Object.entries(g.s).every(([k, v]) => s[k] === v);
};
/** põe o bloco em `c` (anotando antes); false = ficou anotado para depois */
function poeBloco(g: Guardado, c: Vector3): boolean {
  const dim = world.getDimension(g.d);
  const b = acha(dim, c);
  if (!b) return false;
  try {
    poeGuardado({ ...g, para: [c.x, c.y, c.z] });
    b.setPermutation(BlockPermutation.resolve(g.t, g.s));
    tiraGuardado(g.id);
    solto(dim, "mg_placa", { x: c.x + 0.5, y: c.y + 1, z: c.z + 0.5 });
    sound(dim, "use.stone", centro(c), 0.8, 1.2);
    return true;
  } catch (e) {
    log("mão: não devolvi o bloco", g.t, JSON.stringify(c), String(e));
    return false;
  }
}
/** perto de onde está; sem vaga, na origem ou ao lado dela */
function devolveBloco(g: Guardado, perto?: Vector3) {
  const dim = world.getDimension(g.d);
  const origem = { x: g.x, y: g.y, z: g.z };
  const c = (perto && vaga(dim, perto)) ?? vaga(dim, origem);
  if (c) poeBloco(g, c);
}
const sumirVisual = (e: Entity) => tenta("tirar o bloco de mana", () => e.isValid && e.remove());

/** sobras de um reinício: o bloco volta à origem e o visual órfão some */
function varreBlocos() {
  const emUso = new Set([...maos.values(), ...[...lancados.values()].map((v) => v.m)].map((m) => m.g?.id));
  for (const g of lerGuardados()) {
    if (emUso.has(g.id)) continue;
    const dim = world.getDimension(g.d);
    const origem = { x: g.x, y: g.y, z: g.z };
    if (!acha(dim, origem)) continue; // chunk ainda fora
    if (g.para && ehBloco(dim, { x: g.para[0], y: g.para[1], z: g.para[2] }, g)) tiraGuardado(g.id);
    else {
      const c = vaga(dim, origem);
      if (c) poeBloco(g, c);
      else log("mão: sem lugar para devolver o bloco", g.t, JSON.stringify(origem));
    }
  }
  const visuais = new Set([...maos.values(), ...[...lancados.values()].map((v) => v.m)].map((m) => m.e.id));
  for (const d of ["overworld", "nether", "the_end", "fendas:arquipelago", "fendas:expedicoes"])
    tenta("varrer visuais", () => {
      for (const e of world.getDimension(d).getEntities({ type: BLOCO })) if (!visuais.has(e.id)) e.remove();
    });
}
system.runInterval(() => {
  tenta("varrer pontes", varrePontes);
  tenta("varrer blocos", varreBlocos);
}, 40);

/** NPCs e cenário ficam onde estão */
const FIXO = /^(fendas:npc|minecraft:npc|minecraft:armor_stand)/;

function prendeBicho(p: Player, e: Entity, dist: number, poder: number): Mao | undefined {
  const nega = (t: string) => (p.onScreenDisplay.setActionBar(t), undefined);
  if ([...maos.values()].some((m) => m.e.id === e.id)) return nega("§7Outra mão já segura isso.");
  if (e.typeId === "minecraft:player") {
    const q = e as Player;
    if (q.isSneaking) {
      msg(q, `§7Você recusou a mão de mana de §f${p.name}§7.`);
      return nega(`§7${q.name} recusou (está agachado).`);
    }
    if (formaDe(q) || q.isGliding || q.getComponent("minecraft:riding") || sustentando(q) === "voar") return nega(`§7Não dá para carregar ${q.name} agora.`);
    msg(q, `§b${p.name} envolve você em mana. §7Agache para se soltar.`);
    pousa(q); // nunca toma queda por causa disso
    return { tipo: "jogador", e: q, dist, poder };
  }
  if (chefe(e) || [...nevoaTeste.arenas.values()].some((A) => A.v.chefe.id === e.id)) return nega("§cChefes não se deixam carregar.");
  if (FIXO.test(e.typeId) || !(isEnemy(e) || e.matches({ families: ["mob"] })) || e.getComponent("minecraft:riding") || (e.getComponent("minecraft:rideable") as any)?.getRiders?.().length)
    return nega("§7A mana não segura isso.");
  const forte = ehForte(e);
  if (forte) p.onScreenDisplay.setActionBar("§6É forte demais: vai se soltar logo!");
  return { tipo: "bicho", e, dist, poder, ate: forte ? now() + MAO.forte : undefined };
}

function prendeBloco(p: Player, b: { x: number; y: number; z: number; typeId: string; permutation: BlockPermutation }, dist: number, poder: number): Mao | undefined {
  const dim = p.dimension;
  const why = naoMove(dim, b);
  if (why) {
    p.onScreenDisplay.setActionBar("§7" + why);
    return undefined;
  }
  const g: Guardado = { id: `${p.id}:${now()}`, d: dim.id, x: b.x, y: b.y, z: b.z, t: b.typeId, s: b.permutation.getAllStates() };
  const e = dim.spawnEntity(BLOCO as never, { x: b.x + 0.5, y: b.y, z: b.z + 0.5 });
  try {
    e.setProperty("fendas:tex", visualDe(g.t));
    poeGuardado(g); // antes de tirar
    acha(dim, b)!.setType("minecraft:air");
  } catch (x) {
    log("mão: não peguei o bloco", g.t, String(x));
    sumirVisual(e);
    return undefined; // a anotação, se foi feita, devolve na varredura
  }
  return { tipo: "bloco", e, dist, g, poder };
}

function seguraPasso(p: Player, m: Mao, passou: number) {
  const e = m.e;
  if (!e.isValid || !living(e) || e.dimension.id !== p.dimension.id) return encerra(p.id, "alvo");
  if (lockTarget(p)) toggleLock(p); // carregando, o mouse é da mão: a mira travada brigaria com ele
  const l = e.location;
  if (Math.hypot(l.x - p.location.x, l.y - p.location.y, l.z - p.location.z) > MAO.solta) return encerra(p.id, "alvo");
  if (m.tipo === "jogador" && (e as Player).isSneaking && passou > 10) {
    msg(e as Player, "§7Você se soltou.");
    return encerra(p.id, "alvo");
  }
  if (m.ate && now() >= m.ate) {
    p.onScreenDisplay.setActionBar("§6Ele se soltou!");
    return encerra(p.id, "alvo");
  }
  const v = p.getViewDirection();
  const alvo = add(p.getHeadLocation(), mul(v, m.dist));
  alvo.y = Math.max(p.location.y - 3, alvo.y - (m.tipo === "bloco" ? 0.4 : 0.9));
  const d = sub(alvo, l);
  const falta = Math.hypot(d.x, d.y, d.z);
  if (m.tipo === "jogador") {
    // impulso, não teleporte: no aparelho de quem é levado o movimento fica liso
    const q = e as Player, vq = q.getVelocity();
    const lim = (x: number) => Math.max(-0.5, Math.min(0.5, x));
    let puxa = { x: lim(d.x * 0.2 - vq.x * 0.5), y: lim(d.y * 0.2 - vq.y * 0.5), z: lim(d.z * 0.2 - vq.z * 0.5) };
    if (cruzaNevoa(q.dimension, l, add(l, mul(add(vq, puxa), 4)))) puxa = { x: -vq.x, y: -vq.y, z: -vq.z };
    q.applyImpulse(puxa);
  } else {
    const max = m.ate ? 0.35 : 1.2;
    const prox = falta > max ? add(l, mul(d, max / falta)) : alvo;
    if (!cruzaNevoa(e.dimension, l, prox)) e.tryTeleport(prox, { checkForBlocks: true, keepVelocity: false });
    if (m.tipo === "bicho") {
      e.clearVelocity();
      if (passou % 10 === 0) {
        e.addEffect("slowness", 15, { amplifier: 6, showParticles: false });
        if (!isEnemy(e)) pousa(e);
      }
    }
  }
  const meio = up(e.location, m.tipo === "bloco" ? 0.5 : 0.9);
  if (!m.halo?.isValid) m.halo = solto(e.dimension, "mg_mao", meio);
  move(m.halo, meio, v);
  if (passou % 3 === 0) {
    const mao = up(p.location, 1.2);
    for (const k of [0.25, 0.5, 0.75]) fx(p.dimension, "fendas:mote", add(mao, mul(sub(meio, mao), k)), { color: CLARO, size: 0.08, life: 0.15, speed: 0 });
  }
}

/** larga o que a mão segura (sem arremessar) */
function solta(id: string, lanca?: Vector3) {
  const m = maos.get(id);
  if (!m) return;
  maos.delete(id);
  tira(m.halo);
  tenta("soltar", () => {
    if (m.e.isValid) solto(m.e.dimension, "mg_estouro_mana", up(m.e.location, m.tipo === "bloco" ? 0.5 : 1));
    if (lanca && m.e.isValid) {
      if (m.tipo === "jogador") pousa(m.e);
      m.e.clearVelocity();
      if (m.tipo !== "bloco") m.e.applyImpulse(lanca);
      lancados.set(m.e.id, { m, dono: id, t: 0, v: Math.hypot(lanca.x, lanca.y, lanca.z), pegos: new Set(), ultimo: { ...m.e.location } });
      // o bloco não tem física própria: quem o leva é o script
      if (m.tipo === "bloco") voaBloco(m.e.id, lanca);
      return;
    }
    if (m.tipo === "bloco") {
      devolveBloco(m.g!, m.e.isValid ? m.e.location : undefined);
      sumirVisual(m.e);
    } else if (m.e.isValid) {
      m.e.clearVelocity();
      if (m.tipo === "jogador" || !isEnemy(m.e)) pousa(m.e);
    }
  });
}

/** dano de quem foi atirado e de quem ele atinge: só inimigos se ferem */
function impacto(v: Voo, onde: Vector3) {
  const dono = world.getAllPlayers().find((x) => x.id === v.dono);
  const dim = v.m.e.dimension;
  const dano = SKILLS.mao_mana.base * v.m.poder;
  if (v.m.tipo === "bicho" && isEnemy(v.m.e)) dealDamage(v.m.e, dano, dono, "magic", "arcano");
  for (const o of enemiesNear(dim, onde, 1.8))
    if (o.id !== v.m.e.id && !v.pegos.has(o.id) && isEnemy(o)) {
      v.pegos.add(o.id);
      dealDamage(o, dano, dono, "magic", "arcano");
    }
  solto(dim, "mg_estouro_mana", up(onde, 0.6), 1.6);
  sound(dim, "random.explode", onde, 0.3, 1.8);
}
function voaBloco(id: string, vel: Vector3) {
  const v = lancados.get(id)!;
  let w = { ...vel };
  const it = system.runInterval(() => {
    try {
      const e = v.m.e;
      let fim = !e.isValid || ++v.t > MAO.voo;
      if (!fim) {
        const l = e.location, prox = add(l, mul(w, 0.8));
        w.y -= 0.05;
        const bate = !acha(e.dimension, up(prox, 0.4))?.isAir || cruzaNevoa(e.dimension, l, prox);
        const gente = enemiesNear(e.dimension, up(l, 0.4), 1.5).some(isEnemy);
        if (bate || gente) {
          impacto(v, l);
          fim = true;
        } else e.teleport(prox);
      }
      if (!fim) return;
      system.clearRun(it);
      lancados.delete(id);
      devolveBloco(v.m.g!, e.isValid ? e.location : undefined);
      sumirVisual(e);
    } catch (x) {
      log("mão: arremesso do bloco falhou", String(x));
      system.clearRun(it);
      lancados.delete(id); // a anotação devolve o bloco na varredura
      sumirVisual(v.m.e);
    }
  }, 1);
}
system.runInterval(() => {
  for (const [id, v] of lancados) {
    if (v.m.tipo === "bloco") continue;
    tenta("arremesso", () => {
      const e = v.m.e;
      if (!e.isValid || !living(e)) return void lancados.delete(id);
      const l = e.location;
      const andou = Math.hypot(l.x - v.ultimo.x, l.y - v.ultimo.y, l.z - v.ultimo.z);
      v.ultimo = { ...l };
      v.t++;
      const colidiu = v.t > 3 && v.v > 0.5 && andou < 0.25;
      const acertou = v.t > 1 && enemiesNear(e.dimension, l, 1.6).some((o) => o.id !== e.id && isEnemy(o));
      if (colidiu || acertou || (v.t > 3 && e.isOnGround)) {
        impacto(v, l);
        lancados.delete(id);
      } else if (v.t > MAO.voo) lancados.delete(id);
      v.v = Math.max(andou, v.v * 0.9);
    });
  }
}, 1);

/** atacar com a mão cheia arremessa. true = o clique era da mão */
export function arremessa(p: Player): boolean {
  const m = maos.get(p.id);
  if (!m) return false;
  const d = p.getViewDirection();
  const f = m.tipo === "jogador" ? 1.1 : 1.6;
  // o clique chega de dentro do evento de dano: tudo o que mexe no mundo fica para logo depois
  system.run(() => {
    if (!p.isValid || maos.get(p.id) !== m) return;
    solta(p.id, { x: d.x * f, y: d.y * f + 0.15, z: d.z * f });
    encerra(p.id, "vontade");
    playAct(p, "cast_forward");
    sound(p.dimension, "item.trident.throw", p.location, 0.9, 0.8);
  });
  return true;
}
cliqueHooks.push(arremessa);
world.afterEvents.entityHitBlock.subscribe((ev) => {
  if (ev.damagingEntity.typeId === "minecraft:player") arremessa(ev.damagingEntity as Player);
});

function mao(p: Player): boolean {
  const trava = lockTarget(p);
  let e = trava && living(trava) && Math.hypot(trava.location.x - p.location.x, trava.location.y - p.location.y, trava.location.z - p.location.z) <= MAO.alcance ? trava : undefined;
  e ??= naMira(p, MAO.alcance).find((h) => h.entity.id !== p.id && (h.entity.typeId === "minecraft:player" || isEnemy(h.entity) || h.entity.matches({ families: ["mob"] })) && living(h.entity))?.entity;
  const bloco = e ? undefined : raioBloco(p.dimension, p.getHeadLocation(), p.getViewDirection(), MAO.alcance - 2, { includeLiquidBlocks: false, includePassableBlocks: false })?.block;
  if (!e && !bloco) {
    p.onScreenDisplay.setActionBar("§7Nada ao alcance da mão de mana.");
    return false;
  }
  const q = e ? e.location : bloco!.location;
  const dist = Math.max(MAO.perto, Math.min(MAO.longe, Math.hypot(q.x - p.location.x, q.y - p.location.y, q.z - p.location.z)));
  const tipo = !e ? "bloco" : e.typeId === "minecraft:player" ? "jogador" : "bicho";
  if (getRT(p).mp < CUSTO.mao.inicio * desconto(p)) return paga(p, CUSTO.mao.inicio);
  const preso = e ? prendeBicho(p, e, dist, potencia()) : prendeBloco(p, bloco!, dist, potencia());
  if (!preso) return false; // recusado: a magia que já estava sustentada continua
  encerra(p.id, "troca"); // antes de guardar na mão, senão a saída da anterior soltaria o que acabou de ser pego
  paga(p, CUSTO.mao.inicio);
  if (trava) toggleLock(p);
  sustenta(p, {
    id: "mao_mana",
    nome: "a mão de mana",
    custo: () => CUSTO.mao[tipo] * desconto(p),
    tick: (dono, passou) => seguraPasso(dono, preso, passou),
    fim: () => solta(p.id),
  });
  maos.set(p.id, preso);
  playAct(p, "cast_raise");
  soltaSinal(p.dimension, maoDe(p), p.getViewDirection(), sinalDe("mao_mana"));
  sound(p.dimension, "block.amethyst_block.resonate", p.location, 0.8, 1.4);
  if (!preso.ate) p.onScreenDisplay.setActionBar("§bMão de mana: mova com o olhar. §7Ataque para arremessar; use de novo para soltar.");
  return true;
}

// ============================================================ flutuar e voar ============================================================
export interface Comando {
  /** 1 = para a frente, -1 = para trás */
  frente: number;
  pulo: boolean;
  agacha: boolean;
  corre: boolean;
}
/** o teste troca o controle: o boneco não tem teclas */
const comandos = new Map<string, Comando>();
function comando(p: Player): Comando {
  return (
    comandos.get(p.id) ?? {
      frente: p.inputInfo.getMovementVector().y,
      pulo: p.inputInfo.getButtonState(InputButton.Jump) === ButtonState.Pressed,
      agacha: p.inputInfo.getButtonState(InputButton.Sneak) === ButtonState.Pressed,
      corre: p.isSprinting,
    }
  );
}
interface NoAr {
  rapidez: number;
  dir: Vector3;
  clipe: string;
  /** quando repor o clipe (outro golpe usa o mesmo canal) */
  repor: number;
  /** o voo mágico ganha luz; flutuar não */
  magico: boolean;
}
const voos = new Map<string, NoAr>();
function poeiraDePouso(p: Player) {
  const l = p.location;
  solto(p.dimension, "mg_voo_anel", l);
  solto(p.dimension, "mg_voo_po", up(l, 0.9));
  sound(p.dimension, "block.amethyst_cluster.break", l, 0.6, 1.3);
}
const pesado = (p: Player) => now() < (arTeste.pesados.get(p.id)?.ate ?? 0);
const lim = (x: number, m: number) => Math.max(-m, Math.min(m, x));

/** posturas do voo (scripts/voo_anims.py); no chão o corpo volta à passada normal */
function clipe(p: Player, V: NoAr, nome: string) {
  if (p.isOnGround) {
    if (noCeu.delete(p.id)) {
      playHold(p, "none");
      if (V.magico) poeiraDePouso(p);
    }
    if (V.magico) camada(p, VOO_CAMADA, 0);
    V.clipe = "";
    return;
  }
  if (V.magico) camada(p, VOO_CAMADA, nome === "voo_paira" ? 1 : nome === "voo_frente" ? 2 : 3);
  noCeu.add(p.id);
  // golpe ou conjuração no mesmo canal: a postura volta assim que ele acabar
  if (now() < (actNow.get(p.id)?.until ?? 0)) V.repor = 0;
  if (V.clipe !== nome) {
    const parou = nome === "voo_paira" && (V.clipe === "voo_frente" || V.clipe === "voo_rapido");
    V.clipe = nome;
    if (parou) {
      playAct(p, "voo_para");
      V.repor = now() + 12;
      return;
    }
    V.repor = 0;
  }
  if (now() >= V.repor && now() >= (actNow.get(p.id)?.until ?? 0)) {
    playHold(p, nome);
    V.repor = now() + 40;
  }
}

function flutua(p: Player, V: NoAr, passou: number) {
  const c = comando(p), v = p.getVelocity();
  const lenta = p.getEffect("slow_falling");
  if (!lenta || lenta.duration < 12) p.addEffect("slow_falling", 40, { amplifier: 0, showParticles: false });
  // pular segurado no ar = pairar; agachado desce
  if (!pesado(p) && c.pulo && !c.agacha && !p.isOnGround && v.y < 0.02) p.applyImpulse({ x: -v.x * 0.02, y: lim(-v.y * 0.8 + 0.01, 0.12), z: -v.z * 0.02 });
  clipe(p, V, "voo_paira");
  if (passou % 20 === 0 && !p.isOnGround) solto(p.dimension, "mg_pluma", p.location);
}

function voa(p: Player, V: NoAr, passou: number) {
  const c = comando(p), v = p.getVelocity(), l = p.location;
  const teto = p.dimension.heightRange.max - 3;
  const max = c.corre ? VOO.rapido : VOO.normal;
  if (c.frente > 0.3) {
    V.rapidez = V.rapidez > max ? Math.max(max, V.rapidez - VOO.freia) : Math.min(max, V.rapidez + VOO.acelera);
    V.dir = p.getViewDirection();
  } else V.rapidez = Math.max(0, V.rapidez - VOO.freia * (c.frente < -0.3 ? 2 : 1));
  const quer = mul(V.dir, V.rapidez);
  if (c.pulo) quer.y += 0.25;
  if (c.agacha) quer.y -= 0.3;
  if (l.y >= teto) quer.y = Math.min(quer.y, -0.05);
  // arena trancada: freia antes da borda e do alto (a névoa devolveria de repelão)
  const A = arenaDe(p);
  if (A) {
    const dentro = (x: number, z: number) => contem(A, { x, y: A.chao + 1, z }, -1.5);
    if (!dentro(l.x + quer.x * 8, l.z + quer.z * 8)) {
      const meio = A.t === "circulo" ? { x: A.x, z: A.z } : { x: (A.x0 + A.x1) / 2, z: (A.z0 + A.z1) / 2 };
      const volta = dentro(l.x, l.z) ? { x: 0, z: 0 } : norm({ x: meio.x - l.x, y: 0, z: meio.z - l.z });
      quer.x = volta.x * 0.2;
      quer.z = volta.z * 0.2;
      V.rapidez = Math.min(V.rapidez, 0.15);
    }
    const alto = A.y1 - 3;
    if (l.y > alto) quer.y = Math.min(quer.y, -0.12);
    else if (l.y + quer.y * 8 > alto) quer.y = Math.max(0, (alto - l.y) / 8);
  }
  const peso = pesado(p); // um golpe antiaéreo pegou: não sobe nem avança até passar
  if (peso) V.rapidez = 0;
  const lev = p.getEffect("levitation");
  const lenta = p.getEffect("slow_falling");
  if (!lenta || lenta.duration < 12) p.addEffect("slow_falling", 40, { amplifier: 0, showParticles: false });
  // subir é efeito (o aparelho calcula e não treme); parar e descer são impulsos pequenos sobre a queda lenta
  let iy = 0;
  if (!peso && quer.y > 0.06) {
    const amp = Math.max(0, Math.min(11, Math.round(quer.y / 0.045) - 1));
    if (!lev || lev.duration < 8 || Math.abs(lev.amplifier - amp) > (amp ? 1 : 0)) {
      if (lev) p.removeEffect("levitation");
      p.addEffect("levitation", 30, { amplifier: amp, showParticles: false });
    }
  } else if (!peso) {
    if (lev) p.removeEffect("levitation");
    iy = lim((quer.y - v.y) * 0.5 + 0.01, 0.12);
  }
  if (!peso) p.applyImpulse({ x: lim((quer.x - v.x) * 0.25, 0.12), y: iy, z: lim((quer.z - v.z) * 0.25, 0.12) });
  clipe(p, V, V.rapidez < 0.08 ? "voo_paira" : V.rapidez > VOO.normal + 0.05 ? "voo_rapido" : "voo_frente");
  // o rastro fica para trás: em primeira pessoa não tampa nada
  const rapido = V.rapidez > VOO.normal + 0.05;
  if (passou % (rapido ? 3 : 6) === 0 && V.rapidez > 0.2) aponta(p.dimension, "mg_voo_rastro", add(up(l, 0.8), mul(V.dir, -1.2)), V.dir);
  if (passou % 6 === 3 && rapido) solto(p.dimension, "mg_voo_po", add(up(l, 0.8), mul(V.dir, -2.4)));
  if (passou % 32 === 0) sound(p.dimension, "item.elytra.loop", l, 0.15, 1.4);
}

function fimDoAr(p: Player, motivo: Fim) {
  const id = p.id;
  const magico = voos.get(id)?.magico && noCeu.has(id);
  voos.delete(id);
  comandos.delete(id);
  noCeu.delete(id);
  if (!p.isValid) return;
  camada(p, VOO_CAMADA, 0);
  if (motivo === "morte") return;
  p.removeEffect("levitation");
  playHold(p, "none");
  if (motivo === "dimensao") return void pousa(p);
  pousa(p, motivo === "mana");
  const q = magico ? pousos.get(id) : undefined;
  if (q) q.brilha = true;
  if (motivo === "mana") getRT(p).cd.set("voar", now() + VOO.cansaco);
}

function noAr(p: Player, id: "flutuar" | "voar"): boolean {
  if (p.isGliding || p.getComponent("minecraft:riding")) {
    p.onScreenDisplay.setActionBar("§7Não dá para fazer isso agora.");
    return false;
  }
  if (!paga(p, CUSTO[id].inicio)) return false;
  const V: NoAr = { rapidez: 0, dir: p.getViewDirection(), clipe: "", repor: 0, magico: id === "voar" };
  sustenta(p, {
    id,
    nome: id === "voar" ? "o voo" : "a flutuação",
    custo: () => (id === "voar" ? CUSTO.voar.base + (V.rapidez > VOO.normal + 0.05 ? CUSTO.voar.rapido : 0) : CUSTO.flutuar.base) * desconto(p),
    tick: (q, passou) => (id === "voar" ? voa : flutua)(q, V, passou),
    fim: fimDoAr,
  });
  voos.set(p.id, V);
  p.setDynamicProperty(POUSO, true); // quem sair ou o servidor cair no meio volta protegido da queda
  if (id === "voar" && p.isOnGround) p.applyImpulse({ x: 0, y: 0.5, z: 0 });
  else p.addEffect("slow_falling", 40, { amplifier: 0, showParticles: false });
  soltaSinal(p.dimension, maoDe(p), p.getViewDirection(), sinalDe(id));
  if (id === "voar") {
    solto(p.dimension, "mg_voo_salto", p.location);
    solto(p.dimension, "mg_voo_anel", p.location);
  }
  sound(p.dimension, "block.amethyst_block.resonate", p.location, 1, id === "voar" ? 0.7 : 1.2);
  p.onScreenDisplay.setActionBar(
    id === "voar"
      ? "§bVoo: ande para a frente e olhe o rumo. §7Pular sobe, agachar desce, correr acelera. Use de novo para pousar."
      : "§bFlutuando: você cai devagar. §7Segure pular para pairar; use de novo para parar.",
  );
  return true;
}

hurtHooks.push((ev) => {
  const causa = ev.damageSource.cause, alvo = ev.hurtEntity, quem = ev.damageSource.damagingEntity;
  if (causa === EntityDamageCause.fall || causa === EntityDamageCause.flyIntoWall) {
    if (pousos.has(alvo.id) || voos.has(alvo.id)) ev.cancel = true;
    return;
  }
  // quem está preso na mão não alcança ninguém
  if (quem && alvo.typeId === "minecraft:player" && [...maos.values()].some((m) => m.tipo === "bicho" && m.e.id === quem.id)) ev.cancel = true;
});
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (!ev.initialSpawn) return;
  system.runTimeout(() => {
    if (ev.player.isValid && ev.player.getDynamicProperty(POUSO)) pousa(ev.player); // saiu (ou caiu o servidor) no ar
  }, 4);
});
world.afterEvents.entityDie.subscribe((ev) => {
  const p = ev.deadEntity;
  if (p?.typeId !== "minecraft:player") return;
  pousos.delete(p.id);
  (p as Player).setDynamicProperty(POUSO, undefined);
});

// ============================================================ as magias ============================================================
const def = (a: Ability) => ABILITIES.set(a.id, a);
/** usar de novo solta */
const liga = (id: string, comeca: (p: Player) => boolean) => (p: Player) => {
  if (sustentando(p) !== id) return comeca(p);
  encerra(p.id, "vontade");
  return true;
};
def({
  id: "ponte_mana",
  name: "Ponte de Mana",
  desc: "Placas de mana nascem sob os seus pés e à frente; o olhar faz a ponte subir ou descer, e os amigos podem andar nela. Gasta mana enquanto você sustenta, mais quanto maior. Use de novo para soltar.",
  cd: 10,
  cast: liga("ponte_mana", ponte),
});
def({
  id: "mao_mana",
  name: "Mão de Mana",
  desc: "Envolve uma criatura, um amigo ou um bloco e o leva para onde você olha. Ataque para arremessar; use de novo para soltar. Chefes não são carregados, os fortes se soltam e um amigo agachado recusa.",
  cd: 10,
  cast: liga("mao_mana", mao),
});
def({
  id: "flutuar",
  name: "Flutuar",
  desc: "Você cai devagar, e segurando pular fica parado no ar. Gasta pouca mana. Use de novo para parar.",
  cd: 10,
  cast: liga("flutuar", (p) => noAr(p, "flutuar")),
});
def({
  id: "voar",
  name: "Voo",
  desc: "Voe para onde olha: pular sobe, agachar desce, correr acelera e soltar o controle para no ar. Gasta muita mana; se ela acabar, você desce em segurança, mas chega exausto. Use de novo para pousar.",
  cd: 10,
  cast: liga("voar", (p) => noAr(p, "voar")),
});

export const realidadeTeste = {
  pontes,
  desfazendo,
  maos,
  lancados,
  voos,
  pousos,
  comandos,
  registro,
  lerGuardados,
  varre: () => {
    varrePontes();
    varreBlocos();
  },
  /** esquece tudo o que está em memória, sem desfazer: o mundo fica como depois de um reinício */
  esquece: () => {
    sustentaTeste.esquece();
    for (const m of [pontes, maos, lancados, voos, pousos, comandos] as Map<string, unknown>[]) m.clear();
    desfazendo.length = 0;
    vivos.clear();
    anotados = undefined;
  },
};
