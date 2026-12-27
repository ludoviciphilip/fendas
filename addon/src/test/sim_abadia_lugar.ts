/** Mede, sem construir, em quantas regiões a Abadia acharia lugar. scriptevent fendas:simabadialugar (SÓ no mundo de teste) */
import { system, world } from "@minecraft/server";
import { log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { ABADIA_ID } from "../world/abadia";
import { ACADEMIA_ID } from "../world/academia";
import { CASAS } from "../world/casas_bruxa";
import { sampleTerrain, terrenoRuim, tipoDeEstrutura } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const REGIOES = 12;
const ETAPAS = ["plano", "aceitável"];

/** parte: uma de várias medições; só a última linha do conjunto leva a marca que encerra o teste */
async function run(tipo: string, nome: string, parte = false): Promise<boolean> {
  const marca = `[sim${nome}]`;
  const risco = parte ? "-----" : "=====";
  log(`${risco} SIM (${nome}) ${risco}`);
  const dim = world.getDimension("overworld");
  const def = tipoDeEstrutura(tipo)!;
  const r = (def.footprint ?? 24) + 8;
  const achou = ETAPAS.map(() => 0);
  let comBioma = 0, regra = 0;
  for (let k = 0; k < REGIOES; k++) {
    const cx = TEST_ZONE_X + 30000 + (k % 4) * 2500, cz = TEST_ZONE_Z + 20000 + Math.floor(k / 4) * 2500;
    const medidas: string[] = [];
    let bom = false, serve = false, biomas = 0;
    const tries = def.tentativas ?? 14;
    for (let i = 0; i < tries && !serve; i++) {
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
          medidas.push(`${b.replace("minecraft:", "")} ${t.spread}/${t.miolo}/${t.alto}/${Math.round(t.waterFraction * 100)}%`);
          bom = true;
          if (!terrenoRuim(def, t, false, i < tries / 2)) {
            serve = true;
            achou[i < tries / 2 ? 0 : 1]++;
          }
        });
      } catch (err) {
        medidas.push(String(err).slice(0, 40));
      }
    }
    if (bom) comBioma++;
    if (serve) regra++;
    log(`${marca} região ${k}: ${biomas} pontos no bioma | total/geral/morro/água: ${medidas.join("; ")}`);
  }
  ETAPAS.forEach((nome, n) => log(`${marca} lugar ${nome}: ${achou[n]} de ${REGIOES} regiões`));
  log(regra >= REGIOES / 2 ? "OK  " : "FALHA", `${marca} a regra do jogo acha lugar em metade das regiões — ${regra} de ${REGIOES}, ${comBioma} com bioma`);
  log(`${risco} SIM (${nome}) ${regra >= REGIOES / 2 ? "OK" : "FALHOU (1)"} ${risco}`);
  return regra >= REGIOES / 2;
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  // uma casa de cada vez: cada uma nas mesmas 12 regiões
  if (ev.id === "fendas:simcasaslugar")
    (async () => {
      let ruins = 0;
      for (const c of CASAS)
        if (!(await run(c.tipo, `casaslugar ${c.id}`, true).catch((e) => (log("FALHA", c.id, String(e)), false)))) ruins++;
      log(`===== SIM (casaslugar) ${ruins ? `FALHOU (${ruins})` : "OK"} =====`);
    })();
  if (ev.id === "fendas:simabadialugar") run(ABADIA_ID, "abadialugar").catch((e) => log("===== SIM (abadialugar) FALHOU", String(e)));
  if (ev.id === "fendas:simacademialugar") run(ACADEMIA_ID, "academialugar").catch((e) => log("===== SIM (academialugar) FALHOU", String(e)));
});
