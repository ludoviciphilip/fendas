// ======================= ENSINO NA ACADEMIA =======================
// Aulas do Mestre de Feitiços, livros da biblioteca, prova final (Meteoro) e Tempestade no fundo da ala em ruínas.
// As janelas só chamam as funções exportadas, que o fendas:simensino testa direto.
// Nada da aula ou da prova é gravado além da aula paga: morte, saída, troca de dimensão e reinício acabam com o resto.
import { BlockVolume, Dimension, Entity, EntityDamageCause, EquipmentSlot, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { CONQUISTA, Destino, FONTE, porDestino } from "../build/fontes";
import { SKILLS, learn, migrate, missingReq, semRequisito } from "../build/memory";
import { temConquista } from "../quests/concede";
import { MISSOES, desistir, missaoDe } from "../quests/etapas";
import { comecaLicao } from "../quests/moldes/licoes";
import { faltaParaAula } from "../quests/requisitos";
import { CATALYSTS, catalystFor, mainhand } from "../build/scaling";
import { ABILITIES } from "../classes/abilities";
import { hurtHooks } from "../combat/combat";
import { getRT, maxMp } from "../combat/state";
import { getData, markDirty, saveData } from "../core/data";
import { danoDoMod, fxFor, hashStr, isOverworld, living, log, msg, rng, showTitle, vidaNoGolpe } from "../core/util";
import { aoSoltar } from "../magia/ajustes";
import { TAG_ALVO, TAG_PROVA, emAula, saiuSemConjurar } from "../magia/aula";
import { cancela, conjurandoQual, encerraSustentada, estaConjurando, sustentando } from "../magia/conjuracao";
import { exclusiva, magiasDe, ondeAprende, precoDaAula } from "../magia/onde_aprende";
import { FORCA_DE, forcaDe } from "../magia/forcas";
import { daSuprema } from "../magia/supremas";
import { spawnMob } from "../realm/mobs";
import { confirmaCompra } from "../ui/ficha";
import { Janela } from "../ui/janela";
import { countItem, shopMenu } from "../ui/menu";
import { RACE_BY_ID } from "../races/defs";
import { ATENDE, Sitio, TAG_ACADEMIA, academias, naCaixa, pacificaEm, pontoNoMundo } from "./academia";
import { ACADEMIA } from "./academia_dados";
import { MARCOS } from "./vila_layouts";

export type { Sitio };
export const DURA_AULA = 20 * 180;
export const DURA_PROVA = 20 * 240;
export const PROVA_MINIMO = 6;
export const ONDAS = [2, 3, 3];
const PENA = "fendas:pena_celeste";
const nomeDe = (id: string) => ABILITIES.get(id)?.name ?? id;

export const naAcademia = (s: Sitio, p: Player) => isOverworld(p.dimension) && (pacificaEm(s.center, p.location) || naCaixa(s.center, ACADEMIA.ruina, p.location));

function pagaPenas(p: Player, n: number): boolean {
  if (countItem(p, PENA) < n) return false;
  const inv = p.getComponent("minecraft:inventory")!.container!;
  for (let i = 0; i < inv.size && n > 0; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== PENA) continue;
    const t = Math.min(n, it.amount);
    n -= t;
    if (t === it.amount) inv.setItem(i, undefined);
    else {
      it.amount -= t;
      inv.setItem(i, it);
    }
  }
  return true;
}
const sabe = (p: Player, id: string) => !!getData(p).learned?.includes(id);
const falta = (p: Player, id: string) => (semRequisito.has(p.id) ? [] : missingReq(p, id));
/** atrás de quem sai da aula com a magia na mão ou no ar */
function solta(p: Player, id: string) {
  if (conjurandoQual(p) === id) cancela(p, "item");
  if (sustentando(p) === id) encerraSustentada(p, "troca");
}
function mana(p: Player) {
  getRT(p).mp = maxMp(getData(p));
}
function remove(es: Entity[]) {
  for (const e of es)
    try {
      if (e.isValid) e.remove();
    } catch {}
}

