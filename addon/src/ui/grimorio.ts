/**
 * A janela do Grimório: lateral, à direita, para o livro aberto aparecer do outro lado. `monta` só descreve a tela
 * (sims e prévias leem daqui). Não repete o Diário: nada de equipar, comprar ou escolher caminho.
 */
import { Player, system } from "@minecraft/server";
import { FONTE } from "../build/fontes";
import { SKILLS, migrate } from "../build/memory";
import { ABILITIES } from "../classes/abilities";
import { getData } from "../core/data";
import { log, sound } from "../core/util";
import { COMBINADAS } from "../magia/combinadas";
import { ABRE, abertos, achadas, fechaLivro, sobeLivro, viraFolha } from "../magia/grimorio";
import { PAGINA, PAGINAS, tipoDaPagina } from "../magia/grimorio_paginas";
import { MAX_NIVEL, ehMagia, nivelDe } from "../magia/maestria";
import { SINAIS, Sinal, sinalDe } from "../magia/sinais";
import { bencaosDe, paginasDasBencaos } from "../world/lugares_poder";
import { Janela } from "./janela";

/** outra equipe liga a lua desta noite por aqui; sem gancho (ou texto vazio) a parte não aparece */
export const grimorioGanchos: { lua?: (p: Player) => string } = {};

export type Parte = "indice" | "magias" | "dominio" | "descobrir" | "combos" | "paginas" | "pagina" | "bencaos" | "lua";
export interface Onde {
  parte: Parte;
  /** domínio ou id da página */
  item?: string;
  folha?: number;
}
export interface Tela {
  titulo: string;
  corpo: string;
  botoes: { texto: string; vai: Onde }[];
  foco: number;
}

const DOMINIO: Record<Sinal, string> = {
  fogo: "Fogo", gelo: "Gelo", raio: "Raio", agua: "Água", realidade: "Arcano", luz: "Luz", sombra: "Sombra", bencao: "Bênção",
  maldicao: "Maldição", necromancia: "Necromancia", tempo: "Tempo", vida: "Vida", ilusao: "Ilusão", transmutacao: "Transmutação", adivinhacao: "Adivinhação",
};
/** uma dica por combinação ainda não escrita: diz o bastante para tentar, sem dar o nome */
const DICA: Record<string, string> = {
  "Tornado em Chamas": "O que arde quer companhia de quem estala.",
  "Tempestade Viva": "A chuva espera um trovão que venha de outra mão.",
  "Eclipse": "Claro e escuro, se duas pessoas os disserem juntas.",
  "Nevasca": "A água, perto de um sopro frio, muda de ideia.",
  "Choque Térmico": "Quente e frio no mesmo ponto não cabem.",
  "Gêiser": "Água sobre brasa de um amigo quer subir.",
};
const FAZ: Record<string, string> = {
  "Tornado em Chamas": "fogo e raio. Um redemoinho em brasa que anda e puxa os inimigos.",
  "Tempestade Viva": "água e raio. Uma nuvem que molha e fulmina quem está embaixo.",
  "Eclipse": "luz e sombra. Puxa todos para o escuro e explode em luz.",
  "Nevasca": "água e gelo. Neve em volta do alvo, que congela os inimigos.",
  "Choque Térmico": "fogo e gelo. Um estouro que abala muito a postura.",
  "Gêiser": "água e fogo. Jatos fervendo que jogam os inimigos para o alto.",
};

const losangos = (n: number) => `§b${"◆".repeat(n)}§8${"◆".repeat(MAX_NIVEL - n)}§r`;
/** junta blocos de texto em folhas que cabem na janela estreita (em 640x360); bloco maior que a folha é cortado entre frases */
export function folhas(blocos: string[], cabe = 240): string[] {
  const out: string[] = [];
  for (const b of blocos) {
    const partes = b.length <= cabe ? [b] : b.split(/(?<=[.!?]) (?=[^ ])/);
    partes.forEach((t, n) => {
      const u = out.length - 1;
      const cola = n ? " " : "\n\n";
      if (u >= 0 && out[u].length + cola.length + t.length <= cabe) out[u] += cola + t;
      else out.push(t);
    });
  }
  return out.length ? out : [""];
}

