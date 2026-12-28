/**
 * Rainha da Lua em dois modos (conjunto rainha_lua, quatro peças vestidas): Lua Radiante e Lua de Sangue.
 * Um modo por vez; o escolhido fica em PlayerData. O desenho é da equipe de arte: aqui só se põe o valor de `fendas:lua`
 * e se pedem os efeitos pelo nome (com reserva enquanto a arte não os traz).
 */
import { Entity, EntityDamageCause, EntityHurtBeforeEvent, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, enemiesAlong, handSet, magiasDeArma, magiasDeConjunto, type Ability } from "../classes/abilities";
import { CATALYSTS, catalystFor, curvaArma, mainhand, weaponKind } from "../build/scaling";
import { playAct } from "../combat/anim";
import { cliqueHooks, hurtHooks } from "../combat/combat";
import { aimDir } from "../combat/lockon";
import { efeitoHostil, podeFerirNoGolpe } from "../combat/pvp";
import { forcaDeEfeito } from "../combat/pressagio";
import { getRT, manaDoGolem, maxMp, spendSt, total } from "../combat/state";
import { getData, markDirty } from "../core/data";
import { VFX_DURA } from "../core/vfx_dados";
import type { Vfx } from "../core/vfx";
import { RGBA, add, alive, basisFromYaw, danoDoMod, dealDamage, distXZ, enemiesNear, fx, isOverworld, living, log, morador, msg, mul, norm, now, sound, up, vidaNoGolpe } from "../core/util";
import { PECAS, itemDe } from "../realm/armaduras";
import { areaDaMagia, aoSoltar, escalaArea, opcoesExtras } from "./ajustes";
import { artefatoDe } from "./artefatos_dados";
import { estaConjurando } from "./conjuracao";
import { liga, solto, tira } from "./efeitos";
import { forte } from "./estados";
import { alcanca } from "./formas";
import { forcaDe } from "./forcas";
import { outraLua, tiposDe } from "./lua_viuva";
import { TIPO_GOLEM, chaoEm, estado, golpeNoCompanheiro, golpesDePerto, inimigoDeCompanheiro, iscas, nasce, passo, provoca, some, startSeguidores, tomba } from "./seguidores";
import { lua, reforcoDaRainha } from "./favores";

export type Modo = "radiante" | "sangue";
export const NOME_MODO: Record<Modo, string> = { radiante: "Lua Radiante", sangue: "Lua de Sangue" };

/** números dos dois modos (ticks, blocos, frações) */
export const RAINHA = {
  conjunto: "rainha_lua",
  troca: 300,
  radiante: { gelo: 0.2, area: 1.2, sofre: 0.1, perto: 5 },
  sangue: { arma: 0.15, int: 0.1, mana: 3, manaCada: 10, longe: 0.25, distancia: 4.5 },
  estrela: { max: 5, dura: 240, intervalo: 20, cristal: 3 },
  feixe: { alcance: 8, largura: 0.7, dano: 0.45, cada: 20, lento: 30 },
  queda: { aviso: 20, janela: 200, descanso: 300, lanca: 8, raio: 2.5, espinho: 3, raioEspinho: 5, atraso: 12 },
  arco: { dano: 0.5, alcance: 3.5, cada: 20, stamina: 8, lento: 30 },
  golem: { /** mana por segundo; com ele de pé a mana não volta sozinha */ mana: 2, caido: 1800, rechama: 300, dano: 3, porInt: 0.12, cadencia: 30, vel: 0.3, alcance: 12, atrai: 6, lado: 2.6, flanco: 1.3 },
};
export { TIPO_GOLEM };
export const TAG_GOLEM = "fendas_golem_lua";
/** valores de `fendas:lua` (0 a 3 são da Lua da Viúva) */
export const LUA_VALOR = { radiante: 4, cristal: 5, sangue: 6 };

