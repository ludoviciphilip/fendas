/**
 * Familiares conquistados no mundo: um por jogador ao lado, cada um com um papel para o grupo.
 *
 * Caído, ele volta: chamar de novo prende parte da mana máxima até descansar. Preferimos isso a cobrar mana na
 * hora, que volta sozinha em meio minuto e não pesaria; o teto garante que ninguém fica sem magia.
 */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { atRestPlace, semRequisito } from "../build/memory";
import { hurtHooks } from "../combat/combat";
import { custoPossivel, getRT, maxMp, maxSt, total } from "../combat/state";
import { getData, markDirty } from "../core/data";
import { semHabilidade, RGBA, add, alive, basisFromYaw, dealDamage, distXZ, fx, health, isOverworld, living, log, msg, mul, now, rand, sound, up, vidaNoGolpe } from "../core/util";
import { spawnMob } from "../realm/mobs";
import { conversa } from "../ui/dialogo";
import { paginaFamiliares } from "../ui/gancho_familiares";
import { Janela } from "../ui/janela";
import { viraDiaDosMortos } from "./reacao_mortos";
import { Ave, novaAve, pensaPassaro, startPassaro, tiraDoOmbro } from "./passaro";
import { MARCA, TIPOS_FAMILIAR, chaoEm, estado, feridoHaPouco, ganchosInimigo, golpeNoCompanheiro, golpesDePerto, golpesEm, inimigoDeCompanheiro, iscas, nasce, noChao, passo, provoca, some, startSeguidores, tomba } from "./seguidores";
import { raioBloco } from "../core/raio";

export type Familiar = "lobo" | "lume" | "vigia" | "gralha" | "passaro";
export interface DefFamiliar {
  nome: string;
  tipo: (typeof TIPOS_FAMILIAR)[number];
  cor: RGBA;
  /** altura de voo acima dos pés do dono; 0 = anda */
  voa: number;
  papel: string;
  /** o que se ouve antes de conquistar: pista, não ordem */
  boato: string;
  /** nome que flutua sobre ele enquanto é selvagem */
  selvagem: string;
  /** uma linha de história, na ficha; e a imagem do botão */
  lore?: string;
  icone?: string;
}
export const FAMILIARES: Record<Familiar, DefFamiliar> = {
  lobo: {
    nome: "Cria da Penumbra",
    tipo: "fendas:fam_lobo",
    cor: [0.62, 0.42, 0.95, 1],
    voa: 0,
    papel: "Morde o que você enfrenta. Perto dela, o fôlego do grupo volta mais depressa.",
    boato: "Nas noites de mata fechada, alguém ouve um filhote chorando sozinho. A alcateia não volta para buscar.",
    selvagem: "§dFilhote ferido",
  },
  lume: {
    nome: "Lume do Orvalho",
    tipo: "fendas:fam_lume",
    cor: [0.55, 1, 0.8, 1],
    voa: 1.6,
    papel: "Não luta. Fecha devagar as feridas do grupo.",
    boato: "Entre as flores, à noite, uma luz miúda procura quem a acompanhe. Ela se apaga diante de violência.",
    selvagem: "§aLuz perdida",
  },
  vigia: {
    nome: "Pequeno Vigia",
    tipo: "fendas:fam_vigia",
    cor: [0.35, 0.85, 1, 1],
    voa: 0,
    papel: "Fica entre você e o perigo, empurra quem chega perto e o grupo sofre menos dano.",
    boato: "No fundo das cavernas e nas terras de pedra, um guarda pequeno ficou parado, partido. Ainda pisca.",
    selvagem: "§bVigia partido",
  },
  gralha: {
    nome: "Gralha do Vento",
    tipo: "fendas:fam_gralha",
    cor: [0.8, 0.93, 1, 1],
    voa: 2.4,
    papel: "Olha de cima: marca os monstros ao redor e o grupo anda mais leve fora de luta.",
    boato: "Lá no alto, onde o vento não descansa, pousa uma ave que foge de qualquer pressa.",
    selvagem: "§fAve arisca",
  },
  // não se acha no mundo: vem de um pedido de Zulmira (quests/passaro_missao.ts)
  passaro: {
    nome: "Trinco",
    tipo: "fendas:fam_passaro",
    cor: [0.95, 0.75, 0.25, 1],
    voa: 1.6,
    papel: "Vai pousado no seu ombro. Bica quem você enfrenta, distrai o inimigo e grasna para o que se esconde.",
    boato: "Na Casa Torta há uma ave que não devolve o que pega.",
    selvagem: "§7Corvo de chapéu",
    lore: "Abre o que quer, e amarrou a chave na própria pata para ninguém mais abrir.",
    icone: "textures/ui/fendas/ret_trin",
  },
};
export const IDS = Object.keys(FAMILIARES) as Familiar[];
const NOME_DO_TIPO = new Map<string, Familiar>(IDS.map((k) => [FAMILIARES[k].tipo, k]));

