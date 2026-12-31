/** Chefes em grupo (boss/coop.ts): vida, postura e a vez de cada um. scriptevent fendas:simcoop */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { ajustaGrupo, alvoDaVez } from "../boss/coop";
import { reiTeste } from "../boss/rei_sitiado";
import { dealDamage, health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcoop]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 780, 220, TEST_ZONE_Z + 500];
  const gente: Player[] = [];
  reiTeste.pausa = true;
  try {
    await withArea(dim, "simcoop", { x: X - 14, y: Y - 2, z: Z - 14 }, { x: X + 14, y: Y + 6, z: Z + 14 }, async () => {
      await wait(20);
      for (let x = -12; x <= 12; x++) for (let z = -12; z <= 12; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      for (const [n, z] of [["Cacador", 3], ["Andarilho", 9]] as [string, number][]) {
        const p = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z + z }, n + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
        p.addEffect("resistance", 4000, { amplifier: 4, showParticles: false });
        gente.push(p);
      }
      await wait(20);
      const [a, b] = gente;
      const e = spawnMob(dim, "rei_sitiado", { x: X + 0.5, y: Y, z: Z + 0.5 }, { tag: "fendas_teste" })!;
      e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
      e.setDynamicProperty("fendas:grupo", 1);
      await wait(20);
      const num = (k: string) => Number(e.getDynamicProperty(k));
      const tira = async () => {
        await wait(12);
        health(e)!.resetToMaxValue();
        const h0 = health(e)!.currentValue;
        dealDamage(e, 12, a);
        await wait(2);
        return h0 - health(e)!.currentValue;
      };
      const [hp0, post0] = [num("fendas:hpmul"), num("fendas:postmax")];
      const so = await tira();
      health(e)!.setCurrentValue(health(e)!.effectiveMax / 2);
      const barra = health(e)!.currentValue;
      ajustaGrupo(e, 1);
      check("sozinho nada muda", num("fendas:hpmul") === hp0 && num("fendas:postmax") === post0);
      ajustaGrupo(e, 2);
      check("a barra não pula quando um amigo chega", health(e)!.currentValue === barra);
      check("dois: 85% mais vida e 100% mais postura", Math.abs(num("fendas:hpmul") / hp0 - 1.85) < 0.01 && Math.abs(num("fendas:postmax") / post0 - 2) < 0.01, `${num("fendas:hpmul").toFixed(2)}, ${num("fendas:postmax")} de ${post0}`);
      await wait(60); // a meia vida muda a fase, e na troca o Rei fica protegido por um instante
      const dois = await tira();
      check("dois: o mesmo golpe tira 1/1,85 da barra", Math.abs(so / dois - 1.85) < 0.1, `${so.toFixed(2)} > ${dois.toFixed(2)}`);
      ajustaGrupo(e, 1);
      check("quem cai não enfraquece o chefe", Math.abs(num("fendas:hpmul") / hp0 - 1.85) < 0.01);
      ajustaGrupo(e, 4);
      check("quatro: a conta não acumula", Math.abs(num("fendas:hpmul") / hp0 - 3.55) < 0.01, num("fendas:hpmul").toFixed(2));
      check("sozinho, sempre o mais perto", alvoDaVez(e, [a])?.id === a.id);
      const conta = () => {
        let n = 0, u: string | undefined;
        for (let i = 0; i < 400; i++) (u = alvoDaVez(e, [a, b], u)!.id) === b.id && n++;
        return n / 400;
      };
      await wait(400); // esquece os golpes de medida
      const calmo = conta();
      check("quem está longe também é alvo", calmo > 0.25 && calmo < 0.55, calmo.toFixed(2));
      for (let i = 0; i < 4; i++) {
        dealDamage(e, 12, b);
        await wait(12);
      }
      const bravo = conta();
      check("quem bate sem parar chama atenção", bravo > calmo + 0.05, `${calmo.toFixed(2)} > ${bravo.toFixed(2)}`);
      e.remove();
    });
  } catch (err) {
    fails++;
    log("ERRO [simcoop]", String(err));
  }
  reiTeste.pausa = false;
  for (const p of gente)
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  log(`===== SIM (coop) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcoop") void run();
});
