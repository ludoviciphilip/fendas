/**
 * As quatro vassouras voadoras: quem são, quanto custam e os números do voo (as regras ficam em vassouras.ts).
 * Sem dependência das regras de luta: a loja e os kits importam daqui sem fechar ciclo.
 */
import { ItemStack, Player } from "@minecraft/server";
import { log } from "../core/util";

export type TipoVassoura = "bruxa" | "lua" | "vento" | "viva";
export interface Vassoura {
  tipo: TipoVassoura;
  item: string;
  entidade: string;
  nome: string;
  preco: number;
  /** o traço, como o jogador lê */
  traco: string;
}
const v = (tipo: TipoVassoura, nome: string, preco: number, traco: string): Vassoura => ({ tipo, item: `fendas:item_vassoura_${tipo}`, entidade: `fendas:vassoura_${tipo}`, nome, preco, traco });
export const VASSOURAS: Vassoura[] = [
  v("bruxa", "Vassoura Remendada", 60, "Subir com ela gasta menos mana."),
  v("lua", "Vassoura das Seis Luas", 80, "De noite gasta bem menos mana."),
  v("vento", "Vassoura do Gavião", 80, "É a mais rápida, e gasta um pouco mais."),
  v("viva", "Vassoura de Outono", 75, "Aguenta um golpe forte sem derrubar, uma vez por voo."),
];
export const vassouraDoItem = (id: string | undefined) => VASSOURAS.find((x) => x.item === id);

export const VOO = {
  /** nível pedido pelo Mercador */
  nivel: 15,
  /** mana por segundo voando: cerca de 60 s para um mago (150 de mana) e 25 s para um guerreiro (60) */
  consumo: 2.4,
  /** parada no ar, em fração do consumo (no chão não gasta) */
  parada: 0.5,
  /** quanto subir pesa a mais (a Remendada não paga isto) */
  subida: 1.4,
  /** Seis Luas à noite; Gavião sempre */
  noite: 0.7,
  gaviao: 1.2,
  /** frações da mana máxima: aviso e mínimo para decolar */
  aviso: 0.2,
  minimo: 0.1,
  /** fração da vida máxima que um golpe precisa tirar para derrubar */
  golpeForte: 0.15,
  /** ticks: até desmontar, proteção da queda, e até a vassoura voltar */
  desmonta: 10,
  quedaDerrubado: 60,
  volta: 160,
  /** altura acima do terreno no mundo comum, e folga para voltar a subir */
  altura: 60,
  folgaAltura: 8,
  /** ticks sem combate para decolar */
  semCombate: 100,
  /** distâncias de um chefe vivo: para decolar e voando */
  chefeDecola: 40,
  chefeVoa: 32,
  nevoaDecola: 10,
  nevoaVoa: 6,
};

/** undefined se o item ainda não existir no pacote: nada quebra por causa dele */
export function makeVassoura(tipo: TipoVassoura): ItemStack | undefined {
  const x = VASSOURAS.find((y) => y.tipo === tipo)!;
  try {
    const it = new ItemStack(x.item, 1);
    // o jogo aceita até 50 letras por linha
    it.setLore(["§7Use para montar; use de novo para guardar.", "§7Voar gasta mana."]);
    return it;
  } catch (e) {
    log("vassoura sem item", x.item, String(e));
    return undefined;
  }
}
/** põe as quatro na mochila (kits de teste); pula as que o jogador já tem */
export function daVassouras(p: Player) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return;
  for (const x of VASSOURAS) {
    let tem = false;
    for (let i = 0; i < inv.size && !tem; i++) tem = inv.getItem(i)?.typeId === x.item;
    const it = !tem && makeVassoura(x.tipo);
    const sobra = it && inv.addItem(it);
    if (sobra) p.dimension.spawnItem(sobra, p.location);
  }
}
