/**
 * O que muda numa magia por causa de quem a lança (maestria, armadura completa). Sem dependências do resto do mod.
 * Cada módulo registra uma função em `ajustes` e multiplica os campos; `castSelected` e a conta da mana contínua leem o resultado.
 */
import type { Entity, Player } from "@minecraft/server";

export interface Ajuste {
  tempo: number;
  mana: number;
  poder: number;
  recarga: number;
}
export const ajustes: ((p: Player, id: string, a: Ajuste) => void)[] = [];
export function ajusteDe(p: Player, id: string): Ajuste {
  const a: Ajuste = { tempo: 1, mana: 1, poder: 1, recarga: 1 };
  for (const f of ajustes)
    try {
      f(p, id, a);
    } catch (e) {
      console.warn("[Fendas] ajuste de magia falhou", id, String(e));
    }
  return a;
}
/** quanto quem lança alarga a área das magias de forma (formas.ts) */
export const areaDaMagia: ((p: Player) => number)[] = [];
export const escalaArea = (p: Player) => areaDaMagia.reduce((a, f) => a * f(p), 1);
/** quanto o catalisador na mão alarga alcance, raio e largura de `id` (varinhas.ts preenche; favores.ts aplica) */
export const areaDoFoco: ((p: Player, id: string) => number)[] = [];
export const alargaFoco = (p: Player, id: string, v: number) => areaDoFoco.reduce((a, f) => a * f(p, id), v);
/** quanto a mana volta mais depressa (world/lugares_poder.ts) */
export const regenMana: ((p: Player) => number)[] = [];
export const fatorRegen = (p: Player) => regenMana.reduce((a, f) => a * f(p), 1);
/** linhas a mais nas Opções do Diário (ui/menu.ts) */
export const opcoesExtras: ((p: Player) => [string, () => void] | undefined)[] = [];
/** a magia saiu de verdade (depois da conjuração, com a mana paga) */
export const aoSoltar: ((p: Player, id: string) => void)[] = [];
export function soltou(p: Player, id: string) {
  for (const f of aoSoltar)
    try {
      f(p, id);
    } catch (e) {
      console.warn("[Fendas] fim de magia falhou", id, String(e));
    }
}
/** um golpe ia desfazer a magia: quem devolve true segura (só é chamado quando há magia a perder) */
export const seguraMagia: ((p: Player) => boolean)[] = [];

/** quem lança muda a duração dos estados ruins que causa e a velocidade dos projéteis (varinhas.ts preenche) */
export const duraRuim: ((fonte: Entity | undefined) => number)[] = [];
export const velProjetil: ((dono: Entity | undefined) => number)[] = [];
export const esticaRuim = (fonte: Entity | undefined, ticks: number) => Math.round(duraRuim.reduce((a, f) => a * f(fonte), ticks));
export const fatorProjetil = (dono: Entity | undefined) => velProjetil.reduce((a, f) => a * f(dono), 1);