export const REGRA = {
  req: { fe: 8, int: 4 },
  mana: 20,
  /** fração presa a cada volta de um caído, e o teto */
  presa: 0.15,
  teto: 0.45,
  espera: 30000,
  alcance: 24,
  mordida: 24,
};
export const CONQUISTA = { cobre: 4, cristal: 1, vigilia: 600, paciencia: 300, passos: 3 };
const CARNE = new Set(["beef", "cooked_beef", "porkchop", "cooked_porkchop", "mutton", "cooked_mutton", "chicken", "cooked_chicken", "rabbit", "cooked_rabbit"].map((i) => "minecraft:" + i));

const ficha = (p: Player) => (getData(p).familiares ??= { meus: [], caidos: {}, presa: 0 });
export const tem = (p: Player, k: Familiar) => !!getData(p).familiares?.meus.includes(k);

/** força do bônus: Fé ou Presságio (o maior) manda, Intelecto ajuda um pouco */
export function potenciaDe(p: Player): number {
  const d = getData(p);
  return Math.min(1.6, 1 + 0.02 * Math.max(0, Math.max(total(d, "fe"), total(d, "pre")) - 10) + 0.01 * Math.max(0, total(d, "int") - 5));
}

export function conquista(p: Player, k: Familiar) {
  const f = ficha(p);
  if (f.meus.includes(k)) return;
  f.meus.push(k);
  markDirty(p);
  msg(p, `§d${FAMILIARES[k].nome} agora segue você. §7${FAMILIARES[k].papel} Chame em Diário, Habilidades e Memória, Familiares.`);
  sound(p.dimension, "random.levelup", p.location, 0.6, 1.6);
}

// ======================= ao lado do dono =======================
interface Ativo {
  /** o Trinco pousado não tem entidade: é desenhado no dono */
  e?: Entity;
  ave?: Ave;
  k: Familiar;
  p: Player;
  golpe: number;
  /** até quando toca o `act`, parado no lugar */
  gesto: number;
  /** gralha: onde o dono foi visto, desde quando está quieto e onde ela pousa */
  visto?: Vector3;
  quieto?: number;
  poleiro?: Vector3;
}
const ativos = new Map<string, Ativo>();

function junto(p: Player, k: Familiar): Vector3 {
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  // ao lado e um pouco atrás: nunca na frente da mira
  const q = add(p.location, add(mul(fwd, -1), mul(right, -1.6)));
  if (FAMILIARES[k].voa) return { ...q, y: p.location.y + FAMILIARES[k].voa };
  const chao = chaoEm(p.dimension, q.x, p.location.y, q.z);
  // sem lugar firme ao lado (encosta alta, beira): fica onde o dono está, nunca dentro do morro
  return chao === undefined ? { ...p.location } : { ...q, y: chao };
}

function poe(p: Player, k: Familiar): boolean {
  recolhe(p.id);
  if (k === "passaro") {
    const a: Ativo = { k, p, golpe: 0, gesto: 0, ave: novaAve() };
    ativos.set(p.id, a);
    pensaPassaro(a, potenciaDe(p));
    return true;
  }
  const e = nasce(p.dimension, FAMILIARES[k].tipo, junto(p, k));
  if (!e) return false;
  e.nameTag = `§7${FAMILIARES[k].nome}`;
  ativos.set(p.id, { e, k, p, golpe: 0, gesto: 0 });
  if (k === "lobo" || k === "vigia") iscas.set(e.id, e);
  if (k === "gralha") estado(e, 1); // nasce no ar: asas abertas
  fx(p.dimension, "fendas:spiral", e.location, { color: FAMILIARES[k].cor, radius: 0.7, count: 14, speed: 1.4 });
  return true;
}
function recolhe(dono: string) {
  const a = ativos.get(dono);
  if (!a) return;
  ativos.delete(dono);
  if (a.ave && a.p.isValid) tiraDoOmbro(a.p);
  some(a.e);
}

/** undefined = pode; senão, o motivo em texto de jogador */
export function impedimento(p: Player, k: Familiar): string | undefined {
  const d = getData(p);
  if (!tem(p, k)) return "Ele ainda não segue você.";
  // o Presságio vale no lugar da Fé ou do Intelecto
  // Trinco é prêmio de missão: quem o conquistou chama sem atributo nenhum (decisão do Luis, 28/12)
  if (k !== "passaro" && !semRequisito.has(p.id) && (Math.max(total(d, "fe"), total(d, "pre")) < REGRA.req.fe || Math.max(total(d, "int"), total(d, "pre")) < REGRA.req.int)) return `Pede Fé ${REGRA.req.fe} e Intelecto ${REGRA.req.int}, ou Presságio ${REGRA.req.fe}.`;
  const resta = (d.familiares!.caidos[k] ?? 0) - Date.now();
  if (resta > 0) return `Ainda se recompõe: espere ${Math.ceil(resta / 1000)} segundos.`;
  if (getRT(p).mp < custoPossivel(getData(p), REGRA.mana)) return "Falta mana para chamar.";
  return undefined;
}

export function chamar(p: Player, k: Familiar): boolean {
  const nao = impedimento(p, k);
  if (nao) {
    msg(p, `§c${nao}`);
    return false;
  }
  const f = ficha(p);
  if (!poe(p, k)) return false;
  const r = getRT(p);
  r.mp -= custoPossivel(getData(p), REGRA.mana);
  if (f.caidos[k] !== undefined) {
    delete f.caidos[k];
    f.presa = Math.min(REGRA.teto, f.presa + REGRA.presa);
    r.mp = Math.min(r.mp, maxMp(getData(p)));
    msg(p, `§b${FAMILIARES[k].nome} voltou, e levou um pedaço da sua mana máxima (${Math.round(f.presa * 100)}% presos até você descansar).`);
  } else msg(p, `§7${FAMILIARES[k].nome} veio.`);
  f.ativo = k;
  markDirty(p);
  return true;
}