// ---------------- aula ----------------
/** onde se dá aula: a Academia e a Abadia usam o mesmo sistema */
export interface Casa {
  onde: "academia" | "milagre";
  /** "na Academia" */
  lugar: string;
  dentro: (s: Sitio, p: Player) => boolean;
  /** arma o que a magia pede para ser praticada */
  alvos: (a: Aula) => void;
}
export const CASA_ACADEMIA: Casa = {
  onde: "academia",
  lugar: "na Academia",
  dentro: (s, p) => naAcademia(s, p),
  alvos: (a) => {
    if (PEDE_ALVO.includes(a.id)) bonecos(a);
  },
};
export interface Aula {
  casa: Casa;
  p: Player;
  s: Sitio;
  id: string;
  acertos: number;
  precisa: number;
  fim: number;
  alvos: Entity[];
}
export const aulas = new Map<string, Aula>();
/** estas não saem sem um alvo, e a área é pacífica: o Mestre arma bonecos */
const PEDE_ALVO = ["raio_saltador", "maldicao_elo", "maldicao_peso", "maldicao_silencio", "ler_inimigo", "sentenca"];
const DICA: Record<string, string> = {
  trocar_material: "§7Leve na mochila uma pilha de pedras ou tábuas e olhe para um bloco de outro material.",
  arma_mudada: "§7Empunhe uma arma na mão principal e o cajado na outra.",
  veu_esquecido: "§7Ela só sai longe de qualquer briga.",
  fio_destino: "§7Lance num lugar a céu aberto.",
  flutuar: "§7Use uma vez para começar e outra para parar; cada começo conta.",
  voar: "§7Use uma vez para decolar e outra para pousar; cada decolagem conta. Sem sair da Academia.",
  ponte_mana: "§7Use uma vez para erguer e outra para soltar; cada começo conta.",
  mao_mana: "§7Use uma vez para agarrar e outra para soltar; cada começo conta.",
};

export interface LinhaAula {
  id: string;
  nome: string;
  preco: number;
  falta: string[];
  paga: boolean;
}
/** o que o Mestre ainda pode ensinar a este jogador: pagas primeiro, depois por preço */
export function linhasDoMestre(p: Player, casa: Casa = CASA_ACADEMIA): LinhaAula[] {
  migrate(p);
  const pagas = getData(p).ensino?.pagas ?? [];
  return magiasDe(casa.onde)
    .filter((id) => !sabe(p, id))
    .map((id) => ({ id, nome: nomeDe(id), paga: pagas.includes(id), preco: pagas.includes(id) ? 0 : precoDaAula(id), falta: falta(p, id) }))
    .sort((a, b) => Number(b.paga) - Number(a.paga) || a.preco - b.preco);
}

function bonecos(a: Aula) {
  const rel = ACADEMIA.npcs.mestre;
  // no corredor entre as carteiras
  for (const dx of [-1, 1]) {
    const q = pontoNoMundo(a.s.center, rel);
    const pos = { x: q.x + dx + 0.5, y: q.y, z: q.z - 4 + 0.5 };
    try {
      const e = a.p.dimension.spawnEntity("minecraft:husk", pos);
      e.addTag(TAG_ALVO);
      e.addTag(TAG_ACADEMIA);
      e.nameTag = "§7Alvo de treino";
      // parado, sem força e sem poder ser ferido
      for (const [ef, amp] of [["slowness", 255], ["weakness", 255], ["resistance", 4]] as const) e.addEffect(ef, DURA_AULA + 200, { amplifier: amp, showParticles: false });
      a.alvos.push(e);
    } catch (err) {
      log("academia: boneco falhou", String(err));
    }
  }
}

/** "ok" ou o motivo de não começar; cobra só na primeira vez */
export function comecaAula(p: Player, s: Sitio, id: string, casa: Casa = CASA_ACADEMIA): string {
  migrate(p);
  if (CONQUISTA.ligada) return "§7Aqui não se cobra mais: peça a lição ao Mestre.";
  if (ondeAprende(id) !== casa.onde) return "§7O Mestre não ensina essa magia.";
  if (sabe(p, id)) return "§7Você já sabe essa magia.";
  if (aulas.has(p.id) || provas.has(p.id)) return "§7Termine primeiro o que começou.";
  if (!casa.dentro(s, p)) return `§7A aula é ${casa.lugar}.`;
  const f = falta(p, id);
  if (f.length) return `§cFalta para essa aula: ${f.join(", ")}.`;
  const d = getData(p);
  const pagas = ((d.ensino ??= {}).pagas ??= []);
  if (!pagas.includes(id)) {
    if (!pagaPenas(p, precoDaAula(id))) return "§cPenas insuficientes.";
    pagas.push(id);
    markDirty(p);
    saveData(p);
  }
  const precisa = (ABILITIES.get(id)?.cd ?? 0) > 200 ? 1 : 3;
  const a: Aula = { casa, p, s, id, acertos: 0, precisa, fim: system.currentTick + DURA_AULA, alvos: [] };
  aulas.set(p.id, a);
  emAula.set(p.id, id);
  casa.alvos(a);
  mana(p);
  getRT(p).cd.delete(id);
  d.abilSel = { ...(d.abilSel ?? {}), cajado: id, selo: id, instrumento: id, arma: id };
  msg(p, `§bAula de ${nomeDe(id)}: §flance com sucesso ${precisa === 1 ? "uma vez" : `${precisa} vezes`} aqui ${casa.lugar}, em até 3 minutos.`);
  const escola = SKILLS[id].school;
  if (!catalystFor(p, escola)) msg(p, escola === "cancao" ? "§ePegue um instrumento na mão para tocar." : escola === "milagre" ? "§ePegue um selo na mão para lançar." : "§ePegue um cajado ou uma varinha na mão para lançar.");
  if (DICA[id]) msg(p, DICA[id]);
  return "ok";
}

