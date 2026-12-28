/** Modo cinema com um boneco no lugar do cinegrafista: todas as cenas em modo rápido, sobras, estado devolvido e 'para'.
 *  scriptevent fendas:simcinema (SÓ no mundo de teste; alguns minutos) */
import { GameMode, InputPermissionCategory, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { camOcupada } from "../core/camera";
import { DIM_ARQ, foraDeCena, log } from "../core/util";
import { TAG_CINE, areas, estadoGuardado, para, roda, rodando } from "./cinema";
import { CENAS } from "./cinema_cenas";
import { colunas } from "../world/lugares_poder_feixe";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

/** ids e ordem de trailer/CONTRATO.md */
const CONTRATO =
  "vista_vila vista_castelo vista_academia vista_coven vista_poder povos armaduras vestidos combate_espada combate_pesado tecnica_katana tecnica_foice magia_fogo magia_raio magia_gelo magia_agua magia_lua artefatos vassouras trinco caldeirao chefe_rei chefe_rainha chefe_devorador chefe_cleriga chefe_experimento chefe_irmas chefe_reitor grupo_final";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x: unknown = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcinema]", n, String(x)));
  log("----- sim cinema começou -----");
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X - 400, 200, TEST_ZONE_Z + 6000];
  let q: Player | undefined;
  try {
    dim.runCommand(`tickingarea add ${X - 8} ${Y - 4} ${Z - 8} ${X + 8} ${Y + 8} ${Z + 8} simcine true`);
    await wait(40);
    dim.getBlock({ x: X, y: Y - 1, z: Z })?.setType("minecraft:stone");
    const p = (q = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z + 0.5 }, "Camera" + (system.currentTick % 1000), GameMode.Survival) as unknown as Player);
    await wait(25);
    p.addEffect("speed", 20000, { amplifier: 1, showParticles: false });
    await wait(5);
    const g = world.gameRules as unknown as Record<string, boolean>;
    const foto = () => ({
      modo: p.getGameMode(),
      dim: p.dimension.id,
      anda: p.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Movement),
      efeito: !!p.getEffect("speed"),
      regras: [g.doDayLightCycle, g.doWeatherCycle, g.doMobSpawning, g.sendCommandFeedback, g.showDeathMessages].join(),
    });
    const antes = foto();
    const lugar = { ...p.location };
    const sobras = () => [dim, world.getDimension(DIM_ARQ)].flatMap((d) => d.getEntities({ tags: [TAG_CINE] })).length;
    const voltou = (quando: string, hora: number) => {
      const agora = foto();
      check(`${quando}: cinegrafista como antes`, JSON.stringify(agora) === JSON.stringify(antes), `${JSON.stringify(antes)} -> ${JSON.stringify(agora)}`);
      const d = Math.hypot(p.location.x - lugar.x, p.location.y - lugar.y, p.location.z - lugar.z);
      check(`${quando}: no mesmo lugar`, d < 2, d.toFixed(1));
      check(`${quando}: hora devolvida`, Math.abs(world.getAbsoluteTime() - hora) < 200, `${hora} -> ${world.getAbsoluteTime()}`);
      check(`${quando}: nada preso`, !foraDeCena.has(p.id) && !camOcupada.has(p.id) && !estadoGuardado() && !rodando());
      check(`${quando}: sem sobras`, !areas.size && !sobras(), `áreas ${[...areas].join()} entidades ${sobras()}`);
    };

    const cenas = CENAS();
    check("ids e ordem do contrato", cenas.map((c) => c.id).join(" ") === CONTRATO, cenas.map((c) => c.id).join(" "));
    let hora = world.getAbsoluteTime();
    const R = await roda(p, cenas, { rapido: true, boneco: true });
    check("todas as cenas foram tentadas", R.length === cenas.length, `${R.length} de ${cenas.length}`);
    for (const r of R) {
      const c = cenas.find((x) => x.id === r.id)!;
      if (!r.ok) check(`${r.id}: só vista pode ser pulada, e só por não existir`, !!c.vista && r.motivo.startsWith("não há"), r.motivo);
      else check(`${r.id}: montou os atores`, r.atores >= c.atores, `${r.atores} de ${c.atores}`);
      check(`${r.id}: sem exceção`, !r.erros.length, r.erros.join(" | "));
      check(`${r.id}: nada sobrou`, !r.sobrou.length, r.sobrou.join());
    }
    // vista pulada por não haver o lugar não é erro, mas também não foi testada: fica dito
    log("[simcinema] VISTAS", R.filter((r) => cenas.find((c) => c.id === r.id)?.vista).map((r) => `${r.id} ${r.ok ? "filmada" : "PULADA: " + r.motivo}`).join(" | "));
    voltou("fim da rodada", hora);
    await wait(60);
    check("o feixe da cena apagou", !colunas().cinema);

    // ---- 'para' no meio de uma cena ----
    hora = world.getAbsoluteTime();
    const meio = roda(
      p,
      cenas.filter((c) => c.id === "povos" || c.id === "armaduras"),
      { rapido: true, boneco: true, semConstruir: true }
    );
    await wait(130);
    check("para: estava rodando", rodando() && estadoGuardado() && p.getGameMode() === GameMode.Spectator);
    para();
    const R2 = await meio;
    check("para: não segue para a cena seguinte", R2.length === 1, R2.map((r) => `${r.id} ${r.motivo}`).join());
    await wait(20);
    voltou("para", hora);
  } catch (e) {
    fails++;
    log("ERRO [simcinema]", String(e), (e as Error).stack ?? "");
  }
  para();
  try {
    (q as unknown as { disconnect(): void } | undefined)?.disconnect();
    dim.getBlock({ x: X, y: Y - 1, z: Z })?.setType("minecraft:air");
    dim.runCommand("tickingarea remove simcine");
  } catch (e) {
    log("[simcinema] limpeza falhou", String(e));
  }
  log(`===== SIM (cinema) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcinema") void run();
});
