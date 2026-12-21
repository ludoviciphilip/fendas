/**
 * Zona de teste, longe de onde Luis/a galera joga (QA do playtest 0.11: sims geravam
 * vilas/dungeons/inimigos de teste a poucos milhares de blocos do spawn do mundo, dentro
 * do alcance de exploração normal — resultado foi o "platô laranja com todas as vilas
 * empilhadas" perto do spawn). Todo sim world-based (simvila, simvila2, simdungeon,
 * siminimigos, simquests, testadmin...) deve somar este offset às suas coordenadas-base
 * em vez de usar coordenadas cruas pertinho da origem.
 */
export const TEST_ZONE_X = 60000;
export const TEST_ZONE_Z = 60000;
