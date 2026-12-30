/**
 * Luta do Guardião de Gelo (chefe elite), pelas regras de docs/CHEFES.md: lento, imenso, e o chão é dele.
 * Fase 1, "você respeita o peso?": esmagada com onda de cristais, varrida rasteira, sopro em cone e bloco de gelo em quem foge.
 * Fase 2 (60%), "onde você pisa?": o chão congela em anéis, sempre com um anel seguro ao alcance; deslize que, na parede, o atordoa.
 * Fase 3 (30%), "o gelo aguenta?": a couraça racha, anéis alternados em sequência e pisões em cadeia.
 * A primeira parte do arquivo é a base das lutas roteirizadas, usada também por devorador.ts.
 */
import { MAX_TICKS, marca, solta } from "../magia/duelo";
import { aponta, move, tira } from "../magia/efeitos";
import { addPostureExt, posturaBase } from "../combat/combat";
import { Block, Dimension, Entity, Player, Vector3, system } from "@minecraft/server";
import { chao, empurra } from "../classes/golpe_util";
import { cinzasTeste } from "../classes/cinzas2";
import { getMarks, hurtHooks } from "../combat/combat";
import { getRT } from "../combat/state";
import { RGBA, add, dealDamage, distXZ, fx, health, living, log, mul, norm, now, playersNear, rand, showTitle, sound, sub, up } from "../core/util";
import { defendeu, golpe } from "../combat/guarda_dados";
import { Vfx, vfx } from "../core/vfx";
import { VFX_DURA } from "../core/vfx_dados";
import { alvoDaVez, esqueceChefe } from "./coop";
import { antiaereo } from "./antiaereo";

// ================================ base das lutas ================================
export const CEU: Vector3 = { x: 0, y: 0, z: 1 };
const BAIXO: Vector3 = { x: 0, y: -1, z: 0 };
const MAX_EFEITOS = 16;
export interface Base {
  e: Entity;
  quem: string; // nome nos logs
  fase: number;
  casa: Vector3; // onde a luta começou
  dir: Vector3; // direção travada: a IA do jogo gira o corpo no meio do golpe
  vez: number; // muda a cada golpe: passos antigos deixam de valer
  ocupadoAte: number;
  livreEm: number;
  golpe?: string;
  ultimo?: string;
  alvo?: string;
  recarga: Record<string, number>;
  vistoEm: number;
  apresentado?: boolean;
  aberto?: boolean;
  bruto: Map<string, number>; // jogador -> quando levou o último golpe
  feitos: string[]; // o que aconteceu, para o teste
  aoCancelar?: () => void;
}
export const conta = (L: Base, s: string) => void (L.feitos.length < 800 && L.feitos.push(s));
const reclamou = new Set<string>();
export function umaVez(chave: string, ...m: unknown[]) {
  if (reclamou.has(chave)) return;
  reclamou.add(chave);
  log("chefe:", chave, ...m.map(String));
}
/** os clipes são de outra equipe: enquanto a entidade não aceitar o número, volta à pose parada */
export function setAcao(e: Entity, n: number) {
  try {
    e.setProperty("fendas:acao", n);
  } catch (x) {
    umaVez(`${e.typeId}: ação ${n} recusada pela entidade`, x);
    try {
      e.setProperty("fendas:acao", 0);
    } catch (y) {
      umaVez("ação 0 recusada", y);
    }
  }
}
export const efeitos = { vivos: 0, maxVivos: 0 };
/** efeito em malha, com o teto de 16 vivos */
export function ef(dim: Dimension, qual: Vfx, pos: Vector3, dir: Vector3 = CEU, o: { rola?: number; tam?: number } = {}): Entity | undefined {
  if (efeitos.vivos >= MAX_EFEITOS) return undefined;
  const m = vfx(dim, qual, pos, dir, o);
  if (m) {
    efeitos.maxVivos = Math.max(efeitos.maxVivos, ++efeitos.vivos);
    system.runTimeout(() => efeitos.vivos--, VFX_DURA[qual] + 2);
  }
  return m;
}
export const alvos = (e: Entity, r: number): Player[] => playersNear(e.dimension, e.location, r).filter((p) => living(p));
export const porDistancia = (e: Entity, ps: Player[]) => ps.sort((a, b) => distXZ(a.location, e.location) - distXZ(b.location, e.location));
export const rumo = (a: Vector3, b: Vector3): Vector3 => norm({ x: b.x - a.x, y: 0, z: b.z - a.z });
export const guinada = (d: Vector3) => ({ x: 0, y: (Math.atan2(-d.x, d.z) * 180) / Math.PI });
export const vira = (L: Base, d: Vector3) => L.e.setRotation(guinada((L.dir = d)));
export const trava = (L: Base) => (L.e.setRotation(guinada(L.dir)), L.dir);
export const parado = (e: Entity, t: number) => e.addEffect("slowness", Math.max(1, Math.round(t)), { amplifier: 9, showParticles: false });
export const aviso = (ps: Player[], titulo: string, subtitulo: string) => {
  for (const p of ps) showTitle(p, titulo, { subtitle: subtitulo, fadeInDuration: 6, stayDuration: 40, fadeOutDuration: 12 });
};

