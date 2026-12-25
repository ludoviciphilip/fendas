/**
 * Criaturas que andam com o jogador (servos de ossos e familiares): nascimento registrado, passo por script e limpeza.
 * A IA do Minecraft não deixa escolher o alvo, e assim elas perseguiriam animais de amigos: tudo é movido daqui.
 */
import { Dimension, Entity, Vector3, system, world } from "@minecraft/server";
import { alive, isEnemy, log } from "../core/util";

export const TIPO_SERVO = "fendas:servo_ossos";
export const TIPOS_FAMILIAR = ["fendas:fam_lobo", "fendas:fam_lume", "fendas:fam_vigia", "fendas:fam_gralha"] as const;
const NOSSOS: readonly string[] = [TIPO_SERVO, ...TIPOS_FAMILIAR];
/** a névoa de chefe já poupa quem tem esta marca */
export const MARCA = "fendas_familiar";

const vivos = new Set<string>();

export function nasce(dim: Dimension, tipo: string, onde: Vector3): Entity | undefined {
  try {
    const e = dim.spawnEntity(tipo, onde);
    vivos.add(e.id);
    e.addTag(MARCA);
    return e;
  } catch (x) {
    log("criatura companheira não nasceu", tipo, String(x));
    return undefined;
  }
}

export function some(e: Entity | undefined) {
  if (!e) return;
  vivos.delete(e.id);
  try {
    if (e.isValid) e.remove();
  } catch (x) {
    log("não removi companheiro", String(x));
  }
}

/** caiu em luta: toca o clipe `queda` e some um segundo depois. Quem chama já o tirou da própria lista */
export function tomba(e: Entity) {
  if (!alive(e)) return some(e);
  estado(e, 3);
  system.runTimeout(() => some(e), 20);
}

/** o que sobrou de antes de reiniciar (ou perdeu o dono sem aviso) não está no registro */
function varre(e: Entity) {
  try {
    if (e.isValid && NOSSOS.includes(e.typeId) && !vivos.has(e.id)) e.remove();
  } catch (x) {
    log("limpeza de companheiro falhou", String(x));
  }
}
export function varreSobras() {
  for (const d of ["overworld", "fendas:arquipelago", "fendas:expedicoes"]) {
    try {
      const dim = world.getDimension(d);
      for (const type of NOSSOS) for (const e of dim.getEntities({ type })) varre(e);
    } catch (x) {
      log("limpeza de companheiros: dimensão", d, String(x));
    }
  }
}

/** altura do chão firme em (x, z) perto de `y`; capim e flores não contam */
export function chaoEm(dim: Dimension, x: number, y: number, z: number): number | undefined {
  try {
    const h = dim.getBlockFromRay({ x, y: y + 1.3, z }, { x: 0, y: -1, z: 0 }, { maxDistance: 5, includePassableBlocks: false, includeLiquidBlocks: true });
    if (!h) return undefined;
    return h.block.location.y + h.faceLocation.y;
  } catch {
    return undefined; // pedaço não carregado
  }
}

export function estado(e: Entity, n: 0 | 1 | 2 | 3) {
  try {
    if (e.getProperty("fendas:estado") !== n) e.setProperty("fendas:estado", n);
  } catch (x) {
    log("estado do companheiro falhou", String(x));
  }
}

/**
 * Um passo de até `vel` blocos na direção de `alvo`. Voador vai reto; no chão, sobe e desce um bloco.
 * false = caminho fechado (quem chama decide se traz para perto do dono).
 */
/** `parado` = estado ao chegar (quem voa e não quer pousar no ar usa 1) */
export function passo(e: Entity, alvo: Vector3, vel: number, voa: boolean, folga = 0.3, parado: 0 | 1 = 0): boolean {
  const l = e.location;
  const dx = alvo.x - l.x,
    dz = alvo.z - l.z,
    dy = voa ? alvo.y - l.y : 0;
  const d = Math.hypot(dx, dy, dz);
  if (d <= folga) {
    estado(e, parado);
    return true;
  }
  const k = Math.min(vel, d) / d;
  const q = { x: l.x + dx * k, y: l.y + dy * k, z: l.z + dz * k };
  if (!voa) {
    const chao = chaoEm(e.dimension, q.x, l.y, q.z);
    if (chao !== undefined && chao - l.y > 1.1) return false;
    // sem chão perto (vão, ponte): segue na altura do alvo para não ficar preso na borda
    q.y = chao ?? alvo.y;
  }
  const yaw = (Math.atan2(-dx, dz) * 180) / Math.PI;
  const ok = e.tryTeleport(q, { rotation: { x: 0, y: yaw } });
  estado(e, ok ? 1 : 0);
  return ok;
}

/** monstro que um companheiro pode atacar: nunca animal, morador, jogador ou quem só briga se provocado */
const NAO_PROVOCA = new Set(["minecraft:enderman", "minecraft:zombie_pigman", "minecraft:piglin", "minecraft:iron_golem", "fendas:npc"]);
export function inimigoDeCompanheiro(e: Entity): boolean {
  try {
    return isEnemy(e) && !NAO_PROVOCA.has(e.typeId) && !e.hasTag(MARCA) && !e.getComponent("minecraft:is_tamed");
  } catch {
    return false;
  }
}

/** quanto os inimigos encostados em `e` o ferem por segundo (a IA deles só mira jogadores) */
export function golpesEm(e: Entity, vidaMax: number): number {
  if (!alive(e)) return 0;
  let n = 0;
  for (const i of e.dimension.getEntities({ location: e.location, maxDistance: 2.2 }))
    if (inimigoDeCompanheiro(i)) n += vidaMax * (i.matches({ families: ["fendas_boss"] }) ? 0.3 : 0.1);
  return Math.min(n, vidaMax * 0.35);
}

let ligado = false;
export function startSeguidores() {
  if (ligado) return;
  ligado = true;
  world.afterEvents.entityLoad.subscribe((ev) => varre(ev.entity));
  system.runInterval(varreSobras, 100);
  system.run(varreSobras);
}

export const seguidoresTeste = { vivos };
