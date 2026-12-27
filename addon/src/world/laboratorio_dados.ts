/**
 * Marcos da arena do Experimento, num lugar só. PROVISÓRIO: arena plana, poças e cristais sintéticos. Quando a estrutura
 * do laboratório existir, troque só os valores daqui pelos do _marcos.json dela (a luta não lê mais nada).
 * Pontos relativos ao centro; y = 0 é o piso em que se pisa.
 */
export interface Marco {
  dx: number;
  dz: number;
  /** altura acima do piso, se o marco não estiver no chão */
  dy?: number;
}
export type Elemento = "fogo" | "gelo" | "raio";

export const LABORATORIO: {
  /** meio lado do piso livre: 15 = 31 x 31 */
  meio: number;
  altura: number;
  /** o tanque gigante, de onde ele sai */
  tanque: Marco;
  alavanca: Marco;
  pocas: Record<Elemento, Marco>;
  cristais: Record<Elemento, Marco>;
  coberturas: (Marco & { raio: number })[];
} = {
  meio: 15,
  altura: 12,
  tanque: { dx: 0, dz: 11 },
  alavanca: { dx: 0, dz: -12, dy: 1 },
  pocas: { fogo: { dx: -12, dz: 0 }, gelo: { dx: 12, dz: 0 }, raio: { dx: 0, dz: 12 } },
  cristais: { gelo: { dx: -11, dz: -10 }, fogo: { dx: 11, dz: -10 }, raio: { dx: 11, dz: 10 } },
  coberturas: [
    { dx: -6, dz: -5, raio: 1.2 },
    { dx: 6, dz: -5, raio: 1.2 },
    { dx: -6, dz: 6, raio: 1.2 },
    { dx: 6, dz: 6, raio: 1.2 },
  ],
};