export function encerraAula(p: Player, aviso = true) {
  const a = aulas.get(p.id);
  if (!a) return;
  aulas.delete(p.id);
  emAula.delete(p.id);
  remove(a.alvos);
  if (!p.isValid) return;
  solta(p, a.id);
  if (aviso) msg(p, "§7A aula acabou sem a magia. As penas continuam valendo: fale com o Mestre para repetir de graça.");
}

/** a magia saiu de verdade */
export function acertoNaAula(p: Player, id: string) {
  const a = aulas.get(p.id);
  if (!a || a.id !== id || !a.casa.dentro(a.s, p) || system.currentTick > a.fim) return;
  if (++a.acertos < a.precisa) {
    getRT(p).cd.delete(id);
    mana(p);
    return;
  }
  aulas.delete(p.id);
  emAula.delete(p.id);
  remove(a.alvos);
  const d = getData(p);
  if (d.ensino?.pagas) d.ensino.pagas = d.ensino.pagas.filter((x) => x !== id);
  learn(p, id);
  markDirty(p);
  saveData(p);
  showTitle(p, "§bMagia aprendida", { subtitle: `§f${nomeDe(id)}`, fadeInDuration: 8, stayDuration: 45, fadeOutDuration: 12 });
  if (!d.equip?.includes(id)) {
    // fora da memória ela sai da mão agora: o que estiver sustentado não teria como ser encerrado
    if (sustentando(p) === id) encerraSustentada(p, "troca");
    msg(p, "§7Sem vaga livre: equipe no Diário, em Habilidades e Memória.");
  }
}

// ---------------- prova final ----------------
export interface Prova {
  p: Player;
  s: Sitio;
  centro: Vector3;
  onda: number;
  ecos: Entity[];
  fim: number;
  /** quando a próxima leva aparece */
  em: number;
}
export const provas = new Map<string, Prova>();

export function estadoProva(p: Player) {
  migrate(p);
  const aprendidas = magiasDe("academia").filter((id) => sabe(p, id)).length;
  const f = falta(p, "meteoro");
  return { aprendidas, falta: f, feita: sabe(p, "meteoro"), pode: !sabe(p, "meteoro") && aprendidas >= PROVA_MINIMO && !f.length };
}

export function comecaProva(p: Player, s: Sitio): string {
  if (CONQUISTA.ligada) return "§7A prova agora é uma lição do Mestre.";
  const e = estadoProva(p);
  if (e.feita) return "§7Você já passou na prova.";
  if (!e.pode) return `§cAinda não: ${e.aprendidas}/${PROVA_MINIMO} magias da Academia${e.falta.length ? `; ${e.falta.join(", ")}` : ""}.`;
  if (aulas.has(p.id) || provas.has(p.id)) return "§7Termine primeiro o que começou.";
  if ([...provas.values()].some((q) => q.s.key === s.key)) return "§7O observatório está ocupado. Espere a outra prova acabar.";
  if (!naAcademia(s, p)) return "§7A prova é dentro da Academia.";
  const q = pontoNoMundo(s.center, ACADEMIA.centroObservatorio);
  const centro = { x: q.x + 0.5, y: q.y, z: q.z + 0.5 };
  provas.set(p.id, { p, s, centro, onda: 0, ecos: [], fim: system.currentTick + DURA_PROVA, em: system.currentTick + 60 });
  p.teleport(centro);
  mana(p);
  msg(p, "§bProva final: §fdesfaça os três grupos de ecos do observatório em até 4 minutos. §7Só a magia conta: leve o catalisador na mão principal.");
  if (!CATALYSTS[mainhand(p)?.typeId ?? ""]) msg(p, "§ePegue um cajado ou uma varinha na mão.");
  return "ok";
}

