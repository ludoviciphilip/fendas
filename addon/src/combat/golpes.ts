// Golpes especiais por tipo de arma (0.13): correndo, depois da esquiva e carregado; e o alcance de cada tipo.
// O Minecraft só acerta no clique e até uns 3 blocos. Aqui, no momento do impacto da animação, o mod procura quem está
// na frente dentro do alcance da arma, se o clique não acertou ninguém. Um tipo novo só precisa de uma linha em TIPOS.
import { estaGasta } from "../core/desgaste";
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { rastro, COL, dealDamage, enemiesNear, fx, log, now, sound } from "../core/util";
import { weaponKind } from "../build/scaling";
import { guardaErguida } from "./guarda_dados";
import { actNow } from "./anim";
import { aimDir, lockTarget } from "./lockon";
import { RT, exhausted, getRT } from "./state";
import { RITMO, acertou } from "./peso";
import { PARADA } from "./blade_paths";
import { semFoice } from "./foice_base";
import { ALEM, arrasta } from "./puxao";
import { cortaOAr, espetaculo } from "./assinatura";
import { raioBloco } from "../core/raio";

export type Tipo = "correndo" | "esquiva" | "carregado";
export interface Especial {
  act: string;
  mult: number;
  postura: number;
  custo: number;
  alcance: number;
  /** passo à frente, só no chão */
  avanco: number;
  /** meio ângulo do golpe, em graus */
  abertura: number;
  /** quanto do dano os outros inimigos na frente recebem */
  area?: number;
  /** golpe de resposta do escudo */
  resposta?: boolean;
}
interface TipoArma {
  alcance: number;
  /** procura alvo além do alcance do jogo; sem isto, o tipo só acerta quem o clique acertou */
  procura: boolean;
  /** golpes comuns que também varrem: quanto do dano os outros recebem, e o meio ângulo do arco */
  area?: number;
  abertura?: number;
  /** até esta distância, o golpe pega quem está na frente e dos lados, seja qual for o arco */
  colado?: number;
  especiais: Partial<Record<Tipo, Especial>>;
}
export const TIPOS: Record<string, TipoArma> = {
  sword: {
    alcance: 3.6,
    procura: true,
    especiais: {
      correndo: { act: "s_run", mult: 1.35, postura: 20, custo: 18, alcance: 4.4, avanco: 0.5, abertura: 35 },
      esquiva: { act: "s_dodge", mult: 1.25, postura: 14, custo: 10, alcance: 3.6, avanco: 0.3, abertura: 50 },
      carregado: { act: "s_charged", mult: 2.3, postura: 60, custo: 38, alcance: 4.4, avanco: 0.35, abertura: 45, area: 0.5 },
    },
  },
  axe: {
    alcance: 3.4,
    procura: true,
    especiais: {
      correndo: { act: "a_run", mult: 1.5, postura: 32, custo: 24, alcance: 4, avanco: 0.55, abertura: 30 },
      esquiva: { act: "a_dodge", mult: 1.3, postura: 20, custo: 13, alcance: 3.4, avanco: 0.3, abertura: 40 },
      carregado: { act: "a_charged", mult: 2.5, postura: 75, custo: 44, alcance: 4, avanco: 0.4, abertura: 75, area: 0.7 },
    },
  },
  dagger: {
    alcance: 2.9,
    procura: true,
    especiais: {
      correndo: { act: "d_run", mult: 1.5, postura: 14, custo: 12, alcance: 3.8, avanco: 0.75, abertura: 28 },
      esquiva: { act: "d_dodge", mult: 1.6, postura: 12, custo: 6, alcance: 3, avanco: 0.45, abertura: 50 },
      carregado: { act: "d_charged", mult: 2.9, postura: 45, custo: 28, alcance: 3.9, avanco: 0.8, abertura: 25 },
    },
  },
  // corta rápido e longe, mas abala pouco a postura; o carregado é o saque
  katana: {
    alcance: 3.8,
    procura: true,
    especiais: {
      correndo: { act: "k_run", mult: 1.45, postura: 16, custo: 16, alcance: 4.8, avanco: 0.75, abertura: 40 },
      esquiva: { act: "k_dodge", mult: 1.5, postura: 14, custo: 9, alcance: 3.8, avanco: 0.4, abertura: 55 },
      carregado: { act: "k_charged", mult: 2.6, postura: 42, custo: 36, alcance: 5.2, avanco: 0.95, abertura: 50, area: 0.7 },
    },
  },
  // a mais pesada: todo golpe varre a frente, e cada um custa caro (0.13.35)
  greatsword: {
    alcance: 4.4,
    procura: true,
    area: 0.6,
    abertura: 55,
    especiais: {
      correndo: { act: "gs_run", mult: 1.35, postura: 44, custo: 32, alcance: 5, avanco: 0.7, abertura: 60, area: 0.8 },
      esquiva: { act: "gs_dodge", mult: 1.1, postura: 28, custo: 20, alcance: 4.2, avanco: 0.3, abertura: 65, area: 0.7 },
      carregado: { act: "gs_charged", mult: 2.5, postura: 110, custo: 58, alcance: 5, avanco: 0.9, abertura: 45, area: 0.8 },
    },
  },
  // foice (0.16.2): arcos largos que pegam vários e puxam (puxao.ts). Alcance menor que o da alabarda, e `colado` cobre
  // o lado de dentro do arco: quem está encostado leva o golpe, sem zona morta
  scythe: {
    alcance: 4.2,
    procura: true,
    area: 0.9,
    abertura: 80,
    colado: 1.7,
    especiais: {
      correndo: { act: "fc_run", mult: 1.35, postura: 34, custo: 35, alcance: 4.6, avanco: 0.6, abertura: 75, area: 0.9 },
      esquiva: { act: "fc_dodge", mult: 1.15, postura: 24, custo: 22, alcance: 4, avanco: 0.2, abertura: 85, area: 0.9 },
      carregado: { act: "fc_charged", mult: 2.3, postura: 80, custo: 62, alcance: 4.2, avanco: 0.15, abertura: 180, area: 0.9 },
    },
  },
  halberd: {
    alcance: 5,
    procura: true,
    especiais: {
      correndo: { act: "h_run", mult: 1.45, postura: 34, custo: 26, alcance: 6, avanco: 0.6, abertura: 22 },
      esquiva: { act: "h_dodge", mult: 1.15, postura: 26, custo: 15, alcance: 5, avanco: 0.2, abertura: 60, area: 0.8 },
      carregado: { act: "h_charged", mult: 2.2, postura: 70, custo: 46, alcance: 5, avanco: 0.2, abertura: 180, area: 0.8 },
    },
  },
  spear: {
    alcance: 4.5,
    procura: true,
    especiais: {
      correndo: { act: "sp_run", mult: 1.5, postura: 24, custo: 18, alcance: 5.6, avanco: 0.7, abertura: 18 },
      esquiva: { act: "sp_dodge", mult: 1.35, postura: 14, custo: 10, alcance: 4.6, avanco: 0.4, abertura: 25 },
      carregado: { act: "sp_charged", mult: 2.4, postura: 50, custo: 36, alcance: 6, avanco: 0.75, abertura: 14, area: 0.8 },
    },
  },
  // golpes próprios desde a 0.13.48: varre e prende, com menos alcance que a lança
  trident: {
    alcance: 4.2,
    procura: true,
    especiais: {
      correndo: { act: "tr_run", mult: 1.4, postura: 30, custo: 19, alcance: 5, avanco: 0.65, abertura: 35 },
      esquiva: { act: "tr_dodge", mult: 1.25, postura: 20, custo: 11, alcance: 4.2, avanco: 0.35, abertura: 40 },
      carregado: { act: "tr_charged", mult: 2.35, postura: 62, custo: 38, alcance: 5.6, avanco: 0.75, abertura: 24, area: 0.8 },
    },
  },
  // rápida e de perto: quase não abala, mas sai de qualquer brecha
  shortsword: {
    alcance: 3.2,
    procura: true,
    especiais: {
      correndo: { act: "ss_run", mult: 1.4, postura: 16, custo: 14, alcance: 4, avanco: 0.7, abertura: 38 },
      esquiva: { act: "ss_dodge", mult: 1.5, postura: 14, custo: 7, alcance: 3.3, avanco: 0.4, abertura: 50 },
      carregado: { act: "ss_charged", mult: 2.5, postura: 48, custo: 31, alcance: 4.3, avanco: 0.8, abertura: 40 },
    },
  },
  hatchet: {
    alcance: 3.1,
    procura: true,
    especiais: {
      correndo: { act: "hx_run", mult: 1.45, postura: 24, custo: 17, alcance: 3.8, avanco: 0.6, abertura: 32 },
      esquiva: { act: "hx_dodge", mult: 1.4, postura: 18, custo: 9, alcance: 3.1, avanco: 0.35, abertura: 45 },
      carregado: { act: "hx_charged", mult: 2.45, postura: 60, custo: 35, alcance: 3.8, avanco: 0.5, abertura: 60, area: 0.6 },
    },
  },
  // o menor alcance e muita postura: o preço é lutar colado
  gauntlet: {
    alcance: 2.7,
    procura: true,
    especiais: {
      correndo: { act: "gl_run", mult: 1.5, postura: 34, custo: 17, alcance: 3.7, avanco: 0.85, abertura: 30 },
      esquiva: { act: "gl_dodge", mult: 1.5, postura: 28, custo: 8, alcance: 2.8, avanco: 0.4, abertura: 45 },
      carregado: { act: "gl_charged", mult: 2.6, postura: 90, custo: 36, alcance: 3.8, avanco: 1, abertura: 30 },
    },
  },
  mace: {
    alcance: 3.2,
    procura: true,
    especiais: {
      correndo: { act: "m_run", mult: 1.5, postura: 44, custo: 26, alcance: 3.9, avanco: 0.55, abertura: 30 },
      esquiva: { act: "m_dodge", mult: 1.2, postura: 32, custo: 15, alcance: 3.2, avanco: 0.3, abertura: 45 },
      carregado: { act: "m_charged", mult: 2.4, postura: 100, custo: 48, alcance: 3.9, avanco: 0.35, abertura: 60, area: 0.7 },
    },
  },
};
/** tick da animação em que a lâmina passa na frente do corpo (medido em blade_paths.ts); a animação começa 1 tick depois do clique.
 *  Mãos vazias ainda acertam no clique. */
