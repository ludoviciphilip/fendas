import { sabido } from "../realm/afinidades";
import { AimAssistCategorySettings, AimAssistPresetSettings, AimAssistTargetMode, Dimension, Entity, MolangVariableMap, Player, Vector3, system, world } from "@minecraft/server";
import { getData } from "../core/data";
import { isEnemy, isTarget, morador, living, log, msg } from "../core/util";
import { podeFerir } from "./pvp";
import { ALTURA_MOD } from "./alturas";

// ======================= TRAVA DE MIRA (lock-on) =======================
// Gatilho: agachar 2× rápido (ou 3× se a esquiva estiver em "agachar duas vezes").
// Trava no inimigo mais próximo da mira (até 20 blocos, cone de 40°); a câmera
// acompanha o alvo. Solta: repetir o gesto, alvo morre, fica longe (>26) ou
// some de vista por 2 s.  ⚖ números em CFG.
export const LOCK_CFG = {
  range: 20,
  breakRange: 26,
  coneDeg: 40,
  tapWindow: 8, // ticks entre toques
  smooth: 0.7, // 0..1 por correção (1 = instantâneo)
  losGrace: 40,
};

interface Lock {
  target: Entity;
  lostTicks: number;
  /** o alvo é jogador: se sair do mundo, só solta */
  jogador?: boolean;
}
const locks = new Map<string, Lock>();
const taps = new Map<string, number[]>();

export const lockTarget = (p: Player) => locks.get(p.id)?.target;
/** direção do olho do jogador até o alvo travado (ou a direção da mira, sem trava) */
export function aimDir(p: Player): Vector3 {
  const t = lockTarget(p);
  if (t && living(t)) {
    const eye = p.getHeadLocation();
    const a = pontoVisivel(p.dimension, eye, t);
    const d = { x: a.x - eye.x, y: a.y - eye.y, z: a.z - eye.z };
    const l = Math.hypot(d.x, d.y, d.z) || 1;
    return { x: d.x / l, y: d.y / l, z: d.z / l };
  }
  return p.getViewDirection();
}

function aimPoint(e: Entity): Vector3 {
  try {
    const h = e.getHeadLocation();
    return { x: h.x, y: (h.y + e.location.y) / 2 + 0.3, z: h.z };
  } catch {
    return { ...e.location, y: e.location.y + 1 };
  }
}

/**
 * Há bloco entre `de` e `ate`? O maxDistance do jogo conta blocos atravessados, não distância reta: na diagonal ele desiste
 * antes e diz "livre" com pedra na frente (medido no servidor, simsondamira). Por isso o limite é folgado e a distância até
 * a pedra é conferida aqui.
 */
export function tapado(dim: Dimension, de: Vector3, ate: Vector3): boolean {
  const d = { x: ate.x - de.x, y: ate.y - de.y, z: ate.z - de.z };
  const l = Math.hypot(d.x, d.y, d.z);
  if (l < 0.5) return false;
  try {
    const h = dim.getBlockFromRay(de, { x: d.x / l, y: d.y / l, z: d.z / l }, { maxDistance: Math.ceil(Math.abs(d.x) + Math.abs(d.y) + Math.abs(d.z)) + 3, includePassableBlocks: false });
    if (!h) return false;
    const b = h.block.location, f = h.faceLocation;
    return Math.hypot(b.x + f.x - de.x, b.y + f.y - de.y, b.z + f.z - de.z) < l;
  } catch {
    return false;
  }
}
/** quanto cada alvo travado andou no último tick (a velocidade do motor é zero em quem é movido por script) */
const passos = new Map<string, { em: Vector3; passo: Vector3; t: number }>();
function medePasso(e: Entity) {
  const x = passos.get(e.id), em = e.location, t = system.currentTick;
  if (x?.t === t) return;
  const q = x && x.t === t - 1 ? { x: em.x - x.em.x, y: em.y - x.em.y, z: em.z - x.em.z } : { x: 0, y: 0, z: 0 };
  // salto de lugar não é andar
  passos.set(e.id, { em, t, passo: Math.hypot(q.x, q.z) > 1.2 ? { x: 0, y: 0, z: 0 } : q });
}
export function passoDoAlvo(e: Entity): Vector3 {
  const x = passos.get(e.id);
  if (x && system.currentTick - x.t <= 1) return x.passo;
  try {
    return e.getVelocity();
  } catch {
    return { x: 0, y: 0, z: 0 };
  }
}
/**
 * Onde mirar em `e` visto de `de`: o meio do corpo; se a beirada em que ele está tapa o meio (alvo mais alto), a parte de
 * cima que aparece. Sem nada à vista, o meio.
 */
