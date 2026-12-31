/** scriptevent fendas:simsondasalto (SÓ no mundo de teste): quanto um impulso anda de verdade, para calibrar FATOR_SALTO */
import { system } from "@minecraft/server";
import { log } from "../core/util";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("sondasalto", "herdeiro", 7700, async (T) => {
    const { check, p, C } = T;
    p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
    let mediu = 0;
    for (const y of [0.1, 0.2, 0.36, 0.42])
      for (const h of [0.2, 0.4, 0.64, 0.9, 1.2]) {
        p.teleport({ x: C.x, y: C.y, z: C.z + 5 });
        p.clearVelocity();
        await wait(12);
        const de = { ...p.location };
        p.applyImpulse({ x: 0, y, z: -h });
        const d: string[] = [];
        let ar = 0, alto = 0;
        for (let k = 1; k <= 24; k++) {
          await wait(1);
          if (!p.isOnGround) ar = k;
          alto = Math.max(alto, p.location.y - de.y);
          if (k % 4 === 0) d.push((de.z - p.location.z).toFixed(2));
        }
        const total = de.z - p.location.z;
        if (total > 0.1) mediu++;
        log("[simsondasalto]", `y ${y} h ${h}: a cada 4 ticks ${d.join(" ")}; fator ${(h / total).toFixed(3)}; no ar até ${ar}, subiu ${alto.toFixed(2)}`);
      }
    check("mediu todos", mediu === 20, String(mediu));
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simsondasalto") void run();
});
