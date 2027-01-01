/**
 * Prêmio de chefe é de todos que estão no mundo (boss/premiados.ts): na sala, caído, longe em outra dimensão.
 * A experiência é só de quem lutou, mesmo caído. scriptevent fendas:simpremiados (SÓ no mundo de teste)
 */
import { BlockVolume, Entity, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { premiaAtor } from "../boss/ator";
import { premiaExperimento } from "../boss/experimento";
import { premiaIrmas } from "../boss/irmas";
import { premiaReitor } from "../boss/reitor";
import { onDeath as zefiraMorreu } from "../boss/zefira";
import { CONQUISTA } from "../build/fontes";
import { getData } from "../core/data";
import { caido, entregaPendentes } from "../core/entregas";
import { dealDamage, living, log } from "../core/util";
import { materialDoChefe } from "../realm/armaduras";
import { clearStaleSitesNear, registerBossSite } from "../world/dungeons";
import { clearForceSites } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const inv = (p: Player) => p.getComponent("minecraft:inventory")!.container!;
const conta = (p: Player, id: string) => Array.from({ length: inv(p).size }, (_, i) => inv(p).getItem(i)).reduce((n, it) => n + (it?.typeId === id ? it.amount : 0), 0);
const naFila = (p: Player, id: string) => (getData(p).entregas ?? []).some((f) => f.startsWith("item:" + id));
const xp = (p: Player) => getData(p).lvl * 1e6 + getData(p).xp;
const enche = (p: Player) => {
  for (let i = 0; i < inv(p).size; i++) inv(p).setItem(i, new ItemStack("minecraft:dirt", 64));
};

async function run(): Promise<void> {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simpremiados]", n, x ? "— " + x : ""));
  log("===== SIM (premiados) =====");
  const dim = world.getDimension("overworld");
  const base = { x: TEST_ZONE_X + 26500, y: 100, z: TEST_ZONE_Z + 3000 };
  const gente: Player[] = [];
  const antes = CONQUISTA.ligada;
  const area = "fendas_simpremiados";
  const cria = async (nome: string) => {
    const p = spawnSimulatedPlayer({ dimension: dim, x: base.x + 0.5 + gente.length, y: base.y + 1, z: base.z + 6.5 }, nome + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
    gente.push(p);
    await wait(60); // o kit de boas-vindas chega aos 40
    inv(p).clearAll();
    return p;
  };
  try {
    await world.tickingAreaManager.createTickingArea(area, { dimension: dim, from: { x: base.x - 24, y: 90, z: base.z - 24 }, to: { x: base.x + 24, y: 110, z: base.z + 24 } });
    dim.fillBlocks(new BlockVolume({ x: base.x - 16, y: base.y, z: base.z - 16 }, { x: base.x + 16, y: base.y, z: base.z + 16 }), "minecraft:stone");
    for (let y = 1; y <= 8; y++) dim.fillBlocks(new BlockVolume({ x: base.x - 16, y: base.y + y, z: base.z - 16 }, { x: base.x + 16, y: base.y + y, z: base.z + 16 }), "minecraft:air");
    const A = await cria("Errante"), B = await cria("Parceiro"), C = await cria("Curioso");
    CONQUISTA.ligada = true;

    // ---- um salão de verdade: A na sala, B lutou e está caído, C em outra dimensão com a mochila cheia ----
    const mat = materialDoChefe("guardiao_gelo")!;
    const arena = { x: base.x + 0.5, y: base.y + 1, z: base.z + 0.5 };
    clearStaleSitesNear(arena, 30);
    C.teleport({ x: 0, y: 200, z: 0 }, { dimension: world.getDimension("nether") });
    await wait(20);
    for (const p of [A, B]) {
      p.addEffect("resistance", 1200, { amplifier: 5, showParticles: false });
      p.teleport({ x: arena.x + (p === A ? 0 : 2), y: arena.y, z: arena.z + 5 });
    }
    registerBossSite({ siteId: `dungeon_cripta_neve:force:premiados${system.currentTick}`, kind: "guardiao_gelo", label: "Teste", arena, radius: 9 });
    let e: Entity | undefined;
    for (let i = 0; i < 12 && !e; i++) {
      await wait(20);
      e = dim.getEntities({ location: arena, maxDistance: 20, tags: ["fendas_boss_arena"] }).find(living);
    }
    check("o chefe nasceu", !!e);
    if (!e) throw new Error("sem chefe");
    for (const p of [A, B]) {
      dealDamage(e, 4, p);
      await wait(15);
    }
    B.removeEffect("resistance");
    B.kill();
    await wait(10);
    inv(B).clearAll();
    enche(C);
    check("preparo: B caído, C em outra dimensão", caido(B) && C.dimension.id !== A.dimension.id, `${caido(B)} ${C.dimension.id}`);
    const x0 = gente.map(xp);
    for (let i = 0; i < 60 && living(e); i++) {
      e.applyDamage(9999, { cause: "entityAttack" as never, damagingEntity: A as unknown as Entity });
      await wait(2);
    }
    await wait(20);
    const x1 = gente.map(xp);
    const estado = () => gente.map((p) => `${p.name}: ${conta(p, mat)} na mochila, fila ${JSON.stringify(getData(p).entregas ?? [])}`).join(" | ");
    check("na sala: recebe na hora", !living(e) && conta(A, mat) > 0, estado());
    check("caído: nada na mochila, o prêmio espera na fila", conta(B, mat) === 0 && naFila(B, mat), estado());
    const noChaoDeC = C.dimension.getEntities({ type: "minecraft:item" }).some((i) => i.getComponent("minecraft:item")?.itemStack.typeId === mat);
    check("longe, mochila cheia: o prêmio não se perde", naFila(C, mat) || noChaoDeC || conta(C, mat) > 0, `${estado()} chão ${noChaoDeC}`);
    const PENA = "fendas:pena_celeste";
    check("as penas do chefe também vão para todos", conta(A, PENA) >= 10 && naFila(B, PENA) && naFila(C, PENA), estado());
    check("cada um ganhou uma habilidade do chefe", gente.every((p) => (getData(p).conquistas ?? []).length > 0), gente.map((p) => (getData(p).conquistas ?? []).length).join());
    check("XP: quem lutou ganha, também caído", x1[0] > x0[0] && x1[1] > x0[1], `${x1[0] - x0[0]} ${x1[1] - x0[1]}`);
    check("XP: quem não lutou não ganha", x1[2] === x0[2], String(x1[2] - x0[2]));
    (B as unknown as { respawn(): void }).respawn();
    await wait(60);
    B.teleport({ x: arena.x, y: arena.y, z: arena.z + 5 }, { dimension: dim });
    await wait(10);
    entregaPendentes(B);
    check("ao se levantar, o prêmio chega uma vez só", !caido(B) && conta(B, mat) === conta(A, mat) && !naFila(B, mat), estado());

    // ---- chefes de luta própria e a Zéfira: todos recebem, com a luta contando só A ----
    const so = new Set([A.id]);
    for (const [nome, premia, premio] of [
      ["Reitor", () => premiaReitor("t1", so), "fendas:cera_do_reitor"],
      ["Experimento", () => premiaExperimento("t2", so), "minecraft:diamond"],
      ["Três Irmãs", () => premiaIrmas("t3", so), "minecraft:diamond"],
      ["Último Ator", () => premiaAtor("t4", so), "minecraft:diamond"],
      ["Zéfira", () => zefiraMorreu(e!), "fendas:coracao_tempestade"],
    ] as [string, () => void, string][]) {
      for (const p of gente) inv(p).clearAll();
      const de = gente.map(xp);
      premia();
      await wait(5);
      check(`${nome}: todos recebem`, gente.every((p) => conta(p, premio) > 0), gente.map((p) => conta(p, premio)).join());
      check(`${nome}: XP não vai para quem não lutou`, xp(C) === de[2], String(xp(C) - de[2]));
    }
  } catch (e) {
    fails++;
    log("ERRO [simpremiados]", String(e), (e as Error).stack ?? "");
  } finally {
    CONQUISTA.ligada = antes;
  }
  for (const p of gente) {
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  }
  try {
    world.tickingAreaManager.removeTickingArea(area);
  } catch {}
  clearForceSites();
  log(`===== SIM (premiados) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpremiados") void run();
});
