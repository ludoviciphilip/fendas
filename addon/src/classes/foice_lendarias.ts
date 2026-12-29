/**
 * Técnicas próprias das foices lendárias (0.16.4; contrato em docs/COMBATE_016.md).
 * Última Colheita (Colheita de Estrelas) e Três Badaladas (Foice do Sineiro).
 * Clipes: art/blockbench/build_player_foice_lendarias.py. Efeitos: art/vfx/magia_foice_lendarias.py.
 * Sim: scriptevent fendas:simlendarias.
 */
import { Entity, EquipmentSlot, InputPermissionCategory, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, potencia } from "./abilities";
import { chao, em, ocupa, rumo } from "./golpe_util";
import { PROPRIAS } from "../build/memory";
import { playAct, sinalDoGesto } from "../combat/anim";
import { addPostureExt, aoEsquivar } from "../combat/combat";
import { foiceFora } from "../combat/foice_base";
import { getRT } from "../combat/state";
import { flash } from "../core/light";
import { RGBA, dealDamage, distXZ, enemiesNear, fx, living, log, norm, now, semEmpurrao, sound, up } from "../core/util";
import { apaga, vfx } from "../core/vfx";

export const COLHEITA = {
  /** tick da ceifa */
  ceifa: 12,
  /** tick em que as estrelas saem de quem as carrega */
  puxa: 30,
  /** ticks de voo: todas chegam juntas */
  voo: 8,
  fim: 54,
  alcance: 5.5,
  /** colado no jogador, a ceifa pega até pelas costas */
  colado: 1.8,
  /** cosseno do meio-arco: 210 graus à frente */
  arco: -0.26,
  estrelas: 8,
  /** frações do dano base: a ceifa, a própria estrela, cada estrela alheia no caminho e o teto da volta por alvo */
  corte: 0.45,
  propria: 0.55,
  alheia: 0.2,
  teto: 0.65,
  /** meia largura do caminho de uma estrela */
  trilho: 0.9,
  /** onde o aro da foice fica na pose da puxada: à direita, acima dos pés e à frente (medido no clipe) */
  aro: { lado: 0.25, alto: 2.2, frente: 0.55 },
};
export const BADALADAS = {
  batidas: [14, 30, 46],
  raios: [3, 4.5, 6],
  dano: [0.25, 0.35, 0.55],
  postura: [8, 14, 60],
  /** ticks que a onda leva para chegar à borda */
  onda: 4,
  fim: 54,
};

const ESTRELA: RGBA = [1, 0.94, 0.7, 1];
const NOITE: RGBA = [0.55, 0.62, 1, 1];
const BRONZE: RGBA = [1, 0.76, 0.34, 1];
const POEIRA: RGBA = [0.62, 0.55, 0.45, 0.8];

export interface Batida {
  t: number;
  quem: string;
  alvo: string;
  tipo: "ceifa" | "volta" | "badalada";
  n: number;
  dano: number;
}
interface Estrela {
  alvo: Entity;
  id: string;
  ent?: Entity;
  pos: Vector3;
  de?: Vector3;
}
export interface Uso {
  p: Player;
  tec: "ultima_colheita" | "tres_badaladas";
  item: string;
  vaga: number;
  dim: string;
  run: number;
  k: number;
  d: number;
  estrelas: Estrela[];
  /** dano da volta guardado por alvo até a chegada */
  volta: Map<string, { e: Entity; d: number; n: number }>;
  propria: Set<string>;
  destino?: Vector3;
  /** quem cada onda já pegou */
  pegos: Set<string>[];
  centro: Vector3;
}
const usos = new Map<string, Uso>();
/** para a sim: o que está no ar, o que cada técnica acertou e por que terminou */
export const lendariaTeste = { usos, batidas: [] as Batida[], fins: [] as string[] };

const naMao = (p: Player) => p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;

