/**
 * Porta de névoa das arenas de chefe (docs/CHEFES.md): trancada, como nos Souls. Fecha quando quem começou a luta já está
 * dentro; quem está dentro só sai vencendo ou morrendo; quem está fora entra quando quiser. Monstro que não é da luta se
 * desfaz. Não põe bloco nem efeito no jogador: a contenção é só por script e o estado é só memória, então reiniciar o
 * servidor abre tudo. Não importa world/dungeons.ts (é ele que chama daqui).
 */
import { Entity, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { chao } from "../classes/golpe_util";
import { hurtHooks } from "../combat/combat";
import { fx, isEnemy, isOverworld, living, log, msg, now, sound } from "../core/util";
import { vfx } from "../core/vfx";
import { VFX_DURA } from "../core/vfx_dados";
import { FAIXAS, faixaDoTipo } from "../realm/faixas";
import { MOBS } from "../realm/mobs";
import { BOSS_NAMES } from "./bossnames";

/** y0..y1 = altura que conta como dentro; chao = onde a cortina nasce */
interface Alturas {
  y0: number;
  y1: number;
  chao: number;
}
export type Forma = Alturas & ({ t: "caixa"; x0: number; x1: number; z0: number; z1: number } | { t: "circulo"; x: number; z: number; r: number });
export interface Porta {
  min: Vector3;
  max: Vector3;
  eixo: "x" | "z";
}
export interface Vigia {
  siteId: string;
  /** centro e raio do registro: valem quando o lugar não tem limites próprios */
  centro: Vector3;
  raio: number;
  chefe: Entity;
  limites?: { min: Vector3; max: Vector3 };
  porta?: Porta;
  /** mais de uma passagem: uma cortina em cada */
  portas?: Porta[];
  /** chefes em grupo (as Três Irmãs): trocar a referência não reabre a névoa */
  grupo?: boolean;
}

export const REGRAS = {
  /** 60 s sem dano de nenhum dos lados abre */
  parado: 1200,
  /** chefe fora da arena por 10 s: preso */
  chefeFora: 200,
  /** ninguém vivo dentro por 1 s */
  vazia: 20,
  /** quem inicia a luta tem de estar este tanto para dentro */
  margem: 1.5,
  /** alguém no vão segura o fechamento por no máximo 5 s */
  esperaNoVao: 100,
  /** mais longe que isto do centro da arena (além do raio) não é golpe nem pérola: foi levado de propósito (comando, viagem) */
  solta: 64,
  /** cortinas vivas por arena */
  cortinas: 8,
};

interface Arena {
  v: Vigia;
  forma: Forma;
  fechada: boolean;
  dentro: Set<string>;
  /** voltaram ao servidor já dentro: passam livres até saírem uma vez */
  livres: Set<string>;
  seguro: Map<string, Vector3>;
  ultimoDano: number;
  chefeForaDesde?: number;
  vaziaDesde?: number;
  vaoDesde?: number;
  /** depois de uma válvula, só fecha de novo quando houver dano outra vez */
  esperaDano: boolean;
  varreEm: number;
  cortinas: Map<string, { e?: Entity; ate: number }>;
  motivo?: string;
}

const arenas = new Map<string, Arena>();
const formas = new Map<string, Forma>();
const protegido = new Map<string, number>();

export function registraForma(siteId: string, forma: Forma) {
  formas.set(siteId, forma);
}
export const formaDe = (siteId: string) => formas.get(siteId);
/** o lugar deixou de existir (estrutura regenerada) */
export function esqueceArena(siteId: string) {
  abreNevoa(siteId, "lugar desfeito");
  formas.delete(siteId);
}

function formaDoVigia(v: Vigia): Forma {
  const propria = formas.get(v.siteId);
  if (propria) return propria;
  if (v.limites) {
    const { min, max } = v.limites;
    return { t: "caixa", x0: min.x, x1: max.x + 1, z0: min.z, z1: max.z + 1, y0: min.y - 1.5, y1: max.y + 1.5, chao: min.y };
  }
  const c = v.centro;
  return { t: "circulo", x: c.x, z: c.z, r: v.raio, y0: c.y - 3, y1: c.y + 10, chao: c.y };
}

/** quem luta conta como na arena até aqui além da borda: mais que os 0,25 em que a névoa devolve, ou quem encosta na parede
 *  fica de fora para o chefe e de dentro para a névoa, e a luta se desfaz com ele ali */
export const FOLGA_LUTA = 0.6;
/** folga > 0 alarga a arena, < 0 encolhe */
export function contem(f: Forma, p: Vector3, folga = 0): boolean {
  if (p.y < f.y0 || p.y > f.y1) return false;
  if (f.t === "circulo") return Math.hypot(p.x - f.x, p.z - f.z) <= f.r + folga;
  return p.x >= f.x0 - folga && p.x <= f.x1 + folga && p.z >= f.z0 - folga && p.z <= f.z1 + folga;
}
const meioDe = (f: Forma): Vector3 => (f.t === "circulo" ? { x: f.x, y: f.chao, z: f.z } : { x: (f.x0 + f.x1) / 2, y: f.chao, z: (f.z0 + f.z1) / 2 });
const raioDe = (f: Forma) => (f.t === "circulo" ? f.r : Math.hypot(f.x1 - f.x0, f.z1 - f.z0) / 2);
/** o ponto trazido para dentro, a `folga` blocos da borda */
function puxa(f: Forma, p: Vector3, folga: number): Vector3 {
  const y = Math.min(f.y1 - 2, Math.max(f.chao, p.y));
  if (f.t === "caixa") return { x: Math.min(f.x1 - folga, Math.max(f.x0 + folga, p.x)), y, z: Math.min(f.z1 - folga, Math.max(f.z0 + folga, p.z)) };
  const dx = p.x - f.x, dz = p.z - f.z, d = Math.hypot(dx, dz);
  const k = d > f.r - folga ? (f.r - folga) / d : 1;
  return { x: f.x + dx * k, y, z: f.z + dz * k };
}

/** há um chefe vivo numa arena com o centro a até `r` blocos (no plano) de `p`: a luz dali enfraquece */
export function lutaPerto(p: Vector3, r: number): boolean {
  for (const A of arenas.values()) {
    const c = A.v.centro;
    if (A.v.chefe.isValid && living(A.v.chefe) && Math.hypot(c.x - p.x, c.z - p.z) <= r && Math.abs(c.y - p.y) <= 24) return true;
  }
  return false;
}

/** chamado a cada passada da sala de chefe enquanto o chefe existe */
export function vigiaArena(v: Vigia) {
  const A = arenas.get(v.siteId);
  if (A && (v.grupo || A.v.chefe.id === v.chefe.id)) {
    A.v = v;
    A.forma = formaDoVigia(v);
    return;
  }
  if (A) abre(A, "chefe novo");
  arenas.set(v.siteId, { v, forma: formaDoVigia(v), fechada: false, dentro: new Set(), livres: new Set(), seguro: new Map(), ultimoDano: now(), esperaDano: false, varreEm: 0, cortinas: new Map() });
}
export function abreNevoa(siteId: string, motivo: string) {
  const A = arenas.get(siteId);
  if (!A) return;
  abre(A, motivo);
  arenas.delete(siteId);
}

/** só para quem está na luta ou chegando perto; volume alto para alcançar a arena inteira */
function somNaArena(A: Arena, id: string, volume: number, tom: number) {
  for (const p of world.getAllPlayers()) {
    if (!isOverworld(p.dimension) || !(A.dentro.has(p.id) || contem(A.forma, p.location, 8))) continue;
    try {
      p.playSound(id, { volume, pitch: tom });
    } catch (e) {
      log("névoa: som falhou", id, String(e));
    }
  }
}

function abre(A: Arena, motivo: string) {
  A.motivo = motivo;
  if (!A.fechada) return;
  A.fechada = false;
  log("névoa: aberta", A.v.siteId, motivo);
  try {
    somNaArena(A, "respawn_anchor.deplete", 0.8, 0.6);
    for (const c of A.cortinas.values()) {
      if (!c.e?.isValid) continue;
      fx(c.e.dimension, "fendas:smoke", { ...c.e.location, y: c.e.location.y + 1.6 }, { color: [0.82, 0.85, 0.9, 0.5], count: 10, radius: 1.6, size: 0.8, speed: 1.2 });
      c.e.remove();
    }
  } catch (e) {
    log("névoa: efeito de abrir falhou", String(e));
  }
  A.cortinas.clear();
  A.dentro.clear();
  A.seguro.clear();
  A.chefeForaDesde = A.vaziaDesde = A.vaoDesde = undefined;
}

/** criativo e espectador passam livres */
function mortal(p: Player): boolean {
  const g = p.getGameMode();
  return g !== GameMode.Creative && g !== GameMode.Spectator;
}

function fecha(A: Arena, gente: Player[]) {
  A.fechada = true;
  A.motivo = undefined;
  A.esperaDano = false;
  A.ultimoDano = now();
  A.varreEm = 0;
  A.vaoDesde = A.vaziaDesde = undefined;
  // só quem já está dentro entra na lista: ninguém é movido
  for (const p of gente) if (!A.livres.has(p.id) && contem(A.forma, p.location)) A.dentro.add(p.id);
  log("névoa: fechada", A.v.siteId, `${A.dentro.size} dentro`);
  somNaArena(A, "respawn_anchor.charge", 1, 0.5);
}

const passagens = (v: Vigia): Porta[] => v.portas ?? (v.porta ? [v.porta] : []);

/** alguém em cima da linha onde a cortina vai aparecer */
function noVao(A: Arena, p: Player): boolean {
  const q = p.location, portas = passagens(A.v);
  if (portas.length) return portas.some((porta) => q.x > porta.min.x - 0.4 && q.x < porta.max.x + 1.4 && q.z > porta.min.z - 0.4 && q.z < porta.max.z + 1.4 && q.y >= porta.min.y - 1 && q.y <= porta.max.y);
  return contem(A.forma, q, 0.8) && !contem(A.forma, q, -0.8);
}

// ------------------------------------------------------------------ volta para dentro
const PASSA = /:air$|structure_void|candle|vine|carpet|hanging_roots|short_grass|tall_grass|fern|snow_layer|light_block|^fendas:luz_|deadbush|flower|mushroom$/;
function livreEm(p: Player, q: Vector3): Vector3 | undefined {
  const d = p.dimension;
  const x = Math.floor(q.x), z = Math.floor(q.z), y = Math.floor(q.y + 0.1);
  try {
    for (const dy of [0, 1, -1, 2, -2, 3, -3]) {
      const pe = d.getBlock({ x, y: y + dy, z }), cabeca = d.getBlock({ x, y: y + dy + 1, z }), base = d.getBlock({ x, y: y + dy - 1, z });
      if (!pe || !cabeca || !base) continue;
      if (PASSA.test(pe.typeId) && PASSA.test(cabeca.typeId) && !PASSA.test(base.typeId) && !base.isLiquid) return { x: x + 0.5, y: y + dy, z: z + 0.5 };
    }
  } catch (e) {
    log("névoa: bloco não lido na volta", String(e));
  }
  return undefined;
}

function pontoDeVolta(A: Arena, p: Player): Vector3 {
  const tentativas: Vector3[] = [];
  const guardado = A.seguro.get(p.id);
  if (guardado) tentativas.push(guardado);
  const borda = puxa(A.forma, p.location, 1.5);
  for (const [dx, dz] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [2, 2], [-2, -2], [2, -2], [-2, 2]]) tentativas.push({ x: borda.x + dx, y: borda.y, z: borda.z + dz });
  tentativas.push(A.v.centro, meioDe(A.forma));
  for (const t of tentativas) {
    const q = livreEm(p, t);
    if (q && contem(A.forma, q, -0.4)) return q;
  }
  log("névoa: sem ponto livre, volta para o chefe", A.v.siteId, p.name);
  return chao(p.dimension, A.v.chefe.location);
}