// ---------------- efeitos da arte, com reserva ----------------
const daArte = (nome: string): Vfx | undefined => (nome in (VFX_DURA as Record<string, number>) ? (nome as Vfx) : undefined);
const EFEITOS = {
  estrela: daArte("mg_estrela_lua"),
  feixe: daArte("mg_feixe_lua"),
  queda: daArte("mg_queda_lua") ?? ("mg_estilhaca" as Vfx),
  espinho: daArte("mg_espinho_lua") ?? ("mg_cristais" as Vfx),
  arco: daArte("mg_arco_lua") ?? ("corte_gelo" as Vfx),
};
const LUAR: RGBA = [0.75, 0.88, 1, 1];
const SANGUE: RGBA = [0.85, 0.12, 0.16, 1];

// ---------------- modo ----------------
const SLOTS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet];
export function vestida(p: Player): boolean {
  const eq = p.getComponent("minecraft:equippable");
  return !!eq && PECAS.every((q, i) => eq.getEquipment(SLOTS[i])?.typeId === itemDe(RAINHA.conjunto, q));
}
/** modo ativo agora (undefined = sem as quatro peças) */
export function modoDe(p: Player): Modo | undefined {
  return vestida(p) ? (getData(p).rainha ?? "radiante") : undefined;
}

const barra = (p: Player, t: string) => {
  try {
    p.onScreenDisplay.setActionBar(t);
  } catch {}
};

/** tick em que cada um pode virar a lua de novo */
const viradas = new Map<string, number>();
export function viraLua(p: Player): boolean {
  if (!vestida(p)) return false;
  const falta = (viradas.get(p.id) ?? 0) - now();
  if (falta > 0) {
    barra(p, `§7A lua ainda não virou: §f${Math.ceil(falta / 20)} s`);
    return false;
  }
  const d = getData(p);
  d.rainha = modoDe(p) === "radiante" ? "sangue" : "radiante";
  markDirty(p);
  viradas.set(p.id, now() + RAINHA.troca);
  limpa(p.id);
  antes.set(p.id, d.rainha);
  const cor = d.rainha === "sangue" ? SANGUE : LUAR;
  barra(p, d.rainha === "sangue" ? "§cLua de Sangue" : "§bLua Radiante");
  fx(p.dimension, "fendas:ring", up(p.location, 0.2), { color: cor, radius: 1.6, count: 30 });
  fx(p.dimension, "fendas:mote", up(p.location, 2.2), { color: cor, count: 12, speed: 1.2, size: 0.1 });
  sound(p.dimension, "beacon.activate", p.location, 0.7, d.rainha === "sangue" ? 0.7 : 1.6);
  return true;
}

// ---------------- lua cheia ----------------
export { lua };
/** reforço da noite de lua cheia: nada aqui é dano direto */
export const CHEIA = { inicio: 13000, fim: 23000, area: 1.35, estrela: 360, mana: 5, golemSofre: 0.6 };
export const noiteDeLuaCheia = (): boolean => {
  const t = lua.hora();
  return lua.fase() === 0 && t >= CHEIA.inicio && t < CHEIA.fim;
};
/** o conjunto está reforçado agora */
export const reforcada = (p: Player): boolean => !!modoDe(p) && isOverworld(p.dimension) && noiteDeLuaCheia();
reforcoDaRainha.f = (p) => reforcada(p);
const duraEstrela = (p: Player) => (reforcada(p) ? CHEIA.estrela : RAINHA.estrela.dura);

const cheias = new Set<string>();
function avisaCheia(p: Player) {
  const on = living(p) && reforcada(p);
  if (on === cheias.has(p.id)) return;
  if (on) {
    cheias.add(p.id);
    msg(p, modoDe(p) === "sangue" ? "§cLua cheia: mais mana a cada golpe e golem mais firme." : "§bLua cheia: magias mais largas e estrelas que duram mais.");
  } else {
    cheias.delete(p.id);
    if (living(p)) msg(p, "§7A força da lua cheia passou.");
  }
}

// ---------------- estrelas ----------------
interface Estrela {
  pos: Vector3;
  ate: number;
  desenho?: Entity;
  redesenha: number;
}
const ceus = new Map<string, { dim: string; estrelas: Estrela[] }>();
const ultimaEstrela = new Map<string, number>();
export const estrelasDe = (id: string): number => ceus.get(id)?.estrelas.length ?? 0;

