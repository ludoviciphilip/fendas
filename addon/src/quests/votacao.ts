// Votação do grupo (regras do Luis, 2026-12-22): só vota quem está presente, no mínimo 3; voto secreto, só o placar aparece;
// empate leva a uma segunda rodada entre as empatadas; novo empate não muda nada e a votação fica para outro dia; decisão definitiva.
// Quem votou em quê não é salvo nem escrito no log.
import { Player, Vector3, system, world } from "@minecraft/server";
import { ActionFormData, uiManager } from "@minecraft/server-ui";
import { abreForm } from "../ui/abre";
import { worldGet, worldSet } from "../core/data";
import { broadcast, dist, log, msg, showTitle, sound, todayKey } from "../core/util";
import { FOCO, clareia } from "../ui/janela";

const T = "textures/ui/fendas/";
export const MINIMO = 3;
const RAIO = 24;
const LONGE = 48; // afastou-se mais que isso: deixou a votação
const TEMPO = 20 * 120;

export interface Opcao {
  nome: string;
  /** o que se sabe dela antes de votar; até ~110 letras, ou encosta nas cartas na tela pequena */
  texto: string;
  /** 4 letras: textura fig_<figura> */
  figura: string;
  /** o que o Diário conta depois */
  depois: string;
}
export interface Votacao {
  id: string;
  pergunta: string;
  texto: string;
  opcoes: Opcao[]; // 2 ou 3
  /** muda o mundo; roda uma vez só */
  decide?: (opcao: number) => void;
  /** ensaio: vale com uma pessoa e não grava nada */
  ensaio?: boolean;
}
export interface Decisao {
  id: string;
  pergunta: string;
  nome: string;
  depois: string;
  figura: string;
  placar: [string, number][];
  presentes: string[];
  t: number;
}
export const decisoes = (): Decisao[] => worldGet<Decisao[]>("decisoes", []);
export const decidida = (id: string) => decisoes().find((d) => d.id === id);
const adiadas = () => worldGet<Record<string, string>>("votacoes_adiadas", {});

/** conta os votos; `null` = empate entre as opções devolvidas */
export function apura(votos: number[], n: number): { placar: number[]; venceu: number | null; empate: number[] } {
  const placar = Array.from({ length: n }, (_, i) => votos.filter((v) => v === i).length);
  const max = Math.max(...placar);
  const topo = placar.flatMap((q, i) => (q === max ? [i] : []));
  return { placar, venceu: topo.length === 1 ? topo[0] : null, empate: topo };
}

interface Sessao {
  v: Votacao;
  centro: Vector3;
  dim: string;
  eleitores: Map<string, string>;
  votos: Map<string, number>;
  /** índices das opções em jogo nesta rodada */
  jogo: number[];
  rodada: 1 | 2;
  fim: number;
  aberta: Set<string>;
  /** tick em que a cédula de quem foi pensar volta */
  volta: Map<string, number>;
  aoFim: (r: Resultado) => void;
}
export type Resultado = { tipo: "decidida"; opcao: number; placar: number[] } | { tipo: "empate" | "cancelada" };
let S: Sessao | undefined;
export const emVotacao = () => !!S;
const minimo = (v: Votacao) => (v.ensaio ? 1 : MINIMO);
const vivos = (s: Sessao) => world.getAllPlayers().filter((p) => s.eleitores.has(p.id));

/** por que não dá para votar agora; undefined = pode */
export function impedimento(v: Votacao, presentes: number): string | undefined {
  if (S) return "Já há uma votação acontecendo.";
  if (!v.ensaio && decidida(v.id)) return "Isto já foi decidido, e não há volta.";
  if (!v.ensaio && adiadas()[v.id] === todayKey()) return "O grupo se dividiu. Voltem outro dia, com a cabeça fria.";
  if (presentes < minimo(v)) return `Uma decisão assim pede pelo menos ${MINIMO} pessoas aqui. Agora são ${presentes}.`;
  return undefined;
}
export function abreVotacao(p: Player, v: Votacao): Promise<Resultado> | undefined {
  const ps = p.dimension.getPlayers({ location: p.location, maxDistance: RAIO });
  const nao = impedimento(v, ps.length);
  if (nao) return void msg(p, "§7" + nao);
  return new Promise((aoFim) => {
    S = { v, centro: { ...p.location }, dim: p.dimension.id, eleitores: new Map(ps.map((q) => [q.id, q.name])), votos: new Map(), jogo: v.opcoes.map((_, i) => i), rodada: 1, fim: system.currentTick + TEMPO, aberta: new Set(), volta: new Map(), aoFim };
    log(`votação ${v.id}: aberta com ${ps.length}`);
    for (const q of ps) sound(q.dimension, "block.bell.hit", q.location, 0.8, 0.6);
  });
}

