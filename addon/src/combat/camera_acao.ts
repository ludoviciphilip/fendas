/**
 * Câmera de ação (v0.13.4): por cima do ombro na exploração, abre na luta, abre mais contra chefes e grupos
 * e fecha enquanto o golpe carrega. Só troca entre presets, então a mira do jogador nunca é girada.
 * Opcional: câmera presa no alvo travado, que usa a câmera livre com o controle relativo a ela.
 */
import { ControlScheme, Dimension, EasingType, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { camAtual, camOcupada, emPrimeira, getCameraMode, reapplyCameraMode, vaiPara } from "../core/camera";
import { isEnemy, living, log, msg } from "../core/util";
import { cameraPresa, lockTarget, trocaAlvo } from "./lockon";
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
  soco: number;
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
  virando: number;
  /** ombro escolhido, posição lateral atual e fração livre do recuo */
  ombro: number;
  lado: number;
  solto: number;
  /** desvio lateral em volta do jogador (radianos) quando não cabe atrás */
  angulo: number;
  anguloQuer: number;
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
  return a && guinada(-a.dir.x * Math.cos(a.angulo) - a.dir.z * Math.sin(a.angulo), -a.dir.z * Math.cos(a.angulo) + a.dir.x * Math.sin(a.angulo));
}
cameraPresa.de = (p) => ativa.has(p.id);
export const posDaTrava = (p: Player) => ativa.get(p.id)?.x ?? NaN; // para o sim
/** a câmera presa avança um pouco no acerto e volta */
export function socoNaCamera(p: Player, f: number) {
  const a = ativa.get(p.id);
  if (a) a.soco = Math.min(0.18, f);
}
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
  if (getCameraMode(p) === "acao") vaiPara(p, `fendas:acao_${planoDe(p)}`, 0.5);
  else {
    try {
      p.camera.clear();
    } catch {}
    camAtual.delete(p.id);
    reapplyCameraMode(p);
  }
  // só depois de trocar a câmera: o padrão da câmera presa é justamente o controle em que o mouse não chega ao servidor,
  // e ele sobrava aqui: tiros e efeitos saíam para onde o corpo olhava antes, não para a mira
  for (const t of [0, 3, 12]) system.runTimeout(() => controleNormal(p), t);
}
/** o mouse volta a virar o corpo */
function controleNormal(p: Player) {
  if (!p.isValid || ativa.has(p.id)) return;
  try {
    p.setControlScheme(CORPO);
  } catch {}
}

/** blocos que não tapam a visão */
const VAZADO = /light_block|fendas:luz_|short_grass|tall_grass|fern|flower|dandelion|poppy|tulip|orchid|allium|bluet|daisy|lily|sapling|snow_layer|carpet|torch|rail|button|pressure_plate|wire|mushroom$|firefly|cluster|_bud$|structure_void/;
export function tapa(dim: Dimension, x: number, y: number, z: number): boolean {
  try {
    const b = dim.getBlock({ x, y, z });
    return !!b && !b.isAir && !b.isLiquid && !VAZADO.test(b.typeId);
  } catch {
    return false; // fora do mundo ou não carregado
  }
}
/** Distância livre na linha, bloco a bloco. O getBlockFromRay do jogo atravessava folhas (45 de 584 casos no simfolhas). */
function linha(dim: Dimension, o: Vector3, v: Vector3, max: number): number {
  let x = Math.floor(o.x), y = Math.floor(o.y), z = Math.floor(o.z);
  const eixo = (p: number, d: number, c: number) => (Math.abs(d) < 1e-6 ? [0, Infinity, Infinity] : d > 0 ? [1, (c + 1 - p) / d, 1 / d] : [-1, (c - p) / d, -1 / d]);
  let [px, tx, dx] = eixo(o.x, v.x, x), [py, ty, dy] = eixo(o.y, v.y, y), [pz, tz, dz] = eixo(o.z, v.z, z);
  for (;;) {
    const t = Math.min(tx, ty, tz);
    if (t > max) return max;
    if (t === tx) (x += px), (tx += dx);
    else if (t === ty) (y += py), (ty += dy);
    else (z += pz), (tz += dz);
    if (tapa(dim, x, y, z)) return t;
  }
}
/** blocos livres de `o` na direção `v` (unitário), com folga em volta: uma linha só deixaria a câmera raspar nas folhas */
export function livre(p: Player, o: Vector3, v: Vector3, max: number): number {
  const l = Math.hypot(v.x, v.z) || 1;
  const r = { x: v.z / l, z: -v.x / l };
  let k = max + 0.3;
  for (const [s, h] of [[0, 0], [0.25, 0], [-0.25, 0], [0, 0.25], [0, -0.25]]) k = Math.min(k, linha(p.dimension, { x: o.x + r.x * s, y: o.y + h, z: o.z + r.z * s }, v, max + 0.3));
  return Math.max(0.3, k - 0.3);
}

