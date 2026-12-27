/**
 * Golpes do Reitor (a luta está em boss/reitor.ts). Uma escola por fase: luz, tempo e gelo, trevas. Cada golpe é uma linha
 * do tempo na fila da luta: morre se ele perder a postura, uma vela ou a fase. Nada fica no chão depois do golpe (um efeito
 * de área por vez) e nenhum bloco muda. Tempos em passos do jogo (20 = 1 s).
 */
import { Entity, Player, Vector3 } from "@minecraft/server";
import { chao } from "../classes/golpe_util";
import { getRT } from "../combat/state";
import { RGBA, add, dealDamage, distXZ, living, mul, now, sound, sub, up } from "../core/util";
import { fx } from "../core/util";
import { guinada, rumo } from "./irmas_golpes";
import { ALCANCE, ARCO, IMPACTO, PONTAS, pontaEm, type Ponta } from "./reitor_pontas";

/** valores de fendas:estado (contrato do modelo) */
export const EST = { idle: 0, anda: 1, acorda: 2, golpe1: 3, golpe2: 4, aponta: 5, solta: 6, area: 7, canaliza: 8, canta: 9, mergulha: 10, cansado: 11, corre: 12, muda: 13, morre: 14 } as const;
export { ALCANCE, IMPACTO };

/** metade da largura (x) e da profundidade (z) do piso livre do salão */
export const MEIO = { x: 12.5, z: 13.5 };

/**
 * Dano de tabela. Faixa elite, Difícil e Vigor entram antes da armadura; a curva medida com ferro completo está em
 * boss/experimento_golpes.ts (8 vira 8,7; 10 vira 11,9). Nada passa de 12,5 num golpe nem de 16 somando os acertos.
 * `errou` é o da pergunta: dano mágico direto, que nunca mata.
 */
export const DANO = {
  reguada: 9.2, batida: 9.7, licao: 4.8, colunas: 9, pauta: 7,
  eco: 7, ecoVolta: 6.5, vaievem: 6.5, suspensas: 9, ponteiro: 9.7,
  chicote: 9, garra: 8, espinheiro: 9.2, investida: 9.7, coroa: 9.5,
  lanterna: 8, errou: 7,
};

export const LUZ: RGBA = [1, 0.87, 0.5, 1];
export const ARCANO: RGBA = [0.75, 0.6, 1, 1];
export const GELO: RGBA = [0.6, 0.9, 1, 1];
export const TREVA: RGBA = [0.55, 0.2, 0.85, 0.95];
export const COR_FASE: Record<number, RGBA> = { 1: LUZ, 2: GELO, 3: TREVA };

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

