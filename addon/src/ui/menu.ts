import { ItemStack, Player, system } from "@minecraft/server";
import { ActionFormData, MessageFormData, ModalFormData } from "@minecraft/server-ui";
import { ATTR_KEYS, ATTR_NAMES, getData, markDirty } from "../core/data";
import { DIM_ARQ, distXZ, msg, playersNear } from "../core/util";
import { CLASSES, CLASS_BY_ID, UNLOCK_LEVELS } from "../classes/defs";
import { ABILITIES, FUTURE_NAMES } from "../classes/abilities";
import { applyVigor, getRT, maxMp, maxSt, setClass, total, xpToNext, levelCap } from "../combat/state";
import { claimQuest, ensureDaily, questProgressText, rerollQuest } from "../quests/quests";
import { KeyInfo, MODIFIERS, makeKey, readKey } from "../core/items";
import { SANT } from "../realm/arquipelago";
import { startExpedition } from "../dungeon/expedicao";

// ---------------- inventário ----------------
export function countItem(p: Player, id: string) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  let n = 0;
  if (inv)
    for (let i = 0; i < inv.size; i++) {
      const it = inv.getItem(i);
      if (it?.typeId === id) n += it.amount;
    }
  return n;
}
export function takeItem(p: Player, id: string, n: number) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv || countItem(p, id) < n) return false;
  let left = n;
  for (let i = 0; i < inv.size && left > 0; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== id) continue;
    const take = Math.min(left, it.amount);
    left -= take;
    if (take >= it.amount) inv.setItem(i, undefined);
    else {
      it.amount -= take;
      inv.setItem(i, it);
    }
  }
  return true;
}
function give(p: Player, it: ItemStack) {
  const left = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (left) p.dimension.spawnItem(left, p.location);
}

// ---------------- Diário ----------------
function ficha(p: Player) {
  const d = getData(p);
  const c = CLASS_BY_ID.get(d.cls);
  const r = getRT(p);
  const lines = [
    `§lClasse:§r ${c ? c.color + c.name + " §7— " + c.role : "§7nenhuma (use o Emblema)"}`,
    `§lNível:§r ${d.lvl}/${levelCap()}   §lXP:§r ${Math.floor(d.xp)}/${xpToNext(d.lvl)}${d.rest > 0 ? `   §d(descanso: +${Math.floor(d.rest)})` : ""}`,
    `§lStamina:§r ${Math.floor(r.st)}/${maxSt(d)}   §lMana:§r ${Math.floor(r.mp)}/${maxMp(d)}`,
    "",
    ATTR_KEYS.map((k) => `§7${ATTR_NAMES[k]}: §f${total(d, k)}`).join("  "),
    d.pts > 0 ? `\n§e${d.pts} ponto(s) de atributo para distribuir!` : "",
    `\n§7Missões concluídas: ${d.questsDone}`,
  ];
  return lines.join("\n");
}

export async function openDiario(p: Player): Promise<void> {
  const d = getData(p);
  const f = new ActionFormData()
    .title("Diário do Andarilho")
    .body(ficha(p))
    .button(d.pts > 0 ? `§eAtributos (${d.pts})` : "Atributos")
    .button(d.cls ? "Classe e Habilidades" : "§eEscolher Classe")
    .button("Missões")
    .button("Opções")
    .button("Como jogar");
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  switch (res.selection) {
    case 0:
      return attrMenu(p);
    case 1:
      return d.cls ? classInfo(p) : classMenu(p);
    case 2:
      return questList(p, false);
    case 3:
      return optionsMenu(p);
    case 4:
      return helpMenu(p);
  }
}

