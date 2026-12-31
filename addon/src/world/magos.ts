// ======================= MAGOS HOSTIS DO MUNDO (0.15.41) =======================
// O Mago da Brasa e o Mago da Geada, soltos e raros. Seguem as regras do jogador: conjuram com gesto à vista, golpe que
// tira vida desfaz a conjuração, e a barreira engole o golpe inteiro enquanto está de pé. Nenhum golpe mexe em bloco: chão
// aceso, lanças e muro são só partículas e contas, guardadas em memória, que somem com o mago, com a área e no reinício.
// Guardado na entidade (vale depois de reiniciar): barreira, quando ela volta e quanto os jogadores já fizeram nele.
// Testes: fendas:simmagosluta. O encontro pacífico (Andarilho) está em quests/andarilho.ts.
import { ajustaGrupo } from "../boss/coop";
import { Dimension, Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { CONQUISTA } from "../build/fontes";
import { getMarks, hurtHooks } from "../combat/combat";
import { cancelaTiros, launch } from "../combat/projectiles";
import { getData, worldGet, worldSet } from "../core/data";
import { COL, RGBA, dealDamage, distXZ, fx, isOverworld, living, log, msg, now, playersNear, rand, sound, vidaNoGolpe } from "../core/util";
import { golpe } from "../combat/guarda_dados";
import { apaga, vfx } from "../core/vfx";
import { avisoNoChao, bola, clarao, estouro } from "../magia/feiticos";
import { MANTO, freios } from "../magia/freios";
import { juntaSinal } from "../magia/sinais";
import { conquista, temConquista } from "../quests/concede";
import { couracaDe } from "../realm/faixas";
import { rewardItems, spawnMob } from "../realm/mobs";
import { nearAnyVillage, nearWorldSpawn, pickSpawnSpot } from "./enemies";
import { lutaPerto } from "../boss/nevoa";
import { TAG_GUARDA } from "./guardioes";
import { structureSites } from "./placement";
import { allVillages } from "./villages";

export type Mago = "mago_brasa" | "mago_geada";
export const MAGOS: Mago[] = ["mago_brasa", "mago_geada"];
/** fendas:estado, o mesmo contrato do modelo */
export const EST = { idle: 0, anda: 1, conjura: 2, solta: 3, area: 4, passo: 5, quebra: 6, morre: 7 } as const;
export const TAG_NATURAL = "fendas_mago_natural";

export type Golpe = "leque" | "bola" | "chao" | "lancas" | "sopro" | "muro" | "estouro";
interface Def {
  /** conjuração antes do gesto final; 0 = golpe de cajado no chão (clipe "area") */
  conjura: number;
  min: number;
  max: number;
  recarga: number;
}
/** tempos em passos do jogo (20 por segundo) */
export const GOLPES: Record<Golpe, Def> = {
  leque: { conjura: 24, min: 0, max: 16, recarga: 60 },
  bola: { conjura: 32, min: 5, max: 20, recarga: 140 },
  chao: { conjura: 0, min: 0, max: 16, recarga: 160 },
  lancas: { conjura: 20, min: 0, max: 18, recarga: 120 },
  sopro: { conjura: 24, min: 0, max: 6.5, recarga: 140 },
  muro: { conjura: 0, min: 6, max: 18, recarga: 280 },
  estouro: { conjura: 0, min: 0, max: 4, recarga: 160 },
};
export const DO_MAGO: Record<Mago, Golpe[]> = { mago_brasa: ["leque", "bola", "chao"], mago_geada: ["lancas", "sopro", "muro", "estouro"] };
/** dano antes da faixa de elite, da dificuldade e da armadura */
export const DANO = { leque: 6, bola: 8.5, chao: 9, investida: 9, lancas: 5, sopro: 2, muro: 3, estouro: 8 };
const COR: Record<Mago, RGBA> = { mago_brasa: COL.fogo, mago_geada: COL.gelo };
const AGGRO = 22;
const BARREIRA = 0.12; // fração da vida: cai com uns seis golpes de ferro
/** ponta do cajado nos clipes do modelo: blocos à frente e altura ("solta" aos 0,2 s; "area" aos 0,8 s) */
const PONTA_SOLTA: [number, number] = [1.9, 1.3];
const PONTA_AREA: Record<Mago, [number, number]> = { mago_brasa: [0.9, 2.1], mago_geada: [1.0, 2.2] };
const QUEDA = 24; // o clipe "morre" dura 1,2 s
const BARREIRA_VOLTA_MS = 16_000;
const TONTO = 60;
const PASSO_RECARGA = 280;
const PARTE_PARA_PREMIO = 0.4;

type Fase = "livre" | "conjura" | "solta" | "area" | "sopro" | "passo" | "quebra" | "aviso" | "investida" | "recupera";
export interface Estado {
  fase: Fase;
  ate: number;
  golpe?: Golpe;
  feito: boolean;
  alvo?: string;
  dir: Vector3;
  prox: number;
  passoEm: number;
  recargas: Partial<Record<Golpe, number>>;
  sinal?: Entity;
  atingidos: Set<string>;
}
const estados = new Map<string, Estado>();
const barreiras = new Map<string, number>();
/** barreira zerada neste instante, com a quebra ainda por registrar: sem isto o passo do mago a enchia de novo */
const quebrando = new Set<string>();
const partes = new Map<string, number>();
/** caindo (clipe "morre"): não anda, não golpeia, não leva mais golpe */
const morrendo = new Set<string>();

/** golpe que já saiu e ainda está no mundo (só em memória) */
export interface Perigo {
  dono: string;
  tipo: "chao" | "fila" | "lanca" | "muro" | "sopro";
  dim: string;
  pos: Vector3;
  dir: Vector3;
  nasce: number;
  quando: number;
  restam: number;
  alvo?: string;
  /** quem este golpe já feriu (um por conjuração, mesmo com várias marcas) */
  ja?: Set<string>;
  vezes: Map<string, number>;
  ultimo: Map<string, number>;
}
let perigos: Perigo[] = [];

const tipoDe = (e: Entity): Mago | undefined => {
  try {
    return MAGOS.find((m) => e.typeId === `fendas:${m}`);
  } catch {
    return undefined;
  }
};
const vidaMax = (e: Entity) => e.getComponent("minecraft:health")?.effectiveMax ?? 40;
const num = (e: Entity, k: string, def: number) => {
  const v = e.getDynamicProperty(k);
  return typeof v === "number" ? v : def;
};
export const barreiraCheia = (e: Entity) => vidaMax(e) * BARREIRA;
export function barreiraDe(e: Entity): number {
  let v = barreiras.get(e.id);
  if (v === undefined) barreiras.set(e.id, (v = num(e, "fendas:barreira", barreiraCheia(e))));
  return v;
}
function poeBarreira(e: Entity, v: number) {
  barreiras.set(e.id, v);
  system.run(() => {
    if (e.isValid) e.setDynamicProperty("fendas:barreira", v);
  });
}
const parteDe = (e: Entity) => partes.get(e.id) ?? num(e, "fendas:parte", 0);
function somaParte(e: Entity, v: number) {
  const total = parteDe(e) + v;
  partes.set(e.id, total);
  system.run(() => {
    if (e.isValid) e.setDynamicProperty("fendas:parte", total);
  });
}

function poe(e: Entity, v: number) {
  try {
    if (e.getProperty("fendas:estado") !== v) e.setProperty("fendas:estado", v);
  } catch {}
}

export function estadoDe(e: Entity): Estado {
  let s = estados.get(e.id);
  if (s) return s;
  // primeira vez que se vê este mago (nasceu agora, a área voltou ou o mundo reiniciou): nada fica pela metade
  s = { fase: "livre", ate: 0, feito: true, dir: { x: 0, y: 0, z: 1 }, prox: now() + 30, passoEm: 0, recargas: {}, atingidos: new Set() };
  estados.set(e.id, s);
  poe(e, EST.idle);
  if (couracaDe(e) === 0) e.setDynamicProperty("fendas:couraca", 4);
  return s;
}

// ---------------- chão, linha de visão e passos ----------------
const VAO = /light_block|fendas:luz_|short_grass|tall_grass|fern|flower|snow_layer|deadbush|leaf_litter|poppy|dandelion/;
function livre(dim: Dimension, x: number, y: number, z: number): boolean | undefined {
  try {
    const b = dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });
    if (!b) return undefined;
    return b.isAir || (!b.isLiquid && VAO.test(b.typeId));
  } catch {
    return undefined;
  }
}
function firme(dim: Dimension, x: number, y: number, z: number): boolean {
  try {
    const b = dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });
    return !!b && !b.isAir && !b.isLiquid && !VAO.test(b.typeId);
  } catch {
    return false;
  }
}
function visivel(dim: Dimension, a: Vector3, b: Vector3): boolean {
  const de = { x: a.x, y: a.y + 1.6, z: a.z };
  const d = { x: b.x - a.x, y: b.y - a.y - 0.4, z: b.z - a.z };
  const n = Math.ceil(Math.hypot(d.x, d.y, d.z) / 0.5);
  for (let i = 1; i < n; i++) if (livre(dim, de.x + (d.x * i) / n, de.y + (d.y * i) / n, de.z + (d.z * i) / n) === false) return false;
  return true;
}
const guinada = (d: Vector3) => (Math.atan2(-d.x, d.z) * 180) / Math.PI;
const rumoPara = (de: Vector3, ate: Vector3): Vector3 => {
  const dx = ate.x - de.x,
    dz = ate.z - de.z;
  const l = Math.hypot(dx, dz) || 1;
  return { x: dx / l, y: 0, z: dz / l };
};
function vira(e: Entity, dir: Vector3) {
  try {
    e.setRotation({ x: 0, y: guinada(dir) });
  } catch {}
}
/** um passo no chão (sobe ou desce um bloco); false = parede, buraco, água ou área não carregada */
function anda(e: Entity, dir: Vector3, quanto: number, olhar: Vector3): boolean {
  if (freios.preso?.(e)) return false;
  if (freios.pesado?.(e)) quanto *= 0.4;
  const l = e.location;
  const x = l.x + dir.x * quanto,
    z = l.z + dir.z * quanto;
  const base = Math.floor(l.y + 0.01);
  for (const y of [base, base + 1, base - 1]) {
    if (!livre(e.dimension, x, y, z) || !livre(e.dimension, x, y + 1, z) || !firme(e.dimension, x, y - 1, z)) continue;
    return e.tryTeleport({ x, y, z }, { rotation: { x: 0, y: guinada(olhar) } });
  }
  return false;
}

