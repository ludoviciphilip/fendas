/** Primeira história do começo ao fim, numa vila de teste, com os três finais. scriptevent fendas:simhistoria */
import { GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getData, worldGet, worldSet } from "../core/data";
import { distXZ, log } from "../core/util";
import { cuidaDeQuemEspera, estado, falaComQuemEspera, instala, paginaHistoria, paraTeste, pinta, pistas, posEspera, procura, salva, temaDaVila } from "../quests/historia1";
import { le } from "../quests/pistas_mundo";
import { decidida, decisoes, emVotacao, vota } from "../quests/votacao";
import { awaitJob, withArea } from "../realm/arquipelago";
import { allVillages } from "../world/villages";
import { forceGenerateStructure } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simhistoria]", n, x));
  const dim = world.getDimension("overworld");
  const antes = { e: estado(), d: decisoes(), a: worldGet("votacoes_adiadas", {}), h: world.getTimeOfDay() };
  const ps: Player[] = [];
  try {
    let c: Vector3 | undefined;
    for (let t = 0; t < 14 && !c; t++) {
      const q = { x: TEST_ZONE_X + 1500 + t * 260, z: TEST_ZONE_Z + 9800 };
      let firme = false;
      await withArea(dim, "simhis_p", { x: q.x - 40, y: 60, z: q.z - 40 }, { x: q.x + 40, y: 70, z: q.z + 40 }, async () => {
        await wait(10);
        firme = [[0, 0], [38, 0], [-38, 0], [0, 38], [0, -38]].every(([a, b]) => {
          const g = dim.getTopmostBlock({ x: q.x + a, z: q.z + b });
          return !!g && !/water|kelp|seagrass|ice/.test(g.typeId) && g.y > 60;
        });
      });
      if (firme) c = await forceGenerateStructure("vila_herdeiro", { ...q, y: 80 });
    }
    check("vila gerada", !!c);
    if (!c) throw new Error("sem vila");
    const C = c;
    await withArea(dim, "simhis", { x: C.x - 48, y: C.y - 4, z: C.z - 48 }, { x: C.x + 48, y: C.y + 30, z: C.z + 48 }, async () => {
      await wait(60);
      const vila = allVillages().find((v) => distXZ(v.center, C) < 8)!;
      check("vila registrada", !!vila);
      const out: { l?: Vector3 | null } = {};
      await awaitJob(procura(dim, C, out));
      check("há terreno livre", !!out.l, JSON.stringify(out.l));
      if (!out.l) return;
      const L = out.l;
      for (const [i, n] of ["Andarilho", "Questeiro", "Cacador"].entries()) ps.push(spawnSimulatedPlayer({ dimension: dim, x: L.x + i, y: L.y + 1, z: L.z + 1 }, n + ((system.currentTick + i * 7) % 1000), GameMode.Creative) as unknown as Player);
      await wait(30);

      for (const final of [0, 1, 2]) {
        salva(undefined);
        worldSet("decisoes", antes.d.filter((d) => d.id !== "historia1"));
        ps.forEach(paraTeste.esquece);
        const e = instala(dim, vila.id, C, L);
        const chao = e.antes.filter((a) => a[1] === L.y).length;
        check(`[${final}] alicerce montado`, chao > 25, `${chao} blocos`);
        check(`[${final}] sem pistas, nada no Diário e nenhum assunto novo`, !paginaHistoria(ps[0]) && !temaDaVila(ps[0], { tag: "x", role: "morador", raceId: "herdeiro", center: C }));
        const lugares = pistas(dim, e, vila);
        check(`[${final}] três pistas no lugar`, lugares.length === 3 && lugares.every(([pos, q]) => dim.getBlock(pos)?.typeId === "fendas:" + q.forma), lugares.map(([q]) => Math.round(distXZ(q, L))).join());

        world.setTimeOfDay(18000);
        cuidaDeQuemEspera(dim, e, ps);
        check(`[${final}] ninguém espera antes da pista`, !dim.getEntities({ tags: [paraTeste.TAG] }).length);
        le(ps[0], lugares[0][0]);
        check(`[${final}] quem está perto aprende`, ps.every((p) => getData(p).pistas!.includes(paraTeste.PISTAS[0])));
        cuidaDeQuemEspera(dim, e, ps);
        cuidaDeQuemEspera(dim, e, ps);
        await wait(5);
        const n = dim.getEntities({ tags: [paraTeste.TAG] });
        check(`[${final}] uma pessoa espera à noite`, n.length === 1 && distXZ(n[0].location, posEspera(e)) < 2, String(n.length));
        const falas: string[] = [];
        await falaComQuemEspera(ps[0], async (f, r) => (falas.push(f), r.length === 3 && falas.length < 3 ? falas.length - 1 : r.length - 1));
        check(`[${final}] sem pistas bastantes, não conta`, falas.length === 3 && !emVotacao());

        const tema = temaDaVila(ps[0], { tag: "x", role: "guarda", raceId: "herdeiro", center: C });
        tema?.ouviu();
        le(ps[0], lugares[1][0]);
        check(`[${final}] a vila tem assunto novo`, !!tema && getData(ps[0]).pistas!.includes(paraTeste.PISTAS[3]));
        await falaComQuemEspera(ps[0], async () => 0);
        check(`[${final}] com três pistas, abre a votação`, emVotacao());
        ps.forEach((p) => vota(p.id, final));
        await wait(30);
        check(`[${final}] decidida`, estado()?.fase === final && !!decidida("historia1") && !emVotacao());
        if (!estado()!.pintado) pinta(dim, estado()!, vila);
        const tipos = new Map<string, number>();
        for (let u = -3; u <= 3; u++) for (let v = -3; v <= 3; v++) for (const y of [0, 1]) {
          const id = dim.getBlock({ x: L.x + u, y: L.y + y, z: L.z + v })!.typeId.slice(10);
          tipos.set(id, (tipos.get(id) ?? 0) + 1);
        }
        const flores = [...tipos].filter(([k]) => /poppy|tulip|daisy|dandelion|cornflower|bluet/.test(k)).reduce((s, [, q]) => s + q, 0);
        const velas = tipos.get("candle") ?? 0, pedra = tipos.get("cobblestone") ?? 0;
        check(`[${final}] o terreno mudou`, final === 0 ? flores > 3 && velas === 3 && pedra > 0 : final === 1 ? flores > 3 && !velas && !pedra : !flores && velas === 1 && pedra > 0, [...tipos].map(([k, q]) => k + ":" + q).join(" "));
        cuidaDeQuemEspera(dim, estado()!, ps);
        await wait(3);
        check(`[${final}] quem espera ${final === 2 ? "continua" : "parte"}`, dim.getEntities({ tags: [paraTeste.TAG] }).length === (final === 2 ? 1 : 0));
        check(`[${final}] a vila fala diferente e o Diário fecha`, !!temaDaVila(ps[0], { tag: "x", role: "morador", raceId: "herdeiro", center: C }) && !!paginaHistoria(ps[0])?.sei().includes("terminou"));
        // limpa para o próximo final
        const f = estado()!;
        for (let u = -4; u <= 4; u++) for (let v = -6; v <= 6; v++) for (const [a, b] of [[u, v], [v, u]]) {
          const b1 = dim.getBlock({ x: L.x + a, y: L.y + 1, z: L.z + b });
          if (b1 && /candle|poppy|tulip|daisy|dandelion|cornflower|bluet|marca|bilhete|wall|campfire/.test(b1.typeId)) b1.setType("minecraft:air");
        }
        for (const [x, y, z, id] of f.antes) dim.getBlock({ x, y, z })?.setType(id);
        dim.getEntities({ tags: [paraTeste.TAG] }).forEach((q) => q.remove());
        await wait(10);
      }
    });
  } catch (e) {
    fails++;
    log("ERRO [simhistoria]", String(e), (e as Error)?.stack ?? "");
  }
  salva(antes.e);
  worldSet("decisoes", antes.d);
  worldSet("votacoes_adiadas", antes.a);
  world.setTimeOfDay(antes.h);
  for (const p of ps) (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (historia) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simhistoria") void run();
});