function apagaCeu(id: string) {
  for (const s of ceus.get(id)?.estrelas ?? []) tira(s.desenho);
  ceus.delete(id);
}

export function poeEstrela(p: Player, onde: Vector3): boolean {
  if (now() < (ultimaEstrela.get(p.id) ?? 0)) return false;
  antes.set(p.id, "radiante");
  ultimaEstrela.set(p.id, now() + RAINHA.estrela.intervalo);
  let c = ceus.get(p.id);
  if (!c || c.dim !== p.dimension.id) {
    apagaCeu(p.id);
    ceus.set(p.id, (c = { dim: p.dimension.id, estrelas: [] }));
  }
  // cada estrela nova renova as outras: sem isso, só com Lança de Gelo não se chega a cinco
  const dura = duraEstrela(p);
  for (const s of c.estrelas) s.ate = now() + dura;
  if (c.estrelas.length >= RAINHA.estrela.max) tira(c.estrelas.shift()!.desenho);
  c.estrelas.push({ pos: up(onde, 1.4), ate: now() + dura, redesenha: 0 });
  sound(p.dimension, "block.amethyst_block.chime", onde, 0.8, 1.4);
  if (c.estrelas.length === RAINHA.estrela.max) barra(p, "§bA constelação está completa.");
  return true;
}

function desenhaEstrelas(p: Player) {
  const c = ceus.get(p.id)!;
  const t = now();
  for (const s of c.estrelas) if (t >= s.ate) tira(s.desenho);
  c.estrelas = c.estrelas.filter((s) => t < s.ate);
  if (!c.estrelas.length) return void ceus.delete(p.id);
  const dim = p.dimension;
  for (const s of c.estrelas) {
    if (t < s.redesenha) continue;
    if (EFEITOS.estrela) {
      s.desenho = solto(dim, EFEITOS.estrela, s.pos);
      s.redesenha = t + VFX_DURA[EFEITOS.estrela];
    } else {
      fx(dim, "fendas:twinkle", s.pos, { color: LUAR, count: 1, size: 0.35, life: 0.5 });
      s.redesenha = t + 8;
    }
  }
}

// ---------------- dano próprio ----------------
/** o golpe em curso é nosso (feixe, queda, arco, golem): não deixa estrela nem dispara a queda */
let proprio = false;
/** dano de gelo do conjunto, pelas regras de sempre (PvP, afinidade, couraça) */
function fere(p: Player, e: Entity, dano: number, miudo = false): boolean {
  if (!living(e) || morador(e)) return false;
  proprio = true;
  try {
    return dealDamage(e, dano, p, "magic", "gelo", miudo);
  } finally {
    proprio = false;
  }
}
/** quanto o catalisador de quem lança multiplica */
const potencia = (p: Player) => catalystFor(p, "feitico")?.mult ?? 1;

// ---------------- feixes ----------------
const feridos = new Map<string, number>();
export function feixes(p: Player) {
  const c = ceus.get(p.id);
  if (!c || c.estrelas.length < 2) return;
  const dim = p.dimension;
  const pegos = new Map<string, Entity>();
  const E = c.estrelas;
  for (let i = 0; i < E.length; i++)
    for (let j = i + 1; j < E.length; j++) {
      const a = E[i].pos, b = E[j].pos;
      const d = { x: b.x - a.x, y: b.y - a.y, z: b.z - a.z };
      const l = Math.hypot(d.x, d.y, d.z);
      if (l > RAINHA.feixe.alcance || l < 0.5) continue;
      if (EFEITOS.feixe) liga(dim, EFEITOS.feixe, a, b);
      else for (let k = 1; k < l; k += 0.8) fx(dim, "fendas:mote", add(a, mul(d, k / l)), { color: LUAR, count: 1, speed: 0.1, size: 0.09 });
      // a linha passa na altura do peito
      for (const e of enemiesAlong(dim, a, norm(d), l, RAINHA.feixe.largura, p)) pegos.set(e.id, e);
    }
  const dano = RAINHA.feixe.dano * potencia(p);
  for (const [id, e] of pegos) {
    if (now() < (feridos.get(id) ?? 0)) continue;
    feridos.set(id, now() + RAINHA.feixe.cada);
    // chefe e forte levam o dano e nunca ficam presos
    if (fere(p, e, dano, true) && alive(e) && !forte(e)) efeitoHostil(e, "slowness", RAINHA.feixe.lento, { amplifier: 0, showParticles: false });
  }
}

