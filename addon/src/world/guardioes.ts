/**
 * Guardiões dos lugares de poder que não são magos (0.15.48): a variante de IA do Espectro (Guardião da Tormenta) e da
 * Pranteadora (Guardiã da Sombra). Os inimigos comuns seguem na tabela de world/enemies.ts; aqui só quem tem a marca
 * TAG_GUARDA. O corpo anda pelo script (a navegação do jogo o deixava onde estava), na altura de quem ele persegue.
 * Cada golpe tem uma saída: a garra, recuar ou contornar; o que marca o chão, sair do aro; a lança, o passo de lado.
 * Teste: fendas:simguardioes
 */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { getMarks } from "../combat/combat";
import { launch } from "../combat/projectiles";
import { dealDamage, distXZ, living, log, now, playersNear, rand, sound } from "../core/util";
import { defendeu, golpe } from "../combat/guarda_dados";
import { apaga, vfx } from "../core/vfx";
import { avisoNoChao, clarao, estouro } from "../magia/feiticos";
import { MANTO, freios } from "../magia/freios";
import { viajante } from "../magia/vfx_segue";

export const TAG_GUARDA = "fendas_guarda_lugar";
/** quem luta pelo script já nasce sem alvo próprio: pedir a troca depois às vezes não soltava o alvo que a IA do jogo tinha escolhido */
export const eventoDeGuarda = (kind: string) => (kind === "espectro_vento" || kind === "desbotado_pranteadora" ? "fendas:vira_guarda" : undefined);
/** posto do guardião (Vector3): ele não persegue além da corrente */
export const PROP_POSTO = "fendas:posto";
const CORRENTE = 13;
const AGGRO = 22;
const CADA = 2;

export type Guarda = "tormenta" | "sombra";
export type GolpeGuarda = "garra" | "raio" | "avanco" | "lanca" | "lamento" | "maos";
interface Def {
  /** começa a até isto do alvo (no plano) */
  perto: number;
  /** ticks entre o começo e o dano */
  preparo: number;
  /** escrito; o dmgmul do guardião multiplica */
  dano: number;
  /** raio da área marcada ou alcance do golpe */
  raio: number;
}
export const GOLPES_GUARDA: Record<GolpeGuarda, Def> = {
  garra: { perto: 2.8, preparo: 19, dano: 5.5, raio: 3.5 },
  raio: { perto: 13, preparo: 24, dano: 7, raio: 2 },
  avanco: { perto: 15, preparo: 24, dano: 6, raio: 2.2 },
  lanca: { perto: 13, preparo: 20, dano: 5.5, raio: 0.5 },
  lamento: { perto: 4, preparo: 26, dano: 6.5, raio: 5 },
  maos: { perto: 13, preparo: 22, dano: 5, raio: 1.8 },
};
export const DO_GUARDA: Record<Guarda, GolpeGuarda[]> = { tormenta: ["garra", "raio", "avanco"], sombra: ["lanca", "lamento", "maos"] };

export interface EstadoGuarda {
  fase: "livre" | "preparo" | "golpe" | "volta";
  ate: number;
  inicio: number;
  prox: number;
  quer?: GolpeGuarda;
  querDesde: number;
  ultimo?: GolpeGuarda;
  /** os últimos golpes: o que sumiu deles volta à vez */
  hist: GolpeGuarda[];
  alvo?: string;
  /** ponto travado (área marcada) ou direção travada (garra e lança) */
  ponto: Vector3;
  dir: Vector3;
  marca?: Entity;
}
const estados = new Map<string, EstadoGuarda>();

export function guardaDe(e: Entity): Guarda | undefined {
  try {
    if (!e.hasTag(TAG_GUARDA)) return undefined;
    return e.typeId === "fendas:espectro_vento" ? "tormenta" : e.typeId === "fendas:desbotado_pranteadora" ? "sombra" : undefined;
  } catch {
    return undefined;
  }
}