// ---------------- tela ----------------
/** duas opções ocupam as cartas das pontas */
const casas = (n: number) => (n === 2 ? [0, 2] : [0, 1, 2]);
export function montaTela(pergunta: string, corpo: string, op: Opcao[], sel: number, confirmar: string, fechar: string, pontos?: string[]): { titulo: string; corpo: string; botoes: [string, string?][] } {
  const b: [string, string?][] = Array.from({ length: 8 }, () => ["-"]);
  casas(op.length).forEach((c, i) => {
    b[c] = [(i === sel ? FOCO + "§r" : "") + clareia(op[i].nome), `${T}fig_${op[i].figura}`];
    if (pontos) b[5 + c] = [pontos[i]];
  });
  b[3] = [confirmar];
  b[4] = [fechar];
  return { titulo: "fvot:nada" + pergunta, corpo: clareia(corpo), botoes: b };
}
async function mostra(p: Player, t: ReturnType<typeof montaTela>): Promise<number | undefined> {
  const f = new ActionFormData().title(t.titulo).body(t.corpo);
  for (const [txt, ic] of t.botoes) ic ? f.button(txt, ic) : f.button(txt);
  const r = await abreForm(p, f, "votação");
  return r.canceled ? undefined : r.selection;
}
const PAUSA = 20 * 10;
function pausa(s: Sessao, id: string) {
  s.aberta.add(id);
  s.volta.set(id, system.currentTick + PAUSA);
}
/** contagem até a cédula voltar: dez bolinhas que se apagam, uma por segundo */
export function contagem(ticks: number): string {
  const n = Math.max(0, Math.min(10, Math.ceil(ticks / 20)));
  return `§6${"●".repeat(n)}§8${"○".repeat(10 - n)} §7A votação volta em §f${n}§7 s`;
}
async function cedula(s: Sessao, p: Player) {
  if (s.aberta.has(p.id)) return;
  s.aberta.add(p.id);
  const { rodada } = s;
  const op = s.jogo.map((i) => s.v.opcoes[i]);
  const vale = () => S === s && s.rodada === rodada && p.isValid && s.eleitores.has(p.id) && !s.votos.has(p.id);
  let sel = -1;
  let certeza = false;
  try {
    while (vale()) {
      const intro = rodada === 2 ? "Empate. Conversem, e escolham de novo entre as que ficaram." : s.v.texto;
      const corpo = sel < 0 ? `${intro}\n§7O voto é secreto. No fim, só o placar aparece.` : certeza ? `§6${op[sel].nome}§r\nTem certeza? Depois de votar, não dá para mudar.` : `§6${op[sel].nome}§r\n${op[sel].texto}`;
      const r = await mostra(p, montaTela(s.v.pergunta, corpo, op, sel, sel < 0 ? "-" : certeza ? "Sim, é o meu voto" : "Votar", "Pensar mais"));
      if (r === undefined || r === 4) break;
      const i = casas(op.length).indexOf(r);
      if (i >= 0) (sel = i), (certeza = false);
      else if (r === 3 && sel >= 0) {
        if (!certeza) certeza = true;
        else if (vale()) vota(p.id, s.jogo[sel]);
      }
    }
  } catch (e) {
    log("cédula interrompida", String(e));
  }
  // fechou para pensar: volta sozinha daqui a pouco, dando tempo de conversar
  if (vale()) pausa(s, p.id);
}
/** exportada para o teste */
export function vota(id: string, opcao: number) {
  if (!S || !S.eleitores.has(id) || S.votos.has(id) || !S.jogo.includes(opcao)) return;
  S.votos.set(id, opcao);
}