// ---------------- alvo ----------------
function jogadorPerto(e: Entity, r: number): Player | undefined {
  return playersNear(e.dimension, e.location, r)
    .filter((p) => living(p as unknown as Entity) && !p.hasTag("fendas_sumido") && !p.hasTag(MANTO) && !freios.naoVe?.(p, e))
    .sort((a, b) => distXZ(a.location, e.location) - distXZ(b.location, e.location))[0];
}
function rival(e: Entity, r: number): Entity | undefined {
  const outro = tipoDe(e) === "mago_brasa" ? "fendas:mago_geada" : "fendas:mago_brasa";
  return e.dimension.getEntities({ type: outro, location: e.location, maxDistance: r }).find((x) => living(x) && !morrendo.has(x.id));
}
/** quem está em cima dele vem primeiro; senão o mago rival; senão o jogador à vista */
const alvoDe = (e: Entity): Entity | undefined => (jogadorPerto(e, 10) as Entity | undefined) ?? rival(e, 20) ?? (jogadorPerto(e, AGGRO) as Entity | undefined);
/** quem os golpes deste mago acertam: jogadores e o rival */
function vitimas(dim: Dimension, c: Vector3, r: number, dono: Entity): Entity[] {
  const out: Entity[] = playersNear(dim, c, r).filter((p) => living(p as unknown as Entity)) as unknown as Entity[];
  const q = rival(dono, 32);
  if (q && distXZ(q.location, c) <= r) out.push(q);
  return out.filter((v) => Math.abs(v.location.y - c.y) <= 3);
}

