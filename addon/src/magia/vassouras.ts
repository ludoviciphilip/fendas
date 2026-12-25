/**
 * Vassouras voadoras. O voo é do próprio jogo (quem monta controla); aqui ficam as regras: decolar, gasto de mana,
 * golpe forte, arena de chefe, altura, curva e limpeza. Os números estão em vassouras_dados.ts.
 * Teste: scriptevent fendas:simvassouras
 */
import { Dimension, Entity, EntityDamageCause, EquipmentSlot, InputPermissionCategory, Player, Vector3, system, world } from "@minecraft/server";
import { arTeste, voando } from "../boss/antiaereo";
import { contem, nevoaTeste } from "../boss/nevoa";
import { hurtHooks } from "../combat/combat";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getRT, maxMp, naVassoura } from "../combat/state";
import { getData } from "../core/data";
import { DIM_ARQ, DIM_EXP, danoDoMod, distXZ, living, log, msg, now } from "../core/util";
import { formaDe } from "../races/formas";
import { TRONO, canEnterThrone } from "../realm/arquipelago";
import { structureSites } from "../world/placement";
import { estaConjurando, sustentando } from "./conjuracao";
import { VASSOURAS, VOO, Vassoura, TipoVassoura, vassouraDoItem } from "./vassouras_dados";

const TAG = "fendas_na_vassoura";
/** no jogador: está (ou estava) no ar. Sobrevive a sair do jogo e a reinício */
const NO_AR = "fendas:voando";
const DONO = "fendas:dono";

interface Voo {
  p: Player;
  e: Entity;
  v: Vassoura;
  estado: "voa" | "pousa" | "derruba";
  desde: number;
  /** ticks contados pelo próprio laço: pela diferença de relógio, quem decolava num tick ímpar nunca caía nas conferências */
  idade: number;
  /** motivo de estar sem subida: mana (até o chão), altura ou golpe antiaéreo */
  sem?: "mana" | "alto" | "peso";
  avisou: boolean;
  outono: boolean;
  poupado: number;
  derrubaEm: number;
  ultimo: Vector3;
  /** último lugar fora do alcance de um chefe */
  fora: Vector3;
  yaw: number;
  curva: number;
  /** pousando: desde quando não desce */
  presa: number;
}
const voos = new Map<string, Voo>();
/** quem não toma dano de queda até tocar o chão (nunca para sempre: `ate` é o teto) */
const semQueda = new Map<string, { ate: number; suave: boolean; chao: number }>();
const volta = new Map<string, number>();

// ---------------- pequenos ----------------
/** evento ou propriedade que falte na entidade não quebra nada */
function evento(e: Entity, nome: string) {
  try {
    e.triggerEvent(nome);
  } catch {}
}
function prop(e: Entity, nome: string, v: number) {
  try {
    e.setProperty(nome, v);
  } catch {}
}
function aviso(p: Player, t: string) {
  try {
    p.onScreenDisplay.setActionBar(t);
  } catch {}
}
export const voandoDeVassoura = (p: Player) => voos.has(p.id);
const montaria = (e: Entity) => e.getComponent("minecraft:rideable");
const sentado = (V: Voo) => !!montaria(V.e)?.getRiders().some((r) => r.id === V.p.id);
const noChao = (e: Entity) => e.isOnGround || !!e.dimension.getBlockFromRay(e.location, { x: 0, y: -1, z: 0 }, { maxDistance: 1.2 });

export function protege(p: Player, ticks: number, suave: boolean) {
  semQueda.set(p.id, { ate: now() + ticks, suave, chao: 0 });
  p.setDynamicProperty(NO_AR, true);
}

