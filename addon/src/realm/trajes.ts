/**
 * Trajes clássicos de mago (0.15.53): três roupas com menos proteção que o ferro. Ganham-se explorando, uma peça por vez e sem
 * repetir, e cada conjunto completo dá uma ajuda pequena e diferente. Desenho e números: scripts/gen_armaduras.py.
 */
import { entregaUnico, montadores } from "../core/entregas";
import { ItemStack, Player, system, world } from "@minecraft/server";
import { atRestPlace } from "../build/memory";
import { custoDeCorrida } from "../combat/combat";
import { getRT } from "../combat/state";
import { getData, markDirty } from "../core/data";
import { isOverworld, log, msg, now, sound } from "../core/util";
import { ajustes, aoSoltar, regenMana } from "../magia/ajustes";
import { descontoDaRoupa, favorecida } from "../magia/favores";
import { obraEm } from "../magia/grimorio";
import { aoVencerLugar } from "../world/lugares_poder";
import { PECAS, conjuntoDe, itemDe } from "./armaduras";
import type { Peca } from "./armaduras_dados";

export const ASTRONOMO = "mago_astronomo", VIAJANTE = "mago_viajante", ARQUIMAGO = "mago_arquimago";

/** nome das peças (o mesmo do item) e a linha de história de cada uma */
export const PECAS_DE_TRAJE: Record<string, Record<Peca, [string, string]>> = {
  [ASTRONOMO]: {
    elmo: ["Chapéu da Meia-Noite", "A ponta sempre acaba virada para onde a lua está."],
    peito: ["Manto da Meia-Noite", "O forro é um mapa do céu, corrigido à mão muitas vezes."],
    calca: ["Vestes da Meia-Noite", "Cada estrela bordada tem um nome que alguém esqueceu."],
    bota: ["Botas da Meia-Noite", "Gastas de tanto subir escadas de torre."],
  },
  [VIAJANTE]: {
    elmo: ["Chapéu do Viajante", "Já serviu de balde, de cesta e de travesseiro."],
    peito: ["Manto do Viajante", "Cada remendo veio de uma estrada diferente."],
    calca: ["Vestes do Viajante", "A barra conta por onde ele andou."],
    bota: ["Botas do Viajante", "Sabem o caminho de volta melhor que o dono."],
  },
  [ARQUIMAGO]: {
    elmo: ["Chapéu do Arquimago", "O anel nunca foi visto pousado."],
    peito: ["Manto do Arquimago", "A corte acabou. A etiqueta, não."],
    calca: ["Vestes do Arquimago", "Azuis quando ele chegava, violetas quando partia."],
    bota: ["Botas do Arquimago", "Feitas para salões onde ninguém corre."],
  },
};

export const REGRAS = {
  /** desconto a mais nas magias da lua favorecida, dentro do mesmo teto de sempre */
  lua: 0.05,
  /** quem viaja: mana fora de luta e custo de investida, investida no ar e deslize */
  mana: 1.25,
  corrida: 0.75,
  /** ticks sem lutar para a mana contar como "fora de luta" */
  calma: 120,
  /** a primeira magia depois do descanso: quanto do tempo sobra */
  pressa: 0.5,
  /** ticks em paz perto de cama ou no Santuário para descansar, e de espera até poder descansar de novo */
  paz: 200,
  outraVez: 6000,
  /** peças do Arquimago por vitória no Reitor: duas vitórias fecham o conjunto */
  porVitoria: 2,
};

/** o que o baú de cada obra pode guardar (uma tentativa por pessoa e por lugar) */
export const BAUS: Record<string, { id: string; chance: number }> = {
  dungeon_cripta_neve: { id: VIAJANTE, chance: 0.5 },
  dungeon_templo_selva: { id: VIAJANTE, chance: 0.5 },
  dungeon_mina_deserto: { id: VIAJANTE, chance: 0.5 },
  dungeon_cripta_afundada: { id: VIAJANTE, chance: 0.5 },
  casa_bruxa_torta: { id: VIAJANTE, chance: 0.6 },
  casa_bruxa_toco: { id: VIAJANTE, chance: 0.6 },
  casa_bruxa_palafita: { id: VIAJANTE, chance: 0.6 },
  torre_mago: { id: VIAJANTE, chance: 0.8 },
  academia_magia: { id: ASTRONOMO, chance: 1 },
};

export const sorteio = { rnd: Math.random };

const marca = (id: string, q: Peca) => `traje:${id}:${q}`;

/** a pessoa já recebeu, já vestiu ou carrega esta peça */
export function temPeca(p: Player, id: string, q: Peca): boolean {
  const d = getData(p);
  if (d.premios?.includes(marca(id, q)) || d.visuais?.includes(`${id}:${q}`)) return true;
  const item = itemDe(id, q);
  if (d.entregas?.includes("item:" + item)) return true;
  const inv = p.getComponent("minecraft:inventory")?.container;
  for (let i = 0; inv && i < inv.size; i++) if (inv.getItem(i)?.typeId === item) return true;
  const eq = p.getComponent("minecraft:equippable");
  return !!eq && Object.values(SLOTS).some((s) => eq.getEquipment(s as any)?.typeId === item);
}
const SLOTS = { elmo: "Head", peito: "Chest", calca: "Legs", bota: "Feet" };

