/**
 * Motor de etapas das missões que entregam habilidades (contrato em docs/MISSOES.md). Nasceu do motor das provações
 * (races/provacoes.ts), com estado próprio: não toca na provação em curso.
 *
 * A tentativa vive só na memória. Morte, saída, troca de dimensão, afastamento, reinício do servidor ou erro encerram a
 * tentativa (nunca a conquista): a magia emprestada volta, o cenário é desfeito e os alvos marcados somem. Do jogador só
 * se guarda qual missão ele aceitou (`data.missao`).
 * Teste: scriptevent fendas:simmissao
 */
import { Dimension, Entity, EquipmentSlot, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { FONTE, CONQUISTA, MoldeId } from "../build/fontes";
import { SKILLS, migrate } from "../build/memory";
import { CATALYSTS, maoEsquerda } from "../build/scaling";
import { ABILITIES } from "../classes/abilities";
import { getRT, maxMp } from "../combat/state";
import { getData, markDirty, saveData } from "../core/data";
import { living, log, msg } from "../core/util";
import { aoSoltar } from "../magia/ajustes";
import { emAula, saiuSemConjurar } from "../magia/aula";
import { cancela as cancelaMagia, conjurandoQual, encerraSustentada, estaConjurando, sustentando } from "../magia/conjuracao";
import { conquista, temConquista } from "./concede";
import { faltaParaAula } from "./requisitos";

/** o que se sente de cada participante a cada passo */
export interface Sinais {
  pos: Vector3;
  noChao: boolean;
  naAgua: boolean;
  agachado: boolean;
  noite: boolean;
  /** typeId na mão principal */
  mao: string;
  agora: number;
  /** typeId do bloco ("" = não carregado) */
  bloco: (q: Vector3) => string;
}

/** o que acontece, quando acontece */
export type Fato =
  | { t: "usou"; id: string }
  | { t: "ferido"; dano: number }
  | { t: "bateu"; alvo: Entity }
  /** um alvo marcado por esta tentativa caiu */
  | { t: "matou"; alvo: string }
  | { t: "colocou"; bloco: string; pos: Vector3 };

export interface Participante {
  p: Player;
  id: string;
  /** anotações do molde sobre esta pessoa */
  m: Record<string, any>;
  abilSel?: Record<string, string>;
}

export interface Tentativa<C = any> {
  num: string;
  missao: Missao<C>;
  /** quem usa o mesmo lugar entra na mesma tentativa ou espera */
  lugar: string;
  origem: Vector3;
  /** para onde o cenário se abre, no plano */
  frente: { x: number; z: number };
  dim: Dimension;
  gente: Map<string, Participante>;
  /** etapa e progresso */
  e: number;
  n: number;
  /** anotações do molde sobre a cena */
  m: Record<string, any>;
  fim: number;
  /** povo de quem ensina (vilas) */
  raca?: string;
}

export interface Etapa<C = any> {
  texto: string;
  meta: number;
  entra?: (t: Tentativa<C>) => void;
  /** a cada 4 ticks, por participante */
  passo?: (t: Tentativa<C>, q: Participante, s: Sinais) => void;
  sinal?: (t: Tentativa<C>, q: Participante, f: Fato) => void;
}

export interface Molde<C = any> {
  id: MoldeId;
  /** quantos cabem na mesma tentativa */
  vagas: number;
  /** ticks até o lugar se soltar sozinho */
  dura: number;
  /** quem se afasta mais que isto da origem sai da tentativa */
  raio: number;
  /** monta a cena; devolve o motivo quando aqui não dá */
  prepara: (t: Tentativa<C>) => string | undefined;
  /** alguém entrou: levar ao começo, dizer o que fazer */
  chega: (t: Tentativa<C>, q: Participante) => void;
  etapas: Etapa<C>[];
  /** alguém saiu (a cena continua para os outros) */
  sai?: (t: Tentativa<C>, q: Participante) => void;
  /** desfaz a cena; pode ser chamada com a cena pela metade */
  limpa: (t: Tentativa<C>) => void;
}

export interface Missao<C = any> {
  /** id da habilidade que ela entrega (o mesmo do registro) */
  id: string;
  nome: string;
  /** fala de quem pede e fala do fim */
  pede: string;
  fim: string;
  molde: Molde<C>;
  config: C;
  /** magia emprestada enquanto durar */
  magia?: string;
}

export const MISSOES = new Map<string, Missao>();
export function registraMissao<C>(m: Missao<C>) {
  MISSOES.set(m.id, m);
}

const TAG = "fendas_missao";
const PASSO = 4;
const tentativas = new Set<Tentativa>();
const carimbo = Date.now().toString(36);
let contador = 0;

export const missaoDe = (p: Player): Tentativa | undefined => [...tentativas].find((t) => t.gente.has(p.id));

export function diz(t: Tentativa, texto: string, q?: Participante) {
  for (const x of q ? [q] : t.gente.values()) {
    missaoTeste.avisos.set(x.id, texto);
    if (!x.p.isValid) continue;
    try {
      x.p.onScreenDisplay.setActionBar(texto);
    } catch (e) {
      log("missão: aviso não mostrado", String(e));
    }
  }
}
export function soma(t: Tentativa, n = 1) {
  t.n = Math.min(t.missao.molde.etapas[t.e].meta, t.n + n);
}
/** alvo da missão: some com a tentativa, e a queda dele vira o fato "matou" */
export function marca(t: Tentativa, e: Entity) {
  e.addTag(TAG);
  e.addTag(`${TAG}:${t.num}`);
}

function empresta(t: Tentativa, q: Participante) {
  const magia = t.missao.magia;
  if (!magia) return;
  const d = getData(q.p);
  q.abilSel = d.abilSel && { ...d.abilSel };
  emAula.set(q.id, magia);
  d.abilSel = { ...(d.abilSel ?? {}), cajado: magia, selo: magia, instrumento: magia, arma: magia };
  const r = getRT(q.p);
  r.mp = maxMp(d);
  r.cd.delete(magia);
  msg(q.p, `§bEmprestada enquanto durar: §f${ABILITIES.get(magia)?.name ?? magia}§b.`);
  const catalisador = [q.p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand), maoEsquerda(q.p)].some((it) => CATALYSTS[it?.typeId ?? ""]);
  if (!catalisador && SKILLS[magia].school !== "tecnica") msg(q.p, "§ePegue o catalisador na mão para lançar.");
}