export function pontoVisivel(dim: Dimension, de: Vector3, e: Entity): Vector3 {
  const meio = aimPoint(e);
  if (!tapado(dim, de, meio)) return meio;
  let topo = meio.y + 0.5;
  let meiaLargura = 0.3;
  try {
    const c = e.getAABB();
    topo = c.center.y + c.extent.y;
    meiaLargura = Math.min(c.extent.x, c.extent.z);
  } catch {}
  // a face virada para quem atira aparece antes do eixo do corpo
  const dx = de.x - meio.x,
    dz = de.z - meio.z,
    plano = Math.hypot(dx, dz) || 1;
  const perto = { x: meio.x + (dx / plano) * meiaLargura * 0.8, z: meio.z + (dz / plano) * meiaLargura * 0.8 };
  let justo: Vector3 | undefined;
  for (const y of [(meio.y + topo) / 2, topo - 0.3, topo - 0.12])
    for (const q of [{ x: meio.x, y, z: meio.z }, { x: perto.x, y, z: perto.z }]) {
      if (tapado(dim, de, q)) continue;
      // com folga por baixo a flecha não raspa a beirada
      if (!tapado(dim, de, { x: q.x, y: q.y - 0.2, z: q.z })) return q;
      justo ??= q;
    }
  return justo ?? meio;
}

function anglesTo(p: Player, to: Vector3) {
  const eye = p.getHeadLocation();
  const dx = to.x - eye.x,
    dy = to.y - eye.y,
    dz = to.z - eye.z;
  const yaw = (Math.atan2(-dx, dz) * 180) / Math.PI;
  const pitch = (-Math.atan2(dy, Math.hypot(dx, dz)) * 180) / Math.PI;
  return { yaw, pitch };
}
const wrap = (a: number) => ((((a + 180) % 360) + 360) % 360) - 180;

const ehJogador = (e: Entity) => e.typeId === "minecraft:player";
/** outro jogador só é travado se puder ser ferido e não estiver invisível nem sob véu ou manto */
export function podeTravar(p: Player, e: Entity): boolean {
  if (!podeFerir(p, e)) return false;
  return !e.getEffect("invisibility") && !e.hasTag("fendas_veu") && !e.hasTag("fendas_manto");
}
/** aldeão, golem ou bicho: dá para travar de propósito, mas nunca no lugar de um inimigo */
const pacifico = (e: Entity) => !ehJogador(e) && !isEnemy(e);
/** quem a troca aceita: inimigo, ou jogador que pode ser travado. Com um pacífico na mira, outros pacíficos também */
const trocavel = (p: Player, e: Entity) => {
  if (ehJogador(e)) return podeTravar(p, e);
  if (isEnemy(e)) return true;
  const atual = lockTarget(p);
  return !!atual?.isValid && pacifico(atual) && isTarget(e, p);
};
/** golem e aldeão só com a mira quase em cima (graus): numa vila, a trava não gruda em quem está de lado */
const CONE_MORADOR = 15;
/** quanto um pacífico pesa a mais na nota */
const PESO_PACIFICO = 20;
/** quanto um jogador pesa a mais na nota: igualmente na mira, o inimigo ganha */
const DESEMPATE = 6;

function pickTarget(p: Player): Entity | undefined {
  const eye = p.getHeadLocation();
  const v = p.getViewDirection();
  let best: Entity | undefined;
  let bestScore = 1e9;
  for (const e of p.dimension.getEntities({ location: p.location, maxDistance: LOCK_CFG.range })) {
    if (e.id === p.id || !isTarget(e, p) || !living(e) || (ehJogador(e) && !podeTravar(p, e))) continue;
    const a = aimPoint(e);
    const d = { x: a.x - eye.x, y: a.y - eye.y, z: a.z - eye.z };
    const len = Math.hypot(d.x, d.y, d.z) || 1;
    const cos = (d.x * v.x + d.y * v.y + d.z * v.z) / len;
    const ang = (Math.acos(Math.max(-1, Math.min(1, cos))) * 180) / Math.PI;
    if (ang > (morador(e) ? CONE_MORADOR : LOCK_CFG.coneDeg)) continue;
    const score = ang * 2 + len + (ehJogador(e) ? DESEMPATE : pacifico(e) ? PESO_PACIFICO : 0); // prioriza o que está na mira, depois o mais perto
    if (score < bestScore) {
      bestScore = score;
      best = e;
    }
  }
  return best;
}

