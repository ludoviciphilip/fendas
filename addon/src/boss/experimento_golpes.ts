/**
 * Golpes do Experimento (a luta está em boss/experimento.ts). Cada golpe é uma linha do tempo na fila da luta: morre se ele
 * perder a postura, trocar de elemento ou cair. Rastros e gelo no chão são só memória e partículas: nunca sobra bloco nem
 * entidade. Tempos em passos do jogo (20 = 1 s); os impactos dos clipes são os do contrato do modelo.
 */
import { Entity, Player, Vector3 } from "@minecraft/server";
import { chao } from "../classes/golpe_util";
import { getRT } from "../combat/state";
import { RGBA, add, dealDamage, distXZ, living, mul, now, sound, sub, up } from "../core/util";
import { defendeu, golpe } from "../combat/guarda_dados";
import { Vfx } from "../core/vfx";
import { Arte, Desenhos } from "./chefe_vfx";
import { LABORATORIO } from "../world/laboratorio_dados";
import { ALCANCE, IMPACTO, PONTAS, QUEDA_DO_JATO, SAI_DO_CHAO, pontaEm, type Clipe } from "./experimento_pontas";
import { guinada, poe, rumo } from "./irmas_golpes";

/** valores de fendas:estado (contrato do modelo) */
export const EST = { idle: 0, anda: 1, desperta: 2, golpe1: 3, golpe2: 4, jorra: 5, solta: 6, area: 7, salto: 8, bebe: 9, cansado: 10, luta: 11, corre: 12, para: 13 } as const;
/** fendas:elemento */
export const EL = { vazio: 0, fogo: 1, gelo: 2, raio: 3, misto: 4 } as const;
export const NOME_EL = ["vazio", "fogo", "gelo", "raio", "misto"] as const;
export { ALCANCE, IMPACTO };

/**
 * Dano de tabela. O que o jogador perde NÃO é proporcional a ele: elite (x1,35), Difícil (x1,5) e Vigor entram antes da
 * armadura do jogo, que protege menos quanto maior o golpe. Medido no servidor com ferro completo (guerreiro):
 * 8 vira 8,7; 9 vira 10,3; 10 vira 11,9; 11 vira 13,7; 12 vira 15,5; 14 vira 19,5. Alvos do simexpgolpes: salto até 12,5,
 * avanço e espinhos até 11,5, pisada e investida até 10,5, o resto até 13.
 */
export const DANO = { pisada: 8.7, mangueira: 10, jato: 8, avanco: 9.2, salto: 9.8, lascas: 9, espinhos: 9.2, cadeia: 10, marcas: 7, investida: 8.7, gota: 2 };

export const COR: Record<number, RGBA> = {
  0: [0.6, 0.62, 0.66, 0.8],
  1: [1, 0.45, 0.12, 1],
  2: [0.6, 0.9, 1, 1],
  3: [1, 0.92, 0.3, 1],
  4: [0.85, 0.6, 1, 1],
};

/** rastro de fogo ou gelo que fica: um efeito só, com vários pontos */
export interface Rastro {
  tipo: "fogo" | "gelo";
  pontos: Vector3[];
  raio: number;
  nasce: number;
  ate: number;
  /** as manchas no chão: saem quando o rastro sai */
  desenho?: Entity[];
}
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
  rastros: Rastro[];
  zonas: Zona[];
  batido: Map<string, number>;
  gente: Player[];
  /** brecha depois de golpe grande: sofre 25% a mais */
  abertaAte: number;
  arte: Desenhos;
  /** os desenhos do golpe em curso: saem se ele for cortado */
  avisos: Entity[];
}
/** desenhos vivos na luta, avisos e chão aceso incluídos; o enfeite para 14 antes */
export const MAX_EFEITOS = 44;

/** o que aconteceu, para o teste: [o que, tick, valor] */
export const registro: [string, number, number?][] = [];
export const anota = (s: string, v?: number) => {
  if (registro.length < 4000) registro.push([s, now(), v]);
};