/** tira uma pessoa: devolve a magia e a escolha que ela tinha */
function solta(t: Tentativa, q: Participante, motivo?: string) {
  t.gente.delete(q.id);
  const magia = t.missao.magia;
  // uma aula que tenha tomado o empréstimo no meio não se mexe
  if (magia && emAula.get(q.id) === magia) emAula.delete(q.id);
  try {
    t.missao.molde.sai?.(t, q);
    if (!q.p.isValid) return;
    if (magia) {
      if (conjurandoQual(q.p) === magia) cancelaMagia(q.p, "item");
      if (sustentando(q.p) === magia) encerraSustentada(q.p, "troca");
      const d = getData(q.p);
      d.abilSel = q.abilSel;
      markDirty(q.p);
    }
    if (motivo) msg(q.p, `§7${motivo}`);
  } catch (e) {
    log("missão: saída incompleta", q.id, String(e));
  }
}

/** desfaz a cena e esquece a tentativa */
function fecha(t: Tentativa) {
  if (!tentativas.delete(t)) return;
  try {
    t.missao.molde.limpa(t);
  } catch (e) {
    log("missão: não limpei a cena", t.missao.id, String(e));
  }
  try {
    for (const e of t.dim.getEntities({ tags: [`${TAG}:${t.num}`] })) e.remove();
  } catch (e) {
    log("missão: não recolhi os alvos", t.missao.id, String(e));
  }
}

