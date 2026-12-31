/**
 * Trinco, o familiar do ombro. Pousado, ele é uma camada no próprio jogador (scripts/passaro_camada.py): não há
 * entidade, então nada fica para trás. Para voar, a camada apaga e a entidade nasce no mesmo ponto; na volta, o
 * contrário. Os dois se sobrepõem por um tick, no mesmo lugar, para não piscar.
 *
 * Bica o alvo travado ou quem o dono fere, distrai de tempos em tempos (o inimigo comum erra; chefe só se atrasa um
 * instante) e, fora de luta, grasna para o lado de um inimigo escondido. Não aponta baú nem segredo.
 */
import { Entity, Player, Vector3, system } from "@minecraft/server";
import { hurtHooks } from "../combat/combat";
import { lockTarget } from "../combat/lockon";
import { getRT } from "../combat/state";
import { acende, apaga, conta, valorNoCorpo, EFEITOS_CORPO } from "../core/camadas";
import { semHabilidade, add, alive, basisFromYaw, dealDamage, distXZ, fx, health, living, msg, mul, now, sound, up } from "../core/util";
import { MARCA, estado, inimigoDeCompanheiro, nasce, passo, some } from "./seguidores";
import { OMBRO, OMBRO_PEITO } from "./passaro_dados";
import { raioBloco } from "../core/raio";

export const TIPO_PASSARO = "fendas:fam_passaro";
export const PASSARO = {
  dano: 2,
  /** entre bicadas, e entre distrações em inimigo comum */
  bicada: 50,
  distrai: 240,
  erra: 30,
  /** chefe: espera longa e atraso curto */
  chefeEspera: 1200,
  chefeAtraso: 10,
  alcance: 16,
  /** sem alvo por este tempo, volta ao ombro */
  volta: 40,
  /** fora de luta: até onde ouve um inimigo escondido, e de quanto em quanto avisa */
  ouve: 14,
  aviso: 300,
  repete: 1200,
};

/** nada = sem a camada; 1 pousado; 2 a 5 grasnando para a frente, direita, trás e esquerda */
export const POUSADO = 1;

export interface Ave {
  modo: "ombro" | "fora" | "volta" | "pousa";
  /** próxima distração em inimigo comum e em chefe */
  distrai: number;
  chefe: number;
  /** desde quando está sem alvo, e quando pousa */
  calmo: number;
  pousaEm: number;
  grasnaAte: number;
  grito: number;
  aviso: number;
  /** fração de vida: a mesma quando levanta voo de novo */
  vida: number;
  ouvidos: Map<string, number>;
}
export const novaAve = (): Ave => ({ modo: "ombro", distrai: 0, chefe: 0, calmo: 0, pousaEm: 0, grasnaAte: 0, grito: POUSADO, aviso: 0, vida: 1, ouvidos: new Map() });

export interface DonoDaAve {
  p: Player;
  e?: Entity;
  golpe: number;
  gesto: number;
  ave?: Ave;
}

const PX = 0.9375 / 16;
/** formas que trocam o corpo não têm ombro: ele acompanha voando */
export function temOmbro(p: Player): boolean {
  const f = Number(p.getProperty("fendas:forma") ?? 0);
  return f === 0 || f === 2 || f === 4;
}

/** onde a camada desenha os pés dele: ombro esquerdo, por cima do peitoral vestido */
export function pontoDoOmbro(p: Player): Vector3 {
  const { right } = basisFromYaw(p.getRotation().y);
  const alto = OMBRO.alto + (OMBRO_PEITO[Number(p.getProperty("fendas:arm_peito") ?? 0)] ?? 0.25) - 0.25;
  const q = add(p.location, mul(right, -OMBRO.lado * PX));
  return { x: q.x, y: q.y + alto * PX - (p.isSneaking ? 0.2 : 0), z: q.z };
}

export const noOmbro = (p: Player) => Math.floor(valorNoCorpo(p.id) / EFEITOS_CORPO.passaro) % 8;
function mostraNoOmbro(p: Player, v: number) {
  const atual = noOmbro(p);
  if (atual === v) return;
  if (!atual) acende(p, "passaro", 1e9, { valor: v });
  else conta(p, "passaro", v);
}
export const tiraDoOmbro = (p: Player) => apaga(p, "passaro");

// ---------------- o que o dono fere, e quem está distraído ----------------
const ferido = new Map<string, { e: Entity; t: number }>();
const distraidos = new Map<string, number>();
export const distraido = (e: Entity) => (distraidos.get(e.id) ?? 0) > now();
let bicando = false;