// ------------------------------------------------------------------ linha do tempo e corpo
/** `solto` = não morre quando o golpe é cortado (o que já saiu do corpo) */
export function em(C: Corpo, t: number, f: () => void, solto = false) {
  C.fila.push({ t: now() + Math.max(1, t), vez: solto ? -1 : C.vez, f });
}
export function mostra(C: Corpo, estado: number) {
  if (!C.e.isValid || C.estado === estado) return;
  C.estado = estado;
  anota("estado", estado);
  C.e.setProperty("fendas:estado", estado);
}
/** para, ofegante: é a brecha */
function cansa(C: Corpo, ticks: number) {
  mostra(C, EST.cansado);
  C.abertaAte = now() + ticks;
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
export const ponta = (C: Corpo, clipe: Clipe): Vector3 => pontaEm(C.e.location, C.dir, clipe);
export const solo = (C: Corpo, p: Vector3): Vector3 => chao(C.e.dimension, { x: p.x, y: C.chao, z: p.z }, 3);
export function clareia(C: Corpo, p: Vector3, folga = 1.6): Vector3 {
  const m = LABORATORIO.meio + 0.5 - folga;
  let x = Math.min(C.centro.x + m, Math.max(C.centro.x - m, p.x)),
    z = Math.min(C.centro.z + m, Math.max(C.centro.z - m, p.z));
  // nunca em cima de uma cobertura: vai para a beira dela
  for (const c of LABORATORIO.coberturas) {
    const dx = x - (C.centro.x + c.dx),
      dz = z - (C.centro.z + c.dz),
      d = Math.hypot(dx, dz),
      r = c.raio + 0.6;
    if (d >= r) continue;
    x = C.centro.x + c.dx + (d ? (dx / d) * r : r);
    z = C.centro.z + c.dz + (d ? (dz / d) * r : 0);
  }
  return solo(C, { x, y: C.chao, z });
}

// ------------------------------------------------------------------ desenhos (efeitos ex_, na cor de cada elemento)
export type Tom = "fogo" | "gelo" | "raio" | "misto";
export const tomDe = (C: Corpo): Tom => (["fogo", "fogo", "gelo", "raio", "misto"] as const)[C.e.getProperty("fendas:elemento") as number] ?? "misto";
/** golpe que fere com magia -> a cor do impacto; os físicos (pisada, mangueiras) não entram */
const TOM_DE: Record<string, Tom> = { jato: "fogo", avanco: "fogo", lascas: "gelo", espinhos: "gelo", cadeia: "raio", elo: "raio", marcas: "raio", investida: "raio" };
export function desenho(C: Corpo, qual: string, pos: Vector3, o: Arte = {}): Entity | undefined {
  return C.arte.poe(C.e.dimension, qual as Vfx, pos, { dir: C.dir, ...o });
}
const clarao = (C: Corpo, tom: Tom, pos: Vector3, tam = 1) => desenho(C, `ex_${tom}_clarao`, pos, { tam });
export const impacto = (C: Corpo, tom: Tom, pos: Vector3, tam = 1) => desenho(C, `ex_${tom}_impacto`, pos, { tam });
const marcado = (C: Corpo, e: Entity | undefined) => (e && C.avisos.push(e), e);
export function limpaAvisos(C: Corpo) {
  for (const e of C.avisos) C.arte.apaga(e);
  C.avisos = [];
}
const apagaRastro = (C: Corpo, R: Rastro) => R.desenho?.forEach((e) => C.arte.apaga(e));
export function semRastros(C: Corpo) {
  for (const R of C.rastros) apagaRastro(C, R);
  C.rastros = [];
}
const noPisoDe = (C: Corpo, p: Vector3): Vector3 => ({ x: p.x, y: C.chao, z: p.z });
const aro = (C: Corpo, tom: Tom, pos: Vector3, raio: number, ticks: number) => marcado(C, C.arte.aro(C.e.dimension, `ex_${tom}`, pos, raio, ticks));
const faixa = (C: Corpo, tom: Tom, o: Vector3, d: Vector3, de: number, ate: number, meia: number, ticks: number) => marcado(C, C.arte.faixa(C.e.dimension, `ex_${tom}`, noPisoDe(C, o), d, de, ate, meia, ticks));

// ------------------------------------------------------------------ dano
const esquivando = (p: Player) => now() < getRT(p).dodgeUntil;
const nivel = (C: Corpo, p: Vector3) => Math.abs(p.y - C.chao) < 2.2;
/** golpe dele: esquiva evita, e dois golpes na mesma pessoa nunca caem a menos de meio segundo */
export function acerta(C: Corpo, p: Player, dano: number, oque: string): boolean {
  if (!living(p) || esquivando(p)) return false;
  if (now() < (C.batido.get(p.id) ?? 0)) return false;
  if (!golpe("experimento:" + oque, () => dealDamage(p, dano, C.e.isValid ? C.e : undefined, "entityAttack"))) return false;
  C.batido.set(p.id, now() + 10);
  anota("acerto:" + oque, dano);
  poe(C.e, "fendas:burst", up(p.location, 1), { color: [0.8, 0.8, 0.8, 1], count: 6, speed: 3, size: 0.09 });
  const tom = oque === "salto" ? tomDe(C) : TOM_DE[oque];
  if (tom) impacto(C, tom, up(p.location, 1), 0.8);
  return true;
}
/** atrás de uma cobertura baixa, o que vem reto não chega */
export function coberto(C: Corpo, de: Vector3, para: Vector3): boolean {
  const dx = para.x - de.x,
    dz = para.z - de.z,
    l2 = dx * dx + dz * dz || 1;
  return LABORATORIO.coberturas.some((c) => {
    const cx = C.centro.x + c.dx - de.x,
      cz = C.centro.z + c.dz - de.z;
    const f = (cx * dx + cz * dz) / l2;
    return f > 0.15 && f < 0.92 && Math.hypot(cx - dx * f, cz - dz * f) <= c.raio;
  });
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
function zona(C: Corpo, ticks: number, oque: string, dentro: Zona["dentro"]) {
  C.zonas.push({ ate: now() + ticks, oque, dentro });
  anota("aviso:" + oque);
}
/** poeira na borda, no chão de verdade */
function marca(C: Corpo, pos: Vector3, raio: number, cor: RGBA, n = 8) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + now() * 0.05;
    poe(C.e, "fendas:mote", up(solo(C, { x: pos.x + Math.cos(a) * raio, y: pos.y, z: pos.z + Math.sin(a) * raio }), 0.15), { color: cor, count: 1, size: 0.14, life: 0.4, speed: 0.1 });
  }
}
function risco(C: Corpo, o: Vector3, d: Vector3, de: number, ate: number, cor: RGBA, passo = 1.4) {
  for (let r = de; r <= ate; r += passo) poe(C.e, "fendas:mote", up(solo(C, add(o, mul(d, r))), 0.15), { color: cor, count: 1, size: 0.13, life: 0.4, speed: 0.1 });
}
/** sozinho, só um efeito no chão por vez; em grupo, três */
export function deixa(C: Corpo, R: Rastro) {
  const teto = C.gente.length <= 1 ? 1 : 3;
  C.rastros.push(R);
  while (C.rastros.length > teto) apagaRastro(C, C.rastros.shift()!);
  // a mancha no chão tem o raio que fere
  if (C.rastros.includes(R)) R.desenho = R.pontos.map((q) => desenho(C, `ex_chao_${R.tipo}`, up(q, 0.04), { tam: R.raio, ticks: R.ate - now(), aviso: true })!).filter((e) => !!e);
  anota("efeito:" + R.tipo, C.rastros.length);
}
const dura = (C: Corpo) => (C.gente.length <= 1 ? 80 : 130);

