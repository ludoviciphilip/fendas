// Ticking areas temporárias: só entrega o trabalho quando o pedaço está mesmo legível.
import { Dimension, Vector3, system, world } from "@minecraft/server";
import { log } from "./util";

/** o pedaço não carregou: não diz nada sobre o terreno, quem chamou tenta depois */
export class AreaNaoCarregou extends Error {
  constructor(id: string) {
    super("área não carregou: " + id);
    this.name = "AreaNaoCarregou";
  }
}
export const erroDeCarga = (e: unknown) => e instanceof AreaNaoCarregou || String(e).includes("Unloaded");

/** só para os sims: atraso (em ticks) e falha de carregamento fingidos, e os ids pedidos */
export const testeArea: { atraso?: number; falha?: (id: string) => boolean; pedidas?: Set<string> } = {};

/** todos os pedaços da caixa respondem a leitura */
export function legivel(dim: Dimension, from: Vector3, to: Vector3): boolean {
  const y = Math.max(from.y, Math.min(to.y, 64));
  for (let cx = Math.floor(from.x / 16); cx <= Math.floor(to.x / 16); cx++)
    for (let cz = Math.floor(from.z / 16); cz <= Math.floor(to.z / 16); cz++) {
      const p = { x: Math.max(from.x, Math.min(to.x, cx * 16 + 8)), y, z: Math.max(from.z, Math.min(to.z, cz * 16 + 8)) };
      try {
        if (!dim.isChunkLoaded(p) || !dim.getBlock(p)) return false;
      } catch {
        return false;
      }
    }
  return true;
}

/** ticks do primeiro pedido antes de refazer */
const PRIMEIRA = 60;

export interface OpcoesDeArea {
  /** sem o pedaço legível, não roda `fn` e lança AreaNaoCarregou */
  exige?: boolean;
  /** ticks de espera da segunda tentativa (área grande espera mais) */
  limite?: number;
}

export async function withArea(dim: Dimension, id: string, from: Vector3, to: Vector3, fn: () => Promise<void>, opts: OpcoesDeArea = {}) {
  const tam = world.tickingAreaManager;
  const area = { dimension: dim, from, to };
  const pedacos = (Math.floor(to.x / 16) - Math.floor(from.x / 16) + 1) * (Math.floor(to.z / 16) - Math.floor(from.z / 16) + 1);
  const limite = Math.max(opts.limite ?? 200, pedacos * 4);
  const solta = () => {
    try {
      if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
    } catch {}
  };
  testeArea.pedidas?.add(id);
  const inicio = system.currentTick;
  try {
    let pronta = false;
    for (let tentativa = 0; tentativa < 2 && !pronta; tentativa++) {
      solta();
      if (tentativa) await system.waitTicks(10);
      let recusada = false;
      const t0 = system.currentTick;
      try {
        if (!tam.hasCapacity(area)) log("ticking area sem capacidade:", id, `${tam.chunkCount}/${tam.maxChunkCount}`);
        // a promessa às vezes nunca resolve: quem manda é a leitura do pedaço
        tam.createTickingArea(id, area).catch((e) => {
          recusada = true;
          log("ticking area falhou", id, String(e));
        });
      } catch (e) {
        recusada = true;
        log("ticking area falhou", id, String(e));
      }
      while (!recusada) {
        const passou = system.currentTick - t0;
        if (passou >= (testeArea.atraso ?? 0) && !testeArea.falha?.(id) && legivel(dim, from, to)) {
          pronta = true;
          break;
        }
        // o primeiro pedido às vezes emperra e só anda quando é refeito: desiste dele cedo
        if (passou >= (tentativa ? limite : Math.min(PRIMEIRA, limite))) break;
        await system.waitTicks(5);
      }
    }
    if (pronta && system.currentTick - inicio > 120) log("ticking area lenta:", id, system.currentTick - inicio, "ticks");
    if (!pronta) {
      log("ticking area não carregou:", id);
      if (opts.exige) throw new AreaNaoCarregou(id);
    }
    await fn();
  } finally {
    solta();
  }
}
