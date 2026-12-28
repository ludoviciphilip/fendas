// O que a tela mostra sobre conquistar habilidades: "de onde vem" da ficha, pistas do Diário e a prévia do teste.
// Regras: pista sempre, nome do lugar só depois de visitado, e surpresa nunca ganha nome nem lugar.
// Importa pouco de propósito: a ficha é lida por quase todo o jogo.
import { ItemStack, Player } from "@minecraft/server";
import { CONQUISTA, FONTE, Fonte, LUGARES } from "../build/fontes";
import { ORIGIN_KIT, SKILLS, reqDe } from "../build/memory";
import { weaponKind } from "../build/scaling";
import { ABILITIES } from "../classes/abilities";
import { CLASS_BY_ID } from "../classes/defs";
import { total } from "../combat/state";
import { ATTR_NAMES, AttrKey, PlayerData, getData } from "../core/data";
import { temConquista } from "../quests/concede";
import type { Aba, Estrela } from "./diario";

/** quem pediu no /fendas:teste para ver as telas como ficarão; some ao reiniciar */
export const previa = new Set<string>();
export const comChave = (p: Player) => CONQUISTA.ligada || previa.has(p.id);
/** ui/menu.ts preenche (o teste não importa o menu) */
export const telas: { loja?: (p: Player) => Promise<void>; diario?: (p: Player) => Promise<void> } = {};

const sabe = (p: Player, id: string) => !!getData(p).learned?.includes(id) || temConquista(p, id);

/** começo do registro do sítio descoberto (data.discoveries) de cada lugar */
const SITIOS: Partial<Record<Fonte["destino"], string>> = {
  academia: "academia_magia", prova_final: "academia_magia", ala_ruinas: "academia_magia", observatorio: "academia_magia",
  abadia: "abadia_alagada", alquimista: "casa_alquimica", circulo_druida: "circulo_druida", casa_torta: "casa_bruxa_torta", casa_toco: "casa_bruxa_toco", palafita: "casa_bruxa_palafita",
  coven: "coven", acampamento: "acampamento_bandidos", forte: "forte_bandidos", castelo: "castelo_ruinas", torre: "torre_mago", masmorra: "dungeon_",
};

/** as vilas não anotam visita: conta a reputação, que só existe para quem já tratou com aquele povo */
export function visitou(p: Player, id: string): boolean {
  const f = FONTE[id];
  if (!f) return false;
  const d = getData(p);
  if (f.destino === "mercador") return true;
  if (f.destino === "guarda") return Object.values(d.rep ?? {}).some((v) => v > 0);
  if (f.destino.startsWith("vila_")) return (d.rep?.[f.destino.slice(5)] ?? 0) > 0;
  const comeco = f.tema ? `dungeon_${f.tema}` : SITIOS[f.destino];
  return !!comeco && !!d.discoveries?.some((s) => s.startsWith(comeco));
}

const lugarDe = (p: Player, id: string) => (!FONTE[id].surpresa && visitou(p, id) ? LUGARES[FONTE[id].destino].nome : "");

/** uma frase para quem ainda não tem a habilidade; "" para quem já tem */
export function deOnde(p: Player, id: string): string {
  const f = FONTE[id];
  if (!f || sabe(p, id)) return "";
  if (f.destino === "mercador") return "O Mercador da Fenda vende.";
  const lugar = lugarDe(p, id);
  return lugar ? `${f.pista} §7(${lugar})` : f.pista;
}

/** quanto custa chegar lá: chefe e fim de masmorra ficam para depois */
const PESO: Partial<Record<Fonte["destino"], number>> = {
  guarda: 0, acampamento: 0, forte: 2, castelo: 3, masmorra: 3, torre: 2, coven: 2, circulo_druida: 2, observatorio: 3, ala_ruinas: 4, prova_final: 6,
};
const peso = (d: Fonte["destino"]) => (d.startsWith("chefe_") ? 8 : PESO[d] ?? 1);

/** famílias de arma que a pessoa tem: o kit da origem e o que está na mochila */
function armas(p: Player, d: PlayerData): Set<string> {
  const itens: (ItemStack | undefined)[] = (ORIGIN_KIT[d.cls] ?? []).map((id) => {
    try {
      return new ItemStack(id, 1);
    } catch {
      return undefined;
    }
  });
  const box = p.getComponent("minecraft:inventory")?.container;
  for (let i = 0; box && i < box.size; i++) itens.push(box.getItem(i));
  return new Set(itens.filter((i) => i).map((i) => weaponKind(i)));
}