// ---------------- Queda da Lua ----------------
/** magia forte solta há pouco, esperando acertar */
const armadas = new Map<string, number>();
const caiu = new Map<string, number>();
aoSoltar.push((p, id) => {
  const f = forcaDe(id);
  if (f === "forte" || f === "suprema") armadas.set(p.id, now() + RAINHA.queda.janela);
  else armadas.delete(p.id);
});

export function quedaDaLua(p: Player) {
  const c = ceus.get(p.id);
  if (!c?.estrelas.length) return;
  const dim = p.dimension;
  const n = c.estrelas.length;
  const m = c.estrelas.reduce((s, e) => add(s, mul(e.pos, 1 / n)), { x: 0, y: 0, z: 0 });
  const centro = { x: m.x, y: chaoEm(dim, m.x, m.y - 1.4, m.z) ?? m.y - 1.4, z: m.z };
  apagaCeu(p.id);
  armadas.delete(p.id);
  caiu.set(p.id, now() + RAINHA.queda.descanso);
  const k = escalaArea(p);
  const forca = potencia(p);
  const vale = () => p.isValid && living(p) && p.dimension.id === dim.id && modoDe(p) === "radiante";
  solto(dim, "mg_alerta", up(centro, 0.1), RAINHA.queda.raio * k);
  for (let t = 0; t < RAINHA.queda.aviso; t += 5)
    system.runTimeout(() => fx(dim, "fendas:ring", up(centro, 0.15), { color: LUAR, radius: RAINHA.queda.raioEspinho * k, count: 36 }), t);
  sound(dim, "block.bell.hit", centro, 1, 1.5);
  system.runTimeout(() => {
    if (!vale()) return;
    solto(dim, EFEITOS.queda, centro, 3);
    sound(dim, "random.glass", centro, 1, 0.5);
    for (const e of enemiesNear(dim, centro, RAINHA.queda.raio * k, p)) fere(p, e, RAINHA.queda.lanca * forca);
    system.runTimeout(() => {
      if (!vale()) return;
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * Math.PI * 2;
        solto(dim, EFEITOS.espinho, { x: centro.x + Math.cos(a) * 3 * k, y: centro.y, z: centro.z + Math.sin(a) * 3 * k }, 1.6);
      }
      sound(dim, "random.glass", centro, 1, 0.8);
      for (const e of enemiesNear(dim, centro, RAINHA.queda.raioEspinho * k, p)) fere(p, e, RAINHA.queda.espinho * forca);
    }, RAINHA.queda.atraso);
  }, RAINHA.queda.aviso);
}

