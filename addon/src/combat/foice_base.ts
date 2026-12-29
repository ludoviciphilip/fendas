/** Foice (0.16.2): o pouco que vários módulos precisam saber dela. Não importa nada do jogo, para nunca entrar em ciclo. */

/**
 * A geometria da equipe dos modelos ainda não chegou: até lá, o rastro, o corte no cenário e a faixa medem toda foice sem
 * medida própria pela Ceifadora do Inverno. Quando gen_armas.py ganhar as foices, MEDIDA já traz o número certo de cada uma.
 */
export const MOLDE_DA_MEDIDA = "fendas:ceifa_inverno";
export const ehFoice = (id: string | undefined) => !!id && (id.startsWith("fendas:foice_") || id === MOLDE_DA_MEDIDA || id === "fendas:colheita_estrelas" || id === "fendas:ultimo_sineiro");

/** quem arremessou a foice e ainda não a tem de volta: não ataca nem usa técnica (classes/foice.ts) */
export const foiceFora = new Set<string>();
export const semFoice = (p: { id: string }) => foiceFora.has(p.id);