/** pontos de atributo que ainda contam como "quase tenho" */
const QUASE = 4;

function nota(p: Player, d: PlayerData, tem: Set<string>, id: string): number {
  const f = FONTE[id];
  const m = SKILLS[id];
  const req = reqDe(d, id);
  const falta = req.reduce((n, [k, v]) => n + Math.max(0, v - total(d, k)), 0);
  // sem limite de nível, "ao alcance" é o que dez níveis (ou chegar ao 20) pagam
  const livres = (d.pts ?? 0) + 2 * Math.max(10, 20 - d.lvl);
  const origem = CLASS_BY_ID.get(d.cls)?.attrs ?? {};
  const afim = req.length ? req.reduce((n, [k]) => n + (origem[k] ?? 0), 0) / req.length : 0;
  const semArma = m.art && m.weapon && m.weapon !== "melee" && !tem.has(m.weapon);
  // primeiro o que os atributos já permitem ou quase; o resto só desempata dentro de cada faixa
  const faixa = falta > livres ? 3 : semArma || falta > QUASE ? 2 : falta ? 1 : 0;
  return faixa * 100 + peso(f.destino) + falta - afim + (f.surpresa ? 2 : 0) - (visitou(p, id) ? 2 : 0);
}

export interface Pista {
  id: string;
  /** nome da estrela: nunca diz qual é quando é surpresa */
  nome: string;
  texto: string;
}

/** quando a mesma frase serve a várias habilidades, a estrela leva o nome do rumor */
const RUMOR: Partial<Record<Fonte["destino"], string>> = {
  guarda: "Golpe de sentinela", acampamento: "Golpe tomado", forte: "Lâmina com nome", castelo: "Manual esquecido", masmorra: "Golpe enterrado",
};

/** poucas por vez: uma por lugar, no máximo uma surpresa, as que mais combinam com quem lê */
export function pistasDe(p: Player, quantas = 4): Pista[] {
  const d = getData(p);
  const tem = armas(p, d);
  const abertas = Object.keys(FONTE).filter((id) => SKILLS[id] && FONTE[id].destino !== "mercador" && !sabe(p, id));
  const notas = new Map(abertas.map((id) => [id, nota(p, d, tem, id)]));
  abertas.sort((a, b) => notas.get(a)! - notas.get(b)!);
  const lugares = new Set<string>();
  const frases = new Set<string>();
  const out: Pista[] = [];
  let surpresas = 0;
  for (const id of abertas) {
    if (out.length >= quantas) break;
    const f = FONTE[id];
    if (lugares.has(f.destino) || frases.has(f.pista) || (f.surpresa && surpresas)) continue;
    lugares.add(f.destino);
    frases.add(f.pista);
    if (f.surpresa) {
      surpresas++;
      out.push({ id, nome: "Um sussurro", texto: f.pista });
      continue;
    }
    // a mesma frase serve a várias: aí a anotação não sabe qual virá
    const varias = abertas.filter((x) => FONTE[x].pista === f.pista).length > 1;
    const m = SKILLS[id];
    const nome = varias ? RUMOR[f.destino] ?? (m.school === "tecnica" ? "Um golpe" : "Uma magia") : ABILITIES.get(id)?.name ?? "Um rumor";
    const lugar = lugarDe(p, id);
    const falta = varias ? [] : reqDe(d, id).filter(([k, v]) => total(d, k) < v).map(([k, v]) => `${ATTR_NAMES[k]} ${v}`);
    out.push({
      id,
      nome,
      texto: [f.pista, lugar ? `§7Já estive lá: ${lugar}.` : "§7Ainda não sei onde fica.", ...(falta.length ? [`§7Para usar, preciso chegar a ${falta.join(" e ")}.`] : [])].join("\n\n"),
    });
  }
  return out;
}

/** a seção de conquistas, na mesma constelação do Diário (serve no controle e na tela pequena) */
export function abaConquistas(p: Player, missao: string, quadro: () => Promise<void>): Aba {
  const estrela = (nome: string, texto: string): Estrela => ({ nome, luz: "acesa", figura: "doc2", texto });
  return {
    nome: "Conquistas",
    estrelas: [
      estrela("Missão em curso", missao || "Nenhuma missão aberta.\n\nQuem sabe fazer alguma coisa costuma pedir um favor antes de ensinar."),
      ...pistasDe(p).map((q) => estrela(q.nome, q.texto)),
      { ...estrela("Missões do Quadro", "Os pedidos pregados no quadro."), luz: "acesa", abre: quadro },
    ],
  };
}
