import { PROP_LENDA } from "./marcas";
import { EnchantmentType, ItemStack } from "@minecraft/server";
import { rand } from "./util";

export const MODIFIERS: Record<string, { name: string; desc: string; bonus: number }> = {
  ventos: { name: "Ventos Fortes", desc: "Rajadas periódicas empurram", bonus: 0.1 },
  blindados: { name: "Inimigos Blindados", desc: "Mobs com +30% de vida efetiva", bonus: 0.15 },
  sem_folego: { name: "Sem Fôlego", desc: "Stamina regenera 30% mais devagar", bonus: 0.2 },
  sangue: { name: "Sangue Fervente", desc: "Mobs explodem ao morrer", bonus: 0.15 },
  escuridao: { name: "Escuridão", desc: "Escuridão periódica", bonus: 0.1 },
  tempo: { name: "Tempo Contado", desc: "Bônus se terminar a tempo", bonus: 0.25 },
};

export interface KeyInfo {
  lvl: number;
  mods: string[];
  seed: number;
}

export function makeKey(lvl: number, mods?: string[], seed?: number): ItemStack {
  const lv = Math.max(1, Math.min(10, Math.floor(lvl)));
  let m = mods;
  if (!m) {
    const n = lv <= 2 ? rand.int(0, 1) : lv <= 5 ? rand.int(1, 2) : rand.int(2, 3);
    const pool = Object.keys(MODIFIERS);
    m = [];
    while (m.length < n) {
      const x = rand.pick(pool);
      if (!m.includes(x)) m.push(x);
    }
  }
  const s = seed ?? rand.int(1, 2_000_000_000);
  const it = new ItemStack("fendas:chave_expedicao", 1);
  it.nameTag = `§bChave de Expedição §fNv ${lv}`;
  it.setLore([
    ...(m.length ? m.map((x) => `§c• ${MODIFIERS[x].name} §7(${MODIFIERS[x].desc})`) : ["§7Sem modificadores"]),
    "§8Use no Altar do Santuário",
    `§0fk:${lv}:${m.join(",")}:${s}`,
  ]);
  return it;
}

export function readKey(it: ItemStack | undefined): KeyInfo | undefined {
  if (!it || it.typeId !== "fendas:chave_expedicao") return undefined;
  const tag = it.getLore().find((l) => l.startsWith("§0fk:"));
  if (!tag) return { lvl: 1, mods: [], seed: rand.int(1, 1e9) };
  const [, lvl, mods, seed] = tag.slice(2).split(":");
  return { lvl: parseInt(lvl) || 1, mods: mods ? mods.split(",").filter(Boolean) : [], seed: parseInt(seed) || 1 };
}

export type Legendary = "lamina" | "arco" | "cajado" | "asa";
export function makeLegendary(kind: Legendary): ItemStack {
  let it: ItemStack;
  switch (kind) {
    case "lamina":
      it = new ItemStack("minecraft:diamond_sword", 1);
      it.nameTag = "§6Lâmina Tempestuosa";
      it.setLore(["§7Golpes pesados têm 30% de chance de", "§7invocar um raio."]);
      it.setDynamicProperty(PROP_LENDA, "fendas:lamina");
      break;
    case "arco":
      it = new ItemStack("minecraft:bow", 1);
      it.nameTag = "§6Arco do Céu Partido";
      it.setLore(["§7Flechas empurram os inimigos com força."]);
      it.setDynamicProperty(PROP_LENDA, "fendas:arco");
      break;
    case "cajado":
      it = new ItemStack("fendas:cajado_ventania", 1);
      it.nameTag = "§6Cajado da Ventania";
      it.setLore(["§7Na mão secundária: habilidades com mana", "§7custam 15% menos."]);
      it.setDynamicProperty(PROP_LENDA, "fendas:cajado");
      break;
    default:
      it = new ItemStack("minecraft:elytra", 1);
      it.nameTag = "§6Asa de Zéfira";
      it.setLore(["§7Não se desgasta no Arquipélago."]);
      it.setDynamicProperty(PROP_LENDA, "fendas:asa");
  }
  try {
    const ench = it.getComponent("minecraft:enchantable");
    if (kind === "lamina") ench?.addEnchantment({ type: new EnchantmentType("sharpness"), level: 3 });
    if (kind === "arco") ench?.addEnchantment({ type: new EnchantmentType("power"), level: 3 });
    if (kind === "asa") ench?.addEnchantment({ type: new EnchantmentType("unbreaking"), level: 3 });
  } catch {}
  return it;
}
