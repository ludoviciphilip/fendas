/**
 * Rastro largo (0.16.1, peça D): no golpe final, no carregado e em algumas técnicas de corte, no lugar do corte grande,
 * uma faixa em degraus que segue o caminho real da lâmina: branca na frente, na cor da arma, escura atrás.
 *
 * O caminho da ponta (CUT ou BLADE, na medida da arma na mão) é levado para o mundo e ali se ajusta um círculo; a malha
 * de arco mais próxima (art/vfx/magia_largo.py) é deitada nele. Caminho torto vira dois pedaços; estocada vira um traço.
 * É só visual: um efeito em entidade, parado no ar, que se desfaz sozinho. Dano, tempo, alcance e som não mudam.
 */
import { Entity, EquipmentSlot, ItemStack, Player, Vector3, system } from "@minecraft/server";
import { getCameraMode } from "../core/camera";
import { log } from "../core/util";
import { Vfx, apaga, vfx } from "../core/vfx";
import { ASSINATURA } from "./assinatura";
import { BLADE, CUT } from "./blade_paths";
import { IMPACTO } from "./golpes";
import { naMedida, relToWorld, weaponStyle } from "./weaponfx";

export const RASTRO_LARGO = { ligado: true };
export const POR_JOGADOR = 4;
/** raio, em blocos, da borda de fora da malha com `tam` 1 (23 px de 16 por bloco) */
export const RAIO_MALHA = 23 / 16;
const ARCOS = [70, 110, 150, 210, 270, 330];
/** a mesma ordem de PALETAS em magia_largo.py, com a cor do meio de cada uma */
export const PALETAS: [string, number, number, number][] = [
  ["aco", 0.71, 0.78, 0.83], ["ceu", 0.62, 0.86, 1], ["runa", 0.2, 0.85, 1], ["vento", 0.7, 1, 0.92], ["espectro", 0.45, 0.95, 0.9],
  ["ouro", 1, 0.8, 0.36], ["violeta", 0.65, 0.35, 1], ["sangue", 1, 0.26, 0.24], ["brasa", 1, 0.62, 0.22], ["espelho", 0.86, 0.76, 1],
  ["gelo", 0.72, 0.94, 1], ["pedra", 0.5, 0.52, 0.46], ["mar", 0.4, 0.92, 0.88], ["noite", 0.5, 0.68, 1], ["veneno", 0.56, 0.84, 0.25],
  ["arcano", 0.94, 0.42, 0.85], ["raio", 1, 0.9, 0.42], ["sorte", 0.35, 0.9, 0.54],
];
const DO_ENCANTO: Record<string, string> = { fogo: "brasa", sagrado: "ouro", arcano: "arcano", veneno: "veneno", gelo: "gelo", raio: "raio", agua: "mar", sombra: "violeta", vento: "vento", sorte: "sorte" };
/** técnicas que ganharam a faixa: os ticks do clipe em que a lâmina faz o corte desenhado (BLADE) */
export const TECNICAS: Record<string, number[]> = {
  arte_rebatida: [9, 10, 11, 13], // o 12 é o tranco do impacto, fora do arco
  arte_rasteira: [4, 5, 6, 7, 8, 9],
  arte_enterro: [11, 12, 13, 14, 15, 16],
  arte_muralha: [48, 49, 50, 51, 52],
  arte_ceifa: [14, 15, 16, 17, 18, 19, 20],
};

/** a arma especial usa a cor dela; arma encantada, a do encantamento; a comum, aço claro */
export function paletaDe(item: ItemStack | undefined): number {
  const nome = (n: string) => PALETAS.findIndex((p) => p[0] === n);
  const c = ASSINATURA[item?.typeId ?? ""]?.cor;
  if (c) {
    const longe = PALETAS.map((p) => Math.hypot(p[1] - c[0], p[2] - c[1], p[3] - c[2]));
    return longe.indexOf(Math.min(...longe));
  }
  const st = weaponStyle(item).st;
  return nome(st ? (DO_ENCANTO[st.id] ?? "aco") : "aco");
}

// ---------------- vetores ----------------
const ad = (a: Vector3, b: Vector3, k = 1): Vector3 => ({ x: a.x + b.x * k, y: a.y + b.y * k, z: a.z + b.z * k });
const sub = (a: Vector3, b: Vector3): Vector3 => ad(a, b, -1);
const ponto = (a: Vector3, b: Vector3) => a.x * b.x + a.y * b.y + a.z * b.z;
const vezes = (a: Vector3, b: Vector3): Vector3 => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });
const tam = (a: Vector3) => Math.hypot(a.x, a.y, a.z);
const unit = (a: Vector3): Vector3 => ad({ x: 0, y: 0, z: 0 }, a, 1 / (tam(a) || 1));
const ZERO: Vector3 = { x: 0, y: 0, z: 0 };
const media = (l: Vector3[]) => ad(ZERO, l.reduce((s, v) => ad(s, v), ZERO), 1 / l.length);
const GRAU = 180 / Math.PI;