export function sai(t: Tentativa, id: string, motivo?: string) {
  const q = t.gente.get(id);
  if (q) solta(t, q, motivo);
  if (!t.gente.size) fecha(t);
}
/** encerra a tentativa de todos, sem conquista */
export function cancela(t: Tentativa, motivo?: string) {
  for (const q of [...t.gente.values()]) solta(t, q, motivo);
  fecha(t);
}
/** o jogador desiste da dele */
export function desistir(p: Player): boolean {
  const t = missaoDe(p);
  if (t) sai(t, p.id, "Você deixou a tentativa.");
  const d = getData(p);
  if (d.missao) {
    delete d.missao;
    markDirty(p);
  }
  return !!t;
}

const perto = (t: Tentativa, p: Player) =>
  p.dimension.id === t.dim.id && Math.hypot(p.location.x - t.origem.x, p.location.z - t.origem.z) <= t.missao.molde.raio && Math.abs(p.location.y - t.origem.y) <= t.missao.molde.raio;

/** quem está junto ao fim ganha junto */
function vence(t: Tentativa) {
  const ganham = [...t.gente.values()].filter((q) => q.p.isValid && living(q.p) && perto(t, q.p));
  cancela(t);
  for (const q of ganham) {
    try {
      const d = getData(q.p);
      if (d.missao === t.missao.id) delete d.missao;
      msg(q.p, `§o§7"${t.missao.fim}"`);
      conquista(q.p, t.missao.id);
      markDirty(q.p);
      saveData(q.p);
    } catch (e) {
      log("missão: não entreguei", q.p.name, t.missao.id, String(e));
    }
  }
}

/** depois de qualquer mexida: avança de etapa ou conclui */
function assenta(t: Tentativa) {
  if (!tentativas.has(t)) return;
  const etapas = t.missao.molde.etapas;
  if (t.n < etapas[t.e].meta) return;
  if (t.e + 1 >= etapas.length) return vence(t);
  t.e++;
  t.n = 0;
  diz(t, `§a✔ §7${etapas[t.e].texto}`);
  etapas[t.e].entra?.(t);
}

/** roda um pedaço do molde; erro encerra só a tentativa */
function tenta(t: Tentativa, f: () => void) {
  try {
    f();
    assenta(t);
  } catch (e) {
    log("missão: falhou", t.missao.id, String(e), (e as Error)?.stack ?? "");
    cancela(t, "Algo falhou. Comece de novo.");
  }
}

export interface Opcoes {
  /** nome do lugar: quem pede o mesmo lugar entra junto ou espera */
  lugar: string;
  origem?: Vector3;
  frente?: { x: number; z: number };
  /** povo de quem ensina, quando é o guarda de uma vila (a reputação conta com ele) */
  raca?: string;
  /** comando de teste: vale com a chave desligada */
  teste?: boolean;
  /** a mesma missão montada num lugar de verdade: o quadro é fixo e a cena usa o que já está lá */
  missao?: Missao;
  quadro?: { base: Vector3; f: { x: number; z: number }; s: { x: number; z: number } };
}

