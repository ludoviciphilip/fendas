import type { Entity, Player } from "@minecraft/server";

/** Estado mínimo da aula, sem dependências. Vive só na memória: reinício do servidor acaba com todo uso temporário. */
export const emAula = new Map<string, string>(); // id do jogador -> magia emprestada
/** bonecos da aula e ecos da prova: a zona pacífica da Academia não os apaga */
export const TAG_ALVO = "fendas_aula_alvo";
// nome próprio: "fendas_prova" é das provações dos povos, que apagam tudo o que tem essa marca sem dono
export const TAG_PROVA = "fendas_acad_eco";
/** quem o Dom da Vida pode curar numa aula, quando não há amigo ferido */
export const feridoNaAula: { f?: (p: Player) => Entity | undefined } = {};
/** magias que saem sem o ritual de conjuração (domínio Realidade) também contam na aula */
export const saiuSemConjurar: { f?: (p: Player, id: string) => void } = {};
