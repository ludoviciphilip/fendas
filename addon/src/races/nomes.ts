// Nomes que combinam com o modelo de cada NPC (povo x papel). Forjados não têm gênero: usam a lista inteira.
import { hashStr } from "../core/util";
import { RACE_BY_ID } from "./defs";

type G = "m" | "f";
/** papel visual 0-5: mercador, mestre, missões, morador A, morador B, guarda */
const PAPEIS: Record<string, string> = { herdeiro: "mfmfmm", shadar: "fmmffm", mudapele: "mfffmf", feerico: "ffffmm", ventano: "mmffmf" };
const F = new Set([
  "Rosa", "Clara", "Inês", "Benedita", "Leonor",
  "Vaelith", "Sereth", "Nyxara", "Zyrrin", "Thessaly",
  "Ysha", "Garrafunda", "Tsuli", "Kiva", "Ossa",
  "Pervinca", "Orvalhina", "Sálvia-que-Ri", "Fiandeira", "Brisélia", "Nenúfar",
  "Soraya", "Isaura", "Halina",
]);
export const generoDe = (raca: string, papel: number): G | undefined => PAPEIS[raca]?.[papel] as G | undefined;
export function nomesPara(raca: string, papel: number): string[] {
  const g = generoDe(raca, papel);
  const todos = RACE_BY_ID.get(raca)!.names.filter((n) => n !== "Oráculo Ventana"); // esse é o do Santuário
  return g ? todos.filter((n) => F.has(n) === (g === "f")) : todos;
}
/** nome fixo para a semente, sem repetir os já usados quando dá */
export function nomePara(raca: string, papel: number, semente: string, usados: string[]): string {
  const L = nomesPara(raca, papel);
  const livres = L.filter((n) => !usados.includes(n));
  const de = livres.length ? livres : L;
  return de[hashStr(semente) % de.length];
}
