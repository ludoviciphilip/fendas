/**
 * Presságio (0.15.51): força e duração de maldições, venenos e outros efeitos ao longo do tempo, força de invocações e
 * familiares, um pouco de sorte no item raro e o gancho dos artefatos de sorte (que vêm depois). Com 1 ponto, nada muda.
 */
import { Entity, Player } from "@minecraft/server";
import { getData } from "../core/data";
import { duraRuim } from "../magia/ajustes";
import { total } from "./state";

/** magias do tema: nelas Intelecto e Fé do catalisador valem no mínimo o Presságio, e o requisito é o dele */
export const DE_PRESSAGIO = new Set([
  "maldicao", "fogo_fatuo", "maldicao_peso", "maldicao_silencio", "maldicao_elo", "dreno", "sentenca", "lamento", "marca_destino",
  "erguer_ossos", "osso_guardiao", "ultimo_suspiro",
]);

const pontos = (p: Player) => Math.max(0, total(getData(p), "pre") - 1);
/** dano de efeito ao longo do tempo e de invocação: +0,8% por ponto até 40, +0,4% depois (até 1,55) */
export const forcaDeEfeito = (p: Player) => {
  const n = pontos(p);
  return 1 + Math.min(n, 39) * 0.008 + Math.max(0, n - 39) * 0.004;
};
/** quanto os estados ruins duram: +0,5% por ponto, até 1,4 */
export const duracaoDeEfeito = (p: Player) => 1 + Math.min(0.4, pontos(p) * 0.005);
/** chance de item raro: multiplica a de quem recebe (até 1,25), nunca soma entre o grupo. Artefatos de sorte entram aqui */
export const sorteExtra: ((p: Player) => number)[] = [];
export const SORTE_TETO = 0.25;
export const sorteDe = (p: Player) => 1 + Math.min(SORTE_TETO, sorteExtra.reduce((s, f) => s + f(p), pontos(p) * 0.0025));
/** raro = menos de metade das vezes; o que cai quase sempre não muda */
export const chanceRara = (p: Player, chance: number) => (chance < 0.5 ? chance * sorteDe(p) : chance);

duraRuim.push((fonte?: Entity) => (fonte?.typeId === "minecraft:player" ? duracaoDeEfeito(fonte as Player) : 1));