// ---------------- ficar parado ----------------
const PRESO = "fendas:fl_preso";
function solta(p: Player) {
  try {
    if (!p.getDynamicProperty(PRESO)) return;
    p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, true);
    p.setDynamicProperty(PRESO, undefined);
  } catch (e) {
    log("badaladas: não devolveu o movimento", String(e));
  }
}
function prende(p: Player) {
  // quem já está preso por outra coisa (engolido, por exemplo) não é solto por aqui
  if (!p.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Movement)) return;
  p.setDynamicProperty(PRESO, true);
  p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, false);
  try {
    p.clearVelocity();
  } catch {}
}

/** encerra a técnica de `id`, sem deixar nada no mundo. Pode ser chamada de qualquer lugar, quantas vezes for */
export function encerra(id: string, motivo: string) {
  const u = usos.get(id);
  if (!u) return;
  usos.delete(id);
  system.clearRun(u.run);
  for (const s of u.estrelas) apaga(s.ent);
  u.estrelas = [];
  const p = u.p;
  if (p.isValid) {
    solta(p);
    sinalDoGesto(p);
    if (motivo !== "fim") {
      try {
        p.runCommand(`playanimation @s animation.fendas.clear none 0.1 "query.any_animation_finished" fendas_act`);
      } catch {}
      getRT(p).livreEm = now() + 6;
    }
  }
  lendariaTeste.fins.push(`${u.tec}:${motivo}`);
  if (lendariaTeste.fins.length > 30) lendariaTeste.fins.shift();
}

function larga(u: Uso): string {
  const p = u.p;
  if (!p.isValid) return "saiu";
  if ((p.getComponent("minecraft:health")?.currentValue ?? 0) <= 0) return "morreu";
  if (p.dimension.id !== u.dim) return "dimensao";
  if (p.selectedSlotIndex !== u.vaga || naMao(p) !== u.item || foiceFora.has(p.id)) return "trocou";
  return "";
}

function fere(u: Uso, e: Entity, dano: number, postura: number, tipo: Batida["tipo"], n = 0) {
  if (!living(e) || !dealDamage(e, dano, u.p, "magic", u.tec === "ultima_colheita" ? "arcano" : "sagrado")) return false;
  lendariaTeste.batidas.push({ t: now(), quem: u.p.id, alvo: e.id, tipo, n, dano });
  if (lendariaTeste.batidas.length > 200) lendariaTeste.batidas.shift();
  if (living(e)) {
    addPostureExt(e, postura);
    semEmpurrao(e); // nenhuma das duas arrasta nem empurra: chefe e inimigo ficam onde estão
  }
  return true;
}

const meio = (p: Player) => {
  const v = p.getViewDirection();
  const L = Math.hypot(v.x, v.z) || 1;
  return { x: v.x / L, z: v.z / L };
};
/** o aro da foice, no mundo */
function aro(p: Player): Vector3 {
  const f = meio(p), a = COLHEITA.aro;
  return em(p.location, f.x * a.frente - f.z * a.lado, a.alto, f.z * a.frente + f.x * a.lado);
}
/** altura do corpo: a estrela fica acima da cabeça, sem tapar o rosto */
function altura(e: Entity) {
  try {
    return Math.min(4, e.getAABB().extent.y * 2);
  } catch {
    return 1.9;
  }
}
const sobre = (e: Entity) => up(e.location, altura(e) + 0.45);

