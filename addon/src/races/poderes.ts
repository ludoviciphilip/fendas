/**
 * Base comum das habilidades de raça (docs/PODERES.md): tabela por povo, liberação por nível, reputação e provação.
 *
 * Cada povo em races/poderes_<raca>.ts chama `poder({...})` no topo do módulo, e o main.ts importa o arquivo.
 * Este módulo e classes/abilities.ts se importam um ao outro: nenhum dos dois pode usar o outro no topo do módulo.
 */
import { CommandPermissionLevel, CustomCommandParamType, CustomCommandStatus, Player, system } from "@minecraft/server";
import { ABILITIES, type Ability } from "../classes/abilities";
import { applyVigor, getRT } from "../combat/state";
import { type PlayerData, freshData, getData, markDirty, worldGet } from "../core/data";
import { log, msg } from "../core/util";
import { RACE_BY_ID } from "./defs";
import { encerraForma } from "./formas";

export interface Poder extends Ability {
  raca: string;
  ordem: 1 | 2 | 3 | 4 | 5;
  provacao?: string;
}

/** nível e reputação com o próprio povo que cada posição pede (a 1ª vem com a raça) */
export const EXIGE: Record<Poder["ordem"], { nivel: number; rep: number }> = {
  1: { nivel: 1, rep: 0 },
  2: { nivel: 5, rep: 20 },
  3: { nivel: 12, rep: 40 },
  4: { nivel: 20, rep: 70 },
  5: { nivel: 30, rep: 100 },
};

type Meta = Pick<Poder, "raca" | "ordem" | "provacao">;
/** as raciais que já existiam entram na tabela sem mudar de id; um `poder()` com o mesmo id substitui */
const tabela = new Map<string, Meta>([
  ["segundo_folego", { raca: "herdeiro", ordem: 1 }],
  ["passo_veu", { raca: "shadar", ordem: 1 }],
  ["forma_bestial", { raca: "mudapele", ordem: 1 }],
  ["encanto_feerico", { raca: "feerico", ordem: 1 }],
  ["laco_espinhos", { raca: "feerico", ordem: 2 }],
  ["lufada", { raca: "ventano", ordem: 1 }],
  ["nucleo", { raca: "forjado", ordem: 1 }],
]);

/** registra em ABILITIES e na tabela da raça */
export function poder(d: Poder): void {
  const p: Poder = { ...d, racial: true };
  ABILITIES.set(p.id, p);
  tabela.set(p.id, { raca: p.raca, ordem: p.ordem, provacao: p.provacao });
}

/** os poderes já programados de um povo, em ordem */
export function poderesDe(raca: string): Poder[] {
  const out: Poder[] = [];
  for (const [id, m] of tabela) {
    const a = m.raca === raca ? ABILITIES.get(id) : undefined;
    if (a) out.push({ ...a, ...m });
  }
  return out.sort((a, b) => a.ordem - b.ordem);
}

/** o quinto poder pede também a vitória sobre a Zéfira (o nível não tem mais limite) */
const semZefira = (ordem: number) => ordem === 5 && !worldGet<boolean>("zefira_derrotada", false);

export function liberado(p: Player, id: string): boolean {
  const m = tabela.get(id);
  const d = getData(p);
  if (!m || d.race !== m.raca) return false;
  if (m.ordem === 1 || d.poderesLivres) return true;
  const e = EXIGE[m.ordem];
  return !semZefira(m.ordem) && !!d.provas?.includes(id) && d.lvl >= e.nivel && (d.rep[m.raca] ?? 0) >= e.rep;
}

/** concluiu a provação (nível e reputação continuam valendo) */
export function libera(p: Player, id: string): void {
  const d = getData(p);
  const m = tabela.get(id);
  if (!m || d.race !== m.raca) return log("provação de outro povo ignorada", p.name, id);
  if (d.provas?.includes(id)) return;
  d.provas = [...(d.provas ?? []), id];
  markDirty(p);
}

/** nível e reputação que ainda faltam para a provação deste poder; vazio = pode começar */
export function requisitos(p: Player, id: string): string[] {
  const m = tabela.get(id), d = getData(p);
  if (!m || d.poderesLivres) return [];
  const e = EXIGE[m.ordem], rep = d.rep[m.raca] ?? 0, out: string[] = [];
  if (d.lvl < e.nivel) out.push(`chegar ao nível ${e.nivel} (você está no ${d.lvl})`);
  if (rep < e.rep) out.push(`ter ${e.rep} de reputação com os ${RACE_BY_ID.get(m.raca)?.plural ?? m.raca} (você tem ${rep})`);
  if (semZefira(m.ordem)) out.push("vencer a Zéfira");
  return out;
}

