// GERADO por art/vilas/casas_bruxa.py: não editar à mão.
/** ponto relativo ao canto da peça; dy = camada do desenho (na = o chão natural) */
export interface Ponto { dx: number; dy: number; dz: number }
export interface Caixa { x0: number; y0: number; z0: number; x1: number; y1: number; z1: number }
export interface Planta { tamanho: number[]; entrada: Ponto; porta: Ponto; moradora: Ponto; caldeirao: Ponto; fumaca: Ponto; nevoa: Ponto; dentro: Caixa }
export const NA = 2;
export const CENTRO = 15;
export const PLANTAS: Record<"torta" | "toco" | "palafita", Planta> = {"torta":{"tamanho":[31,32,31],"entrada":{"dx":15,"dy":3,"dz":3},"porta":{"dx":15,"dy":3,"dz":11},"moradora":{"dx":16,"dy":3,"dz":17},"caldeirao":{"dx":17,"dy":3,"dz":17},"fumaca":{"dx":6,"dy":24,"dz":17},"nevoa":{"dx":15,"dy":3,"dz":5},"dentro":{"x0":11,"y0":3,"z0":12,"x1":19,"y1":6,"z1":20}},"toco":{"tamanho":[31,32,31],"entrada":{"dx":14,"dy":3,"dz":2},"porta":{"dx":14,"dy":6,"dz":10},"moradora":{"dx":16,"dy":6,"dz":19},"caldeirao":{"dx":17,"dy":6,"dz":19},"fumaca":{"dx":15,"dy":24,"dz":17},"nevoa":{"dx":15,"dy":3,"dz":4},"dentro":{"x0":10,"y0":6,"z0":11,"x1":20,"y1":10,"z1":22}},"palafita":{"tamanho":[31,32,31],"entrada":{"dx":12,"dy":3,"dz":1},"porta":{"dx":15,"dy":11,"dz":14},"moradora":{"dx":17,"dy":11,"dz":20},"caldeirao":{"dx":18,"dy":11,"dz":20},"fumaca":{"dx":20,"dy":27,"dz":21},"nevoa":{"dx":12,"dy":3,"dz":3},"dentro":{"x0":11,"y0":11,"z0":15,"x1":19,"y1":14,"z1":22}}};