export function minhasMagias(p: Player): Map<Sinal, string[]> {
  const d = getData(p);
  const out = new Map<Sinal, string[]>();
  for (const s of SINAIS) {
    const ids = (d.learned ?? []).filter((id) => ehMagia(id) && sinalDe(id) === s);
    if (ids.length) out.set(s, ids);
  }
  return out;
}

/** só a pista que build/fontes.ts já tem, de magia que falta e não é surpresa */
export function pistasPorDescobrir(p: Player): string[] {
  const sabe = new Set(getData(p).learned ?? []);
  const secretas = new Set(Object.values(FONTE).filter((f) => f.surpresa).map((f) => f.pista));
  const out = new Set<string>();
  for (const [id, f] of Object.entries(FONTE))
    if (f.pista && !f.surpresa && !secretas.has(f.pista) && SKILLS[id] && ehMagia(id) && !sabe.has(id)) out.add(f.pista);
  return [...out];
}

export function combinacoes(p: Player): { nome: string; sabe: boolean }[] {
  const d = getData(p);
  const pelaPagina = new Set(achadas(d).map((q) => q.combo));
  return COMBINADAS.map((c) => ({ nome: c.nome, sabe: !!d.grimorio?.combos?.includes(c.nome) || pelaPagina.has(c.nome) }));
}

export function monta(p: Player, onde: Onde, veioDe?: Onde): Tela {
  const d = getData(p);
  const t: Tela = { titulo: "Grimório", corpo: "", botoes: [], foco: 0 };
  const botao = (texto: string, vai: Onde) => void t.botoes.push({ texto, vai });
  const volta = (vai: Onde = { parte: "indice" }) => botao("§7Voltar", vai);
  /** texto em folhas, com virar e desvirar */
  const paginado = (blocos: string[]) => {
    const f = folhas(blocos);
    const i = Math.min(f.length - 1, Math.max(0, onde.folha ?? 0));
    t.corpo = f[i] + (f.length > 1 ? `\n\n§8folha ${i + 1} de ${f.length}` : "");
    if (i < f.length - 1) botao("Virar a folha", { ...onde, folha: i + 1 });
    if (i > 0) botao("Folha anterior", { ...onde, folha: i - 1 });
    // virando, a seleção fica no botão que se acabou de usar
    if (veioDe?.parte === onde.parte && (veioDe.folha ?? 0) > i) t.foco = t.botoes.findIndex((b) => b.texto === "Folha anterior");
  };
  const lua = grimorioGanchos.lua?.(p) ?? "";
  switch (onde.parte) {
    case "indice": {
      t.corpo = "§7O livro flutua aberto, esperando.";
      botao("Minhas magias", { parte: "magias" });
      botao("Por descobrir", { parte: "descobrir" });
      botao("Combinações", { parte: "combos" });
      botao(`Páginas achadas (${achadas(d).length} de ${PAGINAS.length})`, { parte: "paginas" });
      const n = bencaosDe(p).length;
      botao(n ? `§dBênçãos ativas (${n})` : "Bênçãos ativas (nenhuma)", { parte: "bencaos" });
      if (lua) botao("Lua desta noite", { parte: "lua" });
      t.foco = Math.max(0, t.botoes.findIndex((b) => b.vai.parte === (veioDe?.parte === "dominio" ? "magias" : veioDe?.parte === "pagina" ? "paginas" : veioDe?.parte)));
      break;
    }
    case "magias": {
      t.titulo = "Minhas magias";
      const doms = minhasMagias(p);
      t.corpo = doms.size ? "" : "§7As folhas estão em branco. Magia que você aprender aparece aqui.";
      for (const [s, ids] of doms) botao(`${DOMINIO[s]} (${ids.length})`, { parte: "dominio", item: s });
      t.foco = Math.max(0, t.botoes.findIndex((b) => b.vai.item === veioDe?.item));
      volta();
      break;
    }
    case "dominio": {
      const s = onde.item as Sinal;
      t.titulo = DOMINIO[s] ?? "Magias";
      paginado((minhasMagias(p).get(s) ?? []).map((id) => `§e${ABILITIES.get(id)?.name ?? id}§r  ${losangos(nivelDe(d, id))}\n§7${ABILITIES.get(id)?.desc ?? ""}`));
      volta({ parte: "magias" });
      break;
    }
    case "descobrir": {
      t.titulo = "Por descobrir";
      const pistas = pistasPorDescobrir(p);
      paginado(pistas.length ? pistas.map((x) => `§7· §f${x}`) : ["§7Nenhum rumor que o livro saiba contar."]);
      volta();
      break;
    }
    case "combos": {
      t.titulo = "Combinações";
      paginado([
        "§7Dois magos próximos, duas essências quase ao mesmo tempo.",
        ...combinacoes(p).map((c) => (c.sabe ? `§d${c.nome}§r\n§7${FAZ[c.nome] ?? ""}` : `§8— — —\n§7§o${DICA[c.nome] ?? ""}§r`)),
      ]);
      volta();
      break;
    }
    case "paginas": {
      t.titulo = "Páginas achadas";
      const minhas = achadas(d);
      t.corpo = minhas.length ? "" : "§7Nenhuma ainda. Há folhas soltas em baús de masmorra e de lugares onde a magia mora.";
      for (const q of minhas) botao(q.titulo, { parte: "pagina", item: q.id });
      t.foco = Math.max(0, t.botoes.findIndex((b) => b.vai.item === veioDe?.item));
      volta();
      break;
    }
    case "pagina": {
      const q = PAGINA.get(onde.item ?? "");
      t.titulo = "Página perdida";
      paginado(q ? [`§d${q.titulo}§r\n§7${tipoDaPagina(q)}§r`, ...q.texto.split("\n\n").map((x) => `§f${x}`)] : [""]);
      volta({ parte: "paginas", item: onde.item });
      break;
    }
    case "bencaos": {
      t.titulo = "Bênçãos ativas";
      const minhas = paginasDasBencaos(p);
      paginado(minhas.length ? minhas : ["§7Nenhuma agora.", "§7Vença o guardião de um lugar de poder. Quem lutar leva a bênção do elemento por um tempo, em qualquer lugar."]);
      volta();
      break;
    }
    case "lua": {
      t.titulo = "Lua desta noite";
      t.corpo = lua;
      volta();
      break;
    }
  }
  return t;
}

