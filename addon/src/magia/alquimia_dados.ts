/**
 * Alquimia: ingredientes, propriedades e a regra da mistura. Sem nada do jogo, para as contas serem provadas à parte.
 *
 * A regra, em três passos:
 *  1. três ingredientes diferentes, duas marcas cada;
 *  2. o que se opõe se anula (quente e frio, luz e sombra, vida e veneno);
 *  3. o que sobra aparecendo duas vezes ou mais "manda". O conjunto do que manda decide o preparo.
 */
export type Prop = "quente" | "frio" | "luz" | "sombra" | "vida" | "veneno" | "lua" | "espirito";
export const PROPS: Prop[] = ["quente", "frio", "luz", "sombra", "vida", "veneno", "lua", "espirito"];
export const OPOSTOS: [Prop, Prop][] = [["quente", "frio"], ["luz", "sombra"], ["vida", "veneno"]];
export const NOME_PROP: Record<Prop, string> = { quente: "quente", frio: "frio", luz: "luz", sombra: "sombra", vida: "vida", veneno: "veneno", lua: "lua", espirito: "espírito" };
export const COR_PROP: Record<Prop, [number, number, number]> = {
  quente: [1, 0.45, 0.15], frio: [0.5, 0.82, 1], luz: [1, 0.93, 0.55], sombra: [0.38, 0.22, 0.55],
  vida: [0.38, 0.9, 0.42], veneno: [0.66, 0.85, 0.1], lua: [0.82, 0.84, 1], espirito: [0.35, 0.95, 0.88],
};

export interface Ingrediente {
  id: string;
  nome: string;
  props: [Prop, Prop];
  /** de monstro, lugar ou viagem especial */
  raro?: boolean;
}
const i = (id: string, nome: string, a: Prop, b: Prop, raro?: boolean): Ingrediente => ({ id: id.includes(":") ? id : `minecraft:${id}`, nome, props: [a, b], raro });
export const INGREDIENTES: Ingrediente[] = [
  i("coal", "Carvão", "quente", "sombra"),
  i("gunpowder", "Pólvora", "quente", "veneno"),
  i("sugar", "Açúcar", "vida", "quente"),
  i("apple", "Maçã", "vida", "luz"),
  i("brown_mushroom", "Cogumelo Marrom", "sombra", "vida"),
  i("red_mushroom", "Cogumelo Vermelho", "veneno", "quente"),
  i("spider_eye", "Olho de Aranha", "veneno", "sombra"),
  i("snowball", "Bola de Neve", "frio", "luz"),
  i("ink_sac", "Bolsa de Tinta", "sombra", "frio"),
  i("sweet_berries", "Bagas Doces", "vida", "frio"),
  i("rotten_flesh", "Carne Podre", "veneno", "frio"),
  i("redstone", "Pó de Redstone", "quente", "vida"),
  i("kelp", "Alga", "frio", "vida"),
  i("feather", "Pena de Ave", "luz", "espirito"),
  i("glowstone_dust", "Pó Luminoso", "luz", "quente", true),
  i("blaze_powder", "Pó de Blaze", "quente", "luz", true),
  i("magma_cream", "Creme de Magma", "quente", "veneno", true),
  i("glow_berries", "Bagas Brilhantes", "luz", "vida", true),
  i("prismarine_crystals", "Cristais do Mar", "frio", "luz", true),
  i("blue_ice", "Gelo Azul", "frio", "lua", true),
  i("amethyst_shard", "Caco de Ametista", "lua", "luz", true),
  i("phantom_membrane", "Membrana de Fantasma", "lua", "espirito", true),
  i("ender_pearl", "Pérola do Ender", "lua", "sombra", true),
  i("ghast_tear", "Lágrima de Ghast", "espirito", "vida", true),
  i("glow_ink_sac", "Tinta Luminosa", "luz", "lua", true),
  i("slime_ball", "Bola de Slime", "veneno", "lua", true),
  i("waterlily", "Vitória-Régia", "lua", "vida", true),
  i("echo_shard", "Fragmento de Eco", "espirito", "sombra", true),
  i("fendas:cristal_brisa", "Cristal da Brisa", "frio", "espirito", true),
  i("fendas:espinho_ancestral", "Espinho Ancestral", "veneno", "espirito", true),
];
export const INGREDIENTE = new Map(INGREDIENTES.map((x) => [x.id, x]));

/** o que manda em cada preparo (ids de preparos_dados.ts). A borra é o resto. */
export const RECEITAS: Record<string, Prop[]> = {
  "fendas:oleo_fogo": ["quente"],
  "fendas:oleo_gelo": ["frio"],
  "fendas:frasco_acido": ["quente", "veneno"],
  "fendas:frasco_nevoa": ["frio", "sombra"],
  "fendas:frasco_gelo": ["frio", "veneno"],
  "fendas:elixir_prata": ["vida", "lua"],
  "fendas:elixir_coruja": ["luz", "lua"],
  "fendas:oleo_sagrado": ["luz", "espirito"],
  "fendas:bruxa_trocapele": ["sombra", "lua"],
  "fendas:bruxa_sapo": ["veneno", "lua"],
  "fendas:bruxa_mentira": ["sombra", "espirito"],
  "fendas:bruxa_lua": ["frio", "lua"],
};
export const BORRA = "fendas:borra";