/** o que falta para usar, em texto de jogador; undefined = já pode */
export function falta(p: Player, id: string): string | undefined {
  if (liberado(p, id)) return undefined;
  const m = tabela.get(id);
  if (!m) return "Este poder não existe.";
  const d = getData(p);
  const povo = RACE_BY_ID.get(m.raca);
  if (d.race !== m.raca) return `Só para ${povo?.plural ?? m.raca}.`;
  const out = requisitos(p, id);
  if (!d.provas?.includes(id)) out.push("cumprir a provação na vila do seu povo");
  return `Falta ${out.join("; ")}.`;
}

/** o que atravessa a troca de povo: o que é da pessoa (opções, casa, lugares vistos, lembranças) e o que já foi ganho em item ou aparência.
 *  Familiares e a dívida da necromancia ficam de fora de propósito: é começar do zero */
const FICA: (keyof PlayerData)[] = ["v", "race", "kit", "originKit", "hud", "ambient", "uiPadrao", "numeroDano", "dodge", "home", "visited", "discoveries", "especiais", "guardadas", "visuais",
  "aparencia", "ato1", "pistas", "pistasNovas", "afin", "noitesSecas", "questDay", "lastSeen", "corpo", "corpoFendas", "cabelo", "cabeloCor", "corte", "visual"];
/** zera nível, atributos, reputação, origem, habilidades, ofícios e missões. O objeto é o mesmo: há quem o guarde */
export function recomeca(p: Player, tudo = false): void {
  encerraForma(p, "troca");
  const d = getData(p) as unknown as Record<string, unknown>;
  // prêmio em item ainda na fila já foi ganho: atravessa a troca, como o que está na mochila
  const fila = tudo ? [] : (getData(p).entregas ?? []).filter((f) => f.includes(":"));
  for (const k of Object.keys(d)) if (tudo || !FICA.includes(k as keyof PlayerData)) delete d[k];
  for (const [k, v] of Object.entries(freshData())) if (!(k in d)) d[k] = v;
  if (fila.length) d.entregas = fila;
  const r = getRT(p);
  r.vigorApplied = -1;
  applyVigor(p);
  markDirty(p);
}

/** trocar de povo é começar do zero, "como se fosse outro personagem" (Luis, 24/12). `teste` guarda o nível: é o comando de admin */
export function trocaDeRaca(p: Player, raca: string, teste = false): void {
  if (!teste && getData(p).race && getData(p).race !== raca) recomeca(p);
  const d = getData(p);
  if (d.race && d.race !== raca) {
    encerraForma(p, "troca");
    delete d.provas;
    delete d.poderesLivres;
    if (d.abilSel) delete d.abilSel.emblema;
  }
  d.race = raca;
  markDirty(p);
}

/** /fendas:poderes [povo|tudo|nada] */
export function comandoPoderes(p: Player, arg = ""): void {
  const d = getData(p);
  const a = arg.toLowerCase().trim();
  if (a === "tudo") {
    d.poderesLivres = true;
    markDirty(p);
  } else if (a === "nada") {
    encerraForma(p, "troca");
    delete d.provas;
    delete d.poderesLivres;
    markDirty(p);
  } else if (RACE_BY_ID.has(a)) {
    trocaDeRaca(p, a, true);
    applyVigor(p);
  } else if (a) return msg(p, `§cNão conheço "${arg}". §7Use tudo, nada ou um povo: ${[...RACE_BY_ID.keys()].join(", ")}.`);
  if (!d.race) return msg(p, "§7Escolha um povo primeiro (Emblema).");
  msg(p, `§6Poderes de ${RACE_BY_ID.get(d.race)?.name}`);
  for (const q of poderesDe(d.race)) msg(p, liberado(p, q.id) ? `§a${q.ordem}. ${q.name}` : `§8${q.ordem}. ${q.name}: §7${falta(p, q.id)}`);
}

system.beforeEvents.startup.subscribe((ev) => {
  ev.customCommandRegistry.registerCommand(
    {
      name: "fendas:poderes",
      description: "Mostra, libera (tudo) ou zera (nada) os poderes do povo, ou troca de povo (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      optionalParameters: [{ name: "opcao", type: CustomCommandParamType.String }],
    },
    (origin, arg?: string) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system.run(() => comandoPoderes(p as Player, arg));
      return { status: CustomCommandStatus.Success };
    }
  );
});