// ------------------------------------------------------------------ dano
const esquivando = (p: Player) => now() < getRT(p).dodgeUntil;
const nivel = (C: Corpo, p: Vector3) => Math.abs(p.y - C.chao) < 2.2;
/** golpe dele: esquiva evita, e dois golpes na mesma pessoa nunca caem a menos de meio segundo */
export function acerta(C: Corpo, p: Player, dano: number, oque: string): boolean {
  if (!living(p) || esquivando(p)) return false;
  if (now() < (C.batido.get(p.id) ?? 0)) return false;
  if (!dealDamage(p, dano, C.e.isValid ? C.e : undefined, "entityAttack")) return false;
  C.batido.set(p.id, now() + 10);
  anota("acerto:" + oque, dano);
  enfeite(C.e, "fendas:burst", up(p.location, 1), { color: [0.85, 0.85, 0.8, 1], count: 6, speed: 3, size: 0.09 });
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
/** poeira na borda, no chão de verdade */
function marca(C: Corpo, pos: Vector3, raio: number, cor: RGBA, n = 8) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + now() * 0.05;
    aviso(C.e, "fendas:mote", up(solo(C, { x: pos.x + Math.cos(a) * raio, y: pos.y, z: pos.z + Math.sin(a) * raio }), 0.15), { color: cor, count: 1, size: 0.15, life: 0.4, speed: 0.1 });
  }
}
function risco(C: Corpo, o: Vector3, d: Vector3, de: number, ate: number, cor: RGBA, passo = 1.6) {
  for (let r = de; r <= ate; r += passo) aviso(C.e, "fendas:mote", up(solo(C, add(o, mul(d, r))), 0.15), { color: cor, count: 1, size: 0.13, life: 0.4, speed: 0.1 });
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
function maos(C: Corpo, cor: RGBA) {
  for (const m of ["maoD", "maoE"] as const) enfeite(C.e, "fendas:burst", ponta(C, m), { color: cor, count: 8, speed: 2, size: 0.14 });
}
export interface Golpe {
  /** quanto ele fica ocupado */
  dura: number;
  /** passos do começo até o primeiro dano: sempre há este aviso */
  aviso: number;
  /** passo em que a mira para de acompanhar: daí em diante é sair do lugar */
  trava?: number;
  longe: number;
  peso: number;
  recarga?: number;
  faz: (C: Corpo, alvo: Player) => void;
}

/** a raiz da direita chicoteia: o arco sai do lado direito dele e cruza a frente */
function arco(C: Corpo, alvo: Player, aviso_: number, dano: number, oque: string, cor: RGBA): Zona["dentro"] {
  mira(C, alvo, aviso_ - 8);
  mostra(C, EST.idle);
  const dentro = (p: Vector3) => {
    const l = distXZ(p, C.e.location);
    if (l > ALCANCE.reguada) return false;
    const r = rumo(C.e.location, p);
    const graus = (Math.atan2(C.dir.x * r.z - C.dir.z * r.x, C.dir.x * r.x + C.dir.z * r.z) * 180) / Math.PI;
    return l < 1.3 || (graus >= ARCO.ate && graus <= ARCO.de);
  };
  zona(C, aviso_, oque, dentro);
  const PASSOS = 5,
    grau = (i: number) => ARCO.de + ((ARCO.ate - ARCO.de) * i) / PASSOS;
  for (let t = 1; t < aviso_; t += 4)
    em(C, t, () => {
      for (let i = 0; i <= PASSOS; i++) risco(C, C.e.location, gira(C.dir, grau(i)), ALCANCE.reguada, ALCANCE.reguada, cor);
      // a raiz se arma do lado direito
      enfeite(C.e, "fendas:converge", up(add(C.e.location, mul(gira(C.dir, ARCO.de), ALCANCE.reguada - 0.4)), 0.4), { color: cor, count: 4, radius: 0.6 });
    });
  em(C, aviso_ - IMPACTO.golpe1, () => toca(C, EST.golpe1));
  // o rastro varre da direita para a esquerda, passando pela ponta no quadro do impacto
  for (let i = 0; i <= PASSOS; i++)
    em(C, aviso_ - 3 + i, () => enfeite(C.e, "fendas:smoke", up(add(C.e.location, mul(gira(C.dir, grau(i)), ALCANCE.reguada - 0.6)), 0.3), { color: cor, count: 3, radius: 0.3, size: 0.4, speed: 0.6 }));
  em(C, aviso_, () => {
    sound(C.e.dimension, "item.trident.riptide_1", ponta(C, "golpe1"), 0.8, 0.7);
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
function desenhaPauta(C: Corpo, z0: number, cor: RGBA, i: number, por = aviso, entre = 5) {
  for (let z = z0 - PAUTA.passo * 6; z <= z0 + PAUTA.passo * 6; z += PAUTA.passo) {
    if (Math.abs(z - C.centro.z) > MEIO.z) continue;
    for (let x = -MEIO.x + 1 + (i % 3); x <= MEIO.x - 1; x += entre)
      por(C.e, "fendas:mote", { x: C.centro.x + x, y: C.chao + 0.2, z }, { color: cor, count: 3, radius: 0.8, size: 0.18, life: 0.4, speed: 0.1 });
  }
}

export const RELOGIO = { raio: 19, vao: 1.7, volta: 130 };
const angulo = (C: Corpo, p: Vector3) => Math.atan2(p.z - C.centro.z, p.x - C.centro.x);
const volta = (a: number) => ((a % (Math.PI * 2)) + Math.PI * 2) % (Math.PI * 2);
/** o ponteiro do golpe em andamento, para o teste */
export const ponteiro = { vao: 0, a: 0 };

/** corrida reta do trono: para na parede; um acerto por pessoa */
function corrida(C: Corpo, alvo: Player, aviso: number, vel: number, passos: number) {
  mira(C, alvo, aviso - 7);
  mostra(C, EST.idle);
  sound(C.e.dimension, "mob.ravager.roar", C.e.location, 1.2, 0.6);
  const origem = { ...C.e.location };
  let d = { ...C.dir };
  const alcance = vel * passos;
  zona(C, aviso + passos, "investida", (p) => { const [r, l] = naLinha(origem, C.dir, p); return r > -1 && r <= alcance + 1.4 && l <= 1.6; });
  for (let t = 1; t < aviso; t += 4) em(C, t, () => risco(C, C.e.location, C.dir, 1, alcance, TREVA));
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
      enfeite(C.e, "fendas:smoke", up(antes, 0.3), { color: TREVA, count: 3, radius: 0.6, size: 0.5, speed: 0.3 });
      fere(C, (p) => distXZ(p, q) <= 1.6, DANO.investida, "investida", ja);
    });
  em(C, aviso + passos, () => mostra(C, EST.idle));
}

export const GOLPES: Record<string, Golpe> = {
  // ---------------- fase 1: luz, no ritmo de quem ensina ----------------
  reguada: { trava: 14, dura: 40, aviso: 22, longe: ALCANCE.reguada, peso: 6, faz: (C, alvo) => void arco(C, alvo, 22, DANO.reguada, "reguada", LUZ) },
  /** o trono empina e bate: círculo em volta da base */
  batida: {
    trava: 16,
    dura: 52,
    aviso: 28,
    longe: PONTAS.base[0] + ALCANCE.batida,
    peso: 5,
    recarga: 70,
    faz: (C, alvo) => {
      mira(C, alvo, 16);
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.anvil.use", C.e.location, 1, 0.4);
      const dentro = (p: Vector3) => distXZ(p, ponta(C, "base")) <= ALCANCE.batida;
      zona(C, 28, "batida", dentro);
      for (let t = 1; t < 28; t += 4) em(C, t, () => marca(C, ponta(C, "base"), ALCANCE.batida, COR_FASE[C.e.getProperty("fendas:fase") as number] ?? LUZ, 10));
      em(C, 28 - IMPACTO.golpe2, () => toca(C, EST.golpe2));
      em(C, 28, () => {
        const q = ponta(C, "beira");
        sound(C.e.dimension, "random.explode", q, 0.7, 0.8);
        enfeite(C.e, "fendas:smoke", ponta(C, "golpe2"), { color: [0.5, 0.45, 0.4, 0.8], count: 6, radius: 0.4, size: 0.5, speed: 0.8 });
        enfeite(C.e, "fendas:smoke", q, { color: [0.5, 0.45, 0.4, 0.8], count: 16, radius: 2, size: 0.7, speed: 1.2 });
        fere(C, dentro, DANO.batida, "batida");
      });
    },
  },
  /** três esferas, sempre no mesmo compasso: cada uma vai aonde você estava */
  licao: {
    dura: 82,
    aviso: 24,
    longe: 30,
    peso: 6,
    recarga: 110,
    faz: (C, alvo) => {
      mostra(C, EST.idle);
      for (let k = 0; k < 3; k++) {
        const sai = 22 + k * 16;
        em(C, sai - 14, () => {
          if (living(alvo)) vira(C, alvo.location);
          sound(C.e.dimension, "note.pling", C.e.location, 2, 0.8 + k * 0.2);
          const o = { ...C.e.location },
            d = { ...C.dir };
          const naTrilha = (p: Vector3) => { const [r, l] = naLinha(o, d, p); return r > 0.5 && r <= 22 && l <= 0.8; };
          zona(C, 14, "licao", naTrilha);
          for (let t = 1; t < 14; t += 3) em(C, t, () => { enfeite(C.e, "fendas:converge", ponta(C, "solta"), { color: LUZ, count: 5, radius: 0.8 }); risco(C, o, d, 2, 16, LUZ, 2.4); });
          em(C, 14 - IMPACTO.solta, () => toca(C, EST.solta));
          em(C, 14, () => {
            sound(C.e.dimension, "item.trident.throw", ponta(C, "solta"), 1, 1.5);
            const ja = new Set<string>();
            // a esfera anda 1 bloco por passo, baixando da mão até a altura do peito
            for (let i = 1; i <= 22; i++)
              em(C, i, () => {
                const q = add(o, mul(d, i));
                if (Math.abs(q.x - C.centro.x) > MEIO.x || Math.abs(q.z - C.centro.z) > MEIO.z) return;
                aviso(C.e, "fendas:burst", up(q, Math.max(1, PONTAS.solta[1] - i * 0.2)), { color: LUZ, count: 3, speed: 0.6, size: 0.22 });
                fere(C, (p) => { const [r, l] = naLinha(o, d, p); return Math.abs(r - i) <= 0.8 && l <= 0.8; }, DANO.licao, "licao", ja);
              }, true);
          });
        });
      }
    },
  },
  /** colunas de luz onde cada um está */
  colunas: {
    dura: 50,
    aviso: 30,
    longe: 30,
    peso: 5,
    recarga: 90,
    faz: (C) => {
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.beacon.power_select", C.e.location, 2, 1.2);
      const lugares = C.gente.map((p) => solo(C, clareia(C, p.location, 0.6)));
      const dentro = (p: Vector3) => lugares.some((q) => distXZ(p, q) <= 1.8);
      zona(C, 30, "colunas", dentro);
      for (let t = 1; t < 30; t += 4) em(C, t, () => lugares.forEach((q) => marca(C, q, 1.8, LUZ, Math.max(4, Math.min(8, Math.floor(30 / lugares.length))))));
      em(C, 30 - IMPACTO.area, () => toca(C, EST.area));
      em(C, 30, () => {
        maos(C, LUZ);
        for (const q of lugares) {
          sound(C.e.dimension, "beacon.activate", q, 0.8, 1.6);
          for (const h of [0.3, 1.5, 3, 4.5]) enfeite(C.e, "fendas:burst", up(q, h), { color: LUZ, count: 5, speed: 2, size: 0.18 });
        }
        fere(C, dentro, DANO.colunas, "colunas");
      });
    },
  },
  /** a pauta: faixas de luz no chão; depois as do meio. Quem foi para o vão volta */
  pauta: {
    dura: 76,
    aviso: 30,
    longe: 30,
    peso: 4,
    recarga: 180,
    faz: (C, alvo) => {
      mostra(C, EST.canaliza);
      sound(C.e.dimension, "block.amethyst_block.chime", C.e.location, 3, 0.7);
      const z0 = alvo.location.z;
      for (const [k, desloca, comeca, cai] of [[0, 0, 0, 30], [1, PAUTA.passo / 2, 32, 58]] as const) {
        const z = z0 + desloca;
        em(C, comeca, () => {
          zona(C, cai - Math.max(1, comeca), "pauta", (p) => naPauta(p, z));
          for (let t = 1; t < cai - comeca; t += 3) em(C, t, () => desenhaPauta(C, z, k ? ARCANO : LUZ, t));
        });
        em(C, cai, () => {
          sound(C.e.dimension, "note.bell", C.e.location, 3, 0.8 + k * 0.4);
          desenhaPauta(C, z, [1, 1, 0.9, 1], 1, enfeite, 8);
          fere(C, (p) => naPauta(p, z), DANO.pauta, "pauta");
        });
      }
    },
  },

  // ---------------- fase 2: tempo e gelo ----------------
  /** a reguada que bate de novo, atrasada, no mesmo lugar */
  eco: {
    trava: 14,
    dura: 68,
    aviso: 22,
    longe: ALCANCE.reguada,
    peso: 6,
    recarga: 60,
    faz: (C, alvo) => {
      const dentro = arco(C, alvo, 22, DANO.eco, "eco", GELO);
      em(C, 23, () => {
        zona(C, 29, "eco_volta", dentro);
        for (let t = 1; t < 28; t += 4) em(C, t, () => { for (let a = ARCO.de; a >= ARCO.ate; a -= 32) risco(C, C.e.location, gira(C.dir, a), 1.2, ALCANCE.reguada, GELO); });
        // o tique do relógio: três batidas, na terceira o gelo estoura
        for (const t of [5, 15, 25]) em(C, t, () => sound(C.e.dimension, "note.hat", C.e.location, 3, 0.7 + t / 40));
      });
      em(C, 52, () => {
        sound(C.e.dimension, "random.glass", C.e.location, 2, 0.6);
        for (let a = ARCO.de; a >= ARCO.ate; a -= 32) for (const r of [1.3, ALCANCE.reguada - 0.4]) enfeite(C.e, "fendas:shards", up(add(C.e.location, mul(gira(C.dir, a), r)), 0.5), { color: GELO, count: 4, speed: 1.5, size: 0.17 });
        fere(C, dentro, DANO.ecoVolta, "eco_volta");
      });
    },
  },
  /** uma lâmina de gelo que vai até a parede e volta pelo mesmo caminho */
  vaievem: {
    trava: 16,
    dura: 80,
    aviso: 24,
    longe: 30,
    peso: 6,
    recarga: 90,
    faz: (C, alvo) => {
      mira(C, alvo, 14);
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.bell.hit", C.e.location, 3, 1.4);
      let o = { ...C.e.location },
        d = { ...C.dir },
        len = 18;
      em(C, 16, () => {
        o = { ...C.e.location };
        d = { ...C.dir };
        len = 1;
        while (len < 18 && Math.abs(o.x + d.x * (len + 1) - C.centro.x) <= MEIO.x && Math.abs(o.z + d.z * (len + 1) - C.centro.z) <= MEIO.z) len++;
      });
      zona(C, 24, "vaievem", (p) => { const [r, l] = naLinha(C.e.location, C.dir, p); return r > 0.5 && r <= 19 && l <= 1.1; });
      for (let t = 1; t < 24; t += 3) em(C, t, () => risco(C, C.e.location, C.dir, 1, 18, GELO, 2));
      em(C, 24 - IMPACTO.solta, () => toca(C, EST.solta));
      const idas = new Set<string>(),
        voltas = new Set<string>();
      const V = 0.75;
      for (let k = 0; k <= 48; k++)
        em(C, 24 + k, () => {
          const s = k * V;
          if (s > len * 2) return;
          const volta = s > len;
          const r = volta ? len * 2 - s : s;
          const q = add(o, mul(d, r));
          if (k % 2 === 0) aviso(C.e, "fendas:shards", up(solo(C, q), 1), { color: volta ? ARCANO : GELO, count: 5, radius: 0.3, size: 0.22, speed: 0.4 });
          if (volta && s - V <= len) sound(C.e.dimension, "random.anvil_land", q, 0.6, 1.8);
          fere(C, (p) => { const [ao, l] = naLinha(o, d, p); return Math.abs(ao - r) <= 0.9 && l <= 1.1; }, DANO.vaievem, volta ? "vaievem_volta" : "vaievem", volta ? voltas : idas);
        });
    },
  },
  /** cinco estilhaços que ficam parados no ar e só partem na batida atrasada; o vão entre eles salva */
  suspensas: {
    trava: 20,
    dura: 56,
    aviso: 36,
    longe: 13,
    peso: 5,
    recarga: 80,
    faz: (C, alvo) => {
      mira(C, alvo, 20);
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.amethyst_block.place", C.e.location, 2, 0.5);
      const LEQUE = [-50, -25, 0, 25, 50];
      const noLeque = (p: Vector3) => LEQUE.some((a) => { const [r, l] = naLinha(C.e.location, gira(C.dir, a), p); return r > 0.6 && r <= 12 && l <= 0.55; });
      zona(C, 36, "suspensas", noLeque);
      for (let t = 2; t < 36; t += 5)
        em(C, t, () => {
          for (const a of LEQUE) {
            aviso(C.e, "fendas:shards", up(add(C.e.location, mul(gira(C.dir, a), 1.6)), 2.4), { color: GELO, count: 2, speed: 0.1, size: 0.3 });
            risco(C, C.e.location, gira(C.dir, a), 2, 12, GELO, 2.6);
          }
        });
      em(C, 36 - IMPACTO.solta, () => toca(C, EST.solta));
      em(C, 36, () => {
        sound(C.e.dimension, "random.glass", ponta(C, "solta"), 1.5, 1.4);
        for (const a of LEQUE) for (let r = 2; r <= 12; r += 3.3) enfeite(C.e, "fendas:shards", up(solo(C, add(C.e.location, mul(gira(C.dir, a), r))), 0.8), { color: GELO, count: 3, speed: 2, size: 0.14 });
        for (const p of C.gente) if (nivel(C, p.location) && noLeque(p.location) && acerta(C, p, DANO.suspensas, "suspensas")) p.addEffect("slowness", 40, { amplifier: 1, showParticles: false });
      });
    },
  },
  /** o relógio no chão: o ponteiro dá uma volta, com um vão para passar */
  ponteiro: {
    dura: 190,
    aviso: 40,
    longe: 40,
    peso: 7,
    recarga: 520,
    faz: (C, alvo) => {
      mostra(C, EST.canaliza);
      sound(C.e.dimension, "block.bell.hit", C.centro, 4, 0.5);
      const raioAlvo = distXZ(alvo.location, C.centro);
      // o vão nunca fica onde a pessoa já está: tem de se mexer, e há tempo para chegar
      const vao = Math.min(10, Math.max(2.5, raioAlvo + (raioAlvo > 6 ? -3.5 : 3.5)));
      const sentido = 1,
        passo = (Math.PI * 2) / RELOGIO.volta;
      const a0 = angulo(C, alvo.location) - sentido * Math.PI * 0.6;
      ponteiro.vao = vao;
      ponteiro.a = a0;
      const desenha = (a: number, cor: RGBA) => {
        const d = { x: Math.cos(a), y: 0, z: Math.sin(a) };
        for (let r = 1; r <= RELOGIO.raio; r += 1.3) {
          const q = add(C.centro, mul(d, r));
          if (Math.abs(r - vao) <= RELOGIO.vao || Math.abs(q.x - C.centro.x) > MEIO.x || Math.abs(q.z - C.centro.z) > MEIO.z) continue;
          aviso(C.e, "fendas:mote", { x: q.x, y: C.chao + 0.25, z: q.z }, { color: cor, count: 1, size: 0.3, life: 0.25, speed: 0.05 });
        }
        for (const r of [vao - RELOGIO.vao, vao + RELOGIO.vao]) aviso(C.e, "fendas:burst", { ...add(C.centro, mul(d, r)), y: C.chao + 0.4 }, { color: LUZ, count: 2, speed: 0.3, size: 0.2 });
      };
      anota("aviso:ponteiro");
      C.zonas.push({ ate: now() + 40 + RELOGIO.volta, oque: "ponteiro", dentro: (p) => Math.abs(distXZ(p, C.centro) - vao) > RELOGIO.vao });
      for (let t = 1; t < 40; t += 3) em(C, t, () => desenha(a0, GELO));
      for (const t of [10, 20, 30]) em(C, t, () => sound(C.e.dimension, "note.hat", C.centro, 4, 0.8));
      const ja = new Set<string>();
      let antes = a0;
      for (let k = 1; k <= RELOGIO.volta; k++)
        em(C, 40 + k, () => {
          const a = a0 + sentido * passo * k;
          ponteiro.a = a;
          if (k % 2 === 0) desenha(a, GELO);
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
  chicote: { trava: 8, dura: 28, aviso: 16, longe: ALCANCE.reguada, peso: 6, faz: (C, alvo) => void arco(C, alvo, 16, DANO.chicote, "chicote", TREVA) },
  /** a mão de raízes: marca sob alguém, sobe e segura as pernas */
  garra: {
    dura: 36,
    aviso: 24,
    longe: 30,
    peso: 5,
    recarga: 50,
    faz: (C, alvo) => {
      vira(C, alvo.location);
      toca(C, EST.mergulha);
      sound(C.e.dimension, "dig.rooted_dirt", C.e.location, 3, 0.5);
      const q = solo(C, clareia(C, alvo.location, 0.6));
      const dentro = (p: Vector3) => distXZ(p, q) <= 1.6;
      zona(C, 24, "garra", dentro);
      for (let t = 1; t < 24; t += 3) em(C, t, () => marca(C, q, 1.6, TREVA, 7));
      em(C, 24, () => {
        sound(C.e.dimension, "mob.ravager.bite", q, 1.5, 0.6);
        for (const h of [0.2, 0.8, 1.4]) enfeite(C.e, "fendas:smoke", up(q, h), { color: TREVA, count: 6, radius: 0.8, size: 0.5, speed: 0.4 });
        for (const p of C.gente) if (nivel(C, p.location) && dentro(p.location) && acerta(C, p, DANO.garra, "garra")) p.addEffect("slowness", 30, { amplifier: 3, showParticles: false });
      });
    },
  },
  /** raízes que brotam uma atrás da outra, em linha */
  espinheiro: {
    trava: 14,
    dura: 56,
    aviso: 24,
    longe: 15,
    peso: 5,
    recarga: 70,
    faz: (C, alvo) => {
      mira(C, alvo, 14);
      toca(C, EST.mergulha);
      sound(C.e.dimension, "dig.rooted_dirt", C.e.location, 3, 0.7);
      zona(C, 24, "espinheiro", (p) => { const [r, l] = naLinha(C.e.location, C.dir, p); return r > 0.6 && r <= 16 && l <= 1.4; });
      for (let t = 1; t < 24; t += 4) em(C, t, () => { for (const a of [-5, 5]) risco(C, C.e.location, gira(C.dir, a), 1.5, 15, TREVA, 1.8); });
      const ja = new Set<string>();
      for (let k = 0; k < 7; k++)
        em(C, 24 + k * 3, () => {
          const q = solo(C, add(C.e.location, mul(C.dir, 1.6 + k * 2.2)));
          if (Math.abs(q.x - C.centro.x) > MEIO.x || Math.abs(q.z - C.centro.z) > MEIO.z) return;
          sound(C.e.dimension, "dig.wood", q, 1, 0.5);
          for (const h of [0.3, 1.1]) enfeite(C.e, "fendas:smoke", up(q, h), { color: TREVA, count: 5, radius: 0.6, size: 0.5, speed: 0.6 });
          fere(C, (p) => distXZ(p, q) <= 1.4, DANO.espinheiro, "espinheiro", ja);
        });
    },
  },
  investida: { trava: 13, dura: 50, aviso: 20, longe: 18, peso: 5, recarga: 80, faz: (C, alvo) => corrida(C, alvo, 20, 0.8, 16) },
  /** as raízes abrem em volta do trono inteiro */
  coroa: {
    dura: 44,
    aviso: 28,
    longe: ALCANCE.coroa,
    peso: 4,
    recarga: 120,
    faz: (C) => {
      mostra(C, EST.idle);
      sound(C.e.dimension, "mob.warden.sonic_charge", C.e.location, 1.5, 1.2);
      const dentro = (p: Vector3) => distXZ(p, C.e.location) <= ALCANCE.coroa;
      zona(C, 28, "coroa", dentro);
      for (let t = 1; t < 28; t += 4) em(C, t, () => marca(C, C.e.location, ALCANCE.coroa, TREVA, 14));
      em(C, 28 - IMPACTO.area, () => toca(C, EST.area));
      em(C, 28, () => {
        maos(C, TREVA);
        sound(C.e.dimension, "random.explode", C.e.location, 1, 0.5);
        for (let a = 0; a < 360; a += 30) enfeite(C.e, "fendas:smoke", up(add(C.e.location, mul(gira({ x: 1, y: 0, z: 0 }, a), ALCANCE.coroa - 1.2)), 0.5), { color: TREVA, count: 5, radius: 0.6, size: 0.7, speed: 0.8 });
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
      for (let t = 1; t < 24; t += 2)
        em(C, t, () => {
          if (t <= 13 && living(alvo)) (para = up(alvo.location, 0.9)), vira(C, alvo.location);
          const de = ponta(C, "solta");
          for (let f = 0.15; f < 1; f += 0.2) aviso(C.e, "fendas:mote", add(de, mul(sub(para, de), f)), { color: COR_FASE[C.e.getProperty("fendas:fase") as number] ?? LUZ, count: 1, size: 0.1, life: 0.12, speed: 0.2 });
        });
      em(C, 24 - IMPACTO.solta, () => toca(C, EST.solta));
      em(C, 24, () => {
        sound(C.e.dimension, "item.trident.thunder", para, 0.6, 1.6);
        enfeite(C.e, "fendas:burst", para, { color: LUZ, count: 16, speed: 5, size: 0.14 });
        for (const p of C.gente) if (perto(p.location)) acerta(C, p, DANO.lanterna, "lanterna");
      });
    },
  },
};

/** repertório por fase */
export const REPERTORIO: Record<number, string[]> = {
  1: ["reguada", "batida", "licao", "colunas", "pauta"],
  2: ["eco", "batida", "vaievem", "suspensas", "ponteiro"],
  3: ["chicote", "garra", "espinheiro", "investida", "coroa"],
};