// ---------------- cajado-lança ----------------
const golpeou = new Map<string, number>();
const cajado = (p: Player) => CATALYSTS[mainhand(p)?.typeId ?? ""]?.kind === "cajado";
export function arco(p: Player): boolean {
  if (now() < (golpeou.get(p.id) ?? 0) || !spendSt(p, RAINHA.arco.stamina)) return false;
  golpeou.set(p.id, now() + RAINHA.arco.cada);
  const dim = p.dimension;
  const olhar = aimDir(p);
  const dir = norm({ x: olhar.x, y: 0, z: olhar.z });
  const raio = RAINHA.arco.alcance * escalaArea(p);
  playAct(p, "cast_forward");
  solto(dim, EFEITOS.arco, add(up(p.location, 1.1), mul(dir, 1.3)), 1.2, dir);
  sound(dim, "random.glass", p.location, 0.5, 1.8);
  const de = up(p.location, 1.4);
  for (const e of enemiesNear(dim, p.location, raio, p)) {
    const q = { x: e.location.x - p.location.x, z: e.location.z - p.location.z };
    const l = Math.hypot(q.x, q.z) || 1;
    if ((l > 1.2 && (q.x * dir.x + q.z * dir.z) / l < 0.5) || !alcanca(dim, de, e)) continue;
    fere(p, e, RAINHA.arco.dano * potencia(p));
    efeitoHostil(e, "slowness", RAINHA.arco.lento, { amplifier: 0, showParticles: false });
  }
  return true;
}
// pode vir de dentro do evento de dano: aqui só se lê
cliqueHooks.push((p) => {
  if (p.isSneaking || !cajado(p) || estaConjurando(p) || modoDe(p) !== "radiante") return false;
  const outra = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand)?.typeId;
  if (artefatoDe(outra)) return false; // o artefato já tem o seu golpe
  system.run(() => {
    try {
      if (p.isValid) arco(p);
    } catch (e) {
      log("arco de gelo falhou", String(e));
    }
  });
  return true;
});

// ---------------- golem ----------------
interface Golem {
  e: Entity;
  dono: Player;
  dim: string;
  golpe: number;
  conta: number;
}
const golems = new Map<string, Golem>();
/** tick em que cada um pode chamar o golem de novo */
const descansos = new Map<string, number>();

function soltaMana(p: Player) {
  if (p.isValid) manaDoGolem.delete(getData(p));
}
/** tira o golem; `caido` = perdeu a vida em luta */
function desfazGolem(id: string, caido = false) {
  const g = golems.get(id);
  if (!g) return;
  golems.delete(id);
  soltaMana(g.dono);
  descansos.set(id, now() + (caido ? RAINHA.golem.caido : RAINHA.golem.rechama));
  if (alive(g.e)) {
    const onde = g.e.location, dim = g.e.dimension;
    solto(dim, "mg_estilhaca", up(onde, 1.1), 2.2);
    sound(dim, "random.glass", onde, 0.8, 0.6);
  }
  if (caido) {
    tomba(g.e);
    if (g.dono.isValid) barra(g.dono, "§7O golem de gelo se partiu.");
  } else some(g.e);
}

export function chamaGolem(p: Player): boolean {
  if (modoDe(p) !== "sangue" || golems.has(p.id)) return false;
  const falta = (descansos.get(p.id) ?? 0) - now();
  if (falta > 0) {
    barra(p, `§7O golem descansa: §f${Math.ceil(falta / 20)} s`);
    return false;
  }
  antes.set(p.id, "sangue"); // o modo recém-vestido não é uma troca: a volta seguinte não desfaz o golem
  const onde = descanso(p);
  const e = nasce(p.dimension, TIPO_GOLEM, onde);
  if (!e) return false;
  e.setRotation({ x: 0, y: p.getRotation().y });
  e.addTag(TAG_GOLEM);
  e.nameTag = "§bGolem de gelo";
  iscas.set(e.id, e);
  golems.set(p.id, { e, dono: p, dim: p.dimension.id, golpe: now() + 20, conta: 0 });
  const d = getData(p);
  manaDoGolem.set(d, RAINHA.golem.mana);
  solto(p.dimension, "mg_cristais", onde, 3);
  sound(p.dimension, "random.glass", onde, 1, 0.5);
  return true;
}

/**
 * Onde o golem espera: ao lado esquerdo do dono. A câmera de ação olha por cima do ombro direito, e o corpo de dois
 * blocos atrás ou à frente taparia a mira.
 */
function descanso(p: Player): Vector3 {
  const { right } = basisFromYaw(p.getRotation().y);
  const q = add(p.location, mul(right, -RAINHA.golem.lado));
  const chao = chaoEm(p.dimension, q.x, p.location.y, q.z);
  return chao === undefined ? { ...p.location } : { x: q.x, y: chao, z: q.z };
}