/** bloco de luz dos clarões não é parede nem chão */
const vago = (b?: Block) => !!b && (b.isAir || /^(fendas:luz_|minecraft:light_block)/.test(b.typeId));
/** ar ou mato: dá para estar dentro */
export const passa = (b?: Block) => !!b && (vago(b) || /(short_grass|tall_grass|fern|snow_layer|flower|dandelion|poppy|bush|vine|mushroom|orchid|allium|tulip|daisy|cornflower|lily_of|azure)/.test(b.typeId));
/** nada sólido entre os dois pontos */
export function livre(dim: Dimension, a: Vector3, b: Vector3): boolean {
  try {
    const d = sub(b, a);
    const l = Math.hypot(d.x, d.y, d.z);
    if (l < 0.1) return true;
    const h = dim.getBlockFromRay(a, norm(d), { maxDistance: Math.max(1, l), includePassableBlocks: false, includeLiquidBlocks: false });
    if (!h || vago(h.block)) return true;
    // o raio não mede menos de 1 bloco: confere se a parede está mesmo antes do destino
    const c = add(h.block.location, h.faceLocation);
    return Math.hypot(c.x - a.x, c.y - a.y, c.z - a.z) > l;
  } catch (x) {
    umaVez("raio falhou", x);
    return false;
  }
}
/** onde um corpo cabe na coluna de `q`: piso sólido a no máximo 1,6 de `refY` e três blocos livres. Vê os blocos reais. */
export function lugar(dim: Dimension, q: Vector3, refY: number): Vector3 | undefined {
  try {
    const x = Math.floor(q.x) + 0.5;
    const z = Math.floor(q.z) + 0.5;
    const h = dim.getBlockFromRay({ x, y: refY + 1.5, z }, BAIXO, { maxDistance: 5, includePassableBlocks: false, includeLiquidBlocks: true });
    if (!h || h.block.isLiquid || vago(h.block)) return undefined;
    const y = h.block.location.y + 1;
    if (Math.abs(y - refY) > 1.6) return undefined;
    for (let k = 0; k < 3; k++) if (!passa(dim.getBlock({ x, y: y + k, z }))) return undefined;
    return { x, y, z };
  } catch (x) {
    umaVez("busca de chão falhou (pedaço do mundo descarregado?)", x);
    return undefined;
  }
}
/** pés no chão (quem pula passa por cima dos golpes rasteiros) */
export function noChao(dim: Dimension, p: Player): boolean {
  return p.location.y - chao(dim, p.location).y < 0.45;
}

/** passo da linha do tempo do golpe atual; morre se o golpe mudar, o chefe cair ou a postura quebrar */
export function em(L: Base, t: number, f: () => void) {
  const v = L.vez;
  system.runTimeout(() => {
    if (L.vez !== v || !living(L.e)) return;
    if (now() < getMarks(L.e).stunUntil) return cancela(L);
    try {
      f();
    } catch (x) {
      log(`${L.quem}: passo falhou`, String(x), (x as Error).stack ?? "");
      cancela(L);
    }
  }, Math.max(1, Math.round(t)));
}
export function cancela(L: Base) {
  L.vez++;
  L.aberto = false;
  L.golpe = undefined;
  L.ocupadoAte = 0;
  L.livreEm = Math.max(now() + 10, getMarks(L.e).stunUntil);
  L.aoCancelar?.();
  setAcao(L.e, 0);
}
/** acompanha o alvo de t0 até `antes` ticks antes do golpe (no instante `bate`) e trava */
export function mira(L: Base, alvo: Player, t0: number, bate: number, antes: number, guarda?: (q: Vector3) => void) {
  for (let t = t0 + 1; t <= bate - antes; t++)
    em(L, t, () => {
      if (!living(alvo)) return;
      vira(L, rumo(L.e.location, alvo.location));
      guarda?.({ ...alvo.location });
    });
}
/** fim de golpe: a brecha do jogador. `t` = quando começa; `acao` = pose da brecha */
export function fecha(L: Base, t: number, brecha: number, acao: number) {
  em(L, t, () => {
    setAcao(L.e, acao);
    L.aberto = true;
    conta(L, "brecha");
    parado(L.e, brecha);
  });
  em(L, t + brecha, () => {
    L.aberto = false;
    L.golpe = undefined;
    setAcao(L.e, 0);
  });
  L.ocupadoAte = now() + t + brecha;
  L.livreEm = L.ocupadoAte + (L.fase >= 2 ? 4 : L.fase === 1 ? 8 : 12);
}
export const safou = (p: Player) => now() < getRT(p).dodgeUntil || now() < (cinzasTeste.espera.get(p.id)?.ate ?? 0);
export function acerta(L: Base, p: Player, d: number, dir: Vector3, forca: number, alto: number, oque: string, cor: RGBA, depois?: () => void) {
  // o jogo descarta o dano que chega menos de meio segundo depois do anterior: o golpe espera a vez dele
  const t = now();
  const vez = Math.max(t, (L.bruto.get(p.id) ?? -99) + 10);
  if (vez - t > 9 || safou(p)) return;
  L.bruto.set(p.id, vez);
  const v = L.vez;
  const bate = () => {
    if (!living(p)) return;
    // o jogo responde "acertou" mesmo quando a esquiva cancela: quem se safou não é empurrado nem preso
    const saiu = safou(p);
    if (!golpe("guardiao:" + oque, () => dealDamage(p, d, living(L.e) ? L.e : undefined, "entityAttack")) || saiu || defendeu(p)) return;
    conta(L, "acerto:" + oque);
    if (forca || alto) empurra(p, dir, forca, alto);
    fx(p.dimension, "fendas:burst", up(p.location, 1), { color: cor, count: 8, speed: 4, size: 0.08 });
    depois?.();
  };
  if (vez === t) bate();
  else system.runTimeout(() => L.vez === v && bate(), vez - t);
}
/** quem está no leque à frente, sem parede no meio; `abre` é o cosseno mínimo, `colado` conta de qualquer lado */
export function noLeque(e: Entity, d: Vector3, alcance: number, abre: number, colado: number): Player[] {
  return alvos(e, alcance + 1).filter((p) => {
    const r = rumo(e.location, p.location);
    const l = distXZ(p.location, e.location);
    if (l > alcance || Math.abs(p.location.y - e.location.y) > 2.5) return false;
    if (l > colado && r.x * d.x + r.z * d.z < abre) return false;
    return livre(e.dimension, up(e.location, 1.5), up(p.location, 1));
  });
}
/** distância ao longo da linha e afastamento lateral dela */
export function naLinha(o: Vector3, d: Vector3, q: Vector3) {
  const x = q.x - o.x;
  const z = q.z - o.z;
  return { frente: x * d.x + z * d.z, lado: Math.abs(x * d.z - z * d.x) };
}
/** projétil: voa em linha, para na parede; a malha é levada pelo script */
export function voo(L: Base, de: Vector3, dir: Vector3, o: { vel: number; dano: number; oque: string; malha: Vfx; cor: RGBA; tam?: number; alcance?: number }) {
  const dim = L.e.dimension;
  let pos = de;
  let andou = 0;
  const bola = ef(dim, o.malha, de, dir, { tam: o.tam });
  try {
    bola?.setProperty("fendas:inclina", (-Math.atan2(dir.y, Math.hypot(dir.x, dir.z)) * 180) / Math.PI);
  } catch (x) {
    umaVez("inclinar o projétil falhou", x);
  }
  const fim = () => {
    system.clearRun(id);
    try {
      if (bola?.isValid) bola.remove();
    } catch (x) {
      umaVez("remover projétil falhou", x);
    }
  };
  const id = system.runInterval(() => {
    try {
      andou += o.vel;
      if (!L.e.isValid || andou > (o.alcance ?? 24)) return fim();
      const q = add(pos, mul(dir, o.vel));
      for (const f of [0.34, 0.67, 1]) {
        const m = add(pos, mul(dir, o.vel * f));
        if (!livre(dim, pos, m)) return fim();
        const p = playersNear(dim, up(m, -1), 2.4).find((x) => living(x) && distXZ(x.location, m) < 0.85 && m.y > x.location.y - 0.3 && m.y < x.location.y + 2.2);
        if (p) {
          acerta(L, p, o.dano, dir, 0.5, 0.2, o.oque, o.cor);
          return fim();
        }
      }
      pos = q;
      if (bola?.isValid) bola.teleport(q);
      fx(dim, "fendas:streak", q, { color: o.cor, dir, radius: 1, size: 0.1, life: 0.2 });
    } catch (x) {
      log(`${L.quem}: projétil falhou`, o.oque, String(x));
      fim();
    }
  }, 1);
}

