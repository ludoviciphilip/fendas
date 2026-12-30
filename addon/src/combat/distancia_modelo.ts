/**
 * Desenho das armas à distância (0.16.9): TUDO que aciona um gesto do corpo, um projétil ou um efeito passa por aqui.
 * Quem fizer os modelos, clipes e projéteis troca só este arquivo; as regras (combat/distancia.ts) não mudam.
 * O contrato (nomes, durações, instante do tiro, velocidades) está em CONTRATO_VISUAL.md.
 * Enquanto não há desenho novo, usa os clipes e efeitos que o mod já tem.
 */
import { Dimension, Entity, Player, Vector3 } from "@minecraft/server";
import { flash } from "../core/light";
import { RGBA, add, fx, line, mul, norm, sound, sub, up } from "../core/util";
import { vfx, voa } from "../core/vfx";
import { playAct } from "./anim";
import type { Flecha, Tiro } from "./tiro_dados";

export const FOGO: RGBA = [1, 0.72, 0.3, 1];
export const FUMO: RGBA = [0.72, 0.7, 0.66, 0.7];
export const RAIO: RGBA = [1, 0.92, 0.45, 1];
export const LUZ: RGBA = [1, 0.86, 0.5, 1];
export const PENA: RGBA = [0.86, 0.95, 1, 1];
const GELO: RGBA = [0.6, 0.85, 1, 1];
const NEVOA: RGBA = [0.62, 0.62, 0.66, 0.75];
export const corDe = (T: Tiro) => (T.tipo === "sagrado" ? LUZ : T.tipo ? RAIO : FOGO);
export const corDaFlecha: Record<Flecha | "dourada", RGBA> = { comum: PENA, fogo: FOGO, gelo: GELO, fumaca: NEVOA, dourada: LUZ };

export type Gesto = "puxar" | "soltar" | "recarregar" | "atirar" | "descarregar" | "ritmo_certo" | "ritmo_errado" | "arpao_sai" | "arpao_volta";

/** clipe do corpo de cada gesto (hoje, os que já existem) */
function clipe(T: Tiro, g: Gesto): string | undefined {
  if (g === "puxar") return "ar_puxa";
  if (g === "soltar") return "ar_solta";
  if (g === "recarregar") return T.pf === "p" ? "p_recarga" : "g_recarga";
  if (g === "atirar" || g === "descarregar" || g === "arpao_sai")
    return T.pf === "p" ? "p_tiro" : T.cone || T.modo === "morteiro" ? "b_tiro" : T.tipo === "sagrado" ? "o_tiro" : "g_tiro";
  return undefined; // ritmo e volta do arpão: só som por enquanto
}
export function gesto(p: Player, T: Tiro, g: Gesto) {
  const c = clipe(T, g);
  if (c) playAct(p, c);
}

// ------------------------------------------------------------------ avisos de ritmo
/** corda quase no fim */
export function avisoQuase(p: Player) {
  sound(p.dimension, "random.click", p.location, 0.35, 1.1);
}
/** corda no fim: a janela de soltar no ponto abriu (arco firme: só o clique de cheio) */
export function avisoCheio(p: Player, olhar: Vector3, ponto: boolean) {
  sound(p.dimension, "random.click", p.location, 0.4, 1.6);
  if (ponto) sound(p.dimension, "note.pling", p.location, 0.5, 2);
  fx(p.dimension, "fendas:twinkle", add(p.getHeadLocation(), mul(olhar, 1.1)), { color: ponto ? LUZ : PENA, count: ponto ? 4 : 2, size: ponto ? 0.18 : 0.12, life: 0.3 });
}
export function soltouNoPonto(p: Player, de: Vector3) {
  sound(p.dimension, "random.orb", p.location, 0.7, 1.8);
  fx(p.dimension, "fendas:burst", de, { color: LUZ, count: 10, speed: 4, size: 0.08 });
}
export function avisoRecargaQuase(p: Player) {
  sound(p.dimension, "note.hat", p.location, 0.7, 1.2);
}
export function avisoRecargaAgora(p: Player) {
  sound(p.dimension, "note.pling", p.location, 0.8, 1.6);
}
export function ritmo(p: Player, T: Tiro, certo: boolean) {
  gesto(p, T, certo ? "ritmo_certo" : "ritmo_errado");
  if (certo) sound(p.dimension, "random.orb", p.location, 0.8, 1.4);
  else sound(p.dimension, "note.bass", p.location, 0.9, 0.7);
}
export function comecouRecarga(p: Player, T: Tiro) {
  gesto(p, T, "recarregar");
  sound(p.dimension, "crossbow.loading.start", p.location, 0.8, 0.8);
}
export function acabouRecarga(p: Player, T: Tiro) {
  sound(p.dimension, "crossbow.loading.end", p.location, 0.9, T.modo === "arpao" ? 0.6 : 1);
  if (T.tipo === "tempestade") fx(p.dimension, "fendas:converge", up(p.location, 1.3), { color: RAIO, radius: 1, life: 0.2, count: 14 });
}