function acao(e: Entity, v: number) {
  try {
    if (e.getProperty("fendas:acao") !== v) e.setProperty("fendas:acao", v);
  } catch {}
}

const guinada = (d: Vector3) => (Math.atan2(-d.x, d.z) * 180) / Math.PI;
const rumo = (de: Vector3, ate: Vector3): Vector3 => {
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

const VAO = /light_block|fendas:luz_|short_grass|tall_grass|fern|flower|snow_layer|deadbush|leaf_litter|poppy|dandelion/;
function vazio(dim: Dimension, x: number, y: number, z: number): boolean {
  try {
    const b = dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });
    return !!b && (b.isAir || (!b.isLiquid && VAO.test(b.typeId)));
  } catch {
    return false;
  }
}
/** o chão em (x, z) mais próximo da altura de `y`, com vaga para o corpo */
function chaoPerto(dim: Dimension, x: number, y: number, z: number): number | undefined {
  for (let h = Math.floor(y) + 2; h >= Math.floor(y) - 5; h--) if (vazio(dim, x, h, z) && vazio(dim, x, h + 1, z) && !vazio(dim, x, h - 1, z)) return h;
  return undefined;
}

/**
 * Um passo flutuando: `q` blocos na direção `dir` (0 = só acerta a altura), sempre um palmo acima do chão perto do alvo.
 * Também serve ao Espectro comum, que ficava no alto golpeando o ar. false = não há para onde ir.
 */
export function paira(e: Entity, alvo: Entity, dir: Vector3, q: number, olhar: Vector3 = dir): boolean {
  if (freios.preso?.(e)) return false;
  if (freios.pesado?.(e)) q *= 0.4;
  const l = e.location;
  const posto = e.getDynamicProperty(PROP_POSTO) as Vector3 | undefined;
  for (const giro of q ? [0, 0.8, -0.8, 1.6, -1.6] : [0]) {
    const x = l.x + (dir.x * Math.cos(giro) - dir.z * Math.sin(giro)) * q,
      z = l.z + (dir.x * Math.sin(giro) + dir.z * Math.cos(giro)) * q;
    if (posto && Math.hypot(x - posto.x, z - posto.z) > CORRENTE && Math.hypot(x - posto.x, z - posto.z) > Math.hypot(l.x - posto.x, l.z - posto.z)) continue;
    const chao = chaoPerto(e.dimension, x, alvo.location.y, z);
    if (chao === undefined) continue;
    let y = l.y + Math.max(-0.6, Math.min(0.4, chao + 0.15 - l.y));
    if (!vazio(e.dimension, x, y, z) || !vazio(e.dimension, x, y + 1.4, z)) y = chao + 0.15;
    try {
      e.clearVelocity();
    } catch {}
    return e.tryTeleport({ x, y, z }, { rotation: { x: 0, y: guinada(olhar) } });
  }
  return false;
}

const vivo = (p: Player) => living(p as unknown as Entity);
function alvoDe(e: Entity): Player | undefined {
  return playersNear(e.dimension, e.location, AGGRO)
    .filter((p) => vivo(p) && !p.hasTag("fendas_sumido") && !p.hasTag(MANTO) && !freios.naoVe?.(p, e))
    .sort((a, b) => distXZ(a.location, e.location) - distXZ(b.location, e.location))[0];
}
/** fere quem está no círculo; `lento` em ticks */
function area(e: Entity, c: Vector3, r: number, dano: number, lento = 0) {
  for (const p of playersNear(e.dimension, c, r + 4)) {
    if (!vivo(p) || distXZ(p.location, c) > r || Math.abs(p.location.y - c.y) > 3) continue;
    if (dealDamage(p, dano, e, "entityAttack") && lento && !defendeu(p)) p.addEffect("slowness", lento, { amplifier: 1, showParticles: false });
  }
}