export function pecaDeTraje(id: string, q: Peca): ItemStack {
  const it = new ItemStack(itemDe(id, q), 1);
  it.setLore([`§7§o${PECAS_DE_TRAJE[id][q][1]}`]);
  return it;
}

montadores.push((ficha) => {
  for (const id of Object.keys(PECAS_DE_TRAJE)) for (const q of PECAS) if (ficha === "item:" + itemDe(id, q)) return pecaDeTraje(id, q);
  return undefined;
});

/** até `n` peças que faltam; devolve as entregues */
export function entregaPecas(p: Player, id: string, n: number): Peca[] {
  const livres = PECAS.filter((q) => !temPeca(p, id, q));
  const dadas: Peca[] = [];
  if (!p.getComponent("minecraft:inventory")?.container) return dadas;
  while (dadas.length < n && livres.length) {
    const [q] = livres.splice(Math.min(livres.length - 1, Math.floor(sorteio.rnd() * livres.length)), 1);
    (getData(p).premios ??= []).push(marca(id, q));
    dadas.push(q);
    msg(p, `§dVocê ganhou: §f${PECAS_DE_TRAJE[id][q][0]}§d. §7§o${PECAS_DE_TRAJE[id][q][1]}`);
    entregaUnico(p, "item:" + itemDe(id, q));
  }
  if (dadas.length) sound(p.dimension, "armor.equip_leather", p.location, 1, 1.1);
  return dadas;
}

export function bauDeTraje(p: Player, obra: { tipo: string; chave: string }): Peca[] {
  const fonte = BAUS[obra.tipo];
  if (!fonte || PECAS.every((q) => temPeca(p, fonte.id, q))) return [];
  const d = getData(p);
  const aqui = `trajeaqui:${obra.chave}`;
  if (d.premios?.includes(aqui)) return [];
  (d.premios ??= []).push(aqui);
  markDirty(p);
  if (sorteio.rnd() >= fonte.chance) return [];
  return entregaPecas(p, fonte.id, 1);
}

export const premioDoReitor = (p: Player): Peca[] => entregaPecas(p, ARQUIMAGO, REGRAS.porVitoria);

// ---------------- as três ajudas ----------------
const fora = (p: Player) => now() - getRT(p).lastCombat >= REGRAS.calma;
const descansado = new Set<string>();
const usadoEm = new Map<string, number>();
const emPaz = new Map<string, number>();
export const trajeTeste = { descansado, usadoEm, emPaz };

/** Arquimago: dormir, ou um tempo em paz perto de uma cama ou no Santuário */
export function descansaDoArquimago(p: Player): boolean {
  if (conjuntoDe(p) !== ARQUIMAGO || descansado.has(p.id) || now() - (usadoEm.get(p.id) ?? -REGRAS.outraVez) < REGRAS.outraVez) return false;
  if (!p.isSleeping) {
    if (now() - getRT(p).lastCombat < REGRAS.paz || !atRestPlace(p)) {
      emPaz.delete(p.id);
      return false;
    }
    const desde = emPaz.get(p.id) ?? now();
    emPaz.set(p.id, desde);
    if (now() - desde < REGRAS.paz) return false;
  }
  descansado.add(p.id);
  emPaz.delete(p.id);
  msg(p, "§bMente descansada: §7a próxima magia sai bem mais rápida.");
  return true;
}

export function startTrajes() {
  descontoDaRoupa.f = (p, id) => (conjuntoDe(p) === ASTRONOMO && favorecida(p, id) ? REGRAS.lua : 0);
  regenMana.push((p) => (conjuntoDe(p) === VIAJANTE && fora(p) ? REGRAS.mana : 1));
  custoDeCorrida.push((p) => (conjuntoDe(p) === VIAJANTE ? REGRAS.corrida : 1));
  ajustes.push((p, _id, a) => {
    if (descansado.has(p.id) && conjuntoDe(p) === ARQUIMAGO) a.tempo *= REGRAS.pressa;
  });
  aoSoltar.push((p) => {
    if (conjuntoDe(p) !== ARQUIMAGO || !descansado.delete(p.id)) return;
    usadoEm.set(p.id, now());
  });
  system.runInterval(() => {
    for (const p of world.getAllPlayers())
      try {
        descansaDoArquimago(p);
      } catch (e) {
        log("trajes:", String(e));
      }
  }, 20);
  world.afterEvents.playerLeave.subscribe((ev) => {
    for (const m of [descansado, usadoEm, emPaz]) m.delete(ev.playerId);
  });
  // ---- onde se consegue
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    if (!ev.isFirstEvent || ev.block.typeId !== "minecraft:chest" || !isOverworld(ev.block.dimension)) return;
    const p = ev.player, q = ev.block.location;
    system.run(() => {
      if (!p.isValid) return;
      const obra = obraEm(q);
      if (obra) bauDeTraje(p, obra);
    });
  });
  aoVencerLugar.push((quem) => {
    for (const p of quem) entregaPecas(p, ASTRONOMO, 1);
  });
}
