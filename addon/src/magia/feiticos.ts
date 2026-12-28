/**
 * Feitiços dos inimigos com corpo (0.15.48): aviso no chão, clarão ao soltar, corpo que voa e estouro, todos em malha quadro a
 * quadro (scripts/gen_vfx.py, prefixo gd_). O raio do aviso é o raio do golpe.
 */
import { Dimension, Entity, Vector3 } from "@minecraft/server";
import { COL, RGBA } from "../core/util";
import { Vfx, vfx } from "../core/vfx";
import { viajante } from "../magia/vfx_segue";

export type Elemento = "fogo" | "gelo" | "sombra" | "sangue" | "natureza" | "sagrado" | "vento" | "alma" | "feerico" | "alerta" | "raio";
export type ComAviso = "raio" | "vento" | "sombra" | "fogo" | "gelo";

/** o elemento de um golpe sai da cor dele (COL); cor sem desenho próprio vira sombra */
export function elementoDe(cor: RGBA): Elemento {
  const nome = Object.entries(COL).find(([, v]) => v === cor)?.[0];
  const todos = ["fogo", "gelo", "sombra", "sangue", "natureza", "sagrado", "vento", "alma", "feerico", "alerta"];
  return nome && todos.includes(nome) ? (nome as Elemento) : "sombra";
}

const RUMO = { x: 0, y: 0, z: 1 };
const poe = (dim: Dimension, qual: Vfx, pos: Vector3, tam = 1, dir: Vector3 = RUMO) => vfx(dim, qual, pos, dir, { tam });

/** aro no chão com o raio real da área; quem chama o apaga no golpe */
export const avisoNoChao = (dim: Dimension, pos: Vector3, el: ComAviso, raio: number): Entity | undefined => poe(dim, `gd_aviso_${el}`, pos, raio);
export const clarao = (dim: Dimension, pos: Vector3, el: Elemento, tam = 1) => poe(dim, `gd_clarao_${el}`, pos, tam);
export const estouro = (dim: Dimension, pos: Vector3, el: Elemento, tam = 1) => poe(dim, `gd_estouro_${el}`, pos, tam);
/** corpo de um projétil do script: devolve o que o rastro chama a cada tick */
export const bola = (dim: Dimension, el: Elemento, de: Vector3, dir: Vector3, tam = 1) => viajante(dim, `gd_bola_${el}`, de, dir, tam);