// ---------------- andamento ----------------
function encerra(s: Sessao, r: Resultado) {
  S = undefined;
  s.aoFim(r);
}
function fecha(s: Sessao) {
  const ps = vivos(s);
  for (const p of ps) {
    try {
      uiManager.closeAllForms(p);
    } catch {}
  }
  if (s.votos.size < minimo(s.v)) {
    for (const p of ps) msg(p, "§7A votação parou: ficou gente de menos. Nada mudou.");
    log(`votação ${s.v.id}: cancelada`);
    return encerra(s, { tipo: "cancelada" });
  }
  const { placar, venceu, empate } = apura([...s.votos.values()], s.v.opcoes.length);
  if (venceu === null) {
    if (s.rodada === 1) {
      Object.assign(s, { rodada: 2, jogo: empate, fim: system.currentTick + TEMPO });
      s.votos.clear();
      s.aberta.clear();
      s.volta.clear();
      for (const p of ps) {
        showTitle(p, "§6Empate", { subtitle: "§7Conversem. Haverá uma segunda rodada.", fadeInDuration: 8, stayDuration: 60, fadeOutDuration: 12 });
        pausa(s, p.id);
      }
      return;
    }
    if (!s.v.ensaio) worldSet("votacoes_adiadas", { ...adiadas(), [s.v.id]: todayKey() });
    for (const p of ps) msg(p, "§7Outro empate. Nada muda por enquanto. A pergunta fica aberta para outro dia.");
    return encerra(s, { tipo: "empate" });
  }
  const o = s.v.opcoes[venceu];
  if (!s.v.ensaio) {
    const d: Decisao = { id: s.v.id, pergunta: s.v.pergunta, nome: o.nome, depois: o.depois, figura: o.figura, placar: s.v.opcoes.map((q, i) => [q.nome, placar[i]]), presentes: [...s.eleitores.values()], t: Date.now() };
    worldSet("decisoes", [...decisoes(), d]);
    try {
      s.v.decide?.(venceu);
    } catch (e) {
      log(`votação ${s.v.id}: a mudança no mundo falhou`, String(e));
    }
    broadcast(`§6✦ §7O grupo decidiu: §f${o.nome}§7. Está no Diário, em §fO que decidimos§7.`);
  }
  log(`votação ${s.v.id}: decidida ${placar.join("-")}`);
  for (const p of ps) {
    sound(p.dimension, "block.bell.hit", p.location, 1, 0.5);
    system.runTimeout(() => {
      if (p.isValid) void mostra(p, montaTela(s.v.pergunta, `§6${o.nome}§r\n${o.depois}`, s.v.opcoes, venceu, "-", "Fechar", placar.map((n) => (n ? "●".repeat(n) : "○")))).catch(() => {});
    }, 12);
  }
  encerra(s, { tipo: "decidida", opcao: venceu, placar });
}
function tick() {
  const s = S;
  if (!s) return;
  for (const p of vivos(s)) if (p.dimension.id !== s.dim || dist(p.location, s.centro) > LONGE) {
    s.eleitores.delete(p.id);
    s.votos.delete(p.id);
    msg(p, "§7Você se afastou e deixou a votação.");
  }
  const ps = vivos(s);
  const aqui = new Set(ps.map((p) => p.id));
  for (const id of [...s.eleitores.keys()]) if (!aqui.has(id)) s.eleitores.delete(id), s.votos.delete(id);
  if (s.eleitores.size < minimo(s.v) || s.votos.size >= s.eleitores.size || system.currentTick >= s.fim) return fecha(s);
  const falta = Math.ceil((s.fim - system.currentTick) / 20);
  for (const p of ps) {
    const volta = s.votos.has(p.id) ? undefined : s.volta.get(p.id);
    if (volta !== undefined && system.currentTick >= volta) s.volta.delete(p.id), s.aberta.delete(p.id);
    else if (volta !== undefined) {
      p.onScreenDisplay.setActionBar(`${contagem(volta - system.currentTick)}\n§7Votaram §f${s.votos.size}§7 de §f${s.eleitores.size}§7. Restam ${falta} segundos.`);
      continue;
    }
    p.onScreenDisplay.setActionBar(`§7Votaram §f${s.votos.size}§7 de §f${s.eleitores.size}§7. Restam ${falta} segundos.`);
    if (!s.votos.has(p.id)) void cedula(s, p);
  }
}
export function startVotacao() {
  system.runInterval(() => {
    try {
      tick();
    } catch (e) {
      log("votação falhou", String(e));
    }
  }, 10);
}

/** ensaio da tela e das regras: vale com uma pessoa e não grava nada (/fendas:votar) */
export const ENSAIO: Votacao = {
  id: "ensaio",
  ensaio: true,
  pergunta: "Onde passar a noite?",
  texto: "Isto é um ensaio. Nada muda no mundo.",
  opcoes: [
    { nome: "Perto do fogo", figura: "dlb0", texto: "Quente, claro e visível de longe. Por todos.", depois: "A lenha durou até de manhã. Alguém ficou de vigia sem ninguém pedir." },
    { nome: "Na torre", figura: "dla2", texto: "Alta e fechada. A escada range.", depois: "Ninguém dormiu direito, mas a vista valeu." },
    { nome: "Na estrada", figura: "doc2", texto: "Sem parar, enquanto houver lua.", depois: "Andaram a noite toda e chegaram antes do sol." },
  ],
};