export function dispensar(p: Player): boolean {
  const f = getData(p).familiares;
  if (!f?.ativo) return false;
  msg(p, `§7${FAMILIARES[f.ativo as Familiar]?.nome ?? "O familiar"} se recolheu.`);
  delete f.ativo;
  markDirty(p);
  recolhe(p.id);
  return true;
}

export function cai(p: Player) {
  const a = ativos.get(p.id);
  if (!a) return;
  const f = ficha(p);
  const onde = alive(a.e) ? a.e.location : p.location;
  fx(p.dimension, "fendas:smoke", up(onde, 0.5), { color: FAMILIARES[a.k].cor, count: 10, radius: 0.4, size: 0.4, speed: 0.6 });
  sound(p.dimension, "random.orb", onde, 0.6, 0.5);
  ativos.delete(p.id);
  if (a.ave) tiraDoOmbro(p);
  if (a.e) tomba(a.e);
  delete f.ativo;
  f.caidos[a.k] = Date.now() + REGRA.espera;
  markDirty(p);
  msg(p, `§c${FAMILIARES[a.k].nome} caiu. §7Dá para chamar de volta, mas parte da sua mana máxima fica presa até você descansar.`);
}

/** dormir, ou um tempo em paz perto de uma cama ou no Santuário, devolve a mana presa */
export function descansa(p: Player): boolean {
  const f = getData(p).familiares;
  if (!f?.presa) return false;
  if (!p.isSleeping && (now() - getRT(p).lastCombat < 200 || !atRestPlace(p))) return false;
  f.presa = 0;
  markDirty(p);
  msg(p, "§bVocê descansou. Sua mana máxima voltou inteira.");
  return true;
}

function inimigosPerto(dim: Dimension, c: Vector3, r: number): Entity[] {
  return dim.getEntities({ location: c, maxDistance: r }).filter((e) => inimigoDeCompanheiro(e) && living(e));
}

function pensa(a: Ativo) {
  const { p, k } = a;
  const d = FAMILIARES[k];
  if (k === "passaro") return pensaPassaro(a, potenciaDe(p));
  if (!alive(a.e) || a.e.dimension.id !== p.dimension.id) return void poe(p, k);
  const e = a.e;
  if (distXZ(e.location, p.location) > 18 || Math.abs(e.location.y - p.location.y) > 12) return void e.tryTeleport(junto(p, k));
  if (now() < a.gesto) return;
  if (k === "gralha") return voaOuPousa(a);
  if (k === "lobo") {
    const alvo = inimigosPerto(p.dimension, p.location, 9)
      .filter((e) => now() - getRT(p).lastCombat < 100 || distXZ(e.location, p.location) < 4)
      .sort((x, y) => distXZ(x.location, e.location) - distXZ(y.location, e.location))[0];
    if (alvo) {
      // ataca pelo flanco, fora da linha entre o dono e o alvo
      const dx = alvo.location.x - p.location.x,
        dz = alvo.location.z - p.location.z,
        l = Math.hypot(dx, dz) || 1;
      const flanco = { x: alvo.location.x - (dz / l) * 1.2, y: alvo.location.y, z: alvo.location.z + (dx / l) * 1.2 };
      if (distXZ(e.location, alvo.location) <= 1.9) {
        if (now() >= a.golpe) {
          a.golpe = now() + REGRA.mordida;
          estado(e, 2);
          semHabilidade(() => dealDamage(alvo, 3 * potenciaDe(p), p, "magic", "arcano"));
          provoca(alvo, e);
          sound(p.dimension, "mob.wolf.growl", e.location, 0.35, 1.5);
        } else if (now() > a.golpe - REGRA.mordida + 10) estado(e, 0);
        return;
      }
      if (passo(e, flanco, 0.55, false, 0.5)) return;
    }
  }
  let casa = junto(p, k);
  if (k === "vigia") {
    // guarda: posta-se do lado do inimigo mais próximo
    const perigo = inimigosPerto(p.dimension, p.location, 8).sort((x, y) => distXZ(x.location, p.location) - distXZ(y.location, p.location))[0];
    if (perigo) {
      const dx = perigo.location.x - p.location.x,
        dz = perigo.location.z - p.location.z,
        l = Math.hypot(dx, dz) || 1;
      const { right } = basisFromYaw(p.getRotation().y);
      const q = { x: p.location.x + (dx / l) * 1.6 - right.x, y: p.location.y, z: p.location.z + (dz / l) * 1.6 - right.z };
      const chao = chaoEm(p.dimension, q.x, q.y, q.z);
      if (chao !== undefined) casa = { ...q, y: chao };
      if (distXZ(e.location, perigo.location) < 2.2 && now() >= a.golpe) {
        a.golpe = now() + 60;
        estado(e, 2);
        try {
          perigo.applyKnockback({ x: (dx / l) * 1.1, z: (dz / l) * 1.1 }, 0.25);
        } catch {} // chefes não aceitam empurrão
        sound(p.dimension, "mob.irongolem.hit", e.location, 0.4, 1.8);
        provoca(perigo, e);
        return;
      }
      if (now() < a.golpe - 50) return;
    }
  }
  if (!passo(e, casa, distXZ(e.location, p.location) > 6 ? 0.7 : 0.35, d.voa > 0, 0.7)) e.tryTeleport(casa);
}