/** começa (ou entra em) uma tentativa; devolve o motivo quando não pode */
export function iniciar(p: Player, id: string, o: Opcoes): string | undefined {
  const M = o.missao ?? MISSOES.get(id);
  if (!M) return "Essa missão não existe.";
  if (!CONQUISTA.ligada && !o.teste) return "Essa missão ainda não está aberta.";
  if (missaoDe(p)) return "Você já está numa tentativa.";
  if (emAula.has(p.id)) return "Termine primeiro o que começou.";
  if (!living(p) || p.getGameMode() === GameMode.Spectator) return "Agora não dá.";
  migrate(p);
  const d = getData(p);
  if (temConquista(p, id) || (!SKILLS[id].art && d.learned!.includes(id))) return "Você já sabe isso.";
  const falta = faltaParaAula(p, id, o.raca);
  if (falta.length) return `Falta para tentar: ${falta.join(", ")}.`;

  let t = [...tentativas].find((x) => x.lugar === o.lugar);
  if (t && (t.missao !== M || t.gente.size >= M.molde.vagas || !perto(t, p))) return "Este lugar está ocupado. Espere a outra tentativa acabar.";
  if (!t) {
    const v = o.frente ?? p.getViewDirection();
    const nova: Tentativa = {
      num: `${carimbo}${++contador}`,
      missao: M,
      lugar: o.lugar,
      origem: { ...(o.origem ?? p.location) },
      frente: { x: v.x, z: v.z },
      dim: p.dimension,
      gente: new Map(),
      e: 0,
      n: 0,
      m: o.quadro ? { fixo: o.quadro } : {},
      fim: system.currentTick + M.molde.dura,
      raca: o.raca,
    };
    tentativas.add(nova);
    let nao: string | undefined;
    try {
      nao = M.molde.prepara(nova);
    } catch (e) {
      log("missão: não montei", id, String(e), (e as Error)?.stack ?? "");
      nao = "Algo falhou. Tente de novo.";
    }
    if (nao) {
      fecha(nova);
      return nao;
    }
    t = nova;
  }
  const q: Participante = { p, id: p.id, m: {} };
  t.gente.set(p.id, q);
  d.missao = id;
  markDirty(p);
  saveData(p);
  const nova = t;
  tenta(nova, () => {
    empresta(nova, q);
    msg(p, `§6${M.nome}: §o§7"${M.pede}"`);
    M.molde.chega(nova, q);
    if (nova.gente.size === 1 && nova.e === 0) M.molde.etapas[0].entra?.(nova);
  });
  return undefined;
}

export function sinais(p: Player): Sinais {
  const hora = world.getTimeOfDay();
  return {
    pos: { ...p.location },
    noChao: p.isOnGround,
    naAgua: p.isInWater,
    agachado: p.isSneaking,
    noite: hora >= 13000 && hora < 23000,
    get mao() {
      return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? "";
    },
    agora: system.currentTick,
    bloco: (q) => {
      try {
        return p.dimension.getBlock(q)?.typeId ?? "";
      } catch {
        return ""; // fora do mundo carregado
      }
    },
  };
}

/** um passo de uma tentativa */
function passo(t: Tentativa) {
  if (system.currentTick > t.fim) return cancela(t, "Demorou demais, e o lugar se soltou. Comece de novo.");
  for (const q of [...t.gente.values()]) {
    if (!tentativas.has(t)) return;
    const p = q.p;
    if (!p.isValid) sai(t, q.id);
    else if (!living(p)) sai(t, q.id, "A tentativa acabou. Volte quando estiver de pé.");
    else if (p.getGameMode() === GameMode.Spectator || !perto(t, p)) sai(t, q.id, "Você se afastou: a tentativa acabou.");
    else if (t.missao.magia && emAula.get(q.id) !== t.missao.magia) sai(t, q.id, "A tentativa acabou.");
    else
      tenta(t, () => {
        if (t.missao.magia && !estaConjurando(p)) {
          // a prova não pode parar por falta de mana
          const r = getRT(p);
          const basta = Math.min(60, maxMp(getData(p))); // a magia da lição mais cara custa menos que isto
          if (r.mp < basta) r.mp = basta;
          r.cd.delete(t.missao.magia);
        }
        t.missao.molde.etapas[t.e].passo?.(t, q, sinais(p));
      });
  }
}

function fato(t: Tentativa, id: string, f: Fato) {
  const q = t.gente.get(id);
  const sinal = t.missao.molde.etapas[t.e].sinal;
  if (q && sinal) tenta(t, () => sinal(t, q, f));
}
function deQuem(p: Player, f: Fato) {
  const t = missaoDe(p);
  if (t) fato(t, p.id, f);
}

