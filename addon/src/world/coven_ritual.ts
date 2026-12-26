// Noite de ritual do coven: calculada pela lua e pela hora, sem gravar nada.
import { world } from "@minecraft/server";

export const NOME_COVEN = "Coven das Três Pedras";
/** fases da lua com ritual: 0 = cheia, 4 = nova */
export const FASES_DE_RITUAL = [0, 4];
/** começo e fim da noite, na hora do jogo (0 = nascer do sol) */
export const NOITE = [13000, 23000];
/** botão de teste: finge noite de ritual até desligar ou o mundo reabrir */
export const ritualFingido = { ligado: false };

export const ritualEm = (hora: number, fase: number) => hora >= NOITE[0] && hora < NOITE[1] && FASES_DE_RITUAL.includes(fase);
export const noiteDeRitual = () => ritualFingido.ligado || ritualEm(world.getTimeOfDay(), world.getMoonPhase());