/** quanto o dono fica quieto antes de a gralha pousar */
const POUSA = 40;
const BRIGA = 100;
/** quando cada dono feriu ou foi ferido por alguém. Lançar magia não conta: a ave não descia durante os treinos */
const brigas = new Map<string, number>();

/** só o monstro que está mesmo em cima deles: golpeando, ou perto e à vista. Caverna embaixo e muro no meio não contam */
function persegue(e: Entity, p: Player, meu: Entity): boolean {
  if (ganchosInimigo.atacando?.(e, [p.id, meu.id])) return true;
  const l = p.location;
  if (distXZ(e.location, l) > 5 || Math.abs(e.location.y - l.y) > 3) return false;
  const de = up(e.location, 1.2),
    ate = up(l, 1.4);
  const v = { x: ate.x - de.x, y: ate.y - de.y, z: ate.z - de.z };
  const n = Math.hypot(v.x, v.y, v.z);
  return n < 1 || !raioBloco(p.dimension, de, v, n, { includePassableBlocks: false });
}

/** um lugar no chão, ao lado do dono; o dos pés dele é o último recurso */
function ondePousa(p: Player): Vector3 | undefined {
  if (!p.isOnGround) return undefined;
  const l = p.location;
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  for (const q of [junto(p, "gralha"), add(l, mul(right, 1.6)), add(l, mul(fwd, -1.4)), l]) {
    const chao = chaoEm(p.dimension, q.x, l.y, q.z);
    if (chao !== undefined && Math.abs(chao - l.y) <= 2) return { x: q.x, y: chao, z: q.z };
  }
  return undefined;
}

/**
 * A gralha pousa de asas fechadas (estado 0) quando o dono para e não há perigo; no ar, mesmo sem sair do lugar,
 * fica no estado 1. Em luta continua no alto, onde nada a alcança.
 */
function voaOuPousa(a: Ativo) {
  const { p } = a;
  const e = a.e!;
  const l = p.location;
  const v = a.visto;
  const mexeu = !v || Math.hypot(l.x - v.x, l.y - v.y, l.z - v.z) > 0.1;
  if (mexeu || now() - (brigas.get(p.id) ?? -BRIGA) < BRIGA || inimigosPerto(p.dimension, l, 8).some((i) => persegue(i, p, e))) {
    a.visto = { ...l };
    a.quieto = now();
    a.poleiro = undefined;
  } else {
    const c = a.poleiro;
    if (c && chaoEm(p.dimension, c.x, c.y, c.z) !== c.y) a.poleiro = undefined; // tiraram o apoio
    // o lugar fica fixo até o dono andar: virar a câmera não a faz levantar voo
    if (!a.poleiro && now() - a.quieto! >= POUSA) a.poleiro = ondePousa(p);
  }
  const casa = a.poleiro ?? junto(p, "gralha");
  const vel = distXZ(e.location, l) > 6 ? 0.7 : 0.35;
  if (!passo(e, casa, vel, true, a.poleiro ? 0.05 : 0.7, a.poleiro ? 0 : 1)) e.tryTeleport(casa);
}

/** monstros do jogo e chefes ferem quem encostam (os outros golpeiam de verdade); em paz, a vida volta */
export function desgasta(p: Player) {
  const a = ativos.get(p.id);
  if (!a || !alive(a.e)) return;
  golpesDePerto(a.e);
  const h = health(a.e);
  if (h && !feridoHaPouco(a.e) && h.currentValue > 0 && h.currentValue < h.effectiveMax) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.05));
}

const alcanca = (a: Ativo, q: Player) => a.p.isValid && alive(a.e) && a.p.dimension.id === q.dimension.id && distXZ(a.p.location, q.location) <= REGRA.alcance;

/** toca o `act` (0,75 s) dos familiares `k` que alcançam `q` */
function gesticula(k: Familiar, q: Player) {
  for (const a of ativos.values())
    if (a.k === k && alcanca(a, q)) {
      a.gesto = now() + 15;
      estado(a.e!, 2);
    }
}

/** quem recebe o bônus de cada familiar, com a força do dono mais forte (não somam dois iguais) */
function bonusDe(q: Player): Map<Familiar, number> {
  const out = new Map<Familiar, number>();
  for (const a of ativos.values()) {
    if (!alcanca(a, q)) continue;
    out.set(a.k, Math.max(out.get(a.k) ?? 0, potenciaDe(a.p)));
  }
  return out;
}

