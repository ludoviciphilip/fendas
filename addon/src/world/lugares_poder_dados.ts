// PROVISÓRIO (contrato de feat/v1547_lugares): na junção vale o arquivo da equipe das estruturas.
import type { Dominio } from "../magia/formas";

/** por tipo de estrutura: elemento, raio do efeito e onde o guardião fica, a partir do centro do sítio */
export const LUGARES_PODER: Record<string, { dominio: Dominio; raio: number; guarda: { dx: number; dy: number; dz: number } }> = {
  lugar_fogo: { dominio: "fogo", raio: 14, guarda: { dx: 0, dy: 0, dz: 4 } },
  lugar_gelo: { dominio: "gelo", raio: 14, guarda: { dx: 0, dy: 0, dz: 4 } },
  lugar_raio: { dominio: "raio", raio: 14, guarda: { dx: 0, dy: 0, dz: 4 } },
  lugar_sombra: { dominio: "sombra", raio: 14, guarda: { dx: 0, dy: 0, dz: 4 } },
};