export function toggleLock(p: Player) {
  if (locks.has(p.id)) {
    release(p, "§7Mira solta.");
    return;
  }
  const t = pickTarget(p);
  if (!t) {
    p.onScreenDisplay.setActionBar("§7Ninguém na mira para travar.");
    return;
  }
  locks.set(p.id, { target: t, lostTicks: 0, jogador: ehJogador(t) });

  let name = t.typeId.replace(/^\w+:/, "");
  try {
    if (t.nameTag) name = t.nameTag;
  } catch {}
  const sei = sabido(p, t);
  p.onScreenDisplay.setActionBar(`§c◎ §fAlvo: §e${name} ${sei || "§7(habilidades e investidas miram nele)"}`);
  try {
    p.playSound("random.click", { pitch: 1.6, volume: 0.6 });
  } catch {}
}

function aVista(p: Player, e: Entity): boolean {
  try {
    const o = p.getHeadLocation();
    return !tapado(p.dimension, o, pontoVisivel(p.dimension, o, e));
  } catch {
    return true;
  }
}
function prende(p: Player, e: Entity) {
  locks.set(p.id, { target: e, lostTicks: 0, jogador: ehJogador(e) });
  try {
    p.playSound("random.click", { pitch: 1.6, volume: 0.6 });
  } catch {}
}
/** passa a trava para o inimigo mais próximo do lado pedido da tela (1 = direita, -1 = esquerda, 0 = o próximo da roda) */
export function trocaAlvo(p: Player, lado: 1 | -1 | 0): boolean {
  const atual = lockTarget(p);
  if (!atual?.isValid) return false;
  const ref = anglesTo(p, aimPoint(atual)).yaw;
  let melhor: Entity | undefined;
  let nota = 1e9;
  for (const e of p.dimension.getEntities({ location: p.location, maxDistance: LOCK_CFG.range })) {
    if (e.id === p.id || e.id === atual.id || !trocavel(p, e) || !living(e)) continue;
    const dif = wrap(anglesTo(p, aimPoint(e)).yaw - ref);
    const ang = lado ? dif * lado : (dif + 360) % 360;
    if (lado && (ang < 1 || ang > 150)) continue;
    const n = !lado ? ang : ang + Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z) * 1.5;
    if (n < nota && aVista(p, e)) {
      nota = n;
      melhor = e;
    }
  }
  if (melhor) prende(p, melhor);
  return !!melhor;
}
const chefe = (e: Entity): boolean => {
  try {
    return ["fendas_boss", "fendas_miniboss", "boss"].some((f) => e.matches({ families: [f] }));
  } catch {
    return false;
  }
};
/** o alvo morreu: volta para o chefe da luta, se houver; senão, o inimigo mais perto */
function proximoAlvo(p: Player): boolean {
  const L = p.dimension
    .getEntities({ location: p.location, maxDistance: LOCK_CFG.breakRange - 2 })
    .filter((e) => isEnemy(e) && living(e) && (chefe(e) || Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z) <= 12))
    .sort((a, b) => Number(chefe(b)) - Number(chefe(a)) || Math.hypot(a.location.x - p.location.x, a.location.z - p.location.z) - Math.hypot(b.location.x - p.location.x, b.location.z - p.location.z));
  const e = L.find((q) => aVista(p, q));
  if (e) prende(p, e);
  return !!e;
}

// assistência de mira nativa (puxa a mira suavemente para monstros) enquanto travado
let assistReady = false;
function registerAssist() {
  try {
    const reg = world.getAimAssist();
    if (!reg.getCategory("fendas:inimigos")) {
      const c = new AimAssistCategorySettings("fendas:inimigos");
      c.defaultEntityPriority = 0;
      c.defaultBlockPriority = 0;
      c.setEntityTypeFamilyPriorities({ monster: 100, fendas_inimigo: 100, boss: 120 });
      reg.addCategory(c);
    }
    if (!reg.getPreset("fendas:trava")) {
      const ps = new AimAssistPresetSettings("fendas:trava");
      ps.defaultItemSettings = "fendas:inimigos";
      ps.handSettings = "fendas:inimigos";
      ps.setExcludedEntityTypeFamilyTargets(["player"]);
      reg.addPreset(ps);
    }
    assistReady = true;
  } catch (e) {
    console.warn("[Fendas] aim assist indisponível:", String(e));
  }
}
function setAssist(p: Player, on: boolean) {
  if (!assistReady) return;
  try {
    p.getAimAssist().set(on ? { presetId: "fendas:trava", targetMode: AimAssistTargetMode.Angle, viewAngle: { x: 30, y: 30 }, distance: LOCK_CFG.range } : undefined);
  } catch {}
}

