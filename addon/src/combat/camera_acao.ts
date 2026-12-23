/**
 * Câmera de ação (v0.13.4): por cima do ombro na exploração, abre na luta, abre mais contra chefes e grupos
 * e fecha enquanto o golpe carrega. Só troca entre presets, então a mira do jogador nunca é girada.
 * Opcional: câmera presa no alvo travado, que usa a câmera livre com o controle relativo a ela.
 */
import { ControlScheme, EasingType, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { camAtual, camOcupada, getCameraMode, reapplyCameraMode, vaiPara } from "../core/camera";
import { isEnemy, living, log, msg } from "../core/util";
import { lockTarget, trocaAlvo } from "./lockon";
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
    return ["fendas_boss", "fendas_miniboss", "boss"].some((f) => e.matches({ families: [f] }));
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

// ---------------- câmera presa no alvo (opcional, em Opções ou /fendas:cameratrava) ----------------
const TRAVA_KEY = "fendas:camTrava";
/** recuo e altura da câmera em cada plano */
const RECUO: Record<Plano, [number, number]> = { explora: [4.2, 0.9], luta: [4.2, 0.9], chefe: [6.8, 1.9], carga: [3.3, 0.75] };
interface Trava {
  recuo: number;
  altura: number;
  plano: Plano;
  /** do alvo para o jogador, no chão */
  dir: { x: number; z: number };
  avisou?: boolean;
  alvo: string;
  /** tick da última troca de alvo: a câmera desliza até o novo */
  troca: number;
  foco?: Vector3;
  /** leitura do mouse */
  parado: number;
  encara: number;
  yaw: number[];
}
const ativa = new Map<string, Trava>();

export function cameraTrava(p: Player): boolean {
  try {
    return p.getDynamicProperty(TRAVA_KEY) === true;
  } catch {
    return false;
  }
}
export function setCameraTrava(p: Player, v: boolean) {
  p.setDynamicProperty(TRAVA_KEY, v);
  if (!v) soltaTrava(p);
}
export function alternaCameraTrava(p: Player) {
  const v = !cameraTrava(p);
  setCameraTrava(p, v);
  msg(p, v ? "§7Câmera presa no alvo: §aligada§7. Trave a mira em um inimigo para ver." : "§7Câmera presa no alvo: §cdesligada§7.");
}

const guinada = (x: number, z: number) => (Math.atan2(-x, z) * 180) / Math.PI;
/** para onde a câmera olha enquanto está presa (graus), ou undefined: é a referência do W/A/S/D nesse modo */
export function guinadaDaCamera(p: Player): number | undefined {
  const a = ativa.get(p.id);
  return a && guinada(-a.dir.x, -a.dir.z);
}
export const recuoDaTrava = (p: Player) => ativa.get(p.id)?.recuo ?? 0; // para o sim
const falta = (de: number, para: number) => ((((para - de) % 360) + 540) % 360) - 180;
/** Vira o corpo para o alvo. Só com a câmera solta do personagem: nas outras, isso giraria a visão do jogador. */
export function viraParaAlvo(p: Player, folga = 25) {
  const a = ativa.get(p.id);
  if (!a || !p.isOnGround) return; // no ar, o teleporte mataria o salto
  const e = lockTarget(p);
  const y = e?.isValid ? guinada(e.location.x - p.location.x, e.location.z - p.location.z) : guinada(-a.dir.x, -a.dir.z);
  const r = p.getRotation();
  if (Math.abs(falta(r.y, y)) < folga) return;
  a.yaw = [];
  viradoEm.set(p.id, system.currentTick);
  p.teleport(p.location, { rotation: { x: r.x, y } }); // keepVelocity não existe para jogador
}

function soltaTrava(p: Player) {
  if (!ativa.has(p.id)) return;
  try {
    viraParaAlvo(p); // a visão volta olhando para onde a câmera olhava
  } catch {}
  ativa.delete(p.id);
  try {
    p.setControlScheme();
  } catch {}
  if (getCameraMode(p) === "acao") {
    vaiPara(p, `fendas:acao_${planoDe(p)}`, 0.5);
    return;
  }
  try {
    p.camera.clear();
  } catch {}
  camAtual.delete(p.id);
  reapplyCameraMode(p);
}

/** atrás do jogador, na linha do alvo; encosta em paredes em vez de atravessar */
export function lugarDaTrava(p: Player, a: Pick<Trava, "recuo" | "altura" | "dir">): Vector3 {
  const o = p.getHeadLocation();
  const f = a.dir;
  const v = { x: f.x * a.recuo + f.z * 0.9, y: a.altura, z: f.z * a.recuo - f.x * 0.9 };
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

const GIRO = (11 * Math.PI) / 180; // por tick
const DESLIZA = 10; // ticks da câmera entre um alvo e outro
const viradoEm = new Map<string, number>();
export const direcaoTeste = new Map<string, { x: number; y: number }>(); // o boneco dos sims não informa a direção
const PARADO = 6; // ticks sem andar até o mouse valer
const PUXAO = 14; // graus em 5 ticks
/**
 * Com o controle relativo à câmera o mouse não chega ao servidor (medido em 22/12: o ângulo nem se mexe).
 * Então, parado, o jogador encara o alvo e volta ao controle normal, em que o mouse gira o corpo: um puxão troca de alvo.
 * Como o corpo já está de frente, W/A/S/D apontam para o mesmo lado nos dois controles e a troca não se nota.
 */
function leMouse(p: Player, a: Trava): ControlScheme {
  const t = system.currentTick;
  const m = direcaoTeste.get(p.id) ?? p.inputInfo.getMovementVector();
  a.parado = Math.hypot(m.x, m.y) < 0.05 && p.isOnGround ? a.parado + 1 : 0;
  if (a.parado < PARADO) {
    a.yaw = [];
    return ControlScheme.CameraRelative;
  }
  if (a.parado === PARADO) viraParaAlvo(p, 4);
  if (t - (viradoEm.get(p.id) ?? -99) <= 5 || t - a.troca < 12) return ControlScheme.LockedPlayerRelativeStrafe;
  a.yaw.push(p.getRotation().y);
  if (a.yaw.length > 5) a.yaw.shift();
  const d = falta(a.yaw[0], a.yaw[a.yaw.length - 1]);
  if (Math.abs(d) >= PUXAO) {
    a.yaw = [];
    if (!trocaAlvo(p, d > 0 ? 1 : -1)) a.troca = t - DESLIZA; // ninguém desse lado: espera antes de tentar de novo
    a.encara = t + 8;
  } else if (a.yaw.length === 5 && Math.abs(d) < 1 && t >= a.encara) viraParaAlvo(p, 10); // mouse quieto: volta a encarar o alvo
  return ControlScheme.LockedPlayerRelativeStrafe;
}

/** diagnóstico: o que o servidor enxerga quando o mouse mexe (10 s, vai para o log) */
export function medeMouse(p: Player) {
  if (!ativa.has(p.id)) return msg(p, "§7Ligue a câmera presa e trave em um inimigo antes.");
  msg(p, "§e5 segundos parado§7: mexa só o mouse, para os dois lados. Depois, §e5 segundos segurando W§7 e mexendo o mouse.");
  const t0 = system.currentTick;
  const id = system.runInterval(() => {
    const t = system.currentTick - t0;
    if (!p.isValid || t > 220) {
      system.clearRun(id);
      if (p.isValid) msg(p, "§aPronto, medição salva.");
      return;
    }
    if (t === 110) msg(p, "§eAgora segure W§7 e continue mexendo o mouse.");
    if (t % 2) return;
    const r = p.getRotation(), v = p.getViewDirection(), m = p.inputInfo.getMovementVector();
    log("mouse", t, r.x.toFixed(1), r.y.toFixed(1), "|", v.x.toFixed(2), v.y.toFixed(2), v.z.toFixed(2), "|", m.x.toFixed(2), m.y.toFixed(2), "|", (guinadaDaCamera(p) ?? 0).toFixed(1));
  }, 1);
}

export function quadroDaTrava(p: Player): boolean {
  const e = lockTarget(p);
  if (!e || !living(e)) return false;
  let a = ativa.get(p.id);
  const dx = p.location.x - e.location.x, dz = p.location.z - e.location.z, l = Math.hypot(dx, dz);
  if (!a) {
    const v = p.getViewDirection(), n = Math.hypot(v.x, v.z) || 1;
    const pl = planoDe(p);
    a = { plano: pl, recuo: RECUO[pl][0], altura: RECUO[pl][1], alvo: e.id, troca: -99, parado: 0, encara: 0, yaw: [], dir: { x: -v.x / n, z: -v.z / n } };
    ativa.set(p.id, a);
  }
  const t = system.currentTick;
  if (a.alvo !== e.id) {
    a.alvo = e.id;
    a.troca = t;
  }
  const k = Math.min(1, (t - a.troca + 1) / DESLIZA);
  if (l > 1.1) {
    // colado no alvo a direção enlouquece: mantém a última
    const de = Math.atan2(a.dir.x, a.dir.z);
    const gira = Math.atan2(dx, dz) - de;
    const passo = Math.atan2(Math.sin(gira), Math.cos(gira)) * k;
    const ang = de + Math.max(-GIRO, Math.min(GIRO, passo)); // quem atravessa o alvo não leva um giro seco de 180°
    a.dir = { x: Math.sin(ang), z: Math.cos(ang) };
  }
  const controle = leMouse(p, a);
  if (system.currentTick % 4 === 0) a.plano = planoDe(p);
  a.recuo += (RECUO[a.plano][0] - a.recuo) * 0.12;
  a.altura += (RECUO[a.plano][1] - a.altura) * 0.12;
  const h = e.getHeadLocation();
  const f = { x: h.x, y: (h.y + e.location.y) / 2 + 0.2, z: h.z };
  const g = a.foco ?? f;
  a.foco = { x: g.x + (f.x - g.x) * k, y: g.y + (f.y - g.y) * k, z: g.z + (f.z - g.z) * k };
  p.camera.setCamera("fendas:trava", {
    location: lugarDaTrava(p, a),
    facingLocation: a.foco,
    easeOptions: { easeTime: 0.12, easeType: EasingType.Linear },
  });
  // o control_scheme do preset não pegou no cliente (vídeo do Luis, 22/12): o W seguia o corpo, não a câmera
  try {
    if (p.getControlScheme() !== controle) p.setControlScheme(controle);
  } catch (err) {
    if (!a.avisou) log("câmera presa: controle relativo recusado", String(err));
    a.avisou = true;
  }
  return true;
}

export function startCameraAcao() {
  system.runInterval(() => {
    const t = system.currentTick;
    for (const p of world.getAllPlayers()) {
      try {
        if (t < (camOcupada.get(p.id) ?? 0)) continue;
        if (cameraTrava(p) && quadroDaTrava(p)) continue;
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
    for (const m of [abertaAte, ativa, viradoEm, camAtual, camOcupada]) m.delete(ev.playerId);
  });
}
