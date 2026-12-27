// Falas das Três Irmãs: curtas, de clima. Nada aqui diz o que fazer nem o que vem.
import type { Qual } from "./irmas_golpes";

export const NOMES: Record<Qual, string> = { hag: "Carminda", triste: "Dalvina", maj: "Belmira" };
export const COR: Record<Qual, string> = { hag: "§2", triste: "§9", maj: "§a" };

export const CHEGADA: [Qual, string][] = [
  ["hag", "Entra, meu bem. A sopa ainda está quente."],
  ["triste", "Eu avisei que ia chover."],
  ["maj", "Levantem, as duas. Temos visita."],
];
export const BREJO = "Você sujou o meu xale...";

/** quem fica responde a quem caiu */
export const LUTO: Record<string, string> = {
  "triste>hag": "Carminda... você nunca soube dormir cedo.",
  "maj>hag": "Velha teimosa. Deixe o resto comigo.",
  "hag>triste": "E quem vai chorar por mim agora, menina?",
  "maj>triste": "Apagaram a sua lanterna. Eu acendo.",
  "hag>maj": "Mandona até o fim. Já arrumo a sua coroa.",
  "triste>maj": "Você prometeu que eu iria primeiro.",
};
/** a última palavra, conforme a ordem em que caíram */
export const FINAIS: Record<string, string> = {
  "hag,triste,maj": "Três pedras e um fogo. Era só isso que eu queria guardar.",
  "triste,hag,maj": "Briguei com as duas a vida inteira. Que silêncio feio.",
  "hag,maj,triste": "Agora ninguém me manda parar de chorar.",
  "maj,hag,triste": "Guardem o meu lugar. Eu não demoro.",
  "triste,maj,hag": "Cubram as meninas, que vai esfriar... Ah. Sou eu que cubro.",
  "maj,triste,hag": "Vou pôr três pratos na mesa. Alguém há de voltar.",
};
export const SOZINHA: Record<Qual, string> = {
  hag: "§7Só restou um prato na mesa.",
  triste: "§7A lanterna treme, mas não apaga.",
  maj: "§7A coroa pesa por três.",
};