type Lugar = Pick<Trava, "recuo" | "altura" | "dir" | "lado" | "ombro" | "solto" | "angulo" | "anguloQuer">;
const ANGULOS = [0, 0.45, -0.45, 0.9, -0.9, 1.4, -1.4];
/** Atrás do jogador, na linha do alvo. Sem espaço: aproxima, troca de ombro e, no aperto, gira em volta do jogador. */
export function lugarDaTrava(p: Player, a: Lugar, jaChegou = false): Vector3 {
  const o = p.getHeadLocation();
  const para = (lado: number, ang: number) => {
    const c = Math.cos(ang), n = Math.sin(ang);
    const f = { x: a.dir.x * c + a.dir.z * n, z: a.dir.z * c - a.dir.x * n };
    const v = { x: f.x * a.recuo + f.z * lado, y: a.altura, z: f.z * a.recuo - f.x * lado };
    const m = Math.hypot(v.x, v.y, v.z);
    const u = { x: v.x / m, y: v.y / m, z: v.z / m };
    return { u, m, k: livre(p, o, u, m) };
  };
  if (jaChegou || system.currentTick % 5 === 0) {
    if (para(a.ombro, 0).k < 2.6) {
      let melhor = -1e9, lado = a.ombro;
      for (const ang of ANGULOS)
        for (const s of [1, -1]) {
          const nota = Math.min(para(a.ombro * s, ang).k, 4) - Math.abs(ang) * 1.3 - (s < 0 ? 0.3 : 0) + (ang === a.anguloQuer ? 0.5 : 0);
          if (nota > melhor) [melhor, a.anguloQuer, lado] = [nota, ang, a.ombro * s];
        }
      a.ombro = lado;
    } else a.anguloQuer = 0;
  }
  if (jaChegou) a.angulo = a.anguloQuer;
  a.angulo += (a.anguloQuer - a.angulo) * 0.2;
  a.lado = jaChegou ? a.ombro : a.lado + (a.ombro - a.lado) * 0.2;
  const { u, m, k } = para(a.lado, a.angulo);
  const quer = k / m;
  a.solto = quer < a.solto ? quer : a.solto + (quer - a.solto) * 0.1; // aproxima na hora, afasta devagar
  const d = m * a.solto;
  return { x: o.x + u.x * d, y: o.y + u.y * d, z: o.z + u.z * d };
}

const GIRO = (11 * Math.PI) / 180; // por tick
const DESLIZA = 5; // ticks da câmera entre um alvo e outro
const viradoEm = new Map<string, number>();
export const direcaoTeste = new Map<string, { x: number; y: number }>(); // o boneco dos sims não informa a direção
const PARADO = 4; // ticks sem andar até encarar o alvo
const PUXAO = 7; // graus para o lado
const { CameraRelative: TELA, LockedPlayerRelativeStrafe: CORPO } = ControlScheme;
/**
 * Com o controle relativo à câmera (TELA) o mouse não chega ao servidor (medido em 22/12: o ângulo nem se mexe).
 * No controle normal (CORPO) ele gira o corpo e dá para ler, mas aí o corpo também desvia quem está andando: na 0.13.9 o
 * jogador andava torto e a câmera enlouquecia. Por isso CORPO só vale parado, já de frente para o alvo.
 * O lado do puxão é sempre o da tela, não importa para onde a cabeça aponta.
 */
