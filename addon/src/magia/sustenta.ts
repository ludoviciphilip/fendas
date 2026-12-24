/**
 * Controle mínimo de magia sustentada: começa, roda a cada passo do jogo, gasta mana e tem uma única saída, `encerra`.
 * Isolado de propósito: magia/conjuracao.ts pode assumir este papel trocando `sustenta`, `encerra` e `sustentando`.
 */
import { InputPermissionCategory, Player, system, world } from "@minecraft/server";
import { getRT, mpRegenPerSec } from "../combat/state";
import { getData } from "../core/data";
import { living, log, msg, now } from "../core/util";
import { formaDe } from "../races/formas";

export type Fim = "vontade" | "mana" | "morte" | "saiu" | "dimensao" | "transformacao" | "preso" | "erro" | "troca" | "alvo";

export interface Sustentada {
  id: string;
  nome: string;
  /** mana por segundo agora */
  custo: (p: Player) => number;
  tick: (p: Player, passou: number) => void;
  /** chamada uma vez; `p` pode já não valer (saiu do jogo) */
  fim: (p: Player, motivo: Fim) => void;
}
interface Ativa {
  s: Sustentada;
  p: Player;
  dim: string;
  t0: number;
}
const ativas = new Map<string, Ativa>();

export const sustentando = (p: Player): string | undefined => ativas.get(p.id)?.s.id;

export function sustenta(p: Player, s: Sustentada) {
  encerra(p.id, "troca");
  ativas.set(p.id, { s, p, dim: p.dimension.id, t0: now() });
}

export function encerra(id: string, motivo: Fim) {
  const a = ativas.get(id);
  if (!a) return;
  ativas.delete(id); // primeiro: um erro na saída não pode deixar a magia presa
  try {
    a.s.fim(a.p, motivo);
    if (motivo === "mana" && a.p.isValid) msg(a.p, `§bA mana acabou: §7${a.s.nome} se desfaz.`);
  } catch (e) {
    log("sustentada: falhou ao encerrar", a.s.id, motivo, String(e));
  }
}

/** teste: esquece tudo sem desfazer nada, como um reinício do servidor */
export const sustentaTeste = { ativas, esquece: () => ativas.clear() };

system.runInterval(() => {
  for (const [id, a] of ativas) {
    const p = a.p;
    try {
      if (!p.isValid) encerra(id, "saiu");
      else if (!living(p)) encerra(id, "morte");
      else if (p.dimension.id !== a.dim) encerra(id, "dimensao");
      else if (formaDe(p)) encerra(id, "transformacao");
      else if (!p.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Movement)) encerra(id, "preso");
      else {
        const d = getData(p), r = getRT(p);
        // sustentando, a mana não volta: a regeneração é descontada junto, e o custo anunciado é o que de fato se perde
        r.mp -= (a.s.custo(p) + mpRegenPerSec(d, now() - r.lastCombat < 120)) / 20;
        if (r.mp <= 0) {
          r.mp = 0;
          encerra(id, "mana");
        } else a.s.tick(p, now() - a.t0);
      }
    } catch (e) {
      log("sustentada: erro", a.s.id, p.isValid ? p.name : id, String(e));
      encerra(id, "erro");
    }
  }
}, 1);

world.afterEvents.entityDie.subscribe((ev) => {
  if (ev.deadEntity?.typeId === "minecraft:player") encerra(ev.deadEntity.id, "morte");
});
world.afterEvents.playerDimensionChange.subscribe((ev) => encerra(ev.player.id, "dimensao"));
world.afterEvents.playerLeave.subscribe((ev) => encerra(ev.playerId, "saiu"));