function release(p: Player, why?: string) {
  locks.delete(p.id);
  setAssist(p, false);
  if (why)
    try {
      p.onScreenDisplay.setActionBar(why);
    } catch {}
}

// Troca de alvo andando (0.13.13): um toque rápido no agachar. Segurar é golpe pesado, com Pular é esquiva; nenhum dos dois troca.
const TOQUE = 6; // ticks: mais que isso é agachar de verdade
const toque = new Map<string, number>();
const limpos = new Map<string, number[]>(); // toques curtos, sem golpe, pulo nem carga no meio: só eles soltam a mira
const cancelou = new Map<string, number>();
const ESPERA = 5; // ticks: quem solta o agachar e ataca logo em seguida queria o golpe, não outro alvo
/** golpe ou pulo no meio: o agachar era para outra coisa, não para a mira */
export function toqueCancela(p: Player) {
  cancelou.set(p.id, system.currentTick);
  toque.delete(p.id);
  limpos.delete(p.id);
  taps.delete(p.id);
}
export function toqueComeca(p: Player) {
  if (locks.has(p.id)) toque.set(p.id, system.currentTick);
}
export function toqueSolta(p: Player): boolean {
  const t0 = toque.get(p.id);
  toque.delete(p.id);
  const t = system.currentTick;
  if (t0 === undefined || t - t0 > TOQUE || !locks.has(p.id)) return limpos.delete(p.id), false;
  const dd = getData(p).dodge === "dd", need = dd ? 3 : 2;
  const L = (limpos.get(p.id) ?? []).filter((x) => t - x <= 10 * (need - 1));
  L.push(t);
  limpos.set(p.id, L);
  if (L.length >= need && Math.abs(p.inputInfo.getMovementVector().x) <= 0.5) {
    limpos.delete(p.id);
    release(p, "§7Mira solta.");
    return false;
  }
  if (dd) return false;
  const v = p.inputInfo.getMovementVector();
  if (Math.hypot(v.x, v.y) <= 0.2) return false; // parado, quem troca é o mouse
  const alvo = lockTarget(p)?.id;
  system.runTimeout(() => {
    if (p.isValid && (cancelou.get(p.id) ?? -99) < t && lockTarget(p)?.id === alvo) trocaPeloToque(p);
  }, ESPERA);
  return true;
}
/**
 * O inimigo mais perto, sem olhar para que lado o jogador anda (pedido do Luis, 23/12). Toques seguidos passam do mais perto ao mais
 * longe: quem já foi alvo nos últimos 3 s fica para o fim, senão a mira pularia sempre entre os mesmos dois.
 */
const passados = new Map<string, Map<string, number>>();
const LEMBRA = 60;
export function trocaPeloToque(p: Player): boolean {
  const atual = lockTarget(p);
  if (!atual?.isValid) return false;
  const t = system.currentTick;
  const idos = passados.get(p.id) ?? new Map<string, number>();
  for (const [id, em] of idos) if (t - em > LEMBRA) idos.delete(id);
  idos.set(atual.id, t);
  passados.set(p.id, idos);
  const longe = (e: Entity) => Math.hypot(e.location.x - p.location.x, e.location.y - p.location.y, e.location.z - p.location.z);
  const L = p.dimension
    .getEntities({ location: p.location, maxDistance: LOCK_CFG.range })
    .filter((e) => e.id !== p.id && e.id !== atual.id && trocavel(p, e) && living(e) && aVista(p, e))
    .sort((a, b) => Number(pacifico(a)) - Number(pacifico(b)) || longe(a) - longe(b));
  let e = L.find((q) => !idos.has(q.id));
  if (!e) {
    // a volta fechou: recomeça do mais perto
    idos.clear();
    idos.set(atual.id, t);
    e = L[0];
  }
  if (e) prende(p, e);
  return !!e;
}

