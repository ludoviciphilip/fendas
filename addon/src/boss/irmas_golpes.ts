/**
 * Golpes das Três Irmãs (a luta está em boss/irmas.ts). Cada golpe é uma linha do tempo na fila da luta: morre se a irmã
 * cair, mudar de forma ou perder a postura. Os perigos que ficam no chão (poça, chuva, luzes, anéis) são memória; o
 * desenho deles e dos golpes são malhas quadro a quadro (scripts/gen_vfx.py, prefixo ir_), que somem sozinhas: nunca sobra
 * bloco. Tempos em ticks (20 = 1 s); `impactos` são contados do começo do golpe.
 */
import { Entity, Player, Vector3 } from "@minecraft/server";
import { chao } from "../classes/golpe_util";
import { getRT } from "../combat/state";
import { RGBA, add, dealDamage, distXZ, fx, living, mul, norm, now, rand, sound, sub, up } from "../core/util";
import { golpe } from "../combat/guarda_dados";
import { Vfx, apaga, vfx } from "../core/vfx";
import { estica, junto, leva, viajante } from "../magia/vfx_segue";
import { Clipe, COROA, DUAS_MAOS, Forma, IMPACTO, PONTAS } from "./irmas_pontas";

export type Qual = "hag" | "triste" | "maj";
export type Papel = "principal" | "apoio" | "observa" | "final";
/** valores de fendas:estado (contrato dos modelos) */
export const EST = { idle: 0, anda: 1, observa: 2, golpe1: 3, golpe2: 4, magia: 5, solta: 6, area: 7, passo: 8, cansada: 9, luto: 10, cai: 11 } as const;

/** dano antes da faixa: o mesmo degrau da Clériga (leve 7 a 8, forte 12, no máximo 14). Golpe que acerta várias vezes
 *  soma menos que uma vida com ferro completo. `gota` é o contínuo, por segundo */
export const DANO = { bracada: 10, torta: 12, caldo: 6, patada: 12, pancada: 14, garrafa: 7, lamento: 8, luz: 7, lanterna: 7, fogo: 12, galhada: 7, julgamento: 14, cetro: 10, raio: 10, onda: 14, gota: 2, pingo: 1 };
export const TETO = { pocas: 3, luzes: 6, chuvas: 2, chamadas: 36 };

export interface Irma {
  q: Qual;
  e: Entity;
  /** vida dela, lida fora do evento de dano (dentro dele o motor mente) */
  vida: number;
  brejo: boolean;
  caida: boolean;
  papel: Papel;
  /** muda a cada golpe ou corte: passos antigos deixam de valer */
  vez: number;
  livreEm: number;
  ocupadaAte: number;
  golpe?: string;
  ultimo?: string;
  /** brecha: sofre 25% a mais */
  abertaAte: number;
  veuAte: number;
  intocavelAte: number;
  recarga: Record<string, number>;
  herdou: Qual[];
  /** direção travada do golpe */
  dir: Vector3;
  posto: Vector3;
  estado: number;
  /** avisos no chão do golpe em andamento: saem junto se o golpe for cortado */
  avisos: Entity[];
}

export interface Perigo {
  tipo: "poca" | "chuva" | "luz" | "anel";
  dona: Qual;
  pos: Vector3;
  raio: number;
  nasce: number;
  ate: number;
  dano: number;
  vel?: number;
  alvo?: string;
  ja?: Set<string>;
}

export interface Passo {
  t: number;
  dona?: Irma;
  vez: number;
  f: () => void;
}

export interface Cena {
  chao: number;
  arena: { x0: number; x1: number; z0: number; z1: number };
  fogo: Vector3;
  fila: Passo[];
  perigos: Perigo[];
  irmas: Irma[];
  /** gente viva dentro da arena neste tick */
  gente: Player[];
  /** quando cada golpe cheio cai, para dois nunca caírem juntos */
  marcados: { t: number; q: Qual; investida?: boolean; grande?: boolean }[];
  batido: Map<string, number>;
  /** onde um golpe marcado vai cair, até quando (quem está fora escapa) */
  zonas: Zona[];
  /** o desenho de cada perigo vivo */
  desenhos: Map<Perigo, Entity[]>;
}
export interface Zona {
  ate: number;
  q: Qual;
  oque: string;
  dentro: (p: Vector3) => boolean;
}
export function zona(C: Cena, I: Irma, ticks: number, oque: string, dentro: Zona["dentro"]) {
  C.zonas.push({ ate: now() + ticks, q: I.q, oque, dentro });
}
const disco = (c: Vector3, r: number) => (p: Vector3) => distXZ(p, c) <= r;

export const formaDe = (I: Irma): Forma => (I.q === "hag" && I.brejo ? "brejo" : I.q);
/** ponto(s) do corpo de onde o efeito sai, no instante do impacto do clipe */
function noCorpo(I: Irma, [frente, alto, direita]: [number, number, number]): Vector3 {
  const o = I.e.location,
    d = I.dir;
  return { x: o.x + d.x * frente - d.z * direita, y: o.y + alto, z: o.z + d.z * frente + d.x * direita };
}
export function pontas(I: Irma, c: Clipe): Vector3[] {
  const f = formaDe(I),
    m = PONTAS[f][c];
  return c === "area" && DUAS_MAOS.includes(f) ? [noCorpo(I, m), noCorpo(I, [m[0], m[1], -m[2]])] : [noCorpo(I, m)];
}
export const coroa = (I: Irma) => noCorpo(I, COROA);
function clarao(I: Irma, c: Clipe, tam = 1) {
  for (const q of pontas(I, c)) arte(I, `clarao_${I.q}`, q, tam);
}
/** altura do chão neste ponto: o poço fica um bloco abaixo e o anel de pedras meio bloco acima */
export function solo(C: Cena, p: Vector3): Vector3 {
  const e = C.irmas.find((i) => i.e.isValid)?.e;
  return e ? chao(e.dimension, { x: p.x, y: C.chao, z: p.z }, 3) : { x: p.x, y: C.chao, z: p.z };
}

/** o que aconteceu, para o teste: [o que, tick, valor] */
export const registro: [string, number, number?][] = [];
export const anota = (s: string, v?: number) => {
  if (registro.length < 4000) registro.push([s, now(), v]);
};

// ------------------------------------------------------------------ partículas com teto
let tickFx = -1,
  chamadas = 0;
