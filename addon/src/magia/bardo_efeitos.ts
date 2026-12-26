/**
 * Efeitos do Bardo, num só lugar. Os nomes mg_* são os que a arte cria em art/vfx (entram em VFX_DURA quando
 * gerados); até lá sai um efeito que já existe.
 */
import { Dimension, Vector3 } from "@minecraft/server";
import { Vfx, vfx } from "../core/vfx";
import { VFX_DURA } from "../core/vfx_dados";
import { liga } from "./efeitos";

const RESERVA = {
  mg_acorde: "corte_ouro",
  mg_onda_tambor: "onda_ouro",
  mg_sino: "sino",
  mg_corda: "mg_raio_liga",
  mg_pauta: "mg_hino_canta",
} as const;
export type EfeitoBardo = keyof typeof RESERVA;
/** o nome da arte, se já existe; senão a reserva */
export const efeitoDoBardo = (nome: EfeitoBardo): Vfx => (nome in VFX_DURA ? nome : RESERVA[nome]) as Vfx;

export const tocaEfeito = (dim: Dimension, nome: EfeitoBardo, pos: Vector3, dir: Vector3, tam?: number) => void vfx(dim, efeitoDoBardo(nome), pos, dir, { tam });
export const corda = (dim: Dimension, de: Vector3, ate: Vector3) => void liga(dim, efeitoDoBardo("mg_corda"), de, ate);