/** uma vez por segundo; `voltas` conta os segundos (cura a cada quatro) */
export function aplicaBonus(q: Player, voltas: number) {
  if (!living(q)) return;
  const b = bonusDe(q);
  const f = b.get("lobo");
  if (f) {
    const r = getRT(q);
    r.st = Math.min(maxSt(getData(q)), r.st + 4 * f);
  }
  const c = b.get("lume");
  if (c && voltas % 4 === 0) {
    const h = health(q);
    if (h && h.currentValue < h.effectiveMax) {
      h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.02 * c));
      gesticula("lume", q);
      fx(q.dimension, "fendas:mote", up(q.location, 1), { color: FAMILIARES.lume.cor, count: 5, speed: 0.6, size: 0.09 });
    }
  }
  if (b.has("gralha")) {
    if (now() - getRT(q).lastCombat > 160) q.addEffect("speed", 60, { amplifier: 0, showParticles: false });
    if (voltas % 3 === 0) {
      const vistos = inimigosPerto(q.dimension, q.location, 20).slice(0, 6);
      if (vistos.length) gesticula("gralha", q);
      for (const e of vistos) q.spawnParticle("minecraft:villager_angry", up(e.location, 2.4));
    }
  }
}

// ======================= no mundo, antes de seguir alguém =======================
export interface Selvagem {
  k: Familiar;
  e: Entity;
  casa: Vector3;
  ate: number;
  /** quem está no meio da conquista */
  quem?: Player;
  fase: "livre" | "cerco" | "guia" | "vigilia" | "pronto";
  t: number;
  inimigos?: Entity[];
  rota?: Vector3[];
  antes?: Vector3;
}
const selvagens = new Map<Familiar, Selvagem>();

export function aparece(k: Familiar, dim: Dimension, onde: Vector3): Selvagem | undefined {
  solta(k);
  const e = nasce(dim, FAMILIARES[k].tipo, onde);
  if (!e) return undefined;
  e.nameTag = FAMILIARES[k].selvagem;
  const s: Selvagem = { k, e, casa: { ...onde }, ate: now() + 12000, fase: "livre", t: 0 };
  selvagens.set(k, s);
  return s;
}
export function solta(k: Familiar) {
  const s = selvagens.get(k);
  if (!s) return;
  selvagens.delete(k);
  for (const i of s.inimigos ?? []) if (alive(i)) i.remove();
  some(s.e);
}

/** tira `n` itens do id da mochila; devolve quantos tirou */
function gasta(p: Player, id: string, n: number): number {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return 0;
  let tirou = 0;
  for (let i = 0; i < inv.size && tirou < n; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== id) continue;
    const q = Math.min(it.amount, n - tirou);
    tirou += q;
    if (it.amount > q) {
      it.amount -= q;
      inv.setItem(i, it);
    } else inv.setItem(i, undefined);
  }
  return tirou;
}

function acompanha(s: Selvagem, p: Player) {
  conquista(p, s.k);
  solta(s.k);
}

/** o jogador tocou num familiar selvagem */
export function interage(p: Player, s: Selvagem) {
  if (!alive(s.e) || !living(p)) return;
  if (tem(p, s.k)) return msg(p, "§7Ele olha para você e para o seu companheiro, e não precisa de mais nada.");
  if (s.quem && s.quem.isValid && s.quem.id !== p.id) return msg(p, "§7Ele já está atento a outra pessoa.");
  const dim = s.e.dimension;
  switch (s.k) {
    case "lobo": {
      if (s.fase === "livre") {
        s.quem = p;
        s.fase = "cerco";
        s.t = 0;
        s.inimigos = [];
        for (let i = 0; i < 3; i++) {
          const a = (i / 3) * Math.PI * 2;
          const q = { x: s.casa.x + Math.cos(a) * 9, y: s.casa.y, z: s.casa.z + Math.sin(a) * 9 };
          q.y = chaoEm(dim, q.x, s.casa.y, q.z) ?? s.casa.y;
          const i2 = spawnMob(dim, i ? "bandido_raso" : "bandido_arqueiro", q, { tag: "fendas_patrol" });
          if (i2) s.inimigos.push(i2);
        }
        sound(dim, "mob.wolf.whine", s.e.location, 1, 1.4);
        return msg(p, "§cO filhote se encolhe: os caçadores que o feriram voltaram. §7Não deixe que cheguem a ele.");
      }
      if (s.fase === "cerco") return msg(p, "§7Ainda há quem o cace.");
      const mao = p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
      if (!mao || !CARNE.has(mao.typeId)) return msg(p, "§7Ele fareja suas mãos. Está com fome.");
      gasta(p, mao.typeId, 1);
      return acompanha(s, p);
    }
    case "lume": {
      if (s.fase === "pronto") return acompanha(s, p);
      if (s.fase === "guia") return msg(p, "§7A luz segue em frente. Vá atrás, sem ferir nada.");
      s.quem = p;
      s.fase = "guia";
      s.t = 0;
      s.rota = [];
      let de = s.e.location;
      let rumo = rand.next() * Math.PI * 2;
      for (let i = 0; i < CONQUISTA.passos; i++) {
        rumo += (rand.next() - 0.5) * 1.6;
        const q = { x: de.x + Math.cos(rumo) * 13, y: de.y, z: de.z + Math.sin(rumo) * 13 };
        const chao = chaoEm(dim, q.x, de.y, q.z);
        if (chao !== undefined) q.y = chao + 1.4;
        s.rota.push(q);
        de = q;
      }
      return msg(p, "§aA luz pisca três vezes e sai devagar. §7Acompanhe, e não fira nada no caminho.");
    }
    case "vigia": {
      if (s.fase === "pronto") return acompanha(s, p);
      if (s.fase === "vigilia") return msg(p, "§7As juntas estão se acertando. Fique por perto.");
      const f = ficha(p);
      const feito = (f.feito ??= {});
      feito.cobre = (feito.cobre ?? 0) + gasta(p, "minecraft:copper_ingot", CONQUISTA.cobre - (feito.cobre ?? 0));
      feito.cristal = (feito.cristal ?? 0) + gasta(p, "minecraft:amethyst_shard", CONQUISTA.cristal - (feito.cristal ?? 0));
      markDirty(p);
      const falta: string[] = [];
      if (feito.cobre < CONQUISTA.cobre) falta.push(`${CONQUISTA.cobre - feito.cobre} de cobre em lingote`);
      if (feito.cristal < CONQUISTA.cristal) falta.push("um fragmento de ametista para o peito");
      if (falta.length) return msg(p, `§b"Juntas partidas. Falta: ${falta.join(" e ")}."`);
      s.quem = p;
      s.fase = "vigilia";
      s.t = 0;
      sound(dim, "random.anvil_use", s.e.location, 0.6, 1.5);
      return msg(p, '§b"Consertando. Pedido: não me deixe só enquanto a luz volta."');
    }
    case "gralha": {
      if (s.fase === "pronto") return acompanha(s, p);
      return msg(p, "§7A ave recua. Ela só chega perto de quem sabe esperar sem se mexer, bem abaixado.");
    }
  }
}