export function encerraProva(p: Player, passou: boolean) {
  const v = provas.get(p.id);
  if (!v) return;
  provas.delete(p.id);
  remove(v.ecos);
  if (!p.isValid) return;
  if (!passou) {
    msg(p, "§7A prova acabou sem vitória. Fale com o Mestre para tentar de novo.");
    return;
  }
  learn(p, "meteoro");
  saveData(p);
  showTitle(p, "§6Prova vencida", { subtitle: "§fVocê aprendeu Meteoro", fadeInDuration: 10, stayDuration: 60, fadeOutDuration: 15 });
  if (!getData(p).equip?.includes("meteoro")) msg(p, "§7Sem vaga livre: equipe no Diário, em Habilidades e Memória.");
}

function leva(v: Prova) {
  const n = ONDAS[v.onda++];
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + v.onda;
    const e = spawnMob(v.p.dimension, "espectro_vento", { x: v.centro.x + Math.cos(a) * 4, y: v.centro.y, z: v.centro.z + Math.sin(a) * 4 }, { tag: TAG_PROVA, hpmul: 0.6, dmgmul: 0.6, name: "§dEco da Prova" });
    if (!e) continue;
    e.addTag(TAG_ACADEMIA);
    v.ecos.push(e);
  }
  mana(v.p);
}

/** um passo da prova (o intervalo chama; o teste também) */
export function passoProva(v: Prova) {
  const p = v.p;
  if (!p.isValid || !living(p) || !isOverworld(p.dimension) || system.currentTick > v.fim) return encerraProva(p, false);
  if (Math.hypot(p.location.x - v.centro.x, p.location.z - v.centro.z) > 14 || Math.abs(p.location.y - v.centro.y) > 10) return encerraProva(p, false);
  v.ecos = v.ecos.filter((e) => e.isValid);
  for (const e of v.ecos) if (Math.hypot(e.location.x - v.centro.x, e.location.z - v.centro.z) > 9 || Math.abs(e.location.y - v.centro.y) > 6) e.teleport(v.centro);
  if (!v.ecos.length) {
    if (v.onda >= ONDAS.length) return encerraProva(p, true);
    if (!v.em) v.em = system.currentTick + 40;
    else if (system.currentTick >= v.em) {
      v.em = 0;
      leva(v);
    }
  }
  if (!estaConjurando(p)) p.onScreenDisplay.setActionBar(`§bProva §f${Math.max(1, v.onda)}/${ONDAS.length} §7· ${tempo(v.fim)}`);
}
const tempo = (fim: number) => {
  const s = Math.max(0, Math.ceil((fim - system.currentTick) / 20));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
};

// ---------------- biblioteca ----------------
const ESTANTES = ["minecraft:bookshelf", "minecraft:chiseled_bookshelf", "minecraft:lectern"];
const achados = new Map<string, Vector3[]>();
/** três estantes ou púlpitos à vista perto da bibliotecária, sempre os mesmos para a mesma Academia */
export function pontosDosLivros(dim: Dimension, s: Sitio): Vector3[] {
  const k = `${s.key}:${s.center.y}`;
  const ja = achados.get(k);
  if (ja) return ja;
  const b = pontoNoMundo(s.center, ACADEMIA.npcs.bibliotecaria);
  let todos: Vector3[] = [];
  try {
    todos = [...dim.getBlocks(new BlockVolume({ x: b.x - 10, y: b.y, z: b.z - 3 }, { x: b.x + 9, y: b.y + 8, z: b.z + 10 }), { includeTypes: ESTANTES }, false).getBlockLocationIterator()];
  } catch {
    return []; // ainda não carregou
  }
  const aVista = todos.filter((q) =>
    [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1]].some(([x, y, z]) => dim.getBlock({ x: q.x + x, y: q.y + y, z: q.z + z })?.isAir)
  );
  const r = rng(hashStr("livros" + s.key));
  const ordem = aVista.sort((p, q) => p.y - q.y || p.x - q.x || p.z - q.z).map((q) => ({ q, n: r.next() })).sort((p, q) => p.n - q.n);
  // ao alcance de quem está no chão ou no mezanino
  const bons = ordem.map((o) => o.q).filter((q) => q.y - b.y <= 1 || (q.y - b.y >= 6 && q.y - b.y <= 7));
  const out: Vector3[] = [];
  for (const longe of [5, 2, 1])
    for (const q of bons) if (out.length < 3 && out.every((o) => Math.hypot(o.x - q.x, o.y - q.y, o.z - q.z) >= longe)) out.push(q);
  if (out.length === 3) achados.set(k, out);
  return out;
}
export const esqueceLivros = () => achados.clear();

