/** Pergaminhos sorteados (baús das vilas) e o conserto dos que saíram em branco até a 0.13.2. */
import { ItemStack, Player } from "@minecraft/server";
import { ABILITIES } from "../classes/abilities";
import { getData } from "../core/data";
import { SKILLS, makeScroll, migrate, missingReq, scrollSkill } from "./memory";
import type { School } from "./scaling";
import { saiEmPergaminho } from "../magia/onde_aprende";

const ensinaveis = (escola?: School) => Object.keys(SKILLS).filter((id) => !SKILLS[id].art && ABILITIES.get(id) && saiEmPergaminho(id) && (!escola || SKILLS[id].school === escola));

/** rnd: 0..1 */
export function pergaminhoSorteado(rnd: () => number, escola?: School): ItemStack {
  const ids = ensinaveis(escola);
  const id = ids[Math.min(ids.length - 1, Math.floor(rnd() * ids.length))];
  return makeScroll(id, ABILITIES.get(id)!.name);
}

/** Habilidade do pergaminho; em branco, sorteia uma que o jogador não conhece (de preferência que já possa usar). */
export function habilidadeDoPergaminho(p: Player, it: ItemStack | undefined): string | undefined {
  const id = scrollSkill(it);
  if (id || it?.typeId !== "fendas:pergaminho") return id;
  migrate(p);
  const novas = ensinaveis().filter((s) => !getData(p).learned!.includes(s));
  const prontas = novas.filter((s) => !missingReq(p, s).length);
  const de = prontas.length ? prontas : novas;
  return de[Math.floor(Math.random() * de.length)];
}