function devolve(A: Arena, p: Player) {
  const q = pontoDeVolta(A, p);
  protegido.set(p.id, now() + 30); // nem queda nem sufoco por causa da volta
  p.teleport(q, { rotation: p.getRotation() });
  p.clearVelocity();
  // o empurrão chega um tick depois do dano
  system.runTimeout(() => {
    if (p.isValid) p.clearVelocity();
  }, 2);
  sound(p.dimension, "respawn_anchor.charge", q, 0.5, 0.7);
  fx(p.dimension, "fendas:smoke", { ...q, y: q.y + 1 }, { color: [0.82, 0.85, 0.9, 0.6], count: 14, radius: 0.8, size: 0.6, speed: 0.6 });
  log("névoa: devolvido para dentro", p.name, A.v.siteId);
}

hurtHooks.push((ev) => {
  const ate = protegido.get(ev.hurtEntity.id);
  if (ate !== undefined && now() < ate && (ev.damageSource.cause === "fall" || ev.damageSource.cause === "suffocation")) ev.damage = 0;
});

// ------------------------------------------------------------------ quem não é da luta
/** nome que o próprio jogo pôs no mob (o resto é nome dado por jogador, e esse não se toca) */
function nomeDoJogo(e: Entity): boolean {
  const limpa = (s: string) => s.replace(/§./g, "");
  const nome = limpa(e.nameTag);
  if (nome === limpa(BOSS_NAMES[e.typeId] ?? "")) return true;
  const kind = e.getDynamicProperty("fendas:kind");
  if (typeof kind !== "string" || !MOBS[kind]) return false;
  return nome === limpa(MOBS[kind].name) || nome === limpa(FAIXAS[faixaDoTipo(kind)].cor + MOBS[kind].name);
}

