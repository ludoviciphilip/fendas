/** Testes dos Ofícios com jogador simulado: scriptevent fendas:simof */
import { BlockPermutation, BlockVolume, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getData } from "../core/data";
import { log } from "../core/util";
import { CFG, addOfXp, hasPerk, testBreak } from "../oficios/oficios";
import { lockTarget, toggleLock } from "../combat/lockon";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} [ofício] ${name}${extra ? " — " + extra : ""}`);
}

async function run() {
  fails = 0;
  log("===== SIM OFÍCIOS =====");
  const ow = world.getDimension("overworld");
  const sp = world.getDefaultSpawnLocation();
  const Y = 250;
  const o = { x: sp.x + 4, y: Y, z: sp.z + 4 };
  const p = spawnSimulatedPlayer({ dimension: ow, x: sp.x + 0.5, y: 120, z: sp.z + 0.5 }, "Oficial" + (system.currentTick % 1000), GameMode.Survival);
  await wait(40);
  p.teleport({ x: o.x, y: Y + 1, z: o.z });
  await wait(20);
  try {
    ow.fillBlocks(new BlockVolume({ x: o.x - 6, y: Y - 1, z: o.z - 6 }, { x: o.x + 14, y: Y + 12, z: o.z + 6 }), "minecraft:air");
    ow.fillBlocks(new BlockVolume({ x: o.x - 6, y: Y - 1, z: o.z - 6 }, { x: o.x + 14, y: Y - 1, z: o.z + 6 }), "minecraft:dirt");
    const d = getData(p);
    const eq = p.getComponent("minecraft:equippable")!;
    const tree = (x: number, persistent: boolean) => {
      for (let y = 0; y < 5; y++) ow.setBlockType({ x, y: Y + y, z: o.z }, "minecraft:oak_log");
      for (let dx = -1; dx <= 1; dx++)
        for (let dz = -1; dz <= 1; dz++)
          for (const dy of [4, 5]) {
            const l = { x: x + dx, y: Y + dy, z: o.z + dz };
            if (ow.getBlock(l)?.isAir) ow.getBlock(l)!.setPermutation(BlockPermutation.resolve("minecraft:oak_leaves", { persistent_bit: persistent } as any));
          }
    };
    const items = (id: string) => ow.getEntities({ type: "minecraft:item", location: o, maxDistance: 30 }).filter((e) => e.getComponent("minecraft:item")?.itemStack.typeId === id).reduce((s, e) => s + (e.getComponent("minecraft:item")?.itemStack.amount ?? 0), 0);
    const clearItems = () => ow.getEntities({ type: "minecraft:item", location: o, maxDistance: 30 }).forEach((e) => e.remove());

    // XP e nível
    d.ofi = {};
    d.mestre = "";
    d.ofOff = [];
    addOfXp(p, "lenhador", 3000);
    check("ofício comum para no nível 10", d.ofi.lenhador.lvl === CFG.capNormal, String(d.ofi.lenhador.lvl));
    check("técnica de Mestre bloqueada sem ser Mestre", !hasPerk(p, "lenhador", 12));
    d.mestre = "lenhador";
    addOfXp(p, "lenhador", 5000);
    check("Mestre passa do 10", d.ofi.lenhador.lvl > CFG.capNormal, String(d.ofi.lenhador.lvl));
    d.mestre = "";
    d.ofi.lenhador = { lvl: 7, xp: 0 };

    // Lenhador: árvore natural cai inteira e replanta
    eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_axe", 1));
    clearItems();
    tree(o.x, false);
    testBreak(p, ow.getBlock({ x: o.x, y: Y, z: o.z })!);
    await wait(10);
    const left = [1, 2, 3, 4].filter((y) => ow.getBlock({ x: o.x, y: Y + y, z: o.z })?.typeId === "minecraft:oak_log").length;
    check("Derrubada: árvore natural cai inteira", left === 0, `troncos restantes ${left}`);
    check("Derrubada: troncos dropados", items("minecraft:oak_log") >= 4, String(items("minecraft:oak_log")));
    check("Replantio: muda na base", ow.getBlock({ x: o.x, y: Y, z: o.z })?.typeId === "minecraft:oak_sapling", ow.getBlock({ x: o.x, y: Y, z: o.z })?.typeId);
    let dur = -1;
    let durErr = "";
    try {
      const axe = p.getComponent("minecraft:equippable")!.getEquipment(EquipmentSlot.Mainhand);
      durErr = `item=${axe?.typeId} `;
      const dc = axe?.getComponent("minecraft:durability");
      durErr += `comp=${!!dc} max=${dc?.maxDurability} `;
      dur = dc?.damage ?? -2;
      durErr = "";
    } catch (e) {
      durErr = String(e);
    }
    check("Derrubada gasta durabilidade", dur > 0, durErr || String(dur));
    // construção (folhas persistentes) não é derrubada
    tree(o.x + 6, true);
    testBreak(p, ow.getBlock({ x: o.x + 6, y: Y, z: o.z })!);
    await wait(5);
    check("Derrubada ignora construções (folhas colocadas)", ow.getBlock({ x: o.x + 6, y: Y + 2, z: o.z })?.typeId === "minecraft:oak_log");

    // Minerador: veio
    d.ofi.minerador = { lvl: 3, xp: 0 };
    eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_pickaxe", 1));
    clearItems();
    const ores = [[10, 0, 0], [11, 0, 0], [11, 1, 0], [12, 1, 0], [12, 1, 1]];
    for (const [x, y, z] of ores) ow.setBlockType({ x: o.x + x, y: Y + y, z: o.z + z }, "minecraft:iron_ore");
    testBreak(p, ow.getBlock({ x: o.x + 10, y: Y, z: o.z })!);
    await wait(5);
    const oresLeft = ores.filter(([x, y, z]) => ow.getBlock({ x: o.x + x, y: Y + y, z: o.z + z })?.typeId === "minecraft:iron_ore").length;
    check("Veio: minérios conectados saem juntos", oresLeft === 0, `restantes ${oresLeft}`);
    check("Veio: ferro bruto dropado", items("minecraft:raw_iron") >= 4, String(items("minecraft:raw_iron")));

    // Agricultor: área + replantio
    d.ofi.agricultor = { lvl: 7, xp: 0 };
    eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_hoe", 1));
    clearItems();
    const fc = { x: o.x + 3, z: o.z + 3 };
    for (let dx = -1; dx <= 1; dx++)
      for (let dz = -1; dz <= 1; dz++) {
        ow.setBlockType({ x: fc.x + dx, y: Y - 1, z: fc.z + dz }, "minecraft:farmland");
        ow.getBlock({ x: fc.x + dx, y: Y, z: fc.z + dz })!.setPermutation(BlockPermutation.resolve("minecraft:wheat", { growth: 7 } as any));
      }
    testBreak(p, ow.getBlock({ x: fc.x, y: Y, z: fc.z })!);
    await wait(10);
    let replanted = 0;
    for (let dx = -1; dx <= 1; dx++)
      for (let dz = -1; dz <= 1; dz++) {
        const b = ow.getBlock({ x: fc.x + dx, y: Y, z: fc.z + dz });
        if (b?.typeId === "minecraft:wheat" && b.permutation.getState("growth" as any) === 0) replanted++;
      }
    check("Colheita em área 3×3 replantada", replanted === 9, `${replanted}/9`);
    check("Colheita dropa trigo (8 vizinhos; o centro é a quebra simulada)", items("minecraft:wheat") >= 8, String(items("minecraft:wheat")));
  } catch (e) {
    fails++;
    log("ERRO NA SIM OFÍCIOS:", String(e), (e as Error)?.stack ?? "");
  }
  try {
    ow.fillBlocks(new BlockVolume({ x: o.x - 6, y: Y - 1, z: o.z - 6 }, { x: o.x + 14, y: Y + 12, z: o.z + 6 }), "minecraft:air");
    (p as any).disconnect?.();
  } catch {}
  log(fails ? `===== SIM OFÍCIOS: ${fails} FALHA(S) =====` : "===== SIM OFÍCIOS OK =====");
}

async function runLock() {
  fails = 0;
  log("===== SIM TRAVA DE MIRA =====");
  const ow = world.getDimension("overworld");
  const sp = world.getDefaultSpawnLocation();
  const Y = 250;
  const o = { x: sp.x + 4, y: Y, z: sp.z + 4 };
  const p = spawnSimulatedPlayer({ dimension: ow, x: sp.x + 0.5, y: 120, z: sp.z + 0.5 }, "Mira" + (system.currentTick % 1000), GameMode.Survival);
  await wait(40);
  p.addTag("fendas_simulado");
  try {
    p.teleport({ x: o.x + 0.5, y: Y + 1, z: o.z + 0.5 });
    await wait(20);
    ow.fillBlocks(new BlockVolume({ x: o.x - 4, y: Y - 1, z: o.z - 4 }, { x: o.x + 12, y: Y - 1, z: o.z + 4 }), "minecraft:stone");
    p.teleport({ x: o.x + 0.5, y: Y, z: o.z + 0.5 }, { rotation: { x: 0, y: -90 } }); // olhando para +X
    const z = ow.spawnEntity("minecraft:zombie", { x: o.x + 6.5, y: Y, z: o.z + 2.5 });
    z.addEffect("slowness", 200, { amplifier: 10 });
    await wait(10);
    p.setRotation({ x: 0, y: -90 });
    await wait(2);
    toggleLock(p);
    check("trava no inimigo na frente", lockTarget(p)?.id === z.id);
    const r0 = p.getRotation();
    await wait(20);
    const r1 = p.getRotation();
    const want = (Math.atan2(-(z.location.x - p.location.x), z.location.z - p.location.z) * 180) / Math.PI;
    const diff = Math.abs(((((r1.y - want) + 180) % 360) + 360) % 360 - 180);
    check("visão gira até o alvo", diff < 12, `yaw ${r0.y.toFixed(1)} → ${r1.y.toFixed(1)} (alvo ${want.toFixed(1)})`);
    z.kill();
    await wait(10);
    check("solta quando o alvo morre", !lockTarget(p));
  } catch (e) {
    fails++;
    log("ERRO NA SIM TRAVA:", String(e));
  }
  try {
    (p as any).disconnect?.();
  } catch {}
  log(fails ? `===== SIM TRAVA: ${fails} FALHA(S) =====` : "===== SIM TRAVA OK =====");
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simof") void run();
  if (ev.id === "fendas:simlock") void runLock();
});
