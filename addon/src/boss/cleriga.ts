/**
 * Luta da Clériga Corrompida (chefe elite), pelas regras de docs/CHEFES.md: um ritual que precisa ser interrompido.
 * Fase 1: lanças em ritmo quebrado (uma segurada, uma mirada adiante), espinhos em leque, varrida que pode voltar,
 * véu que às vezes surge atacando e golpes emendados.
 * Fase 2 (60%): o ritual, com dois selos atirando alternados (enquanto houver selo ela quase não se fere e se cura);
 * depois, também as correntes e o réquiem (dois anéis).
 * Fase 3 (30%): o segundo e último ritual, depois chuva de lanças, correntes e lança dupla. Aqui os golpes repetidos
 * das fases anteriores voltam aos tempos simples (`duro` é só das duas primeiras).
 * Cada golpe é uma linha do tempo que morre se ela cair, mudar de fase ou quebrar a postura.
 */
import { Block, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { chao, empurra } from "../classes/golpe_util";
import { cinzasTeste } from "../classes/cinzas2";
import { getMarks, hurtHooks } from "../combat/combat";
import { getRT } from "../combat/state";
import { RGBA, add, dealDamage, distXZ, fx, health, living, log, mul, norm, now, playersNear, rand, showTitle, sound, sub, up } from "../core/util";
import { defendeu, golpe } from "../combat/guarda_dados";
import { Vfx, vfx } from "../core/vfx";
import { Desenhos } from "./chefe_vfx";
import { alvoDaVez, esqueceChefe } from "./coop";
import { antiaereo } from "./antiaereo";

const VIOLETA: RGBA = [0.6, 0.25, 0.92, 1];
const TREVA: RGBA = [0.14, 0.07, 0.22, 0.9];
const OURO: RGBA = [0.86, 0.68, 0.3, 1];
const CEU: Vector3 = { x: 0, y: 0, z: 1 };
const BAIXO: Vector3 = { x: 0, y: -1, z: 0 };
export const SELO = "fendas:selo_ritual";
const MARCA_SELO = "fendas_selo_cle";

/** dano antes dos multiplicadores: leve 8, forte 12, no máximo 14 */
export const DANO = { lanca: 8, espinhos: 12, varre: 12, pulso: 8, chuva: 8, corrente: 8, dupla: 12, onda: 14 };
export const RITUAL = { prazo: 500, caida: 100, guarda: 0.15, cura: 0.01, teto: 0.12, aviso: 30, raioOnda: 11, passoOnda: 0.5 };
export const PRISAO = 20; // 1 s
const SOME_RECARGA = 240; // 12 s
const ARENA = 9; // até onde ela se afasta do centro (salão de 21 x 21)
/** desenhos vivos na luta, avisos incluídos; o enfeite para 12 antes */
export const MAX_EFEITOS = 40;
export const numSelos = (jogadores: number) => Math.min(6, 2 + Math.max(1, jogadores));

export type Golpe = "lancas" | "espinhos" | "varre" | "some" | "chuva" | "correntes" | "dupla" | "requiem";
interface Ritual {
  selos: Entity[];
  prazoEm: number; // 0 = os selos ainda não nasceram
  curado: number; // fração da vida já recuperada neste ritual
  curaEm: number;
  pulsoEm: number;
  roda: number; // de qual selo é a vez
  carregando: Set<string>;
  alvos: Map<string, string>; // "jogador|voz" -> selo que o está mirando (nunca dois da mesma voz)
  voz: number; // fase 2: os pulsos alternam entre duas vozes
  fim: boolean; // quebrado ou no prazo: os selos já não pulsam
  prazo: boolean;
}
interface Luta {
  e: Entity;
  fase: number;
  casa: Vector3; // centro do salão (onde a luta começou)
  dir: Vector3; // direção travada: a IA do jogo gira o corpo no meio do golpe
  vez: number; // muda a cada golpe: passos antigos deixam de valer
  ocupadoAte: number;
  livreEm: number;
  golpe?: Golpe | "ritual";
  ultimo?: Golpe;
  alvo?: string;
  recarga: Partial<Record<Golpe, number>>;
  vistoEm: number;
  apresentado?: boolean;
  aberto?: boolean;
  sumida?: boolean;
  rit?: Ritual;
  rituais: number;
  bruto: Map<string, number>; // jogador -> quando levou o último golpe
  elo?: number; // 1: este golpe veio emendado no anterior
  arte: Desenhos;
  avisos: Entity[]; // os desenhos no chão do golpe em curso: saem se ele for cortado
}
const lutas = new Map<string, Luta>();
/** o que aconteceu, para o teste */
export const cleTeste = {
  lutas,
  feitos: [] as string[],
  tempos: [] as [string, number][],
  pausa: false,
  semPulso: false,
  maxVivos: 0,
  /** os últimos desenhos pedidos, da luta mais recente */
  arte: undefined as Desenhos | undefined,
  /** o sorteio das variações; o teste fixa o que quer provar */
  fixo: {} as { segura?: number; revolta?: boolean; surge?: "nada" | "varre" | "lanca"; emenda?: boolean; voz?: number },
};
const conta = (s: string) => {
  if (cleTeste.feitos.length < 600) cleTeste.feitos.push(s);
  if (cleTeste.tempos.length < 600) cleTeste.tempos.push([s, now()]);
};
/** fases 1 e 2: versões exigentes dos golpes. A fase 3 usa os tempos simples */
const duro = (L: Luta) => L.fase < 2;

const reclamou = new Set<string>();
function umaVez(chave: string, ...m: unknown[]) {
  if (reclamou.has(chave)) return;
  reclamou.add(chave);
  log("clériga:", chave, ...m.map(String));
}
/** as ações 9 a 21 vêm dos clipes novos: enquanto a entidade não aceitar o número, volta à pose parada */
function setAcao(e: Entity, n: number) {
  try {
    e.setProperty("fendas:acao", n);
  } catch (x) {
    umaVez("ação " + n + " recusada pela entidade", x);
    try {
      e.setProperty("fendas:acao", 0);
    } catch (y) {
      umaVez("ação 0 recusada", y);
    }
  }
}
/** efeito em malha, dentro do teto desta luta */
function ef(e: Entity, qual: Vfx, pos: Vector3, dir: Vector3 = CEU, o: { rola?: number; tam?: number; ticks?: number; aviso?: boolean } = {}): Entity | undefined {
  const D = lutas.get(e.id)?.arte;
  const m = D?.poe(e.dimension, qual, pos, { dir, ...o });
  if (D) cleTeste.maxVivos = Math.max(cleTeste.maxVivos, D.pico);
  return m;
}
/** guarda o aviso do golpe em curso */
function marcado(L: Luta, m: Entity | undefined) {
  if (m) L.avisos.push(m);
  cleTeste.maxVivos = Math.max(cleTeste.maxVivos, L.arte.pico);
}
function limpaAvisos(L: Luta) {
  for (const m of L.avisos) L.arte.apaga(m);
  L.avisos = [];
}
const piso = (e: Entity) => chao(e.dimension, e.location).y;
/** até onde o projétil de `voo` chega, medido no chão a partir dela: parede, piso ou o alcance dele */
function alcanceVoo(e: Entity, de: Vector3, dir: Vector3, vel: number): number {
  const y = piso(e);
  let pos = de;
  for (let k = 0; k < Math.ceil(20 / vel); k++) {
    const q = add(pos, mul(dir, vel));
    if (q.y < y - 0.2 || !livre(e, pos, q)) break;
    pos = q;
  }
  return distXZ(pos, e.location);
}
/** a faixa do projétil no chão, na direção já travada: a meia largura é a do acerto (0,7) */
function avisoVoo(L: Luta, e: Entity, d: Vector3, para: Vector3, vel: number, ticks: number) {
  const de = add(up(e.location, 1.7), mul(d, 0.8));
  const fim = alcanceVoo(e, de, norm(sub(para, de)), vel);
  marcado(L, L.arte.faixa(e.dimension, "cl", { x: e.location.x, y: piso(e), z: e.location.z }, d, 0.8, fim + 0.3, 0.7, ticks));
}
/** o clarão na ponta do cajado */
const clarao = (e: Entity, d: Vector3, alto = 1.8, tam = 1) => ef(e, "cl_clarao", up(add(e.location, mul(d, 0.7)), alto), d, { tam });
const alvos = (e: Entity, r: number): Player[] => playersNear(e.dimension, e.location, r).filter((p) => living(p));
const porDistancia = (e: Entity, ps: Player[]) => ps.sort((a, b) => distXZ(a.location, e.location) - distXZ(b.location, e.location));
const rumo = (a: Vector3, b: Vector3): Vector3 => norm({ x: b.x - a.x, y: 0, z: b.z - a.z });
const guinada = (d: Vector3) => ({ x: 0, y: (Math.atan2(-d.x, d.z) * 180) / Math.PI });
const vira = (e: Entity, L: Luta, d: Vector3) => e.setRotation(guinada((L.dir = d)));
const trava = (e: Entity, L: Luta) => (e.setRotation(guinada(L.dir)), L.dir);
const parada = (e: Entity, t: number) => e.addEffect("slowness", Math.max(1, t), { amplifier: 9, showParticles: false });
const aviso = (ps: Player[], titulo: string, sub_: string) => {
  for (const p of ps) showTitle(p, titulo, { subtitle: sub_, fadeInDuration: 6, stayDuration: 40, fadeOutDuration: 12 });
};

// ======================= blocos =======================
/** bloco de luz dos clarões não é parede nem chão */
const vago = (b?: Block) => !!b && (b.isAir || /^(fendas:luz_|minecraft:light_block)/.test(b.typeId));
/** ar ou mato: dá para estar dentro */
const passa = (b?: Block) => !!b && (vago(b) || /(short_grass|tall_grass|fern|snow_layer|flower|dandelion|poppy|bush|vine|mushroom|orchid|allium|tulip|daisy|cornflower|lily_of|azure)/.test(b.typeId));
/** nada sólido entre os dois pontos */
function livre(e: Entity, a: Vector3, b: Vector3): boolean {
  try {
    const d = sub(b, a);
    const l = Math.hypot(d.x, d.y, d.z);
    if (l < 0.1) return true;
    const h = e.dimension.getBlockFromRay(a, norm(d), { maxDistance: Math.max(1, l), includePassableBlocks: false, includeLiquidBlocks: false });
    if (!h || vago(h.block)) return true;
    // o raio não mede menos de 1 bloco: confere se a parede está mesmo antes do destino
    const c = add(h.block.location, h.faceLocation);
    return Math.hypot(c.x - a.x, c.y - a.y, c.z - a.z) > l;
  } catch (x) {
    umaVez("raio falhou", x);
    return false;
  }
}
/** onde ela (ou um selo) cabe na coluna de `q`: piso sólido a no máximo 1,6 de `refY` e três blocos livres acima. Vê os blocos reais. */
function lugar(e: Entity, q: Vector3, refY: number): Vector3 | undefined {
  try {
    const x = Math.floor(q.x) + 0.5;
    const z = Math.floor(q.z) + 0.5;
    const h = e.dimension.getBlockFromRay({ x, y: refY + 1.5, z }, BAIXO, { maxDistance: 5, includePassableBlocks: false, includeLiquidBlocks: true });
    if (!h || h.block.isLiquid || vago(h.block)) return undefined;
    const y = h.block.location.y + 1;
    if (Math.abs(y - refY) > 1.6) return undefined;
    for (let k = 0; k < 3; k++) if (!passa(e.dimension.getBlock({ x, y: y + k, z }))) return undefined;
    return { x, y, z };
  } catch (x) {
    umaVez("busca de chão falhou (pedaço do mundo descarregado?)", x);
    return undefined;
  }
}

// ======================= linha do tempo =======================
function em(e: Entity, L: Luta, t: number, f: () => void) {
  const v = L.vez;
  system.runTimeout(() => {
    if (L.vez !== v || !living(e)) return;
    // o ritual só se parte pelos selos; postura quebrada cancela os golpes
    if (L.golpe !== "ritual" && now() < getMarks(e).stunUntil) return cancela(e, L);
    try {
      f();
    } catch (x) {
      log("clériga: passo falhou", String(x), (x as Error).stack ?? "");
    }
  }, Math.max(1, t));
}
function volta(e: Entity, L: Luta) {
  if (!L.sumida) return;
  L.sumida = false;
  e.removeEffect("invisibility");
}
function cancela(e: Entity, L: Luta) {
  L.vez++;
  limpaAvisos(L);
  L.elo = 0;
  L.aberto = false;
  L.golpe = undefined;
  L.ocupadoAte = 0;
  L.livreEm = Math.max(now() + 10, getMarks(e).stunUntil);
  volta(e, L);
  setAcao(e, 0);
}
/** acompanha o alvo de t0 até `antes` ticks antes do golpe (no instante `bate`) e trava */
function mira(e: Entity, L: Luta, alvo: Player, t0: number, bate: number, antes: number, guarda?: (q: Vector3) => void) {
  for (let t = t0 + 1; t <= bate - antes; t++)
    em(e, L, t, () => {
      if (!living(alvo)) return;
      vira(e, L, rumo(e.location, alvo.location));
      guarda?.(up(alvo.location, 1));
    });
}
/** fim de golpe: a brecha do jogador. Com `emenda`, às vezes vem outro golpe no lugar dela */
function fecha(e: Entity, L: Luta, t: number, brecha: number, emenda?: Player) {
  if (emenda && duro(L) && !L.elo && (cleTeste.fixo.emenda ?? rand.next() < 0.3)) return segue(e, L, t, emenda);
  if (L.elo) brecha += 10; // a sequência inteira paga uma brecha melhor
  em(e, L, t, () => {
    setAcao(e, 11);
    L.aberto = true;
    conta("brecha");
    parada(e, brecha);
  });
  em(e, L, t + brecha, () => {
    L.aberto = false;
    L.golpe = undefined;
    setAcao(e, 0);
    conta("fecha");
  });
  L.ocupadoAte = now() + t + brecha;
  L.livreEm = L.ocupadoAte + (duro(L) ? 6 : 8);
}
/** emenda outro golpe daqui a `t` ticks; o golpe novo tem o seu próprio aviso */
function segue(e: Entity, L: Luta, t: number, alvo: Player) {
  em(e, L, t, () => {
    const a = living(alvo) ? alvo : porDistancia(e, alvos(e, 28))[0];
    if (!a) return cancela(e, L);
    const d = distXZ(a.location, e.location);
    conta("emenda");
    comeca(e, L, d <= 3.7 ? "varre" : d <= 13 && L.ultimo !== "espinhos" && rand.next() < 0.5 ? "espinhos" : "lancas", a, 1);
  });
  L.ocupadoAte = L.livreEm = now() + t + 200; // o golpe emendado acerta estes dois
}

// ======================= dano =======================
const safou = (p: Player) => now() < getRT(p).dodgeUntil || now() < (cinzasTeste.espera.get(p.id)?.ate ?? 0);
function acerta(L: Luta, fonte: Entity, p: Player, d: number, dir: Vector3, forca: number, alto: number, oque: string, depois?: () => void) {
  // o jogo descarta o dano que chega menos de meio segundo depois do anterior: o golpe espera a vez dele
  const t = now();
  const vez = Math.max(t, (L.bruto.get(p.id) ?? -99) + 10);
  if (vez - t > 9 || safou(p)) return 0;
  L.bruto.set(p.id, vez);
  const bate = () => {
    if (!living(p)) return;
    // o jogo responde "acertou" mesmo quando a esquiva cancela: quem se safou não é empurrado nem preso
    const saiu = safou(p);
    if (!golpe("cleriga:" + oque, () => dealDamage(p, d, living(fonte) ? fonte : undefined, "entityAttack")) || saiu || defendeu(p)) return;
    conta("acerto:" + oque);
    if (forca || alto) empurra(p, dir, forca, alto);
    fx(p.dimension, "fendas:burst", up(p.location, 1), { color: VIOLETA, count: 8, speed: 4, size: 0.08 });
    ef(L.e, "cl_impacto", up(p.location, 1), dir, { tam: 0.7 });
    depois?.();
  };
  if (vez === t) bate();
  else system.runTimeout(bate, vez - t);
  /** quantos ticks o golpe ainda vai esperar para ferir */
  return vez - t;
}
/** projétil de sombra: voa em linha, para na parede; a malha é levada pelo script */
function voo(L: Luta, fonte: Entity, de: Vector3, dir: Vector3, o: { vel: number; dano: number; oque: string; malha: "cle_lanca" | "cle_corrente"; tam?: number; depois?: (p: Player) => void; fim?: () => void; vale?: () => boolean }) {
  const dim = fonte.dimension;
  let pos = de;
  let k = 0;
  const bola = ef(fonte, o.malha, de, dir, { tam: o.tam });
  try {
    bola?.setProperty("fendas:inclina", (-Math.atan2(dir.y, Math.hypot(dir.x, dir.z)) * 180) / Math.PI);
  } catch (x) {
    umaVez("inclinar o projétil falhou", x);
  }
  const id = system.runInterval(() => {
    try {
      if (!fonte.isValid || ++k > Math.ceil(20 / o.vel) || (o.vale && !o.vale())) return fim();
      const q = add(pos, mul(dir, o.vel));
      if (!livre(fonte, pos, q)) return fim();
      for (const f of [0.34, 0.67, 1]) {
        const m = add(pos, mul(dir, o.vel * f));
        const p = playersNear(dim, up(m, -1), 2.2).find((x) => living(x) && distXZ(x.location, m) < 0.7 && m.y > x.location.y - 0.2 && m.y < x.location.y + 2.1);
        if (p) {
          acerta(L, fonte, p, o.dano, dir, 0.2, 0.1, o.oque, o.depois && (() => o.depois!(p)));
          return fim();
        }
      }
      pos = q;
      if (bola?.isValid) bola.teleport(q);
      if (k % 4 === 1) ef(fonte.typeId === SELO ? L.e : fonte, "cl_rastro", q, dir);
      fx(dim, "fendas:streak", q, { color: k % 3 ? VIOLETA : OURO, dir, radius: 1, size: 0.08, life: 0.18 });
    } catch (x) {
      log("clériga: projétil falhou", o.oque, String(x)); // engolir aqui esconderia um golpe que nunca acerta
      fim();
    }
  }, 1);
  const fim = () => {
    system.clearRun(id);
    if (fonte.isValid) ef(fonte, "cl_impacto", pos, dir, { tam: 0.5 });
    try {
      if (bola?.isValid) bola.remove();
    } catch (x) {
      umaVez("remover projétil falhou", x);
    }
    o.fim?.();
  };
}
/** quem está no leque à frente, sem parede no meio; `abre` é o cosseno mínimo, `colado` conta de qualquer lado */
function noLeque(e: Entity, d: Vector3, alcance: number, abre: number, colado: number): Player[] {
  return alvos(e, alcance + 1).filter((p) => {
    const r = rumo(e.location, p.location);
    const l = distXZ(p.location, e.location);
    if (l > alcance || Math.abs(p.location.y - e.location.y) > 2.5) return false;
    if (l > colado && r.x * d.x + r.z * d.z < abre) return false;
    return livre(e, up(e.location, 1.5), up(p.location, 1));
  });
}
/** solta uma lança da mão dela para onde a mira travou */
function lanca(e: Entity, L: Luta, para: Vector3, vel: number, dano: number, oque: string) {
  const d = trava(e, L);
  const de = add(up(e.location, 1.7), mul(d, 0.8));
  sound(e.dimension, "item.trident.throw", de, 0.9, 0.7);
  conta("solta:" + oque);
  clarao(e, d, 1.7, 1.2);
  voo(L, e, de, norm(sub(para, de)), { vel, dano, oque, malha: "cle_lanca" });
}

// ======================= golpes =======================
/** o "agora": brilho na mão e estalo de metal, alguns ticks antes do golpe, já com a direção travada */
function estalo(e: Entity, d: Vector3) {
  const p = up(add(e.location, mul(d, 0.8)), 1.7);
  ef(e, "enc_brilho", p, d, { tam: 1.3 });
  fx(e.dimension, "fendas:twinkle", p, { color: OURO, count: 1, size: 0.4, life: 0.25 });
  sound(e.dimension, "random.anvil_land", p, 0.5, 2);
  conta("agora");
}
/** velocidade horizontal (blocos por tick) nos últimos passos anotados; salto de teleporte não conta */
function velocidade(rasto: Vector3[]): Vector3 {
  const u = rasto.slice(-6);
  for (let i = 1; i < u.length; i++) if (distXZ(u[i - 1], u[i]) > 1) return { x: 0, y: 0, z: 0 };
  if (u.length < 2) return { x: 0, y: 0, z: 0 };
  const v = mul(sub(u[u.length - 1], u[0]), 1 / (u.length - 1));
  const l = Math.hypot(v.x, v.z);
  const k = l > 0.3 ? 0.3 / l : 1;
  return { x: v.x * k, y: 0, z: v.z * k };
}
const VEL_LANCA = 0.9;
/**
 * Uma lança das fases 1 e 2: a pose começa em `s`, a mira trava 5 ticks antes de soltar, com o estalo.
 * `adiante`: mira onde a pessoa VAI estar, pela velocidade dela na hora de travar. Mude de rumo no estalo.
 */
function arremesso(e: Entity, L: Luta, alvo: Player, s: number, solta: number, adiante: boolean) {
  const trav_ = solta - 5;
  let para = up(alvo.location, 1);
  const rasto: Vector3[] = [];
  em(e, L, s, () => {
    setAcao(e, 5);
    parada(e, solta - s + 4);
    vira(e, L, rumo(e.location, alvo.location));
    para = up(alvo.location, 1);
    sound(e.dimension, "mob.evocation_illager.prepare_attack", e.location, 0.8, 1.3);
    fx(e.dimension, "fendas:converge", up(e.location, 1.9), { color: VIOLETA, count: 10, radius: 0.8 });
    clarao(e, L.dir, 1.9, 0.8);
  });
  for (let t = s; t <= trav_; t++)
    em(e, L, t, () => {
      if (!living(alvo)) return;
      rasto.push({ ...alvo.location });
      let q = alvo.location;
      if (adiante && t === trav_) {
        const v = velocidade(rasto);
        for (let i = 0; i < 3; i++) q = add(alvo.location, mul(v, 5 + Math.max(0, distXZ(q, e.location) - 0.8) / VEL_LANCA));
      }
      vira(e, L, rumo(e.location, q));
      para = up(q, 1);
      if (t === trav_) {
        estalo(e, L.dir);
        avisoVoo(L, e, L.dir, para, VEL_LANCA, solta - t + 14);
      }
    });
  em(e, L, solta - 2, () => setAcao(e, 6));
  em(e, L, solta, () => lanca(e, L, para, VEL_LANCA, DANO.lanca, "lancas"));
}
/** três lanças. Fases 1 e 2: ritmo quebrado, uma segurada e a última mirada adiante. Fase 3: ritmo fixo e lentas */
function lancas(e: Entity, L: Luta, alvo: Player) {
  if (duro(L)) {
    const segura = cleTeste.fixo.segura ?? rand.int(1, 2);
    let s = 1;
    let solta = 0;
    for (let i = 0; i < 3; i++) {
      solta = s + 12 + (i === segura ? rand.int(10, 16) : 0);
      arremesso(e, L, alvo, s, solta, i === 2);
      s = solta + 3;
    }
    return fecha(e, L, solta + 5, 20, alvo);
  }
  for (let i = 0; i < 3; i++) {
    const s = i * 18 + 1;
    const solta = s + 12;
    let para = up(alvo.location, 1);
    em(e, L, s, () => {
      setAcao(e, 5);
      parada(e, 16);
      vira(e, L, rumo(e.location, alvo.location));
      para = up(alvo.location, 1);
      sound(e.dimension, "mob.evocation_illager.prepare_attack", e.location, 0.8, 1.3);
      fx(e.dimension, "fendas:converge", up(e.location, 1.9), { color: VIOLETA, count: 10, radius: 0.8 });
      clarao(e, L.dir, 1.9, 0.8);
    });
    mira(e, L, alvo, s, solta, 5, (q) => (para = q));
    em(e, L, solta - 4, () => avisoVoo(L, e, L.dir, para, 0.6, 26));
    em(e, L, s + 10, () => setAcao(e, 6));
    em(e, L, solta, () => lanca(e, L, para, 0.6, DANO.lanca, "lancas"));
  }
  fecha(e, L, 54, 30);
}
const gira = (d: Vector3, graus: number): Vector3 => {
  const a = (graus * Math.PI) / 180;
  return { x: d.x * Math.cos(a) - d.z * Math.sin(a), y: 0, z: d.x * Math.sin(a) + d.z * Math.cos(a) };
};
export const LEQUE = 40; // graus entre as linhas de espinhos
/** espinhos correm pelo chão. Fases 1 e 2: leque de três linhas, pare no vão entre elas. Fase 3: uma linha, saia para o lado */
function espinhos(e: Entity, L: Luta, alvo: Player) {
  const linhas = duro(L) ? [0, -LEQUE, LEQUE] : [0];
  const leque = linhas.length > 1;
  em(e, L, 1, () => {
    setAcao(e, 1);
    parada(e, 40);
    vira(e, L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.evocation_illager.prepare_summon", e.location, 1, 0.8);
    clarao(e, L.dir, 0.4, 1.2);
  });
  // a direção travou no 18: a faixa de cada linha vai até onde os espinhos vão (parede e degrau cortam), com 1,15 para cada lado
  em(e, L, 19, () => {
    for (const g of linhas) {
      const d = gira(L.dir, g);
      let ponta = chao(e.dimension, e.location);
      let n = 0;
      for (; n < 10; n++) {
        const prox = chao(e.dimension, add(ponta, mul(d, 1.4)));
        if (Math.abs(prox.y - ponta.y) > 1.6 || !livre(e, up(ponta, 0.8), up(prox, 0.8))) break;
        ponta = prox;
      }
      if (n) marcado(L, L.arte.faixa(e.dimension, "cl", chao(e.dimension, e.location), d, 0.25, n * 1.4 + 1.15, 1.15, 27 + (n - 1) * 2 - 19));
    }
  });
  for (const t of [6, 12, 18]) em(e, L, t, () => fx(e.dimension, "fendas:smoke", up(e.location, 0.2), { color: TREVA, count: 8, radius: 0.8, size: 0.5, speed: 0.6 }));
  mira(e, L, alvo, 1, 24, 6);
  // a poeira sai do cajado nas três direções já travadas: os vãos aparecem antes de os espinhos nascerem
  if (leque)
    for (const t of [19, 22, 25])
      em(e, L, t, () => {
        for (const g of linhas) fx(e.dimension, "fendas:smoke", up(add(e.location, mul(gira(L.dir, g), 1.2 + (t - 19) * 0.3)), 0.2), { color: TREVA, count: 5, radius: 0.3, size: 0.4, speed: 0.3 });
      });
  em(e, L, 24, () => {
    setAcao(e, 2);
    trava(e, L);
  });
  const ja = new Set<string>();
  for (const graus of linhas) {
    let ponta = { ...e.location };
    let parou = false;
    for (let k = 0; k < 10; k++)
      em(e, L, 26 + k * 2, () => {
        if (parou) return;
        if (!k) {
          ponta = chao(e.dimension, e.location);
          if (!graus) conta("solta:espinhos");
        }
        const d = gira(L.dir, graus);
        const prox = chao(e.dimension, add(ponta, mul(d, 1.4)));
        if (Math.abs(prox.y - ponta.y) > 1.6 || !livre(e, up(ponta, 0.8), up(prox, 0.8))) return void (parou = true);
        ponta = prox;
        // no leque, uma malha a cada dois passos (maior): as três linhas cabem no teto de efeitos
        if (!leque || k % 2 === 0) ef(e, "cle_espinhos", ponta, d, { tam: leque ? 1.5 : 1.1 });
        else fx(e.dimension, "fendas:burst", up(ponta, 0.2), { color: VIOLETA, count: 5, speed: 2, size: 0.1 });
        if (!graus) sound(e.dimension, "dig.stone", ponta, 0.7, 0.6 + k * 0.04);
        for (const p of playersNear(e.dimension, ponta, 2.5)) {
          if (!living(p) || ja.has(p.id) || distXZ(p.location, ponta) > 1.15 || p.location.y > ponta.y + 0.7 || p.location.y < ponta.y - 1.5) continue;
          ja.add(p.id);
          acerta(L, e, p, DANO.espinhos, d, 0.4, 0.45, "espinhos");
        }
      });
  }
  fecha(e, L, 48, leque ? 26 : 40, alvo);
}
/** o corte do cajado no tick `t`, na direção travada */
function corte(e: Entity, L: Luta, t: number, rola: number) {
  em(e, L, t, () => {
    const d = trava(e, L);
    ef(e, "cle_varre", up(add(e.location, mul(d, 1.2)), 1.2), d, { rola, tam: 1.3 });
    sound(e.dimension, "item.trident.riptide_1", e.location, 0.8, 0.8);
    conta("solta:varre");
    for (const p of noLeque(e, d, 3.7, -0.15, 1)) acerta(L, e, p, DANO.varre, rumo(e.location, p.location), 1.2, 0.3, "varre");
  });
}
/** varrida de cajado em quem cola: recue, passe para as costas ou esquive. Nas fases 1 e 2 ela às vezes volta */
function varre(e: Entity, L: Luta, alvo: Player) {
  const revolta = duro(L) && (cleTeste.fixo.revolta ?? rand.next() < 0.5);
  em(e, L, 1, () => {
    setAcao(e, 12);
    parada(e, revolta ? 38 : 24);
    vira(e, L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.wither.ambient", e.location, 0.6, 1.6);
    fx(e.dimension, "fendas:twinkle", up(e.location, 2), { color: OURO, count: 1, size: 0.4, life: 0.3 });
  });
  mira(e, L, alvo, 1, 13, 6);
  em(e, L, 11, () => (setAcao(e, 13), void trava(e, L)));
  corte(e, L, 13, -15);
  if (!revolta) return fecha(e, L, 21, duro(L) ? 14 : 30, alvo);
  // a volta: arma de novo, segura mais que o primeiro e estala
  em(e, L, 18, () => (setAcao(e, 12), void sound(e.dimension, "mob.wither.ambient", e.location, 0.5, 1.2)));
  mira(e, L, alvo, 18, 29, 6);
  em(e, L, 23, () => estalo(e, trava(e, L)));
  em(e, L, 27, () => (setAcao(e, 13), void trava(e, L)));
  corte(e, L, 29, 195);
  fecha(e, L, 37, 24, alvo);
}
/** onde ela pode surgir: piso livre, à vista do alvo, a `perto` dele e sem sair do salão */
function ondeSurgir(e: Entity, L: Luta, ref: Vector3, perto = [5.5, 4.5, 6.5, 7], minimo = 3.5): Vector3 | undefined {
  // quem caiu num buraco (ou voou) não a leva junto: ela surge perto de onde a luta acontece
  if (Math.abs(ref.y - L.casa.y) > 8) ref = L.casa;
  const arena = e.hasTag("fendas_boss_arena");
  const a0 = rand.next() * Math.PI * 2;
  for (const [centro, raios] of [[ref, perto], [L.casa, [6, 4, 8, 2, 0]]] as [Vector3, number[]][])
    for (const r of raios)
      for (let i = 0; i < 12; i++) {
        const a = a0 + (i / 12) * Math.PI * 2;
        const q = lugar(e, add(centro, { x: Math.cos(a) * r, y: 0, z: Math.sin(a) * r }), ref.y);
        if (!q || (arena && distXZ(q, L.casa) > ARENA)) continue;
        if (distXZ(q, ref) < minimo || distXZ(q, e.location) < 3 || !livre(e, up(ref, 1.6), up(q, 1.6))) continue;
        return q;
      }
  return undefined;
}
/** vira fumaça e some; devolve o tick em que já não está lá */
function sumir(e: Entity, L: Luta, t0: number) {
  em(e, L, t0, () => {
    setAcao(e, 14);
    parada(e, 30);
    sound(e.dimension, "mob.endermen.portal", e.location, 0.8, 0.6);
    ef(e, "cle_veu", e.location, CEU, { tam: 0.8 });
  });
  em(e, L, t0 + 8, () => {
    L.sumida = true;
    e.addEffect("invisibility", 60, { showParticles: false });
    fx(e.dimension, "fendas:smoke", up(e.location, 1), { color: TREVA, count: 20, radius: 0.8, size: 0.7, speed: 1 });
  });
  return t0 + 8;
}
function surgir(e: Entity, L: Luta, t: number, onde: () => Vector3 | undefined) {
  let q: Vector3 | undefined;
  // a fumaça aparece antes dela: dá tempo de virar
  em(e, L, t, () => {
    q = onde();
    if (!q) return void umaVez("sem lugar para surgir: ficou onde estava");
    fx(e.dimension, "fendas:smoke", up(q, 0.6), { color: TREVA, count: 24, radius: 0.8, size: 0.6, speed: 0.8 });
    sound(e.dimension, "mob.endermen.portal", q, 1, 1.2);
  });
  em(e, L, t + 6, () => {
    if (q) {
      const p = porDistancia(e, alvos(e, 30))[0];
      e.teleport(q, p ? { rotation: guinada((L.dir = rumo(q, p.location))) } : undefined);
      if (!e.hasTag("fendas_boss_arena")) L.casa = { ...q };
    }
    volta(e, L);
    setAcao(e, 15);
    ef(e, "cle_veu", e.location, CEU, { tam: 0.9 });
    ef(e, "cl_clarao", up(e.location, 1.2), CEU, { tam: 2 });
    conta("surgiu");
  });
  return t + 14;
}
/** some e surge. Fases 1 e 2: às vezes já chega varrendo ou com uma lança curta (a fumaça avisa), às vezes não */
function some(e: Entity, L: Luta, alvo: Player) {
  const sorte = rand.next();
  const surge = duro(L) ? (cleTeste.fixo.surge ?? (sorte < 0.35 ? "nada" : sorte < 0.7 ? "varre" : "lanca")) : "nada";
  const fora = sumir(e, L, 1);
  const fim = surgir(e, L, fora + 8, () => {
    const ref = living(alvo) ? alvo.location : e.location;
    return surge === "varre" ? ondeSurgir(e, L, ref, [2.8, 2.5, 3.2], 2) : ondeSurgir(e, L, ref);
  });
  const chega = fim - 8; // o tick em que ela aparece
  if (surge === "varre") {
    em(e, L, chega + 3, () => {
      setAcao(e, 12);
      parada(e, 18);
      sound(e.dimension, "mob.wither.ambient", e.location, 0.6, 1.6);
    });
    mira(e, L, alvo, chega, chega + 14, 5);
    em(e, L, chega + 12, () => (setAcao(e, 13), void trava(e, L)));
    corte(e, L, chega + 14, -15);
    return fecha(e, L, chega + 22, 16);
  }
  if (surge === "lanca") {
    arremesso(e, L, alvo, chega + 2, chega + 14, false);
    return fecha(e, L, chega + 19, 16);
  }
  fecha(e, L, fim, duro(L) ? 14 : 30);
}
/** um anel de sombra que se abre a partir dela, a partir do tick `t0`: esquive quando chegar, pule ou fique além do alcance */
function anel(e: Entity, L: Luta, t0: number, raio: number, dano: number, oque: string, forca = 1.2) {
  const c = () => e.location;
  const passos = Math.ceil(raio / RITUAL.passoOnda);
  const ja = new Set<string>();
  for (let k = 1; k <= passos; k++)
    em(e, L, t0 + k, () => {
      const r = Math.min(raio, k * RITUAL.passoOnda);
      if (k % 2)
        for (let i = 0; i < 20; i++) {
          const a = (i / 20) * Math.PI * 2 + k * 0.1;
          fx(e.dimension, "fendas:burst", add(c(), { x: Math.cos(a) * r, y: 0.3, z: Math.sin(a) * r }), { color: i % 5 ? VIOLETA : OURO, count: 2, speed: 1.5, size: 0.14 });
        }
      for (const p of alvos(e, r + 1)) {
        const d = distXZ(p.location, c());
        if (ja.has(p.id) || d > r) continue;
        ja.add(p.id);
        // já dentro do anel quando ele passou por ali, mas no ar ou esquivando: escapou
        if (d < r - RITUAL.passoOnda * 2 || p.location.y > c().y + 0.6 || !livre(e, up(c(), 1.2), up(p.location, 1))) continue;
        acerta(L, e, p, dano, rumo(c(), p.location), forca, 0.4, oque);
      }
    });
  return passos;
}
export const REQUIEM = { raio: 8, primeiro: 24, segundo: 46 };
/** só da fase 2: dois anéis curtos, cada um com o seu aviso */
function requiem(e: Entity, L: Luta) {
  const carrega = (t: number, tom: number) =>
    em(e, L, t, () => {
      setAcao(e, 3);
      parada(e, 30);
      sound(e.dimension, "mob.warden.sonic_charge", e.location, 1, tom);
      fx(e.dimension, "fendas:converge", up(e.location, 1.5), { color: VIOLETA, count: 24, radius: 3 });
    });
  carrega(1, 1.3);
  carrega(REQUIEM.primeiro + 8, 1.6);
  const passos = Math.ceil(REQUIEM.raio / RITUAL.passoOnda);
  em(e, L, 1, () => {
    marcado(L, L.arte.aro(e.dimension, "cl", chao(e.dimension, e.location), REQUIEM.raio, REQUIEM.segundo + passos));
    clarao(e, L.dir, 2.2, 1.6);
  });
  for (const t of [REQUIEM.primeiro, REQUIEM.segundo]) {
    em(e, L, t - 5, () => estalo(e, L.dir));
    em(e, L, t, () => {
      setAcao(e, 4);
      conta("solta:requiem");
      ef(e, "cle_onda", up(e.location, 0.1), CEU, { tam: 1.75 });
      ef(e, "cl_anel_requiem", up(e.location, 0.05));
      clarao(e, L.dir, 1.6, 2);
      sound(e.dimension, "mob.warden.sonic_boom", e.location, 0.8, 1.2);
    });
    anel(e, L, t, REQUIEM.raio, DANO.pulso, "requiem", 0.4); // empurrão curto: o segundo anel ainda alcança
  }
  fecha(e, L, REQUIEM.segundo + Math.ceil(REQUIEM.raio / RITUAL.passoOnda), 34);
}
/** lanças caem onde a pessoa ESTAVA: continue andando */
function chuva(e: Entity, L: Luta) {
  em(e, L, 1, () => {
    setAcao(e, 16);
    parada(e, 70);
    sound(e.dimension, "mob.evocation_illager.prepare_summon", e.location, 1, 0.6);
    fx(e.dimension, "fendas:converge", up(e.location, 2.8), { color: OURO, count: 20, radius: 1.5 });
  });
  em(e, L, 17, () => (setAcao(e, 17), void clarao(e, L.dir, 2.8, 2)));
  for (let k = 0; k < 7; k++)
    em(e, L, 21 + k * 7, () => {
      for (const p of alvos(e, 24)) {
        const q = chao(e.dimension, p.location);
        ef(e, "cle_cai", q);
        // não entra nos avisos do golpe: a lança já caiu da mão, mesmo que ela seja cortada
        L.arte.aro(e.dimension, "cl", q, 1.15, 14);
        sound(e.dimension, "mob.phantom.swoop", q, 0.6, 1.4);
        fx(e.dimension, "fendas:converge", up(q, 1.2), { color: VIOLETA, count: 6, radius: 0.7 });
        conta("solta:chuva");
        // a queda já começou: não depende mais dela
        system.runTimeout(() => {
          if (!living(e)) return;
          sound(e.dimension, "item.trident.hit_ground", q, 0.7, 0.7);
          ef(e, "cl_impacto", up(q, 0.6), CEU, { tam: 0.9 });
          fx(e.dimension, "fendas:burst", up(q, 0.3), { color: VIOLETA, count: 10, speed: 3.5, size: 0.1 });
          let espera = 0;
          for (const v of playersNear(e.dimension, q, 2.5))
            if (living(v) && distXZ(v.location, q) < 1.15 && Math.abs(v.location.y - q.y) < 2) espera = Math.max(espera, acerta(L, e, v, DANO.chuva, rumo(q, v.location), 0.2, 0.15, "chuva"));
          // golpe que esperou a vez: o aviso fica no chão até ele cair
          if (espera) L.arte.aro(e.dimension, "cl", q, 1.15, espera + 1);
        }, 14);
      }
    });
  fecha(e, L, 78, 40);
}
/** corrente rasteira que prende por 1 s: ande de lado ou esquive */
function correntes(e: Entity, L: Luta, alvo: Player) {
  let para = up(alvo.location, 1);
  let vez = -1;
  em(e, L, 1, () => {
    vez = L.vez;
    setAcao(e, 18);
    parada(e, 26);
    vira(e, L, rumo(e.location, alvo.location));
    sound(e.dimension, "random.anvil_land", e.location, 0.4, 0.7);
  });
  mira(e, L, alvo, 1, 15, 5, (q) => (para = q));
  em(e, L, 11, () => avisoVoo(L, e, L.dir, para, 0.75, 16));
  em(e, L, 13, () => setAcao(e, 19));
  em(e, L, 15, () => {
    const d = trava(e, L);
    const de = add(up(e.location, 1.2), mul(d, 0.8));
    sound(e.dimension, "random.anvil_use", de, 0.6, 0.6);
    conta("solta:correntes");
    clarao(e, d, 1.2, 1.2);
    voo(L, e, de, norm(sub(para, de)), {
      vel: 0.75,
      dano: DANO.corrente,
      oque: "correntes",
      malha: "cle_corrente",
      depois: (p) => {
        p.clearVelocity();
        p.addEffect("slowness", PRISAO, { amplifier: 7, showParticles: false });
        for (const h of [0.3, 1, 1.6]) fx(p.dimension, "fendas:runes", up(p.location, h), { color: OURO, radius: 0.6, count: 6 });
        L.arte.segue(ef(e, "cl_grilhao", p.location, CEU, { ticks: PRISAO }), () => (living(p) ? { pos: p.location } : undefined));
        // fase 2: quem foi preso ainda leva outro golpe, que só começa depois de solto
        if (L.fase !== 1 || L.elo || L.vez !== vez || !(cleTeste.fixo.emenda ?? rand.next() < 0.6)) return;
        L.vez++;
        L.aberto = false;
        setAcao(e, 0);
        segue(e, L, PRISAO + 2, p);
      },
    });
  });
  fecha(e, L, 23, duro(L) ? 18 : 30);
}
/** duas lanças fortes, a segunda mirada depois da primeira */
function dupla(e: Entity, L: Luta, alvo: Player) {
  let para = up(alvo.location, 1);
  em(e, L, 1, () => {
    setAcao(e, 5);
    parada(e, 32);
    vira(e, L, rumo(e.location, alvo.location));
    para = up(alvo.location, 1);
    sound(e.dimension, "mob.evocation_illager.prepare_attack", e.location, 1, 0.8);
    clarao(e, L.dir, 1.9, 1.4);
  });
  em(e, L, 11, () => setAcao(e, 21));
  em(e, L, 12, () => avisoVoo(L, e, L.dir, para, 0.75, 16));
  em(e, L, 20, () => avisoVoo(L, e, L.dir, para, 0.75, 16));
  mira(e, L, alvo, 1, 15, 4, (q) => (para = q));
  em(e, L, 15, () => lanca(e, L, para, 0.75, DANO.dupla, "dupla"));
  mira(e, L, alvo, 15, 23, 4, (q) => (para = q));
  em(e, L, 23, () => lanca(e, L, para, 0.75, DANO.dupla, "dupla"));
  fecha(e, L, 30, 40);
}

export function comeca(e: Entity, L: Luta, g: Golpe, alvo: Player, elo = 0) {
  cancela(e, L);
  L.elo = elo;
  L.golpe = g;
  L.ultimo = g;
  conta("usa:" + g);
  const ate = ({ some: SOME_RECARGA, chuva: 220, correntes: 140, dupla: 100, espinhos: 90, requiem: 260 } as Partial<Record<Golpe, number>>)[g];
  if (ate) L.recarga[g] = now() + ate;
  if (g === "lancas") lancas(e, L, alvo);
  else if (g === "espinhos") espinhos(e, L, alvo);
  else if (g === "varre") varre(e, L, alvo);
  else if (g === "some") some(e, L, alvo);
  else if (g === "chuva") chuva(e, L);
  else if (g === "correntes") correntes(e, L, alvo);
  else if (g === "requiem") requiem(e, L);
  else dupla(e, L, alvo);
}

// ======================= ritual =======================
function tiraSelos(R: Ritual) {
  R.fim = true;
  for (const s of R.selos) {
    try {
      if (!s.isValid) continue;
      fx(s.dimension, "fendas:smoke", s.location, { color: TREVA, count: 12, radius: 0.4, size: 0.5, speed: 0.6 });
      s.remove();
    } catch (x) {
      log("clériga: não consegui tirar um selo", String(x));
    }
  }
  R.selos = [];
}
/** lugares dos selos: 5 a 8 blocos dela, à vista, com chão; aperta o raio só se o lugar for pequeno */
function lugaresDeSelo(e: Entity, n: number): Vector3[] {
  const c = e.location;
  const postos: Vector3[] = [];
  const a0 = rand.next() * Math.PI * 2;
  for (const raios of [[6.5, 5.5, 7.5], [4, 3]])
    for (let i = 0; i < n * 3 && postos.length < n; i++) {
      const a = a0 + (i / n) * Math.PI * 2 + Math.floor(i / n) * (Math.PI / n / 1.5);
      for (const r of raios) {
        const q = lugar(e, add(c, { x: Math.cos(a) * r, y: 0, z: Math.sin(a) * r }), c.y);
        if (!q || postos.some((o) => distXZ(o, q) < 2.5) || !livre(e, up(c, 1.6), up(q, 1.6))) continue;
        const d = distXZ(q, c);
        if (d < Math.min(...raios) - 0.8 || d > 8) continue;
        postos.push(up(q, 0.8));
        break;
      }
    }
  return postos;
}
function nascemSelos(e: Entity, L: Luta, R: Ritual) {
  const n = numSelos(alvos(e, 32).length);
  for (const q of lugaresDeSelo(e, n)) {
    try {
      const s = e.dimension.spawnEntity(SELO as any, q);
      s.addTag(MARCA_SELO);
      s.addTag("fendas_boss_add"); // a sala de chefe o leva junto quando a luta é desfeita
      s.addTag("fendas_inimigo"); // a mira presa trava nele
      s.setDynamicProperty("fendas:posto", q);
      R.selos.push(s);
      ef(e, "cle_pilar", up(q, -0.8), CEU, { tam: 0.35 });
      ef(e, "cl_clarao", up(q, 0.5), CEU, { tam: 1.5 });
    } catch (x) {
      log("clériga: não consegui criar o selo", SELO, String(x));
      break;
    }
  }
  conta("selos:" + R.selos.length);
  if (!R.selos.length) {
    log("clériga: ritual sem selos, desfeito", e.location.x.toFixed(0), e.location.y.toFixed(0), e.location.z.toFixed(0));
    L.rit = undefined;
    return fecha(e, L, 1, 40);
  }
  R.prazoEm = now() + RITUAL.prazo;
  R.pulsoEm = now() + 30;
  R.curaEm = now() + 20;
  setAcao(e, 9);
}
/** vai ao centro, ajoelha e começa: fase 2 e fase 3, no máximo dois por luta */
export function ritual(e: Entity, L: Luta) {
  cancela(e, L);
  if (L.rit) tiraSelos(L.rit);
  const R: Ritual = (L.rit = { selos: [], prazoEm: 0, curado: 0, curaEm: 0, pulsoEm: 0, roda: 0, voz: 0, carregando: new Set(), alvos: new Map(), fim: false, prazo: false });
  L.golpe = "ritual";
  L.rituais++;
  L.ocupadoAte = L.livreEm = now() + 1e7;
  conta("ritual");
  e.addEffect("resistance", 40, { amplifier: 3, showParticles: false });
  em(e, L, 1, () => {
    setAcao(e, 20);
    sound(e.dimension, "mob.wither.spawn", e.location, 0.5, 1.5);
    for (const p of alvos(e, 5)) empurra(p, rumo(e.location, p.location), 1.3, 0.35); // abre espaço, sem ferir
  });
  const fora = sumir(e, L, 14);
  const fim = surgir(e, L, fora + 2, () => lugar(e, L.casa, L.casa.y));
  em(e, L, fim, () => {
    setAcao(e, 9);
    parada(e, RITUAL.prazo + 100);
    sound(e.dimension, "mob.evocation_illager.prepare_summon", e.location, 1, 0.5);
    nascemSelos(e, L, R);
  });
}
/**
 * Um selo carrega e solta um pulso lento; ninguém é mirado por dois da mesma voz.
 * Voz 0: a lança de sombra. Voz 1 (só no primeiro ritual, alternada): o grilhão dourado, mais rápido e sem prender.
 */
function pulsa(e: Entity, L: Luta, R: Ritual, voz: number) {
  const vivos = R.selos.filter(living);
  const malha = voz ? "cle_corrente" : "cle_lanca";
  for (let k = 0; k < vivos.length; k++) {
    const s = vivos[(R.roda + k) % vivos.length];
    if (R.carregando.has(s.id)) continue;
    const alvo = porDistancia(s, playersNear(s.dimension, s.location, 18).filter((p) => living(p) && !R.alvos.has(p.id + "|" + voz) && livre(e, s.location, up(p.location, 1))))[0];
    if (!alvo) continue;
    const chave = alvo.id + "|" + voz;
    R.roda = (R.roda + k + 1) % vivos.length;
    R.carregando.add(s.id);
    R.alvos.set(chave, s.id);
    conta("carrega:" + alvo.id);
    const solta = () => {
      R.carregando.delete(s.id);
      R.alvos.delete(chave);
    };
    const vale = () => L.rit === R && !R.fim && living(s) && living(e) && living(alvo);
    let para = up(alvo.location, 1);
    sound(s.dimension, voz ? "block.amethyst_block.chime" : "block.enchanting_table.use", s.location, 1, voz ? 0.5 : 0.6);
    ef(e, "cl_clarao", up(s.location, 0.5), CEU, { tam: 1.1 });
    // a mira do selo trava no 9: daí até sair, a faixa no chão é o caminho do pulso
    system.runTimeout(() => {
      if (!vale()) return;
      const de = up(s.location, 0.5);
      const vel = voz ? 0.5 : 0.35;
      const d = rumo(de, para);
      const chega = alcanceVoo(e, de, norm(sub(para, de)), vel);
      const fim = Math.max(1, distXZ(de, para) + 1);
      const ate = Math.min(fim, chega + distXZ(de, e.location));
      marcado(L, L.arte.faixa(e.dimension, "cl", { x: de.x, y: piso(e), z: de.z }, d, 0.3, ate, 0.7, Math.ceil(ate / vel) + 4));
    }, 10);
    for (let t = 1; t <= 9; t++)
      system.runTimeout(() => {
        if (!vale()) return;
        para = up(alvo.location, 1);
        if (t % 3 === 1) fx(s.dimension, "fendas:converge", up(s.location, 0.5), { color: voz ? OURO : VIOLETA, count: 8, radius: 0.9 });
      }, t);
    system.runTimeout(() => {
      if (!vale()) return solta();
      const de = up(s.location, 0.5);
      conta("pulso");
      conta("pulso:" + voz);
      sound(s.dimension, voz ? "random.anvil_use" : "mob.vex.charge", de, voz ? 0.4 : 0.7, voz ? 1.6 : 0.7);
      voo(L, e, de, norm(sub(para, de)), { vel: voz ? 0.5 : 0.35, dano: DANO.pulso, oque: "pulso", malha, tam: 0.6, fim: solta, vale: () => L.rit === R }); // o ritual acabou: a sombra no ar se desfaz
    }, 14);
    return;
  }
}
/** os selos caíram: ela desaba, exposta */
function quebra(e: Entity, L: Luta, R: Ritual) {
  tiraSelos(R);
  L.rit = undefined;
  L.vez++;
  limpaAvisos(L);
  ef(e, "cl_impacto", up(e.location, 1.2), CEU, { tam: 3 });
  L.golpe = "ritual";
  L.aberto = true;
  conta("quebra");
  setAcao(e, 10);
  parada(e, RITUAL.caida);
  sound(e.dimension, "random.glass", e.location, 1, 0.5);
  sound(e.dimension, "mob.wither.hurt", e.location, 0.9, 1.3);
  ef(e, "cle_pilar", e.location, CEU, { tam: 0.8 });
  aviso(alvos(e, 40), " ", "§eO ritual se partiu!");
  em(e, L, 16, () => setAcao(e, 11));
  em(e, L, RITUAL.caida, () => {
    L.aberto = false;
    L.golpe = undefined;
    L.livreEm = now() + 12;
    setAcao(e, 0);
    conta("levanta");
  });
  L.ocupadoAte = now() + RITUAL.caida;
  L.livreEm = L.ocupadoAte + 12;
}
/** o prazo acabou: aviso longo e uma onda. Esquive quando ela chegar, pule ou corra para além do alcance */
function prazo(e: Entity, L: Luta, R: Ritual) {
  R.prazo = true;
  conta("prazo");
  setAcao(e, 3);
  sound(e.dimension, "mob.warden.sonic_charge", e.location, 1, 1);
  for (let t = 1; t < RITUAL.aviso; t += 6)
    em(e, L, t, () => fx(e.dimension, "fendas:converge", up(e.location, 1.5), { color: t > 16 ? OURO : VIOLETA, count: 24, radius: 3 }));
  const c = () => e.location;
  limpaAvisos(L);
  marcado(L, L.arte.aro(e.dimension, "cl", chao(e.dimension, c()), RITUAL.raioOnda, RITUAL.aviso + Math.ceil(RITUAL.raioOnda / RITUAL.passoOnda)));
  clarao(e, L.dir, 2.4, 2.4);
  em(e, L, RITUAL.aviso, () => {
    tiraSelos(R);
    ef(e, "cl_anel_onda", up(c(), 0.05));
    L.rit = undefined;
    setAcao(e, 4);
    conta("onda");
    ef(e, "cle_onda", up(c(), 0.1), CEU, { tam: 2.4 });
    sound(e.dimension, "mob.warden.sonic_boom", c(), 1, 0.8);
  });
  const passos = anel(e, L, RITUAL.aviso, RITUAL.raioOnda, DANO.onda, "onda");
  fecha(e, L, RITUAL.aviso + passos, 60);
}
/** conduz o ritual a cada passo da luta */
function cuidaRitual(e: Entity, L: Luta) {
  const R = L.rit;
  if (!R || !R.prazoEm) return;
  const t = now();
  parada(e, 12);
  for (const s of R.selos) {
    if (!living(s)) continue;
    const q = s.getDynamicProperty("fendas:posto") as Vector3 | undefined;
    if (q && Math.hypot(s.location.x - q.x, s.location.y - q.y, s.location.z - q.z) > 0.2) s.teleport(q); // flutua no lugar
    fx(e.dimension, "fendas:streak", up(s.location, 0.5), { color: OURO, dir: norm(sub(up(e.location, 1), s.location)), radius: 1.5, size: 0.06, life: 0.4 });
  }
  if (!R.selos.some(living)) return quebra(e, L, R);
  const h = health(e);
  if (h && t >= R.curaEm) {
    R.curaEm = t + 20;
    const quanto = Math.min(RITUAL.cura, RITUAL.teto - R.curado);
    if (quanto > 1e-6) {
      const antes = h.currentValue;
      h.setCurrentValue(Math.min(h.effectiveMax, antes + quanto * h.effectiveMax));
      R.curado += quanto;
      if (h.currentValue > antes) ef(e, "cl_clarao", up(e.location, 2.2), CEU, { tam: 1.4 });
      if (h.currentValue > antes) fx(e.dimension, "fendas:converge", up(e.location, 1), { color: OURO, count: 10, radius: 1.4 });
    }
  }
  if (R.prazo) return;
  if (t >= R.prazoEm) return prazo(e, L, R);
  if (!cleTeste.semPulso && t >= R.pulsoEm) {
    // primeiro ritual: duas vozes em tempos alternados. Segundo: um pulso por vez, como sempre foi
    const duas = L.fase === 1;
    R.pulsoEm = t + (duas ? 20 : 30);
    pulsa(e, L, R, duas ? (cleTeste.fixo.voz ?? R.voz++ % 2) : 0);
  }
}

// ======================= condução =======================
hurtHooks.push((ev) => {
  const alvo = ev.hurtEntity;
  const causa = ev.damageSource.cause as string;
  const forcado = causa === "override" || causa === "selfDestruct" || causa === "void";
  if (alvo.typeId === SELO) {
    if (forcado) return;
    // só jogador quebra selo, sempre em dois golpes (a força do personagem não pula o ritual)
    if (ev.damageSource.damagingEntity?.typeId !== "minecraft:player") return void (ev.cancel = true);
    const max = alvo.getComponent("minecraft:health")?.effectiveMax ?? 20;
    ev.damage = max * 0.55;
    return;
  }
  const L = lutas.get(alvo.id);
  if (!L || forcado) return;
  if (L.sumida) return void (ev.cancel = true);
  if (L.rit?.selos.some(living)) ev.damage *= RITUAL.guarda;
  else if (L.aberto) ev.damage *= 1.25;
});
world.afterEvents.entityHurt.subscribe((ev) => {
  const s = ev.hurtEntity;
  try {
    if (!s.isValid || s.typeId !== SELO) return;
    const morto = !living(s);
    s.setProperty("fendas:acao", morto ? 2 : 1);
    sound(s.dimension, morto ? "random.glass" : "block.amethyst_block.hit", s.location, 1, morto ? 0.8 : 1);
    fx(s.dimension, "fendas:shards", up(s.location, 0.5), { color: morto ? OURO : VIOLETA, count: morto ? 18 : 6, speed: 4, size: 0.1 });
    if (!morto) system.runTimeout(() => living(s) && s.setProperty("fendas:acao", 0), 6);
  } catch (x) {
    umaVez("animar o selo falhou", x);
  }
});
function desfaz(id: string, L: Luta) {
  L.vez++;
  if (L.rit) tiraSelos(L.rit);
  L.rit = undefined;
  L.arte.limpa();
  lutas.delete(id);
}
let ciclo = 0;
system.runInterval(() => {
  // chefe removido (chunk descarregado, recolhido): os selos vão junto
  for (const [id, L] of lutas) if (!L.e.isValid) (log("clériga: chefe sumiu do mundo, luta desfeita"), desfaz(id, L));
  // selo que sobrou de um mundo recarregado no meio do ritual
  if (++ciclo % 5) return;
  const meus = new Set([...lutas.values()].flatMap((L) => L.rit?.selos.map((s) => s.id) ?? []));
  for (const d of ["overworld", "nether", "the_end"]) {
    try {
      for (const s of world.getDimension(d).getEntities({ tags: [MARCA_SELO] })) if (living(s) && !meus.has(s.id)) s.remove();
    } catch (x) {
      umaVez("varrer selos órfãos falhou", x);
    }
  }
}, 20);

const SUBTITULOS = ["§7A vela ainda arde, sozinha.", "§dNinguém ouve estas preces.", "§eSó a noite responde."];
function trocaFase(e: Entity, L: Luta, fase: number) {
  L.fase = fase;
  conta("fase" + (fase + 1));
  ef(e, "cl_impacto", up(e.location, 1.4), CEU, { tam: fase ? 3 : 1.8 });
  aviso(alvos(e, 40), "§5Clériga Corrompida", SUBTITULOS[fase]);
  if (!fase) {
    L.livreEm = now() + 20;
    return void sound(e.dimension, "mob.evocation_illager.ambient", e.location, 1, 0.6);
  }
  ritual(e, L);
}

function escolhe(e: Entity, L: Luta, alvo: Player): Golpe | undefined {
  const d = distXZ(alvo.location, e.location);
  const t = now();
  const pode = (g: Golpe) => t >= (L.recarga[g] ?? 0);
  const op: [Golpe, number][] = [];
  if (d <= 3.7) op.push(["varre", 7]);
  if (d > 3) op.push(["lancas", L.fase >= 2 ? 2 : 5]);
  else op.push(["lancas", 1]);
  if (d <= 13 && pode("espinhos")) op.push(["espinhos", 3]);
  if (pode("some") && (d <= 4 || d > 9)) op.push(["some", 4]);
  if (L.fase >= 1 && pode("correntes") && d <= 13) op.push(["correntes", 4]);
  if (L.fase === 1 && pode("requiem") && d <= REQUIEM.raio) op.push(["requiem", 5]);
  if (L.fase >= 2) {
    if (pode("chuva")) op.push(["chuva", 6]);
    if (pode("dupla") && d > 3) op.push(["dupla", 4]);
  }
  const pesos = op.map(([g, w]) => [g, g === L.ultimo ? w * 0.3 : w] as [Golpe, number]);
  let s = rand.next() * pesos.reduce((a, x) => a + x[1], 0);
  for (const [g, w] of pesos) if ((s -= w) <= 0) return g;
  return undefined;
}
/** chamado por enemies.ts no lugar da IA comum */
export function lutaCleriga(e: Entity, fase: number) {
  let L = lutas.get(e.id);
  const alvo = porDistancia(e, alvos(e, 28))[0];
  if (!L) {
    if (!alvo) return;
    lutas.set(e.id, (L = { e, fase: 0, casa: chao(e.dimension, e.location), dir: CEU, vez: 0, ocupadoAte: 0, livreEm: 0, recarga: {}, vistoEm: now(), rituais: 0, bruto: new Map(), arte: (cleTeste.arte = new Desenhos(MAX_EFEITOS)), avisos: [] }));
    setAcao(e, 0); // o mundo pode ter recarregado no meio de um golpe
  }
  const t = now();
  const antes = L.vistoEm;
  const sozinha = t - antes > 200; // antes de atualizar: quem volta depois também a pega inteira
  if (alvo) L.vistoEm = t;
  if (sozinha) {
    conta("recomeça");
    log("clériga: recomeça, sem ninguém por", t - antes, "ticks; alvo agora:", alvo ? "sim" : "não");
    volta(e, L);
    desfaz(e.id, L);
    esqueceChefe(e.id);
    health(e)?.resetToMaxValue();
    e.teleport(L.casa);
    setAcao(e, 0);
    return;
  }
  if (!alvo) return;
  if (!L.apresentado) {
    L.apresentado = true;
    return trocaFase(e, L, 0);
  }
  if (L.rit) return cuidaRitual(e, L);
  // uma fase de cada vez: um golpe enorme não pula o primeiro ritual, e a cura não devolve a fase
  if (fase > L.fase && L.golpe !== "ritual") return trocaFase(e, L, L.fase + 1);
  if (t < getMarks(e).stunUntil) return;
  if (t >= L.ocupadoAte && !L.sumida) {
    parada(e, 12);
    vira(e, L, rumo(e.location, alvo.location));
    // ela não tem gravidade: não fica pendurada no ar nem sai do salão
    const q = chao(e.dimension, e.location);
    if (e.location.y - q.y > 0.8) e.teleport(q);
    if (e.hasTag("fendas_boss_arena") && distXZ(e.location, L.casa) > ARENA + 2) e.teleport(L.casa);
  }
  if (t < L.livreEm || cleTeste.pausa) return;
  const ar = antiaereo(e, "cleriga", L); // a corrente traz quem voa ao chão
  if (ar) return void ((L.aberto = false), (L.golpe = undefined), (L.ocupadoAte = L.livreEm = t + ar));
  const vez = alvoDaVez(e, porDistancia(e, alvos(e, 28)), L.alvo) ?? alvo;
  const g = escolhe(e, L, vez);
  if (!g) return;
  L.alvo = vez.id;
  comeca(e, L, g, vez);
}
/** morte da chefe ou luta desfeita */
export function morreCleriga(e: Entity) {
  esqueceChefe(e.id);
  const L = lutas.get(e.id);
  if (L) desfaz(e.id, L);
}