function expulsa(A: Arena, e: Entity) {
  const m = meioDe(A.forma), p = e.location;
  const d = Math.hypot(p.x - m.x, p.z - m.z) || 1;
  const longe = raioDe(A.forma) + 3;
  const q = { x: m.x + ((p.x - m.x) / d || 1) * longe, y: p.y, z: m.z + ((p.z - m.z) / d) * longe };
  if (!e.tryTeleport(q, { checkForBlocks: true })) log("névoa: sem lugar fora para", e.typeId, e.nameTag, A.v.siteId);
}

function varre(A: Arena) {
  const f = A.forma, m = meioDe(f);
  const alcance = Math.hypot(raioDe(f), Math.max(f.y1 - f.chao, f.chao - f.y0)) + 1;
  for (const e of world.getDimension("overworld").getEntities({ location: m, maxDistance: alcance })) {
    try {
      if (e.typeId === "minecraft:player" || e.id === A.v.chefe.id || !contem(f, e.location) || !isEnemy(e)) continue;
      if (e.hasTag("fendas_boss_add") || e.hasTag("fendas_irma") || e.hasTag("fendas_familiar") || e.hasTag("fendas_acad_guard") || e.typeId === "fendas:selo_ritual" || e.typeId.startsWith("fendas:npc")) continue;
      if (e.getComponent("minecraft:is_tamed") || (e.getComponent("minecraft:tameable") as { isTamed?: boolean } | undefined)?.isTamed) continue;
      if (e.nameTag && !e.hasTag("fendas_nomeado") && !nomeDoJogo(e)) continue;
      // Nomeados têm história e outros chefes têm luta própria: vão para fora, não somem
      if (e.hasTag("fendas_nomeado") || e.getTags().some((t) => t.startsWith("bossof_")) || e.matches({ families: ["fendas_boss"] })) {
        expulsa(A, e);
        continue;
      }
      const onde = e.location;
      fx(e.dimension, "fendas:smoke", { ...onde, y: onde.y + 1 }, { color: [0.78, 0.81, 0.86, 0.75], count: 18, radius: 0.8, size: 0.8, speed: 0.6 });
      e.remove();
    } catch (x) {
      log("névoa: não removi um intruso", e.typeId, String(x));
    }
  }
}

