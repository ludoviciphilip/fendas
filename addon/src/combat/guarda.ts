/**
 * Escudos (0.16.7): erguer, defender, parry, guarda quebrada, contra-ataque, resposta e os dois escudos especiais.
 * Regras aprovadas em docs/COMBATE_016.md; números e a lista dos golpes em guarda_dados.ts, o desenho em guarda_modelo.ts.
 */
import { Entity, EntityDamageCause, EntityHurtBeforeEvent, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { ocupaAsDuas, mainhand, maoEsquerda, maoEsquerdaReal, ehDaMaoEsquerda } from "../build/scaling";
import { getData } from "../core/data";
import { COL, basisFromYaw, danoDoMod, dealDamage, distXZ, enemiesNear, fx, living, log, now, sound, up } from "../core/util";
import { formaDe } from "../races/formas";
import { estaConjurando, sustentando } from "../magia/conjuracao";
import { reflexoTeste } from "../magia/reflexo";
import { actNow, noAr } from "./anim";
import { addPostureExt, aparar, ehChefePostura } from "./combat";
import { TIPOS, Especial } from "./golpes";
import { pesado } from "./postura_regras";
import { exhausted, getRT, maxMp, total } from "./state";
import { CONTRA, ESCUDOS, Escudo, EstadoEscudo, GUARDA, LUA, PORTAO, escudoDeTeste, golpeAtual, guardaGancho, guardas, marcaDoGolpe } from "./guarda_dados";
import { esqueceModelo, modelo, repousa } from "./guarda_modelo";

const DEFENDE = new Set<string>([
  EntityDamageCause.entityAttack,
  EntityDamageCause.projectile,
  EntityDamageCause.entityExplosion,
  EntityDamageCause.blockExplosion,
  EntityDamageCause.magic,
  EntityDamageCause.sonicBoom,
  EntityDamageCause.ramAttack,
  EntityDamageCause.maceSmash,
  EntityDamageCause.lightning,
  EntityDamageCause.fireworks,
]);
/** causas que são sempre explosão ou onda: só se esquiva */
const SO_ESQUIVA = new Set<string>([EntityDamageCause.entityExplosion, EntityDamageCause.blockExplosion, EntityDamageCause.sonicBoom, EntityDamageCause.fireworks]);

const avisados = new Set<string>();
/** só a sonda da sim: a guarda não age, para medir o que o jogo faz sozinho com o escudo dele */
const parados = new Set<string>();

export function estadoDe(p: Player): EstadoEscudo {
  let e = guardas.get(p.id);
  if (!e)
    guardas.set(
      p.id,
      (e = { erguido: false, agachado: false, apertou: -999, ergueuEm: -999, janela: 0, baixouEm: -999, aparou: false, erros: 0, quebradoAte: 0, respostaAte: 0, defendeuEm: -999, forca: 0, forcaAte: 0, portaoLivre: 0, luaLivre: 0, gasto: -1, bloqueios: 0, parries: 0, quebras: 0 })
    );
  return e;
}

/** o escudo que vale agora na mão esquerda (arma de duas mãos desliga) */
export function escudoDe(p: Player): { item: ItemStack; dados: Escudo } | undefined {
  const item = maoEsquerda(p);
  if (!item) return undefined;
  const dados = ESCUDOS[item.typeId === "minecraft:shield" ? (escudoDeTeste.get(p.id) ?? item.typeId) : item.typeId];
  return dados && { item, dados };
}

/** meio de um golpe, técnica, gesto ou movimento */
function emGolpe(p: Player, t: number): boolean {
  const r = getRT(p);
  if (t < r.livreEm || t - r.lastSwingTick < 8 || (r.atual && t < r.atual.fim) || t < r.dodgeUntil || t < r.slideUntil + 12) return true;
  const a = actNow.get(p.id);
  return !!a && t < a.until && !a.name.startsWith("esc_");
}
/** por que não dá para erguer agora ("" = dá) */
/** os dois especiais são prêmio de exploração: nunca somem; no último ponto deixam de defender até o conserto */
function gastoTodo(p: Player): boolean {
  const it = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand);
  if (!it || !ESCUDOS[it.typeId]?.especial) return false;
  const d = it.getComponent("minecraft:durability");
  return !!d && gastoDe(it) >= d.maxDurability - 1;
}
export function impede(p: Player, t = now()): string {
  const r = getRT(p);
  if (!living(p)) return "morto";
  if (t < estadoDe(p).quebradoAte) return "quebrada";
  if (p.isSprinting) return "correndo";
  if (exhausted(p)) return "exausto";
  if (r.voando || p.isFlying || p.isGliding || noAr.has(p.id)) return "voando";
  if (p.getComponent("minecraft:riding")) return "montado";
  if (p.isSwimming) return "nadando";
  if (formaDe(p)) return "transformado";
  if (estaConjurando(p) || sustentando(p)) return "conjurando";
  if (emGolpe(p, t)) return "golpe";
  if (gastoTodo(p)) return "gasto";
  return "";
}