/** quando o lugar de descanso passa para o outro lado, o golem contorna o dono em vez de atravessá-lo */
function contorna(p: Player, de: Vector3, ate: Vector3): Vector3 {
  const o = p.location;
  const a = Math.atan2(de.z - o.z, de.x - o.x);
  const d = Math.atan2(ate.z - o.z, ate.x - o.x) - a;
  const dif = Math.atan2(Math.sin(d), Math.cos(d));
  if (Math.abs(dif) < 1.2 || distXZ(de, o) > 5) return ate;
  const b = a + Math.sign(dif) * 0.9;
  return { x: o.x + Math.cos(b) * RAINHA.golem.lado, y: ate.y, z: o.z + Math.sin(b) * RAINHA.golem.lado };
}

function pensa(g: Golem) {
  const p = g.dono;
  if (!p.isValid || !living(p) || p.dimension.id !== g.dim || modoDe(p) !== "sangue" || !alive(g.e)) return desfazGolem(p.id);
  const e = g.e;
  g.conta += 2;
  if (g.conta % 20 === 0) {
    const r = getRT(p);
    r.mp = Math.max(0, r.mp - RAINHA.golem.mana);
    if (r.mp <= 0) {
      barra(p, "§9Sem mana: o golem de gelo se desfez.");
      return desfazGolem(p.id);
    }
    for (const i of e.dimension.getEntities({ location: e.location, maxDistance: RAINHA.golem.atrai }))
      if (inimigoDeCompanheiro(i) && !forte(i)) provoca(i, e);
    golpesDePerto(e);
    fx(e.dimension, "fendas:flakes", up(e.location, 1.4), { color: LUAR, count: 3, size: 0.1, speed: 0.3 });
  }
  const alvo = p.dimension
    .getEntities({ location: p.location, maxDistance: RAINHA.golem.alcance })
    .filter((i) => inimigoDeCompanheiro(i) && living(i))
    .sort((a, b) => distXZ(a.location, e.location) - distXZ(b.location, e.location))[0];
  if (alvo) {
    if (distXZ(alvo.location, e.location) <= 1.8 && Math.abs(alvo.location.y - e.location.y) < 2.2) {
      if (now() < g.golpe) {
        // o clipe do golpe acaba antes da cadência: volta à guarda para o próximo tocar de novo
        if (g.golpe - now() <= 4) estado(e, 0);
        return;
      }
      g.golpe = now() + RAINHA.golem.cadencia;
      e.setRotation({ x: 0, y: (Math.atan2(e.location.x - alvo.location.x, alvo.location.z - e.location.z) * 180) / Math.PI });
      estado(e, 2);
      fere(p, alvo, (RAINHA.golem.dano + RAINHA.golem.porInt * total(getData(p), "int")) * forcaDeEfeito(p));
      if (!forte(alvo)) provoca(alvo, e); // chefe leva o golpe e continua atrás de quem estava
      sound(e.dimension, "mob.irongolem.hit", e.location, 0.6, 1.4);
      return;
    }
    // chega pelo lado esquerdo do alvo, para não ficar entre ele e a mira do dono
    const vx = alvo.location.x - p.location.x, vz = alvo.location.z - p.location.z, n = Math.hypot(vx, vz) || 1;
    const flanco = { x: alvo.location.x + (vz / n) * RAINHA.golem.flanco, y: alvo.location.y, z: alvo.location.z - (vx / n) * RAINHA.golem.flanco };
    if (passo(e, flanco, RAINHA.golem.vel, false, 0.3) || passo(e, alvo.location, RAINHA.golem.vel, false, 1.4)) return;
  }
  const casa = descanso(p);
  if (distXZ(e.location, p.location) > 16 || !passo(e, contorna(p, e.location, casa), RAINHA.golem.vel, false, 0.8)) e.tryTeleport(casa);
}

