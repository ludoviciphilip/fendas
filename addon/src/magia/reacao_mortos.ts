/**
 * Como os povos encaram a necromancia (docs/RACAS.md). Só custa respeito perto da vila ou de gente de quem a
 * detesta, com teto por dia, e o que se perdeu volta aos poucos: a porta nunca se fecha de vez.
 */
import { Player } from "@minecraft/server";
import { PlayerData, getData, markDirty, worldGet } from "../core/data";
import { distXZ, isOverworld, log, msg, rand, todayKey } from "../core/util";
import { RACE_BY_ID, RACES } from "../races/defs";

export type Postura = "detesta" | "tolera" | "respeita";
export const POSTURA: Record<string, Postura> = {
  feerico: "detesta", // vivem enquanto alguém lembra o nome: erguer quem já partiu é usar um nome sem permissão
  ventano: "detesta", // carregam a culpa de ter acorrentado quem não pediu para ficar
  herdeiro: "detesta", // sem magia no sangue, só têm uns aos outros: os mortos se enterram e ficam enterrados
  mudapele: "tolera", // o que morre volta para a terra; um osso que anda é estranho, mas não é afronta deles
  forjado: "tolera", // também são corpos postos de pé sem terem pedido, e ainda estão pensando nisso
  shadar: "respeita", // vivem na Sombra, guardam a dor no corpo e não devem nada aos deuses
};

/** perda por vez, teto por povo no mesmo dia, o que volta a cada dia novo e o respiro entre duas perdas (ms) */
export const REGRA = { perda: 3, tetoDia: 9, volta: 3, respiro: 30000, raioVila: 48, raioGente: 16 };

const FALAS: Record<Postura, string[]> = {
  detesta: ["Deixe os mortos onde eles estão.", "Isso já foi gente de alguém.", "Aqui não. Aqui nós lembramos os nomes deles.", "Quem chama de volta o que partiu vai ter de devolver um dia."],
  tolera: ["Não é coisa minha. Só não traga para perto da porta.", "Ossos andando... já vi coisa mais estranha cair do céu."],
  respeita: ["Você pede à sombra com educação. Poucos pedem.", "Ele desbota devagar, mas obedece. Trate-o bem."],
};
const SAUDA: Record<Postura, string> = {
  detesta: "Senti o cheiro de terra revirada antes de ver você. Fale, mas fale depressa.",
  tolera: "Contaram que os ossos seguem você. Cada um com as suas companhias.",
  respeita: "A sombra reconhece quem não finge que a morte é longe.",
};

type Necro = NonNullable<PlayerData["necro"]>;
function livro(p: Player): Necro {
  const d = getData(p);
  const n = (d.necro ??= { dia: todayKey(), hoje: {}, devido: {} });
  if (n.dia !== todayKey()) {
    for (const [r, v] of Object.entries(n.devido)) {
      const volta = Math.min(REGRA.volta, v);
      d.rep[r] = Math.min(100, (d.rep[r] ?? 0) + volta);
      if (v - volta > 0) n.devido[r] = v - volta;
      else delete n.devido[r];
    }
    n.dia = todayKey();
    n.hoje = {};
    markDirty(p);
  }
  return n;
}
/** devolve o que já venceu mesmo para quem nunca mais tocou em ossos */
export function viraDiaDosMortos(p: Player) {
  if (getData(p).necro) livro(p);
}

export interface Perto {
  povo: string;
  /** quem pode falar; sem nome = alguém da vila */
  nome?: string;
}
/** vilas e gente dos povos perto do jogador */
export function povosPerto(p: Player): Perto[] {
  const out = new Map<string, Perto>();
  try {
    for (const e of p.dimension.getEntities({ type: "fendas:npc", location: p.location, maxDistance: REGRA.raioGente })) {
      const v = (e.getComponent("minecraft:variant") as { value?: number } | undefined)?.value;
      const r = v === undefined ? undefined : RACES[v];
      if (r && !out.has(r.id)) out.set(r.id, { povo: r.id, nome: e.nameTag.split("\n")[0].split(" §7—")[0] || undefined });
    }
  } catch (e) {
    log("necromancia: gente por perto", String(e));
  }
  if (isOverworld(p.dimension))
    for (const v of worldGet<{ raceId: string; center: { x: number; z: number } }[]>("villages", []))
      if (!out.has(v.raceId) && distXZ(p.location, v.center as { x: number; y: number; z: number }) <= REGRA.raioVila) out.set(v.raceId, { povo: v.raceId });
  return [...out.values()];
}

const ultima = new Map<string, number>();
/** chamado a cada magia de necromancia que de fato saiu; `perto` só para o teste */
export function usouNecromancia(p: Player, perto = povosPerto(p)): void {
  if (!perto.length) return;
  const d = getData(p);
  const n = livro(p);
  for (const q of perto) {
    const postura = POSTURA[q.povo];
    const povo = RACE_BY_ID.get(q.povo);
    if (!postura || !povo) continue;
    const chave = `${p.id}|${q.povo}`;
    if (Date.now() - (ultima.get(chave) ?? 0) < REGRA.respiro) continue;
    ultima.set(chave, Date.now());
    msg(p, `${povo.color}${q.nome ?? "Alguém na vila"}§r§7: "${rand.pick(FALAS[postura])}"`);
    if (postura !== "detesta") continue;
    const rep = d.rep[q.povo] ?? 0;
    const perde = Math.min(REGRA.perda, rep, REGRA.tetoDia - (n.hoje[q.povo] ?? 0));
    if (perde > 0) {
      d.rep[q.povo] = rep - perde;
      n.hoje[q.povo] = (n.hoje[q.povo] ?? 0) + perde;
      n.devido[q.povo] = (n.devido[q.povo] ?? 0) + perde;
    }
    if (!n.avisado) {
      n.avisado = true;
      msg(p, `§cErguer os mortos perto de quem detesta isso custa respeito. §7Vale para os ${povo.plural} e para outros povos como eles, perto das vilas e da sua gente. Longe deles, nada muda. O que se perde volta um pouco a cada dia.`);
    } else if (perde > 0) msg(p, `§7Os ${povo.plural} viram. Sua reputação com eles caiu.`);
    markDirty(p);
  }
}

/** o morador comenta, se o jogador anda mexendo com os mortos */
export function falaSobreMortos(p: Player, povo: string): string | undefined {
  const n = getData(p).necro;
  const postura = POSTURA[povo];
  if (!n || !postura) return undefined;
  if (postura === "detesta") return n.devido[povo] ? SAUDA.detesta : undefined;
  return rand.chance(0.35) ? SAUDA[postura] : undefined;
}

export const mortosTeste = { ultima, livro };
