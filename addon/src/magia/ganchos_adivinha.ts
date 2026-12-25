/**
 * O que a Adivinhação precisa saber de módulos que ela não pode importar: ui/menu a carrega, e provações e inimigos
 * carregam ui/menu. Quem sabe preenche aqui.
 */
import type { Entity, Player, Vector3 } from "@minecraft/server";

export type Preparo = "melee" | "ranged" | "aoe" | "pull" | "investida" | "mergulho" | "golpe";
export const ganchos: {
  /** "sem_lugar": há provação em curso, mas o que ela pede não fica em lugar nenhum */
  prova?: (p: Player) => { x: number; y?: number; z: number } | "sem_lugar" | undefined;
  preparo?: (e: Entity) => Preparo | undefined;
} = {};
export type Lugar = Vector3;
