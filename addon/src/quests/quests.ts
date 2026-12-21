import { ItemStack, Player, world } from "@minecraft/server";
import { Quest, getData, markDirty } from "../core/data";
import { msg, rand, sound, todayKey } from "../core/util";
import { ISLANDS, ISLAND_BY_ID, setPendingNemesis, visitHooks } from "../realm/arquipelago";
import { MOBS, Nemesis, createNemesis, killHooks, nemesisAll, nemesisLabel, rewardItems } from "../realm/mobs";
import { expHooks } from "../dungeon/expedicao";
import { addXp } from "../combat/state";
import { makeKey } from "../core/items";

const GIVERS_N = ["Ilda", "Brom", "Sefa", "Odran", "Maelis", "Tibúrcio", "Wren", "Ione", "Caspar", "Nádia", "Otto", "Lúcia", "Dario", "Fenna"];
const GIVERS_P = ["a cartógrafa", "o ferreiro", "a guardiã do Santuário", "o pescador de nuvens", "a herbalista", "o velho vigia", "a mercadora", "o sineiro", "a arqueira aposentada", "o escriba"];
const GIVERS_T = ["ansiosa", "rabugento", "curiosa", "supersticioso", "generosa", "desconfiado", "sonhadora", "impaciente"];

function giver() {
  const prof = rand.pick(GIVERS_P);
  const fem = prof.startsWith("a ");
  let trait = rand.pick(GIVERS_T);
  trait = fem ? trait.replace(/o$/, "a") : trait.replace(/a$/, "o");
  return `${rand.pick(GIVERS_N)}, ${prof} ${trait}`;
}

const COLLECT: [string, string, number, number][] = [
  ["fendas:cristal_brisa", "Cristais de Brisa", 3, 8],
  ["minecraft:honeycomb", "Favos de Mel", 2, 5],
  ["minecraft:iron_ingot", "Lingotes de Ferro", 4, 10],
  ["minecraft:coal", "Carvões", 8, 16],
];

const HOOK_TEXT = [
  "Ao terminar, você encontra um bilhete amassado…",
  "Quem te pediu isso ficou aliviado — e lembrou de outra coisa.",
  "Pegadas estranhas levam para longe dali…",
];

function qid() {
  return Date.now().toString(36) + rand.int(0, 99999).toString(36);
}

function rewardsFor(lvl: number, mult = 1) {
  return {
    rewardXp: Math.round((60 + 25 * lvl) * mult),
    rewardPenas: Math.round(rand.int(3, 8) * mult),
    rewardKey: rand.chance(0.2) ? Math.min(10, 1 + Math.floor(lvl / 4)) : 0,
  };
}

export function makeQuest(p: Player, chain = 0, exclude?: string): Quest {
  const d = getData(p);
  const lvl = d.lvl;
  const unvisited = ISLANDS.filter((i) => i.kind === "recurso" && !d.visited.includes(i.id));
  const types: [Quest["type"], number][] = [
    ["caca", 3],
    ["coleta", 2],
    ["exploracao", unvisited.length ? 2 : 0.5],
    ["nomeado", lvl >= 4 ? 1.5 : 0.3],
    ["expedicao", 1.5],
  ];
  const t = rand.weighted(types.filter(([x]) => x !== exclude));
  const g = giver();
  const base = { id: qid(), giver: g, have: 0, chain, done: false };
  const recurso = ISLANDS.filter((i) => i.kind === "recurso");
  switch (t) {
    case "caca": {
      const is = rand.pick(recurso);
      const kind = rand.weighted(is.mobs!);
      const n = Math.min(12, 3 + Math.floor(lvl / 2) + rand.int(0, 3));
      return { ...base, type: t, title: `Caça: ${n}× ${MOBS[kind].name}`, desc: `"Eles estão infestando a ${is.name}. Dê um jeito." — ${g}`, target: kind, need: n, ...rewardsFor(lvl) };
    }
    case "coleta": {
      const [id, name, lo, hi] = rand.pick(COLLECT);
      const n = rand.int(lo, hi);
      return { ...base, type: t, title: `Coleta: ${n} ${name}`, desc: `"Preciso de ${name.toLowerCase()} para um serviço. Traga ao Quadro." — ${g}`, target: id, need: n, ...rewardsFor(lvl, 0.9) };
    }
    case "exploracao": {
      const is = unvisited.length ? rand.pick(unvisited) : rand.pick(recurso);
      return { ...base, type: t, title: `Exploração: ${is.name}`, desc: `"Ninguém volta de lá com notícias. Vá ver o que há." — ${g}`, target: is.id, need: 1, ...rewardsFor(lvl, 0.8) };
    }
    case "nomeado": {
      const pool = Object.values(nemesisAll()).filter((n) => !n.defeated);
      const n: Nemesis = pool.length && rand.chance(0.7) ? rand.pick(pool) : createNemesis();
      const is = rand.pick(recurso);
      return {
        ...base,
        type: t,
        title: `Nomeado: ${n.name}`,
        desc: `"${nemesisLabel(n)}§r foi visto na ${is.name}. ${n.kills.length ? `Já derrubou ${n.kills.join(", ")}.` : "Ninguém sobreviveu para contar."}" — ${g}`,
        target: `${n.id}@${is.id}`,
        need: 1,
        ...rewardsFor(lvl, 1.8),
        rewardKey: Math.min(10, 2 + Math.floor(lvl / 4)),
      };
    }
    default: {
      const min = Math.max(1, Math.min(5, 1 + Math.floor(lvl / 4)));
      return { ...base, type: "expedicao", title: `Expedição: conclua uma Nv ${min}+`, desc: `"As ruínas sob o Altar escondem coisas antigas. Volte com histórias." — ${g}`, target: String(min), need: 1, ...rewardsFor(lvl, 1.4) };
    }
  }
}

