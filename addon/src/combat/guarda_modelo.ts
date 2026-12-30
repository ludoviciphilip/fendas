/**
 * O único lugar que aciona o desenho do escudo (modelos e clipes: feat/v1607_escudos).
 * O modelo na mão lê `fendas:act` (sinalDoGesto): esc_ergue erguido, esc_segura recuo e segue erguido, esc_parry batida para fora,
 * esc_quebra guarda quebrada; qualquer outro valor é repouso. O corpo toca os clipes de mesmo nome e `hold_esc` em laço.
 * Sem os clipes e os nomes em ACTS (antes da junção), nada disto aparece e nada quebra.
 */
import { Player, system } from "@minecraft/server";
import { ACTS, ActName, actNow, playAct, playHold, sinalDoGesto } from "./anim";
import { posturaPerdida } from "./guarda_dados";

export type Gesto = "ergue" | "segura" | "parry" | "quebra" | "baixa" | "solta";
/** ticks do clipe de corpo antes de voltar à postura em laço */
const DURA = { ergue: 5, segura: 7, parry: 10, quebra: 22 };
const vez = new Map<string, number>();
export const modeloTeste = { gestos: new Map<string, Gesto>() };

const nossoAct = (p: Player) => {
  const a = p.getProperty("fendas:act");
  return typeof a === "number" && String(ACTS[a] ?? "").startsWith("esc_");
};
const sinal = (p: Player, nome?: string) => {
  // sem o nome na lista (antes da junção) o sinal vira "repouso"
  sinalDoGesto(p, nome && (ACTS as readonly string[]).includes(nome) ? (nome as ActName) : undefined);
};

/**
 * `baixa`: soltou o agachar (tira a postura do corpo). `solta`: baixou porque um golpe ou outra ação começou (o corpo já é dela).
 * Chame fora de beforeEvents.
 */
export function modelo(p: Player, g: Gesto) {
  if (!p.isValid) return;
  const minha = (vez.get(p.id) ?? 0) + 1;
  vez.set(p.id, minha);
  modeloTeste.gestos.set(p.id, g);
  if (g === "baixa" || g === "solta") {
    sinal(p);
    if (g === "baixa") {
      const a = actNow.get(p.id);
      if (!a || system.currentTick >= a.until || a.name.startsWith("esc_")) {
        actNow.delete(p.id);
        playHold(p, "none");
        posturaPerdida.add(p.id);
      }
    }
    return;
  }
  sinal(p, "esc_" + g);
  playAct(p, "esc_" + g);
  system.runTimeout(() => {
    if (!p.isValid || vez.get(p.id) !== minha) return;
    actNow.delete(p.id);
    if (g === "quebra") {
      sinal(p);
      playHold(p, "none");
      posturaPerdida.add(p.id);
    } else {
      playHold(p, "hold_esc");
    }
  }, DURA[g]);
}

/** quem entra com o sinal de escudo salvo (saiu erguido) volta ao repouso */
export function repousa(p: Player) {
  try {
    if (nossoAct(p)) sinal(p);
  } catch {}
}
export function esqueceModelo(id: string) {
  vez.delete(id);
  modeloTeste.gestos.delete(id);
}
