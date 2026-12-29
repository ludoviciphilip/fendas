/**
 * Diário na mão (scripts/gen_andarilho.py): o uso manda o livro abrir, a janela chega depois de ESPERA e o fechar vem quando
 * ela termina, por qualquer caminho. O modelo lê `fendas:act`: `di_abre` mantém aberto, qualquer outro valor fecha.
 * Teste: fendas:simdiario3d
 */
import { Player, system, world } from "@minecraft/server";
import { ACTS, sinalDoGesto } from "../combat/anim";
import { log } from "../core/util";
import { openDiario } from "./menu";

/** ticks entre o uso e a janela: o tempo de a cinta soltar e a capa abrir */
export const ESPERA = 6;
/** o teste troca a janela por uma que ele mesmo termina (jogador simulado não responde formulário) */
export const diario3dTeste = { janela: (p: Player): Promise<void> => openDiario(p) };

/** quem está com o Diário abrindo ou aberto; o objeto marca a vez, para uma abertura antiga não mexer na nova */
const abertos = new Map<string, object>();

export async function usaDiario(p: Player): Promise<void> {
  const id = p.id;
  if (abertos.has(id)) return;
  const vez = {};
  abertos.set(id, vez);
  try {
    sinalDoGesto(p, "di_abre");
    await system.waitTicks(ESPERA);
    // morreu ou saiu enquanto a capa abria
    if (abertos.get(id) !== vez || !p.isValid) return;
    await diario3dTeste.janela(p);
  } catch (e) {
    log("diário interrompido", String(e));
  } finally {
    if (abertos.get(id) === vez) {
      abertos.delete(id);
      if (p.isValid) sinalDoGesto(p, "di_fecha");
    }
  }
}

/** larga a abertura em curso e fecha o livro se ele tinha ficado aberto */
function solta(p: Player) {
  abertos.delete(p.id);
  try {
    if (Number(p.getProperty("fendas:act")) === ACTS.indexOf("di_abre")) sinalDoGesto(p, "di_fecha");
  } catch {}
}

world.afterEvents.playerLeave.subscribe((ev) => void abertos.delete(ev.playerId));
world.afterEvents.entityDie.subscribe((ev) => solta(ev.deadEntity as Player), { entityTypes: ["minecraft:player"] });
// também no retorno ao mundo: a propriedade é salva, e o servidor pode ter caído com a janela na tela
world.afterEvents.playerSpawn.subscribe((ev) => solta(ev.player));