/** chamado pelo combate a cada toque de agachar */
export function onSneakTap(p: Player) {
  const t = system.currentTick;
  const need = getData(p).dodge === "dd" ? 3 : 2;
  const arr = (taps.get(p.id) ?? []).filter((x) => t - x <= LOCK_CFG.tapWindow * (need - 1));
  arr.push(t);
  if (arr.length >= need) {
    taps.set(p.id, []);
    const x = locks.has(p.id) ? p.inputInfo.getMovementVector().x : 0; // + = esquerda
    // andando para o lado, cada toque já troca de alvo (toqueSolta): dois seguidos são duas trocas, não soltar a mira
    if (getData(p).dodge === "dd" && Math.abs(x) > 0.5) trocaPeloToque(p);
    else if (!locks.has(p.id)) {
      toqueCancela(p);
      toggleLock(p);
    } // já presa: quem solta é toqueSolta, no fim do segundo toque limpo
    return true;
  }
  taps.set(p.id, arr);
  return false;
}

// ---------------- botão próprio da mira ----------------
// O jogo só informa pular e agachar. Mas quem ligar um botão livre (o clique do scroll, por exemplo) a um espaço da barra nos controles do
// Minecraft pode reservar esse espaço para a mira: ao ser escolhido, a arma volta para a mão e a mira prende. Duas vezes seguidas, solta.
const SLOT_KEY = "fendas:slotMira";
const apertou = new Map<string, number>();
export function defineBotaoMira(p: Player, slot: number) {
  const n = Math.floor(slot);
  p.setDynamicProperty(SLOT_KEY, n >= 1 && n <= 9 ? n : undefined);
  msg(p, n >= 1 && n <= 9 ? `§aEspaço ${n} da barra agora é o botão da mira.§7 Um toque prende ou troca de alvo; dois seguidos soltam. §8/fendas:botaomira 0 desliga.` : "§7Botão da mira desligado.");
}
/** um toque prende (ou passa ao próximo); dois em meio segundo soltam */
export function botaoMira(p: Player) {
  const t = system.currentTick, ha = t - (apertou.get(p.id) ?? -99);
  if (!locks.has(p.id)) {
    if (ha > 10) toggleLock(p);
    apertou.delete(p.id);
    return;
  }
  if (ha <= 10) {
    apertou.delete(p.id);
    return release(p, "§7Mira solta.");
  }
  apertou.set(p.id, t);
  // espera para saber se vem o segundo toque; sem ele, é troca de alvo
  system.runTimeout(() => p.isValid && apertou.get(p.id) === t && trocaPeloToque(p), 11);
}
/**
 * Troca pelo olhar (0.15.20). Na câmera clássica (e na de ação solta) nada prende a visão: quem vira para outro inimigo e
 * fica nele por um instante passa a mira. Com a câmera presa, quem lê o mouse é camera_acao.ts.
 */
export const OLHAR = { dentro: 9, fora: 12, melhor: 6, ticks: 4, espera: 8 };
export const cameraPresa = { de: (_p: Player): boolean => false };
const olhando = new Map<string, { id: string; n: number; livre: number }>();
/** graus entre a mira e o corpo do inimigo: 0 com a mira em cima dele, por maior ou mais perto que esteja */
function foraDaMira(p: Player, e: Entity): number {
  const a = anglesTo(p, aimPoint(e)), r = p.getRotation(), o = p.getHeadLocation();
  const longe = Math.max(0.8, Math.hypot(e.location.x - o.x, e.location.z - o.z));
  const alto = Math.max(0.6, e.getHeadLocation().y - e.location.y + 0.3) / 2;
  const graus = (x: number) => (Math.atan2(x, longe) * 180) / Math.PI;
  return Math.hypot(Math.max(0, Math.abs(wrap(a.yaw - r.y)) - graus(0.5)), Math.max(0, Math.abs(a.pitch - r.x) - graus(alto)));
}
function trocaPeloOlhar(p: Player, atual: Entity) {
  const o = olhando.get(p.id) ?? { id: "", n: 0, livre: 0 };
  olhando.set(p.id, o);
  if (cameraPresa.de(p) || system.currentTick < o.livre) return void (o.n = 0);
  const nele = foraDaMira(p, atual);
  if (nele < OLHAR.fora) return void (o.n = 0);
  let melhor: Entity | undefined;
  let nota = OLHAR.dentro;
  for (const e of p.dimension.getEntities({ location: p.location, maxDistance: LOCK_CFG.range })) {
    if (e.id === p.id || e.id === atual.id || !trocavel(p, e) || !living(e)) continue;
    const g = foraDaMira(p, e);
    if (g < nota && g < nele - OLHAR.melhor && aVista(p, e)) (nota = g), (melhor = e);
  }
  if (!melhor) return void (o.n = 0);
  o.n = o.id === melhor.id ? o.n + 1 : 1;
  o.id = melhor.id;
  if (o.n < OLHAR.ticks) return;
  o.n = 0;
  o.livre = system.currentTick + OLHAR.espera;
  prende(p, melhor);
}
function ouveBotao() {
  world.afterEvents.playerHotbarSelectedSlotChange.subscribe((ev) => {
    const p = ev.player, n = p.getDynamicProperty(SLOT_KEY);
    if (typeof n !== "number" || ev.newSlotSelected !== n - 1 || ev.previousSlotSelected === n - 1) return;
    const volta = ev.previousSlotSelected;
    system.run(() => {
      if (!p.isValid) return;
      p.selectedSlotIndex = volta;
      botaoMira(p);
    });
  });
}

