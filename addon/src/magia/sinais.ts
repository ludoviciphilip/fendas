/**
 * Sinal de conjuração de cada domínio: nasce na mão enquanto junta e estoura quando a magia sai (art/vfx/magia_sinais.py).
 * Magia nova: ponha o id em `SINAL_DE` (ou chame `registraSinal`).
 */
import { Dimension, Entity, Vector3 } from "@minecraft/server";
import { vfx } from "../core/vfx";

/** a ordem entra no número de `fendas:conj` (scripts/gen_aura.py lê esta lista): só acrescentar no fim */
export const SINAIS = [
  "fogo", "gelo", "raio", "agua", "realidade", "luz", "sombra", "bencao", "maldicao", "necromancia", "tempo", "vida", "ilusao", "transmutacao", "adivinhacao",
] as const;
export type Sinal = (typeof SINAIS)[number];

export const SINAL_DE: Record<string, Sinal> = {
  labareda: "fogo", muralha_chamas: "fogo", brasa: "fogo", meteoro: "fogo", fogo_fatuo: "fogo", sapo_brejo: "maldicao", nuvem_estimacao: "agua", constelacao: "luz", sombra_desobediente: "sombra", sementes_travessas: "vida", livro_faminto: "transmutacao",
  lanca_gelo: "gelo", prisao_gelo: "gelo", trilha_gelo: "gelo",
  raio_saltador: "raio", lanca_raios: "raio", tempestade: "raio",
  rajada_fogo: "fogo", jato_glacial: "gelo", corrente_raios: "raio", mare: "agua",
  jato_dagua: "agua", bolha: "agua", chuva_mansa: "agua",
  ponte_mana: "realidade", mao_mana: "realidade", flutuar: "realidade", voar: "realidade", orbe: "realidade", teleporte: "realidade", explosao_arcana: "realidade",
  lanca_solar: "luz", espelho_luz: "luz", farol: "luz", julgamento: "luz", fogo_juizo: "luz", punho_fe: "luz",
  garra_sombra: "sombra", manto_sombra: "sombra", poco_sombra: "sombra", lua_viuva: "sombra",
  luz: "bencao", escudo_fe: "bencao", bencao_forca: "bencao", bencao_amparo: "bencao", bencao_vigilia: "bencao",
  maldicao: "maldicao", maldicao_peso: "maldicao", maldicao_silencio: "maldicao", maldicao_elo: "maldicao",
  dreno: "necromancia", erguer_ossos: "necromancia", osso_guardiao: "necromancia", ultimo_suspiro: "necromancia",
  tempo_lento: "tempo", retroceder: "tempo", apressar: "tempo",
  sarca: "vida", bosque: "vida", laco_espinhos: "vida", raizes_vivas: "vida", dom_vida: "vida", florescer: "vida",
  miragens: "ilusao", veu_esquecido: "ilusao", pavor: "ilusao", encanto_feerico: "ilusao",
  pele_pedra: "transmutacao", trocar_material: "transmutacao", arma_mudada: "transmutacao",
  estrondo: "raio", grande_final: "raio", marcha_trovao: "bencao", canto_abrigo: "bencao", coro_hipnotico: "ilusao", acalanto: "ilusao",
  marca_destino: "adivinhacao", fio_destino: "adivinhacao", olho_distante: "adivinhacao", ler_inimigo: "adivinhacao",
};
export const registraSinal = (id: string, s: Sinal) => void (SINAL_DE[id] = s);
export const sinalDe = (id: string): Sinal => SINAL_DE[id] ?? "realidade";

export const juntaSinal = (dim: Dimension, pos: Vector3, dir: Vector3, s: Sinal): Entity | undefined => vfx(dim, `mg_sinal_${s}`, pos, dir);
export const soltaSinal = (dim: Dimension, pos: Vector3, dir: Vector3, s: Sinal, tam?: number): Entity | undefined => vfx(dim, `mg_solta_${s}`, pos, dir, { tam });
