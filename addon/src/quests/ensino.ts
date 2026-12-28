/**
 * Quem ensina fora da Academia e da Abadia (moradoras, coven, Mestres e guardas de vila): o que cada um tem a ensinar,
 * a conversa em lista curta e o começo da lição. As lições estão em quests/moldes/licoes_casas.ts.
 * Só vale com a chave CONQUISTA ligada.
 */
import { Player, Vector3 } from "@minecraft/server";
import { Destino, FONTE, porDestino } from "../build/fontes";
import { SKILLS, migrate } from "../build/memory";
import { ABILITIES } from "../classes/abilities";
import { getData } from "../core/data";
import { msg } from "../core/util";
import { temConquista } from "./concede";
import { MISSOES, Opcoes, desistir, iniciar, missaoDe } from "./etapas";
import { SEM_LUGAR } from "./moldes/comum";
import { faltaParaAula } from "./requisitos";

export type Mostra = (fala: string, respostas: string[]) => Promise<number>;

export interface Licao {
  id: string;
  /** o nome, ou só a pista no que é surpresa */
  rotulo: string;
  surpresa: boolean;
  falta: string[];
}
export interface Onde {
  /** quem pede o mesmo lugar entra junto ou espera */
  key: string;
  origem?: Vector3;
  frente?: { x: number; z: number };
  /** povo de quem ensina (vilas) */
  raca?: string;
  /** onde a lição monta no lugar de verdade; se não couber, procura espaço em volta da origem */
  noLugar?: (id: string) => Partial<Opcoes> | undefined;
}

const sabe = (p: Player, id: string) => !SKILLS[id].art && !!getData(p).learned?.includes(id);
export const jaTem = (p: Player, id: string) => temConquista(p, id) || sabe(p, id);
export function licaoDe(p: Player, id: string, raca?: string): Licao {
  const f = FONTE[id];
  return { id, surpresa: !!f.surpresa, rotulo: f.surpresa ? f.pista : (ABILITIES.get(id)?.name ?? id), falta: faltaParaAula(p, id, raca) };
}
/** o que ainda há a aprender nestes lugares: primeiro o que já dá para tentar */
export function licoesEm(p: Player, destinos: Destino[], raca?: string): Licao[] {
  migrate(p);
  return destinos
    .flatMap(porDestino)
    .filter((id) => MISSOES.has(id) && !jaTem(p, id))
    .map((id) => licaoDe(p, id, raca))
    .sort((a, b) => Number(!!a.falta.length) - Number(!!b.falta.length));
}

/** "ok" ou o motivo de não começar */
export function pedeAula(p: Player, id: string, onde: Onde): string {
  const base: Opcoes = { lugar: onde.key, origem: onde.origem, frente: onde.frente, raca: onde.raca };
  const proprio = onde.noLugar?.(id);
  if (proprio) {
    const r = iniciar(p, id, { ...base, ...proprio });
    // só vale procurar outro canto quando o problema é o lugar (alguém construiu ali)
    if (r !== SEM_LUGAR) return r ?? "ok";
  }
  return iniciar(p, id, base) ?? "ok";
}

export interface Voz {
  /** fala ao abrir a lista */
  oi: string;
  /** não há mais nada a ensinar */
  nada: string;
  /** recusa quem ainda não pode */
  cedo: string;
  /** começou */
  vai: string;
}
/** quem é de um povo: o que fazer quando falta confiança */
export interface Trabalho {
  fala: string;
  botao: string;
  abre: () => Promise<void>;
}
const POR_VEZ = 4;
const faltaReputacao = (l: Licao) => l.falta.some((f) => f.startsWith("ser "));

/** oferta de uma lição: o que é, o que falta e o começo. true = a conversa acabou */
export async function oferece(p: Player, m: Mostra, l: Licao, voz: Voz, onde: Onde, trabalho?: Trabalho): Promise<boolean> {
  const M = MISSOES.get(l.id)!;
  const nome = l.surpresa ? `§d${l.rotulo}§r` : `§6${l.rotulo}§r`;
  const historia = l.surpresa ? "" : `"${M.pede}"\n§7${FONTE[l.id].tarefa}`;
  const sobre = historia ? `${nome}\n${historia}` : nome;
  if (l.falta.length) {
    const rep = !!trabalho && faltaReputacao(l);
    // fala curta, nome e o que falta primeiro (cabem na primeira tela); o convite de trabalho e a história vêm depois
    const depois = [rep ? trabalho!.fala : "", historia].filter(Boolean).join("\n\n");
    const r = await m(`${voz.cedo}\n${nome}\n§cFalta: ${l.falta.join(", ")}.§r${depois ? `\n\n${depois}` : ""}`, [...(rep ? [trabalho!.botao] : []), "Voltar"]);
    if (rep && r === 0 && p.isValid) {
      await trabalho!.abre();
      return true;
    }
    return r < 0 || !p.isValid;
  }
  const r = await m(sobre, ["Começar", "§7Voltar"]);
  if (r !== 0 || !p.isValid) return r < 0 || !p.isValid;
  const res = pedeAula(p, l.id, onde);
  if (res !== "ok") msg(p, `§7${res}`);
  else msg(p, voz.vai);
  return true;
}

/** a lista curta. false = a pessoa pediu para voltar ao assunto anterior */
export async function conversaLicoes(p: Player, m: Mostra, linhas: () => Licao[], voz: Voz, onde: Onde, trabalho?: Trabalho): Promise<boolean> {
  let pagina = 0;
  for (;;) {
    const todas = linhas();
    const t = missaoDe(p);
    if (pagina * POR_VEZ >= todas.length) pagina = 0;
    const vista = todas.slice(pagina * POR_VEZ, (pagina + 1) * POR_VEZ);
    const extra = [...(todas.length > POR_VEZ ? ["Outras lições"] : []), ...(t ? ["§cDeixar a lição em curso"] : []), "§7Voltar"];
    const r = await m(todas.length ? voz.oi : voz.nada, [...vista.map((l) => `${l.surpresa ? "§d" : ""}${l.rotulo}${l.falta.length ? " §4(ainda falta)" : ""}`), ...extra]);
    if (r < 0 || !p.isValid) return true;
    if (r < vista.length) {
      if (await oferece(p, m, vista[r], voz, onde, trabalho)) return true;
      continue;
    }
    const escolha = extra[r - vista.length];
    if (escolha === "Outras lições") pagina++;
    else if (escolha === "§cDeixar a lição em curso") {
      desistir(p);
      return true;
    } else return false;
  }
}