export function passaRastros(C: Corpo) {
  const t = now();
  C.zonas = C.zonas.filter((z) => z.ate > t);
  if (C.gente.length <= 1 && C.rastros.length > 1) for (const R of C.rastros.splice(0, C.rastros.length - 1)) apagaRastro(C, R);
  for (const R of C.rastros) if (R.ate <= t) apagaRastro(C, R);
  C.rastros = C.rastros.filter((R) => R.ate > t);
  for (const R of C.rastros) {
    if (t % 16 === 0 && R.tipo === "fogo") for (const q of R.pontos) desenho(C, "ex_labareda", q, { tam: R.raio * 0.7 });
    if (t % 6 === 0)
      for (const q of R.pontos) {
        if (R.tipo === "fogo") poe(C.e, "fendas:embers", up(q, 0.2), { color: COR[1], count: 3, radius: R.raio * 0.7, size: 0.14 });
        else poe(C.e, "fendas:shards", up(q, 0.25), { color: COR[2], count: 2, speed: 0.3, size: 0.13 });
      }
    if (t < R.nasce) continue;
    for (const p of C.gente) {
      if (!nivel(C, p.location) || !R.pontos.some((q) => distXZ(p.location, q) <= R.raio)) continue;
      if (R.tipo === "gelo") {
        if (t % 5 === 0) p.addEffect("slowness", 12, { amplifier: 1, showParticles: false });
      } else if (t % 20 === 0 && living(p) && dealDamage(p, DANO.gota, undefined, "magic")) anota("gota:fogo", DANO.gota);
    }
  }
}

// ------------------------------------------------------------------ golpes
export interface Golpe {
  /** quanto ele fica ocupado */
  dura: number;
  /** passos do começo até o primeiro dano: sempre há este aviso */
  aviso: number;
  longe: number;
  peso: number;
  recarga?: number;
  faz: (C: Corpo, alvo: Player) => void;
}

/** mira no alvo até `trava` e para */
function mira(C: Corpo, alvo: Player, trava: number) {
  vira(C, alvo.location);
  for (let t = 1; t <= trava; t++) em(C, t, () => living(alvo) && vira(C, alvo.location));
}