/** diagnóstico: o que chega ao servidor com o botão de ataque segurado (vai para o log) */
export function medeAtaque(p: Player) {
  msg(p, "§e8 segundos§7: mire no vazio e clique 3 vezes. Depois §esegure o ataque§7 até acabar. Repita o comando olhando para um inimigo.");
  const t0 = system.currentTick;
  const golpe = world.afterEvents.playerSwingStart.subscribe((ev) => ev.player.id === p.id && log("ataque", system.currentTick - t0, "balanço", ev.swingSource));
  const bate = world.afterEvents.entityHitEntity.subscribe((ev) => ev.damagingEntity.id === p.id && log("ataque", system.currentTick - t0, "acertou", ev.hitEntity.typeId));
  system.runTimeout(() => {
    world.afterEvents.playerSwingStart.unsubscribe(golpe);
    world.afterEvents.entityHitEntity.unsubscribe(bate);
    if (p.isValid) msg(p, "§aPronto, medição salva.");
  }, 160);
}

// ---------------- a marca da trava: asas douradas com rubi (scripts/gen_particles.py) ----------------
/** ticks para as asas abrirem e a marca pousar */
const POUSA = 5;
/** topo do desenho dos que o jogo base desenha maiores que a caixa de colisão (os do mod vêm de alturas.ts) */
const ALTO_VANILLA: Record<string, number> = {
  "minecraft:player": 2,
  "minecraft:villager_v2": 2.15,
  "minecraft:villager": 2.15,
  "minecraft:iron_golem": 2.7,
  "minecraft:wolf": 1.05,
  "minecraft:enderman": 2.9,
  "minecraft:witch": 2.6,
  "minecraft:pillager": 2.2,
  "minecraft:ravager": 2.3,
  "minecraft:warden": 3,
};
/** quantos blocos, a partir dos pés, o corpo desenhado ocupa (e o nome em cima dele, quando há) */
export function alturaDe(e: Entity): number {
  const y = e.location.y;
  let alto = ALTURA_MOD[e.typeId] ?? ALTO_VANILLA[e.typeId] ?? 0;
  try {
    const c = e.getAABB();
    alto = Math.max(alto, c.center.y + c.extent.y - y);
  } catch {}
  try {
    alto = Math.max(alto, e.getHeadLocation().y - y + 0.35);
  } catch {}
  return alto + (e.typeId === "minecraft:player" || e.nameTag ? 0.35 : 0);
}
interface Marca {
  alvo: string;
  desde: number;
  visto: number;
  /** onde a marca está, a velocidade dela e a do alvo (blocos por tick), e onde o alvo estava */
  p?: Vector3;
  v: Vector3;
  va: Vector3;
  ant?: Vector3;
}
const marcas = new Map<string, Marca>();
/**
 * A marca nova nasce exatamente onde a anterior chegou, e a velocidade é que corrige o rumo. Antes cada uma nascia no alvo e seguia um
 * palpite: num empurrão ou num passo dado pelo script, duas apareciam lado a lado.
 */