/** o que o Diário mostra da missão aceita ("" = nenhuma) */
export function diarioMissao(p: Player): string {
  const id = getData(p).missao;
  const M = id ? MISSOES.get(id) : undefined;
  if (!M) return "";
  const linhas = [`§6Missão: §f${M.nome}§r`, `§o§7"${M.pede}"§r`];
  const t = missaoDe(p);
  if (!t) linhas.push(`§7A tentativa acabou. ${FONTE[M.id]?.tarefa ?? ""} Volte ao lugar para tentar de novo.`);
  else
    t.missao.molde.etapas.slice(0, t.e + 1).forEach((e, i) => {
      linhas.push(i < t.e ? `§a✔ §8${e.texto}` : `§e• §f${e.texto}${e.meta > 1 ? ` §e(${Math.floor(t.n)}/${e.meta})` : ""}`);
    });
  return linhas.join("\n");
}

export const missaoTeste = {
  tentativas,
  avisos: new Map<string, string>(),
  passo,
  /** esquece tudo sem limpar nada, como um reinício do servidor */
  reinicio: () => {
    for (const t of tentativas) for (const id of t.gente.keys()) emAula.delete(id);
    tentativas.clear();
  },
  /** remove os alvos de tentativas que já não existem */
  varre,
};

function varre() {
  const vivos = new Set([...tentativas].map((t) => `${TAG}:${t.num}`));
  for (const e of world.getDimension("overworld").getEntities({ tags: [TAG] })) if (!e.getTags().some((x) => vivos.has(x))) e.remove();
}

let ligado = false;
export function startMissoes() {
  if (ligado) return;
  ligado = true;

  aoSoltar.push((p, id) => deQuem(p, { t: "usou", id }));
  const antes = saiuSemConjurar.f;
  saiuSemConjurar.f = (p, id) => {
    antes?.(p, id);
    deQuem(p, { t: "usou", id });
  };

  system.runInterval(() => {
    for (const t of [...tentativas]) {
      try {
        passo(t);
      } catch (e) {
        log("missão: passo falhou", t.missao.id, String(e));
        cancela(t, "Algo falhou. Comece de novo.");
      }
    }
  }, PASSO);
  // sobras de um reinício ou de uma área que estava descarregada
  system.runInterval(() => {
    try {
      varre();
    } catch (e) {
      log("missão: varredura falhou", String(e));
    }
  }, 100);

  const caiu = (id: string, motivo: string) => {
    for (const t of [...tentativas]) if (t.gente.has(id)) sai(t, id, motivo);
  };
  world.afterEvents.entityDie.subscribe((ev) => {
    const e = ev.deadEntity;
    if (!tentativas.size || !e?.isValid) return;
    if (e.typeId === "minecraft:player") return caiu(e.id, "A tentativa acabou. Volte quando estiver de pé.");
    const tags = e.getTags();
    for (const t of [...tentativas]) if (tags.includes(`${TAG}:${t.num}`)) for (const id of [...t.gente.keys()]) fato(t, id, { t: "matou", alvo: e.id });
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => caiu(ev.player.id, "Você se afastou: a tentativa acabou."));
  world.afterEvents.playerLeave.subscribe((ev) => {
    for (const t of [...tentativas]) if (t.gente.has(ev.playerId)) sai(t, ev.playerId);
  });
  world.afterEvents.entityHurt.subscribe((ev) => {
    if (!tentativas.size || ev.damage <= 0 || !ev.hurtEntity.isValid) return;
    const de = ev.damageSource.damagingEntity;
    if (ev.hurtEntity.typeId === "minecraft:player") deQuem(ev.hurtEntity as Player, { t: "ferido", dano: ev.damage });
    if (de?.typeId === "minecraft:player") deQuem(de as Player, { t: "bateu", alvo: ev.hurtEntity });
  });
  world.afterEvents.playerPlaceBlock.subscribe((ev) => {
    if (tentativas.size) deQuem(ev.player, { t: "colocou", bloco: ev.block.typeId, pos: { ...ev.block.location } });
  });
}
