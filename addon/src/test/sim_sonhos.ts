/** Sonhos: regras de sorteio, interrupção por dano e dois bonecos dormindo de verdade. scriptevent fendas:simsonhos */
import { BlockPermutation, GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getData } from "../core/data";
import { log } from "../core/util";
import { SONHOS, estaSonhando, falhas, idSonho, noite, repetidosDe, sonha, sonhosDe } from "../quests/sonhos";
import { withArea } from "../realm/arquipelago";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simsonhos]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 300, 220, TEST_ZONE_Z + 300];
  const hora = world.getTimeOfDay();
  const ps: Player[] = [];
  const zera = (raca = "herdeiro") => ps.forEach((p) => Object.assign(getData(p), { race: raca, pistas: [], pistasNovas: [], noitesSecas: 0 }));
  try {
    await withArea(dim, "simsonho", { x: X - 8, y: Y - 2, z: Z - 8 }, { x: X + 8, y: Y + 4, z: Z + 8 }, async () => {
      await wait(20);
      for (let x = -4; x <= 4; x++) for (let z = -4; z <= 4; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      for (const [i, n] of ["Andarilho", "Questeiro"].entries()) ps.push(spawnSimulatedPlayer({ dimension: dim, x: X + i * 2 + 0.5, y: Y, z: Z - 1.5 }, n + (system.currentTick % 1000), GameMode.Survival) as unknown as Player);
      await wait(30);

      zera();
      check("textos completos", SONHOS.every((s) => s.cenas.length === 3 && s.nota && s.nome.length <= 26 && s.cenas.every((c) => c.length <= 60)), `${SONHOS.length} sonhos`);
      for (const r of ["herdeiro", "shadar", "mudapele", "feerico", "ventano", "forjado"]) {
        zera(r);
        check(`${r}: só sonhos do povo`, sonhosDe(ps[0]).length === 2 && sonhosDe(ps[0]).every((s) => s.povo === r));
      }
      zera();
      const j = noite(ps, () => 0.01);
      check("compartilhado: o mesmo para os dois", j.size === 2 && !!j.get(ps[0].id)?.junto && j.get(ps[0].id) === j.get(ps[1].id));
      check("quem dorme só nunca tem o compartilhado", !noite([ps[0]], () => 0.01).get(ps[0].id)?.junto);
      zera();
      let secas = 0;
      while (!noite([ps[0]], () => 0.99).size && secas < 20) secas++;
      check("nunca passa de três noites sem sonho", secas === 3, String(secas));
      getData(ps[0]).pistas!.push("lugar:mina_batidas");
      check("pista abre sonho novo", sonhosDe(ps[0]).some((s) => s.pista === "lugar:mina_batidas"));

      // o caso do Luis: já viu todos os sonhos do povo
      zera("ventano");
      getData(ps[0]).pistas!.push("sonho:v_canto", "sonho:v_avos");
      check("sem sonho novo, os antigos podem voltar", sonhosDe(ps[0]).length === 0 && repetidosDe(ps[0]).length === 2);
      secas = 0;
      while (!noite([ps[0]], () => 0.99).size && secas < 20) secas++;
      check("e voltam em até cinco noites", secas === 5, String(secas));

      zera();
      sonha(ps[0], SONHOS[0]);
      await wait(20);
      ps[0].isSneaking = true;
      await wait(8);
      check("agachar acorda", !estaSonhando(ps[0]) && !getData(ps[0]).pistas!.length);
      ps[0].isSneaking = false;
      await wait(10);
      sonha(ps[0], SONHOS[0]);
      await wait(20);
      check("sonho começou", estaSonhando(ps[0]));
      ps[0].applyDamage(1);
      await wait(5);
      check("dano acorda", !estaSonhando(ps[0]) && !getData(ps[0]).pistas!.length);
      sonha(ps[1], SONHOS[0]);
      await wait(260);
      check("sonho inteiro vai para o Diário", !estaSonhando(ps[1]) && getData(ps[1]).pistas!.includes(idSonho(SONHOS[0])));

      check("tela escura aceita pelo jogo", falhas.tela === 0, String(falhas.tela));

      // noite de verdade
      zera();
      ps.forEach((p) => (getData(p).noitesSecas = 9));
      for (const i of [0, 1]) {
        dim.getBlock({ x: X + i * 2, y: Y, z: Z })?.setPermutation(BlockPermutation.resolve("minecraft:bed", { direction: 0, head_piece_bit: false }));
        dim.getBlock({ x: X + i * 2, y: Y, z: Z + 1 })?.setPermutation(BlockPermutation.resolve("minecraft:bed", { direction: 0, head_piece_bit: true }));
      }
      world.setTimeOfDay(14000);
      await wait(20);
      for (const [i, p] of ps.entries()) (p as unknown as { interactWithBlock(l: object): boolean }).interactWithBlock({ x: X + i * 2, y: Y, z: Z });
      await wait(20);
      const deitados = ps.filter((p) => p.isSleeping).length;
      check("os dois deitaram", deitados === 2, String(deitados));
      if (deitados === 2) {
        for (let i = 0; i < 40 && ps.some((p) => p.isSleeping); i++) await wait(10);
        check("a noite passou", world.getTimeOfDay() < 3000, String(world.getTimeOfDay()));
        await wait(30);
        check("os dois sonharam ao acordar", ps.every(estaSonhando));
        await wait(260);
        check("os sonhos ficaram no Diário", ps.every((p) => getData(p).pistas!.some((q) => q.startsWith("sonho:"))));
      }
      for (let x = -4; x <= 4; x++) for (let z = -4; z <= 4; z++) for (const y of [0, -1]) dim.getBlock({ x: X + x, y: Y + y, z: Z + z })?.setType("minecraft:air");
    });
  } catch (e) {
    fails++;
    log("ERRO [simsonhos]", String(e), (e as Error)?.stack ?? "");
  }
  world.setTimeOfDay(hora);
  for (const p of ps) (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (sonhos) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simsonhos") void run();
});