function desiste(s: Selvagem, texto: string) {
  if (s.quem?.isValid) msg(s.quem, texto);
  solta(s.k);
}

/** a cada meio segundo (10 ticks) */
export function pensaSelvagem(s: Selvagem) {
  if (!alive(s.e)) return void selvagens.delete(s.k);
  const dim = s.e.dimension;
  s.t += 10;
  fx(dim, "fendas:mote", up(s.e.location, 0.7), { color: FAMILIARES[s.k].cor, count: 3, speed: 0.4, size: 0.1 });
  const p = s.quem;
  if (p && (!p.isValid || !living(p) || p.dimension.id !== dim.id || distXZ(p.location, s.e.location) > 40)) return desiste(s, "§7Ele se assustou com a sua ausência e sumiu.");
  if (s.fase === "cerco") {
    const restam = (s.inimigos ?? []).filter((i) => alive(i) && living(i));
    if (!restam.length) {
      s.fase = "pronto";
      return void (p && msg(p, "§dOs caçadores se foram. O filhote se aproxima, mancando e com fome."));
    }
    const h = health(s.e)!;
    // vão até o filhote: a IA deles sozinha só olharia para o jogador
    for (const i of restam) if (distXZ(i.location, s.e.location) > 2 && distXZ(i.location, p!.location) > 5) passo(i, s.e.location, 0.8, false, 1.5);
    // meio ritmo do combate comum, em passos de meio segundo: dá tempo de chegar
    const d = golpesEm(s.e, h.effectiveMax) / 4;
    if (d > 0) {
      if (h.currentValue - d <= 0) return desiste(s, "§cO filhote fugiu, ferido demais. Outra noite, talvez.");
      h.setCurrentValue(h.currentValue - d);
      sound(dim, "mob.wolf.whine", s.e.location, 0.7, 1.6);
    }
  } else if (s.fase === "vigilia") {
    if (distXZ(p!.location, s.e.location) > 6) {
      s.fase = "livre";
      s.quem = undefined;
      return void msg(p!, '§b"Sozinho. Parando." §7Toque nele de novo quando puder ficar.');
    }
    estado(s.e, 2);
    fx(dim, "fendas:embers", up(s.e.location, 0.5), { count: 2, radius: 0.3 });
    if (s.t >= CONQUISTA.vigilia) {
      s.fase = "pronto";
      estado(s.e, 0);
      msg(p!, '§b"Inteiro. Pergunta: posso ir junto?" §7Toque nele.');
    }
  } else if (s.fase === "pronto" && s.k === "gralha") estado(s.e, noChao(s.e) ? 0 : 1);
  else if (s.k === "gralha") espera(s);
}

/** a ave só confia em quem fica parado e agachado perto dela */
function espera(s: Selvagem) {
  const dim = s.e.dimension;
  const perto = dim.getPlayers({ location: s.e.location, maxDistance: 8 }).find((q) => !tem(q, "gralha") && living(q) && (!s.quem || q.id === s.quem.id));
  if (!perto) {
    s.quem = undefined;
    s.antes = undefined;
    s.t = 0;
    return;
  }
  const l = perto.location;
  const parado = !!s.antes && distXZ(l, s.antes) < 0.05;
  s.antes = { ...l };
  s.quem = perto;
  if (perto.isSneaking && parado) {
    if (s.t >= CONQUISTA.paciencia) {
      s.fase = "pronto";
      const q = add(l, mul(basisFromYaw(perto.getRotation().y).fwd, 1.5));
      const chao = chaoEm(dim, q.x, l.y, q.z);
      s.e.tryTeleport(chao === undefined ? l : { ...q, y: chao });
      return msg(perto, "§fA ave desce até a sua altura e inclina a cabeça. §7Toque nela.");
    }
    estado(s.e, noChao(s.e) ? 0 : 1);
    if (s.t % 100 === 0) msg(perto, "§7A ave chega um pouco mais perto.");
  } else if (!perto.isSneaking && !parado) {
    s.t = 0;
    const a = rand.next() * Math.PI * 2;
    const q = { x: s.casa.x + Math.cos(a) * 4, y: s.casa.y, z: s.casa.z + Math.sin(a) * 4 };
    q.y = chaoEm(dim, q.x, s.casa.y, q.z) ?? s.casa.y;
    if (s.e.tryTeleport(q, { checkForBlocks: true })) sound(dim, "mob.parrot.fly", q, 0.8, 1.2);
    estado(s.e, 1);
  } else s.t = 0;
}

