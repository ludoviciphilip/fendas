/**
 * VERSÃO MÍNIMA para compilar e testar as barreiras deste ramo. Na junção prevalece o barreiras.ts da base nova:
 * só a assinatura de `registraBarreira` é o contrato.
 */
import { Player, system, world } from "@minecraft/server";
import { hurtHooks } from "../combat/combat";
import { log } from "../core/util";

const barreiras = new Map<string, (p: Player, dano: number) => number>();
/** `fn` devolve o dano que sobra; roda dentro do evento before */
export const registraBarreira = (id: string, fn: (p: Player, dano: number) => number) => void barreiras.set(id, fn);

// o que não é golpe atravessa: barreira não cura veneno nem salva do vazio
const PASSA = new Set(["override", "void", "selfDestruct", "starve", "fireTick", "wither", "drowning", "suffocation"]);

world.afterEvents.worldLoad.subscribe(() =>
  system.run(() =>
    hurtHooks.push((ev) => {
      if (ev.hurtEntity.typeId !== "minecraft:player" || PASSA.has(ev.damageSource.cause as string)) return;
      try {
        let resto = ev.damage;
        for (const fn of barreiras.values()) if (resto > 0) resto = fn(ev.hurtEntity as Player, resto);
        if (resto <= 0) ev.cancel = true;
        else ev.damage = resto;
      } catch (e) {
        log("barreira falhou", String(e));
      }
    })
  )
);