/** começo comum de cada passo: cria o estado, recomeça quando ninguém sobrou de pé. Devolve o alvo mais perto. */
export function abre<L extends Base>(mapa: Map<string, L>, e: Entity, cria: (b: Base) => L, feitos: string[], quem: string): { L: L; alvo: Player } | undefined {
  let L = mapa.get(e.id);
  const alvo = porDistancia(e, alvos(e, 28))[0];
  if (!L) {
    if (!alvo) return;
    mapa.set(e.id, (L = cria({ e, quem, fase: 0, casa: chao(e.dimension, e.location), dir: CEU, vez: 0, ocupadoAte: 0, livreEm: 0, recarga: {}, vistoEm: now(), bruto: new Map(), feitos })));
    setAcao(e, 0); // o mundo pode ter recarregado no meio de um golpe
  }
  const t = now();
  const sozinho = t - L.vistoEm > 200; // antes de atualizar: quem volta depois também o pega inteiro
  if (alvo) L.vistoEm = t;
  if (sozinho) {
    conta(L, "recomeça");
    cancela(L);
    mapa.delete(e.id);
    esqueceChefe(e.id);
    health(e)?.resetToMaxValue();
    e.teleport(L.casa);
    return;
  }
  if (!alvo) return;
  return { L, alvo };
}
/** sorteia um golpe; repetir o último é raro */
export function sorteia(L: Base, op: [string, number][]): string | undefined {
  const pesos = op.filter(([g]) => now() >= (L.recarga[g] ?? 0)).map(([g, w]) => [g, g === L.ultimo ? w * 0.3 : w] as [string, number]);
  let s = rand.next() * pesos.reduce((a, x) => a + x[1], 0);
  for (const [g, w] of pesos) if ((s -= w) <= 0) return g;
  return undefined;
}

// ================================ o Guardião ================================
const GELO: RGBA = [0.7, 0.93, 1, 1];
const NEVE: RGBA = [0.93, 0.98, 1, 0.9];
const FUNDO: RGBA = [0.25, 0.55, 0.85, 0.9];
/** dano antes dos multiplicadores: leve 8, forte 12, no máximo 14 */
export const DANO = { esmaga: 12, onda: 12, varre: 12, sopro: 8, estilhaco: 8, aneis: 12, desliza: 14, pisao: 12 };
/** faixas dos anéis, a partir do centro do Guardião; além da última é seguro */
export const ANEIS: [number, number][] = [[0, 3.5], [3.5, 7], [7, 11.5]];
export const AVISO_ANEL = [30, 30, 26]; // ticks de cristal crescendo, por fase
const ATORDOADO = 60; // 3 s depois de bater na parede

export type Golpe = "esmaga" | "varre" | "sopro" | "estilhaco" | "aneis" | "desliza" | "pisao";
export interface Luta extends Base {
  /** golpes seguidos dados de longe */
  longe?: number;
  /** o próximo passo é ir atrás do jogador, e não atacar */
  vaiCacar?: boolean;
  /** até quando caminha atrás do jogador */
  caca?: number;
  /** anel em andamento, para o teste */
  anel?: { centro: Vector3; seguro: number; estoura: number };
}
const lutas = new Map<string, Luta>();
export const guaTeste = { lutas, feitos: [] as string[], pausa: false };