// ---------------- avisos ----------------
const po = (dim: Dimension, pos: Vector3, cor: RGBA, count: number, raio = 0.4, size = 0.12) => fx(dim, "fendas:embers", pos, { color: cor, count, radius: raio, size });
function aro(dim: Dimension, c: Vector3, r: number, cor: RGBA, n = 10) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    fx(dim, "fendas:mote", { x: c.x + Math.cos(a) * r, y: c.y + 0.15, z: c.z + Math.sin(a) * r }, { color: cor, count: 1, speed: 0.2, size: 0.11 });
  }
}
/** aro no chão com o raio real, que sai sozinho quando o golpe cai */
function marca(dim: Dimension, pos: Vector3, el: "fogo" | "gelo", raio: number, ticks: number) {
  const a = avisoNoChao(dim, pos, el, raio);
  system.runTimeout(() => apaga(a), ticks);
}
const EL: Record<Mago, "fogo" | "gelo"> = { mago_brasa: "fogo", mago_geada: "gelo" };
function apagaSinal(s: Estado) {
  try {
    s.sinal?.remove();
  } catch {}
  s.sinal = undefined;
}
function ponta(e: Entity, d: Vector3, [frente, alto]: [number, number]): Vector3 {
  return { x: e.location.x + d.x * frente, y: e.location.y + alto, z: e.location.z + d.z * frente };
}
const mao = (e: Entity, d: Vector3) => ponta(e, d, [0.6, 1.9]);

const aviso = (p: Player, texto: string) => {
  try {
    p.onScreenDisplay.setActionBar(texto);
  } catch {}
};

// ---------------- conjurar, interromper, quebrar ----------------
export function conjura(e: Entity, golpe: Golpe, alvo: Entity): void {
  const s = estadoDe(e);
  const d = GOLPES[golpe];
  const tipo = tipoDe(e)!;
  s.golpe = golpe;
  s.feito = false;
  s.alvo = alvo.id;
  s.dir = rumoPara(e.location, alvo.location);
  s.atingidos = new Set();
  s.fase = d.conjura ? "conjura" : "area";
  s.ate = now() + (d.conjura || 24);
  s.recargas[golpe] = now() + d.recarga * (e.hasTag(TAG_GUARDA) ? 0.6 : 1);
  vira(e, s.dir);
  apagaSinal(s);
  s.sinal = juntaSinal(e.dimension, d.conjura ? mao(e, s.dir) : ponta(e, s.dir, PONTA_AREA[tipo]), s.dir, tipo === "mago_brasa" ? "fogo" : "gelo");
  poe(e, d.conjura ? EST.conjura : EST.area);
  sound(e.dimension, tipo === "mago_brasa" ? "mob.blaze.breathe" : "mob.evocation_illager.prepare_attack", e.location, 1, golpe === "bola" || golpe === "muro" ? 0.7 : 1.2);
  if (golpe === "estouro") marca(e.dimension, e.location, "gelo", 4.5, 18);
}
/** a conjuração se desfaz: golpe que tirou vida, barreira quebrada, postura, silêncio */
function desfaz(e: Entity, s: Estado, pausa = 40) {
  apagaSinal(s);
  perigos = perigos.filter((q) => q.dono !== e.id || q.tipo !== "sopro");
  s.fase = "livre";
  s.golpe = undefined;
  s.feito = true;
  s.prox = now() + pausa;
  poe(e, EST.idle);
}
const conjurando = (s: Estado) => s.fase === "conjura" || s.fase === "sopro" || ((s.fase === "solta" || s.fase === "area") && !s.feito);
function quebra(e: Entity) {
  if (!living(e)) return;
  const s = estadoDe(e);
  desfaz(e, s);
  s.fase = "quebra";
  s.ate = now() + TONTO;
  e.setDynamicProperty("fendas:couraca", 0);
  e.setDynamicProperty("fendas:barreira_volta", Date.now() + BARREIRA_VOLTA_MS);
  poe(e, EST.quebra);
  for (const p of playersNear(e.dimension, e.location, 24)) aviso(p, "§eA barreira quebrou! Agora!");
  const c = { ...e.location, y: e.location.y + 1.2 };
  fx(e.dimension, "fendas:shards", c, { color: COR[tipoDe(e)!], count: 22, speed: 5, size: 0.14 });
  sound(e.dimension, "random.glass", c, 1, 0.7);
}

function passoCurto(e: Entity, s: Estado, de: Vector3): boolean {
  if (now() < s.passoEm || freios.preso?.(e)) return false;
  const tras = rumoPara(de, e.location);
  // de costas para a parede, escapa de lado
  for (const giro of [0, 0.9, -0.9, 1.8, -1.8]) {
    const d = { x: tras.x * Math.cos(giro) - tras.z * Math.sin(giro), y: 0, z: tras.x * Math.sin(giro) + tras.z * Math.cos(giro) };
    const l = e.location;
    if (!livre(e.dimension, l.x + d.x * 2, l.y, l.z + d.z * 2)) continue;
    s.dir = d;
    s.fase = "passo";
    s.ate = now() + 10;
    s.passoEm = now() + PASSO_RECARGA;
    poe(e, EST.passo);
    po(e.dimension, e.location, COR[tipoDe(e)!], 12, 0.7);
    sound(e.dimension, "mob.endermen.portal", e.location, 0.7, 1.5);
    return true;
  }
  return false;
}