export const IMPACTO: Record<string, number> = {
  s_c1: 5, s_c2: 5, s_c3: 5, s_fin: 9, s_heavy: 9, s_run: 6, s_dodge: 4, s_charged: 6,
  a_c1: 6, a_c2: 6, a_fin: 10, a_heavy: 10, a_run: 6, a_dodge: 4, a_charged: 6,
  d_c1: 3, d_c2: 3, d_c3: 3, d_fin: 6, d_heavy: 6, d_run: 4, d_dodge: 3, d_charged: 4,
  h_c1: 7, h_c2: 7, h_fin: 9, h_heavy: 8, h_run: 6, h_dodge: 4, h_charged: 10,
  sp_c1: 4, sp_c2: 4, sp_c3: 6, sp_fin: 8, sp_heavy: 8, sp_run: 5, sp_dodge: 4, sp_charged: 4,
  k_c1: 4, k_c2: 4, k_c3: 5, k_fin: 9, k_heavy: 9, k_run: 5, k_dodge: 3, k_charged: 4,
  fc_c1: 7, fc_c2: 6, fc_fin: 12, fc_heavy: 10, fc_run: 7, fc_dodge: 4, fc_charged: 9,
  gs_c1: 8, gs_c2: 8, gs_fin: 12, gs_heavy: 13, gs_run: 8, gs_dodge: 5, gs_charged: 12,
  ss_c1: 3, ss_c2: 3, ss_c3: 4, ss_fin: 7, ss_heavy: 8, ss_run: 5, ss_dodge: 3, ss_charged: 5,
  hx_c1: 4, hx_c2: 4, hx_c3: 4, hx_fin: 8, hx_heavy: 8, hx_run: 5, hx_dodge: 3, hx_charged: 6,
  gl_c1: 3, gl_c2: 4, gl_c3: 4, gl_fin: 7, gl_heavy: 10, gl_run: 6, gl_dodge: 4, gl_charged: 7,
  tr_c1: 5, tr_c2: 5, tr_c3: 6, tr_fin: 9, tr_heavy: 10, tr_run: 6, tr_dodge: 4, tr_charged: 6,
  m_c1: 6, m_c2: 6, m_fin: 9, m_heavy: 10, m_run: 7, m_dodge: 4, m_charged: 10,
};
export const impactoDe = (act: string) => (IMPACTO[act] ?? 0) + 1;
/** um golpe a caminho: o dano do jogo é segurado e sai quando a lâmina chega */
export interface Golpe {
  t0: number;
  fim: number;
  nativo?: { id: string; alvo: Entity; dano: number; gasto: number };
}
/** ticks agachado até a carga ficar pronta */
export const CARGA = 14;
const ESQUIVA: [number, number] = [5, 22]; // janela do contra-ataque, em ticks desde o começo da esquiva
const DANO: [RegExp, number][] = [[/rei_partido|asa_corvo|luvas_pistao/, 8], [/epitafio/, 13], [/sol_morto/, 12], [/netherite/, 9], [/diamond/, 8], [/iron/, 7], [/stone|copper/, 6], [/celeste/, 10], [/dawn/, 10], [/colheita_estr|ultimo_sin/, 10], [/runic/, 9], [/gale/, 10], [/noctambula|goela_forn|coral_abis/, 9], [/rosa_negra|ceifa_inv|punho_col|espinha_dra/, 10], [/estilhaco/, 7], [/:trident$/, 8], [/:mace$/, 7], [/wooden|golden/, 5]];

