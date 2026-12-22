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
    check("campos no formato", /^fhud:([a-d][a-z]){4}[a-d]{3}[nx]Vida [\d/ ]{11}Mana [\d/ ]{11}Stamina [\d/ ]{8} *Nv ?\d+ */.test(s) && s.length > HUD_CAMPOS && s.slice(68, 75).includes("Nv"), JSON.stringify(s));
    check("HUD ligada esconde corações e bonequinho", p.onScreenDisplay.isForcedHidden(HudElement.Health) && p.onScreenDisplay.isForcedHidden(HudElement.PaperDoll));
    check("fome continua", !p.onScreenDisplay.isForcedHidden(HudElement.Hunger));
    d.hud = false;
    await wait(20);
    check("HUD desligada devolve os dois", !p.onScreenDisplay.isForcedHidden(HudElement.Health) && !p.onScreenDisplay.isForcedHidden(HudElement.PaperDoll));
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