const depois = (p: Player, f: () => void) =>
  system.run(() => {
    try {
      if (p.isValid) f();
    } catch (x) {
      log("escudo falhou", String(x));
    }
  });

/** lê o agachar e ergue ou baixa; pode ser chamada de dentro do evento de dano (o que mexe no mundo vai depois) */
export function atualiza(p: Player): EstadoEscudo {
  const e = estadoDe(p);
  const t = now();
  const agachado = p.isSneaking;
  if (agachado && !e.agachado) e.apertou = t;
  e.agachado = agachado;
  const esc = agachado && !parados.has(p.id) ? escudoDe(p) : undefined;
  const pode = !!esc && !impede(p, t);
  if (pode && !e.erguido) {
    // parry só para quem acabou de apertar: voltar a erguer depois de um golpe ou de uma quebra não dá janela de graça
    const fresco = t - e.apertou <= 1;
    if (fresco) e.erros = t - e.baixouEm < GUARDA.reergue && !e.aparou ? Math.min(GUARDA.janelas.length - 1, e.erros + 1) : 0;
    e.janela = fresco ? Math.round(esc!.dados.parry * GUARDA.janelas[e.erros]) : 0;
    e.erguido = true;
    e.ergueuEm = t;
    e.aparou = false;
    e.gasto = gastoDe(esc!.item);
    depois(p, () => e.erguido && modelo(p, "ergue"));
  } else if (!pode && e.erguido) {
    e.erguido = false;
    e.baixouEm = t;
    if (t >= e.quebradoAte) depois(p, () => !e.erguido && modelo(p, agachado ? "solta" : "baixa"));
  }
  return e;
}

// ------------------------------------------------------------------ defender
function naFrente(p: Player, de: Vector3): boolean {
  const { fwd } = basisFromYaw(p.getRotation().y);
  const dx = de.x - p.location.x, dz = de.z - p.location.z;
  const l = Math.hypot(dx, dz);
  return l < 0.3 || (dx * fwd.x + dz * fwd.z) / l >= GUARDA.frente;
}
function gastoDe(item: ItemStack): number {
  try {
    return item.getComponent("minecraft:durability")?.damage ?? -1;
  } catch {
    return -1;
  }
}
/** um ponto de desgaste por golpe defendido, com Inquebrável */
function desgasta(p: Player) {
  if (p.getGameMode() === GameMode.Creative) return;
  const eq = p.getComponent("minecraft:equippable")!;
  const it = eq.getEquipment(EquipmentSlot.Offhand);
  const dur = it?.getComponent("minecraft:durability");
  // o jogo se recusa a informar o desgaste do escudo dele (erro ao ler damage): esse fica por conta do próprio jogo
  if (!it || !dur || gastoDe(it) < 0) return;
  let inq = 0;
  try {
    inq = it.getComponent("minecraft:enchantable")?.getEnchantment("unbreaking")?.level ?? 0;
  } catch {}
  if (Math.random() >= 1 / (1 + inq)) return;
  const fim = dur.damage + 1 >= dur.maxDurability;
  if (fim && ESCUDOS[it.typeId]?.especial) return;
  const quebrou = fim;
  if (!quebrou) dur.damage += 1;
  if (ESCUDOS[it.typeId]?.especial && dur.damage >= dur.maxDurability - 1) {
    sound(p.dimension, "random.break", p.location, 1, 0.8);
    p.onScreenDisplay.setActionBar("§eSeu escudo precisa de conserto para voltar a defender.");
  }
  eq.setEquipment(EquipmentSlot.Offhand, quebrou ? undefined : it);
  estadoDe(p).gasto = quebrou ? -1 : dur.damage;
  if (quebrou) sound(p.dimension, "random.break", p.location, 1, 1);
}
function seguraNoLugar(p: Player) {
  const para = () => {
    try {
      if (p.isValid) p.clearVelocity();
    } catch {}
  };
  system.run(para);
  system.runTimeout(para, 2);
}
/** o escudo do jogo ainda defende sozinho quem agacha: descanso do item, para o caso de o jogo respeitar (a sonda mede) */
function calaEscudoDoJogo(p: Player, ticks: number) {
  for (const c of ["shield", "minecraft:shield"])
    try {
      p.startItemCooldown(c, ticks);
    } catch {}
}

