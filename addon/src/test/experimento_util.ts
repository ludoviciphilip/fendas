/** O que as sims do Experimento dividem: a arena de teste, bonecos e a varredura de intrusos. */
import { BlockVolume, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { Sitio, TAG, experimentoTeste } from "../boss/experimento";
import { setClass } from "../combat/state";
import { health, living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

export const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
export async function ate(cond: () => boolean, max: number, passo = 2): Promise<boolean> {
  for (let i = 0; i < max && !cond(); i += passo) await wait(passo);
  return cond();
}
export const cura = (ps: Player[]) => ps.forEach((p) => living(p) && health(p)!.resetToMaxValue());
export function vesteFerro(p: Player) {
  const eq = p.getComponent("minecraft:equippable")!;
  for (const [vaga, id] of [[EquipmentSlot.Head, "helmet"], [EquipmentSlot.Chest, "chestplate"], [EquipmentSlot.Legs, "leggings"], [EquipmentSlot.Feet, "boots"]] as const) eq.setEquipment(vaga, new ItemStack("minecraft:iron_" + id));
}

export interface Palco {
  dim: import("@minecraft/server").Dimension;
  s: Sitio;
  c: Vector3;
  novo: (nome: string, dx: number, dz: number) => Promise<Player>;
  check: (n: string, ok: boolean, x?: string) => void;
  chefes: () => import("@minecraft/server").Entity[];
}

export async function palco(nome: string, dx: number, corre: (P: Palco) => Promise<void>) {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", `[sim${nome}]`, n, x ? "— " + x : ""));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + dx, 180, TEST_ZONE_Z + 1300];
  const s: Sitio = { key: "sim_" + nome, center: { x: X + 0.5, y: Y, z: Z + 0.5 } };
  const gente: Player[] = [];
  const horaAntes = world.getTimeOfDay();
  log(`----- sim ${nome} começou -----`);
  let varre = 0;
  try {
    await withArea(dim, "sim" + nome, { x: X - 48, y: Y - 2, z: Z - 48 }, { x: X + 48, y: Y + 14, z: Z + 48 }, async () => {
      await wait(20);
      const caixa = (y1: number, y2: number, b: string) => dim.fillBlocks(new BlockVolume({ x: X - 22, y: Y + y1, z: Z - 22 }, { x: X + 22, y: Y + y2, z: Z + 22 }), b);
      caixa(0, 9, "minecraft:air");
      caixa(-1, -1, "minecraft:stone");
      // de noite nascem monstros na plataforma
      varre = system.runInterval(() => {
        for (const m of dim.getEntities({ families: ["monster"], location: s.center, maxDistance: 50 })) if (!m.hasTag(TAG)) m.remove();
      }, 2);
      world.setTimeOfDay(6000);
      experimentoTeste.sitios.push(s);
      const novo = async (n: string, ox: number, oz: number) => {
        const p = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5 + ox, y: Y, z: Z + 0.5 + oz }, n + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
        p.nameTag = n;
        gente.push(p);
        await wait(25);
        setClass(p, "guerreiro");
        return p;
      };
      await corre({ dim, s, c: s.center, novo, check, chefes: () => dim.getEntities({ tags: [TAG], location: s.center, maxDistance: 60 }) });
    });
  } catch (e) {
    fails++;
    log(`ERRO [sim${nome}]`, String(e), (e as Error).stack ?? "");
  }
  experimentoTeste.pausa = false;
  for (const L of [...experimentoTeste.lutas.values()]) if (L.key === s.key) experimentoTeste.acaba(L);
  experimentoTeste.sitios.length = 0;
  system.clearRun(varre);
  world.setTimeOfDay(horaAntes);
  for (const p of gente) {
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  }
  log(`===== SIM (${nome}) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