export const teto = { maior: 0 };
/** no máximo TETO.chamadas pedidos por tick na luta inteira (Switch com cinco pessoas) */
export function poe(e: Entity, id: string, pos: Vector3, o: Parameters<typeof fx>[3] = {}) {
  if (tickFx !== now()) (tickFx = now()), (chamadas = 0);
  if (chamadas >= TETO.chamadas) return;
  teto.maior = Math.max(teto.maior, ++chamadas);
  fx(e.dimension, id, pos, o);
}

// ------------------------------------------------------------------ malhas quadro a quadro
/** o que já foi desenhado, para o teste */
export const desenhado: string[] = [];
/** um efeito `ir_` na dimensão dela; `tam` multiplica, `dir` é para onde ele olha */
export function arte(I: Irma, qual: string, pos: Vector3, tam = 1, dir: Vector3 = I.dir): Entity | undefined {
  if (!I.e.isValid) return undefined;
  if (desenhado.length < 4000) desenhado.push(qual);
  return vfx(I.e.dimension, `ir_${qual}` as Vfx, pos, dir, { tam });
}
/** aro no chão do tamanho real da área, com o desenho da irmã; sai no golpe ou quando ele é cortado */
function aviso(C: Cena, I: Irma, pos: Vector3, raio: number, ticks: number) {
  const e = arte(I, `aviso_${I.q}`, up(pos, 0.05), raio);
  if (!e) return;
  I.avisos.push(e);
  em(C, undefined, ticks, () => apaga(e));
}
/** faixa no chão de `de` por `comprimento` blocos, em pedaços de 2 x `tam` */
function trilho(C: Cena, I: Irma, de: Vector3, d: Vector3, comprimento: number, ticks: number, tam = 1) {
  for (let s = tam; s - tam < comprimento - 0.5; s += 2 * tam) {
    const e = arte(I, "trilho", up(solo(C, add(de, mul(d, Math.min(s, Math.max(tam, comprimento - tam))))), 0.05), tam, d);
    if (!e) continue;
    I.avisos.push(e);
    em(C, undefined, ticks, () => apaga(e));
  }
}
/** o desenho de um corpo a corpo, no quadro do impacto */
function talho(I: Irma, alcance: number) {
  const [qual, raio] = I.q === "hag" ? ["garra", 1.9] : I.q === "triste" ? ["varre", 2.35] : ["cetro", 2.2];
  arte(I, qual as string, up(I.e.location, 1), alcance / (raio as number));
}

export const VERDE: RGBA = [0.35, 1, 0.45, 1];
export const BREJO: RGBA = [0.45, 0.55, 0.16, 0.9];
export const PALIDO: RGBA = [0.65, 0.78, 1, 0.9];
export const AGUA: RGBA = [0.4, 0.55, 0.85, 0.7];

// ------------------------------------------------------------------ linha do tempo
export function em(C: Cena, I: Irma | undefined, t: number, f: () => void) {
  C.fila.push({ t: now() + Math.max(1, t), dona: I, vez: I?.vez ?? 0, f });
}
export function mostra(I: Irma, estado: number) {
  if (!I.e.isValid) return;
  if (I.estado === estado) return;
  I.estado = estado;
  anota("estado:" + I.q, estado);
  I.e.setProperty("fendas:estado", estado);
}
/** clipes que seguram o último quadro só repetem passando por outro estado antes */
export function toca(C: Cena, I: Irma, estado: number) {
  if (I.estado !== estado) return mostra(I, estado);
  mostra(I, EST.idle);
  em(C, I, 2, () => mostra(I, estado));
}
export const guinada = (d: Vector3) => ({ x: 0, y: (Math.atan2(-d.x, d.z) * 180) / Math.PI });
export const rumo = (a: Vector3, b: Vector3): Vector3 => norm({ x: b.x - a.x, y: 0, z: b.z - a.z });
export function vira(I: Irma, para: Vector3) {
  if (distXZ(I.e.location, para) < 0.1) return;
  I.dir = rumo(I.e.location, para);
  I.e.setRotation(guinada(I.dir));
}
/** acompanha o alvo até `trava` ticks do começo e para */
function mira(C: Cena, I: Irma, alvo: Player, trava: number) {
  for (let t = 1; t <= trava; t++) em(C, I, t, () => living(alvo) && vira(I, alvo.location));
}

// ------------------------------------------------------------------ dano
const esquivando = (p: Player) => now() < getRT(p).dodgeUntil;
/** golpe de uma irmã: esquiva evita, e dois golpes na mesma pessoa nunca caem a menos de meio segundo */
export function acerta(C: Cena, I: Irma, p: Player, dano: number, oque: string): boolean {
  if (!living(p) || esquivando(p)) return false;
  if (now() < (C.batido.get(p.id) ?? 0)) return false;
  if (!golpe("irmas:" + oque, () => dealDamage(p, dano, I.e.isValid ? I.e : undefined, "entityAttack"))) return false;
  C.batido.set(p.id, now() + 10);
  anota("acerto:" + oque, dano);
  arte(I, `splash_${I.q}`, up(p.location, 0.2), 0.45);
  return true;
}
/** dano contínuo: sem autor, então não empurra */
export function goteja(p: Player, dano: number, oque: string) {
  if (!living(p)) return;
  if (dealDamage(p, dano, undefined, "magic")) anota("gota:" + oque, dano);
}
const nivel = (C: Cena, p: Player) => Math.abs(p.location.y - C.chao) < 2.2;
/** quem está no leque à frente; `abre` é o cosseno mínimo */
function leque(C: Cena, I: Irma, alcance: number, abre: number, largura = 0): Player[] {
  const o = I.e.location;
  return C.gente.filter((p) => {
    const l = distXZ(o, p.location);
    if (l > alcance || !nivel(C, p)) return false;
    if (l < 1.2) return true;
    const r = rumo(o, p.location);
    const frente = r.x * I.dir.x + r.z * I.dir.z;
    if (frente < abre) return false;
    return !largura || Math.abs(r.x * I.dir.z - r.z * I.dir.x) * l <= largura;
  });
}
const gira = (d: Vector3, graus: number): Vector3 => {
  const a = (graus * Math.PI) / 180;
  return { x: d.x * Math.cos(a) - d.z * Math.sin(a), y: 0, z: d.x * Math.sin(a) + d.z * Math.cos(a) };
};
const noChao = (C: Cena, p: Vector3): Vector3 => solo(C, p);
export function clareia(C: Cena, p: Vector3, folga = 1.5): Vector3 {
  const a = C.arena;
  return solo(C, { x: Math.min(a.x1 - folga, Math.max(a.x0 + folga, p.x)), y: C.chao, z: Math.min(a.z1 - folga, Math.max(a.z0 + folga, p.z)) });
}
export const sozinho = (C: Cena) => C.gente.length <= 1;
/**
 * Todo efeito que fica passa por aqui. Sozinho há no máximo UM vivo por vez; em grupo, o teto de cada tipo. Assim sempre
 * sobra chão livre e o golpe marcado nunca cai em cima de duas outras coisas.
 */