// ---------------- onde não se voa ----------------
/** há um chefe vivo ou uma arena com chefe vivo ali perto? */
function chefePerto(dim: Dimension, q: Vector3, nevoa: number, raio: number): boolean {
  if (dim.id === "minecraft:overworld")
    for (const A of nevoaTeste.arenas.values()) if (A.v.chefe.isValid && contem(A.forma, q, nevoa)) return true;
  return ["fendas_boss", "boss"].some((f) => dim.getEntities({ families: [f], location: q, maxDistance: raio }).length > 0);
}
const tronoFechado = (p: Player, q: Vector3) => p.dimension.id === DIM_ARQ && distXZ(q, TRONO.c) < TRONO.r + 16 && !canEnterThrone(p);
function emDungeon(p: Player): boolean {
  if (p.dimension.id !== "minecraft:overworld") return false;
  return structureSites({ includeForce: true }).some((s) => s.type.startsWith("dungeon") && !!s.center && distXZ(p.location, s.center) < 48 && p.location.y < s.center.y - 3);
}
/** por que não dá para decolar agora; undefined = pode */
export function motivoNaoDecola(p: Player): string | undefined {
  const r = getRT(p);
  if (!living(p)) return "§7Agora não.";
  if (now() < (volta.get(p.id) ?? 0)) return `§7A vassoura ainda está atordoada: §f${Math.ceil((volta.get(p.id)! - now()) / 20)} s§7.`;
  if (p.dimension.id === DIM_EXP || emDungeon(p)) return "§7Aqui dentro não dá para voar.";
  if (p.getComponent("minecraft:riding")) return "§7Desça da montaria antes.";
  if (p.isInWater) return "§7A vassoura não sai da água.";
  if (formaDe(p)) return "§7Volte à sua forma antes.";
  if (p.isGliding || voando(p) || p.getEffect("levitation") || (!p.isOnGround && p.getVelocity().y < -0.5)) return "§7Ponha os pés no chão antes.";
  if (!p.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Movement) || (p.getEffect("slowness")?.amplifier ?? 0) >= 3) return "§7Você está preso.";
  if (estaConjurando(p) || sustentando(p)) return "§7Termine a magia antes.";
  if (now() - r.lastCombat < VOO.semCombate) return "§7Você acabou de lutar. Espere um instante.";
  if (chefePerto(p.dimension, p.location, VOO.nevoaDecola, VOO.chefeDecola)) return "§cA presença do chefe prende a vassoura ao chão.";
  if (tronoFechado(p, p.location)) return "§7A corrente de vento te rejeita. §bTraga 3 Selos do Vento§7.";
  const teto = p.dimension.getBlockFromRay({ x: p.location.x, y: p.location.y + 1.8, z: p.location.z }, { x: 0, y: 1, z: 0 }, { maxDistance: 2 });
  if (teto) return "§7Não há espaço para levantar voo aqui.";
  if (r.mp < maxMp(getData(p)) * VOO.minimo) return "§bMana insuficiente para voar.";
  return undefined;
}

// ---------------- decolar e guardar ----------------
export function decola(p: Player, v: Vassoura): boolean {
  const nao = motivoNaoDecola(p);
  if (nao) return aviso(p, nao), false;
  let e: Entity | undefined;
  try {
    e = p.dimension.spawnEntity(v.entidade as never, { x: p.location.x, y: p.location.y + 0.1, z: p.location.z }, { initialRotation: p.getRotation().y });
    e.setDynamicProperty(DONO, p.id);
    if (!montaria(e)?.addRider(p)) throw new Error("não deu para montar");
  } catch (x) {
    log("vassoura não surgiu", v.entidade, String(x));
    if (e?.isValid) e.remove();
    msg(p, "§7A vassoura não respondeu.");
    return false;
  }
  const t = now();
  voos.set(p.id, { p, e, v, estado: "voa", desde: t, idade: 0, avisou: false, outono: v.tipo === "viva", poupado: -99, derrubaEm: 0, ultimo: { ...p.location }, fora: { ...p.location }, yaw: p.getRotation().y, curva: 0, presa: 0 });
  semQueda.delete(p.id);
  getRT(p).voando = true;
  p.addTag(TAG);
  p.setDynamicProperty(NO_AR, true);
  if (lockTarget(p)) toggleLock(p);
  solta_subida(voos.get(p.id)!);
  prop(e, "fendas:estado", 1);
  aviso(p, `§f${v.nome}§7: use de novo ou desça para guardar.`);
  return true;
}
function solta_subida(V: Voo) {
  V.sem = undefined;
  V.estado = "voa";
  V.presa = 0;
  evento(V.e, "fendas:decola");
  evento(V.e, V.v.tipo === "vento" ? "fendas:rapida" : "fendas:normal");
}
/** sem subida: a vassoura só desce. `mana` é definitivo; os outros voltam quando o motivo passa */
function baixa(V: Voo, motivo: "mana" | "alto" | "peso", texto: string) {
  if (V.sem === "mana") return;
  V.sem = motivo;
  V.estado = "pousa";
  V.presa = 0;
  evento(V.e, "fendas:pousa");
  aviso(V.p, texto);
}

/**
 * Tira o jogador e recolhe a vassoura (o item fica na mochila).
 * `queda`: ticks de proteção (0 = nenhuma); `suave`: desce devagar até o chão.
 */