/** a faixa a desenhar: centro, direção do meio do arco (ou da ponta) e direção em que a lâmina segue nesse meio */
export interface Faixa {
  qual: string;
  pos: Vector3;
  a: Vector3;
  b: Vector3;
  /** raio da ponta (arco) ou meio comprimento (estocada), em blocos */
  raio: number;
  /** graus varridos pelo caminho (0 na estocada) */
  varre: number;
  /** maior afastamento entre o caminho e o círculo, em blocos */
  erro: number;
}

/** círculo que melhor passa pelos pontos (no plano em que a lâmina gira) */
function ajusta(pts: Vector3[]) {
  const meio = media(pts);
  let n = ZERO;
  for (let i = 1; i < pts.length; i++) n = ad(n, vezes(sub(pts[i - 1], meio), sub(pts[i], meio)));
  if (tam(n) < 1e-4) return undefined;
  n = unit(n);
  const e1 = unit(sub(sub(pts[0], meio), ad(ZERO, n, ponto(sub(pts[0], meio), n))));
  const e2 = vezes(n, e1);
  const q = pts.map((p) => [ponto(sub(p, meio), e1), ponto(sub(p, meio), e2)]);
  // mínimos quadrados: 2ax + 2by + c = x² + y²
  const M = [[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]];
  for (const [x, y] of q) {
    const l = [2 * x, 2 * y, 1];
    for (let i = 0; i < 3; i++) {
      for (let j = 0; j < 3; j++) M[i][j] += l[i] * l[j];
      M[i][3] += l[i] * (x * x + y * y);
    }
  }
  for (let i = 0; i < 3; i++) {
    if (Math.abs(M[i][i]) < 1e-9) return undefined;
    for (let k = 0; k < 3; k++) {
      if (k === i) continue;
      const f = M[k][i] / M[i][i];
      for (let j = i; j < 4; j++) M[k][j] -= f * M[i][j];
    }
  }
  const [cx, cy, c] = [0, 1, 2].map((i) => M[i][3] / M[i][i]);
  const R = Math.sqrt(Math.max(0, c + cx * cx + cy * cy));
  if (!(R > 0.35 && R < 3.2)) return undefined;
  const centro = ad(ad(meio, e1, cx), e2, cy);
  const ang: number[] = [];
  for (const [x, y] of q) {
    let t = Math.atan2(y - cy, x - cx) * GRAU;
    if (ang.length) while (t - ang[ang.length - 1] > 180) t -= 360;
    if (ang.length) while (t - ang[ang.length - 1] < -180) t += 360;
    ang.push(t);
  }
  // o giro inteiro passa por cima de si mesmo: vale só a última volta
  const fim = ang[ang.length - 1];
  const ini = Math.max(ang[0], fim - ARCOS[ARCOS.length - 1]);
  let erro = 0;
  pts.forEach((p, i) => {
    if (ang[i] < ini - 1) return;
    const d = sub(p, centro);
    const fora = ponto(d, n);
    erro = Math.max(erro, Math.hypot(fora, tam(sub(d, ad(ZERO, n, fora))) - R));
  });
  return { centro, n, e1, e2, R, ini, fim, erro, total: fim - ang[0], de: Math.max(0, ang.findIndex((t) => t >= ini - 1)) };
}

/** o caminho vira uma faixa; se o círculo não assenta (o golpe muda de plano), vira duas, partidas onde as duas assentam melhor */
function arcos(pts: Vector3[], preparo: (q: Vector3[]) => boolean, parte = true): Faixa[] {
  let c = ajusta(pts);
  // o giro dá mais de uma volta: fica só a última, e o círculo é refeito com ela
  for (let i = 0; i < 2 && c && c.fim - c.ini < c.total - 1 && c.de > 0 && pts.length - c.de >= 5; i++) {
    pts = pts.slice(c.de);
    c = ajusta(pts);
  }
  if (parte && (!c || c.erro > 0.3) && pts.length >= 7) {
    let melhor: [number, number] = [0, Infinity];
    for (let k = 3; k < pts.length - 3; k++) {
      const e = Math.max(ajusta(pts.slice(0, k + 1))?.erro ?? 9, ajusta(pts.slice(k))?.erro ?? 9);
      if (e < melhor[1]) melhor = [k, e];
    }
    if (melhor[0] && melhor[1] < (c?.erro ?? 9)) {
      // o pedaço que fica todo atrás do corpo é o preparo, não o corte
      const partes = [pts.slice(0, melhor[0] + 1), pts.slice(melhor[0])].filter((q) => !preparo(q)).flatMap((q) => arcos(q, preparo, false));
      if (partes.length) return partes;
    }
  }
  if (!c) return [];
  const varre = c.fim - c.ini;
  if (varre < 20) return [];
  const arco = ARCOS.reduce((m, x) => (Math.abs(x - varre) < Math.abs(m - varre) ? x : m));
  // a frente da malha fica onde a lâmina parou
  const meio = (c.fim - arco / 2) / GRAU;
  const a = ad(ad(ZERO, c.e1, Math.cos(meio)), c.e2, Math.sin(meio));
  return [{ qual: `largo_a${arco}`, pos: c.centro, a, b: vezes(c.n, a), raio: c.R + 0.06, varre, erro: c.erro }];
}