export function efeito(C: Cena, P: Perigo): boolean {
  const iguais = () => C.perigos.filter((x) => x.tipo === P.tipo);
  if (P.tipo === "poca" && iguais().length >= (sozinho(C) ? 1 : TETO.pocas)) C.perigos.splice(C.perigos.indexOf(iguais()[0]), 1);
  if (sozinho(C) && C.perigos.length) return false;
  if ((P.tipo === "luz" && iguais().length >= TETO.luzes) || (P.tipo === "chuva" && iguais().length >= TETO.chuvas)) return false;
  C.perigos.push(P);
  anota("efeito:" + P.tipo, C.perigos.length);
  return true;
}
export function poePoca(C: Cena, dona: Qual, pos: Vector3, raio: number) {
  const dura = sozinho(C) ? 60 : 120;
  efeito(C, { tipo: "poca", dona, pos: noChao(C, pos), raio, nasce: now() + 10, ate: now() + 10 + dura, dano: DANO.gota });
}

// ------------------------------------------------------------------ golpes
export interface Golpe {
  /** quando cai, contado do começo; vazio = não é golpe cheio */
  impactos: number[];
  /** quanto a irmã fica ocupada */
  dura: number;
  /** distância do alvo em que faz sentido */
  perto?: number;
  longe?: number;
  /** corpo a corpo: [clipe, folga além da ponta do braço] = alcance */
  corpo?: [Clipe, number];
  /** deixa algo na arena: sozinho, só com a arena limpa */
  efeito?: boolean;
  /** vai para cima: só a irmã que lidera, e nunca duas ao mesmo tempo */
  investida?: boolean;
  /** golpe de 12 ou mais: outro grande, de outra irmã, não cai nos 2 s em volta */
  grande?: boolean;
  peso: number;
  recarga?: number;
  faz: (C: Cena, I: Irma, alvo: Player) => void;
}

export const alcanceDe = (I: Irma, G: Golpe): number => (G.corpo ? PONTAS[formaDe(I)][G.corpo[0]][0] + G.corpo[1] : (G.longe ?? 99));

/** corte com o corpo: pose que segura, mira que trava, e o clipe começando para o impacto cair no quadro certo */
function corte(clipe: "golpe1" | "golpe2", impacto: number, folga: number, abre: number, dano: number, oque: string, som: string, tom: number, largura = 0, pose: number = EST.observa): Golpe {
  return {
    impactos: [impacto],
    dura: impacto + 20,
    corpo: [clipe, folga],
    peso: 6,
    faz: (C, I, alvo) => {
      const alcance = PONTAS[formaDe(I)][clipe][0] + folga;
      mostra(I, pose);
      vira(I, alvo.location);
      sound(I.e.dimension, som, I.e.location, 1.4, tom);
      anota("aviso:" + oque);
      zona(C, I, impacto, oque, disco({ ...I.e.location }, alcance));
      mira(C, I, alvo, impacto - 6);
      // o golpe estreito e demorado marca a faixa depois que a mira trava
      if (largura) em(C, I, impacto - 5, () => trilho(C, I, I.e.location, I.dir, alcance, 5, largura / 1.2));
      em(C, I, impacto - IMPACTO[clipe], () => toca(C, I, EST[clipe]));
      em(C, I, impacto - 5, () => {
        poe(I.e, "fendas:twinkle", up(add(I.e.location, mul(I.dir, 0.8)), 1.8), { color: PALIDO, count: 1, size: 0.45, life: 0.25 });
        sound(I.e.dimension, "random.break", I.e.location, 0.8, 0.6);
      });
      em(C, I, impacto, () => {
        sound(I.e.dimension, "item.trident.riptide_1", I.e.location, 1, 0.7);
        clarao(I, clipe, 0.8);
        talho(I, alcance);
        if (largura) arte(I, "ossos", up(solo(C, add(I.e.location, mul(I.dir, alcance - 1.2))), 0.05), 1.2);
        for (const p of leque(C, I, alcance, abre, largura)) acerta(C, I, p, dano, oque);
      });
    },
  };
}

/** bolha, garrafa: a pose segura, a mão solta no quadro certo, e o chão marcado mostra onde cai */
function arremesso(C: Cena, I: Irma, alvo: Player, clipe: number, cai: number, raio: number, dano: number, oque: string, corpo: "caldo" | "garrafa") {
  const solta = clipe + IMPACTO.solta;
  em(C, I, clipe, () => toca(C, I, EST.solta));
  em(C, I, solta, () => {
    if (!living(alvo)) return;
    const q = noChao(C, clareia(C, alvo.location, 0.5));
    vira(I, q);
    const de = pontas(I, "solta")[0];
    sound(I.e.dimension, "random.bow", de, 1, 0.5);
    anota("aviso:" + oque);
    zona(C, I, cai - solta, oque, disco(q, raio));
    aviso(C, I, q, raio, cai - solta);
    arte(I, "clarao_hag", de, 0.8);
    // o voo: o frasco ou a bola de caldo sobe e desce até o lugar
    const voo = viajante(I.e.dimension, `ir_${corpo}` as Vfx, de, sub(q, de));
    desenhado.push(corpo);
    for (let k = 1; k < cai - solta; k++)
      em(C, I, k, () => {
        const f = k / (cai - solta);
        const onde = add(add(de, mul(sub(q, de), f)), { x: 0, y: Math.sin(f * Math.PI) * 3, z: 0 });
        voo(onde);
        if (k % 3 === 0) poe(I.e, "fendas:mote", onde, { color: BREJO, count: 1, size: 0.14, life: 0.3, speed: 0.2 });
      });
    em(C, I, cai - solta, () => {
      sound(I.e.dimension, "random.glass", q, 1, 0.7);
      arte(I, "splash_hag", up(q, 0.05), raio / 1.3);
      for (const p of C.gente) if (nivel(C, p) && distXZ(p.location, q) <= raio) acerta(C, I, p, dano, oque);
      poePoca(C, I.q, q, raio);
    });
  });
}