export function guarda(id: string, queda = 600, suave = true) {
  const V = voos.get(id);
  if (!V) return;
  voos.delete(id);
  const p = V.p;
  try {
    if (p.isValid) {
      p.removeTag(TAG);
      getRT(p).voando = false;
      if (queda && living(p)) {
        protege(p, queda, suave);
        if (suave) p.addEffect("slow_falling", 40, { amplifier: 0, showParticles: false });
      } else p.setDynamicProperty(NO_AR, undefined);
    }
  } catch (x) {
    log("vassoura: não soltei o jogador", String(x));
  }
  try {
    if (V.e.isValid) {
      montaria(V.e)?.ejectRiders();
      V.e.remove();
    }
  } catch (x) {
    log("vassoura: não recolhi", String(x));
  }
}
export function usaVassoura(p: Player, item: string) {
  const v = vassouraDoItem(item);
  if (!v) return;
  const V = voos.get(p.id);
  if (!V) return void decola(p, v);
  if (V.estado !== "derruba" && now() - V.desde >= 5) guarda(p.id);
}

// ---------------- golpe forte ----------------
function golpe(V: Voo, dano: number) {
  const h = V.p.getComponent("minecraft:health");
  if (!h || V.estado === "derruba" || dano < h.effectiveMax * VOO.golpeForte || now() - V.poupado < 10) return;
  if (V.outono) {
    V.outono = false;
    V.poupado = now();
    return msg(V.p, "§6As folhas de outono seguram o golpe. §7A próxima pancada forte derruba.");
  }
  V.estado = "derruba";
  V.derrubaEm = now() + VOO.desmonta;
  volta.set(V.p.id, now() + VOO.volta);
  protege(V.p, VOO.desmonta + VOO.quedaDerrubado, false);
  prop(V.e, "fendas:estado", 2);
  aviso(V.p, "§cDerrubado!");
}
const CONTA = new Set<string>([EntityDamageCause.entityAttack, EntityDamageCause.projectile, EntityDamageCause.entityExplosion, EntityDamageCause.blockExplosion, EntityDamageCause.lightning]);
const NAO_CONTA = new Set<string>([EntityDamageCause.fall, EntityDamageCause.starve, EntityDamageCause.wither, EntityDamageCause.selfDestruct, EntityDamageCause.void, EntityDamageCause.override]);
/** pancada de alguém ou de alguma coisa: queda, fome, veneno e fogo que sobra não têm autor */
function ehGolpe(vitima: Entity, causa: string, autor?: Entity, projetil?: Entity) {
  if (NAO_CONTA.has(causa) || autor?.id === vitima.id) return false;
  return !!autor || !!projetil || CONTA.has(causa);
}

// ---------------- gasto ----------------
/** mana por segundo, dado o que a vassoura está fazendo */
export function gasto(tipo: TipoVassoura, o: { chao: boolean; parada: boolean; subindo: boolean; noite: boolean }): number {
  if (o.chao) return 0;
  let g = VOO.consumo;
  if (tipo === "bruxa") g *= VOO.remendada;
  if (o.parada) g *= VOO.parada;
  if (o.subindo && tipo !== "bruxa") g *= VOO.subida;
  if (tipo === "lua" && o.noite) g *= VOO.noite;
  if (tipo === "vento") g *= VOO.gaviao;
  return g;
}

// ---------------- laço ----------------
const PASSO = 2;
function temItem(p: Player, item: string) {
  const eq = p.getComponent("minecraft:equippable");
  if (eq?.getEquipment(EquipmentSlot.Offhand)?.typeId === item) return true;
  const inv = p.getComponent("minecraft:inventory")?.container;
  for (let i = 0; inv && i < inv.size; i++) if (inv.getItem(i)?.typeId === item) return true;
  // no cursor, arrumando a mochila: não é largar
  return p.getComponent("minecraft:cursor_inventory")?.item?.typeId === item;
}
/** altura sobre o terreno no mundo comum; no Arquipélago só o limite do mundo, como o voo mágico */
function passaDaAltura(V: Voo, margem: number): boolean {
  const d = V.e.dimension, q = V.e.location;
  if (q.y > d.heightRange.max - 3 - margem) return true;
  if (d.id !== "minecraft:overworld") return false;
  const chao = d.getTopmostBlock({ x: Math.floor(q.x), z: Math.floor(q.z) });
  return !!chao && q.y - (chao.location.y + 1) > VOO.altura - margem;
}