export function segueMarca(s: Marca, a: Vector3): { p: Vector3; v: Vector3 } {
  const longe = !!s.p && Math.hypot(a.x - s.p.x, a.y - s.p.y, a.z - s.p.z) > 4;
  if (!s.p || longe) (s.p = { ...a }), (s.v = { x: 0, y: 0, z: 0 }), (s.va = { x: 0, y: 0, z: 0 }), (s.ant = undefined);
  else s.p = { x: s.p.x + s.v.x, y: s.p.y + s.v.y, z: s.p.z + s.v.z };
  const eixo = (k: "x" | "y" | "z") => {
    if (s.ant) s.va[k] += (a[k] - s.ant[k] - s.va[k]) * 0.3;
    s.v[k] = s.va[k] + (a[k] - s.p![k]) * 0.35;
  };
  eixo("x"), eixo("y"), eixo("z");
  s.ant = { ...a };
  return { p: s.p, v: s.v };
}
/** onde e como a marca é desenhada neste tick: cresce com a distância; ao travar, desce com as asas abrindo */
export function marcaEm(p: Player, e: Entity, idade: number) {
  const dist = Math.hypot(e.location.x - p.location.x, e.location.y - p.location.y, e.location.z - p.location.z);
  const meia = Math.max(0.22, Math.min(0.55, 0.19 + dist * 0.014));
  const t = Math.min(1, idade / POUSA);
  const paira = Math.sin(idade * 0.14) * 0.05 * t;
  // o desenho ocupa uns 0,8 do meio lado para baixo do centro
  const y = e.location.y + alturaDe(e) + meia * 0.8 + 0.1 + (1 - t) * (1 - t) * 0.6 + paira;
  return { y, meia, quadro: Math.min(4, idade), paira };
}
function marker(p: Player, e: Entity) {
  try {
    const t = system.currentTick;
    let s = marcas.get(p.id);
    if (!s || s.alvo !== e.id || t - s.visto > 2) marcas.set(p.id, (s = { alvo: e.id, desde: t, visto: t, v: { x: 0, y: 0, z: 0 }, va: { x: 0, y: 0, z: 0 } }));
    s.visto = t;
    const { y, meia, quadro } = marcaEm(p, e, t - s.desde);
    const { p: onde, v } = segueMarca(s, { x: e.location.x, y, z: e.location.z });
    const m = new MolangVariableMap();
    m.setFloat("variable.size", meia);
    m.setFloat("variable.quadro", quadro);
    m.setFloat("variable.vx", v.x * 20);
    m.setFloat("variable.vy", v.y * 20);
    m.setFloat("variable.vz", v.z * 20);
    // só o jogador que travou vê o marcador
    p.spawnParticle("fendas:marca_trava", onde, m);
  } catch {}
}

export function startLockOn() {
  // aim assist nativo DESLIGADO: registrar categoria/preset fez clientes caírem ao entrar (erro "Block", 0.5.3)
  void registerAssist;
  ouveBotao();
  system.runInterval(() => {
    if (passos.size > 60) passos.clear();
    for (const [id, L] of locks) {
      const p = world.getEntity(id) as Player | undefined;
      if (!p || !p.isValid) {
        locks.delete(id);
        continue;
      }
      const e = L.target;
      // jogador travado: PvP desligado, pausa, morte, espectador, sumiço ou saída soltam; a mira não pula sozinha
      if (e.isValid ? ehJogador(e) && !podeTravar(p, e) : L.jogador) {
        release(p, "§7Mira solta.");
        continue;
      }
      if (!living(e) || e.dimension.id !== p.dimension.id) {
        if (!proximoAlvo(p)) release(p, "§7Alvo perdido.");
        continue;
      }
      const dist = Math.hypot(e.location.x - p.location.x, e.location.y - p.location.y, e.location.z - p.location.z);
      if (dist > LOCK_CFG.breakRange) {
        release(p, "§7Alvo longe demais.");
        continue;
      }
      // linha de visão
      let visible = true;
      try {
        const eye = p.getHeadLocation();
        medePasso(e);
        visible = !tapado(p.dimension, eye, pontoVisivel(p.dimension, eye, e));
      } catch {}
      L.lostTicks = visible ? 0 : L.lostTicks + 1;
      if (L.lostTicks > LOCK_CFG.losGrace) {
        release(p, "§7Alvo fora de vista.");
        continue;
      }
      marker(p, e);
      try {
        trocaPeloOlhar(p, e);
      } catch {}
    }
  }, 1);
  world.afterEvents.playerLeave.subscribe((ev) => {
    for (const m of [locks, taps, olhando, toque, limpos, cancelou, apertou, passados, marcas] as Map<string, unknown>[]) m.delete(ev.playerId);
  });
}
