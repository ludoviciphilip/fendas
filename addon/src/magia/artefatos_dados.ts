/**
 * Os artefatos flutuantes (quatro de elemento e a Centelha, de quem começa): quem são, quanto custam e de qual chefe vêm (as regras ficam em artefatos.ts).
 * Sem dependência das regras de luta: a loja e o salão do chefe importam daqui sem fechar ciclo.
 */
import { ItemStack, Player } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { log, msg } from "../core/util";

export type ElementoArtefato = "fogo" | "gelo" | "raio" | "sombra" | "arcano";
/** os de história (0.15.53): golpes próprios (artefatos_historia.ts) e conquistados explorando, nunca vendidos */
export type Historia = "tempo" | "maldicao" | "musica" | "vida" | "destino" | "almas" | "mascara";
export interface Artefato {
  id: string;
  /** número do artefato em `fendas:artefato` (0 = nenhum; o movimento vai somado, de 16 em 16) */
  n: number;
  el: ElementoArtefato | "luz";
  historia?: Historia;
  /** onde se conquista (premioDoLugar) */
  lugar?: string;
  nome: string;
  /** chefe de elemento parecido: entrega um na primeira vitória. A Centelha não tem */
  chefe?: string;
  chefeNome?: string;
  /** só quando não custa PRECO_ARTEFATO */
  preco?: number;
  lore: string;
}
/** o mesmo nível dos cajados de elite no Mercador */
export const PRECO_ARTEFATO = 45;
/** o artefato de quem começa: mais fraco, sem ataque forte, e o único que também aceita selo */
export const CENTELHA = "fendas:artefato_arcano";
export const ARTEFATOS: Artefato[] = [
  { id: "fendas:artefato_fogo", n: 1, el: "fogo", nome: "Braseiro da Serpente", chefe: "verme_dunas", chefeNome: "Verme das Dunas", lore: "A brasa nunca apagou. A serpente nunca dormiu." },
  { id: "fendas:artefato_gelo", n: 2, el: "gelo", nome: "Lágrima da Lua Partida", chefe: "guardiao_gelo", chefeNome: "Guardião de Gelo", lore: "A lua perdeu um pedaço, e ele ainda chora frio." },
  { id: "fendas:artefato_raio", n: 3, el: "raio", nome: "Coração do Trovão", chefe: "zefira", chefeNome: "Zéfira", lore: "Bate fora do peito, no compasso dos trovões." },
  { id: "fendas:artefato_sombra", n: 4, el: "sombra", nome: "Olho do Abismo", chefe: "cleriga_corrompida", chefeNome: "Clériga Corrompida", lore: "Ele pisca quando você não está olhando." },
  { id: CENTELHA, n: 5, el: "arcano", nome: "Centelha do Aprendiz", preco: 6, lore: "Todo mestre guarda a sua numa gaveta." },
  { id: "fendas:artefato_tempo", n: 6, el: "arcano", historia: "tempo", lugar: "reitor", nome: "A Hora Que Faltou", lore: "Caiu no meio de um minuto, e o minuto não acaba." },
  { id: "fendas:artefato_maldicao", n: 7, el: "sombra", historia: "maldicao", lugar: "tres_irmas", nome: "Boneco das Mágoas", lore: "Costurado com o que ninguém quis perdoar." },
  { id: "fendas:artefato_musica", n: 8, el: "arcano", historia: "musica", lugar: "vila_feerico", nome: "Caixinha da Última Valsa", lore: "Ela dança para uma plateia que virou estrela." },
  { id: "fendas:artefato_vida", n: 9, el: "luz", historia: "vida", lugar: "circulo_druida", nome: "Botão da Primeira Manhã", lore: "Guarda a primavera até o céu voltar." },
  { id: "fendas:artefato_destino", n: 10, el: "arcano", historia: "destino", lugar: "torre", nome: "As Cinco Sinas", lore: "Caíram as estrelas, e alguém as embaralhou." },
  { id: "fendas:artefato_almas", n: 11, el: "sombra", historia: "almas", lugar: "cripta_afundada", nome: "Lanterna da Alma Só", lore: "Ela chora baixinho, para não acordar ninguém." },
  { id: "fendas:artefato_mascara", n: 12, el: "sombra", historia: "mascara", lugar: "castelo", nome: "Rosto do Último Ato", lore: "Partiu quando o céu parou de aplaudir." },
];
export const artefatoDe = (id: string | undefined) => ARTEFATOS.find((a) => a.id === id);

/** undefined se o item ainda não existir no pacote: nada quebra por causa dele */
export function makeArtefato(id: string): ItemStack | undefined {
  try {
    const it = new ItemStack(id, 1);
    // o jogo aceita até 50 letras por linha
    const a = artefatoDe(id);
    it.setLore(a?.historia ? [`§o§8${a.lore}`, "§7Vai na mão secundária.", "§7Pede cajado ou varinha na principal.", "§7Agachar + golpe: ataque forte."] : id === CENTELHA ? ["§7Vai na mão secundária.", "§7Pede cajado, varinha ou selo na principal.", "§7Cada golpe gasta 2 de mana."] : ["§7Vai na mão secundária.", "§7Pede cajado ou varinha na principal.", "§7Golpe: 3 de mana de longe, 5 de perto.", "§7Agachar + golpe: ataque forte, 35 de mana."]);
    return it;
  } catch (e) {
    log("artefato sem item", id, String(e));
    return undefined;
  }
}

/** onde cada um espera: o primeiro que a pessoa vencer ou abrir ali entrega o seu, uma vez; nunca se compra */
export function premioDoLugar(p: Player, lugar: string): ItemStack | undefined {
  const a = ARTEFATOS.find((x) => x.lugar === lugar);
  if (!a || getData(p).especiais?.includes(a.id)) return undefined;
  const it = makeArtefato(a.id);
  if (!it) return undefined;
  (getData(p).especiais ??= []).push(a.id);
  markDirty(p);
  msg(p, `§6Artefato: §f${a.nome}§7. §o${a.lore}`);
  return it;
}
/** o mesmo, já na mochila (ou aos pés); para quem abre um baú */
export function entregaDoLugar(p: Player, lugar: string): boolean {
  const it = premioDoLugar(p, lugar);
  if (!it) return false;
  const sobra = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (sobra) p.dimension.spawnItem(sobra, p.location);
  return true;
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
