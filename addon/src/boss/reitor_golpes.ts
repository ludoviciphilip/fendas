/**
 * Golpes do Reitor (a luta está em boss/reitor.ts). Uma escola por fase: luz, tempo e gelo, trevas. Cada golpe é uma linha
 * do tempo na fila da luta: morre se ele perder a postura, uma vela ou a fase. Nada fica no chão depois do golpe e nenhum
 * bloco muda. Os desenhos são malhas quadro a quadro (scripts/gen_vfx.py, prefixo rt_); o aviso no chão tem o tamanho da
 * área que fere. Tempos em passos do jogo (20 = 1 s).
 */
import { Entity, Player, Vector3 } from "@minecraft/server";
import { chao } from "../classes/golpe_util";
import { getRT } from "../combat/state";
import { RGBA, add, dealDamage, distXZ, living, mul, now, rand, sound, sub, up } from "../core/util";
import { defendeu, golpe } from "../combat/guarda_dados";
import { fx } from "../core/util";
import { Vfx, apaga, vfx } from "../core/vfx";
import { estica, leva } from "../magia/vfx_segue";
import { guinada, rumo } from "./irmas_golpes";
import { ALCANCE, ARCO, IMPACTO, PONTAS, pontaEm, type Ponta } from "./reitor_pontas";

/** valores de fendas:estado (contrato do modelo) */
export const EST = { idle: 0, anda: 1, acorda: 2, golpe1: 3, golpe2: 4, aponta: 5, solta: 6, area: 7, canaliza: 8, canta: 9, mergulha: 10, cansado: 11, corre: 12, muda: 13, morre: 14 } as const;
export { ALCANCE, IMPACTO };

/** metade da largura (x) e da profundidade (z) do piso livre do salão */
export const MEIO = { x: 12.5, z: 13.5 };

/**
 * Dano de tabela. Faixa elite, Difícil e Vigor entram antes da armadura; a curva medida com ferro completo está em
 * boss/experimento_golpes.ts (8 vira 8,7; 10 vira 11,9). Nada passa de 12,5 num golpe nem de 16 somando os acertos de um
 * golpe; as sequências (CADEIAS) somam menos de 32. `errou` é o da pergunta: dano mágico direto, que nunca mata.
 */
export const DANO = {
  reguada: 9.2, batida: 9.7, licao: 4.8, colunas: 6.8, pauta: 7,
  eco: 7, ecoVolta: 6.5, vaievem: 6.5, suspensas: 9, ponteiro: 9.7, lasca: 4,
  chicote: 9, garra: 8, espinheiro: 9.2, investida: 9.7, coroa: 9.5,
  folheada: 7.5, ditado: 8.5, lanterna: 8, errou: 7,
};

export const LUZ: RGBA = [1, 0.87, 0.5, 1];
export const ARCANO: RGBA = [0.75, 0.6, 1, 1];
export const GELO: RGBA = [0.6, 0.9, 1, 1];
export const TREVA: RGBA = [0.55, 0.2, 0.85, 0.95];
export const COR_FASE: Record<number, RGBA> = { 1: LUZ, 2: GELO, 3: TREVA };

/** a paleta dos desenhos */
export type Tom = "luz" | "arcano" | "gelo" | "treva";
const TOM: Record<number, Tom> = { 1: "luz", 2: "gelo", 3: "treva" };
export const tomDe = (C: { e: Entity }): Tom => TOM[C.e.getProperty("fendas:fase") as number] ?? "luz";

export interface Zona {
  /** quando cai */
  ate: number;
  oque: string;
  dentro: (p: Vector3) => boolean;
}
export interface Corpo {
  e: Entity;
  chao: number;
  centro: Vector3;
  dir: Vector3;
  estado: number;
  /** muda a cada golpe ou corte: passos antigos deixam de valer */
  vez: number;
  fila: { t: number; vez: number; f: () => void }[];
  zonas: Zona[];
  batido: Map<string, number>;
  gente: Player[];
  /** brecha: sofre 25% a mais */
  abertaAte: number;
  /** blocos por passo de cada pessoa, medidos pela luta: a mira adiantada usa */
  vel: Map<string, Vector3>;
  /** os desenhos de aviso no ar: saem com o golpe cortado */
  marcas: Entity[];
}

/** o que aconteceu, para o teste: [o que, tick, valor] */
export const registro: [string, number, number?][] = [];
export const anota = (s: string, v?: number) => {
  if (registro.length < 4000) registro.push([s, now(), v]);
};

// ------------------------------------------------------------------ partículas
/** pedidos por passo do jogo (Switch com seis pessoas): o que avisa usa o teto todo, o enfeite para antes */
export const TETO = { aviso: 36, enfeite: 22 };
/** por golpe: pico de pedidos num passo e quantos ficaram de fora */
export const particulas = { golpe: "", passos: {} as Record<string, { pico: number; avisos: number; enfeites: number }>, maior: 0 };
let passoFx = 0,
  postas = 0,
  pedidos = 0;
function poeAte(teto: number, e: Entity, id: string, pos: Vector3, o: Parameters<typeof fx>[3]) {
  if (passoFx !== now()) (passoFx = now()), (postas = pedidos = 0);
  const s = (particulas.passos[particulas.golpe] ??= { pico: 0, avisos: 0, enfeites: 0 });
  s.pico = Math.max(s.pico, ++pedidos);
  if (postas >= teto) return void (teto === TETO.aviso ? s.avisos++ : s.enfeites++);
  particulas.maior = Math.max(particulas.maior, ++postas);
  fx(e.dimension, id, pos, o);
}
/** o que diz onde e quando cai, e o que voa */
export const aviso = (e: Entity, id: string, pos: Vector3, o: Parameters<typeof fx>[3] = {}) => poeAte(TETO.aviso, e, id, pos, o);
export const enfeite = (e: Entity, id: string, pos: Vector3, o: Parameters<typeof fx>[3] = {}) => poeAte(TETO.enfeite, e, id, pos, o);

