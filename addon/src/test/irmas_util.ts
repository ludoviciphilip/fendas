/** O que as duas sims das Três Irmãs dividem: plataforma com o desenho do coven, bonecos e a varredura de intrusos. */
import { BlockVolume, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { Luta, TAG_IRMA, TAG_SELO, irmasTeste } from "../boss/irmas";
import { Qual } from "../boss/irmas_golpes";
import { setClass } from "../combat/state";
import { dealDamage, health, living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import type { Sitio } from "../world/coven";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

export const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
export async function ate(cond: () => boolean, max: number, passo = 2): Promise<boolean> {
  for (let i = 0; i < max && !cond(); i += passo) await wait(passo);
  return cond();
}
const SELO = "fendas:selo_ritual";

export interface Palco {
  dim: import("@minecraft/server").Dimension;
  s: Sitio;
  fogo: Vector3;
  novo: (nome: string, dx: number, dz: number) => Promise<Player>;
  check: (n: string, ok: boolean, x?: string) => void;
  irmas: () => import("@minecraft/server").Entity[];
  velas: () => import("@minecraft/server").Entity[];
}

export async function palco(nome: string, dx: number, corre: (P: Palco) => Promise<void>) {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", `[sim${nome}]`, n, x ? "— " + x : ""));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + dx, 180, TEST_ZONE_Z + 900];
  const s: Sitio = { key: "sim_" + nome, center: { x: X + 0.5, y: Y, z: Z + 0.5 } };
  const gente: Player[] = [];
  const horaAntes = world.getTimeOfDay();
  log(`----- sim ${nome} começou -----`);
  let varre = 0;
  try {
    await withArea(dim, "sim" + nome, { x: X - 40, y: Y - 2, z: Z - 40 }, { x: X + 40, y: Y + 12, z: Z + 40 }, async () => {
      await wait(20);
      const caixa = (y1: number, y2: number, b: string) => dim.fillBlocks(new BlockVolume({ x: X - 20, y: Y + y1, z: Z - 20 }, { x: X + 20, y: Y + y2, z: Z + 20 }), b);
      caixa(0, 9, "minecraft:air");
      caixa(-1, -1, "minecraft:stone");
      // de noite nascem monstros na plataforma
      varre = system.runInterval(() => {
        for (const m of dim.getEntities({ families: ["monster"], location: s.center, maxDistance: 45 })) if (!m.hasTag(TAG_IRMA) && !m.hasTag(TAG_SELO)) m.remove();
      }, 2);
      world.setTimeOfDay(6000);
      const novo = async (n: string, ox: number, oz: number) => {
        const p = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5 + ox, y: Y, z: Z + 0.5 + oz }, n + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
        gente.push(p);
        await wait(25);
        setClass(p, "guerreiro");
        return p;
      };
      await corre({
        dim,
        s,
        fogo: { x: X + 0.5, y: Y, z: Z + 0.5 },
        novo,
        check,
        irmas: () => dim.getEntities({ tags: [TAG_IRMA], location: s.center, maxDistance: 60 }),
        velas: () => dim.getEntities({ tags: [TAG_SELO], location: s.center, maxDistance: 60 }),
      });
    });
  } catch (e) {
    fails++;
    log(`ERRO [sim${nome}]`, String(e), (e as Error).stack ?? "");
  }
  irmasTeste.pausa = false;
  for (const L of [...irmasTeste.lutas.values()]) if (L.key === s.key) irmasTeste.acaba(L);
  irmasTeste.sitios.length = 0;
  system.clearRun(varre);
  world.setTimeOfDay(horaAntes);
  for (const p of gente) {
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  }
  log(`===== SIM (${nome}) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

export function vesteFerro(p: Player) {
  const eq = p.getComponent("minecraft:equippable")!;
  for (const [vaga, id] of [[EquipmentSlot.Head, "helmet"], [EquipmentSlot.Chest, "chestplate"], [EquipmentSlot.Legs, "leggings"], [EquipmentSlot.Feet, "boots"]] as const) eq.setEquipment(vaga, new ItemStack("minecraft:iron_" + id));
}
export const irma = (L: Luta, q: Qual) => L.irmas.find((i) => i.q === q)!;
export const cura = (ps: Player[]) => ps.forEach((p) => living(p) && health(p)!.resetToMaxValue());

/** derruba uma irmã a golpes (a primeira forma muda antes; a última passa pelo ritual, quebrando as velas) */
export async function derruba(L: Luta, q: Qual, p: Player, dim: Palco["dim"], s: Sitio): Promise<boolean> {
  const I = irma(L, q);
  return ate(
    () => {
      cura([p]);
      if (I.caida) return true;
      for (const v of dim.getEntities({ type: SELO, location: s.center, maxDistance: 40 })) if (living(v)) dealDamage(v, 100000, p, "magic");
      if (I.e.isValid) dealDamage(I.e, 100000, p, "magic");
      return I.caida;
    },
    900,
    6,
  );
}