/** golpe no golem: só inimigo (ou jogador em PvP com o dono) o fere */
function golemFerido(ev: EntityHurtBeforeEvent) {
  const e = ev.hurtEntity;
  if (e.typeId !== TIPO_GOLEM || !e.hasTag(TAG_GOLEM)) return;
  const g = [...golems.values()].find((x) => x.e.id === e.id);
  const de = ev.damageSource.damagingEntity;
  if (!g || !de || (de.typeId === "minecraft:player" && !podeFerirNoGolpe(g.dono, de))) return void (ev.cancel = true);
  if (!golpeNoCompanheiro(ev)) return;
  if (reforcada(g.dono)) ev.damage *= CHEIA.golemSofre;
  if (ev.damage < vidaNoGolpe(e)) return;
  ev.cancel = true;
  system.run(() => desfazGolem(g.dono.id, true));
}

// ---------------- dano ----------------
const manaEm = new Map<string, number>();
const melee = (p: Player) => {
  const k = weaponKind(mainhand(p));
  return !!k && k !== "bow" && k !== "gun" && k !== "fists";
};
const MAGICOS = (t: string | undefined) => !!t && t !== "fisico" && t !== "distancia";

hurtHooks.push((ev) => {
  golemFerido(ev);
  if (ev.cancel) return;
  const alvo = ev.hurtEntity, fonte = ev.damageSource.damagingEntity, causa = ev.damageSource.cause;
  if (!fonte || fonte.id === alvo.id) return;
  if (alvo.typeId === "minecraft:player" && causa === EntityDamageCause.entityAttack && modoDe(alvo as Player) === "radiante") {
    const d = Math.hypot(alvo.location.x - fonte.location.x, alvo.location.y - fonte.location.y, alvo.location.z - fonte.location.z);
    if (d <= RAINHA.radiante.perto) ev.damage *= 1 + RAINHA.radiante.sofre;
  }
  if (fonte.typeId !== "minecraft:player") return;
  const p = fonte as Player;
  const modo = modoDe(p);
  if (modo === "radiante") {
    const tipos = tiposDe(ev);
    if (tipos.length) ev.damage *= 1 + RAINHA.radiante.gelo * (tipos.filter((t) => t === "gelo").length / tipos.length);
    if (proprio || !danoDoMod.agora || causa !== EntityDamageCause.magic || ev.damage <= 0) return;
    const onde = { ...alvo.location };
    const deGelo = danoDoMod.tipo === "gelo";
    // um tick depois: a magia que fere na hora ainda não avisou que saiu
    system.run(() => {
      if (!p.isValid) return;
      if (estrelasDe(p.id) >= RAINHA.estrela.max && now() < (armadas.get(p.id) ?? 0) && now() >= (caiu.get(p.id) ?? 0)) quedaDaLua(p);
      else if (deGelo) poeEstrela(p, onde);
    });
  } else if (modo === "sangue" && !proprio) {
    if (causa === EntityDamageCause.entityAttack && melee(p)) {
      ev.damage *= (1 + RAINHA.sangue.arma) * (1 + RAINHA.sangue.int * curvaArma(total(getData(p), "int")));
      if (now() >= (manaEm.get(p.id) ?? 0)) {
        manaEm.set(p.id, now() + RAINHA.sangue.manaCada);
        const r = getRT(p);
        r.mp = Math.min(maxMp(getData(p)), r.mp + (reforcada(p) ? CHEIA.mana : RAINHA.sangue.mana));
      }
    } else if (causa === EntityDamageCause.magic && danoDoMod.agora && MAGICOS(danoDoMod.tipo)) {
      if (Math.hypot(alvo.location.x - p.location.x, alvo.location.y - p.location.y, alvo.location.z - p.location.z) > RAINHA.sangue.distancia) ev.damage *= 1 - RAINHA.sangue.longe;
    }
  }
});

areaDaMagia.push((p) => (modoDe(p) === "radiante" ? (reforcada(p) ? CHEIA.area : RAINHA.radiante.area) : 1));
outraLua.push((p) => {
  const m = modoDe(p);
  return m === "sangue" ? LUA_VALOR.sangue : m ? (estrelasDe(p.id) >= RAINHA.estrela.cristal ? LUA_VALOR.cristal : LUA_VALOR.radiante) : 0;
});

