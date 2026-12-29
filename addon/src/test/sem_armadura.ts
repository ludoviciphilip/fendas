/** Só no pacote de teste: o husk às vezes nasce de armadura, e todo teste que compara dano oscilava por causa disso */
import { system, world } from "@minecraft/server";

world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  try {
    if (entity.typeId !== "minecraft:husk") return;
    // só bonecos com a marca de teste: o servidor onde o Luis joga usa este mesmo pacote, e lá os husks ficam como são.
    // a marca é posta logo depois do nascimento, no mesmo tick
    system.run(() => {
      try {
        if (entity.isValid && entity.hasTag("fendas_teste") && !entity.hasTag("com_armadura")) for (const k of ["head", "chest", "legs", "feet"]) entity.runCommand(`replaceitem entity @s slot.armor.${k} 0 air`);
      } catch {}
    });
  } catch {}
});
