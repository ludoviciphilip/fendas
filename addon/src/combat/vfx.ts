import { EquipmentSlot, Player, system, world } from "@minecraft/server";
import { COL, FxOpts, RGBA, basisFromYaw, fx, particle } from "../core/util";

/** aura por encantamento: [id, nível mínimo, efeito próprio, cor, partícula vanilla extra (ou ""), chance por pulso] */
type Aura = [string, number, string, RGBA, string, number];
const AURAS: Aura[] = [
  ["fire_aspect", 1, "fendas:embers", COL.fogo, "minecraft:basic_flame_particle", 0.9],
  ["flame", 1, "fendas:embers", COL.fogo, "minecraft:basic_flame_particle", 0.8],
  ["smite", 1, "fendas:mote", COL.alma, "minecraft:blue_flame_particle", 0.8],
  ["bane_of_arthropods", 1, "fendas:mote", COL.maldicao, "", 0.6],
  ["sharpness", 4, "fendas:mote", COL.branco, "", 0.6],
  ["power", 4, "fendas:mote", COL.branco, "", 0.6],
  ["knockback", 1, "fendas:mote", COL.vento, "", 0.4],
  ["punch", 1, "fendas:mote", COL.vento, "", 0.4],
  ["looting", 1, "fendas:mote", COL.esmeralda, "", 0.35],
  ["frost_walker", 1, "fendas:flakes", COL.gelo, "", 0.5],
  ["density", 1, "fendas:mote", COL.cobre, "", 0.4],
  ["wind_burst", 1, "fendas:mote", COL.vento, "", 0.6],
  ["mending", 1, "fendas:mote", COL.sagrado, "", 0.25],
];

const LORE_AURAS: [string, string, RGBA][] = [
  ["fendas:lamina", "fendas:bolt", COL.raio],
  ["fendas:arco", "fendas:feathers", COL.branco],
  ["fendas:cajado", "fendas:runes", COL.arcano],
];

function handPos(p: Player) {
  const head = p.getHeadLocation();
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  return {
    x: head.x + fwd.x * 0.45 + right.x * 0.38,
    y: head.y - 0.55,
    z: head.z + fwd.z * 0.45 + right.z * 0.38,
  };
}

export function startVfx() {
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      try {
        const item = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
        if (!item) continue;
        const parts: [string, RGBA, string, number][] = [];
        const ench = item.getComponent("minecraft:enchantable");
        if (ench) {
          for (const e of ench.getEnchantments()) {
            for (const [id, lv, eff, col, van, ch] of AURAS) if (e.type.id === id && e.level >= lv) parts.push([eff, col, van, ch]);
          }
        }
        const lore = item.getLore().join("|");
        for (const [mark, eff, col] of LORE_AURAS) if (lore.includes(mark)) parts.push([eff, col, "", 0.7]);
        if (!parts.length) continue;
        const base = handPos(p);
        for (const [eff, col, van, ch] of parts) {
          if (Math.random() > ch) continue;
          // espalha ao longo da "lâmina": 0 a 0,7 bloco acima da mão
          const k = Math.random() * 0.7;
          const at = { x: base.x + (Math.random() - 0.5) * 0.15, y: base.y + k, z: base.z + (Math.random() - 0.5) * 0.15 };
          const o: FxOpts = { color: col, count: 1, speed: 0.15, size: 0.07, life: 0.5, radius: 0.05 };
          if (eff === "fendas:bolt") o.size = 0.18;
          if (eff === "fendas:runes") o.size = 0.12;
          if (eff === "fendas:feathers") Object.assign(o, { size: 0.12, speed: 0.4 });
          fx(p.dimension, eff, at, o);
          if (van && Math.random() < 0.5) particle(p.dimension, van, at);
        }
      } catch {}
    }
  }, 3);
}