/** onde cada um deixou o marcador: o livro reabre ali */
export const marcador = new Map<string, Onde>();
const lendo = new Set<string>();
const espera = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

export async function abreGrimorio(p: Player): Promise<void> {
  if (lendo.has(p.id)) return;
  lendo.add(p.id);
  try {
    migrate(p);
    const tem = sobeLivro(p);
    const meu = abertos.get(p.id);
    if (tem) await espera(ABRE);
    let onde: Onde = marcador.get(p.id) ?? { parte: "indice" };
    let veio: Onde | undefined;
    // morreu, saiu ou mudou de dimensão: o livro some (magia/grimorio.ts) e a leitura acaba junto
    while (p.isValid && (!tem || abertos.get(p.id) === meu)) {
      const t = monta(p, onde, veio);
      const f = new Janela().title(t.titulo).body(t.corpo).lateral().foco(t.foco);
      for (const b of t.botoes) f.button(b.texto);
      const r = await f.show(p);
      if (!p.isValid || r.canceled || r.selection === undefined || !t.botoes[r.selection]) break;
      veio = onde;
      const { vai, texto } = t.botoes[r.selection];
      onde = vai;
      viraFolha(p, texto === "Folha anterior" || texto === "§7Voltar");
      marcador.set(p.id, onde);
      sound(p.dimension, "item.book.page_turn", p.location, 0.7, 1.1);
    }
    if (p.isValid && abertos.get(p.id) === meu) fechaLivro(p);
  } catch (e) {
    log("grimório:", String(e));
    if (p.isValid) fechaLivro(p);
  } finally {
    lendo.delete(p.id);
  }
}