/** os ticks em que a lâmina corta: o corte principal (CUT, 60 Hz) ou o maior trecho rápido de BLADE */
export function trecho(act: string): { pts: number[][]; fim: number } | undefined {
  const t = TECNICAS[act];
  const b = BLADE[act];
  if (t) {
    const fim = t[t.length - 1];
    if (!b || b.length <= fim) return undefined;
    return { pts: t.map((k) => b[k]), fim };
  }
  const c = CUT[act];
  if (c) return { pts: c.pts, fim: (c.t0 + c.pts.length * 0.7) / 3 };
  if (!b) return undefined;
  let melhor = [0, 0, 0];
  for (let k = 1, i = 0, s = 0; k < b.length; k++) {
    const d = Math.hypot(b[k][3] - b[k - 1][3], b[k][4] - b[k - 1][4], b[k][5] - b[k - 1][5]);
    if (d < 0.16) {
      s = 0;
      continue;
    }
    if (!s) i = k - 1;
    s += d;
    if (s > melhor[2]) melhor = [i, k, s];
  }
  return melhor[2] ? { pts: b.slice(melhor[0], melhor[1] + 1), fim: melhor[1] } : undefined;
}

/** a mesma medida do corte de hoje (assinatura.ts): a ponta anda no sentido em que a lâmina aponta */
function estocando(act: string): boolean {
  const c = BLADE[act];
  const k = IMPACTO[act];
  if (TECNICAS[act] || !c || !k || k < 2 || k >= c.length) return false;
  const v = unit({ x: c[k][3] - c[k - 2][3], y: c[k][4] - c[k - 2][4], z: c[k][5] - c[k - 2][5] });
  const l = unit({ x: c[k - 1][3] - c[k - 1][0], y: c[k - 1][4] - c[k - 1][1], z: c[k - 1][5] - c[k - 1][2] });
  return ponto(v, l) > 0.58;
}

/** as faixas do golpe `act`, no mundo, onde o jogador está agora */
export function faixas(p: Player, act: string, item: string | undefined): Faixa[] {
  const t = trecho(act);
  if (!t) return [];
  const medidas = t.pts.map((s) => naMedida(s, item));
  const pontas = medidas.map((s) => relToWorld(p, s, 3));
  const r = p.getRotation().y / GRAU;
  const frente = { x: -Math.sin(r), y: 0, z: Math.cos(r) };
  if (!estocando(act)) return arcos(pontas, (q) => q.every((v) => ponto(sub(v, p.location), frente) < 0.3));
  // um traço só, na direção em que a arma aponta no fim, do começo do bote até onde a ponta chegou
  const cabos = medidas.map((s) => relToWorld(p, s, 0));
  let longe = 0;
  pontas.forEach((q, i) => ponto(sub(q, pontas[longe]), frente) > 0 && (longe = i));
  const dir = unit(ad(unit(sub(pontas[longe], cabos[longe])), frente, 2));
  const fim = ad(pontas[longe], dir, 0.25);
  const comp = Math.min(4.2, Math.max(2.4, ponto(sub(fim, cabos[0]), dir)));
  const b = unit(vezes(dir, { x: 0, y: 1, z: 0 }));
  return [{ qual: "largo_estoca", pos: ad(fim, dir, -comp / 2), a: dir, b, raio: comp / 2, varre: 0, erro: 0 }];
}

/** giro da entidade, `inclina` e `rola` que levam o alto da textura para `a` e a direita dela para `b` */
export function orienta(a: Vector3, b: Vector3) {
  const n = vezes(b, a);
  const inclina = Math.asin(Math.max(-1, Math.min(1, -a.y))) * GRAU;
  const reto = Math.abs(a.y) > 0.999;
  const giro = reto ? 0 : Math.atan2(a.x, a.z);
  const rola = -(reto ? Math.atan2(-n.x, -b.x) : Math.atan2(-b.y, n.y)) * GRAU;
  return { dir: { x: Math.sin(giro), y: 0, z: Math.cos(giro) }, inclina, rola };
}