// ---------------- habilidades do conjunto ----------------
/** com arma na mão, o clique direito no chão já usa a técnica: virar a lua pede confirmação */
const confirmar = new Map<string, number>();
const FASE: Ability = {
  id: "virar_lua",
  name: "Virar a Lua",
  desc: "Troca entre a Lua Radiante e a Lua de Sangue. Só com o conjunto da Rainha. Depois de virar, a lua descansa por 15 segundos.",
  cd: 0,
  cast: (p) => {
    if (handSet(p)?.set === "arma" && now() >= (confirmar.get(p.id) ?? 0)) {
      confirmar.set(p.id, now() + 60);
      barra(p, "§7Use de novo para virar a Lua.");
      return false;
    }
    confirmar.delete(p.id);
    return viraLua(p);
  },
};
const GOLEM: Ability = {
  id: "golem_lua",
  name: "Golem de Gelo",
  desc: "Chama um golem de gelo que atrai os inimigos comuns. Gasta mana aos poucos enquanto estiver de pé, e ela só volta com seus golpes de perto. Use de novo para dispensar. Só na Lua de Sangue.",
  cd: 0,
  cast: (p) => {
    if (!golems.has(p.id)) return chamaGolem(p);
    desfazGolem(p.id);
    barra(p, "§7O golem de gelo se desfez.");
    return true;
  },
};
ABILITIES.set(GOLEM.id, GOLEM);
ABILITIES.set(FASE.id, FASE);
const doModo = (p: Player) => (modoDe(p) === "sangue" ? GOLEM.id : undefined);
const virar = (p: Player) => (vestida(p) ? FASE.id : undefined);
magiasDeConjunto.push(doModo, virar);
// no modo de Sangue, também com arma de perto na mão, sem catalisador
magiasDeArma.push((p) => (melee(p) ? doModo(p) : undefined), (p) => (melee(p) && modoDe(p) === "sangue" ? FASE.id : undefined));
opcoesExtras.push((p) => {
  const m = modoDe(p);
  return m ? [`Lua da Rainha: §e${NOME_MODO[m]}`, () => void viraLua(p)] : undefined;
});

// ---------------- duração e limpeza ----------------
/** apaga tudo o que o modo deixou no mundo (os descansos ficam) */
export function limpa(id: string) {
  apagaCeu(id);
  desfazGolem(id);
  armadas.delete(id);
}
const antes = new Map<string, Modo | undefined>();
let volta = 0;
function tique() {
  volta += 2;
  for (const p of world.getAllPlayers()) {
    avisaCheia(p);
    const m = living(p) ? modoDe(p) : undefined;
    if (m !== antes.get(p.id)) {
      antes.set(p.id, m);
      limpa(p.id);
    }
    const c = ceus.get(p.id);
    if (c && c.dim !== p.dimension.id) apagaCeu(p.id);
    else if (c) {
      desenhaEstrelas(p);
      if (volta % 10 === 0) feixes(p);
    }
  }
  for (const g of [...golems.values()]) pensa(g);
  if (volta % 200 === 0) for (const [id, t] of feridos) if (now() >= t) feridos.delete(id);
}
world.afterEvents.worldLoad.subscribe(() => {
  startSeguidores();
  system.runInterval(() => {
    try {
      tique();
    } catch (e) {
      log("rainha da lua:", String(e));
    }
  }, 2);
});
world.afterEvents.entityDie.subscribe((ev) => {
  if (ev.deadEntity.typeId === "minecraft:player") limpa(ev.deadEntity.id);
});
world.afterEvents.playerDimensionChange.subscribe((ev) => {
  limpa(ev.player.id);
});
world.afterEvents.playerLeave.subscribe((ev) => {
  limpa(ev.playerId);
  for (const m of [antes, ultimaEstrela, golpeou, manaEm, confirmar, cheias]) m.delete(ev.playerId);
});

export const rainhaTeste = { ceus, golems, viradas, descansos, armadas, caiu, ultimaEstrela, feridos, golpeou, confirmar, cheias };