/** dano da espada de cada material (gen_assets.py: MATERIAIS); adaga tira 2, alabarda e maça somam 1 */
const MATERIAL: Record<string, number> = { madeira: 5, pedra: 6, cobre: 6, ferro: 7, ouro: 5, diamante: 8, netherite: 9 };
const AJUSTE_TIPO: Record<string, number> = { adaga: -2, luvas: -2, espada_curta: -1, machadinha: -1, katana: 0, alabarda: 1, maca: 1, espadona: 2, foice: 1 };
export const mao = (p: Player): ItemStack | undefined => p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
/** dano do item, para o golpe que o próprio jogo não registrou */
export function danoBase(item: ItemStack | undefined): number {
  const id = item?.typeId ?? "";
  const m = /^fendas:(adaga|alabarda|maca|katana|espadona|espada_curta|machadinha|luvas|foice)_(madeira|pedra|cobre|ferro|ouro|diamante|netherite)$/.exec(id);
  // medido no simgolpes: o golpe do próprio jogo soma 1 ao dano de item de add-on, e o machado comum bate 1 a menos que a espada.
  // Sem este acerto, o mesmo golpe mudava de força conforme quem registrava o acerto, o jogo ou o mod
  const ajuste = id.startsWith("fendas:") ? 1 : /^minecraft:\w+_axe$/.test(id) ? -1 : 0;
  let d = ajuste + (m ? (MATERIAL[m[2]] ?? 5) + AJUSTE_TIPO[m[1]] : (DANO.find(([r]) => r.test(id))?.[1] ?? 4));
  try {
    d += 1.25 * (item?.getComponent("minecraft:enchantable")?.getEnchantment("sharpness")?.level ?? 0);
  } catch {}
  return d;
}
/** o bônus de Julgamento e Ruína que o golpe do próprio jogo soma contra cada família (o golpe do mod precisa somar igual) */
export function bonusContra(item: ItemStack | undefined, alvo: Entity): number {
  let d = 0;
  try {
    const en = item?.getComponent("minecraft:enchantable");
    for (const [id, familia] of [["smite", "undead"], ["bane_of_arthropods", "arthropod"]]) {
      const n = en?.getEnchantment(id)?.level ?? 0;
      if (n && alvo.matches({ families: [familia] })) d += Math.floor(2.5 * n);
    }
  } catch {}
  return d;
}
/** qual golpe especial sai agora */
export function qualEspecial(r: RT, fam: string, agachado: boolean, t: number): Especial | undefined {
  const E = TIPOS[fam]?.especiais;
  if (!E) return undefined;
  const desde = t - r.dodgeStartTick;
  if (E.esquiva && desde >= ESQUIVA[0] && desde <= ESQUIVA[1] && r.contraAtaque !== r.dodgeStartTick) {
    r.contraAtaque = r.dodgeStartTick; // um por esquiva
    return E.esquiva;
  }
  if (agachado) return r.carga >= CARGA ? E.carregado : undefined;
  return t - r.correuEm <= 3 ? E.correndo : undefined;
}