/** esmaga o que está na frente e manda uma onda reta de cristais: saia para o lado */
function esmaga(L: Luta, alvo: Player) {
  const e = L.e;
  em(L, 1, () => {
    setAcao(e, 6);
    parado(e, 34);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.ravager.roar", e.location, 0.7, 0.7);
  });
  mira(L, alvo, 1, 21, 8);
  em(L, 19, () => (setAcao(e, 7), void trava(L)));
  const ja = new Set<string>();
  let parou = false;
  let ponta = { ...e.location };
  em(L, 22, () => {
    const d = trava(L);
    ponta = chao(e.dimension, e.location);
    conta(L, "solta:esmaga");
    sound(e.dimension, "random.explode", e.location, 0.7, 0.8);
    ef(e.dimension, "gua_onda", up(add(e.location, mul(d, 2)), 0.1), CEU, { tam: 0.8 });
    for (const p of noLeque(e, d, 3.4, 0.45, 1)) {
      ja.add(p.id);
      acerta(L, p, DANO.esmaga, d, 0.9, 0.35, "esmaga", GELO);
    }
  });
  for (let k = 1; k <= 11; k++)
    em(L, 22 + k, () => {
      if (parou) return;
      const prox = chao(e.dimension, add(ponta, L.dir));
      if (Math.abs(prox.y - ponta.y) > 1.6 || !livre(e.dimension, up(ponta, 0.8), up(prox, 0.8))) return void (parou = true);
      ponta = prox;
      if (k > 1 && k % 2 === 0) ef(e.dimension, "gua_cristal", ponta, L.dir, { tam: 1 });
      fx(e.dimension, "fendas:shards", up(ponta, 0.4), { color: GELO, count: 8, speed: 3, size: 0.12 });
      sound(e.dimension, "random.glass", ponta, 0.5, 0.7 + k * 0.05);
      for (const p of playersNear(e.dimension, ponta, 2.5)) {
        if (!living(p) || ja.has(p.id) || distXZ(p.location, ponta) > 1.15 || Math.abs(p.location.y - ponta.y) > 1.6) continue;
        ja.add(p.id);
        acerta(L, p, DANO.onda, L.dir, 0.4, 0.45, "esmaga", GELO);
      }
    });
  fecha(L, 36, 30, 15);
}
/** varrida rasteira: pule ou recue */
function varre(L: Luta, alvo: Player) {
  const e = L.e;
  em(L, 1, () => {
    setAcao(e, 8);
    parado(e, 22);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.ravager.ambient", e.location, 1, 0.7);
  });
  mira(L, alvo, 1, 17, 8);
  em(L, 15, () => (setAcao(e, 9), void trava(L)));
  em(L, 18, () => {
    const d = trava(L);
    ef(e.dimension, "gua_varre", up(add(e.location, mul(d, 1.5)), 0.4), d, { tam: 2 });
    sound(e.dimension, "item.trident.riptide_1", e.location, 1, 0.6);
    conta(L, "solta:varre");
    for (const p of noLeque(e, d, 4.5, -0.5, 1.6)) if (noChao(e.dimension, p)) acerta(L, p, DANO.varre, rumo(e.location, p.location), 1.1, 0.35, "varre", NEVE);
  });
  fecha(L, 27, 24, 15);
}
/** um feixe de mago de frente para o sopro: os dois travam no ar até alguém ceder (magia/duelo.ts) */
export const FORCA_SOPRO = 1;
function duela(L: Luta, d: Vector3): boolean {
  const e = L.e;
  const boca = up(add(e.location, mul(d, 0.8)), 1.5);
  let acabou = false;
  const fim = (venceu: boolean) => {
    acabou = true;
    conta(L, venceu ? "duelo:venceu" : "duelo:perdeu");
    if (venceu) {
      for (const p of noLeque(e, d, 9, 0.82, 1)) acerta(L, p, DANO.sopro, d, 0.3, 0.1, "sopro", GELO);
    } else addPostureExt(e, posturaBase(e) / 5);
    fecha(L, 1, venceu ? 20 : 50, 5);
  };
  const feixe = () => marca({ chave: e.id, dim: e.dimension, boca, dir: d, longe: 8, forca: FORCA_SOPRO + L.fase * 0.1, inimigo: true, porte: 1, fim });
  const q0 = feixe();
  if (!q0) {
    solta(e.id);
    return false;
  }
  conta(L, "duelo");
  L.vez++; // o resto do sopro espera o duelo
  const vez = L.vez;
  L.ocupadoAte = now() + MAX_TICKS + 40;
  L.livreEm = L.ocupadoAte;
  const alcance = (q: Vector3) => Math.max(0.5, Math.hypot(q.x - boca.x, q.y - boca.y, q.z - boca.z));
  const arte = aponta(e.dimension, "mg_jato_gelo", boca, d, alcance(q0));
  const id = system.runInterval(() => {
    const valendo = !acabou && L.vez === vez && living(e);
    const q = valendo ? feixe() : undefined;
    if (q) {
      parado(e, 5);
      trava(L);
      return move(arte, boca, rumo(boca, q), alcance(q));
    }
    system.clearRun(id);
    tira(arte);
    solta(e.id);
    // o rival largou o feixe no meio: o sopro passa
    if (valendo) fim(true);
  }, 1);
  return true;
}
/** sopro em cone: saia da frente */
function sopro(L: Luta, alvo: Player) {
  const e = L.e;
  em(L, 1, () => {
    setAcao(e, 1);
    parado(e, 30);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.polarbear.warning", e.location, 1, 0.6);
  });
  for (const t of [4, 9, 14]) em(L, t, () => fx(e.dimension, "fendas:converge", up(add(e.location, mul(L.dir, 1)), 2.4), { color: GELO, count: 12, radius: 1 }));
  mira(L, alvo, 1, 22, 9);
  em(L, 21, () => (setAcao(e, 2), void trava(L)));
  const ja = new Set<string>();
  for (const t of [22, 25, 28])
    em(L, t, () => {
      const d = trava(L);
      if (t === 22 && duela(L, d)) return;
      if (t === 22) {
        ef(e.dimension, "gua_sopro", up(add(e.location, mul(d, 0.8)), 1.5), d, { tam: 1 });
        sound(e.dimension, "mob.snowgolem.shoot", e.location, 1, 0.5);
        conta(L, "solta:sopro");
      }
      for (const k of [2, 4, 6]) fx(e.dimension, "fendas:burst", up(add(e.location, mul(d, k)), 1.2), { color: NEVE, count: 8, speed: 3, size: 0.14 });
      for (const p of noLeque(e, d, 7, 0.82, 1)) {
        if (ja.has(p.id)) continue;
        ja.add(p.id);
        acerta(L, p, DANO.sopro, d, 0.3, 0.1, "sopro", GELO, () => void p.addEffect("slowness", 30, { amplifier: 2, showParticles: false }));
      }
    });
  fecha(L, 30, 30, 5);
}
/** bloco de gelo em quem foge: ande de lado */
function estilhaco(L: Luta, alvo: Player) {
  const e = L.e;
  let para = { ...alvo.location };
  em(L, 1, () => {
    setAcao(e, 16);
    parado(e, 24);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "random.glass", e.location, 1, 0.4);
    fx(e.dimension, "fendas:converge", up(e.location, 3.2), { color: GELO, count: 16, radius: 1.2 });
  });
  mira(L, alvo, 1, 19, 7, (q) => (para = q));
  em(L, 15, () => setAcao(e, 17));
  em(L, 19, () => {
    const d = trava(L);
    const de = add(up(e.location, 2), mul(d, 1));
    sound(e.dimension, "item.trident.throw", de, 1, 0.5);
    conta(L, "solta:estilhaco");
    voo(L, de, norm(sub(up(para, 1), de)), { vel: 0.8, dano: DANO.estilhaco, oque: "estilhaco", malha: "gua_bloco", cor: GELO, tam: 1.3 });
  });
  fecha(L, 24, 20, 15);
}

