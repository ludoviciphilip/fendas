/**
 * O que as maldições e o Manto mudam na IA dos inimigos. Arquivo sem dependências: world/enemies.ts e
 * magia/bencaos.ts falam por aqui sem um importar o outro.
 */
import type { Entity } from "@minecraft/server";

export const MANTO = "fendas_manto";
export const freios: {
  /** "mudo": só o golpe básico; "lento": forte demais para calar, só espera mais entre golpes */
  calado?: (e: Entity) => "mudo" | "lento" | undefined;
  /** investida e salto curtos (nunca vale para chefe) */
  pesado?: (e: Entity) => boolean;
} = {};
