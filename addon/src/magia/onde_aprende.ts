/** Onde se aprende cada magia (feitiço, encantamento e milagre): a única fonte da verdade, derivada de SKILLS e FORCA_DE.
 *  Técnicas e Cinzas de Guerra ficam de fora (`ondeAprende` devolve undefined). */
import { SKILLS } from "../build/memory";
import { FORCA_DE } from "./forcas";
import { VEU } from "./veu_dados";

export type Onde = "suprema" | "mercador" | "milagre" | "academia";
/** passam de 10 de exigência, mas são a defesa básica de quem começa */
const BASICAS = ["barreira_arcana", "escudo_fe"];

export function ondeAprende(id: string): Onde | undefined {
  const m = SKILLS[id];
  if (!m || (m.school !== "feitico" && m.school !== "encantamento" && m.school !== "milagre" && m.school !== "cancao" && m.school !== "aprendiz")) return undefined;
  if (FORCA_DE[id] === "suprema") return "suprema";
  if (BASICAS.includes(id) || Math.max(0, ...Object.values(m.req).map((v) => v ?? 0)) <= 10) return "mercador";
  return m.school === "milagre" ? "milagre" : "academia";
}
export const magiasDe = (onde: Onde): string[] => Object.keys(SKILLS).filter((id) => ondeAprende(id) === onde);
/** as fortes que só a Academia ensina */
export const exclusiva = (id: string) => FORCA_DE[id] === "forte" && ondeAprende(id) === "academia";
/** pode sair num pergaminho sorteado; `comExclusivas` só na ala em ruínas da Academia. Supremas nunca */
export const saiEmPergaminho = (id: string, comExclusivas = false) => ondeAprende(id) !== "suprema" && (comExclusivas || !exclusiva(id));
/** em Penas Celestes, a mesma conta nas três lojas (sem o acréscimo das exclusivas, que é só da aula) */
export const precoDaMagia = (id: string) => (id === VEU.id ? VEU.preco : 15 + Math.max(0, Math.max(0, ...Object.values(SKILLS[id].req).map((v) => v ?? 0)) - 8) * 2);
export const precoDaAula = (id: string) => Math.round(precoDaMagia(id) * (exclusiva(id) ? 1.5 : 1));