// ---------------- anéis ----------------
/** quanto a pessoa precisa andar para estar dentro da faixa `k` */
export function ateOAnel(d: number, k: number): number {
  const [a, b] = ANEIS[k];
  if (d > ANEIS[ANEIS.length - 1][1] + 0.35) return 0; // fora de tudo
  if (d >= a && d < b) return 0;
  return d < a ? a - d + 0.6 : d - b + 0.6;
}
/** há lugar de pé na faixa, perto da pessoa e sem parede no meio */
export function refugio(dim: Dimension, c: Vector3, p: Vector3, k: number): Vector3 | undefined {
  const [a, b] = ANEIS[k];
  const d = distXZ(p, c);
  const raio = Math.max(a ? a + 0.7 : 1.4, Math.min(b - 0.7, d));
  const ang = d > 0.1 ? Math.atan2(p.z - c.z, p.x - c.x) : 0;
  for (const desvio of [0, 0.4, -0.4, 0.8, -0.8, 1.3, -1.3]) {
    const q = lugar(dim, { x: c.x + Math.cos(ang + desvio) * raio, y: c.y, z: c.z + Math.sin(ang + desvio) * raio }, p.y);
    if (!q) continue;
    const r = distXZ(q, c);
    if (r >= a && r < b && livre(dim, up(p, 1.2), up(q, 1.2))) return q;
  }
  return undefined;
}
/** o anel poupado: todos têm de alcançar andando; de preferência um que obrigue a se mexer */
export function escolheSeguro(dim: Dimension, c: Vector3, ps: Vector3[], antes: number, alcance: number): number {
  const ok: { k: number; peso: number }[] = [];
  for (let k = 0; k < ANEIS.length; k++) {
    if (!ps.every((p) => ateOAnel(distXZ(p, c), k) <= alcance && (ateOAnel(distXZ(p, c), k) === 0 || refugio(dim, c, p, k)))) continue;
    const anda = ps.length ? ateOAnel(distXZ(ps[0], c), k) : 0;
    ok.push({ k, peso: (k === antes ? 0.05 : 1) * (anda > 0 ? 4 : 1) });
  }
  if (ok.length) {
    let s = rand.next() * ok.reduce((a, o) => a + o.peso, 0);
    for (const o of ok) if ((s -= o.peso) <= 0) return o.k;
    return ok[0].k;
  }
  // ninguém alcança outro: fica poupado o anel onde a pessoa mais perto já está
  const d = ps.length ? distXZ(ps[0], c) : 0;
  return Math.max(0, ANEIS.findIndex(([a, b]) => d >= a && d < b));
}
/** pontos de uma faixa, só onde há chão */
function naFaixa(dim: Dimension, c: Vector3, k: number, n: number, giro: number): Vector3[] {
  const [a, b] = ANEIS[k];
  const r = a ? (a + b) / 2 : 2;
  const qs: Vector3[] = [];
  for (let i = 0; i < n; i++) {
    const ang = giro + (i / n) * Math.PI * 2;
    const raio = r + (i % 2 ? 0.8 : -0.8);
    const q = chao(dim, { x: c.x + Math.cos(ang) * raio, y: c.y, z: c.z + Math.sin(ang) * raio });
    if (Math.abs(q.y - c.y) <= 2 && livre(dim, up(c, 1.2), up(q, 0.6))) qs.push(q);
  }
  return qs;
}
/** uma leva: cristais crescem 1,5 s em todas as faixas menos uma e então estouram */
function leva(L: Luta, t0: number, espera: number) {
  const e = L.e;
  let frios: number[] = [];
  em(L, t0, () => {
    const c = chao(e.dimension, e.location);
    const ps = porDistancia(e, alvos(e, 24)).map((p) => p.location);
    const seguro = escolheSeguro(e.dimension, c, ps, L.anel?.seguro ?? -1, espera * 0.2);
    L.anel = { centro: c, seguro, estoura: now() + espera };
    frios = ANEIS.map((_, k) => k).filter((k) => k !== seguro);
    conta(L, "anel:" + seguro);
    sound(e.dimension, "random.glass", c, 1, 0.5);
    for (const k of frios) for (const q of naFaixa(e.dimension, c, k, k ? 6 : 3, rand.next() * 6)) ef(e.dimension, "gua_cristal", q, rumo(c, q), { tam: 0.45 });
  });
  for (let t = 2; t < espera; t += 5)
    em(L, t0 + t, () => {
      const c = L.anel!.centro;
      for (const k of frios)
        for (const q of naFaixa(e.dimension, c, k, 8 + k * 8, t * 0.13))
          fx(e.dimension, "fendas:shards", up(q, 0.15 + (t / espera) * 0.5), { color: t > espera - 12 ? NEVE : FUNDO, count: 2, speed: 0.6, size: 0.06 + (t / espera) * 0.14 });
      if (t > espera - 12) sound(e.dimension, "block.amethyst_block.chime", c, 1, 0.6 + t / espera);
    });
  em(L, t0 + espera - 11, () => setAcao(e, 12)); // o pisão cai junto com o estouro
  em(L, t0 + espera, () => {
    const { centro: c, seguro } = L.anel!;
    conta(L, "estoura:" + seguro);
    sound(e.dimension, "random.explode", c, 0.8, 1.3);
    sound(e.dimension, "random.glass", c, 1, 0.8);
    for (const k of frios)
      for (const [i, q] of naFaixa(e.dimension, c, k, 10 + k * 8, 0.3).entries()) {
        if (i % (k + 2) === 0) ef(e.dimension, "gua_cristal", q, rumo(c, q), { tam: 1 });
        fx(e.dimension, "fendas:burst", up(q, 0.5), { color: GELO, count: 5, speed: 3, size: 0.13 });
      }
    for (const p of alvos(e, 13)) {
      const d = distXZ(p.location, c);
      const [a, b] = ANEIS[seguro];
      if (d > ANEIS[ANEIS.length - 1][1] || (d >= a - 0.35 && d <= b + 0.35) || p.location.y - c.y > 2 || c.y - p.location.y > 2) continue;
      if (!livre(e.dimension, up(c, 1.2), up(p.location, 1))) continue;
      acerta(L, p, DANO.aneis, rumo(c, p.location), 0.2, 0.45, "aneis", GELO);
    }
  });
  em(L, t0 + espera + 6, () => setAcao(e, 0));
}
/** o chão congela em anéis: 3 levas na fase 2; 4 mais rápidas na fase 3 */
function aneis(L: Luta) {
  const e = L.e;
  const n = L.fase >= 2 ? 4 : 3;
  const espera = AVISO_ANEL[L.fase] ?? 30;
  const passo = espera + 10;
  L.anel = undefined;
  em(L, 1, () => {
    setAcao(e, 13);
    parado(e, 14 + n * passo);
    sound(e.dimension, "mob.elderguardian.curse", e.location, 0.7, 1.2);
    fx(e.dimension, "fendas:burst", up(e.location, 0.3), { color: NEVE, count: 30, speed: 6, size: 0.14 });
  });
  for (let i = 0; i < n; i++) leva(L, 9 + i * passo, espera);
  fecha(L, 9 + n * passo, 44, 15);
}