// ------------------------------------------------------------------ flechas
export function flechaSaiu(p: Player, T: Tiro, o: Vector3, dir: Vector3, cheia: boolean, qual: Flecha) {
  gesto(p, T, "soltar");
  sound(p.dimension, "random.bow", o, 1, T.puxa! > 20 ? 0.75 : 1.25);
  if (!cheia) return;
  fx(p.dimension, "fendas:streak", add(o, mul(dir, 1.2)), { color: corDaFlecha[qual], dir, radius: 1.8, size: 0.1, life: 0.18 });
  if (T.puxa! > 20) vfx(p.dimension, "onda_aco", o, dir, { tam: 0.35 });
}
/** um passo do rastro de uma flecha no ar (a flecha em si é a do jogo) */
export function rastroFlecha(e: Entity, qual: Flecha | "dourada", guiada: boolean) {
  if (qual === "comum" && !guiada) return;
  fx(e.dimension, "fendas:mote", e.location, { color: corDaFlecha[qual], size: qual === "comum" ? 0.07 : 0.11, life: 0.3, speed: 0, count: qual === "comum" ? 1 : 2 });
}
export function flechaAcertou(dim: Dimension, onde: Vector3, qual: Flecha) {
  if (qual === "fogo") {
    fx(dim, "fendas:embers", onde, { color: FOGO, count: 14, radius: 0.4, size: 0.1 });
    sound(dim, "fire.ignite", onde, 0.8, 1.2);
  } else if (qual === "gelo") {
    fx(dim, "fendas:shards", onde, { color: GELO, count: 10, speed: 3, radius: 0.3, size: 0.09 });
    sound(dim, "random.glass", onde, 0.5, 1.6);
  } else if (qual === "fumaca") {
    sound(dim, "random.fizz", onde, 0.9, 0.7);
  }
}
/** um sopro da fumaça: baixa e rala, para o jogador continuar vendo quem está dentro */
export function fumaca(dim: Dimension, onde: Vector3, raio: number) {
  fx(dim, "fendas:smoke", up(onde, 0.3), { color: NEVOA, count: 6, radius: raio * 0.8, size: 0.35, speed: 0.3 });
}

// ------------------------------------------------------------------ armas de fogo
export type Projetil = "bala" | "raio" | "estilha" | "virote" | "virote_besta" | "arpao";
const VOA: Record<Projetil, { qual: "bala" | "raio" | "estilha" | "virote"; tam: number }> = {
  bala: { qual: "bala", tam: 1 },
  raio: { qual: "raio", tam: 1 },
  estilha: { qual: "estilha", tam: 1 },
  virote: { qual: "virote", tam: 1 },
  virote_besta: { qual: "virote", tam: 0.55 },
  arpao: { qual: "virote", tam: 0.8 },
};
/** projétil visível; devolve em quantos ticks ele chega */
export function projetil(dim: Dimension, qual: Projetil, de: Vector3, ate: Vector3, tam = 1): number {
  const v = VOA[qual];
  return voa(dim, v.qual, de, ate, v.tam * tam);
}
export const projetilDe = (T: Tiro): Projetil => (T.virote ? "virote_besta" : T.tipo === "sagrado" ? "virote" : T.tipo ? "raio" : "bala");
export function rastroSagrado(dim: Dimension, onde: Vector3) {
  fx(dim, "fendas:mote", onde, { color: LUZ, count: 3, size: 0.1, life: 0.6, speed: 0.4 });
}
export function acertouTiro(dim: Dimension, onde: Vector3, T: Tiro, dir: Vector3, cabeca: boolean) {
  fx(dim, "fendas:burst", onde, { color: corDe(T), count: T.auto ? 5 : 16, speed: 6, size: 0.08 });
  if (T.tipo === "sagrado") vfx(dim, "onda_ouro", onde, dir, { tam: 0.45 });
  if (cabeca) marcaCabeca(dim, onde);
}
export function marcaCabeca(dim: Dimension, onde: Vector3) {
  fx(dim, "fendas:twinkle", up(onde, 0.6), { color: LUZ, count: 5, size: 0.2, life: 0.3 });
  sound(dim, "random.anvil_land", onde, 0.35, 2);
}
export function bateuNaParede(dim: Dimension, onde: Vector3, T: Tiro) {
  fx(dim, "fendas:burst", onde, { color: T.tipo ? corDe(T) : FUMO, count: T.tipo ? 14 : 7, speed: 3, size: 0.07 });
}
export function leque(dim: Dimension, boca: Vector3, dir: Vector3) {
  vfx(dim, "onda_aco", boca, dir, { tam: 0.55 });
}
/** clarão, fumaça e estampido na boca do cano. `resta`: tiros que havia na carga antes deste */
export function estampido(p: Player, T: Tiro, boca: Vector3, dir: Vector3, resta: number) {
  const dim = p.dimension;
  const leve = T.auto && resta % 3 !== 0;
  if (T.virote) {
    sound(dim, "crossbow.shoot", boca, 0.8, 1.5);
    if (!leve && T.modo !== "arpao") gesto(p, T, "atirar");
    return;
  }
  fx(dim, "fendas:burst", boca, { color: corDe(T), count: T.auto ? 4 : 14, speed: 5, size: 0.09 });
  if (!T.tipo && !leve) fx(dim, "fendas:smoke", add(boca, mul(dir, 0.4)), { color: FUMO, count: T.auto ? 2 : 9, radius: 0.25, size: 0.4, speed: 0.6 });
  if (!leve) flash(dim, boca, 13, 2);
  if (T.tipo === "sagrado") {
    // cada tubo tem a sua nota: a carga inteira sobe a escala
    const nota = [1, 1.26, 1.5, 1.68, 2][(T.pente! - resta) % 5];
    for (const [s, v] of [["note.flute", 1], ["note.harp", 0.8], ["note.didgeridoo", 0.8]] as [string, number][]) sound(dim, s, boca, v, nota);
  } else if (T.tipo) sound(dim, "ambient.weather.lightning.impact", boca, 0.35, 1.9);
  sound(dim, T.auto ? "random.explode" : "firework.large_blast", boca, T.auto ? 0.22 : 1, T.auto ? 2 : T.cone ? 0.6 : T.pf === "p" ? 1.3 : 0.85);
  if (!T.auto) sound(dim, "random.explode", boca, 0.45, T.cone ? 1.1 : 1.6);
  if (T.tipo === "sagrado") vfx(dim, "onda_ouro", boca, dir, { tam: 0.4 });
  if (!leve && T.modo !== "arpao") gesto(p, T, "atirar");
}
export function descarga(p: Player, T: Tiro, boca: Vector3, dir: Vector3) {
  gesto(p, T, "descarregar");
  const dim = p.dimension;
  fx(dim, "fendas:burst", boca, { color: FOGO, count: 30, speed: 7, size: 0.1 });
  fx(dim, "fendas:smoke", add(boca, mul(dir, 0.4)), { color: FUMO, count: 18, radius: 0.35, size: 0.5, speed: 0.8 });
  flash(dim, boca, 15, 3);
  sound(dim, "firework.large_blast", boca, 1, 1.1);
  sound(dim, "random.explode", boca, 0.8, 1.4);
}

