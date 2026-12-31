// Conversa com moradores, guardas e postos de Missões das vilas, na tela de diálogo (ui/dialogo.ts).
// As regras das missões continuam em chains.ts; aqui se decide o que cada NPC diz e o que o jogador pode responder.
import { Player, Vector3 } from "@minecraft/server";
import { CONQUISTA } from "../build/fontes";
import { getData, markDirty } from "../core/data";
import { falaSobreMortos } from "../magia/reacao_mortos";
import { distXZ, hashStr, log, rand } from "../core/util";
import { RACE_BY_ID } from "../races/defs";
import { repTierName } from "../races/reputation";
import { conversa, retratoNpc } from "../ui/dialogo";
import { nearbySites, structureSites } from "../world/placement";
import { CHAINS, ChainDef, SO_UNICO, chainState, contaEntrega, falaCom, rumo, startChain, tryCollectTurnIn, tryTalkAdvance } from "./chains";
import { FALAS } from "./falas_vilas";
import { temaDaVila } from "./historia1";
import { RACE_CHAIN_ORDER } from "./side_quests";

export interface QuemFala {
  tag: string;
  name: string;
  role: string;
  raceId: string;
  /** centro da vila: âncora das caçadas */
  center: Vector3;
}

const PAPEL: Record<string, string> = { missoes: "posto de missões", morador: "gente da vila", guarda: "guarda" };
/** papel visual do NPC (mark_variant e retrato): 0 mercador, 1 mestre, 2 missões, 3/4 moradores, 5 guarda */
export const papelDe = (role: string, tag: string) => (role === "mercador" ? 0 : role === "mestre" ? 1 : role === "missoes" ? 2 : role === "guarda" ? 5 : 3 + (hashStr(tag) & 1));

const SITIOS: Record<string, string> = {
  castelo_ruinas: "um castelo em ruínas",
  forte_bandidos: "um forte de bandidos",
  torre_mago: "a torre de um mago",
  acampamento_bandidos: "um acampamento de bandidos",
  dungeon_cripta_neve: "uma cripta debaixo da neve",
  dungeon_templo_selva: "um templo engolido pela selva",
  dungeon_mina_deserto: "uma mina abandonada na areia",
  dungeon_cripta_afundada: "uma cripta afundada",
};

export function saudacao(p: Player, raceId: string): string {
  const rep = getData(p).rep[raceId] ?? 0;
  return rand.pick(RACE_BY_ID.get(raceId)!.greet[rep >= 67 ? 2 : rep >= 34 ? 1 : 0]);
}
const reputacao = (p: Player, raceId: string) => {
  const rep = getData(p).rep[raceId] ?? 0;
  return `§7Reputação: ${repTierName(rep)}, ${rep} de 100`;
};

/** o que se conta na vila: às vezes um lugar de verdade, a até 400 blocos */
function boato(p: Player, raceId: string, antes: string): string {
  const perto = structureSites()
    .filter((s) => s.status === "done" && s.center && SITIOS[s.type])
    .map((s) => ({ s, d: distXZ(s.center!, p.location) }))
    .filter((q) => q.d <= 400)
    .sort((a, b) => a.d - b.d)[0];
  if (perto && rand.chance(0.5)) {
    const c = perto.s.center!;
    const onde = perto.d < 30 ? "bem aqui do lado" : `a uns ${Math.round(perto.d / 10) * 10} blocos ao ${rumo(c.x - p.location.x, c.z - p.location.z)}`;
    const t = `Dizem que tem ${SITIOS[perto.s.type]} ${onde}. Eu não fui conferir.`;
    if (t !== antes) return t;
  }
  return rand.pick(RACE_BY_ID.get(raceId)!.talk.filter((t) => t !== antes));
}