// ---------------- deslize ----------------
/** parede alta logo à frente (considera a largura dele) */
function parede(dim: Dimension, q: Vector3, d: Vector3): boolean {
  for (const l of [-0.6, 0, 0.6])
    for (const h of [1.3, 2.3]) {
      try {
        const b = dim.getBlock({ x: q.x + d.x * 0.9 - d.z * l, y: q.y + h, z: q.z + d.z * 0.9 + d.x * l });
        if (b && !passa(b) && !b.isLiquid) return true;
      } catch (x) {
        umaVez("olhar a parede falhou", x);
        return false;
      }
    }
  return false;
}
/** desliza em linha reta pelo salão: saia do caminho. Na parede, fica atordoado. */
function desliza(L: Luta, alvo: Player) {
  const e = L.e;
  em(L, 1, () => {
    setAcao(e, 10);
    parado(e, 60);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.ravager.roar", e.location, 1, 1);
  });
  for (const t of [4, 9, 13]) em(L, t, () => fx(e.dimension, "fendas:burst", up(add(e.location, mul(L.dir, -0.8)), 0.2), { color: NEVE, count: 12, speed: 3, size: 0.12 }));
  mira(L, alvo, 1, 17, 7);
  const ja = new Set<string>();
  let fim = false;
  const acaba = (bateu: boolean) => {
    if (fim) return;
    fim = true;
    e.clearVelocity();
    conta(L, bateu ? "parede" : "deslize:fim");
    if (bateu) {
      sound(e.dimension, "random.anvil_land", e.location, 1, 0.5);
      sound(e.dimension, "random.glass", e.location, 1, 0.5);
      ef(e.dimension, "gua_racha", e.location, L.dir, { tam: 1.2 });
      fx(e.dimension, "fendas:shards", up(add(e.location, mul(L.dir, 0.9)), 1.6), { color: GELO, count: 24, speed: 5, size: 0.14 });
    }
    L.vez++; // os passos que faltavam deixam de valer
    L.vaiCacar = true;
    fecha(L, 1, bateu ? ATORDOADO : 20, 15);
  };
  em(L, 17, () => {
    setAcao(e, 11);
    trava(L);
    e.removeEffect("slowness");
    conta(L, "solta:desliza");
    sound(e.dimension, "item.trident.riptide_3", e.location, 1, 0.6);
  });
  for (let k = 0; k < 28; k++)
    em(L, 18 + k, () => {
      if (fim) return;
      const d = trava(L);
      if (parede(e.dimension, e.location, d)) return acaba(true);
      const q = lugar(e.dimension, add(e.location, mul(d, 0.9)), e.location.y);
      if (!q) return acaba(false); // borda ou obstáculo baixo
      const para = { x: e.location.x + d.x * 0.9, y: q.y, z: e.location.z + d.z * 0.9 };
      e.teleport(para, { rotation: guinada(d) });
      if (k % 3 === 0) ef(e.dimension, "gua_cristal", add(para, mul(d, -1.5)), d, { tam: 0.5 });
      fx(e.dimension, "fendas:burst", up(para, 0.2), { color: NEVE, count: 6, speed: 2.5, size: 0.12 });
      for (const p of alvos(e, 3)) {
        const r = naLinha(para, d, p.location);
        if (ja.has(p.id) || r.lado > 1.5 || r.frente < -1 || r.frente > 1.6 || Math.abs(p.location.y - para.y) > 2.5) continue;
        ja.add(p.id);
        acerta(L, p, DANO.desliza, { x: -d.z, y: 0, z: d.x }, 1, 0.4, "desliza", GELO);
      }
    });
  em(L, 46, () => acaba(false));
  L.ocupadoAte = L.livreEm = now() + 140; // `acaba` acerta o fim de verdade
}

