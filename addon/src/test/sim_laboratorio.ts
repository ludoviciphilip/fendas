/** O laboratório no mundo: nasce inteiro em plano e em encosta, arena livre e plana, caminho a pé, boca única, luzes,
 *  baús por jogador, a alavanca começa a luta e tudo se refaz depois de um reinício.
 *  scriptevent fendas:simlaboratorio (SÓ no mundo de teste; precisa da arte juntada) */
import { BlockVolume, Dimension, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { TAG, experimentoTeste, fontesDeSitios, ponto, puxaAlavanca } from "../boss/experimento";
import { nevoaTeste } from "../boss/nevoa";
import { setClass } from "../combat/state";
import { health, living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { LABORATORIO, OBRA } from "../world/laboratorio_dados";
import { abreBau, ar, bausDe, pontoNoMundo, prontos, sitioDe, temArte, TETO_AR, LAB_ID } from "../world/laboratorio";
import { clearForceSites, forceGenerateStructure, testaRetomada } from "../world/placement";
import { countItem } from "../ui/menu";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";
import { ate, wait } from "./experimento_util";

const R = 50;
const LUZ = /^fendas:luz_/;
/** o que não atrapalha os pés */
const PASSA = /:air$|structure_void|light_block|^fendas:luz_|short_grass|tall_grass|fern|flower|vine|carpet|lever|snow_layer|candle|hanging_roots|cobweb|chain|fendas:corrente|torch|lantern|sign|button|pressure/;

/** quem está de pé em (x, y, z) */
function dePe(dim: Dimension, x: number, y: number, z: number): boolean {
  const t = (dy: number) => dim.getBlock({ x, y: y + dy, z })?.typeId ?? "minecraft:air";
  return PASSA.test(t(0)) && PASSA.test(t(1)) && !PASSA.test(t(-1)) && !/water|lava|fence|_wall$/.test(t(-1));
}
/** caminho a pé: sobe até um degrau, desce até 3; `fechado` = células que não se cruzam */
async function anda(dim: Dimension, de: Vector3, ate_: (p: Vector3) => boolean, o: Vector3, fechado: (x: number, z: number) => boolean): Promise<Vector3 | undefined> {
  const visto = new Set<string>([`${de.x},${de.y},${de.z}`]);
  const fila: Vector3[] = [de];
  for (let i = 0; i < fila.length; i++) {
    const p = fila[i];
    if (ate_(p)) return p;
    if (i % 600 === 599) await wait(1);
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const x = p.x + dx,
        z = p.z + dz;
      if (Math.abs(x - o.x) > R - 2 || Math.abs(z - o.z) > R - 2 || fechado(x, z)) continue;
      for (const dy of [1, 0, -1, -2, -3]) {
        const k = `${x},${p.y + dy},${z}`;
        if (visto.has(k) || !dePe(dim, x, p.y + dy, z)) continue;
        visto.add(k);
        fila.push({ x, y: p.y + dy, z });
        break;
      }
    }
  }
  return undefined;
}

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simlaboratorio]", n, x ? "— " + x : ""));
  log("----- sim laboratorio começou -----");
  const dim = world.getDimension("overworld");
  const gente: Player[] = [];
  try {
    if (!temArte()) throw new Error("a arte do laboratório não foi juntada (VILA_LAYOUTS)");
    for (const [nome, desloca, encosta] of [["plano", 4000, false], ["encosta", 4300, true]] as const) {
      const X = TEST_ZONE_X + desloca,
        Z = TEST_ZONE_Z + 1700,
        G = 100;
      await withArea(dim, "simlab" + nome, { x: X - R, y: G - 30, z: Z - R }, { x: X + R, y: G + 50, z: Z + R }, async () => {
        await wait(20);
        for (let y = G - 24; y < G + 30; y += 6) {
          dim.fillBlocks(new BlockVolume({ x: X - R, y, z: Z - R }, { x: X + R - 1, y: Math.min(G + 29, y + 2), z: Z + R - 1 }), "minecraft:air");
          dim.fillBlocks(new BlockVolume({ x: X - R, y: y + 3, z: Z - R }, { x: X + R - 1, y: Math.min(G + 29, y + 5), z: Z + R - 1 }), "minecraft:air");
          await wait(1);
        }
        // plano: um tablado em G. Encosta: o chão desce 14 blocos da frente para o fundo, em degraus
        for (let z = Z - R; z < Z + R; z += 4) {
          const h = encosta ? G + 6 - Math.round(((z - (Z - R)) / (2 * R)) * 14) : G;
          dim.fillBlocks(new BlockVolume({ x: X - R, y: h - 1, z }, { x: X + R - 1, y: h, z: Math.min(Z + R - 1, z + 3) }), "minecraft:grass_block");
          await wait(1);
        }
        const center = await forceGenerateStructure(LAB_ID, { x: X, y: G, z: Z });
        check(`${nome}: a obra nasce`, !!center, center ? `${center.x},${center.y},${center.z}` : "");
        if (!center) return;
        await wait(20);
        const o = pontoNoMundo(center, { dx: 0, dy: 0, dz: 0 });
        const em = (p: { dx: number; dy: number; dz: number }) => pontoNoMundo(center, p);
        const tipo = (q: Vector3) => dim.getBlock(q)?.typeId ?? "?";
        check(`${nome}: baús no lugar`, bausDe(center).every((q) => tipo(q) === "minecraft:chest"), bausDe(center).map(tipo).join());
        check(`${nome}: a alavanca no lugar`, tipo(em(OBRA.alavanca)) === "minecraft:lever", tipo(em(OBRA.alavanca)));
        // arena livre e plana
        const a = em(OBRA.arena);
        const coberta = (dx: number, dz: number) => OBRA.coberturas.some((c) => a.x + dx >= em(c.de).x && a.x + dx <= em(c.ate).x && a.z + dz >= em(c.de).z && a.z + dz <= em(c.ate).z);
        const ruins: string[] = [];
        for (let dx = -LABORATORIO.meio; dx <= LABORATORIO.meio; dx++)
          for (let dz = -LABORATORIO.meio; dz <= LABORATORIO.meio; dz++) {
            const piso = tipo({ x: a.x + dx, y: a.y - 1, z: a.z + dz });
            if (PASSA.test(piso) || /water|lava/.test(piso)) ruins.push(`piso ${dx},${dz} ${piso}`);
            if (!coberta(dx, dz)) for (let h = 0; h < 3; h++) if (!PASSA.test(tipo({ x: a.x + dx, y: a.y + h, z: a.z + dz }))) ruins.push(`${dx},${h},${dz} ${tipo({ x: a.x + dx, y: a.y + h, z: a.z + dz })}`);
          }
        check(`${nome}: arena de 31x31 plana e livre`, !ruins.length, `${ruins.length}: ${ruins.slice(0, 6).join("; ")}`);
        // o caminho que ele faz saindo do tanque
        const s = sitioDe(center);
        const t = ponto(s, LABORATORIO.tanque);
        const trava: string[] = [];
        for (let z = Math.floor(t.z); z >= a.z + LABORATORIO.meio; z--) if (!dePe(dim, Math.floor(t.x), a.y, z)) trava.push(`${z - a.z}`);
        check(`${nome}: do tanque ao piso, nada no caminho dele`, !trava.length, trava.join());
        // caminho a pé e boca única
        const chegada = em(OBRA.entrance);
        const noMeio = (p: Vector3) => Math.abs(p.x - a.x) <= 2 && Math.abs(p.z - a.z) <= 2 && p.y === a.y;
        check(`${nome}: da entrada se chega à arena a pé`, !!(await anda(dim, chegada, noMeio, o, () => false)));
        const boca = { de: em(OBRA.boca.de), ate: em(OBRA.boca.ate) };
        const naBoca = (x: number, z: number) => x >= boca.de.x && x <= boca.ate.x && z >= boca.de.z - 1 && z <= boca.de.z;
        const fuga = await anda(dim, { x: a.x, y: a.y, z: a.z }, (p) => Math.abs(p.x - chegada.x) <= 1 && Math.abs(p.z - chegada.z) <= 1, o, naBoca);
        check(`${nome}: a boca é a única saída a pé`, !fuga, fuga ? `${fuga.x},${fuga.y},${fuga.z}` : "");
        // luzes
        let luzes = 0;
        for (const l of [...OBRA.luzes, ...OBRA.brilhos, ...OBRA.escuro]) if (LUZ.test(tipo(em(l)))) luzes++;
        check(`${nome}: luzes acesas`, luzes >= OBRA.escuro.length * 0.8, `${luzes} de ${OBRA.luzes.length + OBRA.brilhos.length + OBRA.escuro.length}`);
        if (encosta) {
          const ocas: string[] = [];
          for (let dx = -20; dx <= 20; dx += 4)
            for (let dz = 0; dz <= 24; dz += 4) {
              const q = { x: o.x + dx, y: o.y + OBRA.fundo, z: o.z + dz };
              if (!PASSA.test(tipo(q)) && PASSA.test(tipo({ ...q, y: q.y - 1 }))) ocas.push(`${dx},${dz}`);
            }
          check("encosta: nada suspenso sob a base", !ocas.length, ocas.slice(0, 8).join(" "));
          return;
        }
        // ---- baús e alavanca, uma vez, no plano ----
        const novo = async (n: string, q: Vector3) => {
          const p = spawnSimulatedPlayer({ dimension: dim, x: q.x, y: q.y, z: q.z }, n + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
          p.nameTag = n;
          gente.push(p);
          await wait(25);
          setClass(p, "guerreiro");
          return p;
        };
        const p = await novo("Zelador", { x: a.x + 0.5, y: a.y, z: a.z + 0.5 });
        const q = await novo("Ajudante", { x: a.x + 2.5, y: a.y, z: a.z + 0.5 });
        const vivos = system.runInterval(() => gente.forEach((j) => living(j) && (health(j)!.resetToMaxValue(), j.addEffect("resistance", 100, { amplifier: 4, showParticles: false }))), 5);
        try {
          gente.forEach((j) => j.getComponent("minecraft:inventory")!.container!.clearAll());
          const penas = (j: Player) => countItem(j, "fendas:pena_celeste");
          check("cada um abre o baú uma vez", abreBau(p, center, 0) && abreBau(q, center, 0) && !abreBau(p, center, 0) && penas(p) > 0 && penas(q) > 0, `${penas(p)}/${penas(q)}`);
          let conta = 0;
          for (let v = 0; v < 8; v++) conta = Math.max(conta, ar(p, center, v));
          check("fumaça e bolhas com teto", conta > 0 && conta <= TETO_AR, `${conta}`);
          check("a obra pronta entra na lista de arenas", prontos(true).some((x) => x.center.x === center.x) && fontesDeSitios.some((f) => f().some((x) => x.key === s.key)));
          const lev = em(OBRA.alavanca);
          check("a alavanca começa a luta", puxaAlavanca(p, lev) && experimentoTeste.lutas.has(s.key));
          const L = experimentoTeste.lutas.get(s.key);
          if (L) {
            check("a alavanca não vira", tipo(lev) === "minecraft:lever");
            await ate(() => !L.entrando, 400);
            check("ele sai do tanque e chega ao piso", !L.entrando && Math.abs(L.e.location.z - a.z) <= LABORATORIO.meio + 1, `${(L.e.location.x - a.x).toFixed(1)},${(L.e.location.z - a.z).toFixed(1)}`);
            await ate(() => !!nevoaTeste.arenas.get(L.id)?.fechada, 200);
            check("a névoa fecha na boca", !!nevoaTeste.arenas.get(L.id)?.fechada && !!nevoaTeste.arenas.get(L.id)?.v.porta);
            experimentoTeste.acaba(L);
          }
          check("desfeita, nada sobra", !dim.getEntities({ tags: [TAG], location: s.center, maxDistance: 60 }).length);
        } finally {
          system.clearRun(vivos);
          gente.forEach((j) => (j as unknown as { disconnect(): void }).disconnect());
          gente.length = 0;
        }
        // ---- reinício no meio da obra: retoma no mesmo lugar ----
        dim.getBlock(em(OBRA.alavanca))?.setType("minecraft:air");
        const rec = await testaRetomada(LAB_ID, center);
        await wait(20);
        check("depois de um reinício a obra é refeita no mesmo lugar", rec?.status === "done" && tipo(em(OBRA.alavanca)) === "minecraft:lever", `${rec?.status}, ${tipo(em(OBRA.alavanca))}`);
      });
    }
  } catch (e) {
    fails++;
    log("ERRO [simlaboratorio]", String(e), (e as Error).stack ?? "");
  }
  for (const L of [...experimentoTeste.lutas.values()]) experimentoTeste.acaba(L);
  for (const j of gente) (j as unknown as { disconnect(): void }).disconnect();
  clearForceSites();
  log(`===== SIM (laboratorio) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simlaboratorio") void run();
});