// ---------------- os golpes ----------------
function fere(v: Entity, dano: number, e: Entity, qual: string): boolean {
  return golpe("mago:" + qual, () => dealDamage(v, dano, e, "projectile"));
}
function tiro(e: Entity, alvo: Entity | undefined, dir: Vector3, dano: number, vel: number, raio: number, explode: number, s: Estado) {
  const perto = alvo ? distXZ(alvo.location, e.location) - 0.9 : PONTA_SOLTA[0];
  let origem = ponta(e, dir, [Math.max(0.3, Math.min(PONTA_SOLTA[0], perto)), PONTA_SOLTA[1]]);
  if (livre(e.dimension, origem.x, origem.y, origem.z) === false) origem = ponta(e, dir, [0.3, PONTA_SOLTA[1]]);
  const dy = alvo ? alvo.location.y + 0.9 - origem.y : 0;
  const d = alvo ? Math.max(1, distXZ(alvo.location, origem)) : 8;
  const atingidos = s.atingidos;
  const cor = COR[tipoDe(e)!];
  const dim = e.dimension;
  const el = EL[tipoDe(e)!];
  const v = { x: dir.x * vel, y: (dy / d) * vel, z: dir.z * vel };
  const leva = bola(dim, el, origem, v, explode ? 1.8 : 1);
  launch({
    dim,
    pos: origem,
    vel: v,
    owner: e,
    ttl: 50,
    radius: raio,
    particle: "",
    trail: (pos) => {
      leva(pos);
      fx(dim, explode ? "fendas:flame" : "fendas:mote", pos, { color: cor, count: explode ? 3 : 1, speed: 0.2, size: explode ? 0.3 : 0.14 });
    },
    hits: "jogadores",
    tambem: alvo && alvo.typeId !== "minecraft:player" ? alvo.id : undefined,
    onHit: (pos, t) => {
      if (!living(e)) return;
      let quem = t ? [t] : [];
      estouro(dim, pos, el, explode ? explode / 0.9 : 0.8);
      if (explode) {
        vfx(dim, "gd_erupcao", { x: pos.x, y: pos.y - 0.9, z: pos.z }, dir, { tam: 1.2 });
        fx(dim, "fendas:burst", pos, { color: cor, count: 30, speed: 5, size: 0.16 });
        sound(dim, "random.explode", pos, 0.6, 1.4);
        quem = vitimas(dim, { x: pos.x, y: pos.y - 0.9, z: pos.z }, explode, e);
      }
      for (const v of quem) if (!atingidos.has(v.id) && fere(v, dano, e, explode ? "bola" : "leque")) atingidos.add(v.id);
    },
  });
}
const gira = (d: Vector3, rad: number): Vector3 => ({ x: d.x * Math.cos(rad) - d.z * Math.sin(rad), y: 0, z: d.x * Math.sin(rad) + d.z * Math.cos(rad) });
function perigo(e: Entity, tipo: Perigo["tipo"], pos: Vector3, mais: Partial<Perigo> = {}) {
  perigos.push({ dono: e.id, tipo, dim: e.dimension.id, pos: { ...pos }, dir: { x: 0, y: 0, z: 1 }, nasce: now(), quando: now(), restam: 0, vezes: new Map(), ultimo: new Map(), ...mais });
}
function solta(e: Entity, s: Estado) {
  const alvo = s.alvo ? world.getEntity(s.alvo) : undefined;
  const t = alvo && living(alvo) && alvo.dimension.id === e.dimension.id ? alvo : undefined;
  const g = s.golpe!;
  apagaSinal(s);
  const tipo = tipoDe(e)!;
  if (GOLPES[g].conjura) clarao(e.dimension, ponta(e, s.dir, PONTA_SOLTA), EL[tipo], 1.2);
  else {
    clarao(e.dimension, ponta(e, s.dir, PONTA_AREA[tipo]), EL[tipo], 1.6);
    // o clarão na ponta do cajado e a base dele batendo no chão
    const alto = ponta(e, s.dir, PONTA_AREA[tipo]);
    fx(e.dimension, "fendas:burst", alto, { color: COR[tipo], count: 14, speed: 3, size: 0.14 });
    aro(e.dimension, { ...alto, y: e.location.y }, 0.6, COR[tipo], 12);
    sound(e.dimension, "random.anvil_land", e.location, 0.5, 0.6);
  }
  if (g === "leque") {
    for (const i of [-2, -1, 0, 1, 2]) tiro(e, t, gira(s.dir, i * 0.28), DANO.leque, 0.7, 0.4, 0, s);
    sound(e.dimension, "mob.ghast.fireball", e.location, 1, 1.2);
  } else if (g === "bola") {
    tiro(e, t, s.dir, DANO.bola, 0.55, 0.8, 2.2, s);
    sound(e.dimension, "mob.ghast.fireball", e.location, 1, 0.7);
  } else if (g === "chao") {
    const marcas = [t, ...vitimas(e.dimension, e.location, 18, e).filter((v) => v.id !== t?.id)].filter((v): v is Entity => !!v).slice(0, 3);
    for (const v of marcas) {
      perigo(e, "chao", v.location, { quando: now() + 24, ja: s.atingidos });
      marca(e.dimension, v.location, "fogo", 2, 24);
    }
    sound(e.dimension, "fire.ignite", e.location, 1, 0.7);
  } else if (g === "lancas") {
    if (t) perigo(e, "fila", t.location, { alvo: t.id, restam: 4 });
  } else if (g === "sopro") {
    s.fase = "sopro";
    s.ate = now() + 30;
    perigo(e, "sopro", e.location, { dir: { ...s.dir }, quando: now() + 30 });
    for (const i of [0, 8, 16, 22]) {
      const boca = ponta(e, s.dir, PONTA_SOLTA);
      const dir = { ...s.dir };
      system.runTimeout(() => void (living(e) && estadoDe(e).fase === "sopro" && vfx(e.dimension, "jato_gelo", boca, dir, { tam: 0.9 })), i);
    }
    sound(e.dimension, "mob.enderdragon.flap", e.location, 1, 0.6);
  } else if (g === "muro") {
    const d = t ? distXZ(t.location, e.location) : 8;
    const recuo = Math.min(3.5, d / 2);
    perigo(e, "muro", { x: e.location.x + s.dir.x * recuo, y: e.location.y, z: e.location.z + s.dir.z * recuo }, { dir: { ...s.dir }, quando: now() + 120 });
    sound(e.dimension, "block.amethyst_block.place", e.location, 1, 0.5);
  } else if (g === "estouro") {
    for (const v of vitimas(e.dimension, e.location, 4.5, e))
      if (fere(v, DANO.estouro, e, "estouro")) v.addEffect("slowness", 60, { amplifier: 1, showParticles: false });
    vfx(e.dimension, "onda_gelo", e.location, s.dir, { tam: 4.5 / 4 });
    estouro(e.dimension, { ...e.location, y: e.location.y + 1 }, "gelo", 1.6);
    sound(e.dimension, "random.glass", e.location, 1, 0.5);
  }
}

