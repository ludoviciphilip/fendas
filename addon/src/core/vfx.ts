/**
 * Efeitos em entidade (0.13.21): malhas grandes com textura quadro a quadro (scripts/gen_vfx.py).
 * Nascem viradas para `dir`, tocam uma vez e somem. Completam as partículas, não substituem.
 */
import { Dimension, Entity, Vector3, system } from "@minecraft/server";
import { log } from "./util";
import { VFX_DURA } from "./vfx_dados";

export type Vfx = keyof typeof VFX_DURA;
const LIMITE = 60; // ao mesmo tempo, no servidor todo
let vivos = 0;
let avisou = false;

/** `rola` tomba o efeito em graus (cortes na diagonal); `tam` multiplica o tamanho */
export function vfx(dim: Dimension, qual: Vfx, pos: Vector3, dir: Vector3, o: { rola?: number; tam?: number } = {}): Entity | undefined {
  if (vivos >= LIMITE) return undefined;
  try {
    const yaw = (Math.atan2(-dir.x, dir.z) * 180) / Math.PI;
    const e = dim.spawnEntity(`fendas:vfx_${qual}` as any, pos, { initialRotation: yaw, initialPersistence: false });
    if (o.rola) e.setProperty("fendas:rola", Math.max(-180, Math.min(180, o.rola)));
    if (o.tam) e.setProperty("fendas:tam", Math.max(0.1, Math.min(6, o.tam)));
    vivos++;
    system.runTimeout(() => {
      vivos--;
      try {
        if (e.isValid) e.remove();
      } catch {}
    }, VFX_DURA[qual] + 2);
    return e;
  } catch (e) {
    if (!avisou && !String(e).includes("nload")) log("efeito em entidade falhou", qual, String(e));
    avisou = true;
    return undefined;
  }
}