// ------------------------------------------------------------------ investidas
/** leva o corpo de onde estiver no tick `de` até `para`, chegando no tick `ate`; `alto` é o arco (negativo = afundada) */
function desloca(C: Cena, I: Irma, de: number, ate: number, para: () => Vector3, alto: (f: number) => number = () => 0) {
  let saida: Vector3 | undefined;
  for (let t = de; t <= ate; t++)
    em(C, I, t, () => {
      saida ??= { ...I.e.location };
      const f = (t - de + 1) / (ate - de + 1);
      const q = para();
      const p = { x: saida.x + (q.x - saida.x) * f, y: 0, z: saida.z + (q.z - saida.z) * f };
      I.e.teleport({ ...p, y: solo(C, p).y + alto(f) });
    });
}
/** onde a investida vai cair: dentro da arena e fora do meio do fogo */
function destino(C: Cena, p: Vector3): Vector3 {
  const q = clareia(C, p, 1);
  if (distXZ(q, C.fogo) >= 1.5) return q;
  const u = distXZ(q, C.fogo) < 0.1 ? { x: 1, y: 0, z: 0 } : rumo(C.fogo, q);
  return clareia(C, add(C.fogo, mul(u, 1.6)), 1);
}
/** a brecha depois da investida: ela fica parada e sofre mais */
function folego(C: Cena, I: Irma, em_: number) {
  em(C, I, em_, () => {
    mostra(I, EST.cansada);
    I.abertaAte = now() + 20;
  });
}
function ferePerto(C: Cena, I: Irma, q: Vector3, raio: number, dano: number, oque: string) {
  for (const p of C.gente) if (nivel(C, p) && distXZ(p.location, q) <= raio) acerta(C, I, p, dano, oque);
}

/** a investida de cada forma */
export const INVESTIDA: Record<Forma, string> = { hag: "salto", brejo: "mergulho", triste: "nevoa", maj: "galhos" };