/** lado do muro: distância no plano até o trecho (meia largura 2,5) */
function noMuro(q: Perigo, l: Vector3): number {
  const lado = { x: -q.dir.z, z: q.dir.x };
  const rx = l.x - q.pos.x,
    rz = l.z - q.pos.z;
  const t = Math.max(-2.5, Math.min(2.5, rx * lado.x + rz * lado.z));
  return Math.hypot(rx - lado.x * t, rz - lado.z * t);
}
/** o muro está entre os dois? (cobertura do mago contra o que vem de longe) */
function atrasDoMuro(e: Entity, de: Vector3): boolean {
  return perigos.some((q) => {
    if (q.tipo !== "muro" || q.dim !== e.dimension.id) return false;
    const lado = (l: Vector3) => (l.x - q.pos.x) * q.dir.x + (l.z - q.pos.z) * q.dir.z;
    const a = lado(e.location),
      b = lado(de);
    if (a * b >= 0) return false;
    const f = a / (a - b);
    const cruza = { x: e.location.x + (de.x - e.location.x) * f, y: 0, z: e.location.z + (de.z - e.location.z) * f };
    return noMuro(q, cruza) < 0.3;
  });
}

function anda1Perigo(q: Perigo, e: Entity): boolean {
  const t = now();
  const dim = e.dimension;
  if (q.tipo === "fila") {
    if (t < q.quando) return true;
    const v = q.alvo ? world.getEntity(q.alvo) : undefined;
    if (v && living(v) && v.dimension.id === q.dim) {
      perigo(e, "lanca", v.location, { quando: t + 18 });
      marca(dim, v.location, "gelo", 1.3, 18);
      const alto = { ...v.location };
      system.runTimeout(() => vfx(dim, "gd_cai_gelo", alto, q.dir, {}), 4);
      sound(dim, "block.amethyst_block.chime", v.location, 1, 1.6);
    }
    q.quando = t + 12;
    return --q.restam > 0;
  }
  if (q.tipo === "lanca") {
    if (t < q.quando) {
      return true;
    }
    // teto em cima: a lança se quebra lá (dá para se abrigar)
    let teto = false;
    for (let dy = 2; dy <= 5 && !teto; dy++) teto = livre(dim, q.pos.x, q.pos.y + dy, q.pos.z) === false;
    fx(dim, "fendas:shards", { ...q.pos, y: q.pos.y + (teto ? 3 : 0.3) }, { color: COL.gelo, count: 14, speed: 4, size: 0.14 });
    sound(dim, "random.glass", q.pos, 0.8, 1.3);
    estouro(dim, { ...q.pos, y: q.pos.y + (teto ? 3 : 0.5) }, "gelo", 1);
    if (!teto) vfx(dim, "cristal", q.pos, q.dir, { tam: 0.8 });
    if (!teto) for (const v of vitimas(dim, q.pos, 1.3, e)) fere(v, DANO.lancas, e, "lancas");
    return false;
  }
  if (q.tipo === "chao") {
    if (t < q.quando) {
      po(dim, { ...q.pos, y: q.pos.y + 0.1 }, COL.fogo, 3 + Math.round((1 - (q.quando - t) / 24) * 8), 1.6, 0.1);
      return true;
    }
    vfx(dim, "gd_erupcao", q.pos, q.dir, { tam: 1.4 });
    estouro(dim, { ...q.pos, y: q.pos.y + 0.6 }, "fogo", 1.4);
    fx(dim, "fendas:flame", { ...q.pos, y: q.pos.y + 0.6 }, { color: COL.fogo, count: 10, radius: 1.6, size: 0.3, speed: 2.5 });
    sound(dim, "mob.ghast.fireball", q.pos, 0.8, 0.9);
    for (const v of vitimas(dim, q.pos, 2, e)) if (!q.ja!.has(v.id) && fere(v, DANO.chao, e, "chao")) q.ja!.add(v.id);
    return false;
  }
  if (t >= q.quando) return false;
  // contínuos (muro e sopro): sem autor no golpe, para não empurrar; a força da faixa entra na conta
  const forca = num(e, "fendas:dmgmul", 1);
  const toca = (v: Entity, dano: number, cada: number, maximo: number, lento: number) => {
    if (t < (q.ultimo.get(v.id) ?? 0) + cada || (q.vezes.get(v.id) ?? 0) >= maximo) return;
    q.ultimo.set(v.id, t);
    if (!dealDamage(v, dano * forca, undefined, "magic")) return;
    q.vezes.set(v.id, (q.vezes.get(v.id) ?? 0) + 1);
    v.addEffect("slowness", lento, { amplifier: 1, showParticles: false });
  };
  if (q.tipo === "muro") {
    const lado = { x: -q.dir.z, z: q.dir.x };
    if ((t - q.nasce) % 22 === 0) for (let k = -2; k <= 2; k += 1) vfx(dim, "cristal", { x: q.pos.x + lado.x * k, y: q.pos.y, z: q.pos.z + lado.z * k }, q.dir, { tam: 1 });
    if ((t - q.nasce) % 12 === 0)
      for (let k = -2.5; k <= 2.5; k += 1) fx(dim, "fendas:shards", { x: q.pos.x + lado.x * k, y: q.pos.y + 0.3 + Math.abs(k % 2) * 0.5, z: q.pos.z + lado.z * k }, { color: COL.gelo, count: 3, speed: 0.4, size: 0.2 });
    for (const v of vitimas(dim, q.pos, 3.5, e)) if (noMuro(q, v.location) < 0.7) toca(v, DANO.muro, 20, 3, 40);
    return true;
  }
  const boca = { x: q.pos.x, y: q.pos.y + PONTA_SOLTA[1], z: q.pos.z };
  for (let i = 0; i < 5; i++) {
    const d = gira(q.dir, (Math.random() - 0.5) * 1.05);
    const r = PONTA_SOLTA[0] + Math.random() * (6.5 - PONTA_SOLTA[0]);
    fx(dim, "fendas:mist", { x: boca.x + d.x * r, y: boca.y - r * 0.12, z: boca.z + d.z * r }, { color: [0.8, 0.95, 1, 0.55], count: 1, speed: 0.4, size: 0.45 });
  }
  for (const v of vitimas(dim, q.pos, 7, e)) {
    const d = rumoPara(q.pos, v.location);
    if (d.x * q.dir.x + d.z * q.dir.z >= 0.85 && visivel(dim, q.pos, v.location)) toca(v, DANO.sopro, 10, 3, 60);
  }
  return true;
}

