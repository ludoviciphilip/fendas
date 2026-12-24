/**
 * PROVISÓRIO: só o contrato de docs/PODERES.md, para compilar as raças desta worktree.
 * Na junção, DESCARTAR este arquivo e ficar com o da equipe da base comum.
 */
import { Player } from "@minecraft/server";
import { ABILITIES, Ability } from "../classes/abilities";

export interface Poder extends Ability {
  raca: string;
  ordem: 1 | 2 | 3 | 4 | 5;
  provacao?: string;
}

const tabela = new Map<string, Poder[]>();
const liberados = new Set<string>();

export function poder(d: Poder): void {
  const p = { ...d, racial: true };
  ABILITIES.set(d.id, p);
  const lista = tabela.get(d.raca) ?? [];
  lista.push(p);
  lista.sort((a, b) => a.ordem - b.ordem);
  tabela.set(d.raca, lista);
}
export function poderesDe(raca: string): Poder[] {
  return tabela.get(raca) ?? [];
}
export function liberado(p: Player, id: string): boolean {
  return liberados.has(p.id + ":" + id);
}
export function libera(p: Player, id: string): void {
  liberados.add(p.id + ":" + id);
}
export function falta(p: Player, id: string): string | undefined {
  return liberado(p, id) ? undefined : "Ainda não liberado.";
}
