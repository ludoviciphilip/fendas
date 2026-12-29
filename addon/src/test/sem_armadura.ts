/** Só no pacote de teste: o husk às vezes nasce de armadura, e todo teste que compara dano oscilava por causa disso */
import { system, world } from "@minecraft/server";

world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  try {
    if (entity.typeId !== "minecraft:husk") return;
    const tira = () => {
      try {
        if (entity.isValid) for (const k of ["head", "chest", "legs", "feet"]) entity.runCommand(`replaceitem entity @s slot.armor.${k} 0 air`);
      } catch {}
    };
    tira();
    system.run(tira);
  } catch {}
});
