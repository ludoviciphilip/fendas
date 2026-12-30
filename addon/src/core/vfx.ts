/**
 * Efeitos em entidade (0.13.21): malhas grandes com textura quadro a quadro (scripts/gen_vfx.py).
 * Nascem viradas para `dir`, tocam uma vez e somem. Completam as partículas, não substituem.
 */
import { Dimension, Entity, Vector3, system } from "@minecraft/server";
import { log } from "./util";
import { FOICES, VOA_DURA } from "../combat/foice_base";
import { VFX_DURA, VFX_VOO } from "./vfx_dados";

export type Vfx = keyof typeof VFX_DURA;
/** as foices arremessadas saem do gen_foice_voa.py, não do gen_vfx.py */
const DURA: Record<string, number> = { ...VFX_DURA, ...Object.fromEntries(FOICES.map((n) => [`foice_voa_${n}`, VOA_DURA])) };
const LIMITE = 80; // ao mesmo tempo, no servidor todo
let vivos = 0;
let avisou = false;
/** libera a vaga de cada efeito ainda no ar */
const soltar = new Map<string, () => void>();

/** tira um efeito antes da hora, devolvendo a vaga dele no limite */
export function apaga(e: Entity | undefined) {
  if (!e) return;
  soltar.get(e.id)?.();
}

/** `rola` tomba o efeito em graus (cortes na diagonal); `tam` multiplica o tamanho */
export function vfx(dim: Dimension, qual: Vfx, pos: Vector3, dir: Vector3, o: { rola?: number; tam?: number } = {}): Entity | undefined {
  if (vivos >= LIMITE) return undefined;
  try {
    const yaw = (Math.atan2(-dir.x, dir.z) * 180) / Math.PI;
    const e = dim.spawnEntity(`fendas:vfx_${qual}` as any, pos, { initialRotation: yaw, initialPersistence: false });
    if (o.rola) e.setProperty("fendas:rola", Math.max(-180, Math.min(180, o.rola)));
    if (o.tam) e.setProperty("fendas:tam", Math.max(0.1, Math.min(6, o.tam)));
    vivos++;
    const sai = () => {
      if (!soltar.delete(e.id)) return;
      vivos--;
      try {
        if (e.isValid) e.remove();
      } catch {} // chunk descarregado: o timer da entidade cuida
    };
    soltar.set(e.id, sai);
    system.runTimeout(sai, DURA[qual] + 2);
    return e;
  } catch (e) {
    if (!avisou && !String(e).includes("nload")) log("efeito em entidade falhou", qual, String(e));
    avisou = true;
    return undefined;
  }
}

/**
 * Velocidade que conta para o DANO. O desenho das balas voa mais devagar para dar tempo de ver (0.16.11), e o acerto
 * continua no mesmo tick de antes.
 */
const VOO_DO_GOLPE: Partial<Record<string, number>> = { bala: 150, estilha: 90, raio: 170 };
/** projétil visível de `de` até `ate`; devolve em quantos ticks o golpe chega */
export function voa(dim: Dimension, qual: keyof typeof VFX_VOO, de: Vector3, ate: Vector3, tam = 1): number {
  const d = { x: ate.x - de.x, y: ate.y - de.y, z: ate.z - de.z };
  const l = Math.hypot(d.x, d.y, d.z);
  const e = vfx(dim, `tiro_${qual}`, de, d, { tam });
  try {
    e?.setProperty("fendas:inclina", (-Math.atan2(d.y, Math.hypot(d.x, d.z)) * 180) / Math.PI);
    e?.setProperty("fendas:longe", Math.min(64, l / tam));
  } catch {}
  return Math.round((l / (VOO_DO_GOLPE[qual] ?? VFX_VOO[qual]) / tam) * 20);
}
