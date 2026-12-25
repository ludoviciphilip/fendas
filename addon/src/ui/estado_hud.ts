import type { Player } from "@minecraft/server";

/** textos curtos que outros módulos acrescentam à linha da HUD (módulo à parte para não criar ciclo de imports) */
export const estadoHud: ((p: Player) => string)[] = [];