function passo(V: Voo, t: number) {
  const p = V.p;
  if (!p.isValid || !living(p) || !V.e.isValid) return guarda(p.id, p.isValid && living(p) ? 600 : 0);
  if (V.estado === "derruba") {
    if (t >= V.derrubaEm) guarda(p.id, VOO.quedaDerrubado, false);
    return;
  }
  if (t - V.desde >= 10 && !sentado(V)) return guarda(p.id); // desceu
  const idade = (V.idade += PASSO);
  const q = V.e.location;

  // chefe: desmonta do lado de fora
  if (idade % 4 === 0) {
    if (chefePerto(V.e.dimension, q, VOO.nevoaVoa, VOO.chefeVoa) || tronoFechado(p, q)) {
      const fora = V.fora;
      guarda(p.id);
      p.teleport(fora, { keepVelocity: false });
      return msg(p, "§cA vassoura não entra aí. §7Você desceu do lado de fora.");
    }
    V.fora = { ...q };
    // curva: mudança de rumo de quem monta
    const yaw = p.getRotation().y;
    const d = ((((yaw - V.yaw) % 360) + 540) % 360) - 180;
    V.yaw = yaw;
    const alvo = Math.max(-30, Math.min(30, d * 2));
    const nova = Math.abs(V.curva * 0.6 + alvo * 0.4) < 0.5 ? 0 : V.curva * 0.6 + alvo * 0.4;
    if (Math.round(nova) !== Math.round(V.curva)) prop(V.e, "fendas:curva", Math.round(nova));
    V.curva = nova;
  }

  if (idade % 10 === 0) {
    if (!temItem(p, V.v.item)) return guarda(p.id);
    const chao = noChao(V.e);
    const dy = q.y - V.ultimo.y;
    const andou = Math.hypot(q.x - V.ultimo.x, dy, q.z - V.ultimo.z);
    V.ultimo = { ...q };

    if (V.sem === "mana") {
      if (chao) return guarda(p.id);
      // se a vassoura não desce sozinha, o jogador desce sem ela
      V.presa = dy < -0.1 ? 0 : V.presa + 10;
      if (V.presa >= 40) return guarda(p.id);
    } else {
      const pesado = t < (arTeste.pesados.get(p.id)?.ate ?? 0);
      if (pesado) baixa(V, "peso", "§cAsas pesadas: a vassoura só desce.");
      else if (passaDaAltura(V, 0)) baixa(V, "alto", "§7A vassoura não sobe mais que isso.");
      else if ((V.sem === "alto" && !passaDaAltura(V, VOO.folgaAltura)) || V.sem === "peso" || (V.sem === "alto" && chao)) solta_subida(V);
    }

    // mana (meio segundo de gasto)
    const r = getRT(p);
    const hora = world.getTimeOfDay();
    r.mp = Math.max(0, r.mp - gasto(V.v.tipo, { chao, parada: andou < 0.3, subindo: dy > 0.3, noite: hora >= 13000 && hora < 23000 }) / 2);
    const max = maxMp(getData(p));
    if (!V.avisou && r.mp <= max * VOO.aviso) {
      V.avisou = true;
      msg(p, "§bA mana está acabando. §7Procure onde pousar.");
    }
    if (r.mp <= 0 && !chao) baixa(V, "mana", "§bSem mana: a vassoura está descendo.");
  }
}

/** logo ao desmontar `isOnGround` ainda diz true no ar: só vale sem velocidade vertical */
const pousado = (p: Player) => p.isInWater || (p.isOnGround && Math.abs(p.getVelocity().y) < 0.08);
function caindo(t: number) {
  for (const [id, q] of semQueda) {
    const p = world.getEntity(id) as Player | undefined;
    if (!p?.isValid) continue; // saiu: a marca no jogador cuida da volta
    q.chao = living(p) && !pousado(p) ? 0 : q.chao + 1;
    if (t >= q.ate || q.chao >= 4) {
      semQueda.delete(id);
      if (!voos.has(id)) p.setDynamicProperty(NO_AR, undefined);
    } else if (q.suave && !pousado(p)) {
      const e = p.getEffect("slow_falling");
      if (!e || e.duration < 10) p.addEffect("slow_falling", 30, { amplifier: 0, showParticles: false });
    }
  }
}

