import { EquipmentSlot, Player, system, world } from "@minecraft/server";
import { basisFromYaw, particle } from "../core/util";

/** aura por encantamento: [id do encantamento, nível mínimo, partícula, chance por pulso] */
const AURAS: [string, number, string, number][] = [
  ["fire_aspect", 1, "minecraft:basic_flame_particle", 0.9],
  ["flame", 1, "minecraft:basic_flame_particle", 0.8],
  ["smite", 1, "minecraft:blue_flame_particle", 0.8],
  ["bane_of_arthropods", 1, "minecraft:mycelium_dust_particle", 0.8],
  ["sharpness", 4, "minecraft:basic_crit_particle", 0.5],
  ["power", 4, "minecraft:basic_crit_particle", 0.5],
  ["knockback", 1, "minecraft:white_smoke_particle", 0.4],
  ["punch", 1, "minecraft:white_smoke_particle", 0.4],
  ["looting", 1, "minecraft:villager_happy", 0.25],
  ["frost_walker", 1, "minecraft:snowflake_particle", 0.6],
  ["density", 1, "minecraft:basic_crit_particle", 0.4],
  ["wind_burst", 1, "minecraft:white_smoke_particle", 0.6],
];

const LORE_AURAS: [string, string][] = [
  ["fendas:lamina", "minecraft:electric_spark_particle"],
  ["fendas:arco", "minecraft:white_smoke_particle"],
  ["fendas:cajado", "minecraft:electric_spark_particle"],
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
        const parts: [string, number][] = [];
        const ench = item.getComponent("minecraft:enchantable");
        if (ench) {
          for (const e of ench.getEnchantments()) {
            for (const [id, lv, part, ch] of AURAS) if (e.type.id === id && e.level >= lv) parts.push([part, ch]);
          }
        }
        const lore = item.getLore().join("|");
        for (const [mark, part] of LORE_AURAS) if (lore.includes(mark)) parts.push([part, 0.9]);
        if (!parts.length) continue;
        const base = handPos(p);
        for (const [part, ch] of parts) {
          if (Math.random() > ch) continue;
          // espalha ao longo da "lâmina": 0 a 0,7 bloco acima da mão
          const k = Math.random() * 0.7;
          particle(p.dimension, part, {
            x: base.x + (Math.random() - 0.5) * 0.15,
            y: base.y + k,
            z: base.z + (Math.random() - 0.5) * 0.15,
          });
        }
      } catch {}
    }
  }, 3);
}