const CHEFES = new Set(
  ["capitao_bandido", "cleriga_corrompida", "devorador_selva", "guardiao_gelo", "matriarca_ninho", "rainha_mel_cristal", "vagoneta_devoradora", "zefira"]
    .map((i) => "fendas:" + i)
    .concat(["minecraft:wither", "minecraft:ender_dragon", "minecraft:warden", "minecraft:elder_guardian"]),
);
export function ehChefe(e: Entity): boolean {
  try {
    return CHEFES.has(e.typeId) || e.matches({ families: ["fendas_boss"] }) || e.getTags().some((t) => t === "fendas_nomeado" || t.startsWith("bossof_"));
  } catch {
    return false;
  }
}

function alvoDe(p: Player): Entity | undefined {
  const serve = (e: Entity | undefined) =>
    !!e && alive(e) && living(e) && e.dimension.id === p.dimension.id && distXZ(e.location, p.location) <= PASSARO.alcance && inimigoDeCompanheiro(e);
  const travado = lockTarget(p);
  if (serve(travado)) return travado;
  const f = ferido.get(p.id);
  return f && now() - f.t < 100 && serve(f.e) ? f.e : undefined;
}

function distrai(a: Ave, alvo: Entity) {
  const chefe = ehChefe(alvo);
  if (now() < (chefe ? a.chefe : a.distrai)) return;
  try {
    if (chefe) {
      a.chefe = now() + PASSARO.chefeEspera;
      alvo.addEffect("slowness", PASSARO.chefeAtraso, { amplifier: 0, showParticles: false });
      return;
    }
    a.distrai = now() + PASSARO.distrai;
    distraidos.set(alvo.id, now() + PASSARO.erra);
    alvo.addEffect("slowness", PASSARO.erra, { amplifier: 3, showParticles: false });
  } catch {
    return;
  }
  fx(alvo.dimension, "fendas:spiral", up(alvo.location, 1.9), { color: [0.95, 0.75, 0.25, 1], radius: 0.4, count: 10, speed: 1.6 });
  sound(alvo.dimension, "mob.parrot.hurt", alvo.location, 0.7, 0.7);
}

// ---------------- voo ----------------
function levanta(a: DonoDaAve): boolean {
  const { p } = a;
  const ave = a.ave!;
  const e = nasce(p.dimension, TIPO_PASSARO, pontoDoOmbro(p));
  if (!e) return false;
  e.nameTag = "§7Trinco";
  const h = health(e);
  if (h && ave.vida < 1) h.setCurrentValue(Math.max(1, h.effectiveMax * ave.vida));
  estado(e, 1);
  a.e = e;
  ave.modo = "fora";
  ave.calmo = now();
  // a entidade aparece antes de a camada sumir
  system.runTimeout(() => ave.modo !== "ombro" && p.isValid && tiraDoOmbro(p), 1);
  sound(p.dimension, "mob.parrot.fly", e.location, 0.6, 0.8);
  return true;
}

function pousa(a: DonoDaAve) {
  const ave = a.ave!;
  const e = a.e;
  const h = e && alive(e) ? health(e) : undefined;
  if (h) ave.vida = h.currentValue / h.effectiveMax;
  ave.modo = "ombro";
  ave.grasnaAte = 0;
  a.e = undefined;
  mostraNoOmbro(a.p, POUSADO);
  // a camada aparece antes de a entidade sumir
  system.runTimeout(() => some(e), 1);
}

const RUMOS = ["leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste", "norte", "nordeste"];
const rumo = (dx: number, dz: number) => RUMOS[((Math.round(Math.atan2(dz, dx) / (Math.PI / 4)) % 8) + 8) % 8];

/** fora de luta: um inimigo perto, sem linha de vista (parede, chão, rocha), ganha um grasnido na direção dele */
function espia(a: DonoDaAve) {
  const { p } = a;
  const ave = a.ave!;
  if (now() < ave.aviso || now() - getRT(p).lastCombat < 160) return;
  const olhos = p.getHeadLocation();
  for (const e of p.dimension.getEntities({ location: p.location, maxDistance: PASSARO.ouve })) {
    if (!inimigoDeCompanheiro(e) || !living(e) || Math.abs(e.location.y - p.location.y) > 6 || (ave.ouvidos.get(e.id) ?? 0) > now()) continue;
    const ate = up(e.location, 1);
    const v = { x: ate.x - olhos.x, y: ate.y - olhos.y, z: ate.z - olhos.z };
    const n = Math.hypot(v.x, v.y, v.z);
    if (n < 2 || !raioBloco(p.dimension, olhos, v, n - 0.5, { includePassableBlocks: false })) continue;
    const { fwd, right } = basisFromYaw(p.getRotation().y);
    const f = v.x * fwd.x + v.z * fwd.z,
      r = v.x * right.x + v.z * right.z;
    ave.grito = Math.abs(f) >= Math.abs(r) ? (f > 0 ? 2 : 4) : r > 0 ? 3 : 5;
    ave.grasnaAte = now() + 36;
    ave.aviso = now() + PASSARO.aviso;
    ave.ouvidos.set(e.id, now() + PASSARO.repete);
    sound(p.dimension, "mob.parrot.idle", pontoDoOmbro(p), 0.9, 0.55);
    msg(p, `§7Trinco grasna para o ${rumo(v.x, v.z)}.`);
    return;
  }
}

