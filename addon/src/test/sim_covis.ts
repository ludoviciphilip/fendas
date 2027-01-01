/**
 * Mini-chefes do Arquipélago: o prêmio do covil é de todos que estão no mundo (boss/premiados.ts).
 * São dois selos por pessoa: o do corpo do mini-chefe (MOBS.drops) e o do covil. Em cada um dos três covis: A na ilha mata, B está caído, C em outra dimensão com a mochila cheia.
 * scriptevent fendas:simcovis (SÓ no mundo de teste)
 */
import { Entity, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getData } from "../core/data";
import { caido, entregaPendentes } from "../core/entregas";
import { dealDamage, living, log } from "../core/util";
import { arqDim, ensureGenerated, lairStates, lairTag, lairTick, LAIRS, setLairState } from "../realm/arquipelago";

const SELO = "fendas:selo_vento";
const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const inv = (p: Player) => p.getComponent("minecraft:inventory")!.container!;
const conta = (p: Player) => Array.from({ length: inv(p).size }, (_, i) => inv(p).getItem(i)).reduce((n, it) => n + (it?.typeId === SELO ? it.amount : 0), 0);
const fila = (p: Player) => (getData(p).entregas ?? []).filter((f) => f.startsWith("item:" + SELO)).length;
const xp = (p: Player) => getData(p).lvl * 1e6 + getData(p).xp;
const enche = (p: Player) => {
  for (let i = 0; i < inv(p).size; i++) inv(p).setItem(i, new ItemStack("minecraft:dirt", 64));
};

async function run(): Promise<void> {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcovis]", n, x ? "— " + x : ""));
  log("===== SIM (covis) =====");
  const gente: Player[] = [];
  try {
    await ensureGenerated();
    const dim = arqDim();
    const nether = world.getDimension("nether");
    const cria = async (nome: string) => {
      const p = spawnSimulatedPlayer({ dimension: world.getDimension("overworld"), x: 0.5, y: 200, z: 0.5 }, nome + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
      gente.push(p);
      p.addEffect("slow_falling", 6000, { showParticles: false });
      await wait(60); // o kit de boas-vindas chega aos 40
      return p;
    };
    const A = await cria("Errante"), B = await cria("Parceiro"), C = await cria("Curioso");
    for (const lair of LAIRS) {
      const n = lair.label;
      setLairState(lair.id, { conquered: false, conqueredAt: 0 });
      for (const e of dim.getEntities({ tags: [lairTag(lair.id)] })) e.remove();
      for (const p of gente) {
        inv(p).clearAll();
        getData(p).entregas = [];
      }
      enche(C);
      C.teleport({ x: 0, y: 200, z: 0 }, { dimension: nether });
      const ancora = (p: Player) => p.teleport({ x: lair.pos.x, y: lair.pos.y + 1, z: lair.pos.z - 4 }, { dimension: dim });
      for (const p of [A, B]) {
        p.addEffect("resistance", 2400, { amplifier: 5, showParticles: false });
        ancora(p);
      }
      let e: Entity | undefined;
      for (let i = 0; i < 30 && !e; i++) {
        ancora(A);
        lairTick();
        await wait(10);
        e = dim.getEntities({ tags: [lairTag(lair.id)] }).find(living);
      }
      check(`${n}: nasceu`, !!e, e?.typeId);
      if (!e) continue;
      B.removeEffect("resistance");
      B.kill();
      await wait(10);
      check(`${n}: preparo, B caído e C em outra dimensão`, caido(B) && C.dimension.id === nether.id, `${caido(B)} ${C.dimension.id}`);
      const c0 = xp(C);
      for (let i = 0; i < 60 && living(e); i++) {
        dealDamage(e, 99999, A as unknown as Entity, "entityAttack");
        await wait(12);
      }
      await wait(20);
      const estado = () => gente.map((p) => `${p.name}: ${conta(p)} na mochila, ${fila(p)} na fila`).join(" | ");
      check(`${n}: caiu e ficou conquistado`, !living(e) && lairStates()[lair.id]?.conquered === true);
      check(`${n}: quem está na ilha recebe na hora`, conta(A) === 2, estado());
      check(`${n}: caído, o prêmio espera`, conta(B) === 0 && fila(B) === 2, estado());
      check(`${n}: longe e de mochila cheia, o prêmio espera`, conta(C) === 0 && fila(C) === 2, estado());
      check(`${n}: quem não lutou não ganha experiência`, xp(C) === c0, String(xp(C) - c0));
      (B as unknown as { respawn(): void }).respawn();
      await wait(60);
      inv(C).clearAll();
      for (const p of [B, C]) entregaPendentes(p);
      await wait(5);
      for (const p of [B, C]) entregaPendentes(p);
      check(`${n}: chega uma vez só quando dá`, !caido(B) && [B, C].every((p) => conta(p) === 2 && fila(p) === 0), estado());
      for (const x of dim.getEntities({ tags: [lairTag(lair.id)] })) x.remove();
    }
  } catch (e) {
    fails++;
    log("ERRO [simcovis]", String(e), (e as Error).stack ?? "");
  }
  for (const lair of LAIRS) setLairState(lair.id, { conquered: false, conqueredAt: 0 });
  for (const p of gente) {
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  }
  log(`===== SIM (covis) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcovis") void run();
});