/** corrida reta: para na parede ou quando `bate` responder; um acerto por pessoa */
function corrida(C: Corpo, alvo: Player, aviso: number, vel: number, passos: number, dano: number, oque: string, cor: RGBA, rastro: boolean) {
  mira(C, alvo, aviso - 6);
  mostra(C, EST.idle);
  sound(C.e.dimension, "mob.ravager.roar", C.e.location, 1.2, 1.3);
  const origem = { ...C.e.location };
  let d = { ...C.dir };
  const alcance = vel * passos;
  C.zonas.push({ ate: now() + aviso + passos, oque, dentro: (p) => { const [r, l] = naLinha(origem, C.dir, p); return r > -1 && r <= alcance + 1.4 && l <= 1.4; } });
  anota("aviso:" + oque);
  const tom = TOM_DE[oque];
  clarao(C, tom, up(origem, 2), 2);
  /** até onde a corrida vai antes da parede */
  const fim = () => {
    let r = 0;
    while (r < alcance - 0.01 && distXZ(clareia(C, add(origem, mul(C.dir, r + vel))), add(origem, mul(C.dir, r + vel))) < 0.5) r += vel;
    return r + 1.5;
  };
  // a faixa acompanha a mira até ela travar; meia largura 1,5, a do acerto
  const trilho = faixa(C, tom, origem, C.dir, -1, fim(), 1.5, aviso + passos);
  for (let t = 1; t <= aviso - 2; t++) em(C, t, () => C.arte.moveFaixa(trilho, noPisoDe(C, origem), C.dir, -1, fim(), 1.5));
  em(C, aviso - 1, () => C.arte.moveFaixa(trilho, noPisoDe(C, origem), d, -1, fim(), 1.5));
  for (let t = 1; t < aviso; t += 4) em(C, t, () => { risco(C, C.e.location, C.dir, 1, alcance, cor, 1.6); poe(C.e, "fendas:smoke", up(C.e.location, 0.2), { color: [cor[0], cor[1], cor[2], 0.5], count: 3, radius: 0.8, size: 0.5, speed: 0.6 }); });
  em(C, aviso - 4, () => mostra(C, EST.corre));
  const ja = new Set<string>();
  const marcas: Vector3[] = [];
  let parou = false;
  em(C, aviso - 2, () => (d = { ...C.dir }));
  for (let k = 0; k < passos; k++)
    em(C, aviso + k, () => {
      if (parou) return;
      const antes = C.e.location;
      const q = clareia(C, add(antes, mul(d, vel)));
      if (distXZ(q, antes) < vel * 0.4) return void (parou = true);
      C.e.teleport(q);
      if (k % 2 === 0) desenho(C, `ex_${tom}_rastro`, up(antes, 1.2), { tam: 2.6 });
      if (k % 4 === 1) desenho(C, tom === "fogo" ? "ex_labareda" : `ex_${tom}_clarao`, up(antes, 0.2), { tam: 1.6 });
      if (rastro && k % 4 === 0) marcas.push(solo(C, antes));
      for (const p of C.gente) if (!ja.has(p.id) && nivel(C, p.location) && distXZ(p.location, q) <= 1.5 && acerta(C, p, dano, oque)) ja.add(p.id);
    });
  em(C, aviso + passos, () => {
    if (rastro && marcas.length) deixa(C, { tipo: "fogo", pontos: marcas, raio: 1.1, nasce: now() + 10, ate: now() + dura(C) });
    cansa(C, 24);
  });
}