// ------------------------------------------------------------------ cortina
interface Faixa {
  chave: string;
  pos: Vector3;
  normal: Vector3;
  tam: number;
  d: number;
}
/** pedaços de ~3 blocos da borda perto de `p`, os mais próximos primeiro */
function bordaPerto(f: Forma, p: Vector3): Faixa[] {
  const out: Faixa[] = [];
  const poe = (chave: string, x: number, z: number, nx: number, nz: number, largura: number) => {
    const d = Math.hypot(p.x - x, p.z - z);
    if (d < 7) out.push({ chave, pos: { x, y: f.chao, z }, normal: { x: nx, y: 0, z: nz }, tam: largura / 3, d });
  };
  if (p.y < f.y0 - 4 || p.y > f.y1 + 4) return out;
  if (f.t === "circulo") {
    const n = Math.max(8, Math.round((2 * Math.PI * f.r) / 3));
    for (let i = 0; i < n; i++) {
      const a = ((i + 0.5) / n) * 2 * Math.PI;
      poe(`c${i}`, f.x + f.r * Math.cos(a), f.z + f.r * Math.sin(a), Math.cos(a), Math.sin(a), (2 * Math.PI * f.r) / n);
    }
  } else {
    const nx = Math.ceil((f.x1 - f.x0) / 3), nz = Math.ceil((f.z1 - f.z0) / 3), lx = (f.x1 - f.x0) / nx, lz = (f.z1 - f.z0) / nz;
    for (let i = 0; i < nx; i++) for (const [k, z] of [["n", f.z0], ["s", f.z1]] as const) poe(k + i, f.x0 + (i + 0.5) * lx, z, 0, 1, lx);
    for (let i = 0; i < nz; i++) for (const [k, x] of [["o", f.x0], ["l", f.x1]] as const) poe(k + i, x, f.z0 + (i + 0.5) * lz, 1, 0, lz);
  }
  return out.sort((a, b) => a.d - b.d);
}