/** onde cada um pode ser encontrado */
export function habitat(k: Familiar, bioma: string, y: number, noite: boolean): boolean {
  if (k === "lobo") return noite && /forest|taiga|grove/.test(bioma);
  if (k === "lume") return noite && /flower|meadow|cherry|birch|lush/.test(bioma);
  if (k === "vigia") return y < 45 || /stony|badlands|mesa|peaks|gravelly/.test(bioma);
  return k === "gralha" && y >= 100;
}
const CHANCE = 0.04; // a cada 10 s no lugar certo: cerca de 4 minutos explorando

function procura(p: Player) {
  if (!isOverworld(p.dimension) || !living(p)) return;
  const dim = p.dimension;
  const bioma = dim.getBiome(p.location).id;
  const t = world.getTimeOfDay();
  const noite = t > 13000 && t < 23000;
  for (const k of IDS) {
    if (tem(p, k) || selvagens.has(k) || !habitat(k, bioma, p.location.y, noite) || rand.next() > CHANCE) continue;
    const a = rand.next() * Math.PI * 2;
    const q = { x: p.location.x + Math.cos(a) * 14, y: p.location.y, z: p.location.z + Math.sin(a) * 14 };
    const chao = chaoEm(dim, q.x, p.location.y, q.z);
    if (chao === undefined) continue;
    q.y = chao + (k === "lume" ? 0.6 : 0); // a gralha espera pousada
    if (aparece(k, dim, q)) return;
  }
}

// ======================= página =======================
export function textoFamiliares(p: Player): string {
  const f = getData(p).familiares;
  const linhas = IDS.map((k) => {
    const d = FAMILIARES[k];
    if (!tem(p, k)) return `§8???§r\n§7§o${d.boato}§r`;
    const onde = f!.ativo === k ? "§aao seu lado" : f!.caidos[k] !== undefined ? "§ccaído" : "§7recolhido";
    return `§d${d.nome}§r (${onde}§r)\n§7${d.papel}`;
  });
  const presa = f?.presa ? `§b${Math.round(f.presa * 100)}% da sua mana máxima estão presos. Durma, ou descanse perto de uma cama ou no Santuário.§r\n\n` : "";
  return `${presa}§7Um de cada vez. Chamar pede Fé ${REGRA.req.fe} e Intelecto ${REGRA.req.int} (ou Presságio ${REGRA.req.fe}), menos o Trinco, e um pouco de mana; a força do bônus cresce com a Fé ou o Presságio.\n\n${linhas.join("\n\n")}`;
}

export async function paginaDeFamiliares(p: Player): Promise<void> {
  const f = new Janela().title("Familiares").body(textoFamiliares(p));
  const acoes: (() => void)[] = [];
  for (const k of IDS) {
    if (!tem(p, k)) continue;
    const fora = getData(p).familiares!.ativo === k;
    const { nome, icone, lore } = FAMILIARES[k];
    f.button(fora ? `Dispensar ${nome}` : `Chamar ${nome}`, icone);
    acoes.push(() => void (fora ? dispensar(p) : chamar(p, k)));
    if (lore) {
      f.button(`Sobre ${nome}`, icone);
      acoes.push(() => void fichaDe(p, k));
    }
  }
  f.button("§7Fechar");
  const r = await f.show(p);
  if (!r.canceled && r.selection !== undefined && p.isValid) acoes[r.selection]?.();
}

/** retrato, história e o que ele faz */
async function fichaDe(p: Player, k: Familiar) {
  const d = FAMILIARES[k];
  const r = await conversa(p, d.nome, `${d.lore}\n\n${d.papel} Em luta ele voa; na paz, volta ao ombro. O Presságio e a Fé o deixam mais forte.`, ["Voltar"], "trin");
  if (r === 0 && p.isValid) await paginaDeFamiliares(p);
}

/** /fendas:familiarteste: põe um selvagem na frente (admin) */
export function familiarDeTeste(p: Player, nome: string) {
  const k = nome.toLowerCase().trim() as Familiar;
  if (!FAMILIARES[k]) return msg(p, `§7Use um destes: ${IDS.join(", ")}.`);
  const { fwd } = basisFromYaw(p.getRotation().y);
  let q = add(p.location, mul(fwd, 3));
  const chao = chaoEm(p.dimension, q.x, p.location.y, q.z);
  if (chao === undefined) q = { ...p.location };
  else q.y = chao;
  if (k === "lume") q.y += 0.6;
  if (k === "passaro") return conquista(p, k); // não há selvagem: entrega direto
  aparece(k, p.dimension, q);
}