/** três pisões andando até o alvo, cada um abre uma onda: saia de perto ou pule */
function pisao(L: Luta, alvo: Player) {
  const e = L.e;
  em(L, 1, () => {
    setAcao(e, 6);
    parado(e, 72);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.ravager.roar", e.location, 0.8, 0.6);
  });
  for (let i = 0; i < 3; i++) {
    const bate = 21 + i * 22;
    if (i) em(L, bate - 17, () => setAcao(e, 0));
    for (let k = 0; k < 4; k++)
      em(L, bate - 15 + k, () => {
        if (!living(alvo) || distXZ(alvo.location, e.location) < 2.5) return;
        vira(L, rumo(e.location, alvo.location));
        const q = lugar(e.dimension, add(e.location, mul(L.dir, 0.5)), e.location.y);
        if (q && !parede(e.dimension, e.location, L.dir)) e.teleport({ x: e.location.x + L.dir.x * 0.5, y: q.y, z: e.location.z + L.dir.z * 0.5 }, { rotation: guinada(L.dir) });
      });
    em(L, bate - 11, () => {
      setAcao(e, 12);
      sound(e.dimension, "mob.ravager.step", e.location, 1, 0.5);
    });
    em(L, bate, () => {
      const c = e.location;
      conta(L, "solta:pisao");
      sound(e.dimension, "random.explode", c, 0.8, 0.7);
      ef(e.dimension, "gua_onda", up(c, 0.1), CEU, { tam: 1.4 });
      for (const p of alvos(e, 6)) if (distXZ(p.location, c) <= 4.2 && Math.abs(p.location.y - c.y) < 2 && noChao(e.dimension, p) && livre(e.dimension, up(c, 1.2), up(p.location, 1))) acerta(L, p, DANO.pisao, rumo(c, p.location), 0.8, 0.4, "pisao", GELO);
    });
  }
  fecha(L, 72, 44, 15);
}

export function comeca(L: Luta, g: Golpe, alvo: Player) {
  cancela(L);
  L.golpe = g;
  L.ultimo = g;
  conta(L, "usa:" + g);
  const ate = ({ aneis: 300, desliza: 180, pisao: 160, estilhaco: 90, sopro: 100 } as Partial<Record<Golpe, number>>)[g];
  if (ate) L.recarga[g] = now() + ate;
  if (g === "esmaga") esmaga(L, alvo);
  else if (g === "varre") varre(L, alvo);
  else if (g === "sopro") sopro(L, alvo);
  else if (g === "estilhaco") estilhaco(L, alvo);
  else if (g === "aneis") aneis(L);
  else if (g === "desliza") desliza(L, alvo);
  else pisao(L, alvo);
}

function escolhe(L: Luta, alvo: Player): Golpe | undefined {
  const d = distXZ(alvo.location, L.e.location);
  const op: [Golpe, number][] = [];
  if (d <= 4.5) op.push(["varre", 5], ["esmaga", 4], ["sopro", 3]);
  else if (d <= 7) op.push(["sopro", 4], ["esmaga", 4], ["estilhaco", 2]);
  else if (d <= 24) op.push(["estilhaco", 5], ["esmaga", d <= 12 ? 3 : 0]);
  if (L.fase >= 1 && d <= 14) op.push(["aneis", 7], ["desliza", d > 4 ? 6 : 2]);
  if (L.fase >= 2 && d <= 9) op.push(["pisao", 6]);
  return sorteia(L, op) as Golpe | undefined;
}

