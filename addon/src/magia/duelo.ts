/**
 * Duelo de feixes: duas magias contínuas de frente uma para a outra travam no ar. O ponto de encontro anda para o lado
 * mais fraco; quem o recebe perde. Quem mantém um feixe chama `marca` a cada tick e encurta o desenho até o que ela devolve.
 * ⚖ PASSO, MAX_TICKS e a força de cada lado (magia/continuas.ts, boss/guardiao.ts) são as contas a equilibrar.
 */
import { Dimension, Vector3, system, world } from "@minecraft/server";
import { flash } from "../core/light";
import { RGBA, add, dist, fx, log, mul, norm, now, sound, sub } from "../core/util";
import { solto } from "./efeitos";

export interface Feixe {
  chave: string;
  dim: Dimension;
  boca: Vector3;
  dir: Vector3;
  /** alcance máximo, sem contar o rival */
  longe: number;
  /** perto de 1; a diferença entre os dois lados decide a velocidade */
  forca: number;
  inimigo: boolean;
  /** atributo do mago; só conta quando os dois lados são jogadores (o duelo contra chefe não muda) */
  fator?: number;
  /** folga a mais para quem mira nele: um chefe é largo e alto, e acertar o corpo já basta */
  porte?: number;
  fim: (venceu: boolean, rival: Feixe) => void;
}
interface Duelo {
  a: string;
  b: string;
  /** 0 = na boca de a, 1 = na boca de b */
  onde: number;
  t: number;
}
/** com 30% de força a mais, o duelo dura cerca de 3 s */
const PASSO = 0.06;
export const MAX_TICKS = 120;
const FRENTE = -0.8; // quão opostos precisam estar
const FOLGA = 1.6; // quanto a linha de um pode passar ao lado da boca do outro
const BRANCO: RGBA = [1, 0.97, 0.85, 1];
const vivos = new Map<string, { f: Feixe; t: number }>();
const duelos: Duelo[] = [];
const deQuem = (chave: string) => duelos.find((d) => d.a === chave || d.b === chave);
export const emDuelo = (chave: string) => !!deQuem(chave);

function seChocam(a: Feixe, b: Feixe): boolean {
  if (a.dim.id !== b.dim.id || (a.inimigo && b.inimigo)) return false;
  const d = dist(a.boca, b.boca);
  if (d < 1.5 || d > a.longe + b.longe) return false;
  if (a.dir.x * b.dir.x + a.dir.y * b.dir.y + a.dir.z * b.dir.z > FRENTE) return false;
  const perto = (x: Feixe, y: Feixe) => dist(add(x.boca, mul(x.dir, d)), y.boca) <= FOLGA + (y.porte ?? 0);
  return perto(a, b) && perto(b, a);
}

/** anuncia o feixe neste tick; em duelo, devolve o ponto onde ele para */
export function marca(f: Feixe): Vector3 | undefined {
  vivos.set(f.chave, { f, t: now() });
  let d = deQuem(f.chave);
  if (!d)
    for (const [k, o] of vivos) {
      if (k === f.chave || now() - o.t > 1 || deQuem(k) || !seChocam(f, o.f)) continue;
      duelos.push((d = { a: k, b: f.chave, onde: 0.5, t: 0 }));
      sound(f.dim, "random.anvil_land", f.boca, 0.6, 1.6);
      log("duelo de feixes:", k, "x", f.chave);
      break;
    }
  return d && ponto(d);
}
export function solta(chave: string) {
  vivos.delete(chave);
  const i = duelos.findIndex((d) => d.a === chave || d.b === chave);
  if (i >= 0) duelos.splice(i, 1);
}
function ponto(d: Duelo): Vector3 | undefined {
  const a = vivos.get(d.a)?.f, b = vivos.get(d.b)?.f;
  return a && b && add(a.boca, mul(sub(b.boca, a.boca), d.onde));
}

function acaba(d: Duelo, a: Feixe, b: Feixe) {
  const venceA = d.onde > 0.5;
  const [v, p] = venceA ? [a, b] : [b, a];
  solta(d.a);
  solta(d.b);
  solto(p.dim, "mg_nova", p.boca, 1.5);
  flash(p.dim, p.boca, 15, 6);
  sound(p.dim, "random.explode", p.boca, 0.8, 1.3);
  log("duelo vencido por", v.chave, "em", String(d.t), "ticks");
  for (const [f, venceu, rival] of [[p, false, v], [v, true, p]] as [Feixe, boolean, Feixe][])
    try {
      f.fim(venceu, rival);
    } catch (e) {
      log("fim de duelo falhou", f.chave, String(e));
    }
}
function passo() {
  for (const [k, o] of vivos) if (now() - o.t > 2) solta(k);
  for (const d of [...duelos]) {
    const a = vivos.get(d.a)?.f, b = vivos.get(d.b)?.f;
    if (!a || !b) continue;
    // virou o rosto ou saiu da frente: o duelo se desfaz e os dois feixes seguem livres
    if (d.t > 0 && !seChocam(a, b)) {
      duelos.splice(duelos.indexOf(d), 1);
      continue;
    }
    d.t++;
    const entre = !a.inimigo && !b.inimigo;
    const fa = a.forca * ((entre && a.fator) || 1), fb = b.forca * ((entre && b.fator) || 1);
    d.onde += (PASSO * (fa - fb)) / Math.max(0.1, fa + fb);
    const q = ponto(d)!;
    if (d.t % 3 === 0) fx(a.dim, "fendas:burst", q, { color: BRANCO, count: 8, speed: 4, size: 0.09 });
    if (d.t % 8 === 1) {
      solto(a.dim, "mg_choque", add(q, { x: 0, y: -0.6, z: 0 }), 0.9, norm(sub(b.boca, a.boca)));
      flash(a.dim, q, 15, 5);
      sound(a.dim, "random.orb", q, 0.5, 0.6 + Math.abs(d.onde - 0.5) * 1.6);
    }
    if (d.onde <= 0.04 || d.onde >= 0.96 || d.t >= MAX_TICKS) acaba(d, a, b);
  }
}
world.afterEvents.worldLoad.subscribe(() => void system.runInterval(passo, 1));
export const dueloTeste = { vivos, duelos };
