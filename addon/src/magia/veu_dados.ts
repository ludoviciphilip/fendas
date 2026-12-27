/** Números do Véu de Aprendiz (magia/veu.ts). Sem dependências, para a maestria, a ficha e as lojas lerem. */
export const VEU = {
  id: "veu_aprendiz",
  mana: 10,
  /** recarga em ticks; só conta depois que o véu cai */
  cd: 240,
  dura: 400,
  /** golpes do mesmo autor dentro deste intervalo são o mesmo ataque: gastam um golpe só (a reserva, todos gastam) */
  janela: 10,
  preco: 8,
  /** golpes segurados em cada nível de maestria (1 a 5) */
  golpes: [1, 1, 2, 2, 3],
  /**
   * Dano que o véu inteiro aguenta em cada nível, somando os golpes; não escala com catalisador nem sobrecarga.
   * ⚖ Teto: abaixo da Barreira Arcana mais fraca na mesma maestria (varinha, INT 12: ~12,4 / 13,9 / 15,4).
   */
  reserva: [10, 10, 12, 12, 14],
};
const noNivel = (l: number[], n: number) => l[Math.max(1, Math.min(l.length, n)) - 1];
export const golpesDoVeu = (nivel: number) => noNivel(VEU.golpes, nivel);
export const reservaDoVeu = (nivel: number) => noNivel(VEU.reserva, nivel);
/** "segura 1 golpe, até 10 de dano", "segura 3 golpes, até 14 de dano somados" */
export const seguraTexto = (nivel: number) => {
  const n = golpesDoVeu(nivel);
  return `segura ${n} ${n === 1 ? "golpe" : "golpes"}, até ${reservaDoVeu(nivel)} de dano${n === 1 ? "" : " somados"}`;
};