/** inimigos na frente, do mais perto ao mais longe, sem parede no meio */
export function naFrente(p: Player, alcance: number, abertura: number, colado = 0): Entity[] {
  const o = p.getHeadLocation();
  const m = aimDir(p);
  const l = Math.hypot(m.x, m.z) || 1;
  const cos = Math.cos((abertura * Math.PI) / 180);
  return enemiesNear(p.dimension, p.location, alcance + 2)
    .map((e) => {
      const dx = e.location.x - o.x, dz = e.location.z - o.z;
      return { e, dx, dz, d: Math.hypot(dx, dz) };
    })
    .filter(({ e, dx, dz, d }) => {
      if (d - 0.4 > alcance || Math.abs(e.location.y - p.location.y) > 2.5) return false; // 0,4: meia largura de um corpo comum
      // colado: basta não estar atrás das costas (até 110 graus da mira)
      const min = d <= colado ? Math.min(cos, -0.35) : cos;
      if (d > 0.8 && (dx * m.x + dz * m.z) / (d * l) < min) return false;
      const v = { x: dx, y: e.location.y + 0.9 - o.y, z: dz };
      const n = Math.hypot(v.x, v.y, v.z);
      return n < 0.8 || !raioBloco(p.dimension, o, v, n - 0.4, { includePassableBlocks: false, includeLiquidBlocks: false });
    })
    .sort((a, b) => a.d - b.d)
    .map((q) => q.e);
}
/** desgaste do item; -1 se ele não gasta. Guarda o item numa variável: lido direto de getEquipment(), o jogo às vezes recusa */
export function gastoDe(item: ItemStack | undefined): number {
  try {
    const dur = item?.getComponent("minecraft:durability");
    return dur && item ? dur.damage : -1;
  } catch (e) {
    log("desgaste ilegível:", item?.typeId, String(e));
    return -1;
  }
}
/** O jogo quis dar o dano no clique. Devolve true se ele deve ser cancelado e esperar a lâmina. */
export function seguraDano(p: Player, alvo: Entity, dano: number): boolean {
  const g = getRT(p).atual;
  if (!g || now() >= g.fim) return false;
  // zero: a janela já somou mais que o ataque inteiro e o valor dele se perdeu; o golpe calcula o próprio dano
  if (dano > 0) g.nativo ??= { id: alvo.id, alvo, dano, gasto: gastoDe(mao(p)) };
  return true;
}
/** o que o ataque do jogo faria além do dano: fogo, repulsão e desgaste da arma */
export function efeitosDoAtaque(p: Player, alvo: Entity, item: ItemStack | undefined, gastoAntes: number) {
  const enc = item?.getComponent("minecraft:enchantable");
  const nivel = (id: string) => {
    try {
      return enc?.getEnchantment(id)?.level ?? 0;
    } catch {
      return 0;
    }
  };
  if (alvo.isValid) {
    if (nivel("fire_aspect")) alvo.setOnFire(4 * nivel("fire_aspect"), true);
    const k = nivel("knockback");
    const dx = alvo.location.x - p.location.x, dz = alvo.location.z - p.location.z, l = Math.hypot(dx, dz) || 1;
    if (k) alvo.applyKnockback({ x: (dx / l) * 0.6 * k, z: (dz / l) * 0.6 * k }, 0.25);
  }
  const agora = mao(p);
  const dur = agora?.getComponent("minecraft:durability");
  if (!agora || !dur || dur.damage !== gastoAntes || p.getGameMode() === GameMode.Creative) return; // já gastou, ou não gasta
  if (Math.random() >= 1 / (1 + nivel("unbreaking"))) return;
  if (estaGasta(agora)) return; // fica gasta na mão até o conserto
  const quebrou = dur.damage + 1 >= dur.maxDurability;
  if (!quebrou) dur.damage += 1;
  p.getComponent("minecraft:equippable")?.setEquipment(EquipmentSlot.Mainhand, quebrou ? undefined : agora);
  if (quebrou) sound(p.dimension, "random.break", p.location, 1, 1);
}
/** Agenda o impacto para quando a lâmina passa na frente. `prepara` liga os multiplicadores deste golpe só durante o dano:
 *  outro clique pode ter mudado o estado enquanto a lâmina vinha. */
