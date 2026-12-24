/** ui/menu.ts abre a página sem importar magia/familiares.ts, que fecharia um ciclo de módulos. */
import type { Player } from "@minecraft/server";

export const paginaFamiliares: { abre?: (p: Player) => Promise<void> } = {};
