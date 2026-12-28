/**
 * Alquimia (0.15.54): os preparos do caldeirão. Este arquivo é o combinado entre as duas partes:
 * o caldeirão (magia/caldeirao*.ts) cria o item; os efeitos (magia/preparos_efeitos.ts) dizem o que ele faz.
 * Os ids ficam salvos no mundo: não renomear.
 */
export type TipoPreparo = "elixir" | "oleo" | "frasco" | "bruxa" | "borra";
export interface Preparo {
  id: string;
  nome: string;
  tipo: TipoPreparo;
}
export const PREPAROS: Preparo[] = [
  { id: "fendas:elixir_prata", nome: "Sangue de Prata", tipo: "elixir" },
  { id: "fendas:elixir_coruja", nome: "Olho de Coruja", tipo: "elixir" },
  { id: "fendas:oleo_fogo", nome: "Óleo de Brasa", tipo: "oleo" },
  { id: "fendas:oleo_gelo", nome: "Óleo de Geada", tipo: "oleo" },
  { id: "fendas:oleo_sagrado", nome: "Óleo Sagrado", tipo: "oleo" },
  { id: "fendas:frasco_nevoa", nome: "Frasco de Névoa", tipo: "frasco" },
  { id: "fendas:frasco_acido", nome: "Frasco de Ácido", tipo: "frasco" },
  { id: "fendas:frasco_gelo", nome: "Frasco de Gelo", tipo: "frasco" },
  { id: "fendas:bruxa_trocapele", nome: "Troca-Pele", tipo: "bruxa" },
  { id: "fendas:bruxa_sapo", nome: "Beijo do Sapo", tipo: "bruxa" },
  { id: "fendas:bruxa_mentira", nome: "Filtro da Mentira", tipo: "bruxa" },
  { id: "fendas:bruxa_lua", nome: "Lágrima da Lua", tipo: "bruxa" },
  { id: "fendas:borra", nome: "Borra do Caldeirão", tipo: "borra" },
];
/** quem prepara melhor (maestria) faz um item mais forte: 1, 2 ou 3, na propriedade dinâmica do item; sem ela, vale 1 */
export const FORCA_ITEM = "fendas:forca_preparo";