export type Marcas = Record<Prop, number>;
/** as marcas que sobram depois de os opostos se anularem */
export function marcas(ids: string[]): Marcas {
  const m = Object.fromEntries(PROPS.map((p) => [p, 0])) as Marcas;
  for (const id of ids) for (const p of INGREDIENTE.get(id)?.props ?? []) m[p]++;
  for (const [a, b] of OPOSTOS) {
    const n = Math.min(m[a], m[b]);
    m[a] -= n;
    m[b] -= n;
  }
  return m;
}
export const mandam = (m: Marcas): Prop[] => PROPS.filter((p) => m[p] >= 2);
const igual = (a: Prop[], b: Prop[]) => a.length === b.length && a.every((p) => b.includes(p));
/** o preparo que sai desta mistura (BORRA se nenhum) */
export function resultado(ids: string[]): string {
  const forte = mandam(marcas(ids));
  return Object.keys(RECEITAS).find((r) => igual(RECEITAS[r], forte)) ?? BORRA;
}

/** a dica de uma mistura que deu em borra */
export function dica(ids: string[]): string {
  const m = marcas(ids);
  const forte = mandam(m);
  for (const set of Object.values(RECEITAS)) {
    const falta = set.filter((p) => m[p] < 2);
    const sobra = forte.filter((p) => !set.includes(p));
    if (falta.length === 1 && !sobra.length && m[falta[0]] === 1 && set.some((p) => m[p] >= 2)) return `Quase. Faltou mais um pouco de ${NOME_PROP[falta[0]]}.`;
    if (!falta.length && sobra.length === 1 && m[sobra[0]] === 2) return `Quase. Passou do ponto: sobrou ${NOME_PROP[sobra[0]]}.`;
  }
  if (!forte.length) return "Nada se destacou na panela: junte coisas que tenham algo em comum, sem se anular.";
  return "";
}

/** todas as misturas possíveis de três ingredientes diferentes */
export function misturas(): string[][] {
  const out: string[][] = [];
  const L = INGREDIENTES.map((x) => x.id);
  for (let a = 0; a < L.length; a++) for (let b = a + 1; b < L.length; b++) for (let c = b + 1; c < L.length; c++) out.push([L[a], L[b], L[c]]);
  return out;
}
const escritas = new Map<string, string[]>();
/** a combinação que quem ensina (ou o papel do baú) traz anotada: a que pede menos coisa rara */
export function anotada(preparo: string): string[] {
  let c = escritas.get(preparo);
  if (c) return c;
  const raros = (ids: string[]) => ids.filter((x) => INGREDIENTE.get(x)!.raro).length;
  let melhor = 4;
  for (const m of misturas()) if (raros(m) < melhor && resultado(m) === preparo) (melhor = raros(m)), (c = m);
  escritas.set(preparo, c!);
  return c!;
}

/** o que o Diário diz das receitas que faltam */
export const PISTAS: Record<string, string> = {
  "fendas:oleo_fogo": "Só o calor manda. Um papel assim anda pela casa de quem faz fumaça colorida.",
  "fendas:oleo_gelo": "Só o frio manda. Onde há neve para guardar gente, há quem anote.",
  "fendas:frasco_acido": "Morde e queima. A selva guarda o que corrói pedra.",
  "fendas:frasco_nevoa": "Frio que esconde. Procure onde a água reza.",
  "fendas:frasco_gelo": "Frio que adoece. A mina abandonada fez algo parecido.",
  "fendas:elixir_prata": "Coisa de lua que mantém de pé. A guardiã da árvore conhece.",
  "fendas:elixir_coruja": "A lua que enxerga. Quem queima a mão no alambique entende disso.",
  "fendas:oleo_sagrado": "Luz e alguém do outro lado. A abadia afundada tinha um.",
  "fendas:bruxa_trocapele": "Trocar de pele é coisa de noite alta. As três pedras guardam o papel.",
  "fendas:bruxa_sapo": "Alguém no brejo beija sapo e sabe a dose.",
  "fendas:bruxa_mentira": "Há uma casa torta onde se mente com método.",
  "fendas:bruxa_lua": "A Vó do toco chorou uma vez olhando o céu.",
};

/** papel anotado em baús: tipo da obra -> preparos (um por abertura) */
export const PAPEIS: Record<string, string[]> = {
  casa_alquimica: ["fendas:oleo_fogo"],
  dungeon_cripta_neve: ["fendas:oleo_gelo"],
  dungeon_templo_selva: ["fendas:frasco_acido"],
  dungeon_cripta_afundada: ["fendas:frasco_nevoa"],
  dungeon_mina_deserto: ["fendas:frasco_gelo"],
  academia_magia: ["fendas:elixir_prata"],
  torre_mago: ["fendas:elixir_coruja"],
  abadia_alagada: ["fendas:oleo_sagrado"],
  coven: ["fendas:bruxa_trocapele"],
};

// ---------------- maestria ----------------
/** pontos para estar em cada nível (1 a 5) */
export const PONTOS = [0, 40, 100, 190, 300];
export const DESCOBERTA = 20;
export const REPETIR = 3;
/** quantas repetições de cada receita ainda ensinam: a mais barata não sobe a alquimia sozinha */
export const REPETICOES = 8;
export const UM_A_MAIS = [0, 0.05, 0.1, 0.15, 0.2];
export const POUPA = [0, 0.08, 0.12, 0.16, 0.2];
export const FORCA_POR_NIVEL = [1, 1, 2, 2, 3];
/** o conjunto Bruxa do Pântano, nos preparos de bruxa */
export const BONUS_BRUXA = 0.05;
export const nivelDeXp = (xp: number) => PONTOS.filter((p) => xp >= p).length;