// ---------------- o passo de cada mago ----------------
function passo(e: Entity, tipo: Mago) {
  const s = estadoDe(e);
  const t = now();
  const cheia = barreiraCheia(e);
  if (barreiraDe(e) <= 0 && !quebrando.has(e.id) && Date.now() >= num(e, "fendas:barreira_volta", 0) && s.fase !== "quebra") {
    poeBarreira(e, cheia);
    sound(e.dimension, "block.amethyst_block.chime", e.location, 1, 0.7);
  }
  if (barreiraDe(e) > 0 && t % 12 < 2) aro(e.dimension, { ...e.location, y: e.location.y + 0.9 }, 0.8, COR[tipo], 6);

  const quebrado = getMarks(e).stunUntil > t;
  if (quebrado && s.fase !== "quebra") {
    desfaz(e, s);
    s.fase = "quebra";
    s.ate = getMarks(e).stunUntil;
    poe(e, EST.quebra);
  }
  const mudo = freios.calado?.(e) === "mudo";
  if ((mudo && conjurando(s)) || (freios.distraido?.(e) && s.fase !== "quebra" && s.fase !== "livre")) desfaz(e, s);

  switch (s.fase) {
    case "quebra":
      if (t < s.ate) return;
      if (couracaDe(e) === 0) e.setDynamicProperty("fendas:couraca", 4);
      s.fase = "livre";
      s.prox = t + 10;
      poe(e, EST.idle);
      if (tipo === "mago_brasa" && jogadorPerto(e, 14)) investe(e, jogadorPerto(e, 14)!);
      return;
    case "aviso": {
      const v = s.alvo ? world.getEntity(s.alvo) : undefined;
      // a direção trava antes da arrancada: quem sai de lado no fim do preparo escapa
      if (v && living(v) && s.ate - t > 6) (s.dir = rumoPara(e.location, v.location)), vira(e, s.dir);
      po(e.dimension, e.location, COL.fogo, 6, 0.8);
      if (t < s.ate) return;
      s.fase = "investida";
      s.ate = t + 12;
      vfx(e.dimension, "onda_brasa", e.location, s.dir, { tam: 0.5 });
      clarao(e.dimension, { ...e.location, y: e.location.y + 1 }, "fogo", 1.4);
      poe(e, EST.passo);
      sound(e.dimension, "mob.blaze.shoot", e.location, 1, 0.6);
      return;
    }
    case "investida": {
      let parou = false;
      for (let i = 0; i < 3 && !parou; i++) {
        parou = !anda(e, s.dir, 0.45, s.dir);
        for (const v of vitimas(e.dimension, e.location, 1.5, e)) if (!s.atingidos.has(v.id) && (s.atingidos.add(v.id), true)) fere(v, DANO.investida, e, "investida");
      }
      fx(e.dimension, "fendas:flame", { ...e.location, y: e.location.y + 0.4 }, { color: COL.fogo, count: 6, radius: 0.5, size: 0.35, speed: 0.6 });
      if (!parou && t < s.ate) return;
      s.fase = "recupera";
      s.ate = t + 36;
      poe(e, EST.idle);
      return;
    }
    case "passo": {
      const passados = t - (s.ate - 10);
      if (passados >= 2 && passados <= 7) for (let i = 0; i < 3; i++) if (!anda(e, s.dir, 0.5, { x: -s.dir.x, y: 0, z: -s.dir.z })) break;
      if (t < s.ate) return;
      s.fase = "livre";
      s.prox = Math.max(s.prox, t + 10);
      poe(e, EST.idle);
      return;
    }
    case "recupera":
      if (t >= s.ate) (s.fase = "livre"), (s.prox = t + 10);
      return;
    case "conjura": {
      const v = s.alvo ? world.getEntity(s.alvo) : undefined;
      if (v && living(v)) (s.dir = rumoPara(e.location, v.location)), vira(e, s.dir);
      po(e.dimension, mao(e, s.dir), COR[tipo], 3, 0.2);
      if (t < s.ate) return;
      s.fase = "solta";
      s.ate = t + 10;
      poe(e, EST.solta);
      sound(e.dimension, "random.orb", e.location, 0.8, tipo === "mago_brasa" ? 0.6 : 1.8);
      return;
    }
    case "solta":
    case "area": {
      const impacto = s.fase === "solta" ? s.ate - 6 : s.ate - 8;
      if (!s.feito && t >= impacto) {
        s.feito = true;
        solta(e, s);
        if ((s.fase as Fase) === "sopro") return;
      }
      if (t < s.ate) return;
      desfaz(e, s, e.hasTag(TAG_GUARDA) ? rand.int(20, 28) : rand.int(24, 44));
      return;
    }
    case "sopro":
      if (t >= s.ate - 24) poe(e, EST.conjura); // o clipe "solta" termina antes de o cajado voltar a subir
      if (t >= s.ate) desfaz(e, s, rand.int(30, 50));
      return;
  }

  // ----- livre: mantém distância e escolhe o golpe -----
  const alvo = freios.distraido?.(e) ? undefined : alvoDe(e);
  if (!alvo) return poe(e, EST.idle);
  const d = distXZ(alvo.location, e.location);
  const para = rumoPara(e.location, alvo.location);
  if (d < 4.2 && alvo.typeId === "minecraft:player" && passoCurto(e, s, alvo.location)) return;
  const ve = visivel(e.dimension, e.location, alvo.location);
  if (t >= s.prox && !mudo && ve) {
    const podem = DO_MAGO[tipo].filter((g) => d >= GOLPES[g].min && d <= GOLPES[g].max && t >= (s.recargas[g] ?? 0));
    if (podem.length) return conjura(e, podem[rand.int(0, podem.length - 1)], alvo);
  }
  let andou = false;
  if (d > 12 || !ve) andou = anda(e, ve ? para : gira(para, 1.2), 0.3, para);
  else if (d < 7) andou = anda(e, { x: -para.x, y: 0, z: -para.z }, 0.2, para);
  if (!andou) vira(e, para);
  poe(e, andou ? EST.anda : EST.idle);
}
function investe(e: Entity, alvo: Entity) {
  const s = estadoDe(e);
  s.fase = "aviso";
  s.ate = now() + 18;
  s.alvo = alvo.id;
  s.atingidos = new Set();
  s.dir = rumoPara(e.location, alvo.location);
  vira(e, s.dir);
  poe(e, EST.conjura);
  sound(e.dimension, "mob.blaze.breathe", e.location, 1.2, 0.6);
}

function esquece(id: string) {
  const s = estados.get(id);
  if (s) apagaSinal(s);
  estados.delete(id);
  barreiras.delete(id);
  partes.delete(id);
  perigos = perigos.filter((q) => q.dono !== id);
  cancelaTiros(id);
}