// ------------------------------------------------------------------ linha do tempo e corpo
/** `solto` = não morre quando o golpe é cortado */
export function em(C: Corpo, t: number, f: () => void, solto = false) {
  C.fila.push({ t: now() + Math.max(1, t), vez: solto ? -1 : C.vez, f });
}
export function mostra(C: Corpo, estado: number) {
  if (!C.e.isValid || C.estado === estado) return;
  C.estado = estado;
  anota("estado", estado);
  C.e.setProperty("fendas:estado", estado);
}
/** clipe que segura o último quadro só repete passando por outro estado */
export function toca(C: Corpo, estado: number) {
  if (C.estado !== estado) return mostra(C, estado);
  mostra(C, EST.idle);
  em(C, 2, () => mostra(C, estado));
}
export function vira(C: Corpo, para: Vector3) {
  if (distXZ(C.e.location, para) < 0.1) return;
  C.dir = rumo(C.e.location, para);
  C.e.setRotation(guinada(C.dir));
}
export const ponta = (C: Corpo, qual: Ponta): Vector3 => pontaEm(C.e.location, C.dir, qual);
export const solo = (C: Corpo, p: Vector3): Vector3 => chao(C.e.dimension, { x: p.x, y: C.chao, z: p.z }, 3);
export function clareia(C: Corpo, p: Vector3, folga = 1.6): Vector3 {
  const x = Math.min(C.centro.x + MEIO.x - folga, Math.max(C.centro.x - MEIO.x + folga, p.x)),
    z = Math.min(C.centro.z + MEIO.z - folga, Math.max(C.centro.z - MEIO.z + folga, p.z));
  return solo(C, { x, y: C.chao, z });
}
/** onde a pessoa vai estar daqui a `ticks`, se seguir no mesmo rumo; `k` = quanto ele acredita nisso */
export function adiante(C: Corpo, p: Player, ticks: number, k = 1): Vector3 {
  const v = C.vel.get(p.id);
  if (!v) return solo(C, clareia(C, p.location, 0.6));
  return clareia(C, add(p.location, mul(v, ticks * k)), 0.6);
}
const naSala = (C: Corpo, p: Vector3) => Math.abs(p.x - C.centro.x) <= MEIO.x && Math.abs(p.z - C.centro.z) <= MEIO.z;

// ------------------------------------------------------------------ desenhos (malhas rt_)
export const desenho = (C: Corpo, qual: Vfx, pos: Vector3, tam = 1, dir: Vector3 = C.dir) => vfx(C.e.dimension, qual, pos, dir, { tam });
/** um aviso no chão: some em `ticks` (quando cai) ou quando o golpe é cortado */
function marcado(C: Corpo, e: Entity | undefined, ticks: number) {
  if (!e) return e;
  C.marcas.push(e);
  em(
    C,
    ticks,
    () => {
      apaga(e);
      C.marcas = C.marcas.filter((x) => x !== e);
    },
    true,
  );
  return e;
}
const rente = (C: Corpo, p: Vector3): Vector3 => ({ x: p.x, y: C.chao + 0.06, z: p.z });
/** aro com o raio da área */
export const redondo = (C: Corpo, tom: Tom, pos: Vector3, raio: number, ticks: number) => marcado(C, desenho(C, `rt_aviso_${tom}`, rente(C, pos), raio), ticks);
function mede(e: Entity | undefined, comprimento: number, meia: number) {
  try {
    e?.setProperty("fendas:longe", Math.max(0, Math.min(64, comprimento / meia)));
  } catch {}
}
/** régua de luz: da distância `de` até `ate` na direção `d`, com a meia largura da área */
export function linha(C: Corpo, tom: Tom, o: Vector3, d: Vector3, de: number, ate: number, meia: number, ticks: number) {
  const e = marcado(C, desenho(C, `rt_regua_${tom}`, rente(C, add(o, mul(d, de))), meia, d), ticks);
  mede(e, ate - de, meia);
  return e;
}
function moveLinha(C: Corpo, e: Entity | undefined, o: Vector3, d: Vector3, de: number, ate: number, meia: number) {
  leva(e, rente(C, add(o, mul(d, de))), d);
  mede(e, ate - de, meia);
}
/** até onde a linha vai antes da parede */
function ateParede(C: Corpo, o: Vector3, d: Vector3, max: number): number {
  let r = 1;
  while (r < max && naSala(C, add(o, mul(d, r + 1)))) r++;
  return r;
}
/** corpo que voa: `de` -> `ate` em `ticks`; some ao chegar */
function voando(C: Corpo, qual: Vfx, de: Vector3, ate: Vector3, ticks: number, tam = 1) {
  const d = sub(ate, de);
  const e = desenho(C, qual, de, tam, d);
  estica(e, de, ate, false);
  for (let i = 1; i <= ticks; i++) em(C, i, () => leva(e, add(de, mul(d, i / ticks))), true);
  em(C, ticks + 1, () => apaga(e), true);
}
const impacto = (C: Corpo, tom: Tom, pos: Vector3, tam = 1) => desenho(C, `rt_impacto_${tom}`, pos, tam);
/** o anel que abre no chão até o raio dado */
const onda = (C: Corpo, tom: Tom, pos: Vector3, raio: number) => desenho(C, `rt_onda_${tom}`, up(pos, 0.1), raio / 4);
const clarao = (C: Corpo, tom: Tom, qual: Ponta, tam = 1) => desenho(C, `rt_clarao_${tom}`, ponta(C, qual), tam);
/** o "agora!" dos tempos falsos: estalo de relógio e uma cruz branca na mão */
function tique(C: Corpo, pos: Vector3) {
  anota("sinal");
  desenho(C, "rt_tique", pos, 1.4);
  sound(C.e.dimension, "random.click", pos, 3, 1.6);
  sound(C.e.dimension, "block.bell.hit", pos, 2, 2);
}

