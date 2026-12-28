/**
 * Alquimia (0.15.54): o que cada preparo faz. A lista e o FORCA_ITEM vêm de preparos_dados.ts.
 *
 * - elixir e poção de bruxa: um de cada tipo por vez (o novo troca o anterior); o preço já cobrado continua correndo.
 * - óleo: fica na arma (id na propriedade dinâmica do item; golpes e tempo no mundo), sem tocar em desgaste nem encantamento.
 * - frasco: arremesso por script, com arco visível; nenhuma área mexe em bloco.
 * O que está em curso no jogador fica numa propriedade dinâmica dele: sair ou reiniciar não apaga o efeito nem o preço.
 */
import { BlockVolume, Dimension, Entity, EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { weaponKind } from "../build/scaling";
import { playAct } from "../combat/anim";
import { addPostureExt, hurtHooks } from "../combat/combat";
import { forcaDeEfeito } from "../combat/pressagio";
import { PVP, efeitoHostil } from "../combat/pvp";
import { naVassoura } from "../combat/state";
import { auraDoOleo } from "../combat/weaponfx";
import { apaga, vfx, Vfx } from "../core/vfx";
import { alive, enemiesNear, dealDamage, distXZ, health, isEnemy, isTarget, living, log, msg, now, sound, up, vidaExtra, semEmpurrao } from "../core/util";
import { missaoDe } from "../quests/etapas";
import { Tipo, afinidadeDe, efeitoEm } from "../realm/afinidades";
import { conjuntoDe } from "../realm/armaduras";
import { ajustes, regenMana, seguraMagia } from "./ajustes";
import { conjuracaoTeste, estaConjurando } from "./conjuracao";
import { atinge, forte } from "./estados";
import { freios } from "./freios";
import { miragemDoFiltro, tiraMiragens } from "./ilusao"; // antes dos freios daqui: eles somam aos dela
import { FORCA_ITEM, PREPAROS } from "./preparos_dados";

export const PREFIXO = new Set(PREPAROS.map((q) => q.id));
const tipoDe = (id: string) => PREPAROS.find((q) => q.id === id)?.tipo;
const nomeDe = (id: string) => PREPAROS.find((q) => q.id === id)?.nome ?? id;

/** a equipe do caldeirão tem a regra dela (`vantagemDeBruxa`): é só trocar `tem`. Vale +20% de duração nas poções de bruxa */
export const bruxaGancho = { tem: (p: Player): boolean => conjuntoDe(p) === "bruxa_pantano" };
export const VANTAGEM_BRUXA = 1.2;

/** ticks por força 1, 2 e 3 */
export const NUM = {
  prata: [1200, 1800, 2400],
  /** quanto a prata segura a conjuração ou a magia contínua que salvou */
  prataJanela: 120,
  coruja: [240, 320, 400],
  corujaRaio: 24,
  oleoTicks: [2400, 3000, 3600],
  oleoGolpes: [20, 26, 32],
  oleoDano: { fogo: [1.5, 2, 2.5], gelo: [1, 1.5, 2], sagrado: [4, 5, 6] },
  arremesso: { velocidade: 0.85, queda: 0.05, limite: 60 },
  nevoa: { raio: 4, ticks: [140, 180, 220] },
  acido: { raio: 3.5, ticks: [120, 140, 160], dano: [1.5, 2, 2.5], postura: [5, 6, 7], couraca: 1.12, couracaForte: 1.06 },
  gelo: { raio: 4, ticks: [100, 130, 160] },
  trocapele: { ticks: [800, 900, 1000], preco: 1200, dor: 1.2 },
  sapo: { ticks: [600, 800, 1000], pernas: 240, lodo: 100 },
  mentira: { ticks: [140, 160, 180], vida: 0.25 },
  lua: { ticks: [1800, 2100, 2400], mana: 0.8, poder: 1.15, volta: 1.25, cansaco: 900, cansacoVolta: 0.5, cansacoPoder: 0.85 },
  adubo: 0.35,
};

/** texto na descrição do item (o jogo aceita até 50 letras por linha) */
export const DESCRICAO: Record<string, string[]> = {
  "fendas:elixir_prata": ["§7A próxima magia não é desfeita por golpe.", "§7Beba antes de conjurar."],
  "fendas:elixir_coruja": ["§7Mostra a você inimigos escondidos", "§7e baús por perto, por alguns segundos."],
  "fendas:oleo_fogo": ["§7Passe na arma ou no arco: fogo.", "§7Usa a última arma que você empunhou."],
  "fendas:oleo_gelo": ["§7Passe na arma ou no arco: gelo.", "§7Usa a última arma que você empunhou."],
  "fendas:oleo_sagrado": ["§7Luz contra mortos e corrompidos.", "§7Usa a última arma que você empunhou."],
  "fendas:frasco_nevoa": ["§7Arremesse: inimigos comuns perdem", "§7de vista quem está dentro."],
  "fendas:frasco_acido": ["§7Arremesse: corrói armadura e postura."],
  "fendas:frasco_gelo": ["§7Arremesse: gela o chão e quem estiver nele."],
  "fendas:bruxa_trocapele": ["§7Um tipo de inimigo não ataca você", "§7até você bater.", "§cPreço: fere mais em você por 1 minuto."],
  "fendas:bruxa_sapo": ["§7Pulo alto, sem dano de queda,", "§7e um lodo onde você cai.", "§cPreço: depois, as pernas pesam."],
  "fendas:bruxa_mentira": ["§7Uma cópia sua atrai os inimigos.", "§cPreço: um quarto da vida que você tem."],
  "fendas:bruxa_lua": ["§7Só à noite: magia mais forte e barata.", "§cPreço: depois, cansaço (mana e magia", "§cfracas, passo lento)."],
  "fendas:borra": ["§7Ninguém sabe o que faz. Nem quem fez.", "§7Na plantação, aduba um pouco."],
};

export const forcaDoItem = (it: ItemStack | undefined): number => {
  try {
    const v = it?.getDynamicProperty(FORCA_ITEM);
    return typeof v === "number" ? Math.max(1, Math.min(3, Math.round(v))) : 1;
  } catch {
    return 1;
  }
};
/** escreve a descrição (com a força) em quem ainda não tem: serve para itens feitos por qualquer caminho */
export function descreve(it: ItemStack): boolean {
  const d = DESCRICAO[it.typeId];
  if (!d || it.getLore().length) return false;
  const f = forcaDoItem(it);
  it.setLore(f > 1 ? [...d, `§6Força ${"I".repeat(f)}`] : d);
  return true;
}

/** Presságio mexe pouco nos venenos e enganos: um quarto do que mexe nas maldições */
export const fatorPressagio = (p: Player) => 1 + (forcaDeEfeito(p) - 1) * 0.25;

const aviso = (p: Player, texto: string) => {
  try {
    p.onScreenDisplay.setActionBar(texto);
  } catch {}
};
const noite = () => {
  const t = world.getTimeOfDay();
  return t >= 13000 && t < 23000;
};
const alturaDoChao = (dim: Dimension, q: Vector3): Vector3 => {
  try {
    for (let k = 0; k <= 5; k++) {
      const y = Math.floor(q.y) - k;
      const b = dim.getBlock({ x: q.x, y, z: q.z });
      if (b && !b.isAir && !b.typeId.startsWith("fendas:luz_") && !b.typeId.startsWith("minecraft:light_block")) return { x: q.x, y: y + 1, z: q.z };
    }
  } catch {}
  return q;
};
const efeitoVisual = (dim: Dimension, nome: string, q: Vector3, tam = 1, dir: Vector3 = { x: 0, y: 0, z: 1 }): Entity | undefined => vfx(dim, nome as Vfx, q, dir, { tam });
/** o modelo do frasco no ar acompanha o arco (só o desenho: negativo = para cima) */
const inclinaVoo = (e: Entity | undefined, v: Vector3) => {
  try {
    if (e?.isValid) e.setProperty("fendas:inclina", Math.max(-90, Math.min(90, (-Math.atan2(v.y, Math.hypot(v.x, v.z)) * 180) / Math.PI)));
  } catch {}
};

// ================================ estado do jogador ================================
interface Ativo {
  id: string;
  f: number;
  resta: number;
  /** Troca-Pele: tipo de inimigo enganado; sem valor até aparecer um */
  alvo?: string;
}
export interface Estado {
  elixir?: Ativo;
  bruxa?: Ativo;
  preco: { pele?: number; pernas?: number; cansaco?: number };
}
const PROP = "fendas:preparos";
const estados = new Map<string, { p: Player; s: Estado }>();
/** Sangue de Prata: o que ela está segurando agora */
const prata = new Map<string, { obj: unknown; ate: number }>();
/** quedas do Beijo do Sapo: a altura mais alta desde que saiu do chão */
const quedas = new Map<string, number>();
const protegeQueda = new Map<string, number>();

function grava(p: Player, s: Estado) {
  const vazio = !s.elixir && !s.bruxa && !s.preco.pele && !s.preco.pernas && !s.preco.cansaco;
  try {
    p.setDynamicProperty(PROP, vazio ? undefined : JSON.stringify(s));
  } catch (e) {
    log("preparos: não gravei", String(e));
  }
}
export function estadoDe(p: Player): Estado {
  let q = estados.get(p.id);
  if (q) {
    q.p = p;
    return q.s;
  }
  let s: Estado = { preco: {} };
  try {
    const t = p.getDynamicProperty(PROP);
    if (typeof t === "string") s = { ...s, ...JSON.parse(t) };
  } catch (e) {
    log("preparos: estado estragado", String(e));
  }
  s.preco ??= {};
  estados.set(p.id, (q = { p, s }));
  return s;
}
const ativo = (p: Player, id: string): Ativo | undefined => {
  const s = estados.get(p.id)?.s;
  if (!s) return undefined;
  return s.elixir?.id === id ? s.elixir : s.bruxa?.id === id ? s.bruxa : undefined;
};

/** fim de um efeito (acabou o tempo, trocou por outro, atacou): o que se paga depois começa aqui */
function termina(p: Player, s: Estado, qual: "elixir" | "bruxa", porque?: string) {
  const a = s[qual];
  if (!a) return;
  s[qual] = undefined;
  if (a.id === "fendas:elixir_prata") prata.delete(p.id);
  if (a.id === "fendas:bruxa_sapo") {
    p.removeEffect("jump_boost");
    s.preco.pernas = NUM.sapo.pernas;
    protegeQueda.set(p.id, now() + 100);
    p.addEffect("slowness", NUM.sapo.pernas, { amplifier: 1, showParticles: false });
  }
  if (a.id === "fendas:bruxa_mentira") tiraMiragens(p.id);
  if (a.id === "fendas:bruxa_lua") {
    s.preco.cansaco = NUM.lua.cansaco;
    p.addEffect("slowness", NUM.lua.cansaco, { amplifier: 0, showParticles: false });
  }
  msg(p, porque ?? `§7${nomeDe(a.id)}: o efeito passou.`);
}

/** motivo para não usar agora, ou "" */
export function recusa(p: Player, id: string): string {
  if (estaConjurando(p)) return "§7Termine a magia primeiro.";
  if (naVassoura(p)) return "§7Desça da vassoura primeiro.";
  if (id === "fendas:bruxa_lua" && !noite()) return "§7A lágrima só responde à lua. Espere anoitecer.";
  if (tipoDe(id) === "oleo" && armaPara(p) === undefined) return "§7Nenhuma arma na barra para passar o óleo.";
  return "";
}

const CHEFE_PERTO = 24;
const ehChefe = (e: Entity) => {
  try {
    return ["boss", "fendas_boss", "fendas_miniboss"].some((f) => e.matches({ families: [f] }));
  } catch {
    return false;
  }
};
function chefeResiste(p: Player, texto: string) {
  if (p.dimension.getEntities({ location: p.location, maxDistance: CHEFE_PERTO }).some((e) => living(e) && ehChefe(e))) {
    aviso(p, `§c${texto}`);
    msg(p, `§c${texto}`);
    sound(p.dimension, "mob.warden.sonic_charge", p.location, 0.25, 1.8);
  }
}

// ================================ beber ================================
export const especieDe = (e: Entity): string => {
  const k = e.getDynamicProperty("fendas:kind");
  return typeof k === "string" && k ? k : e.typeId;
};
/** o inimigo comum mais perto de quem bebeu (os fortes não caem) */
const especiePerto = (p: Player): string | undefined => {
  const e = p.dimension
    .getEntities({ location: p.location, maxDistance: 20 })
    .filter((x) => isEnemy(x) && living(x) && !forte(x))
    .sort((a, b) => distXZ(a.location, p.location) - distXZ(b.location, p.location))[0];
  return e && especieDe(e);
};

export function bebe(p: Player, id: string, f: number) {
  const s = estadoDe(p);
  const i = Math.max(0, Math.min(2, f - 1));
  if (id === "fendas:borra") return void borra(p);
  const qual = tipoDe(id) === "elixir" ? "elixir" : "bruxa";
  if (s[qual]) termina(p, s, qual, `§7${nomeDe(s[qual]!.id)} dá lugar a ${nomeDe(id)}.`);
  const bonus = qual === "bruxa" && bruxaGancho.tem(p) ? VANTAGEM_BRUXA : 1;
  const dur = (v: number[], engano = false) => Math.round(v[i] * bonus * (engano ? fatorPressagio(p) : 1));
  let a: Ativo | undefined;
  switch (id) {
    case "fendas:elixir_prata":
      a = { id, f, resta: dur(NUM.prata) };
      prata.delete(p.id);
      msg(p, "§fPrata no sangue: §7a próxima magia não se desfaz com um golpe.");
      break;
    case "fendas:elixir_coruja":
      a = { id, f, resta: dur(NUM.coruja) };
      msg(p, "§6Olhos de coruja.");
      break;
    case "fendas:bruxa_trocapele": {
      const alvo = especiePerto(p);
      a = { id, f, resta: dur(NUM.trocapele.ticks, true), alvo };
      s.preco.pele = NUM.trocapele.preco;
      msg(p, `§5Sua pele é de outro. §7${alvo ? "Os iguais ao que está mais perto não o atacam até você bater." : "O primeiro tipo de inimigo que chegar perto vai acreditar."} §cVocê sente mais cada golpe.`);
      chefeResiste(p, "O chefe não cai no disfarce.");
      break;
    }
    case "fendas:bruxa_sapo":
      a = { id, f, resta: dur(NUM.sapo.ticks) };
      s.preco.pernas = undefined;
      p.removeEffect("slowness");
      p.addEffect("jump_boost", a.resta, { amplifier: 3, showParticles: false });
      sound(p.dimension, "mob.frog.ambient", p.location, 1, 0.8);
      msg(p, "§aBeijo do sapo: §7pule. Depois as pernas cobram.");
      break;
    case "fendas:bruxa_mentira": {
      a = { id, f, resta: dur(NUM.mentira.ticks, true) };
      const h = health(p);
      if (h) h.setCurrentValue(Math.max(2, h.currentValue * (1 - NUM.mentira.vida)));
      miragemDoFiltro(p, a.resta);
      msg(p, "§dA mentira sai andando com a sua cara. §cEla levou um pouco da sua vida.");
      chefeResiste(p, "O chefe não olha para a cópia.");
      break;
    }
    case "fendas:bruxa_lua":
      a = { id, f, resta: dur(NUM.lua.ticks) };
      s.preco.cansaco = undefined;
      msg(p, "§bA lua pesa nas suas mãos: §7magia mais forte e barata. §cDepois vem o cansaço.");
      break;
  }
  s[qual] = a;
  grava(p, s);
  const l = up(p.location, 0.1);
  efeitoVisual(p.dimension, qual === "elixir" ? "pr_gole_elixir" : "pr_gole_bruxa", l);
  sound(p.dimension, qual === "elixir" ? "random.orb" : "random.potion.brewed", p.location, 0.5, qual === "elixir" ? 1.3 : 0.8);
}

// ---------------- borra ----------------
export const BOBAGENS: [string, (p: Player) => void][] = [
  [
    "Soluço. Outro soluço.",
    (p) => {
      for (const k of [4, 18, 34, 56])
        system.runTimeout(() => {
          if (!p.isValid || !living(p)) return;
          try {
            p.applyImpulse({ x: 0, y: 0.22, z: 0 });
          } catch {}
          sound(p.dimension, "random.burp", p.location, 0.5, 2);
        }, k);
    },
  ],
  [
    "Você tem certeza de que ouviu uma galinha.",
    (p) => {
      for (const k of [2, 22, 30, 60]) system.runTimeout(() => p.isValid && sound(p.dimension, "mob.chicken.say", p.location, 1, 0.9), k);
    },
  ],
  [
    "Um arroto com gosto de meia.",
    (p) => {
      sound(p.dimension, "random.burp", p.location, 1, 0.5);
      efeitoVisual(p.dimension, "pr_gole_bruxa", p.location);
    },
  ],
  [
    "Você está soltando faíscas coloridas. Parabéns.",
    (p) => {
      for (let k = 0; k < 6; k++) system.runTimeout(() => p.isValid && efeitoVisual(p.dimension, k % 2 ? "pr_gole_bruxa" : "pr_gole_elixir", p.location), k * 14);
    },
  ],
  [
    "Leve como uma pena. Por dois segundos.",
    (p) => {
      p.addEffect("levitation", 20, { amplifier: 0, showParticles: false });
      p.addEffect("slow_falling", 100, { amplifier: 0, showParticles: false });
    },
  ],
  [
    "O chão fez uma curva.",
    (p) => void p.addEffect("nausea", 100, { amplifier: 0, showParticles: false }),
  ],
];
export function borra(p: Player, sorteio = Math.floor(Math.random() * BOBAGENS.length)) {
  const [frase, faz] = BOBAGENS[sorteio];
  msg(p, `§7Borra do Caldeirão: ${frase}`);
  try {
    faz(p);
  } catch (e) {
    log("borra", String(e));
  }
}
/** adubo fraco: às vezes a planta avança um passo. Devolve se o bloco é uma plantação que ainda cresce */
export function aduba(p: Player, onde: Vector3, sorte = Math.random()): boolean {
  const b = p.dimension.getBlock(onde);
  const g = b?.permutation.getState("growth" as never) as unknown;
  if (!b || typeof g !== "number" || g >= 7) return false;
  if (!gasta(p, "fendas:borra")) return false;
  efeitoVisual(p.dimension, "pr_adubo", { x: onde.x + 0.5, y: onde.y, z: onde.z + 0.5 });
  sound(p.dimension, "item.bone_meal.use", onde, 0.6, 0.7);
  if (sorte < NUM.adubo) b.setPermutation(b.permutation.withState("growth" as never, (g + 1) as never));
  return true;
}
/** tira um da mão (no criativo nada se gasta) */
function gasta(p: Player, id: string): boolean {
  const c = p.getComponent("minecraft:inventory")?.container;
  const it = c?.getItem(p.selectedSlotIndex);
  if (!c || it?.typeId !== id) return false;
  if (p.getGameMode() === GameMode.Creative) return true;
  if (it.amount > 1) {
    it.amount--;
    c.setItem(p.selectedSlotIndex, it);
  } else c.setItem(p.selectedSlotIndex, undefined);
  return true;
}

// ================================ óleos ================================
export type Elemento = "fogo" | "gelo" | "sagrado";
export interface Oleo {
  el: Elemento;
  f: number;
  golpes: number;
  resta: number;
}
const MARCA_OLEO = "fendas:oleo";
const MUNDO = "fendas:oleos";
let oleos: Map<string, Oleo> | undefined;
let sujo = false;
function todos(): Map<string, Oleo> {
  if (oleos) return oleos;
  oleos = new Map();
  try {
    const t = world.getDynamicProperty(MUNDO);
    if (typeof t === "string") oleos = new Map(Object.entries(JSON.parse(t) as Record<string, Oleo>));
  } catch (e) {
    log("óleos: registro estragado", String(e));
  }
  return oleos;
}
export function gravaOleos() {
  if (!sujo || !oleos) return;
  sujo = false;
  try {
    // texto de até 32 mil letras: cabem centenas de armas com óleo, e o mais velho sai primeiro
    const v = [...oleos].slice(-250);
    world.setDynamicProperty(MUNDO, v.length ? JSON.stringify(Object.fromEntries(v)) : undefined);
  } catch (e) {
    log("óleos: não gravei", String(e));
  }
}
const chaveDoOleo = (it: ItemStack | undefined): string | undefined => {
  try {
    const v = it?.getDynamicProperty(MARCA_OLEO);
    return typeof v === "string" ? v : undefined;
  } catch {
    return undefined; // item que empilha não tem propriedade
  }
};
export function oleoDe(it: ItemStack | undefined): Oleo | undefined {
  const k = chaveDoOleo(it);
  return k ? todos().get(k) : undefined;
}
const ARCOS = new Set(["bow"]);
/** armas que aceitam óleo: toda arma de corpo a corpo e os arcos (armas de fogo não) */
export function aceitaOleo(it: ItemStack | undefined): boolean {
  if (!it || it.maxAmount > 1) return false;
  const k = weaponKind(it);
  return !!k && k !== "fists" && k !== "gun";
}
const ultimaArma = new Map<string, number>();
/** vaga da arma que vai receber o óleo: a última empunhada, senão a primeira da barra */
export function armaPara(p: Player): number | undefined {
  const c = p.getComponent("minecraft:inventory")?.container;
  if (!c) return undefined;
  const u = ultimaArma.get(p.id);
  if (u !== undefined && aceitaOleo(c.getItem(u))) return u;
  for (let i = 0; i < 9; i++) if (aceitaOleo(c.getItem(i))) return i;
  return undefined;
}
const EL_DE: Record<string, Elemento> = { "fendas:oleo_fogo": "fogo", "fendas:oleo_gelo": "gelo", "fendas:oleo_sagrado": "sagrado" };
let serie = 0;
export function passaOleo(p: Player, id: string, f: number): boolean {
  const vaga = armaPara(p);
  const c = p.getComponent("minecraft:inventory")?.container;
  const it = vaga === undefined ? undefined : c?.getItem(vaga);
  if (!c || !it || vaga === undefined) return false;
  const velha = chaveDoOleo(it);
  if (velha) todos().delete(velha); // um óleo por arma
  const k = `${Date.now().toString(36)}-${(serie++).toString(36)}-${Math.floor(Math.random() * 1e6).toString(36)}`;
  const i = Math.max(0, Math.min(2, f - 1));
  it.setDynamicProperty(MARCA_OLEO, k);
  c.setItem(vaga, it);
  todos().set(k, { el: EL_DE[id], f, golpes: NUM.oleoGolpes[i], resta: NUM.oleoTicks[i] });
  sujo = true;
  gravaOleos();
  efeitoVisual(p.dimension, `pr_unta_${EL_DE[id]}`, p.location);
  sound(p.dimension, "armor.equip_leather", p.location, 0.8, 1.3);
  msg(p, `§e${nomeDe(id)} §7passado na arma: §f${NUM.oleoGolpes[i]} golpes§7 ou §f${NUM.oleoTicks[i] / 1200} min§7.`);
  return true;
}

const naMao = (p: Player) => {
  try {
    return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
  } catch {
    return undefined;
  }
};
const MORTOS = /zombie|skeleton|husk|drowned|stray|bogged|wither|phantom|zoglin/;
/** mortos e corrompidos: os do jogo que são mortos-vivos e, no Fendas, quem é fraco ao sagrado */
export const mortoOuCorrompido = (e: Entity): boolean => {
  if (e.typeId === "minecraft:player") return false;
  try {
    if (e.matches({ families: ["undead"] })) return true;
  } catch {}
  return (e.typeId.startsWith("minecraft:") && MORTOS.test(e.typeId)) || afinidadeDe(e).fraco.includes("sagrado");
};
/** encantamento do mesmo elemento que já está na arma: nível sobre o máximo (1 = o óleo não acrescenta dano) */
export function jaEncantado(it: ItemStack, el: Elemento): number {
  const PARES: Record<Elemento, [string, number][]> = { fogo: [["fire_aspect", 2], ["flame", 1]], gelo: [["impaling", 5]], sagrado: [["smite", 5]] };
  let parte = 0;
  try {
    const lista = it.getComponent("minecraft:enchantable")?.getEnchantments() ?? [];
    for (const [id, max] of PARES[el]) {
      const e = lista.find((x) => x.type.id.replace(/^minecraft:/, "") === id);
      if (e) parte = Math.max(parte, e.level / max);
    }
  } catch {}
  return Math.min(1, parte);
}
export function danoDoOleo(it: ItemStack, o: Oleo, alvo: Entity): number {
  if (o.el === "sagrado" && !mortoOuCorrompido(alvo)) return 0;
  const base = NUM.oleoDano[o.el][Math.max(0, Math.min(2, o.f - 1))];
  return base * (1 - jaEncantado(it, o.el));
}

const usouEm = new Map<string, number>();
function golpeComOleo(p: Player, alvo: Entity, it: ItemStack, k: string, o: Oleo) {
  // um golpe em área gasta um uso só
  if (usouEm.get(p.id) !== now()) {
    usouEm.set(p.id, now());
    o.golpes--;
    sujo = true;
    if (o.golpes === 5) aviso(p, "§7O óleo está acabando: 5 golpes.");
    if (o.golpes <= 0) {
      todos().delete(k);
      aviso(p, "§7O óleo da arma secou.");
      gravaOleos();
    }
  }
  system.run(() => {
    if (!alive(alvo) || !p.isValid) return;
    efeitoVisual(alvo.dimension, `pr_toque_${o.el}`, up(alvo.location, 0.9));
    if (!living(alvo)) return;
    if (o.el !== "sagrado") atinge(alvo, o.el, p, 0);
  });
}

// ================================ dano ================================
/** ácido: quem está corroído, até quando e quanto a mais leva */
const corroidos = new Map<string, { ate: number; mult: number }>();
const soltaPele = new Set<string>();

function aoFerir(ev: Parameters<(typeof hurtHooks)[number]>[0]) {
  const alvo = ev.hurtEntity;
  const fonte = ev.damageSource.damagingEntity;
  const causa = ev.damageSource.cause;
  const c = corroidos.get(alvo.id);
  if (c && now() < c.ate && causa !== EntityDamageCause.override) ev.damage *= c.mult;

  if (alvo.typeId === "minecraft:player") {
    const p = alvo as Player;
    const s = estados.get(p.id)?.s;
    if (causa === EntityDamageCause.fall && (ativo(p, "fendas:bruxa_sapo") || now() < (protegeQueda.get(p.id) ?? 0))) {
      ev.cancel = true;
      return;
    }
    const d = s && ativo(p, "fendas:bruxa_trocapele");
    if (d && fonte && d.alvo === especieDe(fonte) && !forte(fonte)) {
      ev.cancel = true;
      return;
    }
    if (s?.preco.pele && causa !== EntityDamageCause.override && causa !== EntityDamageCause.void && causa !== EntityDamageCause.selfDestruct) ev.damage *= NUM.trocapele.dor;
  }
  if (!fonte || fonte.typeId !== "minecraft:player" || fonte.id === alvo.id) return;
  const p = fonte as Player;
  // bater desfaz o disfarce (o preço continua)
  if (ativo(p, "fendas:bruxa_trocapele") && !soltaPele.has(p.id)) {
    soltaPele.add(p.id);
    system.run(() => {
      soltaPele.delete(p.id);
      const s = estadoDe(p);
      if (s.bruxa?.id !== "fendas:bruxa_trocapele") return;
      termina(p, s, "bruxa", "§7Você bateu, e a pele emprestada caiu.");
      grava(p, s);
    });
  }
  const golpe = causa === EntityDamageCause.entityAttack;
  const flecha = causa === EntityDamageCause.projectile && !!ev.damageSource.damagingProjectile;
  if (!golpe && !flecha) return;
  const it = naMao(p);
  const k = chaveDoOleo(it);
  const o = k ? todos().get(k) : undefined;
  if (!it || !k || !o || ARCOS.has(weaponKind(it)) !== flecha) return;
  let extra = danoDoOleo(it, o, alvo);
  if (extra > 0) {
    extra *= efeitoEm(alvo, [o.el as Tipo]).mult;
    if (alvo.typeId === "minecraft:player") extra *= PVP.fator;
    ev.damage += extra / vidaExtra(alvo);
  }
  golpeComOleo(p, alvo, it, k, o);
}

// ================================ frascos ================================
export type Frasco = "nevoa" | "acido" | "gelo";
interface Voo {
  p: Player;
  qual: Frasco;
  f: number;
  dim: Dimension;
  pos: Vector3;
  vel: Vector3;
  t: number;
  e?: Entity;
}
interface Zona {
  p: Player;
  qual: Frasco | "lodo";
  f: number;
  dim: Dimension;
  c: Vector3;
  raio: number;
  ate: number;
  t: number;
  e?: Entity;
}
export const voando: Voo[] = [];
export const zonas: Zona[] = [];

export function arremessa(p: Player, qual: Frasco, f: number) {
  const h = p.getHeadLocation();
  const d = p.getViewDirection();
  const v = NUM.arremesso.velocidade;
  const pos = { x: h.x + d.x * 0.6, y: h.y - 0.2 + d.y * 0.6, z: h.z + d.z * 0.6 };
  const vel = { x: d.x * v, y: d.y * v + 0.18, z: d.z * v };
  const e = efeitoVisual(p.dimension, `pr_voa_${qual}`, pos, 1, vel);
  inclinaVoo(e, vel);
  voando.push({ p, qual, f, dim: p.dimension, pos, vel, t: 0, e });
  playAct(p, "arte_arremesso");
  sound(p.dimension, "random.bow", p.location, 0.6, 0.55);
}

function passoVoo() {
  for (let i = voando.length - 1; i >= 0; i--) {
    const q = voando[i];
    let bate: Vector3 | undefined;
    try {
      const n = { x: q.pos.x + q.vel.x, y: q.pos.y + q.vel.y, z: q.pos.z + q.vel.z };
      const passo = Math.hypot(q.vel.x, q.vel.y, q.vel.z);
      const hit = passo > 0.01 ? q.dim.getBlockFromRay(q.pos, q.vel, { maxDistance: Math.max(1, passo), includeLiquidBlocks: true, includePassableBlocks: false }) : undefined;
      if (hit) {
        const l = hit.block.location;
        // só conta o bloco que este passo alcança
        if (Math.hypot(l.x + 0.5 - q.pos.x, l.y + 0.5 - q.pos.y, l.z + 0.5 - q.pos.z) <= passo + 0.9) bate = q.pos;
      }
      if (!bate && q.p.isValid) {
        const alvo = q.dim.getEntities({ location: n, maxDistance: 2.5 }).find((e) => e.id !== q.p.id && living(e) && isTarget(e, q.p) && distXZ(e.location, n) < 0.9 && n.y > e.location.y - 0.3 && n.y < e.location.y + 2.2);
        if (alvo) bate = n;
      }
      if (!bate) {
        q.pos = n;
        q.vel.y -= NUM.arremesso.queda;
        q.e?.isValid && q.e.teleport(n);
        inclinaVoo(q.e, q.vel);
        if (++q.t >= NUM.arremesso.limite) bate = n;
      }
    } catch (e) {
      log("frasco no ar", String(e));
      bate = q.pos; // saiu do mundo carregado
    }
    if (!bate) continue;
    voando.splice(i, 1);
    apaga(q.e);
    if (q.p.isValid) quebra(q.p, q.qual, q.f, q.dim, alturaDoChao(q.dim, bate));
  }
}

export function quebra(p: Player, qual: Frasco, f: number, dim: Dimension, c: Vector3) {
  const i = Math.max(0, Math.min(2, f - 1));
  const N = NUM[qual];
  const ticks = Math.round(N.ticks[i] * (qual === "gelo" ? 1 : fatorPressagio(p)));
  sound(dim, "random.glass", c, 0.9, qual === "acido" ? 0.7 : 1.1);
  sound(dim, qual === "acido" ? "random.fizz" : qual === "gelo" ? "random.glass" : "mob.evocation_illager.cast_spell", c, 0.6, qual === "gelo" ? 0.5 : 0.8);
  efeitoVisual(dim, "pr_quebra", c);
  try {
    zonas.push({ p, qual, f, dim, c, raio: N.raio, ate: now() + ticks, t: 0, e: efeitoVisual(dim, `pr_${qual}`, c, N.raio / 4) });
  } catch (e) {
    log("zona do frasco", String(e));
  }
  if (dim.getEntities({ location: c, maxDistance: N.raio + 6 }).some((e) => living(e) && ehChefe(e))) {
    const t = qual === "nevoa" ? "O chefe enxerga através da névoa." : qual === "acido" ? "A couraça do chefe quase não cede ao ácido." : "O chefe quase não sente o gelo.";
    aviso(p, `§c${t}`);
  }
}

const dentro = (z: { c: Vector3; raio: number }, e: Entity) => distXZ(e.location, z.c) <= z.raio && e.location.y > z.c.y - 1.5 && e.location.y < z.c.y + 2.5;

function passoZonas(cada: number) {
  for (let i = zonas.length - 1; i >= 0; i--) {
    const z = zonas[i];
    if (now() >= z.ate || !z.p.isValid) {
      apaga(z.e);
      zonas.splice(i, 1);
      continue;
    }
    z.t += cada;
    try {
      const alvos = enemiesNear(z.dim, z.c, z.raio + 1.5, z.p).filter((e) => living(e) && dentro(z, e) && !e.hasTag("fendas_missao"));
      if (z.qual === "nevoa") {
        for (const e of alvos) if (e.typeId === "minecraft:player") efeitoHostil(e, "blindness", 30, { showParticles: false });
      } else if (z.qual === "acido") {
        if (z.t % 20 >= cada) continue;
        const k = Math.max(0, Math.min(2, z.f - 1));
        for (const e of alvos) {
          const duro = forte(e);
          corroidos.set(e.id, { ate: now() + 40, mult: duro ? NUM.acido.couracaForte : NUM.acido.couraca });
          if (dealDamage(e, NUM.acido.dano[k] * fatorPressagio(z.p) * (duro ? 0.5 : 1), z.p, "magic", "arcano", true)) semEmpurrao(e);
          if (e.typeId !== "minecraft:player") addPostureExt(e, NUM.acido.postura[k] * (duro ? 0.5 : 1));
          efeitoVisual(z.dim, "pr_corroi", up(e.location, 0.8));
        }
      } else {
        for (const e of alvos) {
          if (z.qual === "gelo") atinge(e, "gelo", z.p, 0, { dura: 30 });
          efeitoHostil(e, "slowness", 30, { amplifier: forte(e) ? 0 : z.qual === "lodo" ? 2 : 1, showParticles: false });
        }
      }
    } catch (e) {
      log("zona", z.qual, String(e));
      apaga(z.e);
      zonas.splice(i, 1);
    }
  }
}

// ================================ enganos ================================
const naNevoa = (p: Player) => zonas.some((z) => z.qual === "nevoa" && z.dim.id === p.dimension.id && dentro(z, p));
const distraidoAntes = freios.distraido;
freios.distraido = (e) => !!distraidoAntes?.(e) || (!forte(e) && zonas.some((z) => z.qual === "nevoa" && z.dim.id === e.dimension.id && dentro(z, e)));
const naoVeAntes = freios.naoVe;
freios.naoVe = (p, e) => {
  if (naoVeAntes?.(p, e)) return true;
  if (forte(e)) return false;
  if (naNevoa(p)) return true;
  const d = ativo(p, "fendas:bruxa_trocapele");
  return !!d && d.alvo === especieDe(e);
};

// ================================ Sangue de Prata ================================
seguraMagia.push((p) => {
  const s = estados.get(p.id)?.s;
  const andando = conjuracaoTeste.conjurando.get(p.id) ?? conjuracaoTeste.vivas.get(p.id);
  if (!andando) return false;
  const q = prata.get(p.id);
  if (q) {
    if (q.obj === andando && now() < q.ate) return true;
    prata.delete(p.id);
  }
  if (!s || s.elixir?.id !== "fendas:elixir_prata") return false;
  prata.set(p.id, { obj: andando, ate: now() + NUM.prataJanela });
  s.elixir = undefined;
  system.run(() => {
    if (!p.isValid) return;
    grava(p, s);
    aviso(p, "§fA prata segurou a magia.");
    efeitoVisual(p.dimension, "pr_gole_elixir", p.location);
    sound(p.dimension, "random.anvil_land", p.location, 0.25, 2);
  });
  return true;
});

// ================================ Lágrima da Lua ================================
ajustes.push((p, _id, a) => {
  if (ativo(p, "fendas:bruxa_lua") && noite()) {
    a.mana *= NUM.lua.mana;
    a.poder *= NUM.lua.poder;
  } else if (estados.get(p.id)?.s.preco.cansaco) a.poder *= NUM.lua.cansacoPoder;
});
regenMana.push((p) => (ativo(p, "fendas:bruxa_lua") && noite() ? NUM.lua.volta : estados.get(p.id)?.s.preco.cansaco ? NUM.lua.cansacoVolta : 1));

// ================================ Olho de Coruja ================================
export const RECIPIENTES = ["minecraft:chest", "minecraft:trapped_chest", "minecraft:barrel"];
export interface Visto {
  id?: string;
  onde: Vector3;
  escondido: boolean;
  bau?: boolean;
}
const marca = (p: Player, qual: string, q: Vector3) => {
  try {
    p.spawnParticle(qual, q);
  } catch {}
};
/**
 * O que os olhos de coruja enxergam. De fora: figurantes e cenas de missão, marcas e bilhetes de história, moradores;
 * com uma missão em curso, também os baús (uma lição pode usar um deles).
 */
export function enxerga(p: Player): Visto[] {
  const dim = p.dimension;
  const h = p.getHeadLocation();
  const out: Visto[] = [];
  const tapado = (q: Vector3) => {
    const d = { x: q.x - h.x, y: q.y - h.y, z: q.z - h.z };
    const L = Math.hypot(d.x, d.y, d.z);
    if (L < 1.5) return false;
    try {
      const hit = dim.getBlockFromRay(h, d, { maxDistance: Math.max(1, L - 0.6), includeLiquidBlocks: false, includePassableBlocks: false });
      if (!hit) return false;
      const l = hit.block.location;
      return Math.hypot(l.x + 0.5 - h.x, l.y + 0.5 - h.y, l.z + 0.5 - h.z) < L - 0.9;
    } catch {
      return false;
    }
  };
  for (const e of dim.getEntities({ location: p.location, maxDistance: NUM.corujaRaio })) {
    if (!isEnemy(e) || !living(e) || e.hasTag("fendas_missao")) continue;
    const q = up(e.location, 1.2);
    out.push({ id: e.id, onde: q, escondido: !!e.getEffect("invisibility") || tapado(q) });
  }
  if (!missaoDe(p)) {
    try {
      const l = p.location;
      const x = Math.floor(l.x), y = Math.floor(l.y), z = Math.floor(l.z);
      const vol = new BlockVolume({ x: x - 10, y: y - 5, z: z - 10 }, { x: x + 10, y: y + 5, z: z + 10 });
      let n = 0;
      for (const b of dim.getBlocks(vol, { includeTypes: RECIPIENTES }, true).getBlockLocationIterator()) {
        const q = { x: b.x + 0.5, y: b.y + 0.7, z: b.z + 0.5 };
        out.push({ onde: q, escondido: tapado(q), bau: true });
        if (++n >= 12) break;
      }
    } catch (e) {
      log("coruja: baús", String(e));
    }
  }
  return out;
}
const vistos = new Map<string, Visto[]>();
function passoCoruja(p: Player, a: Ativo) {
  let lista = vistos.get(p.id);
  if (!lista || a.resta % 30 < 6) vistos.set(p.id, (lista = enxerga(p)));
  const h = p.getHeadLocation();
  for (const v of lista) {
    let q = v.onde;
    if (v.id) {
      const e = world.getEntity(v.id);
      if (!e?.isValid || !living(e)) continue;
      q = up(e.location, 1.2);
    }
    if (v.escondido) {
      // o que está atrás de parede aparece na superfície, na direção dele
      const d = { x: q.x - h.x, y: q.y - h.y, z: q.z - h.z };
      const L = Math.hypot(d.x, d.y, d.z) || 1;
      let ate = L;
      try {
        const hit = p.dimension.getBlockFromRay(h, d, { maxDistance: L, includeLiquidBlocks: false, includePassableBlocks: false });
        if (hit) {
          const l = hit.block.location;
          ate = Math.max(1.5, Math.hypot(l.x + 0.5 - h.x, l.y + 0.5 - h.y, l.z + 0.5 - h.z) - 0.9);
        }
      } catch {}
      if (ate < L) q = { x: h.x + (d.x / L) * ate, y: h.y + (d.y / L) * ate, z: h.z + (d.z / L) * ate };
    }
    marca(p, v.bau ? "fendas:pr_olho_bau" : "fendas:pr_olho", q);
  }
  const n = lista.filter((v) => !v.bau && v.escondido).length;
  if (a.resta % 20 < 6) aviso(p, `§6Coruja: §f${lista.filter((v) => !v.bau).length}§7 inimigos (${n} escondidos), §f${lista.filter((v) => v.bau).length}§7 baús`);
}

// ================================ passo do jogador ================================
const PASSO = 5;
function passoJogador(p: Player) {
  const m = naMao(p);
  if (m && aceitaOleo(m)) ultimaArma.set(p.id, p.selectedSlotIndex);
  const s = estadoDe(p);
  if (!living(p)) return;
  let mudou = false;
  for (const qual of ["elixir", "bruxa"] as const) {
    const a = s[qual];
    if (!a) continue;
    mudou = true;
    a.resta -= PASSO;
    if (a.id === "fendas:elixir_coruja") passoCoruja(p, a);
    if (a.id === "fendas:bruxa_trocapele" && !a.alvo) a.alvo = especiePerto(p);
    if (a.id === "fendas:bruxa_lua" && !noite()) a.resta = 0;
    if (a.resta <= 0) termina(p, s, qual);
  }
  for (const k of ["pele", "pernas", "cansaco"] as const) {
    const v = s.preco[k];
    if (v === undefined) continue;
    mudou = true;
    s.preco[k] = v - PASSO > 0 ? v - PASSO : undefined;
  }
  if (mudou) grava(p, s);
}

/** Beijo do Sapo: acompanha a queda e deixa o lodo onde ela acaba */
function passoSapo(p: Player) {
  if (!ativo(p, "fendas:bruxa_sapo")) return void quedas.delete(p.id);
  const y = p.location.y;
  if (!p.isOnGround) return void quedas.set(p.id, Math.max(y, quedas.get(p.id) ?? y));
  const topo = quedas.get(p.id);
  quedas.delete(p.id);
  if (topo === undefined || topo - y < 1.8) return;
  if (zonas.some((z) => z.qual === "lodo" && z.p.id === p.id && z.ate - now() > NUM.sapo.lodo - 40)) return;
  const c = alturaDoChao(p.dimension, { x: p.location.x, y: y - 0.1, z: p.location.z });
  zonas.push({ p, qual: "lodo", f: 1, dim: p.dimension, c, raio: 3, ate: now() + NUM.sapo.lodo, t: 0, e: efeitoVisual(p.dimension, "pr_lodo", c, 0.75) });
  sound(p.dimension, "mob.slime.big", p.location, 0.9, 0.8);
}

/** morte: acaba tudo, inclusive o preço (morrer já custou) */
export function limpa(p: Player) {
  estados.delete(p.id);
  prata.delete(p.id);
  quedas.delete(p.id);
  protegeQueda.delete(p.id);
  vistos.delete(p.id);
  try {
    p.setDynamicProperty(PROP, undefined);
  } catch {}
}
function esquece(id: string) {
  estados.delete(id);
  prata.delete(id);
  quedas.delete(id);
  protegeQueda.delete(id);
  vistos.delete(id);
  ultimaArma.delete(id);
  usouEm.delete(id);
}

/** quem voltou (ou o servidor reiniciou) recupera os efeitos do jogo que os preparos usam */
function retoma(p: Player) {
  estados.delete(p.id);
  const s = estadoDe(p);
  if (s.bruxa?.id === "fendas:bruxa_sapo") p.addEffect("jump_boost", s.bruxa.resta, { amplifier: 3, showParticles: false });
  if (s.preco.pernas) p.addEffect("slowness", s.preco.pernas, { amplifier: 1, showParticles: false });
  else if (s.preco.cansaco) p.addEffect("slowness", s.preco.cansaco, { amplifier: 0, showParticles: false });
}

function arruma(p: Player) {
  const c = p.getComponent("minecraft:inventory")?.container;
  if (!c) return;
  for (let i = 0; i < c.size; i++) {
    const it = c.getItem(i);
    if (it && PREFIXO.has(it.typeId) && descreve(it)) c.setItem(i, it);
  }
}

// ================================ uso dos itens ================================
/** o que o item faz quando o gesto termina (beber, untar) ou no clique (arremessar) */
export function usa(p: Player, id: string, it: ItemStack): boolean {
  const t = tipoDe(id);
  const f = forcaDoItem(it);
  if (t === "oleo") return passaOleo(p, id, f);
  if (t === "frasco") {
    if (!gasta(p, id)) return false;
    arremessa(p, id.replace("fendas:frasco_", "") as Frasco, f);
    return true;
  }
  if (t) bebe(p, id, f);
  return !!t;
}
function devolve(p: Player, it: ItemStack) {
  if (p.getGameMode() === GameMode.Creative) return;
  const um = it.clone();
  um.amount = 1;
  const resto = p.getComponent("minecraft:inventory")?.container?.addItem(um);
  if (resto) p.dimension.spawnItem(resto, p.location);
}
export function terminouDeUsar(p: Player, it: ItemStack) {
  const id = it.typeId;
  if (!living(p)) return;
  try {
    const nao = recusa(p, id);
    if (nao) {
      msg(p, nao);
      devolve(p, it);
    } else if (!usa(p, id, it)) devolve(p, it);
  } catch (e) {
    log("preparo:", id, String(e), (e as Error)?.stack ?? "");
    msg(p, "§cO preparo não fez efeito. Ele voltou para a mochila.");
    devolve(p, it);
  }
}

let ligado = false;
export function startPreparos() {
  if (ligado) return;
  ligado = true;
  hurtHooks.push(aoFerir);
  auraDoOleo.f = (_p, item) => oleoDe(item)?.el;
  world.beforeEvents.itemUse.subscribe((ev) => {
    const p = ev.source, id = ev.itemStack.typeId;
    if (!PREFIXO.has(id)) return;
    const nao = recusa(p, id);
    if (!nao) return;
    ev.cancel = true;
    system.run(() => p.isValid && aviso(p, nao));
  });
  world.afterEvents.itemUse.subscribe((ev) => {
    const p = ev.source, it = ev.itemStack;
    if (it && tipoDe(it.typeId) === "frasco" && living(p) && !recusa(p, it.typeId)) usa(p, it.typeId, it);
  });
  world.afterEvents.itemCompleteUse.subscribe((ev) => {
    if (PREFIXO.has(ev.itemStack.typeId)) terminouDeUsar(ev.source, ev.itemStack);
  });
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    if (ev.itemStack?.typeId !== "fendas:borra") return;
    const g = ev.block.permutation.getState("growth" as never) as unknown;
    if (typeof g !== "number" || g >= 7) return;
    ev.cancel = true;
    if (!ev.isFirstEvent) return;
    const p = ev.player, onde = { ...ev.block.location };
    system.run(() => p.isValid && aduba(p, onde));
  });
  system.runInterval(() => {
    passoVoo();
    if (now() % 2 === 0) for (const p of world.getAllPlayers()) passoSapo(p);
  }, 1);
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      try {
        passoJogador(p);
      } catch (e) {
        log("preparos: passo", String(e));
      }
    }
    passoZonas(PASSO);
  }, PASSO);
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) arruma(p);
    for (const [id, c] of corroidos) if (now() >= c.ate) corroidos.delete(id);
  }, 40);
  system.runInterval(() => {
    // o óleo seca com o tempo mesmo guardado
    for (const [k, o] of todos()) {
      o.resta -= 100;
      sujo = true;
      if (o.resta <= 0) todos().delete(k);
    }
    gravaOleos();
  }, 100);
  world.afterEvents.playerSpawn.subscribe((ev) => {
    if (ev.initialSpawn) retoma(ev.player);
  });
  world.afterEvents.entityDie.subscribe((ev) => {
    if (ev.deadEntity.typeId === "minecraft:player") limpa(ev.deadEntity as Player);
    else corroidos.delete(ev.deadEntity.id);
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => {
    vistos.delete(ev.player.id);
    quedas.delete(ev.player.id);
  });
  world.afterEvents.playerLeave.subscribe((ev) => esquece(ev.playerId));
  for (const p of world.getAllPlayers()) retoma(p);
}

// ================================ teste ================================
/** todos os preparos na mochila (um de cada), para /fendas:teste */
export function kitPreparos(p: Player, forca = 1) {
  const c = p.getComponent("minecraft:inventory")!.container;
  for (const q of PREPAROS) {
    try {
      const it = new ItemStack(q.id, 1);
      if (forca > 1) it.setDynamicProperty(FORCA_ITEM, forca);
      descreve(it);
      const resto = c.addItem(it);
      if (resto) p.dimension.spawnItem(resto, p.location);
    } catch (e) {
      log("preparo sem item", q.id, String(e));
    }
  }
  msg(p, `§ePreparos entregues (força ${"I".repeat(forca)}). §7Segure e use; o óleo vai na última arma empunhada.`);
}

export const preparosTeste = {
  estados,
  corroidos,
  todos,
  passoZonas,
  zera(p: Player) {
    limpa(p);
    for (const z of zonas) apaga(z.e);
    zonas.length = 0;
    voando.length = 0;
    corroidos.clear();
  },
};