function cortina(A: Arena, todos: Player[]) {
  const t = now();
  const quer = new Map<string, Faixa>();
  const portas = passagens(A.v);
  if (portas.length) {
    portas.forEach((porta, i) => {
      const pos = { x: (porta.min.x + porta.max.x + 1) / 2, y: porta.min.y, z: (porta.min.z + porta.max.z + 1) / 2 };
      const chave = i ? `porta${i}` : "porta";
      if (todos.some((p) => isOverworld(p.dimension) && Math.hypot(p.location.x - pos.x, p.location.z - pos.z) < 40))
        quer.set(chave, { chave, pos, normal: porta.eixo === "x" ? { x: 0, y: 0, z: 1 } : { x: 1, y: 0, z: 0 }, tam: 1, d: 0 });
    });
  } else {
    const perto: Faixa[] = [];
    for (const p of todos) if (isOverworld(p.dimension)) perto.push(...bordaPerto(A.forma, p.location).slice(0, 3));
    for (const f of perto.sort((a, b) => a.d - b.d)) if (quer.size < REGRAS.cortinas) quer.set(f.chave, f);
  }
  for (const [chave, c] of A.cortinas) {
    if (quer.has(chave) && t < c.ate) continue;
    // longe de todos: some já; vencida: a entidade some sozinha, 2 ticks depois de a nova nascer
    if (!quer.has(chave) && c.e?.isValid) c.e.remove();
    A.cortinas.delete(chave);
  }
  const dim = world.getDimension("overworld");
  for (const [chave, f] of quer) {
    if (A.cortinas.has(chave) || A.cortinas.size >= REGRAS.cortinas) continue;
    A.cortinas.set(chave, { e: vfx(dim, "nev_cortina", f.pos, f.normal, { tam: f.tam }), ate: t + VFX_DURA.nev_cortina });
    fx(dim, "fendas:smoke", { ...f.pos, y: f.pos.y + 0.8 }, { color: [0.8, 0.83, 0.88, 0.4], count: 4, radius: 1.3, size: 0.7, speed: 0.2 });
  }
}

const avisados = new Set<string>();
function passeia(A: Arena, todos: Player[]) {
  const dentro = todos.filter((p) => p.getGameMode() === GameMode.Creative && isOverworld(p.dimension) && contem(A.forma, p.location, -REGRAS.margem));
  if (!dentro.length) return;
  cortina(A, todos);
  for (const p of dentro) {
    if (avisados.has(p.id)) continue;
    avisados.add(p.id);
    msg(p, "§7Você está no criativo: a névoa aparece, mas não tranca. Para a luta valer, use §f/gamemode survival§7.");
  }
}