/** criar, recriar ou tirar o que os dados do jogador pedem (entrou, renasceu, recomeçou) */
export function acerta(p: Player) {
  const quer = getData(p).familiares?.ativo as Familiar | undefined;
  const a = ativos.get(p.id);
  if (!quer || !living(p)) return recolhe(p.id);
  if (!a || a.k !== quer || (!a.ave && !alive(a.e))) poe(p, quer);
}

let ligado = false;
export function startFamiliares() {
  if (ligado) return;
  ligado = true;
  startSeguidores();
  startPassaro();
  paginaFamiliares.abre = paginaDeFamiliares;
  system.runInterval(() => {
    for (const a of [...ativos.values()])
      try {
        if (!a.p.isValid || getData(a.p).familiares?.ativo !== a.k) recolhe(a.p.id);
        else if (living(a.p)) pensa(a);
      } catch (e) {
        log("familiar falhou", a.k, String(e));
      }
  }, 2);
  let voltas = 0;
  system.runInterval(() => {
    voltas++;
    for (const p of world.getAllPlayers())
      try {
        acerta(p);
        desgasta(p);
        aplicaBonus(p, voltas);
        descansa(p);
        viraDiaDosMortos(p);
        if (voltas % 10 === 0) procura(p);
      } catch (e) {
        log("familiares:", String(e));
      }
  }, 20);
  system.runInterval(() => {
    for (const s of [...selvagens.values()])
      try {
        // ninguém por perto ou tempo demais: volta a ser boato
        if (!s.quem && (now() > s.ate || (alive(s.e) && !s.e.dimension.getPlayers({ location: s.e.location, maxDistance: 64 }).length))) solta(s.k);
        else pensaSelvagem(s);
      } catch (e) {
        log("familiar selvagem falhou", s.k, String(e));
      }
  }, 10);
  system.runInterval(() => {
    const s = selvagens.get("lume");
    if (s?.fase !== "guia") return;
    try {
      guia(s);
    } catch (e) {
      log("luz guia falhou", String(e));
    }
  }, 2);
  world.afterEvents.entityHurt.subscribe((ev) => {
    const de = ev.damageSource.damagingEntity;
    if (!de) return;
    if (ev.hurtEntity.typeId === "minecraft:player") brigas.set(ev.hurtEntity.id, now());
    if (de.typeId === "minecraft:player") brigas.set(de.id, now());
  });
  hurtHooks.push((ev) => {
    try {
      const e = ev.hurtEntity;
      const de = ev.damageSource.damagingEntity;
      // violência apaga a luz que guia
      const s = selvagens.get("lume");
      if (s?.fase === "guia" && de?.id === s.quem?.id && e.id !== de?.id) system.run(() => desiste(s, "§cA luz viu o golpe, tremeu e se apagou."));
      if (e.typeId === "minecraft:player") {
        const c = bonusDe(e as Player).get("vigia");
        if (c && de) ev.damage *= 1 - Math.min(0.14, 0.08 * c);
        return;
      }
      if (!NOME_DO_TIPO.has(e.typeId) || !e.hasTag(MARCA)) return;
      if (!de || de.typeId === "minecraft:player") return void (ev.cancel = true);
      if (!golpeNoCompanheiro(ev)) return;
      if (ev.damage < vidaNoGolpe(e)) return;
      ev.cancel = true;
      const a = [...ativos.values()].find((q) => q.e?.id === e.id);
      system.run(() => {
        if (a) cai(a.p);
        else {
          const w = [...selvagens.values()].find((q) => q.e.id === e.id);
          if (w) desiste(w, "§cEle fugiu, ferido demais.");
        }
      });
    } catch (x) {
      log("familiares: golpe", String(x));
    }
  });
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const e = ev.target;
    if (!NOME_DO_TIPO.has(e.typeId)) return;
    ev.cancel = true;
    const p = ev.player;
    system.run(() => {
      if (!p.isValid) return;
      const s = [...selvagens.values()].find((q) => q.e.id === e.id);
      if (s) return interage(p, s);
      if (ativos.get(p.id)?.e?.id === e.id && p.isSneaking) dispensar(p);
    });
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => recolhe(ev.player.id));
  world.afterEvents.playerLeave.subscribe((ev) => {
    recolhe(ev.playerId);
    brigas.delete(ev.playerId);
  });
}

/** a luz vai de ponto em ponto e espera quem ficou para trás */
export function guia(s: Selvagem) {
  const p = s.quem;
  if (!alive(s.e) || !p?.isValid || !s.rota) return;
  const alvo = s.rota[0];
  if (!alvo) {
    s.fase = "pronto";
    estado(s.e, 0);
    return msg(p, "§aA luz para e gira à sua volta. §7Toque nela.");
  }
  if (distXZ(p.location, s.e.location) > 8) return estado(s.e, 0);
  if (distXZ(s.e.location, alvo) < 1) s.rota.shift();
  else passo(s.e, alvo, 0.3, true);
}

export const familiaresTeste = { ativos, selvagens, pensa, recolhe, bonusDe };