function novo(): EstadoGuarda {
  return { fase: "livre", ate: 0, inicio: 0, prox: now() + 20, querDesde: 0, hist: [], ponto: { x: 0, y: 0, z: 0 }, dir: { x: 0, y: 0, z: 1 } };
}
function larga(s: EstadoGuarda) {
  apaga(s.marca);
  s.marca = undefined;
}

export function comecaGolpe(e: Entity, g: GolpeGuarda, alvo: Entity) {
  let s = estados.get(e.id);
  if (!s) estados.set(e.id, (s = novo()));
  const d = GOLPES_GUARDA[g];
  larga(s);
  s.fase = "preparo";
  s.quer = g;
  s.ultimo = g;
  s.hist = [...s.hist, g].slice(-3);
  s.alvo = alvo.id;
  s.inicio = now();
  s.ate = now() + d.preparo;
  s.dir = rumo(e.location, alvo.location);
  s.ponto = { ...alvo.location };
  vira(e, s.dir);
  const dim = e.dimension;
  const peito = { ...e.location, y: e.location.y + 1.2 };
  if (g === "avanco") {
    acao(e, 3); // dissolve
    vfx(dim, "gd_veu", e.location, s.dir, { tam: 0.8 });
    sound(dim, "mob.endermen.portal", e.location, 1, 0.8);
    return;
  }
  acao(e, 1);
  if (g === "garra") sound(dim, "mob.vex.charge", e.location, 1, 0.7);
  else if (g === "raio") {
    s.marca = avisoNoChao(dim, s.ponto, "raio", d.raio);
    clarao(dim, { ...peito, y: peito.y + 1 }, "raio", 0.9);
    sound(dim, "block.amethyst_block.chime", s.ponto, 1.5, 0.6);
  } else if (g === "lanca") {
    clarao(dim, { ...peito, y: peito.y + 1.2 }, "sombra", 0.9);
    sound(dim, "mob.evocation_illager.prepare_attack", e.location, 1, 1.3);
  } else if (g === "lamento") {
    s.ponto = { ...e.location };
    s.marca = avisoNoChao(dim, s.ponto, "sombra", d.raio);
    sound(dim, "mob.ghast.moan", e.location, 1, 1.2);
  } else {
    s.marca = avisoNoChao(dim, s.ponto, "sombra", d.raio);
    sound(dim, "mob.evocation_illager.prepare_wololo", s.ponto, 1, 0.7);
  }
}