/**
 * Entre dois golpes sobra menos de um segundo, e cada golpe o prende no lugar: de longe sempre havia o que atirar, e ele passava a luta
 * encostado na parede em que o deslize acabou. A caçada segura o próximo golpe até chegar perto, ou até o tempo acabar.
 */
const PERTO = 4.5;
const LONGE = 7;
const CACA = 70; // ticks
function cacando(L: Luta, d: number, t: number): boolean {
  if (L.vaiCacar) {
    L.vaiCacar = false;
    L.longe = 0;
    if (d > PERTO) {
      L.caca = t + CACA;
      conta(L, "caca");
      sound(L.e.dimension, "mob.polarbear.warning", L.e.location, 0.8, 0.6);
    }
  }
  if (!L.caca) return false;
  if (d > PERTO && t < L.caca) {
    L.e.addEffect("speed", 10, { amplifier: L.fase >= 1 ? 2 : 1, showParticles: false });
    return true;
  }
  L.caca = undefined;
  conta(L, d <= PERTO ? "caca:chegou" : "caca:fugiu");
  return false;
}

const SUBTITULOS = ["§7O inverno não dorme.", "§bO frio guarda o que perdeu.", "§fNem a aurora o aquece."];
function trocaFase(L: Luta, fase: number) {
  const e = L.e;
  if (fase) cancela(L);
  L.fase = fase;
  conta(L, "fase" + (fase + 1));
  aviso(alvos(e, 40), "§bGuardião de Gelo", SUBTITULOS[fase]);
  if (!fase) {
    L.livreEm = now() + 24;
    return void sound(e.dimension, "mob.polarbear.warning", e.location, 1, 0.5);
  }
  L.golpe = "grito";
  L.ocupadoAte = now() + 34;
  L.livreEm = now() + 40;
  L.recarga = {};
  e.addEffect("resistance", 30, { amplifier: 3, showParticles: false });
  parado(e, 34);
  em(L, 1, () => {
    setAcao(e, 14);
    sound(e.dimension, "mob.ravager.roar", e.location, 1, 0.6);
    ef(e.dimension, "gua_onda", up(e.location, 0.1), CEU, { tam: 1.8 });
    if (fase === 2) {
      // a couraça racha
      sound(e.dimension, "random.glass", e.location, 1, 0.4);
      ef(e.dimension, "gua_racha", e.location, L.dir, { tam: 1.6 });
      fx(e.dimension, "fendas:shards", up(e.location, 2), { color: GELO, count: 40, speed: 7, size: 0.16 });
    }
    for (const p of alvos(e, 5)) empurra(p, rumo(e.location, p.location), 1.3, 0.35); // abre espaço, sem ferir
  });
  em(L, 32, () => {
    L.golpe = undefined;
    setAcao(e, 0);
  });
}

/** chamado por enemies.ts no lugar da IA comum */
export function lutaGuardiao(e: Entity, fase: number) {
  const a = abre<Luta>(lutas, e, (b) => b, guaTeste.feitos, "guardião");
  if (!a) return;
  const { L, alvo } = a;
  const t = now();
  if (!L.apresentado) {
    L.apresentado = true;
    return trocaFase(L, 0);
  }
  // uma fase de cada vez: um golpe enorme não pula a fase 2
  if (fase > L.fase && L.golpe !== "grito") return trocaFase(L, L.fase + 1);
  if (t < getMarks(e).stunUntil) {
    if (L.golpe) cancela(L);
    return;
  }
  if (L.fase >= 2 && t % 20 < 4) fx(e.dimension, "fendas:shards", up(e.location, 2), { color: FUNDO, count: 6, speed: 2, size: 0.1 });
  const d = distXZ(alvo.location, e.location);
  if (t >= L.ocupadoAte) {
    vira(L, rumo(e.location, alvo.location));
    // lento, mas não deixa ninguém descansar de longe
    if (L.fase >= 2 || d > 8) e.addEffect("speed", 10, { amplifier: L.fase >= 2 ? 2 : 1, showParticles: false });
  }
  if (t < L.livreEm || guaTeste.pausa) return;
  const ar = antiaereo(e, "guardiao", L); // gelo que pesa nas asas
  if (ar) return void ((L.aberto = false), (L.golpe = undefined), (L.ocupadoAte = L.livreEm = t + ar));
  const vinha = !!L.caca;
  if (cacando(L, d, t)) return;
  // quem ele perseguiu é quem ele golpeia
  const vez = vinha ? alvo : alvoDaVez(e, porDistancia(e, alvos(e, 28)), L.alvo) ?? alvo;
  const g = escolhe(L, vez);
  if (!g) return;
  L.alvo = vez.id;
  L.longe = distXZ(vez.location, e.location) > LONGE ? (L.longe ?? 0) + 1 : 0;
  if (L.longe >= 2) L.vaiCacar = true;
  comeca(L, g, vez);
}
/** morte do chefe ou luta desfeita */
export function morreGuardiao(e: Entity) {
  const L = lutas.get(e.id);
  if (!L) return;
  esqueceChefe(e.id);
  L.vez++;
  lutas.delete(e.id);
}
hurtHooks.push((ev) => {
  const L = lutas.get(ev.hurtEntity.id);
  const causa = ev.damageSource.cause as string;
  if (!L || causa === "override" || causa === "selfDestruct" || causa === "void") return;
  if (L.aberto) ev.damage *= 1.25;
  if (L.fase >= 2) ev.damage *= 1.2; // couraça rachada
});
system.runInterval(() => {
  for (const [id, L] of lutas)
    if (!L.e.isValid) {
      L.vez++;
      lutas.delete(id);
      esqueceChefe(id);
    }
}, 20);
