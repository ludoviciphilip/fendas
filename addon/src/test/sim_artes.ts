/** Técnicas próprias das armas especiais: animação, dano, cura, queda e convivência com a Cinza. scriptevent fendas:simartes */
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { PROPRIAS, engrave } from "../build/memory";
import { abilitiesFor, cycleAbility, selectedFor } from "../classes/abilities";
import { lastAct } from "../combat/anim";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { tryTech } from "../main";
import { health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simartes]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 560, 220, TEST_ZONE_Z + 500];
  let p: Player | undefined;
  try {
    await withArea(dim, "simartes", { x: X - 14, y: Y - 2, z: Z - 14 }, { x: X + 14, y: Y + 8, z: Z + 14 }, async () => {
      await wait(20);
      for (let x = -12; x <= 12; x++) for (let z = -12; z <= 12; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 6.5 }, "Andarilho" + (system.currentTick % 1000), GameMode.Survival);
      p = s as unknown as Player;
      const q = p;
      await wait(20);
      setClass(q, "paladino");
      const r = getRT(q);
      const eq = q.getComponent("minecraft:equippable")!;
      const espera: Record<string, string> = { queda_estrela: "s_arte2", despertar_pedra: "a_arte", passo_vendaval: "sp_arte", primeira_luz: "m_arte" };
      for (const [id, m] of Object.entries(PROPRIAS)) {
        q.teleport({ x: X + 0.5, y: Y, z: Z - 6.5 });
        eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(m.item, 1));
        await wait(12);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 6 });
        await wait(6);
        const es = [3, 5].map((d) => {
          const e = spawnMob(dim, "sentinela", { x: X + 0.5 + (d - 4) * 0.4, y: Y, z: Z - 6.5 + d }, { tag: "fendas_teste" })!;
          e.addEffect("weakness", 2000, { amplifier: 10 });
          e.addEffect("slowness", 2000, { amplifier: 10 });
          return e;
        });
        await wait(6);
        const antes = es.map((e) => health(e)?.currentValue ?? 0);
        r.cd.clear();
        r.exhaustedUntil = 0;
        r.st = maxSt(getData(q));
        const st0 = r.st;
        const hp = health(q)!;
        hp.setCurrentValue(10);
        check(`${id}: já vem selecionada na arma`, selectedFor(q)?.id === id, abilitiesFor(q).map((a) => a.id).join());
        const de = { ...q.location };
        // pelo mesmo caminho do botão direito: chamar castSelected direto escondeu que a lança não disparava
        const botao = tryTech(q);
        await wait(1);
        const gasto = st0 - r.st;
        let alto = 0;
        let vfxMax = 0;
        for (let i = 0; i < 75; i++) {
          await wait(1);
          alto = Math.max(alto, q.location.y - Y);
          vfxMax = Math.max(vfxMax, dim.getEntities({ location: q.location, maxDistance: 20, families: ["fendas_vfx"] }).length);
          if (hp.currentValue <= 0) break;
        }
        const dano = es.map((e, i) => antes[i] - (e.isValid ? (health(e)?.currentValue ?? 0) : 0));
        const andou = Math.hypot(q.location.x - de.x, q.location.z - de.z);
        check(`${id}: o botão direito dispara`, botao);
        if (id === "passo_vendaval") {
          await wait(20);
          const sobra = dim.getEntities({ families: ["fendas_vfx"] }).length;
          check("vendaval: efeitos nascem e somem", vfxMax >= 4 && sobra === 0, `até ${vfxMax} juntos, sobraram ${sobra}`);
        }
        check(`${id}: animação`, lastAct.get(q.id) === espera[id], lastAct.get(q.id));
        check(`${id}: fere os dois, com força de técnica`, dano.every((d) => d > 8), dano.map((d) => d.toFixed(1)).join(" e "));
        check(`${id}: gasta stamina e entra em recarga`, gasto > 0 && (r.cd.get(id) ?? 0) > system.currentTick, `${gasto}`);
        check(`${id}: fica no piso`, Math.abs(q.location.y - Y) < 0.2, `subiu ${alto.toFixed(1)}, andou ${andou.toFixed(1)}`);
        if (id === "queda_estrela") check("queda: salta alto e não se machuca", alto > 2 && hp.currentValue >= 10, `vida ${hp.currentValue}`);
        if (id === "primeira_luz") check("aurora: cura", hp.currentValue >= 14, `vida ${hp.currentValue}`);
        for (const e of es) if (e.isValid) e.remove();
        hp.resetToMaxValue();
        await wait(10);
      }
      const it = new ItemStack("fendas:celeste_sword", 1);
      engrave(it, "giro_lamina", "Giro da Lâmina");
      eq.setEquipment(EquipmentSlot.Mainhand, it);
      await wait(3);
      const lista = abilitiesFor(q).map((a) => a.id);
      const a1 = selectedFor(q)?.id;
      cycleAbility(q);
      check("com Cinza gravada, as duas convivem", lista[0] === "queda_estrela" && lista[1] === "giro_lamina" && selectedFor(q)?.id !== a1, `${lista.join()} | ${a1} > ${selectedFor(q)?.id}`);
      eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
      await wait(3);
      check("espada comum não tem técnica própria", !abilitiesFor(q).some((a) => PROPRIAS[a.id]));
    });
  } catch (e) {
    fails++;
    log("FALHA [simartes] erro", String(e), (e as Error)?.stack ?? "");
  }
  try {
    (p as any)?.disconnect?.();
  } catch {}
  log(`===== SIM (artes) ${fails ? "FALHOU " + fails : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simartes") void run();
});
