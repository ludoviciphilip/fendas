/** Efeitos em entidade que precisam andar: acompanhar alguém, voar com um projétil ou esticar entre dois pontos. */
import { Dimension, Entity, Vector3, system } from "@minecraft/server";
import { Vfx, vfx } from "../core/vfx";

export const rumoDe = (de: Vector3, ate: Vector3): Vector3 => ({ x: ate.x - de.x, y: 0, z: ate.z - de.z });
const giro = (d: Vector3) => ({ x: 0, y: (Math.atan2(-d.x, d.z) * 180) / Math.PI });

export function tira(e: Entity | undefined) {
  try {
    if (e?.isValid) e.remove();
  } catch {}
}

export function leva(e: Entity | undefined, pos: Vector3, dir?: Vector3) {
  try {
    if (e?.isValid) e.teleport(pos, dir ? { rotation: giro(dir) } : undefined);
  } catch {}
}

/** acompanha `onde` enquanto o efeito existir; `onde` sem resposta = acabou o motivo, e o desenho sai junto */
export function segue(e: Entity | undefined, onde: () => { pos: Vector3; dir?: Vector3 } | undefined, cada = 2) {
  if (!e) return;
  const id = system.runInterval(() => {
    let q: { pos: Vector3; dir?: Vector3 } | undefined;
    try {
      q = e.isValid ? onde() : undefined;
    } catch {}
    if (q) return leva(e, q.pos, q.dir);
    system.clearRun(id);
    tira(e);
  }, cada);
}

/** o efeito fica nos pés (mais `alto`) de `dono` */
export function junto(dono: Entity, qual: Vfx, alto = 0, o: { tam?: number; olhando?: boolean; enquanto?: () => boolean } = {}): Entity | undefined {
  try {
    const onde = () => {
      const l = dono.location;
      const v = o.olhando ? dono.getViewDirection() : undefined;
      return { pos: { x: l.x, y: l.y + alto, z: l.z }, dir: v && { x: v.x, y: 0, z: v.z } };
    };
    const q = onde();
    const e = vfx(dono.dimension, qual, q.pos, q.dir ?? dono.getViewDirection(), { tam: o.tam });
    segue(e, () => (dono.isValid && (o.enquanto?.() ?? true) ? onde() : undefined));
    return e;
  } catch {
    return undefined;
  }
}

/** quanto do tamanho de uma pessoa o alvo tem, para o desenho caber nele */
export function porte(e: Entity): number {
  try {
    return Math.max(0.6, Math.min(2.4, (e.getHeadLocation().y - e.location.y + 0.3) / 1.9));
  } catch {
    return 1;
  }
}

/** põe um efeito `longo` de `de` apontando para `ate`; o comprimento vai em `fendas:longe` (fios e correntes) */
export function estica(e: Entity | undefined, de: Vector3, ate: Vector3, comprimento = true) {
  const d = { x: ate.x - de.x, y: ate.y - de.y, z: ate.z - de.z };
  try {
    if (!e?.isValid) return;
    leva(e, de, d);
    e.setProperty("fendas:inclina", Math.max(-90, Math.min(90, (-Math.atan2(d.y, Math.hypot(d.x, d.z)) * 180) / Math.PI)));
    if (comprimento) e.setProperty("fendas:longe", Math.min(64, Math.hypot(d.x, d.y, d.z)));
  } catch {}
}

/** desenho que viaja com um projétil: `passo` a cada tick do rastro; sem passo novo, o tiro morreu e ele sai */
export function viajante(dim: Dimension, qual: Vfx, de: Vector3, dir: Vector3, tam = 1) {
  const e = vfx(dim, qual, de, dir, { tam });
  estica(e, de, { x: de.x + dir.x, y: de.y + dir.y, z: de.z + dir.z }, false);
  let visto = system.currentTick;
  let onde = de;
  segue(e, () => (system.currentTick - visto <= 2 ? { pos: onde } : undefined), 1);
  return (q: Vector3) => {
    visto = system.currentTick;
    onde = { ...q };
    leva(e, onde);
  };
}