/** 'Rosa, a Padeira: "fala"' vira recado: os nomes dos NPCs são sorteados, quem entrega é o posto */
export function recado(t: string): string {
  const m = /^([^"\n:]{3,60}):\s*"([\s\S]*)"$/.exec(t);
  if (!m) return t;
  const de = m[1].replace(/^(Uma?|A|O) /, (_x, a: string) => ({ Um: "de um ", Uma: "de uma ", A: "da ", O: "do " })[a]!);
  return `§7Recado ${de === m[1] ? "de " + de : de}:§r\n\n"${m[2]}"`;
}
export const falaInicial = (def: ChainDef) => (def.dialogue?.start ? recado(def.dialogue.start) : FALAS[def.id]?.start ? `"${FALAS[def.id].start}"` : def.steps[0].text);
export const falaFinal = (def: ChainDef) => def.dialogue?.end ?? (FALAS[def.id]?.end ? `"${FALAS[def.id].end}"` : undefined);

/** como está o passo atual, em palavras */
function lembrete(p: Player, id: string, def: ChainDef): string {
  const s = chainState(p, id)!;
  const step = def.steps[s.step];
  const need = step.need ?? 1;
  const linhas = [`§6${def.title}§r`, step.text];
  if (step.type === "kill" && need > 1) linhas.push(`§7Até agora: ${s.have} de ${need}. Os alvos aparecem em volta da vila.`);
  else if (step.type === "kill") linhas.push("§7O alvo aparece em volta da vila.");
  else if (step.type === "collect" && step.item) {
    const { comuns, unicos } = contaEntrega(p, step.item);
    linhas.push(`§7Você tem ${Math.min(need, comuns)} de ${need}.`);
    if (unicos && comuns < need) linhas.push(SO_UNICO);
  }
  else if (step.type === "reach_site" && step.siteType) {
    const site = nearbySites(p.location, { type: step.siteType, regions: 3 })[0];
    if (site) linhas.push(`§7Fica a uns ${Math.round(site.dist / 10) * 10} blocos ao ${rumo(site.cx - p.location.x, site.cz - p.location.z)}.`);
  } else if (step.type === "talk" && !step.npcRace) linhas.push("§7Procure alguém da vila, longe deste posto.");
  return linhas.join("\n\n");
}

/** se a missão acabou e ainda falta ouvir o fim, mostra; false = o jogador fechou a tela */
async function contaFim(p: Player, id: string, q: QuemFala, mostra: Mostra): Promise<boolean> {
  const def = CHAINS.get(id)!;
  const s = chainState(p, id);
  const fim = falaFinal(def);
  if (!s?.done || !s.recado || !fim) return true;
  const r = await mostra(fim, ["Até a próxima"]);
  if (r < 0) return false; // fechou sem ler: o recado continua guardado
  s.recado = false;
  markDirty(p);
  return true;
}
type Mostra = (fala: string, respostas: string[]) => Promise<number>;

/** passo "talk" com este NPC: fala, resposta do jogador e avanço. Só avança se a conversa for até o fim */
async function assunto(p: Player, id: string, q: QuemFala, mostra: Mostra): Promise<void> {
  const def = CHAINS.get(id)!;
  const passo = chainState(p, id)!.step;
  const f = FALAS[id]?.passos[passo];
  if (f) {
    const r = await mostra(`"${f.fala}"`, f.respostas ? f.respostas.map((x) => x.botao) : ["Entendi"]);
    if (r < 0) return;
    if (f.respostas) {
      const s = chainState(p, id)!;
      s.resp = { ...s.resp, [passo]: r }; // a história futura pode cobrar isto
      markDirty(p);
      if ((await mostra(`"${f.respostas[r].volta}"`, ["Entendi"])) < 0 && !p.isValid) return;
    }
  }
  if (!p.isValid || chainState(p, id)?.step !== passo || chainState(p, id)?.done) return;
  tryTalkAdvance(p, q.tag, q.raceId, id);
  const s = chainState(p, id)!;
  if (s.done) {
    // o fim contado por alguém da vila que pediu espera o jogador voltar ao posto
    const fim = falaFinal(def);
    if (q.raceId === donoDe(def) || (fim && /^"/.test(fim))) await contaFim(p, id, q, mostra);
  } else await mostra(lembrete(p, id, def), ["Combinado"]);
}
const donoDe = (def: ChainDef) => def.raceId ?? /^vila_(\w+):/.exec(def.id)?.[1];

async function moradorOuGuarda(p: Player, q: QuemFala, mostra: Mostra) {
  let corpo = `"${falaSobreMortos(p, q.raceId) ?? saudacao(p, q.raceId)}"\n\n${reputacao(p, q.raceId)}`;
  let ultimo = "";
  for (;;) {
    const temas = falaCom(p, q.tag, q.raceId).slice(0, 2);
    const extra = temaDaVila(p, q);
    const n = temas.length + (extra ? 1 : 0);
    const golpe = q.role === "guarda" && CONQUISTA.ligada && ganchos.golpe ? 1 : 0;
    const r = await mostra(corpo, [...temas.map((id) => FALAS[id]?.passos[chainState(p, id)!.step]?.pergunta ?? `Sobre "${CHAINS.get(id)!.title}"`), ...(extra ? [extra.botao] : []), "O que se conta por aqui?", ...(golpe ? ["Me mostra um golpe"] : []), "§7Até mais"]);
    if (r < 0 || !p.isValid || r === n + 1 + golpe) return;
    if (golpe && r === n + 1) return ganchos.golpe!(p, q, mostra);
    if (extra && r === temas.length) {
      extra.ouviu();
      corpo = `"${extra.fala}"`;
      continue;
    }
    if (r === n) {
      ultimo = boato(p, q.raceId, ultimo);
      corpo = `"${ultimo}"`;
      continue;
    }
    return assunto(p, temas[r], q, mostra);
  }
}

async function postoDeMissoes(p: Player, q: QuemFala, mostra: Mostra) {
  const ordem = (RACE_CHAIN_ORDER[q.raceId] ?? []).filter((id) => CHAINS.has(id));
  for (const id of ordem) if (!(await contaFim(p, id, q, mostra))) return;
  if (!p.isValid) return;
  // missão de outra vila que termina falando com este povo
  const deFora = falaCom(p, q.tag, q.raceId).find((id) => donoDe(CHAINS.get(id)!) !== q.raceId);
  if (deFora) {
    const r = await mostra(`"${saudacao(p, q.raceId)}"`, [FALAS[deFora]?.passos[chainState(p, deFora)!.step]?.pergunta ?? "Trago um recado", "Vim ver o posto"]);
    if (r < 0 || !p.isValid) return;
    if (r === 0) return assunto(p, deFora, q, mostra);
  }
  const alvo = ordem.find((id) => !chainState(p, id)?.done);
  if (!alvo) return void (await mostra(`"${saudacao(p, q.raceId)}"\n\nPor enquanto, a vila não tem mais nada para pedir. Obrigado por tudo o que você fez aqui.\n\n${reputacao(p, q.raceId)}`, ["§7Até mais"]));
  const def = CHAINS.get(alvo)!;
  if (!chainState(p, alvo)) {
    const r = await mostra(falaInicial(def), ["Pode contar comigo", "§7Agora não"]);
    if (r !== 0 || !p.isValid || !startChain(p, alvo, q.center)) return;
    return void (await mostra(lembrete(p, alvo, def), ["Combinado"]));
  }
  const step = def.steps[chainState(p, alvo)!.step];
  if (step.type === "collect" && step.item && contaEntrega(p, step.item).comuns >= (step.need ?? 1)) {
    const r = await mostra(lembrete(p, alvo, def), [`Entregar (${step.need ?? 1})`, "§7Ainda não"]);
    if (r !== 0 || !p.isValid) return;
    tryCollectTurnIn(p, alvo);
    if (chainState(p, alvo)!.done) return void (await contaFim(p, alvo, q, mostra));
  }
  await mostra(lembrete(p, alvo, def), ["§7Até mais"]);
}

/** o trabalho que a vila tem, para quem foi recusado por falta de confiança */
export const trabalhoDaVila = (p: Player, q: QuemFala, mostra: Mostra) => postoDeMissoes(p, q, mostra);

const falando = new Set<string>();
/** as provações (races/provacoes.ts) entram aqui; este arquivo não as importa, para não fechar um ciclo */
export const ganchos: {
  vila?: (p: Player, q: QuemFala, mostra: Mostra) => Promise<boolean>;
  /** true = seguir para os pergaminhos */
  mestre?: (p: Player, q: QuemFala) => Promise<boolean>;
  /** com a chave CONQUISTA ligada o guarda mostra um golpe (world/vila_ensino.ts) */
  golpe?: (p: Player, q: QuemFala, mostra: Mostra) => Promise<void>;
} = {};

/** quem é Mestre: a provação vem antes da loja. true = abrir a loja */
export async function mestreDaVila(p: Player, q: QuemFala): Promise<boolean> {
  if (falando.has(p.id)) return false;
  const pid = p.id;
  falando.add(pid);
  try {
    return (await ganchos.mestre?.(p, q)) ?? true;
  } catch (e) {
    log("vila: conversa do mestre interrompida", String(e));
    return false;
  } finally {
    falando.delete(pid);
  }
}

/** `mostra` só é trocada nos testes: jogador simulado não responde formulário */
export async function falaNaVila(p: Player, q: QuemFala, mostra?: Mostra): Promise<void> {
  if (falando.has(p.id)) return;
  const pid = p.id;
  falando.add(pid);
  try {
    const m: Mostra = mostra ?? ((fala, resp) => conversa(p, `${q.name}, ${PAPEL[q.role] ?? "gente da vila"}`, fala, resp, retratoNpc(RACE_BY_ID.get(q.raceId)!.idx, papelDe(q.role, q.tag))));
    if (await ganchos.vila?.(p, q, m)) return;
    await (q.role === "missoes" ? postoDeMissoes(p, q, m) : moradorOuGuarda(p, q, m));
  } catch (e) {
    log("vila: conversa interrompida", String(e));
  } finally {
    falando.delete(pid);
  }
}
