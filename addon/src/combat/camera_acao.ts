/**
 * Câmera de ação (v0.13.4): por cima do ombro na exploração, abre na luta, abre mais contra chefes e grupos
 * e fecha enquanto o golpe carrega. Só troca entre presets, então a mira do jogador nunca é girada.
 * Protótipo à parte: câmera presa no alvo (/fendas:cameratrava), que usa a câmera livre com controle relativo a ela.
 */
import { EasingType, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { camAtual, camOcupada, getCameraMode, reapplyCameraMode, vaiPara } from "../core/camera";
import { isEnemy, living, log, msg } from "../core/util";
import { lockTarget } from "./lockon";
import { getRT } from "./state";

export type Plano = "explora" | "luta" | "chefe" | "carga";
/** segundos da transição ao ENTRAR em cada plano */
const ENTRA: Record<Plano, number> = { explora: 1.4, luta: 0.6, chefe: 0.9, carga: 0.45 };
const LUTA = 100; // ticks sem trocar golpes até a câmera voltar a fechar
const GRUPO = 4;
const SEGURA_ABERTA = 60; // evita abrir e fechar quando o chefe entra e sai do alcance

const abertaAte = new Map<string, number>();

const chefe = (e: Entity) => {
  try {
    return e.hasComponent("minecraft:boss") || e.matches({ families: ["boss"] }) || e.matches({ families: ["miniboss"] });
  } catch {
    return false;
  }
};

function cenaGrande(p: Player): boolean {
  const lt = lockTarget(p);
  if (lt && living(lt) && chefe(lt)) return true;
  let perto = 0;
  for (const e of p.dimension.getEntities({ location: p.location, maxDistance: 18 })) {
    if (!isEnemy(e) || !living(e)) continue;
    if (chefe(e)) return true;
    if (Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z) < 9) perto++;
  }
  return perto >= GRUPO;
}

export function planoDe(p: Player): Plano {
  const r = getRT(p);
  const t = system.currentTick;
  if (r.carga >= 4) return "carga";
  if (!lockTarget(p) && t - r.lastCombat > LUTA && t - r.lastSwingTick > LUTA) return "explora";
  if (cenaGrande(p)) abertaAte.set(p.id, t + SEGURA_ABERTA);
  return t < (abertaAte.get(p.id) ?? 0) ? "chefe" : "luta";
}

// ---------------- protótipo: câmera presa no alvo ----------------
const presa = new Set<string>();
const ativa = new Set<string>();
export function alternaCameraTrava(p: Player) {
  if (presa.delete(p.id)) {
    soltaTrava(p);
    msg(p, "§7Câmera presa no alvo: §cdesligada§7.");
  } else {
    presa.add(p.id);
    msg(p, "§7Câmera presa no alvo: §aligada§7. Trave a mira em um inimigo para ver.");
  }
}
function soltaTrava(p: Player) {
  if (!ativa.delete(p.id)) return;
  try {
    p.camera.clear();
  } catch {}
  camAtual.delete(p.id);
  reapplyCameraMode(p);
}

/** atrás do jogador, na linha do alvo; encosta em paredes em vez de atravessar */
export function lugarDaTrava(p: Player, alvo: Vector3): Vector3 {
  const o = p.getHeadLocation();
  const dx = o.x - alvo.x, dz = o.z - alvo.z;
  const l = Math.hypot(dx, dz) || 1;
  const f = { x: dx / l, z: dz / l };
  const v = { x: f.x * 4.2 + f.z * 0.9, y: 0.9, z: f.z * 4.2 - f.x * 0.9 };
  const m = Math.hypot(v.x, v.y, v.z);
  let k = m;
  try {
    const h = p.dimension.getBlockFromRay(o, { x: v.x / m, y: v.y / m, z: v.z / m }, { maxDistance: m + 0.3, includePassableBlocks: false, includeLiquidBlocks: false });
    if (h) {
      const b = h.block.location, c = h.faceLocation;
      k = Math.max(0.6, Math.min(m, Math.hypot(b.x + c.x - o.x, b.y + c.y - o.y, b.z + c.z - o.z) - 0.35));
    }
  } catch {}
  return { x: o.x + (v.x / m) * k, y: o.y + (v.y / m) * k, z: o.z + (v.z / m) * k };
}

export function quadroDaTrava(p: Player): boolean {
  const e = lockTarget(p);
  if (!e || !living(e)) return false;
  const h = e.getHeadLocation();
  p.camera.setCamera("fendas:trava", {
    location: lugarDaTrava(p, e.location),
    facingLocation: { x: h.x, y: (h.y + e.location.y) / 2 + 0.2, z: h.z },
    easeOptions: { easeTime: 0.12, easeType: EasingType.Linear },
  });
  ativa.add(p.id);
  return true;
}

export function startCameraAcao() {
  system.runInterval(() => {
    const t = system.currentTick;
    for (const p of world.getAllPlayers()) {
      try {
        if (t < (camOcupada.get(p.id) ?? 0)) continue;
        if (presa.has(p.id) && quadroDaTrava(p)) continue;
        soltaTrava(p);
        if (t % 4 || getCameraMode(p) !== "acao") continue;
        const pl = planoDe(p);
        const id = `fendas:acao_${pl}`;
        if (camAtual.get(p.id) !== id) vaiPara(p, id, camAtual.has(p.id) ? ENTRA[pl] : 0);
      } catch (e) {
        if (t % 200 === 0) log("câmera de ação falhou", String(e));
      }
    }
  }, 1);
  world.afterEvents.playerLeave.subscribe((ev) => {
    for (const m of [abertaAte, presa, ativa, camAtual, camOcupada]) m.delete(ev.playerId);
  });
}
