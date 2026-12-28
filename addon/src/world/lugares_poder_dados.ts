// GERADO por art/vilas/lugares_poder.py: não editar à mão.
import type { Dominio } from "../magia/formas";

/** contrato com as regras: centro = center do SiteRecord; raio = onde o lugar age; guarda = onde o guardião fica em pé */
export const LUGARES_PODER: Record<string, { dominio: Dominio; raio: number; guarda: { dx: number; dy: number; dz: number } }> = {"lugar_fogo": {"dominio": "fogo", "raio": 14, "guarda": {"dx": 0, "dy": 0, "dz": -4}}, "lugar_gelo": {"dominio": "gelo", "raio": 14, "guarda": {"dx": 0, "dy": 0, "dz": -4}}, "lugar_raio": {"dominio": "raio", "raio": 14, "guarda": {"dx": 0, "dy": 0, "dz": -4}}, "lugar_sombra": {"dominio": "sombra", "raio": 14, "guarda": {"dx": 0, "dy": 0, "dz": 4}}};