// ======================= Última Colheita =======================
function ceifa(u: Uso) {
  const p = u.p, dim = p.dimension, c = p.location;
  const { dir } = rumo(p);
  vfx(dim, "fl_ceifa", up(c, 1.0), dir, { rola: 6, tam: 1.75 });
  vfx(dim, "corte_ceu", up(c, 1.15), dir, { rola: -5, tam: 1.45 });
  fx(dim, "fendas:twinkle", em(c, dir.x * 2.5, 1, dir.z * 2.5), { color: ESTRELA, count: 18, size: 0.14, life: 0.8, radius: 2.4 });
  flash(dim, em(c, dir.x * 2, 1.2, dir.z * 2), 11, 5);
  sound(dim, "item.trident.throw", c, 1, 0.55);
  sound(dim, "item.trident.riptide_1", c, 0.45, 1.3);
  const alvos = enemiesNear(dim, c, COLHEITA.alcance + 1, p)
    .filter((e) => {
      const L = distXZ(e.location, c);
      if (!living(e) || L > COLHEITA.alcance || Math.abs(e.location.y - c.y) > 2.5) return false;
      return L <= COLHEITA.colado || ((e.location.x - c.x) * dir.x + (e.location.z - c.z) * dir.z) / L >= COLHEITA.arco;
    })
    .sort((a, b) => distXZ(a.location, c) - distXZ(b.location, c));
  for (const e of alvos) {
    if (!fere(u, e, u.d * COLHEITA.corte, 14, "ceifa")) continue;
    if (!living(e) || u.estrelas.length >= COLHEITA.estrelas) continue;
    const pos = sobre(e);
    u.estrelas.push({ alvo: e, id: e.id, pos, ent: vfx(dim, "fl_estrela", pos, dir) });
    fx(dim, "fendas:burst", up(e.location, 1), { color: ESTRELA, count: 8, speed: 4, size: 0.09 });
    sound(dim, "block.amethyst_cluster.place", e.location, 1, 0.8 + u.estrelas.length * 0.09);
  }
}

/** as estrelas acompanham quem as carrega; quem morre ou some leva a sua */
function acompanha(u: Uso) {
  u.estrelas = u.estrelas.filter((s) => {
    if (living(s.alvo) && s.alvo.dimension.id === u.dim && distXZ(s.alvo.location, u.p.location) <= 24) {
      s.pos = sobre(s.alvo);
      try {
        if (s.ent?.isValid) s.ent.teleport(s.pos);
      } catch {}
      return true;
    }
    fx(u.p.dimension, "fendas:twinkle", s.pos, { color: NOITE, count: 4, size: 0.1, life: 0.4, radius: 0.3 });
    apaga(s.ent);
    return false;
  });
}

function puxa(u: Uso) {
  if (!u.estrelas.length) return;
  const p = u.p, dim = p.dimension;
  u.destino = aro(p);
  sinalDoGesto(p, "fc_colheita"); // a estrela do aro acende enquanto as outras voltam
  sound(dim, "item.trident.return", p.location, 1, 0.7);
  sound(dim, "block.amethyst_block.resonate", p.location, 1, 1.5);
  for (const s of u.estrelas) {
    s.de = { ...s.pos };
    const v = { x: u.destino.x - s.pos.x, y: u.destino.y - s.pos.y, z: u.destino.z - s.pos.z };
    const L = Math.hypot(v.x, v.y, v.z);
    // o fio de luz mostra por onde a estrela vai passar
    const fio = vfx(dim, "fl_fio", s.pos, v);
    try {
      fio?.setProperty("fendas:inclina", (-Math.atan2(v.y, Math.hypot(v.x, v.z)) * 180) / Math.PI);
      fio?.setProperty("fendas:longe", Math.min(64, L));
    } catch {}
  }
}

/** quem está no trecho a-b do voo de uma estrela */
function noCaminho(u: Uso, a: Vector3, b: Vector3): Entity[] {
  const w = { x: b.x - a.x, z: b.z - a.z };
  const L2 = w.x * w.x + w.z * w.z || 1;
  const m = { x: a.x + w.x / 2, y: (a.y + b.y) / 2 - 1.2, z: a.z + w.z / 2 };
  return enemiesNear(u.p.dimension, m, Math.sqrt(L2) / 2 + 4, u.p).filter((e) => {
    const t = Math.max(0, Math.min(1, ((e.location.x - a.x) * w.x + (e.location.z - a.z) * w.z) / L2));
    const y = a.y + (b.y - a.y) * t;
    return (
      living(e) &&
      Math.hypot(e.location.x - a.x - w.x * t, e.location.z - a.z - w.z * t) <= COLHEITA.trilho &&
      y >= e.location.y - 0.3 &&
      y <= e.location.y + altura(e) + 0.9
    );
  });
}

