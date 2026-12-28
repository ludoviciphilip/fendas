/**
 * Curvas dos atributos (0.15.51). Sem dependências, para a ficha, as armas e os testes usarem a mesma conta.
 */

/** cada atributo vai até aqui; o nível não tem limite */
export const ATTR_MAX = 99;

/** rende bem até 20, metade até 40 e, dali até 99, 1 por cento por ponto (antes 0,4) */
export function curve(attr: number) {
  const p = Math.max(0, Math.min(attr, ATTR_MAX) - 1);
  return Math.min(p, 19) * 0.025 + Math.max(0, Math.min(p, 39) - 19) * 0.0125 + Math.max(0, p - 39) * 0.01;
}
/** armas: cada ponto até 20 vale 60% mais que nas magias; dali em diante, o mesmo (0.13.27) */
export const curvaArma = (attr: number) => curve(attr) + Math.min(Math.max(0, attr - 1), 19) * 0.015;
