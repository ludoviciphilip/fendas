// Conversa com NPC: ponto único por onde passam as falas. A tela própria (roadmap: Interfaces) troca só este arquivo.
import { Player } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { log } from "../core/util";

/** mostra a fala e devolve o índice da resposta; -1 se fechou */
export async function conversa(p: Player, quem: string, fala: string, respostas: string[]): Promise<number> {
  const f = new ActionFormData().title(quem).body(fala + "\n ");
  for (const r of respostas) f.button(r);
  try {
    const res = await f.show(p);
    return res.canceled || res.selection === undefined ? -1 : res.selection;
  } catch (e) {
    log("conversa interrompida", String(e));
    return -1;
  }
}