export function ensureDaily(p: Player) {
  const d = getData(p);
  const today = todayKey();
  if (d.questDay === today && d.quests.length) return;
  // mantém as que estão em andamento/concluídas e não resgatadas; completa até 3
  d.quests = d.quests.filter((q) => q.done || q.have > 0).slice(0, 3);
  while (d.quests.length < 3) d.quests.push(makeQuest(p));
  d.questDay = today;
  d.rerolls = 1;
  markDirty(p);
}

function progress(p: Player, type: Quest["type"], match: (q: Quest) => boolean, amount = 1) {
  const d = getData(p);
  let changed = false;
  for (const q of d.quests) {
    if (q.done || q.type !== type || !match(q)) continue;
    q.have = Math.min(q.need, q.have + amount);
    changed = true;
    if (q.have >= q.need) {
      q.done = true;
      msg(p, `§a✔ Missão concluída: §f${q.title} §7— volte ao Quadro de Missões no Santuário.`);
      sound(p.dimension, "random.orb", p.location, 1, 1.4);
    } else if (type === "caca") {
      try {
        p.onScreenDisplay.updateSubtitle(`§7${q.title}: §f${q.have}/${q.need}`);
      } catch {}
    }
  }
  if (changed) markDirty(p);
}

export function claimQuest(p: Player, idx: number): string {
  const d = getData(p);
  const q = d.quests[idx];
  if (!q) return "§cMissão inexistente.";
  if (q.type === "coleta" && !q.done) {
    // entrega no Quadro
    const inv = p.getComponent("minecraft:inventory")?.container;
    if (!inv) return "";
    let have = 0;
    for (let i = 0; i < inv.size; i++) {
      const it = inv.getItem(i);
      if (it?.typeId === q.target) have += it.amount;
    }
    if (have < q.need) return `§7Você tem ${have}/${q.need}.`;
    let left = q.need;
    for (let i = 0; i < inv.size && left > 0; i++) {
      const it = inv.getItem(i);
      if (it?.typeId !== q.target) continue;
      const take = Math.min(left, it.amount);
      left -= take;
      if (take >= it.amount) inv.setItem(i, undefined);
      else {
        it.amount -= take;
        inv.setItem(i, it);
      }
    }
    q.have = q.need;
    q.done = true;
  }
  if (!q.done) return "§7Ainda não concluída.";
  addXp(p, q.rewardXp, "Missão");
  const items = [new ItemStack("fendas:pena_celeste", q.rewardPenas)];
  if (q.rewardKey) items.push(makeKey(q.rewardKey));
  rewardItems(p, items);
  d.quests.splice(idx, 1);
  d.questsDone++;
  let out = `§a+${q.rewardXp} XP, +${q.rewardPenas} Penas${q.rewardKey ? `, Chave Nv ${q.rewardKey}` : ""}`;
  if (q.chain < 2 && rand.chance(0.25)) {
    const next = makeQuest(p, q.chain + 1, q.type);
    next.title = "§d↪ " + next.title;
    next.desc = `§d${rand.pick(HOOK_TEXT)}§r ` + next.desc;
    next.rewardXp = Math.round(next.rewardXp * 1.3);
    d.quests.push(next);
    out += "\n§dUma nova pista surgiu! (missão encadeada)";
  }
  markDirty(p);
  sound(p.dimension, "random.levelup", p.location, 0.7, 1.3);
  return out;
}

export function rerollQuest(p: Player, idx: number): string {
  const d = getData(p);
  if (d.rerolls <= 0) return "§7Você já trocou uma missão hoje.";
  if (!d.quests[idx]) return "";
  d.quests[idx] = makeQuest(p, 0, d.quests[idx].type);
  d.rerolls--;
  markDirty(p);
  return "§eMissão trocada.";
}

export function questProgressText(q: Quest) {
  const st = q.done ? "§a[PRONTA]" : `§7${q.have}/${q.need}`;
  return `${st} §f${q.title}`;
}

export function startQuests() {
  killHooks.push((killer, _dead, kind) => {
    if (kind.startsWith("nomeado:")) {
      const id = kind.slice(8);
      // todos que tinham esse Nomeado como alvo e estavam perto recebem
      for (const p of world.getAllPlayers()) progress(p, "nomeado", (q) => q.target.startsWith(id + "@"));
      return;
    }
    progress(killer, "caca", (q) => q.target === kind);
  });
  visitHooks.push((p, island) => progress(p, "exploracao", (q) => q.target === island));
  expHooks.push((players, e) => {
    for (const p of players) progress(p, "expedicao", (q) => e.lvl >= parseInt(q.target));
  });
  setPendingNemesis(() => {
    const out: { n: Nemesis; island: string }[] = [];
    const all = nemesisAll();
    for (const p of world.getAllPlayers()) {
      for (const q of getData(p).quests) {
        if (q.type !== "nomeado" || q.done) continue;
        const [id, island] = q.target.split("@");
        const n = all[id];
        if (n && !n.defeated && ISLAND_BY_ID.has(island) && !out.some((o) => o.n.id === id)) out.push({ n, island });
      }
    }
    return out;
  });
}