function anda2() {
  const vistos = new Set<string>();
  for (const dimId of ["overworld", "fendas:arquipelago"]) {
    const dim = world.getDimension(dimId);
    for (const tipo of MAGOS)
      for (const e of dim.getEntities({ type: `fendas:${tipo}` })) {
        if (!living(e)) continue;
        vistos.add(e.id);
        if (morrendo.has(e.id)) continue;
        // o mundo reiniciou (ou a área saiu) no meio da queda: o prêmio já foi dado, o corpo só sai
        if (e.getDynamicProperty("fendas:morrendo")) {
          e.remove();
          continue;
        }
        try {
          passo(e, tipo);
        } catch (err) {
          log("magos: passo falhou", tipo, String(err));
        }
      }
  }
  // sumiu (área descarregada, /kill, removido): nada dele fica no mundo
  for (const id of [...estados.keys()]) if (!vistos.has(id)) esquece(id);
  const agora = perigos;
  perigos = [];
  const ficam = agora.filter((q) => {
    const e = world.getEntity(q.dono);
    if (!e || !living(e) || e.dimension.id !== q.dim) return false;
    try {
      return anda1Perigo(q, e);
    } catch (err) {
      log("magos: golpe falhou", q.tipo, String(err));
      return false;
    }
  });
  perigos = ficam.concat(perigos);
}

// ---------------- prêmio ----------------
export const PREMIO_MAGO: Record<Mago, { ingredientes: [string, number, number][]; habilidade: string }> = {
  mago_brasa: { ingredientes: [["minecraft:blaze_powder", 1, 3], ["minecraft:glowstone_dust", 2, 4]], habilidade: "labareda" },
  mago_geada: { ingredientes: [["minecraft:lapis_lazuli", 3, 6], ["minecraft:prismarine_crystals", 1, 3]], habilidade: "lanca_gelo" },
};
function premia(e: Entity, tipo: Mago) {
  // dois magos que brigam entre si não dão saque: é preciso que os jogadores tenham feito uma boa parte
  if (parteDe(e) < vidaMax(e) * PARTE_PARA_PREMIO) return;
  for (const p of playersNear(e.dimension, e.location, 32)) {
    const P = PREMIO_MAGO[tipo];
    rewardItems(p, [new ItemStack("fendas:pena_celeste", rand.int(5, 8)), ...P.ingredientes.map(([id, de, ate]) => new ItemStack(id, rand.int(de, ate)))]);
    msg(p, "§7O que o mago carregava agora é seu.");
    if (CONQUISTA.ligada && !temConquista(p, P.habilidade) && !getData(p).learned?.includes(P.habilidade)) conquista(p, P.habilidade);
  }
}

// ---------------- queda ----------------
/** o golpe que mataria é segurado: prêmio na hora, clipe "morre" inteiro e só então a morte de verdade (XP e contagens) */
function cai(e: Entity, tipo: Mago, autor?: Entity) {
  if (!e.isValid) return void morrendo.delete(e.id);
  e.setDynamicProperty("fendas:morrendo", true);
  e.removeTag("fendas_perigo");
  poe(e, EST.morre);
  try {
    premia(e, tipo);
  } catch (err) {
    log("magos: prêmio falhou", String(err));
  }
  esquece(e.id);
  sound(e.dimension, "mob.evocation_illager.death", e.location, 1, tipo === "mago_brasa" ? 0.8 : 0.6);
  system.runTimeout(() => {
    if (!e.isValid) return void morrendo.delete(e.id);
    dealDamage(e, 100000, autor?.isValid ? autor : undefined, "override");
    system.runTimeout(() => {
      morrendo.delete(e.id);
      if (e.isValid) e.remove();
    }, 2);
  }, QUEDA);
}

// ---------------- nascimento ----------------
const REGIAO = 512;
const POR_DIA = 2;
export const CHANCE_MAGO = 0.008; // a cada 10 s de exploração na terra deles
const LONGE_DE_LUGAR = 96;
const PACIFICOS = /academia|abadia|casa_bruxa|coven|casa_alquimica|circulo_druida/;
const DA_GEADA = /snowy|frozen|ice|cold|mountain|peaks|slopes|grove|windswept_hills|extreme_hills|taiga/;
const DA_BRASA = /savanna|desert|badlands|mesa|stony|gravelly/;
interface Dia {
  dia: number;
  total: number;
  regioes: string[];
}
export function lugarDeMago(loc: Vector3): boolean {
  if (nearWorldSpawn(loc) || nearAnyVillage(loc) || lutaPerto(loc, 64)) return false;
  if (allVillages().some((v) => distXZ(loc, v.center) < LONGE_DE_LUGAR)) return false;
  return !structureSites().some((s) => PACIFICOS.test(s.type) && distXZ(loc, s.center ?? { x: s.cx, y: 0, z: s.cz }) < LONGE_DE_LUGAR);
}
export function magoDoBioma(bioma: string): { tipo: Mago; peso: number } | undefined {
  if (!bioma || /ocean|river|beach|mushroom|deep_dark|caves/.test(bioma)) return undefined;
  if (DA_BRASA.test(bioma) && !/windswept_savanna_hills/.test(bioma)) return { tipo: "mago_brasa", peso: 1 };
  if (DA_GEADA.test(bioma)) return { tipo: "mago_geada", peso: 1 };
  return { tipo: rand.chance(0.5) ? "mago_brasa" : "mago_geada", peso: 0.1 };
}
/** um mago (às vezes os dois rivais) perto de quem explora; respeita o teto da região, do dia e os lugares pacíficos */
export function nasceMago(p: Player, opts: { chance?: number; bioma?: string; duelo?: boolean } = {}): Entity[] {
  const dim = p.dimension;
  if (!isOverworld(dim) || !lugarDeMago(p.location)) return [];
  let bioma = opts.bioma ?? "";
  try {
    bioma ||= dim.getBiome(p.location).id;
  } catch {}
  const m = magoDoBioma(bioma);
  const noite = world.getTimeOfDay() > 13000 && world.getTimeOfDay() < 23000;
  if (!m || Math.random() >= (opts.chance ?? CHANCE_MAGO * m.peso * (noite ? 1.5 : 1))) return [];
  const hoje = world.getDay();
  let D = worldGet<Dia>("magos_dia", { dia: hoje, total: 0, regioes: [] });
  if (D.dia !== hoje) D = { dia: hoje, total: 0, regioes: [] };
  if (D.total >= POR_DIA) return [];
  if (MAGOS.some((t) => dim.getEntities({ type: `fendas:${t}`, location: p.location, maxDistance: 128 }).length)) return [];
  const spot = pickSpawnSpot(dim, p.location);
  if (!spot || !lugarDeMago(spot) || playersNear(dim, spot, 24).length) return [];
  const regiao = `${Math.floor(spot.x / REGIAO)},${Math.floor(spot.z / REGIAO)}`;
  if (D.regioes.includes(regiao)) return [];
  const out: Entity[] = [];
  const e = spawnMob(dim, m.tipo, spot, { tag: TAG_NATURAL });
  if (e) out.push(e);
  if (e && (opts.duelo ?? rand.chance(0.08))) {
    const outro = spawnMob(dim, MAGOS.find((q) => q !== m.tipo)!, { x: spot.x + 9, y: spot.y, z: spot.z }, { tag: TAG_NATURAL });
    if (outro) out.push(outro);
  }
  if (!out.length) return out;
  D.total++;
  D.regioes.push(regiao);
  worldSet("magos_dia", D);
  log(`mago: ${out.map((x) => x.typeId).join("+")} @ ${Math.round(spot.x)} ${Math.round(spot.z)} (${bioma})`);
  return out;
}
const longe = new Map<string, number>();
export function varreMagos() {
  const dim = world.getDimension("overworld");
  const ps = world.getAllPlayers().filter((p) => isOverworld(p.dimension));
  for (const tipo of MAGOS)
    for (const e of dim.getEntities({ type: `fendas:${tipo}`, tags: [TAG_NATURAL] })) {
      if (living(e)) ajustaGrupo(e, ps.filter((p) => living(p) && distXZ(p.location, e.location) <= 32).length);
      const n = ps.some((p) => distXZ(p.location, e.location) <= 96) ? 0 : (longe.get(e.id) ?? 0) + 1;
      longe.set(e.id, n);
      if (n < 2) continue;
      longe.delete(e.id);
      esquece(e.id);
      e.remove();
    }
}