export const GOLPES: Record<string, Golpe> = {
  pisada: {
    dura: 36,
    aviso: 20,
    longe: 2.2,
    peso: 6,
    faz: (C, alvo) => {
      mira(C, alvo, 12);
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.anvil.use", C.e.location, 1, 0.5);
      zona(C, 20, "pisada", (p) => distXZ(p, ponta(C, "golpe1")) <= ALCANCE.pisada);
      for (let t = 2; t < 20; t += 4) em(C, t, () => marca(C, ponta(C, "golpe1"), ALCANCE.pisada, [0.7, 0.55, 0.4, 0.9]));
      em(C, 20 - IMPACTO.golpe1, () => toca(C, EST.golpe1));
      em(C, 20, () => {
        const pe = ponta(C, "golpe1");
        sound(C.e.dimension, "random.explode", pe, 0.5, 1.2);
        poe(C.e, "fendas:smoke", pe, { color: [0.45, 0.35, 0.25, 0.8], count: 14, radius: 1.6, size: 0.6, speed: 1.2 });
        for (const p of C.gente) if (nivel(C, p.location) && distXZ(p.location, pe) <= ALCANCE.pisada) acerta(C, p, DANO.pisada, "pisada");
      });
    },
  },
  mangueira: {
    dura: 42,
    aviso: 24,
    longe: ALCANCE.mangueira - 0.1,
    peso: 5,
    faz: (C, alvo) => {
      mira(C, alvo, 16);
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.chain.step", C.e.location, 2, 0.5);
      const frente = (p: Vector3) => {
        const l = distXZ(p, C.e.location);
        if (l > ALCANCE.mangueira) return false;
        const r = rumo(C.e.location, p);
        return l < 1.3 || r.x * C.dir.x + r.z * C.dir.z >= 0;
      };
      zona(C, 24, "mangueira", frente);
      for (let t = 2; t < 24; t += 5) em(C, t, () => { for (let a = -80; a <= 80; a += 32) risco(C, C.e.location, gira(C.dir, a), ALCANCE.mangueira, ALCANCE.mangueira, [0.7, 0.5, 0.3, 0.9]); });
      em(C, 24 - IMPACTO.golpe2, () => toca(C, EST.golpe2));
      em(C, 24, () => {
        sound(C.e.dimension, "item.trident.riptide_1", C.e.location, 1, 0.6);
        const raio = distXZ(C.e.location, ponta(C, "golpe2"));
        for (let a = -80; a <= 80; a += 20) poe(C.e, "fendas:smoke", up(add(C.e.location, mul(gira(C.dir, a), raio)), PONTAS.golpe2[1]), { color: [0.55, 0.35, 0.2, 0.8], count: 3, radius: 0.3, size: 0.4, speed: 0.6 });
        for (const p of C.gente) if (nivel(C, p.location) && frente(p.location)) acerta(C, p, DANO.mangueira, "mangueira");
      });
    },
  },
  /** fogo: inclina o tanque e despeja um leque estreito à frente, que fica queimando na ponta */
  jato: {
    dura: 74,
    aviso: 24,
    longe: 8,
    peso: 5,
    recarga: 110,
    faz: (C, alvo) => {
      mira(C, alvo, 16);
      mostra(C, EST.idle);
      sound(C.e.dimension, "mob.blaze.breathe", C.e.location, 1.5, 0.5);
      const noJato = (p: Vector3) => {
        const [r, l] = naLinha(C.e.location, C.dir, p);
        return r > 0.3 && r <= 8 && l <= 0.7 + r * 0.22 && !coberto(C, C.e.location, p);
      };
      zona(C, 24, "jato", noJato);
      // o leque no chão é a conta do golpe (meia largura 0,7 + 0,22 por bloco, até 8) e acompanha a mira
      const cone = marcado(C, desenho(C, "ex_cone_jato", up(noPisoDe(C, C.e.location), 0.06), { ticks: 53, aviso: true }));
      C.arte.segue(cone, () => ({ pos: up(noPisoDe(C, C.e.location), 0.06), dir: C.dir }));
      clarao(C, "fogo", ponta(C, "jorra"), 1.6);
      for (let t = 24; t <= 52; t += 4)
        em(C, t, () => {
          desenho(C, "ex_jato", ponta(C, "jorra"), { tam: 1.1 });
          if (t % 8 === 0) for (const r of [2.5, 4, 5.5, 7]) desenho(C, "ex_labareda", solo(C, add(C.e.location, mul(C.dir, r))), { tam: 0.6 + r * 0.13 });
        });
      for (let t = 2; t < 24; t += 4) em(C, t, () => { poe(C.e, "fendas:embers", ponta(C, "jorra"), { color: COR[1], count: 6, radius: 0.4, size: 0.16 }); for (const a of [-13, 0, 13]) risco(C, C.e.location, gira(C.dir, a), 2, 8, COR[1], 2); });
      em(C, 14, () => mostra(C, EST.jorra));
      const ja = new Set<string>();
      for (let t = 24; t <= 52; t += 2)
        em(C, t, () => {
          const de = ponta(C, "jorra");
          const bate = solo(C, add(C.e.location, mul(C.dir, QUEDA_DO_JATO)));
          for (let f = 0.25; f < 1; f += 0.25) poe(C.e, "fendas:embers", add(de, mul(sub(bate, de), f)), { color: COR[1], count: 3, radius: 0.15, size: 0.18 });
          poe(C.e, "fendas:burst", bate, { color: COR[1], count: 6, speed: 3, size: 0.16 });
          for (let r = 2.5; r <= 7; r += 1.5) poe(C.e, "fendas:embers", solo(C, add(C.e.location, mul(C.dir, r))), { color: COR[1], count: 5, radius: 0.3 + r * 0.15, size: 0.22 });
          for (const p of C.gente) if (!ja.has(p.id) && nivel(C, p.location) && noJato(p.location) && acerta(C, p, DANO.jato, "jato")) ja.add(p.id);
        });
      em(C, 54, () => {
        deixa(C, { tipo: "fogo", pontos: [4, 6, 7.5].map((r) => solo(C, add(C.e.location, mul(C.dir, r)))), raio: 1.2, nasce: now() + 10, ate: now() + dura(C) });
        cansa(C, 20);
      });
    },
  },
  /** fogo: corre em linha deixando o chão aceso */
  avanco: { dura: 80, aviso: 24, longe: 16, peso: 5, recarga: 130, faz: (C, alvo) => corrida(C, alvo, 24, 0.55, 22, DANO.avanco, "avanco", COR[1], true) },
  /** salto: a marca mostra onde o tanque vai cair */
  salto: {
    dura: 62,
    aviso: 30,
    longe: 18,
    peso: 4,
    recarga: 140,
    faz: (C, alvo) => {
      mira(C, alvo, 8);
      mostra(C, EST.idle);
      sound(C.e.dimension, "mob.ravager.ambient", C.e.location, 2, 0.6);
      const destino = clareia(C, alvo.location);
      const RAIO = 3.2;
      zona(C, 30, "salto", (p) => distXZ(p, destino) <= RAIO);
      const tom = tomDe(C);
      aro(C, tom, destino, RAIO, 30);
      clarao(C, tom, up(C.e.location, 1.8), 2);
      for (let t = 1; t < 30; t += 4) em(C, t, () => marca(C, destino, RAIO, C.estado === EST.salto ? [1, 0.7, 0.3, 1] : [0.8, 0.6, 0.4, 0.9], 12));
      const INICIO = 30 - IMPACTO.salto;
      let de = { ...C.e.location };
      let pouso = destino;
      em(C, INICIO, () => (toca(C, EST.salto), vira(C, destino), (de = { ...C.e.location }), (pouso = clareia(C, sub(destino, mul(C.dir, PONTAS.salto[0]))))));
      for (let t = SAI_DO_CHAO + 1; t <= IMPACTO.salto; t++)
        em(C, INICIO + t, () => {
          if (t % 3 === 0) desenho(C, `ex_${tom}_rastro`, up(C.e.location, 0.8), { tam: 2.4 });
          const f = (t - SAI_DO_CHAO) / (IMPACTO.salto - SAI_DO_CHAO);
          C.e.teleport(f >= 1 ? pouso : { x: de.x + (pouso.x - de.x) * f, y: pouso.y + Math.sin(f * Math.PI) * 3, z: de.z + (pouso.z - de.z) * f });
        });
      em(C, 30, () => {
        sound(C.e.dimension, "random.explode", destino, 1, 0.7);
        desenho(C, `ex_${tom}_onda`, up(destino, 0.1), { tam: RAIO / 4 });
        impacto(C, tom, up(destino, 0.8), 2.4);
        for (let i = 0; i < 14; i++) {
          const a = (i / 14) * Math.PI * 2;
          poe(C.e, "fendas:burst", up(solo(C, { x: destino.x + Math.cos(a) * RAIO * 0.8, y: 0, z: destino.z + Math.sin(a) * RAIO * 0.8 }), 0.4), { color: COR[C.e.getProperty("fendas:elemento") as number] ?? COR[1], count: 6, speed: 3, size: 0.15 });
        }
        for (const p of C.gente) if (nivel(C, p.location) && distXZ(p.location, destino) <= RAIO) acerta(C, p, DANO.salto, "salto");
        deixa(C, { tipo: "fogo", pontos: [destino], raio: 1.6, nasce: now() + 20, ate: now() + dura(C) });
      });
      em(C, 36, () => cansa(C, 26));
    },
  },
  /** gelo: cinco lascas em leque; o vão entre elas salva */
  lascas: {
    dura: 46,
    aviso: 28,
    longe: 13,
    peso: 6,
    recarga: 60,
    faz: (C, alvo) => {
      mira(C, alvo, 18);
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.amethyst_block.chime", C.e.location, 2, 0.5);
      const LEQUE = [-50, -25, 0, 25, 50];
      const noLeque = (p: Vector3) => !coberto(C, C.e.location, p) && LEQUE.some((a) => { const [r, l] = naLinha(C.e.location, gira(C.dir, a), p); return r > 0.6 && r <= 12 && l <= 0.55; });
      zona(C, 28, "lascas", noLeque);
      /** até onde a lasca vai antes de bater numa cobertura */
      const vao = (d: Vector3) => {
        let r = 0.6;
        while (r < 12 && !coberto(C, C.e.location, add(C.e.location, mul(d, r + 0.4)))) r += 0.4;
        return Math.min(12, r);
      };
      clarao(C, "gelo", ponta(C, "solta"), 1.4);
      const faixas = LEQUE.map((a) => faixa(C, "gelo", C.e.location, gira(C.dir, a), 0.6, vao(gira(C.dir, a)), 0.55, 29));
      for (let t = 1; t <= 19; t++) em(C, t, () => faixas.forEach((f, i) => C.arte.moveFaixa(f, noPisoDe(C, C.e.location), gira(C.dir, LEQUE[i]), 0.6, vao(gira(C.dir, LEQUE[i])), 0.55)));
      for (let t = 2; t < 28; t += 5) em(C, t, () => { poe(C.e, "fendas:converge", ponta(C, "solta"), { color: COR[2], count: 8, radius: 1 }); for (const a of LEQUE) risco(C, C.e.location, gira(C.dir, a), 2, 12, COR[2], 2.4); });
      em(C, 28 - IMPACTO.solta, () => toca(C, EST.solta));
      em(C, 28, () => {
        const de = ponta(C, "solta");
        sound(C.e.dimension, "random.glass", de, 1.5, 1.4);
        clarao(C, "gelo", de, 2.2);
        for (const a of LEQUE) {
          const d = gira(C.dir, a);
          C.arte.voa(C.e.dimension, "ex_lasca", de, up(noPisoDe(C, add(C.e.location, mul(d, vao(d)))), 0.9), 5);
        }
        poe(C.e, "fendas:burst", de, { color: COR[2], count: 10, speed: 4, size: 0.14 });
        for (const a of LEQUE) for (let r = 2; r <= 12; r += 2) poe(C.e, "fendas:shards", up(solo(C, add(C.e.location, mul(gira(C.dir, a), r))), Math.max(0.6, PONTAS.solta[1] - r * 0.12)), { color: COR[2], count: 3, speed: 2, size: 0.14 });
        for (const p of C.gente)
          if (nivel(C, p.location) && noLeque(p.location) && acerta(C, p, DANO.lascas, "lascas") && !defendeu(p)) p.addEffect("slowness", 40, { amplifier: 1, showParticles: false });
      });
    },
  },
  /** gelo: espinhos que brotam em linha e ficam, fechando o caminho */
  espinhos: {
    dura: 56,
    aviso: 28,
    longe: 14,
    peso: 5,
    recarga: 90,
    faz: (C, alvo) => {
      mira(C, alvo, 18);
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.powder_snow.step", C.e.location, 2, 0.5);
      zona(C, 28, "espinhos", (p) => { const [r, l] = naLinha(C.e.location, C.dir, p); return r > 0.6 && r <= 13 && l <= 1.1; });
      // os espinhos brotam de 1,5 a 12,7 e pegam 1,3 em volta: a faixa cobre isso
      const chao_ = faixa(C, "gelo", C.e.location, C.dir, 0.2, 14, 1.3, 43);
      for (let t = 1; t <= 19; t++) em(C, t, () => C.arte.moveFaixa(chao_, noPisoDe(C, C.e.location), C.dir, 0.2, 14, 1.3));
      clarao(C, "gelo", ponta(C, "area"), 1.4);
      for (let t = 2; t < 28; t += 5) em(C, t, () => { poe(C.e, "fendas:converge", ponta(C, "area"), { color: COR[2], count: 6, radius: 1 }); for (const a of [-5, 5]) risco(C, C.e.location, gira(C.dir, a), 1.5, 13, COR[2], 1.6); });
      em(C, 28 - IMPACTO.area, () => toca(C, EST.area));
      const pontos: Vector3[] = [];
      const ja = new Set<string>();
      for (let k = 0; k < 8; k++)
        em(C, 28 + k * 2, () => {
          const r = 1.5 + k * 1.6;
          const q = solo(C, add(C.e.location, mul(C.dir, r)));
          if (k % 2 === 0 && r > 3) pontos.push(q);
          sound(C.e.dimension, "random.glass", q, 0.5, 0.8 + k * 0.08);
          desenho(C, "ex_espinho", q, { tam: 1.3 });
          if (k % 2 === 0) clarao(C, "gelo", up(q, 1), 1.2);
          for (const h of [0.2, 0.9, 1.6]) poe(C.e, "fendas:shards", up(q, h), { color: COR[2], count: 4, speed: 1.5, size: 0.17 });
          for (const p of C.gente) if (!ja.has(p.id) && nivel(C, p.location) && distXZ(p.location, q) <= 1.3 && acerta(C, p, DANO.espinhos, "espinhos")) ja.add(p.id);
        });
      em(C, 46, () => (deixa(C, { tipo: "gelo", pontos, raio: 1.1, nasce: now(), ate: now() + dura(C) + 40 }), cansa(C, 10)));
    },
  },
  /** raio: cai onde o primeiro alvo estava quando travou, e pula para quem estiver junto */
  cadeia: {
    dura: 38,
    aviso: 26,
    longe: 30,
    peso: 6,
    recarga: 50,
    faz: (C, alvo) => {
      mostra(C, EST.idle);
      vira(C, alvo.location);
      sound(C.e.dimension, "mob.blaze.shoot", C.e.location, 1, 2);
      let para = up(alvo.location, 0.9);
      const perto = (p: Vector3) => Math.hypot(p.x - para.x, p.y + 0.9 - para.y, p.z - para.z) <= 1.7;
      C.zonas.push({ ate: now() + 26, oque: "cadeia", dentro: perto });
      anota("aviso:cadeia");
      // o aro (1,7) fica na altura dos pés de quem está na mira, e para quando ela trava
      const pes = () => ({ x: para.x, y: para.y - 0.84, z: para.z });
      const alvoNoChao = marcado(C, desenho(C, "ex_raio_aviso", pes(), { tam: 1.7, ticks: 26, aviso: true }));
      C.arte.segue(alvoNoChao, () => ({ pos: pes() }));
      clarao(C, "raio", ponta(C, "solta"), 1.2);
      for (let t = 1; t < 26; t += 2)
        em(C, t, () => {
          if (t <= 16 && living(alvo)) (para = up(alvo.location, 0.9)), vira(C, alvo.location);
          const de = ponta(C, "solta");
          for (let f = 0.15; f < 1; f += 0.2) poe(C.e, "fendas:mote", add(de, mul(sub(para, de), f)), { color: COR[3], count: 1, size: 0.09, life: 0.12, speed: 0.3 });
          if (t > 16) marca(C, para, 1.6, COR[3]);
          // o elo aparece entre quem está junto demais
          for (const a of C.gente) for (const b of C.gente) if (a.id < b.id && distXZ(a.location, b.location) <= 4) {
            poe(C.e, "fendas:mote", up(mul(add(a.location, b.location), 0.5), 1), { color: COR[3], count: 2, size: 0.1, life: 0.15, speed: 0.6 });
            // o fio no chão mostra por onde a descarga pula
            if (t % 6 === 1) marcado(C, C.arte.fio(C.e.dimension, "ex_raio_fio", up(a.location, 0.15), up(b.location, 0.15), 6, 0.8, true));
          }
        });
      em(C, 26 - IMPACTO.solta, () => toca(C, EST.solta));
      em(C, 26, () => {
        sound(C.e.dimension, "item.trident.thunder", para, 0.8, 1.6);
        clarao(C, "raio", ponta(C, "solta"), 2.2);
        C.arte.fio(C.e.dimension, "ex_raio_fio", ponta(C, "solta"), para, 8, 1.6);
        impacto(C, "raio", para, 2);
        poe(C.e, "fendas:burst", para, { color: COR[3], count: 16, speed: 5, size: 0.14 });
        const fila = C.gente.filter((p) => perto(p.location));
        const ja = new Set(fila.map((p) => p.id));
        for (const p of fila) acerta(C, p, DANO.cadeia, "cadeia");
        for (let i = 0; i < fila.length; i++)
          for (const q of C.gente)
            if (!ja.has(q.id) && distXZ(q.location, fila[i].location) <= 4) {
              ja.add(q.id);
              fila.push(q);
              C.arte.fio(C.e.dimension, "ex_raio_fio", up(fila[i].location, 1), up(q.location, 1), 8);
              acerta(C, q, DANO.cadeia, "elo");
            }
      });
    },
  },
  /** raio: três marcas em ritmo certo, cada uma onde você estava */
  marcas: {
    dura: 76,
    aviso: 28,
    longe: 30,
    peso: 4,
    recarga: 120,
    faz: (C) => {
      mostra(C, EST.idle);
      sound(C.e.dimension, "block.bell.hit", C.e.location, 3, 1.6);
      for (let t = 1; t < 28; t += 4) em(C, t, () => poe(C.e, "fendas:converge", ponta(C, "area"), { color: COR[3], count: 6, radius: 1 }));
      em(C, 28 - IMPACTO.area, () => toca(C, EST.area));
      em(C, 64, () => cansa(C, 12));
      for (let k = 0; k < 3; k++) {
        const cai = 28 + k * 16;
        em(C, cai - 23, () => {
          const lugares = C.gente.map((p) => solo(C, clareia(C, p.location, 0.6)));
          zona(C, 23, "marcas", (p) => lugares.some((q) => distXZ(p, q) <= 1.8));
          for (const q of lugares) aro(C, "raio", q, 1.8, 23);
          clarao(C, "raio", ponta(C, "area"), 1.4);
          for (const q of lugares) {
            sound(C.e.dimension, "note.pling", q, 1.5, 0.8 + k * 0.3);
            for (let t = 0; t < 22; t += 4) em(C, t + 1, () => marca(C, q, 1.8, COR[3], 6));
          }
          em(C, 23, () => {
            for (const q of lugares) {
              sound(C.e.dimension, "item.trident.thunder", q, 0.6, 1.8);
              desenho(C, "relampago", q);
              impacto(C, "raio", up(q, 0.4), 1.4);
              for (const h of [0.3, 1.5, 3, 4.5]) poe(C.e, "fendas:burst", up(q, h), { color: COR[3], count: 5, speed: 3, size: 0.13 });
            }
            for (const p of C.gente) if (nivel(C, p.location) && lugares.some((q) => distXZ(p.location, q) <= 1.8)) acerta(C, p, DANO.marcas, "marcas");
          });
        });
      }
    },
  },
  /** raio: arranca depressa em linha */
  investida: { dura: 46, aviso: 20, longe: 18, peso: 6, recarga: 70, faz: (C, alvo) => corrida(C, alvo, 20, 0.9, 14, DANO.investida, "investida", COR[3], false) },
};

/** repertório por elemento (a casca do gelo é da luta, não é golpe) */
export const REPERTORIO: Record<number, string[]> = {
  0: ["pisada", "mangueira"],
  1: ["pisada", "mangueira", "jato", "avanco", "salto"],
  2: ["pisada", "mangueira", "lascas", "espinhos"],
  3: ["pisada", "cadeia", "marcas", "investida"],
  4: ["pisada", "jato", "lascas", "cadeia", "marcas", "salto", "investida"],
};
