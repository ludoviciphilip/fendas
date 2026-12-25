/**
 * O que as maldições e o Manto mudam na IA dos inimigos. Arquivo sem dependências: world/enemies.ts e
 * magia/bencaos.ts falam por aqui sem um importar o outro.
 */
import type { Entity, Player } from "@minecraft/server";

export const MANTO = "fendas_manto";
export const freios: {
  /** "mudo": só o golpe básico; "lento": forte demais para calar, só espera mais entre golpes */
  calado?: (e: Entity) => "mudo" | "lento" | undefined;
  /** investida e salto curtos (nunca vale para chefe) */
  pesado?: (e: Entity) => boolean;
  /** tempo lento: só espera mais entre golpes */
  devagar?: (e: Entity) => boolean;
  /** raízes: não investe nem salta */
  preso?: (e: Entity) => boolean;
  /** medo ou miragem: não começa golpe contra ninguém (nunca vale para chefe) */
  distraido?: (e: Entity) => boolean;
  /** véu: este inimigo não enxerga este jogador */
  naoVe?: (p: Player, e: Entity) => boolean;
} = {};
