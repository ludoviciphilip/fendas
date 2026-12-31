/**
 * Peso dos golpes (v0.13.11). Retorno do Felipe: "não sente o impacto de quando bate".
 * Antes, som e tremor tocavam igual acertando ou errando. Agora, quando a lâmina chega no inimigo:
 *   1. o golpe e o inimigo param por alguns ticks (PARADA, por arma e golpe);
 *   2. som de corte e tremor saem só no acerto; no vazio, só o ar;
 *   3. solto da parada, o inimigo é empurrado conforme o peso.
 */
import { Entity, Player, system } from "@minecraft/server";
import { alive, log, norm, sound, sub } from "../core/util";
import { playAct } from "./anim";
import { PARADA } from "./blade_paths";
import { socoNaCamera } from "./camera_acao";
import { HitKind, hitFeel } from "./feel";
import { arrasta, leveza } from "./puxao";
import { getRT } from "./state";

/**
 * ticks do clique até o próximo golpe poder sair: o peso da arma na mão. Somado à parada, dois impactos seguidos têm de ficar a 10 ou
 * mais: antes disso o jogo descarta o dano (medido em 31/12: a adaga perdia o 2º golpe de toda sequência).
 */
export const RITMO: Record<string, number> = {
  s_c1: 9, s_c2: 9, s_c3: 10, s_fin: 15, s_heavy: 16, s_run: 12, s_dodge: 10, s_charged: 16,
  a_c1: 12, a_c2: 12, a_fin: 20, a_heavy: 21, a_run: 15, a_dodge: 12, a_charged: 21,
  d_c1: 8, d_c2: 8, d_c3: 7, d_fin: 11, d_heavy: 12, d_run: 9, d_dodge: 7, d_charged: 13,
  h_c1: 14, h_c2: 14, h_fin: 19, h_heavy: 18, h_run: 15, h_dodge: 12, h_charged: 22,
  sp_c1: 9, sp_c2: 9, sp_c3: 12, sp_fin: 16, sp_heavy: 17, sp_run: 14, sp_dodge: 10, sp_charged: 18,
  k_c1: 9, k_c2: 8, k_c3: 10, k_fin: 17, k_heavy: 16, k_run: 12, k_dodge: 9, k_charged: 18,
  gs_c1: 19, gs_c2: 19, gs_fin: 27, gs_heavy: 28, gs_run: 21, gs_dodge: 15, gs_charged: 31,
  ss_c1: 8, ss_c2: 8, ss_c3: 8, ss_fin: 13, ss_heavy: 14, ss_run: 11, ss_dodge: 8, ss_charged: 15,
  hx_c1: 9, hx_c2: 9, hx_c3: 10, hx_fin: 15, hx_heavy: 16, hx_run: 12, hx_dodge: 9, hx_charged: 16,
  gl_c1: 6, gl_c2: 6, gl_c3: 8, gl_fin: 14, gl_heavy: 17, gl_run: 11, gl_dodge: 8, gl_charged: 17,
  tr_c1: 11, tr_c2: 11, tr_c3: 13, tr_fin: 18, tr_heavy: 20, tr_run: 14, tr_dodge: 11, tr_charged: 19,
  fc_c1: 19, fc_c2: 19, fc_fin: 28, fc_heavy: 28, fc_run: 21, fc_dodge: 16, fc_charged: 32,
  m_c1: 14, m_c2: 14, m_fin: 20, m_heavy: 23, m_run: 17, m_dodge: 12, m_charged: 24,
};
/** 0.16.1: o golpe comum empurrava 0,3 bloco e o Luis sentiu falta (29/12); agora perto do que o jogo dá, e mais nos fortes */
const EMPURRA: Record<string, number> = { c1: 0.55, c2: 0.6, c3: 0.75, dodge: 0.7, run: 1, fin: 1.15, heavy: 1.3, charged: 1.45 };
const DA_ARMA: Record<string, number> = { s: 1, sp: 0.95, d: 0.7, k: 0.9, h: 1.3, a: 1.2, m: 1.45, gs: 1.6, ss: 0.85, hx: 1.05, gl: 1.15, tr: 1.15, fc: 1.35 };
const TIPO: Record<string, HitKind> = { c1: "light", c2: "light", c3: "combo", dodge: "combo", run: "combo", fin: "finisher", heavy: "heavy", charged: "heavy" };
const partes = (act: string) => act.split("_") as [string, string];

/** golpe parado no corpo do inimigo: o rastro espera junto */
export const parado = new Map<string, { golpe: number; ticks: number }>();

/** o ar que a arma corta, acertando ou não */
export function somDoCorte(p: Player, act: string) {
  const [arma, g] = partes(act);
  const forte = TIPO[g] === "heavy" || TIPO[g] === "finisher";
  sound(p.dimension, "game.player.attack.nodamage", p.location, forte ? 0.8 : 0.55, (forte ? 0.7 : 0.95) / (DA_ARMA[arma] ?? 1));
}

/** a lâmina acertou `alvo` com o golpe `act` */
export function acertou(p: Player, alvo: Entity, act: string) {
  const ticks = PARADA[act];
  if (!ticks) return;
  const [arma, g] = partes(act);
  const r = getRT(p);
  const golpe = r.golpe;
  parado.set(p.id, { golpe, ticks });
  system.runTimeout(() => {
    if (parado.get(p.id)?.golpe === golpe) parado.delete(p.id);
  }, 14);
  r.livreEm = Math.max(r.livreEm, system.currentTick + 1) + ticks;
  playAct(p, `${act}_hit`);
  hitFeel(p, TIPO[g] ?? "light", DA_ARMA[arma] ?? 1);
  socoNaCamera(p, 0.03 * ticks);
  if (!alive(alvo)) return;
  // a foice é a exceção do empurrão: puxa, e só o golpe final joga, para o lado do corte (puxao.ts)
  if (arma === "fc") {
    try {
      alvo.addEffect("slowness", ticks + 1, { amplifier: 9, showParticles: false });
    } catch {}
    return arrasta(p, alvo, act, ticks);
  }
  const k = leveza(alvo);
  if (!k) return;
  const dir = norm(sub(alvo.location, p.location));
  try {
    alvo.addEffect("slowness", ticks + 1, { amplifier: 9, showParticles: false });
    alvo.clearVelocity();
    system.run(() => alive(alvo) && alvo.clearVelocity()); // o empurrão do jogo chega um tick depois
  } catch {}
  system.runTimeout(() => {
    if (!alive(alvo)) return;
    const f = (EMPURRA[g] ?? 0.55) * Math.sqrt(DA_ARMA[arma] ?? 1) * k; // raiz: a espadona empurra mais, sem jogar longe demais
    try {
      alvo.applyKnockback({ x: dir.x * f, z: dir.z * f }, (f > 0.9 ? 0.3 : 0.2) * Math.min(1, k + 0.3));
    } catch (e) {
      log("empurrão falhou", alvo.typeId, String(e));
    }
  }, ticks);
}