export const GOLPES: Record<string, Golpe> = {
  /** Carminda se agacha, salta até o alvo e desce com a braçada: saia do aro */
  salto: {
    impactos: [36],
    dura: 60,
    perto: 3.5,
    longe: 20,
    peso: 0,
    recarga: 150,
    investida: true,
    faz: (C, I, alvo) => {
      mostra(I, EST.observa);
      vira(I, alvo.location);
      sound(I.e.dimension, "mob.witch.ambient", I.e.location, 1.8, 0.5);
      arte(I, "clarao_hag", up(I.e.location, 1.8), 1.6);
      mira(C, I, alvo, 11);
      em(C, I, 12, () => {
        const q = destino(C, alvo.location);
        vira(I, q);
        const pouso = destino(C, sub(q, mul(I.dir, 1.2)));
        anota("aviso:salto");
        aviso(C, I, q, 2.6, 24);
        zona(C, I, 24, "salto", disco(q, 2.6));
        em(C, I, 4, () => {
          toca(C, I, EST.passo);
          arte(I, "splash_hag", I.e.location, 1.2);
        });
        desloca(C, I, 6, 13, () => pouso, (f) => Math.sin(Math.min(1, f) * Math.PI) * 2.2);
        em(C, I, 12, () => {
          vira(I, q);
          toca(C, I, EST.golpe1);
        });
        em(C, I, 24, () => {
          sound(I.e.dimension, "random.explode", q, 0.6, 1.1);
          arte(I, "splash_hag", up(q, 0.05), 2);
          arte(I, "ossos", up(q, 0.05), 1.6);
          talho(I, 2.6);
          ferePerto(C, I, q, 2.6, DANO.bracada, "salto");
        });
      });
      folego(C, I, 46);
    },
  },
  /** a do brejo afunda na lama (as costas ficam de fora), corre até o alvo e emerge esmagando: saia do aro */
  mergulho: {
    grande: true,
    impactos: [42],
    dura: 66,
    perto: 3.5,
    longe: 22,
    peso: 0,
    recarga: 150,
    investida: true,
    faz: (C, I, alvo) => {
      mostra(I, EST.magia);
      vira(I, alvo.location);
      sound(I.e.dimension, "mob.ravager.roar", I.e.location, 1, 1.3);
      arte(I, "splash_hag", I.e.location, 2);
      const fundo = -1.3;
      let q: Vector3 | undefined;
      desloca(C, I, 8, 13, () => I.e.location, (f) => fundo * f);
      // nada atrás do alvo até a marca travar
      for (let t = 14; t < 20; t++)
        em(C, I, t, () => {
          if (!living(alvo)) return;
          vira(I, alvo.location);
          const d = distXZ(I.e.location, alvo.location) - 1.2;
          const p = clareia(C, add(I.e.location, mul(I.dir, Math.max(0, Math.min(1, d)))), 1);
          I.e.teleport({ ...p, y: p.y + fundo });
        });
      for (let t = 9; t < 34; t += 3) em(C, I, t, () => arte(I, "splash_hag", solo(C, I.e.location), 0.7));
      em(C, I, 20, () => {
        const marca_ = destino(C, alvo.location);
        q = marca_;
        vira(I, marca_);
        const pouso = destino(C, sub(marca_, mul(I.dir, 1.2)));
        anota("aviso:mergulho");
        aviso(C, I, marca_, 2.8, 22);
        zona(C, I, 22, "mergulho", disco(marca_, 2.8));
        sound(I.e.dimension, "mob.witch.ambient", marca_, 1.6, 0.4);
        toca(C, I, EST.area);
        desloca(C, I, 1, 7, () => pouso, () => fundo);
        desloca(C, I, 14, 19, () => pouso, (f) => fundo * (1 - f));
      });
      em(C, I, 42, () => {
        if (!q) return;
        sound(I.e.dimension, "random.explode", q, 0.8, 0.6);
        arte(I, "onda_hag", up(q, 0.1), 2.8 / 4);
        arte(I, "splash_hag", up(q, 0.05), 2.4);
        arte(I, "ossos", up(q, 0.05), 1.6);
        ferePerto(C, I, q, 2.8, DANO.patada, "mergulho");
      });
      folego(C, I, 50);
    },
  },
  /** Dalvina vira névoa, atravessa o alvo e varre com a lanterna de perto: saia do aro */
  nevoa: {
    impactos: [36],
    dura: 58,
    perto: 3.5,
    longe: 22,
    peso: 0,
    recarga: 150,
    investida: true,
    faz: (C, I, alvo) => {
      mostra(I, EST.observa);
      vira(I, alvo.location);
      sound(I.e.dimension, "mob.ghast.moan", I.e.location, 1.8, 1.3);
      arte(I, "clarao_triste", pontas(I, "solta")[0], 1.8);
      mira(C, I, alvo, 11);
      em(C, I, 12, () => {
        const q = destino(C, alvo.location);
        vira(I, q);
        const fim = destino(C, add(q, mul(I.dir, 1.6)));
        anota("aviso:nevoa");
        aviso(C, I, q, 2.4, 24);
        zona(C, I, 24, "nevoa", disco(q, 2.4));
        em(C, I, 2, () => {
          toca(C, I, EST.passo);
          arte(I, "splash_triste", I.e.location, 1.3);
          const ate = now() + 16;
          junto(I.e, "ir_nevoa" as Vfx, 0, { enquanto: () => I.golpe === "nevoa" && now() < ate });
          desenhado.push("nevoa");
        });
        desloca(C, I, 4, 12, () => fim);
        em(C, I, 12, () => {
          vira(I, q);
          toca(C, I, EST.golpe1);
        });
        em(C, I, 24, () => {
          sound(I.e.dimension, "item.trident.riptide_1", q, 1, 1.3);
          talho(I, 3);
          arte(I, "splash_triste", up(q, 0.05), 1.5);
          ferePerto(C, I, q, 2.4, DANO.lanterna, "nevoa");
        });
      });
      folego(C, I, 46);
    },
  },
  /** Belmira baixa a galhada, a faixa se acende e ela avança por ela: passe para o lado */
  galhos: {
    impactos: [30],
    dura: 58,
    perto: 3.5,
    longe: 18,
    peso: 0,
    recarga: 150,
    investida: true,
    faz: (C, I, alvo) => {
      mostra(I, EST.magia);
      vira(I, alvo.location);
      sound(I.e.dimension, "mob.ravager.ambient", I.e.location, 1.6, 0.7);
      arte(I, "clarao_maj", coroa(I), 1.6);
      arte(I, "galhada", I.e.location, 1.2);
      mira(C, I, alvo, 9);
      em(C, I, 10, () => {
        const de = { ...I.e.location };
        const d = { ...I.dir };
        const fim = clareia(C, add(de, mul(d, Math.max(6, Math.min(13, distXZ(de, alvo.location) + 2.5)))), 1);
        const comp = distXZ(de, fim);
        /** quanto ao longo da faixa e quanto para o lado */
        const na = (p: Vector3) => ({ frente: (p.x - de.x) * d.x + (p.z - de.z) * d.z, lado: Math.abs((p.x - de.x) * d.z - (p.z - de.z) * d.x) });
        anota("aviso:galhos");
        zona(C, I, 26, "galhos", (p) => {
          const x = na(p);
          return x.frente > -0.5 && x.frente <= comp + 1 && x.lado <= 1.2;
        });
        trilho(C, I, de, d, comp + 1, 26);
        em(C, I, 14, () => {
          toca(C, I, EST.passo);
          sound(I.e.dimension, "item.trident.riptide_2", I.e.location, 1.2, 0.7);
          const ate = now() + 14;
          junto(I.e, "ir_galhada" as Vfx, 0, { olhando: true, enquanto: () => I.golpe === "galhos" && now() < ate });
          desenhado.push("galhada");
        });
        desloca(C, I, 16, 25, () => fim);
        const pegos = new Set<string>();
        for (let t = 16; t <= 25; t++)
          em(C, I, t, () => {
            const cabeca = ((t - 15) / 10) * comp + 1;
            if (t % 2 === 0) arte(I, "galhos", solo(C, add(de, mul(d, cabeca - 1.5))), 0.6);
            for (const p of C.gente) {
              const x = na(p.location);
              if (pegos.has(p.id) || !nivel(C, p) || x.frente < -0.5 || x.frente > cabeca || x.lado > 1.2) continue;
              pegos.add(p.id);
              acerta(C, I, p, DANO.cetro, "galhos");
            }
          });
      });
      folego(C, I, 44);
    },
  },
  bracada: corte("golpe1", 18, 2.36, -0.1, DANO.bracada, "bracada", "block.wood.break", 0.5),
  /** o golpe atrasado: chama o brejo por muito tempo antes de descer */
  torta: { ...corte("golpe2", 34, 3.3, 0.2, DANO.torta, "torta", "mob.witch.ambient", 0.6, 1.5, EST.magia), peso: 4, grande: true },
  caldo: {
    impactos: [42],
    dura: 36,
    longe: 16,
    peso: 3,
    recarga: 120,
    faz: (C, I, alvo) => {
      vira(I, alvo.location);
      mostra(I, EST.magia);
      sound(I.e.dimension, "mob.witch.drink", I.e.location, 1.4, 0.7);
      arte(I, "caldeirao", solo(C, add(I.e.location, mul(I.dir, 1.3))), 1);
      arremesso(C, I, alvo, 14, 42, 2.2, DANO.caldo, "caldo", "caldo");
    },
  },
  patada: { ...corte("golpe1", 18, 2.4, 0, DANO.patada, "patada", "mob.ravager.ambient", 1.2), grande: true },
  pancada: {
    grande: true,
    impactos: [24],
    dura: 62,
    longe: 5,
    peso: 5,
    recarga: 90,
    faz: (C, I) => {
      mostra(I, EST.observa);
      sound(I.e.dimension, "mob.ravager.roar", I.e.location, 1.2, 0.6);
      anota("aviso:pancada");
      zona(C, I, 24, "pancada", disco({ ...I.e.location }, 4.5));
      aviso(C, I, solo(C, I.e.location), 4.5, 24);
      em(C, I, 2, () => toca(C, I, EST.area));
      em(C, I, 24, () => {
        sound(I.e.dimension, "random.explode", I.e.location, 0.7, 0.7);
        clarao(I, "area", 1.2);
        arte(I, "onda_hag", up(I.e.location, 0.1), 4.5 / 4);
        arte(I, "ossos", up(I.e.location, 0.05), 1.8);
        arte(I, "splash_hag", up(I.e.location, 0.05), 1.6);
        for (const p of C.gente) if (distXZ(p.location, I.e.location) <= 4.5 && nivel(C, p) && p.isOnGround) acerta(C, I, p, DANO.pancada, "pancada");
      });
      em(C, I, 34, () => {
        mostra(I, EST.cansada);
        I.abertaAte = now() + 28;
      });
    },
  },
  garrafas: {
    impactos: [41, 55, 69],
    dura: 72,
    longe: 18,
    peso: 4,
    recarga: 160,
    faz: (C, I, alvo) => {
      vira(I, alvo.location);
      mostra(I, EST.magia);
      sound(I.e.dimension, "random.glass", I.e.location, 1, 1.4);
      arte(I, "caldeirao", solo(C, add(I.e.location, mul(I.dir, 1.3))), 1.2);
      for (const k of [0, 1, 2]) {
        const de = k ? (C.gente[k % Math.max(1, C.gente.length)] ?? alvo) : alvo;
        arremesso(C, I, de, 14 + k * 14, 41 + k * 14, 1.8, DANO.garrafa, "garrafas", "garrafa");
        if (k < 2) em(C, I, 26 + k * 14, () => mostra(I, EST.magia));
      }
    },
  },
  lanterna: { ...corte("golpe1", 18, 1.9, -0.2, DANO.lanterna, "lanterna", "block.chain.hit", 0.6), peso: 7, recarga: 80 },
  /** anel de lamento que se abre a partir dela: pule ou esquive quando chegar */
  lamento: {
    impactos: [24],
    dura: 70,
    longe: 20,
    peso: 4,
    recarga: 130,
    efeito: true,
    faz: (C, I) => {
      mostra(I, EST.observa);
      sound(I.e.dimension, "mob.ghast.moan", I.e.location, 1.6, 0.7);
      anota("aviso:lamento");
      em(C, I, 2, () => toca(C, I, EST.area));
      for (const t of [4, 13]) em(C, I, t, () => clarao(I, "area", 0.8));
      em(C, I, 24, () => {
        sound(I.e.dimension, "mob.ghast.scream", I.e.location, 1, 0.6);
        clarao(I, "area", 1.6);
        efeito(C, { tipo: "anel", dona: I.q, pos: noChao(C, I.e.location), raio: 14, nasce: now(), ate: now() + 30, dano: DANO.lamento, vel: 0.5, ja: new Set() });
      });
    },
  },
  /** luzes perdidas: seguem devagar; ande, ou esquive através delas */
  luzes: {
    impactos: [],
    dura: 40,
    longe: 24,
    peso: 4,
    recarga: 170,
    efeito: true,
    faz: (C, I, alvo) => {
      mostra(I, EST.magia);
      sound(I.e.dimension, "block.beacon.ambient", I.e.location, 2, 1.6);
      anota("aviso:luz");
      em(C, I, 18, () => toca(C, I, EST.solta));
      em(C, I, 23, () => {
        const n = sozinho(C) ? 1 : Math.min(TETO.luzes, 2 + Math.floor(C.gente.length / 2));
        const de = pontas(I, "solta")[0];
        clarao(I, "solta", 1.3);
        for (let k = 0; k < n; k++) {
          const a = (k / n) * Math.PI * 2;
          const onde = clareia(C, add(de, { x: k ? Math.cos(a) * 1.2 : 0, y: 0, z: k ? Math.sin(a) * 1.2 : 0 }), 0.5);
          efeito(C, { tipo: "luz", dona: I.q, pos: onde, raio: 0.8, nasce: now() + 20, ate: now() + (sozinho(C) ? 110 : 180), dano: DANO.luz, vel: 0.11, alvo: (C.gente[k % Math.max(1, C.gente.length)] ?? alvo).id });
        }
      });
    },
  },
  /** chuva que apaga: garoa avisa, depois pesa sobre quem fica */
  chuva: {
    impactos: [],
    dura: 34,
    longe: 24,
    peso: 3,
    recarga: 190,
    efeito: true,
    faz: (C, I, alvo) => {
      mostra(I, EST.magia);
      sound(I.e.dimension, "ambient.weather.rain", alvo.location, 2, 0.8);
      em(C, I, 18, () => toca(C, I, EST.solta));
      em(C, I, 23, () => {
        if (!living(alvo)) return;
        clarao(I, "solta", 1.3);
        if (efeito(C, { tipo: "chuva", dona: I.q, pos: noChao(C, clareia(C, alvo.location, 1)), raio: sozinho(C) ? 2.5 : 3.5, nasce: now() + 30, ate: now() + (sozinho(C) ? 100 : 150), dano: DANO.pingo })) anota("aviso:chuva");
      });
    },
  },
  /** o véu protege as irmãs; um golpe nela desfaz (boss/irmas.ts) */
  veu: {
    impactos: [],
    dura: 36,
    peso: 3,
    recarga: 300,
    faz: (C, I) => {
      mostra(I, EST.magia);
      sound(I.e.dimension, "block.enchanting_table.use", I.e.location, 2, 0.5);
      anota("aviso:veu");
      em(C, I, 28, () => {
        for (const o of C.irmas) {
          if (o === I || o.caida) continue;
          o.veuAte = now() + 160;
          junto(o.e, "ir_veu" as Vfx, 0, { enquanto: () => !o.caida && o.veuAte > now() });
          desenhado.push("veu");
        }
        anota("veu");
      });
    },
  },
  /** fogo verde em cruz, e depois na diagonal: fique entre as linhas */
  fogo: {
    grande: true,
    impactos: [36, 62],
    dura: 70,
    longe: 16,
    peso: 5,
    recarga: 100,
    faz: (C, I, alvo) => {
      mostra(I, EST.magia);
      vira(I, alvo.location);
      sound(I.e.dimension, "mob.blaze.breathe", I.e.location, 1.4, 0.6);
      const eixo = { ...I.dir };
      for (const [k, t] of [[0, 36], [1, 62]]) {
        let origem = noChao(C, I.e.location);
        const linhas = [0, 90, 180, 270].map((g) => gira(eixo, g + k * 45));
        const naLinha = (p: Vector3) => {
          const x = p.x - origem.x,
            z = p.z - origem.z;
          return linhas.some((d) => x * d.x + z * d.z > 0.5 && x * d.x + z * d.z <= 14 && Math.abs(x * d.z - z * d.x) <= 0.9);
        };
        const comeco = k ? 36 : 4;
        em(C, I, comeco, () => {
          origem = noChao(C, I.e.location);
          anota("aviso:fogo");
          zona(C, I, t - comeco, "fogo", naLinha);
          for (const d of linhas) {
            const e = arte(I, "braco", up(origem, 0.05), 1, d);
            if (!e) continue;
            I.avisos.push(e);
            em(C, undefined, t - comeco, () => apaga(e));
          }
          sound(I.e.dimension, "fire.ignite", origem, 1.5, 0.7);
        });
        em(C, I, t - IMPACTO.solta, () => toca(C, I, EST.solta));
        em(C, I, t, () => {
          sound(I.e.dimension, "mob.blaze.shoot", origem, 1.4, 0.6);
          clarao(I, "solta", 1.2);
          for (const d of linhas) arte(I, "labareda", origem, 1, d);
          for (const p of C.gente) if (nivel(C, p) && naLinha(p.location)) acerta(C, I, p, DANO.fogo, "fogo");
        });
        if (!k) em(C, I, t + 2, () => mostra(I, EST.magia));
      }
    },
  },
  /** galhada que brota onde você estava: não pare */
  galhada: {
    impactos: [26, 46, 66],
    dura: 76,
    longe: 20,
    peso: 4,
    recarga: 120,
    faz: (C, I, alvo) => {
      mostra(I, EST.magia);
      vira(I, alvo.location);
      // um gesto por brotada, trocando de mão: o impacto do clipe é a hora em que rompe o chão
      for (const [k, clipe] of [[0, "golpe1"], [1, "golpe2"], [2, "golpe1"]] as const) {
        // 1 s entre elas: a mão chega a bater antes de a outra começar
        const rompe = 26 + k * 20;
        em(C, I, rompe - 24, () => {
          const lugares = C.gente.map((p) => noChao(C, p.location));
          anota("aviso:galhada");
          zona(C, I, 24, "galhada", (p) => lugares.some((q) => distXZ(p, q) <= 1.6));
          for (const q of lugares) {
            sound(I.e.dimension, "dig.wood", q, 1.2, 0.5);
            aviso(C, I, q, 1.6, 24);
          }
          em(C, I, 24, () => {
            clarao(I, clipe);
            for (const q of lugares) {
              sound(I.e.dimension, "block.wood.break", q, 1.4, 0.7);
              arte(I, "galhos", q, 1.1);
              poe(I.e, "fendas:shards", up(q, 0.5), { color: [0.5, 0.4, 0.22, 1], count: 5, speed: 2, size: 0.14 });
              for (const p of C.gente) if (nivel(C, p) && distXZ(p.location, q) <= 1.6) acerta(C, I, p, DANO.galhada, "galhada");
            }
          });
        });
        em(C, I, rompe - IMPACTO[clipe], () => toca(C, I, EST[clipe]));
      }
    },
  },
  /** julgamento: a luz marca cada um e desce onde a marca ficou */
  julgamento: {
    grande: true,
    impactos: [32],
    dura: 66,
    longe: 24,
    peso: 3,
    recarga: 220,
    faz: (C, I) => {
      mostra(I, EST.magia);
      em(C, I, 10, () => toca(C, I, EST.area));
      sound(I.e.dimension, "block.bell.hit", I.e.location, 3, 0.5);
      em(C, I, 2, () => {
        const lugares = C.gente.map((p) => noChao(C, p.location));
        anota("aviso:julgamento");
        zona(C, I, 30, "julgamento", (p) => lugares.some((q) => distXZ(p, q) <= 3.2));
        arte(I, "clarao_maj", coroa(I), 1.6);
        for (const q of lugares) {
          aviso(C, I, q, 3.2, 30);
          // o selo pisca lá no alto antes de descer
          for (const t of [6, 18]) em(C, I, t, () => arte(I, "clarao_maj", up(q, 3.5), 1.4));
        }
        em(C, I, 30, () => {
          clarao(I, "area", 1.4);
          for (const q of lugares) {
            sound(I.e.dimension, "item.trident.thunder", q, 0.7, 1.4);
            arte(I, "selo_cai", q, 1.6);
            arte(I, "splash_maj", q, 2);
          }
          for (const p of C.gente) if (nivel(C, p) && lugares.some((q) => distXZ(p.location, q) <= 3.2)) acerta(C, I, p, DANO.julgamento, "julgamento");
        });
      });
      em(C, I, 42, () => {
        mostra(I, EST.cansada);
        I.abertaAte = now() + 24;
      });
    },
  },
  cetro: corte("golpe1", 18, 2.4, -0.1, DANO.cetro, "cetro", "item.trident.return", 0.6),
  /** contra quem voa: a linha mostra o caminho e trava antes de sair */
  raio: {
    impactos: [28],
    dura: 40,
    longe: 40,
    peso: 0,
    recarga: 60,
    faz: (C, I, alvo) => {
      mostra(I, EST.magia);
      sound(I.e.dimension, "mob.wither.shoot", I.e.location, 1.2, 1.4);
      anota("aviso:raio");
      let para = up(alvo.location, 0.9);
      for (let t = 1; t <= 19; t += 2)
        em(C, I, t, () => {
          if (!living(alvo)) return;
          vira(I, alvo.location);
          para = up(alvo.location, 0.9);
          const de = pontas(I, "solta")[0];
          for (let f = 0.1; f < 1; f += 0.17) poe(I.e, "fendas:mote", add(de, mul(sub(para, de), f)), { color: VERDE, count: 1, size: 0.1, life: 0.15, speed: 0 });
        });
      em(C, I, 19, () => {
        zona(C, I, 9, "raio", disco({ ...para }, 1.6));
        aviso(C, I, solo(C, para), 1.6, 9);
        arte(I, "clarao_maj", para, 1.2);
      });
      em(C, I, 25, () => {
        const de = pontas(I, "solta")[0];
        const voo = arte(I, "raio", de, 1.2, sub(para, de));
        estica(voo, de, para, false);
        for (let k = 1; k <= 3; k++) em(C, I, k, () => leva(voo, add(de, mul(sub(para, de), k / 3))));
      });
      em(C, I, 28 - IMPACTO.solta, () => toca(C, I, EST.solta));
      em(C, I, 28, () => {
        sound(I.e.dimension, "mob.blaze.shoot", para, 1.4, 1.2);
        clarao(I, "solta", 1.2);
        arte(I, "splash_maj", up(para, -0.6), 1.1);
        for (const p of C.gente) {
          const c = up(p.location, 0.9);
          if (Math.hypot(c.x - para.x, c.y - para.y, c.z - para.z) <= 1.6) acerta(C, I, p, DANO.raio, "raio");
        }
      });
    },
  },
};