// ------------------------------------------------------------------ dano
const esquivando = (p: Player) => now() < getRT(p).dodgeUntil;
const nivel = (C: Corpo, p: Vector3) => Math.abs(p.y - C.chao) < 2.2;
/** golpe dele: esquiva evita, e dois golpes na mesma pessoa nunca caem a menos de meio segundo */
export function acerta(C: Corpo, p: Player, dano: number, oque: string): boolean {
  if (!living(p) || esquivando(p)) return false;
  if (now() < (C.batido.get(p.id) ?? 0)) return false;
  if (!golpe("reitor:" + oque, () => dealDamage(p, dano, C.e.isValid ? C.e : undefined, "entityAttack"))) return false;
  C.batido.set(p.id, now() + 10);
  anota("acerto:" + oque, dano);
  impacto(C, tomDe(C), up(p.location, 1), 0.7);
  return true;
}
/** quem está no chão e dentro leva */
function fere(C: Corpo, dentro: (p: Vector3) => boolean, dano: number, oque: string, ja?: Set<string>) {
  for (const p of C.gente) if (!ja?.has(p.id) && nivel(C, p.location) && dentro(p.location) && acerta(C, p, dano, oque)) ja?.add(p.id);
}
function zona(C: Corpo, ticks: number, oque: string, dentro: Zona["dentro"]) {
  C.zonas.push({ ate: now() + ticks, oque, dentro });
  anota("aviso:" + oque);
}
const gira = (d: Vector3, graus: number): Vector3 => {
  const a = (graus * Math.PI) / 180;
  return { x: d.x * Math.cos(a) - d.z * Math.sin(a), y: 0, z: d.x * Math.sin(a) + d.z * Math.cos(a) };
};
/** distância ao longo e ao lado de uma linha que sai de `o` na direção `d` */
const naLinha = (o: Vector3, d: Vector3, p: Vector3): [number, number] => {
  const x = p.x - o.x,
    z = p.z - o.z;
  return [x * d.x + z * d.z, Math.abs(x * d.z - z * d.x)];
};
/** mira no alvo até `trava` e para */
function mira(C: Corpo, alvo: Player, trava: number) {
  vira(C, alvo.location);
  for (let t = 1; t <= trava; t++) em(C, t, () => living(alvo) && vira(C, alvo.location));
}

// ------------------------------------------------------------------ golpes
/** no impacto de "area" as duas mãos batem no trono */
function maos(C: Corpo, tom: Tom) {
  for (const m of ["maoD", "maoE"] as const) impacto(C, tom, ponta(C, m), 0.6);
}
export interface Golpe {
  /** quanto ele fica ocupado (o maior possível: `faz` pode devolver menos) */
  dura: number;
  /** passos do começo até o primeiro dano: sempre há este aviso */
  aviso: number;
  /** passo em que a mira para de acompanhar: daí em diante é sair do lugar */
  trava?: number;
  longe: number;
  /** só vale a mais do que isto */
  minimo?: number;
  peso: number;
  recarga?: number;
  /** ele continua vindo enquanto conjura */
  anda?: boolean;
  /** golpe grande: depois dele, parado e sofrendo mais por este tanto */
  brecha?: number;
  faz: (C: Corpo, alvo: Player) => number | void;
}

/** a raiz da direita chicoteia: o arco sai do lado direito dele e cruza a frente; o golpe cai em `quando` */
function arco(C: Corpo, alvo: Player, quando: number, dano: number, oque: string, tom: Tom, clipe = true, trava = 14): Zona["dentro"] {
  mira(C, alvo, trava);
  mostra(C, EST.idle);
  const dentro = (p: Vector3) => {
    const l = distXZ(p, C.e.location);
    if (l > ALCANCE.reguada) return false;
    const r = rumo(C.e.location, p);
    const graus = (Math.atan2(C.dir.x * r.z - C.dir.z * r.x, C.dir.x * r.x + C.dir.z * r.z) * 180) / Math.PI;
    return l < 1.3 || (graus >= ARCO.ate && graus <= ARCO.de);
  };
  zona(C, quando, oque, dentro);
  const marca = marcado(C, desenho(C, `rt_arco_${tom}`, rente(C, C.e.location), ALCANCE.reguada), quando);
  for (let t = 1; t <= trava; t++) em(C, t, () => leva(marca, rente(C, C.e.location), C.dir));
  clarao(C, tom, "maoD", 0.9);
  if (clipe) em(C, quando - IMPACTO.golpe1, () => toca(C, EST.golpe1));
  em(C, quando, () => {
    sound(C.e.dimension, "item.trident.riptide_1", ponta(C, "golpe1"), 0.8, 0.7);
    desenho(C, `rt_corte_${tom}`, up(C.e.location, 0.8), ALCANCE.reguada / 2.9);
    for (const a of [ARCO.de - 20, 20, ARCO.ate + 10]) impacto(C, tom, up(add(C.e.location, mul(gira(C.dir, a), ALCANCE.reguada - 0.6)), 0.3), 0.6);
    fere(C, dentro, dano, oque);
  });
  return dentro;
}

export const PAUTA = { passo: 4.5, meia: 0.8 };
/** faixas atravessadas, uma a cada 4,5 blocos, a partir de `z0` */
export const naPauta = (p: Vector3, z0: number) => {
  const m = (((p.z - z0 + PAUTA.passo / 2) % PAUTA.passo) + PAUTA.passo) % PAUTA.passo;
  return Math.abs(m - PAUTA.passo / 2) <= PAUTA.meia;
};
const faixas = (C: Corpo, z0: number) => {
  const zs: number[] = [];
  for (let z = z0 - PAUTA.passo * 6; z <= z0 + PAUTA.passo * 6; z += PAUTA.passo) if (Math.abs(z - C.centro.z) <= MEIO.z - 0.5) zs.push(z);
  return zs;
};

export const RELOGIO = { raio: 19, vao: 1.7, volta: 130 };
const angulo = (C: Corpo, p: Vector3) => Math.atan2(p.z - C.centro.z, p.x - C.centro.x);
const volta = (a: number) => ((a % (Math.PI * 2)) + Math.PI * 2) % (Math.PI * 2);
/** o ponteiro do golpe em andamento, para o teste */
export const ponteiro = { vao: 0, a: 0 };

/** corrida reta do trono: para na parede; um acerto por pessoa */
function corrida(C: Corpo, alvo: Player, aviso: number, vel: number, passos: number) {
  const trava = aviso - 7;
  mira(C, alvo, trava - 1);
  mostra(C, EST.idle);
  sound(C.e.dimension, "mob.ravager.roar", C.e.location, 1.2, 0.6);
  clarao(C, "treva", "coroa", 1.4);
  const origem = { ...C.e.location };
  let d = { ...C.dir };
  const alcance = vel * passos;
  zona(C, aviso + passos, "investida", (p) => { const [r, l] = naLinha(origem, C.dir, p); return r > -1 && r <= alcance + 1.4 && l <= 1.6; });
  const marca = linha(C, "treva", origem, C.dir, 0, ateParede(C, origem, C.dir, alcance + 1), 1.6, aviso + 2);
  const move = () => moveLinha(C, marca, origem, C.dir, 0, ateParede(C, origem, C.dir, alcance + 1), 1.6);
  for (let t = 1; t < trava; t++) em(C, t, move);
  // trava onde a pessoa vai estar quando o trono chegar
  em(C, trava, () => {
    if (living(alvo)) vira(C, adiante(C, alvo, aviso - trava + distXZ(alvo.location, origem) / vel, 0.8));
    move();
  });
  em(C, aviso - 4, () => mostra(C, EST.corre));
  em(C, aviso - 2, () => (d = { ...C.dir }));
  const ja = new Set<string>();
  let parou = false;
  for (let k = 0; k < passos; k++)
    em(C, aviso + k, () => {
      if (parou) return;
      const antes = C.e.location;
      const q = clareia(C, add(antes, mul(d, vel)));
      if (distXZ(q, antes) < vel * 0.4) return void (parou = true);
      C.e.teleport(q);
      if (k % 3 === 0) desenho(C, "rt_paginas_treva", up(antes, 0.6), 0.8);
      fere(C, (p) => distXZ(p, q) <= 1.6, DANO.investida, "investida", ja);
    });
  em(C, aviso + passos, () => mostra(C, EST.idle));
}