function quebraGuarda(p: Player, e: EstadoEscudo) {
  e.erguido = false;
  e.baixouEm = now();
  e.quebradoAte = now() + GUARDA.quebrada;
  e.quebras++;
  e.forca = 0;
  e.respostaAte = 0;
  depois(p, () => {
    p.addEffect("slowness", GUARDA.quebrada, { amplifier: 3, showParticles: false });
    calaEscudoDoJogo(p, GUARDA.quebrada);
    modelo(p, "quebra");
    fx(p.dimension, "fendas:shards", up(p.location, 1.2), { color: COL.vento, count: 16, speed: 4, radius: 0.3 });
    sound(p.dimension, "random.break", p.location, 0.9, 0.7);
  });
}

/** o que um golpe defendido ou aparado provoca, além do dano */
function reacao(p: Player, e: EstadoEscudo, dados: Escudo, aparou: boolean, fonte: Entity | undefined, tiro: boolean) {
  const t = now();
  e.defendeuEm = t;
  e.respostaAte = t + GUARDA.resposta;
  if (dados.especial === "portao" && t >= e.portaoLivre) {
    e.forca = Math.min(PORTAO.niveis, (t < e.forcaAte ? e.forca : 0) + 1);
    e.forcaAte = t + PORTAO.some;
  }
  if (aparou) {
    e.aparou = true;
    e.erros = 0;
    e.parries++;
    if (fonte?.typeId === "minecraft:player") {
      const r = getRT(fonte as Player);
      r.st = Math.max(1, r.st - GUARDA.aparadoPerde); // sem zerar: jogador aparado não fica caído
      r.lastSpend = t;
    } else if (fonte && !tiro) {
      if (!ehChefePostura(fonte)) e.contra = { alvo: fonte.id, ate: t + CONTRA.dura };
      depois(p, () => living(fonte) && aparar(fonte));
    }
    if (dados.especial === "lua" && t >= e.luaLivre) {
      e.luaLivre = t + LUA.recarga;
      depois(p, () => curaLua(p, fonte));
    }
  } else e.bloqueios++;
  seguraNoLugar(p);
  depois(p, () => {
    e.erguido && modelo(p, aparou ? "parry" : "segura");
    desgasta(p);
    const { fwd } = basisFromYaw(p.getRotation().y);
    const c = { x: p.location.x + fwd.x * 0.6, y: p.location.y + 1.1, z: p.location.z + fwd.z * 0.6 };
    fx(p.dimension, "fendas:burst", c, { color: aparou ? COL.sagrado : COL.branco, count: aparou ? 16 : 6, speed: aparou ? 5 : 3, size: 0.08 });
    sound(p.dimension, "item.shield.block", p.location, 0.9, aparou ? 1.5 : 1);
    if (aparou) sound(p.dimension, "random.anvil_land", p.location, 0.5, 1.8);
  });
}

function curaLua(p: Player, fonte: Entity | undefined) {
  for (const a of p.dimension.getPlayers({ location: p.location, maxDistance: LUA.raio })) {
    if (a.id === fonte?.id || !living(a)) continue;
    const h = a.getComponent("minecraft:health");
    if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * LUA.vida));
    const r = getRT(a);
    r.mp = Math.min(maxMp(getData(a)), r.mp + LUA.mana);
    fx(a.dimension, "fendas:ring", up(a.location, 0.2), { color: COL.gelo, radius: 1, count: 16 });
  }
  sound(p.dimension, "block.amethyst_block.chime", p.location, 1, 1.4);
}