/** o instante do dano */
function golpeia(e: Entity, s: EstadoGuarda) {
  const g = s.quer!;
  const d = GOLPES_GUARDA[g];
  const dim = e.dimension;
  const peito = { ...e.location, y: e.location.y + 1.3 };
  larga(s);
  if (g === "garra") {
    acao(e, 2);
    vira(e, s.dir);
    vfx(dim, "corte_espectro", { x: e.location.x + s.dir.x * 0.6, y: e.location.y + 1, z: e.location.z + s.dir.z * 0.6 }, s.dir, { tam: 1.1 });
    sound(dim, "mob.vex.hurt", e.location, 1, 0.7);
    for (const p of playersNear(dim, e.location, d.raio + 3)) {
      const q = rumo(e.location, p.location);
      const perto = distXZ(p.location, e.location);
      if (!vivo(p) || perto > d.raio || Math.abs(p.location.y - e.location.y) > 2.5 || (perto > 1 && q.x * s.dir.x + q.z * s.dir.z < 0.3)) continue;
      if (dealDamage(p, d.dano, e, "entityAttack")) estouro(dim, { ...p.location, y: p.location.y + 1 }, "vento", 0.6);
    }
  } else if (g === "raio") {
    acao(e, 2);
    vfx(dim, "relampago", s.ponto, s.dir, {});
    estouro(dim, { ...s.ponto, y: s.ponto.y + 0.8 }, "raio", 1.3);
    sound(dim, "ambient.weather.lightning.impact", s.ponto, 1, 1.2);
    area(e, s.ponto, d.raio, d.dano);
  } else if (g === "avanco") {
    // reaparece junto da marca, do lado de onde veio
    const volta = rumo(s.ponto, e.location);
    const y = chaoPerto(dim, s.ponto.x + volta.x, s.ponto.y, s.ponto.z + volta.z);
    const onde = y === undefined ? { ...s.ponto } : { x: s.ponto.x + volta.x, y: y + 0.15, z: s.ponto.z + volta.z };
    e.tryTeleport(onde, { rotation: { x: 0, y: guinada(rumo(onde, s.ponto)) } });
    acao(e, 4); // reform
    vfx(dim, "onda_espectro", s.ponto, s.dir, { tam: 0.55 });
    vfx(dim, "gd_veu", onde, s.dir, { tam: 0.8 });
    sound(dim, "mob.endermen.portal", onde, 1, 1.4);
    area(e, s.ponto, d.raio, d.dano);
  } else if (g === "lanca") {
    acao(e, 2);
    const de = { x: peito.x + s.dir.x * 0.6, y: peito.y, z: peito.z + s.dir.z * 0.6 };
    const to = { x: s.ponto.x - de.x, y: s.ponto.y + 0.9 - de.y, z: s.ponto.z - de.z };
    const L = Math.hypot(to.x, to.y, to.z) || 1;
    const vel = { x: (to.x / L) * 0.75, y: (to.y / L) * 0.75, z: (to.z / L) * 0.75 };
    clarao(dim, de, "sombra", 1.3);
    sound(dim, "mob.ghast.fireball", e.location, 1, 1.5);
    const leva = viajante(dim, "gd_lanca", de, vel, 1);
    launch({ dim, pos: de, vel, owner: e, ttl: 26, radius: 0.5, particle: "", trail: leva, hits: "jogadores", onHit: (pos, t) => {
      estouro(dim, pos, "sombra", 0.8);
      if (t && living(e)) golpe("vigia:lanca", () => dealDamage(t, d.dano, e, "projectile"));
    } });
  } else if (g === "lamento") {
    acao(e, 2);
    vfx(dim, "gd_onda_sombra", { ...s.ponto, y: s.ponto.y + 0.1 }, s.dir, { tam: d.raio / 4 });
    clarao(dim, peito, "sombra", 1.6);
    sound(dim, "mob.ghast.scream", e.location, 1, 0.8);
    area(e, s.ponto, d.raio, d.dano);
  } else {
    acao(e, 2);
    vfx(dim, "gd_maos", s.ponto, s.dir, { tam: 1.4 });
    sound(dim, "mob.evocation_fangs.attack", s.ponto, 1, 0.8);
    area(e, s.ponto, d.raio, d.dano, 40);
  }
}