export const magosTeste = { estados, morrendo, perigos: () => perigos, atrasDoMuro, investe, quebra, parteDe, esquece };

export function startMagos() {
  hurtHooks.push((ev) => {
    const e = ev.hurtEntity;
    if (!tipoDe(e)) return;
    const causa = ev.damageSource.cause as string;
    if (causa === "override" || causa === "selfDestruct" || causa === "void") return;
    if (morrendo.has(e.id) || e.getDynamicProperty("fendas:morrendo")) return void (ev.cancel = true);
    const autor = ev.damageSource.damagingEntity;
    const jogador = autor?.typeId === "minecraft:player";
    if (autor && distXZ(autor.location, e.location) > 3 && atrasDoMuro(e, autor.location)) {
      ev.cancel = true;
      system.run(() => e.isValid && fx(e.dimension, "fendas:shards", { ...e.location, y: e.location.y + 1 }, { color: COL.gelo, count: 8, speed: 3 }));
      return;
    }
    // de perto ele é frágil
    if (autor && distXZ(autor.location, e.location) <= 3.5) ev.damage *= 1.3;
    if (jogador) somaParte(e, ev.damage);
    const tipo = tipoDe(e)!;
    const b = barreiraDe(e);
    if (b > 0) {
      // como a do jogador: engole o golpe e só o que sobra passa
      const come = Math.min(b, ev.damage);
      const resta = b - come;
      poeBarreira(e, resta);
      if (resta <= 0.001) quebrando.add(e.id);
      if (ev.damage - come <= 0.001) ev.cancel = true;
      else ev.damage -= come;
      const cheia = barreiraCheia(e);
      const id = e.id;
      system.run(() => {
        quebrando.delete(id);
        if (!living(e) || morrendo.has(id)) return;
        if (resta <= 0.001) return quebra(e);
        const c = { ...e.location, y: e.location.y + 1.2 };
        fx(e.dimension, "fendas:shards", c, { color: COR[tipo], count: 10, speed: 3, size: 0.11 });
        aro(e.dimension, c, 1, COL.branco, 10);
        sound(e.dimension, "block.amethyst_block.hit", c, 1, 0.8 + (1 - resta / cheia));
        const n = Math.max(1, Math.ceil((resta / cheia) * 5));
        if (jogador) aviso(autor as Player, `§7A barreira segurou. §b${"■".repeat(n)}§8${"■".repeat(5 - n)}`);
      });
      if (ev.cancel) return;
    }
    if (ev.damage < vidaNoGolpe(e)) return;
    ev.cancel = true;
    morrendo.add(e.id);
    system.run(() => cai(e, tipo, autor));
  });
  world.afterEvents.entityHurt.subscribe((ev) => {
    const e = ev.hurtEntity;
    if (!tipoDe(e) || !living(e) || morrendo.has(e.id) || ev.damage <= 0) return;
    const s = estadoDe(e);
    if (!conjurando(s)) return;
    desfaz(e, s);
    fx(e.dimension, "fendas:burst", { ...e.location, y: e.location.y + 1.8 }, { color: COL.branco, count: 10, speed: 3 });
    sound(e.dimension, "random.fizz", e.location, 0.9, 1.3);
  });
  world.afterEvents.entityDie.subscribe((ev) => {
    const e = ev.deadEntity;
    const tipo = tipoDe(e);
    if (!tipo) return;
    // morte sem passar pela queda (/kill, abismo)
    if (!morrendo.has(e.id)) {
      try {
        premia(e, tipo);
      } catch (err) {
        log("magos: prêmio falhou", String(err));
      }
      poe(e, EST.morre);
    }
    esquece(e.id);
  });
  system.runInterval(() => {
    try {
      anda2();
    } catch (err) {
      log("magos:", String(err));
    }
  }, 2);
  system.runInterval(() => {
    for (const p of world.getAllPlayers())
      try {
        nasceMago(p);
      } catch (err) {
        log("magos: nascimento falhou", String(err));
      }
  }, 200);
  system.runInterval(() => varreMagos(), 300);
}