export function agendaImpacto(p: Player, fam: string, act: string, esp: Especial | undefined, prepara: (r: RT) => void) {
  const T = TIPOS[fam];
  if (!T || !IMPACTO[act]) return;
  const r = getRT(p);
  const meu = ++r.golpe;
  const t0 = now();
  r.livreEm = t0 + (RITMO[act] ?? 0);
  const g: Golpe = { t0, fim: t0 + impactoDe(act) };
  r.atual = g;
  rastro.f?.(`golpe aceito ${act} de ${p.id}`);
  const item = mao(p);
  const gasto0 = gastoDe(item);
  if (esp && p.isOnGround) {
    const m = aimDir(p);
    const l = Math.hypot(m.x, m.z) || 1;
    system.run(() => {
      try {
        p.applyImpulse({ x: (m.x / l) * esp.avanco, y: 0.02, z: (m.z / l) * esp.avanco });
      } catch {}
    });
  }
  const bate = (e: Entity, dano: number, jaCalculado?: number) => {
    const { especial, heavyUntil, pendingExpiry, pendingStep, pendingFamily, weakUntil } = r;
    prepara(r);
    r.jaCalculado = jaCalculado;
    try {
      dealDamage(e, dano, p, "entityAttack");
    } finally {
      r.jaCalculado = undefined;
      Object.assign(r, { especial, heavyUntil, pendingExpiry, pendingStep, pendingFamily, weakUntil });
    }
  };
  // o corte desenhado nasce um pouco antes: a frente dele chega junto com a lâmina
  system.runTimeout(() => p.isValid && cortaOAr(p, act, item?.typeId, impactoDe(act)), Math.max(0, impactoDe(act) - 3));
  system.runTimeout(() => {
    try {
      if (!p.isValid || mao(p)?.typeId !== item?.typeId) return;
      espetaculo(p, act, item?.typeId);
      const n = g.nativo;
      const alcance = esp?.alcance ?? T.alcance;
      const area = esp ? esp.area : T.area;
      const L = T.procura || area ? naFrente(p, alcance, esp?.abertura ?? T.abertura ?? 30, T.colado) : [];
      const base = danoBase(item);
      const jaAcertou = r.acertouEm >= t0 - 1;
      r.doMod = true;
      // quem estava na mira do clique ainda conta se não fugiu para longe
      const mirado = n?.alvo.isValid && Math.hypot(n.alvo.location.x - p.location.x, n.alvo.location.z - p.location.z) <= alcance + 1.2 ? n.alvo : undefined;
      const alvo = jaAcertou ? undefined : (mirado ?? L[0]);
      rastro.f?.(`impacto ${act} de ${p.id}: nativo ${n ? "sim" : "não"}, já acertou ${jaAcertou}, na frente ${L.length}, alvo ${alvo?.id ?? "nenhum"}`);
      if (alvo) {
        bate(alvo, base + bonusContra(item, alvo), alvo.id === n?.id ? n.dano : undefined);
        efeitosDoAtaque(p, alvo, item, n?.gasto ?? gasto0);
        if (r.golpe === meu) acertou(p, alvo, act);
      }
      if (area)
        for (const e of L.filter((q) => q.id !== alvo?.id && !(jaAcertou && q.id === r.acertouQuem)).slice(0, 4)) {
          r.deLado = true;
          bate(e, (base + bonusContra(item, e)) * area);
          r.deLado = false;
          // a foice leva junto todos os que o arco pegou
          if (fam === "scythe") arrasta(p, e, act, PARADA[act] ?? 1);
        }
      // e puxa, sem ferir, quem está logo além da lâmina: o golpe junta o grupo em vez de só segurar quem já está perto
      if (fam === "scythe" && !act.endsWith("_fin")) {
        const pegos = new Set([...L.map((e) => e.id), alvo?.id, r.acertouQuem]);
        for (const e of naFrente(p, alcance + ALEM, esp?.abertura ?? T.abertura ?? 30, T.colado).filter((q) => !pegos.has(q.id)).slice(0, 5)) arrasta(p, e, act, PARADA[act] ?? 1, 0.8);
      }
    } catch (e) {
      log("impacto do golpe falhou", String(e));
    } finally {
      r.deLado = false;
      r.doMod = false;
    }
  }, g.fim - t0);
}

/** corrida recente e carga do golpe, a cada tick */
export function startGolpes() {
  system.runInterval(() => {
    const t = now();
    for (const p of world.getAllPlayers()) {
      try {
        const r = getRT(p);
        if (p.isSprinting) r.correuEm = t;
        const luta = !!lockTarget(p) || t - r.lastCombat < 140 || t - r.lastSwingTick < 140;
        const a = actNow.get(p.id);
        const pode = p.isSneaking && !guardaErguida(p) && luta && !semFoice(p) && !exhausted(p) && (!a || t >= a.until) && !!TIPOS[weaponKind(mao(p))]?.especiais.carregado;
        r.carga = pode ? r.carga + 1 : 0;
        if (r.carga === CARGA) {
          fx(p.dimension, "fendas:twinkle", { ...p.location, y: p.location.y + 1.9 }, { color: COL.sagrado, count: 5, radius: 0.35 });
          sound(p.dimension, "random.orb", p.location, 0.35, 0.6);
        }
      } catch {}
    }
  }, 1);
}