function voa(u: Uso, i: number) {
  const dim = u.p.dimension, fim = u.destino!;
  // sai devagar e chega com tudo
  const no = (s: Estrela, k: number) => {
    const f = Math.pow(k / COLHEITA.voo, 1.5), de = s.de!;
    return { x: de.x + (fim.x - de.x) * f, y: de.y + (fim.y - de.y) * f, z: de.z + (fim.z - de.z) * f };
  };
  u.estrelas.forEach((s, n) => {
    if (!s.de) return;
    const a = no(s, i - 1), b = no(s, i);
    s.pos = b;
    try {
      if (s.ent?.isValid) s.ent.teleport(b);
    } catch {}
    fx(dim, "fendas:twinkle", a, { color: ESTRELA, count: 3, size: 0.11, life: 0.35, radius: 0.15 });
    const passa = noCaminho(u, a, b);
    // a estrela fere sempre quem a carregava, ao se soltar
    if (i === 1 && living(s.alvo) && !passa.some((e) => e.id === s.id)) passa.push(s.alvo);
    for (const e of passa) {
      const chave = `${n}:${e.id}`;
      if (u.propria.has(chave)) continue; // cada estrela fere uma vez
      u.propria.add(chave);
      const q = u.volta.get(e.id) ?? { e, d: 0, n: 0 };
      q.d = Math.min(COLHEITA.teto, q.d + (e.id === s.id ? COLHEITA.propria : COLHEITA.alheia));
      q.n++;
      u.volta.set(e.id, q);
      fx(dim, "fendas:shards", up(e.location, 1.1), { color: ESTRELA, count: 6, speed: 4, size: 0.09 });
      sound(dim, "random.orb", e.location, 0.35, 1.4 + n * 0.08);
    }
  });
}

function chega(u: Uso) {
  if (!u.estrelas.length) return;
  const p = u.p, dim = p.dimension, q = u.destino!;
  const n = u.estrelas.length;
  for (const s of u.estrelas) apaga(s.ent);
  u.estrelas = [];
  vfx(dim, "fl_colheu", q, rumo(p).dir, { tam: 0.8 + n * 0.08 });
  vfx(dim, "onda_ceu", up(chao(dim, p.location), 0.06), rumo(p).dir, { tam: 0.9 });
  fx(dim, "fendas:burst", q, { color: ESTRELA, count: 10 + n * 4, speed: 7, size: 0.1 });
  flash(dim, q, 15, 7);
  sound(dim, "random.orb", q, 1, 0.5);
  sound(dim, "beacon.power", q, 0.8, 1.7);
  sound(dim, "random.glass", q, 0.6, 0.6);
  // o dano das estrelas sai todo na chegada, num golpe só por alvo (o jogo engoliria golpes seguidos)
  for (const x of u.volta.values()) {
    if (!fere(u, x.e, u.d * x.d, 12, "volta", x.n) || !x.e.isValid) continue;
    vfx(dim, "fl_colheu", up(x.e.location, 1), rumo(p).dir, { tam: 0.45 });
  }
  u.volta.clear();
}

function passoColheita(u: Uso) {
  const p = u.p, dim = p.dimension, k = u.k, C = COLHEITA;
  if (k < C.ceifa && k % 3 === 1) {
    const { dir } = rumo(p);
    const q = em(p.location, -dir.z * 0.8, 1.1, dir.x * 0.8);
    fx(dim, "fendas:converge", q, { color: ESTRELA, radius: 1.4, life: 0.25, count: 16 });
    fx(dim, "fendas:converge", q, { color: NOITE, radius: 2.2, life: 0.3, count: 12 });
    flash(dim, q, 6 + k / 2, 3);
  }
  if (k === C.ceifa) ceifa(u);
  if (k > C.ceifa && k < C.puxa) {
    acompanha(u);
    if (k % 6 === 0 && u.estrelas.length) sound(dim, "block.amethyst_block.resonate", p.location, 0.6, 0.6 + (k - C.ceifa) * 0.05);
  }
  if (k === C.puxa) {
    acompanha(u);
    puxa(u);
  }
  if (u.destino && k > C.puxa && k <= C.puxa + C.voo) voa(u, k - C.puxa);
  if (k === C.puxa + C.voo) chega(u);
}