export const livrosDe = (p: Player, s: Sitio): number[] => getData(p).ensino?.livros?.[s.key] ?? [];
export const livrosFaltam = (p: Player, s: Sitio) => 3 - livrosDe(p, s).length;

/** abre o livro `i`; devolve a magia aprendida (ou undefined, sem gastar o livro) */
export function abreLivro(p: Player, s: Sitio, i: number): string | undefined {
  migrate(p);
  if (livrosDe(p, s).includes(i)) return undefined;
  const novas = magiasDe("academia").filter((id) => forcaDe(id) === "media" && !exclusiva(id) && !sabe(p, id));
  if (!novas.length) {
    msg(p, "§7O livro não traz nada que você já não saiba.");
    return undefined;
  }
  const prontas = novas.filter((id) => !falta(p, id).length);
  const de = prontas.length ? prontas : novas;
  const id = de[Math.floor(Math.random() * de.length)];
  const d = getData(p);
  (((d.ensino ??= {}).livros ??= {})[s.key] ??= []).push(i);
  if (d.ensino.pagas) d.ensino.pagas = d.ensino.pagas.filter((x) => x !== id);
  if (aulas.get(p.id)?.id === id) encerraAula(p, false);
  learn(p, id);
  markDirty(p);
  saveData(p);
  msg(p, `§dUm livro esquecido na estante ensina: §f${nomeDe(id)}§d.`);
  if (falta(p, id).length) msg(p, `§7Para usar, falta: ${falta(p, id).join(", ")}.`);
  return id;
}

export const falaBibliotecaria = (p: Player, s: Sitio) => {
  const n = livrosFaltam(p, s);
  return n <= 0 ? "Você já achou os três livros que eu tinha para mostrar." : n === 1 ? "Ainda falta um livro. Procure nas estantes e no púlpito." : `Há ${n} livros esperando por você nas estantes e púlpitos.`;
};

// ---------------- Tempestade ----------------
export const bauDoFundo = (s: Sitio) => pontoNoMundo(s.center, MARCOS.academia.chests[0]);
/** uma vez por jogador; devolve true se entregou */
export function pegaTempestade(p: Player): boolean {
  const it = daSuprema(p, "tempestade");
  if (!it) return false;
  const sobra = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (sobra) p.dimension.spawnItem(sobra, p.location);
  msg(p, "§6No fundo do baú há um pergaminho com o seu nome: §fTempestade§6.");
  return true;
}

// ---------------- lições (chave CONQUISTA ligada): quem ensina não cobra ----------------
const DESTINOS: Record<Casa["onde"], Destino[]> = { academia: ["academia", "prova_final", "observatorio"], milagre: ["abadia"] };
export interface Licao {
  id: string;
  /** o que aparece na lista: o nome, ou só a pista no que é surpresa */
  rotulo: string;
  surpresa: boolean;
  falta: string[];
}
function faltaDaLicao(p: Player, id: string): string[] {
  const out = faltaParaAula(p, id);
  if (FONTE[id].destino === "prova_final" && !semRequisito.has(p.id)) {
    const n = porDestino("academia").filter((x) => sabe(p, x) || temConquista(p, x)).length;
    if (n < PROVA_MINIMO) out.push(`${PROVA_MINIMO} lições da Academia (${n}/${PROVA_MINIMO})`);
  }
  return out;
}
/** o que esta casa ainda tem a ensinar: primeiro o que já dá para tentar */
export function licoesDe(p: Player, onde: Casa["onde"]): Licao[] {
  migrate(p);
  return DESTINOS[onde]
    .flatMap((d) => porDestino(d))
    .filter((id) => MISSOES.has(id) && !temConquista(p, id) && (!!SKILLS[id].art || !sabe(p, id)))
    .map((id) => ({ id, surpresa: !!FONTE[id].surpresa, rotulo: FONTE[id].surpresa ? FONTE[id].pista : nomeDe(id), falta: faltaDaLicao(p, id) }))
    .sort((a, b) => Number(!!a.falta.length) - Number(!!b.falta.length));
}
export interface CasaDeLicao {
  onde: Casa["onde"];
  key: string;
  /** ponto do desenho no mundo */
  no: (a: { dx: number; dy: number; dz: number }) => Vector3;
}
const RECUSA = "§o§7\"Ainda não. Volte quando puder sustentar o que pede.\"§r ";
/** "ok" ou a fala de recusa */
export function pedeLicao(p: Player, casa: CasaDeLicao, id: string): string {
  if (!licoesDe(p, casa.onde).some((l) => l.id === id)) return "§7Essa lição não é daqui.";
  const falta = faltaDaLicao(p, id);
  if (falta.length) return `${RECUSA}§cFalta: ${falta.join(", ")}.`;
  if (aulas.has(p.id) || provas.has(p.id)) return "§7Termine primeiro o que começou.";
  const nao = comecaLicao(p, id, { key: `${casa.onde}:${casa.key}`, no: casa.no });
  return nao ? `§7${nao}` : "ok";
}