function passo(e: Entity, tipo: Guarda) {
  let s = estados.get(e.id);
  if (!s) {
    estados.set(e.id, (s = novo()));
    acao(e, 0);
    // sem alvo próprio: a IA do jogo virava o corpo para o lado enquanto o script o virava para o jogador
    try {
      e.triggerEvent("fendas:vira_guarda");
    } catch {}
  }
  const t = now();
  // quem anda é o script: a IA do jogo não puxa o corpo para outro lado
  e.addEffect("slowness", 10, { amplifier: 9, showParticles: false });
  if (getMarks(e).stunUntil > t || freios.distraido?.(e)) {
    if (s.fase !== "livre") {
      larga(s);
      s.fase = "livre";
      s.quer = undefined;
      acao(e, 0);
    }
    s.prox = Math.max(s.prox, t + 10);
    return;
  }
  const alvo = s.alvo ? world.getEntity(s.alvo) : undefined;
  if (s.fase === "preparo") {
    const g = s.quer!;
    // a garra e a lança acompanham até perto do fim; dali em diante a saída vale
    if ((g === "garra" || g === "lanca") && s.ate - t > 6 && alvo && living(alvo)) {
      s.dir = rumo(e.location, alvo.location);
      s.ponto = { ...alvo.location };
      vira(e, s.dir);
    }
    if (g === "avanco" && !s.marca && t - s.inicio >= 8) {
      if (alvo && living(alvo)) s.ponto = { ...alvo.location };
      s.marca = avisoNoChao(e.dimension, s.ponto, "vento", GOLPES_GUARDA.avanco.raio);
      // o aviso dura o resto do preparo, contado daqui
      s.ate = t + GOLPES_GUARDA.avanco.preparo - 8;
      sound(e.dimension, "mob.vex.charge", s.ponto, 1, 1.3);
    }
    if (t < s.ate) return;
    golpe(`vigia:${s.quer}`, () => golpeia(e, s));
    s.fase = "golpe";
    s.ate = t + 6;
    return;
  }
  if (s.fase === "golpe") {
    if (t < s.ate) return;
    s.fase = "volta";
    s.ate = t + (tipo === "sombra" ? 12 : 8);
    acao(e, tipo === "sombra" ? 3 : 0);
    e.setDynamicProperty("fendas:vulneravel", true);
    return;
  }
  if (s.fase === "volta") {
    if (t < s.ate) return;
    s.fase = "livre";
    s.quer = undefined;
    s.prox = t + rand.int(14, 20);
    acao(e, 0);
    e.setDynamicProperty("fendas:vulneravel", false);
    return;
  }

  const p = alvoDe(e);
  if (!p) return;
  s.alvo = p.id;
  const d = distXZ(p.location, e.location);
  const para = rumo(e.location, p.location);
  const mudo = freios.calado?.(e) === "mudo";
  if (!s.quer) {
    const podem = DO_GUARDA[tipo].filter((g) => g !== s!.ultimo && (!mudo || g === "garra"));
    // quem não saiu nos três últimos passa na frente: nenhum golpe some da luta
    const esquecidos = s.hist.length >= 2 ? podem.filter((g) => !s!.hist.includes(g)) : [];
    const de = esquecidos.length ? esquecidos : podem;
    if (de.length) s.quer = de[rand.int(0, de.length - 1)];
    else if (mudo && tipo === "tormenta") s.quer = "garra";
    s.querDesde = t;
  }
  const q = s.quer;
  const alcanca = !!q && d <= GOLPES_GUARDA[q].perto && (q !== "garra" || Math.abs(p.location.y - e.location.y) <= 1.8);
  if (alcanca && t >= s.prox && !(mudo && q !== "garra")) return comecaGolpe(e, q!, p);
  // não chegou a tempo (parede, alvo no alto): troca pelo golpe de longe
  if (q && !alcanca && t - s.querDesde > 80) {
    s.quer = tipo === "tormenta" ? "raio" : "maos";
    s.querDesde = t;
  }
  let vai = 0;
  let dir = para;
  if (tipo === "tormenta") vai = d > 2.3 ? 0.45 : 0;
  else if (q === "lamento") vai = d > 3 ? 0.35 : 0;
  else if (d > 10) vai = 0.3;
  else if (d < 3.5) (vai = 0.15), (dir = { x: -para.x, y: 0, z: -para.z });
  if (!paira(e, p, dir, vai, para)) vira(e, para);
}

export function passoDosGuardas() {
  const vistos = new Set<string>();
  for (const e of world.getDimension("overworld").getEntities({ tags: [TAG_GUARDA] })) {
    const tipo = guardaDe(e);
    if (!tipo || !living(e) || e.getDynamicProperty("fendas:morrendo")) continue;
    vistos.add(e.id);
    try {
      passo(e, tipo);
    } catch (err) {
      log("guardiões: passo falhou", tipo, String(err));
    }
  }
  for (const [id, s] of estados) {
    if (vistos.has(id)) continue;
    larga(s);
    estados.delete(id);
  }
}

export const guardasTeste = { estados, parado: false };

export function startGuardioes() {
  system.runInterval(() => void (guardasTeste.parado || passoDosGuardas()), CADA);
}
