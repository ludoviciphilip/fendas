/**
 * Arcos contra alvo acima e abaixo (0.16.11). scriptevent fendas:simmiraalta
 * Cada arco atira em alvo 3, 6 e 12 blocos acima e abaixo, a 4, 10 e 20 blocos, parado e andando, "solto" no ar ou sobre uma
 * beirada (bloco que tapa os pés e o meio do corpo). Com trava tem de acertar; sem trava só registra (a flecha cai com a
 * gravidade e quem mira é o jogador). Em cada erro, o log traz a posição da flecha e do alvo tick a tick.
 */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { distanciaTeste, soltaFlecha } from "../combat/distancia";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const ARCOS = ["fendas:arco_curto", "fendas:arco_longo", "fendas:asa_osso", "fendas:arco_roldanas", "minecraft:bow"];
const ALTURAS = [3, 6, 12, -3, -6, -12];
const DISTS = [4, 10, 20];
export const miraAltaTeste = { arcos: ARCOS, alturas: ALTURAS, dists: DISTS };

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simmiraalta]", n, x));
  log("----- sim miraalta começou -----");
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1100, 230, TEST_ZONE_Z + 500];
  const nascia = world.gameRules.doMobSpawning;
  world.gameRules.doMobSpawning = false;
  let s: ReturnType<typeof spawnSimulatedPlayer> | undefined;
  try {
    await withArea(dim, "simmira", { x: X - 8, y: Y - 16, z: Z - 8 }, { x: X + 8, y: Y + 18, z: Z + 30 }, async () => {
      await wait(20);
      const bloco = (x: number, y: number, z: number, t: string) => dim.getBlock({ x: X + x, y: Y + y, z: Z + z })?.setType(t);
      bloco(0, -1, 0, "minecraft:stone");
      s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z + 0.5 }, "Mira" + (system.currentTick % 1000), GameMode.Survival);
      const p = s as unknown as Player;
      await wait(20);
      setClass(p, "guerreiro");
      const d = getData(p);
      d.attr.for = d.attr.des = d.attr.int = 10;
      p.addEffect("resistance", 200000, { amplifier: 4, showParticles: false });
      const inv = p.getComponent("minecraft:inventory")!.container;
      const eq = p.getComponent("minecraft:equippable")!;
      const contagem = new Map<string, { com: number[]; sem: number[] }>();
      for (const arco of ARCOS) {
        inv.clearAll();
        p.selectedSlotIndex = 0;
        eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(arco, 1));
        inv.setItem(9, new ItemStack("minecraft:arrow", 64));
        const c = { com: [0, 0], sem: [0, 0] };
        contagem.set(arco, c);
        for (const beirada of [false, true])
          for (const andando of [false, true])
            for (const alto of ALTURAS)
              for (const longe of DISTS) {
                // a beirada só existe para alvo acima: um degrau de pedra um bloco antes dele, até a altura dos pés
                if (beirada && (alto < 0 || longe < 4)) continue;
                const chaoAlvo = { x: 0, y: alto - 1, z: longe };
                const limpa: [number, number, number][] = [];
                const poe = (x: number, y: number, z: number) => (limpa.push([x, y, z]), bloco(x, y, z, "minecraft:stone"));
                for (let x = -3; x <= 3; x++) poe(x, chaoAlvo.y, longe);
                if (beirada) for (let x = -3; x <= 3; x++) poe(x, chaoAlvo.y, longe - 1);
                const e: Entity = spawnMob(dim, "sentinela", { x: X + 0.5, y: Y + alto, z: Z + longe + 0.5 }, { tag: "fendas_teste" })!;
                e.addEffect("slowness", 2000, { amplifier: 250, showParticles: false });
                await wait(6);
                health(e)!.resetToMaxValue();
                const meio = () => ({ x: e.location.x, y: (e.location.y + e.getHeadLocation().y) / 2 + 0.3, z: e.location.z });
                const olha = () => s!.lookAtLocation(meio());
                Object.assign(getRT(p), { st: maxSt(d), exhaustedUntil: 0, folegoEm: 0, livreEm: 0 });
                distanciaTeste.proximo.delete(p.id);
                olha();
                await wait(3);
                const nome = `${arco.split(":")[1]} alto ${alto} longe ${longe}${andando ? " andando" : ""}${beirada ? " beirada" : ""}`;
                for (const trava of [true, false]) {
                  if (!e.isValid) break;
                  if (trava !== !!lockTarget(p)) toggleLock(p);
                  if (trava && lockTarget(p)?.id !== e.id) {
                    log("[simmiraalta] sem trava possível (alcance/visão):", nome);
                    continue;
                  }
                  // nenhum ponto do corpo à vista (inteiro atrás da beirada): não há tiro reto que acerte
                  const olho = p.getHeadLocation();
                  const aparece = [0.3, 0.9, 1.4, 1.7].some((h) =>
                    [-0.25, 0, 0.25].some((dz) => {
                      const q = { x: e.location.x - olho.x, y: e.location.y + h - olho.y, z: e.location.z + dz - olho.z };
                      const l = Math.hypot(q.x, q.y, q.z);
                      return !dim.getBlockFromRay(olho, { x: q.x / l, y: q.y / l, z: q.z / l }, { maxDistance: l });
                    }),
                  );
                  if (!aparece) {
                    log("[simmiraalta] alvo todo escondido:", nome);
                    continue;
                  }
                  health(e)!.resetToMaxValue();
                  inv.setItem(9, new ItemStack("minecraft:arrow", 64));
                  const h0 = health(e)!.currentValue;
                  let passo = 0;
                  const anda = andando
                    ? system.runInterval(() => {
                        if (e.isValid) e.teleport({ x: X + 0.5 + Math.sin(passo++ * 0.12) * 2, y: e.location.y, z: e.location.z });
                      })
                    : undefined;
                  const trilha: string[] = [];
                  let flecha: Entity | undefined;
                  let atingiu = false;
                  const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
                    if (ev.hurtEntity.id === e.id && ev.damageSource.damagingEntity?.id === p.id) atingiu = true;
                  });
                  const f = (q: { x: number; y: number; z: number }) => `${(q.x - X).toFixed(2)}/${(q.y - Y).toFixed(2)}/${(q.z - Z).toFixed(2)}`;
                  olha();
                  await wait(2);
                  if (arco === "minecraft:bow") {
                    const ouveFlecha = world.afterEvents.entitySpawn.subscribe((ev) => {
                      if (ev.entity.typeId === "minecraft:arrow") {
                        flecha = ev.entity;
                        const v = ev.entity.getVelocity();
                        trilha.push(`nasceu vel ${v.x.toFixed(2)}/${v.y.toFixed(2)}/${v.z.toFixed(2)}`);
                      }
                    });
                    s!.useItemInSlot(0);
                    await wait(24);
                    s!.stopUsingItem();
                    await wait(2);
                    world.afterEvents.entitySpawn.unsubscribe(ouveFlecha);
                  } else flecha = soltaFlecha(p, arco, 1);
                  for (let t = 0; t < 30 && !atingiu; t++) {
                    if (flecha?.isValid) trilha.push(`t${t} flecha ${f(flecha.location)} alvo ${e.isValid ? f(e.location) : "-"}`);
                    await wait(1);
                  }
                  if (anda !== undefined) system.clearRun(anda);
                  world.afterEvents.entityHurt.unsubscribe(ouve);
                  const acertou = atingiu || !e.isValid || health(e)!.currentValue < h0;
                  const col = trava ? c.com : c.sem;
                  col[0] += acertou ? 1 : 0;
                  col[1]++;
                  if (trava) {
                    check(nome, acertou);
                    if (!acertou) log("[simmiraalta] trilha", nome, "| olho", f(p.getHeadLocation()), "| alvo", e.isValid ? f(e.location) : "-", "|", trilha.join("; "));
                  }
                  if (flecha?.isValid) flecha.remove();
                  if (e.isValid) e.teleport({ x: X + 0.5, y: Y + alto, z: Z + longe + 0.5 });
                  await wait(10);
                }
                if (lockTarget(p)) toggleLock(p);
                if (e.isValid) e.remove();
                for (const [x, y, z] of limpa) bloco(x, y, z, "minecraft:air");
                await wait(3);
              }
        log(`[simmiraalta] ${arco}: com trava ${c.com[0]}/${c.com[1]}, sem trava ${c.sem[0]}/${c.sem[1]}`);
      }
    });
  } catch (e) {
    check("sem erro", false, String((e as Error).stack ?? e));
  } finally {
    world.gameRules.doMobSpawning = nascia;
    s?.disconnect();
  }
  log(`===== SIM miraalta ${fails ? "FALHOU " + fails : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simmiraalta") void run();
});
