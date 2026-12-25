import type { Player } from "@minecraft/server";

/** Estado mínimo da aula, sem dependências. Vive só na memória: reinício do servidor acaba com todo uso temporário. */
export const emAula = new Map<string, string>(); // id do jogador -> magia emprestada
/** bonecos da aula e ecos da prova: a zona pacífica da Academia não os apaga */
export const TAG_ALVO = "fendas_aula_alvo";
export const TAG_PROVA = "fendas_prova";
/** magias que saem sem o ritual de conjuração (domínio Realidade) também contam na aula */
export const saiuSemConjurar: { f?: (p: Player, id: string) => void } = {};