// ======================= Três Badaladas =======================
/** um tom inteiro abaixo a cada batida */
export const TONS = [0.63, 0.561, 0.5];

function bate(u: Uso, i: number) {
  const p = u.p, dim = p.dimension;
  const dir = rumo(p).dir;
  const pe = chao(dim, em(p.location, dir.x * 0.6, 0, dir.z * 0.6));
  u.centro = { ...p.location };
  const R = BADALADAS.raios[i];
  sinalDoGesto(p, "fc_badaladas"); // o sininho da foice balança
  vfx(dim, "fl_onda", up(chao(dim, u.centro), 0.07), dir, { tam: R / 3 });
  vfx(dim, "fl_sino", up(u.centro, 2.9 + i * 0.25), dir, { tam: 0.75 + i * 0.3 });
  vfx(dim, "fl_batida", up(pe, 0.05), dir, { tam: 0.8 + i * 0.25 });
  if (i === 2) {
    vfx(dim, "onda_ouro", up(chao(dim, u.centro), 0.1), dir, { tam: 1.5 });
    vfx(dim, "pilar_ouro", pe, dir, { tam: 0.7 });
  }
  fx(dim, "fendas:ring", up(u.centro, 0.15), { color: BRONZE, radius: R, count: 24 + i * 12, life: 0.45 });
  fx(dim, "fendas:shards", up(pe, 0.2), { color: POEIRA, count: 10 + i * 8, speed: 4 + i, size: 0.13 });
  flash(dim, up(u.centro, 1), 10 + i * 2, 5);
  sound(dim, "block.bell.hit", p.location, 3, TONS[i]);
  sound(dim, i === 2 ? "mace.heavy_smash_ground" : "mace.smash_ground", pe, 0.7 + i * 0.15, 0.7);
}

function onda(u: Uso, i: number, passo: number) {
  const p = u.p, B = BADALADAS;
  const r = (B.raios[i] * passo) / B.onda;
  const pegos = (u.pegos[i] ??= new Set());
  for (const e of enemiesNear(p.dimension, u.centro, r + 1, p)) {
    if (pegos.has(e.id) || !living(e) || distXZ(e.location, u.centro) > r || Math.abs(e.location.y - u.centro.y) > 2.5) continue;
    pegos.add(e.id);
    if (!fere(u, e, u.d * B.dano[i], B.postura[i], "badalada", i + 1)) continue;
    fx(p.dimension, "fendas:burst", up(e.location, 1), { color: BRONZE, count: 5 + i * 3, speed: 4, size: 0.09 });
  }
}

/** levou um golpe no meio: o sino racha e o resto se perde; a recarga continua valendo */
function racha(u: Uso) {
  const p = u.p, dim = p.dimension;
  encerra(p.id, "golpe");
  vfx(dim, "fl_racha", up(p.location, 2.9), rumo(p).dir, { tam: 1.1 });
  fx(dim, "fendas:shards", up(p.location, 2.9), { color: BRONZE, count: 24, speed: 5, size: 0.14 });
  sound(dim, "block.bell.hit", p.location, 2.5, 0.53); // duas notas que brigam: o sino rachado
  sound(dim, "block.bell.hit", p.location, 2.5, 0.75);
  sound(dim, "random.anvil_break", p.location, 0.8, 0.6);
  sound(dim, "random.glass", p.location, 0.8, 0.5);
}

function passoBadaladas(u: Uso) {
  const p = u.p, k = u.k, B = BADALADAS;
  B.batidas.forEach((t, i) => {
    if (k === t - 8) fx(p.dimension, "fendas:converge", up(p.location, 2.4), { color: BRONZE, radius: 1.6, life: 0.35, count: 18 + i * 8 });
    if (k === t) bate(u, i);
    if (k >= t && k < t + B.onda) onda(u, i, k - t + 1);
  });
  // depois da última onda já se pode andar
  if (k === B.batidas[2] + B.onda) solta(p);
}