export const FOLHEADA = { raio: 3, sai: 12, cai: 30 };
export const DITADO = { raio: 1.7, marcas: [2, 14, 26], queda: 20 };

export const GOLPES: Record<string, Golpe> = {
  // ---------------- de todas as fases ----------------
  /** vira páginas, reaparece junto da pessoa e bate: é a aproximação dele */
  folheada: {
    trava: FOLHEADA.sai,
    dura: 46,
    aviso: FOLHEADA.cai,
    longe: 40,
    minimo: 3.5,
    peso: 5,
    recarga: 70,
    faz: (C, alvo) => {
      const tom = tomDe(C);
      vira(C, alvo.location);
      toca(C, EST.canaliza);
      sound(C.e.dimension, "item.book.page_turn", C.e.location, 4, 0.7);
      desenho(C, `rt_paginas_${tom}`, up(C.e.location, 1.6), 1.6);
      em(C, 6, () => desenho(C, `rt_paginas_${tom}`, up(C.e.location, 1), 1.2));
      em(C, FOLHEADA.sai, () => {
        const q = living(alvo) ? adiante(C, alvo, FOLHEADA.cai - FOLHEADA.sai) : solo(C, clareia(C, C.e.location));
        const de = C.e.location;
        const vem = distXZ(de, q) > 0.2 ? rumo(q, de) : mul(C.dir, -1);
        const dentro = (p: Vector3) => distXZ(p, q) <= FOLHEADA.raio;
        zona(C, FOLHEADA.cai - FOLHEADA.sai, "folheada", dentro);
        redondo(C, tom, q, FOLHEADA.raio, FOLHEADA.cai - FOLHEADA.sai);
        C.e.teleport(clareia(C, add(q, mul(vem, 1.8))));
        vira(C, q);
        sound(C.e.dimension, "item.book.page_turn", C.e.location, 4, 1.3);
        desenho(C, `rt_paginas_${tom}`, up(C.e.location, 1.6), 1.6);
        toca(C, EST.golpe2);
        em(C, FOLHEADA.cai - FOLHEADA.sai, () => {
          sound(C.e.dimension, "random.explode", q, 0.7, 1.1);
          onda(C, tom, q, FOLHEADA.raio);
          impacto(C, tom, up(q, 0.6), 1.6);
          fere(C, dentro, DANO.folheada, "folheada");
        });
      });
    },
  },
  /** o castigo de quem fica longe: três marcas, a primeira e a última onde você vai estar, a do meio onde você está */
  ditado: {
    dura: 56,
    aviso: DITADO.marcas[0] + DITADO.queda,
    longe: 40,
    minimo: 6,
    peso: 4,
    recarga: 110,
    anda: true,
    faz: (C) => {
      const tom = tomDe(C);
      const cai: Vfx = tom === "treva" ? "rt_cai_tinta" : tom === "gelo" ? "rt_cai_lasca" : "rt_cai_pagina";
      toca(C, EST.aponta);
      sound(C.e.dimension, "item.book.page_turn", C.e.location, 3, 0.5);
      clarao(C, tom, "aponta", 1.2);
      const ja = new Set<string>();
      DITADO.marcas.forEach((t0, i) =>
        em(C, t0, () => {
          const lugares = C.gente.map((p) => adiante(C, p, DITADO.queda, i === 1 ? 0 : 1));
          const dentro = (p: Vector3) => lugares.some((q) => distXZ(p, q) <= DITADO.raio);
          zona(C, DITADO.queda, "ditado", dentro);
          for (const q of lugares) redondo(C, tom, q, DITADO.raio, DITADO.queda);
          sound(C.e.dimension, "note.hat", lugares[0] ?? C.e.location, 3, 0.8 + i * 0.3);
          em(C, DITADO.queda - 11, () => lugares.forEach((q) => desenho(C, cai, q, 1.1)));
          em(C, DITADO.queda, () => {
            for (const q of lugares) impacto(C, tom, up(q, 0.4), 1.2);
            sound(C.e.dimension, tom === "gelo" ? "random.glass" : "random.explode", lugares[0] ?? C.e.location, 0.8, 1.5);
            fere(C, dentro, DANO.ditado, "ditado", ja);
          });
        }),
      );
    },
  },
  // ---------------- fase 1: luz, no ritmo de quem ensina ----------------
  reguada: { trava: 14, dura: 34, aviso: 22, longe: ALCANCE.reguada, peso: 6, faz: (C, alvo) => void arco(C, alvo, 22, DANO.reguada, "reguada", tomDe(C)) },
  /** o tempo falso: ergue o dedo e segura; o golpe só vem depois do estalo */
  falsa: {
    trava: 16,
    dura: 72,
    aviso: 40,
    longe: ALCANCE.reguada + 0.5,
    peso: 4,
    recarga: 90,
    faz: (C, alvo) => {
      const estalo = 28 + rand.int(0, 14);
      arco(C, alvo, estalo + IMPACTO.golpe1, DANO.reguada, "falsa", tomDe(C), false, 16);
      toca(C, EST.aponta);
      sound(C.e.dimension, "block.amethyst_block.chime", C.e.location, 2, 0.5);
      em(C, estalo, () => {
        tique(C, ponta(C, "aponta"));
        toca(C, EST.golpe1);
      });
      return estalo + IMPACTO.golpe1 + 14;
    },
  },
  /** o trono empina e bate: círculo em volta da base */
  batida: {
    trava: 16,
    dura: 46,
    aviso: 28,
    longe: PONTAS.base[0] + ALCANCE.batida,
    peso: 5,
    recarga: 70,
    brecha: 30,
    faz: (C, alvo) => {
      mira(C, alvo, 16);
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.anvil.use", C.e.location, 1, 0.4);
      const tom = tomDe(C);
      const dentro = (p: Vector3) => distXZ(p, ponta(C, "base")) <= ALCANCE.batida;
      zona(C, 28, "batida", dentro);
      const marca = redondo(C, tom, ponta(C, "base"), ALCANCE.batida, 28);
      for (let t = 1; t <= 16; t++) em(C, t, () => leva(marca, rente(C, ponta(C, "base")), C.dir));
      em(C, 28 - IMPACTO.golpe2, () => toca(C, EST.golpe2));
      em(C, 28, () => {
        const q = ponta(C, "beira");
        sound(C.e.dimension, "random.explode", q, 0.7, 0.8);
        onda(C, tom, ponta(C, "base"), ALCANCE.batida);
        impacto(C, tom, ponta(C, "golpe2"), 1.4);
        desenho(C, `rt_paginas_${tom}`, up(q, 0.4), 1.4);
        enfeite(C.e, "fendas:smoke", q, { color: [0.5, 0.45, 0.4, 0.8], count: 10, radius: 2, size: 0.6, speed: 1.2 });
        fere(C, dentro, DANO.batida, "batida");
      });
    },
  },
  /** três páginas em compasso: a primeira vai onde você está, as outras onde você vai estar */
  licao: {
    dura: 76,
    aviso: 24,
    longe: 30,
    peso: 6,
    recarga: 110,
    anda: true,
    faz: (C, alvo) => {
      mostra(C, EST.idle);
      for (let k = 0; k < 3; k++) {
        const sai = 22 + k * 16;
        em(C, sai - 14, () => {
          if (living(alvo)) vira(C, k ? adiante(C, alvo, 14 + distXZ(alvo.location, C.e.location), 0.85) : alvo.location);
          sound(C.e.dimension, "note.pling", C.e.location, 2, 0.8 + k * 0.2);
          const o = { ...C.e.location },
            d = { ...C.dir };
          const fim = ateParede(C, o, d, 22);
          zona(C, 14, "licao", (p) => { const [r, l] = naLinha(o, d, p); return r > 0.5 && r <= 22 && l <= 0.8; });
          linha(C, k === 1 ? "arcano" : "luz", o, d, 0.5, fim, 0.8, 14);
          clarao(C, "luz", "solta", 0.9);
          em(C, 14 - IMPACTO.solta, () => toca(C, EST.solta));
          em(C, 14, () => {
            sound(C.e.dimension, "item.trident.throw", ponta(C, "solta"), 1, 1.5);
            const ja = new Set<string>();
            // a página anda 1 bloco por passo, baixando da mão até a altura do peito
            voando(C, "rt_pagina", up(add(o, mul(d, 1)), PONTAS.solta[1]), up(add(o, mul(d, fim)), 1), Math.max(2, Math.round(fim - 1)), 1.2);
            for (let i = 1; i <= 22; i++)
              em(
                C,
                i,
                () => {
                  if (i > fim) return;
                  if (i === Math.round(fim)) impacto(C, "luz", up(add(o, mul(d, i)), 1), 0.8);
                  fere(C, (p) => { const [r, l] = naLinha(o, d, p); return Math.abs(r - i) <= 0.8 && l <= 0.8; }, DANO.licao, "licao", ja);
                },
                true,
              );
          });
        });
      }
    },
  },
  /** colunas de luz onde cada um está e, logo depois, onde vai estar */
  colunas: {
    dura: 58,
    aviso: 30,
    longe: 30,
    peso: 5,
    recarga: 90,
    anda: true,
    faz: (C) => {
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.beacon.power_select", C.e.location, 2, 1.2);
      clarao(C, "luz", "coroa", 1.4);
      const leva_ = (onde: number, tom: Tom, lugares: Vector3[]) => {
        const dentro = (p: Vector3) => lugares.some((q) => distXZ(p, q) <= 1.8);
        zona(C, 30, "colunas", dentro);
        for (const q of lugares) redondo(C, tom, q, 1.8, 30);
        em(C, 30, () => {
          for (const q of lugares) {
            sound(C.e.dimension, "beacon.activate", q, 0.8, 1.6 + onde * 0.2);
            desenho(C, "rt_coluna", q, 1.2);
            impacto(C, tom, up(q, 0.4), 1.2);
          }
          fere(C, dentro, DANO.colunas, "colunas");
        });
      };
      leva_(0, "luz", C.gente.map((p) => solo(C, clareia(C, p.location, 0.6))));
      em(C, 16, () => leva_(1, "arcano", C.gente.map((p) => adiante(C, p, 30, 0.8))));
      em(C, 30 - IMPACTO.area, () => toca(C, EST.area));
      em(C, 30, () => maos(C, "luz"));
    },
  },
  /** a pauta: faixas de luz no chão; depois as do meio. Quem foi para o vão volta */
  pauta: {
    dura: 70,
    aviso: 30,
    longe: 30,
    peso: 4,
    recarga: 180,
    brecha: 26,
    faz: (C, alvo) => {
      mostra(C, EST.canaliza);
      sound(C.e.dimension, "block.amethyst_block.chime", C.e.location, 3, 0.7);
      clarao(C, "arcano", "coroa", 1.6);
      const z0 = alvo.location.z;
      const leste = { x: 1, y: 0, z: 0 };
      for (const [k, desloca, comeca, cai] of [[0, 0, 0, 30], [1, PAUTA.passo / 2, 32, 58]] as const) {
        const z = z0 + desloca;
        const tom: Tom = k ? "arcano" : "luz";
        const poe = () => {
          zona(C, cai - Math.max(1, comeca), "pauta", (p) => naPauta(p, z));
          for (const f of faixas(C, z)) linha(C, tom, { x: C.centro.x - MEIO.x, y: C.chao, z: f }, leste, 0, MEIO.x * 2, PAUTA.meia, cai - Math.max(1, comeca));
        };
        if (comeca) em(C, comeca, poe);
        else poe();
        em(C, cai, () => {
          sound(C.e.dimension, "note.bell", C.e.location, 3, 0.8 + k * 0.4);
          for (const f of faixas(C, z)) for (const x of [-8, 0, 8]) impacto(C, tom, { x: C.centro.x + x + k * 3, y: C.chao + 0.3, z: f }, 1.3);
          fere(C, (p) => naPauta(p, z), DANO.pauta, "pauta");
        });
      }
    },
  },

  // ---------------- fase 2: tempo e gelo ----------------
  /** a reguada que bate de novo, atrasada, no mesmo lugar */
  eco: {
    trava: 14,
    dura: 64,
    aviso: 22,
    longe: ALCANCE.reguada,
    peso: 6,
    recarga: 60,
    faz: (C, alvo) => {
      const dentro = arco(C, alvo, 22, DANO.eco, "eco", "gelo");
      em(C, 23, () => {
        zona(C, 29, "eco_volta", dentro);
        marcado(C, desenho(C, "rt_arco_arcano", rente(C, C.e.location), ALCANCE.reguada), 29);
        // o tique do relógio: três batidas, na terceira o gelo estoura
        for (const t of [5, 15, 25]) em(C, t, () => (sound(C.e.dimension, "note.hat", C.e.location, 3, 0.7 + t / 40), clarao(C, "arcano", "coroa", 0.7 + t / 30)));
      });
      em(C, 52, () => {
        sound(C.e.dimension, "random.glass", C.e.location, 2, 0.6);
        desenho(C, "rt_corte_gelo", up(C.e.location, 0.8), ALCANCE.reguada / 2.9, mul(C.dir, -1));
        for (let a = ARCO.de; a >= ARCO.ate; a -= 40) impacto(C, "gelo", up(add(C.e.location, mul(gira(C.dir, a), ALCANCE.reguada - 0.7)), 0.5), 0.8);
        fere(C, dentro, DANO.ecoVolta, "eco_volta");
      });
    },
  },
  /** uma lâmina de gelo que vai até a parede e volta pelo mesmo caminho */
  vaievem: {
    trava: 16,
    dura: 76,
    aviso: 24,
    longe: 30,
    peso: 6,
    recarga: 90,
    faz: (C, alvo) => {
      mira(C, alvo, 14);
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.bell.hit", C.e.location, 3, 1.4);
      clarao(C, "gelo", "solta", 1.2);
      let o = { ...C.e.location },
        d = { ...C.dir },
        len = 18;
      zona(C, 24, "vaievem", (p) => { const [r, l] = naLinha(C.e.location, C.dir, p); return r > 0.5 && r <= 19 && l <= 1.1; });
      const marca = linha(C, "gelo", C.e.location, C.dir, 0.5, ateParede(C, C.e.location, C.dir, 18), 1.1, 24);
      const move = () => moveLinha(C, marca, C.e.location, C.dir, 0.5, ateParede(C, C.e.location, C.dir, 18), 1.1);
      for (let t = 1; t < 16; t++) em(C, t, move);
      // mira adiantada: onde a pessoa vai estar quando a lâmina chegar
      em(C, 16, () => {
        if (living(alvo)) vira(C, adiante(C, alvo, 8 + distXZ(alvo.location, C.e.location) / 0.75, 0.7));
        move();
        o = { ...C.e.location };
        d = { ...C.dir };
        len = ateParede(C, o, d, 18);
      });
      em(C, 24 - IMPACTO.solta, () => toca(C, EST.solta));
      const idas = new Set<string>(),
        voltas = new Set<string>();
      const V = 0.75;
      let lamina: Entity | undefined;
      em(C, 24, () => (lamina = marcado(C, desenho(C, "rt_lamina", up(o, 1), 1.2, d), 49)));
      for (let k = 0; k <= 48; k++)
        em(C, 24 + k, () => {
          const s = k * V;
          if (s > len * 2) return apaga(lamina);
          const volta = s > len;
          const r = volta ? len * 2 - s : s;
          const q = add(o, mul(d, r));
          leva(lamina, up(solo(C, q), 1), volta ? mul(d, -1) : d);
          if (volta && s - V <= len) sound(C.e.dimension, "random.anvil_land", q, 0.6, 1.8), impacto(C, "gelo", up(q, 1), 1.2);
          fere(C, (p) => { const [ao, l] = naLinha(o, d, p); return Math.abs(ao - r) <= 0.9 && l <= 1.1; }, DANO.vaievem, volta ? "vaievem_volta" : "vaievem", volta ? voltas : idas);
        });
    },
  },
  /** cinco estilhaços parados no ar, um tempo que muda; só partem depois do estalo. O vão entre eles salva */
  suspensas: {
    trava: 20,
    dura: 72,
    aviso: 36,
    longe: 13,
    peso: 5,
    recarga: 80,
    faz: (C, alvo) => {
      const parte = 36 + rand.int(0, 16);
      mira(C, alvo, 19);
      mostra(C, EST.canaliza);
      sound(C.e.dimension, "block.amethyst_block.place", C.e.location, 2, 0.5);
      const LEQUE = [-50, -25, 0, 25, 50];
      const noLeque = (p: Vector3) => LEQUE.some((a) => { const [r, l] = naLinha(C.e.location, gira(C.dir, a), p); return r > 0.6 && r <= 12 && l <= 0.55; });
      zona(C, parte, "suspensas", noLeque);
      const no = (a: number, r: number, h: number) => up(add(C.e.location, mul(gira(C.dir, a), r)), h);
      const reguas = LEQUE.map((a) => linha(C, "gelo", C.e.location, gira(C.dir, a), 0.6, ateParede(C, C.e.location, gira(C.dir, a), 12), 0.55, parte));
      const lascas = LEQUE.map((a) => marcado(C, desenho(C, "rt_lasca", no(a, 1.6, 2.4), 1, gira(C.dir, a)), parte));
      const move = () =>
        LEQUE.forEach((a, i) => {
          moveLinha(C, reguas[i], C.e.location, gira(C.dir, a), 0.6, ateParede(C, C.e.location, gira(C.dir, a), 12), 0.55);
          leva(lascas[i], no(a, 1.6, 2.4), gira(C.dir, a));
        });
      for (let t = 1; t < 20; t++) em(C, t, move);
      em(C, 20, () => {
        if (living(alvo)) vira(C, adiante(C, alvo, parte - 20, 0.5));
        move();
      });
      em(C, parte - 8, () => {
        mostra(C, EST.idle);
        tique(C, ponta(C, "solta"));
        toca(C, EST.solta);
      });
      em(C, parte, () => {
        sound(C.e.dimension, "random.glass", ponta(C, "solta"), 1.5, 1.4);
        for (const a of LEQUE) {
          const fim = ateParede(C, C.e.location, gira(C.dir, a), 12);
          voando(C, "rt_lasca", no(a, 1.6, 2.4), no(a, fim, 0.6), 4, 1.2);
          em(C, 4, () => impacto(C, "gelo", no(a, fim, 0.5), 0.8), true);
        }
        for (const p of C.gente) if (nivel(C, p.location) && noLeque(p.location) && acerta(C, p, DANO.suspensas, "suspensas") && !defendeu(p)) p.addEffect("slowness", 40, { amplifier: 1, showParticles: false });
      });
      return parte + 20;
    },
  },
  /** o relógio no chão: o ponteiro dá uma volta, com um vão para passar, e duas lascas caem em quem parar nele */
  ponteiro: {
    dura: 190,
    aviso: 40,
    longe: 40,
    peso: 6,
    recarga: 520,
    brecha: 30,
    faz: (C, alvo) => {
      mostra(C, EST.canaliza);
      sound(C.e.dimension, "block.bell.hit", C.centro, 4, 0.5);
      clarao(C, "gelo", "coroa", 1.8);
      const raioAlvo = distXZ(alvo.location, C.centro);
      // o vão nunca fica onde a pessoa já está: tem de se mexer, e há tempo para chegar
      const vao = Math.min(10, Math.max(2.5, raioAlvo + (raioAlvo > 6 ? -3.5 : 3.5)));
      const passo = (Math.PI * 2) / RELOGIO.volta;
      const a0 = angulo(C, alvo.location) - Math.PI * 0.6;
      ponteiro.vao = vao;
      ponteiro.a = a0;
      const dirDe = (a: number) => ({ x: Math.cos(a), y: 0, z: Math.sin(a) });
      const dura = 40 + RELOGIO.volta;
      for (const r of [vao - RELOGIO.vao, vao + RELOGIO.vao]) marcado(C, desenho(C, "rt_vao", rente(C, C.centro), r / 4), dura);
      // o ponteiro em dois pedaços, um de cada lado do vão
      const MEIA = 0.35;
      const pedacos = (d: Vector3): [number, number][] => {
        const fim = ateParede(C, C.centro, d, RELOGIO.raio);
        return [[1, Math.min(fim, vao - RELOGIO.vao)], [vao + RELOGIO.vao, Math.max(vao + RELOGIO.vao, fim)]];
      };
      const maos_ = pedacos(dirDe(a0)).map(([de, ate]) => linha(C, "gelo", C.centro, dirDe(a0), de, ate, MEIA, dura));
      const move = (a: number) => pedacos(dirDe(a)).forEach(([de, ate], i) => moveLinha(C, maos_[i], C.centro, dirDe(a), de, ate, MEIA));
      anota("aviso:ponteiro");
      C.zonas.push({ ate: now() + dura, oque: "ponteiro", dentro: (p) => Math.abs(distXZ(p, C.centro) - vao) > RELOGIO.vao });
      for (const t of [10, 20, 30]) em(C, t, () => sound(C.e.dimension, "note.hat", C.centro, 4, 0.8));
      const ja = new Set<string>(),
        lascados = new Set<string>();
      for (const quando of [70, 120])
        em(C, quando, () => {
          const lugares = C.gente.map((p) => adiante(C, p, 20));
          const dentro = (p: Vector3) => lugares.some((q) => distXZ(p, q) <= 1.5);
          zona(C, 20, "lasca", dentro);
          for (const q of lugares) redondo(C, "arcano", q, 1.5, 20);
          em(C, 9, () => lugares.forEach((q) => desenho(C, "rt_cai_lasca", q, 1)));
          em(C, 20, () => (lugares.forEach((q) => impacto(C, "gelo", up(q, 0.4), 1)), fere(C, dentro, DANO.lasca, "lasca", lascados)));
        });
      let antes = a0;
      for (let k = 1; k <= RELOGIO.volta; k++)
        em(C, 40 + k, () => {
          const a = a0 + passo * k;
          ponteiro.a = a;
          move(a);
          if (k % 10 === 0) sound(C.e.dimension, "note.hat", C.centro, 3, 1.2);
          for (const p of C.gente) {
            const r = distXZ(p.location, C.centro);
            if (ja.has(p.id) || !nivel(C, p.location) || r < 0.8 || Math.abs(r - vao) <= RELOGIO.vao) continue;
            // o ponteiro passou por ela entre o passo anterior e este
            if (volta(angulo(C, p.location) - antes) <= volta(a - antes) + 0.001 && acerta(C, p, DANO.ponteiro, "ponteiro")) ja.add(p.id);
          }
          antes = a;
        });
      em(C, 41 + RELOGIO.volta, () => mostra(C, EST.idle));
    },
  },

  // ---------------- fase 3: trevas ----------------
  chicote: { trava: 8, dura: 24, aviso: 16, longe: ALCANCE.reguada, peso: 6, faz: (C, alvo) => void arco(C, alvo, 16, DANO.chicote, "chicote", "treva", true, 8) },
  /** três mãos de tinta: sob você, e onde você vai estar */
  garra: {
    dura: 56,
    aviso: 24,
    longe: 30,
    peso: 5,
    recarga: 50,
    faz: (C, alvo) => {
      vira(C, alvo.location);
      toca(C, EST.mergulha);
      sound(C.e.dimension, "dig.rooted_dirt", C.e.location, 3, 0.5);
      clarao(C, "treva", "maoD", 1.2);
      const ja = new Set<string>();
      for (const [i, t0] of [0, 13, 26].entries()) {
        const poe = () => {
          if (!living(alvo)) return;
          const q = i ? adiante(C, alvo, 24, i === 1 ? 1 : 0.6) : solo(C, clareia(C, alvo.location, 0.6));
          const dentro = (p: Vector3) => distXZ(p, q) <= 1.6;
          zona(C, 24, "garra", dentro);
          redondo(C, "treva", q, 1.6, 24);
          em(C, 24, () => {
            sound(C.e.dimension, "mob.ravager.bite", q, 1.5, 0.6 + i * 0.15);
            desenho(C, "gd_maos", q, 1.6);
            for (const p of C.gente) if (!ja.has(p.id) && nivel(C, p.location) && dentro(p.location) && acerta(C, p, DANO.garra, "garra")) (ja.add(p.id), defendeu(p) || p.addEffect("slowness", 30, { amplifier: 1, showParticles: false }));
          });
        };
        if (t0) em(C, t0, poe);
        else poe();
      }
    },
  },
  /** raízes que brotam uma atrás da outra, em linha */
  espinheiro: {
    trava: 14,
    dura: 50,
    aviso: 24,
    longe: 15,
    peso: 5,
    recarga: 70,
    faz: (C, alvo) => {
      mira(C, alvo, 13);
      toca(C, EST.mergulha);
      sound(C.e.dimension, "dig.rooted_dirt", C.e.location, 3, 0.7);
      clarao(C, "treva", "maoD", 1);
      zona(C, 24, "espinheiro", (p) => { const [r, l] = naLinha(C.e.location, C.dir, p); return r > 0.6 && r <= 16 && l <= 1.4; });
      const marca = linha(C, "treva", C.e.location, C.dir, 0.6, ateParede(C, C.e.location, C.dir, 16), 1.4, 24);
      const move = () => moveLinha(C, marca, C.e.location, C.dir, 0.6, ateParede(C, C.e.location, C.dir, 16), 1.4);
      for (let t = 1; t < 14; t++) em(C, t, move);
      em(C, 14, () => {
        if (living(alvo)) vira(C, adiante(C, alvo, 10 + distXZ(alvo.location, C.e.location) * 1.4, 0.7));
        move();
      });
      const ja = new Set<string>();
      for (let k = 0; k < 7; k++)
        em(C, 24 + k * 3, () => {
          const q = solo(C, add(C.e.location, mul(C.dir, 1.6 + k * 2.2)));
          if (!naSala(C, q)) return;
          sound(C.e.dimension, "dig.wood", q, 1, 0.5);
          desenho(C, "rt_raiz", q, 1.3);
          impacto(C, "treva", up(q, 0.6), 0.8);
          fere(C, (p) => distXZ(p, q) <= 1.4, DANO.espinheiro, "espinheiro", ja);
        });
    },
  },
  investida: { trava: 13, dura: 46, aviso: 20, longe: 18, peso: 5, recarga: 80, faz: (C, alvo) => corrida(C, alvo, 20, 0.8, 16) },
  /** as raízes abrem em volta do trono inteiro */
  coroa: {
    dura: 40,
    aviso: 28,
    longe: ALCANCE.coroa,
    peso: 4,
    recarga: 120,
    brecha: 36,
    faz: (C) => {
      mostra(C, EST.idle);
      sound(C.e.dimension, "mob.warden.sonic_charge", C.e.location, 1.5, 1.2);
      const dentro = (p: Vector3) => distXZ(p, C.e.location) <= ALCANCE.coroa;
      zona(C, 28, "coroa", dentro);
      redondo(C, "treva", C.e.location, ALCANCE.coroa, 28);
      clarao(C, "treva", "coroa", 1.6);
      em(C, 28 - IMPACTO.area, () => toca(C, EST.area));
      em(C, 28, () => {
        maos(C, "treva");
        sound(C.e.dimension, "random.explode", C.e.location, 1, 0.5);
        onda(C, "treva", C.e.location, ALCANCE.coroa);
        for (let a = 0; a < 360; a += 40) desenho(C, "rt_raiz", solo(C, add(C.e.location, mul(gira({ x: 1, y: 0, z: 0 }, a), ALCANCE.coroa - 1.2))), 1.2);
        fere(C, dentro, DANO.coroa, "coroa");
      });
    },
  },

  // ---------------- contra quem voa ----------------
  lanterna: {
    trava: 13,
    dura: 36,
    aviso: 24,
    longe: 40,
    peso: 0,
    faz: (C, alvo) => {
      mostra(C, EST.idle);
      vira(C, alvo.location);
      let para = up(alvo.location, 0.9);
      const perto = (p: Vector3) => Math.hypot(p.x - para.x, p.y + 0.9 - para.y, p.z - para.z) <= 1.7;
      zona(C, 24, "lanterna", perto);
      const tom = tomDe(C);
      const alvoNoAr = marcado(C, desenho(C, `rt_aviso_${tom}`, para, 1.7), 24);
      const fio = marcado(C, desenho(C, `rt_regua_${tom}`, ponta(C, "solta"), 0.3, sub(para, ponta(C, "solta"))), 24);
      const move = () => {
        const de = ponta(C, "solta");
        leva(alvoNoAr, para);
        estica(fio, de, para, false);
        mede(fio, Math.hypot(para.x - de.x, para.y - de.y, para.z - de.z), 0.3);
      };
      move();
      for (let t = 1; t < 24; t++)
        em(C, t, () => {
          if (t <= 13 && living(alvo)) (para = up(alvo.location, 0.9)), vira(C, alvo.location);
          move();
        });
      em(C, 24 - IMPACTO.solta, () => toca(C, EST.solta));
      em(C, 24, () => {
        sound(C.e.dimension, "item.trident.thunder", para, 0.6, 1.6);
        clarao(C, tom, "solta", 1.2);
        impacto(C, tom, para, 1.6);
        for (const p of C.gente) if (perto(p.location)) acerta(C, p, DANO.lanterna, "lanterna");
      });
    },
  },
};

/** repertório por fase */
export const REPERTORIO: Record<number, string[]> = {
  1: ["reguada", "falsa", "batida", "licao", "colunas", "pauta", "folheada", "ditado"],
  2: ["eco", "batida", "vaievem", "suspensas", "ponteiro", "folheada", "ditado"],
  3: ["chicote", "falsa", "garra", "espinheiro", "investida", "coroa", "folheada", "ditado"],
};
/** sequências que emendam perto e longe; parado em qualquer uma delas, o ferro completo perde menos de 32 */
export const CADEIAS: Record<number, string[][]> = {
  1: [["folheada", "reguada"], ["reguada", "licao"], ["colunas", "folheada"], ["falsa", "batida"]],
  2: [["folheada", "eco"], ["vaievem", "folheada"], ["suspensas", "batida"], ["folheada", "suspensas"], ["eco", "ditado"]],
  3: [["investida", "chicote"], ["folheada", "coroa"], ["garra", "espinheiro"], ["chicote", "falsa"], ["folheada", "chicote", "garra"]],
};