/** gasta a stamina do bloqueio; sem ela, a guarda quebra */
function cobra(p: Player, e: EstadoEscudo, custo: number) {
  const r = getRT(p);
  r.lastSpend = r.lastCombat = now();
  if (custo >= r.st) {
    r.st = 0;
    quebraGuarda(p, e);
  } else r.st -= custo;
}

function defende(ev: EntityHurtBeforeEvent) {
  const alvo = ev.hurtEntity;
  const causa = ev.damageSource.cause;
  if (alvo.typeId !== "minecraft:player" || ev.damage <= 0 || !DEFENDE.has(causa) || danoDoMod.miudo) return;
  const p = alvo as Player;
  const e = atualiza(p);
  if (!e.erguido) return;
  const reflexo = reflexoTeste.abertas.get(p.id);
  if (reflexo && now() <= reflexo.ate) return; // o parry do mago já cuida deste (magia/reflexo.ts)
  const fonte = ev.damageSource.damagingEntity;
  const bala = ev.damageSource.damagingProjectile;
  if (fonte?.id === p.id) return;
  let de: Vector3 | undefined;
  try {
    de = fonte?.isValid ? fonte.location : bala?.isValid ? bala.location : undefined;
  } catch {}
  // sem de onde vir (queda, fogo, veneno, gota de magia sem autor) não há o que virar para o golpe
  if (!de || !naFrente(p, de)) return;
  const esc = escudoDe(p)!;
  const m = marcaDoGolpe(golpeAtual.nome);
  if (m.nada) return;
  const soEsquiva = m.esquiva || SO_ESQUIVA.has(causa);
  const tiro = m.projetil || !!bala || causa === EntityDamageCause.projectile || (danoDoMod.agora && !!danoDoMod.tiro);
  const magia = m.magia || causa === EntityDamageCause.magic || causa === EntityDamageCause.lightning;
  const r = getRT(p);
  if (!soEsquiva && esc.dados.parry && now() - e.ergueuEm < e.janela) {
    ev.cancel = true;
    r.st = Math.max(0, r.st - GUARDA.custoParry);
    r.lastSpend = r.lastCombat = now();
    reacao(p, e, esc.dados, true, fonte, tiro);
    return;
  }
  // projétil comum para no escudo; magia e o que só se esquiva passam em parte
  const frac = (magia ? esc.dados.mag : tiro ? 1 : esc.dados.fis) * (soEsquiva ? GUARDA.esquivaFrac : 1);
  const custo = Math.max(GUARDA.custoMin, ev.damage * esc.dados.custo * (soEsquiva ? GUARDA.esquivaCusto : 1));
  reacao(p, e, esc.dados, false, fonte, tiro);
  cobra(p, e, custo);
  const sobra = ev.damage * (1 - frac);
  if (sobra < 0.25) ev.cancel = true;
  else ev.damage = sobra;
}

/**
 * Caso o escudo do próprio jogo anule o golpe antes do nosso evento: o desgaste dele sobe sem o mod ter visto nada. Vale como
 * golpe defendido (stamina, resposta e parry). Golpe fraco demais para gastar o escudo passa despercebido.
 */
function peloJogo(p: Player, e: EstadoEscudo) {
  const esc = e.erguido ? escudoDe(p) : undefined;
  if (!esc || esc.item.typeId !== "minecraft:shield") return;
  const agora = gastoDe(esc.item);
  const antes = e.gasto;
  e.gasto = agora;
  if (antes < 0 || agora <= antes || now() - e.defendeuEm <= 2) return;
  const perto = enemiesNear(p.dimension, p.location, 5, p)
    .filter((q) => naFrente(p, q.location))
    .sort((a, b) => distXZ(a.location, p.location) - distXZ(b.location, p.location))[0];
  const dano = Math.max(1, agora - antes - 1);
  const aparou = now() - e.ergueuEm < e.janela;
  const r = getRT(p);
  e.defendeuEm = now();
  e.respostaAte = now() + GUARDA.resposta;
  if (aparou) {
    e.aparou = true;
    e.erros = 0;
    e.parries++;
    r.st = Math.max(0, r.st - GUARDA.custoParry);
    r.lastSpend = now();
    if (perto && perto.typeId !== "minecraft:player") {
      if (!ehChefePostura(perto)) e.contra = { alvo: perto.id, ate: now() + CONTRA.dura };
      aparar(perto);
    }
  } else {
    e.bloqueios++;
    cobra(p, e, Math.max(GUARDA.custoMin, dano * esc.dados.custo));
  }
  if (e.erguido) modelo(p, aparou ? "parry" : "segura");
}