function leMouse(p: Player, a: Trava): ControlScheme {
  const t = system.currentTick;
  const m = direcaoTeste.get(p.id) ?? p.inputInfo.getMovementVector();
  a.parado = Math.hypot(m.x, m.y) < 0.05 && p.isOnGround ? a.parado + 1 : 0;
  if (a.parado < PARADO) {
    a.virando = 0;
    a.yaw = [];
    return TELA;
  }
  const y = p.getRotation().y;
  const desvio = falta(guinadaDoAlvo(p, a), y); // + = direita
  if (a.parado === PARADO && Math.abs(desvio) > 4) a.virando = 7;
  if (a.virando) {
    passoDaVirada(p, a);
    return a.parado > PARADO + 8 ? CORPO : TELA;
  }
  if (t - (viradoEm.get(p.id) ?? -99) <= 3) return CORPO;
  a.yaw.push(y);
  if (a.yaw.length > 5) a.yaw.shift();
  const mexeu = Math.abs(falta(a.yaw[0], y));
  if (mexeu >= 1.5) a.encara = t + 8;
  if (mexeu >= 1.5 && Math.abs(desvio) >= PUXAO && t - a.troca >= 10) {
    if (trocaAlvo(p, desvio > 0 ? 1 : -1)) a.virando = 7;
    else a.troca = t; // ninguém desse lado: espera antes de tentar de novo
    a.yaw = [];
  } else if (a.yaw.length === 5 && mexeu < 1 && t >= a.encara && Math.abs(desvio) > 5) a.virando = 6; // mouse quieto: volta a encarar
  return CORPO;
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
    a = { plano: pl, recuo: RECUO[pl][0], soco: 0, altura: RECUO[pl][1], alvo: e.id, troca: -99, parado: 0, encara: 0, virando: 0, ombro: 0.9, lado: 0.9, solto: 1, angulo: 0, anguloQuer: 0, yaw: [], dir: { x: -v.x / n, z: -v.z / n } };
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
    const lim = t - a.troca <= 9 ? GIRO * 2.6 : GIRO; // trocou de alvo: chega em menos de meio segundo, mesmo atrás do jogador
    const ang = de + Math.max(-lim, Math.min(lim, passo)); // quem atravessa o alvo não leva um giro seco de 180°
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
  // o avanço do golpe é aplicado só neste quadro: lugarDaTrava guarda o estado em `a`
  const recuo = a.recuo;
  a.recuo *= 1 - a.soco;
  const lugar = lugarDaTrava(p, a);
  a.recuo = recuo;
  a.soco = a.soco > 0.005 ? a.soco * 0.7 : 0;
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
/** raio, lado e altura de cada preset: iguais aos de scripts/gen_cameras.py. A altura conta a partir dos OLHOS. */
const MEDIDAS: Record<string, [number, number, number]> = {
  "fendas:acao_explora": [3.4, 0.9, 1.25],
  "fendas:acao_luta": [4.3, 0.7, 1.35],
  "fendas:acao_chefe": [6.2, 0.35, 1.75],
  "fendas:acao_carga": [2.9, 0.95, 1.2],
  "fendas:acao_perto3": [3, 0.7, 0.75],
  "fendas:acao_perto2": [2, 0.6, 0.4],
  "fendas:acao_perto1": [1.2, 0.45, 0.15],
};
const PERTO: [string, number][] = ["fendas:acao_perto3", "fendas:acao_perto2", "fendas:acao_perto1"].map((q) => [q, MEDIDAS[q][0]]);
const apertadoAte = new Map<string, number>();
const OLHOS = 1.62;
function eixo(p: Player, id: string): { o: Vector3; u: Vector3 } {
  const [, lado, alt] = MEDIDAS[id];
  const v = p.getViewDirection(), l = p.location, n = Math.hypot(v.x, v.z) || 1;
  return { o: { x: l.x - (v.z / n) * lado, y: l.y + OLHOS + alt, z: l.z + (v.x / n) * lado }, u: { x: -v.x, y: -v.y, z: -v.z } };
}
export function pontoDoPreset(p: Player, id: string): Vector3 {
  const { o, u } = eixo(p, id), r = MEDIDAS[id][0];
  return { x: o.x + u.x * r, y: o.y + u.y * r, z: o.z + u.z * r };
}
function cabe(p: Player, id: string): boolean {
  const { o, u } = eixo(p, id), r = MEDIDAS[id][0];
  const h = { ...p.location, y: p.location.y + OLHOS };
  const s = { x: o.x - h.x, y: o.y - h.y, z: o.z - h.z }, m = Math.hypot(s.x, s.y, s.z);
  // dos olhos até o eixo (galho em cima da cabeça) e do eixo até a câmera
  return livre(p, h, { x: s.x / m, y: s.y / m, z: s.z / m }, m) >= m - 0.05 && livre(p, o, u, r) >= r - 0.05;
}
/** O jogo desvia a câmera de blocos sólidos, mas entra nas folhas (vídeos de 22/12). Escolhe o maior preset que cabe. */
export function presetQueCabe(p: Player, pl: Plano): string {
  const cheio = `fendas:acao_${pl}`;
  if (cabe(p, cheio)) return cheio;
  return (PERTO.find(([q, r]) => r < RAIO[pl] && cabe(p, q)) ?? PERTO[PERTO.length - 1])[0];
}
const raioDe = (id: string | undefined, pl: Plano) => PERTO.find(([q]) => q === id)?.[1] ?? RAIO[pl];

export function startCameraAcao() {
  system.runInterval(() => {
    const t = system.currentTick;
    for (const p of world.getAllPlayers()) {
      try {
        if (t < (camOcupada.get(p.id) ?? 0)) continue;
        if (!emPrimeira(p) && cameraTrava(p) && quadroDaTrava(p)) continue; // em primeira pessoa a câmera não sai dos olhos
        soltaTrava(p);
        if (t % 20 === 0 && p.getControlScheme() !== CORPO) controleNormal(p);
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
