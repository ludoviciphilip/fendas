// Pistas que o jogador descobriu. Só guarda ids; o texto fica em ui/diario.ts. Quem está perto descobre junto.
import { Player } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { msg, sound } from "../core/util";

/** em que aba do Diário a pista aparece */
const abaDe = (id: string) => (id.includes("seis") ? "Gente da estrada" : id.startsWith("ceu:") ? "O que dizem do céu" : id.startsWith("lugar:") ? "Lugares" : id.startsWith("sonho:") ? "Sonhos" : "");
/** true se era novidade */
export function aprende(p: Player, id: string, nome?: string): boolean {
  const d = getData(p);
  if ((d.pistas ??= []).includes(id)) return false;
  d.pistas.push(id);
  (d.pistasNovas ??= []).push(id);
  markDirty(p);
  msg(p, `§6✦ §7Uma estrela nova no Diário${nome ? `: §f${nome}` : ""}§7${abaDe(id) ? `, em §f${abaDe(id)}` : ""}§7.`);
  sound(p.dimension, "random.orb", p.location, 0.4, 0.7);
  return true;
}
export function aprendemJuntos(p: Player, id: string, nome?: string, raio = 16) {
  for (const q of p.dimension.getPlayers({ location: p.location, maxDistance: raio })) aprende(q, id, nome);
  aprende(p, id, nome);
}
export const sabe = (p: Player, id: string) => !!getData(p).pistas?.includes(id);
export const novidade = (p: Player, id: string) => !!getData(p).pistasNovas?.includes(id);
export function leu(p: Player, id: string) {
  const d = getData(p);
  if (!d.pistasNovas?.includes(id)) return;
  d.pistasNovas = d.pistasNovas.filter((q) => q !== id);
  markDirty(p);
}
/** qual estrela da aba "O céu" cada boato dos nômades acende (dois boatos falam da mesma coisa) */
export const PISTA_DO_BOATO = ["estrela", "rachaduras", "mapa", "trovao", "desenho", "sonhadores", "mapa", "passaros"];
export const NOME_PISTA: Record<string, string> = {
  estrela: "A estrela que piscou",
  rachaduras: "Rachaduras douradas",
  mapa: "O que falta no mapa",
  trovao: "Entre dois trovões",
  desenho: "O desenho da criança",
  sonhadores: "Três sonhadores",
  passaros: "A volta dos pássaros",
};
/** ouviu o boato `i` de um nômade */
export function ouviuBoato(p: Player, i: number) {
  const id = PISTA_DO_BOATO[i];
  if (!id) return;
  aprendemJuntos(p, "ceu:" + id, NOME_PISTA[id]);
  for (const q of p.dimension.getPlayers({ location: p.location, maxDistance: 16 })) {
    const d = getData(q);
    if (!(d.pistas ??= []).includes("boato:" + i)) d.pistas.push("boato:" + i), markDirty(q);
  }
}
