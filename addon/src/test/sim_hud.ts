/** HUD: formato do título e corações do jogo escondidos só com a HUD ligada. Disparo: scriptevent fendas:simhud */
import { GameMode, HudElement, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getData } from "../core/data";
import { log } from "../core/util";
import { HUD_CAMPOS, buildHudString } from "../ui/hud";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simhud]", n, x));
  const p = spawnSimulatedPlayer({ dimension: world.getDimension("overworld"), x: TEST_ZONE_X, y: 200, z: TEST_ZONE_Z }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  try {
    const d = getData(p);
    d.hud = true;
    await wait(60);
    const s = buildHudString(p) ?? "";
    check("campos no formato", /^fhud:[12]\d{3}[12]\d{3}[12]\d{3}[12]\d{3}[a-d]{3}[nx][\d/ ]{27} *Nv\d+ */.test(s) && s.length > HUD_CAMPOS && s.slice(52, 58).includes("Nv"), JSON.stringify(s));
    check("HUD ligada esconde os corações", p.onScreenDisplay.isForcedHidden(HudElement.Health));
    check("fome continua", !p.onScreenDisplay.isForcedHidden(HudElement.Hunger));
    d.hud = false;
    await wait(20);
    check("HUD desligada devolve os corações", !p.onScreenDisplay.isForcedHidden(HudElement.Health));
  } catch (e) {
    fails++;
    log("ERRO [simhud]", String(e));
  }
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (hud) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simhud") void run();
});
