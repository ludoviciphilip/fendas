/** A seção de Alquimia do Diário (abre pela estrela "Ofícios e Alquimia"): maestria, ingredientes, receitas e o que falta. */
import { Player } from "@minecraft/server";
import { getData } from "../core/data";
import { INGREDIENTE, INGREDIENTES, NOME_PROP, PISTAS, PONTOS, POUPA, RECEITAS, UM_A_MAIS, FORCA_POR_NIVEL, nivelDeXp } from "../magia/alquimia_dados";
import { PREPAROS } from "../magia/preparos_dados";
import type { Aba, Estrela } from "./diario";

const nome = (id: string) => PREPAROS.find((x) => x.id === id)?.nome ?? id;
const pc = (x: number) => `${Math.round(x * 100)}%`;

export function textoMaestria(p: Player): string {
  const xp = getData(p).alquimia?.xp ?? 0,
    n = nivelDeXp(xp);
  const agora = `Força dos preparos: ${FORCA_POR_NIVEL[n - 1]} de 3\nRender um a mais: ${pc(UM_A_MAIS[n - 1])}\nPoupar um ingrediente: ${pc(POUPA[n - 1])}`;
  const falta = n >= PONTOS.length ? "Não há nível acima deste." : `Faltam ${PONTOS[n] - xp} pontos para o nível ${n + 1}.`;
  return `§6Alquimia nível ${n}§r (${xp} pontos)\n${agora}\n\n§7${falta} Descobrir ensina muito; repetir a mesma receita ensina pouco e logo para de ensinar.`;
}
export function textoIngredientes(p: Player): string {
  const sei = getData(p).alquimia?.ing ?? [];
  const L = INGREDIENTES.filter((g) => sei.includes(g.id)).map((g) => `§f${g.nome}§7: ${g.props.map((q) => NOME_PROP[q]).join(" e ")}`);
  const resto = INGREDIENTES.length - L.length;
  return `${L.length ? L.join("\n") : "Ainda não pus nada na panela."}${resto ? `\n\n§8Faltam ${resto} coisas para eu experimentar.` : ""}`;
}
export function textoReceitas(p: Player): string {
  const rec = getData(p).alquimia?.rec ?? {};
  const L = Object.keys(RECEITAS)
    .filter((id) => rec[id])
    .map((id) => `§6${nome(id)}§r${rec[id].n ? "" : " §8(anotada)"}\n§7${rec[id].c.map((x) => INGREDIENTE.get(x)?.nome ?? x).join(" + ")}`);
  return L.length ? L.join("\n\n") : "Nenhuma receita ainda. A panela ensina quem experimenta.";
}
export function textoFaltam(p: Player): string {
  const rec = getData(p).alquimia?.rec ?? {};
  const L = Object.keys(RECEITAS).filter((id) => !rec[id]).map((id) => `§8- §7${PISTAS[id]}`);
  return L.length ? L.join("\n\n") : "Sei todas as que já ouvi falar.";
}
export const COMO_SE_FAZ =
  "Um caldeirão com água e fogo embaixo (fogueira, fogo ou bloco de magma). Toque nele de mão vazia e escolha três coisas.\n\nCada coisa tem duas marcas, que só conheço depois de usar. O que se opõe se anula: quente e frio, luz e sombra, vida e veneno. O que aparece duas vezes é o que manda na panela.";

export function abaAlquimia(p: Player, oficios: () => Promise<void>): Aba {
  const a = getData(p).alquimia;
  const sei = Object.keys(a?.rec ?? {}).filter((id) => RECEITAS[id]).length;
  const e = (nome: string, texto: string): Estrela => ({ nome, luz: "acesa", figura: "dcc2", texto });
  return {
    nome: "Alquimia",
    estrelas: [
      e(`Alquimia: nível ${nivelDeXp(a?.xp ?? 0)}`, textoMaestria(p)),
      e("Como se faz", COMO_SE_FAZ),
      e(`Ingredientes (${a?.ing?.length ?? 0}/${INGREDIENTES.length})`, textoIngredientes(p)),
      e(`Receitas (${sei}/${Object.keys(RECEITAS).length})`, textoReceitas(p)),
      e("O que falta descobrir", textoFaltam(p)),
      { nome: "Ofícios", luz: "acesa", figura: "dcc2", texto: "Os ofícios de mão.", abre: oficios },
    ],
  };
}