export interface Rosto {
  titulo: string;
  retrato: string;
  fala: string;
}
export async function janelaLicoes(p: Player, casa: CasaDeLicao, rosto: Rosto, extra?: { texto: string; abre: () => Promise<void> }): Promise<void> {
  const linhas = licoesDe(p, casa.onde);
  const t = missaoDe(p);
  const botoes: { texto: string; faz: () => Promise<void> | void }[] = [];
  if (extra) botoes.push({ texto: extra.texto, faz: extra.abre });
  if (t) botoes.push({ texto: "§cDeixar a lição em curso", faz: () => void desistir(p) });
  for (const l of linhas) {
    const nome = l.surpresa ? `§d${l.rotulo}` : l.rotulo;
    const estado = l.falta.length ? "§4ainda falta" : "§2pode tentar";
    botoes.push({
      texto: `${nome}\n${estado}`,
      faz: async () => {
        const c = new Janela().title("Lição").body(l.surpresa ? `§d${l.rotulo}${l.falta.length ? "\n\n§7Você ainda não está pronto." : ""}` : `§f${l.rotulo}\n§7${FONTE[l.id].tarefa}${l.falta.length ? `\n\n§cFalta: ${l.falta.join(", ")}.` : ""}`);
        c.button(l.falta.length ? "§7Pedir assim mesmo" : "§aComeçar");
        c.button("§7Voltar");
        const r = await c.show(p);
        if (!p.isValid || r.canceled) return;
        if (r.selection !== 0) return janelaLicoes(p, casa, rosto, extra);
        const res = pedeLicao(p, casa, l.id);
        if (res !== "ok") msg(p, res);
      },
    });
  }
  const prontas = linhas.filter((l) => !l.falta.length).length;
  const nova = new Janela().title(rosto.titulo).retrato(rosto.retrato).body(`§f"${rosto.fala}"\n§7Pode tentar agora: §f${prontas}§7. Ainda falta para: §f${linhas.length - prontas}§7.`);
  for (const b of botoes) nova.button(b.texto);
  nova.button("§7Voltar");
  const r = await nova.show(p);
  if (r.canceled || r.selection === undefined || !p.isValid) return;
  await botoes[r.selection]?.faz();
}

/** quem pagou uma aula e não terminou recebe as Penas de volta, uma vez; a lição agora é de graça */
export function devolvePenas(p: Player): number {
  if (!CONQUISTA.ligada) return 0;
  const d = getData(p);
  const pagas = d.ensino?.pagas;
  if (!pagas?.length) return 0;
  // o preço do tempo em que se cobrava
  const total = pagas.reduce((n, id) => {
    const req = Math.max(0, ...Object.values(SKILLS[id]?.req ?? {}).map(Number));
    const forte = FORCA_DE[id] === "forte" && SKILLS[id]?.school !== "milagre";
    return n + Math.round((15 + Math.max(0, req - 8) * 2) * (forte ? 1.5 : 1));
  }, 0);
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return 0;
  d.ensino!.pagas = [];
  markDirty(p);
  saveData(p);
  for (let resta = total; resta > 0; resta -= 64) {
    const sobra = inv.addItem(new ItemStack(PENA, Math.min(64, resta)));
    if (sobra) p.dimension.spawnItem(sobra, p.location);
  }
  msg(p, `§aAs aulas não se cobram mais: §f${total} Penas Celestes§a voltaram para você.`);
  return total;
}

