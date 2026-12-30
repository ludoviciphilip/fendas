// v0.11.8: a barra de chefe nativa (minecraft:boss) mostra o nome que o SERVIDOR envia.
// O BDS não lê o .lang do pacote de recursos, então chefes sem nameTag apareciam como "Unknown".
// Solução: todo chefe/mini-chefe recebe nameTag ao nascer (mesmo nome do .lang).
import { Entity, system, world } from "@minecraft/server";
import { DIM_ARQ } from "../core/util";

export const BOSS_NAMES: Record<string, string> = {
  "fendas:capitao_bandido": "§6Capitão Bandido",
  "fendas:cleriga_corrompida": "§5Clériga Corrompida",
  "fendas:devorador_selva": "§2Devorador da Selva",
  "fendas:guardiao_gelo": "§bGuardião de Gelo",
  "fendas:experimento": "§3O Experimento",
  "fendas:reitor": "§5O Reitor",
  "fendas:ator": "§6O Último Ator",
  "fendas:irma_hag": "§2Carminda",
  "fendas:irma_hag_brejo": "§2Carminda do Brejo",
  "fendas:irma_majestosa": "§aBelmira",
  "fendas:irma_triste": "§9Dalvina",
  "fendas:matriarca_ninho": "§eMatriarca do Ninho",
  "fendas:rainha_mel_cristal": "§6Rainha de Mel-Cristal",
  "fendas:rei_sitiado": "§cO Rei Sitiado",
  "fendas:vagoneta_devoradora": "§7Vagoneta Devoradora",
};

function nameBoss(e: Entity) {
  const n = BOSS_NAMES[e.typeId];
  if (!n) return;
  try {
    if (e.isValid && !e.nameTag) e.nameTag = n;
  } catch {}
}

export function startBossNames() {
  world.afterEvents.entitySpawn.subscribe((ev) => nameBoss(ev.entity));
  world.afterEvents.entityLoad.subscribe((ev) => nameBoss(ev.entity));
  // chefes que já existiam antes desta versão
  system.runTimeout(() => {
    for (const d of ["overworld", "nether", "the_end", DIM_ARQ]) {
      try {
        for (const e of world.getDimension(d).getEntities({ families: ["fendas_miniboss"] })) nameBoss(e);
        for (const e of world.getDimension(d).getEntities({ families: ["fendas_boss"] })) nameBoss(e);
      } catch {}
    }
  }, 40);
}
