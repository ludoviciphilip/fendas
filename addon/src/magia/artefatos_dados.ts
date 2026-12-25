/**
 * Os quatro artefatos flutuantes: quem são, quanto custam e de qual chefe vêm (as regras ficam em artefatos.ts).
 * Sem dependência das regras de luta: a loja e o salão do chefe importam daqui sem fechar ciclo.
 */
import { ItemStack, Player } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { log, msg } from "../core/util";

export type ElementoArtefato = "fogo" | "gelo" | "raio" | "sombra";
export interface Artefato {
  id: string;
  /** valor de `fendas:artefato` no jogador (0 = nenhum) */
  n: number;
  el: ElementoArtefato;
  nome: string;
  /** chefe de elemento parecido: entrega um na primeira vitória */
  chefe: string;
  chefeNome: string;
  lore: string;
}
/** o mesmo nível dos cajados de elite no Mercador */
export const PRECO_ARTEFATO = 45;
export const ARTEFATOS: Artefato[] = [
  { id: "fendas:artefato_fogo", n: 1, el: "fogo", nome: "Braseiro da Serpente", chefe: "verme_dunas", chefeNome: "Verme das Dunas", lore: "A brasa nunca apagou. A serpente nunca dormiu." },
  { id: "fendas:artefato_gelo", n: 2, el: "gelo", nome: "Lágrima da Lua Partida", chefe: "guardiao_gelo", chefeNome: "Guardião de Gelo", lore: "A lua perdeu um pedaço, e ele ainda chora frio." },
  { id: "fendas:artefato_raio", n: 3, el: "raio", nome: "Coração da Tempestade", chefe: "zefira", chefeNome: "Zéfira", lore: "Bate fora do peito, no compasso dos trovões." },
  { id: "fendas:artefato_sombra", n: 4, el: "sombra", nome: "Olho do Abismo", chefe: "cleriga_corrompida", chefeNome: "Clériga Corrompida", lore: "Ele pisca quando você não está olhando." },
];
export const artefatoDe = (id: string | undefined) => ARTEFATOS.find((a) => a.id === id);

/** undefined se o item ainda não existir no pacote: nada quebra por causa dele */
export function makeArtefato(id: string): ItemStack | undefined {
  try {
    const it = new ItemStack(id, 1);
    // o jogo aceita até 50 letras por linha
    it.setLore(["§7Vai na mão secundária.", "§7Pede cajado ou varinha na principal.", "§7Agachar + golpe: ataque forte, 20 de mana."]);
    return it;
  } catch (e) {
    log("artefato sem item", id, String(e));
    return undefined;
  }
}

/** primeira vitória contra o chefe do elemento: um por pessoa (os seguintes se compram) */
export function premioDoArtefato(p: Player, chefe: string): ItemStack | undefined {
  const a = ARTEFATOS.find((x) => x.chefe === chefe);
  if (!a) return undefined;
  const d = getData(p);
  if (d.especiais?.includes(a.id)) return undefined;
  const it = makeArtefato(a.id);
  if (!it) return undefined;
  (d.especiais ??= []).push(a.id);
  markDirty(p);
  msg(p, `§6Artefato: §f${a.nome}§7. Leve na mão secundária, com cajado ou varinha na principal.`);
  return it;
}
