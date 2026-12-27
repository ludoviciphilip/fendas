/** Números do Véu de Aprendiz (magia/veu.ts). Sem dependências, para a maestria, a ficha e as lojas lerem. */
export const VEU = {
  id: "veu_aprendiz",
  /**
   * Dano que cada golpe segurado aguenta, igual em todos os níveis e sem escalar com nada.
   * ⚖ Teto: 3 × limite tem de ficar abaixo da Barreira Arcana mais fraca na maestria 5 (varinha, INT 12: ~15,4).
   */
  limite: 5,
  mana: 10,
  /** recarga em ticks; só conta depois que o véu cai */
  cd: 240,
  dura: 400,
  /** golpes do mesmo autor dentro deste intervalo são o mesmo ataque: dividem o limite de um golpe só */
  janela: 10,
  preco: 8,
  /** golpes segurados em cada nível de maestria (1 a 5) */
  golpes: [1, 1, 2, 2, 3],
};
export const golpesDoVeu = (nivel: number) => VEU.golpes[Math.max(1, Math.min(VEU.golpes.length, nivel)) - 1];
/** "segura 1 golpe", "segura 3 golpes" */
export const seguraTexto = (nivel: number) => {
  const n = golpesDoVeu(nivel);
  return `segura ${n} ${n === 1 ? "golpe" : "golpes"} de até ${VEU.limite} de dano`;
};