async function attrMenu(p: Player): Promise<void> {
  const d = getData(p);
  const f = new ActionFormData().title("Atributos").body(`§e${d.pts} ponto(s) livres.§r\nCada nível dá 2 pontos.\n\n§7Vigor: +2 vida, -1% dano · Fôlego: +8 stamina · Mente: +10 mana · Força/Destreza: dano · Intelecto/Fé: magia`);
  for (const k of ATTR_KEYS) f.button(`+1 ${ATTR_NAMES[k]} §8(${total(d, k)})`);
  f.button("Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined || res.selection >= ATTR_KEYS.length) return openDiario(p);
  if (d.pts <= 0) {
    msg(p, "§7Sem pontos livres.");
    return attrMenu(p);
  }
  const k = ATTR_KEYS[res.selection];
  d.bonus[k]++;
  d.pts--;
  markDirty(p);
  if (k === "vig") applyVigor(p);
  return attrMenu(p);
}

export async function classMenu(p: Player): Promise<void> {
  const d = getData(p);
  const changing = !!d.cls;
  if (changing) {
    const inSant = p.dimension.id === DIM_ARQ && distXZ(p.location, SANT.c) < 30;
    if (!inSant || countItem(p, "fendas:cristal_brisa") < 1) {
      msg(p, "§7Trocar de classe exige estar no §bSantuário dos Ventos§7 e pagar §b1 Cristal de Brisa§7.");
      return;
    }
  }
  const f = new ActionFormData().title(changing ? "Trocar de Classe" : "Escolha sua Classe").body(changing ? "§7Custo: 1 Cristal de Brisa. Seu nível e pontos distribuídos são mantidos." : "§7Escolha com calma — dá para trocar depois no Santuário.");
  for (const c of CLASSES) f.button(`${c.color}${c.name}\n§8${c.role}`);
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  const c = CLASSES[res.selection];
  const a = ABILITIES.get(c.abilities[0]);
  const conf = await new MessageFormData()
    .title(c.color + c.name)
    .body(
      `§o${c.fantasy}§r\n\n§lPapel:§r ${c.role}\n§lAtributos iniciais:§r ${Object.entries(c.attrs)
        .map(([k, v]) => `${ATTR_NAMES[k as keyof typeof ATTR_NAMES]} +${v}`)
        .join(", ")}\n\n§lPassiva:§r ${c.passive}\n\n§lHabilidade inicial — ${a?.name}:§r ${a?.desc}\n§7Custo: ${a?.mp ? a.mp + " mana" : a?.st + " stamina"} · Recarga ${(a!.cd / 20).toFixed(0)} s`
    )
    .button1("§aEscolher")
    .button2("Voltar")
    .show(p);
  if (conf.canceled || conf.selection !== 0) return classMenu(p);
  if (changing && !takeItem(p, "fendas:cristal_brisa", 1)) return;
  setClass(p, c.id);
  try {
    p.onScreenDisplay.setTitle(`${c.color}${c.name}`, { subtitle: "§7Use o Emblema para lançar sua habilidade", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 15 });
  } catch {}
}

async function classInfo(p: Player): Promise<void> {
  const d = getData(p);
  const c = CLASS_BY_ID.get(d.cls)!;
  const lines = c.abilities.map((id, i) => {
    const a = ABILITIES.get(id);
    const lvl = UNLOCK_LEVELS[i];
    if (a) return `${d.lvl >= lvl ? "§a" : "§8"}Nv${lvl} — ${a.name}§r\n§7${a.desc}`;
    return `§8Nv${lvl} — ${FUTURE_NAMES.get(id) ?? id} (em breve)`;
  });
  const res = await new ActionFormData()
    .title(c.color + c.name)
    .body(`§o${c.fantasy}§r\n\n§lPassiva:§r ${c.passive}\n\n${lines.join("\n\n")}`)
    .button("Trocar de classe")
    .button("Voltar")
    .show(p);
  if (res.selection === 0) return classMenu(p);
  if (res.selection === 1) return openDiario(p);
}

async function optionsMenu(p: Player) {
  const d = getData(p);
  const res = await new ModalFormData()
    .title("Opções")
    .dropdown("Esquiva", ["Agachar + Pular", "Agachar duas vezes rápido"], { defaultValueIndex: d.dodge === "sj" ? 0 : 1 })
    .toggle("Mostrar barras (HUD)", { defaultValue: d.hud })
    .show(p);
  if (res.canceled || !res.formValues) return;
  d.dodge = res.formValues[0] === 0 ? "sj" : "dd";
  d.hud = !!res.formValues[1];
  markDirty(p);
  msg(p, "§aOpções salvas.");
}

async function helpMenu(p: Player): Promise<void> {
  await new ActionFormData()
    .title("Como jogar")
    .body(
      [
        "§lCombate§r",
        "§7• Atacar = golpe leve (12 stamina)",
        "§7• Agachar + Atacar = golpe pesado (28 stamina, x1,6 de dano, quebra postura)",
        "§7• Agachar + Pular = esquiva com invencibilidade (25 stamina)",
        "§7• Stamina zerada = 1,5 s sem fôlego: golpes fracos, sem esquiva",
        "§7• Golpes pelas costas são críticos",
        "",
        "§lHabilidades§r",
        "§7• Usar o Emblema = lança a habilidade · Agachar + Usar = troca",
        "",
        "§lArquipélago Celeste§r",
        "§7• Use o Fragmento de Fenda para ir e voltar",
        "§7• Pise nos ladrilhos azuis para viajar entre ilhas",
        "§7• Cair no vazio ou ser derrubado não mata: você volta ao Santuário e perde 20% do XP do nível",
        "§7• Púlpito = Quadro de Missões · Magnetita = Altar de Expedição · Barril = Mercador",
        "§7• Trono: exige 3 Selos do Vento (Nomeados). Toque o sino para invocar Zéfira.",
      ].join("\n")
    )
    .button("Voltar")
    .show(p);
  return openDiario(p);
}

// ---------------- Quadro de Missões ----------------
export async function questList(p: Player, atBoard: boolean): Promise<void> {
  ensureDaily(p);
  const d = getData(p);
  const f = new ActionFormData()
    .title(atBoard ? "Quadro de Missões" : "Missões")
    .body(atBoard ? "§7Missões renovam a cada dia. Você pode trocar 1 por dia." : "§7Para resgatar recompensas, vá ao Quadro (púlpito) no Santuário.");
  for (const q of d.quests) f.button(questProgressText(q));
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  const q = d.quests[res.selection];
  if (!q) return;
  const lines = [`§7Pedido por: §f${q.giver}`, "", q.desc, "", `§lProgresso:§r ${q.have}/${q.need}`, `§lRecompensa:§r ${q.rewardXp} XP, ${q.rewardPenas} Penas${q.rewardKey ? `, Chave Nv ${q.rewardKey}` : ""}`];
  const g = new ActionFormData().title(q.title).body(lines.join("\n"));
  const opts: string[] = [];
  if (atBoard && (q.done || q.type === "coleta")) {
    g.button(q.type === "coleta" && !q.done ? "§aEntregar itens" : "§aResgatar recompensa");
    opts.push("claim");
  }
  if (atBoard && !q.done) {
    g.button(`Trocar missão §8(${d.rerolls} restante)`);
    opts.push("reroll");
  }
  g.button("Voltar");
  opts.push("back");
  const r2 = await g.show(p);
  if (r2.canceled || r2.selection === undefined) return;
  const op = opts[r2.selection];
  if (op === "claim") msg(p, claimQuest(p, res.selection));
  if (op === "reroll") msg(p, rerollQuest(p, res.selection));
  return questList(p, atBoard);
}

// ---------------- Mercador ----------------
const SHOP: [string, number, () => ItemStack][] = [
  ["Chave de Expedição Nv 1", 8, () => makeKey(1)],
  ["Chave de Expedição Nv 2", 14, () => makeKey(2)],
  ["Chave de Expedição Nv 3", 22, () => makeKey(3)],
  ["Fragmento de Fenda", 15, () => new ItemStack("fendas:fragmento_fenda", 1)],
  ["Cristal de Brisa", 6, () => new ItemStack("fendas:cristal_brisa", 1)],
  ["Maçã Dourada", 12, () => new ItemStack("minecraft:golden_apple", 1)],
  ["Pérola do Fim", 5, () => new ItemStack("minecraft:ender_pearl", 1)],
];

export async function shopMenu(p: Player): Promise<void> {
  const penas = countItem(p, "fendas:pena_celeste");
  const f = new ActionFormData().title("Mercador do Santuário").body(`§7Você tem §f${penas} Penas Celestes§7.`);
  for (const [name, cost] of SHOP) f.button(`${name}\n${penas >= cost ? "§2" : "§4"}${cost} penas`);
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  const [name, cost, make] = SHOP[res.selection];
  if (!takeItem(p, "fendas:pena_celeste", cost)) {
    msg(p, "§cPenas insuficientes.");
    return shopMenu(p);
  }
  give(p, make());
  msg(p, `§aComprou: ${name}`);
  return shopMenu(p);
}

// ---------------- Altar ----------------
export async function altarMenu(p: Player) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  const slot = p.selectedSlotIndex;
  const item = inv?.getItem(slot);
  const info: KeyInfo | undefined = readKey(item);
  if (!info) {
    await new ActionFormData()
      .title("Altar de Expedição")
      .body("§7Segure uma §bChave de Expedição§7 e use o Altar.\n\nTodos a até 8 blocos entram juntos.\nChaves vêm de missões, do Mercador e de expedições concluídas (a próxima chave é sempre um nível acima).")
      .button("Ok")
      .show(p);
    return;
  }
  const party = playersNear(p.dimension, p.location, 8);
  const res = await new MessageFormData()
    .title(`Expedição Nv ${info.lvl}`)
    .body(
      `§lModificadores:§r ${info.mods.length ? info.mods.map((m) => `\n§c• ${MODIFIERS[m].name}§7 — ${MODIFIERS[m].desc} (+${Math.round(MODIFIERS[m].bonus * 100)}%)`).join("") : "nenhum"}\n\n§lGrupo (${party.length}):§r ${party.map((x) => x.name).join(", ")}\n\n§7A chave será consumida.`
    )
    .button1("§aEntrar")
    .button2("Cancelar")
    .show(p);
  if (res.canceled || res.selection !== 0) return;
  // consome a chave (confere que ainda está na mão)
  const now = inv?.getItem(slot);
  if (!readKey(now)) return;
  inv!.setItem(slot, undefined);
  for (const x of party) msg(x, "§bO Altar desperta… as ruínas se montam.");
  const ok = await startExpedition(party, info);
  if (!ok) {
    give(p, makeKey(info.lvl, info.mods, info.seed));
    msg(p, "§cA expedição falhou ao se formar. Sua chave foi devolvida.");
  }
}

export function starterKit(p: Player) {
  const d = getData(p);
  if (d.kit) return;
  d.kit = true;
  markDirty(p);
  system.runTimeout(() => {
    give(p, new ItemStack("fendas:emblema", 1));
    give(p, new ItemStack("fendas:diario", 1));
    give(p, new ItemStack("fendas:fragmento_fenda", 1));
    give(p, makeKey(1));
    msg(p, "§b§lBem-vindo às Fendas.§r §7Você recebeu o §fEmblema§7 (classe e habilidades), o §fDiário§7 (ficha e missões), um §fFragmento de Fenda§7 (viagem ao Arquipélago) e uma §fChave de Expedição§7.");
    msg(p, "§7Comece usando o §fEmblema§7 para escolher sua classe.");
  }, 40);
}
