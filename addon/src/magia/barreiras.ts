/**
 * Barreiras que comem o dano antes de ele chegar à vida. Sem dependências do resto do mod, para qualquer módulo importar.
 *
 * `registraBarreira(id, (p, dano) => sobra)`: chamada dentro do beforeEvent de dano (só contas; mexer no mundo vai em
 * `system.run`), depois de todas as reduções. Devolve o dano que sobra; devolva `dano` quando não houver barreira em `p`.
 * Sobrando 0, o golpe é cancelado e a conjuração de `p` continua.
 *
 * `absorveu(p)`: para proteção que não passa por aqui (cancela ou compensa o golpe por conta própria) avisar que ele
 * não chegou ao corpo: a magia em conjuração ou contínua não é desfeita por ele.
 */
import { Player, system } from "@minecraft/server";

/** o que causou o golpe; quem não liga para isso ignora */
export interface Golpe {
  causa: string;
  autor?: string;
}
export type Barreira = (p: Player, dano: number, golpe?: Golpe) => number;
const barreiras = new Map<string, Barreira>();
export const registraBarreira = (id: string, fn: Barreira) => void barreiras.set(id, fn);

const seguros = new Map<string, number>();
export const absorveu = (p: Player) => void seguros.set(p.id, system.currentTick);
export const golpeAbsorvido = (p: Player) => system.currentTick - (seguros.get(p.id) ?? -9) <= 0;

/** as barreiras das magias não se acumulam: cada uma diz como sai, e a nova manda as outras embora */
const saidas = new Map<string, (p: Player) => void>();
export const aoTrocarBarreira = (id: string, sai: (p: Player) => void) => void saidas.set(id, sai);
export function trocaBarreira(p: Player, nova: string) {
  for (const [id, sai] of saidas) if (id !== nova) sai(p);
}

/** uma barreira de magia estourou sob golpe, em quem estava protegido por ela */
export const aoQuebrar: ((p: Player) => void)[] = [];
export const quebrou = (p: Player) => aoQuebrar.forEach((f) => f(p));

export function passaBarreiras(p: Player, dano: number, golpe?: Golpe): number {
  let sobra = dano;
  for (const [id, fn] of barreiras) {
    if (sobra <= 0) break;
    try {
      sobra = Math.max(0, Math.min(sobra, fn(p, sobra, golpe)));
    } catch (e) {
      console.warn("[Fendas] barreira falhou", id, String(e));
    }
  }
  if (dano > 0 && sobra <= 0) absorveu(p);
  return sobra;
}