// ------------------------------------------------------------------ passo
function passo(A: Arena, todos: Player[]) {
  const t = now();
  const chefe = A.v.chefe;
  if (!chefe.isValid || !living(chefe)) return void abreNevoa(A.v.siteId, "chefe sumiu");
  const f = A.forma, m = meioDe(f), limite = raioDe(f) + REGRAS.solta;
  const vivos = todos.filter((p) => living(p) && mortal(p));
  const chefeDentro = contem(f, chefe.location, 1.5);
  for (const id of A.dentro) if (!vivos.some((p) => p.id === id)) A.dentro.delete(id);
  for (const p of vivos) {
    const aqui = isOverworld(p.dimension);
    if (A.dentro.has(p.id)) {
      if (!aqui || Math.hypot(p.location.x - m.x, p.location.z - m.z) > limite) {
        A.dentro.delete(p.id);
        log("névoa: liberado (levado para longe)", p.name, A.v.siteId);
      } else if (!contem(f, p.location, 0.25)) devolve(A, p);
      else if (p.isOnGround && contem(f, p.location, -1)) A.seguro.set(p.id, { ...p.location });
    } else if (A.livres.has(p.id)) {
      if (!aqui || !contem(f, p.location, 0.25)) A.livres.delete(p.id);
    } else if (A.fechada && aqui && contem(f, p.location, -0.25)) {
      A.dentro.add(p.id);
      sound(p.dimension, "respawn_anchor.charge", p.location, 0.7, 0.55);
    }
  }

  if (chefeDentro) A.chefeForaDesde = undefined;
  else A.chefeForaDesde ??= t;

  if (!A.fechada) {
    // só gente em criativo: a cortina aparece para ser vista, mas não tranca
    if (!vivos.length && chefeDentro) passeia(A, todos);
    const inicia = vivos.some((p) => isOverworld(p.dimension) && !A.livres.has(p.id) && contem(f, p.location, -REGRAS.margem));
    if (!inicia || !chefeDentro || A.esperaDano) return void (A.vaoDesde = undefined);
    if (vivos.some((p) => isOverworld(p.dimension) && noVao(A, p)) && t - (A.vaoDesde ??= t) < REGRAS.esperaNoVao) return;
    fecha(A, vivos.filter((p) => isOverworld(p.dimension)));
    return;
  }

  // válvulas: ninguém fica preso sem luta
  const gente = A.dentro.size + vivos.filter((p) => A.livres.has(p.id) && isOverworld(p.dimension) && contem(f, p.location)).length;
  if (gente) A.vaziaDesde = undefined;
  else if (t - (A.vaziaDesde ??= t) >= REGRAS.vazia) return abre(A, "ninguém vivo dentro");
  if (A.chefeForaDesde !== undefined && t - A.chefeForaDesde >= REGRAS.chefeFora) {
    A.esperaDano = true;
    return abre(A, "chefe preso fora da arena");
  }
  if (t - A.ultimoDano >= REGRAS.parado) {
    A.esperaDano = true;
    return abre(A, "luta parada");
  }
  if (t >= A.varreEm) {
    A.varreEm = t + 10;
    varre(A);
  }
  cortina(A, todos);
}

world.afterEvents.entityHurt.subscribe((ev) => {
  if (!arenas.size) return;
  const ferido = ev.hurtEntity, autor = ev.damageSource.damagingEntity;
  if (!autor) return;
  for (const A of arenas.values()) {
    try {
      const daLuta = (e: Entity) => e.id === A.v.chefe.id || (e.isValid && (e.hasTag("fendas_boss_add") || e.hasTag("fendas_irma")) && contem(A.forma, e.location, 4));
      const jogadorDaqui = (e: Entity) => e.typeId === "minecraft:player" && (A.dentro.has(e.id) || contem(A.forma, e.location, 1));
      // o ataque nativo dos ajudantes dá zero: encostar em alguém não é luta, e manteria a névoa fechada à toa
      if ((daLuta(ferido) && jogadorDaqui(autor)) || (ev.damage > 0 && daLuta(autor) && jogadorDaqui(ferido))) {
        if (A.esperaDano) log("névoa: a luta voltou", autor.typeId, ev.damageSource.cause, ev.damage.toFixed(2), "em", ferido.typeId);
        A.ultimoDano = now();
        A.esperaDano = false;
      }
    } catch (e) {
      log("névoa: dano não contado", String(e));
    }
  }
});

// morto ou fora do servidor sai da lista na hora, para o renascimento nunca ser puxado de volta
function solta(id: string) {
  for (const A of arenas.values()) {
    A.dentro.delete(id);
    A.livres.delete(id);
    A.seguro.delete(id);
  }
}
world.afterEvents.entityDie.subscribe((ev) => {
  if (ev.deadEntity?.typeId === "minecraft:player") solta(ev.deadEntity.id);
});
world.afterEvents.playerLeave.subscribe((ev) => {
  solta(ev.playerId);
  protegido.delete(ev.playerId);
});
/** quem volta ao servidor já dentro de uma arena não fica preso nem barrado */
function voltou(p: Player) {
  for (const A of arenas.values()) {
    if (!isOverworld(p.dimension) || !contem(A.forma, p.location, 0.5)) continue;
    A.dentro.delete(p.id);
    A.livres.add(p.id);
  }
}
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (ev.initialSpawn) voltou(ev.player);
  else solta(ev.player.id);
});

system.runInterval(() => {
  if (!arenas.size) return;
  const todos = world.getAllPlayers();
  for (const A of [...arenas.values()]) {
    try {
      passo(A, todos);
    } catch (e) {
      // erro na contenção não pode trancar ninguém
      log("névoa: falhou, abrindo", A.v.siteId, String(e));
      A.esperaDano = true;
      abre(A, "erro");
    }
  }
}, 2);

export const nevoaTeste = { arenas, voltou };