/** vassoura sem voo registrado (reinício, chunk recarregado) some; quem estiver nela desce protegido */
export function varre() {
  const vivas = new Set([...voos.values()].map((V) => V.e.id));
  for (const nome of ["overworld", "nether", "the_end", DIM_ARQ, DIM_EXP]) {
    try {
      for (const e of world.getDimension(nome).getEntities({ families: ["fendas_vassoura"] })) {
        if (vivas.has(e.id)) continue;
        for (const r of montaria(e)?.getRiders() ?? []) if (r.typeId === "minecraft:player") protege(r as Player, 600, true);
        montaria(e)?.ejectRiders();
        e.remove();
      }
    } catch (x) {
      log("vassoura: varredura falhou", nome, String(x));
    }
  }
}
/** entrou no jogo com a marca de quem estava no ar: não morre por uma vassoura que sumiu */
export function voltouAoJogo(p: Player) {
  p.removeTag(TAG);
  getRT(p).voando = false;
  if (p.getDynamicProperty(NO_AR)) protege(p, 600, true);
}

export function startVassouras() {
  system.runInterval(() => {
    const t = now();
    for (const V of voos.values()) {
      try {
        passo(V, t);
      } catch (x) {
        log("vassoura: voo falhou", String(x));
        guarda(V.p.id);
      }
    }
    try {
      caindo(t);
    } catch (x) {
      log("vassoura: queda falhou", String(x));
    }
    if (t % 100 < PASSO) varre();
  }, PASSO);
  varre();

  hurtHooks.push((ev) => {
    const causa = ev.damageSource.cause, alvo = ev.hurtEntity, autor = ev.damageSource.damagingEntity;
    if ((causa === EntityDamageCause.fall || causa === EntityDamageCause.flyIntoWall) && (semQueda.has(alvo.id) || voos.has(alvo.id))) return void (ev.cancel = true);
    // a vassoura não se quebra; pancada nela conta como no dono (senão serviria de escudo)
    if (alvo.typeId.startsWith("fendas:vassoura_")) {
      if (causa === EntityDamageCause.override || causa === EntityDamageCause.selfDestruct) return;
      ev.cancel = true;
      const V = [...voos.values()].find((x) => x.e.id === alvo.id);
      const dano = ev.damage;
      if (V && autor?.id !== V.p.id && ehGolpe(V.p, causa, autor, ev.damageSource.damagingProjectile)) system.run(() => voos.get(V.p.id) === V && golpe(V, dano));
      return;
    }
    // montado não ataca: nem o golpe nem a flecha do próprio jogo (o que já foi conjurado antes continua)
    if (autor?.typeId === "minecraft:player" && autor.id !== alvo.id && !danoDoMod.agora && voos.has(autor.id)) {
      const pr = ev.damageSource.damagingProjectile;
      if (causa === EntityDamageCause.entityAttack || pr?.typeId.startsWith("minecraft:")) {
        ev.cancel = true;
        system.run(() => autor.isValid && naVassoura(autor as Player));
      }
    }
  });
  world.afterEvents.entityHurt.subscribe((ev) => {
    const V = voos.get(ev.hurtEntity.id);
    if (V && ehGolpe(V.p, ev.damageSource.cause, ev.damageSource.damagingEntity, ev.damageSource.damagingProjectile)) golpe(V, ev.damage);
  });
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    if (!ev.target.typeId.startsWith("fendas:vassoura_") || ev.target.getDynamicProperty(DONO) === ev.player.id) return;
    ev.cancel = true;
    const p = ev.player;
    system.run(() => p.isValid && aviso(p, "§7Essa vassoura não é sua."));
  });
  world.afterEvents.itemUse.subscribe((ev) => {
    if (ev.itemStack?.typeId.startsWith("fendas:item_vassoura_")) usaVassoura(ev.source, ev.itemStack.typeId);
  });
  world.afterEvents.playerLeave.subscribe((ev) => {
    guarda(ev.playerId, 0); // a marca de "no ar" fica no jogador
    semQueda.delete(ev.playerId);
  });
  world.afterEvents.playerSpawn.subscribe((ev) => {
    if (ev.initialSpawn) voltouAoJogo(ev.player);
    else {
      guarda(ev.player.id, 0);
      semQueda.delete(ev.player.id);
      ev.player.setDynamicProperty(NO_AR, undefined);
      ev.player.removeTag(TAG);
      getRT(ev.player).voando = false;
    }
  });
  world.afterEvents.entityDie.subscribe((ev) => {
    const id = ev.deadEntity.id;
    if (!voos.has(id) && !semQueda.has(id)) return;
    guarda(id, 0);
    semQueda.delete(id);
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => guarda(ev.player.id));
}

export const vassouraTeste = { voos, semQueda, volta, passo, todas: VASSOURAS };
