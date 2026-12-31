/**
 * As quatro varinhas: quem são, os números e como se ganham. TODOS os números delas moram aqui.
 * Sem dependência das regras de luta: a escala, a loja e o salão do chefe importam daqui sem fechar ciclo.
 * As regras (pressa, bônus, estados mais longos, projétil veloz) ficam em varinhas.ts.
 */
import { entregaUnico, montadores } from "../core/entregas";
import { ItemStack, Player } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { log, msg } from "../core/util";
import { forcaDe } from "./forcas";
import type { Sinal } from "./sinais";

export const VARINHA = {
  /** vezes o tempo de conjurar e a recarga (sem catalisador = 1) */
  tempo: 0.65,
  recarga: 0.7,
  /** vezes o custo em mana: ela conjura mais vezes, então cada uma pede menos */
  mana: 0.65,
  /** vezes a força nas magias médias e fortes, nas leves e nas que se sustentam */
  poder: 0.75,
  poderLeve: 0.9,
  poderContinua: 0.9,
  manaContinua: 0.8,
  /** golpes do artefato: vezes o dano e o intervalo entre eles */
  artefatoDano: 0.8,
  artefatoRitmo: 0.8,
  /** Olho do Brejo: os estados ruins que ela causa duram isto vezes mais */
  duraRuim: 1.15,
  /** Estrelas: projéteis andam isto vezes mais rápido (o alcance não muda) */
  velProjetil: 1.15,
  precoAprendiz: 8,
  /** o mesmo dos cajados de elite e dos artefatos */
  preco: 45,
};

/** o cajado é o lado lento e pesado; nas magias leves não soma força nem alcance */
export const CAJADO = {
  tempo: 1.15,
  recarga: 1.15,
  poder: 1.25,
  poderContinua: 1.15,
  /** alcance, raio e largura das magias médias, fortes e supremas */
  area: 1.25,
};
/** magias que rendem pelo tempo que ficam de pé, não por lançamento */
export const CONSTANTES = new Set(["rajada_fogo", "jato_glacial", "corrente_raios", "mare", "coluna_aurora", "maldicao"]);
/** "leve" (barreiras e rápidas), "constante" ou "pesada": é o que decide quanto varinha e cajado valem nela */
export function pesoDe(id: string): "leve" | "constante" | "pesada" {
  if (CONSTANTES.has(id)) return "constante";
  const f = forcaDe(id);
  return f === "barreira" || f === "rapida" ? "leve" : "pesada";
}

export interface Varinha {
  id: string;
  name: string;
  sc: { int?: "S" | "A" | "B" | "C" | "D" | "E"; fe?: "S" | "A" | "B" | "C" | "D" | "E" };
  price: number;
  luz: number;
  /** chefe que entrega na primeira vitória */
  chefe?: string;
  chefeNome?: string;
  /** força a mais nas magias destes domínios; `noite` vale no lugar de `poder` quando está escuro */
  bonus?: { sinais: Sinal[]; poder: number; noite?: number };
  /** o bônus em palavras, para a ficha */
  efeito?: string;
  lore: string;
}

export const VARINHAS: Varinha[] = [
  { id: "fendas:varinha_aprendiz", name: "Varinha do Aprendiz", sc: { int: "C", fe: "E" }, price: VARINHA.precoAprendiz, luz: 6, lore: "Um galho de aveleira e três voltas de fio. Ainda cheira a mato." },
  {
    id: "fendas:varinha_lua", name: "Varinha da Lua Minguante", sc: { int: "B", fe: "C" }, price: VARINHA.preco, luz: 8, chefe: "rei_sitiado", chefeNome: "O Rei Sitiado",
    bonus: { sinais: ["gelo", "luz"], poder: 1.08, noite: 1.12 },
    efeito: "Gelo e luz ferem 8% mais; à noite, 12%. Os milagres de luz pedem um selo: leve a varinha na outra mão.",
    lore: "A pérola não encosta na lua. Se encostar, dizem, amanhece.",
  },
  {
    id: "fendas:varinha_bruxa", name: "Varinha do Olho do Brejo", sc: { int: "B", fe: "B" }, price: VARINHA.preco, luz: 7, chefe: "devorador_selva", chefeNome: "Devorador da Selva",
    bonus: { sinais: ["maldicao", "sombra"], poder: 1.08 },
    efeito: "Maldições e sombra ferem 8% mais, e os males que você causa duram 15% mais.",
    lore: "O olho abre antes de você. Às vezes fecha depois.",
  },
  {
    id: "fendas:varinha_estrelas", name: "Varinha das Estrelas", sc: { int: "A" }, price: VARINHA.preco, luz: 8, chefe: "capitao_bandido", chefeNome: "Capitão Bandido",
    bonus: { sinais: ["raio", "realidade"], poder: 1.08 },
    efeito: "Projéteis voam 15% mais rápido; raio e magia arcana ferem 8% mais.",
    lore: "Os aros giram sozinhos, cada um no seu céu.",
  },
];
export const varinhaDe = (id: string | undefined) => VARINHAS.find((v) => v.id === id);

export function makeVarinha(id: string): ItemStack | undefined {
  try {
    return new ItemStack(id, 1);
  } catch (e) {
    log("varinha sem item", id, String(e));
    return undefined;
  }
}

/** primeira vitória contra o chefe dela: uma por pessoa (as seguintes se compram) */
export function premioDaVarinha(p: Player, chefe: string): boolean {
  const v = VARINHAS.find((x) => x.chefe === chefe);
  if (!v) return false;
  const d = getData(p);
  if (d.especiais?.includes(v.id) || !makeVarinha(v.id)) return false;
  (d.especiais ??= []).push(v.id);
  msg(p, `§6Varinha: §f${v.name}§7. Cabe numa mão só: a outra fica livre.`);
  entregaUnico(p, "item:" + v.id);
  return true;
}
montadores.push((ficha) => (ficha.startsWith("item:") && VARINHAS.some((v) => v.id === ficha.slice(5)) ? makeVarinha(ficha.slice(5)) : undefined));