// ------------------------------------------------------------------ arpão
/** a corrente entre a arma e a ponta; chamada a cada poucos ticks enquanto o arpão está fora */
export function corrente(dim: Dimension, de: Vector3, ate: Vector3) {
  const d = sub(ate, de);
  if (Math.hypot(d.x, d.y, d.z) < 0.5) return;
  line(dim, "fendas:mote", de, ate, 0.6, { color: [0.7, 0.6, 0.35, 1], size: 0.07, life: 0.12, speed: 0, dir: norm(d) });
}
export function arpaoCravou(dim: Dimension, onde: Vector3) {
  sound(dim, "random.anvil_land", onde, 0.6, 1.2);
  fx(dim, "fendas:burst", onde, { color: [0.85, 0.75, 0.45, 1], count: 10, speed: 4, size: 0.08 });
}
export function arpaoVoltou(p: Player, T: Tiro) {
  gesto(p, T, "arpao_volta");
  sound(p.dimension, "item.trident.return", p.location, 0.6, 1.2);
}

// ------------------------------------------------------------------ morteiro
/** um passo da granada no ar (até existir a entidade dela) */
export function granadaNoAr(dim: Dimension, pos: Vector3) {
  fx(dim, "fendas:mote", pos, { color: [0.25, 0.23, 0.22, 1], size: 0.22, life: 0.15, speed: 0, count: 2 });
  fx(dim, "fendas:smoke", pos, { color: FUMO, count: 1, radius: 0.05, size: 0.2, speed: 0.1 });
}
/** aviso de onde vai explodir, a cada poucos ticks do pavio */
export function granadaAviso(dim: Dimension, pos: Vector3, raio: number) {
  fx(dim, "fendas:ring", up(pos, 0.15), { color: [1, 0.3, 0.2, 1], radius: raio, count: 24 });
  fx(dim, "fendas:mote", up(pos, 0.25), { color: FOGO, size: 0.2, life: 0.2, speed: 0, count: 2 });
  sound(dim, "note.hat", pos, 1, 1.8);
}
export function granadaExplode(dim: Dimension, pos: Vector3) {
  vfx(dim, "explosao", up(pos, 0.3), { x: 0, y: 0, z: 1 }, { tam: 1.4 });
  fx(dim, "fendas:burst", up(pos, 0.4), { color: FOGO, count: 36, speed: 9, size: 0.12 });
  fx(dim, "fendas:smoke", up(pos, 0.4), { color: FUMO, count: 12, radius: 1.2, size: 0.6, speed: 0.8 });
  flash(dim, up(pos, 1), 15, 4);
  sound(dim, "random.explode", pos, 1, 1);
}