// ------------------------------------------------------------------ atacar
function contra(p: Player, alvo: Entity): boolean {
  const c = guardas.get(p.id)?.contra;
  if (!c || c.alvo !== alvo.id || now() > c.ate) return false;
  guardas.get(p.id)!.contra = undefined;
  depois(p, () => {
    if (alvo.isValid) fx(alvo.dimension, "fendas:burst", up(alvo.location, 1.2), { color: COL.sagrado, count: 18, speed: 5, size: 0.1 });
    sound(p.dimension, "random.anvil_land", p.location, 0.5, 1.4);
  });
  return true;
}

/** pesado mais rápido: o corte de contra-ataque da família, com a força e a postura do pesado */
function resposta(p: Player, familia: string, custo: number, mult: number): Especial | undefined {
  const e = guardas.get(p.id);
  const base = TIPOS[familia]?.especiais.esquiva;
  if (!e || !base || now() > e.respostaAte) return undefined;
  e.respostaAte = 0;
  return { ...base, mult, custo, postura: pesado(total(getData(p), "for")), resposta: true };
}

/** a resposta acertou: o Portão solta a força juntada. Devolve o multiplicador a mais */
function soltou(p: Player, alvo: Entity): number {
  const e = guardas.get(p.id);
  const t = now();
  if (!e || escudoDe(p)?.dados.especial !== "portao" || !e.forca || t >= e.forcaAte || t < e.portaoLivre) return 1;
  const n = e.forca;
  e.forca = 0;
  e.portaoLivre = t + PORTAO.recarga;
  addPostureExt(alvo, PORTAO.postura * n);
  depois(p, () => {
    if (!alvo.isValid) return;
    const c = alvo.location;
    fx(p.dimension, "fendas:ring", up(c, 0.3), { color: COL.fogo, radius: PORTAO.raio, count: 30 });
    sound(p.dimension, "mob.irongolem.hit", c, 1, 0.6);
    for (const q of enemiesNear(p.dimension, c, PORTAO.raio, p)) if (q.id !== alvo.id) dealDamage(q, PORTAO.onda * n, p, "magic");
  });
  return 1 + PORTAO.mult * n;
}

// ------------------------------------------------------------------ laço
function passo() {
  for (const p of world.getAllPlayers()) {
    try {
      const e = atualiza(p);
      peloJogo(p, e);
      const t = now();
      const esc = e.erguido ? escudoDe(p) : undefined;
      if (esc?.dados.peso && t % 2 === 0) p.addEffect("slowness", 6, { amplifier: esc.dados.peso - 1, showParticles: false });
      const off = maoEsquerdaReal(p);
      if (off && !parados.has(p.id) && ehDaMaoEsquerda(off.typeId) && ocupaAsDuas(mainhand(p))) {
        if (off.typeId === "minecraft:shield" && t % 20 === 0) calaEscudoDoJogo(p, 25);
        if (!avisados.has(p.id)) {
          avisados.add(p.id);
          p.onScreenDisplay.setActionBar("§7Arma de duas mãos: o que está na mão esquerda fica parado até trocar de arma.");
        }
      }
    } catch (x) {
      log("escudo: passo falhou", String(x));
    }
  }
}

function esquece(id: string) {
  guardas.delete(id);
  escudoDeTeste.delete(id);
  esqueceModelo(id);
}

export function startGuarda() {
  guardaGancho.defende = defende;
  guardaGancho.contra = contra;
  guardaGancho.resposta = resposta;
  guardaGancho.soltou = soltou;
  system.runInterval(passo, 1);
  world.afterEvents.playerLeave.subscribe((ev) => {
    esquece(ev.playerId);
    avisados.delete(ev.playerId);
  });
  world.afterEvents.entityDie.subscribe((ev) => {
    if (ev.deadEntity.typeId === "minecraft:player") esquece(ev.deadEntity.id);
  });
  world.afterEvents.playerSpawn.subscribe((ev) => repousa(ev.player));
  for (const p of world.getAllPlayers()) repousa(p);
}
export const guardaTeste = { atualiza, defende, avisados, parados, esquece };
