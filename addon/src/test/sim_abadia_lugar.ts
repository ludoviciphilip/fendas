/** Mede, sem construir, em quantas regiões a Abadia acharia lugar. scriptevent fendas:simabadialugar (SÓ no mundo de teste) */
import { system, world } from "@minecraft/server";
import { log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { ABADIA_ID } from "../world/abadia";
import { sampleTerrain, terrenoRuim, tipoDeEstrutura } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const REGIOES = 12;
const LIMITES: [string, number, number | undefined][] = [["7 total", 7, undefined], ["12 total", 12, undefined], ["20 total e 7 geral", 20, 7], ["24 total e 9 geral", 24, 9], ["28 total e 12 geral", 28, 12]];

async function run() {
  log("===== SIM (abadialugar) =====");
  const dim = world.getDimension("overworld");
  const def = tipoDeEstrutura(ABADIA_ID)!;
  const r = (def.footprint ?? 24) + 8;
  const achou = LIMITES.map(() => 0);
  let comBioma = 0, regra = 0;
  for (let k = 0; k < REGIOES; k++) {
    const cx = TEST_ZONE_X + 30000 + (k % 4) * 2500, cz = TEST_ZONE_Z + 20000 + Math.floor(k / 4) * 2500;
    const medidas: string[] = [];
    const ok = LIMITES.map(() => false);
    let bom = false, serve = false, biomas = 0;
    for (let i = 0; i < (def.tentativas ?? 14) && !ok[0]; i++) {
      const e = def.espalha ?? 200;
      const x = cx + (i ? ((i * 7919) % (2 * e)) - e : 0), z = cz + (i ? ((i * 6101 + 337) % (2 * e)) - e : 0);
      try {
        let b = "";
        await withArea(dim, "simabl_b", { x: x - 4, y: 60, z: z - 4 }, { x: x + 4, y: 70, z: z + 4 }, async () => {
          b = dim.getBiome({ x, y: 64, z }).id;
        });
        if (!def.biomeSomente!.some((s) => b.includes(s)) || def.biomeAvoid?.some((s) => b.includes(s))) continue;
        biomas++;
        await withArea(dim, "simabl_t", { x: x - r, y: 0, z: z - r }, { x: x + r, y: 100, z: z + r }, async () => {
          await wait(4);
          const t = sampleTerrain(dim, x, z, r);
          if (!t) return void medidas.push("sem amostra");
          medidas.push(`${b.replace("minecraft:", "")} ${t.spread}/${t.miolo}/${Math.round(t.waterFraction * 100)}%`);
          bom = true;
          if (!terrenoRuim(def, t)) serve = true;
          LIMITES.forEach(([, total, geral], n) => {
            if (!terrenoRuim({ aguaMax: def.aguaMax, desnivelMax: total, mioloMax: geral }, t)) ok[n] = true;
          });
        });
      } catch (err) {
        medidas.push(String(err).slice(0, 40));
      }
    }
    if (bom) comBioma++;
    if (serve) regra++;
    ok.forEach((v, n) => v && achou[n]++);
    log(`[simabadialugar] região ${k}: ${biomas} pontos no bioma | total/geral/água: ${medidas.join("; ")}`);
  }
  LIMITES.forEach(([nome], n) => log(`[simabadialugar] limite ${nome}: ${achou[n]} de ${REGIOES} regiões`));
  log(regra >= REGIOES / 2 ? "OK  " : "FALHA", `[simabadialugar] a regra do jogo acha lugar em metade das regiões — ${regra} de ${REGIOES}, ${comBioma} com bioma`);
  log(`===== SIM (abadialugar) ${regra >= REGIOES / 2 ? "OK" : "FALHOU (1)"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simabadialugar") run().catch((e) => log("===== SIM (abadialugar) FALHOU", String(e)));
});