/** quanto da faixa (amostras) cai em cima da mira de quem golpeia */
export function naMira(olho: Vector3, vista: Vector3, f: Faixa, fino = false): number {
  let n = 0;
  const normal = unit(vezes(f.a, f.b));
  const arco = f.varre ? Number(f.qual.slice("largo_a".length)) : 0;
  for (let i = 0; i <= 24; i++) {
    for (const r of fino ? [0.84, 0.92, 1] : [0.45, 0.65, 0.84, 1]) {
      let q: Vector3;
      if (arco) {
        const ang = (i / 24 - 0.5) * (arco / GRAU);
        q = ad(ad(f.pos, f.a, Math.cos(ang) * f.raio * r), f.b, Math.sin(ang) * f.raio * r);
      } else q = ad(ad(f.pos, f.a, (i / 12 - 1) * f.raio), f.b, (r - 0.7) * (fino ? 0.2 : 0.7));
      const d = sub(q, olho);
      const l = tam(d);
      // menos de 7 graus do centro, e a folha virada o bastante para ter largura na tela (de quina é só um risco)
      if (l > 0.15 && ponto(d, vista) / l > 0.993 && (!arco || Math.abs(ponto(d, normal)) / l > 0.22)) n++;
    }
  }
  return n;
}

const vivas = new Map<string, Entity[]>();

/** na câmera do jogo (que pode ser a 1ª pessoa) a mira fica livre: a faixa afina e, se preciso, desce um pouco */
function livraMira(p: Player, f: Faixa): { f: Faixa; fino: boolean } {
  if (getCameraMode(p) !== "vanilla") return { f, fino: false };
  const olho = p.getHeadLocation();
  const vista = p.getViewDirection();
  if (!naMira(olho, vista, f)) return { f, fino: false };
  for (const desce of [0, 0.15, 0.3, 0.45]) {
    const g = { ...f, pos: { ...f.pos, y: f.pos.y - desce } };
    if (!naMira(olho, vista, g, true)) return { f: g, fino: true };
  }
  return { f: { ...f, pos: { ...f.pos, y: f.pos.y - 0.45 } }, fino: true };
}

function desenha(p: Player, act: string, item: ItemStack | undefined): Entity[] {
  const cor = paletaDe(item);
  const lista = (vivas.get(p.id) ?? []).filter((e) => e.isValid);
  const novas: Entity[] = [];
  for (const crua of faixas(p, act, item?.typeId)) {
    const { f, fino } = livraMira(p, crua);
    const o = orienta(f.a, f.b);
    const e = vfx(p.dimension, f.qual as Vfx, f.pos, o.dir, { rola: o.rola, tam: f.raio / RAIO_MALHA });
    if (!e) continue;
    e.setProperty("fendas:inclina", o.inclina);
    e.setProperty("fendas:longe", cor + (fino ? PALETAS.length : 0));
    novas.push(e);
  }
  lista.push(...novas);
  while (lista.length > POR_JOGADOR) apaga(lista.shift());
  vivas.set(p.id, lista);
  return novas;
}

const naMao = (p: Player) => p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);

/**
 * Golpe final ou carregado (chamado por cortaOAr, um pouco antes do impacto). Devolve true quando a faixa toma o lugar do
 * corte grande; false deixa tudo como estava.
 */
export function faixaDoGolpe(p: Player, act: string): boolean {
  if (!RASTRO_LARGO.ligado || !/^(?!gl_|f_)\w+_(fin|charged)$/.test(act)) return false;
  const t = trecho(act);
  if (!t) return false;
  const antes = naMao(p)?.typeId;
  const faz = () => {
    try {
      if (!p.isValid) return;
      const item = naMao(p);
      if (item?.typeId === antes) desenha(p, act, item);
    } catch (e) {
      log("rastro largo falhou", act, String(e));
    }
  };
  // a faixa aparece quando a lâmina já fez a maior parte do caminho (cortaOAr roda no tick IMPACTO - 2)
  const espera = Math.min(6, Math.round(t.fim) - ((IMPACTO[act] ?? 2) - 2));
  if (espera > 0) system.runTimeout(faz, espera);
  else faz();
  return true;
}

/** técnica de corte: chamada no lugar do crescente dela; false = desenha o de sempre */
export function faixaDaTecnica(p: Player, act: string): boolean {
  if (!RASTRO_LARGO.ligado) return false;
  try {
    return desenha(p, act, naMao(p)).length > 0;
  } catch (e) {
    log("rastro largo falhou", act, String(e));
    return false;
  }
}
