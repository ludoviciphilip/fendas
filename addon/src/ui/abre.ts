/**
 * Passagem única de todo formulário do Fendas. O cliente leva uns instantes para fechar a janela em que se clicou; outra que
 * chega no meio disso às vezes abre vazia: a HUD some, o mouse aparece e só o ESC resolve (visto com a Taboa, 28/12, com o
 * servidor na mesma máquina, onde a resposta chega na hora). Por isso, a seguinte espera a anterior terminar de sair.
 * A pausa não resolve tudo: o Diário abriu vazio sendo a primeira janela (29/12), e o servidor não recebe aviso disso. Por isso
 * cada janela deixa uma linha no registro; fechada sem resposta e reaberta logo em seguida, sai marcada como SUSPEITA.
 * Teste: fendas:simconversas
 */
import { Player, system, world } from "@minecraft/server";
import { log } from "../core/util";

/** ticks entre a resposta de uma janela e a abertura da seguinte */
export const PAUSA = 5;
const fechouEm = new Map<string, number>();
/** reabrir a mesma janela até aqui, depois de fechar sem responder, é o que se faz quando ela veio vazia */
const REABRE = 200;
const entrouEm = new Map<string, number>();
const semResposta = new Map<string, { nome: string; tick: number }>();
world.afterEvents.playerSpawn.subscribe((ev) => void (ev.initialSpawn && entrouEm.set(ev.player.id, system.currentTick)));
world.afterEvents.playerLeave.subscribe((ev) => {
  for (const m of [fechouEm, entrouEm, semResposta]) m.delete(ev.playerId);
});
const seg = (t: number) => (t / 20).toFixed(1) + " s";

export async function abreForm<R>(p: Player, f: { show(p: any): Promise<R> }, nome = "?"): Promise<R> {
  const id = p.id; // depois da espera o jogador pode ter saído
  const falta = (fechouEm.get(id) ?? -PAUSA) + PAUSA - system.currentTick;
  if (falta > 0) await system.waitTicks(falta);
  const t0 = system.currentTick;
  const antes = semResposta.get(id);
  const suspeita = antes?.nome === nome && t0 - antes.tick <= REABRE;
  const desde = (m: Map<string, number>) => (m.has(id) ? seg(t0 - m.get(id)!) : "nenhuma");
  const contexto = `${p.name} | entrou há ${desde(entrouEm)} | janela anterior há ${desde(fechouEm)}`;
  semResposta.delete(id);
  let fim = "erro";
  try {
    const r = await f.show(p);
    const q = r as { canceled?: boolean; cancelationReason?: string } | undefined;
    fim = q?.canceled ? String(q.cancelationReason ?? "fechou") : "respondeu";
    if (q?.canceled && q.cancelationReason !== "UserBusy") semResposta.set(id, { nome, tick: system.currentTick });
    return r;
  } finally {
    fechouEm.set(id, system.currentTick);
    log(`[janela]${suspeita ? " SUSPEITA: a anterior pode ter vindo vazia |" : ""} ${nome} | ${contexto} | ${fim} em ${seg(system.currentTick - t0)}`);
  }
}