// ======================= comum =======================
function passo(id: string) {
  const u = usos.get(id);
  if (!u) return;
  try {
    const motivo = larga(u);
    if (motivo) return encerra(id, motivo);
    u.k++;
    if (u.tec === "ultima_colheita") passoColheita(u);
    else passoBadaladas(u);
    if (u.k >= (u.tec === "ultima_colheita" ? COLHEITA.fim : BADALADAS.fim)) encerra(id, "fim");
  } catch (e) {
    log("foice lendária falhou", String(e));
    encerra(id, "erro");
  }
}

function comeca(p: Player, tec: Uso["tec"], d: number): boolean {
  const item = naMao(p);
  if (!item || usos.has(p.id) || foiceFora.has(p.id)) return false;
  const u: Uso = { p, tec, item, vaga: p.selectedSlotIndex, dim: p.dimension.id, run: 0, k: 0, d, estrelas: [], volta: new Map(), propria: new Set(), pegos: [], centro: p.location };
  usos.set(p.id, u);
  const fim = tec === "ultima_colheita" ? COLHEITA.fim : BADALADAS.fim;
  ocupa(p, fim - 4);
  playAct(p, tec === "ultima_colheita" ? "fc_colheita" : "fc_badaladas");
  if (tec === "ultima_colheita") {
    sound(p.dimension, "block.amethyst_block.resonate", p.location, 1, 0.55);
    sound(p.dimension, "beacon.activate", p.location, 0.4, 1.8);
  } else {
    prende(p);
    sound(p.dimension, "block.bell.hit", p.location, 0.5, 1.2);
  }
  u.run = system.runInterval(() => passo(p.id), 1);
  return true;
}

const def = (id: Uso["tec"], name: string, desc: string, st: number, cd: number) =>
  ABILITIES.set(id, { id, name, desc, st, cd, cast: (p) => comeca(p, id, PROPRIAS[id].base * potencia()) });

def("ultima_colheita", "Última Colheita", "Uma ceifada larga deixa uma estrela em cada inimigo atingido, até oito. Depois de um instante você puxa a foice, e todas voltam juntas para o aro, ferindo quem estiver no caminho.", 46, 460);
def("tres_badaladas", "Três Badaladas", "Você bate o cabo no chão três vezes, parado. Cada badalada abre uma onda maior, e a terceira desequilibra. Se levar um golpe no meio, o sino racha e o resto se perde.", 46, 460);

/** fogo, veneno e afins não são golpe: só interrompe o que alguém ou alguma coisa acertou */
const NAO_E_GOLPE = new Set(["fire", "fireTick", "lava", "wither", "magic", "starve", "drowning", "temperature", "freezing", "suffocation", "contact", "campfire", "soulCampfire", "selfDestruct"]);
world.afterEvents.entityHurt.subscribe((ev) => {
  const u = usos.get(ev.hurtEntity.id);
  if (!u || u.tec !== "tres_badaladas" || u.k >= BADALADAS.batidas[2] || ev.damage <= 0) return;
  if (!ev.damageSource.damagingEntity && NAO_E_GOLPE.has(ev.damageSource.cause)) return;
  racha(u);
});
// esquivar é desistir de propósito
aoEsquivar.push((p) => {
  if (usos.get(p.id)?.tec === "tres_badaladas") encerra(p.id, "esquiva");
});
world.afterEvents.entityDie.subscribe((ev) => void (ev.deadEntity.typeId === "minecraft:player" && encerra(ev.deadEntity.id, "morreu")));
world.afterEvents.playerLeave.subscribe((ev) => encerra(ev.playerId, "saiu"));
world.afterEvents.playerDimensionChange.subscribe((ev) => encerra(ev.player.id, "dimensao"));
// servidor reiniciado ou saída no meio: ninguém fica preso
world.afterEvents.playerSpawn.subscribe((ev) => void (!usos.has(ev.player.id) && solta(ev.player)));
system.run(() => {
  for (const p of world.getAllPlayers()) if (!usos.has(p.id)) solta(p);
});
