/**
 * Maestria de feitiços: cada magia tem cinco níveis próprios, que sobem com o uso perto de inimigos de verdade.
 * No quinto a pessoa escolhe entre dois caminhos (troca só em lugar de descanso).
 * ⚖ PONTOS, GANHO e efeitoDe são as contas a equilibrar.
 */
import { Entity, Player, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { PlayerData, getData, markDirty } from "../core/data";
import { enemiesNear, fx, isEnemy, living, now, sound, up } from "../core/util";
import { Ajuste, ajustes, aoSoltar } from "./ajustes";
import { forte } from "./estados";
import { Forca, forcaDe } from "./forcas";
import { VEU, seguraTexto } from "./veu_dados";

export type Via = "a" | "b";
export const MAX_NIVEL = 5;
/** pontos somados para estar em cada nível (1 a 5) */
export const PONTOS = [0, 24, 80, 180, 340]; // 170 usos de uma magia média; provisório, a rever quando o mod crescer
const GANHO: Record<Forca, number> = { barreira: 1, rapida: 1, media: 2, forte: 3, suprema: 5, raca: 0 };
/** o mesmo inimigo para de ensinar: prender um monstro para treinar não adianta */
const POR_INIMIGO = 12;
/** servem fora de luta: aprendem devagar também sem inimigo */
const FORA_DE_LUTA = new Set("florescer chuva_mansa farol ponte_mana mao_mana flutuar voar trocar_material fio_destino olho_distante teleporte luz bosque dom_vida veu_esquecido".split(" "));
const CALMA = 400;
/** recarga que cai muito mais que as outras (pedido do Luis) */
const RECARGA: Record<string, number> = { florescer: 0.19 };

export const ehMagia = (id: string) => ["feitico", "milagre", "encantamento", "cancao", "aprendiz"].includes(SKILLS[id]?.school);
/** magia cuja força cresce; as outras melhoram em mana e recarga */
export const temForca = (id: string) => (SKILLS[id]?.base ?? 0) > 0;
export const CAMINHOS: Record<"forca" | "uso", Record<Via, { nome: string; desc: string }>> = {
  forca: {
    a: { nome: "Potência", desc: "A magia sai 20% mais forte." },
    b: { nome: "Fluidez", desc: "Conjura em 35% menos tempo, com 15% menos mana e recarga 20% menor." },
  },
  uso: {
    a: { nome: "Constância", desc: "A recarga cai mais 40%." },
    b: { nome: "Leveza", desc: "Conjura em 40% menos tempo e custa 35% menos mana." },
  },
};
/** o Véu cresce em golpes; os caminhos dele não mexem no quanto segura */
const CAMINHOS_VEU: Record<Via, { nome: string; desc: string }> = {
  a: { nome: "Constância", desc: "A recarga cai 40%." },
  b: { nome: "Fio Longo", desc: "O véu dura o dobro do tempo e custa 35% menos mana." },
};
/** o Sapo do Brejo (magia/sapo.ts) cresce em força; no quinto os caminhos mudam o que ele faz */
const CAMINHOS_SAPO: Record<Via, { nome: string; desc: string }> = {
  a: { nome: "Gula", desc: "Dá mais uma abocanhada e engole mais depressa." },
  b: { nome: "Lodo", desc: "O lodo fere mais e por mais tempo, e onde o cuspido cai fica uma poça." },
};
/** a Nuvem de Estimação (magia/nuvem.ts) */
const CAMINHOS_NUVEM: Record<Via, { nome: string; desc: string }> = {
  a: { nome: "Temporal", desc: "O raio salta para outro inimigo molhado que esteja perto." },
  b: { nome: "Companhia", desc: "Dura mais e, sem inimigo, segue você e apaga o fogo que o pegar." },
};
/** a Constelação (magia/constelacao.ts) */
const CAMINHOS_CONSTELA: Record<Via, { nome: string; desc: string }> = {
  a: { nome: "Cadente", desc: "Ao fechar, as estrelas caem sobre os pontos do desenho." },
  b: { nome: "Firmamento", desc: "Companheiros dentro do desenho recuperam um pouco de mana." },
};
/** Livro Faminto (magia/livro.ts) */
const CAMINHOS_LIVRO: Record<Via, { nome: string; desc: string }> = {
  a: { nome: "Guloso", desc: "Mastiga depressa: morde mais vezes e engorda antes." },
  b: { nome: "Bibliotecário", desc: "As páginas voltam para você, e cada acerto devolve um pouco de mana." },
};
/** Sementes Travessas (magia/sementes.ts) */
const CAMINHOS_SEMENTES: Record<Via, { nome: string; desc: string }> = {
  a: { nome: "Praga", desc: "Se quem está preso morrer, a raiz solta duas sementes novas." },
  b: { nome: "Canteiro", desc: "Saem mais sementes, e as flores curam mais e duram mais." },
};
/** Sombra Desobediente (magia/sombra.ts) */
const CAMINHOS_SOMBRA: Record<Via, { nome: string; desc: string }> = {
  a: { nome: "Rancor", desc: "O último golpe dela vale pelo maior que o inimigo deu." },
  b: { nome: "Contágio", desc: "Se o inimigo morrer, ela passa para outro que esteja perto." },
};
/** magias cujos caminhos mudam o que elas fazem: o próprio módulo os lê */
const PROPRIOS: Record<string, Record<Via, { nome: string; desc: string }>> = { sapo_brejo: CAMINHOS_SAPO, nuvem_estimacao: CAMINHOS_NUVEM, constelacao: CAMINHOS_CONSTELA, sombra_desobediente: CAMINHOS_SOMBRA, sementes_travessas: CAMINHOS_SEMENTES, livro_faminto: CAMINHOS_LIVRO };
export const caminhosDe = (id: string) => (id === VEU.id ? CAMINHOS_VEU : (PROPRIOS[id] ?? CAMINHOS[temForca(id) ? "forca" : "uso"]));

export const pontosDe = (d: PlayerData, id: string) => d.maestria?.[id]?.xp ?? 0;
export function nivelDe(d: PlayerData, id: string): number {
  const x = pontosDe(d, id);
  let n = 1;
  while (n < MAX_NIVEL && x >= PONTOS[n]) n++;
  return n;
}
export function efeitoDe(id: string, n: number, via?: Via): Ajuste {
  const k = n - 1;
  const a: Ajuste = temForca(id) ? { tempo: 1, mana: 1 - 0.03 * k, poder: 1 + 0.06 * k, recarga: 1 - 0.04 * k } : { tempo: 1, mana: 1 - 0.03 * k, poder: 1, recarga: 1 - 0.07 * k };
  if (RECARGA[id]) a.recarga = 1 - RECARGA[id] * k;
  if (id === VEU.id) {
    a.recarga = 1;
    if (n >= MAX_NIVEL && via === "a") a.recarga = 0.6;
    if (n >= MAX_NIVEL && via === "b") a.mana *= 0.65;
    return a;
  }
  if (n < MAX_NIVEL || !via || PROPRIOS[id]) return a; // essas leem o caminho sozinhas
  if (temForca(id)) {
    if (via === "a") a.poder *= 1.2;
    else (a.tempo *= 0.65), (a.mana *= 0.85), (a.recarga *= 0.8);
  } else if (via === "a") a.recarga *= 0.6;
  else (a.tempo *= 0.6), (a.mana *= 0.65);
  return a;
}
const pc = (x: number) => `${Math.round(Math.abs(x - 1) * 100)}%`;
/** "12% mais forte, 6% menos mana, recarga 8% menor" */
export function textoEfeito(a: Ajuste): string {
  const t = [a.poder > 1.001 && `${pc(a.poder)} mais forte`, a.tempo < 0.999 && `conjura em ${pc(a.tempo)} menos tempo`, a.mana < 0.999 && `${pc(a.mana)} menos mana`, a.recarga < 0.999 && `recarga ${pc(a.recarga)} menor`].filter(Boolean);
  return t.length ? t.join(", ") : "sem bônus ainda";
}
/** o efeito de um nível, com o que só esta magia tem (o Véu conta golpes) */
export function textoDaMagia(id: string, n: number, via?: Via): string {
  const t = textoEfeito(efeitoDe(id, n, via));
  if (id === "sapo_brejo")
    return [t, n >= 3 && "uma abocanhada a mais", n >= MAX_NIVEL && via === "a" && "outra abocanhada, e engole mais depressa", n >= MAX_NIVEL && via === "b" && "lodo mais forte e poça"].filter((x) => x && x !== "sem bônus ainda").join(", ") || t;
  if (PROPRIOS[id] && n >= MAX_NIVEL && via) return [t !== "sem bônus ainda" && t, PROPRIOS[id][via].nome].filter(Boolean).join(", ");
  if (id !== VEU.id) return t;
  return [seguraTexto(n), t !== "sem bônus ainda" && t, n >= MAX_NIVEL && via === "b" && "dura o dobro"].filter(Boolean).join(", ");
}

const ensinou = new Map<string, number>();
const calma = new Map<string, number>();
export function ganha(p: Player, id: string, pontos: number) {
  const d = getData(p);
  if (!ehMagia(id) || pontos <= 0) return;
  const antes = nivelDe(d, id);
  if (antes >= MAX_NIVEL) return;
  const m = ((d.maestria ??= {})[id] ??= { xp: 0 });
  m.xp = Math.min(PONTOS[MAX_NIVEL - 1], m.xp + pontos);
  markDirty(p);
  const n = nivelDe(d, id);
  if (n === antes) return;
  sobe.f?.(p, id, n);
  sound(p.dimension, "random.levelup", p.location, 0.6, 0.8 + n * 0.12);
  fx(p.dimension, "fendas:converge", up(p.location, 1.2), { color: [0.7, 0.8, 1, 1], radius: 1.6, life: 0.5, count: 26 });
}
/** preenchido por ui/maestria.ts: avisa com o nome da magia, que este módulo não conhece */
export const sobe: { f?: (p: Player, id: string, n: number) => void } = {};

export function pontosDoUso(p: Player, id: string): number {
  let soma = 0;
  // cada estrela é um lançamento: ensina pouco, senão um desenho valeria várias magias fortes
  const ganho = id === "constelacao" ? 1 : GANHO[forcaDe(id)];
  for (const e of enemiesNear(p.dimension, p.location, 24) as Entity[]) {
    if (!isEnemy(e) || !living(e)) continue;
    const k = `${p.id}:${id}:${e.id}`;
    const ja = ensinou.get(k) ?? 0;
    // chefe e inimigo forte ensinam o dobro e não se esgotam
    if (forte(e)) return ganho * 2;
    if (soma || ja >= POR_INIMIGO) continue;
    soma = ganho;
    ensinou.set(k, ja + soma);
  }
  if (soma || !FORA_DE_LUTA.has(id)) return soma;
  const c = `${p.id}:${id}`;
  if (now() < (calma.get(c) ?? 0)) return 0;
  calma.set(c, now() + CALMA);
  return 1;
}

export function escolheVia(p: Player, id: string, via: Via): boolean {
  const d = getData(p);
  if (nivelDe(d, id) < MAX_NIVEL) return false;
  d.maestria![id].via = via;
  markDirty(p);
  return true;
}
/** /fendas:maestria: põe uma magia (ou todas as aprendidas) num nível, para testar */
export function defineNivel(p: Player, qual: string, n: number): string[] {
  const d = getData(p);
  const ids = qual === "tudo" ? (d.learned ?? []).filter(ehMagia) : ehMagia(qual) ? [qual] : [];
  const nivel = Math.max(1, Math.min(MAX_NIVEL, Math.round(n) || 1));
  for (const id of ids) (d.maestria ??= {})[id] = { xp: PONTOS[nivel - 1], via: nivel === MAX_NIVEL ? d.maestria?.[id]?.via : undefined };
  if (ids.length) markDirty(p);
  return ids;
}

ajustes.push((p, id, a) => {
  if (!ehMagia(id)) return;
  const d = getData(p);
  const e = efeitoDe(id, nivelDe(d, id), d.maestria?.[id]?.via);
  a.tempo *= e.tempo;
  a.mana *= e.mana;
  a.poder *= e.poder;
  a.recarga *= e.recarga;
});
aoSoltar.push((p, id) => ganha(p, id, pontosDoUso(p, id)));
world.afterEvents.worldLoad.subscribe(() => system.runInterval(() => ensinou.size > 2000 && ensinou.clear(), 1200));
export const maestriaTeste = { ensinou, calma, POR_INIMIGO };