/** a cada 2 ticks, por quem cuida dos familiares (magia/familiares.ts) */
export function pensaPassaro(a: DonoDaAve, forca: number) {
  const { p } = a;
  const ave = a.ave!;
  if (ave.modo !== "ombro" && (!alive(a.e) || a.e.dimension.id !== p.dimension.id)) {
    some(a.e);
    a.e = undefined;
    ave.modo = "ombro";
  }
  const alvo = alvoDe(p);
  if (ave.modo === "ombro") {
    if ((alvo && now() >= a.golpe) || !temOmbro(p)) return void levanta(a);
    if (now() % 20 < 2) {
      ave.vida = Math.min(1, ave.vida + 0.05);
      espia(a);
    }
    mostraNoOmbro(p, now() < ave.grasnaAte ? ave.grito : POUSADO);
    return;
  }
  const e = a.e!;
  // o dono correu, caiu ou usou um portal de curta distância: volta direto
  if (distXZ(e.location, p.location) > 18 || Math.abs(e.location.y - p.location.y) > 12) {
    if (temOmbro(p)) return pousa(a);
    return void e.tryTeleport(pontoDoOmbro(p));
  }
  if (now() < a.gesto) return;
  const ombro = pontoDoOmbro(p);
  if (alvo) {
    ave.modo = "fora";
    ave.calmo = now();
    // pelo lado do alvo, fora da linha entre ele e a mira do dono
    const dx = alvo.location.x - p.location.x,
      dz = alvo.location.z - p.location.z,
      l = Math.hypot(dx, dz) || 1;
    const lado = { x: -dz / l, z: dx / l };
    if (now() >= a.golpe) {
      const bico = { x: alvo.location.x + lado.x * 0.6, y: alvo.location.y + 1.1, z: alvo.location.z + lado.z * 0.6 };
      if (Math.hypot(e.location.x - bico.x, e.location.y - bico.y, e.location.z - bico.z) <= 1.2) {
        a.golpe = now() + PASSARO.bicada;
        a.gesto = now() + 14;
        estado(e, 2);
        bicando = true;
        try {
          semHabilidade(() => dealDamage(alvo, PASSARO.dano * forca, p, "magic", "arcano"));
        } finally {
          bicando = false;
        }
        sound(p.dimension, "mob.parrot.eat", e.location, 0.8, 0.8);
        if (alive(alvo)) distrai(ave, alvo);
        return;
      }
      if (!passo(e, bico, 1.2, true, 0.3, 1)) e.tryTeleport(bico);
      return;
    }
    const ronda = { x: alvo.location.x + lado.x * 1.7, y: alvo.location.y + 2.6, z: alvo.location.z + lado.z * 1.7 };
    passo(e, ronda, 0.6, true, 0.4, 1);
    return;
  }
  if (now() - ave.calmo < PASSARO.volta) return void estado(e, 1);
  if (!temOmbro(p)) {
    const { right, fwd } = basisFromYaw(p.getRotation().y);
    const q = add(p.location, add(mul(right, -1.2), mul(fwd, -0.6)));
    return void passo(e, { ...q, y: p.location.y + 1.8 }, 0.6, true, 0.4, 1);
  }
  const d = Math.hypot(e.location.x - ombro.x, e.location.y - ombro.y, e.location.z - ombro.z);
  if (ave.modo === "pousa") {
    // no fim do voo ele já vai junto com o ombro, batendo as asas para frear
    e.tryTeleport(ombro, { rotation: { x: 0, y: p.getRotation().y } });
    estado(e, 5);
    if (now() >= ave.pousaEm) pousa(a);
    return;
  }
  if (ave.modo === "volta" && d <= 1.2) {
    ave.modo = "pousa";
    ave.pousaEm = now() + 10;
    estado(e, 5);
    return;
  }
  ave.modo = "volta";
  if (!passo(e, ombro, d > 6 ? 1.2 : 0.7, true, 0.2, 1)) e.tryTeleport(ombro);
}

let ligado = false;
export function startPassaro() {
  if (ligado) return;
  ligado = true;
  hurtHooks.push((ev) => {
    const e = ev.hurtEntity;
    const de = ev.damageSource.damagingEntity;
    if (!de) return;
    // distraído, o golpe dele sai torto
    if (distraido(de) && (e.typeId === "minecraft:player" || e.hasTag(MARCA))) {
      ev.cancel = true;
      return;
    }
    if (de.typeId === "minecraft:player" && !bicando && e.typeId !== "minecraft:player") ferido.set(de.id, { e, t: now() });
  });
  system.runInterval(() => {
    for (const [id, ate] of distraidos) if (ate <= now()) distraidos.delete(id);
  }, 100);
}

export const passaroTeste = { ferido, distraidos, distrai, espia };