/** o repertório de cada uma; a herança é o golpe marcante de quem caiu */
export const DE: Record<string, string[]> = {
  hag: ["bracada", "torta", "caldo"],
  brejo: ["patada", "pancada", "garrafas", "caldo"],
  triste: ["lamento", "luzes", "chuva", "lanterna"],
  maj: ["fogo", "galhada", "julgamento", "cetro"],
};
export const HERANCA: Record<Qual, string> = { hag: "bracada", triste: "lamento", maj: "galhada" };
/** como apoio, só o que não pede o corpo a corpo */
export const APOIO: Record<string, string[]> = {
  hag: ["caldo", "bracada"],
  brejo: ["garrafas", "caldo", "patada"],
  triste: ["veu", "luzes", "chuva", "lamento", "lanterna"],
  maj: ["galhada", "cetro", "julgamento"],
};

// ------------------------------------------------------------------ perigos que ficam
export function passaPerigos(C: Cena, origem: Entity) {
  const t = now();
  const irma = C.irmas.find((i) => !i.caida && i.e.isValid);
  const e = irma?.e ?? origem;
  C.zonas = C.zonas.filter((z) => z.ate > t);
  // o grupo caiu para um só: fica um efeito, o mais antigo
  if (sozinho(C) && C.perigos.length > 1) C.perigos.length = 1;
  C.perigos = C.perigos.filter((P) => {
    if (t > P.ate) return false;
    const dona = C.irmas.find((i) => i.q === P.dona && i.e.isValid) ?? irma;
    let desenho = C.desenhos.get(P);
    if (!desenho && dona) {
      const d =
        P.tipo === "anel" ? [arte(dona, `anel_${dona.q}`, up(P.pos, 0.1))]
        : P.tipo === "poca" ? [arte(dona, "poca", up(P.pos, 0.05), P.raio), arte(dona, "bolhas", P.pos, P.raio / 1.4)]
        : P.tipo === "chuva" ? [arte(dona, "chuva", P.pos, P.raio), arte(dona, "aviso_triste", up(P.pos, 0.05), P.raio)]
        : [arte(dona, "luz", up(P.pos, 1), 1.2)];
      C.desenhos.set(P, (desenho = d.filter((x): x is Entity => !!x)));
    }
    if (P.tipo === "anel") {
      const r = Math.min(P.raio, (t - P.nasce) * P.vel!);
      // chegou ao fim: o desenho não passa do limite do golpe
      if (r >= P.raio) desenho?.forEach(apaga);
      for (const p of C.gente) {
        const d = distXZ(p.location, P.pos);
        if (P.ja!.has(p.id) || d > r) continue;
        P.ja!.add(p.id);
        // quem está no ar ou esquivando quando o anel passa, escapou
        if (d < r - 1.2 || !p.isOnGround || !irma) continue;
        acerta(C, irma, p, P.dano, "lamento");
      }
      return true;
    }
    if (P.tipo === "poca") {
      if (t >= P.nasce && t % 20 === 0) for (const p of C.gente) if (nivel(C, p) && distXZ(p.location, P.pos) <= P.raio) goteja(p, P.dano, "poca");
      return true;
    }
    if (P.tipo === "chuva") {
      if (t % 8 === 0)
        for (let i = 0; i < 3; i++) {
          const a = rand.next() * Math.PI * 2,
            r = Math.sqrt(rand.next()) * P.raio;
          poe(e, "fendas:streak", { x: P.pos.x + Math.cos(a) * r, y: P.pos.y + 2.5 + rand.next() * 2, z: P.pos.z + Math.sin(a) * r }, { color: AGUA, dir: { x: 0, y: -1, z: 0 }, radius: 0.3, size: 0.05, life: 0.35 });
        }
      if (t >= P.nasce && t % 10 === 0)
        for (const p of C.gente) {
          if (!nivel(C, p) || distXZ(p.location, P.pos) > P.raio) continue;
          p.addEffect("slowness", 15, { amplifier: 0, showParticles: false });
          p.addEffect("weakness", 25, { amplifier: 0, showParticles: false });
          if (t % 20 === 0) goteja(p, P.dano, "chuva");
        }
      return true;
    }
    // luz perdida: segue o alvo devagar; tocar gasta a luz, esquivando ou não
    const alvo = C.gente.find((p) => p.id === P.alvo) ?? C.gente[0];
    if (!alvo) return true;
    if (t >= P.nasce) {
      const d = sub(up(alvo.location, 0), P.pos);
      const l = Math.hypot(d.x, d.z);
      if (l > 0.05) P.pos = { x: P.pos.x + (d.x / l) * P.vel!, y: P.pos.y, z: P.pos.z + (d.z / l) * P.vel! };
      P.pos.y += Math.max(-0.08, Math.min(0.08, alvo.location.y - P.pos.y));
    }
    if (t % 2 === 0) leva(desenho?.[0], up(P.pos, 1));
    if (t >= P.nasce) {
      const perto = C.gente.find((p) => distXZ(p.location, P.pos) <= P.raio && Math.abs(p.location.y - P.pos.y) < 2);
      if (perto) {
        sound(e.dimension, "random.fizz", P.pos, 1, 1.6);
        if (dona) arte(dona, "splash_triste", up(P.pos, 0.3), 0.8);
        if (irma) acerta(C, irma, perto, P.dano, "luz");
        return false;
      }
    }
    return true;
  });
  limpaDesenhos(C, false);
}
/** tira o desenho dos perigos que acabaram (ou de todos) */
export function limpaDesenhos(C: Cena, todos: boolean) {
  for (const [P, desenho] of C.desenhos) {
    if (!todos && C.perigos.includes(P)) continue;
    desenho.forEach(apaga);
    C.desenhos.delete(P);
  }
}