// ---------------- janelas ----------------
async function janelaMestre(p: Player, s: Sitio, nome: string, foco?: number): Promise<void> {
  if (CONQUISTA.ligada) {
    const rosto = { titulo: "Mestre de Feitiços", retrato: `r${RACE_BY_ID.get("shadar")!.idx}p1`, fala: "Aqui ninguém paga. Aprende quem faz." };
    return janelaLicoes(p, { onde: "academia", key: s.key, no: (a) => pontoNoMundo(s.center, a) }, rosto);
  }
  const linhas = linhasDoMestre(p);
  const e = estadoProva(p);
  const penas = countItem(p, PENA);
  const f = new Janela().foco(foco).title("Mestre de Feitiços").retrato(`r${RACE_BY_ID.get("shadar")!.idx}p1`)
    .body(`§7Você tem §e${penas} Penas Celestes§7. A aula empresta a magia; ela fica com você quando sair da sua mão.`);
  const temProva = !e.feita;
  if (temProva) f.button(e.pode ? "§6Prova final\n§2pronta" : `§6Prova final\n§7${e.aprendidas}/${PROVA_MINIMO} magias${e.falta.length ? ` · ${e.falta.join(", ")}` : ""}`);
  for (const l of linhas) f.button(`${l.nome}\n${l.paga ? "§2aula paga" : `${penas >= l.preco ? "§2" : "§4"}${l.preco} penas`}${l.falta.length ? ` §4· ${l.falta.join(", ")}` : ""}`, "textures/items/pergaminho");
  f.button("§7Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined || !p.isValid) return;
  if (temProva && r.selection === 0) {
    const c = new Janela().title("Prova final").body(`§7Três grupos de ecos no observatório, em até 4 minutos. Só a magia conta. Quem vence aprende §6Meteoro§7.\n\n§7Precisa de ${PROVA_MINIMO} magias da Academia (você tem ${e.aprendidas}) e da exigência de Meteoro${e.falta.length ? `. §cFalta: ${e.falta.join(", ")}` : ""}§7.`);
    if (e.pode) c.button("§aComeçar a prova");
    c.button("§7Voltar");
    const q = await c.show(p);
    if (!p.isValid || q.canceled) return;
    if (e.pode && q.selection === 0) {
      const res = comecaProva(p, s);
      if (res !== "ok") msg(p, res);
      return;
    }
    return janelaMestre(p, s, nome, r.selection);
  }
  const l = linhas[r.selection - (temProva ? 1 : 0)];
  if (!l) return;
  const bloqueio = l.falta.length ? `Falta: ${l.falta.join(", ")}.` : "";
  const sim = await confirmaCompra(p, l.nome, "skill:" + l.id, l.preco, penas, bloqueio, [l.paga ? "§aRepetir a aula\n§7sem pagar" : `§aTer a aula por ${l.preco} penas\n§7Você tem ${penas}`, "§7Voltar"]);
  if (!p.isValid) return;
  if (!sim) return janelaMestre(p, s, nome, r.selection);
  const res = comecaAula(p, s, l.id);
  if (res !== "ok") msg(p, res);
}

// ---------------- ligação com o jogo ----------------
let ligado = false;
export function startEnsino() {
  if (ligado) return;
  ligado = true;
  ATENDE.mestre = (p, s, nome) => void janelaMestre(p, s, nome).catch((e) => log("academia: janela do Mestre", String(e)));
  ATENDE.mercador = (p) => void shopMenu(p, undefined, true).catch((e) => log("academia: mercador", String(e)));
  ATENDE.bibliotecaria = (p, s, nome) => msg(p, `${nome}§r: ${falaBibliotecaria(p, s)}`);
  aoSoltar.push(acertoNaAula);
  saiuSemConjurar.f = acertoNaAula;

  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    const b = ev.block;
    const livro = ESTANTES.includes(b.typeId);
    if (!livro && b.typeId !== "minecraft:chest") return;
    if (!isOverworld(b.dimension)) return;
    const p = ev.player;
    const igual = (q: Vector3) => q.x === b.location.x && q.y === b.location.y && q.z === b.location.z;
    for (const s of academias()) {
      if (!livro) {
        if (igual(bauDoFundo(s)) && ev.isFirstEvent) system.run(() => void (p.isValid && pegaTempestade(p)));
        continue;
      }
      if (!pacificaEm(s.center, b.location)) continue;
      const i = pontosDosLivros(b.dimension, s).findIndex(igual);
      if (i < 0 || livrosDe(p, s).includes(i)) continue;
      ev.cancel = true;
      if (ev.isFirstEvent) system.run(() => void (p.isValid && abreLivro(p, s, i)));
    }
  });

  // o baú da Tempestade não se quebra: sem ele, ninguém mais a receberia
  world.beforeEvents.playerBreakBlock.subscribe((ev) => {
    const b = ev.block;
    if (b.typeId !== "minecraft:chest" || !isOverworld(b.dimension)) return;
    if (academias().map(bauDoFundo).some((q) => q.x === b.location.x && q.y === b.location.y && q.z === b.location.z)) ev.cancel = true;
  });

  // prova: só a magia de quem faz a prova fere os ecos; o golpe final desfaz o eco sem XP nem item
  hurtHooks.push((ev) => {
    const e = ev.hurtEntity;
    if (!provas.size || !e.hasTag(TAG_PROVA)) return;
    const v = [...provas.values()].find((q) => q.ecos.some((x) => x.id === e.id));
    const de = ev.damageSource.damagingEntity;
    if (de?.typeId === "minecraft:player") {
      const fisico = !danoDoMod.agora && (ev.damageSource.cause === EntityDamageCause.entityAttack || ev.damageSource.cause === EntityDamageCause.projectile);
      if (de.id !== v?.p.id || fisico || !CATALYSTS[(de as Player).getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? ""]) {
        ev.cancel = true;
        return;
      }
    }
    if (ev.damage >= vidaNoGolpe(e)) {
      ev.cancel = true;
      system.run(() => remove([e]));
    }
  });

  const acaba = (p: Player) => {
    encerraAula(p);
    encerraProva(p, false);
  };
  world.afterEvents.entityDie.subscribe((ev) => {
    if (ev.deadEntity.typeId === "minecraft:player") acaba(ev.deadEntity as Player);
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => acaba(ev.player));
  world.beforeEvents.playerLeave.subscribe((ev) => {
    const p = ev.player;
    const id = p.id;
    emAula.delete(id); // o empréstimo some já; bonecos e ecos saem no tick seguinte
    system.run(() => {
      remove([...(aulas.get(id)?.alvos ?? []), ...(provas.get(id)?.ecos ?? [])]);
      aulas.delete(id);
      provas.delete(id);
      cancela(p, "saida");
      encerraSustentada(p, "saida");
    });
  });

  system.runInterval(() => {
    for (const p of world.getAllPlayers())
      try {
        devolvePenas(p);
      } catch (e) {
        log("academia: devolução das penas", p.name, String(e));
      }
  }, 100);

  system.runInterval(() => {
    for (const a of [...aulas.values()]) {
      const p = a.p;
      if (!p.isValid || !living(p) || !a.casa.dentro(a.s, p) || system.currentTick > a.fim) {
        encerraAula(p);
        continue;
      }
      if (!estaConjurando(p)) p.onScreenDisplay.setActionBar(`§bAula: ${nomeDe(a.id)} §f${a.acertos}/${a.precisa} §7· ${tempo(a.fim)}`);
    }
    for (const v of [...provas.values()]) {
      try {
        passoProva(v);
      } catch (e) {
        log("academia: prova", String(e));
        encerraProva(v.p, false);
      }
    }
  }, 10);

  // brilho discreto nos livros de quem ainda não os pegou, e sobras de um reinício
  system.runInterval(() => {
    const dim = world.getDimension("overworld");
    const gente = world.getAllPlayers().filter((p) => isOverworld(p.dimension));
    for (const s of academias()) {
      try {
        const perto = gente.filter((p) => naAcademia(s, p) && livrosFaltam(p, s) > 0);
        if (!perto.length) continue;
        const pontos = pontosDosLivros(dim, s);
        for (const p of perto) {
          const ja = livrosDe(p, s);
          pontos.forEach((q, i) => {
            if (!ja.includes(i)) fxFor([p], "fendas:mote", { x: q.x + 0.5, y: q.y + 1.15, z: q.z + 0.5 }, { color: [0.75, 0.55, 1, 0.8], count: 2, speed: 0.2, life: 1.2 });
          });
        }
      } catch (e) {
        log("academia: livros", String(e));
      }
    }
    const meus = new Set([...[...aulas.values()].flatMap((a) => a.alvos), ...[...provas.values()].flatMap((v) => v.ecos)].map((e) => e.id));
    for (const tag of [TAG_ALVO, TAG_PROVA]) for (const e of dim.getEntities({ tags: [tag] })) if (!meus.has(e.id)) remove([e]);
  }, 30);
}
