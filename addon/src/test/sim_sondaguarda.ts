/** scriptevent fendas:simsondaguarda (SÓ no mundo de teste): guardião que nasce com a troca de IA x o que a recebe depois */
import { Entity, Player, system } from "@minecraft/server";
import { GUARDIAO } from "../world/lugares_poder";
import { TAG_GUARDA, eventoDeGuarda, guardasTeste } from "../world/guardioes";
import { spawnMob } from "../realm/mobs";
import { palco, wait } from "./sim_poderes_shadar";
import { log } from "../core/util";

async function run() {
  await palco("sondaguarda", "herdeiro", 7300, async (T) => {
    const { check, p, dim, C } = T;
    p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
    const dif = (a: number, b: number) => Math.abs(((((a - b + 180) % 360) + 360) % 360) - 180);
    for (const dom of ["raio", "sombra"] as const) {
      const g = GUARDIAO[dom]!;
      for (const modo of ["depois", "nasce"]) {
        let tortos = 0, total = 0, pior = 0;
        for (let v = 0; v < 8; v++) {
          const L: Entity[] = [];
          for (let i = 0; i < 6; i++) {
            const a = (i / 6) * Math.PI * 2;
            const e = spawnMob(dim, g.kind, { x: C.x + Math.sin(a) * 10, y: C.y, z: C.z + Math.cos(a) * 10 }, { tag: TAG_GUARDA, evento: modo === "nasce" ? eventoDeGuarda(g.kind) : undefined });
            if (!e) continue;
            e.addTag("fendas_teste");
            L.push(e);
          }
          const fora = new Map<string, number>();
          for (let k = 0; k < 50; k++) {
            p.teleport({ x: C.x + Math.sin(k / 12) * 3, y: C.y, z: C.z + Math.cos(k / 12) * 3 });
            for (const e of L) {
              const s = guardasTeste.estados.get(e.id);
              if (s) (s.fase = "livre"), (s.prox = system.currentTick + 100000);
            }
            await wait(1);
            if (k < 12) continue;
            for (const e of L) {
              if (!e.isValid) continue;
              const d = dif(e.getRotation().y, (Math.atan2(-(p.location.x - e.location.x), p.location.z - e.location.z) * 180) / Math.PI);
              if (Math.hypot(p.location.x - e.location.x, p.location.z - e.location.z) > 1 && d > 25) fora.set(e.id, (fora.get(e.id) ?? 0) + 1), (pior = Math.max(pior, d));
            }
          }
          for (const e of L) {
            total++;
            if ((fora.get(e.id) ?? 0) > 4) tortos++;
            guardasTeste.estados.delete(e.id);
            if (e.isValid) e.remove();
          }
          await wait(4);
        }
        const txt = `${tortos} tortos de ${total}, pior ${pior.toFixed(0)} graus`;
        if (modo === "depois") log("[simsondaguarda]", dom, "troca depois de nascer (0.16.11):", txt);
        else check(`${dom}: nasce com a troca, nenhum torto`, total === 48 && !tortos, txt);
      }
    }
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simsondaguarda") void run();
});
