/**
 * Câmera de ação (v0.13.4): por cima do ombro na exploração, abre na luta, abre mais contra chefes e grupos
 * e fecha enquanto o golpe carrega. Só troca entre presets, então a mira do jogador nunca é girada.
 * Opcional: câmera presa no alvo travado, que usa a câmera livre com o controle relativo a ela.
 */
import { ControlScheme, EasingType, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { camAtual, camOcupada, getCameraMode, reapplyCameraMode, vaiPara } from "../core/camera";
import { isEnemy, living, log, msg } from "../core/util";
import { apontaPara, lockTarget, trocaAlvo } from "./lockon";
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
  reto: number;
  encara: number;
  alinha: number;
  virando: number;
  controle: ControlScheme;
  /** ombro escolhido, posição lateral atual e fração livre do recuo */
  ombro: number;
  lado: number;
  solto: number;
  x?: number;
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
export const posDaTrava = (p: Player) => ativa.get(p.id)?.x ?? NaN; // para o sim
export const recuoDaTrava = (p: Player) => ativa.get(p.id)?.recuo ?? 0; // para o sim
const falta = (de: number, para: number) => ((((para - de) % 360) + 540) % 360) - 180;
function guinadaDoAlvo(p: Player, a: Trava): number {
  const e = lockTarget(p);
  return e?.isValid ? guinada(e.location.x - p.location.x, e.location.z - p.location.z) : guinada(-a.dir.x, -a.dir.z);
}
function gira(p: Player, a: Trava, y: number) {
  a.yaw = [];
  viradoEm.set(p.id, system.currentTick);
  p.teleport(p.location, { rotation: { x: p.getRotation().x, y } }); // keepVelocity não existe para jogador
}
/** Vira o corpo para o alvo de uma vez (golpes). Só com a câmera solta do personagem: nas outras, isso giraria a visão do jogador. */
export function viraParaAlvo(p: Player, folga = 25) {
  const a = ativa.get(p.id);
  if (!a || !p.isOnGround) return; // no ar, o teleporte mataria o salto
  a.virando = 0;
  const y = guinadaDoAlvo(p, a);
  if (Math.abs(falta(p.getRotation().y, y)) >= folga) gira(p, a, y);
}
/** um passo da virada suave de quem parou de andar */
function passoDaVirada(p: Player, a: Trava) {
  const de = p.getRotation().y;
  const f = falta(de, guinadaDoAlvo(p, a));
  if (Math.abs(f) < 3) return void (a.virando = 0);
  gira(p, a, de + f * (a.virando > 1 ? 0.38 : 1));
  a.virando--;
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

/** distância até a linha entrar no cubo do bloco (o faceLocation do jogo erra a face: dava 1 bloco a mais) */
function entrada(o: Vector3, v: Vector3, c: Vector3): number {
  let t = 0;
  for (const e of ["x", "y", "z"] as const) {
    if (Math.abs(v[e]) < 1e-6) continue;
    t = Math.max(t, Math.min((c[e] - o[e]) / v[e], (c[e] + 1 - o[e]) / v[e]));
  }
  return t;
}
/** blocos livres de `o` na direção `v` (unitário), com folga em volta: uma linha só deixaria a câmera raspar nas folhas */
export function livre(p: Player, o: Vector3, v: Vector3, max: number): number {
  const l = Math.hypot(v.x, v.z) || 1;
  const r = { x: v.z / l, z: -v.x / l };
  let k = max;
  for (const [s, h] of [[0, 0], [0.3, 0], [-0.3, 0], [0, 0.3], [0, -0.3]]) {
    try {
      const q = { x: o.x + r.x * s, y: o.y + h, z: o.z + r.z * s };
      const b = p.dimension.getBlockFromRay(q, v, { maxDistance: max + 0.4, includePassableBlocks: false, includeLiquidBlocks: false });
      if (!b) continue;
      k = Math.min(k, entrada(q, v, b.block.location) - 0.35);
    } catch {}
  }
  return Math.max(0.6, k);
}

/** atrás do jogador, na linha do alvo; encosta em paredes e folhas em vez de atravessar, e troca de ombro se ajudar */
export function lugarDaTrava(p: Player, a: Pick<Trava, "recuo" | "altura" | "dir" | "lado" | "ombro" | "solto">): Vector3 {
  const o = p.getHeadLocation();
  const f = a.dir;
  const para = (lado: number) => {
    const v = { x: f.x * a.recuo + f.z * lado, y: a.altura, z: f.z * a.recuo - f.x * lado };
    const m = Math.hypot(v.x, v.y, v.z);
    const u = { x: v.x / m, y: v.y / m, z: v.z / m };
    return { u, m, k: livre(p, o, u, m) };
  };
  if (system.currentTick % 5 === 0) {
    const c = para(a.ombro);
    if (c.k < c.m * 0.6 && para(-a.ombro).k > c.k * 1.4) a.ombro = -a.ombro;
  }
  a.lado += (a.ombro - a.lado) * 0.2;
  const { u, m, k } = para(a.lado);
  const quer = k / m;
  a.solto = quer < a.solto ? quer : a.solto + (quer - a.solto) * 0.1; // aproxima na hora, afasta devagar
  const d = m * a.solto;
  return { x: o.x + u.x * d, y: o.y + u.y * d, z: o.z + u.z * d };
}

const GIRO = (11 * Math.PI) / 180; // por tick
const DESLIZA = 10; // ticks da câmera entre um alvo e outro
const viradoEm = new Map<string, number>();
export const direcaoTeste = new Map<string, { x: number; y: number }>(); // o boneco dos sims não informa a direção
const PARADO = 4; // ticks sem andar até encarar o alvo
const PUXAO = 8; // graus em 5 ticks
const { CameraRelative: TELA, LockedPlayerRelativeStrafe: CORPO } = ControlScheme;
/**
 * Com o controle relativo à câmera (TELA) o mouse não chega ao servidor (medido em 22/12: o ângulo nem se mexe).
 * No controle normal (CORPO) ele gira o corpo e dá para ler. Os dois andam igual quando o corpo está de frente para o alvo:
 * parado e em W/S usa CORPO, e o puxão troca de alvo; de lado usa TELA, que mantém a volta em torno do inimigo.
 */
function leMouse(p: Player, a: Trava): ControlScheme {
  const t = system.currentTick;
  const m = direcaoTeste.get(p.id) ?? p.inputInfo.getMovementVector();
  const antes = a.controle;
  if (!p.isOnGround) return antes; // pulo: não mexe no meio
  const usaTela = () => {
    a.yaw = [];
    return (a.controle = TELA);
  };
  const desvio = Math.abs(falta(p.getRotation().y, guinadaDoAlvo(p, a)));
  const parado = Math.hypot(m.x, m.y) < 0.05;
  a.parado = parado ? a.parado + 1 : 0;
  a.reto = !parado && Math.abs(m.x) < 0.2 ? a.reto + 1 : 0;
  if (parado) {
    if (a.parado < PARADO) return antes;
    if (a.parado === PARADO && desvio > 4) a.virando = 7;
    if (a.virando) {
      passoDaVirada(p, a);
      return antes;
    }
    a.controle = CORPO;
  } else {
    a.virando = 0;
    if (!a.reto || t < a.alinha) return usaTela();
    if (antes === TELA) {
      if (a.reto < 3 || m.y < 0 || desvio > 10) return TELA; // o próprio W alinha o corpo
      a.controle = CORPO;
    } else if (desvio > (m.y > 0 ? 28 : 45)) return usaTela();
  }
  if (t - (viradoEm.get(p.id) ?? -99) <= 3 || t - a.troca < 10) return a.controle;
  a.yaw.push(p.getRotation().y);
  if (a.yaw.length > 5) a.yaw.shift();
  const d = falta(a.yaw[0], a.yaw[a.yaw.length - 1]);
  const mexeu = Math.abs(d) >= 1.5;
  if (mexeu) a.encara = t + 8;
  if ((mexeu && desvio > 4 && apontaPara(p, p.getRotation().y)) || (Math.abs(d) >= PUXAO && trocaAlvo(p, d > 0 ? 1 : -1))) {
    a.yaw = [];
    return a.controle;
  }
  if (a.yaw.length < 5 || mexeu || t < a.encara) return a.controle;
  // mouse quieto: volta a encarar o alvo
  if (parado && desvio > 6) a.virando = 6;
  else if (!parado && m.y > 0 && desvio > 8) {
    a.alinha = t + 6;
    return usaTela();
  }
  return a.controle;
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
    a = { plano: pl, recuo: RECUO[pl][0], altura: RECUO[pl][1], alvo: e.id, troca: -99, parado: 0, reto: 0, encara: 0, alinha: 0, virando: 0, controle: ControlScheme.CameraRelative, ombro: 0.9, lado: 0.9, solto: 1, yaw: [], dir: { x: -v.x / n, z: -v.z / n } };
    ativa.set(p.id, a);
  }
  const t = system.currentTick;
  if (a.alvo !== e.id) {
    a.alvo = e.id;
    a.troca = t;
    if (a.parado >= PARADO && t >= a.encara) a.virando = 7; // trocou sem o mouse: já vira para o novo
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
  const lugar = lugarDaTrava(p, a);
  a.x = lugar.x;
  p.camera.setCamera("fendas:trava", {
    location: lugar,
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

// ---------------- câmera de ação perto de folhas e paredes ----------------
const RAIO: Record<Plano, number> = { explora: 3.4, luta: 4.3, chefe: 6.2, carga: 2.9 };
/** presets mais próximos, do mais longe ao mais perto */
const PERTO: [string, number][] = [["fendas:acao_perto3", 3], ["fendas:acao_perto2", 2], ["fendas:acao_perto1", 1.2]];
const apertadoAte = new Map<string, number>();
/** O jogo desvia a câmera de blocos sólidos, mas entra nas folhas (vídeo de 22/12). Escolhe o preset que cabe atrás do jogador. */
export function presetQueCabe(p: Player, pl: Plano): string {
  const cheio = `fendas:acao_${pl}`;
  const v = p.getViewDirection(), l = p.location;
  const u = { x: -v.x, y: -v.y, z: -v.z };
  const n = Math.hypot(v.x, v.z) || 1;
  let k = RAIO[pl];
  for (const [y, lado] of [[1.5, 0], [2, 0.8]]) k = Math.min(k, livre(p, { x: l.x - (v.z / n) * lado, y: l.y + y, z: l.z + (v.x / n) * lado }, u, RAIO[pl]));
  if (k >= RAIO[pl] - 0.1) return cheio;
  const c = PERTO.find(([, r]) => r <= k && r < RAIO[pl]) ?? PERTO[PERTO.length - 1];
  return c[0];
}
const raioDe = (id: string | undefined, pl: Plano) => PERTO.find(([q]) => q === id)?.[1] ?? RAIO[pl];

export function startCameraAcao() {
  system.runInterval(() => {
    const t = system.currentTick;
    for (const p of world.getAllPlayers()) {
      try {
        if (t < (camOcupada.get(p.id) ?? 0)) continue;
        if (cameraTrava(p) && quadroDaTrava(p)) continue;
        soltaTrava(p);
        if (t % 2 || getCameraMode(p) !== "acao") continue;
        const pl = planoDe(p);
        const id = presetQueCabe(p, pl);
        const atual = camAtual.get(p.id);
        if (atual === id) continue;
        const fecha = raioDe(id, pl) < raioDe(atual, pl) && id.includes("perto");
        if (fecha) apertadoAte.set(p.id, t + 12);
        else if (atual?.includes("perto") && t < (apertadoAte.get(p.id) ?? 0)) continue; // não fica abrindo e fechando entre galhos
        vaiPara(p, id, !atual ? 0 : fecha ? 0.12 : atual.includes("perto") ? 0.5 : ENTRA[pl]);
      } catch (e) {
        if (t % 200 === 0) log("câmera de ação falhou", String(e));
      }
    }
  }, 1);
  world.afterEvents.playerLeave.subscribe((ev) => {
    for (const m of [abertaAte, apertadoAte, ativa, viradoEm, camAtual, camOcupada]) m.delete(ev.playerId);
  });
}
