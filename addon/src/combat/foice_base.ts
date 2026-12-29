/** Foice (0.16.2): o pouco que vários módulos precisam saber dela. Não importa nada do jogo, para nunca entrar em ciclo. */

/** as foices que têm modelo, e portanto aparência própria voando (scripts/gen_foice_voa.py gera uma entidade para cada) */
export const FOICES = ["foice_madeira", "foice_pedra", "foice_cobre", "foice_ferro", "foice_ouro", "foice_diamante", "foice_netherite", "colheita_estrelas", "ultimo_sineiro", "ceifa_inverno"];
/** quanto a foice que voa dura no máximo, em ticks */
export const VOA_DURA = 110;

/** quem arremessou a foice e ainda não a tem de volta: não ataca nem usa técnica (classes/foice.ts) */
export const foiceFora = new Set<string>();
export const semFoice = (p: { id: string }) => foiceFora.has(p.id);
