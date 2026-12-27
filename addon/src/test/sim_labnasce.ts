/** MEDIDA do nascimento do laboratório: sorteia regiões longe, tenta os mesmos pontos que o jogo tentaria, com as mesmas
 *  regras, sem construir nada, e conta aceitas e motivos de recusa. scriptevent fendas:simlabnasce (SÓ no mundo de teste) */
import { system, world } from "@minecraft/server";
import { log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { LAB_ID, temArte } from "../world/laboratorio";
import { avaliaPonto, biomaServe, pontoDaTentativa, tipoDeEstrutura } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

/** tempo total da medida: uns 3 min e meio */
const PRAZO = 4200;
const soma = (m: Record<string, number>, k: string) => (m[k] = (m[k] ?? 0) + 1);
const lista = (m: Record<string, number>) => Object.entries(m).sort((a, b) => b[1] - a[1]).map(([k, n]) => `${k}=${n}`).join("; ") || "-";

async function run() {
  log("----- sim labnasce começou -----");
  const def = tipoDeEstrutura(LAB_ID);
  const motivos: Record<string, number> = {};
  const biomas: Record<string, number> = {};
  let regioes = 0,
    aceitas = 0,
    tentativas = 0,
    falhas = 0;
  try {
    if (!def || !temArte()) throw new Error("o laboratório não está registrado");
    const dim = world.getDimension("overworld");
    const t0 = system.currentTick;
    const base = TEST_ZONE_X + 40000 + Math.floor(Math.random() * 40000);
    const tries = def.tentativas ?? 6;
    for (let r = 0; r < 200 && system.currentTick - t0 < PRAZO; r++) {
      const cx = base + (r % 8) * def.regionSize!,
        cz = TEST_ZONE_Z + Math.floor(r / 8) * def.regionSize!;
      const id = `medida:${cx},${cz}`;
      let i = 0,
        achou = false;
      for (; i < tries && !achou && system.currentTick - t0 < PRAZO; i++) {
        const { x, z } = pontoDaTentativa(id, cx, cz, i, def.espalha ?? (def.footprint ?? 24) * 2);
        tentativas++;
        try {
          let b = "";
          await withArea(dim, "labnasce_bioma", { x: x - 4, y: 60, z: z - 4 }, { x: x + 4, y: 70, z: z + 4 }, async () => {
            b = dim.getBiome({ x, y: 64, z }).id;
          });
          soma(biomas, b.replace("minecraft:", ""));
          if (!biomaServe(def, b)) {
            soma(motivos, "fora dos biomas");
            continue;
          }
          const pr = (def.footprint ?? 24) + 8;
          let res: number | string = "área não carregou";
          await withArea(dim, "labnasce_terreno", { x: x - pr, y: 0, z: z - pr }, { x: x + pr, y: 100, z: z + pr }, async () => {
            res = await avaliaPonto(def, dim, x, z, i, tries);
          });
          const v = res as number | string;
          if (typeof v === "number") {
            achou = true;
            log("[simlabnasce] ponto aceito", x, v, z, b);
          } else soma(motivos, v.replace(/ minecraft:\S+/, "").replace(/-?\d+%?/, "N"));
          if (typeof v === "string" && /morro|desnível/.test(v)) log("[simlabnasce] terreno", v);
        } catch (e) {
          soma(motivos, "erro: " + String(e).slice(0, 40));
          falhas++;
        }
      }
      if (achou) aceitas++;
      // região cortada pelo prazo não conta como tentada
      if (achou || i >= tries) regioes++;
      log(`[simlabnasce] região ${r}: ${achou ? "aceita" : i >= tries ? "recusada" : "cortada pelo prazo"} em ${i} tentativas`);
    }
    log(`[simlabnasce] regiões ${regioes}, aceitas ${aceitas}, tentativas ${tentativas}`);
    log("[simlabnasce] recusas:", lista(motivos));
    log("[simlabnasce] biomas no ponto:", lista(biomas));
  } catch (e) {
    falhas = 999;
    log("ERRO [simlabnasce]", String(e), (e as Error).stack ?? "");
  }
  const ok = falhas < Math.max(1, tentativas / 2) && tentativas > 0;
  log(`===== SIM (labnasce) ${ok ? "OK" : "FALHOU"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simlabnasce") void run();
});
