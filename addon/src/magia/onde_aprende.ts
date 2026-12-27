/** Onde se aprende cada magia (feitiço, encantamento e milagre): a única fonte da verdade, derivada de SKILLS e FORCA_DE.
 *  Com a chave do registro (build/fontes.ts) desligada vale a regra antiga, em que técnicas e Cinzas ficam de fora
 *  (`ondeAprende` devolve undefined). Ligada, tudo sai do registro. */
import { SKILLS } from "../build/memory";
import { CONQUISTA, FONTE } from "../build/fontes";
import { FORCA_DE } from "./forcas";
import { VEU } from "./veu_dados";

export type Onde = "suprema" | "mercador" | "milagre" | "academia" | "missao";
/** passam de 10 de exigência, mas são a defesa básica de quem começa */
const BASICAS = ["barreira_arcana", "escudo_fe"];

const magica = (id: string) => ["feitico", "encantamento", "milagre", "cancao", "aprendiz"].includes(SKILLS[id]?.school ?? "");

export function ondeAprende(id: string): Onde | undefined {
  return CONQUISTA.ligada ? doRegistro(id) : antiga(id);
}
function doRegistro(id: string): Onde | undefined {
  const d = FONTE[id]?.destino;
  if (!d) return undefined;
  if (d === "mercador") return "mercador";
  if (!magica(id)) return "missao";
  if (FORCA_DE[id] === "suprema") return "suprema";
  return d === "academia" ? "academia" : d === "abadia" ? "milagre" : "missao";
}
function antiga(id: string): Onde | undefined {
  const m = SKILLS[id];
  if (!m || !magica(id)) return undefined;
  if (FORCA_DE[id] === "suprema") return "suprema";
  if (BASICAS.includes(id) || Math.max(0, ...Object.values(m.req).map((v) => v ?? 0)) <= 10) return "mercador";
  return m.school === "milagre" ? "milagre" : "academia";
}
export const magiasDe = (onde: Onde): string[] => Object.keys(SKILLS).filter((id) => ondeAprende(id) === onde);
/** as fortes que só a Academia ensina */
export const exclusiva = (id: string) => FORCA_DE[id] === "forte" && ondeAprende(id) === "academia";
/** pode sair num pergaminho sorteado; `comExclusivas` só na ala em ruínas da Academia. Supremas nunca.
 *  Com a chave ligada manda o registro: nem forte, nem suprema, nem prêmio certo de chefe, em lugar nenhum */
export const saiEmPergaminho = (id: string, comExclusivas = false) =>
  CONQUISTA.ligada ? !!FONTE[id]?.sorteio : ondeAprende(id) !== "suprema" && (comExclusivas || !exclusiva(id));
/** em Penas Celestes, a mesma conta nas três lojas (sem o acréscimo das exclusivas, que é só da aula) */
export const precoDaMagia = (id: string) =>
  (CONQUISTA.ligada ? FONTE[id]?.preco : undefined) ??
  (id === VEU.id ? VEU.preco : 15 + Math.max(0, Math.max(0, ...Object.values(SKILLS[id].req).map((v) => v ?? 0)) - 8) * 2);
export const precoDaAula = (id: string) => Math.round(precoDaMagia(id) * (exclusiva(id) ? 1.5 : 1));
